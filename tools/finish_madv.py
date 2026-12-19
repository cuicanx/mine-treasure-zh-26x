#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""完成 More Advancements 合并版的最后适配。
基础：datapack_inspect/merged_ma（官方26.2底包 + fork反机器人/中文，pack_format已121）
剩余问题（之前文档记录的"未启用原因"）：
1) 5 个无命名空间 trigger
2) 44 个 sends_telemetry_event
3) victims 复合数组（4处）
4) ingredients -> recipes（1处）
5) pot_decorations 数组->对象（1处）
6) map_color 已移除组件（若干）
"""
from pathlib import Path
import json
import zipfile

SRC = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\merged_ma')
OUT = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\merged_output\MoreAdvancements-b1.2.7-zh-antibot-26.3-final.zip')

KNOWN_TRIGGERS = {
    'entity_hurt_player', 'entity_killed_player', 'inventory_changed',
    'killed_by_arrow', 'player_killed_entity', 'consume_item', 'location',
    'tick', 'impossible', 'player_hurt_entity', 'recipe_crafted', 'placed_block',
    'enter_block', 'changed_dimension', 'effects_changed', 'enchanted_item',
    'fall_from_height', 'filled_bucket', 'item_durability_changed',
    'item_used_on_block', 'player_interacted_with_entity',
    'player_generates_container_loot', 'shot_crossbow', 'slept_in_bed',
    'started_riding', 'summoned_entity', 'thrown_item_picked_up_by_entity',
    'used_totem', 'using_item', 'villager_trade', 'avoid_vibration',
    'channeled_lightning', 'cured_zombie_villager', 'kill_mob_near_sculk_catalyst',
    'any_block_use', 'spear_mobs',
}

rep = {}


def strip_map_color(o):
    if isinstance(o, dict):
        for k in list(o.keys()):
            if k == 'minecraft:map_color':
                del o[k]
            else:
                strip_map_color(o[k])
    elif isinstance(o, list):
        for v in o:
            strip_map_color(v)


def wrap_entity(v):
    if isinstance(v, list):
        out = [wrap_entity(x) for x in v]
        return out[0] if len(out) == 1 else out
    if isinstance(v, dict):
        if 'type' in v or 'condition' in v:
            return v
        return {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': v}
    return v


def fix():
    n_trigger = n_tele = n_victims = n_ingredients = n_pot = n_map = 0
    for f in (SRC / 'data').rglob('*.json'):
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        orig = json.dumps(d, ensure_ascii=False, sort_keys=True)

        # map_color
        if 'minecraft:map_color' in f.read_text(encoding='utf-8'):
            strip_map_color(d)
            n_map += 1

        # telemetry
        if 'sends_telemetry_event' in d:
            del d['sends_telemetry_event']
            n_tele += 1

        for name, crit in (d.get('criteria') or {}).items():
            if not isinstance(crit, dict):
                continue
            t = crit.get('trigger')
            if isinstance(t, str) and not t.startswith('minecraft:') and t in KNOWN_TRIGGERS:
                crit['trigger'] = 'minecraft:' + t
                n_trigger += 1
            conds = crit.get('conditions')
            if not isinstance(conds, dict):
                continue
            # ingredients -> recipes
            if 'ingredients' in conds and 'recipes' not in conds:
                conds['recipes'] = conds.pop('ingredients')
                n_ingredients += 1
            # victims: 双重数组 -> 单层
            if 'victims' in conds:
                v = conds['victims']
                if isinstance(v, list) and len(v) == 1 and isinstance(v[0], list):
                    conds['victims'] = [wrap_entity(x) for x in v[0]]
                    n_victims += 1

        # pot_decorations
        display = d.get('display')
        if isinstance(display, dict) and isinstance(display.get('icon'), dict):
            comps = display['icon'].get('components')
            if isinstance(comps, dict) and isinstance(comps.get('minecraft:pot_decorations'), list):
                pd = comps['minecraft:pot_decorations']
                faces = ['front', 'right', 'back', 'left']
                comps['minecraft:pot_decorations'] = {
                    faces[i]: {'id': str(pd[i]), 'count': 1}
                    for i in range(min(len(pd), 4))
                }
                n_pot += 1

        new = json.dumps(d, ensure_ascii=False, sort_keys=True)
        if new != orig:
            f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    rep.update(triggers=n_trigger, telemetry=n_tele, victims=n_victims,
               ingredients=n_ingredients, pot_decorations=n_pot, map_color=n_map)


def pack():
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(SRC.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(SRC).as_posix())
    rep['packed'] = OUT.stat().st_size


if __name__ == '__main__':
    fix()
    pack()
    print('report:', rep)
