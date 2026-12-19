#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""矿山宝藏 v3 平衡改造（在 v4_work 上执行，幂等）。

1) 护符持续时长: 传说180 / 史诗120 / 稀有160 / 普通200 秒
2) 每日上限只作用于"神话"档（史诗及以下不设上限）
   老玩家 9 / 中 6 / 新 3；神话超限仅降为传说（不再连降到史诗）
3) 护符重置与上限重置统一改用"服务器在线时间"（全局 tick 计数器），
   不再用玩家个人 play_time，保证所有玩家同一时刻重置
4) 排行榜改为在线 + 离线玩家统一排名，名单与分数持久化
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


# ============ 1. 护符时长 ============
def charm_durations():
    durations = {'common': 200, 'rare': 160, 'epic': 120, 'legendary': 180}
    n = 0
    for charm, sec in durations.items():
        rel = f'data/mt/function/gacha/charm/{charm}_apply.mcfunction'
        s = read(rel)
        s2, k = re.subn(r'(scoreboard players add @s mt\.luck )\d+',
                        lambda m: m.group(1) + str(sec), s)
        if s2 != s:
            write(rel, s2)
            n += k
    rep['charm_durations'] = n


# ============ 2. objectives + 全局日常量 ============
def objectives():
    s = read('data/mt/function/init.mcfunction')
    added = []
    for line in ['scoreboard objectives add mt.srv_tick dummy']:
        if line not in s:
            added.append(line)
    if added:
        anchor = 'scoreboard objectives add mt.curve_p dummy'
        s = s.replace(anchor, anchor + '\n' + '\n'.join(added), 1) if anchor in s \
            else '\n'.join(added) + '\n' + s
        write('data/mt/function/init.mcfunction', s)
    rep['objectives'] = len(added)


# ============ 3. 神话上限（服务器全局日） ============
def myth_cap():
    functions = {
        'calc': '''# 神话宝箱每日上限（史诗及以下不设上限）
# 老玩家 9 / 中 6 / 新 3；非酋补偿 +3，欧皇收紧 -2
scoreboard players set @s mt.cap_high 6
execute if score @s mt.stage matches 0 run scoreboard players set @s mt.cap_high 3
execute if score @s mt.stage matches 2 run scoreboard players set @s mt.cap_high 9

scoreboard players set #cap_soft mt.var 8
execute if score @s mt.stage matches 0 run scoreboard players set #cap_soft mt.var 6
execute if score @s mt.stage matches 2 run scoreboard players set #cap_soft mt.var 10

scoreboard players set @s mt.luck_state 0
execute if score @s mt.vacuum matches 1.. run scoreboard players set @s mt.luck_state 1
execute if score @s mt.pity_high >= #cap_soft mt.var run scoreboard players set @s mt.luck_state -1

execute if score @s mt.luck_state matches -1 run scoreboard players add @s mt.cap_high 3
execute if score @s mt.luck_state matches 1 run scoreboard players remove @s mt.cap_high 2
execute if score @s mt.cap_high matches ..0 run scoreboard players set @s mt.cap_high 1
''',
        'check_downgrade': '''# 神话上限检查：仅神话档受限，史诗及以下不设上限
function mt:gacha/cap/calc
execute if score @s mt.day_mythical >= @s mt.cap_high run function mt:gacha/cap/downgrade_one
execute if data storage mt:treasure data{tier:"mythical"} run scoreboard players add @s mt.day_mythical 1
''',
        'downgrade_one': '''# 神话超限 -> 传说（单次降级，史诗不参与上限）
# 同步替换皮肤/动画/生成时长，使视觉与 tier 一致
data modify storage mt:gacha tmp.tier set from storage mt:treasure data.tier
execute if data storage mt:gacha tmp{tier:"mythical"} run function mt:gacha/cap/to_legendary
data remove storage mt:gacha tmp.tier
''',
        'reset': '''# 上限每日重置 — 基准为服务器在线时间（全局 tick），非玩家在线时长
scoreboard players operation #dc_day mt.var = #srv_day mt.var
execute if score #srv_day mt.var > @s mt.day_reset run function mt:gacha/cap/reset_player
''',
        'reset_player': '''# 神话每日计数重置
scoreboard players operation @s mt.day_reset = #srv_day mt.var
scoreboard players set @s mt.day_mythical 0
scoreboard players set @s mt.day_legendary 0
scoreboard players set @s mt.day_epic 0
scoreboard players set @s mt.day_total_high 0
''',
    }
    for name, body in functions.items():
        write(f'data/mt/function/gacha/cap/{name}.mcfunction', body)

    # 神话->传说：tier + 皮肤 + 动画 + 生成时长 全套同步
    write('data/mt/function/gacha/cap/to_legendary.mcfunction', '''# 神话降级为传说：同步视觉皮肤
data modify storage mt:treasure data.tier set value "legendary"
data modify storage mt:treasure data.skin set from storage mt:legend_skin value
data modify storage mt:treasure data.animation set from storage mt:legend_skin anim
data modify storage mt:treasure data.spawn_duration set from storage mt:legend_skin duration
''')

    # 在 init 写入传说视觉常量（幂等）
    s = read('data/mt/function/init.mcfunction')
    legendary_skin = ('eyJ0ZXh0dXJlcyI6eyJTS0lOIjp7InVybCI6Imh0dHA6Ly90ZXh0dXJlcy5taW5lY3JhZnQubmV0L3RleHR1cmUv'
                      'MTkyZTBjYzMyZDg5ODIyMTJiMzVmNDBkOWVhNTNmNzRiNmJmYTdiZGQyMjNmNzViMGMzMjg2MGFmNzM1ZjNkNyJ9fX0=')
    consts = [
        f'data modify storage mt:legend_skin value set value "{legendary_skin}"',
        'data modify storage mt:legend_skin anim set value 30',
        'data modify storage mt:legend_skin duration set value 26',
    ]
    added = [c for c in consts if c not in s]
    if added:
        s = '\n'.join(added) + '\n' + s
        write('data/mt/function/init.mcfunction', s)

    # 护符重置
    write('data/mt/function/gacha/charm/reset.mcfunction', '''# 护符次数每日重置 — 基准为服务器在线时间（全局 tick）
scoreboard players operation #cd_day mt.var = #srv_day mt.var
execute if score #srv_day mt.var > @s mt.charm_day run function mt:gacha/charm/reset_player
''')
    crp = read('data/mt/function/gacha/charm/reset_player.mcfunction')
    if 'mt.charm_day' not in crp:
        crp = crp.rstrip() + '\nscoreboard players operation @s mt.charm_day = #srv_day mt.var\n'
        write('data/mt/function/gacha/charm/reset_player.mcfunction', crp)

    p = 'data/mt/function/gacha/pity/init_player.mcfunction'
    s = read(p)
    if 'mt.charm_day' not in s:
        s = s.rstrip() + '\nscoreboard players set @s mt.charm_day 0\n'
        write(p, s)
    rep['myth_cap'] = 7


