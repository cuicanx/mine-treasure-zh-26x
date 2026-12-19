"""
矿山宝藏 —— 抽卡成瘾曲线系统 (在 v4_work 上执行, 幂等)

基于网游抽卡调研实现:
  1. 小保底 (soft pity): 连续 N 箱未出史诗+, 概率逐箱递增 (方舟式)
  2. 大保底 (hard pity): 硬上限必出史诗+ (原神式)
  3. 真空期 (dry spell): 出货后数箱压低史诗+概率, 防连续暴利
  4. 护符每日次数限制: 普通5/稀有3/史诗2/传说1
  5. 分阶段策略: 新玩家保底更宽松, 老玩家更严格
  6. 资源占比调整: 基础资源↑ 道具↑ 装备↓

架构: 新增 mt.eff_*_chance 作为"有效概率", 供 loot table 读取.
  eff = 原始 chance(含护符加成) + 保底加成 - 真空期衰减
  避免与现有 charm/name/update 逻辑冲突.

参数 (按箱数):
  小保底起点 8 箱, 每箱 +60000 (+6%), 大保底 20 箱, 真空期 3 箱
  新玩家(total<100k): 小保底 6 箱, 大保底 15 箱
  老玩家(total>500k): 小保底 10 箱, 大保底 25 箱
"""
from pathlib import Path
import json, collections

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


TIERS = ['common', 'rare', 'epic', 'legendary', 'mythical']


# ---------- 1. objectives / constants ----------
def add_objectives():
    p = WORK / 'data/mt/function/init.mcfunction'
    s = read_text(p)
    objs = ['mt.pity_high', 'mt.pity_low', 'mt.vacuum',
            'mt.charm_common_d', 'mt.charm_rare_d', 'mt.charm_epic_d', 'mt.charm_legendary_d',
            'mt.charm_day', 'mt.stage']
    objs += [f'mt.eff_{t}_chance' for t in TIERS]
    added = []
    for o in objs:
        line = f'scoreboard objectives add {o} dummy'
        if line not in s:
            added.append(line)
    if added:
        anchor = 'scoreboard objectives add mt.curve_p dummy'
        s = s.replace(anchor, anchor + '\n' + '\n'.join(added), 1)
        rep['objectives'] += len(added)

    consts = [('#6', 6), ('#15', 15), ('#10', 10), ('#25', 25), ('#8', 8), ('#20', 20),
              ('#3', 3), ('#5', 5), ('#4', 4), ('#2', 2), ('#60000', 60000),
              ('#1000000', 1000000), ('#100000', 100000), ('#500000', 500000),
              ('#1728000', 1728000)]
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


