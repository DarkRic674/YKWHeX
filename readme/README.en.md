<p align="center"><img src="../theme/icon.png" width="120" alt="YKWHex"></p>

# YKWHex - Yo-kai Watch 1, 2 and 3 save editor (3DS)

[Other languages](../README.md)

A save editor for the Nintendo 3DS Yo-kai Watch games. It edits `game1.yw`: money, inventory, Yo-kai, Medallium and more.

> **Always work on a copy of your save.** The editor also makes a backup (`.bak_…`) every time you save.

![Preview](apercu.png)

## Supported games
- **Yo-kai Watch**
- **Yo-kai Watch 2**: Bony Spirits, Fleshy Souls and Psychic Specters
- **Yo-kai Watch 3**: Tempura, Sushi, Sukiyaki and the USA / Europe version

Checked in game on the European versions (and the French version of game 3). On the Japanese version of game 2, only money and items were checked. The USA versions and the Japanese versions of games 1 and 3 have not been tried in game.

## Installation
1. Install [Python](https://www.python.org/downloads/) 3.9 or newer.
2. Open a terminal and run: `python -m pip install cryptography`
3. Keep all the files of the package in the same folder.
4. Run: `python ykwhex.py`

## Building the `.exe`
On Windows, double-click `build_exe.bat`. The program is then in `dist\YKWHex.exe` and runs without installing Python.

## How to use
1. Choose your `game1.yw` file with **Browse…**.
2. Click **Open**. The editor detects the game by itself; games 1 and 3 open in their own window.
3. Make your changes in the tabs.
4. Click **Save**, then put the file back in the game's save folder.

The application is available in 8 languages: pick yours in **Application language**. **Name language** separately changes the language of item and Yo-kai names.

## Features
| Feature | Game 1 | Game 2 | Game 3 |
|---|:---:|:---:|:---:|
| Money, items, equipment | ✅ | ✅ | ✅ |
| Yo-kai: add, delete, level, stats, attacks | ✅ | ✅ | ✅ |
| Personality | ✅ | ✅ | ✅ |
| Medallium | ✅ | ✅ | ✅ |
| Key items | ✅ | ✅ | ✅ |
| Swords and shields (Blasters mode) | – | – | ✅ |
| Team shown on the save selection screen (`head.yw`) | – | ✅ | – |

## Good to know
- **Choosing the game:** for games 2 and 3, the **Game** list limits what you can add to the content of your version. In the files of game 3, Tempura and Sushi have the same content, Sukiyaki has more, and the USA / Europe version contains everything.
- **Game 3:** `game1.yw` and `head.yw` belong together. Keep them in the same folder and always copy both.
- **Key items:** many are tied to the story. Deleting one can block a quest.
- **Swords and shields:** they are saved correctly, but how they appear in Blasters mode has not been checked yet.
- The add lists only contain Yo-kai you can really obtain, without bosses.

Detailed technical notes (in French): [LISEZ-MOI.md](../LISEZ-MOI.md)

## Legal
Unofficial fan project, not affiliated with LEVEL-5 or Nintendo. No game or ROM is provided.
