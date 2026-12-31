@echo off
setlocal
rem Keep this launcher in work\output. The emulator and the game stay in the private workspace.
pushd "%~dp0..\emulator\english-full" || exit /b 1
if not exist "KboEnglish.exe" goto missing
if not exist "KboText.dll" goto missing
for %%F in (KboEnglish.dat KboWords.dat KboLettering.dat KboCredits.dat KboNames.dat) do if not exist "%%F" goto missing
if not exist "portable\fs\ux0\app\PCSG00829\eboot.bin" goto missing
findstr /X /C:"audio-volume: 0" "portable\config.yml" >nul || goto missing
findstr /X /C:"backend-renderer: Vulkan" "portable\config.yml" >nul || goto missing
findstr /X /C:"memory-mapping: double-buffer" "portable\config.yml" >nul || goto missing
set SDL_JOYSTICK_DIRECTINPUT=0
if /I "%~1"=="--check" (
    echo English 0.1.9 - PCSG00829 - local draft - muted
    popd
    exit /b 0
)
"KboEnglish.exe" --keep-config --frontend sdl -r PCSG00829
set "result=%errorlevel%"
popd
exit /b %result%
:missing
echo Check the English files, PCSG00829, Vulkan double-buffer mode and muted audio setting.
popd
exit /b 1

