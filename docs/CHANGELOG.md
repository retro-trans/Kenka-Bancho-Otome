# Changelog

## 0.8.0 - 2026-12-31 • first public release

- Packaged the 0.1.9 build for players as a Windows folder with the modified Vita3K, a setup script and a launcher. The translation and program files are identical to 0.1.9.
- The package holds no game files, firmware, licences or saves. Settings use normal volume, and emulator updates are off because an update would remove the English.
- Setup.cmd and the launcher turn DirectInput off. Without this the emulator window failed to open on the test PC.
- Added `tools/package_release.py` and the texts in `docs/release`. The GPL source of the modified emulator ships beside the package.
- Tested from a clean folder: firmware and font install, New Game, saving, restart and loading. The game itself was copied from an existing installation, so installing the PKG with this package is untested.

## 0.1.9 - 2026-12-31 • local name entry update

- Replaced the Japanese name keyboard and its popup with a single Latin keyboard: capitals, lowercase, digits, period, exclamation mark, question mark, hyphen, apostrophe and space.
- Raised the given name limit from 4 to 12 characters. The name prints in one piece with the font's proportional widths on the form, prompt, speaker plate, history, save list and in dialogue.
- Names of up to 6 letters show with the family name on the speaker plate and save list. Longer ones show the given name alone. History and the save list use smaller text for long names, which also fixes the default name wrapping there.
- Translated the remaining Japanese on the form: the default name, school seal and confirmation prompt. Removed the old keyboard divider and the redundant default name note.
- Long names continue in two unused text fields of the save format, so the save layout is unchanged. Older saves with the default name show Hinako. Loading a long-name save in 0.1.8 or earlier should show only its first 4 characters (not tested).
- Added `KboNames.dat`, a required fifth data file. See the playtest report for checks and limits. No release.
- Prepared the GitHub repository with a README and licenses. Notes on local game files stay out of it.

## 0.1.8 - 2026-12-31 • local playtest update

- Fixed the hallway return to title by keeping each translated offset relative to the original string base. Validated 116,621 string boundaries across 329 tables, including ten expanded index arrays.
- Fixed system data substitution, keyboard captions, name confirmation, cached player labels, opening credits, tutorial and menu artwork, expression choices and Minowa's combat calls. Inactive gallery and replay tabs now show color alone.
- Replayed through April 5 Noon with the built-in win option. Tested a loss, retry, giving up, saves, settings and Extras. See the playtest report for 439 captures, limitations and build fingerprints.
- Updated the local muted English launcher and verified five 0.1.7 reverse deltas. Left personal saves and source files intact. No release.

## 0.1.7 - 2026-12-31 • local full-game draft

- Prepared English for all 28,012 story pages and 5,016 selection entries. Revisited 12 choices against the optional conversations with Totomaru, Kira, Mirako and Houoh. Corrected who and what Hinako is responding to.
- Included 319 story resources and 12 supporting tables. The module applies 329 of them as table replacements and uses two as display lookups. The player name and internal opponent keys retain their original values.
- Added three keyboard category captions, both meter symbols, the default name note and a gloss for the school seal. The renderer has 542 placements on 228 source textures and 34 additional words for dynamic text. Added English banners and credits for all three films. Corrected the source frame ranges for the two staff columns.
- Added trophy names and descriptions to the emulator's local text lookup and installed 11 English manual pages in a separate profile. Kept the 0.1.6 profile and saves intact. Stored reverse deltas for the previous launcher, executable and DLL.
- This build is untested. No new emulator playthrough, output checks or delta restoration tests. The local linker reported its existing LNK4098 warnings. See [full-game preparation and remaining risks](full_game.md). Nothing was released.

### Translation milestones since 0.1.6

