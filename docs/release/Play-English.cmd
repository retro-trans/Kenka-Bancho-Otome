@echo off
setlocal
title Kenka Bancho Otome English
cd /d "%~dp0"
for %%F in (KboEnglish.exe KboText.dll KboEnglish.dat KboWords.dat KboLettering.dat KboCredits.dat KboNames.dat) do if not exist "%%F" (
    echo %%F is missing. Unzip the whole package again into a new folder.
    goto stop
)
if not exist "%SystemRoot%\System32\msvcp140_atomic_wait.dll" (
    echo The Microsoft Visual C++ runtime is missing. Install the x64 version from
    echo https://aka.ms/vs/17/release/vc_redist.x64.exe and try again.
    goto stop
)
if not exist "portable\fs\vs0\sys\external\*.suprx" (
    echo The PS Vita firmware is not installed yet. See README.txt, step 2.
    echo Opening the emulator so that you can install it.
    goto setup
)
if not exist "portable\fs\ux0\app\PCSG00829\eboot.bin" (
    echo The game is not installed yet. See README.txt, step 3.
    echo Opening the emulator so that you can install it.
    goto setup
)
set SDL_JOYSTICK_DIRECTINPUT=0
if /I "%~1"=="--check" (
    echo Ready to play.
    exit /b 0
)
start "" "%~dp0KboEnglish.exe" --keep-config --frontend sdl -r PCSG00829
exit /b 0
:setup
if /I "%~1"=="--check" exit /b 2
pause
call "%~dp0Setup.cmd"
exit /b 2
:stop
if /I not "%~1"=="--check" pause
exit /b 1
