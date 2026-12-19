#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8：真·原版刷怪笼限速 + 最大数量上限。
每 100 tick（5秒）扫描每个玩家附近 3x3x3 的刷怪笼：
- MinSpawnDelay=200, MaxSpawnDelay=400（10~20秒）
- SpawnCount=1, MaxNearbyEntities=6（附近超过6只停止刷）
"""
from pathlib import Path

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')


def write(rel, s):
    p = WORK / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


# 主函数：每玩家扫描 3x3x3（27 个位置）
lines = ['# 刷怪笼限速：扫描玩家附近刷怪笼（每 5 秒由 tick 调用）']
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        for dz in (-1, 0, 1):
            lines.append(f'execute if block ~{dx} ~{dy} ~{dz} minecraft:spawner run data modify block ~{dx} ~{dy} ~{dz} block_entity_data.MinSpawnDelay set value 200')
            lines.append(f'execute if block ~{dx} ~{dy} ~{dz} minecraft:spawner run data modify block ~{dx} ~{dy} ~{dz} block_entity_data.MaxSpawnDelay set value 400')
            lines.append(f'execute if block ~{dx} ~{dy} ~{dz} minecraft:spawner run data modify block ~{dx} ~{dy} ~{dz} block_entity_data.SpawnCount set value 1')
            lines.append(f'execute if block ~{dx} ~{dy} ~{dz} minecraft:spawner run data modify block ~{dx} ~{dy} ~{dz} block_entity_data.MaxNearbyEntities set value 6')
write('data/mt/function/items/utility/spawner_limit.mcfunction', '\n'.join(lines) + '\n')

# 挂到 tick
p = WORK / 'data/mt/function/tick.mcfunction'
s = p.read_text(encoding='utf-8')
if 'spawner_limit' not in s:
    s = s.rstrip() + '''

# 刷怪笼限速（每 5 秒扫描玩家附近）
scoreboard players add #spawner_tick mt.var 1
execute if score #spawner_tick mt.var matches 100.. run execute as @a at @s run function mt:items/utility/spawner_limit
execute if score #spawner_tick mt.var matches 100.. run scoreboard players set #spawner_tick mt.var 0
'''
    p.write_text(s, encoding='utf-8')

print('spawner limit installed, lines:', len(lines))
