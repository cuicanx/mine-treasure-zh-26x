#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v12：
1) 彻底删除灵魂打火石：从所有 loot_table 里删除该物品条目
2) 略微降低新人起点概率与品质：BASE 0.14 -> 0.125，起点更克制
   曲线：t=0 时 p 从 27.5% 降到 26%，t=10万 从 28.4% 降到 26.5%
"""
from pathlib import Path
import json

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
rep = {}


# ============ 1. 彻底删除灵魂打火石 loot 条目 ============
def remove_soul_flint():
    n = 0
    for f in (WORK / 'data/mt/loot_table').rglob('*.json'):
        s = f.read_text(encoding='utf-8')
        if '灵魂打火石' not in s:
            continue
        try:
            d = json.loads(s)
        except Exception:
            continue
        changed = [False]

        def walk(o):
            if isinstance(o, dict):
                if 'entries' in o and isinstance(o['entries'], list):
                    before = len(o['entries'])
                    o['entries'] = [
                        e for e in o['entries']
                        if '灵魂打火石' not in json.dumps(e, ensure_ascii=False)
                    ]
                    if len(o['entries']) != before:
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
    rep['soul_flint_loot_removed'] = n

    # 最终检查：整个数据包不应再有灵魂打火石
    left = []
    for f in WORK.rglob('*'):
        if f.is_file() and f.suffix in ('.json', '.mcfunction'):
            try:
                if '灵魂打火石' in f.read_text(encoding='utf-8'):
                    left.append(str(f.relative_to(WORK)))
            except Exception:
                pass
    rep['soul_flint_leftover'] = left


# ============ 2. 曲线微调：降低新人起点 ============
def curve_tune():
    # BASE 0.14 -> 0.125
    p = WORK / 'data/mt/function/curve/recalc.mcfunction'
    s = p.read_text(encoding='utf-8')
    s = s.replace('# p_scaled = 140000 (BASE=0.14) + frac',
                  '# p_scaled = 125000 (BASE=0.125) + frac')
    s = s.replace('scoreboard players set @s mt.curve_p 140000',
                  'scoreboard players set @s mt.curve_p 125000')
    p.write_text(s, encoding='utf-8')
    rep['curve_base'] = '0.125'


if __name__ == '__main__':
    remove_soul_flint()
    curve_tune()
    print('report:', rep)
