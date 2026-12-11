# Guida alla configurazione

Questa guida spiega come configurare **Magazzino Filamenti** dall'inizio alla fine. Si fa una volta sola; ogni
parte dice dove trovare i dati che servono.

| Parte | Serve per | Obbligatoria? | Tempo |
|---|---|---|---|
| [1. Programma per Windows](#1-programma-per-windows) | Magazzino sul PC | Sì | 2 min |
| [2. Stampanti in rete locale](#2-stampanti-in-rete-locale) | Scalare i grammi a fine stampa | Consigliata | 5 min |
| [3. PrusaSlicer o OrcaSlicer](#3-prusaslicer-o-orcaslicer) | Controllo prima di inviare la stampa | Consigliata | 3 min |
| [4. Codice segreto](#4-codice-segreto) | Proteggere lo script Google | Per l'app Android | 1 min |
| [5. Script su Google Drive](#5-script-su-google-drive-apps-script) | Collegare PC e telefono | Per l'app Android | 5 min |
| [6. Chiave Gemini](#6-chiave-gemini-gratuita) | Lettura automatica delle etichette | Per l'app Android | 2 min |
| [7. App Android](#7-app-android) | Registrare bobine e vedere il magazzino dal telefono | Facoltativa | 3 min |

In fondo trovi [a cosa serve ogni parametro](#a-cosa-serve-ogni-parametro) e la
[soluzione ai problemi più comuni](#problemi-comuni).

---

## 1. Programma per Windows

1. Scarica `MagazzinoFilamenti.exe` dalla pagina **Releases**.
2. Crea una cartella fissa, per esempio `C:\MagazzinoFilamenti\`, e mettici dentro l'.exe.
   - Il database (`magazzino_filamenti.db`) e i log vengono creati in questa cartella. Non spostarla dopo aver
     configurato lo slicer.
   - Per un backup del magazzino basta copiare `magazzino_filamenti.db`, a programma chiuso.
3. Fai doppio clic sull'.exe.
   - Windows potrebbe mostrare "Windows ha protetto il PC", perché l'.exe non è firmato digitalmente. Clicca
     **Ulteriori informazioni**, poi **Esegui comunque**.
   - Qualche antivirus segnala per errore i programmi creati con PyInstaller. Se non ti fidi, usa il codice
     sorgente con Python (vedi il README).
4. Si apre il programma, con tre schede: **Stampanti Live**, **Magazzino Bobine**, **Storico & Impostazioni**.

**Prime bobine.** Nella scheda *Magazzino Bobine* premi **+ Nuova Bobina**. Il programma propone il primo numero
libero: scrivilo col pennarello sulla flangia della bobina.

**Dettagli di una bobina.** Il pulsante **Dettagli** su ogni scheda mostra la foto dell'etichetta (se la bobina è
stata registrata dal telefono) e un campo per le note. Con **Esaurita / Libera Numero** note e foto vengono
cancellate, dal PC subito e da Google Drive alla sincronizzazione successiva.

**Chiusura e avvio automatico.**
- La X della finestra nasconde il programma vicino all'orologio. Per chiuderlo davvero, fai clic destro
  sull'icona arancione e scegli **Esci definitivamente**.
- In fondo alla scheda *Storico & Impostazioni* attiva **Avvia con Windows**: il programma partirà nascosto a ogni
  accensione del PC e seguirà sempre le stampe.

---

## 2. Stampanti in rete locale

Il programma chiede lo stato alle stampanti direttamente sulla rete di casa. Puoi aggiungere quante stampanti vuoi,
Prusa o Klipper.

1. Nella scheda **Stampanti Live** premi **+ Aggiungi stampante**.
2. Scrivi un **nome** a piacere. Conviene che contenga il modello (es. `Prusa CORE One+`, `Prusa MK4S`,
   `Voron 2.4`): così il controllo prima dell'invio preseleziona da solo la stampante giusta.
3. Scegli il **tipo**: **Prusa (PrusaLink)** oppure **Klipper (Moonraker)**.
4. Compila i campi (vedi le tabelle sotto), premi **Testa connessione** e poi **Salva**.

Ogni stampante compare come una scheda. Per cambiare IP o password, o per eliminarla, usa l'icona
dell'**ingranaggio** sulla sua scheda. Se elimini una stampante, il suo storico consumi resta.

### Prusa (PrusaLink): CORE One, MK4, XL, MINI e simili

| Campo | Dove lo trovi |
|---|---|
| **IP locale** | Display della stampante: *Impostazioni → Rete* (es. `192.168.1.50`). |
| **Utente** | Di solito `maker`. È nella stessa schermata di PrusaLink. |
| **Password / API key** | Display: *Impostazioni → Rete → PrusaLink*, voce "Password". Con l'icona dell'occhio la vedi in chiaro. |

PrusaLink resta attivo anche quando la stampa parte da Prusa Connect.

### Klipper (Moonraker): Voron e qualsiasi stampante Klipper

| Campo | Dove lo trovi |
|---|---|
| **IP locale** | L'indirizzo con cui apri Mainsail o Fluidd nel browser (es. `192.168.1.60`). Se Moonraker non è sulla porta 80, aggiungi `:7125`. |
| **API key (opzionale)** | Serve solo se Moonraker richiede l'autenticazione. Lasciala vuota se apri Mainsail/Fluidd senza password. |

> Conviene assegnare alle stampanti un **IP fisso** (prenotazione DHCP sul router), così l'indirizzo non cambia.

### Cosa viene scalato e quando

- **Stampa inviata dallo slicer e confermata:** a fine stampa viene scalata in automatico dalla bobina scelta.
- **Stampa avviata dal display della stampante, a PC acceso:** a fine stampa compare la pagina
  **"Stampa rilevata"** per scegliere la bobina.
- **Stampa fatta a PC spento o con il programma chiuso:**
  - Klipper/Moonraker: recuperate tutte, perché Moonraker conserva lo storico.
  - Prusa/PrusaLink: recuperata solo l'ultima, se la stampante mostra ancora la schermata di fine stampa.

---

## 3. PrusaSlicer o OrcaSlicer

Il monitoraggio delle stampanti funziona con **qualsiasi slicer**: il programma legge lo stato dalle stampanti, non
dallo slicer. I grammi vengono letti sia dai file di PrusaSlicer sia da quelli di OrcaSlicer (`.gcode` e
`.bgcode`).

Per avere anche il **controllo prima dell'invio**, lo slicer deve eseguire il programma come **script di
post-elaborazione**: lo slicer aspetta la tua conferma prima di inviare il file. Il percorso va scritto **tra
virgolette, seguito da punto e virgola**:
```
"C:\MagazzinoFilamenti\MagazzinoFilamenti.exe";
```
Se usi Python al posto dell'.exe:
```
"C:\percorso\di\pythonw.exe" "C:\percorso\del\progetto\popup_conferma.py";
```

### PrusaSlicer

1. Attiva la modalità **Esperto** (in alto a destra).
2. Apri **Impostazioni di stampa → Opzioni di uscita → Script di post-elaborazione** e incolla la riga sopra.
3. Salva il preset con il dischetto. I preset di sistema (con il lucchetto) non si possono sovrascrivere: salvalo
   con un nome nuovo, per esempio `0.20mm BALANCED - Magazzino`.
4. Ripeti per ogni preset di stampa che usi.

### OrcaSlicer

1. Nella scheda del **processo** (impostazioni di stampa) attiva la modalità **Avanzata/Esperto** se la voce non
   compare.
2. Apri **Altro → Script di post-elaborazione** (in inglese *Others → Post-processing Scripts*) e incolla la riga
   sopra.
3. Salva il profilo di processo con un nome tuo e ripeti per ogni profilo che usi.

Senza lo script la stampa viene comunque rilevata: a fine stampa compare la pagina **"Stampa rilevata"** e scegli
lì la bobina usata.

**Cosa succede quando invii o esporti il file (es. "Invia a Prusa Connect", "Esporta G-code"):**
1. Si apre la finestra del programma con grammi richiesti, stampante, bobina montata e semaforo verde/rosso.
2. Scegli una delle tre azioni:
   - **Conferma e Invia a Connect:** il programma registra la stampa e lo slicer invia il file.
   - **Annulla Invio:** il file **non** viene inviato.
   - **Salta controllo:** il file viene inviato senza registrare nulla.

---

## 4. Codice segreto

Le parti 4–7 servono solo se vuoi usare l'app Android.

Lo script Google che collega PC e telefono è raggiungibile da internet, ma risponde solo a chi conosce il
**codice segreto**. Il codice lo scegli tu, ed è la stessa "password" da inserire in tre posti: script, programma
PC e app.

Crea un codice **lungo e casuale**: almeno 16 caratteri, solo lettere e numeri, senza spazi.
- Puoi usare un generatore di password.
- Oppure apri **PowerShell** su Windows e incolla questa riga, che stampa un codice di 24 caratteri:
  ```powershell
  -join ((48..57)+(65..90)+(97..122) | Get-Random -Count 24 | ForEach-Object {[char]$_})
  ```

Salvalo da qualche parte, per esempio in un password manager: ti servirà fra poco.

---

## 5. Script su Google Drive (Apps Script)

Lo script è un piccolo programma che gira **sul tuo account Google**. Fa da "ufficio postale": il PC ci deposita
l'elenco delle bobine, il telefono ci deposita le bobine nuove, e tutto finisce nella cartella
`Magazzino Filamenti (sync)` del tuo Drive.

### 5.1 Crea il progetto e incolla il codice
1. Sul PC apri **https://script.google.com** e accedi con il tuo account Google.
2. Clicca **Nuovo progetto**. Si apre l'editor con un file `Codice.gs` che contiene `function myFunction()`.
3. Apri il file `cloud/MagazzinoSync.gs` (dal codice sorgente o dalla pagina Releases) con il Blocco note e copia
   tutto il contenuto.
4. Nell'editor premi **Ctrl+A** e poi **Ctrl+V**: il nuovo codice sostituisce quello esistente.
5. Cerca la riga:
   ```js
   var CODICE_SEGRETO = "CAMBIA_QUESTO_CODICE";
   ```
   e sostituisci `CAMBIA_QUESTO_CODICE` con il **tuo codice segreto** (parte 4), lasciando le virgolette.
6. Premi **Ctrl+S** per salvare. Se vuoi, clicca su "Progetto senza titolo" e rinominalo, per esempio
   `Magazzino Sync`.

### 5.2 Pubblica lo script come App web
1. In alto a destra clicca **Esegui il deployment**, poi **Nuovo deployment**.
2. Clicca l'**ingranaggio** accanto a "Seleziona tipo" e scegli **App web**.
3. Compila:
   - **Descrizione:** a piacere (es. `v1`).
   - **Esegui come:** **Me**.
   - **Chi ha accesso:** **Chiunque**.
     - Non scegliere "Chiunque abbia un account Google" né "Solo io": il programma e l'app non riuscirebbero a
       collegarsi.
4. Clicca **Esegui il deployment**.

### 5.3 Autorizza l'accesso al Drive
1. Clicca **Autorizza accesso** e scegli il tuo account.
2. Compare "Google non ha verificato questa app". È normale: l'app l'hai creata tu e Google non l'ha esaminata.
   Clicca **Avanzate**, poi **Vai a Magazzino Sync (non sicuro)**.
3. Clicca **Consenti**. Lo script chiede di gestire file sul tuo Drive, ma in pratica usa solo la sua cartella.

### 5.4 Copia l'URL
Compare "Nuovo deployment completato". Sotto **Applicazione web → URL** clicca **Copia**. L'indirizzo ha questa
forma:
```
https://script.google.com/macros/s/AKfycb.................../exec
```
Questo è l'**URL App web**: serve nel programma PC e nell'app.

**Prova:** incolla l'URL nella barra del browser. Devi vedere un testo simile a
`{"ok":true,"servizio":"Magazzino Filamenti",...,"codice_segreto_impostato":true}`.
- Se vedi `"codice_segreto_impostato":false`, non hai cambiato il codice nello script: torna al punto 5.1.5, poi
  segui "Se modifichi lo script" qui sotto.
- Se vedi la pagina di accesso di Google, "Chi ha accesso" non è impostato su **Chiunque**.

### 5.5 Inseriscilo nel programma PC
1. Nel programma apri la scheda **Storico & Impostazioni**, sezione **App Android (sincronizzazione via Google
   Drive)**.
2. Inserisci **URL App web** e **Codice segreto**.
3. Premi **Salva**. Lo stato deve diventare "OK". Puoi forzare l'invio con **Sincronizza ora**.

### Se modifichi lo script
Le modifiche al codice non vengono pubblicate da sole: vale anche se cambi solo il codice segreto.
1. Clicca **Esegui il deployment**, poi **Gestisci deployment**.
2. Clicca la **matita**, scegli **Versione: Nuova versione**, poi **Esegui il deployment**.

L'URL resta lo stesso.

---

## 6. Chiave Gemini (gratuita)

Gemini è l'intelligenza artificiale di Google che legge l'etichetta dalla foto. Il piano gratuito non richiede la
carta di credito e basta ampiamente per fotografare bobine.

1. Apri **https://aistudio.google.com** e accedi con un account Google.
2. Al primo accesso accetta i termini d'uso.
3. Clicca **Get API key** ("Ottieni chiave API").
4. Clicca **Crea chiave API**. Se viene chiesto un progetto, scegli **Crea chiave API in un nuovo progetto**,
   oppure quello proposto.
5. Copia la chiave: inizia con **`AIza`**.

Questa chiave va inserita **solo nell'app Android**: il programma PC non la usa.

> Non attivare la fatturazione se vuoi restare gratis. Non pubblicare la chiave: se la perdi o qualcuno la vede,
> cancellala dalla stessa pagina e creane un'altra.

---

## 7. App Android

### 7.1 Installa l'app
1. Copia `MagazzinoFilamenti.apk` sul telefono: dal tuo Google Drive, via email o via cavo.
2. Aprilo dal telefono. Android chiede di **consentire l'installazione da questa fonte** (Chrome, Drive o
   Gestione file): consenti e installa.
   - Google Play Protect potrebbe avvisare che l'app non è conosciuta: scegli **Installa comunque**.
3. Apri **Magazzino Filamenti**.

### 7.2 Impostazioni dell'app
Nella scheda **Impostazioni**:

| Campo | Cosa inserire |
|---|---|
| **URL App web (…/exec)** | L'URL della parte 5.4, identico a quello del PC. |
| **Codice segreto** | Il codice della parte 4, identico a quello dello script e del PC. |
| **Chiave API Gemini** | La chiave `AIza…` della parte 6. |
| **Modello** | Lascia `gemini-flash-latest`. Cambialo solo se Google lo rinomina (vedi i problemi comuni). |

Premi **Salva**, poi **Prova connessione a Google Drive**. Nella scheda **Magazzino** deve comparire l'elenco
delle bobine del PC.

> Consiglio: manda a te stesso URL, codice e chiave via email o chat e copiali sul telefono, invece di
> riscriverli a mano.

### 7.3 Registrare una bobina nuova
1. Apri la scheda **Nuova bobina** e tocca **📷 Fotografa etichetta**, oppure **Galleria** per una foto già
   scattata.
2. Gemini compila marca, materiale, variante, colore e peso netto: controlla i dati e correggili se serve.
3. **Numero (#):** è il primo numero libero; scrivilo sulla flangia.
4. **Peso lordo attuale:** lascialo vuoto se la bobina è nuova. Se è già usata, pesala e inserisci il peso.
5. Premi **Invia al PC**.

Entro circa un minuto (il programma PC deve essere acceso) la bobina compare nel magazzino. Se nel frattempo quel
numero è stato occupato, il PC assegna il primo libero e il telefono ti mostra quale scrivere sulla flangia.

### 7.4 Note e foto
Nella scheda Magazzino tocca una bobina (o **📷 Dettagli**) per vedere la foto dell'etichetta e scrivere note.
Premi **Salva note**: arrivano al PC entro circa un minuto. Se modifichi la stessa nota su PC e telefono, vale
l'ultima modifica.

Sotto la foto ci sono **📷 Scatta**, **Galleria** e **Togli**: puoi aggiungere, sostituire o togliere la foto anche
di una bobina già registrata. La foto precedente viene cancellata dal PC e da Google Drive.

> Hai pubblicato lo script prima della versione 1.4? Copia di nuovo `MagazzinoSync.gs` nell'editor (rimettendo il
> tuo CODICE_SEGRETO), poi *Esegui il deployment → Gestisci deployment → matita → Versione: Nuova versione*.
> Senza questo passaggio note e foto non si sincronizzano (compare "Azione sconosciuta" o l'avviso di aggiornare lo
> script); il resto continua a funzionare. Solo salvare non basta: serve la **Nuova versione** del deployment.

---

## A cosa serve ogni parametro

| Parametro | Dove si inserisce | A cosa serve |
|---|---|---|
| **IP locale stampante** | PC → Stampanti Live → ingranaggio | Indirizzo per leggere lo stato della stampante in rete locale. |
| **Utente / Password PrusaLink** | PC → Stampanti Live → ingranaggio | Accesso a PrusaLink, che è protetto da password. |
| **API key Moonraker** | PC → Stampanti Live → ingranaggio | Solo se Moonraker richiede l'autenticazione. |
| **Script di post-elaborazione** | PrusaSlicer → Opzioni di uscita; OrcaSlicer → Processo → Altro | Fa aprire il controllo grammi/bobina prima di ogni invio. |
| **CODICE_SEGRETO** | Script Google, PC e telefono (uguale in tutti e tre) | Password che protegge lo script: senza, nessuno può leggere o scrivere i tuoi dati. |
| **URL App web (/exec)** | PC e telefono | Indirizzo dello script sul tuo account: è il punto d'incontro tra PC e telefono. |
| **Chiave API Gemini** | Solo telefono | Permette all'app di usare Gemini per leggere le etichette, a tuo nome e gratis. |
| **Modello Gemini** | Solo telefono | Quale versione di Gemini usare; quella predefinita va bene. |
| **Avvia con Windows** | PC → Storico & Impostazioni | Avvia il programma nascosto all'accensione, così nessuna stampa sfugge. |

Dove sono salvati:
- **PC:** nel file `magazzino_filamenti.db`, accanto all'.exe.
- **Telefono:** nella memoria privata dell'app.

Nessuno di questi parametri è scritto nel codice del programma.

---

## Problemi comuni

| Problema | Causa e soluzione |
|---|---|
| Lo stato nel PC dice **"Codice segreto errato"** | Il codice non è identico in script, PC e telefono. Controlla maiuscole/minuscole e spazi. Se l'hai cambiato nello script, pubblica una **Nuova versione** (parte 5). |
| **"Imposta CODICE_SEGRETO nello script"** | Nello script c'è ancora `CAMBIA_QUESTO_CODICE`. Cambialo e pubblica una **Nuova versione**. |
| Aprendo l'URL compare la **pagina di accesso Google** | "Chi ha accesso" non è **Chiunque**. Vai in *Gestisci deployment → matita*, imposta **Chiunque** e la **Nuova versione**. |
| L'app dice **chiave Gemini non valida** (errore 400/403) | Chiave copiata male o cancellata. Ricopiala da aistudio.google.com. |
| L'app dice **limite raggiunto** (errore 429) | Hai superato il limite gratuito al minuto o al giorno. Riprova più tardi. |
| L'app dice **modello non trovato** (errore 404) | Google ha rinominato il modello. Su aistudio.google.com guarda i nomi disponibili (es. `gemini-2.5-flash`) e inseriscilo nel campo **Modello**. |
| La bobina inviata dal telefono **non arriva sul PC** | Il programma PC deve essere acceso con URL e codice configurati. Controlla lo stato nella sezione App Android, oppure premi **Sincronizza ora**. |
| **Testa connessione** fallisce sulla stampante | Controlla l'IP (sul display della stampante) e che PC e stampante siano sulla stessa rete. Per PrusaLink controlla utente e password. |
| Lo slicer non apre il controllo | Controlla lo script di post-elaborazione: percorso **tra virgolette** e **punto e virgola** finale. Verifica di usare il preset/profilo in cui l'hai salvato. |
| Grammi a **0** su una stampa | Il programma non è riuscito a leggere il file dalla stampante. Correggi dallo **Storico** con **Rettifica / Annulla**. |

Se qualcosa non funziona, i file `magazzino_app.log` e `popup_conferma.log` accanto all'.exe dicono cosa è
successo.
