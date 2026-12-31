# English localization status • 0.1.9

The Japanese PS Vita base game PCSG00829 is the only edition in scope. No update or DLC overlay was present. The local 0.1.9 launcher uses a separate muted Vita3K profile. See [setup and limitations](full_game.md). The prologue reader and manual ZIP remain companion files.

## Full English draft, untested

See the [per-script inventory](story.md) for the current writing pass. English drafts cover all 28,012 indexed pages across 277 scripts with dialogue, including one intentional blank. Another 48 scripts have no dialogue pages. There are 236 English selection labels. The [placement inventory](../work/translation/en/placement.en.json) has 329 table replacements and two display lookups. See [translation notes](translation.md) for terminology and review decisions. No new gameplay or tests were run for 0.1.7.

| Additional English drafts | Coverage |
| --- | --- |
| Choices | 5,016 occurrences with script and slot references in 186 files |
| Replay and saves | 210 replay labels, 191 save titles |
| Dialog boxes | 69 messages shared across 72 keys, plus 8 system labels |
| [Name entry](../work/translation/en/keyboard.en.json) | 68 Latin keys. Names of up to 12 characters |
| Battle | 153 taunts with 1,836 fragments in two tables, 397 responses, 28 opponent labels |
| [Illustrated instructions](../work/translation/en/instructions.en.json) | 13 tutorial pages and 4 monthly mission cards in the image archive |
| Menus and battle controls | 184 interface entries, 248 graphic state references and 37 background regions |
| [Battle cards](../work/ui/battle.json) | 153 localized designs mapped to individual frames in nine motion resources |
| [Opening](../work/translation/en/opening.en.json) and [credits](../work/translation/en/credits.en.json) | Seven cast banners, title, theme credits, 210 common rows, 101 additional rows and final card. Name readings provisional |
| [LiveArea](../work/translation/en/livearea.en.json) | Reference only. Site link caption and romanized title |
| Trophies and manual | 26 title and detail pairs, set description and 11 manual text pages |

The [line layout](../work/translation/en/layout.en.json) covers the 27,844 additional story pages from the gym onward. The [full-game preparation notes](full_game.md) describe the new code and its limits. These counts overlap where a screen has both a written draft and a resource record.

## Source verification

| Field | Observed value |
| --- | --- |
| Content ID | JP0365-PCSG00829_00-0000000000000000 |
| APP_VER / VERSION | 01.00 / 01.01 |
| PSP2_DISP_VER | 03.570 |
| Publication metadata | c_date=20160317, sdk_ver=03550000 |
| Original PKG | work/output/Kenka Bancho Otome (Japan).pkg |
| Size | 1,601,685,536 bytes |
| SHA-256 | `6dc26532058bd9e63e5b124641f5091e4f66bb43283d87f0595c1441a4086079` |
| Embedded SFO | offset 0xC10, length 0x530, 18 entries |
| Original SFO SHA-256 | `413c3d5763b300baafad5fabf9cdf3c588c260e52ffed26d3dcb23cea302390c` |
| Isolated English SFO SHA-256 | `acc57dd57003969d17e44852a7f7400c40c4cc00f172d7a4afba2b5cacce5006` |

The installed SFO matches the original package's embedded SFO. The user installed the game in the 2nd Rumble portable profile. The project holds a separate app copy and an inventory of 49 files in `work/source/inventory.json`. No files in the installed title were edited.

## Historical coverage in 0.1.6

| Surface | Extracted | English | Verified |
| --- | ---: | ---: | --- |
| System short title and full title | 2 | 2 | Standalone binary readback only |
| April 4 morning, up to the opening movie | 102 pages | 102 | Played and captured in Vita3K. History checked at both ends |
| April 4 morning after the film | 66 pages | 66 | Faculty 25, gate 17, three encounters of 8 each |
| Other scenes, choices, character routes and endings | Unknown | 0 | None |
| System notice, title, name entry, date, log, menus and save/load | 10 screens | 10 | Screen guide. Keyboard characters and portraits stay original |
| Manual | 12 PNGs | 11 | Original cover retained. English instructions with Japanese example screenshots |
| Trophy set NPWR10515_00 | 26 pairs | 26 | Reader only. Both text tables match. 20 hidden entries collapsed |
| Glare selection, timed taunts, combat HUD and results | Unknown | 0 | None |
| Graphics, movies, subtitles and credits | Unknown | 0 | None |
| Engine fonts | 12 MDF candidates | Unchanged | Proportional English in dialogue, history and three nameplates |

The eight archive pairs cover config, font, image, motion, scenario, script, sound and voice. The scenario body contains 330 MDF signatures, the script body 44 and the font body 12. Signatures do not count script records. The MDF indexes and scenario bodies are opaque to the current reader. Six live scene tables have English replacements. On-disk reinsertion remains unresolved. The executable, graphics archives, LiveArea labels and all later routes remain unreviewed. The three 960 × 544 movies (opening, ending and comped) each have video and audio, with no separate subtitle stream. Baked-in titles and credits are unverified. No overall percentage can be calculated.

### In-game review and playback

