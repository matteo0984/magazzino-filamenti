"""
database.py - Gestione del database SQLite del magazzino filamenti.

Tutti i percorsi sono risolti a partire dalla cartella dello script (BASE_DIR),
perche' PrusaSlicer esegue gli script di post-elaborazione con una working
directory temporanea di sistema.

Ogni connessione usa journal_mode=WAL e timeout=15s per permettere l'accesso
concorrente di popup_conferma.py e magazzino_app.py.
"""

import json
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

import sys

# Da sorgente: cartella dello script. Da eseguibile PyInstaller: cartella dell'.exe
# (in modalita' onefile __file__ punta a una cartella temporanea che viene cancellata).
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "magazzino_filamenti.db")

# Tipi di filamento PREDEFINITI del menu (uguali a quelli dell'app Android). L'elenco in uso si
# modifica dalle Impostazioni (get_materiali); "ALTRO" e' sempre l'ultima voce e apre il campo per
# scrivere a mano un tipo non in elenco, che viene salvato cosi' com'e' (es. "PEEK").
MATERIALI = ["PLA", "PETG", "PCTG", "PET", "ABS", "ASA", "HIPS", "TPU", "PA6", "PA12", "PC", "PP",
             "PVA", "PVB", "ALTRO"]

# Marche PREDEFINITE (le piu' diffuse) per il menu Marca e il filtro del magazzino. L'elenco in
# uso si modifica dalle Impostazioni (get_marche).
MARCHE_PRINCIPALI = [
    "Prusament", "Bambu Lab", "eSUN", "Polymaker", "Elegoo", "Sunlu", "Creality", "Anycubic",
    "Eryone", "Overture", "Jayo", "Kingroon", "Geeetech", "Fiberlogy", "Extrudr", "ColorFabb",
    "Fillamentum", "Spectrum", "Formfutura", "3DJake", "Das Filament", "Sovol", "R3D",
]
STATI_PRENOTAZIONE = ("IN_ATTESA", "IN_CORSO", "COMPLETATA", "INTERROTTA")
MINUTI_VALIDITA_PRENOTAZIONE = 30


# ---------------------------------------------------------------------------
# Connessione
# ---------------------------------------------------------------------------
def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=15000;")
    return conn


@contextmanager
def connessione():
    """Context manager: commit se tutto va bene, rollback in caso di errore."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _adesso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _row(r):
    return dict(r) if r is not None else None


# ---------------------------------------------------------------------------
# Inizializzazione
# ---------------------------------------------------------------------------
def init_db() -> None:
    with connessione() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS bobine (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                numero_bobina INTEGER NOT NULL,
                marca TEXT,
                materiale TEXT,
                colore_nome TEXT,
                colore_hex TEXT DEFAULT '#FF6B00',
                peso_netto_iniziale_g REAL DEFAULT 1000.0,
                peso_tara_g REAL DEFAULT 200.0,
                peso_residuo_g REAL,
                costo_eur REAL DEFAULT 0.0,
                ultima_essiccazione TEXT DEFAULT '',
                attiva INTEGER DEFAULT 1
            );

            CREATE UNIQUE INDEX IF NOT EXISTS idx_numero_attivo
                ON bobine(numero_bobina) WHERE attiva = 1;

            CREATE TABLE IF NOT EXISTS stampanti (
                id TEXT PRIMARY KEY,
                nome TEXT,
                tipo_api TEXT,
                ip_locale TEXT DEFAULT '',
                utente TEXT DEFAULT '',
                password_o_apikey TEXT DEFAULT '',
                bobina_attiva_id INTEGER
            );

            CREATE TABLE IF NOT EXISTS stampe_prenotate (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stampante_id TEXT,
                nome_file TEXT,
                bobina_id INTEGER,
                grammi_previsti REAL,
                materiale_previsto TEXT,
                timestamp TEXT,
                stato TEXT
            );

            CREATE TABLE IF NOT EXISTS storico_consumi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_ora TEXT,
                stampante_nome TEXT,
                nome_file TEXT,
                bobina_id INTEGER,
                numero_bobina INTEGER,
                grammi_scalati REAL,
                percentuale_stampa REAL,
                esito TEXT,
                note TEXT
            );

            -- Lavori di stampa gia' scaricati (anti-duplicazione tra monitoraggio live e
            -- recupero delle stampe fatte ad app chiusa / PC spento)
            CREATE TABLE IF NOT EXISTS job_registrati (
                stampante_id TEXT NOT NULL,
                job_ref TEXT NOT NULL,
                data_ora TEXT,
                storico_id INTEGER,
                PRIMARY KEY (stampante_id, job_ref)
            );

            -- Stampe rilevate senza prenotazione (avvio dal display o a PC spento): aspettano che
            -- l'utente indichi la bobina usata prima di scalare il magazzino
            CREATE TABLE IF NOT EXISTS stampe_da_confermare (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_ora TEXT,
                stampante_id TEXT,
                stampante_nome TEXT,
                nome_file TEXT,
                grammi REAL,
                percentuale REAL,
                esito TEXT,
                note TEXT,
                materiale TEXT,
                bobina_proposta_id INTEGER,
                job_ref TEXT
            );

            -- Bobine registrate dall'app Android gia' importate (evita doppioni se la conferma
            -- verso il cloud non arriva)
            CREATE TABLE IF NOT EXISTS import_telefono (
                id_telefono TEXT PRIMARY KEY,
                bobina_id INTEGER,
                numero_bobina INTEGER,
                data_ora TEXT
            );

            -- Impostazioni generiche chiave/valore (es. sincronizzazione con l'app Android)
            CREATE TABLE IF NOT EXISTS impostazioni (
                chiave TEXT PRIMARY KEY,
                valore TEXT
            );

            -- Punto fino a cui lo storico stampe della stampante (Moonraker) e' gia' stato importato
            CREATE TABLE IF NOT EXISTS sync_storico (
                stampante_id TEXT PRIMARY KEY,
                ultimo_fine REAL
            );

            -- Foto su Google Drive da cancellare (bobine esaurite); svuotata dalla sincronizzazione
            CREATE TABLE IF NOT EXISTS foto_da_eliminare (
                nome TEXT PRIMARY KEY,
                data_ora TEXT
            );
            """
        )
        # Colonne aggiunte dopo la prima versione: note libere e nome della foto su Drive
        colonne = {r["name"] for r in conn.execute("PRAGMA table_info(bobine)").fetchall()}
        if "note" not in colonne:
            conn.execute("ALTER TABLE bobine ADD COLUMN note TEXT DEFAULT ''")
        if "foto" not in colonne:
            conn.execute("ALTER TABLE bobine ADD COLUMN foto TEXT DEFAULT ''")
        # Una volta sola: collega alle bobine gia' importate dal telefono la loro foto su Drive
        fatto = conn.execute("SELECT valore FROM impostazioni WHERE chiave = 'foto_collegate'").fetchone()
        if fatto is None:
            conn.execute(
                """UPDATE bobine SET foto = (SELECT i.id_telefono || '.jpg' FROM import_telefono i
                                             WHERE i.bobina_id = bobine.id)
                   WHERE attiva = 1 AND (foto IS NULL OR foto = '')
                     AND id IN (SELECT bobina_id FROM import_telefono)""")
            conn.execute("INSERT INTO impostazioni (chiave, valore) VALUES ('foto_collegate', '1')")
        # Le bobine non vengono piu' archiviate ma eliminate: tolgo quelle archiviate in passato
        # (lo storico consumi conserva il numero della bobina e resta).
        conn.execute("UPDATE stampanti SET bobina_attiva_id = NULL WHERE bobina_attiva_id IN "
                     "(SELECT id FROM bobine WHERE attiva = 0)")
        conn.execute("DELETE FROM bobine WHERE attiva = 0")
        # Le stampanti non sono piu' pre-caricate: l'utente le aggiunge dalla scheda
        # Stampanti ("+ Aggiungi stampante"). Quelle gia' presenti restano.


