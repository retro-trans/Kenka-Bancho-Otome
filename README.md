# Kenka Bancho Otome — translation project

An English translation of **Kenka Bancho Otome** (喧嘩番長 乙女, PlayStation Vita, Spike Chunsoft, 2016), and the tools it is built with.
It supports the Japanese release, **PCSG00829**, version 01.00, played in the Vita3K emulator.

![Name entry, dialogue, a staredown and the dialogue history in English](docs/screenshots/overview.png)

## Contribute

The whole script has an English draft, but no human has proofread it yet, and only the first part of the story has been played in English.
To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

The parts that most need a reader or a player are listed under [Status](#status).

## Play it

The current version is on the [releases page](https://github.com/retro-trans/Kenka-Bancho-Otome/releases). It covers:

- All 28,012 pages of dialogue and narration, and the choices.
- Menus, settings, save screens, battle text, tutorials and trophies.
- Text in pictures, and English captions for the credits in the opening and both ending movies.
- A Latin keyboard on the name screen, with names of up to 12 characters.

Voices and the manual stay in Japanese.

The translation runs inside a modified copy of the Vita3K emulator for Windows. **It does not work on a real Vita**, and it does not change the
game's own files.

### Apply

| Platform | Edition | You need | Download |
| --- | --- | --- | --- |
| Vita3K on Windows (64-bit) | PCSG00829, version 01.00 | the original Japanese PKG (1,601,685,536 bytes), its licence (`work.bin` or `.rif`), and the PS Vita firmware and font package | `Kenka-Bancho-Otome-English-v0.8.0-Vita3K-Windows.zip` |

1. Unzip the download into a new folder.
2. Double-click `Setup.cmd`. Install the firmware and the font package with **File > Install Firmware (.PUP)**
   ([where to get them](https://vita3k.org/quickstart)), then the game with **File > Install Package (.pkg)**.
3. Close the emulator, and always start the game with `Play-English.cmd`.

[Getting work.bin](https://github.com/retro-trans/retro-trans-tools/blob/main/docs/VITA_WORK_BIN.md) explains how to export the licence from your
own copy; use the folder `PCSG00829` where that page says `PCSG00264`. Retro Trans Automatic does not support this package yet.

The SHA-256 of the PKG is `6dc26532058bd9e63e5b124641f5091e4f66bb43283d87f0595c1441a4086079`. Saves from the Japanese version have not been tested.
Do not update the emulator, because an update removes the English.

## Translate it

The English is in [work/translation/en/](work/translation/en). Each story file in `story/` lists its lines in order, and
[docs/story.md](docs/story.md) shows which file belongs to which part of the game. To suggest a fix, change the `en` text and leave the other
fields alone: they tell the build where the line goes. [docs/translation.md](docs/translation.md) records the names, voices and wording
already decided, and the [glossary](work/glossary/kenka.json) lists the terms.

The Japanese script is not in this repository. Building the module also needs reference data collected from your own copy of the game, so a
fresh clone cannot build it yet. [docs/full_game.md](docs/full_game.md) describes how the build works and what it needs.

## What is here

| Path | Contents |
| --- | --- |
| [docs/coverage.md](docs/coverage.md) | what is translated and what has been checked |
| [docs/story.md](docs/story.md) | every script file, with its page count |
| [docs/translation.md](docs/translation.md) | translation notes and review decisions |
| [docs/full_game.md](docs/full_game.md) | how the full-game module works, how it is built, and its limits |
| [docs/in_game.md](docs/in_game.md) | how the first in-game version was made |
| [docs/debug_tools.md](docs/debug_tools.md) | the early inspection, manual and test tools |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | every version and what changed |
| [docs/release/](docs/release) | the texts and scripts that ship in the download |
| [tools/](tools) | extraction, layout, build and playtest tools |
| [work/translation/en/](work/translation/en) | the English translation |
| [work/glossary/](work/glossary) | names and terms |
| [work/ui/](work/ui) | coordinates and labels of the interface |
| [BASE_RULES.md](BASE_RULES.md) | general rules for a project like this |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

The Python tools need Python 3.11 or newer, with Pillow and NumPy for the ones that handle images. The tools that prepare text or lettering
preview their work and only save it with `--write`.

Building the module needs Windows, Visual Studio 2022 and the source tree of the
[headless Vita3K fork](https://github.com/headless-emu/vita3k/tree/headless). From an x64 developer shell:

```sh
python -B tools/build_english.py "<emulator tree>" --full --build
```

This also needs the local reference data described above. `tools/package_release.py` then packs a tested build for release.

## Do not sell this

This translation is free. Do not sell it, and do not sell anything made with it: no pre-patched games, no loaded memory cards or consoles, no
paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The English text and docs
are under [CC BY-NC 4.0](LICENSE-TEXT.txt), and most tools are under [PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The code that is built
into Vita3K follows the emulator's own license, [GPL 2.0 or later](LICENSE-GPL-2.0.txt). [LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation of a game owned by Spike Chunsoft. This repository has no game files and no Japanese script. You need your
own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced and then
edited by machine passes.

The module is built on [Vita3K](https://github.com/Vita3K/Vita3K) and the
[headless Vita3K fork](https://github.com/headless-emu/vita3k/tree/headless). Thank you to their contributors.

## Status

| | |
| --- | --- |
| Translation | English draft for 28,012 of 28,012 pages, in 277 scripts |
| Human proofreading | not started |
| Playtesting | partial, in Vita3K only |

**Played in English:** the prologue, the opening movie, April 4 and the start of April 5, with saving, loading, settings, history and the extras
menu. Fights were cleared with the game's own "Count it as a win" option.

**Not played yet:** winning a fight normally, the rest of April onward, every character route, the endings and their credits, and scene replay
with a long custom name.

**Known problem:** six very wide letters in a name (WWWWWW) may wrap on the speaker's name plate.

[docs/CHANGELOG.md](docs/CHANGELOG.md) lists every version.
