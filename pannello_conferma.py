"""
pannello_conferma.py - Pannello di conferma pre-stampa (dati del file, stampante, bobina,
semaforo disponibilita', pulsanti).

E' un CTkFrame riutilizzabile:
  - dentro la finestra principale di magazzino_app.py (caso normale);
  - dentro il popup autonomo di popup_conferma.py (riserva se l'app non risponde).

Esiti passati alla callback on_esito: "OK" (conferma, prenotazione gia' salvata),
"ANNULLA" (blocca l'invio), "SALTA" (invia senza registrare nulla).
"""

import logging
import os
import sys

import customtkinter as ctk

import database as db

log = logging.getLogger("conferma")

COLORE_CARD = "#2A2A2A"
COLORE_ACCENTO = "#FF6B00"
COLORE_ACCENTO_HOVER = "#CC5600"
COLORE_OK = "#1E7D32"
COLORE_KO = "#B71C1C"

# Icone dell'app: nell'.exe PyInstaller stanno nella cartella temporanea _MEIPASS, altrimenti
# accanto ai sorgenti (NON in BASE_DIR, che nell'.exe e' la cartella dell'eseguibile).
RISORSE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
ICONA_ICO = os.path.join(RISORSE_DIR, "icona.ico")
ICONA_PNG = os.path.join(RISORSE_DIR, "icona.png")


def imposta_icona_finestra(finestra) -> None:
    """Icona della bobina nella barra del titolo e nella barra delle applicazioni."""
    try:
        if os.name == "nt" and os.path.exists(ICONA_ICO):
            finestra.iconbitmap(ICONA_ICO)
    except Exception:
        log.debug("Icona finestra non impostata", exc_info=True)


def _compatto(testo: str) -> str:
    return "".join(c for c in (testo or "").lower() if c.isalnum())


def scegli_stampante(info: dict, stampanti: list):
    """Id della stampante da preselezionare per il G-code e True se dedotta dal file.
    Ordine: nome della stampante contenuto nel profilo PrusaSlicer, unica stampante del tipo
    rilevato (Prusa/Klipper), id rilevato dal parser; altrimenti la prima."""
    if not stampanti:
        return None, False
    profilo = info.get("profilo_stampante") or ""
    if profilo:
        for st in stampanti:
            nome = _compatto(st["nome"])
            varianti = {nome, nome.replace("prusa", "")}
            if any(len(v) >= 4 and v in profilo for v in varianti):
                return st["id"], True
    tipo = info.get("tipo_rilevato")
    stesso_tipo = [st for st in stampanti if st["tipo_api"] == tipo]
    if len(stesso_tipo) == 1:
        return stesso_tipo[0]["id"], True
    rilevata = info.get("stampante_rilevata")
    if any(st["id"] == rilevata for st in stampanti):
        return rilevata, True
    return (stesso_tipo or stampanti)[0]["id"], False


def salva_prenotazione(info: dict, stampante_id: str, bobina: dict):
    grammi = float(info.get("grammi_richiesti") or 0.0)
    pid = db.crea_prenotazione(stampante_id, info.get("nome_file", ""), bobina["id"] if bobina else None,
                               grammi, info.get("materiale", ""))
    log.info("Prenotazione %s: %s su %s, bobina %s, %.1f g", pid, info.get("nome_file"), stampante_id,
             bobina["numero_bobina"] if bobina else None, grammi)
    return pid