# ---------------------------------------------------------------------------
# Impostazioni
# ---------------------------------------------------------------------------
def get_impostazione(chiave: str, predefinito: str = "") -> str:
    with connessione() as conn:
        r = conn.execute("SELECT valore FROM impostazioni WHERE chiave = ?", (chiave,)).fetchone()
    return predefinito if r is None or r["valore"] is None else r["valore"]


def set_impostazione(chiave: str, valore: str) -> None:
    with connessione() as conn:
        conn.execute(
            "INSERT INTO impostazioni (chiave, valore) VALUES (?, ?) "
            "ON CONFLICT(chiave) DO UPDATE SET valore = excluded.valore",
            (chiave, "" if valore is None else str(valore)),
        )


def get_import_telefono(id_telefono: str):
    with connessione() as conn:
        return _row(conn.execute("SELECT * FROM import_telefono WHERE id_telefono = ?",
                                 (id_telefono,)).fetchone())


def importa_bobina_da_telefono(id_telefono: str, numero_proposto, dati: dict) -> dict:
    """Crea la bobina registrata dal telefono (una sola volta per id_telefono). Usa il numero
    proposto se libero, altrimenti il primo libero. Restituisce la riga di import_telefono."""
    gia = get_import_telefono(id_telefono)
    if gia:
        return gia
    occupati = set(get_numeri_occupati())
    try:
        numero = int(numero_proposto)
    except (TypeError, ValueError):
        numero = 0
    if numero < 1 or numero in occupati:
        numero = get_primo_numero_libero()
    bobina_id = aggiungi_bobina(numero_bobina=numero, **dati)
    with connessione() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO import_telefono (id_telefono, bobina_id, numero_bobina, data_ora) "
            "VALUES (?, ?, ?, ?)", (id_telefono, bobina_id, numero, _adesso()),
        )
    return get_import_telefono(id_telefono)


# ---------------------------------------------------------------------------
# Bobine
# ---------------------------------------------------------------------------
def get_numeri_occupati() -> list:
    with connessione() as conn:
        rows = conn.execute(
            "SELECT numero_bobina FROM bobine WHERE attiva = 1 ORDER BY numero_bobina"
        ).fetchall()
    return [r["numero_bobina"] for r in rows]


def get_primo_numero_libero() -> int:
    occupati = set(get_numeri_occupati())
    n = 1
    while n in occupati:
        n += 1
    return n


def get_riepilogo_numeri(quanti_liberi: int = 10) -> dict:
    occupati = get_numeri_occupati()
    occ_set = set(occupati)
    liberi = []
    n = 1
    while len(liberi) < quanti_liberi:
        if n not in occ_set:
            liberi.append(n)
        n += 1
    return {"occupati": occupati, "liberi": liberi}


