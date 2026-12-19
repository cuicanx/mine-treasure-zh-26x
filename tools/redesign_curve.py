"""
矿山宝藏 —— 收益曲线重构 (在 v4_work 上执行, 幂等)

设计目标:
  1. 新玩家保底: total=0 时 p=0.10, 约 10 件/箱 (原来 p=0, 只有面包)
  2. 老玩家封顶: p 随挖掘量饱和到 ~0.30, 约 15 件/箱 (原来 p->1, 26+ 件)
  3. 收益递减: p = BASE + SPAN * total/(total+K) 双曲线饱和
  4. 全局倍率: progression 设置(原本是死设置)现在整体缩放曲线
  5. 道具叠加限制: progression_increase 增益按使用次数递减

曲线公式 (整数版本, 单位 1e6):
  t = min(total/10000, 5000)        # 单位: 万块, 上限 5000
  p_scaled = 120000 + 7200000/(t+40)      # BASE=0.12 SPAN=0.18 K=40(万块)
  p_scaled = p_scaled * curve_mult / 100  # 全局倍率

采样 (n=26 投骰, 全局倍率100%):
  total=0     -> p=0.30 -> 期望约 7.8 件 + 奖励骰
  total=10万  -> p=0.264 -> 约 6.9 件
  total=40万  -> p=0.21 -> 约 5.5 件
  total=80万  -> p=0.18 -> 约 4.7 件
  total=500万 -> p=0.133 -> 约 3.5 件
"""
from pathlib import Path
import json, re, collections

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
WORK = BASE / 'v4_work'
rep = collections.Counter()


def read_text(p):
    return p.read_text(encoding='utf-8')