- Recovered a story index of 325 script files, 28,012 pages and 5,016 selection entries. Added a reader for loaded Japanese scenario objects in story order.
- Finished the first 3,119 English pages across April and May, including the respective failure endings. May has 940 main pages and 523 optional conversation, event and challenge pages. See [counts and scene links](story.md).
- Added June's 941 numbered pages and 761 optional pages in 54 scripts. Kept alternate name paths and separate resource slots for nine paired conversations.
- Drafted July's 1,688 pages and August's 696 pages, bringing common story coverage to 7,205 pages. Preserved the single blank page as an intentional pause and kept all four beach errands separate.
- Added 999 pages for Totomaru's school trip and festival chapters. Revised three choice labels against the dialogue.
- Drafted all 745 November and 1,159 December pages in Totomaru's route, including the separate romance and friendship outcomes. Matched recurring dialogue to the gym, pin hunt and school trip.
- Finished Totomaru's January through March drafts (1,819 pages), including both endings. All 4,722 pages of this route now have English drafts. Overall coverage is 11,927 of 28,012 pages.
- Drafted Konparu's September through November chapters (1,661 pages), through the new hires at LoveBuds. Corrected the focus of four choices and added cafe terms to the glossary.
- Added 677 December, 379 January and 236 February pages on Konparu's route. Updated choices 953 and 792. The two paths diverge at the Christmas sleepover.
- Completed the two Konparu endings, 708 friendship and 744 romance pages. All 4,405 pages of this route have English drafts, bringing the total to 16,332.
- Added Kira's 607 September pages, updated choices 793 and 832 and added local checkpoints for partial scenes in `tools/story_draft.py`.
- Drafted all 454 October and 258 November pages on Kira's route, including three birthday party responses. Revised choice 786 and recorded the provisional reading of his stepbrother's name.
- Added 857 pages for all three December scripts on Kira's route and revised choices 772 and 768. English drafts now cover 18,508 story pages.
- Added 525 January and 652 February pages for Kira, reaching 19,685 English story pages. Matched the two versions of the confrontation with the Uramijima Family and clarified the January rooftop scene using February's account.
- Drafted both March endings for Kira (290 friendship and 482 romance pages). All 4,125 pages of his route have English drafts. The overall story count is 20,457 of 28,012.
- Added Mirako's 437 September pages. Preserved all eight choice responses, the references to the summer trip and the callback to the pool scene.
- Added Mirako's 483 October and 640 November pages, including the split after the rehearsal fight. Revised choice 852. English drafts now cover 22,017 story pages.
- Drafted all 921 December and 215 January pages for Mirako. Kept the twins' different roles in each photo shoot, both New Year's Eve conversations and the separate outcomes of the meeting with FroBlue. Overall story count is 23,153.
- Added Mirako's 570 February pages and 617 March pages. Both endings are drafted, bringing Mirako to 3,883 pages and story coverage to 24,340 of 28,012.
- Drafted 457 September and 623 October pages for Houoh, including the festival tournament and both sides of the school switch. Revised choice 841 and added names to the glossary. Story coverage is 25,420 pages.
- Added 328 November and 917 December pages for Houoh. Revised choices 802 and 984 and carried over the name variants and changes of address. English story drafts cover 26,665 of 28,012 pages.
- Completed the story draft with 225 January pages, a separate 12-page ending, 449 February pages and 661 March pages for Houoh. All 28,012 indexed pages in 277 dialogue scripts are accounted for, including the intentional blank pause. This is a writing milestone. Menu and combat coverage is tracked separately.
- Added 236 distinct label drafts across the selection tables. Preserved player name references, source slots, labels and script IDs. Expanded the glossary.
- Collected the remaining 41 map selector tables in the private Japanese source profile. Bound all 5,016 selection uses in 186 scripts to their English master labels. Added 60 shared-slot readings, preserving the alternate wording in the story drafts.
- Added 110 screenshot-based interface entries for the admission form, menus, options, confirmations, map tutorial and Extras. Linked each entry to its position on the original screen. Started collecting the battle text tables.
- Added 397 distinct battle replies for 21 opponents, covering 399 numbered reactions and a separate Minowa variant. Retained voice references and the original response order.
- Translated the titles for all 210 Scene Replay entries, 69 distinct system prompts shared across 72 keys, 28 opponent and class names covering 77 battles, and the two parts of the default player name. Kept the original menu and fight logic separate from display text.
- Added 191 save-slot titles and eight system labels. Identified the original configuration, motion, image and script catalogs in the local Japanese data.
- Drafted the player side of all 153 taunts, including 27 hidden answers and the decoys. Mapped all 1,836 fragments to the centered and plain tables. Collected all twelve font metric tables and shortened four long Mirako lines using the 24-pixel spacing data.
- Prepared word breaks for 27,844 pages from the gym onward, reserving space for custom names and keeping the history text separate.
- Mapped 140 menu and map graphic states to localized text and texture rectangles. Added the remaining town and school map labels, short button captions and a source reader for the original Vita UI sheets.
- Assigned the 1,836 taunt fragments to 1,668 English strings, retaining both original table sizes and every score. Shortened the route names used by the replay and save menus. Drafted 174 display aliases for the character table, keeping speaker and voice identifiers separate.
- Added 17 texture references for the story menu, history and dates. Mapped dates to numeric month/day format and added compact map labels. Located 17 original illustrated tutorial and mission cards across seven scripts.
- Drafted all 17 Japanese tutorial and mission cards, including the event chart, conditional options, Fever Time and the four mission objectives. Recorded the original screens locally, with coordinates for each layout. Mapped 40 caption references across nine scripts to separate the English display text from actor IDs.
- Added the nine glare styles, the five animated letters of Punch and the timer. The interface now includes 207 graphic references. Added opening and end credit drafts with visual reference frames, including the extra class roster, and English text for LiveArea. Name readings in the credits remain provisional.
- Combined 319 script sources and 11 supporting tables in a single translation index. Added the corridor caption override, six gallery name labels, page background coordinates and line layouts for all 153 taunt cards and 397 replies. Revised four long button phrases and two responses.
- Added Basic Controls, the admission form surname and school seal reading, the two parts of the name prompt, gauge marks, battle results and alternate dates. Mapped all 153 taunt graphics to individual motion frames and corrected the Guts and Cool icon sizes.
- Separated the Shishiku map pin from the academy heading and mapped three Auto and Skip states and the school name on the Extras cover. Prepared a 330-resource placement inventory and a separate full-game loader source. No English build or deployment yet.
- Lettered all 17 instruction pages with English examples, prepared a host texture callback and added four battle shouts in both ink colors. Drafted timed credit captions for all three movie files. See [full-game preparation](full_game.md).
- The last version with recorded gameplay is 0.1.6.

