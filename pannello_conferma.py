"""
pannello_conferma.py - Pannello di conferma pre-stampa (dati del file, stampante, bobina,
semaforo disponibilita', pulsanti).

E' un CTkFrame riutilizzabile:
  - dentro la finestra principale di magazzino_app.py (caso normale);
  - dentro il popup autonomo di popup_conferma.py (riserva se l'app non risponde).

Esiti passati alla callback on_esito: "OK" (conferma, prenotazione gia' salvata),
"ANNULLA" (blocca l'invio), "SALTA" (invia senza scalare il filamento).
"""

import logging
import os
import sys

import customtkinter as ctk
from PIL import Image, ImageChops

import database as db
from lingue import tr


def _freccia_menu_a_linea():
    """La freccia dei menu a tendina di customtkinter, su Windows, e' disegnata con un carattere del font
    "CustomTkinter_shapes_font" che lascia dei puntini sopra la freccia. La disegniamo sempre come linea."""
    try:
        import tkinter
        from customtkinter.windows.widgets.core_rendering.draw_engine import DrawEngine
    except Exception:
        return
    if getattr(DrawEngine, "_freccia_a_linea", False):
        return

    def draw_dropdown_arrow(self, x_position, y_position, size):
        x, y, size = round(x_position), round(y_position), round(size)
        nuova = False
        vecchia = self._canvas.find_withtag("dropdown_arrow")
        if vecchia and self._canvas.type(vecchia[0]) != "line":
            self._canvas.delete("dropdown_arrow")
            vecchia = ()
        if not vecchia:
            self._canvas.create_line(0, 0, 0, 0, tags="dropdown_arrow", width=max(2, round(size / 4)),
                                     joinstyle=tkinter.ROUND, capstyle=tkinter.ROUND)
            self._canvas.tag_raise("dropdown_arrow")
            nuova = True
        self._canvas.coords("dropdown_arrow", x - size / 2.6, y - size / 6, x, y + size / 5,
                            x + size / 2.6, y - size / 6)
        return nuova

    DrawEngine.draw_dropdown_arrow = draw_dropdown_arrow
    DrawEngine._freccia_a_linea = True


_freccia_menu_a_linea()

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


_IMMAGINI_BOBINA = {}
_BASI_BOBINA = []


def pil_bobina(colore_hex: str):
    """Immagine PIL della bobina con il filo colorato (None se mancano le immagini base)."""
    try:
        if not _BASI_BOBINA:
            _BASI_BOBINA.append(Image.open(os.path.join(RISORSE_DIR, "bobina_corpo.png")).convert("RGBA"))
            _BASI_BOBINA.append(Image.open(os.path.join(RISORSE_DIR, "bobina_filo.png")).convert("RGBA"))
        corpo, filo = _BASI_BOBINA
        h = (colore_hex or "#FF6B00").lstrip("#")
        c = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) if len(h) == 6 else (255, 107, 0)
        if 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2] < 50:  # filo scuro: schiarito un po' per vedere le spire
            c = tuple(min(255, x + 55) for x in c)
        tinto = ImageChops.multiply(Image.new("RGB", filo.size, c), filo.convert("RGB"))
        tinto.putalpha(filo.getchannel("A"))
        img = Image.new("RGBA", corpo.size, (0, 0, 0, 0))
        img.alpha_composite(corpo)
        img.alpha_composite(tinto)
        return img
    except Exception:
        return None


def immagine_bobina(colore_hex: str, altezza: int = 58):
    """Il disegno della bobina dell'icona con il filo del colore indicato (CTkImage, in cache).
    Restituisce None se le immagini base non ci sono."""
    chiave = ((colore_hex or "#FF6B00").upper(), altezza)
    if chiave in _IMMAGINI_BOBINA:
        return _IMMAGINI_BOBINA[chiave]
    img = pil_bobina(colore_hex)
    risultato = None
    if img is not None:
        larghezza = round(altezza * img.width / img.height)
        img = img.resize((larghezza * 3, altezza * 3), Image.LANCZOS)
        risultato = ctk.CTkImage(light_image=img, dark_image=img, size=(larghezza, altezza))
    _IMMAGINI_BOBINA[chiave] = risultato
    return risultato