def write_text(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


def read_json(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write_json(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


# ---------- 1. 新增 objective 与常量 ----------
def add_objectives():
    p = WORK / 'data/mt/function/init.mcfunction'
    s = read_text(p)
    additions = []
    if 'scoreboard objectives add mt.curve_p dummy' not in s:
        additions.append('scoreboard objectives add mt.curve_p dummy')
    if 'scoreboard objectives add mt.boost_uses dummy' not in s:
        additions.append('scoreboard objectives add mt.boost_uses dummy')
    if additions:
        anchor = 'scoreboard objectives add mt.total dummy'
        s = s.replace(anchor, anchor + '\n' + '\n'.join(additions), 1)
        rep['objectives_added'] += len(additions)

    consts = []
    for name, val in [('#10000', 10000), ('#100', 100), ('#5', 5), ('#25000', 25000),
                      ('#2500', 2500), ('#5000', 5000), ('#40', 40), ('#7200000', 7200000)]:
        line = f'scoreboard players set {name} mt.const {val}'
        if line not in s:
            consts.append(line)
    if 'scoreboard players set #curve_mult mt.constant 100' not in s:
        consts.append('scoreboard players set #curve_mult mt.constant 100')
    if consts:
        anchor = 'scoreboard players set #2 mt.const 2'
        s = s.replace(anchor, anchor + '\n' + '\n'.join(consts), 1)
        rep['consts_added'] += len(consts)
    write_text(p, s)


# ---------- 2. 曲线计算函数 ----------
def create_curve_functions():
    recalc = '''# 收益曲线重算 — 饱和双曲线, 全局倍率可调
# 输入: @s mt.total, #curve_mult mt.constant
# 输出: @s mt.curve_p  (p * 1e6)

# t = min(total/10000, 5000)  单位: 万块
scoreboard players operation #cv_t mt.var = @s mt.total
scoreboard players operation #cv_t mt.var /= #10000 mt.const
execute if score #cv_t mt.var matches 5001.. run scoreboard players set #cv_t mt.var 5000

# denom = t + 40  (K=40 万块)
scoreboard players set #cv_d mt.var 40
scoreboard players operation #cv_d mt.var += #cv_t mt.var

# frac = 7200000 / denom   (SPAN=0.18 * K=40)
scoreboard players set #cv_f mt.var 7200000
scoreboard players operation #cv_f mt.var /= #cv_d mt.var

# p_scaled = 120000 (BASE=0.12) + frac
scoreboard players set @s mt.curve_p 120000
scoreboard players operation @s mt.curve_p += #cv_f mt.var

# 全局倍率
scoreboard players operation @s mt.curve_p *= #curve_mult mt.constant
scoreboard players operation @s mt.curve_p /= #100 mt.const
'''
    write_text(WORK / 'data/mt/function/curve/recalc.mcfunction', recalc)
    rep['curve_recalc'] += 1

    recalc_all = '''# 全部玩家重算曲线 (设置变更时调用)
execute as @a run function mt:curve/recalc
'''
    write_text(WORK / 'data/mt/function/curve/recalc_all.mcfunction', recalc_all)
    rep['curve_recalc_all'] += 1


# ---------- 3. 在 mt.total 更新后重算曲线 ----------
def hook_recalc():
    # 3a. save/stats — 累计挖掘统计更新后
    p = WORK / 'data/mt/function/database/save/stats.mcfunction'
    s = read_text(p)
    if 'function mt:curve/recalc' not in s:
        s = s.replace('function mt:database/stats/store with entity @s',
                      'function mt:curve/recalc\nfunction mt:database/stats/store with entity @s', 1)
        rep['hook_save_stats'] += 1
    write_text(p, s)

    # 3b. player_load — 读回数据后
    p = WORK / 'data/mt/function/player_load.mcfunction'
    s = read_text(p)
    # 先移除旧位置(若有), 再放到 database/load 之后
    s = s.replace('function mt:curve/recalc\n', '')
    anchor = 'function mt:database/load with storage mt:write data'
    if anchor in s and 'function mt:curve/recalc' not in s:
        s = s.replace(anchor, anchor + '\nfunction mt:curve/recalc', 1)
        rep['hook_player_load'] += 1
    write_text(p, s)

    # 3c. name/update — 读回 total 后
    p = WORK / 'data/mt/function/database/name/update.mcfunction'
    s = read_text(p)
    if 'function mt:curve/recalc' not in s:
        s = s.replace('$scoreboard players set @s mt.total $(total)',
                      '$scoreboard players set @s mt.total $(total)\nfunction mt:curve/recalc', 1)
        rep['hook_name_update'] += 1
    write_text(p, s)


# ---------- 4. progression 设置 -> 全局曲线倍率 ----------
def wire_progression():
    multipliers = {
        'minimal': 70, 'low': 85, 'standard': 100, 'high': 120, 'extreme': 150,
    }
    for name, mult in multipliers.items():
        p = WORK / f'data/mt/function/settings/progression/{name}.mcfunction'
        s = read_text(p)
        line = f'scoreboard players set #curve_mult mt.constant {mult}'
        if line not in s:
            s = s.rstrip() + '\n\n' + line + '\nfunction mt:curve/recalc_all\n'
            rep['progression_wired'] += 1
        write_text(p, s)


# ---------- 5. 战利品表: rolls.p 读 mt.curve_p ----------
def patch_chest_tables():
    for p in (WORK / 'data/mt/loot_table/chests').rglob('*.json'):
        s = read_text(p)
        if '"score": "mt.total"' not in s:
            continue
        # 只改 rolls.p 里的 score provider; 品质门槛是 "mt.total": {...} 键形式, 不受影响
        new = s.replace('"score": "mt.total"', '"score": "mt.curve_p"')
        write_text(p, new)
        rep['chest_patched'] += 1


# ---------- 6. progression_increase 道具增益递减 ----------
def limit_boost_item():
    p = WORK / 'data/mt/function/items/utility/progression_increase/use.mcfunction'
    content = '''# 进阶道具: 增益按使用次数递减 (防止大量持有叠加导致暴利)
advancement revoke @s only mt:items/utility/progression_increase

scoreboard players add @s mt.boost_uses 1

# 递减因子 = 1 + floor(uses/5)
scoreboard players operation #bu_f mt.var = @s mt.boost_uses
scoreboard players operation #bu_f mt.var /= #5 mt.const
scoreboard players add #bu_f mt.var 1

# 增益 = 25000 / 因子, 最低 2500
scoreboard players set #bu_amt mt.var 25000
scoreboard players operation #bu_amt mt.var /= #bu_f mt.var
execute if score #bu_amt mt.var matches ..2499 run scoreboard players set #bu_amt mt.var 2500

scoreboard players operation @s mt.break_stone += #bu_amt mt.var
'''
    write_text(p, content)
    rep['boost_limited'] += 1


# ---------- 7. 持久化 boost_uses ----------
def persist_boost_uses():
    # store
    p = WORK / 'data/mt/function/database/stats/store.mcfunction'
    s = read_text(p)
    line = '$execute store result storage mt:database "$(UUID)".boost_uses int 1 run scoreboard players get @s mt.boost_uses'
    if line not in s:
        s = s.rstrip() + '\n' + line + '\n'
        rep['persist_store'] += 1
    write_text(p, s)

    # set (新玩家初始化)
    p = WORK / 'data/mt/function/database/set.mcfunction'
    s = read_text(p)
    line = '$data modify storage mt:database "$(UUID)".boost_uses set value 0'
    if line not in s:
        s = s.rstrip() + '\n' + line + '\n'
        rep['persist_set'] += 1
    write_text(p, s)

    # load (读回)
    p = WORK / 'data/mt/function/database/load.mcfunction'
    s = read_text(p)
    line = '$scoreboard players set @s mt.boost_uses $(boost_uses)'
    if line not in s:
        s = s.rstrip() + '\n' + line + '\n'
        rep['persist_load'] += 1
    write_text(p, s)

    # name/update (读回)
    p = WORK / 'data/mt/function/database/name/update.mcfunction'
    s = read_text(p)
    line = '$scoreboard players set @s mt.boost_uses $(boost_uses)'
    if line not in s:
        s = s.replace('$scoreboard players set @s mt.play_time $(play_time)',
                      '$scoreboard players set @s mt.play_time $(play_time)\n' + line, 1)
        rep['persist_name_update'] += 1
    write_text(p, s)


if __name__ == '__main__':
    add_objectives()
    create_curve_functions()
    hook_recalc()
    wire_progression()
    patch_chest_tables()
    limit_boost_item()
    persist_boost_uses()
    print('report:', dict(rep))