## 0.1.6 - 2026-12-29
- Translated 66 pages after the movie. The English runtime now covers 168 pages across six scenes, up to the gym entrance.
- Added shorter table headers, separate buffers for concurrently loaded scenes and a second lookup location for replay. Rechecked both April 4 replays and all three map events.
- Verified the 0.1.5 save and the new pre-gym save on a muted QA copy. Archived 149 playtest screens.
- Updated the local launcher and DLL. Verified reverse deltas for both previous files. The 0.1.5 reader and manual are unchanged companion files.


## 0.1.5 - 2026-12-29
- Added a local Vita3K launcher for PCSG00829 and redirected the opening scene to a separate English text table at runtime. The original game, font files and user profile are unchanged.
- Translated 13 more pages through the opening movie. Mapped 102 pages to 149 dialogue entries plus three fixed nameplates. Balanced line breaks and verified dialogue history in the game.
- Added a read-only MDF layout report, reproducible local build helpers, playback checks and [format notes](in_game.md). The emulator-only build does not support a physical Vita.
- Extended the companion reader to 102 pages and verified all reader screens. Retained the same manual. Stored previous reader and manual builds as reverse xdelta files after round-trip checks.


## 0.1.4 - 2026-12-29
- Verified the user-installed PCSG00829 app, inventoried 49 files and booted a muted temporary profile. Reached April 4 and tested the history, save and load screens.
- Added an offline English reader with 89 prologue pages, 10 UI screens, all 26 trophy entries and the manual. The screen lookup matched the live dialogue after reloading slot 01.
- Rebuilt the 11 instruction pages as 960 × 544 indexed PNG files. Verified the manual ZIP against a clean copy and kept the cover unchanged. The playable script and fonts remain Japanese.

## 0.1.3 - 2026-12-29
- Rechecked the PCSG00829 package checksum and Vita3K AI runtime. The game remains uninstalled.
- Drafted 19 lines from the publisher's gallery and 26 entries from seven promotional screenshots. Left two choices unresolved. Kept all reference drafts out of insertion and coverage totals.

## 0.1.2 - 2026-12-29
- Installed a project-local copy of Vita3K AI v0.2.1 (baf876a), with both Python clients, muted portable settings and 1,720 verified firmware and font files.
- Separated emulator and title checks in `tools/play.ps1`. Runtime preflight passed. PCSG00829 remains uninstalled and untested.

## 0.1.1 - 2026-12-29
- Verified the PCSG00829 package SHA-256 and embedded metadata. Recorded APP_VER 01.00 and VERSION 01.01.
- Added an isolated English title test for both SFO fields, source fingerprints, a title-only English exporter and six automated tests.
- Added a read-only directory and ZIP inventory, a headless Vita3K preflight, local file exclusions and a working glossary with eight characters and 20 terms.
- Documented coverage and reproduction in `docs/coverage.md` and `docs/debug_tools.md`. The protected payload still needs a readable game tree. No playable build or release.

## 0.1.0 - 2026-12-29
- Project initialized from retro-trans/Elminage-II guides: BASE_RULES.md, AGENTS.md, debug_tools_guide.md.

