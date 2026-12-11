"""
popup_conferma.py - "Script di post-elaborazione" lanciato da PrusaSlicer.

PrusaSlicer lo esegue con il percorso del G-code temporaneo in sys.argv[1] e
attende la fine del processo:
  - exit code 0 -> PrusaSlicer prosegue con l'invio a Prusa Connect / esportazione;
  - exit code 1 -> PrusaSlicer annulla l'operazione.

Funzionamento:
  1. analizza il G-code;
  2. passa i dati alla finestra principale (magazzino_app.py, avviata se serve) con il
     messaggio TCP "CONFERMA <json>\\n" e resta in attesa della risposta OK/ANNULLA/SALTA;
  3. se l'app non e' raggiungibile, mostra lo stesso pannello in un popup autonomo (riserva).
"""

import json
import logging
import os
import socket
import subprocess
import sys
import time

FROZEN = getattr(sys, "frozen", False)  # True se eseguito come MagazzinoFilamenti.exe
if FROZEN:
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

LOG_PATH = os.path.join(BASE_DIR, "popup_conferma.log")
logging.basicConfig(
    filename=LOG_PATH, level=logging.INFO, encoding="utf-8",
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("popup")

import customtkinter as ctk  # noqa: E402

import database as db  # noqa: E402
from gcode_parser import analizza_file_stampa  # noqa: E402
from pannello_conferma import PannelloConferma, imposta_icona_finestra  # noqa: E402

APP_PORT = 54321
APP_SCRIPT = os.path.join(BASE_DIR, "magazzino_app.py")
ATTESA_AVVIO_APP_S = 40  # l'.exe onefile impiega qualche secondo ad avviarsi
ESITI_VALIDI = ("OK", "ANNULLA", "SALTA")

COLORE_SFONDO = "#1E1E1E"


# ---------------------------------------------------------------------------
# Avvio/notifica dell'applicazione principale
# ---------------------------------------------------------------------------
def app_attiva(messaggio: bytes = b"REFRESH") -> bool:
    try:
        with socket.create_connection(("127.0.0.1", APP_PORT), timeout=1.0) as s:
            s.sendall(messaggio)
        return True
    except OSError:
        return False


def avvia_app(minimizzata: bool = False) -> None:
    """Avvia magazzino_app in un processo separato e indipendente da PrusaSlicer.
    Di default la finestra si apre visibile (scheda Stampanti Live)."""
    opzioni = ["--minimized"] if minimizzata else []
    exe = sys.executable
    cartella, nome = os.path.split(exe)
    if nome.lower() == "python.exe":
        candidato = os.path.join(cartella, "pythonw.exe")
        if os.path.exists(candidato):
            exe = candidato
    kwargs = dict(
        cwd=BASE_DIR, close_fds=True,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    if FROZEN:
        # Stesso .exe in modalita' app. PYINSTALLER_RESET_ENVIRONMENT evita che il figlio riusi
        # la cartella temporanea del popup, che viene cancellata quando il popup termina.
        comando = [sys.executable] + opzioni
        kwargs["env"] = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    else:
        comando = [exe, APP_SCRIPT] + opzioni
    # I flussi standard NON vengono ereditati: PrusaSlicer non resta in attesa del figlio.
    subprocess.Popen(comando, **kwargs)
    log.info("Avviata app: %s", comando)


def _porta_aperta() -> bool:
    try:
        socket.create_connection(("127.0.0.1", APP_PORT), timeout=0.5).close()
        return True
    except OSError:
        return False


def richiedi_conferma_all_app(info: dict):
    """Chiede la conferma alla finestra principale e attende la scelta dell'utente.
    Restituisce "OK" / "ANNULLA" / "SALTA", oppure None se l'app non e' raggiungibile."""
    if not _porta_aperta():
        avvia_app(minimizzata=True)  # si mostrera' da sola alla ricezione della richiesta
        scadenza = time.monotonic() + ATTESA_AVVIO_APP_S
        while not _porta_aperta():
            if time.monotonic() > scadenza:
                log.warning("L'app non si e' avviata entro %s s", ATTESA_AVVIO_APP_S)
                return None
            time.sleep(0.3)
    try:
        with socket.create_connection(("127.0.0.1", APP_PORT), timeout=5.0) as s:
            s.sendall(b"CONFERMA " + json.dumps(info, ensure_ascii=True).encode("ascii") + b"\n")
            s.settimeout(None)  # attesa senza limite: e' l'utente a decidere
            dati = b""
            while b"\n" not in dati:
                pezzo = s.recv(256)
                if not pezzo:
                    break
                dati += pezzo
    except OSError as e:
        log.warning("Comunicazione con l'app fallita: %s", e)
        return None
    esito = dati.decode("ascii", errors="ignore").strip().upper()
    if esito not in ESITI_VALIDI:
        log.warning("Risposta non valida dall'app (%r): uso il popup autonomo", esito)
        return None
    log.info("Esito dalla finestra principale: %s", esito)
    return esito


# ---------------------------------------------------------------------------
# Popup autonomo (riserva se la finestra principale non e' raggiungibile)
# ---------------------------------------------------------------------------
class PopupConferma(ctk.CTk):
    def __init__(self, info: dict):
        super().__init__(fg_color=COLORE_SFONDO)
        self.info = info
        self.exit_code = 1
        self.title("Conferma stampa - Magazzino Filamenti")
        imposta_icona_finestra(self)
        self.resizable(False, False)
        self.pannello = PannelloConferma(self, info, self._on_esito)
        self.pannello.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.pannello.annulla)
        self.bind("<Escape>", lambda e: self.pannello.annulla())
        self._centra(600, 660)
        self.attributes("-topmost", True)
        self.lift()
        self.after(150, self._porta_in_primo_piano)

    # API mantenuta per compatibilita' (test e chiamate esterne)
    def conferma(self):
        self.pannello.conferma()

    def annulla(self):
        self.pannello.annulla()

    def salta(self):
        self.pannello.salta()

    def _on_esito(self, esito):
        if esito == "OK":
            try:
                # Apre subito la finestra principale (scheda Live)
                if not app_attiva(b"SHOW_LIVE"):
                    avvia_app()
            except Exception:
                log.exception("Impossibile avviare magazzino_app.py")
        self._chiudi(1 if esito == "ANNULLA" else 0)

    def _centra(self, w, h):
        self.update_idletasks()
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")

    def _porta_in_primo_piano(self):
        self.attributes("-topmost", True)
        self.lift()
        self.focus_force()

    def _chiudi(self, codice):
        self.exit_code = codice
        # withdraw + quit (non destroy): evita errori Tcl di callback pendenti su stderr,
        # che PrusaSlicer mostrerebbe nel messaggio di errore in caso di annullamento.
        self.withdraw()
        self.quit()


def main() -> int:
    if len(sys.argv) < 2:
        log.error("Avviato senza file G-code")
        return 1
    percorso = sys.argv[1]
    try:
        db.init_db()
        info = analizza_file_stampa(percorso)
        log.info("Analisi %s -> %s", percorso, info)
    except Exception:
        # Un errore interno non deve mai bloccare la stampa: fail-open.
        log.exception("Errore inatteso in fase di analisi: lascio proseguire PrusaSlicer")
        return 0
    # 1) conferma dentro la finestra principale
    try:
        esito = richiedi_conferma_all_app(info)
    except Exception:
        log.exception("Errore nella richiesta alla finestra principale")
        esito = None
    if esito is not None:
        return 1 if esito == "ANNULLA" else 0
    # 2) riserva: popup autonomo
    log.info("Finestra principale non raggiungibile: apro il popup autonomo")
    ctk.set_appearance_mode("dark")
    app = PopupConferma(info)
    app.mainloop()
    return app.exit_code


if __name__ == "__main__":
    sys.exit(main())
