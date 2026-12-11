"""
magazzino_app.py - Applicazione principale del Magazzino Filamenti.

- Istanza singola tramite server TCP locale su 127.0.0.1:54321
  (messaggi: "SHOW" = mostra finestra, "REFRESH" = ricarica dati dal DB).
- Icona nella System Tray (pystray + Pillow).
- GUI customtkinter a 3 schede.
- Thread di monitoraggio LAN (PrusaLink per la CORE One+, Moonraker per la Voron 2.4)
  con scarico automatico del filamento a fine stampa.

Avvio: python magazzino_app.py [--minimized]
"""

import json
import logging
import os
import queue
import socket
import sys
import threading
import time
from datetime import datetime, timedelta
from tkinter import messagebox

if getattr(sys, "frozen", False):  # eseguibile PyInstaller
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

LOG_PATH = os.path.join(BASE_DIR, "magazzino_app.log")
logging.basicConfig(
    filename=LOG_PATH, level=logging.INFO, encoding="utf-8",
    format="%(asctime)s [%(levelname)s] %(threadName)s: %(message)s",
)
log = logging.getLogger("magazzino")

import customtkinter as ctk  # noqa: E402
import requests  # noqa: E402
from requests.auth import HTTPDigestAuth  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

try:
    import pystray  # noqa: E402
except Exception:  # pystray non disponibile: l'app funziona senza tray
    pystray = None

import database as db  # noqa: E402
import sync_cloud  # noqa: E402
from pannello_conferma import (ICONA_PNG, PannelloConferma, PannelloStampaRilevata,  # noqa: E402
                               imposta_icona_finestra)

APP_HOST, APP_PORT = "127.0.0.1", 54321
POLL_SECONDI = 5.0
HTTP_TIMEOUT = 3.0

COLORE_SFONDO = "#1E1E1E"
COLORE_CARD = "#2A2A2A"
COLORE_CARD_2 = "#333333"
COLORE_ACCENTO = "#FF6B00"
COLORE_ACCENTO_HOVER = "#CC5600"
COLORE_OK = "#2E7D32"
COLORE_KO = "#C62828"
COLORE_TESTO_SEC = "#AAAAAA"

COLORI_RAPIDI = [
    ("Nero", "#111111"), ("Bianco", "#F5F5F5"), ("Grigio", "#808080"), ("Rosso", "#D32F2F"),
    ("Arancione", "#FF6B00"), ("Giallo", "#FBC02D"), ("Verde", "#388E3C"), ("Blu", "#1976D2"),
    ("Viola", "#7B1FA2"), ("Marrone", "#6D4C41"), ("Trasparente", "#CFD8DC"), ("Oro", "#C9A227"),
]

STATI_STAMPA = {"PRINTING", "PAUSED"}


# ===========================================================================
# Utilita'
# ===========================================================================
def ora() -> str:
    return datetime.now().strftime("%H:%M:%S")


def leggi_float(testo) -> float:
    return float(str(testo).strip().replace(",", "."))


def url_base(ip: str) -> str:
    ip = (ip or "").strip().rstrip("/")
    if not ip:
        return ""
    if not ip.startswith(("http://", "https://")):
        ip = "http://" + ip
    return ip


def nome_base(nome: str) -> str:
    """Nome file senza percorso ed estensioni G-code, per confronti tolleranti."""
    n = os.path.basename((nome or "").replace("\\", "/")).lower()
    for est in (".bgcode", ".gcode", ".gco", ".g"):
        if n.endswith(est):
            n = n[: -len(est)]
    return n


def crea_icona(dim: int = 64) -> Image.Image:
    """Icona della bobina (icona.png); se manca, una bobina stilizzata disegnata con Pillow."""
    try:
        return Image.open(ICONA_PNG).convert("RGBA").resize((dim, dim), Image.LANCZOS)
    except Exception:
        pass
    img = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = dim // 16
    d.ellipse((m, m, dim - m, dim - m), fill=COLORE_ACCENTO)
    r1 = dim * 0.30
    c = dim / 2
    d.ellipse((c - r1, c - r1, c + r1, c + r1), fill=COLORE_SFONDO)
    r2 = dim * 0.13
    d.ellipse((c - r2, c - r2, c + r2, c + r2), fill=COLORE_ACCENTO)
    return img


