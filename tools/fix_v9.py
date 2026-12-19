#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9：
1) 撤销 v8 的全局刷怪笼扫描（方向错误，影响原版刷怪笼）
2) 直接修正数据包宝箱开出的"刷怪笼"道具 NBT：限速 + 数量上限
3) 补全刷怪笼/刷怪蛋相关道具的翻译
"""
from pathlib import Path
import json

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
rep = {}


def write(rel, s):
    p = WORK / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


# ============ 1. 撤销全局刷怪笼扫描 ============
def undo_v8():
    p = WORK / 'data/mt/function/tick.mcfunction'
    s = p.read_text(encoding='utf-8')
    # 删除 v8 添加的三行
    lines = s.splitlines()
    out = []
    skip = 0
    for i, ln in enumerate(lines):
        if '刷怪笼限速（每 5 秒扫描玩家附近）' in ln:
            skip = 3
            continue
        if skip > 0:
            skip -= 1
            continue
        out.append(ln)
    p.write_text('\n'.join(out) + '\n', encoding='utf-8')
    # 删除生成的函数文件
    f = WORK / 'data/mt/function/items/utility/spawner_limit.mcfunction'
    if f.exists():
        f.unlink()
    rep['undo_v8'] = 1


# ============ 2. 修正刷怪笼道具 NBT ============
def spawner_items():
    LIMITS = {
        'SpawnCount': 2,         # 一次刷 2 只
        'MinSpawnDelay': 70,     # 3.5 秒
        'MaxSpawnDelay': 70,     # 3.5 秒
        'MaxNearbyEntities': 16, # 附近超过 16 只停刷
        'SpawnRange': 4,
        'RequiredPlayerRange': 16,
        'Delay': 70,
    }
    n = 0
    for f in (WORK / 'data/mt/loot_table').rglob('*.json'):
        s = f.read_text(encoding='utf-8')
        if '"minecraft:spawner"' not in s:
            continue
        try:
            d = json.loads(s)
        except Exception:
            continue
        changed = [False]

        def walk(o):
            if isinstance(o, dict):
                if o.get('name') == 'minecraft:spawner':
                    for m in o.get('modifier', []) or []:
                        if m.get('type') == 'minecraft:set_components':
                            bed = m.get('components', {}).get('minecraft:block_entity_data')
                            if bed:
                                bed.update(LIMITS)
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
    rep['spawner_items_fixed'] = n


# ============ 3. 刷怪笼/刷怪蛋翻译 ============
def translations():
    ui = [
        ('Hint: use this on a spawner.', '提示：在刷怪笼上使用。'),
        ('Hint: use this on a spawner', '提示：在刷怪笼上使用'),
        ('use this on a spawner', '在刷怪笼上使用'),
    ]
    n = 0
    for f in (WORK / 'data/mt').rglob('*.json'):
        s = f.read_text(encoding='utf-8')
        s2 = s
        for en, zh in ui:
            s2 = s2.replace(en, zh)
        if s2 != s:
            f.write_text(s2, encoding='utf-8')
            n += 1
    rep['translations'] = n


if __name__ == '__main__':
    undo_v8()
    spawner_items()
    translations()
    print('report:', rep)
