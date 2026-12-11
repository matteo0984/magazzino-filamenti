@echo off
REM Ricostruisce l'app Android e copia l'APK nella cartella del progetto (MagazzinoFilamenti.apk).
REM Servono un JDK 17 o piu' recente e l'Android SDK (compileSdk 36), per esempio installati con Android Studio.
REM Se JAVA_HOME / ANDROID_HOME non sono gia' impostati, vengono provati i percorsi qui sotto: modificali se serve.
cd /d "%~dp0android_app"
if not defined JAVA_HOME if exist "%LOCALAPPDATA%\Programs\jdk-21" set "JAVA_HOME=%LOCALAPPDATA%\Programs\jdk-21"
if not defined JAVA_HOME if exist "%ProgramFiles%\Android\Android Studio\jbr" set "JAVA_HOME=%ProgramFiles%\Android\Android Studio\jbr"
if not defined ANDROID_HOME set "ANDROID_HOME=%LOCALAPPDATA%\Android\Sdk"
call gradlew.bat assembleDebug || goto :errore
copy /y "app\build\outputs\apk\debug\app-debug.apk" "%~dp0MagazzinoFilamenti.apk" >nul || goto :errore
echo.
echo Creato: %~dp0MagazzinoFilamenti.apk
pause
exit /b 0
:errore
echo.
echo ERRORE durante la creazione dell'APK.
pause
exit /b 1