# ============ 4. 服务器全局 tick ============
def srv_tick_hook():
    p = 'data/mt/function/tick.mcfunction'
    s = read(p)
    if 'scoreboard players add #srv_tick mt.srv_tick 1' not in s:
        s = s.rstrip() + '''

# 服务器在线时间（全局 tick，所有玩家共享，跨重启保留）
scoreboard players add #srv_tick mt.srv_tick 1
scoreboard players operation #srv_day mt.var = #srv_tick mt.srv_tick
scoreboard players operation #srv_day mt.var /= #1728000 mt.const
'''
        write(p, s)
    rep['srv_tick_hook'] = 1


# ============ 5. 全体玩家持久化排行榜 ============
def leaderboard():
    # 注册玩家（进服触发），去重 + 确保分数条目存在
    write('data/mt/function/stats/board/register.mcfunction', '''# 注册进持久排行榜名单（去重）+ 初始化分数条目
$execute if data storage mt:board roster[{name:"$(currentName)"}] run return 0
$data modify storage mt:board roster append value {name:"$(currentName)"}
$scoreboard players add $(currentName) mt.mined_total 0
''')

    # ---------- Top10 ----------
    write('data/mt/function/stats/board/show.mcfunction', '''# 全体玩家（在线+离线）持久化排行榜 Top 10
# 名单存 storage mt:board（持久化）；分数取 scoreboard（离线玩家分数保留）
data modify storage mt:board work set from storage mt:board roster
scoreboard players set #rank mt.var 0
tellraw @s ["",{"text":"\\u25c6 \\u77ff\\u5c71\\u5b9d\\u85cf \\u5168\\u4f53\\u6392\\u884c\\u699c \\u25c6","bold":true,"color":"#F6C547"},{"text":"\\n","color":"dark_gray"},{"text":"\\uff08\\u5728\\u7ebf + \\u79bb\\u7ebf\\uff0c\\u6570\\u636e\\u6301\\u4e45\\u5316\\uff09","color":"gray","italic":true}]
function mt:stats/board/rank_pick
''')

    write('data/mt/function/stats/board/rank_pick.mcfunction', '''# 选择排序：每轮取当前最高分
execute if score #rank mt.var matches 10.. run return 0
scoreboard players set #bmax mt.var -1
data remove storage mt:board best
scoreboard players set #bi mt.var 0
data modify storage mt:board cur_idx set value {idx:0}
function mt:stats/board/rank_scan with storage mt:board cur_idx
execute if data storage mt:board best run function mt:stats/board/rank_emit_prepare
scoreboard players add #rank mt.var 1
function mt:stats/board/rank_pick
''')

    write('data/mt/function/stats/board/rank_scan.mcfunction', '''# 遍历 work，逐条交给 rank_scan_one
$execute unless data storage mt:board work[$(idx)].name run return 0
$data modify storage mt:board slot.name set from storage mt:board work[$(idx)].name
function mt:stats/board/rank_scan_one with storage mt:board slot
$scoreboard players add #bi mt.var 1
$execute store result storage mt:board cur_idx.idx int 1 run scoreboard players get #bi mt.var
$function mt:stats/board/rank_scan with storage mt:board cur_idx
''')

    write('data/mt/function/stats/board/rank_scan_one.mcfunction', '''$execute store result score #bs mt.var run scoreboard players get $(name) mt.mined_total
execute if score #bs mt.var > #bmax mt.var run function mt:stats/board/rank_take with storage mt:board slot
''')

    write('data/mt/function/stats/board/rank_take.mcfunction', '''scoreboard players operation #bmax mt.var = #bs mt.var
$data modify storage mt:board best set value {name:"$(name)"}
''')

    write('data/mt/function/stats/board/rank_emit_prepare.mcfunction', '''execute store result storage mt:board best.score int 1 run scoreboard players get #bmax mt.var
execute store result storage mt:board best.rank int 1 run scoreboard players get #rank mt.var
function mt:stats/board/rank_emit with storage mt:board best
function mt:stats/board/rank_remove with storage mt:board best
''')

    write('data/mt/function/stats/board/rank_emit.mcfunction', '''$tellraw @s ["",{"text":"$(rank). ","color":"#F6C547","bold":true},{"text":"$(name)","color":"white"},{"text":"   ","color":"dark_gray"},{"text":"$(score)","color":"gray"}]
''')

    write('data/mt/function/stats/board/rank_remove.mcfunction', '''$data remove storage mt:board work[{name:"$(name)"}]
''')

    # ---------- 各品质榜首 ----------
    write('data/mt/function/stats/board/bests.mcfunction', '''# 各品质榜首（全体玩家）
function mt:stats/board/best_one with storage mt:board cfg_common
function mt:stats/board/best_one with storage mt:board cfg_rare
function mt:stats/board/best_one with storage mt:board cfg_epic
function mt:stats/board/best_one with storage mt:board cfg_legendary
function mt:stats/board/best_one with storage mt:board cfg_mythical
''')

    write('data/mt/function/stats/board/best_one.mcfunction', '''# 按 cfg.obj 找该品质榜首（宏变量 obj/label/color）
data modify storage mt:board work set from storage mt:board roster
scoreboard players set #bmax mt.var -1
data remove storage mt:board bestp
scoreboard players set #bi mt.var 0
$data modify storage mt:board slot.obj set value "$(obj)"
data modify storage mt:board cur_idx set value {idx:0}
function mt:stats/board/best_scan with storage mt:board cur_idx
execute if data storage mt:board bestp run function mt:stats/board/best_emit_prepare with storage mt:board cfg
''')

    write('data/mt/function/stats/board/best_scan.mcfunction', '''$execute unless data storage mt:board work[$(idx)].name run return 0
$data modify storage mt:board slot.name set from storage mt:board work[$(idx)].name
function mt:stats/board/best_scan_one with storage mt:board slot
$scoreboard players add #bi mt.var 1
$execute store result storage mt:board cur_idx.idx int 1 run scoreboard players get #bi mt.var
$function mt:stats/board/best_scan with storage mt:board cur_idx
''')

    write('data/mt/function/stats/board/best_scan_one.mcfunction', '''$execute store result score #bs mt.var run scoreboard players get $(name) $(obj)
execute if score #bs mt.var > #bmax mt.var run function mt:stats/board/best_take with storage mt:board slot
''')

    write('data/mt/function/stats/board/best_take.mcfunction', '''scoreboard players operation #bmax mt.var = #bs mt.var
$data modify storage mt:board bestp set value {name:"$(name)"}
''')

    write('data/mt/function/stats/board/best_emit_prepare.mcfunction', '''# 合并 cfg(obj/label/color) 与 bestp(name) 到 out，再输出
# 本文件为宏函数：$(obj) 由 with storage mt:board cfg 传入
data modify storage mt:board out merge from storage mt:board cfg
$data modify storage mt:board out merge from storage mt:board bestp
$execute store result storage mt:board out.score int 1 run scoreboard players get #bmax mt.var
$execute store result storage mt:board out.self int 1 run scoreboard players get @s $(obj)
$function mt:stats/board/best_emit with storage mt:board out
''')

    write('data/mt/function/stats/board/best_emit.mcfunction', '''$tellraw @s ["",{"text":"\\u26cf ","bold":true,"color":"$(color)"},{"text":"$(label): ","color":"$(color)"},{"text":"$(self)","color":"#DDF0EE"},{"text":"         ","color":"dark_gray"},{"text":"[\\u699c\\u9996] ","color":"dark_gray"},{"text":"$(name)","color":"gray"},{"text":"(","color":"dark_gray"},{"text":"$(score)","color":"gray"},{"text":")","color":"dark_gray"}]
''')

    # cfg 初始化写进 init（放最前面，保证 reload 时先有 cfg）
    s = read('data/mt/function/init.mcfunction')
    cfgs = [
        ('cfg_common', 'mt.common_count', '普通宝藏', '#987316'),
        ('cfg_rare', 'mt.rare_count', '稀有宝藏', '#45E6E8'),
        ('cfg_epic', 'mt.epic_count', '史诗宝藏', 'dark_red'),
        ('cfg_legendary', 'mt.legendary_count', '传说宝藏', 'gold'),
        ('cfg_mythical', 'mt.mythical_count', '神话宝藏', '#8c0691'),
    ]
    added = []
    for name, obj, label, color in cfgs:
        line = (f'data modify storage mt:board {name} set value '
                f'{{obj:"{obj}",label:"{label}",color:"{color}"}}')
        if line not in s:
            added.append(line)
    if added:
        s = '\n'.join(added) + '\n' + s
        write('data/mt/function/init.mcfunction', s)
    rep['leaderboard'] = 13 + len(added)


