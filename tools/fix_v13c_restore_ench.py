#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v13c：恢复被 v13 误降的附魔等级（set_enchantments.enchantments.*.max）。
从 audit_up（上游原始）读取原值。物品数量 count 的降10%保留。
"""
from pathlib import Path
import json

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
CUR = BASE / 'v4_work/data/mt/loot_table/chests'
ORIG = BASE / 'audit_up/data/mt/loot_table/chests'

# 建立原始附魔等级映射：按 (文件名, 附魔名) -> 最大等级
orig_levels = {}
for f in ORIG.rglob('*.json'):
    try:
        d = json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        continue

    def walk(o):
        if isinstance(o, dict):
            if o.get('type') == 'minecraft:set_enchantments':
                for ench, lv in (o.get('enchantments') or {}).items():
                    if isinstance(lv, dict) and 'max' in lv and isinstance(lv['max'], int):
                        orig_levels.setdefault((f.name, ench), set()).add(lv['max'])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d)

print('orig enchantment entries:', len(orig_levels))

n = 0
for f in CUR.rglob('*.json'):
    try:
        d = json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        continue
    changed = [False]

    def walk(o):
        if isinstance(o, dict):
            if o.get('type') == 'minecraft:set_enchantments':
                for ench, lv in (o.get('enchantments') or {}).items():
                    if isinstance(lv, dict) and 'max' in lv and isinstance(lv['max'], int):
                        orig = orig_levels.get((f.name, ench))
                        if orig:
                            correct = max(orig)
                            if lv['max'] != correct:
                                lv['max'] = correct
                                changed[0] = True
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d)
    if changed[0]:
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
        n += 1

print('restored files:', n)