def aggiungi_bobina(
    numero_bobina: int,
    marca: str = "",
    materiale: str = "PLA",
    colore_nome: str = "",
    colore_hex: str = "#FF6B00",
    peso_netto_iniziale_g: float = 1000.0,
    peso_tara_g: float = 200.0,
    peso_residuo_g: float = None,
    costo_eur: float = 0.0,
    ultima_essiccazione: str = "",
    note: str = "",
    foto: str = "",
) -> int:
    """Inserisce una bobina attiva. Solleva ValueError se il numero e' gia' occupato."""
    numero_bobina = int(numero_bobina)
    if numero_bobina < 1:
        raise ValueError("Il numero bobina deve essere >= 1")
    materiale = normalizza_materiale_salvato(materiale)
    if peso_residuo_g is None:
        peso_residuo_g = peso_netto_iniziale_g
    try:
        with connessione() as conn:
            cur = conn.execute(
                """INSERT INTO bobine (numero_bobina, marca, materiale, colore_nome, colore_hex,
                       peso_netto_iniziale_g, peso_tara_g, peso_residuo_g, costo_eur,
                       ultima_essiccazione, attiva, note, foto)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                (
                    numero_bobina, marca, materiale, colore_nome, colore_hex or "#FF6B00",
                    float(peso_netto_iniziale_g), float(peso_tara_g),
                    max(0.0, float(peso_residuo_g)), float(costo_eur), ultima_essiccazione or "",
                    (note or "")[:NOTE_MAX], foto or "",
                ),
            )
            return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError(f"Il numero #{numero_bobina:02d} e' gia' usato da una bobina attiva")


def get_bobina(bobina_id) -> dict:
    if bobina_id is None:
        return None
    with connessione() as conn:
        return _row(conn.execute("SELECT * FROM bobine WHERE id = ?", (bobina_id,)).fetchone())


def get_bobine(solo_attive: bool = True, testo: str = "", materiale: str = None, marca: str = None) -> list:
    sql = "SELECT * FROM bobine WHERE 1=1"
    params = []
    if solo_attive:
        sql += " AND attiva = 1"
    if materiale == "Altri":
        # voce "Altri" del filtro: materiale ALTRO o comunque non tra quelli in elenco
        principali = [m.upper() for m in get_materiali()] or ["ALTRO"]
        sql += " AND UPPER(TRIM(COALESCE(materiale, ''))) NOT IN (" + ", ".join("?" * len(principali)) + ")"
        params += principali
    elif materiale and materiale not in ("Tutti", "Tutti i tipi"):
        # senza badare a maiuscole: le bobine registrate prima possono avere "pps" invece di "PPS"
        sql += " AND UPPER(TRIM(materiale)) = UPPER(?)"
        params.append(materiale)
    if marca == "Altre":
        # marche non comprese tra le principali (anche bobine senza marca)
        for m in get_marche():
            sql += " AND LOWER(TRIM(COALESCE(marca, ''))) NOT LIKE LOWER(?) || '%'"
            params.append(m)
    elif marca and marca != "Tutte le marche":
        # senza distinguere maiuscole/minuscole: "ESun" e "eSUN" sono la stessa marca
        sql += " AND LOWER(TRIM(marca)) LIKE LOWER(?) || '%'"
        params.append(marca.strip())
    if testo:
        like = f"%{testo.strip()}%"
        sql += (" AND (marca LIKE ? OR colore_nome LIKE ? OR materiale LIKE ?"
                " OR CAST(numero_bobina AS TEXT) = ?)")
        params += [like, like, like, testo.strip().lstrip("#").lstrip("0") or "0"]
    sql += " ORDER BY attiva DESC, numero_bobina ASC, id DESC"
    with connessione() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


# ---------------------------------------------------------------------------
# Elenchi di marche e tipi (modificabili dalle Impostazioni, sincronizzati con l'app Android)
# ---------------------------------------------------------------------------
ELENCHI = {"marche": ("elenco_marche", MARCHE_PRINCIPALI, 40),
           "materiali": ("elenco_materiali", [m for m in MATERIALI if m != "ALTRO"], 20)}
# voci dei menu e dei filtri che non possono diventare marche o tipi
VOCI_RISERVATE = {"altra", "altre", "altro", "altri", "tutte le marche", "tutti i tipi", "tutti"}


def _norm(x: str) -> str:
    return "".join(c for c in (x or "").lower() if c.isalnum())


def get_elenco(nome: str) -> list:
    """Voci dell'elenco "marche" o "materiali" (senza "Altra"/"ALTRO"): quelle salvate, oppure le
    predefinite se l'elenco non e' mai stato modificato."""
    chiave, predefinito, _ = ELENCHI[nome]
    testo = get_impostazione(chiave)
    if testo:
        try:
            voci = [str(v) for v in json.loads(testo) if str(v).strip()]
            if nome == "materiali":
                # tipi sempre in maiuscolo (anche quelli salvati prima, es. "pps" -> "PPS"), senza doppioni
                voci = list(dict.fromkeys(v.upper() for v in voci))
            return voci
        except (ValueError, TypeError):
            pass
    return list(predefinito)


def _salva_elenco(nome: str, voci: list) -> None:
    set_impostazione(ELENCHI[nome][0], json.dumps(voci, ensure_ascii=False))


def pulisci_voce(nome: str, voce: str) -> str:
    """Voce scritta dall'utente pronta da salvare (spazi in piu' tolti, lunghezza massima; i tipi di
    filamento in maiuscolo: "peek" -> "PEEK")."""
    voce = " ".join(str(voce or "").split())[:ELENCHI[nome][2]]
    return voce.upper() if nome == "materiali" else voce


def aggiungi_voce_elenco(nome: str, voce: str) -> str:
    """Aggiunge una marca o un tipo all'elenco e la restituisce. ValueError se vuota, riservata o gia'
    presente (senza badare a maiuscole, spazi e trattini)."""
    voce = pulisci_voce(nome, voce)
    if not _norm(voce):
        raise ValueError("Scrivi il nome da aggiungere")
    if voce.lower() in VOCI_RISERVATE:
        raise ValueError(f'"{voce}" non si può usare come nome')
    voci = get_elenco(nome)
    if any(_norm(v) == _norm(voce) for v in voci):
        raise ValueError(f'"{voce}" è già nell\'elenco')
    voci.append(voce)
    _salva_elenco(nome, voci)
    return voce


def elimina_voce_elenco(nome: str, voce: str) -> str | None:
    """Toglie una voce dall'elenco (le bobine gia' registrate non cambiano) e restituisce il nome
    com'era scritto nell'elenco; None se non c'era. ValueError se e' l'ultima rimasta."""
    voci = get_elenco(nome)
    tolte = [v for v in voci if _norm(v) == _norm(voce)]
    if not tolte:
        return None
    if len(tolte) == len(voci):
        raise ValueError("L'elenco deve contenere almeno una voce")
    _salva_elenco(nome, [v for v in voci if v not in tolte])
    return tolte[0]


