# English dialogue • 0.1.6 archive

See [the full English draft](full_game.md) for 0.1.7. This page describes the previously tested prologue only. Its muted Vita3K SDL profile and saves are preserved in `work/emulator/english-test`. The previous launcher is archived as a reverse delta in `work/output`.

1. Press Enter to skip the video, then Enter on PUSH START. Use C (Circle) for the first menu item, New Game.
2. For the default name press Enter, then Left and C to confirm. The first dialogue after the date card is in English.
3. C finishes or advances a page. Up opens history and X returns. English continues after the movie through the three school encounters. The next untranslated scene is inside the gym. The player name, menu artwork, controls, dates and later scenes are still in Japanese.

## Update 0.1.6 • After the movie

The runtime now covers 168 story pages, 102 from the opening and 66 from the next five scenes. The English reader and manual remain separate 0.1.5 reference material. Start a new game or load a save before the scene you want. Select toggles skip, so turn it off before the movie to read the faculty conversation. A save made on a dialogue page might contain text from the previous build.

| April 4 scene suffix | Pages | Table slots | English slots including names |
| --- | ---: | ---: | ---: |
| 01 • Prologue | 102 | 314 | 152 |
| 02 • Faculty | 25 | 113 | 46 |
| 03 • School gate | 17 | 180 | 30 |
| 04 • School entrance | 8 | 120 | 16 |
| 05 • Corridor | 8 | 117 | 15 |
| 06 • Rooftop | 8 | 107 | 13 |

Each scene under 256 slots has a three-byte header before the two-byte offsets. The prologue uses a four-byte header. Each validated table gets a separate 64 KiB region within a 384 KiB allocation. Descriptors can occur in either the main scene heap or a smaller allocation during replay. Each redirect still requires the expected format, size, fingerprint, a valid offset for every string and successful readback. Map selection commands, asset names and voice identifiers are preserved. New English rows and label mappings are in [school.en.json](../work/translation/en/school.en.json). The gym event and later story are outside this build. The map, tutorial cards, player name and system menus are still Japanese.


## Original prologue format and boundaries

The [MDF format reference](https://github.com/UlyssesWu/FreeMote/wiki/PSB-Shells%2C-Types%2C-Platforms) describes an outer wrapper with the magic, little-endian expanded length and a compressed stream. Run `python -B tools/archive_layout.py <app>` to preview boundaries and add `--write` for `work/source/archive_layout.json`. The counts are candidate headers. No candidate in these four files passes the standard zlib header check at byte 8.

| App file | File bytes | Signatures | Sum of declared sizes |
| --- | ---: | ---: | ---: |
| scenario_info.psb.m | 12,236 | 1 | 17,163 |
| scenario_body.bin | 6,095,029 | 330 | 60,771,095 |
| font_info.psb.m | 425 | 1 | 620 |
| font_body.bin | 8,082,748 | 12 | 42,946,240 |

The two groups of six font entries have similar expanded sizes. Their individual roles and glyph metrics are unresolved. The original proportional English glyphs work in both dialogue and history. No font replacement or archive repack was needed for these pages.

The game identifies the first scene as `scenario/1_04_04_01.ks.scn`. Its live text table starts with `0E 3A 01 0E`, then 314 little-endian 16-bit offsets into zero-terminated UTF-8 strings. A line break is a literal backslash and n. Some entries have separate flat or reading variants. The indexed strings are sorted, so their order differs from playback. Pages 47 and 73 share a single response, as do 58 and 84. English uses “Yes...” and “Huh?” for those pairs. The school reading on page 31 becomes Shishiku in all three versions.

The local Vita3K build checks the title, descriptor layout, boundaries and fingerprint of all 14,960 bytes. The descriptor changes address between launches. The name's distance from it also changes. The original prologue code allocates a separate 64 KiB guest block for the translated offset table and text, verifies it, then redirects the two live lookup pointers. Unmatched tables are skipped. Untranslated strings, including game commands, retain their original content. The changed table contains 149 dialogue-related strings and 3 fixed labels. The player-defined name stays under game control.

This is an emulator-only test. Guest memory allocation, address ranges and the display-thread callback rely on this fork. A different build or memory layout may miss the scene. A save loaded mid-scene may restore Japanese text that was already displayed. Use New Game for testing. Real Vita support, other routes and persistence across saves have not been established. No files in the original installation have been changed.

## Build and reproduce

- Start with the local headless-emu Vita3K build at baf876a and a dedicated portable profile. Use the x64 VS 2022 developer shell. The build helper expects the existing Ninja build tree with compiled objects, libraries and compile_commands.json alongside its source tree.
- Run `python -B tools/scene.py` to preview the English page layout. Repeat with `--write` to regenerate `tools/scene.inc` from both English JSON files.
- Run `python -B tools/build_english.py "<emulator tree>"` to preview the inputs. Use `--build` for the local executable and DLL, adding `--language-only` on subsequent text revisions. Copy KboEnglish.exe and KboText.dll from `work/emulator/english-build` into the closed test profile only. The two development sources are compiled locally. No game assets are included in them.
- Preview `python -B tools/test_english.py --name newtest` then add `--run` for a muted session on port 18767. The route uses timed presses and may require adjustment if shader compilation delays the title screen. Inspect 2.png before continuing. Preview `python -B tools/check_scene.py newtest PID` using the printed PID and add `--run` to advance and record pages. Stop the same session with the headless client after testing.
- See opening, schoolboy, long line, last page. The actual screenshots are ignored by Git.

