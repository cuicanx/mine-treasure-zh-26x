"""
把用户对 chest 战利品表的条目增删/数值改动移植到上游骨架.
方法: 以 base163 为基准, 找出 fork 的条目增删; 在上游骨架中应用同样增删.
"""
from pathlib import Path
import json, collections, sys
sys.path.insert(0, r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46')
import converter263 as C

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
F = BASE / 'audit_fork'
B = BASE / 'base163'
WORK = BASE / 'v4_work'


def read_json(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write_json(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def entry_sig(e):
    """条目签名: name 或 value (loot_table 引用)."""
    return e.get('name', e.get('value', ''))


def entry_counts(o):
    c = collections.Counter()
    for p in o.get('pools', []):
        for e in p.get('entries', []):
            c[entry_sig(e)] += 1
    return c


def build():
    # 直接遍历全部 chest 表, 不依赖分类清单(避免 pure_translation 类里混入的 pool 差异被漏掉)
    mech = [p.relative_to(F).as_posix() for p in (F / 'data/mt/loot_table/chests').rglob('*.json')]
    rep = collections.Counter()
    for rel in mech:
        fp, bp, wp = F / rel, B / rel, WORK / rel
        if not (fp.exists() and bp.exists() and wp.exists()):
            continue
        try:
            fo = read_json(fp)
            bo = read_json(bp)
            wo = read_json(wp)
        except Exception:
            continue
        # 情况A: fork 比 base 多出整个 pool -> 整 pool 追加到骨架
        if len(fo.get('pools', [])) > len(bo.get('pools', [])):
            extra_pools = fo['pools'][len(bo['pools']):]
            for ep in extra_pools:
                nep = json.loads(json.dumps(ep))
                # pool 顶层 rolls/bonus_rolls: {min,max} -> uniform (26.3)
                for k in ('rolls', 'bonus_rolls'):
                    if k in nep and C.is_range(nep[k]):
                        nep[k] = C.conv_range(nep[k])
                C.convert_loot_recursive(nep)
                wo.setdefault('pools', []).append(nep)
                rep['pools_added'] += 1
            write_json(wp, wo)
            rep['files_changed'] += 1
            continue

        # 情况B: pool 数相同, 处理条目增删
        fc = entry_counts(fo)
        bc = entry_counts(bo)
        added_sigs = fc - bc   # 用户新增的条目 name
        removed_sigs = bc - fc # 用户删除的条目 name
        if not added_sigs and not removed_sigs:
            continue

        # 收集 fork 里这些新增条目的完整定义(26.1), 任一 pool
        fork_added_entries = []
        seen = collections.Counter()
        for p in fo.get('pools', []):
            for e in p.get('entries', []):
                sig = entry_sig(e)
                if sig in added_sigs and seen[sig] < added_sigs[sig]:
                    fork_added_entries.append(e)
                    seen[sig] += 1


        # 在骨架里删除用户删掉的条目 (按签名计数)
        to_remove = collections.Counter()
        for sig, n in removed_sigs.items():
            to_remove[sig] = n
        for pool in wo.get('pools', []):
            new_entries = []
            for e in pool.get('entries', []):
                sig = entry_sig(e)
                if sig in to_remove and to_remove[sig] > 0:
                    to_remove[sig] -= 1
                    rep['entries_removed'] += 1
                    continue
                new_entries.append(e)
            pool['entries'] = new_entries

        # 在骨架里追加用户新增的条目(转 26.3 格式)
        if fork_added_entries and wo.get('pools'):
            target = wo['pools'][0]  # 追加到第一个 pool
            for e in fork_added_entries:
                # 转成 26.3: functions->modifier, function->type, 范围->uniform
                ne = json.loads(json.dumps(e))
                C.convert_loot_recursive(ne)
                target.setdefault('entries', []).append(ne)
                rep['entries_added'] += 1

        write_json(wp, wo)
        rep['files_changed'] += 1

    print('report:', dict(rep))


if __name__ == '__main__':
    build()