class PannelloConferma(ctk.CTkFrame):
    def __init__(self, master, info: dict, on_esito, sottotitolo: str = "", **kwargs):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(master, **kwargs)
        self.info = info
        self.on_esito = on_esito
        self._concluso = False
        self.grammi = float(info.get("grammi_richiesti") or 0.0)
        self.etichette = {db.etichetta_bobina(b): b for b in db.get_bobine_attive()}
        self.stampanti = db.get_stampanti()
        self.nome_to_id = {}
        for st in self.stampanti:  # nomi uguali: si distinguono con l'id
            chiave = st["nome"] if st["nome"] not in self.nome_to_id else f"{st['nome']} ({st['id']})"
            self.nome_to_id[chiave] = st["id"]
        self._costruisci(sottotitolo)

    # -- layout -------------------------------------------------------------
    def _costruisci(self, sottotitolo):
        pad = {"padx": 20}
        ctk.CTkLabel(self, text="Controllo filamento prima dell'invio",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=COLORE_ACCENTO).pack(pady=(18, 2), **pad)
        if sottotitolo:
            ctk.CTkLabel(self, text=sottotitolo, font=ctk.CTkFont(size=12),
                         text_color="#AAAAAA").pack(pady=(0, 4), **pad)

        card = ctk.CTkFrame(self, fg_color=COLORE_CARD, corner_radius=10)
        card.pack(fill="x", pady=6, **pad)
        materiale = self.info.get("materiale") or "n.d."
        tempo = self.info.get("tempo_stimato") or "n.d."
        ctk.CTkLabel(card, text=self.info.get("nome_file") or "(file senza nome)",
                     font=ctk.CTkFont(size=13, weight="bold"), wraplength=540,
                     justify="left").pack(anchor="w", padx=14, pady=(10, 2))
        ctk.CTkLabel(card, text=f"Materiale: {materiale}     Tempo stimato: {tempo}",
                     font=ctk.CTkFont(size=13)).pack(anchor="w", padx=14)
        testo_g = f"{self.grammi:.2f} g" if self.grammi < 100 else f"{self.grammi:.1f} g"
        ctk.CTkLabel(card, text=testo_g, font=ctk.CTkFont(size=44, weight="bold"),
                     text_color=COLORE_ACCENTO).pack(pady=(4, 0))
        ctk.CTkLabel(card, text="filamento totale richiesto", font=ctk.CTkFont(size=12),
                     text_color="#AAAAAA").pack(pady=(0, 10))
        if self.grammi <= 0:
            ctk.CTkLabel(card, text="Impossibile leggere i grammi dal G-code.",
                         text_color="#FFB74D").pack(pady=(0, 8))

        ctk.CTkLabel(self, text="Stampante", anchor="w").pack(fill="x", pady=(10, 2), **pad)
        sid, rilevata = scegli_stampante(self.info, self.stampanti)
        nomi = list(self.nome_to_id.keys())
        if not nomi:
            nomi = ["Nessuna stampante configurata"]
            rilevata = False
        self.var_stampante = ctk.StringVar(
            value=next((n for n, i in self.nome_to_id.items() if i == sid), nomi[0]))
        if len(nomi) <= 3:
            ctk.CTkSegmentedButton(
                self, values=nomi, variable=self.var_stampante,
                command=self._on_stampante, selected_color=COLORE_ACCENTO,
                selected_hover_color=COLORE_ACCENTO_HOVER, height=34,
            ).pack(fill="x", **pad)
        else:
            ctk.CTkOptionMenu(
                self, values=nomi, variable=self.var_stampante, command=self._on_stampante,
                fg_color=COLORE_CARD, button_color=COLORE_ACCENTO, button_hover_color=COLORE_ACCENTO_HOVER,
                dynamic_resizing=False, height=34, width=560,
            ).pack(fill="x", **pad)
        if rilevata:
            ctk.CTkLabel(self, text="(rilevata automaticamente dal G-code)", font=ctk.CTkFont(size=11),
                         text_color="#888888").pack(anchor="w", **pad)

        ctk.CTkLabel(self, text="Bobina montata", anchor="w").pack(fill="x", pady=(10, 2), **pad)
        valori = list(self.etichette.keys()) or ["Nessuna bobina attiva in magazzino"]
        self.var_bobina = ctk.StringVar(value=valori[0])
        ctk.CTkOptionMenu(
            self, values=valori, variable=self.var_bobina, command=lambda _v: self._aggiorna_semaforo(),
            fg_color=COLORE_CARD, button_color=COLORE_ACCENTO, button_hover_color=COLORE_ACCENTO_HOVER,
            dynamic_resizing=False, height=34, width=560,
        ).pack(fill="x", **pad)

        self.semaforo = ctk.CTkFrame(self, corner_radius=10, height=70)
        self.semaforo.pack(fill="x", pady=14, **pad)
        self.lbl_semaforo = ctk.CTkLabel(self.semaforo, text="", font=ctk.CTkFont(size=15, weight="bold"),
                                         text_color="white", wraplength=540)
        self.lbl_semaforo.pack(padx=12, pady=16)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(4, 16), **pad)
        self.btn_conferma = ctk.CTkButton(
            bar, text="Conferma e Invia a Connect", height=42, fg_color=COLORE_ACCENTO,
            hover_color=COLORE_ACCENTO_HOVER, font=ctk.CTkFont(size=14, weight="bold"),
            command=self.conferma,
        )
        self.btn_conferma.pack(fill="x", pady=(0, 8))
        riga = ctk.CTkFrame(bar, fg_color="transparent")
        riga.pack(fill="x")
        ctk.CTkButton(riga, text="Annulla Invio", height=36, fg_color="#5A1E1E", hover_color=COLORE_KO,
                      command=self.annulla).pack(side="left", expand=True, fill="x", padx=(0, 4))
        ctk.CTkButton(riga, text="Salta controllo", height=36, fg_color="#3A3A3A", hover_color="#4A4A4A",
                      command=self.salta).pack(side="left", expand=True, fill="x", padx=(4, 0))

        self._on_stampante(self.var_stampante.get())

    # -- logica -------------------------------------------------------------
    def bobina_selezionata(self):
        return self.etichette.get(self.var_bobina.get())

    def stampante_selezionata(self):
        return self.nome_to_id.get(self.var_stampante.get())

    def _on_stampante(self, _nome):
        """Preseleziona la bobina attiva della stampante scelta."""
        sid = self.stampante_selezionata()
        st = db.get_stampante(sid) if sid else None
        if st and st.get("bobina_attiva_id"):
            for etichetta, b in self.etichette.items():
                if b["id"] == st["bobina_attiva_id"]:
                    self.var_bobina.set(etichetta)
                    break
        self._aggiorna_semaforo()

    def _aggiorna_semaforo(self):
        b = self.bobina_selezionata()
        if b is None:
            self.semaforo.configure(fg_color="#5A4A1E")
            self.lbl_semaforo.configure(text="Nessuna bobina selezionata: aggiungine una dal Magazzino\n"
                                             "oppure usa 'Salta controllo'.")
            self.btn_conferma.configure(state="disabled")
            return
        self.btn_conferma.configure(state="normal")
        residuo_dopo = float(b["peso_residuo_g"] or 0.0) - self.grammi
        if residuo_dopo >= 0:
            self.semaforo.configure(fg_color=COLORE_OK)
            self.lbl_semaforo.configure(
                text=f"OK — Resteranno {residuo_dopo:.1f} g sulla bobina #{b['numero_bobina']:02d}")
        else:
            self.semaforo.configure(fg_color=COLORE_KO)
            self.lbl_semaforo.configure(
                text=f"ATTENZIONE: Filamento insufficiente! Mancano {abs(residuo_dopo):.1f} g")

    def _esito(self, esito: str):
        if self._concluso:
            return
        self._concluso = True
        self.on_esito(esito)

    def conferma(self):
        try:
            if self.stampante_selezionata():
                salva_prenotazione(self.info, self.stampante_selezionata(), self.bobina_selezionata())
            else:
                log.info("Nessuna stampante configurata: prenotazione non salvata")
        except Exception:
            log.exception("Errore salvataggio prenotazione")
        self._esito("OK")

    def annulla(self):
        log.info("Invio annullato dall'utente")
        self._esito("ANNULLA")

    def salta(self):
        log.info("Controllo saltato dall'utente")
        self._esito("SALTA")


