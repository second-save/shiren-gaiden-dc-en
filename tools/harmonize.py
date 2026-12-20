"""One term, one spelling: rewrite variant spellings in text/en/*.json, and write text/fixes.json
(short forms for in-place-only strings, plus strings the batch filter skipped)."""
import glob, json, os, re
ROOT = os.path.join(os.path.dirname(__file__), '..')
TERMS = [
    (r'Demon Seal Rock|Fiend-Seal Rock|Demon-Sealing Rock', 'Demon-Seal Rock'),
    (r'evil aura', 'miasma'),
    (r'Eight Beast Gods of Reeva', "Reeva's Eight Beast Gods"), (r"Reeva's eight beast gods", "Reeva's Eight Beast Gods"),
    (r'Fort Sanba', 'Sanba Fort'), (r'Big Sis', 'Sis'), (r'Snakehead Peak', 'Mt. Snakehead'),
    (r'Fuma Stone', 'Fuuma Stone'), (r'Tiger Tosser', 'Tiger Uho'), (r'Denden-do', 'Dendendo'),
    (r'\bBot\b', 'Robo'), (r'Shiragami Swamp|Shirakami Marsh', 'Shirakami Swamp'),
    (r'Tenrin Sea of Trees', 'Tenrin Forest'), (r'Ninja Manor', 'Ninja Mansion'), (r'Izayoi Paddy\b', 'Izayoi Paddies'),
    (r'Golden Trip Stone', 'Golden Tripstone'), (r'Pillar of Safety', 'Pillar of Haven'),
    (r'Master Wire', 'All-Purpose Wire'), (r'Everfresh Onigiri|Never-Rot Onigiri', 'Rotproof Onigiri'),
    (r'Mumyou Hamlet', 'Mumyou Village'),
    (r'\ba Mon Box', 'an Electro Box'), (r'Mon Box', 'Electro Box'), (r'Star Shaft', 'Starbloom Cannon'), (r'Star Chamber', 'Starbloom Chamber'),
    (r'\bJin\b', 'Jinpachi'), (r'Gamarra', 'Gamara'),
    (r'Mutaikon', 'Ghost Radish'), (r'Dazikon', 'Dizzy Radish'), (r'Dozikon', 'Sleep Radish'), (r'King Tusker', 'Paopao'),
    (r'Monarch Tusker', 'Paopaoon'), (r'Tiny Phoenix', 'Petit Phoenix'), (r'Twisty Hani', 'Wiggly Honey'),
    (r'Nigiri Master', 'Nigiri King'), (r'Spearfish', 'Ototo Soldier'), (r'Great Hall Scroll', 'Big Room Scroll'),
    (r'Happy Grass', 'Happy Herb'), (r'Staff of Wisdom', 'Wisdom Staff'),
]
SHORT = {  # long English -> version that fits the original bytes
    'Boss Rush\n': 'Boss Run\n', 'Empty-Handed Ultimate\n': 'Bare Best\n', 'Invalid %d %d': 'Bad %d %d',
    "%s's hand": '%s arm', 'Enter %s': 'In %s', 'What will you give?': 'Give what?', 'Pako gear': 'Pako eq.',
    'Which would you like?': 'Which one?', 'Not registering, then.': 'No registration.',
    '%d registered': '%d added', "%s, right?\nIt's unregistered.": '%s?\nUnregistered.',
    '%d unregistered': '%d removed', 'Not depositing, then.': 'No deposit, then.',
    "You can't carry any more items": "You can't carry any more.",
    "We're holding nothing right now.": 'We hold nothing right now.',
    'Carry-in Advanced\n': 'Bring-in Pro\n', 'Empty-Handed Ultimate\nThe farthest reaches.': 'Bare Best\nThe end.',
    "Which one d'ya wanna level up?": 'Level up which one?',
    "Which one d'ya wanna take apart?": 'Take apart which one?',
    "Which part d'ya want off?": 'Remove which part?',
    'Priest: For the one you last saved,': 'Priest: For whom you saved,',
    'Priest: For the one who saved you,': 'Priest: For your rescuer,',
}
EXTRA = {  # JP -> EN for sites outside the batches
    '闇雲坑道': 'Yamikumo Mine',
    'テスト': 'Test', 'デバッグ': 'Debug', '天輪国初級': 'Tenrin: Beginner', '天輪国上級': 'Tenrin: Advanced', '祭来国': 'Sairai',
    '%dギタンで修理するか？': 'Repair for %d Gitan?',
    '\u3000盾 %d': 'Shield %d', '↓盾': 'Shield', '%d才': 'Age %d', '           %2d秒': '           %2ds',
    '         %2d秒': '         %2ds', '%s %2d位 %9d %s': '%s #%2d %9d %s',
    '丁': 'Even', '半': 'Odd', '\u3000Lv%2d {0105}救{0102}': ' Lv%2d {0105}R{0102}',
    'Score:          {0107}%d{0102}点': 'Score:          {0107}%d{0102}', '%2d階': '%2dF', '[%s] stg %d %d階': '[%s] stg %d %dF',
    '地面に落ちているワナを拾うことができる。\n拾ったワナを{0107}ワ投げ{0102}すると\n投げた先で起動する。\nモンスターに向かって{0107}ワ投げ{0102}すると\n足もとに落ちて起動する。':
        'Pick up traps from the ground.\n{0107}Trap-toss{0102} one and it\ntriggers where it lands.\n{0107}Trap-toss{0102} at a monster:\nit triggers at its feet.',
    '{0107}エレキ箱{0102}が落ちている。\nそのかわり他のアイテムが\nあまり落ちていない。': '{0107}Electro Boxes{0102} appear here,\nbut few other items do.',
}
fixes = dict(EXTRA)
fixes.update(json.load(open(os.path.join(ROOT, 'text', 'extra.json'))))     # pot names and texts, found after the batches
short = os.path.join(ROOT, 'text', 'short.json')     # window-bound strings cut to the width of the Japanese they replace
if os.path.exists(short):
    fixes.update({k: v for k, v in json.load(open(short)).items() if k not in EXTRA})
for f in sorted(glob.glob(os.path.join(ROOT, 'text', 'en', 'b*.json'))):
    en = json.load(open(f))
    jp = {str(b['n']): b['jp'] for b in json.load(open(f.replace('/en/', '/batch/')))}
    for k, v in en.items():
        for pat, rep in TERMS:
            v = re.sub(pat, rep, v)
        en[k] = v
        if v in SHORT and jp[k] not in EXTRA:
            fixes[jp[k]] = SHORT[v]
    json.dump(en, open(f, 'w'), ensure_ascii=False, indent=0)
json.dump(fixes, open(os.path.join(ROOT, 'text', 'fixes.json'), 'w'), ensure_ascii=False, indent=0)
print(len(fixes), 'fixes')