# ============ 6. hooks ============
def hooks():
    # 进服注册：在 player_load 末尾用当前玩家名写入名单
    # register 需要 $(currentName) 宏变量，来源 mt:name currentName
    # 但 player_load 阶段 currentName 尚未取到，故先取名字再注册
    reg_name = '''# 取当前玩家名并注册到排行榜名单
summon item_display ~ ~ ~ {UUID:[I;0,0,0,9],view_range:0f,width:0f,height:0f,item:{id:"minecraft:player_head",count:1}}
item modify entity 0-0-0-0-9 container.0 {type:fill_player_head,entity:this}
data modify storage mt:name currentName set from entity 0-0-0-0-9 item.components.minecraft:profile.name
kill 0-0-0-0-9
function mt:stats/board/register with storage mt:name
'''
    write('data/mt/function/stats/board/register_name.mcfunction', reg_name)

    p = 'data/mt/function/player_load.mcfunction'
    s = read(p)
    if 'mt:stats/board/register_name' not in s:
        s = s.rstrip() + '\nfunction mt:stats/board/register_name\n'
        write(p, s)

    # stats 主函数：删除原内联榜首 if/unless 行，改为调用 bests；替换排行榜入口
    p = 'data/mt/function/stats.mcfunction'
    lines = read(p).splitlines()
    out = []
    skipped = 0
    for ln in lines:
        if 'tag=mt.best_' in ln and ln.strip().startswith(('execute if', 'execute unless')):
            skipped += 1
            continue
        if 'function mt:stats/rank_simple' in ln:
            out.append('function mt:stats/board/bests')
            continue
        if 'function mt:stats/leaderboard' in ln:
            out.append('function mt:stats/board/show')
            continue
        ln = ln.replace('（仅统计当前在线玩家）', '（全体玩家：在线 + 离线）')
        out.append(ln)
    write(p, '\n'.join(out) + '\n')
    rep['hooks'] = {'inline_best_lines_removed': skipped}


if __name__ == '__main__':
    charm_durations()
    objectives()
    myth_cap()
    srv_tick_hook()
    leaderboard()
    hooks()
    print('report:', rep)
