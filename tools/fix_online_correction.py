#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""上线前修正：
1) 只有 default 群系宝箱保持纯黑加粗；其他宝箱恢复稀有度配色
2) 战利品数量相对原版只降 5%（不是撤销也不是增加）
"""
from pathlib import Path
import json
import re
import zipfile

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
WORK = BASE / 'v4_work'
UP = BASE / 'audit_up/data/mt/loot_table/chests'
OUT = BASE / 'merged_output/MineTreasure-1.6.5-zh-final-26.3.zip'

# 稀有度配色（v14 时的方案）
PALETTE = {
    'common': '#B7B7B7',
    'rare': '#4DE8FF',
    'epic': '#FF5CE0',
    'legendary': '#FFD84D',
    'mythical': '#FF4D4D',
}

rep = {}


# ============ 1. 宝箱标题：只 default 黑色 ============
def chest_colors():
    n_black = n_restore = 0
    root = WORK / 'data/mt/function/treasure/biomes'

    for f in root.rglob('*.mcfunction'):
        is_default = 'biomes\\default\\' in str(f) or 'biomes/default/' in str(f)
        tier = f.stem
        s = f.read_text(encoding='utf-8')
        if 'CustomName' not in s:
            continue

        if is_default:
            # default 群系：纯黑加粗
            s2 = re.sub(
                r'(CustomName:\{"text":"[^"]*宝藏","color":")[^"]*(")',
                r'\1black\2', s)
            if s2 != s:
                n_black += 1
        else:
            # 其他群系：恢复稀有度配色
            color = PALETTE.get(tier, 'black')
            s2 = re.sub(
                r'(CustomName:\{"text":"[^"]*宝藏","color":")[^"]*(")',
                lambda m: m.group(1) + color + m.group(2), s)
            if s2 != s:
                n_restore += 1
        f.write_text(s2, encoding='utf-8')

    # 神话宝箱也恢复稀有度配色（不是 default）
    for f in (WORK / 'data/mt/function/treasure/mythical').rglob('set.mcfunction'):
        s = f.read_text(encoding='utf-8')
        s2 = re.sub(
            r'(CustomName:\{"text":"[^"]*宝藏","color":")[^"]*(")',
            lambda m: m.group(1) + PALETTE['mythical'] + m.group(2), s)
        if s2 != s:
            f.write_text(s2, encoding='utf-8')
            n_restore += 1

    rep['default_black'] = n_black
    rep['others_restored'] = n_restore


# ============ 2. 数量：相对原版降 5% ============
def loot_counts():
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

    up = get_counts(UP)
    n = 0
    for f in (WORK / 'data/mt/loot_table/chests').rglob('*.json'):
        rel = str(f.relative_to(WORK / 'data/mt/loot_table/chests'))
        if rel not in up:
            continue
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        idx = [0]
        changed = [False]

        def adjust(o):
            if isinstance(o, dict):
                c = o.get('count')
                if isinstance(c, dict) and c.get('type') == 'minecraft:uniform' and isinstance(c.get('max'), int):
                    if idx[0] < len(up[rel]):
                        orig = up[rel][idx[0]]
                        idx[0] += 1
                        # 降 5%：max * 0.95，向下取整，最少 1
                        new = max(1, int(orig * 0.95))
                        if c['max'] != new:
                            c['max'] = new
                            changed[0] = True
                            # min 不能超过 max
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
            n += 1
    rep['loot_files'] = n


def pack():
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(WORK.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(WORK).as_posix())
    rep['packed'] = OUT.stat().st_size


if __name__ == '__main__':
    chest_colors()
    loot_counts()
    pack()
    print('report:', rep)