def get_marche() -> list:
    """Marche dell'elenco in ordine alfabetico (menu Marca e filtro del magazzino)."""
    return sorted(get_elenco("marche"), key=str.lower)


def get_materiali() -> list:
    """Tipi di filamento dell'elenco, senza "ALTRO"."""
    return get_elenco("materiali")


def get_materiali_menu() -> list:
    """Voci del menu Materiale: i tipi dell'elenco e, in fondo, "ALTRO"."""
    return get_materiali() + ["ALTRO"]


def get_marche_selezionabili() -> list:
    """Voci del menu Marca della nuova bobina: le stesse marche del filtro, in ordine alfabetico."""
    return get_marche()


def marca_in_elenco(testo: str) -> str | None:
    """La marca dell'elenco che corrisponde a "testo" (senza badare a maiuscole, spazi e trattini:
    "ESun" -> "eSUN", "BambuLab" -> "Bambu Lab"), oppure None se non e' tra quelle selezionabili."""
    t = _norm(testo)
    if not t:
        return None
    marche = get_marche()
    for m in marche:
        if t == _norm(m):
            return m
    # "Sunlu PLA+" -> "Sunlu": vince la marca piu' lunga che fa da inizio
    candidate = [m for m in marche if _norm(m) and t.startswith(_norm(m))]
    return max(candidate, key=lambda m: len(_norm(m))) if candidate else None


def materiale_in_elenco(testo: str) -> str | None:
    """Il tipo dell'elenco che corrisponde a "testo" (senza badare a maiuscole, spazi e trattini:
    "pa-12" -> "PA12"), oppure None se non e' tra quelli selezionabili."""
    t = _norm(testo)
    if not t or t == "altro":
        return None
    for m in get_materiali():
        if t == _norm(m):
            return m
    return None


def normalizza_materiale_salvato(testo: str) -> str:
    """Materiale da salvare: quello dell'elenco se corrisponde, altrimenti il tipo scritto a mano
    (max 20 caratteri), oppure "ALTRO" se manca."""
    t = " ".join((testo or "").split())[:20].upper()  # tipi sempre in maiuscolo
    if not t or t == "ALTRO":
        return "ALTRO"
    return materiale_in_elenco(t) or t


def get_marche_filtro() -> list:
    """Voci del filtro marca: le marche principali in ordine alfabetico e, in fondo, "Altre"
    (le bobine di marche non in elenco)."""
    return get_marche() + ["Altre"]


def get_bobine_attive() -> list:
    return get_bobine(solo_attive=True)


def etichetta_bobina(b: dict) -> str:
    """Formato: '#03 — Prusament PETG Arancione (640.0 g residui)'."""
    parti = " ".join(p for p in (b.get("marca"), b.get("materiale"), b.get("colore_nome")) if p)
    return f"#{b['numero_bobina']:02d} — {parti} ({b['peso_residuo_g'] or 0.0:.1f} g residui)"


def aggiorna_bobina(bobina_id: int, **campi) -> None:
    consentiti = {
        "numero_bobina", "marca", "materiale", "colore_nome", "colore_hex",
        "peso_netto_iniziale_g", "peso_tara_g", "peso_residuo_g", "costo_eur",
        "ultima_essiccazione",
    }
    campi = {k: v for k, v in campi.items() if k in consentiti}
    if not campi:
        return
    set_sql = ", ".join(f"{k} = ?" for k in campi)
    try:
        with connessione() as conn:
            conn.execute(f"UPDATE bobine SET {set_sql} WHERE id = ?", (*campi.values(), bobina_id))
    except sqlite3.IntegrityError:
        raise ValueError("Numero bobina gia' usato da un'altra bobina attiva")


def ricalibra_peso_lordo(bobina_id: int, peso_lordo_g: float) -> float:
    """Imposta il residuo partendo dal peso lordo misurato sulla bilancia."""
    with connessione() as conn:
        b = conn.execute("SELECT peso_tara_g FROM bobine WHERE id = ?", (bobina_id,)).fetchone()
        if b is None:
            raise ValueError("Bobina inesistente")
        residuo = max(0.0, float(peso_lordo_g) - float(b["peso_tara_g"] or 0.0))
        conn.execute("UPDATE bobine SET peso_residuo_g = ? WHERE id = ?", (residuo, bobina_id))
    return residuo


def segna_essiccata(bobina_id: int, data: str = None) -> None:
    data = data or datetime.now().strftime("%Y-%m-%d")
    with connessione() as conn:
        conn.execute("UPDATE bobine SET ultima_essiccazione = ? WHERE id = ?", (data, bobina_id))


