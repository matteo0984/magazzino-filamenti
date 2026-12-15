"""
sync_cloud.py - Sincronizzazione con l'app Android tramite Google Drive (Google Apps Script).

Lo script cloud/MagazzinoSync.gs, pubblicato come "App web" sul tuo account Google, fa da ufficio postale:
  - il PC pubblica l'elenco bobine aggiornato (inventario.json);
  - il telefono registra le bobine nuove (fotografate e lette con Gemini);
  - il PC le importa nel magazzino assegnando il numero e conferma l'esito.

Nessun Wi-Fi locale: PC e telefono parlano solo con Google via internet (HTTPS).
Impostazioni salvate nella tabella `impostazioni`: cloud_url, cloud_token.
"""

import base64
import re
import hashlib
import json
import logging
import os
import threading
import time
from datetime import datetime

import requests

import database as db

log = logging.getLogger("magazzino.cloud")

INTERVALLO_S = 60            # controllo bobine nuove dal telefono
RIPUBBLICA_S = 15 * 60       # ripubblica l'inventario anche se invariato (aggiorna "aggiornato")
TIMEOUT_S = 40.0


class ErroreCloud(Exception):
    pass


def configurazione():
    return (db.get_impostazione("cloud_url").strip(), db.get_impostazione("cloud_token").strip())


def chiama(url: str, token: str, azione: str, **dati) -> dict:
    """POST JSON all'App web di Apps Script (requests segue il redirect a googleusercontent)."""
    if not url or not token:
        raise ErroreCloud("Sincronizzazione non configurata")
    try:
        r = requests.post(url, json={"token": token, "azione": azione, **dati}, timeout=TIMEOUT_S)
    except requests.RequestException as e:
        raise ErroreCloud(f"Rete non raggiungibile: {e}") from e
    if r.status_code != 200:
        raise ErroreCloud(f"Risposta HTTP {r.status_code}")
    try:
        risposta = r.json()
    except ValueError:
        # di solito: pagina di login Google = deployment non accessibile a "Chiunque"
        raise ErroreCloud("Risposta non valida: controlla che l'App web sia pubblicata con accesso 'Chiunque'")
    if not risposta.get("ok"):
        raise ErroreCloud(risposta.get("errore") or "Errore sconosciuto dallo script")
    return risposta


def costruisci_inventario() -> dict:
    montate = {}
    for st in db.get_stampanti():
        if st.get("bobina_attiva_id"):
            montate[st["bobina_attiva_id"]] = st["nome"]
    bobine = []
    for b in db.get_bobine_attive():
        bobine.append({
            "id": b["id"], "numero_bobina": b["numero_bobina"], "marca": b["marca"] or "",
            "materiale": b["materiale"] or "", "colore_nome": b["colore_nome"] or "",
            "colore_hex": b["colore_hex"] or "#FF6B00",
            "peso_netto_iniziale_g": round(float(b["peso_netto_iniziale_g"] or 0), 1),
            "peso_tara_g": round(float(b["peso_tara_g"] or 0), 1),
            "peso_residuo_g": round(float(b["peso_residuo_g"] or 0), 1),
            "ultima_essiccazione": b["ultima_essiccazione"] or "",
            "montata_su": montate.get(b["id"], ""),
            "note": b.get("note") or "",
            "foto": b.get("foto") or "",
        })
    return {"bobine": bobine, "numeri_liberi": db.get_riepilogo_numeri(10)["liberi"],
            # elenchi dei menu Marca e Materiale, modificabili dal PC e dal telefono
            "marche": db.get_marche(), "materiali": db.get_materiali()}


def _num(v, predefinito):
    try:
        x = float(str(v).replace(",", "."))
        return x if x >= 0 else predefinito
    except (TypeError, ValueError):
        return predefinito


def dati_bobina_da_telefono(b: dict, id_telefono: str = "") -> dict:
    """Converte il JSON inviato dal telefono nei parametri di db.aggiungi_bobina."""
    netto = _num(b.get("peso_netto_iniziale_g"), 1000.0) or 1000.0
    tara = _num(b.get("peso_tara_g"), 200.0)
    residuo = netto
    lordo = _num(b.get("peso_lordo_g"), 0.0)
    if lordo > 0:
        residuo = max(0.0, lordo - tara)
    # un tipo non in elenco scritto a mano sul telefono (es. "PEEK") resta com'e'
    materiale = db.normalizza_materiale_salvato(str(b.get("materiale") or ""))
    colore_hex = str(b.get("colore_hex") or "#FF6B00").strip()
    if not (len(colore_hex) == 7 and colore_hex.startswith("#")):
        colore_hex = "#FF6B00"
    return {
        "marca": str(b.get("marca") or "").strip()[:60],
        "materiale": materiale,
        "colore_nome": str(b.get("colore_nome") or "").strip()[:40],
        "colore_hex": colore_hex,
        "peso_netto_iniziale_g": netto,
        "peso_tara_g": tara,
        "peso_residuo_g": residuo,
        "costo_eur": _num(b.get("costo_eur"), 0.0),
        "note": str(b.get("note") or "").strip()[:db.NOTE_MAX],
        # lo script salva la foto come foto/<id_telefono>.jpg
        "foto": f"{id_telefono}.jpg" if b.get("foto_id") and db.nome_foto_valido(f"{id_telefono}.jpg") else "",
    }