def crea_icona_occhio(barrato: bool = False, dim: int = 64) -> Image.Image:
    """Icona occhio (barrata = password visibile, clic per nasconderla)."""
    img = Image.new("RGBA", (dim, dim), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    colore = "#DDDDDD"
    sp = max(2, dim // 14)
    d.ellipse((dim * 0.06, dim * 0.25, dim * 0.94, dim * 0.75), outline=colore, width=sp)
    r = dim * 0.15
    c = dim / 2
    d.ellipse((c - r, c - r, c + r, c + r), fill=colore)
    if barrato:
        d.line((dim * 0.12, dim * 0.88, dim * 0.88, dim * 0.12), fill=COLORE_ACCENTO, width=sp + 1)
    return img


def crea_icona_ingranaggio(dim: int = 64, colore: str = "#DDDDDD") -> Image.Image:
    """Icona ingranaggio (impostazioni stampante)."""
    import math
    scala = 4  # disegno in grande e riduco: bordi piu' puliti
    g = dim * scala
    img = Image.new("RGBA", (g, g), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = g / 2
    r_est, r_int, denti = g * 0.46, g * 0.34, 8
    punti = []
    for i in range(denti * 4):
        ang = 2 * math.pi * i / (denti * 4) - math.pi / (denti * 4)
        r = r_est if (i % 4) in (1, 2) else r_int
        punti.append((c + r * math.cos(ang), c + r * math.sin(ang)))
    d.polygon(punti, fill=colore)
    d.ellipse((c - g * 0.30, c - g * 0.30, c + g * 0.30, c + g * 0.30), fill=colore)
    d.ellipse((c - g * 0.14, c - g * 0.14, c + g * 0.14, c + g * 0.14), fill=(0, 0, 0, 0))
    return img.resize((dim, dim), Image.LANCZOS)


# ---------------------------------------------------------------------------
# Avvio automatico con Windows (chiave Run dell'utente, nessun permesso di amministratore)
# ---------------------------------------------------------------------------
CHIAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOME_AVVIO = "MagazzinoFilamenti"


def comando_avvio_automatico() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'
    interprete = sys.executable
    pythonw = os.path.join(os.path.dirname(interprete), "pythonw.exe")
    if os.path.exists(pythonw):
        interprete = pythonw
    return f'"{interprete}" "{os.path.join(BASE_DIR, "magazzino_app.py")}" --minimized'


def avvio_automatico_attivo() -> bool:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHIAVE_RUN) as k:
            valore, _ = winreg.QueryValueEx(k, NOME_AVVIO)
        return bool(valore)
    except OSError:
        return False
    except ImportError:
        return False


def imposta_avvio_automatico(attivo: bool) -> None:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHIAVE_RUN, 0, winreg.KEY_SET_VALUE) as k:
        if attivo:
            winreg.SetValueEx(k, NOME_AVVIO, 0, winreg.REG_SZ, comando_avvio_automatico())
        else:
            try:
                winreg.DeleteValue(k, NOME_AVVIO)
            except FileNotFoundError:
                pass


# ===========================================================================
# Client API stampanti
# ===========================================================================
class _FileNonDisponibile(Exception):
    """Il file in stampa non e' ancora scaricabile (PrusaLink risponde 404 durante la stampa)."""


def _stato_vuoto(errore: str = "") -> dict:
    return {"online": False, "stato": "OFFLINE", "nome_file": "", "progress": 0.0,
            "grammi_file": None, "job_id": None, "errore": errore}


class ClientPrusaLink:
    """PrusaLink locale (API v1). Digest auth, con fallback X-Api-Key."""

    MAPPA = {"IDLE": "IDLE", "READY": "IDLE", "PRINTING": "PRINTING", "PAUSED": "PAUSED",
             "FINISHED": "FINISHED", "STOPPED": "STOPPED", "ERROR": "ERROR",
             "BUSY": "BUSY", "ATTENTION": "BUSY"}

    MAX_BYTES_BGCODE = 1024 * 1024        # i metadati .bgcode stanno all'inizio del file
    MAX_BYTES_GCODE = 64 * 1024 * 1024    # nei .gcode testuali sono in coda: serve tutto il file
    RIPROVA_DOWNLOAD_S = 10  # appena avviata la stampa PrusaLink puo' rispondere 404 per qualche secondo

    def __init__(self):
        self.session = requests.Session()
        self._usa_apikey = {}
        self._cache_file = {}  # (base, ref) -> (timestamp, info dict o None)

    def _get(self, st: dict, percorso: str, timeout: float = HTTP_TIMEOUT, **kwargs):
        base = url_base(st["ip_locale"])
        url = base + percorso
        utente = st.get("utente") or "maker"
        segreto = st.get("password_o_apikey") or ""
        if not self._usa_apikey.get(base):
            r = self.session.get(url, auth=HTTPDigestAuth(utente, segreto), timeout=timeout, **kwargs)
            if r.status_code != 401:
                return r
            r.close()
        r = self.session.get(url, headers={"X-Api-Key": segreto}, timeout=timeout, **kwargs)
        if r.status_code != 401:
            self._usa_apikey[base] = True
        return r

    def info_da_file(self, st: dict, ref: str, forza: bool = False):
        """PrusaLink non espone i grammi del file: scarica il G-code dalla stampante (per i .bgcode solo
        l'inizio) e lo analizza con gcode_parser. Risultato in cache per file.

        ATTENZIONE (verificato sulla CORE One+): durante la stampa il firmware risponde 404 al download
        del file in stampa; il file torna scaricabile a stampa conclusa. Dopo un 404 non si riprova piu'
        finche' non viene chiamato con forza=True (lo fa il Monitor a fine stampa)."""
        chiave = (url_base(st["ip_locale"]), ref)
        cache = self._cache_file.get(chiave)
        if cache and not forza:
            info_c, ts, bloccato = cache
            if info_c is not None or bloccato or time.monotonic() - ts < self.RIPROVA_DOWNLOAD_S:
                return info_c
        info, bloccato = None, False
        import tempfile
        from gcode_parser import analizza_file_stampa
        tmp = None
        try:
            r = self._get(st, ref, timeout=15.0, stream=True)
            if r.status_code == 404:
                r.close()
                bloccato = True
                log.info("File %s non scaricabile ora (404, in stampa): grammi letti a fine stampa", ref)
                raise _FileNonDisponibile()
            r.raise_for_status()
            with tempfile.NamedTemporaryFile(suffix=".gcode", delete=False) as fh:
                tmp = fh.name
                letti, limite, binario, coda = 0, self.MAX_BYTES_GCODE, False, b""
                for blocco in r.iter_content(16 * 1024):
                    if letti == 0 and blocco[:4] == b"GCDE":
                        limite, binario = self.MAX_BYTES_BGCODE, True
                    fh.write(blocco)
                    letti += len(blocco)
                    if letti >= limite:
                        break
                    if binario:
                        # PrusaLink e' lento (~20 KB/s): mi fermo appena il blocco metadati di stampa
                        # (che segue quello stampante con filament_type) e' arrivato per intero
                        coda = (coda + blocco)[-32768:]
                        i = coda.find(b"filament used [g]=")
                        if i >= 0 and b"\n" in coda[i:] and len(coda) - i > 512:
                            break
            r.close()
            info = analizza_file_stampa(tmp)
            if not info.get("grammi_richiesti"):
                info = None
            log.info("Metadati letti dal file sulla stampante %s: %s", ref, info)
        except _FileNonDisponibile:
            pass
        except Exception as e:
            log.warning("Download metadati %s fallito: %s", ref, e)
        finally:
            if tmp:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        self._cache_file[chiave] = (info, time.monotonic(), bloccato)
        return info

    def interroga(self, st: dict) -> dict:
        if not st.get("ip_locale"):
            return _stato_vuoto("IP non configurato") | {"stato": "NON CONFIGURATA"}
        try:
            r = self._get(st, "/api/v1/status")
            if r.status_code == 401:
                return _stato_vuoto("Credenziali PrusaLink errate") | {"online": True, "stato": "AUTH ERROR"}
            r.raise_for_status()
            status = r.json()
        except Exception as e:
            return _stato_vuoto(str(e))
        printer = status.get("printer", {}) or {}
        job_s = status.get("job", {}) or {}
        stato = self.MAPPA.get(str(printer.get("state", "")).upper(), "IDLE")
        progress = float(job_s.get("progress") or 0.0) / 100.0
        res = {"online": True, "stato": stato, "nome_file": "", "progress": progress,
               "grammi_file": None, "job_id": job_s.get("id"), "errore": ""}
        if job_s or stato in STATI_STAMPA | {"FINISHED", "STOPPED"}:
            try:
                rj = self._get(st, "/api/v1/job")
                if rj.status_code == 200 and rj.content:
                    job = rj.json()
                    f = job.get("file", {}) or {}
                    res["nome_file"] = f.get("display_name") or f.get("name") or ""
                    res["job_id"] = job.get("id", res["job_id"])
                    if job.get("progress") is not None:
                        res["progress"] = float(job["progress"]) / 100.0
                    meta = f.get("meta", {}) or {}
                    g = meta.get("filament used [g]") or meta.get("filament_used_g")
                    if g is not None:
                        try:
                            res["grammi_file"] = sum(float(x) for x in str(g).split(",") if x.strip())
                        except ValueError:
                            pass
                    # Grammi non forniti da PrusaLink: li legge dal file sulla stampante
                    ref = (f.get("refs", {}) or {}).get("download")
                    if not ref and f.get("name"):
                        ref = (f.get("path") or "/usb").rstrip("/") + "/" + f["name"]
                    res["file_ref"] = ref
                    if res["grammi_file"] is None and ref and stato in STATI_STAMPA:
                        info = self.info_da_file(st, ref)
                        if info:
                            res["grammi_file"] = info["grammi_richiesti"]
            except Exception as e:
                log.debug("Errore /api/v1/job: %s", e)
        return res


class ClientMoonraker:
    """Moonraker (Klipper) - Voron 2.4."""

    MAPPA = {"standby": "IDLE", "printing": "PRINTING", "paused": "PAUSED",
             "complete": "FINISHED", "cancelled": "STOPPED", "error": "ERROR"}

    def __init__(self):
        self.session = requests.Session()
        self._cache_meta = {}

    def _headers(self, st):
        k = st.get("password_o_apikey") or ""
        return {"X-Api-Key": k} if k else {}

    def interroga(self, st: dict) -> dict:
        if not st.get("ip_locale"):
            return _stato_vuoto("IP non configurato") | {"stato": "NON CONFIGURATA"}
        base = url_base(st["ip_locale"])
        try:
            r = self.session.get(base + "/printer/objects/query?print_stats&virtual_sdcard",
                                 headers=self._headers(st), timeout=HTTP_TIMEOUT)
            r.raise_for_status()
            stato_obj = r.json().get("result", {}).get("status", {})
        except Exception as e:
            return _stato_vuoto(str(e))
        ps = stato_obj.get("print_stats", {}) or {}
        vsd = stato_obj.get("virtual_sdcard", {}) or {}
        filename = ps.get("filename") or ""
        res = {"online": True, "stato": self.MAPPA.get(str(ps.get("state", "")).lower(), "IDLE"),
               "nome_file": filename, "progress": float(vsd.get("progress") or 0.0),
               "grammi_file": None, "job_id": filename or None, "errore": ""}
        if filename:
            if filename not in self._cache_meta:
                try:
                    rm = self.session.get(base + "/server/files/metadata", params={"filename": filename},
                                          headers=self._headers(st), timeout=HTTP_TIMEOUT)
                    if rm.status_code == 200:
                        self._cache_meta[filename] = rm.json().get("result", {}).get("filament_weight_total")
                except Exception as e:
                    log.debug("Errore metadata Moonraker: %s", e)
            res["grammi_file"] = self._cache_meta.get(filename)
        return res

    def storico(self, st: dict, limite: int = 50):
        """Storico lavori di Moonraker (/server/history/list), dal piu' recente. None se non disponibile."""
        if not st.get("ip_locale"):
            return None
        try:
            r = self.session.get(url_base(st["ip_locale"]) + "/server/history/list",
                                 params={"limit": limite, "order": "desc"},
                                 headers=self._headers(st), timeout=HTTP_TIMEOUT)
            r.raise_for_status()
            return r.json().get("result", {}).get("jobs", []) or []
        except Exception as e:
            log.debug("Errore storico Moonraker: %s", e)
            return None


# Stati finali di un lavoro nello storico Moonraker
MR_STATI_FINALI = {"completed", "cancelled", "error", "klippy_shutdown", "klippy_disconnect",
                   "interrupted", "server_exit"}
DENSITA_G_CM3 = {"PLA": 1.24, "PETG": 1.27, "ASA": 1.07, "ABS": 1.04, "PA12": 1.01, "PC": 1.20,
                 "TPU": 1.21}


def grammi_da_storico_moonraker(lavoro: dict, materiale: str = "") -> tuple:
    """(grammi consumati, percentuale, nota) di un lavoro dello storico Moonraker.
    Usa i millimetri realmente estrusi (filament_used) rapportati al peso totale del file."""
    meta = lavoro.get("metadata") or {}
    peso_tot = meta.get("filament_weight_total")
    mm_tot = meta.get("filament_total")
    mm_usati = float(lavoro.get("filament_used") or 0.0)
    completato = lavoro.get("status") == "completed"
    nota = ""
    if peso_tot and mm_tot:
        frazione = 1.0 if completato else max(0.0, min(1.0, mm_usati / float(mm_tot)))
        grammi = float(peso_tot) * frazione
    else:
        # peso del file sconosciuto: stima dai mm estrusi (filamento 1.75 mm)
        dens = DENSITA_G_CM3.get((materiale or "").upper(), 1.24)
        grammi = mm_usati * 3.14159265 * (0.175 / 2) ** 2 / 10.0 * dens
        frazione = 1.0 if completato else 0.0
        nota = " | grammi stimati dai mm estrusi (peso del file non disponibile)"
    return round(grammi, 2), round(frazione * 100.0, 1), nota


# ===========================================================================
# Thread di monitoraggio
# ===========================================================================
class Monitor(threading.Thread):
    def __init__(self, coda: "queue.Queue"):
        super().__init__(name="Monitor", daemon=True)
        self.coda = coda
        self.stop_event = threading.Event()
        self.lock = threading.Lock()
        self.client = {"PRUSALINK": ClientPrusaLink(), "MOONRAKER": ClientMoonraker()}
        self.jobs = {}  # stampante_id -> dict job attivo
        self._recuperi_visti = set()  # job_ref gia' valutati per il recupero (PrusaLink)
        self._ultimo_sync = {}  # stampante_id -> monotonic dell'ultima lettura storico (Moonraker)

    SYNC_STORICO_S = 60  # lettura dello storico Moonraker al massimo ogni minuto

    # -- comunicazione verso la GUI ----------------------------------------
    def log(self, msg: str):
        log.info(msg)
        self.coda.put(("log", msg))

    def ferma(self):
        self.stop_event.set()

    def interroga(self, st: dict) -> dict:
        client = self.client.get(st.get("tipo_api"))
        return client.interroga(st) if client else _stato_vuoto("tipo_api sconosciuto")

    def cambia_bobina_job(self, stampante_id: str, bobina_id):
        with self.lock:
            job = self.jobs.get(stampante_id)
            if job and not job["gia_scaricato"]:
                job["bobina_id"] = bobina_id
                if job.get("prenotazione_id"):
                    with db.connessione() as conn:
                        conn.execute("UPDATE stampe_prenotate SET bobina_id = ? WHERE id = ?",
                                     (bobina_id, job["prenotazione_id"]))
                self.log(f"[{stampante_id}] Bobina del job in corso aggiornata manualmente")

    def dimentica_stampante(self, stampante_id: str):
        """Stampante eliminata: scarta il job in memoria (lo storico gia' registrato resta)."""
        with self.lock:
            self.jobs.pop(stampante_id, None)
            self._ultimo_sync.pop(stampante_id, None)

    def dimentica_cache(self, _stampante_id: str = None):
        """IP o credenziali cambiate: riprova da capo l'autenticazione PrusaLink."""
        with self.lock:
            self.client["PRUSALINK"]._usa_apikey.clear()

    # -- ciclo ------------------------------------------------------------------
    def run(self):
        while not self.stop_event.is_set():
            inizio = time.monotonic()
            try:
                for st in db.get_stampanti():
                    if self.stop_event.is_set():
                        break
                    try:
                        stato = self.interroga(st)
                        with self.lock:
                            self._gestisci(st, stato)
                            if stato["online"] and st.get("tipo_api") == "MOONRAKER":
                                self._sincronizza_storico_moonraker(st)
                            job = self.jobs.get(st["id"])
                            stato["grammi_previsti"] = job["grammi_previsti"] if job else None
                            stato["job_attivo"] = bool(job and not job["gia_scaricato"])
                        self.coda.put(("stato", st["id"], stato))
                    except Exception:
                        log.exception("Errore monitor %s", st.get("id"))
            except Exception:
                log.exception("Errore lettura stampanti dal DB")
            self.stop_event.wait(max(0.5, POLL_SECONDI - (time.monotonic() - inizio)))

    # -- ciclo di vita stampa ---------------------------------------------------
    def _gestisci(self, st: dict, s: dict):
        sid = st["id"]
        if not s["online"]:
            return  # offline: non si deduce nulla, il job resta in memoria
        stato = s["stato"]
        job = self.jobs.get(sid)

        if stato in STATI_STAMPA:
            if job and not job["gia_scaricato"] and not self._stesso_job(job, s):
                # E' partito un altro lavoro senza che vedessimo la fine del precedente
                fine = "FINISHED" if job["max_progress"] >= 0.99 else "STOPPED"
                self._chiudi_job(st, job, fine, forzata=True)
                job = None
            if job is None or job["gia_scaricato"]:
                job = self._nuovo_job(st, s)
                self.jobs[sid] = job
            job["max_progress"] = max(job["max_progress"], s["progress"])
            job["in_stampa_visto"] = True
            if s.get("file_ref") and not job.get("file_ref"):
                job["file_ref"] = s["file_ref"]
            if not job["grammi_previsti"] and s.get("grammi_file"):
                job["grammi_previsti"] = float(s["grammi_file"])
                self.log(f"[{st['nome']}] Grammi previsti letti dal file sulla stampante: "
                         f"{job['grammi_previsti']:.1f} g")
            return

        if job is None or job["gia_scaricato"]:
            if job is not None and stato == "IDLE":
                del self.jobs[sid]  # job concluso e stampante tornata libera
            elif stato in ("FINISHED", "STOPPED", "ERROR") and st.get("tipo_api") == "PRUSALINK":
                self._recupera_job_concluso(st, s, job)
            return

        if stato in ("FINISHED", "STOPPED", "ERROR"):
            job["max_progress"] = max(job["max_progress"], s["progress"])
            self._chiudi_job(st, job, stato)
        elif stato == "IDLE" and job["in_stampa_visto"]:
            self._chiudi_job(st, job, "FINISHED" if job["max_progress"] >= 0.99 else "STOPPED")
        # BUSY / ATTENTION: nessuna transizione

    @staticmethod
    def _stesso_job(job: dict, s: dict) -> bool:
        if job.get("job_id") is not None and s.get("job_id") is not None:
            return str(job["job_id"]) == str(s["job_id"])
        return nome_base(job["nome_file"]) == nome_base(s["nome_file"]) or not s["nome_file"]

    @staticmethod
    def _job_ref_prusalink(s: dict):
        """Identificativo univoco di un lavoro PrusaLink: id del job + nome file."""
        if s.get("job_id") is None or not s.get("nome_file"):
            return None
        return f"PL:{s['job_id']}:{nome_base(s['nome_file'])}"

    def _recupera_job_concluso(self, st: dict, s: dict, job_precedente):
        """La CORE One+ mostra un lavoro concluso (FINISHED/STOPPED) che il monitor non ha visto
        stampare: stampa avviata e finita ad app chiusa o PC spento. Lo scarica una sola volta."""
        ref = self._job_ref_prusalink(s)
        if ref is None or ref in self._recuperi_visti:
            return
        self._recuperi_visti.add(ref)
        if job_precedente is not None and job_precedente.get("job_ref") == ref:
            return  # e' il lavoro appena chiuso dal monitoraggio live
        if db.job_registrato(st["id"], ref):
            return
        if db.scarico_recente(st["nome"], s["nome_file"]):
            # registrato prima che esistesse job_registrati: lo segno e non lo riconto
            db.segna_job_registrato(st["id"], ref)
            return
        self.log(f"[{st['nome']}] Trovata stampa conclusa mentre l'app era chiusa: {s['nome_file']} "
                 f"({s['stato']}, {s['progress'] * 100:.0f}%)")
        job = self._nuovo_job(st, s, recupero=True)
        if s["stato"] == "FINISHED":
            job["max_progress"] = 1.0
        self.jobs[st["id"]] = job
        self._chiudi_job(st, job, s["stato"])  # se servono i grammi dal file riprova nei cicli successivi

    def _nuovo_job(self, st: dict, s: dict, recupero: bool = False) -> dict:
        sid = st["id"]
        nome = s.get("nome_file") or ""
        pren = None
        # 1) prenotazione gia' IN_CORSO per lo stesso file (app riavviata durante la stampa)
        for p in db.get_prenotazioni(sid, "IN_CORSO"):
            if nome and nome_base(p["nome_file"]) == nome_base(nome):
                pren = p
                break
        # 2) prenotazione IN_ATTESA: preferisce quella con lo stesso nome file, altrimenti
        #    la piu' recente purche' creata negli ultimi 30 minuti
        if pren is None:
            attese = db.get_prenotazioni(sid, "IN_ATTESA")
            pren = next((p for p in attese if nome and nome_base(p["nome_file"]) == nome_base(nome)), None)
            if pren is None and attese and not recupero:
                limite = (datetime.now() - timedelta(minutes=db.MINUTI_VALIDITA_PRENOTAZIONE)).isoformat(
                    timespec="seconds")
                if (attese[0]["timestamp"] or "") >= limite:
                    pren = attese[0]
        if pren is not None:
            db.aggiorna_stato_prenotazione(pren["id"], "IN_CORSO")
            job = {"nome_file": nome or pren["nome_file"], "bobina_id": pren["bobina_id"],
                   "grammi_previsti": float(pren["grammi_previsti"] or 0.0),
                   "prenotazione_id": pren["id"]}
            origine = f"prenotazione #{pren['id']}"
        else:
            job = {"nome_file": nome, "bobina_id": st.get("bobina_attiva_id"),
                   "grammi_previsti": float(s.get("grammi_file") or 0.0), "prenotazione_id": None}
            origine = ("bobina da confermare" if recupero
                       else "avvio dal display: a fine stampa ti chiedero' la bobina usata")
        job.update({"job_id": s.get("job_id"), "max_progress": float(s.get("progress") or 0.0),
                    "gia_scaricato": False, "in_stampa_visto": not recupero, "file_ref": s.get("file_ref"),
                    "tentativi_grammi": 0, "recupero": recupero,
                    "job_ref": self._job_ref_prusalink(s) if st.get("tipo_api") == "PRUSALINK" else None})
        b = db.get_bobina(job["bobina_id"])
        num = f"#{b['numero_bobina']:02d}" if b else "nessuna"
        if recupero:
            self.log(f"[{st['nome']}] Recupero {job['nome_file']}: bobina {num} ({origine})")
            self.coda.put(("db_changed",))
            return job
        self.log(f"[{st['nome']}] Stampa avviata: {job['nome_file']} — {job['grammi_previsti']:.1f} g, "
                 f"bobina {num} ({origine})")
        if not job["grammi_previsti"]:
            if job["file_ref"]:
                self.log(f"[{st['nome']}] Grammi non ancora disponibili (la stampante blocca il file in "
                         f"stampa): verranno letti dal file a fine stampa")
            else:
                self.log(f"[{st['nome']}] ATTENZIONE: grammi previsti sconosciuti, lo scarico sara' 0 g")
        self.coda.put(("db_changed",))
        self.coda.put(("stampa_avviata", sid))  # porta in primo piano la finestra
        return job

    TENTATIVI_GRAMMI_FINE = 6  # ~30 s di attesa che la stampante renda di nuovo scaricabile il file

    def _recupera_grammi_fine_stampa(self, st: dict, job: dict) -> bool:
        """Grammi ignoti: a stampa conclusa il file torna scaricabile da PrusaLink. True se recuperati."""
        client = self.client.get(st.get("tipo_api"))
        ref = job.get("file_ref")
        if not ref or not hasattr(client, "info_da_file"):
            return False
        info = client.info_da_file(st, ref, forza=True)
        if info and info.get("grammi_richiesti"):
            job["grammi_previsti"] = float(info["grammi_richiesti"])
            self.log(f"[{st['nome']}] Grammi letti dal file a fine stampa: {job['grammi_previsti']:.2f} g")
            return True
        return False

    def _chiudi_job(self, st: dict, job: dict, stato_finale: str, forzata: bool = False):
        if job["gia_scaricato"]:
            return
        if not job["grammi_previsti"] and not self._recupera_grammi_fine_stampa(st, job):
            job["tentativi_grammi"] = job.get("tentativi_grammi", 0) + 1
            if job.get("file_ref") and not forzata and job["tentativi_grammi"] < self.TENTATIVI_GRAMMI_FINE:
                return  # riprova al prossimo ciclo (lo stato finale resta visibile per un po')
            self.log(f"[{st['nome']}] Grammi non recuperabili dal file: registro 0 g (usa Rettifica nello storico)")
        job["gia_scaricato"] = True
        grammi_tot = float(job["grammi_previsti"] or 0.0)
        maxp = min(1.0, max(0.0, job["max_progress"]))
        if stato_finale == "FINISHED":
            grammi, perc, esito = grammi_tot, 100.0, "COMPLETATA"
        else:
            grammi = round(grammi_tot * maxp, 1)
            if maxp > 0.01:
                grammi = max(grammi, 0.5)
            perc, esito = round(maxp * 100.0, 1), "INTERROTTA"
        note = f"Stato finale stampante: {stato_finale}"
        if job.get("recupero"):
            note += " | recuperata: stampa conclusa ad app chiusa"
        fine_mr = None
        if st.get("tipo_api") == "MOONRAKER" and not job.get("job_ref"):
            lavoro = self._lavoro_storico_moonraker(st, job["nome_file"])
            if lavoro:
                job["job_ref"] = f"MR:{lavoro.get('job_id')}"
                fine_mr = lavoro.get("end_time")
        if job.get("prenotazione_id") is None:
            # Stampa non partita dal pannello di PrusaSlicer: la bobina la sceglie l'utente
            origine = "a PC spento / app chiusa" if job.get("recupero") else "dal display della stampante"
            ok = self._accoda_da_confermare(st, job["nome_file"], grammi, perc, esito, note,
                                            job["bobina_id"], job.get("job_ref"), origine)
            if ok is None:
                job["gia_scaricato"] = False  # errore DB: riprova al prossimo ciclo
                return
            if st.get("tipo_api") == "MOONRAKER":
                db.set_sync_storico(st["id"], float(fine_mr or time.time()))
            return
        if job["bobina_id"] is None:
            note += " | nessuna bobina associata, magazzino non scalato"
        try:
            sid = db.registra_scarico(st["nome"], job["nome_file"], job["bobina_id"], grammi, perc, esito,
                                      note, job.get("prenotazione_id"), stampante_id=st["id"],
                                      job_ref=job.get("job_ref"))
        except Exception:
            job["gia_scaricato"] = False  # riprova al prossimo ciclo
            log.exception("Errore registrazione scarico")
            return
        if st.get("tipo_api") == "MOONRAKER":
            # lo storico Moonraker fino a questo lavoro e' gia' gestito dal monitoraggio live
            db.set_sync_storico(st["id"], float(fine_mr or time.time()))
        if sid is None:
            log.info("Lavoro %s gia' registrato, nessuno scarico ripetuto", job.get("job_ref"))
            return
        b = db.get_bobina(job["bobina_id"])
        msg = f"[{st['nome']}] Stampa {esito}: {job['nome_file']} ({perc:.1f}%) — "
        if b:
            msg += (f"scalati {grammi:.1f} g dalla bobina #{b['numero_bobina']:02d}, "
                    f"residuo {b['peso_residuo_g']:.1f} g")
        else:
            msg += f"{grammi:.1f} g registrati, nessuna bobina associata (magazzino non scalato)"
        self.log(msg)
        self.coda.put(("notifica", f"Stampa {esito.lower()}", msg))
        self.coda.put(("db_changed",))

    def _accoda_da_confermare(self, st: dict, nome: str, grammi: float, perc: float, esito: str, note: str,
                              bobina_proposta, job_ref, origine: str, materiale: str = ""):
        """Mette la stampa in attesa della scelta della bobina (pagina "Stampa rilevata").
        Restituisce True se accodata, False se era gia' registrata, None in caso di errore."""
        try:
            pid = db.crea_stampa_da_confermare(st["id"], st["nome"], nome, grammi, perc, esito, note,
                                               materiale, bobina_proposta, job_ref)
        except Exception:
            log.exception("Errore accodamento stampa da confermare")
            return None
        if pid is None:
            log.info("Lavoro %s gia' registrato, non riaccodato", job_ref)
            return False
        msg = (f"[{st['nome']}] Stampa rilevata {origine}: {nome} — {esito} {perc:.0f}%, {grammi:.1f} g. "
               f"Scegli la bobina usata per scalare il magazzino")
        self.log(msg)
        self.coda.put(("notifica", "Stampa rilevata", msg))
        self.coda.put(("stampa_rilevata",))
        return True

    # -- storico Moonraker: stampe fatte ad app chiusa / PC spento ------------------
    def _lavoro_storico_moonraker(self, st: dict, nome_file: str):
        """Il lavoro concluso piu' recente dello storico Moonraker per questo file."""
        lavori = self.client["MOONRAKER"].storico(st, limite=10) or []
        for lav in lavori:
            if lav.get("status") in MR_STATI_FINALI and nome_base(lav.get("filename")) == nome_base(nome_file):
                return lav
        return None

    def _sincronizza_storico_moonraker(self, st: dict):
        sid = st["id"]
        adesso = time.monotonic()
        if adesso - self._ultimo_sync.get(sid, -1e9) < self.SYNC_STORICO_S:
            return
        self._ultimo_sync[sid] = adesso
        lavori = self.client["MOONRAKER"].storico(st)
        if lavori is None:
            return
        finali = sorted((l for l in lavori if l.get("status") in MR_STATI_FINALI and l.get("end_time")),
                        key=lambda l: float(l["end_time"]))
        soglia = db.get_sync_storico(sid)
        if soglia is None:
            # primo collegamento: non importa le stampe passate, parte da qui
            soglia = float(finali[-1]["end_time"]) if finali else 0.0
            db.set_sync_storico(sid, soglia)
            self.log(f"[{st['nome']}] Storico stampe collegato: da ora verranno recuperate anche le stampe "
                     f"fatte ad app chiusa")
            return
        job_live = self.jobs.get(sid)
        for lav in finali:
            fine = float(lav["end_time"])
            if fine <= soglia:
                continue
            nome = lav.get("filename") or ""
            if job_live and not job_live["gia_scaricato"] and nome_base(job_live["nome_file"]) == nome_base(nome):
                break  # lo sta chiudendo il monitoraggio live
            ref = f"MR:{lav.get('job_id')}"
            if not db.job_registrato(sid, ref):
                self._registra_lavoro_storico(st, lav, ref)
            db.set_sync_storico(sid, fine)

    def _registra_lavoro_storico(self, st: dict, lav: dict, ref: str):
        sid = st["id"]
        nome = lav.get("filename") or ""
        # bobina: prenotazione dello stesso file, altrimenti la bobina montata
        pren = None
        for stato in ("IN_CORSO", "IN_ATTESA"):
            pren = next((p for p in db.get_prenotazioni(sid, stato)
                         if nome_base(p["nome_file"]) == nome_base(nome)), None)
            if pren:
                break
        bobina_id = pren["bobina_id"] if pren else st.get("bobina_attiva_id")
        b = db.get_bobina(bobina_id)
        grammi, perc, nota = grammi_da_storico_moonraker(lav, b["materiale"] if b else "")
        completata = lav.get("status") == "completed"
        esito = "COMPLETATA" if completata else "INTERROTTA"
        if not completata and perc > 1.0:
            grammi = max(grammi, 0.5)
        quando = datetime.fromtimestamp(float(lav["end_time"])).strftime("%d/%m %H:%M")
        note = f"Recuperata dallo storico stampante (fine {quando}, stato {lav.get('status')}){nota}"
        if pren is None:
            self._accoda_da_confermare(st, nome, grammi, perc, esito, note, bobina_id, ref,
                                       f"a PC spento / app chiusa (fine {quando})",
                                       (lav.get("metadata") or {}).get("filament_type") or "")
            return
        if bobina_id is None:
            note += " | nessuna bobina associata, magazzino non scalato"
        try:
            sid_storico = db.registra_scarico(st["nome"], nome, bobina_id, grammi, perc, esito, note,
                                              pren["id"] if pren else None, stampante_id=sid, job_ref=ref)
        except Exception:
            log.exception("Errore registrazione lavoro dallo storico")
            return
        if sid_storico is None:
            return
        b = db.get_bobina(bobina_id)
        msg = (f"[{st['nome']}] Recuperata stampa fatta ad app chiusa ({quando}): {nome} — {esito} "
               f"{perc:.0f}%, ")
        msg += (f"scalati {grammi:.1f} g dalla bobina #{b['numero_bobina']:02d}" if b
                else f"{grammi:.1f} g, nessuna bobina associata")
        self.log(msg)
        self.coda.put(("notifica", "Stampa recuperata", msg))
        self.coda.put(("db_changed",))


# ===========================================================================
# Server istanza singola
# ===========================================================================
def crea_socket_server():
    """Restituisce il socket in ascolto, oppure None se la porta e' gia' occupata."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    try:
        s.bind((APP_HOST, APP_PORT))
        s.listen(5)
        return s
    except OSError:
        s.close()
        return None


def invia_a_istanza(messaggio: bytes = b"SHOW") -> bool:
    try:
        with socket.create_connection((APP_HOST, APP_PORT), timeout=2.0) as c:
            c.sendall(messaggio)
        return True
    except OSError:
        return False


def server_loop(srv: socket.socket, coda: "queue.Queue"):
    while True:
        try:
            conn, _ = srv.accept()
        except OSError:
            break  # socket chiuso in uscita
        grezzo = b""
        try:
            conn.settimeout(2.0)
            while b"\n" not in grezzo and len(grezzo) < 1_000_000:
                pezzo = conn.recv(65536)
                if not pezzo:
                    break
                grezzo += pezzo
        except OSError:
            pass
        testo = grezzo.decode("utf-8", errors="ignore").strip()
        if testo.upper().startswith("CONFERMA "):
            # Richiesta da PrusaSlicer: la connessione resta aperta finche' l'utente non sceglie;
            # la risposta (OK/ANNULLA/SALTA) viene scritta dalla GUI.
            try:
                info = json.loads(testo[len("CONFERMA "):])
                conn.settimeout(None)
                coda.put(("conferma", info, conn))
                continue
            except ValueError:
                log.warning("Richiesta CONFERMA non valida")
        try:
            conn.close()
        except OSError:
            pass
        dati = testo.upper()
        if dati.startswith("SHOW_LIVE"):
            # dal popup dopo "Conferma e Invia": dati aggiornati + finestra sulla scheda Live
            coda.put(("db_changed",))
            coda.put(("stampa_avviata", None))
        elif dati.startswith("SHOW"):
            coda.put(("show",))
        elif dati.startswith("REFRESH"):
            coda.put(("db_changed",))


# ===========================================================================
# Dialog
# ===========================================================================
class DialogNuovaBobina(ctk.CTkToplevel):
    def __init__(self, master, on_salvata):
        super().__init__(master, fg_color=COLORE_SFONDO)
        self.on_salvata = on_salvata
        self.title("Nuova Bobina")
        imposta_icona_finestra(self)
        self.geometry("520x700")
        self.resizable(False, True)
        self.transient(master)
        self.after(100, self._modale)

        rie = db.get_riepilogo_numeri()
        cont = ctk.CTkScrollableFrame(self, fg_color=COLORE_SFONDO)
        cont.pack(fill="both", expand=True, padx=12, pady=12)
        cont.grid_columnconfigure(1, weight=1)

        r = 0
        ctk.CTkLabel(cont, text="Nuova bobina", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=COLORE_ACCENTO).grid(row=r, column=0, columnspan=2, sticky="w", pady=(0, 6))
        r += 1
        occ = ", ".join(f"#{n:02d}" for n in rie["occupati"]) or "nessuno"
        lib = ", ".join(f"#{n:02d}" for n in rie["liberi"])
        ctk.CTkLabel(cont, text=f"Numeri occupati: {occ}\nNumeri liberi: {lib}", justify="left",
                     wraplength=460, text_color=COLORE_TESTO_SEC).grid(row=r, column=0, columnspan=2,
                                                                       sticky="w", pady=(0, 8))
        r += 1

        self.campi = {}

        def campo(etichetta, chiave, valore=""):
            nonlocal r
            ctk.CTkLabel(cont, text=etichetta).grid(row=r, column=0, sticky="w", pady=4, padx=(0, 10))
            e = ctk.CTkEntry(cont)
            e.insert(0, str(valore))
            e.grid(row=r, column=1, sticky="ew", pady=4)
            self.campi[chiave] = e
            r += 1
            return e

        campo("Numero bobina", "numero", db.get_primo_numero_libero())
        campo("Marca", "marca", "")
        ctk.CTkLabel(cont, text="Materiale").grid(row=r, column=0, sticky="w", pady=4)
        self.var_mat = ctk.StringVar(value="PLA")
        ctk.CTkOptionMenu(cont, values=db.MATERIALI, variable=self.var_mat, fg_color=COLORE_CARD,
                          button_color=COLORE_ACCENTO, button_hover_color=COLORE_ACCENTO_HOVER
                          ).grid(row=r, column=1, sticky="ew", pady=4)
        r += 1
        campo("Nome colore", "colore_nome", "")

        ctk.CTkLabel(cont, text="Colori rapidi").grid(row=r, column=0, sticky="nw", pady=4)
        griglia = ctk.CTkFrame(cont, fg_color="transparent")
        griglia.grid(row=r, column=1, sticky="w", pady=4)
        for i, (nome, hx) in enumerate(COLORI_RAPIDI):
            ctk.CTkButton(griglia, text="", width=30, height=30, corner_radius=15, fg_color=hx,
                          hover_color=hx, border_width=2, border_color="#555555",
                          command=lambda n=nome, h=hx: self._colore_rapido(n, h)
                          ).grid(row=i // 6, column=i % 6, padx=3, pady=3)
        r += 1
        e_hex = campo("Colore HEX", "colore_hex", "#FF6B00")
        e_hex.bind("<KeyRelease>", lambda _e: self._aggiorna_anteprima())
        self.anteprima = ctk.CTkFrame(cont, height=24, corner_radius=6, fg_color="#FF6B00")
        self.anteprima.grid(row=r, column=1, sticky="ew", pady=(0, 6))
        r += 1
        campo("Peso netto iniziale (g)", "netto", "1000")
        campo("Tara bobina vuota (g)", "tara", "200")
        campo("Peso residuo (g)\n(vuoto = netto)", "residuo", "")
        campo("Costo (EUR)", "costo", "0")
        campo("Ultima essiccazione\n(AAAA-MM-GG)", "essiccazione", "")

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=12, pady=(0, 12))
        ctk.CTkButton(bar, text="Salva bobina", fg_color=COLORE_ACCENTO, hover_color=COLORE_ACCENTO_HOVER,
                      command=self._salva).pack(side="right")
        ctk.CTkButton(bar, text="Annulla", fg_color="#3A3A3A", hover_color="#4A4A4A",
                      command=self.destroy).pack(side="right", padx=8)

    def _modale(self):
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
        except Exception:
            pass

    def _colore_rapido(self, nome, hx):
        e = self.campi["colore_nome"]
        if not e.get().strip() or e.get().strip() in [n for n, _ in COLORI_RAPIDI]:
            e.delete(0, "end")
            e.insert(0, nome)
        self.campi["colore_hex"].delete(0, "end")
        self.campi["colore_hex"].insert(0, hx)
        self._aggiorna_anteprima()

    def _hex_valido(self):
        h = self.campi["colore_hex"].get().strip()
        if not h.startswith("#"):
            h = "#" + h
        if len(h) == 7:
            try:
                int(h[1:], 16)
                return h.upper()
            except ValueError:
                pass
        return None

    def _aggiorna_anteprima(self):
        h = self._hex_valido()
        if h:
            self.anteprima.configure(fg_color=h)

    def _salva(self):
        try:
            numero = int(self.campi["numero"].get().strip().lstrip("#"))
            netto = leggi_float(self.campi["netto"].get() or 1000)
            tara = leggi_float(self.campi["tara"].get() or 200)
            residuo_txt = self.campi["residuo"].get().strip()
            residuo = leggi_float(residuo_txt) if residuo_txt else netto
            costo = leggi_float(self.campi["costo"].get() or 0)
        except ValueError:
            messagebox.showerror("Dati non validi", "Controlla i campi numerici.", parent=self)
            return
        hx = self._hex_valido()
        if not hx:
            messagebox.showerror("Colore non valido", "Inserisci un colore HEX tipo #FF6B00.", parent=self)
            return
        try:
            db.aggiungi_bobina(
                numero, self.campi["marca"].get().strip(), self.var_mat.get(),
                self.campi["colore_nome"].get().strip(), hx, netto, tara, residuo, costo,
                self.campi["essiccazione"].get().strip(),
            )
        except ValueError as e:
            messagebox.showerror("Errore", str(e), parent=self)
            return
        self.destroy()
        self.on_salvata()


class DialogStampante(ctk.CTkToplevel):
    """Aggiunta o modifica di una stampante: nome, tipo (Prusa/Klipper), IP e credenziali.
    on_fatto(azione, stampante_id) con azione "AGGIUNTA", "MODIFICATA" o "ELIMINATA"."""

    def __init__(self, master, on_fatto, stampante: dict = None):
        super().__init__(master, fg_color=COLORE_SFONDO)
        self.on_fatto = on_fatto
        self.st = stampante
        self._esiti = queue.Queue()
        self.title("Impostazioni stampante" if stampante else "Aggiungi stampante")
        imposta_icona_finestra(self)
        self.geometry("520x470")
        self.resizable(False, False)
        self.transient(master)
        self.after(100, self._modale)

        f = ctk.CTkFrame(self, fg_color=COLORE_SFONDO)
        f.pack(fill="both", expand=True, padx=16, pady=12)
        f.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(f, text=self.title(), font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=COLORE_ACCENTO).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))

        ctk.CTkLabel(f, text="Nome").grid(row=1, column=0, sticky="w", pady=5, padx=(0, 10))
        self.ent_nome = ctk.CTkEntry(f, placeholder_text="es. Prusa CORE One+, Voron 2.4")
        self.ent_nome.grid(row=1, column=1, columnspan=2, sticky="ew", pady=5)

        ctk.CTkLabel(f, text="Tipo").grid(row=2, column=0, sticky="w", pady=5, padx=(0, 10))
        self.nomi_tipo = {v: k for k, v in db.TIPI_STAMPANTE.items()}
        tipo = (stampante or {}).get("tipo_api") or "PRUSALINK"
        self.var_tipo = ctk.StringVar(value=db.TIPI_STAMPANTE[tipo])
        ctk.CTkSegmentedButton(f, values=list(db.TIPI_STAMPANTE.values()), variable=self.var_tipo,
                               command=lambda _v: self._aggiorna_tipo(), selected_color=COLORE_ACCENTO,
                               selected_hover_color=COLORE_ACCENTO_HOVER, height=32
                               ).grid(row=2, column=1, columnspan=2, sticky="ew", pady=5)

        ctk.CTkLabel(f, text="IP locale").grid(row=3, column=0, sticky="w", pady=5, padx=(0, 10))
        self.ent_ip = ctk.CTkEntry(f, placeholder_text="es. 192.168.1.50")
        self.ent_ip.grid(row=3, column=1, columnspan=2, sticky="ew", pady=5)

        self.lbl_utente = ctk.CTkLabel(f, text="Utente")
        self.lbl_utente.grid(row=4, column=0, sticky="w", pady=5, padx=(0, 10))
        self.ent_utente = ctk.CTkEntry(f)
        self.ent_utente.grid(row=4, column=1, columnspan=2, sticky="ew", pady=5)

        self.lbl_pwd = ctk.CTkLabel(f, text="Password / API key")
        self.lbl_pwd.grid(row=5, column=0, sticky="w", pady=5, padx=(0, 10))
        self.ent_pwd = ctk.CTkEntry(f, show="*")
        self.ent_pwd.grid(row=5, column=1, sticky="ew", pady=5, padx=(0, 4))
        MagazzinoApp._pulsante_occhio(f, self.ent_pwd).grid(row=5, column=2, pady=5)

        self.lbl_aiuto = ctk.CTkLabel(f, text="", text_color=COLORE_TESTO_SEC, justify="left",
                                      wraplength=470, anchor="w")
        self.lbl_aiuto.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        self.lbl_test = ctk.CTkLabel(f, text="", justify="left", wraplength=470, anchor="w")
        self.lbl_test.grid(row=7, column=0, columnspan=3, sticky="ew", pady=(6, 0))

        if stampante:
            self.ent_nome.insert(0, stampante.get("nome") or "")
            self.ent_ip.insert(0, stampante.get("ip_locale") or "")
            self.ent_utente.insert(0, stampante.get("utente") or "")
            self.ent_pwd.insert(0, stampante.get("password_o_apikey") or "")
        else:
            self.ent_utente.insert(0, "maker")
        self._aggiorna_tipo()

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=16, pady=(0, 14))
        ctk.CTkButton(bar, text="Salva", width=100, fg_color=COLORE_ACCENTO, hover_color=COLORE_ACCENTO_HOVER,
                      command=self._salva).pack(side="right")
        ctk.CTkButton(bar, text="Annulla", width=90, fg_color="#3A3A3A", hover_color="#4A4A4A",
                      command=self.destroy).pack(side="right", padx=8)
        ctk.CTkButton(bar, text="Testa connessione", width=140, fg_color=COLORE_CARD_2, hover_color="#444444",
                      command=self._testa).pack(side="right")
        if stampante:
            ctk.CTkButton(bar, text="Elimina", width=80, fg_color="#5A1E1E", hover_color=COLORE_KO,
                          command=self._elimina).pack(side="left")

    def _modale(self):
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
        except Exception:
            pass

    def _tipo(self) -> str:
        return self.nomi_tipo.get(self.var_tipo.get(), "PRUSALINK")

    def _aggiorna_tipo(self):
        if self._tipo() == "PRUSALINK":
            self.lbl_utente.grid()
            self.ent_utente.grid()
            self.lbl_pwd.configure(text="Password / API key")
            self.lbl_aiuto.configure(text="PrusaLink: utente e password si leggono sul display della stampante "
                                          "in Impostazioni → Rete → PrusaLink (utente predefinito: maker).")
        else:
            self.lbl_utente.grid_remove()
            self.ent_utente.grid_remove()
            self.lbl_pwd.configure(text="API key (opzionale)")
            self.lbl_aiuto.configure(text="Klipper/Moonraker: basta l'IP (o IP:porta se Moonraker non e' "
                                          "sulla porta 80). L'API key serve solo se Moonraker la richiede.")

    def _valori(self) -> dict:
        tipo = self._tipo()
        return {"nome": self.ent_nome.get().strip(), "tipo_api": tipo, "ip_locale": self.ent_ip.get().strip(),
                "utente": self.ent_utente.get().strip() if tipo == "PRUSALINK" else "",
                "password_o_apikey": self.ent_pwd.get().strip()}

    def _salva(self):
        v = self._valori()
        if not v["nome"]:
            messagebox.showerror("Stampante", "Inserisci un nome per la stampante.", parent=self)
            return
        try:
            if self.st:
                db.modifica_stampante(self.st["id"], **v)
                sid, azione = self.st["id"], "MODIFICATA"
            else:
                sid, azione = db.aggiungi_stampante(**v), "AGGIUNTA"
        except Exception as e:
            log.exception("Errore salvataggio stampante")
            messagebox.showerror("Stampante", f"Impossibile salvare:\n{e}", parent=self)
            return
        self.destroy()
        self.on_fatto(azione, sid)

    def _elimina(self):
        if not messagebox.askyesno(
                "Elimina stampante",
                f"Eliminare la stampante '{self.st['nome']}'?\n\nLo storico dei consumi resta; "
                "la stampante non verra' piu' monitorata.", parent=self):
            return
        db.elimina_stampante(self.st["id"])
        self.destroy()
        self.on_fatto("ELIMINATA", self.st["id"])

    def _testa(self):
        st = self._valori()
        if not st["ip_locale"]:
            self.lbl_test.configure(text="Inserisci l'IP della stampante.", text_color="#FFB74D")
            return
        self.lbl_test.configure(text=f"Test di {st['ip_locale']} in corso...", text_color=COLORE_TESTO_SEC)

        def lavoro():
            client = ClientPrusaLink() if st["tipo_api"] == "PRUSALINK" else ClientMoonraker()
            try:
                self._esiti.put(client.interroga(st))
            except Exception as e:
                self._esiti.put(_stato_vuoto(str(e)))

        threading.Thread(target=lavoro, name="Test", daemon=True).start()
        self.after(200, self._attendi_test)

    def _attendi_test(self):
        try:
            s = self._esiti.get_nowait()
        except queue.Empty:
            if self.winfo_exists():
                self.after(200, self._attendi_test)
            return
        if s["online"] and s["stato"] != "AUTH ERROR":
            testo = f"Connessione OK — stato: {s['stato']}"
            if s.get("nome_file"):
                testo += f" — file: {s['nome_file']}"
            self.lbl_test.configure(text=testo, text_color="#66BB6A")
        else:
            self.lbl_test.configure(text=f"Connessione fallita: {s.get('errore') or s['stato']}",
                                    text_color="#E57373")


class DialogDettagli(ctk.CTkToplevel):
    """Dettagli di una bobina: foto scattata col telefono (scaricata da Google Drive) e note libere."""

    LATO_FOTO = (500, 300)

    def __init__(self, master, bobina: dict, on_salvata):
        super().__init__(master, fg_color=COLORE_SFONDO)
        self.b = bobina
        self.on_salvata = on_salvata
        self._esiti = queue.Queue()
        self._percorso = ""
        self.title(f"Dettagli bobina #{bobina['numero_bobina']:02d}")
        imposta_icona_finestra(self)
        self.geometry("560x780")
        self.minsize(480, 640)
        self.transient(master)
        self.after(100, self._modale)

        titolo = " ".join(p for p in (bobina["marca"], bobina["materiale"], bobina["colore_nome"]) if p)
        testa = ctk.CTkFrame(self, fg_color="transparent")
        testa.pack(fill="x", padx=16, pady=(14, 4))
        ctk.CTkFrame(testa, width=22, height=22, corner_radius=11, fg_color=bobina["colore_hex"] or "#FF6B00",
                     border_width=1, border_color="#888888").pack(side="left", padx=(0, 10))
        ctk.CTkLabel(testa, text=f"#{bobina['numero_bobina']:02d}  {titolo or '(senza nome)'}",
                     font=ctk.CTkFont(size=18, weight="bold"), text_color=COLORE_ACCENTO,
                     anchor="w").pack(side="left", fill="x", expand=True)
        res = float(bobina["peso_residuo_g"] or 0.0)
        ctk.CTkLabel(self, text=f"Residuo {res:.1f} g  ·  tara {float(bobina['peso_tara_g'] or 0):.0f} g  ·  "
                                f"essiccata: {bobina['ultima_essiccazione'] or 'mai'}",
                     text_color=COLORE_TESTO_SEC, anchor="w").pack(fill="x", padx=16)

        ctk.CTkLabel(self, text="Foto", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(
            fill="x", padx=16, pady=(12, 2))
        self.box_foto = ctk.CTkFrame(self, fg_color=COLORE_CARD, corner_radius=10, height=self.LATO_FOTO[1] + 20)
        self.box_foto.pack(fill="x", padx=16)
        self.box_foto.pack_propagate(False)
        self.lbl_foto = ctk.CTkLabel(self.box_foto, text="", text_color=COLORE_TESTO_SEC, wraplength=480)
        self.lbl_foto.pack(expand=True)
        self.btn_apri = ctk.CTkButton(self, text="Apri foto a schermo intero", height=26, width=200,
                                      fg_color=COLORE_CARD_2, hover_color="#444444", command=self._apri_foto)

        ctk.CTkLabel(self, text="Note", font=ctk.CTkFont(size=14, weight="bold"), anchor="w").pack(
            fill="x", padx=16, pady=(12, 2))
        self.txt_note = ctk.CTkTextbox(self, height=120, fg_color=COLORE_CARD, wrap="word")
        self.txt_note.pack(fill="x", padx=16)
        self.txt_note.insert("1.0", bobina.get("note") or "")
        ctk.CTkLabel(self, text="Note e foto vengono cancellate quando la bobina viene segnata come esaurita.",
                     text_color=COLORE_TESTO_SEC, font=ctk.CTkFont(size=11), anchor="w").pack(fill="x", padx=16)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=16, pady=12)
        ctk.CTkButton(bar, text="Salva note", width=120, fg_color=COLORE_ACCENTO, hover_color=COLORE_ACCENTO_HOVER,
                      command=self._salva).pack(side="right")
        ctk.CTkButton(bar, text="Chiudi", width=90, fg_color="#3A3A3A", hover_color="#4A4A4A",
                      command=self.destroy).pack(side="right", padx=8)
        self._carica_foto()

    def _modale(self):
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
        except Exception:
            pass

    def _carica_foto(self):
        nome = self.b.get("foto") or ""
        if not nome:
            self.lbl_foto.configure(text="Nessuna foto.\nLe foto arrivano dalle bobine registrate con l'app Android.")
            return
        self.lbl_foto.configure(text="Caricamento della foto da Google Drive...")

        def lavoro():
            try:
                self._esiti.put(("ok", sync_cloud.scarica_foto(nome)))
            except Exception as e:
                self._esiti.put(("errore", str(e)))

        threading.Thread(target=lavoro, name="Foto", daemon=True).start()
        self.after(200, self._attendi_foto)

    def _attendi_foto(self):
        try:
            esito, valore = self._esiti.get_nowait()
        except queue.Empty:
            if self.winfo_exists():
                self.after(200, self._attendi_foto)
            return
        if not self.winfo_exists():
            return
        if esito == "errore":
            if "Azione sconosciuta" in valore:
                valore = ("Lo script su Google Drive e' ancora la versione vecchia.\n"
                          "Incolla il nuovo MagazzinoSync.gs e pubblicalo con\n"
                          "Gestisci deployment -> matita -> Versione: Nuova versione.")
            self.lbl_foto.configure(text=f"Foto non disponibile:\n{valore}")
            return
        if not valore:
            self.lbl_foto.configure(text="La foto non e' piu' presente su Google Drive.")
            return
        try:
            img = Image.open(valore)
            img.thumbnail(self.LATO_FOTO, Image.LANCZOS)
            self._img = ctk.CTkImage(img, size=img.size)
            self.lbl_foto.configure(image=self._img, text="")
            self._percorso = valore
            self.btn_apri.pack(anchor="e", padx=16, pady=(4, 0), after=self.box_foto)
        except Exception as e:
            self.lbl_foto.configure(text=f"Foto non leggibile: {e}")

    def _apri_foto(self):
        if self._percorso and hasattr(os, "startfile"):
            os.startfile(self._percorso)

    def _salva(self):
        note = self.txt_note.get("1.0", "end").strip()
        db.set_note(self.b["id"], note)
        self.destroy()
        self.on_salvata(self.b, note)


def chiedi_numero(master, titolo, testo):
    d = ctk.CTkInputDialog(title=titolo, text=testo, button_fg_color=COLORE_ACCENTO,
                           button_hover_color=COLORE_ACCENTO_HOVER)
    val = d.get_input()
    if val is None or not val.strip():
        return None
    try:
        return leggi_float(val)
    except ValueError:
        messagebox.showerror("Valore non valido", f"'{val}' non e' un numero.", parent=master)
        return None


# ===========================================================================
# Card stampante (Tab 1)
# ===========================================================================
class CardStampante(ctk.CTkFrame):
    def __init__(self, master, app, stampante: dict):
        super().__init__(master, fg_color=COLORE_CARD, corner_radius=12)
        self.app = app
        self.sid = stampante["id"]
        self.nome = stampante["nome"]
        self.mappa_bobine = {}

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=(12, 4))
        ctk.CTkLabel(top, text=stampante["nome"], font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        self._img_ingranaggio = ctk.CTkImage(crea_icona_ingranaggio(), size=(20, 20))
        ctk.CTkButton(top, text="", image=self._img_ingranaggio, width=32, height=28,
                      fg_color=COLORE_CARD_2, hover_color="#444444",
                      command=lambda: app.apri_impostazioni_stampante(self.sid)).pack(side="right", padx=(8, 0))
        self.lbl_online = ctk.CTkLabel(top, text="● OFFLINE", text_color=COLORE_KO,
                                       font=ctk.CTkFont(size=13, weight="bold"))
        self.lbl_online.pack(side="right")
        tipo = db.TIPI_STAMPANTE.get(stampante.get("tipo_api"), "")
        ctk.CTkLabel(self, text=f"{tipo}  ·  {stampante.get('ip_locale') or 'IP non impostato'}",
                     text_color=COLORE_TESTO_SEC, anchor="w", font=ctk.CTkFont(size=12)).pack(fill="x", padx=14)

        self.lbl_stato = ctk.CTkLabel(self, text="Stato: —", font=ctk.CTkFont(size=15, weight="bold"),
                                      text_color=COLORE_ACCENTO, anchor="w")
        self.lbl_stato.pack(fill="x", padx=14)
        self.lbl_file = ctk.CTkLabel(self, text="File: —", anchor="w", wraplength=440, justify="left")
        self.lbl_file.pack(fill="x", padx=14, pady=(2, 6))
        self.progress = ctk.CTkProgressBar(self, progress_color=COLORE_ACCENTO, height=14)
        self.progress.set(0)
        self.progress.pack(fill="x", padx=14)
        self.lbl_perc = ctk.CTkLabel(self, text="0.0 %", anchor="e")
        self.lbl_perc.pack(fill="x", padx=14)
        self.lbl_grammi = ctk.CTkLabel(self, text="Consumati finora: —", anchor="w",
                                       text_color=COLORE_TESTO_SEC)
        self.lbl_grammi.pack(fill="x", padx=14, pady=(0, 8))

        ctk.CTkLabel(self, text="Bobina montata sull'estrusore:", anchor="w").pack(fill="x", padx=14)
        self.var_bobina = ctk.StringVar(value="")
        self.menu = ctk.CTkOptionMenu(self, values=["—"], variable=self.var_bobina, command=self._cambia,
                                      fg_color=COLORE_CARD_2, button_color=COLORE_ACCENTO,
                                      button_hover_color=COLORE_ACCENTO_HOVER, dynamic_resizing=False)
        self.menu.pack(fill="x", padx=14, pady=(2, 14))

    def aggiorna_bobine(self, bobine: list, bobina_attiva_id):
        self.mappa_bobine = {"— Nessuna —": None}
        for b in bobine:
            self.mappa_bobine[db.etichetta_bobina(b)] = b["id"]
        valori = list(self.mappa_bobine.keys())
        self.menu.configure(values=valori)
        sel = next((k for k, v in self.mappa_bobine.items() if v == bobina_attiva_id and v is not None),
                   "— Nessuna —")
        self.var_bobina.set(sel)

    def _cambia(self, etichetta):
        bid = self.mappa_bobine.get(etichetta)
        db.imposta_bobina_attiva(self.sid, bid)
        self.app.monitor.cambia_bobina_job(self.sid, bid)
        self.app.aggiungi_log(f"[{self.nome}] Bobina attiva impostata: {etichetta}")

    def aggiorna_stato(self, s: dict):
        if s["online"]:
            self.lbl_online.configure(text="● ONLINE", text_color="#43A047")
        else:
            self.lbl_online.configure(text="● OFFLINE", text_color=COLORE_KO)
        self.lbl_stato.configure(text=f"Stato: {s['stato']}")
        self.lbl_file.configure(text=f"File: {s['nome_file'] or '—'}")
        p = min(1.0, max(0.0, float(s.get("progress") or 0.0)))
        attivo = s["stato"] in STATI_STAMPA or s["stato"] in ("FINISHED", "STOPPED")
        self.progress.set(p if attivo else 0)
        self.lbl_perc.configure(text=f"{p * 100:.1f} %" if attivo else "—")
        tot = s.get("grammi_previsti") or s.get("grammi_file")
        if tot and attivo:
            self.lbl_grammi.configure(text=f"Consumati finora: {tot * p:.1f} g di {tot:.1f} g")
        else:
            self.lbl_grammi.configure(text="Consumati finora: —")
        if s.get("errore") and not s["online"]:
            self.lbl_file.configure(text=f"({s['errore'][:90]})")


# ===========================================================================
# Applicazione
# ===========================================================================
class MagazzinoApp(ctk.CTk):
    def __init__(self, srv_socket, avvio_minimizzato=False):
        super().__init__(fg_color=COLORE_SFONDO)
        self.srv_socket = srv_socket
        self.coda = queue.Queue()
        self.tray = None
        self._in_uscita = False
        self._richieste = []          # richieste di conferma da PrusaSlicer in coda: (info, conn)
        self._richiesta_attiva = None
        self._overlay = None
        self._overlay_rilevata = None   # pagina "Stampa rilevata" (scelta bobina)
        self._rilevata_id = None
        self._rilevate_rimandate = set()  # id rimandati con "Decidi dopo" in questa sessione

        self.title("Magazzino Filamenti")
        imposta_icona_finestra(self)
        self.geometry("1180x780")
        self.minsize(980, 640)
        self.protocol("WM_DELETE_WINDOW", self.nascondi)
        if avvio_minimizzato:
            self.withdraw()
            self.after(50, self.withdraw)

        self.tabs = ctk.CTkTabview(self, fg_color=COLORE_SFONDO, segmented_button_selected_color=COLORE_ACCENTO,
                                   segmented_button_selected_hover_color=COLORE_ACCENTO_HOVER)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=10)
        self.tab_live = self.tabs.add("Stampanti Live")
        self.tab_mag = self.tabs.add("Magazzino Bobine")
        self.tab_sto = self.tabs.add("Storico & Impostazioni")

        self._costruisci_live()
        self._costruisci_magazzino()
        self._costruisci_storico()

        self.monitor = Monitor(self.coda)
        self.cloud = sync_cloud.SincroniaCloud(self.coda)
        self._cloud_pianificato = None
        threading.Thread(target=server_loop, args=(srv_socket, self.coda), name="Server",
                         daemon=True).start()
        self._avvia_tray()
        self.ricarica_tutto()
        self.monitor.start()
        self.cloud.start()
        self.aggiungi_log("Magazzino avviato, monitoraggio LAN ogni 5 s")
        try:
            db.pulisci_foto_locali()   # copie di foto di bobine non piu' attive
        except Exception:
            log.exception("Pulizia foto locali")
        self.after(200, self._svuota_coda)
        self.after(1000, self._mostra_stampe_rilevate)  # stampe rimaste da confermare

    # ------------------------------------------------------------------ tray
    def _avvia_tray(self):
        if pystray is None:
            log.warning("pystray non disponibile: niente icona tray")
            self.protocol("WM_DELETE_WINDOW", self.esci)
            return
        menu = pystray.Menu(
            pystray.MenuItem("Apri Magazzino", lambda *_: self.coda.put(("show",)), default=True),
            pystray.MenuItem("Esci definitivamente", lambda *_: self.coda.put(("quit",))),
        )
        self.tray = pystray.Icon("magazzino_filamenti", crea_icona(), "Magazzino Filamenti", menu)
        threading.Thread(target=self.tray.run, name="Tray", daemon=True).start()

    def mostra(self):
        self.deiconify()
        self.state("normal")
        self.lift()
        self.attributes("-topmost", True)
        self.focus_force()
        self.after(400, lambda: self.attributes("-topmost", False))

    def nascondi(self):
        # Chiudere la finestra con una conferma in sospeso equivale ad "Annulla Invio"
        while self._richiesta_attiva is not None:
            self._esito_conferma("ANNULLA")
        self.withdraw()

    # --------------------------------------------- conferma richiesta da PrusaSlicer
    def _nuova_richiesta(self, info, conn):
        self._richieste.append((info, conn))
        if self._richiesta_attiva is None:
            self._mostra_prossima_richiesta()

    def _mostra_prossima_richiesta(self):
        if not self._richieste:
            return
        info, conn = self._richieste.pop(0)
        self._richiesta_attiva = conn
        self.aggiungi_log(f"Richiesta di conferma da PrusaSlicer: {info.get('nome_file')} "
                          f"({float(info.get('grammi_richiesti') or 0):.1f} g)")
        self._overlay = ctk.CTkFrame(self, fg_color=COLORE_SFONDO, corner_radius=0)
        self._overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
        box = ctk.CTkFrame(self._overlay, fg_color="#242424", corner_radius=14, border_width=2,
                           border_color=COLORE_ACCENTO)
        box.place(relx=0.5, rely=0.5, anchor="center")
        PannelloConferma(box, info, self._esito_conferma,
                         sottotitolo="PrusaSlicer attende la tua conferma prima di inviare il file"
                         ).pack(padx=10, pady=6)
        self._overlay.lift()
        self.mostra()

    def _esito_conferma(self, esito: str):
        conn, self._richiesta_attiva = self._richiesta_attiva, None
        if conn is not None:
            try:
                conn.sendall(esito.encode("ascii") + b"\n")
            except OSError:
                log.warning("PrusaSlicer non attende piu' la risposta (connessione chiusa)")
            finally:
                try:
                    conn.close()
                except OSError:
                    pass
        if self._overlay is not None:
            self._overlay.destroy()
            self._overlay = None
        testi = {"OK": "confermato: invio a Connect in corso", "ANNULLA": "invio annullato",
                 "SALTA": "controllo saltato, invio senza registrazione"}
        self.aggiungi_log(f"Richiesta PrusaSlicer: {testi.get(esito, esito)}")
        if esito == "OK":
            self.ricarica_tutto()
            self.tabs.set("Stampanti Live")
        self.after(50, self._mostra_prossima_richiesta)
        self.after(100, self._mostra_stampe_rilevate)

    # ------------------------------- stampe rilevate (dal display / a PC spento)
    def _mostra_stampe_rilevate(self, anche_rimandate: bool = False):
        """Mostra la pagina "Stampa rilevata" per la prima stampa in attesa della scelta bobina."""
        if anche_rimandate:
            self._rilevate_rimandate.clear()
        if self._in_uscita or self._richiesta_attiva is not None or self._richieste:
            return  # PrusaSlicer sta aspettando: prima la sua conferma
        if self._overlay_rilevata is not None:
            return
        try:
            attese = [p for p in db.get_stampe_da_confermare() if p["id"] not in self._rilevate_rimandate]
        except Exception:
            log.exception("Errore lettura stampe da confermare")
            return
        if not attese:
            return
        p = attese[0]
        self._rilevata_id = p["id"]
        self._overlay_rilevata = ctk.CTkFrame(self, fg_color=COLORE_SFONDO, corner_radius=0)
        self._overlay_rilevata.place(relx=0, rely=0, relwidth=1, relheight=1)
        box = ctk.CTkFrame(self._overlay_rilevata, fg_color="#242424", corner_radius=14, border_width=2,
                           border_color=COLORE_ACCENTO)
        box.place(relx=0.5, rely=0.5, anchor="center")
        posizione = f"1 di {len(attese)}" if len(attese) > 1 else ""
        PannelloStampaRilevata(box, p, self._esito_rilevata, posizione=posizione).pack(padx=10, pady=6)
        self._overlay_rilevata.lift()
        self.mostra()

    def _esito_rilevata(self, azione: str, bobina_id, grammi):
        pid, self._rilevata_id = self._rilevata_id, None
        if self._overlay_rilevata is not None:
            self._overlay_rilevata.destroy()
            self._overlay_rilevata = None
        try:
            if azione == "CONFERMA":
                db.conferma_stampa_rilevata(pid, bobina_id, grammi)
                b = db.get_bobina(bobina_id)
                self.aggiungi_log(f"Stampa rilevata confermata: scalati {grammi:.1f} g dalla bobina "
                                  f"#{b['numero_bobina']:02d}, residuo {b['peso_residuo_g']:.1f} g")
            elif azione == "NON_SCALARE":
                db.conferma_stampa_rilevata(pid, None)
                self.aggiungi_log("Stampa rilevata registrata senza scalare il magazzino")
            else:
                self._rilevate_rimandate.add(pid)
                self.aggiungi_log("Stampa rilevata rimandata: la ritrovi con il pulsante "
                                  "'Stampe da confermare' nella scheda Stampanti Live")
        except Exception:
            log.exception("Errore conferma stampa rilevata")
            messagebox.showerror("Stampa rilevata", "Errore durante la registrazione: vedi magazzino_app.log",
                                 parent=self)
        self.ricarica_tutto()
        self.after(100, self._mostra_stampe_rilevate)

    def esci(self):
        if self._in_uscita:
            return
        self._in_uscita = True
        # Chiude le richieste PrusaSlicer in sospeso: lo script passa subito al popup autonomo
        pendenti = [c for _, c in self._richieste] + [self._richiesta_attiva]
        self._richieste, self._richiesta_attiva = [], None
        for c in pendenti:
            if c is not None:
                try:
                    c.close()
                except OSError:
                    pass
        self.monitor.ferma()
        self.cloud.ferma()
        try:
            self.srv_socket.close()
        except OSError:
            pass
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.quit()
        self.destroy()

    # ------------------------------------------------------------- coda eventi
    def _svuota_coda(self):
        try:
            while True:
                ev = self.coda.get_nowait()
                tipo = ev[0]
                if tipo == "log":
                    self.aggiungi_log(ev[1], registra=False)
                elif tipo == "stato":
                    card = self.cards.get(ev[1])
                    if card:
                        card.aggiorna_stato(ev[2])
                elif tipo == "db_changed":
                    self.ricarica_tutto()
                elif tipo == "show":
                    self.mostra()
                elif tipo == "stampa_avviata":
                    self.tabs.set("Stampanti Live")
                    self.mostra()
                elif tipo == "conferma":
                    self._nuova_richiesta(ev[1], ev[2])
                elif tipo == "cloud_stato":
                    if hasattr(self, "lbl_cloud"):
                        self.lbl_cloud.configure(text=f"Stato: {ev[1]}",
                                                 text_color="#E57373" if ev[1].startswith("Errore") else COLORE_TESTO_SEC)
                elif tipo == "stampa_rilevata":
                    self.ricarica_tutto()
                    self._mostra_stampe_rilevate()
                elif tipo == "quit":
                    self.esci()
                    return
                elif tipo == "notifica" and self.tray is not None:
                    try:
                        self.tray.notify(ev[2], ev[1])
                    except Exception:
                        pass
        except queue.Empty:
            pass
        if not self._in_uscita:
            self.after(250, self._svuota_coda)

    def ricarica_tutto(self):
        try:
            bobine = db.get_bobine_attive()
            for st in db.get_stampanti():
                card = self.cards.get(st["id"])
                if card:
                    card.aggiorna_bobine(bobine, st["bobina_attiva_id"])
            self.aggiorna_lista_bobine()
            self.aggiorna_storico()
            self._pianifica_pubblicazione_cloud()
            n = len(db.get_stampe_da_confermare())
            if n:
                self.btn_rilevate.configure(text=f"Stampe da confermare: {n}")
                self.btn_rilevate.pack(side="right")
            else:
                self.btn_rilevate.pack_forget()
        except Exception:
            log.exception("Errore ricarica dati")

    # ------------------------------------------------------------ TAB 1: live
    def _costruisci_live(self):
        t = self.tab_live
        t.grid_columnconfigure(0, weight=1)
        t.grid_rowconfigure(2, weight=1)
        barra = ctk.CTkFrame(t, fg_color="transparent")
        barra.grid(row=0, column=0, sticky="ew", padx=8, pady=(0, 0))
        ctk.CTkButton(barra, text="+ Aggiungi stampante", height=32, fg_color=COLORE_ACCENTO,
                      hover_color=COLORE_ACCENTO_HOVER, font=ctk.CTkFont(weight="bold"),
                      command=lambda: self.apri_impostazioni_stampante(None)).pack(side="right")
        self.cards = {}
        self.area_cards = None
        self._costruisci_cards()
        box = ctk.CTkFrame(t, fg_color=COLORE_CARD, corner_radius=12)
        box.grid(row=2, column=0, sticky="nsew", padx=8, pady=8)
        testa = ctk.CTkFrame(box, fg_color="transparent")
        testa.pack(fill="x", padx=12, pady=(8, 2))
        ctk.CTkLabel(testa, text="Registro eventi", font=ctk.CTkFont(size=14, weight="bold")).pack(side="left")
        self.btn_rilevate = ctk.CTkButton(testa, text="", height=28, fg_color=COLORE_ACCENTO,
                                          hover_color=COLORE_ACCENTO_HOVER, font=ctk.CTkFont(weight="bold"),
                                          command=lambda: self._mostra_stampe_rilevate(anche_rimandate=True))
        self.txt_log = ctk.CTkTextbox(box, fg_color="#151515", font=ctk.CTkFont(family="Consolas", size=12))
        self.txt_log.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.txt_log.configure(state="disabled")

    def _costruisci_cards(self):
        """(Ri)crea le card delle stampanti, due per riga; oltre una riga l'area scorre."""
        if self.area_cards is not None:
            self.area_cards.destroy()
        self.cards = {}
        stampanti = db.get_stampanti()
        if len(stampanti) > 2:
            area = ctk.CTkScrollableFrame(self.tab_live, fg_color="transparent", height=390)
        else:
            area = ctk.CTkFrame(self.tab_live, fg_color="transparent")
        area.grid(row=1, column=0, sticky="nsew")
        area.grid_columnconfigure((0, 1), weight=1, uniform="c")
        self.area_cards = area
        if not stampanti:
            ctk.CTkLabel(area, text="Nessuna stampante configurata.\nPremi \"+ Aggiungi stampante\" e scegli "
                                    "se e' una Prusa (PrusaLink) o una stampante Klipper (Moonraker).",
                         text_color=COLORE_TESTO_SEC, font=ctk.CTkFont(size=14), justify="center"
                         ).grid(row=0, column=0, columnspan=2, pady=40)
            return
        for i, st in enumerate(stampanti):
            card = CardStampante(area, self, st)
            card.grid(row=i // 2, column=i % 2, sticky="nsew", padx=8, pady=8)
            self.cards[st["id"]] = card

    def apri_impostazioni_stampante(self, stampante_id):
        st = db.get_stampante(stampante_id) if stampante_id else None
        DialogStampante(self, self._stampante_aggiornata, st)

    def _stampante_aggiornata(self, azione: str, stampante_id: str):
        st = db.get_stampante(stampante_id)
        nome = st["nome"] if st else stampante_id
        if azione == "ELIMINATA":
            self.monitor.dimentica_stampante(stampante_id)
            self.aggiungi_log(f"Stampante eliminata: {stampante_id}")
        else:
            if azione == "MODIFICATA":
                self.monitor.dimentica_cache(stampante_id)
            self.aggiungi_log(f"Stampante {'aggiunta' if azione == 'AGGIUNTA' else 'aggiornata'}: {nome} "
                              f"({db.TIPI_STAMPANTE.get(st['tipo_api'], '')}, IP {st['ip_locale'] or 'vuoto'})")
        self._costruisci_cards()
        self.ricarica_tutto()

    def aggiungi_log(self, msg: str, registra: bool = True):
        if registra:
            log.info(msg)
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", f"[{ora()}] {msg}\n")
        righe = int(self.txt_log.index("end-1c").split(".")[0])
        if righe > 500:
            self.txt_log.delete("1.0", f"{righe - 500}.0")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    # ------------------------------------------------------- TAB 2: magazzino
    def _costruisci_magazzino(self):
        t = self.tab_mag
        filtri = ctk.CTkFrame(t, fg_color="transparent")
        filtri.pack(fill="x", padx=6, pady=(4, 8))
        self.var_cerca = ctk.StringVar()
        self.var_cerca.trace_add("write", lambda *_: self.aggiorna_lista_bobine())
        ctk.CTkEntry(filtri, textvariable=self.var_cerca, placeholder_text="Cerca marca, colore, numero...",
                     width=280).pack(side="left")
        self.var_filtro_mat = ctk.StringVar(value="Tutti")
        ctk.CTkOptionMenu(filtri, values=["Tutti"] + db.MATERIALI, variable=self.var_filtro_mat,
                          command=lambda _v: self.aggiorna_lista_bobine(), width=120, fg_color=COLORE_CARD,
                          button_color=COLORE_ACCENTO, button_hover_color=COLORE_ACCENTO_HOVER
                          ).pack(side="left", padx=10)
        self.var_esaurite = ctk.BooleanVar(value=False)
        ctk.CTkSwitch(filtri, text="Mostra anche esaurite", variable=self.var_esaurite,
                      command=self.aggiorna_lista_bobine, progress_color=COLORE_ACCENTO).pack(side="left", padx=10)
        ctk.CTkButton(filtri, text="+ Nuova Bobina", fg_color=COLORE_ACCENTO, hover_color=COLORE_ACCENTO_HOVER,
                      font=ctk.CTkFont(weight="bold"),
                      command=lambda: DialogNuovaBobina(self, self.ricarica_tutto)).pack(side="right")
        self.lbl_riepilogo = ctk.CTkLabel(t, text="", anchor="w", text_color=COLORE_TESTO_SEC)
        self.lbl_riepilogo.pack(fill="x", padx=8)
        self.lista_bobine = ctk.CTkScrollableFrame(t, fg_color=COLORE_SFONDO)
        self.lista_bobine.pack(fill="both", expand=True, padx=4, pady=4)

    def aggiorna_lista_bobine(self):
        if not hasattr(self, "lista_bobine"):
            return
        for w in self.lista_bobine.winfo_children():
            w.destroy()
        bobine = db.get_bobine(solo_attive=not self.var_esaurite.get(), testo=self.var_cerca.get(),
                               materiale=self.var_filtro_mat.get())
        attive = [b for b in bobine if b["attiva"]]
        tot_g = sum(b["peso_residuo_g"] or 0 for b in attive)
        rie = db.get_riepilogo_numeri(5)
        self.lbl_riepilogo.configure(
            text=f"{len(attive)} bobine attive mostrate — {tot_g / 1000:.2f} kg totali — "
                 f"prossimi numeri liberi: {', '.join(f'#{n:02d}' for n in rie['liberi'])}")
        if not bobine:
            ctk.CTkLabel(self.lista_bobine, text="Nessuna bobina. Usa '+ Nuova Bobina' per iniziare.",
                         text_color=COLORE_TESTO_SEC).pack(pady=30)
        for b in bobine:
            self._card_bobina(b)

    def _card_bobina(self, b: dict):
        attiva = bool(b["attiva"])
        card = ctk.CTkFrame(self.lista_bobine, fg_color=COLORE_CARD if attiva else "#232323", corner_radius=10)
        card.pack(fill="x", padx=4, pady=4)
        card.grid_columnconfigure(2, weight=1)

        badge = ctk.CTkFrame(card, fg_color=COLORE_CARD_2, corner_radius=8)
        badge.grid(row=0, column=0, rowspan=2, padx=10, pady=10, sticky="ns")
        ctk.CTkLabel(badge, text=f"#{b['numero_bobina']:02d}" if attiva else "—",
                     font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=COLORE_ACCENTO if attiva else "#777777").pack(padx=12, pady=(6, 0))
        try:
            ctk.CTkFrame(badge, width=18, height=18, corner_radius=9, fg_color=b["colore_hex"] or "#FF6B00",
                         border_width=1, border_color="#888888").pack(pady=(2, 8))
        except Exception:
            pass

        titolo = " ".join(p for p in (b["marca"], b["materiale"], b["colore_nome"]) if p) or "(senza nome)"
        if not attiva:
            titolo += f"   [ESAURITA — era #{b['numero_bobina']:02d}]"
        ctk.CTkLabel(card, text=titolo, font=ctk.CTkFont(size=15, weight="bold"), anchor="w").grid(
            row=0, column=1, columnspan=2, sticky="w", pady=(10, 0))

        info = ctk.CTkFrame(card, fg_color="transparent")
        info.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(0, 10))
        netto = float(b["peso_netto_iniziale_g"] or 1000.0)
        res = float(b["peso_residuo_g"] or 0.0)
        livello = max(0.0, min(1.0, res / netto)) if netto > 0 else 0.0
        colore_barra = COLORE_KO if livello < 0.15 else ("#F9A825" if livello < 0.35 else COLORE_ACCENTO)
        barra = ctk.CTkProgressBar(info, width=220, height=12, progress_color=colore_barra)
        barra.set(livello)
        barra.pack(side="left", padx=(0, 12))
        lordo = res + float(b["peso_tara_g"] or 0.0)
        ess = b["ultima_essiccazione"] or "mai"
        extra = ("   |   📷" if b.get("foto") else "") + ("   |   📝" if b.get("note") else "")
        ctk.CTkLabel(info, text=f"Residuo {res:.1f} g ({livello * 100:.0f}%)   |   Lordo teorico {lordo:.1f} g"
                                f"   |   Essiccata: {ess}{extra}", text_color=COLORE_TESTO_SEC).pack(side="left")
        if b.get("note"):
            anteprima = " ".join((b["note"] or "").split())
            ctk.CTkLabel(card, text=anteprima[:120] + ("…" if len(anteprima) > 120 else ""), anchor="w",
                         text_color="#BBBBBB", font=ctk.CTkFont(size=12, slant="italic")).grid(
                row=2, column=1, columnspan=2, sticky="w", pady=(0, 8))

        if attiva:
            az = ctk.CTkFrame(card, fg_color="transparent")
            az.grid(row=0, column=3, rowspan=3, padx=10, pady=6)
            kw = dict(height=28, width=150, fg_color=COLORE_CARD_2, hover_color="#444444")
            ctk.CTkButton(az, text="Dettagli", command=lambda: DialogDettagli(self, b, self._note_salvate),
                          **(kw | {"fg_color": "#4A3020", "hover_color": "#5C3A24"})).pack(pady=2)
            ctk.CTkButton(az, text="Ricalibra Bilancia", command=lambda: self._ricalibra(b), **kw).pack(pady=2)
            ctk.CTkButton(az, text="Essiccata Oggi", command=lambda: self._essiccata(b), **kw).pack(pady=2)
            ctk.CTkButton(az, text="Esaurita / Libera Numero", command=lambda: self._esaurita(b),
                          **(kw | {"hover_color": COLORE_KO})).pack(pady=2)

    def _ricalibra(self, b):
        v = chiedi_numero(self, "Ricalibra Bilancia",
                          f"Bobina #{b['numero_bobina']:02d}: peso LORDO attuale sulla bilancia (g)?\n"
                          f"Verra' sottratta la tara di {b['peso_tara_g']:.0f} g.")
        if v is None:
            return
        nuovo = db.ricalibra_peso_lordo(b["id"], v)
        self.aggiungi_log(f"Bobina #{b['numero_bobina']:02d} ricalibrata: {b['peso_residuo_g']:.1f} -> {nuovo:.1f} g")
        self.ricarica_tutto()

    def _essiccata(self, b):
        db.segna_essiccata(b["id"])
        self.aggiungi_log(f"Bobina #{b['numero_bobina']:02d} segnata come essiccata oggi")
        self.ricarica_tutto()

    def _note_salvate(self, b, note):
        self.aggiungi_log(f"Note della bobina #{b['numero_bobina']:02d} " + ("salvate" if note else "cancellate"))
        self.ricarica_tutto()

    def _esaurita(self, b):
        extra = "\nNote e foto della bobina verranno cancellate." if (b.get("note") or b.get("foto")) else ""
        if not messagebox.askyesno("Conferma",
                                   f"Segnare la bobina #{b['numero_bobina']:02d} come esaurita?\n"
                                   "Il numero tornera' libero, lo storico consumi viene conservato." + extra,
                                   parent=self):
            return
        db.marca_esaurita(b["id"])
        self.aggiungi_log(f"Bobina #{b['numero_bobina']:02d} archiviata: numero di nuovo libero"
                          + (", note e foto cancellate" if extra else ""))
        self.ricarica_tutto()

    # --------------------------------------------- TAB 3: storico/impostazioni
    COLONNE_STORICO = [("Data/Ora", 150), ("Stampante", 120), ("File", 260), ("Bobina", 60),
                       ("Grammi", 70), ("%", 55), ("Esito", 100), ("", 140)]

    def _costruisci_storico(self):
        t = self.tab_sto
        ctk.CTkLabel(t, text="Storico consumi", font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=8)
        intest = ctk.CTkFrame(t, fg_color=COLORE_CARD_2, corner_radius=6)
        intest.pack(fill="x", padx=8, pady=(4, 0))
        for i, (nome, w) in enumerate(self.COLONNE_STORICO):
            ctk.CTkLabel(intest, text=nome, width=w, anchor="w", font=ctk.CTkFont(weight="bold")).grid(
                row=0, column=i, padx=4, pady=4)
        self.tab_storico = ctk.CTkScrollableFrame(t, fg_color=COLORE_SFONDO, height=120)
        self.tab_storico.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        ctk.CTkLabel(t, text="Le impostazioni delle stampanti (IP, utente, password) si aprono con l'icona "
                              "dell'ingranaggio su ogni stampante nella scheda Stampanti Live.",
                     text_color=COLORE_TESTO_SEC, anchor="w").pack(fill="x", padx=12, pady=(0, 2))

        self._costruisci_cloud(t)

        self.var_avvio = ctk.BooleanVar(value=avvio_automatico_attivo())
        ctk.CTkSwitch(t, text="Avvia con Windows (nascosto vicino all'orologio): le stampe vengono "
                              "monitorate anche senza aprire il programma",
                      variable=self.var_avvio, progress_color=COLORE_ACCENTO,
                      command=self._cambia_avvio_automatico).pack(anchor="w", padx=12, pady=(2, 8))

    # --------------------------------------------- sincronizzazione app Android
    def _costruisci_cloud(self, master):
        f = ctk.CTkFrame(master, fg_color=COLORE_CARD, corner_radius=10)
        f.pack(fill="x", padx=8, pady=(4, 2))
        f.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(f, text="App Android (sincronizzazione via Google Drive)",
                     font=ctk.CTkFont(size=14, weight="bold"), text_color=COLORE_ACCENTO).grid(
            row=0, column=0, columnspan=3, sticky="w", padx=10, pady=(8, 2))
        ctk.CTkLabel(f, text="URL App web").grid(row=1, column=0, sticky="w", padx=10, pady=3)
        self.ent_cloud_url = ctk.CTkEntry(f, placeholder_text="https://script.google.com/macros/s/.../exec")
        self.ent_cloud_url.insert(0, db.get_impostazione("cloud_url"))
        self.ent_cloud_url.grid(row=1, column=1, columnspan=2, sticky="ew", padx=10, pady=3)
        ctk.CTkLabel(f, text="Codice segreto").grid(row=2, column=0, sticky="w", padx=10, pady=3)
        self.ent_cloud_token = ctk.CTkEntry(f, show="*")
        self.ent_cloud_token.insert(0, db.get_impostazione("cloud_token"))
        self.ent_cloud_token.grid(row=2, column=1, sticky="ew", padx=(10, 4), pady=3)
        self._pulsante_occhio(f, self.ent_cloud_token).grid(row=2, column=2, padx=(0, 10), pady=3)
        bar = ctk.CTkFrame(f, fg_color="transparent")
        bar.grid(row=3, column=0, columnspan=3, sticky="ew", padx=10, pady=(2, 8))
        self.lbl_cloud = ctk.CTkLabel(bar, text=f"Stato: {self.cloud.stato if hasattr(self, 'cloud') else ''}",
                                      text_color=COLORE_TESTO_SEC, anchor="w")
        self.lbl_cloud.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(bar, text="Sincronizza ora", width=130, fg_color=COLORE_CARD_2, hover_color="#444444",
                      command=self._sincronizza_ora).pack(side="right", padx=(6, 0))
        ctk.CTkButton(bar, text="Salva", width=90, fg_color=COLORE_ACCENTO, hover_color=COLORE_ACCENTO_HOVER,
                      command=self._salva_cloud).pack(side="right")

    def _salva_cloud(self):
        url = self.ent_cloud_url.get().strip()
        token = self.ent_cloud_token.get().strip()
        if url and not url.startswith("https://"):
            messagebox.showerror("App Android", "L'URL deve iniziare con https://", parent=self)
            return
        db.set_impostazione("cloud_url", url)
        db.set_impostazione("cloud_token", token)
        self.aggiungi_log("Impostazioni sincronizzazione app Android salvate")
        self._sincronizza_ora()

    def _sincronizza_ora(self):
        self.lbl_cloud.configure(text="Stato: sincronizzazione in corso...", text_color=COLORE_TESTO_SEC)
        self.cloud.sincronizza_ora()

    def _pianifica_pubblicazione_cloud(self):
        """Dopo una modifica al magazzino ripubblica l'inventario (raggruppando le modifiche ravvicinate)."""
        if not hasattr(self, "cloud"):
            return
        if self._cloud_pianificato is not None:
            self.after_cancel(self._cloud_pianificato)
        self._cloud_pianificato = self.after(5000, self._sveglia_cloud)

    def _sveglia_cloud(self):
        self._cloud_pianificato = None
        self.cloud.sveglia.set()

    def _cambia_avvio_automatico(self):
        attivo = bool(self.var_avvio.get())
        try:
            imposta_avvio_automatico(attivo)
            self.aggiungi_log("Avvio automatico con Windows " + ("attivato" if attivo else "disattivato"))
        except Exception as e:
            self.var_avvio.set(not attivo)
            messagebox.showerror("Avvio con Windows", f"Impossibile modificare l'avvio automatico:\n{e}",
                                 parent=self)

    @staticmethod
    def _pulsante_occhio(master, entry):
        """Pulsante con icona occhio che mostra/nasconde il testo di un campo password."""
        img_occhio = ctk.CTkImage(crea_icona_occhio(False), size=(20, 20))
        img_barrato = ctk.CTkImage(crea_icona_occhio(True), size=(20, 20))
        btn = ctk.CTkButton(master, text="", image=img_occhio, width=32, height=28,
                            fg_color=COLORE_CARD_2, hover_color="#444444")

        def alterna():
            visibile = entry.cget("show") == ""
            entry.configure(show="*" if visibile else "")
            btn.configure(image=img_occhio if visibile else img_barrato)

        btn.configure(command=alterna)
        return btn

    def aggiorna_storico(self):
        if not hasattr(self, "tab_storico"):
            return
        for w in self.tab_storico.winfo_children():
            w.destroy()
        storico = db.get_storico()
        if not storico:
            ctk.CTkLabel(self.tab_storico, text="Nessun consumo registrato.", text_color=COLORE_TESTO_SEC).grid(
                row=0, column=0, pady=20, padx=10)
        for r, s in enumerate(storico):
            num = f"#{s['numero_bobina']:02d}" if s["numero_bobina"] is not None else "—"
            nome_f = s["nome_file"] or ""
            if len(nome_f) > 38:
                nome_f = nome_f[:37] + "…"
            valori = [s["data_ora"].replace("T", " "), s["stampante_nome"] or "", nome_f, num,
                      f"{s['grammi_scalati']:.1f}", f"{s['percentuale_stampa']:.0f}", s["esito"] or ""]
            for c, v in enumerate(valori):
                colore = None
                if c == 6:
                    colore = "#66BB6A" if v == "COMPLETATA" else "#FFA726"
                lbl = ctk.CTkLabel(self.tab_storico, text=v, width=self.COLONNE_STORICO[c][1], anchor="w",
                                   text_color=colore)
                lbl.grid(row=r, column=c, padx=4, pady=1, sticky="w")
            ctk.CTkButton(self.tab_storico, text="Rettifica / Annulla", width=130, height=24,
                          fg_color=COLORE_CARD_2, hover_color="#444444",
                          command=lambda s=s: self._rettifica(s)).grid(row=r, column=7, padx=4, pady=1)

    def _rettifica(self, s):
        v = chiedi_numero(self, "Rettifica scarico",
                          f"{s['nome_file']}\nScaricati attualmente: {s['grammi_scalati']:.1f} g\n"
                          "Nuovi grammi da scalare (0 = annulla lo scarico):")
        if v is None:
            return
        diff = db.rettifica_scarico(s["id"], v)
        segno = "addebitati" if diff > 0 else "riaccreditati"
        self.aggiungi_log(f"Rettifica storico #{s['id']}: {abs(diff):.1f} g {segno} alla bobina")
        self.ricarica_tutto()


# ===========================================================================
# main
# ===========================================================================
def main():
    minimizzato = "--minimized" in sys.argv
    srv = crea_socket_server()
    if srv is None:
        # Istanza gia' attiva: la porto in primo piano (se non e' un avvio silenzioso) ed esco
        if not minimizzato:
            invia_a_istanza(b"SHOW")
        else:
            invia_a_istanza(b"REFRESH")
        return 0
    db.init_db()
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    app = MagazzinoApp(srv, avvio_minimizzato=minimizzato)
    try:
        app.mainloop()
    finally:
        app.monitor.ferma()
        try:
            srv.close()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