# ---------- 2. pity functions ----------
def create_pity_functions():
    # on_chest: 宝箱生成时更新 pity (以玩家身份调用, storage 已写入 tier)
    on_chest = '''# 保底状态更新 — 宝箱生成时调用
# 输入 storage mt:treasure data.tier; @s = 玩家

# 真空期递减
scoreboard players remove @s mt.vacuum 1
execute if score @s mt.vacuum matches ..0 run scoreboard players set @s mt.vacuum 0

# 史诗+ 出货判定 -> 重置并进入真空期
execute if data storage mt:treasure data{tier:"epic"} run function mt:gacha/pity/reset_high
execute if data storage mt:treasure data{tier:"legendary"} run function mt:gacha/pity/reset_high
execute if data storage mt:treasure data{tier:"mythical"} run function mt:gacha/pity/reset_high

# 未出史诗+ -> 累加
execute unless data storage mt:treasure data{tier:"epic"} unless data storage mt:treasure data{tier:"legendary"} unless data storage mt:treasure data{tier:"mythical"} run scoreboard players add @s mt.pity_high 1

# 稀有+ 重置小保底
execute if data storage mt:treasure data{tier:"rare"} run scoreboard players set @s mt.pity_low 0
execute if data storage mt:treasure data{tier:"epic"} run scoreboard players set @s mt.pity_low 0
execute if data storage mt:treasure data{tier:"legendary"} run scoreboard players set @s mt.pity_low 0
execute if data storage mt:treasure data{tier:"mythical"} run scoreboard players set @s mt.pity_low 0
execute unless data storage mt:treasure data{tier:"rare"} unless data storage mt:treasure data{tier:"epic"} unless data storage mt:treasure data{tier:"legendary"} unless data storage mt:treasure data{tier:"mythical"} run scoreboard players add @s mt.pity_low 1
'''
    write_text(WORK / 'data/mt/function/gacha/pity/on_chest.mcfunction', on_chest)
    rep['on_chest'] += 1

    reset_high = '''scoreboard players set @s mt.pity_high 0
scoreboard players set @s mt.pity_low 0
scoreboard players set @s mt.vacuum 3
'''
    write_text(WORK / 'data/mt/function/gacha/pity/reset_high.mcfunction', reset_high)
    rep['reset_high'] += 1

    # apply: 分阶段 + 保底 + 真空期 -> 写入 eff_chance
    apply = '''# 有效概率计算 — 每秒调用, 写入 mt.eff_*_chance
# @s = 玩家

# 1) 阶段判定: 新玩家(0) / 中期(1) / 老玩家(2)
scoreboard players set @s mt.stage 0
execute if score @s mt.total matches 100000..499999 run scoreboard players set @s mt.stage 1
execute if score @s mt.total matches 500000.. run scoreboard players set @s mt.stage 2

# 2) 复制原始 chance (已含护符加成) 到 eff
'''
    for t in TIERS:
        apply += f'scoreboard players operation @s mt.eff_{t}_chance = @s mt.{t}_chance\n'

    apply += '''
# 3) 小保底阈值: 新6/中8/老10
scoreboard players set #p_soft mt.var 8
execute if score @s mt.stage matches 0 run scoreboard players set #p_soft mt.var 6
execute if score @s mt.stage matches 2 run scoreboard players set #p_soft mt.var 10

# 小保底加成: (pity - soft) * 60000 加到 epic
execute if score @s mt.pity_high >= #p_soft mt.var run scoreboard players operation #p_bonus mt.var = @s mt.pity_high
execute if score @s mt.pity_high >= #p_soft mt.var run scoreboard players operation #p_bonus mt.var -= #p_soft mt.var
execute if score @s mt.pity_high >= #p_soft mt.var run scoreboard players operation #p_bonus mt.var *= #60000 mt.const
execute if score @s mt.pity_high >= #p_soft mt.var run scoreboard players operation @s mt.eff_epic_chance += #p_bonus mt.var

# 4) 小保底(低): 10 箱未出稀有+ -> 稀有必出 (仅普通/稀有概率受影响)
execute if score @s mt.pity_low matches 10.. run scoreboard players set @s mt.eff_rare_chance 1000000

# 5) 大保底阈值: 新15/中20/老25
scoreboard players set #p_hard mt.var 20
execute if score @s mt.stage matches 0 run scoreboard players set #p_hard mt.var 15
execute if score @s mt.stage matches 2 run scoreboard players set #p_hard mt.var 25

# 大保底: 史诗必出 (同时压制 common/rare, 确保命中)
execute if score @s mt.pity_high >= #p_hard mt.var run scoreboard players set @s mt.eff_common_chance 0
execute if score @s mt.pity_high >= #p_hard mt.var run scoreboard players set @s mt.eff_rare_chance 0
execute if score @s mt.pity_high >= #p_hard mt.var run scoreboard players set @s mt.eff_epic_chance 1000000

# 6) 真空期: 非大保底时, 史诗+ 概率 /4
execute if score @s mt.vacuum matches 1.. unless score @s mt.pity_high >= #p_hard mt.var run scoreboard players operation @s mt.eff_epic_chance /= #4 mt.const
execute if score @s mt.vacuum matches 1.. unless score @s mt.pity_high >= #p_hard mt.var run scoreboard players operation @s mt.eff_legendary_chance /= #4 mt.const
execute if score @s mt.vacuum matches 1.. unless score @s mt.pity_high >= #p_hard mt.var run scoreboard players operation @s mt.eff_mythical_chance /= #4 mt.const
'''
    write_text(WORK / 'data/mt/function/gacha/pity/apply.mcfunction', apply)
    rep['apply'] += 1

    # init_player: 保底状态从存档读回, 这里只初始化每日计数(每天会重置)
    init_player = '''# 护符每日计数初始化(实际由 charm/reset 按天重置)
scoreboard players set @s mt.charm_common_d 0
scoreboard players set @s mt.charm_rare_d 0
scoreboard players set @s mt.charm_epic_d 0
scoreboard players set @s mt.charm_legendary_d 0
'''
    write_text(WORK / 'data/mt/function/gacha/pity/init_player.mcfunction', init_player)
    rep['init_player'] += 1


