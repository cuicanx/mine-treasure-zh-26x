#!/usr/bin/env python3
from pathlib import Path
import json
import zipfile

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
OUT = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\merged_output\MineTreasure-1.6.5-zh-final-26.3.zip')

bad = []
for f in WORK.rglob('*.json'):
    try:
        json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        bad.append(str(f))
print('invalid JSON:', len(bad))

n = 0
for f in WORK.rglob('*.json'):
    try:
        d = json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        continue
    for c in d.get('criteria', {}).values():
        if c.get('trigger') == 'minecraft:consume_item':
            if 'type' in c.get('conditions', {}).get('item', {}):
                n += 1
print('bad advancement predicates:', n)

with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted(WORK.rglob('*')):
        if p.is_file():
            z.write(p, p.relative_to(WORK).as_posix())
print('packed', OUT.stat().st_size)
