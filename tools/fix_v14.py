#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v14：
1) 附魔等级钳制到原版上限（防磨石刷经验）
2) 测试箱里的书同步为新版（心域物语 32页）
3) 书标题颜色改黑+加粗
4) 宝箱标题按稀有度加粗（神话/传说必须加粗）
"""
from pathlib import Path
import json
import re

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
rep = {}

# 原版附魔最大等级（1.21）
MAX_LEVEL = {
    'minecraft:protection': 4, 'minecraft:fire_protection': 4,
    'minecraft:projectile_protection': 4, 'minecraft:blast_protection': 4,
    'minecraft:respiration': 3, 'minecraft:aqua_affinity': 1,
    'minecraft:thorns': 3, 'minecraft:feather_falling': 4,
    'minecraft:depth_strider': 3, 'minecraft:frost_walker': 2,
    'minecraft:soul_speed': 3, 'minecraft:swift_sneak': 3,
    'minecraft:sharpness': 5, 'minecraft:smite': 5, 'minecraft:bane_of_arthropods': 5,
    'minecraft:knockback': 2, 'minecraft:fire_aspect': 2, 'minecraft:looting': 3,
    'minecraft:sweeping': 3, 'minecraft:unbreaking': 3, 'minecraft:fortune': 3,
    'minecraft:silk_touch': 1, 'minecraft:efficiency': 5,
    'minecraft:power': 5, 'minecraft:punch': 2, 'minecraft:flame': 1,
    'minecraft:infinity': 1, 'minecraft:luck_of_the_sea': 3, 'minecraft:lure': 3,
    'minecraft:channeling': 1, 'minecraft:impaling': 5, 'minecraft:riptide': 3,
    'minecraft:loyalty': 3, 'minecraft:mending': 1, 'minecraft:vanishing_curse': 1,
    'minecraft:binding_curse': 1, 'minecraft:sweeping_edge': 3,
    'minecraft:piercing': 5, 'minecraft:multishot': 1,
    'minecraft:quick_charge': 3, 'minecraft:loyalty': 3,
}


# ============ 1. 附魔等级钳制 ============
def clamp_enchants():
    n_chest = 0
    for f in (WORK / 'data/mt/loot_table/chests').rglob('*.json'):
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        changed = [False]

        def walk(o):
            if isinstance(o, dict):
                if o.get('type') == 'minecraft:set_enchantments':
                    for ench, lv in (o.get('enchantments') or {}).items():
                        if not isinstance(lv, dict):
                            continue
                        cap = MAX_LEVEL.get(ench)
                        if cap is None:
                            continue
                        for key in ('min', 'max'):
                            if isinstance(lv.get(key), int) and lv[key] > cap:
                                lv[key] = cap
                                changed[0] = True
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(d)
        if changed[0]:
            f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
            n_chest += 1
    rep['enchant_clamped_files'] = n_chest

    # 同步 dev/all_items_* 里的附魔（测试箱也要一致）
    n_dev = 0
    for f in (WORK / 'data/mt/loot_table/dev').rglob('*.json'):
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        changed = [False]

        def walk(o):
            if isinstance(o, dict):
                if o.get('type') == 'minecraft:set_enchantments':
                    for ench, lv in (o.get('enchantments') or {}).items():
                        if not isinstance(lv, dict):
                            continue
                        cap = MAX_LEVEL.get(ench)
                        if cap is None:
                            continue
                        for key in ('min', 'max'):
                            if isinstance(lv.get(key), int) and lv[key] > cap:
                                lv[key] = cap
                                changed[0] = True
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(d)
        if changed[0]:
            f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
            n_dev += 1
    rep['dev_enchant_clamped'] = n_dev


# ============ 2. 测试箱的书同步为新版 ============
def sync_book():
    # 读取 inject.json 的书组件
    inject = json.loads((WORK / 'data/mt/loot_table/inject/inject.json').read_text(encoding='utf-8'))

    def find_book(o):
        if isinstance(o, dict):
            if 'minecraft:written_book_content' in o:
                return o['minecraft:written_book_content']
            for v in o.values():
                r = find_book(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = find_book(v)
                if r:
                    return r
        return None

    book = find_book(inject)
    if book is None:
        raise SystemExit('inject book not found')

    f = WORK / 'data/mt/loot_table/dev/all_items_16.json'
    d = json.loads(f.read_text(encoding='utf-8'))
    changed = [False]

    def walk(o):
        if isinstance(o, dict):
            if o.get('type') == 'minecraft:item' and o.get('name') == 'minecraft:written_book':
                for m in o.get('modifier', []) or []:
                    if isinstance(m, dict) and m.get('type') == 'minecraft:set_components':
                        comps = m.get('components', {})
                        if 'minecraft:written_book_content' in comps:
                            comps['minecraft:written_book_content'] = book
                            changed[0] = True
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(d)
    if changed[0]:
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
    rep['dev_book_synced'] = changed[0]


# ============ 3. 书标题颜色改黑加粗 ============
def book_title():
    p = WORK / 'data/mt/loot_table/inject/inject.json'
    d = json.loads(p.read_text(encoding='utf-8'))

    def find_book(o):
        if isinstance(o, dict):
            if 'minecraft:written_book_content' in o:
                return o['minecraft:written_book_content']
            for v in o.values():
                r = find_book(v)
                if r:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = find_book(v)
                if r:
                    return r
        return None

    book = find_book(d)
    page = book['pages'][0]
    for c in page:
        if isinstance(c, dict) and '《矿山宝藏》' in c.get('text', ''):
            c['color'] = 'black'
            c['bold'] = True
    # title 组件本身保持字符串（书名栏），封面页改黑加粗
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
    rep['book_title_fixed'] = 1


# ============ 4. 宝箱标题按稀有度加粗 ============
def chest_bold():
    n = 0
    files = list((WORK / 'data/mt/function/treasure/biomes').rglob('*.mcfunction'))
    files += list((WORK / 'data/mt/function/treasure/mythical').rglob('set.mcfunction'))
    for f in files:
        tier = f.stem
        s = f.read_text(encoding='utf-8')
        if 'CustomName' not in s:
            continue
        # 所有品质都加粗，神话/传说必须加粗
        s2 = re.sub(r'(CustomName:\{"text":"[^"]*宝藏","color":"[^"]+")(,"bold":false)?',
                    r'\1,"bold":true', s)
        if s2 != s:
            f.write_text(s2, encoding='utf-8')
            n += 1
    rep['chest_bold_files'] = n


if __name__ == '__main__':
    clamp_enchants()
    sync_book()
    book_title()
    chest_bold()
    print('report:', rep)
