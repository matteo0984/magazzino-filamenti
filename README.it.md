# Magazzino Filamenti

[English](README.md) · **Italiano**

Gestione del magazzino delle bobine di filamento per stampa 3D, in due parti:

- un **programma per Windows** che si integra con **PrusaSlicer** o **OrcaSlicer** e segue le stampanti sulla
  rete di casa;
- un'**app Android** che fotografa l'etichetta delle bobine nuove e, con l'intelligenza artificiale **Gemini**,
  ne legge marca, materiale, colore e peso.

PC e telefono si scambiano i dati attraverso una cartella del **tuo** Google Drive, quindi il telefono funziona
anche fuori casa, con i dati mobili.

Entrambi i programmi sono disponibili in **English, Español, Français, Deutsch e Italiano** (al primo avvio in
inglese).

![Magazzino bobine su Windows e Android](docs/img/it_inventory.png)

> Progetto nato per una **Prusa CORE One+** (PrusaLink) e una **Voron 2.4** (Klipper/Moonraker). Puoi aggiungere
> quante stampanti vuoi, di tipo **Prusa (PrusaLink)** o **Klipper (Moonraker)**; altri modelli di queste due
> famiglie dovrebbero funzionare allo stesso modo, ma non sono stati provati.

---

## Cosa fa

### Programma per Windows
- **Magazzino bobine:** ogni bobina ha un numero (quello che scrivi col pennarello sulla flangia), marca,
  materiale, colore, peso residuo, tara e data dell'ultima essiccazione.
  - Filtri l'elenco per **materiale** e per **marca**, oppure cerchi per marca, colore o numero.
  - **Elimina** una bobina quando è finita: il suo numero torna libero per la prossima.
  - **Dettagli:** note (temperature, impressioni…), foto dell'etichetta scattata col telefono, **Ricalibra
    Bilancia** (pesi la bobina e il programma sottrae la tara) ed **Essiccata Oggi**.
- **Stampanti a scelta:** con **+ Aggiungi stampante** scegli nome e tipo (Prusa o Klipper); IP e password si
  impostano con l'icona dell'ingranaggio su ogni stampante.
- **Controllo prima di stampare:** quando in PrusaSlicer o OrcaSlicer invii o esporti il file, il programma mostra
  quanti grammi servono e se la bobina montata basta (verde/rosso). Il file parte solo dopo la tua conferma.
- **Scarico automatico del filamento:** il programma legge lo stato delle stampanti **sulla rete locale** e a fine
  stampa scala i grammi dalla bobina. Funziona con qualsiasi slicer.
  - Stampa completata: il 100% dei grammi.
  - Stampa interrotta: solo la parte stampata.
- **Stampe avviate dal display della stampante:** a fine stampa la pagina **"Stampa rilevata"** chiede quale
  bobina è stata usata.
- **Storico consumi** con rettifica, icona vicino all'orologio, avvio automatico con Windows.

![Stampanti e dettagli bobina](docs/img/it_printers.png)

### App Android
- Fotografi l'etichetta e Gemini compila marca, materiale, colore e peso netto. Controlli i dati e premi
  **Invia al PC**. Il colore si sceglie anche dai colori rapidi, dalla scala cromatica completa o col codice HEX.
- Il PC importa la bobina entro un minuto e le assegna il primo numero libero.
- Sul telefono vedi sempre l'elenco delle bobine con i grammi residui, filtrabile per materiale e marca, anche
  senza connessione (ultimo elenco scaricato).
- **Dettagli** di ogni bobina: foto, note, **Ricalibra**, **Essiccata oggi** ed **Elimina**. Le modifiche arrivano
  al PC entro un minuto: il magazzino si gestisce completamente anche dal telefono.

