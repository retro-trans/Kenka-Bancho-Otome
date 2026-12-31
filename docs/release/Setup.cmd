@echo off
rem Opens the emulator window to install the firmware and the game.
rem DirectInput is off because it stops the emulator from starting on some PCs.
cd /d "%~dp0"
set SDL_JOYSTICK_DIRECTINPUT=0
start "" "%~dp0KboEnglish.exe" --keep-config