def _titolo_bobina(b: dict) -> str:
    return f"#{b['numero_bobina']:02d} — {b.get('marca') or ''} {b.get('materiale') or ''} {b.get('colore_nome') or ''}".strip()


def _sotto_bobina(b: dict) -> str:
    residuo = float(b.get("peso_residuo_g") or 0.0)
    netto = float(b.get("peso_netto_iniziale_g") or 0.0)
    perc = f" · {min(100, residuo / netto * 100):.0f}%" if netto > 0 else ""
    return f"{residuo:.1f} g residui{perc}"


class DialogSceltaBobina(ctk.CTkToplevel):
    """Elenco delle bobine come nell'app Android: ricerca, filtro materiale, schede con il disegno
    della bobina colorata. on_scelta(bobina) alla scelta."""

    def __init__(self, master, bobine: list, selezionata_id, materiale: str, on_scelta):
        super().__init__(master, fg_color="#1E1E1E")
        self.bobine = bobine
        self.selezionata_id = selezionata_id
        self.on_scelta = on_scelta
        self.title("Scegli la bobina")
        imposta_icona_finestra(self)
        self.resizable(False, True)
        # solo i tipi delle bobine presenti (con tutti quelli dell'elenco i pulsanti non ci starebbero)
        presenti = {b.get("materiale").upper() for b in bobine if b.get("materiale")}
        elenco = db.get_materiali_menu()
        materiali = ["Tutti"] + [m for m in elenco if m in presenti] + \
            sorted(presenti - set(elenco), key=str.lower)
        if materiale not in materiali or not any((b.get("materiale") or "").upper() == materiale for b in bobine):
            materiale = "Tutti"

        # Senza barra del titolo: bordo arancione, si sposta trascinando il titolo, Esc/Chiudi per uscire.
        self.overrideredirect(True)
        corpo = ctk.CTkFrame(self, fg_color="#1E1E1E", corner_radius=0, border_width=2,
                             border_color=COLORE_ACCENTO)
        corpo.pack(fill="both", expand=True)
        titolo = ctk.CTkLabel(corpo, text="Scegli la bobina", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=COLORE_ACCENTO, cursor="fleur")
        titolo.pack(pady=(14, 6))
        riga = ctk.CTkFrame(corpo, fg_color="transparent")
        riga.pack(fill="x", padx=16)
        self.ent_cerca = ctk.CTkEntry(riga, placeholder_text="Cerca marca, colore, numero", height=36)
        self.ent_cerca.pack(side="left", fill="x", expand=True)
        self.ent_cerca.bind("<KeyRelease>", lambda e: self._filtra())
        ctk.CTkButton(riga, text="🔍", width=44, height=36, fg_color=COLORE_ACCENTO,
                      hover_color=COLORE_ACCENTO_HOVER, command=self._filtra).pack(side="left", padx=(6, 0))
        self.var_mat = ctk.StringVar(value=materiale)
        ctk.CTkSegmentedButton(corpo, values=materiali, variable=self.var_mat, command=lambda _v: self._filtra(),
                               selected_color=COLORE_ACCENTO, selected_hover_color=COLORE_ACCENTO_HOVER,
                               font=ctk.CTkFont(size=12), height=30).pack(fill="x", padx=16, pady=(8, 6))
        self.lista = scorrimento_automatico(
            ctk.CTkScrollableFrame(corpo, fg_color="transparent", width=500, height=380))
        self.lista.pack(fill="both", expand=True, padx=10, pady=(0, 6))
        ctk.CTkButton(corpo, text="Chiudi", height=34, fg_color="#3A3A3A", hover_color="#4A4A4A",
                      command=self.destroy).pack(fill="x", padx=16, pady=(0, 14))
        titolo.bind("<ButtonPress-1>", self._inizio_trascina)
        titolo.bind("<B1-Motion>", self._trascina)
        self.bind("<Escape>", lambda e: self.destroy())
        self._filtra()

        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        try:
            top = master.winfo_toplevel()
            sx, sy, sw, sh = area_schermo(top)
            x = min(max(sx, top.winfo_rootx() + (top.winfo_width() - w) // 2), sx + sw - w)
            y = min(max(sy, top.winfo_rooty() + (top.winfo_height() - h) // 2), sy + sh - h)
            self.geometry(f"+{max(0, x)}+{max(0, y)}")
        except Exception:
            pass
        self.attributes("-topmost", True)
        self.lift()
        self.after(150, self._focus)

    def _focus(self):
        try:
            self.focus_force()
            self.grab_set()
            self.ent_cerca.focus_set()
        except Exception:
            pass

    def _inizio_trascina(self, e):
        self._dx, self._dy = e.x_root - self.winfo_x(), e.y_root - self.winfo_y()

    def _trascina(self, e):
        self.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def _filtra(self):
        for w in self.lista.winfo_children():
            w.destroy()
        testo = self.ent_cerca.get().strip().lower()
        mat = self.var_mat.get()
        trovate = 0
        for b in self.bobine:
            if mat != "Tutti" and (b.get("materiale") or "").upper() != mat.upper():
                continue
            cerca = f"{b['numero_bobina']} #{b['numero_bobina']:02d} {b.get('marca') or ''} " \
                    f"{b.get('materiale') or ''} {b.get('colore_nome') or ''}".lower()
            if testo and testo not in cerca:
                continue
            self._riga(b)
            trovate += 1
        if not trovate:
            ctk.CTkLabel(self.lista, text="Nessuna bobina trovata", text_color="#AAAAAA").pack(pady=30)
        self.after(30, self._aggiorna_scrollbar)

    def _aggiorna_scrollbar(self):
        try:
            self.lista._parent_canvas.yview_moveto(0)
        except Exception:
            pass
        _controlla_scorrimento(self.lista)

    def _riga(self, b):
        scelta = b["id"] == self.selezionata_id
        card = ctk.CTkFrame(self.lista, fg_color=COLORE_CARD, corner_radius=12, cursor="hand2",
                            border_width=2, border_color=COLORE_ACCENTO if scelta else COLORE_CARD)
        card.pack(fill="x", pady=3, padx=(4, 8))
        img = immagine_bobina(b.get("colore_hex"), 46)
        widgets = [card]
        if img is not None:
            widgets.append(ctk.CTkLabel(card, text="", image=img, width=44))
            widgets[-1].pack(side="left", padx=(10, 8), pady=6)
        testi = ctk.CTkFrame(card, fg_color="transparent")
        testi.pack(side="left", fill="x", expand=True, padx=(0, 16), pady=6)
        widgets += [testi,
                    ctk.CTkLabel(testi, text=_titolo_bobina(b), font=ctk.CTkFont(size=14, weight="bold"),
                                 anchor="w"),
                    ctk.CTkLabel(testi, text=_sotto_bobina(b), font=ctk.CTkFont(size=12),
                                 text_color="#AAAAAA", anchor="w")]
        widgets[-2].pack(fill="x")
        widgets[-1].pack(fill="x")
        for w in widgets:
            w.bind("<Button-1>", lambda e, bb=b: self._scegli(bb))

    def _scegli(self, b):
        self.on_scelta(b)
        self.destroy()


class SelettoreBobina(ctk.CTkFrame):
    """La bobina scelta come scheda (disegno colorato, numero, marca, materiale, residuo) con il
    pulsante "Cambia": apre DialogSceltaBobina con ricerca e filtro materiale."""

    def __init__(self, master, bobine: list, on_cambio, materiale: str = "", **kwargs):
        kwargs.setdefault("fg_color", COLORE_CARD)
        kwargs.setdefault("corner_radius", 10)
        super().__init__(master, **kwargs)
        self.bobine = bobine
        self.on_cambio = on_cambio
        self.materiale = (materiale or "").upper()
        self.bobina = None
        self.configure(cursor="hand2")
        self.lbl_img = ctk.CTkLabel(self, text="", width=44)
        self.lbl_img.pack(side="left", padx=(10, 8), pady=6)
        testi = ctk.CTkFrame(self, fg_color="transparent")
        testi.pack(side="left", fill="x", expand=True, pady=6)
        self.lbl_titolo = ctk.CTkLabel(testi, text="", font=ctk.CTkFont(size=14, weight="bold"), anchor="w")
        self.lbl_titolo.pack(fill="x")
        self.lbl_sotto = ctk.CTkLabel(testi, text="", font=ctk.CTkFont(size=12), text_color="#AAAAAA", anchor="w")
        self.lbl_sotto.pack(fill="x")
        self.btn = ctk.CTkButton(self, text="Cambia", width=96, height=34, fg_color=COLORE_ACCENTO,
                                 hover_color=COLORE_ACCENTO_HOVER, font=ctk.CTkFont(size=13, weight="bold"),
                                 command=self.apri)
        self.btn.pack(side="right", padx=10)
        for w in (self, self.lbl_img, testi, self.lbl_titolo, self.lbl_sotto):
            w.bind("<Button-1>", lambda e: self.apri())
        self.imposta(bobine[0]["id"] if bobine else None, avvisa=False)

    def imposta(self, bobina_id, avvisa: bool = True):
        self.bobina = next((b for b in self.bobine if b["id"] == bobina_id), None)
        if self.bobina is None:
            self.lbl_img.configure(image=None)
            self.lbl_titolo.configure(text="Nessuna bobina attiva in magazzino" if not self.bobine
                                      else "Nessuna bobina scelta")
            self.lbl_sotto.configure(text="Aggiungine una dal Magazzino" if not self.bobine else "Premi Cambia")
            self.btn.configure(state="normal" if self.bobine else "disabled")
        else:
            img = immagine_bobina(self.bobina.get("colore_hex"), 46)
            if img is not None:
                self.lbl_img.configure(image=img)
            self.lbl_titolo.configure(text=_titolo_bobina(self.bobina))
            self.lbl_sotto.configure(text=_sotto_bobina(self.bobina))
        if avvisa:
            self.on_cambio()

    def apri(self):
        if not self.bobine:
            return
        DialogSceltaBobina(self, self.bobine, self.bobina["id"] if self.bobina else None, self.materiale,
                           lambda b: self.imposta(b["id"]))


def area_schermo(finestra):
    """Area utile (senza barra delle applicazioni) del monitor della finestra, in pixel reali:
    (sinistra, alto, larghezza, altezza). winfo_screenwidth() con lo zoom di Windows non e' affidabile."""
    try:
        import ctypes
        from ctypes import wintypes

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
        hwnd = ctypes.windll.user32.GetParent(finestra.winfo_id()) or finestra.winfo_id()
        mon = ctypes.windll.user32.MonitorFromWindow(hwnd, 2)
        mi = MONITORINFO(); mi.cbSize = ctypes.sizeof(MONITORINFO)
        if ctypes.windll.user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
            r = mi.rcWork
            return r.left, r.top, r.right - r.left, r.bottom - r.top
    except Exception:
        pass
    return 0, 0, finestra.winfo_vrootwidth(), finestra.winfo_vrootheight()


def _controlla_scorrimento(sf):
    sf._controllo_scorrimento = None
    try:
        canvas = sf._parent_canvas
        if sf.winfo_reqheight() > canvas.winfo_height() + 1:
            if not sf._scrollbar.winfo_ismapped():
                sf._scrollbar.grid()
        elif sf._scrollbar.winfo_ismapped():
            sf._scrollbar.grid_remove()
            canvas.yview_moveto(0)
    except Exception:
        log.debug("Barra di scorrimento non aggiornata", exc_info=True)


def scorrimento_automatico(sf):
    """CTkScrollableFrame con la barra di scorrimento visibile solo quando il contenuto non ci sta."""
    def pianifica(_e=None):
        if getattr(sf, "_controllo_scorrimento", None) is None:
            sf._controllo_scorrimento = sf.after(30, lambda: _controlla_scorrimento(sf))
    sf.bind("<Configure>", pianifica, add="+")
    sf._parent_canvas.bind("<Configure>", pianifica, add="+")
    pianifica()
    return sf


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
        self.bobine = db.get_bobine_attive()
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
        ctk.CTkOptionMenu(
            self, values=nomi, variable=self.var_stampante, command=self._on_stampante,
            fg_color=COLORE_CARD, button_color=COLORE_ACCENTO, button_hover_color=COLORE_ACCENTO_HOVER,
            dynamic_resizing=False, height=36, width=560, font=ctk.CTkFont(size=14),
        ).pack(fill="x", **pad)
        if rilevata:
            ctk.CTkLabel(self, text="(rilevata automaticamente dal G-code)", font=ctk.CTkFont(size=11),
                         text_color="#888888").pack(anchor="w", **pad)

        ctk.CTkLabel(self, text="Bobina montata", anchor="w").pack(fill="x", pady=(10, 2), **pad)
        self.selettore = SelettoreBobina(self, self.bobine, self._aggiorna_semaforo,
                                         materiale=self.info.get("materiale") or "")
        self.selettore.pack(fill="x", **pad)

        self.semaforo = ctk.CTkFrame(self, corner_radius=8)
        self.semaforo.pack(fill="x", pady=(8, 10), **pad)
        self.lbl_semaforo = ctk.CTkLabel(self.semaforo, text="", font=ctk.CTkFont(size=14, weight="bold"),
                                         text_color="white", wraplength=540, height=22)
        self.lbl_semaforo.pack(padx=12, pady=5)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(4, 16), **pad)
        self.btn_conferma = ctk.CTkButton(
            bar, text="Invia alla Stampante", height=54, fg_color=COLORE_ACCENTO,
            hover_color=COLORE_ACCENTO_HOVER, font=ctk.CTkFont(size=17, weight="bold"),
            command=self.conferma,
        )
        self.btn_conferma.pack(fill="x", pady=(0, 8))
        riga = ctk.CTkFrame(bar, fg_color="transparent")
        riga.pack(fill="x")
        ctk.CTkButton(riga, text="Annulla Invio", height=36, fg_color="#5A1E1E", hover_color=COLORE_KO,
                      command=self.annulla).pack(side="left", expand=True, fill="x", padx=(0, 4))
        ctk.CTkButton(riga, text="Continua senza scalare il filamento", height=36, fg_color="#3A3A3A",
                      hover_color="#4A4A4A", command=self.salta).pack(side="left", expand=True, fill="x", padx=(4, 0))

        self._on_stampante(self.var_stampante.get())

    # -- logica -------------------------------------------------------------
    def bobina_selezionata(self):
        return self.selettore.bobina

    def stampante_selezionata(self):
        return self.nome_to_id.get(self.var_stampante.get())

    def _on_stampante(self, _nome):
        """Preseleziona la bobina attiva della stampante scelta."""
        sid = self.stampante_selezionata()
        st = db.get_stampante(sid) if sid else None
        if st and any(b["id"] == st.get("bobina_attiva_id") for b in self.bobine):
            self.selettore.imposta(st["bobina_attiva_id"], avvisa=False)
        self._aggiorna_semaforo()

    def _aggiorna_semaforo(self):
        b = self.bobina_selezionata()
        if b is None:
            self.semaforo.configure(fg_color="#5A4A1E")
            self.lbl_semaforo.configure(text="Nessuna bobina selezionata: aggiungine una dal Magazzino\n"
                                             "oppure usa 'Continua senza scalare il filamento'.")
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
        log.info("Invio senza scalare il filamento (controllo saltato)")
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
        self.bobine = db.get_bobine_attive()
        self._costruisci(posizione)

    def _costruisci(self, posizione):
        p = self.stampa
        pad = {"padx": 20}
        titolo = tr("Stampa rilevata") + (f"  ({tr(posizione)})" if posizione else "")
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
        ctk.CTkLabel(card, text=f"{tr(esito)}  {float(p.get('percentuale') or 0):.0f}%", text_color=colore_esito,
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
        predefinita = p.get("bobina_proposta_id")
        if predefinita not in {b["id"] for b in self.bobine}:
            predefinita = db.ultima_bobina_usata(p.get("stampante_id"))
        self.selettore = SelettoreBobina(self, self.bobine, self._aggiorna_semaforo)
        if any(b["id"] == predefinita for b in self.bobine):
            self.selettore.imposta(predefinita, avvisa=False)
        self.selettore.pack(fill="x", **pad)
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
        b = self.selettore.bobina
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
        b = self.selettore.bobina
        g = self._grammi()
        if b is None or g is None:
            return
        self._esito("CONFERMA", b["id"], g)

    def non_scalare(self):
        self._esito("NON_SCALARE", None, None)
