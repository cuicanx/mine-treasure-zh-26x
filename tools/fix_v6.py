#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6 综合修复（已确认项）：
1) 全量未翻译英文（Ability/Hint/When in Main Hand/说明书章节）
2) 统计面板：榜首移到标题下、删冗余文字、排名从1开始
3) 灵魂打火石恢复功能
4) 主世界传送降低高度避免误触成就
5) 熊猫作弊器视觉改为熊猫头
"""
from pathlib import Path
import re

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
rep = {}


def read(rel):
    return (WORK / rel).read_text(encoding='utf-8')


def write(rel, s):
    p = WORK / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


# ============ 1. 全量英文翻译 ============
def translations():
    ui = [
        ('Hint: use this on a spawner.', '提示：将其用在刷怪笼上。'),
        ('When in Main Hand / Off Hand:', '主手或副手持有时：'),
        ('When in Main Hand:', '主手持有时：'),
        ('Ability:', '能力：'),
        ('note: Dying/Drinking Milk', '注意：死亡或饮用牛奶'),
    ]
    n = 0
    for f in (WORK / 'data/mt').rglob('*.json'):
        s = f.read_text(encoding='utf-8')
        s2 = s
        for en, zh in ui:
            s2 = s2.replace(en, zh)
        if s2 != s:
            f.write_text(s2, encoding='utf-8')
            n += 1
    rep['ui_translations'] = n

    book = {
        'Introduction:': '简介：', 'Page: 2': '第 2 页',
        'Treasure-types:': '宝藏类型：', 'Page: 3-7': '第 3 至 7 页',
        'Biome-specific:': '群系专属：', 'Page: 8-14': '第 8 至 14 页',
        'Stone-types:': '石头类型：', 'Page: 15-17': '第 15 至 17 页',
        'Loot Progression:': '战利品进阶：', 'Page: 18': '第 18 页',
        'Custom Items:': '自定义物品：', 'Page: 19-21': '第 19 至 21 页',
        'Common Treasure:': '普通宝藏：', 'Rare Treasure:': '稀有宝藏：',
        'Epic Treasure:': '史诗宝藏：', 'Legendary Treasure:': '传说宝藏：',
        'Mythical Treasure:': '神话宝藏：', 'Treasure Spawn Rates:': '宝藏生成概率：',
        'Default biomes:': '默认群系：', 'Ocean biomes:': '海洋群系：',
        'Mountain biomes:': '山地群系：', 'Ice biomes:': '冰原群系：',
        'Badlands biomes:': '恶地群系：', 'Mushroom F. biome': '蘑菇岛群系',
        'Swamp biomes:': '沼泽群系：', 'Taiga biomes:': '针叶林群系：',
        'Desert biome': '沙漠群系', 'Savanna biomes:': '热带草原群系：',
        'Jungle biomes:': '丛林群系：', 'Flower biomes:': '花海群系：',
        'Wind Biomes:': '风之地群系：', 'Tips and Tricks:': '技巧与提示：',
        'Common: 1.000%\\nRare: 0.250%\\nEpic: 0.032%\\nLegendary: 0.016%\\nMythical: 0.004%':
            '普通: 1.000%\\n稀有: 0.250%\\n史诗: 0.032%\\n传说: 0.016%\\n神话: 0.004%',
        'Stone-types are extremely important in Mine Treasure. They have different treasure spawn rates.':
            '石头类型在矿山宝藏中极为重要，不同石头有不同的宝藏生成概率。',
    }
    bn = 0
    for f in (WORK / 'data/mt').rglob('*.json'):
        s = f.read_text(encoding='utf-8')
        s2 = s
        for en, zh in book.items():
            s2 = s2.replace(en, zh)
        if s2 != s:
            f.write_text(s2, encoding='utf-8')
            bn += 1
    rep['book_translations'] = bn


# ============ 2. 统计面板排版 ============
def stats_layout():
    p = 'data/mt/function/stats.mcfunction'
    lines = read(p).splitlines()
    bests_line = None
    out = []
    for ln in lines:
        if 'function mt:stats/board/bests' in ln:
            bests_line = ln
            continue
        # 删除旧的副标题 tellraw 整行（含"仅统计当前在线玩家"或"全体排行榜"）
        if 'Top 10' in ln and 'tellraw' in ln:
            continue
        if '\\u5728\\u7ebf + \\u79bb\\u7ebf' in ln:
            continue
        out.append(ln)
    if bests_line:
        # 插到带 ◆(\u25c6) 的统计标题 tellraw 行之后
        idx = next((i for i, l in enumerate(out) if '\\u25c6' in l and 'tellraw' in l), None)
        if idx is None:
            idx = next((i for i, l in enumerate(out) if '统计' in l and 'tellraw' in l), 0)
        out.insert(idx + 1, bests_line)
    write(p, '\n'.join(out) + '\n')
    rep['stats_layout'] = 1

    # 排名从 1 开始（pick_done 先取值后+1 导致显示 0）
    p = 'data/mt/function/stats/board/pick_done.mcfunction'
    s = read(p)
    s = s.replace(
        'execute store result storage mt:board best.rank int 1 run scoreboard players get #rank mt.var\nscoreboard players add #rank mt.var 1',
        'scoreboard players add #rank mt.var 1\nexecute store result storage mt:board best.rank int 1 run scoreboard players get #rank mt.var')
    write(p, s)
    rep['rank_start'] = 1

    # 删除 show 函数里的副标题
    p = 'data/mt/function/stats/board/show.mcfunction'
    s = read(p)
    lines = [l for l in s.splitlines() if '\\uff08\\u5728\\u7ebf' not in l]
    write(p, '\n'.join(lines) + '\n')
    rep['show_subtitle'] = 1


# ============ 3. 灵魂打火石 ============
def soul_flint():
    write('data/mt/function/items/utility/soul_flint/use.mcfunction', '''# 灵魂打火石：点燃灵魂火
advancement revoke @s only mt:items/utility/soul_flint_and_steel
execute at @s run setblock ~ ~ ~ minecraft:soul_fire replace
execute at @s run particle minecraft:soul_fire_flame ~ ~ ~ 0.5 0.5 0.5 0 20 force
playsound minecraft:item.flintandsteel.use master @s ~ ~ ~ 1 1
''')
    rep['soul_flint'] = 1


# ============ 4. 主世界传送：降低落点高度 ============
def overworld_tp():
    p = 'data/mt/function/items/hacks/overworld_tp.mcfunction'
    s = read(p)
    s = s.replace('tp ~ ~300 ~', 'tp ~ ~120 ~')
    write(p, s)
    rep['overworld_tp'] = 1


# ============ 5. 熊猫作弊器视觉 ============
def panda_head():
    p = 'data/mt/loot_table/hacks/panda.json'
    s = read(p)
    s = s.replace('"minecraft:item_model": "command_block"',
                  '"minecraft:item_model": "minecraft:player_head"')
    # 用熊猫脸纹理（Minecraft 熊猫头皮肤）
    skin = ('eyJ0ZXh0dXJlcyI6eyJTS0lOIjp7InVybCI6Imh0dHA6Ly90ZXh0dXJlcy5taW5lY3JhZnQubmV0L3RleHR1cmUv'
            'MzE5ZjUxZTUxZDFlZDhiZTNhZTQ5Y2FhNDc0NzMxNzhlOTJkYTVhZjM0NjZiNGVjYjE4MmRjMmU2MzA5N2E1N2JiIn19fQ==')
    s = s.replace('"minecraft:custom_data": {"spawn": "mt.panda_spawn"}',
                  '"minecraft:custom_data": {"spawn": "mt.panda_spawn"}, '
                  '"minecraft:profile": {"name":"Panda","properties":[{"name":"textures","value":"' + skin + '"}]}')
    write(p, s)
    rep['panda_head'] = 1


if __name__ == '__main__':
    translations()
    stats_layout()
    soul_flint()
    overworld_tp()
    panda_head()
    print('report:', rep)
