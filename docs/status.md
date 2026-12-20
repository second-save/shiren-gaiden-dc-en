# Status

Base: the original Japanese GDI (rom/jp). Nothing from SharkSnack's demo ships: text, fonts, graphics and the
executable all start from the Japanese disc. The demo was compared with the Japanese disc to learn which files
and which spot of the executable (the text-spacing call) a translation has to touch; what is written there is ours.

## Done
- Script: 7,360 unique strings in SSCR.BIN + DATASCR.BIN, all translated from Japanese (text/batch b00-b33,
  text/en, hand overrides in text/fixes.json built by tools/harmonize.py from its EXTRA list and text/short.json).
  Item, monster, trap and skill names are fixed in text/names.md; places and people in glossary.md.
- How grown strings are placed (tools/scr.py rebuild):
  - message/format/menu/assignment strings in code jump to an island at the end of their unit and back
    (`12 rel16`, hopping through dead string space when the unit is longer than a jump reaches). Every string instruction except
    dialogue (opcode 10) is followed by an argument count and 2-byte operands: they move with it (trailer()).
    v0.9 left them behind for opcode 11 (battle, item, trap, shop messages): 638 broken lines, reset in combat.
  - strings reached through an export table (u32) or a self-relative u16 table are repointed; item/monster
    records are rebuilt whole. The u16 offsets are SIGNED: a target more than 0x7fff past its slot shows as
    garbage in game (the 55830f5 build had 591 of those, mostly item names). So table strings and records only
    go where every slot reaches: the tail if near enough, else holes left by export strings that moved out, by
    records evacuated to the tail, by code strings sent through a jump, and by four plain number tables
    (build.py BLOBS) moved to the tail. 
    `1a 88 01 6f <s16> 00 00` holds a slot that may point backwards (OPERAND). Monsters, NPCs and skills have exact
    layouts (MONSTERS/NPCS/SKILLS); only a monster's level records move. Run tools/check.py after every change to
    scr.py: it follows every slot, walks those tables and runs every translated instruction through its jumps.
- Disc layout: SSCR.BIN and DATASCR.BIN are written over DPFONT/S26RM04P.DAT and S24RM04P.DAT (Dream Passport
  browser fonts); both directory entries are pointed at S20RM04P.DAT.
- Text engine: the game draws ASCII natively from the half-width font textures fontank000/001 (DATAAPP), one
  16-texel cell per character. gfx/font.py draws our own font into them. The two calls that set glyph spacing
  (`mov #1,r5` at 0x42de6 = cutscene box and 0x43fbc = field dialogue, of 1NOSDC.BIN) get left 0 / right -2
  instead of 1 / 1 (tools/patch_exe.py, env GAP), which gives 38 columns in the dialogue box. That is the only
  code change. Menu and status windows keep their own 14 px pitch at a smaller glyph size, so the font's ink is
  12 texels wide (gfx/font.py INK); at 16 the menu letters overlapped.
- 1NOSDC.BIN data: names of unidentified items (text/exe.json; block 0x109678 repacked, 233 pointers moved),
  button names, default name, memory-card file descriptions, name-entry pages.
- Graphics from the Japanese textures: prologue cards OPfont_01/03/07/10/12/15 (each English line sits on the row
  of the Japanese line it replaces, lettering mapped to the card's own palette indices), in-engine staff cards
  EDkg_font_01-17, floor counter letter and spirit emblem (system, ForceTitle), name-entry labels
  (n_fonticon00/01), by gfx/redraw.py, gfx/font.py and gfx/bg.py.
- Movies: OP.SFD (narration, title subtitle, copyright line) and END.SFD (subtitles, staff roll, The End, copyright).
  tools/sfd.py re-encodes only the GOPs that change, each to the byte size it replaces, so the Sofdec mux is untouched.
  They keep the original's B pictures (v0.9 had none, which probably is why the opening was reported slow; on the Mac
  both play at normal speed).
- DATABG.BIN (compressed, codec in tools/bgz.py, format in its docstring): in-engine title logo and copyright line,
  boot copyright screen, trial-version end screens demo01/demo03, and all 123 map-name cards (mapname00-17,
  MN00-MN9E), drawn by gfx/bg.py. Each entry is repacked into its own sector-aligned slot and its size in the
  executable's index is updated; the build fails if one does not fit.
