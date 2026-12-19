"""
以官方 1.6.3 (base163) 为基准, 精确分类 fork 的改动:
  - pure_translation : 结构相同, 仅字符串(显示文本)不同 -> 不移植, 翻译重做
  - mechanism        : 结构/数值不同 -> 移植
  - added            : fork 新增文件 -> 移植
  - deleted          : fork 相对 base 删除的文件 (如破坏领地 hacks)
"""
from pathlib import Path
import json, collections

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
F = BASE / 'audit_fork'
B = BASE / 'base163'
U = BASE / 'audit_up'

ff = {p.relative_to(F).as_posix(): p for p in F.rglob('*') if p.is_file()}
bf = {p.relative_to(B).as_posix(): p for p in B.rglob('*') if p.is_file()}
uf = {p.relative_to(U).as_posix(): p for p in U.rglob('*') if p.is_file()}


def normalize_strings(o):
    """把所有字符串归一化为占位符, 保留结构. 用于判断是否只是文本改动."""
    if isinstance(o, dict):
        return {k: normalize_strings(v) for k, v in o.items()}
    if isinstance(o, list):
        return [normalize_strings(v) for v in o]
    if isinstance(o, str):
        return '<STR>'
    return o


def norm_mcfunction(text):
    """函数: 归一化字符串内容但保留命令结构/数字."""
    out = []
    for line in text.splitlines():
        # 去掉行尾/注释中的中文, 保留命令关键字和数字
        import re
        s = re.sub(r'[\u4e00-\u9fff]+', 'ZH', line)
        out.append(s)
    return '\n'.join(out)


CJK = lambda s: any('\u4e00' <= c <= '\u9fff' for c in s)

cat = collections.Counter()
detail = collections.defaultdict(list)

changed = [r for r in (set(ff) & set(bf)) if (F / r).read_bytes() != (B / r).read_bytes()]
for rel in changed:
    fp, bp = F / rel, B / rel
    if fp.suffix.lower() == '.json':
        try:
            fo = json.loads(fp.read_text(encoding='utf-8'))
            bo = json.loads(bp.read_text(encoding='utf-8'))
        except Exception:
            cat['json_unreadable'] += 1
            detail['mechanism'].append(rel)
            continue
        if normalize_strings(fo) == normalize_strings(bo):
            # 结构相同, 仅字符串不同 -> 是否纯翻译?
            # 检查差异字符串是否都含中文(fork) vs 英文(base)
            cat['pure_translation'] += 1
            detail['pure_translation'].append(rel)
        else:
            cat['mechanism'] += 1
            detail['mechanism'].append(rel)
    elif fp.suffix.lower() == '.mcfunction':
        try:
            ft = fp.read_text(encoding='utf-8')
            bt = bp.read_text(encoding='utf-8')
        except Exception:
            continue
        # 归一化中文后比较: 相同=纯翻译, 不同=机制
        if norm_mcfunction(ft) == norm_mcfunction(bt):
            cat['pure_translation'] += 1
            detail['pure_translation'].append(rel)
        else:
            cat['mechanism'] += 1
            detail['mechanism'].append(rel)
    else:
        cat['other_changed'] += 1
        detail['mechanism'].append(rel)

added = sorted(set(ff) - set(bf))
deleted = sorted(set(bf) - set(ff))
cat['added'] = len(added)
cat['deleted'] = len(deleted)

print('=== 改动分类 ===')
for k, v in cat.most_common():
    print(f'  {v:5d}  {k}')

print('\n=== 机制改动 按目录 ===')
for k, v in collections.Counter('/'.join(r.split('/')[:4]) for r in detail['mechanism']).most_common(40):
    print(f'  {v:4d}  {k}')

print('\n=== 新增文件 按目录 ===')
for k, v in collections.Counter('/'.join(r.split('/')[:5]) for r in added).most_common(40):
    print(f'  {v:4d}  {k}')

print('\n=== 删除文件 (fork 相对 base) ===')
for r in deleted:
    print('  ', r)

(BASE / 'changes_pure_translation.txt').write_text('\n'.join(sorted(detail['pure_translation'])), encoding='utf-8')
(BASE / 'changes_mechanism.txt').write_text('\n'.join(sorted(detail['mechanism'])), encoding='utf-8')
(BASE / 'changes_added.txt').write_text('\n'.join(added), encoding='utf-8')
(BASE / 'changes_deleted.txt').write_text('\n'.join(deleted), encoding='utf-8')
print('\nwritten')
