"""模拟抽卡保底曲线与资源占比, 验证设计合理性"""

# 基础概率 (标准档 frequency, 单位 1e-6)
BASE = {'common': 10000, 'rare': 2500, 'epic': 320, 'legendary': 160, 'mythical': 40}
SOFT_STEP = 60000  # 每箱 +6%


def eff_chances(pity_high, pity_low, vacuum, stage):
    e = dict(BASE)
    soft = {0: 6, 1: 8, 2: 10}[stage]
    hard = {0: 15, 1: 20, 2: 25}[stage]
    if pity_high >= soft:
        e['epic'] += (pity_high - soft) * SOFT_STEP
    if pity_low >= 10:
        e['rare'] = 1000000
    if pity_high >= hard:
        e['common'] = 0
        e['rare'] = 0
        e['epic'] = 1000000
    if vacuum >= 1 and pity_high < hard:
        for t in ['epic', 'legendary', 'mythical']:
            e[t] //= 4
    return e


def pick(e):
    """loot table 语义: 条件通过的 entry 等权抽取"""
    passing = [t for t in e if e[t] > 0 and (e[t] >= 1000000 or pseudo_roll(e[t]))]
    if not passing:
        return None
    return passing[0]  # 简化: 取第一个通过(实际等权, 这里演示顺序)


def pseudo_roll(chance):
    return (chance * 7919) % 1000000 < chance


print('=== 小保底曲线 (中期玩家, 基础 epic=320) ===')
for p in range(0, 21):
    e = eff_chances(p, 0, 0, 1)
    epic_pct = min(e['epic'] / 10000, 100)
    tag = ''
    if p == 8:
        tag = ' <- 小保底起点'
    if p == 20:
        tag = ' <- 大保底'
    print(f'  第{p:2d}箱: epic有效概率={epic_pct:6.2f}%{tag}')

print()
print('=== 真空期效果 (刚出史诗, pity=0, vacuum=3) ===')
for v in [0, 3, 2, 1]:
    e = eff_chances(0, 0, v, 1)
    print(f'  vacuum={v}: epic={e["epic"]/10000:.3f}% legendary={e["legendary"]/10000:.3f}%')

print()
print('=== 分阶段差异 (第10箱未出) ===')
for stage, name in [(0, '新玩家'), (1, '中期'), (2, '老玩家')]:
    e = eff_chances(10, 0, 0, stage)
    print(f'  {name}: soft={ {0:6,1:8,2:10}[stage] } hard={ {0:15,1:20,2:25}[stage] } epic={e["epic"]/10000:.2f}%')

# 资源占比模拟
print()
print('=== 资源占比 (权重调整前 -> 后) ===')
before = {'mat': 330, 'cons': 268, 'util': 107, 'equip': 1163, 'other': 899}
mult = {'mat': 3, 'cons': 3, 'util': 2, 'equip': 1, 'other': 1}
after = {k: before[k] * mult[k] for k in before}
sb, sa = sum(before.values()), sum(after.values())
labels = {'mat': '基础材料', 'cons': '消耗品', 'util': '道具', 'equip': '装备', 'other': '稀有材料'}
for k in ['mat', 'cons', 'util', 'equip', 'other']:
    print(f'  {labels[k]:6}: {100*before[k]/sb:5.1f}% -> {100*after[k]/sa:5.1f}%')
print(f'  基础资源合计: {100*(before["mat"]+before["cons"])/sb:.1f}% -> {100*(after["mat"]+after["cons"])/sa:.1f}%')
