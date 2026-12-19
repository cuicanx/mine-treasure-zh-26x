#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""矿山宝藏正式版上线前最终更新：
1) 撤销 v13 的战利品数量降10%：从上游原包恢复 8 个文件的 count max
2) 前期玩家（common/rare 宝箱）物品数量稍稍增加：count uniform max +1
3) 宝箱标题改纯黑加粗（不加任何变浅效果）
"""
from pathlib import Path
import json
import re
import zipfile

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
WORK = BASE / 'v4_work'
UP = BASE / 'audit_up/data/mt/loot_table/chests'
OUT = BASE / 'merged_output/MineTreasure-1.6.5-zh-final-26.3.zip'

rep = {}


# ============ 1. 撤销降10% ============
def restore_counts():
    def get_counts(root):
        d = {}
        for f in Path(root).rglob('*.json'):
            rel = str(f.relative_to(root))
            try:
                j = json.loads(f.read_text(encoding='utf-8'))
            except Exception:
                continue
            vals = []

            def walk(o):
                if isinstance(o, dict):
                    c = o.get('count')
                    if isinstance(c, dict) and c.get('type') == 'minecraft:uniform' and isinstance(c.get('max'), int):
                        vals.append(c['max'])
                    for v in o.values():
                        walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(j)
            if vals:
                d[rel] = vals
        return d

    cur = get_counts(WORK / 'data/mt/loot_table/chests')
    up = get_counts(UP)

    n = 0
    for rel in sorted(cur):
        if rel not in up:
            continue
        if len(cur[rel]) != len(up[rel]):
            continue
        if cur[rel] == up[rel]:
            continue
        # 按顺序恢复 count max
        f = WORK / 'data/mt/loot_table/chests' / rel
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        idx = [0]

        def restore(o):
            if isinstance(o, dict):
                c = o.get('count')
                if isinstance(c, dict) and c.get('type') == 'minecraft:uniform' and isinstance(c.get('max'), int):
                    if idx[0] < len(up[rel]):
                        c['max'] = up[rel][idx[0]]
                        idx[0] += 1
                for v in o.values():
                    restore(v)
            elif isinstance(o, list):
                for v in o:
                    restore(v)
        restore(d)
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        n += 1
    rep['counts_restored_files'] = n


# ============ 2. 前期玩家物品数量稍稍增加 ============
def boost_early():
    n = 0
    # common/rare 宝箱是前期玩家主要开的
    for tier in ('common', 'rare'):
        for f in (WORK / 'data/mt/loot_table/chests').rglob(f'{tier}.json'):
            try:
                d = json.loads(f.read_text(encoding='utf-8'))
            except Exception:
                continue
            changed = [False]

            def walk(o):
                if isinstance(o, dict):
                    c = o.get('count')
                    if isinstance(c, dict) and c.get('type') == 'minecraft:uniform' and isinstance(c.get('max'), int):
                        # 稍稍增加：max +1
                        c['max'] = c['max'] + 1
                        mn = c.get('min')
                        if isinstance(mn, int) and mn > c['max']:
                            c['max'] = mn
                        changed[0] = True
                    for v in o.values():
                        walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(d)
            if changed[0]:
                f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
                n += 1
    rep['early_boost_files'] = n


# ============ 3. 宝箱标题纯黑加粗 ============
def chest_titles():
    n = 0
    files = list((WORK / 'data/mt/function/treasure/biomes').rglob('*.mcfunction'))
    files += list((WORK / 'data/mt/function/treasure/mythical').rglob('set.mcfunction'))
    for f in files:
        s = f.read_text(encoding='utf-8')
        if 'CustomName' not in s:
            continue
        # 颜色统一为 black（纯黑），bold 保持 true，去除任何变浅效果
        s2 = re.sub(
            r'(CustomName:\{"text":"[^"]*宝藏","color":")[^"]*(")',
            r'\1black\2', s)
        s2 = re.sub(r'"bold":false', '"bold":true', s2)
        # 去除 obfuscated/strikethrough 等可能影响可读性的效果
        s2 = re.sub(r',"obfuscated":true', '', s2)
        if s2 != s:
            f.write_text(s2, encoding='utf-8')
            n += 1
    rep['chest_titles_files'] = n


def pack():
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(WORK.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(WORK).as_posix())
    rep['packed'] = OUT.stat().st_size


if __name__ == '__main__':
    restore_counts()
    boost_early()
    chest_titles()
    pack()
    print('report:', rep)