def elimina_bobina(bobina_id: int):
    """Elimina definitivamente la bobina: dati, note e foto (locale subito, su Google Drive alla
    prossima sincronizzazione, tabella foto_da_eliminare). Il numero torna libero; lo storico
    consumi resta, perche' conserva gia' il numero della bobina. Restituisce la bobina eliminata
    (dict) oppure None se non esisteva."""
    with connessione() as conn:
        r = conn.execute("SELECT * FROM bobine WHERE id = ?", (bobina_id,)).fetchone()
        if r is None:
            return None
        b = dict(r)
        conn.execute("DELETE FROM bobine WHERE id = ?", (bobina_id,))
        conn.execute("UPDATE stampanti SET bobina_attiva_id = NULL WHERE bobina_attiva_id = ?", (bobina_id,))
        conn.execute("UPDATE stampe_da_confermare SET bobina_proposta_id = NULL WHERE bobina_proposta_id = ?",
                     (bobina_id,))
        foto = b.get("foto") or ""
        if foto:
            conn.execute("INSERT OR IGNORE INTO foto_da_eliminare (nome, data_ora) VALUES (?, ?)",
                         (foto, _adesso()))
    if foto:
        elimina_foto_locale(foto)
    return b


# ---------------------------------------------------------------------------
# Note e foto delle bobine
# ---------------------------------------------------------------------------
NOTE_MAX = 2000
CARTELLA_FOTO = os.path.join(BASE_DIR, "foto_bobine")   # copie locali delle foto scaricate da Drive
_NOME_FOTO = re.compile(r"^[A-Za-z0-9_-]{1,80}\.jpg$")


def nome_foto_valido(nome: str) -> bool:
    return bool(nome) and bool(_NOME_FOTO.match(nome))


def set_note(bobina_id: int, note: str) -> None:
    with connessione() as conn:
        conn.execute("UPDATE bobine SET note = ? WHERE id = ? AND attiva = 1",
                     ((note or "").strip()[:NOTE_MAX], bobina_id))


def set_foto(bobina_id: int, nome: str) -> None:
    with connessione() as conn:
        conn.execute("UPDATE bobine SET foto = ? WHERE id = ?", (nome or "", bobina_id))


def sostituisci_foto(bobina_id: int, nuova: str) -> bool:
    """Foto cambiata o tolta dal telefono. La foto precedente va cancellata (locale subito, Drive alla
    prossima sincronizzazione). Se la bobina non e' piu' attiva, e' la nuova foto a essere scartata.
    Restituisce True se la bobina e' stata aggiornata."""
    nuova = nuova if nome_foto_valido(nuova) else ""
    da_eliminare = ""
    with connessione() as conn:
        r = conn.execute("SELECT foto, attiva FROM bobine WHERE id = ?", (bobina_id,)).fetchone()
        if r is None or not r["attiva"]:
            da_eliminare, aggiornata = nuova, False
        else:
            vecchia = r["foto"] or ""
            conn.execute("UPDATE bobine SET foto = ? WHERE id = ?", (nuova, bobina_id))
            da_eliminare, aggiornata = (vecchia if vecchia != nuova else ""), True
        if da_eliminare:
            conn.execute("INSERT OR IGNORE INTO foto_da_eliminare (nome, data_ora) VALUES (?, ?)",
                         (da_eliminare, _adesso()))
    if da_eliminare:
        elimina_foto_locale(da_eliminare)
    return aggiornata


def percorso_foto_locale(nome: str) -> str:
    return os.path.join(CARTELLA_FOTO, nome) if nome_foto_valido(nome) else ""


def elimina_foto_locale(nome: str) -> None:
    p = percorso_foto_locale(nome)
    if p and os.path.exists(p):
        try:
            os.remove(p)
        except OSError:
            pass


def get_foto_in_uso() -> list:
    """Nomi delle foto collegate a una bobina (anche esaurita): su Drive non vanno cancellate."""
    with connessione() as conn:
        return [r["foto"] for r in conn.execute("SELECT DISTINCT foto FROM bobine WHERE foto IS NOT NULL AND foto != ''")]


def pulisci_foto_locali() -> int:
    """Cancella le copie locali di foto che non appartengono piu' a nessuna bobina attiva."""
    if not os.path.isdir(CARTELLA_FOTO):
        return 0
    with connessione() as conn:
        usate = {r["foto"] for r in conn.execute("SELECT foto FROM bobine WHERE attiva = 1 AND foto != ''")}
    tolte = 0
    for nome in os.listdir(CARTELLA_FOTO):
        if nome not in usate:
            try:
                os.remove(os.path.join(CARTELLA_FOTO, nome))
                tolte += 1
            except OSError:
                pass
    return tolte


def get_foto_da_eliminare() -> list:
    with connessione() as conn:
        return [r["nome"] for r in conn.execute("SELECT nome FROM foto_da_eliminare ORDER BY data_ora")]


def rimuovi_foto_da_eliminare(nomi: list) -> None:
    with connessione() as conn:
        conn.executemany("DELETE FROM foto_da_eliminare WHERE nome = ?", [(n,) for n in nomi])


def _scala(conn, bobina_id, grammi) -> float:
    b = conn.execute("SELECT peso_residuo_g FROM bobine WHERE id = ?", (bobina_id,)).fetchone()
    if b is None:
        raise ValueError("Bobina inesistente")
    nuovo = max(0.0, float(b["peso_residuo_g"] or 0.0) - float(grammi))
    conn.execute("UPDATE bobine SET peso_residuo_g = ? WHERE id = ?", (nuovo, bobina_id))
    return nuovo


