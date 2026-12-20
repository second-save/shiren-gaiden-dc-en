# Shiren the Wanderer Gaiden: Swordswoman Asuka Arrives! — English translation (Dreamcast)

A fan translation of *Fushigi no Dungeon: Fuurai no Shiren Gaiden: Onna Kenshi Asuka Kenzan!* (Chunsoft / Sega, 2002),
the Mystery Dungeon spin-off starring Asuka and Koppa. **Version 0.9.1 (beta)**: everything is translated, but only the
opening hours' worth of scenes have been checked on screen (see Known issues).

![Asuka Kenzan in English](docs/media/asuka-en.gif)

| | | |
|---|---|---|
| ![](docs/media/01_title.png) | ![](docs/media/02_prologue.png) | ![](docs/media/03_school.png) |
| ![](docs/media/04_village.png) | ![](docs/media/05_menu.png) | ![](docs/media/06_name.png) |

## Translation status

| Part | Status |
|---|---|
| Story and NPC dialogue, both regions (7,360 strings with the rows below) | English |
| Item, monster, trap and skill names and descriptions, dungeon messages, menus, shops, diary and memory-card screens | English |
| Names of unidentified items (herbs, scrolls, staves, pots, bracelets) | English |
| Title logo, copyright screens, prologue cards, 123 map-name cards, name-entry labels, floor counter, staff cards | English (redrawn) |
| Opening movie narration, ending movie subtitles and staff roll | English, drawn into the frames |
| Name entry | Letters, digits and symbols replace the kana pages |
| Kanji seal icons, the logo inside the opening movie (subtitled), the "Kanji" tab of name entry | Japanese |
| Dream Passport web browser on the disc | Not translated; it loses its two largest fonts |

No honorifics. Monster and item names follow the official English names of the Shiren the Wanderer series where the
same thing exists there (Mamel, Gitan, Onigiri, Monster House); the rest are ours. See `glossary.md`.

The translation was written from the Japanese text. No text, graphics or code from any other fan translation is used.

## Applying the patch
You need your own copy of the game as a GDI (TOSEC/Redump *Fushigi no Dungeon - Fuurai no Shiren Gaiden - Onna Kenshi
Asuka Kenzan! (Japan)*). Two of its tracks are patched:

| track | Japanese SHA-1 | patched SHA-1 |
|---|---|---|
| track3.bin (or track03.bin) | `fe34137023454371285f9669d7cdcc664c543c71` | `9f8f5ac1dd33ffcd7896150c25ab94a393fa2d43` |
| track5.bin (or track05.bin) | `0ca4d7c3cacdac692b3e8235484e885d28bd03f9` | `4106598e426d284b6b11956265ca4a1d0805eb34` |

Download the zip from the Releases page and apply both patches with [xdelta3](https://github.com/jmacd/xdelta) or
[Delta Patcher](https://github.com/marco-calautti/DeltaPatcher):

```
xdelta3 -d -s track3.bin track3.xdelta track3.en.bin
xdelta3 -d -s track5.bin track5.xdelta track5.en.bin
```

Replace the two tracks with the new files under their old names and keep the `.gdi` and the other tracks.
Start a new game. Tested in Flycast.

## Known issues
- **Beta.** Checked on screen: boot, title, name entry, settings, the prologue, the opening scenes in Izayoi
  Village, talking to villagers and the in-game menu and status windows. Dungeons, item and monster text, shops,
  map-name cards and the whole second region were translated and built but not seen in play. If a line overflows, reads wrong or a scene misbehaves, please open
  an issue with a screenshot.
- The default name is followed by a space in dialogue ("Asuka : ..."); any odd-length name does this.
- Some window titles and stat labels are abbreviated to fit fixed-width boxes ("Atk", "Rescue Rd.").
- Staff-roll name readings are best guesses from the kanji.

## Building from source
Python 3 with `pillow numpy capstone`, ffmpeg and xdelta3; your own disc as `rom/jp/disc.gdi` + tracks.

```
python3 -m venv work/venv && work/venv/bin/pip install pillow numpy capstone
work/venv/bin/python tools/build.py        # rom/jp -> build/disc.gdi
tools/boot.sh shot1                        # cold boot in an isolated, muted Flycast, screenshot in work/fc/shots
```

- `text/jp`: the extracted Japanese; `text/batch` + `text/en`: the translation; `text/names.md`, `glossary.md`: names.
- `tools/scr.py`: script format and string relocation; `tools/bgz.py`: the DATABG compression; `tools/sfd.py`: movie
  frame replacement; `gfx/`: redrawn textures and the half-width font.
- `tools/check.py`: follows every relocated 16-bit table pointer of the rebuilt script (run it after a build).
- `docs/status.md`: what is done, what was checked, and the rebuild commands.

Unofficial fan work, not affiliated with Spike Chunsoft or Sega. No game data is distributed: do not ask for discs or
pre-patched images. Translated with AI assistance (Claude) and checked in the emulator.

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)
