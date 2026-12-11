"""
sync_cloud.py - Sincronizzazione con l'app Android tramite Google Drive (Google Apps Script).

Lo script cloud/MagazzinoSync.gs, pubblicato come "App web" sul tuo account Google, fa da ufficio postale:
  - il PC pubblica l'elenco bobine aggiornato (inventario.json);
  - il telefono registra le bobine nuove (fotografate e lette con Gemini);
  - il PC le importa nel magazzino assegnando il numero e conferma l'esito.

Nessun Wi-Fi locale: PC e telefono parlano solo con Google via internet (HTTPS).
Impostazioni salvate nella tabella `impostazioni`: cloud_url, cloud_token.
"""

import hashlib
import json
import logging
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
        })
    return {"bobine": bobine, "numeri_liberi": db.get_riepilogo_numeri(10)["liberi"],
            "materiali": list(db.MATERIALI)}


def _num(v, predefinito):
    try:
        x = float(str(v).replace(",", "."))
        return x if x >= 0 else predefinito
    except (TypeError, ValueError):
        return predefinito


def dati_bobina_da_telefono(b: dict) -> dict:
    """Converte il JSON inviato dal telefono nei parametri di db.aggiungi_bobina."""
    netto = _num(b.get("peso_netto_iniziale_g"), 1000.0) or 1000.0
    tara = _num(b.get("peso_tara_g"), 200.0)
    residuo = netto
    lordo = _num(b.get("peso_lordo_g"), 0.0)
    if lordo > 0:
        residuo = max(0.0, lordo - tara)
    materiale = str(b.get("materiale") or "").strip().upper()
    if materiale not in db.MATERIALI:
        materiale = "ALTRO"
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
    }


class SincroniaCloud(threading.Thread):
    def __init__(self, coda):
        super().__init__(name="Cloud", daemon=True)
        self.coda = coda
        self.stop_event = threading.Event()
        self.sveglia = threading.Event()
        self._ultimo_hash = None
        self._ultima_pubblicazione = 0.0
        self.stato = "Non configurata"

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
        self._pubblica_inventario(url, token, forza=importate > 0)
        self._stato(f"OK — ultimo controllo {datetime.now().strftime('%H:%M:%S')}")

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
                riga = db.importa_bobina_da_telefono(idt, b.get("numero_proposto"), dati_bobina_da_telefono(b))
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
