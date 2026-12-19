#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7：
1) 彻底删除灵魂打火石（用户要求删除，不是修复）
2) "传说生成"金镐子：绕过每日上限，强制生成传奇宝箱
"""
from pathlib import Path
import shutil

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
rep = {}


def write(rel, s):
    p = WORK / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


# ============ 1. 删除灵魂打火石 ============
def delete_soul_flint():
    targets = [
        'data/mt/advancement/display_advancements/deep_dark/soul_flint.json',
        'data/mt/advancement/items/utility/soul_flint_and_steel.json',
        'data/mt/function/items/utility/soul_flint/use.mcfunction',
    ]
    removed = []
    for rel in targets:
        p = WORK / rel
        if p.exists():
            p.unlink()
            removed.append(rel)
    # 空目录清理
    d = WORK / 'data/mt/function/items/utility/soul_flint'
    if d.exists() and not any(d.iterdir()):
        d.rmdir()
    rep['soul_flint_removed'] = removed
    # 删除 loot_table 中含 soul_flint_and_steel 的条目
    n = 0
    import json
    for f in (WORK / 'data/mt/loot_table').rglob('*.json'):
        s = f.read_text(encoding='utf-8')
        if 'soul_flint' not in s:
            continue
        try:
            d = json.loads(s)
        except Exception:
            continue
        changed = False
        for pool in d.get('pools', []):
            entries = pool.get('entries', [])
            new = [e for e in entries if 'soul_flint' not in json.dumps(e, ensure_ascii=False)]
            if len(new) != len(entries):
                pool['entries'] = new
                changed = True
        if changed:
            f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
            n += 1
    rep['soul_flint_loot_cleaned'] = n


# ============ 2. 传说生成金镐子强制宝箱 ============
def legendary_spawn_force():
    # spawn.mcfunction：给玩家打强制标签，延迟 reset 到 40t（等宝箱生成）
    write('data/mt/function/items/utility/tier_spawn/legendary/spawn.mcfunction', '''# 传说生成金镐子：强制传说宝箱，绕过每日上限
advancement revoke @s only mt:items/utility/legendary_spawn
tag @s add mt.force_legendary
scoreboard players set @s mt.legendary_chance 99999999
# 延迟 40 tick 清除（宝箱生成后）
schedule function mt:items/utility/tier_spawn/legendary/reset 40t append
''')

    # reset：恢复概率 + 清除标签
    write('data/mt/function/items/utility/tier_spawn/legendary/reset.mcfunction', '''# 恢复传说概率并清除强制标签
execute store result score @a[scores={mt.legendary_chance=99999999..}] mt.legendary_chance run scoreboard players get #chance_legendary mt.var
tag @a remove mt.force_legendary
''')

    # check_downgrade：有强制标签时跳过降级
    p = WORK / 'data/mt/function/gacha/cap/check_downgrade.mcfunction'
    s = p.read_text(encoding='utf-8')
    s = s.replace(
        'execute if score @s mt.day_high >= @s mt.cap_high run function mt:gacha/cap/downgrade_one',
        'execute if score @s mt.day_high >= @s mt.cap_high unless entity @s[tag=mt.force_legendary] run function mt:gacha/cap/downgrade_one')
    p.write_text(s, encoding='utf-8')

    # handler：宝箱生成后若带强制标签，强制把 tier 设为 legendary（兜底）
    p = WORK / 'data/mt/function/treasure/spawn.mcfunction'
    s = p.read_text(encoding='utf-8')
    if 'force_legendary' not in s:
        # 在 macro  summon 之前插入 tier 改写（用 @p 判定）
        s = ('# 传说生成金镐子：强制 tier=legendary\n'
             'execute as @p[distance=..5,tag=mt.force_legendary] run data modify storage mt:treasure data.tier set value "legendary"\n' + s)
        p.write_text(s, encoding='utf-8')
    rep['legendary_spawn'] = 1


if __name__ == '__main__':
    delete_soul_flint()
    legendary_spawn_force()
    print('report:', rep)