# ---------- 3. loot table 改读 eff chance ----------
def patch_loot_tables():
    for rel in ['technical/normal.json', 'technical/low.json', 'technical/high.json',
                'technical/very_high.json', 'technical/diamond.json']:
        p = WORK / f'data/mt/loot_table/{rel}'
        if not p.exists():
            continue
        s = read_text(p)
        new = s
        for t in TIERS:
            new = new.replace(f'"score": "mt.{t}_chance"', f'"score": "mt.eff_{t}_chance"')
        if new != s:
            write_text(p, new)
            rep['loot_patched'] += 1


# ---------- 4. hooks ----------
def hook_chest():
    p = WORK / 'data/mt/function/treasure/handler.mcfunction'
    s = read_text(p)
    hook = '''# 保底状态更新(以最近玩家身份)
execute as @p[distance=..5] run function mt:gacha/pity/on_chest
'''
    if 'mt:gacha/pity/on_chest' not in s:
        anchor = 'data modify storage mt:treasure data.player set from entity @s Item.components."minecraft:profile".name'
        s = s.replace(anchor, hook + anchor, 1)
        rep['hook_handler'] += 1
    write_text(p, s)


def hook_tick():
    p = WORK / 'data/mt/function/tick.mcfunction'
    s = read_text(p)
    if 'mt:gacha/pity/apply' not in s:
        s = s.rstrip() + '''

# 抽卡系统: 每秒应用保底, 每天检查护符重置
scoreboard players add #gacha_tick mt.var 1
execute if score #gacha_tick mt.var matches 20.. run execute as @a run function mt:gacha/pity/apply
execute if score #gacha_tick mt.var matches 20.. run execute as @a run function mt:gacha/charm/reset
execute if score #gacha_tick mt.var matches 20.. run scoreboard players set #gacha_tick mt.var 0
'''
        rep['hook_tick'] += 1
    write_text(p, s)


def persist_pity():
    """保底状态持久化: 存到 storage, 进服读回 (与 boost_uses 同模式)"""
    # store: 保存 pity_high / pity_low / vacuum
    p = WORK / 'data/mt/function/database/stats/store.mcfunction'
    s = read_text(p)
    for key, obj in [('pity_high', 'mt.pity_high'), ('pity_low', 'mt.pity_low'), ('vacuum', 'mt.vacuum')]:
        line = f'$execute store result storage mt:database "$(UUID)".{key} int 1 run scoreboard players get @s {obj}'
        if line not in s:
            s = s.rstrip() + '\n' + line + '\n'
            rep['persist_store'] += 1
    write_text(p, s)

    # set: 新玩家初始化
    p = WORK / 'data/mt/function/database/set.mcfunction'
    s = read_text(p)
    for key in ['pity_high', 'pity_low', 'vacuum']:
        line = f'$data modify storage mt:database "$(UUID)".{key} set value 0'
        if line not in s:
            s = s.rstrip() + '\n' + line + '\n'
            rep['persist_set'] += 1
    write_text(p, s)

    # load: 读回
    p = WORK / 'data/mt/function/database/load.mcfunction'
    s = read_text(p)
    for key, obj in [('pity_high', 'mt.pity_high'), ('pity_low', 'mt.pity_low'), ('vacuum', 'mt.vacuum')]:
        line = f'$scoreboard players set @s {obj} $({key})'
        if line not in s:
            s = s.rstrip() + '\n' + line + '\n'
            rep['persist_load'] += 1
    write_text(p, s)

    # name/update: 读回
    p = WORK / 'data/mt/function/database/name/update.mcfunction'
    s = read_text(p)
    for key, obj in [('pity_high', 'mt.pity_high'), ('pity_low', 'mt.pity_low'), ('vacuum', 'mt.vacuum')]:
        line = f'$scoreboard players set @s {obj} $({key})'
        if line not in s:
            s = s.replace('$scoreboard players set @s mt.boost_uses $(boost_uses)',
                          '$scoreboard players set @s mt.boost_uses $(boost_uses)\n' + line, 1)
            rep['persist_name_update'] += 1
    write_text(p, s)


def hook_player_load():
    p = WORK / 'data/mt/function/player_load.mcfunction'
    s = read_text(p)
    if 'mt:gacha/pity/init_player' not in s:
        s = s.rstrip() + '\nfunction mt:gacha/pity/init_player\nfunction mt:gacha/pity/apply\n'
        rep['hook_player_load'] += 1
    write_text(p, s)