class PannelloStampaRilevata(ctk.CTkFrame):
    """Pagina "Stampa rilevata": stampa fatta dal display o a PC spento, l'utente sceglie la bobina
    usata (predefinita: l'ultima usata sulla stampante). on_esito(azione, bobina_id, grammi) con
    azione "CONFERMA", "NON_SCALARE" o "DOPO"."""

    def __init__(self, master, stampa: dict, on_esito, posizione: str = "", **kwargs):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(master, **kwargs)
        self.stampa = stampa
        self.on_esito = on_esito
        self._concluso = False
        self.etichette = {db.etichetta_bobina(b): b for b in db.get_bobine_attive()}
        self._costruisci(posizione)

    def _costruisci(self, posizione):
        p = self.stampa
        pad = {"padx": 20}
        titolo = "Stampa rilevata" + (f"  ({posizione})" if posizione else "")
        ctk.CTkLabel(self, text=titolo, font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=COLORE_ACCENTO).pack(pady=(18, 2), **pad)
        ctk.CTkLabel(self, text="Seleziona la bobina con la quale e' stata effettuata la stampa",
                     font=ctk.CTkFont(size=13), text_color="#CCCCCC").pack(pady=(0, 6), **pad)

        card = ctk.CTkFrame(self, fg_color=COLORE_CARD, corner_radius=10)
        card.pack(fill="x", pady=6, **pad)
        ctk.CTkLabel(card, text=p.get("nome_file") or "(file senza nome)", font=ctk.CTkFont(size=13, weight="bold"),
                     wraplength=540, justify="left").pack(anchor="w", padx=14, pady=(10, 2))
        quando = (p.get("data_ora") or "").replace("T", " ")[:16]
        ctk.CTkLabel(card, text=f"Stampante: {p.get('stampante_nome')}     Rilevata: {quando}",
                     font=ctk.CTkFont(size=13)).pack(anchor="w", padx=14)
        esito = p.get("esito") or ""
        colore_esito = "#66BB6A" if esito == "COMPLETATA" else "#FFA726"
        ctk.CTkLabel(card, text=f"{esito}  {float(p.get('percentuale') or 0):.0f}%", text_color=colore_esito,
                     font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", padx=14, pady=(2, 0))
        riga_g = ctk.CTkFrame(card, fg_color="transparent")
        riga_g.pack(pady=(6, 12))
        ctk.CTkLabel(riga_g, text="Grammi consumati:", font=ctk.CTkFont(size=14)).pack(side="left", padx=(0, 8))
        self.var_grammi = ctk.StringVar(value=f"{float(p.get('grammi') or 0):.2f}")
        self.var_grammi.trace_add("write", lambda *_: self._aggiorna_semaforo())
        ctk.CTkEntry(riga_g, textvariable=self.var_grammi, width=110, justify="center",
                     font=ctk.CTkFont(size=22, weight="bold"), text_color=COLORE_ACCENTO).pack(side="left")
        ctk.CTkLabel(riga_g, text="g", font=ctk.CTkFont(size=18)).pack(side="left", padx=(6, 0))
        if not float(p.get("grammi") or 0):
            ctk.CTkLabel(card, text="Grammi non letti dal file: inseriscili a mano se li conosci.",
                         text_color="#FFB74D").pack(pady=(0, 8))

        ctk.CTkLabel(self, text="Bobina usata", anchor="w").pack(fill="x", pady=(10, 2), **pad)
        valori = list(self.etichette.keys()) or ["Nessuna bobina attiva in magazzino"]
        self.var_bobina = ctk.StringVar(value=valori[0])
        predefinita = p.get("bobina_proposta_id")
        if predefinita not in {b["id"] for b in self.etichette.values()}:
            predefinita = db.ultima_bobina_usata(p.get("stampante_id"))
        for etichetta, b in self.etichette.items():
            if b["id"] == predefinita:
                self.var_bobina.set(etichetta)
                break
        ctk.CTkOptionMenu(
            self, values=valori, variable=self.var_bobina, command=lambda _v: self._aggiorna_semaforo(),
            fg_color=COLORE_CARD, button_color=COLORE_ACCENTO, button_hover_color=COLORE_ACCENTO_HOVER,
            dynamic_resizing=False, height=34, width=560,
        ).pack(fill="x", **pad)
        if predefinita is not None:
            ctk.CTkLabel(self, text="(preselezionata l'ultima bobina usata su questa stampante)",
                         font=ctk.CTkFont(size=11), text_color="#888888").pack(anchor="w", **pad)

        self.semaforo = ctk.CTkFrame(self, corner_radius=10)
        self.semaforo.pack(fill="x", pady=12, **pad)
        self.lbl_semaforo = ctk.CTkLabel(self.semaforo, text="", font=ctk.CTkFont(size=14, weight="bold"),
                                         text_color="white", wraplength=540)
        self.lbl_semaforo.pack(padx=12, pady=12)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(4, 16), **pad)
        self.btn_conferma = ctk.CTkButton(bar, text="Conferma e scala dalla bobina", height=42,
                                          fg_color=COLORE_ACCENTO, hover_color=COLORE_ACCENTO_HOVER,
                                          font=ctk.CTkFont(size=14, weight="bold"), command=self.conferma)
        self.btn_conferma.pack(fill="x", pady=(0, 8))
        riga = ctk.CTkFrame(bar, fg_color="transparent")
        riga.pack(fill="x")
        ctk.CTkButton(riga, text="Non scalare", height=36, fg_color="#5A1E1E", hover_color=COLORE_KO,
                      command=self.non_scalare).pack(side="left", expand=True, fill="x", padx=(0, 4))
        ctk.CTkButton(riga, text="Decidi dopo", height=36, fg_color="#3A3A3A", hover_color="#4A4A4A",
                      command=lambda: self._esito("DOPO", None, None)).pack(side="left", expand=True,
                                                                            fill="x", padx=(4, 0))
        self._aggiorna_semaforo()

    def _grammi(self):
        try:
            g = float(self.var_grammi.get().strip().replace(",", "."))
            return g if g >= 0 else None
        except ValueError:
            return None

    def _aggiorna_semaforo(self):
        b = self.etichette.get(self.var_bobina.get())
        g = self._grammi()
        if b is None or g is None:
            self.semaforo.configure(fg_color="#5A4A1E")
            self.lbl_semaforo.configure(text="Nessuna bobina selezionata: aggiungine una dal Magazzino"
                                        if b is None else "Grammi non validi")
            self.btn_conferma.configure(state="disabled")
            return
        self.btn_conferma.configure(state="normal")
        dopo = float(b["peso_residuo_g"] or 0.0) - g
        if dopo >= 0:
            self.semaforo.configure(fg_color=COLORE_OK)
            self.lbl_semaforo.configure(text=f"Resteranno {dopo:.1f} g sulla bobina #{b['numero_bobina']:02d}")
        else:
            self.semaforo.configure(fg_color=COLORE_KO)
            self.lbl_semaforo.configure(text=f"La bobina #{b['numero_bobina']:02d} andrebbe sotto zero di "
                                             f"{abs(dopo):.1f} g: controlla la bobina scelta")

    def _esito(self, azione, bobina_id, grammi):
        if self._concluso:
            return
        self._concluso = True
        self.on_esito(azione, bobina_id, grammi)

    def conferma(self):
        b = self.etichette.get(self.var_bobina.get())
        g = self._grammi()
        if b is None or g is None:
            return
        self._esito("CONFERMA", b["id"], g)

    def non_scalare(self):
        self._esito("NON_SCALARE", None, None)
