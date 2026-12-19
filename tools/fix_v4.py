#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4 修复：
1) 排行榜为空：init 初始化 roster；stats 旧标题（Unicode 转义）替换
2) 每日上限：神话 + 传说两档都受限，史诗不限
3) 护符时长：按稀有度梯度 普通60/稀有100/史诗140/传说180
4) 开发者指令：去掉 tag 授权，改 /function mt:dev/give（OP 原生权限）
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


# ============ 1. 排行榜修复 ============
def leaderboard_fix():
    # 1a) init 初始化 roster（幂等）
    s = read('data/mt/function/init.mcfunction')
    init_line = 'execute unless data storage mt:board roster run data modify storage mt:board roster set value []'
    bad_line = 'data modify storage mt:board roster set value []'
    lines = s.splitlines()
    out = []
    for ln in lines:
        if ln.strip() == bad_line:
            continue  # 删除无条件的旧行
        out.append(ln)
    s = '\n'.join(out)
    if init_line not in s:
        s = init_line + '\n' + s
        write('data/mt/function/init.mcfunction', s)
        rep['roster_init'] = 1

    # 1b) stats 旧标题行删除（show 函数自带新标题，避免重复且旧文案错误）
    p = 'data/mt/function/stats.mcfunction'
    s = read(p)
    lines = s.splitlines()
    out = []
    removed = 0
    for ln in lines:
        # 旧标题行含 "Top 10" 且是 tellraw 标题；直接删除整行
        if ln.strip().startswith('tellraw') and 'Top 10' in ln:
            removed += 1
            continue
        out.append(ln)
    write(p, '\n'.join(out) + '\n')
    rep['stats_title_fixed'] = removed

    # 1d) register 增加 roster 兜底初始化（防止 storage 被清空）
    p = 'data/mt/function/stats/board/register.mcfunction'
    s = read(p)
    if 'execute unless data storage mt:board roster' not in s:
        s = ('execute unless data storage mt:board roster run data modify storage mt:board roster set value []\n'
             + s)
        write(p, s)
        rep['register_fallback'] = 1


# ============ 2. 每日上限：神话+传说 ============
def cap_fix():
    # calc：上限口径改为神话+传说，档位说明更新
    p = 'data/mt/function/gacha/cap/calc.mcfunction'
    s = read(p)
    s = s.replace('# 神话宝箱每日上限（史诗及以下不设上限）',
                  '# 神话+传说宝箱每日上限（史诗及以下不设上限）')
    write(p, s)

    check = '''# 神话+传说上限检查：仅神话与传说档受限，史诗及以下不设上限
function mt:gacha/cap/calc

# 神话+传说合计已达上限 -> 降一档（神话->传说, 传说->史诗）
execute if score @s mt.day_high >= @s mt.cap_high run function mt:gacha/cap/downgrade_one

# 统计神话与传说（史诗不计入）
execute if data storage mt:treasure data{tier:"mythical"} run scoreboard players add @s mt.day_high 1
execute if data storage mt:treasure data{tier:"legendary"} run scoreboard players add @s mt.day_high 1
'''
    write('data/mt/function/gacha/cap/check_downgrade.mcfunction', check)

    # downgrade_one：神话->传说（换皮肤），传说->史诗（换皮肤）
    write('data/mt/function/gacha/cap/downgrade_one.mcfunction', '''# 神话+传说超限 -> 单次降级
data modify storage mt:gacha tmp.tier set from storage mt:treasure data.tier
execute if data storage mt:gacha tmp{tier:"mythical"} run function mt:gacha/cap/to_legendary
execute if data storage mt:gacha tmp{tier:"legendary"} run function mt:gacha/cap/to_epic
data remove storage mt:gacha tmp.tier
''')

    # to_epic：传说降级为史诗，同步史诗皮肤
    epic_skin = ('eyJ0ZXh0dXJlcyI6eyJTS0lOIjp7InVybCI6Imh0dHA6Ly90ZXh0dXJlcy5taW5lY3JhZnQubmV0L3RleHR1cmUv'
                 'MmM2MjMzZDU3Yzk1ZTg1ZTExZDRkYmRjOGJhODIxMjUyZDE0ZDViZmFmY2NkNGViZmE2YWMyNzA3OWFiMzVmNyJ9fX0=')
    write('data/mt/function/gacha/cap/to_epic.mcfunction', '''# 传说降级为史诗：同步视觉皮肤
data modify storage mt:treasure data.tier set value "epic"
data modify storage mt:treasure data.skin set from storage mt:legend_skin epic
data modify storage mt:treasure data.animation set from storage mt:legend_skin epic_anim
data modify storage mt:treasure data.spawn_duration set from storage mt:legend_skin epic_duration
''')

    # init 加史诗皮肤常量
    s = read('data/mt/function/init.mcfunction')
    consts = [
        f'data modify storage mt:legend_skin epic set value "{epic_skin}"',
        'data modify storage mt:legend_skin epic_anim set value 30',
        'data modify storage mt:legend_skin epic_duration set value 26',
    ]
    added = [c for c in consts if c not in s]
    if added:
        s = '\n'.join(added) + '\n' + s
        write('data/mt/function/init.mcfunction', s)
        rep['epic_skin'] = len(added)

    # init 增加 day_high 目标
    s = read('data/mt/function/init.mcfunction')
    if 'scoreboard objectives add mt.day_high dummy' not in s:
        s = s.replace('scoreboard objectives add mt.day_mythical dummy',
                      'scoreboard objectives add mt.day_mythical dummy\nscoreboard objectives add mt.day_high dummy', 1)
        write('data/mt/function/init.mcfunction', s)

    # reset_player 增加 day_high
    p = 'data/mt/function/gacha/cap/reset_player.mcfunction'
    s = read(p)
    if 'mt.day_high' not in s:
        s = s.replace('scoreboard players set @s mt.day_mythical 0',
                      'scoreboard players set @s mt.day_high 0\nscoreboard players set @s mt.day_mythical 0')
        write(p, s)
    rep['cap'] = 1


# ============ 3. 护符时长梯度 ============
def charm_fix():
    durations = {'common': 60, 'rare': 100, 'epic': 140, 'legendary': 180}
    n = 0
    for charm, sec in durations.items():
        p = f'data/mt/function/gacha/charm/{charm}_apply.mcfunction'
        s = read(p)
        s2, k = re.subn(r'(scoreboard players add @s mt\.luck )\d+',
                        lambda m: m.group(1) + str(sec), s)
        if s2 != s:
            write(p, s2)
            n += k
    rep['charm_durations'] = n


# ============ 4. 开发者指令 ============
def dev_fix():
    # handler 去掉 tag 授权，直接执行
    write('data/mt/function/dev/handler.mcfunction', '''# 开发者测试指令 handler（/function mt:dev/give 需 OP；trigger 为兼容入口）
function mt:dev/give
scoreboard players set @s mt_dev_test 0
''')

    # 在 give 里把箱子生成位置提到头顶（已是 ~2..~18，保持）
    # 增加一条显示指令提示
    p = 'data/mt/function/dev/give.mcfunction'
    s = read(p)
    if 'function mt:dev/give' not in s:
        s = s.replace('title @s actionbar {"color":"aqua","text":"正在生成测试宝箱..."}',
                      'title @s actionbar {"color":"aqua","text":"正在生成测试宝箱..."}\n'
                      'title @s actionbar {"color":"aqua","text":"/function mt:dev/give （需OP）"}')
        write(p, s)
    rep['dev'] = 1


if __name__ == '__main__':
    leaderboard_fix()
    cap_fix()
    charm_fix()
    dev_fix()
    print('report:', rep)