Reviewed apr04.001–080 and the following nine rows in order for accuracy, then voice, then proofreading. The 19-line gallery sample overlaps 036–054 and is superseded here. Kept the boy and passerby anonymous as labeled. Row 039 came from the log after an Auto capture gap. Rows 038, 041, 074–076 and 083 retain interruptions or sentence boundaries. Row 081 is a standalone reaction. Rechecked the repeated threat in 078–079, the deliberate echo in 050–051 and who asks whom to attend in 053. The passerby’s claims are dialogue. The screen reader uses the default name. Original variable codes and line boundaries inside the archives remain unknown.

Checked the 11 manual text pages and 26 trophy pairs against the installed sources. The school map uses “town” pending confirmation of the fictional city's reading. Contact details are transcribed from the original edition. The manual examples retain their original UI, and all explanatory text is English. The reader uses proportional browser fonts. This does not establish Vita renderer fit.

The original game booted on a fresh temporary Vita3K profile copy. Checked the system notice, title, name entry, opening, dialogue history, story menu, empty slot 01, save, load and restored line 089. No route branches, battles, ending, patched manual in the Vita viewer or real console were tested. The session exited normally and the temporary save was discarded.

## Review record

0.1.6 • 66/66 new pages reviewed for accuracy, voice and proofreading in scene order. Checked the two sets of student statistics and the punchline about the broken windows against the adjacent lines. The two silent responses on the roof share one string. Kept Hinako’s thoughts in parentheses. Used surnames on the fixed student nameplates and year plus letter for anonymous students. “Violet” and “Wisteria” translate the class flower names. Samejima and Hiyodori are provisional school readings. See the playtest report for the scope of replay verification.


Version 0.1.5 covers 80/80 opening pages and 22/22 remaining pages of this scene. Rechecked the first 89 against live string slots. Reviewed 090–102 against adjacent dialogue and chronological captures before editing for voice and proofreading. The repeated full name in 090 is deliberate. The label changes after Hinako reacts to the name. Used “Violet Class” provisionally for 菫組. Kept the echo in 094 and 096 and the unfinished thought across 101–102. The two shared replies, removal of the Japanese reading on 031 and in-game punctuation choices are documented in [the runtime notes](in_game.md). The reader retains the earlier contextual wording on 047.

The final muted run in `work/ui/PCSG00829-EN-final` reached all 102 pages. The number of visible text lines matched the expected one to three on every page. The widest measured page was 090. Checked representative glyphs, the player name, all three translated labels and the final history. Earlier testing continued into the opening movie. No complete OCR comparison or translated save/load check was performed.


- Accuracy reviewed both metadata rows, `PCSG00829.sfo.STITLE` and `PCSG00829.sfo.TITLE`. Both contain the same base title. Both use the project spelling “Kenka Bancho Otome” without an adaptation subtitle.
- Editorial review kept the same wording in both fields. The full name fits both byte capacities. No abbreviation or additional edits were necessary.
- Proofreading checked both rows for spelling, capitalization and spacing against the glossary. Neither field contains control tokens. Display fit is unmeasured.
- The [working glossary](../work/glossary/kenka.json) and reference drafts below are excluded from game coverage.

## Reference drafts • 0.1.3

The [first meeting](../work/translation/en/preview_first_meeting.en.json) follows the first illustrated excerpt in the [publisher's gallery](https://www.kenkabancho-otome.com/gallery/). The [screen drafts](../work/translation/en/preview_ui.en.json) follow seven images on the [gameplay page](https://www.kenkabancho-otome.com/system/). Each screen identifies the image and the position of each entry. Both files have provisional IDs and are excluded from insertion.

- Accuracy review covered 19 of 19 excerpt rows and 28 of 28 selected screen entries. The schoolboy asks the protagonist to go in his place. Keep his identity hidden in the speaker field. The two recognition beats in fm08 and fm09 belong to different speakers. The clothing, names and disguises in the town encounter require an in-game comparison.
- Editorial review changed fm02 to an observation and removed the extra reference to her face. The schoolboy's plan in fm15 and the protagonist's echo in fm16 both use the verb “use” to keep the exchange connected. The interrupted sentences in fm03 and fm06 and the short reactions are deliberate. The three taunt fragments are one spoken sentence. Verify their timing, reference to life and the alternate answers before use.
- The original proofreading covered the 19 excerpt rows and 26 populated screen drafts. The bottom encounter action matches Skip the Fight in the game. The promotional classroom example does not match a complete retail choice group. Leave the top promotional item unresolved. The game uses the separate master label table.

Character context follows [Spike Chunsoft’s profiles](https://www.spike-chunsoft.co.jp/news/43766/) and the [original protagonist profile](https://www.kenkabancho-otome.com/character/hinako/). English reference spellings come from [VIZ](https://www.viz.com/kenka-bancho-otome-love-s-battle-royale) and the [adaptation cast list](https://en.wikipedia.org/wiki/Kenka_Bancho_Otome:_Girl_Beats_Boys#Cast). Verify forms of address, nicknames, identities and register against adjacent lines before translating each 80-row slice.

## Manual and metadata hardware boundary

The SFO in `work/source/metadata` is an isolated test fixture. The manual ZIP contains only `sce_sys/manual/002.png` through `012.png`, with the same dimensions and indexed format. Each replacement is smaller than its original. Signed content checks or a different viewer may prevent display on a console. Do not overwrite an original installation. No SFO, executable, license, game script or trophy file is included. Nothing was published.
