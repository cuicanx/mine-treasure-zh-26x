#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""战利品数量最终修正：
以 f4cb70e（v5，未降10%未+1）为干净基准，覆盖 chests JSON，
然后对所有 count uniform max 降 5%（四舍五入）。
"""
from pathlib import Path
import json
import io
import subprocess
import zipfile

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46')
WORK = BASE / 'datapack_inspect/v4_work'
OUT = BASE / 'datapack_inspect/merged_output/MineTreasure-1.6.5-zh-final-26.3.zip'

# 1) 从 git 取干净基准 zip
r = subprocess.run(['git', 'show', 'f4cb70e:build/MineTreasure-1.6.5-zh-final-26.3.zip'],
                   cwd=BASE / 'gh_repo', capture_output=True)
if not r.stdout:
    raise SystemExit('无法从 git 取基准版本')
z = zipfile.ZipFile(io.BytesIO(r.stdout))

prefix = 'data/mt/loot_table/chests/'
n_restore = 0
for name in z.namelist():
    if not name.startswith(prefix) or not name.endswith('.json'):
        continue
    rel = name[len(prefix):]
    target = WORK / 'data/mt/loot_table/chests' / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(z.read(name))
    n_restore += 1
print('restored chests from baseline:', n_restore)

# 2) 对所有 count uniform max 降 5%
n_adjust = 0
for f in (WORK / 'data/mt/loot_table/chests').rglob('*.json'):
    try:
        d = json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        continue
    changed = [False]

    def adjust(o):
        if isinstance(o, dict):
            c = o.get('count')
            if isinstance(c, dict) and c.get('type') == 'minecraft:uniform' and isinstance(c.get('max'), int):
                orig = c['max']
                new = max(1, round(orig * 0.95))
                if new != orig:
                    c['max'] = new
                    changed[0] = True
                    mn = c.get('min')
                    if isinstance(mn, int) and mn > new:
                        c['min'] = new
            for v in o.values():
                adjust(v)
        elif isinstance(o, list):
            for v in o:
                adjust(v)

    adjust(d)
    if changed[0]:
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        n_adjust += 1
print('adjusted files:', n_adjust)

# 3) 打包
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
    for p in sorted(WORK.rglob('*')):
        if p.is_file():
            zout.write(p, p.relative_to(WORK).as_posix())
print('packed', OUT.stat().st_size)