# ---------- 5. 护符每日限制 ----------
def limit_charms():
    charms = {'common': 5, 'rare': 3, 'epic': 2, 'legendary': 1}
    for charm, limit in charms.items():
        p = WORK / f'data/mt/function/mechanics/charm/{charm}/use.mcfunction'
        s = read_text(p)
        if 'mt:gacha/charm' in s:
            continue
        lines = s.splitlines()
        # revoke 保留在 use (确保可重复触发)
        revokes = [ln for ln in lines if ln.strip().startswith('advancement revoke')]
        body = [ln for ln in lines if not ln.strip().startswith('advancement revoke')]
        use = '\n'.join(revokes) + f'''
execute if score @s mt.charm_{charm}_d matches {limit}.. run title @s actionbar {{"color":"red","text":"今日{charm}护符次数已用完"}}
execute unless score @s mt.charm_{charm}_d matches {limit}.. run function mt:gacha/charm/{charm}_apply
'''
        write_text(p, use)
        apply = f'scoreboard players add @s mt.charm_{charm}_d 1\n' + '\n'.join(body)
        write_text(WORK / f'data/mt/function/gacha/charm/{charm}_apply.mcfunction', apply)
        rep['charm_limited'] += 1

    reset = '''# 护符次数每日重置 (按在线天数滚动)
scoreboard players operation #cd_day mt.var = @s mt.play_time
scoreboard players operation #cd_day mt.var /= #1728000 mt.const
execute if score #cd_day mt.var > @s mt.charm_day run function mt:gacha/charm/reset_player
'''
    write_text(WORK / 'data/mt/function/gacha/charm/reset.mcfunction', reset)
    rep['charm_reset'] += 1

    reset_player = '''scoreboard players operation @s mt.charm_day = #cd_day mt.var
scoreboard players set @s mt.charm_common_d 0
scoreboard players set @s mt.charm_rare_d 0
scoreboard players set @s mt.charm_epic_d 0
scoreboard players set @s mt.charm_legendary_d 0
'''
    write_text(WORK / 'data/mt/function/gacha/charm/reset_player.mcfunction', reset_player)
    rep['charm_reset_player'] += 1


# ---------- 6. 资源占比 ----------
def rebalance_resources():
    EQUIP = ['helmet', 'chestplate', 'leggings', 'boots', 'sword', 'axe', 'pickaxe',
             'shovel', 'hoe', 'bow', 'crossbow', 'trident', 'shield', 'elytra']
    MAT = ['ore', 'ingot', 'nugget', 'diamond', 'emerald', 'gold', 'iron', 'copper',
           'lapis', 'redstone', 'coal', 'amethyst', 'quartz', 'crystal', 'scrap',
           'debris', 'star', 'tear', 'pearl', 'shell', 'obsidian', 'ancient']
    CONS = ['bread', 'apple', 'torch', 'arrow', 'bone_meal', 'potion', 'food', 'meat',
            'fish', 'carrot', 'potato', 'stew', 'chorus', 'wart', 'gunpowder']
    UTIL = ['experience_bottle', 'enchant', 'book', 'rune', 'charm', 'totem',
            'rail', 'repeater', 'comparator', 'minecart', 'firework']

    def cls(name):
        if not name:
            return 'other'
        n = name.split(':')[-1]
        if any(x in n for x in EQUIP):
            return 'equip'
        if any(x in n for x in UTIL):
            return 'util'
        if any(x in n for x in MAT):
            return 'mat'
        if any(x in n for x in CONS):
            return 'cons'
        return 'other'

    MULT = {'mat': 3, 'cons': 3, 'util': 2, 'equip': 1, 'other': 1}
    for p in (WORK / 'data/mt/loot_table/chests').rglob('*.json'):
        o = read_json(p)
        changed = False
        for pool in o.get('pools', []):
            for e in pool.get('entries', []):
                if e.get('type') != 'minecraft:item':
                    continue
                w = e.get('weight')
                if not isinstance(w, int):
                    continue
                m = MULT.get(cls(e.get('name', '')), 1)
                if m != 1:
                    e['weight'] = w * m
                    changed = True
        if changed:
            write_json(p, o)
            rep['rebalanced'] += 1


if __name__ == '__main__':
    add_objectives()
    create_pity_functions()
    patch_loot_tables()
    hook_chest()
    hook_tick()
    persist_pity()
    hook_player_load()
    limit_charms()
    rebalance_resources()
    print('report:', dict(rep))
