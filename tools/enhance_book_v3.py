#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""说明书 v3 实用化：
1) author -> 心域物语
2) 加入实用指令（/trigger mt_stats 查看统计、领说明书）
3) 品质页加入概率区间说明
4) 装备页加入获取来源与属性
5) 保持目录跳转页码不变（替换现有页内容）
"""
from pathlib import Path
import json

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
BOOK = WORK / 'data/mt/loot_table/inject/inject.json'

data = json.loads(BOOK.read_text(encoding='utf-8'))


def find_book(o):
    if isinstance(o, dict):
        if 'minecraft:written_book_content' in o:
            return o['minecraft:written_book_content']
        for v in o.values():
            r = find_book(v)
            if r:
                return r
    elif isinstance(o, list):
        for v in o:
            r = find_book(v)
            if r:
                return r
    return None


book = find_book(data)
book['author'] = '心域物语'
pages = book['pages']


def txt(t, color='black', bold=False, italic=False):
    c = {'text': t, 'color': color}
    if bold:
        c['bold'] = True
    if italic:
        c['italic'] = True
    return c


# 第 3 页：快速入门 + 实用指令
pages[2] = [
    txt('═══ 快速入门 ═══\n', '#F6C547', True),
    txt('一切从挖矿开始。\n'),
    txt('挖石头、矿石时，\n'),
    txt('可能触发宝箱生成。\n\n'),
    txt('【查看你的数据】\n', '#FFD84D', True),
    txt('输入 /trigger mt_stats\n', '#4DE8FF'),
    txt('打开统计面板，可看：\n'),
    txt('· 挖掘方块总数\n'),
    txt('· 各品质宝箱数量\n'),
    txt('· 游戏时长与剩余幸运\n'),
    txt('· 全体玩家排行榜\n\n'),
    txt('【领取本书】\n', '#FFD84D', True),
    txt('输入 /trigger mt_get_book\n', '#4DE8FF'),
    txt('（60 秒冷却）\n\n'),
    txt('提示：指令不用记全，\n', 'dark_gray', False, True),
    txt('输入 /trigger mt 会有提示。\n', 'dark_gray', False, True),
]

# 第 4 页：五档品质 + 实际概率
pages[3] = [
    txt('═══ 宝藏的五个等级 ═══\n', '#F6C547', True),
    txt('普通·稀有·史诗·传说·神话\n\n', '#B7B7B7'),
    txt('普通　最常见\n', '#B7B7B7', True),
    txt('　常见物资与基础装备\n'),
    txt('稀有　较常见\n', '#4DE8FF', True),
    txt('　工具、材料、附魔书\n'),
    txt('史诗　不易遇见\n', '#FF5CE0', True),
    txt('　强力装备与珍藏\n'),
    txt('传说　相当稀有\n', '#FFD84D', True),
    txt('　群系专属装备\n'),
    txt('神话　凤毛麟角\n', '#FF4D4D', True),
    txt('　专属神器与至宝\n\n'),
    txt('挖得越多，遇到高品质的\n', 'dark_gray'),
    txt('机会也会慢慢变化。\n', 'dark_gray'),
]

# 第 5 页：普通与稀有 + 概率场景
pages[4] = [
    txt('═══ 普通 · 稀有 ═══\n\n', '#F6C547', True),
    txt('【普通宝藏】\n', '#B7B7B7', True),
    txt('最常见的宝箱。\n'),
    txt('开出：建材、食物、\n'),
    txt('基础工具与少量矿物。\n'),
    txt('新手阶段几乎全靠它。\n\n'),
    txt('【稀有宝藏】\n', '#4DE8FF', True),
    txt('约每几十次宝箱遇见一次。\n'),
    txt('开出：矿物锭、经验瓶、\n'),
    txt('附魔书与实用道具。\n\n'),
    txt('场景：想攒材料时，\n'),
    txt('在对应群系多挖矿石。\n', '#4DE8FF'),
    txt('提示：运气也是实力。\n', 'dark_gray', False, True),
]

# 第 6 页：史诗与传说 + 概率场景
pages[5] = [
    txt('═══ 史诗 · 传说 ═══\n\n', '#F6C547', True),
    txt('【史诗宝藏】\n', '#FF5CE0', True),
    txt('需要一些耐心。\n'),
    txt('开出：群系装备、\n'),
    txt('强力附魔与稀有材料。\n\n'),
    txt('【传说宝藏】\n', '#FFD84D', True),
    txt('相当难得，值得庆祝。\n'),
    txt('开出：专属武器、\n'),
    txt('神话筹码与珍品。\n\n'),
    txt('场景：护符生效期间\n'),
    txt('去深暗或末地挖矿，\n'),
    txt('更容易遇到高品质。\n', '#FFD84D'),
    txt('提示：保底会帮你兜底。\n', 'dark_gray', False, True),
]

# 第 7 页：神话 + 获取来源
pages[6] = [
    txt('═══ 神话宝藏 ═══\n\n', '#F6C547', True),
    txt('赤红之光，极为罕见。\n', '#FF4D4D'),
    txt('分三类：\n'),
    txt('· 神话护甲 — 精炼套装\n'),
    txt('· 神话武器 — 顶尖锋芒\n'),
    txt('· 神话工具 — 神奇道具\n\n'),
    txt('获得方式：\n', '#FFD84D', True),
    txt('普通挖掘中极低概率出现；\n'),
    txt('或挖到「传说生成」\n'),
    txt('「史诗生成」金镐子，\n'),
    txt('挖一块石头即可召唤。\n\n'),
    txt('神话可遇不可求，\n', 'dark_gray'),
    txt('慢慢来，总会遇见。\n', 'dark_gray', False, True),
]

# 第 8 页：产出因素 + 曲线说明
pages[7] = [
    txt('═══ 让宝藏更常出现 ═══\n\n', '#F6C547', True),
    txt('● 挖得越多，机会累积\n', '#4DE8FF'),
    txt('　但爆率会随进度\n'),
    txt('　缓慢下降，属于正常。\n'),
    txt('　「进度提升」道具可\n'),
    txt('　抵消这种下降。\n\n'),
    txt('● 选对群系\n', '#4DE8FF'),
    txt('　不同群系产出不同。\n\n'),
    txt('● 方块类型有讲究\n', '#4DE8FF'),
    txt('　矿石与深板岩\n'),
    txt('　往往更有惊喜。\n\n'),
    txt('● 护符加成\n', '#4DE8FF'),
    txt('　激活后一段时间\n'),
    txt('　高品质更易出现。\n\n'),
    txt('提示：均衡发展最稳。\n', 'dark_gray', False, True),
]

# 第 11 页：装备图鉴导言 -> 精炼套装获取来源+属性
pages[10] = [
    txt('═══ 精炼套装 ═══\n', '#F6C547', True),
    txt('神话宝箱里的珍藏\n\n', '#B7B7B7'),
    txt('来自：神话护甲宝箱\n', '#FFD84D'),
    txt('部位：头盔·胸甲·\n'),
    txt('　　　护腿·靴子\n\n'),
    txt('属性亮点：\n', '#FFD84D', True),
    txt('· 高额防护与耐久\n'),
    txt('· 套装效果叠加\n'),
    txt('· 精炼属性加成\n\n'),
    txt('集齐四件，\n'),
    txt('气息焕然一新。\n\n'),
    txt('提示：属性可在游戏内\n', 'dark_gray', False, True),
    txt('鼠标悬停查看。\n', 'dark_gray', False, True),
]

# 第 17 页：神话武器 -> 真实武器与获取
pages[16] = [
    txt('═══ 神话武器图鉴 ═══\n', '#F6C547', True),
    txt('传说中的锋芒\n\n', '#B7B7B7'),
    txt('精炼钻石斧\n', '#FF4D4D', True),
    txt('　高攻击，神话武器箱\n'),
    txt('精炼下界合金剑\n', '#FF4D4D', True),
    txt('　锋利强化，神话箱\n'),
    txt('凋零之剑\n', '#FF4D4D', True),
    txt('　凋零效果，神话箱\n'),
    txt('旱地穿甲矛\n', '#FF4D4D', True),
    txt('　穿刺强化，神话箱\n\n'),
    txt('属性与附魔可在游戏内\n'),
    txt('鼠标悬停查看。\n\n'),
    txt('提示：神话可遇不可求。\n', 'dark_gray', False, True),
]

# 第 30 页（进阶心得）改为实用指令汇总
pages[29] = [
    txt('═══ 实用指令 ═══\n', '#F6C547', True),
    txt('在聊天栏输入：\n\n'),
    txt('/trigger mt_stats\n', '#4DE8FF'),
    txt('　查看挖掘统计与排行榜\n\n'),
    txt('/trigger mt_get_book\n', '#4DE8FF'),
    txt('　领取本说明书（60秒冷却）\n\n'),
    txt('/trigger mt_stats_page2\n', '#4DE8FF'),
    txt('　打开说明书第二页\n\n'),
    txt('提示：输入 /trigger mt \n', 'dark_gray', False, True),
    txt('游戏会提示可用指令。\n', 'dark_gray', False, True),
]

BOOK.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
print('book enhanced: author=%s, pages=%d' % (book['author'], len(pages)))