def scala_filamento(bobina_id: int, grammi: float) -> float:
    """Sottrae i grammi dal residuo (mai sotto zero). Restituisce il nuovo residuo."""
    with connessione() as conn:
        return _scala(conn, bobina_id, grammi)


# ---------------------------------------------------------------------------
# Stampanti
# ---------------------------------------------------------------------------
TIPI_STAMPANTE = {"PRUSALINK": "Prusa (PrusaLink)", "MOONRAKER": "Klipper (Moonraker)"}


def get_stampanti() -> list:
    """Stampanti nell'ordine in cui sono state aggiunte."""
    with connessione() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM stampanti ORDER BY rowid").fetchall()]


def _nuovo_id_stampante(conn, nome: str) -> str:
    base = re.sub(r"[^A-Z0-9]+", "_", (nome or "").upper()).strip("_")[:20] or "STAMPANTE"
    sid, n = base, 2
    while conn.execute("SELECT 1 FROM stampanti WHERE id = ?", (sid,)).fetchone():
        sid, n = f"{base}_{n}", n + 1
    return sid


def aggiungi_stampante(nome: str, tipo_api: str, ip_locale: str = "", utente: str = "",
                       password_o_apikey: str = "") -> str:
    """Crea una stampante e ne restituisce l'id (ricavato dal nome, es. 'PRUSA_MK4')."""
    if tipo_api not in TIPI_STAMPANTE:
        raise ValueError(f"Tipo stampante sconosciuto: {tipo_api}")
    with connessione() as conn:
        sid = _nuovo_id_stampante(conn, nome)
        conn.execute(
            """INSERT INTO stampanti (id, nome, tipo_api, ip_locale, utente, password_o_apikey, bobina_attiva_id)
               VALUES (?, ?, ?, ?, ?, ?, NULL)""",
            (sid, nome.strip(), tipo_api, ip_locale.strip(), utente.strip(), password_o_apikey.strip()),
        )
    return sid


def modifica_stampante(stampante_id: str, nome: str, tipo_api: str, ip_locale: str, utente: str,
                       password_o_apikey: str) -> None:
    if tipo_api not in TIPI_STAMPANTE:
        raise ValueError(f"Tipo stampante sconosciuto: {tipo_api}")
    with connessione() as conn:
        conn.execute(
            """UPDATE stampanti SET nome = ?, tipo_api = ?, ip_locale = ?, utente = ?, password_o_apikey = ?
               WHERE id = ?""",
            (nome.strip(), tipo_api, ip_locale.strip(), utente.strip(), password_o_apikey.strip(), stampante_id),
        )


def elimina_stampante(stampante_id: str) -> None:
    """Rimuove la stampante. Lo storico consumi resta; le prenotazioni in attesa vengono annullate."""
    with connessione() as conn:
        conn.execute("DELETE FROM stampanti WHERE id = ?", (stampante_id,))
        conn.execute("UPDATE stampe_prenotate SET stato = 'INTERROTTA' WHERE stampante_id = ? AND stato = 'IN_ATTESA'",
                     (stampante_id,))


def get_stampante(stampante_id: str) -> dict:
    with connessione() as conn:
        return _row(conn.execute("SELECT * FROM stampanti WHERE id = ?", (stampante_id,)).fetchone())


def aggiorna_impostazioni_stampante(stampante_id: str, ip_locale: str, utente: str,
                                    password_o_apikey: str) -> None:
    with connessione() as conn:
        conn.execute(
            "UPDATE stampanti SET ip_locale = ?, utente = ?, password_o_apikey = ? WHERE id = ?",
            (ip_locale.strip(), utente.strip(), password_o_apikey.strip(), stampante_id),
        )


def imposta_bobina_attiva(stampante_id: str, bobina_id) -> None:
    with connessione() as conn:
        conn.execute(
            "UPDATE stampanti SET bobina_attiva_id = ? WHERE id = ?", (bobina_id, stampante_id)
        )


# ---------------------------------------------------------------------------
# Prenotazioni
# ---------------------------------------------------------------------------
def crea_prenotazione(stampante_id: str, nome_file: str, bobina_id, grammi_previsti: float,
                      materiale_previsto: str) -> int:
    """Salva la prenotazione IN_ATTESA, invalida quelle vecchie (>30 min) sulla stessa
    stampante e imposta la bobina come attiva sulla stampante. Tutto in una transazione."""
    limite = (datetime.now() - timedelta(minutes=MINUTI_VALIDITA_PRENOTAZIONE)).isoformat(
        timespec="seconds")
    with connessione() as conn:
        conn.execute(
            """UPDATE stampe_prenotate SET stato = 'INTERROTTA'
               WHERE stampante_id = ? AND stato = 'IN_ATTESA' AND timestamp < ?""",
            (stampante_id, limite),
        )
        cur = conn.execute(
            """INSERT INTO stampe_prenotate
               (stampante_id, nome_file, bobina_id, grammi_previsti, materiale_previsto, timestamp, stato)
               VALUES (?, ?, ?, ?, ?, ?, 'IN_ATTESA')""",
            (stampante_id, nome_file, bobina_id, float(grammi_previsti or 0.0),
             materiale_previsto, _adesso()),
        )
        conn.execute(
            "UPDATE stampanti SET bobina_attiva_id = ? WHERE id = ?", (bobina_id, stampante_id)
        )
        return cur.lastrowid


