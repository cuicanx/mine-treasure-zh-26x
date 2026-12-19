#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""完成 More Advancements 合并版适配（深度结构转换版）。
基础：merged_ma（官方26.2底包+fork反机器人+中文，pack_format 121）
应用 adapt_madv_v5 的深度转换逻辑，修复剩余26.3结构问题。
保留 fork 内容与中文翻译。
"""
from pathlib import Path
import json
import sys
import zipfile

sys.path.insert(0, r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46')
from adapt_madv_v5 import (
    strip_map_color, fix_entity_subpredicate, wrap_entity,
    norm_field, KNOWN_TRIGGERS,
)
from converter263 import conv_condition

SRC = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\merged_ma')
OUT = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\merged_output\MoreAdvancements-b1.2.7-zh-antibot-26.3-final.zip')

rep = {}


def convert_adv(d):
    d.pop('sends_telemetry_event', None)
    strip_map_color(d)
    fix_entity_subpredicate(d)

    for name, crit in (d.get('criteria') or {}).items():
        if not isinstance(crit, dict):
            continue
        t = crit.get('trigger')
        if isinstance(t, str) and not t.startswith('minecraft:') and t in KNOWN_TRIGGERS:
            crit['trigger'] = 'minecraft:' + t
        conds = crit.get('conditions')
        if not isinstance(conds, dict):
            continue
        if 'ingredients' in conds and 'recipes' not in conds:
            conds['recipes'] = conds.pop('ingredients')
        for k in list(conds.keys()):
            if k == 'victims':
                v = conds[k]
                if isinstance(v, list) and len(v) == 1 and isinstance(v[0], list):
                    conds[k] = [wrap_entity(x) for x in v[0]]
                elif isinstance(v, list):
                    conds[k] = [wrap_entity(x) for x in v]
                else:
                    conds[k] = [wrap_entity(v)]
                continue
            conds[k] = norm_field(k, conds[k])
        conv_condition(conds)

    if 'parent' not in d and isinstance(d.get('display'), dict):
        d['display'].setdefault('background', 'minecraft:gui/advancements/backgrounds/stone')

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
    return d


def convert():
    n = 0
    for f in Path(SRC / 'data').rglob('*.json'):
        if 'advancement' not in f.parts and 'predicate' not in f.parts:
            continue
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        orig = json.dumps(d, ensure_ascii=False, sort_keys=True)

        if isinstance(d, list):
            conv_condition(d)
            d = {'type': 'minecraft:all_of', 'terms': d}
        elif isinstance(d, dict) and 'advancement' in f.parts:
            d = convert_adv(d)
        elif isinstance(d, dict) and 'predicate' in f.parts:
            conv_condition(d)

        new = json.dumps(d, ensure_ascii=False, sort_keys=True)
        if new != orig:
            f.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            n += 1
    rep['converted'] = n


def pack():
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(SRC.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(SRC).as_posix())
    rep['packed'] = OUT.stat().st_size


if __name__ == '__main__':
    convert()
    pack()
    print('report:', rep)
