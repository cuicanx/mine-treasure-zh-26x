#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v5 修复（RCON 实测后）：
1) 排行榜名单为空：把注册移到 stats 面板打开时（@s 必定是玩家）
2) 测试箱：从头顶竖排改为面前地面横排（用户看地图能看到）
3) 附魔书翻译：按 Minecraft 语境重做
4) 宝箱标题：去前导空格、按稀有度配色花纹
"""
from pathlib import Path
import json
import re

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
rep = {}


def read(rel):
    return (WORK / rel).read_text(encoding='utf-8')


def write(rel, s):
    p = WORK / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


# ============ 1. 排行榜名单注册 ============
def leaderboard_register():
    # 在 stats.mcfunction 开头插入注册（@s 必定是查看统计的玩家）
    p = 'data/mt/function/stats.mcfunction'
    s = read(p)
    if 'mt:stats/board/register_name' not in s:
        s = ('# 打开统计时确保当前玩家已在排行榜名单中\n'
             'function mt:stats/board/register_name\n' + s)
        write(p, s)
        rep['stats_register'] = 1

    # register_name 改用更可靠的取名字方式：
    # 复用 fill_player_head（database/name/check 验证过有效），但确保 at @s
    write('data/mt/function/stats/board/register_name.mcfunction', '''# 取当前玩家名并注册到排行榜名单（@s = 打开统计的玩家）
summon item_display ~ ~ ~ {UUID:[I;0,0,0,9],NoGravity:true,view_range:0f,width:0f,height:0f,item:{id:"minecraft:player_head",count:1}}
execute at @s run item modify entity 0-0-0-0-9 container.0 {type:fill_player_head,entity:this}
data modify storage mt:name currentName set from entity 0-0-0-0-9 item.components.minecraft:profile.name
kill 0-0-0-0-9
function mt:stats/board/register with storage mt:name
''')
    rep['register_name'] = 1


# ============ 2. 测试箱位置：面前地面横排 ============
def dev_boxes():
    lines = ['# OP 开发者测试: 在玩家面前地面生成 17 个测试箱（涵盖所有可开出物品，不重样）',
             'title @s actionbar {"color":"aqua","text":"正在生成 17 个测试宝箱..."}']
    # 用相对坐标横向铺开：~x ~ ~3（x 偏移，y 不变，z+3 前方）
    for i in range(1, 18):
        x = i - 9  # -8..8 横向铺开
        lines.append(f'setblock ~{x} ~ ~3 minecraft:chest{{CustomName:{{"text":"测试宝箱 {i}/17","color":"aqua"}}}} replace')
        lines.append(f'loot insert ~{x} ~ ~3 loot mt:dev/all_items_{i}')
    lines.append('title @s actionbar {"color":"green","text":"已生成 17 个测试宝箱（面前一排）"}')
    write('data/mt/function/dev/give.mcfunction', '\n'.join(lines) + '\n')
    rep['dev_boxes'] = 17


# ============ 3. 附魔书翻译 ============
def enchant_translations():
    # 贴合 Minecraft 原版附魔命名习惯：简洁、意象明确、2-4 字为主
    names = {
        # technical
        'floor_is_spikes': '尖刺陷阱',
        'giga_bore': '巨型钻探',
        'grenade': '爆裂箭',
        'healing_flower': '治愈之花',
        'kinetic_blast': '动能冲击',
        'kinetic_bomb': '动能爆破',
        'necromancy': '亡灵召唤',
        'sense_of_urgency': '紧迫之契',
        # armor
        'basalt_boots': '坚岩之履',
        'boomproof_cap': '防爆头盔',
        'dark_forest_chestplate': '斧术专精',
        'deep_dark_leggings': '幽匿潜行',
        'desert_chestplate': '背水一战',
        'dripstone_helmet': '急速之冠',
        'experient_trousers': '经验汲取',
        'flower_helmet': '繁花之冠',
        'ice_shoes': '寒冰行者',
        'indestructia': '动能免疫',
        'lush_leggings': '荆棘反噬',
        'mushroom_boots': '菌伞弹跃',
        'nether_leggings': '炼狱抗性',
        'ocean_chestplate': '深海庇佑',
        'soul_valley_helmet': '灵魂庇护',
        'swamp_chestplate': '沼泽韧性',
        'taiga_pants': '饱食之息',
        'warped_helmet': '诡异迟滞',
        'wind_chestplate': '疾风充能',
        # speed variants
        'fast': '疾速',
        'hypersonic': '超音速',
        'sloth': '怠惰',
        'slow': '迟缓',
        'standard': '常速',
        # weapons
        'assassin_blade': '先手突袭',
        'barbaric_axe': '狂野之力',
        'drylands_piercer': '穿刺',
        'hurricane_sword': '飓风之刃',
        'ice_sword': '冰霜之尖',
        'oceanic_spear': '海洋之矛',
        'rift_axe': '灵魂撕裂',
        'rumble_axe': '雷霆重击',
        'sharpened_sword': '锋利精通',
        'soul_scythe': '生命汲取',
        'stray_bow': '减速之矢',
        'warden_killer': '监守者克星',
        'warped_bow': '扭曲跃迁',
        'wither_sword': '凋零之刃',
    }
    # 更新 ench_rename.json（翻译源）
    src = WORK.parent / 'ench_rename.json'
    data = json.loads(src.read_text(encoding='utf-8'))
    data.update(names)
    src.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

    # 直接修正 enchantment/*.json 的 description
    n = 0
    for f in (WORK / 'data/mt/enchantment').rglob('*.json'):
        key = f.stem
        if key not in names:
            continue
        d = json.loads(f.read_text(encoding='utf-8'))
        new_desc = names[key]
        old = d.get('description')
        if isinstance(old, str) and old == new_desc:
            continue
        if isinstance(old, dict):
            if old.get('fallback') == new_desc and not old.get('translate'):
                continue
        d['description'] = new_desc
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
        n += 1
    rep['ench_translations'] = n


# ============ 4. 宝箱标题：去空格 + 按稀有度配色花纹 ============
def chest_titles():
    # Minecraft 稀有度配色 + 花纹前缀
    palette = {
        'common':    ('#B7B7B7', '•'),
        'rare':      ('#4DE8FF', '◆'),
        'epic':      ('#FF5CE0', '◆'),
        'legendary': ('#FFD84D', '★'),
        'mythical':  ('#FF4D4D', '✦✦'),
    }
    n = 0

    # 4a) 群系宝箱 treasure/biomes/<biome>/<tier>.mcfunction
    for f in (WORK / 'data/mt/function/treasure/biomes').rglob('*.mcfunction'):
        tier = f.stem
        if tier not in palette:
            continue
        color, mark = palette[tier]
        s = f.read_text(encoding='utf-8')

        def fix_text(m):
            inner = m.group(1).lstrip()
            if not inner.startswith(mark):
                inner = mark + ' ' + inner
            return '"text":"' + inner + '"'

        s2 = re.sub(r'"text":"( +[^"]*宝藏[^"]*)"', fix_text, s)
        # CustomName 与 text_display 里宝藏标题的颜色统一
        s2 = re.sub(r'(CustomName:\{"text":"[^"]*宝藏[^"]*","color":")[^"]*(")',
                    lambda m: m.group(1) + color + m.group(2), s2)
        s2 = re.sub(r'(\{"text":"[^"]*宝藏[^"]*","color":")[^"]*(")',
                    lambda m: m.group(1) + color + m.group(2), s2)
        if s2 != s:
            f.write_text(s2, encoding='utf-8')
            n += 1

    # 4b) 神话宝箱 treasure/mythical/<type>/set.mcfunction
    color, mark = palette['mythical']
    for f in (WORK / 'data/mt/function/treasure/mythical').rglob('set.mcfunction'):
        s = f.read_text(encoding='utf-8')

        def fix_myth(m):
            inner = m.group(1).lstrip()
            if not inner.startswith(mark):
                inner = mark + ' ' + inner
            return '"text":"' + inner + '"'

        s2 = re.sub(r'"text":"( *[^"]*神话[^"]*宝藏[^"]*)"', fix_myth, s)
        s2 = re.sub(r'"color":"#[0-9a-fA-F]{6}"', '"color":"' + color + '"', s2)
        if s2 != s:
            f.write_text(s2, encoding='utf-8')
            n += 1

    rep['chest_titles'] = n


if __name__ == '__main__':
    leaderboard_register()
    dev_boxes()
    enchant_translations()
    chest_titles()
    print('report:', rep)