def get_prenotazioni(stampante_id: str, stato: str) -> list:
    """Prenotazioni in un dato stato, dalla piu' recente."""
    with connessione() as conn:
        rows = conn.execute(
            """SELECT * FROM stampe_prenotate WHERE stampante_id = ? AND stato = ?
               ORDER BY timestamp DESC, id DESC""",
            (stampante_id, stato),
        ).fetchall()
    return [dict(r) for r in rows]


def get_prenotazione_in_attesa(stampante_id: str) -> dict:
    p = get_prenotazioni(stampante_id, "IN_ATTESA")
    return p[0] if p else None


def aggiorna_stato_prenotazione(prenotazione_id: int, stato: str) -> None:
    if stato not in STATI_PRENOTAZIONE:
        raise ValueError(f"Stato non valido: {stato}")
    with connessione() as conn:
        conn.execute("UPDATE stampe_prenotate SET stato = ? WHERE id = ?", (stato, prenotazione_id))


# ---------------------------------------------------------------------------
# Storico consumi
# ---------------------------------------------------------------------------
def registra_scarico(stampante_nome: str, nome_file: str, bobina_id, grammi: float,
                     percentuale: float, esito: str, note: str = "",
                     prenotazione_id: int = None, stampante_id: str = None,
                     job_ref: str = None):
    """Scala il filamento dalla bobina e registra lo storico in un'unica transazione.
    Con stampante_id + job_ref il lavoro viene registrato una sola volta: se era gia'
    stato scaricato non fa nulla e restituisce None."""
    with connessione() as conn:
        if stampante_id and job_ref:
            cur = conn.execute(
                "INSERT OR IGNORE INTO job_registrati (stampante_id, job_ref, data_ora) VALUES (?, ?, ?)",
                (stampante_id, job_ref, _adesso()),
            )
            if cur.rowcount == 0:
                return None  # gia' scaricato
        storico_id = _inserisci_scarico(conn, stampante_nome, nome_file, bobina_id, grammi,
                                        percentuale, esito, note)
        if prenotazione_id is not None:
            conn.execute(
                "UPDATE stampe_prenotate SET stato = ? WHERE id = ?", (esito, prenotazione_id)
            )
        if stampante_id and job_ref:
            conn.execute(
                "UPDATE job_registrati SET storico_id = ? WHERE stampante_id = ? AND job_ref = ?",
                (storico_id, stampante_id, job_ref),
            )
        return storico_id


