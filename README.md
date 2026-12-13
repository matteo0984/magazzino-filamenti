# Filament Inventory (Magazzino Filamenti)

**English** · [Italiano](README.it.md)

Inventory manager for 3D-printing filament spools, in two parts:

- a **Windows program** that works with **PrusaSlicer** or **OrcaSlicer** and follows your printers on the home
  network;
- an **Android app** that photographs the label of new spools and, with **Gemini** AI, reads brand, material,
  color and weight.

The PC and the phone exchange data through a folder on **your own** Google Drive, so the phone also works away from
home, on mobile data.

Both programs are available in **English, Español, Français, Deutsch and Italiano** (English on first start).

![Spool inventory on Windows and Android](docs/img/en_inventory.png)

> The project was born for a **Prusa CORE One+** (PrusaLink) and a **Voron 2.4** (Klipper/Moonraker). You can add as
> many printers as you like, of type **Prusa (PrusaLink)** or **Klipper (Moonraker)**; other models of these two
> families should work the same way, but they have not been tested.

---

## What it does

### Windows program
- **Spool inventory:** every spool has a number (the one you write with a marker on the flange), brand, material,
  color, remaining weight, tare and last drying date.
  - Filter the list by **material** and by **brand**, or search by brand, color or number.
  - **Delete** a spool when it is empty: its number becomes free again for the next one.
  - **Details:** notes (temperatures, impressions…), the label photo taken with the phone, **Recalibrate (scale)**
    (weigh the spool, the program subtracts the tare) and **Dried today**.
- **Your printers:** with **+ Add printer** you choose name and type (Prusa or Klipper); IP and password are set
  with the gear icon on each printer card.
- **Check before printing:** when you send or export the file from PrusaSlicer or OrcaSlicer, the program shows
  how many grams are needed and whether the loaded spool is enough (green/red). The file is sent only after you
  confirm.
- **Automatic filament deduction:** the program reads the printers' status **on the local network** and, when a
  print ends, deducts the grams from the spool. It works with any slicer.
  - Completed print: 100% of the grams.
  - Stopped print: only the printed part.
- **Prints started from the printer display:** when they end, the **"Print detected"** page asks which spool was
  used.
- **Usage history** with correction, icon next to the clock, automatic start with Windows.

![Printers and spool details](docs/img/en_printers.png)

### Android app
- Photograph the label and Gemini fills in brand, material, color and net weight. Check the data and tap
  **Send to PC**. The color can also be picked from quick colors, a full color spectrum or a HEX code.
- The PC imports the spool within a minute and assigns it the first free number.
- The phone always shows the spool list with the remaining grams, filtered by material and brand, even offline
  (last list downloaded).
- **Details** of each spool: photo, notes, **Recalibrate**, **Dried today** and **Delete**. Changes reach the PC
  within a minute, so the inventory can be fully managed from the phone.

![Confirmation before sending and new spool on the phone](docs/img/en_confirm.png)

---

## How it works

```
 PrusaSlicer / OrcaSlicer ──(post-processing script)──► Windows program ──(home network)──► Printers
                                                             │                      (PrusaLink / Moonraker)
                                                             │  spool list ▲ ▼ new spools & changes
                                                             ▼
                                             Google Drive (your account, via Apps Script)
                                                             ▲
                                                             │
                                             Android app ──► Gemini (label reading)
```

- Printers are queried **only on the local network**, never through the cloud.
- The "bridge" to the phone is a small Google script (Apps Script) that **you publish on your own account**.
  No third-party server: the data stays on your Google Drive, in the `Magazzino Filamenti (sync)` folder.
- Gemini only receives the label photo, using **your** free key.

---

## Quick installation

Requirements: Windows 10/11, PrusaSlicer or OrcaSlicer. For the app: an Android 8 or newer phone and a Google
account.

- **Download:** on the [latest release](https://github.com/matteo0984/magazzino-filamenti/releases/latest) page,
  section *Assets* at the bottom, download `MagazzinoFilamenti.exe` and `MagazzinoFilamenti.apk`.
- **Folder:** put `MagazzinoFilamenti.exe` in a permanent folder, for example `C:\MagazzinoFilamenti\`. Database
  and logs are created next to the .exe.
- **Configuration:** follow the **[Configuration guide](CONFIGURATION_GUIDE.md)** step by step: printers on the
  local network, PrusaSlicer or OrcaSlicer, Google Drive script and secret code, Gemini key, Android app.
- **Language:** both programs start in English. Change it in *History & Settings → Language* on the PC and in
  *Settings → Language* on the phone.

You can use the Windows program alone: Google Drive, Gemini and the Android app are optional.

---

## Using the source code

### Windows program (Python 3.10 or newer)
```powershell
python -m pip install -r requirements.txt
python magazzino_app.py
```
To build the .exe: double-click `build_exe.bat` (uses PyInstaller).

| File | Role |
|---|---|
| `magazzino_app.py` | Main program: interface, tray icon, printer monitoring |
| `database.py` | SQLite database `magazzino_filamenti.db` |
| `gcode_parser.py` | Reads grams, material, time and printer from `.gcode` and `.bgcode` |
| `popup_conferma.py` / `pannello_conferma.py` | Confirmation before sending from the slicer |
| `sync_cloud.py` | Sync with the Android app through Google Drive |
| `lingue.py` | Translations (EN, ES, FR, DE, IT); also generates the table used by the Android app |
| `avvio.py` | Entry point of the .exe |
| `cloud/MagazzinoSync.gs` | Google script to publish as a web app |

### Android app (Kotlin + Jetpack Compose)
Source in `android_app/`. Build it with Android Studio, or with `build_apk.bat` (needs JDK 17+ and the Android SDK;
the file shows where it looks for them).

**Translations:** the texts of both programs are in `lingue.py` (Italian text → English, Spanish, French, German).
After adding or changing a text, regenerate the Android table:
```powershell
python -c "import lingue; lingue.esporta_kotlin('android_app/app/src/main/kotlin/it/magazzino/filamenti/data/Traduzioni.kt')"
```

---

## Privacy and security

- The Google script runs **with your account** and only writes to the `Magazzino Filamenti (sync)` folder.
- It is reachable from the internet ("Who has access: Anyone"), but it only answers whoever knows your **secret
  code**. Choose it long and random and don't share it.
- With Gemini's free plan, Google may use the content you send to improve its services. The app only sends the
  label photo.
- The Gemini key, the secret code and the printer passwords stay on your PC and your phone: they are not written in
  the code and are not sent to anyone except Google.

---

## License

Released under the **MIT** license: see [LICENSE](LICENSE). You can use, modify and redistribute it freely. The
software is provided "as is", without warranty.

This is not an official product of Prusa Research, Voron Design, Bambu Lab or Google. The names mentioned belong
to their respective owners.
