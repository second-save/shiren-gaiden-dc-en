# Translator brief: Shiren Gaiden: Asuka Kenzan (Dreamcast) JP -> EN

You translate one batch file `text/batch/bNN.json` (a JSON list) and write `text/en/bNN.json`:
a JSON object mapping each entry's `n` (as a string key) to its English text. Translate EVERY entry.

Read `glossary.md` (repo root) first and use its spellings exactly; if `text/names.md` exists, read it too: it
lists every monster, item, trap and skill name already decided, and you must use those exactly. Game: a Mystery
Dungeon roguelike (Shiren the Wanderer series); Asuka, a wandering swordswoman, and Koppa the talking weasel.
Region 1 is Tenrin (Izayoi Village, the Kouga ninja clan, the giant flower Meiouran); region 2 is Sairai.
Translate from the Japanese only. Do not look at or reuse any existing fan translation of this game.
Entries are in script order, so neighbouring entries are usually the same conversation or table: read around.

## Entry fields
- `kind`: `code` = dialogue/message, `menu` = menu choice, `fmt` = printf-style piece, `set` = a label or name
  piece stored in a variable, `raw` = table text (names, descriptions, prompts).
- `max` (only on some entries): this string cannot be moved, so the English must be AT MOST that many bytes
  (1 byte per ASCII character, newlines count). Shorten the wording until it fits; drop articles, use a shorter
  synonym, and abbreviate only as the last resort. The checker rejects anything longer.
- `jp`: the Japanese. `{1F1E}`-style braces are control codes; `アスカ＠` is the player-name token.

## Hard rules (a checker enforces them)
1. Output characters: plain ASCII only, plus the control codes and the `アスカ＠` token copied verbatim.
   No curly quotes, no "…" (write ...), no em dashes, no accented letters, no full-width characters.
2. Keep every `{XXXX}` code, the same number of times, at the matching place in the sentence.
   `{0107}word{0102}` is a colour highlight around a word: wrap the equivalent English word.
3. Keep every `%s` / `%d` (and forms like `%2d`, `%02X`) in the SAME ORDER as the Japanese. Reword the
   sentence if needed so the order holds. Never glue a suffix to one (no "%dth").
4. Line breaks: `\n` starts a new line. Never use MORE lines than the Japanese entry has.
   If the Japanese starts with `\n`, the English must too.
5. Width: each line at most 38 characters (`アスカ＠` counts as 6, `%s` as 10, `%d` as 4, codes as 0).
   Menu entries at most 30. Write tight, natural English; rephrase rather than abbreviate.
6. Indent: Japanese continuation lines start with a full-width space `　`. Use ONE ASCII space instead.
   So `門番「ここは...\n　八魔天め` becomes `Gatekeeper: This is...\n Those Eight Fiends`.
   An entry that begins with `　` (continuing the previous speaker) begins with one ASCII space.
7. Speaker format: `名前「台詞` becomes `Name: line`. Drop the brackets 「」 (a closing 」 just disappears).
   （...） narration keeps ASCII parentheses.
8. Centred lines: if a Japanese line is padded with several full-width spaces to centre it (titles,
   signs, "meanwhile..." cards), write `<c>` at the start of that line followed by the bare text
   (max 40 chars). The build centres it. Do not pad with spaces yourself.
9. `fmt`/short fragments such as `%sの` or `%sか?` are sentence pieces joined at runtime with the
   neighbouring entries: look at the entries around them and make the pieces read well in order.
10. `raw` entries are labels, prompts and place names: keep them as short as possible.
    If a raw entry already contains English, keep that English as it is and translate only the rest.

## Style
- No honorifics (drop -san, -sama, -dono, -chan). Western name order is irrelevant here; use glossary names.
- Keep personality: Koppa is cheeky; gatekeepers formal; Kichizo speaks Kansai dialect (casual, folksy);
  the Smith ends sentences with "-ssu" (render as an eager, informal apprentice voice); villains gloat.
- Jokes and wordplay should stay funny even if the literal meaning shifts. Songs (ららら～) stay singsong.
- Game terms and item/monster names: glossary and text/names.md. A name in neither: use the official English
  name from Spike Chunsoft's Shiren the Wanderer localisations if you are confident the same monster/item exists
  there (Mamel, Chintala, Minotaur, Porky, Thiefwalrus, Curse Girl, Kigny Tribe, Katana, Mastersword-type names,
  Onigiri, staves/scrolls/pots/bracelets...); otherwise translate it if descriptive, else romanise (Hepburn, no
  macrons). Members of one family share a stem. Stay consistent inside your batch.
- Names in tables are shown in menus and inserted into messages through %s: Title Case, no trailing period,
  ideally 18 characters or fewer. Entries starting with × are cut/unused items: keep the leading x ("xName").
- Item, monster and skill descriptions (`raw`, several lines): keep the same number of lines or fewer, each line at
  most 38 characters; they are shown in a fixed box.
- Battle-log pieces like `%sは` + `%sに 当たった!` are printed one after another on one line: translate so the
  pieces read as English in that order ("%s" + "hit %s!"). A piece that is only a particle (`%sは`, `%sの`) becomes
  "%s" or "%s's" as fits the next piece.
- Debug/test strings (dev notes) can be translated literally and briefly.

## Finish
Run `python3 -X utf8 tools/lint.py check bNN` from the repo root and fix every reported error
(re-run until it prints `errors: 0`). Do not edit any file other than your `text/en/bNN.json`.
Write the JSON with a script-free method: use your file-writing tool, UTF-8, `ensure_ascii` not needed.
Final reply: one line with the batch name, entry count, and any glossary-worthy names you coined (JP = EN).
