# PCSG00829 tools • 0.1.6

For 0.1.6 see the playtest. Preview `python -B tools/school.py` then add `--write` to regenerate all tables. Run `python -B tools/check_school.py work/playtests/PCSG00829-20261229-1523` to compare generated text, table coverage and the captured line bands. The local source samples used for validation remain under ignored work/source. Use the existing language-only build step in [the runtime guide](in_game.md).

Run from the project root with Python 3.11 or newer. Start with a dry run and review the sample before using a write flag.

| Command | Purpose |
| --- | --- |
| `python -B tools/kbo.py` | Verify the original PKG and SFO, test an unchanged rebuild byte for byte, and read back the two English title fields in memory. |
| `python -B tools/kbo.py --write` | Save isolated fixtures in `work/source/metadata` and initialize `work/translation/en/title.json` if missing. Existing working translations are preserved. |
| `python -B tools/strip_jp.py` | Check local title records against their original text, IDs, fingerprints and capacities. Preview the English export. |
| `python -B tools/strip_jp.py --write` | Export only IDs, source fingerprints and English title strings to `title.en.json`. Run the metadata check again after editing. |
| `python -B tools/test_kbo.py` | Check unchanged bytes, allowed changes, stale IDs and text, overflow, malformed pointers, revision identity, glossary and inventory fixtures. |
| `python -B tools/inventory.py incoming/PCSG00829` | Inspect one readable app tree. A ZIP file path also works. Require matching SFO metadata and preview the ten largest files. |
| `python -B tools/inventory.py incoming/PCSG00829 --write` | Save paths, sizes, SHA-256 fingerprints and preliminary asset types to `work/source/inventory.json`. Exclude package and filesystem support folders. |
| `./tools/play.ps1` | Check the project runtime, title directory and update overlay without launching. |
| `./tools/play.ps1 -Start` | Start the muted headless skill controller on a temporary copy. Use `quit` to close the session. |

## Binary checks

The metadata uses little-endian SFO entries and NUL-terminated UTF-8 title strings. `STITLE` starts at SFO offset 0x468 with 52 bytes reserved. `TITLE` starts at 0x49C with 128 bytes reserved. The English title uses 19 bytes including the terminator. The original and test fixtures round-trip through the same reader. No script encoding or dialogue limit is implied.

The inventory classifies by suffix and a few container signatures. Unknown files and every candidate require inspection. Tests used a temporary directory and compressed ZIP containing the actual public metadata and synthetic assets. The full game tree has yet to be inventoried.

## Runtime status

The [headless Vita3K fork](https://github.com/headless-emu/vita3k/blob/headless/docs/headless.md) and both Python clients are installed in `work/emulator/vita3k`. The executable reports `Vita3K v0.2.1 1-baf876a-headless-emu/headless`. The 2nd Rumble project supplied the local build from commit `baf876a3ce3996eafa95e539369928e3dc0ca731`. The executable SHA-256 is `afd552aec074b7f5b1a421d7d1b66b69b2a955dcfed104d03b9f14a92c5951e1`.

Version and help returned exit code 0. Help lists `--headless`, `--headless-gdb` and `--api-port`. The dedicated portable configuration sets audio volume to zero. Compared 69 os0, 178 sa0 and 1,473 vs0 files byte for byte. No other project's user partition, configuration or saves were copied.

The installed profile is in the sibling 2nd Rumble project at `work/emulator/vita3k-headless`. The launcher uses it by default when it contains PCSG00829. To select a different installed profile, use `-InstalledRoot` or `KBO_VITA3K`. The local app-only copy is for offline extraction. It cannot boot on its own. The controller clones the installed profile into a temporary session. Windows DirectInput is disabled just for the controller process to avoid the haptic initialization failure. Audio stays muted.

Run `./tools/play.ps1` for preflight and `./tools/play.ps1 -Start` to launch. The verified baseline is `work/ui/PCSG00829-20261229-135147-742`. The session log contains all inputs and frame numbers. On the system notice press Circle. Press START to skip the opening and START again at the title. Choose New Game with Circle. Use START, Left and Circle to accept the default name. The input box shows four slots. At the first full line press START for Auto. Up opens history, Cross closes it, and Triangle opens the menu. Save used an empty slot in the temporary copy. Frames 0040, 0044 and 0048 show the save, load and restored dialogue respectively. Exit code was 0. The log reported missing initial trophy/save files and an optional-looking overlay2 font request. These did not prevent the observed playthrough.

## English reader and manual

Python needs Pillow and NumPy. The renderer uses Node 22, Chrome, FFmpeg on PATH and three local npm dependencies. Run the following from the project root. Inspect the dry run before repeating a build with `--write`.

```powershell
npm.cmd install --prefix work/source/render --ignore-scripts --no-fund --no-audit playwright-core@1.55.0 pngjs@7.0.0 @napi-rs/canvas@0.1.80
$run = 'work/ui/PCSG00829-20261229-135147-742'
python -B tools/lookup.py --find apr04.039
python -B tools/lookup.py --image "$run/0048.png"
python -B tools/lookup.py --check
node tools/manual.cjs
node tools/manual.cjs --write
python -B tools/package_en.py
python -B tools/package_en.py --write
node tools/check_reader.cjs
```

Keep the reader in `work/output`. Arrow keys turn pages and Space toggles the original. The reader references the local captures. The manual pages are embedded. The ZIP was applied to a scratch copy of the original manual and compared byte for byte against all expected files. The signed trophy archive was only read. The browser check decodes each image and tests caption height and navigation. Add `--write` to the browser check to save sample renders under `work/source/0.1.4`.

For an active session, set `$run` to the new capture directory. Use `python -B tools/lookup.py --live $run` while paused to identify the current completed page. Exact matches require the original scale and text. Check repeated matches against context. The live test matched 089 after loading. A partial line and a menu correctly returned no match.

To record Auto without injecting input, preview `python -B tools/observe.py $run` and add `--seconds 76` while the controller runs `wait 3600`. Use `python -B tools/pages.py $run` and then add `--write` to index completed pages. The current first page is baseline-specific (0020.png). Set it to the correct starting capture before indexing another run. Review `node tools/proof.cjs $run` and then use `--write` for local contact sheets. Auto can miss very short pages. Check the history before assigning IDs. The guide uses a 960 × 544 frame, a dialogue mask at x188–874 and y436–538, and a white advance indicator at x884–912 and y495–517. All numbers are pixel coordinates, not inferred game memory addresses.

For the dedicated English build, see [in-game tests and table layout](in_game.md). The original screen matcher covers 89 pages. The emulator translation covers the 102-page prologue and 66 more pages. No savestates persist.
