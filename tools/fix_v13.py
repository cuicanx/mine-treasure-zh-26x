#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v13：
1) 修复 41 个 display advancement 的 consume_item 谓词（成就一次触发十几个的真正根因）
2) 护符时长：普通30/稀有60/史诗120（传说180不变）
3) 同步说明书护符页文字
4) 宝箱冷却略微提高（20tick -> 30tick）
5) 战利品总数量降10%（uniform max 下调），提高道具占比
"""
from pathlib import Path
import json
import re

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
rep = {}


# ============ 1. 修复 consume_item 谓词（成就根因） ============
def fix_advancements():
    # 从 loot_table 建立 custom_data -> 物品ID 映射
    mapping = {}
    for f in (WORK / 'data/mt/loot_table').rglob('*.json'):
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue

        def walk(o):
            if isinstance(o, dict):
                if o.get('type') == 'minecraft:item' and o.get('name'):
                    item = o['name']
                    for m in o.get('modifier', []) or []:
                        if isinstance(m, dict) and m.get('type') == 'minecraft:set_components':
                            cd = (m.get('components') or {}).get('minecraft:custom_data', {})
                            if isinstance(cd, dict):
                                for k, v in cd.items():
                                    mapping.setdefault(f'{k}:{v}', set()).add(item)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(d)

    n = 0
    failed = []
    for f in (WORK / 'data/mt/advancement').rglob('*.json'):
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        changed = [False]

        for name, crit in d.get('criteria', {}).items():
            if crit.get('trigger') != 'minecraft:consume_item':
                continue
            cond = crit.get('conditions', {})
            item = cond.get('item', {})
            if 'type' not in item:
                continue  # 已正确
            # 从错误结构里提取 custom_data 谓词
            pred = item.get('predicate', {}).get('predicates', {})
            cd = pred.get('minecraft:custom_data', '')
            # 解析 "{rune:\"mt.xxx\"}" 形式（带花括号）
            cd_clean = cd.strip().strip('{}').strip()
            m = re.match(r'([\w:]+):"([^"]+)"', cd_clean)
            if not m:
                failed.append((str(f), cd[:60]))
                continue
            key = f'{m.group(1)}:{m.group(2)}'
            items = mapping.get(key)
            if not items:
                failed.append((str(f), key))
                continue
            # 取第一个物品ID；优先非 music_disc 的具体物品
            item_id = sorted(items)[0]
            for it in sorted(items):
                if it != 'minecraft:music_disc_11':
                    item_id = it
                    break
            # 重建为正确的 item 谓词
            cond['item'] = {
                'items': item_id,
                'predicates': {'minecraft:custom_data': cd}
            }
            changed[0] = True

        if changed[0]:
            f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
            n += 1
    rep['advancements_fixed'] = n
    rep['advancements_failed'] = failed[:10]


# ============ 2. 护符时长 ============
def charms():
    durations = {'common': 30, 'rare': 60, 'epic': 120, 'legendary': 180}
    n = 0
    for charm, sec in durations.items():
        p = WORK / f'data/mt/function/gacha/charm/{charm}_apply.mcfunction'
        s = p.read_text(encoding='utf-8')
        s2, k = re.subn(r'(scoreboard players add @s mt\.luck )\d+',
                        lambda m: m.group(1) + str(sec), s)
        if s2 != s:
            p.write_text(s2, encoding='utf-8')
            n += k
    rep['charm_durations'] = n

    # 说明书护符页（第22页）加入具体时长
    p = WORK / 'data/mt/loot_table/inject/inject.json'
    d = json.loads(p.read_text(encoding='utf-8'))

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

    book = find_book(d)
    page = book['pages'][21]
    # 找到"普通护符"等行，替换为带时长的
    newpage = []
    for c in page:
        t = c.get('text', '') if isinstance(c, dict) else ''
        if t == '普通护符：淡淡的顺遂\n':
            c['text'] = '普通护符：30 秒 lucky\n'
        elif t == '稀有护符：好运更明显\n':
            c['text'] = '稀有护符：60 秒 lucky\n'
        elif t == '史诗护符：惊喜接连而来\n':
            c['text'] = '史诗护符：120 秒 lucky\n'
        elif t == '传说护符：运势如日中天\n':
            c['text'] = '传说护符：180 秒 lucky\n'
        newpage.append(c)
    book['pages'][21] = newpage
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
    rep['book_charm_page'] = 1


# ============ 3. 宝箱冷却 ============
def cooldown():
    p = WORK / 'data/mt/function/treasure/handler.mcfunction'
    s = p.read_text(encoding='utf-8')
    s = s.replace('scoreboard players set @s mt.treasure_cd 20',
                  'scoreboard players set @s mt.treasure_cd 30')
    p.write_text(s, encoding='utf-8')
    rep['cooldown'] = '20 -> 30 tick'


# ============ 4. 战利品数量降10% + 道具占比 ============
def loot_tune():
    n = 0
    for f in (WORK / 'data/mt/loot_table/chests').rglob('*.json'):
        s = f.read_text(encoding='utf-8')
        try:
            d = json.loads(s)
        except Exception:
            continue
        changed = [False]

        def walk(o):
            if isinstance(o, dict):
                # set_count 的 uniform max 降 10%
                if o.get('type') == 'minecraft:uniform' and 'max' in o:
                    mx = o['max']
                    if isinstance(mx, int) and mx > 1:
                        new = max(1, int(mx * 0.9))
                        if new != mx:
                            o['max'] = new
                            changed[0] = True
                # 提高 weapon/tool 类 entry 的 weight（道具占比）
                if o.get('type') == 'minecraft:item' and o.get('name', '').startswith('minecraft:'):
                    nm = o.get('name', '')
                    if any(k in nm for k in ['sword', 'axe', 'pickaxe', 'bow', 'trident', 'hoe', 'shovel']):
                        w = o.get('weight', 1)
                        if isinstance(w, int) and w < 20:
                            o['weight'] = w + 1
                            changed[0] = True
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(d)
        if changed[0]:
            f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
            n += 1
    rep['loot_files_tuned'] = n


if __name__ == '__main__':
    fix_advancements()
    charms()
    cooldown()
    loot_tune()
    print('report:', rep)
