"""
gcode_parser.py - Estrazione metadati da file .gcode (testuali) e .bgcode (binari Prusa).

Il tipo di file viene riconosciuto dal contenuto (magic "GCDE"), non dall'estensione,
perche' PrusaSlicer passa allo script di post-elaborazione un file temporaneo.

Strategia per i .bgcode:
  1. libreria Python ufficiale (pybgcode / bgcode) se installata;
  2. decoder nativo dei blocchi (header + blocchi metadati, con decompressione Deflate);
  3. scansione binaria grezza dei testi ASCII "chiave=valore".
"""

import os
import re
import struct
import zlib

import sys

if getattr(sys, "frozen", False):  # eseguibile PyInstaller
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BGCODE_MAGIC = b"GCDE"
CODA_GCODE_BYTES = 1024 * 1024      # i metadati di PrusaSlicer stanno in coda al file
TESTA_GCODE_BYTES = 64 * 1024

# Tipi blocco bgcode
_BLK_FILE_META, _BLK_GCODE, _BLK_SLICER_META, _BLK_PRINTER_META, _BLK_PRINT_META, _BLK_THUMB = range(6)


# ---------------------------------------------------------------------------
# Utilita'
# ---------------------------------------------------------------------------
_RE_KV = re.compile(r"^\s*;?\s*([A-Za-z_][A-Za-z0-9_ \[\]\(\)\-]*?)\s*=\s*(.*?)\s*$")


def _parse_kv_testo(testo: str, dest: dict) -> None:
    """Interpreta righe 'chiave = valore' (con o senza ';' iniziale)."""
    for riga in testo.splitlines():
        m = _RE_KV.match(riga)
        if m:
            chiave = m.group(1).strip().lower()
            if chiave not in dest:
                dest[chiave] = m.group(2).strip()


def _somma_grammi(valore: str) -> float:
    """'12.34' oppure '12.34, 0.00' (multi-estrusore) -> somma."""
    totale = 0.0
    for parte in re.split(r"[,;]", valore or ""):
        try:
            totale += float(parte.strip())
        except ValueError:
            pass
    return round(totale, 2)


def _profilo_compatto(meta: dict) -> str:
    """Nomi del profilo stampante usato in PrusaSlicer, in minuscolo e senza separatori."""
    campi = " ".join(
        str(meta.get(k, "")) for k in (
            "printer_model", "printer_settings_id", "printer_notes", "printer_vendor",
            "inherits", "physical_printer_settings_id",
        )
    ).lower()
    return re.sub(r"[^a-z0-9]", "", campi)


def _rileva_stampante(meta: dict):
    compatto = _profilo_compatto(meta)
    if "voron" in compatto:
        return "VORON_24"
    if "coreone" in compatto:
        return "CORE_ONE"
    return None


def _rileva_tipo(meta: dict):
    """Tipo di stampante dedotto dal profilo: "PRUSALINK" (Prusa), "MOONRAKER" (Klipper) o None."""
    compatto = _profilo_compatto(meta)
    if any(k in compatto for k in ("voron", "klipper", "moonraker")):
        return "MOONRAKER"
    if meta.get("printer_model") or "prusa" in compatto:
        return "PRUSALINK"
    return None


def _primo_materiale(valore: str) -> str:
    if not valore:
        return ""
    return re.split(r"[;,]", valore.strip().strip('"'))[0].strip().strip('"').upper()


# ---------------------------------------------------------------------------
# .gcode testuale
# ---------------------------------------------------------------------------
def _leggi_gcode_testuale(percorso: str) -> dict:
    meta = {}
    dim = os.path.getsize(percorso)
    with open(percorso, "rb") as f:
        f.seek(max(0, dim - CODA_GCODE_BYTES))
        coda = f.read().decode("utf-8", errors="ignore")
        f.seek(0)
        testa = f.read(TESTA_GCODE_BYTES).decode("utf-8", errors="ignore")
    for testo in (coda, testa):
        righe = [r for r in testo.splitlines() if r.lstrip().startswith(";")]
        _parse_kv_testo("\n".join(righe), meta)
    return meta


# ---------------------------------------------------------------------------
# .bgcode binario
# ---------------------------------------------------------------------------
def _leggi_bgcode_libreria(percorso: str) -> dict:
    """Usa la libreria ufficiale di Prusa se presente (convertendo in ASCII i soli metadati)."""
    lib = None
    for nome in ("pybgcode", "bgcode"):
        try:
            lib = __import__(nome)
            break
        except ImportError:
            continue
    if lib is None:
        return {}
    import tempfile
    meta = {}
    try:
        tmp = tempfile.NamedTemporaryFile(suffix=".gcode", delete=False)
        tmp.close()
        try:
            src = lib.open(percorso, "rb")
            dst = lib.open(tmp.name, "w")
            lib.from_binary_to_ascii(src, dst, False)
            lib.close(src)
            lib.close(dst)
            meta = _leggi_gcode_testuale(tmp.name)
        finally:
            try:
                os.remove(tmp.name)
            except OSError:
                pass
    except Exception:
        return {}
    return meta


def _decomprimi(dati: bytes, compressione: int):
    if compressione == 0:
        return dati
    if compressione == 1:  # Deflate
        for wbits in (zlib.MAX_WBITS, -zlib.MAX_WBITS):
            try:
                return zlib.decompress(dati, wbits)
            except zlib.error:
                continue
    return None  # Heatshrink non gestito (usato solo per il G-code, non per i metadati)


