"""
矿山宝藏实测 bug 修复集合 (在 v4_work 上执行)
所有修复幂等, 可重复运行.
"""
from pathlib import Path
import json, re, collections

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
WORK = BASE / 'v4_work'
F = BASE / 'audit_fork'
rep = collections.Counter()


def read_json(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write_json(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def write_text(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


def read_text(p):
    return p.read_text(encoding='utf-8')


# ---------- BUG1: 掉率路径断裂 ----------
def fix_drop_rate():
    for p in (WORK / 'data/mt/loot_table/chests').rglob('*.json'):
        s = read_text(p)
        if '"path": "3.initial"' in s:
            write_text(p, s.replace('"path": "3.initial"', '"path": "loot_table_rolls.initial"'))
            rep['drop_rate_fixed'] += 1


# ---------- BUG2: 说明书冷却统一 60 分钟 ----------
def fix_book_cooldown():
    """统一为 60 分钟 = 72000 tick. 两套触发都走 mt_book_cd."""
    # 2a. book/give: 1200 tick(60秒) -> 72000 tick(60分钟)
    p = WORK / 'data/mt/function/book/give.mcfunction'
    s = read_text(p)
    s = s.replace('scoreboard players set @s mt_book_cd 1200',
                  'scoreboard players set @s mt_book_cd 72000')
    s = s.replace('说明书已放入背包（60秒冷却）', '说明书已放入背包（60分钟冷却）')
    s = s.replace('[矿山] ', '[矿山宝藏] ')
    write_text(p, s)
    rep['book_cd_give'] += 1

    # 2b. guide/claim: 改为走统一冷却系统 (不再用按天的 guide_day 逻辑)
    p = WORK / 'data/mt/function/guide/claim.mcfunction'
    claim = '''# 说明书领取统一走 60 分钟冷却系统 (与 /trigger mt_get_book 一致)
scoreboard players set @s mt_claim_guide 0
scoreboard players enable @s mt_claim_guide
execute if score @s mt_book_cd matches 0 run function mt:book/give
execute unless score @s mt_book_cd matches 0 run function mt:book/deny
'''
    write_text(p, claim)
    rep['book_cd_claim'] += 1

    # 2c. stats.mcfunction 提示文字: 60秒 -> 60分钟
    p = WORK / 'data/mt/function/stats.mcfunction'
    s = read_text(p)
    s = s.replace('60秒冷却', '60分钟冷却')
    write_text(p, s)
    rep['book_cd_hint'] += 1

    # 2d. guide.mcfunction / stats_page2: 保留按天显示但文案统一(按钮已走统一冷却, 这里的"明天再来"改为分钟提示)
    for rel in ['data/mt/function/guide.mcfunction', 'data/mt/function/stats_page2.mcfunction']:
        p = WORK / rel
        s = read_text(p)
        s = s.replace('你今天已经领取过说明书了！', '说明书冷却中！')
        s = s.replace('请明天再来，或输入 ', '请等待60分钟后再领取，或输入 ')
        write_text(p, s)
        rep['book_text'] += 1


# ---------- BUG3: 统计读回 (玩家数据丢失) ----------
def fix_stats_load():
    """进服时从 storage 读回统计数据, 在清零之前."""
    # 3a. 新建 database/load.mcfunction: 从 mt:write data 读回 scoreboard
    load_fn = '''# 从 storage 读回玩家统计数据 (进服时调用)
$scoreboard players set @s mt.total $(total)
$scoreboard players set @s mt.common_count $(common_count)
$scoreboard players set @s mt.rare_count $(rare_count)
$scoreboard players set @s mt.epic_count $(epic_count)
$scoreboard players set @s mt.legendary_count $(legendary_count)
$scoreboard players set @s mt.mythical_count $(mythical_count)
$scoreboard players set @s mt.play_time $(play_time)
$scoreboard players set @s mt.mined_total $(mined_total)
'''
    write_text(WORK / 'data/mt/function/database/load.mcfunction', load_fn)
    rep['stats_load_fn'] += 1

    # 3b. player_load: 在 database/set 之前 get + load
    p = WORK / 'data/mt/function/player_load.mcfunction'
    s = read_text(p)
    old = 'function mt:database/fetch_uuid/generate\nfunction mt:database/set with entity @s'
    new = '''function mt:database/fetch_uuid/generate
# 先读回上次保存的数据(在 database/set 清零之前)
function mt:database/get with entity @s
function mt:database/load with storage mt:write data
function mt:database/set with entity @s'''
    s = s.replace(old, new)
    # 删掉 5 行 no-op
    for obj in ['common_count', 'rare_count', 'epic_count', 'legendary_count', 'mythical_count']:
        s = re.sub(r'execute store result score @s mt\.' + obj + r' run scoreboard players get @s mt\.' + obj + r'\n?', '', s)
    write_text(p, s)
    rep['stats_player_load'] += 1


# ---------- BUG4: 排行榜健壮性 ----------
def fix_leaderboard():
    """榜首并列时取稳定玩家; 面板显示榜首的具体数量."""
    p = WORK / 'data/mt/function/stats/rank_simple.mcfunction'
    s = read_text(p)
    # 并列榜首用 sort=nearest 取稳定玩家 (避免随机)
    s = s.replace('@a[tag=mt.cand,limit=1]', '@a[tag=mt.cand,limit=1,sort=nearest]')
    write_text(p, s)
    rep['leaderboard_stable'] += 1

    # 面板: 榜首显示数量而非查看者的数量
    p = WORK / 'data/mt/function/stats.mcfunction'
    s = read_text(p)
    qualities = [
        ('common', '普通宝藏', '#987316'),
        ('rare', '稀有宝藏', '#45E6E8'),
        ('epic', '史诗宝藏', 'dark_red'),
        ('legendary', '传说宝藏', 'gold'),
        ('mythical', '神话宝藏', '#8c0691'),
    ]
    for q, label, color in qualities:
        # 把 "自己的数量" 保留, 在榜首玩家名后追加其数量
        old = '{"selector":"@a[tag=mt.best_' + q + ',limit=1]","color":"gray"}'
        new = ('{"selector":"@a[tag=mt.best_' + q + ',limit=1,sort=nearest]","color":"gray"},'
               '{"text":"(","color":"dark_gray"},'
               '{"score":{"name":"@a[tag=mt.best_' + q + ',limit=1,sort=nearest]","objective":"mt.' + q + '_count"},"color":"gray"},'
               '{"text":")","color":"dark_gray"}')
        s = s.replace(old, new)
    write_text(p, s)
    rep['leaderboard_display'] += 1


# ---------- BUG5: 附魔名规范化 ----------
def fix_enchant_names():
    rename = read_json(BASE / 'ench_rename.json')
    for stem, new_name in rename.items():
        for p in (WORK / 'data/mt/enchantment').rglob(stem + '.json'):
            try:
                o = read_json(p)
            except Exception:
                continue
            d = o.get('description')
            if isinstance(d, dict):
                d['fallback'] = new_name
            elif isinstance(d, str):
                o['description'] = new_name
            else:
                o['description'] = {'translate': '', 'fallback': new_name}
            write_json(p, o)
            rep['ench_renamed'] += 1


# ---------- BUG7: 重复成就 toast ----------
def fix_duplicate_advancements():
    """删除上游 display/ 成就树(与用户 display_advancements/treasure_advancements 重复,
    导致同一事件弹两个'矿山宝藏'进度 toast). 无函数引用, 可安全移除."""
    import shutil
    d = WORK / 'data/mt/advancement/display'
    if d.exists():
        n = len(list(d.rglob('*.json')))
        shutil.rmtree(d)
        rep['dup_adv_removed'] = n


# ---------- BUG6: 名称统一 ----------
def fix_names():
    # [矿山] -> [矿山宝藏]
    for p in (WORK / 'data/mt/function').rglob('*.mcfunction'):
        s = read_text(p)
        if '[矿山] ' in s:
            write_text(p, s.replace('[矿山] ', '[矿山宝藏] '))
            rep['name_prefix'] += 1


if __name__ == '__main__':
    fix_drop_rate()
    fix_book_cooldown()
    fix_stats_load()
    fix_leaderboard()
    fix_enchant_names()
    fix_names()
    fix_duplicate_advancements()
    print('report:', dict(rep))
