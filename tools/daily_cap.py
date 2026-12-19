"""
矿山宝藏 —— 每日高稀有度宝箱数量上限 + 动态降级 (在 v4_work 上执行, 幂等)

需求:
  每个玩家每天高稀有度宝箱有总数量限制, 超过则自动降等级.
  策略根据: 玩家挖掘总方块数 + 是否非酋/欧皇 动态调整.

设计:
  每日计数: mt.day_epic / mt.day_legendary / mt.day_mythical (每在线24h重置)
  每日上限 (按阶段 stage 与欧非状态 luck_state 动态):
    基础上限 (史诗+合计): 新玩家 8 / 中期 6 / 老玩家 4
    非酋 (pity_high >= soft): +3  (补偿, 因为前面已经很久没出)
    欧皇 (pity_high == 0 且 vacuum > 0): -2 (刚出过, 收紧)
  降级链: mythical -> legendary -> epic -> rare
    当某品质当日计数 >= 上限时, 把该品质宝箱降到下一档
  计数在 on_chest 时累加 (以最终 tier 计)

实现要点:
  on_chest 在宝箱生成时调用, 此时 armor_stand 尚未生成,
  但 storage mt:treasure data.tier 已就位. 降级通过改写 storage.tier 实现,
  后续 spawn 的宏 $(tier) 自然使用降级后的值.
  注意: skin/animation 也随 tier, 但降级后仍用原 skin — 视觉可接受,
  真正决定战利品的是 tier tag 与 biomes 函数选择.
"""
from pathlib import Path
import collections

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
WORK = BASE / 'v4_work'
rep = collections.Counter()


def read_text(p):
    return p.read_text(encoding='utf-8')