def _leggi_bgcode_nativo(percorso: str) -> dict:
    meta = {}
    with open(percorso, "rb") as f:
        intestazione = f.read(10)
        if len(intestazione) < 10 or intestazione[:4] != BGCODE_MAGIC:
            return meta
        _versione, tipo_checksum = struct.unpack("<IH", intestazione[4:10])
        dim_checksum = 4 if tipo_checksum == 1 else 0
        dim_file = os.path.getsize(percorso)
        while f.tell() < dim_file:
            h = f.read(8)
            if len(h) < 8:
                break
            tipo, compressione, dim_non_compr = struct.unpack("<HHI", h)
            dim_dati = dim_non_compr
            if compressione != 0:
                c = f.read(4)
                if len(c) < 4:
                    break
                dim_dati = struct.unpack("<I", c)[0]
            dim_param = 6 if tipo == _BLK_THUMB else 2
            if tipo in (_BLK_FILE_META, _BLK_SLICER_META, _BLK_PRINTER_META, _BLK_PRINT_META):
                f.read(dim_param)
                dati = _decomprimi(f.read(dim_dati), compressione)
                if dati:
                    _parse_kv_testo(dati.decode("utf-8", errors="ignore"), meta)
                f.seek(dim_checksum, os.SEEK_CUR)
            elif tipo <= _BLK_THUMB:
                f.seek(dim_param + dim_dati + dim_checksum, os.SEEK_CUR)
            else:
                break  # struttura sconosciuta: interrompo
    return meta


_CHIAVI_SCAN = (
    b"filament used [g]", b"filament_type", b"estimated printing time (normal mode)",
    b"estimated printing time", b"printer_model", b"printer_settings_id", b"printer_notes",
    b"total filament used [g]",
)


def _scansione_binaria(percorso: str) -> dict:
    """Ultima risorsa: cerca 'chiave=valore' ASCII in tutto il file."""
    meta = {}
    with open(percorso, "rb") as f:
        dati = f.read()
    for chiave in _CHIAVI_SCAN:
        m = re.search(re.escape(chiave) + rb"\s*=\s*([\x20-\x7e]{1,200})", dati)
        if m:
            meta.setdefault(chiave.decode().lower(), m.group(1).decode("ascii", "ignore").strip())
    return meta


def _leggi_bgcode(percorso: str) -> dict:
    meta = _leggi_bgcode_libreria(percorso)
    if "filament used [g]" not in meta:
        try:
            nativo = _leggi_bgcode_nativo(percorso)
        except Exception:
            nativo = {}
        for k, v in nativo.items():
            meta.setdefault(k, v)
    if "filament used [g]" not in meta or "filament_type" not in meta:
        for k, v in _scansione_binaria(percorso).items():
            meta.setdefault(k, v)
    return meta


# ---------------------------------------------------------------------------
# API pubblica
# ---------------------------------------------------------------------------
def _is_bgcode(percorso: str) -> bool:
    try:
        with open(percorso, "rb") as f:
            return f.read(4) == BGCODE_MAGIC
    except OSError:
        return False


def analizza_file_stampa(percorso_file: str) -> dict:
    """Restituisce: nome_file, grammi_richiesti, materiale, tempo_stimato, stampante_rilevata
    (+ 'formato' ed 'errore' a scopo diagnostico)."""
    # Nome definitivo del file (PrusaSlicer lavora su un file temporaneo)
    nome = os.environ.get("SLIC3R_PP_OUTPUT_NAME") or percorso_file or ""
    risultato = {
        "nome_file": os.path.basename(nome),
        "grammi_richiesti": 0.0,
        "materiale": "",
        "tempo_stimato": "",
        "stampante_rilevata": None,
        "formato": "",
        "errore": "",
    }
    meta = {}
    try:
        if _is_bgcode(percorso_file):
            risultato["formato"] = "bgcode"
            meta = _leggi_bgcode(percorso_file)
        else:
            risultato["formato"] = "gcode"
            meta = _leggi_gcode_testuale(percorso_file)
    except Exception as e:  # file illeggibile: proseguo con le variabili d'ambiente
        risultato["errore"] = f"{type(e).__name__}: {e}"

    # PrusaSlicer esporta la configurazione come variabili d'ambiente SLIC3R_*
    for chiave, env in (("filament_type", "SLIC3R_FILAMENT_TYPE"),
                        ("printer_model", "SLIC3R_PRINTER_MODEL"),
                        ("printer_settings_id", "SLIC3R_PRINTER_SETTINGS_ID"),
                        ("printer_notes", "SLIC3R_PRINTER_NOTES")):
        if not meta.get(chiave) and os.environ.get(env):
            meta[chiave] = os.environ[env]

    grammi = meta.get("filament used [g]") or meta.get("total filament used [g]") or ""
    risultato["grammi_richiesti"] = _somma_grammi(grammi)
    risultato["materiale"] = _primo_materiale(meta.get("filament_type", ""))
    risultato["tempo_stimato"] = (
        meta.get("estimated printing time (normal mode)")
        or meta.get("estimated printing time")
        or ""
    )
    risultato["stampante_rilevata"] = _rileva_stampante(meta)
    risultato["profilo_stampante"] = _profilo_compatto(meta)
    risultato["tipo_rilevato"] = _rileva_tipo(meta)
    return risultato


if __name__ == "__main__":
    import json
    import sys
    if len(sys.argv) < 2:
        print("Uso: python gcode_parser.py <file.gcode|file.bgcode>")
        sys.exit(1)
    print(json.dumps(analizza_file_stampa(sys.argv[1]), indent=2, ensure_ascii=False))