def scarica_foto(nome: str) -> str:
    """Scarica da Drive la foto di una bobina (se non gia' presente in locale) e ne restituisce il
    percorso, oppure "" se su Drive non c'e'. Solleva ErroreCloud se la rete o lo script non rispondono."""
    percorso = db.percorso_foto_locale(nome)
    if not percorso:
        return ""
    if os.path.exists(percorso):
        return percorso
    url, token = configurazione()
    r = chiama(url, token, "leggi_foto", nome=nome)
    if not r.get("trovata"):
        return ""
    os.makedirs(db.CARTELLA_FOTO, exist_ok=True)
    temp = percorso + ".tmp"
    with open(temp, "wb") as f:
        f.write(base64.b64decode(r.get("foto_jpeg_base64") or ""))
    os.replace(temp, percorso)
    return percorso


def applica_operazione(op: dict) -> str:
    """Applica una modifica arrivata dal telefono e restituisce il messaggio per il registro
    ("" se la bobina non esiste piu': l'operazione viene scartata)."""
    tipo = str(op.get("tipo") or "")
    if tipo.startswith("elenco_"):
        return applica_operazione_elenco(op)
    try:
        bid = int(op.get("bobina_id"))
    except (TypeError, ValueError):
        return ""
    b = db.get_bobina(bid)
    if not b or not b["attiva"]:
        return ""
    num = f"#{b['numero_bobina']:02d}"
    if tipo == "elimina":
        db.elimina_bobina(bid)
        nome = " ".join(p for p in (b["marca"], b["materiale"], b["colore_nome"]) if p)
        return f"Bobina {num} {nome} eliminata dal telefono: numero di nuovo libero"
    if tipo == "ricalibra":
        lordo = _num(op.get("peso_lordo_g"), None)
        if lordo is None:
            return ""
        nuovo = db.ricalibra_peso_lordo(bid, lordo)
        return f"Bobina {num} ricalibrata dal telefono: {float(b['peso_residuo_g'] or 0):.1f} -> {nuovo:.1f} g"
    if tipo == "essiccata":
        data = str(op.get("giorno") or "")[:10]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", data):
            data = datetime.now().strftime("%Y-%m-%d")
        db.segna_essiccata(bid, data)
        return f"Bobina {num} segnata come essiccata il {data} dal telefono"
    return f"Modifica dal telefono non riconosciuta ({tipo}): aggiorna il programma del PC"


NOMI_ELENCHI = {"marche": ("Marca", "aggiunta", "tolta"), "materiali": ("Tipo", "aggiunto", "tolto")}


def applica_operazione_elenco(op: dict) -> str:
    """Marca o tipo di filamento aggiunto/tolto dall'elenco sul telefono. Lo script su Drive accetta
    solo operazioni con un bobina_id: per queste il telefono ne manda uno qualsiasi, che non conta."""
    tipo = str(op.get("tipo") or "")
    nome = str(op.get("elenco") or "")
    if nome not in NOMI_ELENCHI:
        return ""
    voce = db.pulisci_voce(nome, op.get("voce"))
    etichetta, aggiunta, tolta = NOMI_ELENCHI[nome]
    try:
        if tipo == "elenco_aggiungi":
            voce = db.aggiungi_voce_elenco(nome, voce)
            return f"{etichetta} \"{voce}\" {aggiunta} all'elenco dal telefono"
        if tipo == "elenco_elimina":
            tolta_ = db.elimina_voce_elenco(nome, voce)
            return f"{etichetta} \"{tolta_}\" {tolta} dall'elenco dal telefono" if tolta_ else ""
    except ValueError:
        return ""  # gia' presente, vuota o ultima voce: niente da fare
    return f"Modifica dal telefono non riconosciuta ({tipo}): aggiorna il programma del PC"


