# Run only the PCSG00829 headless test profile. Safe to inspect without -Start.
[CmdletBinding()]
param(
    [switch]$Start,
    [string]$InstalledRoot = $env:KBO_VITA3K,
    [string]$Controller = "$HOME\.codex\skills\vita3k-ai\scripts\play.py",
    [ValidateRange(0,3)][int]$Slots = 0
)
$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$root = Join-Path $project 'work\emulator\vita3k'
$installed = Join-Path (Split-Path $project -Parent) 'Kenka Bancho Otome 2nd Rumble!! (Vita)\work\emulator\vita3k-headless'
if ($InstalledRoot) {
    $root = (Resolve-Path -LiteralPath $InstalledRoot).Path
} elseif (Test-Path -LiteralPath "$installed\portable\fs\ux0\app\PCSG00829\eboot.bin") {
    $root = $installed
}
$title = 'PCSG00829'
$app = Join-Path $root "portable\fs\ux0\app\$title"
$update = Join-Path $root "portable\fs\ux0\patch\$title"
$out = Join-Path $project ("work\ui\{0}-{1}" -f $title, (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
$exe = Join-Path $root 'Vita3K.exe'
$missing = @($Controller, $exe, "$root\vita3k_headless.py", "$root\vita3k_states.py",
             "$root\portable\fs\os0\psp2config_vita.skprx",
             "$root\portable\fs\vs0\sys\external\apputil.suprx",
             "$root\portable\fs\sa0\data\font\pgf\ltn0.pgf",
             "$root\portable\fs\sa0\data\font\pgf\jpn0.pgf") |
    Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) }
Write-Host "Headless muted session for $title on a temporary profile copy"
Write-Host "Source $app"
Write-Host "Capture $out"
if ($missing) {
    foreach ($item in $missing) { Write-Host "Missing $item" }
    if ($Start) { throw 'The dedicated runtime is incomplete.' }
    return
}
# Apply the same executable marker check as the skill before requiring the game.
@'
import sys
from pathlib import Path
root = Path(sys.argv[1])
if b"--headless-gdb" not in (root / "Vita3K.exe").read_bytes():
    sys.exit("Expected the headless-emu fork")
sys.path.insert(0, str(root))
from vita3k_headless import Vita3K
from vita3k_states import clone
print("Vita3K AI preflight passed (headless marker, Python clients, firmware and font samples)")
'@ | python -B - $root
if ($LASTEXITCODE -ne 0) { throw 'Vita3K AI runtime check failed.' }
$missingApp = @("$app\eboot.bin", "$app\sce_sys\param.sfo") |
    Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) }
if ($missingApp) {
    foreach ($item in $missingApp) { Write-Host "Missing game file $item" }
    if ($Start) { throw "Install $title in the dedicated test profile first." }
    return
}
if (Test-Path -LiteralPath $update) { throw "Review update overlay before testing the base build at $update" }
if ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -ne 'afd552aec074b7f5b1a421d7d1b66b69b2a955dcfed104d03b9f14a92c5951e1') {
    Write-Warning 'This executable differs from the version tested with PCSG00829.'
}
python -B "$PSScriptRoot\inventory.py" $app
if ($LASTEXITCODE -ne 0) { throw 'App inventory failed.' }
if (!$Start) { Write-Host 'Dry run. Pass -Start to play.'; return }
foreach ($log in Get-ChildItem -Path "$project\work\ui\PCSG00829-*\session.jsonl") {
    $records = Get-Content -LiteralPath $log.FullName | ForEach-Object { $_ | ConvertFrom-Json }
    $ready = $records | Where-Object ready | Select-Object -First 1
    if ($ready -and !$records[-1].closed) {
        $active = Get-Process -Id $ready.status.pid -ErrorAction SilentlyContinue
        if ($active -and $active.Path -eq $ready.runtime) { throw "Session active in $($log.DirectoryName)" }
    }
}
# The skill controller checks the headless executable marker and chooses a free loopback port.
$oldInput = $env:SDL_JOYSTICK_DIRECTINPUT
try {
    # The headless controller uses virtual input. Avoid the Windows haptic COM failure.
    $env:SDL_JOYSTICK_DIRECTINPUT = '0'
    python -B -u $Controller $title --root $root --out $out --slots $Slots
    if ($LASTEXITCODE -ne 0) { throw "Check the session log under $out" }
} finally {
    $env:SDL_JOYSTICK_DIRECTINPUT = $oldInput
}