def _inserisci_scarico(conn, stampante_nome, nome_file, bobina_id, grammi, percentuale, esito, note) -> int:
    """Scala la bobina (se esiste) e inserisce la riga di storico, nella transazione di conn."""
    numero = None
    if bobina_id is not None:
        b = conn.execute("SELECT numero_bobina FROM bobine WHERE id = ?", (bobina_id,)).fetchone()
        if b is not None:
            numero = b["numero_bobina"]
            _scala(conn, bobina_id, grammi)
        else:
            note = (note + " | bobina inesistente, nessuno scarico").strip(" |")
            grammi = 0.0
    cur = conn.execute(
        """INSERT INTO storico_consumi
           (data_ora, stampante_nome, nome_file, bobina_id, numero_bobina, grammi_scalati,
            percentuale_stampa, esito, note)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (_adesso(), stampante_nome, nome_file, bobina_id, numero, float(grammi),
         float(percentuale), esito, note),
    )
    return cur.lastrowid


# ---------------------------------------------------------------------------
# Stampe rilevate da confermare (scelta della bobina da parte dell'utente)
# ---------------------------------------------------------------------------
def crea_stampa_da_confermare(stampante_id: str, stampante_nome: str, nome_file: str, grammi: float,
                              percentuale: float, esito: str, note: str = "", materiale: str = "",
                              bobina_proposta_id=None, job_ref: str = None):
    """Registra una stampa rilevata in attesa della scelta della bobina. Con job_ref la stessa
    stampa viene accodata una sola volta (restituisce None se era gia' registrata)."""
    with connessione() as conn:
        if job_ref:
            cur = conn.execute(
                "INSERT OR IGNORE INTO job_registrati (stampante_id, job_ref, data_ora) VALUES (?, ?, ?)",
                (stampante_id, job_ref, _adesso()),
            )
            if cur.rowcount == 0:
                return None
        cur = conn.execute(
            """INSERT INTO stampe_da_confermare
               (data_ora, stampante_id, stampante_nome, nome_file, grammi, percentuale, esito, note,
                materiale, bobina_proposta_id, job_ref)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (_adesso(), stampante_id, stampante_nome, nome_file, float(grammi or 0.0),
             float(percentuale or 0.0), esito, note, materiale, bobina_proposta_id, job_ref),
        )
        return cur.lastrowid


def get_stampe_da_confermare() -> list:
    with connessione() as conn:
        rows = conn.execute("SELECT * FROM stampe_da_confermare ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def ultima_bobina_usata(stampante_id: str):
    """id della bobina attiva usata per ultima sulla stampante: quella montata, altrimenti
    l'ultima scalata nello storico di quella stampante."""
    with connessione() as conn:
        st = conn.execute("SELECT nome, bobina_attiva_id FROM stampanti WHERE id = ?",
                          (stampante_id,)).fetchone()
        if st is None:
            return None
        if st["bobina_attiva_id"] is not None:
            b = conn.execute("SELECT id FROM bobine WHERE id = ? AND attiva = 1",
                             (st["bobina_attiva_id"],)).fetchone()
            if b is not None:
                return b["id"]
        r = conn.execute(
            """SELECT s.bobina_id FROM storico_consumi s JOIN bobine b ON b.id = s.bobina_id
               WHERE s.stampante_nome = ? AND b.attiva = 1 ORDER BY s.data_ora DESC, s.id DESC LIMIT 1""",
            (st["nome"],),
        ).fetchone()
    return r["bobina_id"] if r else None


def conferma_stampa_rilevata(da_confermare_id: int, bobina_id, grammi: float = None):
    """Scala la stampa rilevata dalla bobina scelta (None = non scalare) e la toglie dall'attesa.
    La bobina scelta diventa quella montata sulla stampante. Restituisce l'id dello storico,
    o None se la stampa era gia' stata gestita."""
    with connessione() as conn:
        p = conn.execute("SELECT * FROM stampe_da_confermare WHERE id = ?", (da_confermare_id,)).fetchone()
        if p is None:
            return None
        conn.execute("DELETE FROM stampe_da_confermare WHERE id = ?", (da_confermare_id,))
        g = float(p["grammi"] if grammi is None else grammi)
        note = p["note"] or ""
        if bobina_id is None:
            note = (note + " | non scalata su richiesta dell'utente").strip(" |")
            g = 0.0
        elif grammi is not None and abs(float(grammi) - float(p["grammi"] or 0.0)) > 1e-6:
            note = (note + f" | grammi corretti a mano (rilevati {float(p['grammi'] or 0.0):.2f} g)").strip(" |")
        storico_id = _inserisci_scarico(conn, p["stampante_nome"], p["nome_file"], bobina_id, g,
                                        p["percentuale"] or 0.0, p["esito"], note)
        if bobina_id is not None:
            conn.execute("UPDATE stampanti SET bobina_attiva_id = ? WHERE id = ?", (bobina_id, p["stampante_id"]))
        if p["job_ref"]:
            conn.execute(
                "UPDATE job_registrati SET storico_id = ? WHERE stampante_id = ? AND job_ref = ?",
                (storico_id, p["stampante_id"], p["job_ref"]),
            )
        return storico_id


def job_registrato(stampante_id: str, job_ref: str) -> bool:
    with connessione() as conn:
        r = conn.execute("SELECT 1 FROM job_registrati WHERE stampante_id = ? AND job_ref = ?",
                         (stampante_id, job_ref)).fetchone()
    return r is not None


def segna_job_registrato(stampante_id: str, job_ref: str) -> None:
    """Segna un lavoro come gia' gestito senza scalare nulla."""
    with connessione() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO job_registrati (stampante_id, job_ref, data_ora) VALUES (?, ?, ?)",
            (stampante_id, job_ref, _adesso()),
        )


def scarico_recente(stampante_nome: str, nome_file: str, ore: float = 12.0) -> bool:
    """True se lo stesso file e' gia' stato scaricato su quella stampante nelle ultime `ore`
    (per i lavori registrati prima dell'introduzione di job_registrati)."""
    limite = (datetime.now() - timedelta(hours=ore)).isoformat(timespec="seconds")
    with connessione() as conn:
        r = conn.execute(
            "SELECT 1 FROM storico_consumi WHERE stampante_nome = ? AND nome_file = ? AND data_ora >= ?",
            (stampante_nome, nome_file, limite),
        ).fetchone()
    return r is not None


def get_sync_storico(stampante_id: str):
    with connessione() as conn:
        r = conn.execute("SELECT ultimo_fine FROM sync_storico WHERE stampante_id = ?",
                         (stampante_id,)).fetchone()
    return None if r is None else r["ultimo_fine"]


def set_sync_storico(stampante_id: str, ultimo_fine: float) -> None:
    with connessione() as conn:
        conn.execute(
            """INSERT INTO sync_storico (stampante_id, ultimo_fine) VALUES (?, ?)
               ON CONFLICT(stampante_id) DO UPDATE SET
               ultimo_fine = MAX(COALESCE(ultimo_fine, 0), excluded.ultimo_fine)""",
            (stampante_id, float(ultimo_fine)),
        )


def get_storico(limite: int = 300) -> list:
    with connessione() as conn:
        rows = conn.execute(
            "SELECT * FROM storico_consumi ORDER BY data_ora DESC, id DESC LIMIT ?", (limite,)
        ).fetchall()
    return [dict(r) for r in rows]


def rettifica_scarico(storico_id: int, nuovi_grammi_scalati: float) -> float:
    """Corregge i grammi di uno scarico: riaccredita/addebita la differenza sulla bobina.
    Restituisce la differenza applicata (positiva = addebitati altri grammi)."""
    nuovi = max(0.0, float(nuovi_grammi_scalati))
    with connessione() as conn:
        s = conn.execute("SELECT * FROM storico_consumi WHERE id = ?", (storico_id,)).fetchone()
        if s is None:
            raise ValueError("Record storico inesistente")
        differenza = nuovi - float(s["grammi_scalati"] or 0.0)
        if s["bobina_id"] is not None:
            b = conn.execute(
                "SELECT peso_residuo_g FROM bobine WHERE id = ?", (s["bobina_id"],)
            ).fetchone()
            if b is not None:
                nuovo_res = max(0.0, float(b["peso_residuo_g"] or 0.0) - differenza)
                conn.execute(
                    "UPDATE bobine SET peso_residuo_g = ? WHERE id = ?", (nuovo_res, s["bobina_id"])
                )
        nota = (s["note"] or "")
        nota = (nota + f" | Rettificato il {_adesso()}: {s['grammi_scalati']:.1f} -> {nuovi:.1f} g").strip(" |")
        conn.execute(
            "UPDATE storico_consumi SET grammi_scalati = ?, note = ? WHERE id = ?",
            (nuovi, nota, storico_id),
        )
    return differenza


if __name__ == "__main__":
    init_db()
    print("Database inizializzato:", DB_PATH)
