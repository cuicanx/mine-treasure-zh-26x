#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""组装 32 页玩家向说明书（26.3 written_book_content 格式）。
- 第 1 卷 基础与宝藏：页 1-10
- 第 2 卷 装备与道具：页 11-22
- 第 3 卷 进阶与尾篇：页 23-32
- 第 2 页目录含可点击 change_page 跳转
"""
from pathlib import Path
import json

ROOT = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46')
WORK = ROOT / 'datapack_inspect/v4_work'

part1 = json.loads((ROOT / 'mine_treasure_book_part1.json').read_text(encoding='utf-8'))
gear = json.loads((ROOT / 'pages_gear.json').read_text(encoding='utf-8'))
advanced = json.loads((ROOT / 'pages_advanced_compact.json').read_text(encoding='utf-8'))

print('pages:', len(part1), len(gear), len(advanced))

# 重写第 2 页目录：加入三卷跳转（页码对应总书）
toc = [
    {"text": "═══ 目录 ═══\n", "color": "#F6C547", "bold": True},
    {"text": "（点击文字即可跳转）\n\n", "color": "dark_gray", "italic": True},
    {"text": "【第一卷 · 宝藏入门】\n", "color": "#FFD84D", "bold": True},
    {"text": "① 基础玩法\n", "color": "#4DE8FF", "underlined": True,
     "click_event": {"action": "change_page", "page": 3}},
    {"text": "② 品质总览\n", "color": "#FFD84D", "underlined": True,
     "click_event": {"action": "change_page", "page": 4}},
    {"text": "③ 普通与稀有\n", "color": "#B7B7B7", "underlined": True,
     "click_event": {"action": "change_page", "page": 5}},
    {"text": "④ 史诗与传说\n", "color": "#FF5CE0", "underlined": True,
     "click_event": {"action": "change_page", "page": 6}},
    {"text": "⑤ 神话宝藏\n", "color": "#FF4D4D", "underlined": True,
     "click_event": {"action": "change_page", "page": 7}},
    {"text": "⑥ 群系导览\n\n", "color": "#4DE8FF", "underlined": True,
     "click_event": {"action": "change_page", "page": 10}},
    {"text": "【第二卷 · 装备道具】\n", "color": "#FFD84D", "bold": True},
    {"text": "⑦ 装备图鉴\n", "color": "#FF5CE0", "underlined": True,
     "click_event": {"action": "change_page", "page": 11}},
    {"text": "⑧ 神话武器\n", "color": "#FF4D4D", "underlined": True,
     "click_event": {"action": "change_page", "page": 17}},
    {"text": "⑨ 符文与护符\n\n", "color": "#4DE8FF", "underlined": True,
     "click_event": {"action": "change_page", "page": 22}},
    {"text": "【第三卷 · 进阶之路】\n", "color": "#FFD84D", "bold": True},
    {"text": "⑩ 图腾与美食\n", "color": "#B7B7B7", "underlined": True,
     "click_event": {"action": "change_page", "page": 23}},
    {"text": "⑪ 成就与统计\n", "color": "#FFD84D", "underlined": True,
     "click_event": {"action": "change_page", "page": 26}},
    {"text": "⑫ 新手贴士\n", "color": "#4DE8FF", "underlined": True,
     "click_event": {"action": "change_page", "page": 29}},
]
part1[1] = toc

pages = part1 + gear + advanced
print('total pages:', len(pages))

# 校验所有 change_page 页码合法
bad = []
for i, page in enumerate(pages, 1):
    comps = page if isinstance(page, list) else [page]
    for c in comps:
        if isinstance(c, dict) and 'click_event' in c:
            ce = c['click_event']
            if ce.get('action') == 'change_page':
                p = ce.get('page')
                if not isinstance(p, int) or not (1 <= p <= len(pages)):
                    bad.append((i, p))
print('bad jump pages:', bad)

# 读取原 inject.json 结构，只替换 pages
inject_path = WORK / 'data/mt/loot_table/inject/inject.json'
data = json.loads(inject_path.read_text(encoding='utf-8'))

def set_pages(o):
    if isinstance(o, dict):
        if 'minecraft:written_book_content' in o:
            o['minecraft:written_book_content']['pages'] = pages
            return True
        if 'written_book_content' in o:
            o['written_book_content']['pages'] = pages
            return True
        for v in o.values():
            if set_pages(v):
                return True
    elif isinstance(o, list):
        for v in o:
            if set_pages(v):
                return True
    return False

if not set_pages(data):
    raise SystemExit('written_book_content not found')

inject_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
print('book written:', inject_path.stat().st_size, 'bytes')
