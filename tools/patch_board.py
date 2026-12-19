#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重写排行榜函数为最简宏模式：宏函数只做单条读取/输出，不相互调用。"""
from pathlib import Path

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
B = WORK / 'data/mt/function/stats/board'


def w(name, text):
    (B / (name + '.mcfunction')).write_text(text, encoding='utf-8')


# 注册（宏：读 currentName）
w('register', '''# 注册进持久名单（去重）+ 初始化分数
$execute if data storage mt:board roster[{name:"$(currentName)"}] run return 0
$data modify storage mt:board roster append value {name:"$(currentName)"}
$scoreboard players add $(currentName) mt.mined_total 0
''')

# 宏：读固定路径 slot.name 的 mined_total 到 #bs（单条，最简）
w('lookup_mined', '$execute store result score #bs mt.var run scoreboard players get $(name) mt.mined_total\n')
# 宏：读 slot.name 的指定 obj 分数
w('lookup_obj', '$execute store result score #bs mt.var run scoreboard players get $(name) $(obj)\n')
# 宏：输出一行 Top10
w('emit_rank', '$tellraw @s ["",{"text":"$(rank). ","color":"#F6C547","bold":true},{"text":"$(name)","color":"white"},{"text":"   ","color":"dark_gray"},{"text":"$(score)","color":"gray"}]\n')
# 宏：输出一行榜首
w('emit_best', '$tellraw @s ["",{"text":"\\u26cf ","bold":true,"color":"$(color)"},{"text":"$(label): ","color":"$(color)"},{"text":"$(self)","color":"#DDF0EE"},{"text":"         ","color":"dark_gray"},{"text":"[\\u699c\\u9996] ","color":"dark_gray"},{"text":"$(name)","color":"gray"},{"text":"(","color":"dark_gray"},{"text":"$(score)","color":"gray"},{"text":")","color":"dark_gray"}]\n')

# Top10 入口（非宏）
w('show', '''# 全体玩家（在线+离线）持久化排行榜 Top10
data modify storage mt:board work set from storage mt:board roster
scoreboard players set #rank mt.var 0
tellraw @s ["",{"text":"\\u25c6 \\u77ff\\u5c71\\u5b9d\\u85cf \\u5168\\u4f53\\u6392\\u884c\\u699c \\u25c6","bold":true,"color":"#F6C547"},{"text":"\\n","color":"dark_gray"},{"text":"\\uff08\\u5728\\u7ebf + \\u79bb\\u7ebf\\uff0c\\u6570\\u636e\\u6301\\u4e45\\u5316\\uff09","color":"gray","italic":true}]
function mt:stats/board/pick
''')

# pick：每轮从 work 找最大（非宏循环 + 宏 lookup）
w('pick', '''# 每轮选一个最高分
execute if score #rank mt.var matches 10.. run return 0
execute unless data storage mt:board work[0].name run return 0
scoreboard players set #bmax mt.var -1
data modify storage mt:board scan set from storage mt:board work
function mt:stats/board/scan
''')

# scan：逐条把 scan[0] 交给 lookup（非宏），移除后递归
w('scan', '''execute unless data storage mt:board scan[0].name run function mt:stats/board/pick_done
execute if data storage mt:board scan[0].name run function mt:stats/board/scan_one
''')

w('scan_one', '''# 非宏：把 scan[0].name 放入 best 候选，调用宏 lookup
data modify storage mt:board slot.name set from storage mt:board scan[0].name
function mt:stats/board/lookup_mined with storage mt:board slot
execute if score #bs mt.var > #bmax mt.var run function mt:stats/board/scan_take
data remove storage mt:board scan[0]
function mt:stats/board/scan
''')

w('scan_take', '''scoreboard players operation #bmax mt.var = #bs mt.var
data modify storage mt:board best set from storage mt:board slot
''')