def write_text(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


# ---------- 1. objectives ----------
def add_objectives():
    p = WORK / 'data/mt/function/init.mcfunction'
    s = read_text(p)
    objs = ['mt.day_epic', 'mt.day_legendary', 'mt.day_mythical', 'mt.day_total_high',
            'mt.luck_state', 'mt.cap_high', 'mt.day_reset']
    added = []
    for o in objs:
        line = f'scoreboard objectives add {o} dummy'
        if line not in s:
            added.append(line)
    if added:
        anchor = 'scoreboard objectives add mt.curve_p dummy'
        s = s.replace(anchor, anchor + '\n' + '\n'.join(added), 1)
        rep['objectives'] += len(added)

    consts = [('#7', 7), ('#2', 2), ('#3', 3), ('#1', 1)]
    clines = []
    for name, val in consts:
        line = f'scoreboard players set {name} mt.const {val}'
        if line not in s:
            clines.append(line)
    if clines:
        anchor = 'scoreboard players set #curve_mult mt.constant 100'
        s = s.replace(anchor, anchor + '\n' + '\n'.join(clines), 1)
        rep['consts'] += len(clines)
    write_text(p, s)


# ---------- 2. 每日上限计算 ----------
def create_cap_functions():
    # calc_cap: 计算当日史诗+上限
    calc = '''# 每日高稀有度上限 — 按阶段与欧非状态动态调整
# 输出: @s mt.cap_high (史诗+宝箱每日上限)

# 1) 基础上限: 新8 / 中6 / 老4
scoreboard players set @s mt.cap_high 6
execute if score @s mt.stage matches 0 run scoreboard players set @s mt.cap_high 8
execute if score @s mt.stage matches 2 run scoreboard players set @s mt.cap_high 4

# 2) 欧非状态判定
#    -1 = 非酋(连续未出, pity>=soft), 0 = 常态, +1 = 欧皇(刚出货, vacuum>0)
#    本地计算 soft 阈值, 不依赖共享 fake player (避免竞态)
scoreboard players set #cap_soft mt.var 8
execute if score @s mt.stage matches 0 run scoreboard players set #cap_soft mt.var 6
execute if score @s mt.stage matches 2 run scoreboard players set #cap_soft mt.var 10

scoreboard players set @s mt.luck_state 0
execute if score @s mt.vacuum matches 1.. run scoreboard players set @s mt.luck_state 1
execute if score @s mt.pity_high >= #cap_soft mt.var run scoreboard players set @s mt.luck_state -1

# 3) 非酋补偿 +3; 欧皇收紧 -2
execute if score @s mt.luck_state matches -1 run scoreboard players add @s mt.cap_high 3
execute if score @s mt.luck_state matches 1 run scoreboard players remove @s mt.cap_high 2
execute if score @s mt.cap_high matches ..0 run scoreboard players set @s mt.cap_high 1
'''
    write_text(WORK / 'data/mt/function/gacha/cap/calc.mcfunction', calc)
    rep['calc_cap'] += 1

    # check_downgrade: 在 on_chest 里调用, 若超限则改写 storage.tier
    downgrade = '''# 每日超限降级 — 检查 storage mt:treasure data.tier, 超限则降级
# 先计算当日上限 (依赖 @s stage/pity/vacuum)
function mt:gacha/cap/calc

# 用"当日高稀有度总数"对比上限, 而非单品质 (避免 3 倍漏洞)
execute if score @s mt.day_total_high >= @s mt.cap_high run function mt:gacha/cap/downgrade_one

# 记录降级后的计数 (用最终 tier)
execute if data storage mt:treasure data{tier:"mythical"} run scoreboard players add @s mt.day_mythical 1
execute if data storage mt:treasure data{tier:"legendary"} run scoreboard players add @s mt.day_legendary 1
execute if data storage mt:treasure data{tier:"epic"} run scoreboard players add @s mt.day_epic 1
execute if data storage mt:treasure data{tier:"mythical"} run scoreboard players add @s mt.day_total_high 1
execute if data storage mt:treasure data{tier:"legendary"} run scoreboard players add @s mt.day_total_high 1
execute if data storage mt:treasure data{tier:"epic"} run scoreboard players add @s mt.day_total_high 1
'''
    write_text(WORK / 'data/mt/function/gacha/cap/check_downgrade.mcfunction', downgrade)
    rep['downgrade'] += 1

    downgrade_one = '''# 单级降级: mythical->legendary->epic->rare
# 先快照原 tier, 避免链式连降 (否则 mythical 会一路降到 rare)
data modify storage mt:gacha tmp.tier set from storage mt:treasure data.tier

execute if data storage mt:gacha tmp{tier:"mythical"} run data modify storage mt:treasure data.tier set value "legendary"
execute if data storage mt:gacha tmp{tier:"legendary"} run data modify storage mt:treasure data.tier set value "epic"
execute if data storage mt:gacha tmp{tier:"epic"} run data modify storage mt:treasure data.tier set value "rare"

data remove storage mt:gacha tmp.tier
'''
    write_text(WORK / 'data/mt/function/gacha/cap/downgrade_one.mcfunction', downgrade_one)
    rep['downgrade_one'] += 1

    # daily reset
    reset = '''# 每日高稀有度计数重置 (按在线天数)
scoreboard players operation #dc_day mt.var = @s mt.play_time
scoreboard players operation #dc_day mt.var /= #1728000 mt.const
execute if score #dc_day mt.var > @s mt.day_reset run function mt:gacha/cap/reset_player
'''
    write_text(WORK / 'data/mt/function/gacha/cap/reset.mcfunction', reset)
    rep['cap_reset'] += 1

    reset_player = '''scoreboard players operation @s mt.day_reset = #dc_day mt.var
scoreboard players set @s mt.day_epic 0
scoreboard players set @s mt.day_legendary 0
scoreboard players set @s mt.day_mythical 0
scoreboard players set @s mt.day_total_high 0
'''
    write_text(WORK / 'data/mt/function/gacha/cap/reset_player.mcfunction', reset_player)
    rep['cap_reset_player'] += 1


# ---------- 3. hooks ----------
def hook_on_chest():
    """在 on_chest 里, pity 更新之后调用降级检查"""
    p = WORK / 'data/mt/function/gacha/pity/on_chest.mcfunction'
    s = read_text(p)
    if 'mt:gacha/cap/check_downgrade' not in s:
        s = s.rstrip() + '\n\n# 每日上限降级检查\nfunction mt:gacha/cap/check_downgrade\n'
        rep['hook_on_chest'] += 1
    write_text(p, s)


def hook_tick():
    p = WORK / 'data/mt/function/tick.mcfunction'
    s = read_text(p)
    if 'mt:gacha/cap/reset' not in s:
        s = s.replace('execute if score #gacha_tick mt.var matches 20.. run execute as @a run function mt:gacha/charm/reset',
                      'execute if score #gacha_tick mt.var matches 20.. run execute as @a run function mt:gacha/charm/reset\nexecute if score #gacha_tick mt.var matches 20.. run execute as @a run function mt:gacha/cap/reset', 1)
        rep['hook_tick'] += 1
    write_text(p, s)


def hook_init_player():
    p = WORK / 'data/mt/function/gacha/pity/init_player.mcfunction'
    s = read_text(p)
    if 'mt.day_reset' not in s:
        s = s.rstrip() + '''
scoreboard players set @s mt.day_epic 0
scoreboard players set @s mt.day_legendary 0
scoreboard players set @s mt.day_mythical 0
scoreboard players set @s mt.day_total_high 0
scoreboard players set @s mt.day_reset 0
'''
        rep['hook_init_player'] += 1
    write_text(p, s)


if __name__ == '__main__':
    add_objectives()
    create_cap_functions()
    hook_on_chest()
    hook_tick()
    hook_init_player()
    print('report:', dict(rep))