def _azione_mancante(e: Exception) -> bool:
    """Script su Drive ancora alla versione precedente (senza note/foto)."""
    return "Azione sconosciuta" in str(e)


class SincroniaCloud(threading.Thread):
    def __init__(self, coda):
        super().__init__(name="Cloud", daemon=True)
        self.coda = coda
        self.stop_event = threading.Event()
        self.sveglia = threading.Event()
        self._ultimo_hash = None
        self._ultima_pubblicazione = 0.0
        self.stato = "Non configurata"
        self.script_da_aggiornare = False
        self._foto_orfane_controllate = False   # una volta per avvio del programma

    def ferma(self):
        self.stop_event.set()
        self.sveglia.set()

    def sincronizza_ora(self):
        self._ultimo_hash = None  # forza la ripubblicazione dell'inventario
        self.sveglia.set()

    def _stato(self, testo: str):
        self.stato = testo
        self.coda.put(("cloud_stato", testo))

    def run(self):
        while not self.stop_event.is_set():
            try:
                self.ciclo()
            except ErroreCloud as e:
                self._stato(f"Errore: {e}")
                log.warning("Sincronizzazione cloud: %s", e)
            except Exception as e:
                self._stato(f"Errore: {e}")
                log.exception("Errore sincronizzazione cloud")
            self.sveglia.wait(INTERVALLO_S)
            self.sveglia.clear()

    def ciclo(self):
        url, token = configurazione()
        if not url or not token:
            self._stato("Non configurata")
            return
        importate = self._importa_nuove(url, token)
        self.script_da_aggiornare = False
        note = self._importa_note(url, token)
        foto = self._importa_cambi_foto(url, token)
        operazioni = self._importa_operazioni(url, token)
        self._elimina_foto(url, token)
        if not self._foto_orfane_controllate:
            self._pulisci_foto_orfane(url, token)
        self._pubblica_inventario(url, token, forza=importate > 0 or note > 0 or foto > 0 or operazioni > 0)
        testo = f"OK — ultimo controllo {datetime.now().strftime('%H:%M:%S')}"
        if self.script_da_aggiornare:
            testo += " — aggiorna lo script su Google Drive (note, foto e modifiche dal telefono)"
        self._stato(testo)

    def _importa_nuove(self, url, token) -> int:
        nuove = chiama(url, token, "leggi_nuove").get("nuove") or []
        if not nuove:
            return 0
        esiti = []
        for b in nuove:
            idt = str(b.get("id_telefono") or "")
            if not idt:
                continue
            gia_importata = db.get_import_telefono(idt) is not None
            try:
                riga = db.importa_bobina_da_telefono(idt, b.get("numero_proposto"), dati_bobina_da_telefono(b, idt))
            except Exception as e:
                log.exception("Import bobina dal telefono fallito")
                esiti.append({"id_telefono": idt, "esito": "ERRORE", "messaggio": str(e)})
                continue
            bob = db.get_bobina(riga["bobina_id"])
            descr = f"{bob['marca']} {bob['materiale']} {bob['colore_nome']}".strip() if bob else ""
            esiti.append({"id_telefono": idt, "esito": "IMPORTATA", "numero_assegnato": riga["numero_bobina"],
                          "numero_proposto": b.get("numero_proposto"), "descrizione": descr})
            if gia_importata:
                log.info("Bobina %s gia' importata come #%s: confermo di nuovo", idt, riga["numero_bobina"])
                continue
            cambiato = str(b.get("numero_proposto")) != str(riga["numero_bobina"])
            msg = f"Bobina dal telefono importata: #{riga['numero_bobina']:02d} {descr}"
            if cambiato:
                msg += f" (il #{b.get('numero_proposto')} era occupato: scrivi #{riga['numero_bobina']:02d} sulla flangia)"
            log.info(msg)
            self.coda.put(("log", msg))
            self.coda.put(("notifica", "Nuova bobina dal telefono", msg))
        chiama(url, token, "conferma_nuove", esiti=esiti)
        self.coda.put(("db_changed",))
        return len(esiti)

    def _importa_note(self, url, token) -> int:
        """Note scritte dal telefono: registrate nel magazzino (vince l'ultima modifica)."""
        try:
            note = chiama(url, token, "leggi_note").get("note") or []
        except ErroreCloud as e:
            if _azione_mancante(e):
                self.script_da_aggiornare = True
                return 0
            raise
        if not note:
            return 0
        fatte = []
        for n in note:
            try:
                bid = int(n.get("bobina_id"))
            except (TypeError, ValueError):
                continue
            b = db.get_bobina(bid)
            if b and b["attiva"]:
                db.set_note(bid, str(n.get("note") or ""))
                msg = f"Nota della bobina #{b['numero_bobina']:02d} aggiornata dal telefono"
                log.info(msg)
                self.coda.put(("log", msg))
            fatte.append(bid)   # bobine esaurite: la nota viene scartata
        chiama(url, token, "conferma_note", bobine=fatte)
        self.coda.put(("db_changed",))
        return len(fatte)

    def _importa_cambi_foto(self, url, token) -> int:
        """Foto cambiate o tolte dal telefono su bobine gia' registrate."""
        try:
            cambi = chiama(url, token, "leggi_cambi_foto").get("cambi") or []
        except ErroreCloud as e:
            if _azione_mancante(e):
                self.script_da_aggiornare = True
                return 0
            raise
        if not cambi:
            return 0
        fatte = []
        for c in cambi:
            try:
                bid = int(c.get("bobina_id"))
            except (TypeError, ValueError):
                continue
            nuova = str(c.get("foto") or "")
            if db.sostituisci_foto(bid, nuova):
                b = db.get_bobina(bid)
                azione = "aggiornata" if nuova else "tolta"
                msg = f"Foto della bobina #{b['numero_bobina']:02d} {azione} dal telefono"
                log.info(msg)
                self.coda.put(("log", msg))
            fatte.append(bid)
        chiama(url, token, "conferma_cambi_foto", bobine=fatte)
        self.coda.put(("db_changed",))
        return len(fatte)

    def _importa_operazioni(self, url, token) -> int:
        """Modifiche fatte dal telefono: elimina, ricalibra, essiccata (in ordine di data)."""
        try:
            ops = chiama(url, token, "leggi_operazioni").get("operazioni") or []
        except ErroreCloud as e:
            if _azione_mancante(e):
                self.script_da_aggiornare = True
                return 0
            raise
        if not ops:
            return 0
        fatte = []
        for op in sorted(ops, key=lambda o: str(o.get("data") or "")):
            oid = str(op.get("id") or "")
            if not oid:
                continue
            try:
                msg = applica_operazione(op)
            except Exception as e:
                log.exception("Operazione dal telefono non applicata: %s", op)
                msg = f"Modifica dal telefono non applicata: {e}"
            if msg:
                log.info(msg)
                self.coda.put(("log", msg))
            fatte.append(oid)
        chiama(url, token, "conferma_operazioni", id=fatte)
        self.coda.put(("db_changed",))
        return len(fatte)

    def _pulisci_foto_orfane(self, url, token):
        """All'avvio: fa cancellare da Drive le foto che non appartengono a nessuna bobina (rimaste, per
        esempio, dopo aver reinstallato il programma da zero). Lo script tiene comunque quelle ancora in
        attesa del PC e quelle caricate nell'ultima ora; le altre finiscono nel cestino di Drive."""
        try:
            r = chiama(url, token, "pulisci_foto", in_uso=db.get_foto_in_uso())
        except ErroreCloud as e:
            if _azione_mancante(e):
                self.script_da_aggiornare = True
                self._foto_orfane_controllate = True
                return
            raise
        self._foto_orfane_controllate = True
        eliminate = r.get("eliminate") or []
        if eliminate:
            msg = f"Foto senza bobina eliminate da Google Drive: {len(eliminate)}"
            log.info("%s (%s)", msg, ", ".join(eliminate))
            self.coda.put(("log", msg))

    def _elimina_foto(self, url, token):
        """Cancella da Drive le foto delle bobine esaurite."""
        nomi = db.get_foto_da_eliminare()
        if not nomi:
            return
        try:
            r = chiama(url, token, "elimina_foto", nomi=nomi)
        except ErroreCloud as e:
            if _azione_mancante(e):
                self.script_da_aggiornare = True
                return
            raise
        db.rimuovi_foto_da_eliminare(nomi)
        log.info("Foto eliminate da Drive: %s", ", ".join(r.get("eliminate") or nomi))

    def _pubblica_inventario(self, url, token, forza=False):
        inv = costruisci_inventario()
        h = hashlib.sha1(json.dumps(inv, sort_keys=True).encode("utf-8")).hexdigest()
        scaduto = time.monotonic() - self._ultima_pubblicazione > RIPUBBLICA_S
        if not forza and h == self._ultimo_hash and not scaduto:
            return
        inv["aggiornato"] = datetime.now().isoformat(timespec="seconds")
        chiama(url, token, "carica_inventario", inventario=inv)
        self._ultimo_hash = h
        self._ultima_pubblicazione = time.monotonic()
        log.info("Inventario pubblicato sul cloud (%d bobine)", len(inv["bobine"]))
