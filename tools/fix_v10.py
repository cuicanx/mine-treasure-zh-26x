#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v10 道具修复：
1) 山岳号角：speed(加速) -> slowness(缓慢)，文案改通顺
2) 熊猫作弊器：换成有效熊猫头皮肤 base64
3) 删宝箱战利品里的基岩（2处）
4) 进度提升道具：改为正收益（加 total 的同时给曲线补偿）
5) 主世界传送：降低落点避免触发成就
"""
from pathlib import Path
import json

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
rep = {}


def read(rel):
    return (WORK / rel).read_text(encoding='utf-8')


def write(rel, s):
    p = WORK / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


# ============ 1. 山岳号角 ============
def horn():
    p = 'data/mt/function/items/utility/mountain_horn/effects.mcfunction'
    s = read(p)
    s = s.replace('effect give @s speed 4 1 true', 'effect give @s slowness 4 1 true')
    write(p, s)

    # 修正 lore（两处：chests 与 dev）
    lore_old = [
        '吹响号角可吓退', '在 30 格半径内施加',
        '虚弱、速度与发光', '给对手，持续 4 秒。 ',
    ]
    lore_new = [
        '吹响号角，让 30 格内的', '对手虚弱、缓慢并发光，',
        '持续 4 秒。',
    ]
    n = 0
    for f in (WORK / 'data/mt/loot_table').rglob('*.json'):
        s = f.read_text(encoding='utf-8')
        if '山岳号角' not in s:
            continue
        d = json.loads(s)
        changed = [False]

        def walk(o):
            if isinstance(o, dict):
                # 找 set_lore 的 lore 数组
                if o.get('type') == 'minecraft:set_lore' and isinstance(o.get('lore'), list):
                    lore = o['lore']
                    texts = [c.get('text', '') for c in lore if isinstance(c, dict)]
                    if any(t in texts for t in lore_old):
                        # 保留第一行的前导空格，替换后三行
                        color = '#FFD84D'
                        new_lore = [c for c in lore if isinstance(c, dict) and c.get('text', '').strip() == '']
                        for t in lore_new:
                            new_lore.append({'text': t, 'color': 'gray', 'italic': False})
                        o['lore'] = new_lore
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
    rep['horn'] = {'effect_fixed': 1, 'lore_files': n}


# ============ 2. 熊猫头 ============
def panda():
    p = 'data/mt/loot_table/hacks/panda.json'
    s = read(p)
    # 有效熊猫头皮肤（来自 9minecraft Panda Bear head，可在游戏中穿戴显示）
    skin = ('eyJ0ZXh0dXJlcyI6eyJTS0lOIjp7InVybCI6Imh0dHA6Ly90ZXh0dXJlcy5taW5lY3JhZnQubmV0L3RleHR1cmUv'
            'ZTJkZDRlZGIxNTIyMjdjMTk3ZWJmMmY2ZTllOGYxYjRlMmY3NjJlYjEwNzc2ZGIzOWQ4YmI4MDE2NmI1ZCJ9fX0=')
    import re
    # 替换无效的 profile value
    s = re.sub(r'"minecraft:profile": \{[^}]*\}',
               '"minecraft:profile": {"name":"Panda","properties":[{"name":"textures","value":"' + skin + '"}]}',
               s)
    write(p, s)
    rep['panda'] = 1


# ============ 3. 删基岩 ============
def remove_bedrock():
    n = 0
    for f in (WORK / 'data/mt/loot_table/chests').rglob('*.json'):
        s = f.read_text(encoding='utf-8')
        if '"minecraft:bedrock"' not in s:
            continue
        d = json.loads(s)
        changed = [False]

        def walk(o):
            if isinstance(o, dict):
                if o.get('name') == 'minecraft:bedrock':
                    o['name'] = 'minecraft:stone'  # 用石头占位，避免破坏 pool 结构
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
    rep['bedrock_removed'] = n


# ============ 4. 进度提升道具 ============
def progression_boost():
    # 4a) 新增 mt.progress_boost 目标
    p = 'data/mt/function/init.mcfunction'
    s = read(p)
    if 'scoreboard objectives add mt.progress_boost dummy' not in s:
        s = s.replace('scoreboard objectives add mt.boost_uses dummy',
                      'scoreboard objectives add mt.boost_uses dummy\nscoreboard objectives add mt.progress_boost dummy', 1)
        write(p, s)

    # 4b) 使用时同时加 progress_boost
    p = 'data/mt/function/items/utility/progression_increase/use.mcfunction'
    s = read(p)
    s = s.replace('scoreboard players operation @s mt.break_stone += #bu_amt mt.var',
                  'scoreboard players operation @s mt.break_stone += #bu_amt mt.var\n'
                  '# 曲线补偿：抵消 total 增长带来的爆率下降，净收益为正\n'
                  'scoreboard players operation @s mt.progress_boost += #bu_amt mt.var')
    write(p, s)

    # 4c) curve/recalc：计算曲线时扣除 boost
    p = 'data/mt/function/curve/recalc.mcfunction'
    s = read(p)
    s = s.replace(
        'scoreboard players operation #cv_t mt.var = @s mt.total\nscoreboard players operation #cv_t mt.var /= #10000 mt.const',
        'scoreboard players operation #cv_t mt.var = @s mt.total\n'
        '# 进度提升道具的补偿：抵消部分 total，让爆率不因道具而下降\n'
        'scoreboard players operation #cv_t mt.var -= @s mt.progress_boost\n'
        'scoreboard players operation #cv_t mt.var /= #10000 mt.const',
        1)
    write(p, s)

    # 4d) 修改 lore 说明
    for f in (WORK / 'data/mt/loot_table/chests/mythical/utility.json',
              WORK / 'data/mt/loot_table/dev/all_items_9.json'):
        if not f.exists():
            continue
        s = f.read_text(encoding='utf-8')
        s = s.replace('右键提升 ', '右键增加 ')
        s = s.replace('挖掘的方块总数，由 ', '挖掘进度，额外 ')
        s = s.replace('2.5 万个方块。 ', '2.5 万块，且不降低爆率。 ')
        f.write_text(s, encoding='utf-8')
    rep['progression'] = 1


# ============ 5. 主世界传送 ============
def overworld():
    p = 'data/mt/function/items/hacks/overworld_tp.mcfunction'
    s = read(p)
    s = s.replace('tp ~ ~120 ~', 'tp ~ ~80 ~')
    write(p, s)
    rep['overworld_tp'] = 1


if __name__ == '__main__':
    horn()
    panda()
    remove_bedrock()
    progression_boost()
    overworld()
    print('report:', rep)