- Name entry: the hiragana page is now letters, the katakana page digits and symbols, the third page unchanged.

## Not done
- Title logo in the opening movie is kept, with an English subtitle under it.
- DATABG textures still Japanese: `package`, `demo00`, `demo02` (box art and trial-version screens with the
  Japanese logo painted in). The "Kanji" tab of name entry still opens the kana-to-kanji converter.
- DATASZU `system` texture: the kanji seal icons are left as they are.
- Player name: an odd-length name (the default "Asuka") is followed by a space wherever the name macro is
  printed ("Asuka : ..."). Name entry works in 2-byte cells; the padding code was not found.
- NPC records of SSCR03 (id, pointer to model name, name, model "N29") cannot move: a moved record's character is
  not spawned and the scene resets. They are patched in place and 78 names that are longer than the Japanese are
  cut (they look like editor labels: dialogue carries its own speaker names).
- Fixed-width windows: text/short.json holds 77 strings shortened to the Japanese width ("Atk", "Rescue Rd.").
- 10 sites `座{0101}` are reported untranslated (not text).
- Debug/cut text left alone: SSCR00, SSCR73, raw strings in SSCR02/04/06/86 (SSCR82 is the place-name table of the status panel: translated).
- DPETC (Dream Passport browser, dead online service); its two largest fonts are overwritten by the script.
- MID.SFD has no text.
- No reviewer pass or playthrough of the translation.

## Checked (Flycast, build of 2026-12-20)
- Cold boot, opening movie, English title, name entry, settings menu and its header windows.
- New game: prologue cards, the schoolhouse scene and the night scene in Izayoi Village, about 150 lines, no
  reset. The same key route on the Japanese disc was used as the reference (tools/tour.sh with DISC=rom/jp/disc.gdi).
- Ending movie played start to finish (QA disc that maps OP.SFD to END.SFD: work/fc/swap_end.py), earlier build;
  the movies are unchanged since.
- tools/bgz.py round-trips every DATABG entry; tools/sfd_diff.py: movie frames differ only in the edited ranges.
- Patches re-applied to the Japanese tracks give the built tracks byte for byte.
- In-game menu (Items / Other, status panel with place name, save prompt) and field dialogue with villagers.
- v0.9.1 (2026-12-20): loading a diary and fighting on floor 1 up to the score screen, no reset (both reset in v0.9).
- Not seen in game: pots, deeper floors, most item/monster names and descriptions, shops, map-name cards, the
  floor counter and spirit emblem, the in-engine staff cards, anything in region 2.

## Testing notes
- tools/fc.sh runs Flycast with HOME=work/fc/home. Kill it with `kill -9` and check with pgrep: a plain kill can
  leave it alive, and a second instance then fails at start ("Verify Failed" in the log, black window).
- tools/fight.sh NAME DISC STEPS: cold boot, load the save in work/fc/states, enter the first dungeon, random walk
  and attacks, counts resets. Memory cards live in work/fc/save; STATE=file tools/fc.sh starts from a save state
  (a state keeps the scripts of the build it was made on).
- A reset to the BIOS logs `SYS_MISC 1`; tools/boot.sh prints the count.

## Commands
    work/venv/bin/python gfx/font.py                                           # half-width font + HUD glyphs -> gfx/png
    work/venv/bin/python gfx/redraw.py                                         # English textures -> gfx/png
    work/venv/bin/python gfx/bg.py                                             # DATABG + name-entry textures -> gfx/png
    work/venv/bin/python tools/bgz.py                                          # codec self-check: every DATABG entry round-trips
    work/venv/bin/python tools/sfd_en.py op  work/jp/OP.SFD  gfx/disc/OP.SFD   # movies (about 2 min each)
    work/venv/bin/python tools/sfd_en.py end work/jp/END.SFD gfx/disc/END.SFD
    work/venv/bin/python tools/build.py                                        # rom/jp -> build/
    tools/fc.sh build/disc.gdi                                                 # isolated, muted Flycast
    xdelta3 -e -9 -f -s rom/jp/track5.bin build/track5.bin dist/track5.xdelta   # same for track3
    tools/boot.sh NAME [keys]   /   tools/tour.sh NAME                           # cold-boot checks with screenshots
    TR_ONLY='b0\d' TR_SKIP=SSCR69:fmt work/venv/bin/python tools/build.py       # bisect a crash by batch / unit:kind