w('pick_done', '''# 输出本轮最佳并移除，进入下一轮
execute unless data storage mt:board best run return 0
execute store result storage mt:board best.score int 1 run scoreboard players get #bmax mt.var
execute store result storage mt:board best.rank int 1 run scoreboard players get #rank mt.var
scoreboard players add #rank mt.var 1
function mt:stats/board/emit_rank with storage mt:board best
data modify storage mt:board rmname.name set from storage mt:board best.name
function mt:stats/board/remove_work with storage mt:board rmname
data remove storage mt:board best
function mt:stats/board/pick
''')

# 宏：从 work 移除指定名字
w('remove_work', '$data remove storage mt:board work[{name:"$(name)"}]\n')

# ---------- 榜首 ----------
w('bests', '''# 各品质榜首（全体）
function mt:stats/board/best_one with storage mt:board cfg_common
function mt:stats/board/best_one with storage mt:board cfg_rare
function mt:stats/board/best_one with storage mt:board cfg_epic
function mt:stats/board/best_one with storage mt:board cfg_legendary
function mt:stats/board/best_one with storage mt:board cfg_mythical
''')

# 宏 best_one：把 obj/label/color 写入 slot，随后非宏扫描
w('best_one', '''$data modify storage mt:board slot.obj set value "$(obj)"
$data modify storage mt:board slot.label set value "$(label)"
$data modify storage mt:board slot.color set value "$(color)"
function mt:stats/board/best_scan_start
''')

w('best_scan_start', '''data modify storage mt:board scan set from storage mt:board roster
scoreboard players set #bmax mt.var -1
data remove storage mt:board bestp
function mt:stats/board/best_scan
''')

w('best_scan', '''execute unless data storage mt:board scan[0].name run function mt:stats/board/best_done
execute if data storage mt:board scan[0].name run function mt:stats/board/best_scan_one
''')

w('best_scan_one', '''data modify storage mt:board slot.name set from storage mt:board scan[0].name
function mt:stats/board/lookup_obj with storage mt:board slot
execute if score #bs mt.var > #bmax mt.var run function mt:stats/board/best_take
data remove storage mt:board scan[0]
function mt:stats/board/best_scan
''')

w('best_take', '''scoreboard players operation #bmax mt.var = #bs mt.var
data modify storage mt:board bestp set from storage mt:board slot
''')

w('best_done', '''execute unless data storage mt:board bestp run return 0
data modify storage mt:board out merge from storage mt:board slot
data modify storage mt:board out merge from storage mt:board bestp
execute store result storage mt:board out.score int 1 run scoreboard players get #bmax mt.var
execute store result storage mt:board out.self int 1 run scoreboard players get @s $(obj)
''')

# best_done 里的 $(obj) 需要宏 -> 改为从 slot.obj 用 lookup_self
w('best_done', '''execute unless data storage mt:board bestp run return 0
data modify storage mt:board out merge from storage mt:board slot
data modify storage mt:board out merge from storage mt:board bestp
execute store result storage mt:board out.score int 1 run scoreboard players get #bmax mt.var
function mt:stats/board/lookup_self with storage mt:board slot
''')

# 宏：把自己的该 obj 分数存入 out.self
w('lookup_self', '$execute store result storage mt:board out.self int 1 run scoreboard players get @s $(obj)\n')

# 宏：输出榜首（best_done 末尾调用）
w('best_done2', 'function mt:stats/board/emit_best with storage mt:board out\n')
# 合并进 best_done
p = B / 'best_done.mcfunction'
p.write_text(p.read_text(encoding='utf-8') + 'function mt:stats/board/emit_best with storage mt:board out\n', encoding='utf-8')

print('board functions rewritten:', len(list(B.glob('*.mcfunction'))))

# 清理不再使用的旧函数
obsolete = ['rank_pick', 'rank_scan', 'rank_scan_one', 'rank_take', 'rank_emit_prepare',
            'rank_emit', 'rank_remove', 'rank_loop', 'rank_finish',
            'best_scan_start_old', 'emit_best_prepare', 'best_emit_prepare']
removed = []
for name in obsolete:
    p = B / (name + '.mcfunction')
    if p.exists() and name not in ('emit_best',):
        p.unlink()
        removed.append(name)
print('removed obsolete:', removed)