![Conferma prima dell'invio e nuova bobina dal telefono](docs/img/it_confirm.png)

---

## Come funziona

```
 PrusaSlicer / OrcaSlicer ──(script post-elaborazione)──► Programma PC ──(rete di casa)──► Stampanti
                                                              │                    (PrusaLink / Moonraker)
                                                              │  elenco bobine ▲ ▼ bobine nuove e modifiche
                                                              ▼
                                              Google Drive (tuo account, tramite Apps Script)
                                                              ▲
                                                              │
                                              App Android ──► Gemini (lettura etichetta)
```

- Le stampanti sono interrogate **solo in rete locale**, mai tramite cloud.
- Il "ponte" con il telefono è un piccolo script Google (Apps Script) che **pubblichi tu sul tuo account**.
  Nessun server di terzi: i dati restano nel tuo Google Drive, nella cartella `Magazzino Filamenti (sync)`.
- Gemini riceve solo la foto dell'etichetta, usando la **tua** chiave gratuita.

---

## Installazione rapida

Requisiti: Windows 10/11, PrusaSlicer o OrcaSlicer. Per l'app: un telefono Android 8 o più recente e un account
Google.

- **Download:** nella pagina dell'[ultima versione](https://github.com/matteo0984/magazzino-filamenti/releases/latest),
  sezione *Assets* in fondo, scarica `MagazzinoFilamenti.exe` e `MagazzinoFilamenti.apk`.
- **Cartella:** metti `MagazzinoFilamenti.exe` in una cartella fissa, per esempio `C:\MagazzinoFilamenti\`.
  Database e log vengono creati accanto all'.exe.
- **Configurazione:** segui la **[Guida alla configurazione](GUIDA_CONFIGURAZIONE.md)** passo per passo: stampanti
  in rete locale, PrusaSlicer o OrcaSlicer, script Google Drive e codice segreto, chiave Gemini, app Android.
- **Lingua:** entrambi i programmi partono in inglese. Per l'italiano: sul PC *History & Settings → Language*, sul
  telefono *Settings → Language*.

Puoi usare anche solo il programma per Windows: Google Drive, Gemini e l'app Android sono facoltativi.

---

## Usare il codice sorgente

### Programma per Windows (Python 3.10 o più recente)
```powershell
python -m pip install -r requirements.txt
python magazzino_app.py
```
Per creare l'.exe: doppio clic su `build_exe.bat` (usa PyInstaller).

| File | Ruolo |
|---|---|
| `magazzino_app.py` | Programma principale: interfaccia, icona vicino all'orologio, monitoraggio stampanti |
| `database.py` | Database SQLite `magazzino_filamenti.db` |
| `gcode_parser.py` | Legge grammi, materiale, tempo e stampante da `.gcode` e `.bgcode` |
| `popup_conferma.py` / `pannello_conferma.py` | Conferma prima dell'invio dallo slicer |
| `sync_cloud.py` | Sincronizzazione con l'app Android tramite Google Drive |
| `lingue.py` | Traduzioni (EN, ES, FR, DE, IT); genera anche la tabella usata dall'app Android |
| `avvio.py` | Punto d'ingresso dell'.exe |
| `cloud/MagazzinoSync.gs` | Script Google da pubblicare come App web |

### App Android (Kotlin + Jetpack Compose)
Sorgente in `android_app/`. Si compila con Android Studio, oppure con `build_apk.bat` (servono JDK 17+ e Android
SDK; il file indica dove cercarli).

**Traduzioni:** i testi di entrambi i programmi sono in `lingue.py` (testo italiano → inglese, spagnolo, francese,
tedesco). Dopo aver aggiunto o cambiato un testo, rigenera la tabella Android:
```powershell
python -c "import lingue; lingue.esporta_kotlin('android_app/app/src/main/kotlin/it/magazzino/filamenti/data/Traduzioni.kt')"
```

---

## Privacy e sicurezza

- Lo script Google gira **con il tuo account** e scrive solo nella cartella `Magazzino Filamenti (sync)`.
- È raggiungibile da internet ("Chi ha accesso: Chiunque"), ma risponde solo a chi conosce il tuo **codice
  segreto**. Sceglilo lungo e casuale e non condividerlo.
- Con il piano gratuito di Gemini, Google può usare i contenuti inviati per migliorare i propri servizi. L'app
  invia solo la foto dell'etichetta.
- Chiave Gemini, codice segreto e password delle stampanti restano sul tuo PC e sul tuo telefono: non sono scritti
  nel codice e non vengono inviati a nessuno tranne Google.

---

## Licenza

Distribuito con licenza **MIT**: vedi [LICENSE](LICENSE). Puoi usarlo, modificarlo e ridistribuirlo liberamente.
Il software è fornito "così com'è", senza garanzie.

Non è un prodotto ufficiale di Prusa Research, Voron Design, Bambu Lab o Google. I nomi citati appartengono ai
rispettivi proprietari.
