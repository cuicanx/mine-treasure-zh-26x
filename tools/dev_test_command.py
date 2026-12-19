"""
OP 开发者测试指令 (在 v4_work 上执行, 幂等)

功能: 仅 OP (需先 /tag <名字> add mt.dev 授权) 执行 /trigger mt_dev_test 后,
      在头顶生成一组箱子, 涵盖宝箱能开出的所有物品 (去重, 不重样).

实现:
  - 收集所有 loot_table 中出现的 minecraft:item (按 name 去重, 保留首个完整定义)
  - 按 27 个一组分批, 每批生成一个 loot table (每物品独立 pool rolls=1, 保证不重样)
  - 生成 trigger objective mt_dev_test (仅授权玩家可用)
  - 生成 dev/give 函数: 在头顶逐个放置箱子并 loot insert
  - tick_player 检测 trigger 并调用

用法:
  1. 服主: /tag <玩家> add mt.dev
  2. 玩家: /trigger mt_dev_test
"""
from pathlib import Path
import json, collections

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
WORK = BASE / 'v4_work'
rep = collections.Counter()


def read_json(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write_json(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read_text(p):
    return p.read_text(encoding='utf-8')


def write_text(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8')


def collect_items():
    """收集所有 loot_table 中的 item (按 name 去重)"""
    items = {}

    def walk(x):
        if isinstance(x, dict):
            if x.get('type') == 'minecraft:item' and isinstance(x.get('name'), str):
                name = x['name']
                if name not in items:
                    items[name] = x
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    for d in ['chests', 'technical', 'inject', 'custom_items']:
        root = WORK / f'data/mt/loot_table/{d}'
        if not root.exists():
            continue
        for p in root.rglob('*.json'):
            try:
                o = read_json(p)
            except Exception:
                continue
            walk(o)
    return items


def make_item_entry(entry):
    """构造 dev loot table 的单个 entry (去掉原条件, 保证必出)"""
    e = {
        'type': 'minecraft:item',
        'name': entry['name'],
    }
    # 复制 modifier (保留附魔/组件)
    if 'modifier' in entry:
        e['modifier'] = entry['modifier']
    if 'functions' in entry:
        e['modifier'] = entry['functions']
    return e


def build_dev_tables(items):
    """按 27 个一组生成 loot table"""
    names = sorted(items.keys())
    batches = [names[i:i + 27] for i in range(0, len(names), 27)]
    for idx, batch in enumerate(batches, 1):
        # 每个物品一个独立 pool, rolls=1, 保证每种恰好产出一次且不重样
        table = {
            'type': 'minecraft:block',
            'pools': [
                {
                    'rolls': 1,
                    'entries': [make_item_entry(items[n])],
                }
                for n in batch
            ],
        }
        write_json(WORK / f'data/mt/loot_table/dev/all_items_{idx}.json', table)
        rep['dev_tables'] += 1
    return len(batches)


def add_trigger():
    p = WORK / 'data/mt/function/init.mcfunction'
    s = read_text(p)
    line = 'scoreboard objectives add mt_dev_test trigger'
    if line not in s:
        s = s.replace('scoreboard objectives add mt_get_book trigger',
                      'scoreboard objectives add mt_get_book trigger\n' + line, 1)
        rep['trigger_added'] += 1
    write_text(p, s)


def create_dev_functions(num_batches):
    # give 函数: 在头顶放置箱子并 loot insert
    lines = [
        '# OP 开发者测试: 在头顶生成涵盖所有可开出物品的箱子 (不重样)',
        'title @s actionbar {"color":"aqua","text":"正在生成测试宝箱..."}',
        '',
    ]
    for i in range(1, num_batches + 1):
        y = 2 + (i - 1)  # 从 y+2 开始向上堆叠
        lines.append(f'setblock ~ {y} ~ minecraft:chest{{CustomName:{{"text":"测试宝箱 {i}/{num_batches}","color":"aqua"}}}} replace')
        lines.append(f'loot insert ~ {y} ~ loot mt:dev/all_items_{i}')
    lines.append('')
    lines.append('title @s actionbar {"color":"green","text":"已生成 %d 个测试宝箱"}' % num_batches)
    write_text(WORK / 'data/mt/function/dev/give.mcfunction', '\n'.join(lines) + '\n')
    rep['give_fn'] += 1

    # handler: 检测授权 tag
    handler = '''# OP 开发者测试指令 handler
# 仅授权玩家 (tag=mt.dev) 可执行
execute if entity @s[tag=mt.dev] run function mt:dev/give
execute if entity @s[tag=mt.dev] run scoreboard players set @s mt_dev_test 0
execute unless entity @s[tag=mt.dev] run title @s actionbar {"color":"red","text":"权限不足: 需要 OP 授权 (mt.dev 标签)"}
execute unless entity @s[tag=mt.dev] run scoreboard players set @s mt_dev_test 0
'''
    write_text(WORK / 'data/mt/function/dev/handler.mcfunction', handler)
    rep['handler_fn'] += 1


def hook_tick():
    p = WORK / 'data/mt/function/tick_player.mcfunction'
    s = read_text(p)
    if 'mt_dev_test' not in s:
        s = s.rstrip() + '''

# OP 开发者测试指令
execute if entity @s[scores={mt_dev_test=1..}] run function mt:dev/handler
'''
        rep['hook_tick'] += 1
    write_text(p, s)


def enable_trigger():
    p = WORK / 'data/mt/function/player_load.mcfunction'
    s = read_text(p)
    line = 'scoreboard players enable @s mt_dev_test'
    if line not in s:
        s = s.rstrip() + '\n' + line + '\n'
        rep['enable_trigger'] += 1
    write_text(p, s)


if __name__ == '__main__':
    items = collect_items()
    print('collected items:', len(items))
    n = build_dev_tables(items)
    print('dev tables:', n)
    add_trigger()
    create_dev_functions(n)
    hook_tick()
    enable_trigger()
    print('report:', dict(rep))
