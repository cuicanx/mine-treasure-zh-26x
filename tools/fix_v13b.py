#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v13b：补全剩余 21 个 consume_item 成就谓词（v13 自动映射找不到的）。"""
from pathlib import Path
import json

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work\data\mt\advancement')

manual = {
    'durable_potion.json': 'minecraft:potion',
    'ruined_horn.json': 'minecraft:music_disc_11',
    'blood_soup.json': 'minecraft:beetroot_soup',
    'dripstone_rune.json': 'minecraft:globe_banner_pattern',
    'enchanted_chorus.json': 'minecraft:chorus_fruit',
    'flower_pie.json': 'minecraft:apple',
    'xp_juice.json': 'minecraft:potion',
    'lush_potion.json': 'minecraft:potion',
    'haste_potion.json': 'minecraft:potion',
    'mountain_potion.json': 'minecraft:potion',
    'demon_potion.json': 'minecraft:potion',
    'nether_potion.json': 'minecraft:potion',
    'sponge_rune.json': 'minecraft:globe_banner_pattern',
    'p_soul_potion.json': 'minecraft:potion',
    'soul_potion.json': 'minecraft:potion',
    'fire_potion.json': 'minecraft:potion',
    'heal_potion.json': 'minecraft:potion',
    'swift_potion.json': 'minecraft:potion',
    'water_potion.json': 'minecraft:potion',
    'warped_potion.json': 'minecraft:potion',
    'levi_potion.json': 'minecraft:potion',
}

n = 0
for f in WORK.rglob('*.json'):
    if f.name not in manual:
        continue
    try:
        d = json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        continue
    changed = False
    for name, crit in d.get('criteria', {}).items():
        if crit.get('trigger') != 'minecraft:consume_item':
            continue
        cond = crit.get('conditions', {})
        item = cond.get('item', {})
        if 'type' not in item:
            continue
        cd = item.get('predicate', {}).get('predicates', {}).get('minecraft:custom_data', '')
        cond['item'] = {
            'items': manual[f.name],
            'predicates': {'minecraft:custom_data': cd}
        }
        changed = True
    if changed:
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
        n += 1

print('manual fixed:', n)

# 最终验证
bad = []
for f in WORK.rglob('*.json'):
    try:
        d = json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        continue
    for name, crit in d.get('criteria', {}).items():
        if crit.get('trigger') == 'minecraft:consume_item':
            if 'type' in crit.get('conditions', {}).get('item', {}):
                bad.append(f.name)
print('remaining bad:', len(bad), bad[:10])
