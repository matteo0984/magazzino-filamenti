# Configuration guide

**English** · [Italiano](GUIDA_CONFIGURAZIONE.md)

This guide explains how to set up **Filament Inventory** from start to finish. You do it once; each part says where
to find the data you need. Button names are the ones shown with the interface in English (the default language).

| Part | Used for | Required? | Time |
|---|---|---|---|
| [1. Windows program](#1-windows-program) | Inventory on the PC | Yes | 2 min |
| [2. Printers on the local network](#2-printers-on-the-local-network) | Deducting grams when a print ends | Recommended | 5 min |
| [3. PrusaSlicer or OrcaSlicer](#3-prusaslicer-or-orcaslicer) | Check before sending a print | Recommended | 3 min |
| [4. Secret code](#4-secret-code) | Protecting the Google script | For the Android app | 1 min |
| [5. Script on Google Drive](#5-script-on-google-drive-apps-script) | Connecting PC and phone | For the Android app | 5 min |
| [6. Gemini key](#6-gemini-key-free) | Automatic label reading | For the Android app | 2 min |
| [7. Android app](#7-android-app) | Registering spools and managing the inventory from the phone | Optional | 3 min |

At the end you'll find [what each setting is for](#what-each-setting-is-for) and the
[solutions to common problems](#common-problems).

---

## 1. Windows program

1. Download `MagazzinoFilamenti.exe` from the **Releases** page.
2. Create a permanent folder, for example `C:\MagazzinoFilamenti\`, and put the .exe in it.
   - The database (`magazzino_filamenti.db`) and the logs are created in this folder. Don't move it after
     configuring the slicer.
   - To back up the inventory, just copy `magazzino_filamenti.db` while the program is closed.
3. Double-click the .exe.
   - Windows may show "Windows protected your PC", because the .exe is not digitally signed. Click
     **More info**, then **Run anyway**.
   - Some antivirus programs wrongly flag programs built with PyInstaller. If you don't trust it, run the source
     code with Python (see the README).
4. The program opens with three tabs: **Spool Inventory**, **Printers**, **History & Settings**.

**Language.** The program starts in English. To change it, open *History & Settings*, choose the language in the
**Language** menu and confirm the restart. Available: English, Español, Français, Deutsch, Italiano.

**First spools.** In the *Spool Inventory* tab press **New Spool**. The program suggests the first free number:
write it with a marker on the spool flange. Pick the color by clicking the spool drawing (quick colors, color
spectrum or HEX code).

**Spool list.** At the top you can search by brand, color or number and filter by **material** and **brand**
(*Other* shows the brands not in the list). Each spool has two buttons:
- **Details:** label photo (if the spool was registered from the phone), notes, **Recalibrate (scale)**
  (enter the gross weight on the scale, the tare is subtracted) and **Dried today**.
- **Delete:** after a confirmation it deletes the spool, its notes and photo (from the PC immediately, from Google
  Drive at the next sync). The number becomes free again; the usage history is kept.

**Photos without a spool on Drive.** At every start the program moves to the Google Drive trash the photos in the
`foto` folder that don't belong to any spool, for example after reinstalling the program from scratch. The photos
of your spools (finished ones included), those still arriving from the phone and those uploaded in the last hour
are always kept. They can be restored from the Drive trash for 30 days. This needs the version 1.5.11 script.

**Closing and automatic start.**
- The window's X hides the program next to the clock. To really close it, right-click the orange icon and choose
  **Quit**.
- At the bottom of the *History & Settings* tab enable **Start with Windows**: the program starts hidden every time
  the PC is turned on and always follows your prints.

---

## 2. Printers on the local network

The program asks the printers for their status directly on the home network. You can add as many printers as you
like, Prusa or Klipper.

1. In the **Printers** tab press **+ Add printer**.
2. Enter any **name**. It's best if it contains the model (e.g. `Prusa CORE One+`, `Prusa MK4S`, `Voron 2.4`):
   that way the check before sending preselects the right printer by itself.
3. Choose the **type**: **Prusa (PrusaLink)** or **Klipper (Moonraker)**.
4. Fill in the fields (see the tables below), press **Test connection** and then **Save**.

Each printer appears as a card with status, file, progress and loaded spool. To change IP or password, or to delete
it, use the **gear** icon on its card. If you delete a printer, its usage history is kept.

### Prusa (PrusaLink): CORE One, MK4, XL, MINI and similar

| Field | Where to find it |
|---|---|
| **Local IP** | Printer display: *Settings → Network* (e.g. `192.168.1.50`). |
| **User** | Usually `maker`. It's on the same PrusaLink screen. |
| **Password / API key** | Display: *Settings → Network → PrusaLink*, "Password" item. The eye icon shows it in clear text. |

PrusaLink stays active even when the print is started from Prusa Connect.

### Klipper (Moonraker): Voron and any Klipper printer

| Field | Where to find it |
|---|---|
| **Local IP** | The address you use to open Mainsail or Fluidd in the browser (e.g. `192.168.1.60`). If Moonraker is not on port 80, add `:7125`. |
| **API key (optional)** | Only needed if Moonraker requires authentication. Leave it empty if you open Mainsail/Fluidd without a password. |

> It's best to give the printers a **fixed IP** (DHCP reservation on the router), so the address doesn't change.

### What is deducted, and when

- **Print sent from the slicer and confirmed:** when it ends it is deducted automatically from the chosen spool.
- **Print started from the printer display, with the PC on:** when it ends the **"Print detected"** page appears,
  to choose the spool.
- **Print made with the PC off or the program closed:**
  - Klipper/Moonraker: all recovered, because Moonraker keeps a history.
  - Prusa/PrusaLink: only the last one is recovered, if the printer still shows the end-of-print screen.

---

## 3. PrusaSlicer or OrcaSlicer

Printer monitoring works with **any slicer**: the program reads the status from the printers, not from the slicer.
The grams are read from both PrusaSlicer and OrcaSlicer files (`.gcode` and `.bgcode`).

To also get the **check before sending**, the slicer must run the program as a **post-processing script**: the
slicer waits for your confirmation before sending the file. Write the path **in quotes, followed by a semicolon**:
```
"C:\MagazzinoFilamenti\MagazzinoFilamenti.exe";
```
If you use Python instead of the .exe:
```
"C:\path\to\pythonw.exe" "C:\path\to\project\popup_conferma.py";
```

### PrusaSlicer

1. Switch to **Expert** mode (top right).
2. Open **Print Settings → Output options → Post-processing scripts** and paste the line above.
3. Save the preset with the disk icon. System presets (with the lock) can't be overwritten: save it with a new
   name, for example `0.20mm BALANCED - Inventory`.
4. Repeat for every print preset you use.

### OrcaSlicer

1. In the **process** tab (print settings) switch to **Advanced/Expert** mode if the item doesn't appear.
2. Open **Others → Post-processing Scripts** and paste the line above.
3. Save the process profile with your own name and repeat for every profile you use.

Without the script the print is detected anyway: when it ends the **"Print detected"** page appears and you choose
the spool used there.

**What happens when you send or export the file (e.g. "Send to Prusa Connect", "Export G-code"):**
1. The confirmation panel opens, with grams required, printer (drop-down menu), loaded spool and a green/red bar.
   With **Change** you open the spool list, with search and material filter.
2. Choose one of three actions:
   - **Send to Printer:** the program records the print and the slicer sends the file.
   - **Cancel Sending:** the file is **not** sent. The slicer shows an error message: that's normal, it's the only
     way a script can stop the sending.
   - **Continue without deducting filament:** the file is sent without recording anything.
3. After your answer the program goes back to how it was (for example hidden next to the clock).

---

## 4. Secret code

Parts 4–7 are only needed if you want to use the Android app.

The Google script that connects PC and phone is reachable from the internet, but it only answers whoever knows the
**secret code**. You choose the code, and it's the same "password" to enter in three places: script, PC program
and app.

Create a **long, random** code: at least 16 characters, letters and numbers only, no spaces.
- You can use a password generator.
- Or open **PowerShell** on Windows and paste this line, which prints a 24-character code:
  ```powershell
  -join ((48..57)+(65..90)+(97..122) | Get-Random -Count 24 | ForEach-Object {[char]$_})
  ```

Save it somewhere, for example in a password manager: you'll need it shortly.

---

## 5. Script on Google Drive (Apps Script)

The script is a small program that runs **on your Google account**. It works like a "post office": the PC leaves
the spool list there, the phone leaves new spools and changes, and everything ends up in the
`Magazzino Filamenti (sync)` folder of your Drive.

### 5.1 Create the project and paste the code
1. On the PC open **https://script.google.com** and sign in with your Google account.
2. Click **New project**. The editor opens with a `Code.gs` file containing `function myFunction()`.
3. Open the file `MagazzinoSync.gs` (from the Releases page or `cloud/` in the source code) with Notepad and copy
   all of it.
4. In the editor press **Ctrl+A** and then **Ctrl+V**: the new code replaces the existing one.
5. Find the line:
   ```js
   var CODICE_SEGRETO = "CAMBIA_QUESTO_CODICE";
   ```
   and replace `CAMBIA_QUESTO_CODICE` with **your secret code** (part 4), keeping the quotes.
6. Press **Ctrl+S** to save. If you like, click "Untitled project" and rename it, for example `Magazzino Sync`.

### 5.2 Publish the script as a web app
1. Top right, click **Deploy**, then **New deployment**.
2. Click the **gear** next to "Select type" and choose **Web app**.
3. Fill in:
   - **Description:** anything (e.g. `v1`).
   - **Execute as:** **Me**.
   - **Who has access:** **Anyone**.
     - Don't choose "Anyone with a Google account" or "Only myself": the program and the app couldn't connect.
4. Click **Deploy**.

### 5.3 Authorize access to Drive
1. Click **Authorize access** and choose your account.
2. "Google hasn't verified this app" appears. That's normal: you created the app and Google hasn't reviewed it.
   Click **Advanced**, then **Go to Magazzino Sync (unsafe)**.
3. Click **Allow**. The script asks to manage files on your Drive, but in practice it only uses its own folder.

### 5.4 Copy the URL
"New deployment" appears. Under **Web app → URL** click **Copy**. The address looks like this:
```
https://script.google.com/macros/s/AKfycb.................../exec
```
This is the **Web app URL**: you need it in the PC program and in the app.

**Test:** paste the URL in the browser's address bar. You should see text like
`{"ok":true,"servizio":"Magazzino Filamenti",...,"codice_segreto_impostato":true}`.
- If you see `"codice_segreto_impostato":false`, you didn't change the code in the script: go back to step 5.1.5,
  then follow "If you change the script" below.
- If you see the Google sign-in page, "Who has access" is not set to **Anyone**.

### 5.5 Enter it in the PC program
1. In the program open the **History & Settings** tab, section **Android app (sync via Google Drive)**.
2. Enter **Web app URL** and **Secret code**.
3. Press **Save**. The status should become "OK". You can force a sync with **Sync now**.

### If you change the script
Changes to the code are not published by themselves: this also applies if you only change the secret code.
1. Click **Deploy**, then **Manage deployments**.
2. Click the **pencil**, choose **Version: New version**, then **Deploy**.

The URL stays the same.

> **Updating from a version before 1.5?** Paste the new `MagazzinoSync.gs` again (putting back your
> CODICE_SEGRETO) and publish a **New version** as described above. Without this step, Delete, Recalibrate and
> Dried today from the phone don't reach the PC. Just saving is not enough.

> **Updating from a version before 1.5.11?** Repeat the same step: the new script is needed to delete from Drive
> the photos that don't belong to any spool. Without it the program works as before and the sync line reminds you
> to update the script.

---

## 6. Gemini key (free)

Gemini is Google's AI that reads the label from the photo. The free plan doesn't require a credit card and is more
than enough for photographing spools.

1. Open **https://aistudio.google.com** and sign in with a Google account.
2. On first access accept the terms of use.
3. Click **Get API key**.
4. Click **Create API key**. If a project is requested, choose **Create API key in new project**, or the one
   suggested.
5. Copy the key: it starts with **`AIza`**.

This key goes **only into the Android app**: the PC program doesn't use it.

> Don't enable billing if you want to stay free. Don't publish the key: if you lose it or someone sees it, delete it
> from the same page and create another one.

---

## 7. Android app

### 7.1 Install the app
1. Copy `MagazzinoFilamenti.apk` to the phone: from your Google Drive, by email or by cable.
2. Open it on the phone. Android asks to **allow installation from this source** (Chrome, Drive or Files): allow it
   and install.
   - Google Play Protect may warn that the app is unknown: choose **Install anyway**.
3. Open **Filament Inventory**.

### 7.2 App settings
In the **Settings** tab:

| Field | What to enter |
|---|---|
| **Language** | The interface language. It changes immediately. |
| **Web app URL (…/exec)** | The URL from part 5.4, identical to the PC one. |
| **Secret code** | The code from part 4, identical to the script and the PC. |
| **Gemini API key** | The `AIza…` key from part 6. |
| **Model** | Leave `gemini-flash-latest`. Change it only if Google renames it (see common problems). |

Press **Save**, then **Test connection to Google Drive**. The PC spool list should appear in the **Inventory** tab.

> Tip: send yourself URL, code and key by email or chat and copy them on the phone, instead of typing them by hand.

### 7.3 Registering a new spool
1. Open the **New spool** tab and tap **Photograph label**, or **Gallery** for a photo already taken.
2. Gemini fills in brand, material, variant, color and net weight: check the data and correct it if needed. Tap the
   spool drawing to change the color.
3. **Number (#):** it's the first free number; write it on the flange.
4. **Current gross weight:** leave it empty if the spool is new. If it's already used, weigh it and enter the weight.
5. Tap **Send to PC**.

Within about a minute (the PC program must be running) the spool appears in the inventory. If that number was taken
in the meantime, the PC assigns the first free one and the phone shows which one to write on the flange. The icon
at the top right of the Inventory tab shows the spools sent from the phone; **Clear log** empties that list.

### 7.4 Managing spools from the phone
In the Inventory tab you can search and filter by **material** and **brand**. **Details** opens the spool page:
- **Photo:** **Take photo**, **Gallery** and **Remove** add, replace or remove the label photo.
- **Notes:** tap **Save notes**; if you edit the same note on PC and phone, the last change wins.
- **Recalibrate**, **Dried today**, **Delete:** same as on the PC.

The PC records every change within about a minute.

---

## What each setting is for

| Setting | Where you enter it | What it's for |
|---|---|---|
| **Printer local IP** | PC → Printers → gear | Address used to read the printer status on the local network. |
| **PrusaLink user / password** | PC → Printers → gear | Access to PrusaLink, which is password protected. |
| **Moonraker API key** | PC → Printers → gear | Only if Moonraker requires authentication. |
| **Post-processing script** | PrusaSlicer → Output options; OrcaSlicer → Process → Others | Opens the grams/spool check before each send. |
| **CODICE_SEGRETO** | Google script, PC and phone (same in all three) | Password that protects the script: without it, nobody can read or write your data. |
| **Web app URL (/exec)** | PC and phone | Address of the script on your account: the meeting point between PC and phone. |
| **Gemini API key** | Phone only | Lets the app use Gemini to read labels, in your name and for free. |
| **Gemini model** | Phone only | Which version of Gemini to use; the default one is fine. |
| **Language** | PC → History & Settings; phone → Settings | Interface language (EN, ES, FR, DE, IT). PC and phone can use different languages. |
| **Start with Windows** | PC → History & Settings | Starts the program hidden at power-on, so no print is missed. |

Where they are saved:
- **PC:** in the `magazzino_filamenti.db` file, next to the .exe.
- **Phone:** in the app's private storage.

None of these settings is written in the program's code.

---

## Common problems

| Problem | Cause and solution |
|---|---|
| The PC status says **"Codice segreto errato"** (wrong secret code) | The code is not identical in script, PC and phone. Check upper/lower case and spaces. If you changed it in the script, publish a **New version** (part 5). |
| **"Imposta CODICE_SEGRETO nello script"** | The script still contains `CAMBIA_QUESTO_CODICE`. Change it and publish a **New version**. |
| Opening the URL shows the **Google sign-in page** | "Who has access" is not **Anyone**. Go to *Manage deployments → pencil*, set **Anyone** and **New version**. |
| The app says **invalid Gemini key** (error 400/403) | Key copied wrongly or deleted. Copy it again from aistudio.google.com. |
| The app says **limit reached** (error 429) | You exceeded the free per-minute or per-day limit. Try again later. |
| The app says **model not found** (error 404) | Google renamed the model. On aistudio.google.com check the available names (e.g. `gemini-2.5-flash`) and enter it in the **Model** field. |
| The spool sent from the phone **doesn't reach the PC** | The PC program must be running with URL and code configured. Check the status in the Android app section, or press **Sync now**. |
| Delete/Recalibrate from the phone **don't reach the PC** | The script on Drive is older than version 1.5: update it and publish a **New version** (part 5). |
| **Test connection** fails on the printer | Check the IP (on the printer display) and that PC and printer are on the same network. For PrusaLink check user and password. |
| The slicer doesn't open the check | Check the post-processing script: path **in quotes** and final **semicolon**. Make sure you're using the preset/profile where you saved it. |
| After **Cancel Sending** the slicer shows an error | Normal: it's how the script tells the slicer not to send the file. Press OK and send again when you're ready. |
| **0 g** on a print | The program couldn't read the file from the printer. Fix it from the **History** with **Correct / Undo**. |

If something doesn't work, the `magazzino_app.log` and `popup_conferma.log` files next to the .exe say what
happened.
