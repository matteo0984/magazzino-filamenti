@echo off
REM Ricostruisce MagazzinoFilamenti.exe nella cartella del progetto.
REM I file temporanei di PyInstaller finiscono in %TEMP%\magazzino_build e vengono cancellati.
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller || goto :errore
python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name MagazzinoFilamenti ^
  --collect-data customtkinter ^
  --hidden-import pystray._win32 --hidden-import lingue ^
  --icon "%~dp0icona.ico" ^
  --add-data "%~dp0icona.ico;." ^
  --add-data "%~dp0icona.png;." ^
  --add-data "%~dp0bobina_corpo.png;." ^
  --add-data "%~dp0bobina_filo.png;." ^
  --add-data "%~dp0ic_tab_nuova.png;." ^
  --add-data "%~dp0ic_tab_magazzino.png;." ^
  --add-data "%~dp0ic_storico.png;." ^
  --add-data "%~dp0ic_stampanti.png;." ^
  --distpath "%~dp0." ^
  --workpath "%TEMP%\magazzino_build" ^
  --specpath "%TEMP%\magazzino_build" ^
  avvio.py || goto :errore
rmdir /s /q "%TEMP%\magazzino_build" 2>nul
echo.
echo Creato: %~dp0MagazzinoFilamenti.exe
pause
exit /b 0
:errore
echo.
echo ERRORE durante la creazione dell'eseguibile.
pause
exit /b 1
