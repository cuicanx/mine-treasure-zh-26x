"""
矿山宝藏 三方智能合并 v4 (以上游 1.6.5 为骨架)
=================================================
上游 = 26.3 正确格式 + 官方全部修复(图腾/击退/辰砂硫磺/名称)
fork = 用户改动(机制/数值/新增/删除) + 旧机翻(不移植, 重做)

基准 base163 = 官方 1.6.3, 用于识别"用户真正改了什么"

规则:
  1. 纯翻译文件 -> 上游骨架(英文), 不移植旧中文
  2. 函数(mcfunction) -> fork 版本(用户机制), 仅修 SNBT function:->type:
  3. 机制 JSON -> 上游骨架 + 移植用户数值/条目改动
  4. 新增文件 -> fork 版本(转换 26.3 格式)
  5. 删除文件 -> 从骨架移除 + 清理引用
  6. pack.mcmeta -> 121
"""
from pathlib import Path
import json, shutil, zipfile, collections, sys, re
sys.path.insert(0, r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46')
import converter263 as C
import strip_hacks as SH

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
F = BASE / 'audit_fork'
B = BASE / 'base163'
U = BASE / 'audit_up'
OUTDIR = BASE / 'merged_output'
WORK = BASE / 'v4_work'

CJK = lambda s: any('\u4e00' <= c <= '\u9fff' for c in s)

PURE_TRANS = set((BASE / 'changes_pure_translation.txt').read_text(encoding='utf-8').splitlines())
MECH = set((BASE / 'changes_mechanism.txt').read_text(encoding='utf-8').splitlines())
ADDED = set((BASE / 'changes_added.txt').read_text(encoding='utf-8').splitlines())
DELETED = set((BASE / 'changes_deleted.txt').read_text(encoding='utf-8').splitlines())


def read_json(p):
    return json.loads(p.read_text(encoding='utf-8'))


def write_json(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def fix_snbt(text):
    out = []
    for line in text.splitlines():
        if re.search(r'\b(item\s+modify|data\s+(merge|modify|get|remove))\b', line):
            line = re.sub(r'([{,]\s*)function\s*:', r'\1type:', line)
        out.append(line)
    return '\n'.join(out) + '\n'


def json_kind(rel):
    parts = rel.split('/')
    for p in parts:
        if p == 'enchantment': return 'ench'
        if p == 'advancement': return 'adv'
        if p == 'loot_table': return 'loot'
        if p == 'predicate': return 'pred'
    return None


def convert_fork_only(obj, kind):
    if kind == 'adv': return C.convert_advancement(obj)
    if kind == 'loot': return C.convert_loot_table(obj)
    if kind == 'ench': return C.convert_enchantment(obj)
    if kind == 'pred': return C.convert_predicate(obj)
    return obj


def build():
    if WORK.exists():
        shutil.rmtree(WORK)
    shutil.copytree(U, WORK)  # 骨架 = 上游
    rep = collections.Counter()

    # 1. pack.mcmeta
    meta = read_json(WORK / 'pack.mcmeta')
    desc = meta['pack'].get('description')
    if isinstance(desc, str):
        meta['pack']['description'] = '矿山宝藏 v1.6.5 中文迁移版 (保留宝箱冷却/自定义成就/统计; 已移除破坏领地作弊器)'
    elif isinstance(desc, list) and desc and isinstance(desc[0], dict):
        desc[0]['text'] = '矿山宝藏 v1.6.5 中文迁移版 (保留宝箱冷却/自定义成就/统计; 已移除破坏领地作弊器)'
    write_json(WORK / 'pack.mcmeta', meta)

    # 2. 删除 fork 删除的文件
    for rel in DELETED:
        dp = WORK / rel
        if dp.exists():
            dp.unlink()
            rep['deleted'] += 1

    # 3. 函数: fork 版本 (用户机制)
    for p in list(F.rglob('*.mcfunction')):
        rel = p.relative_to(F).as_posix()
        if rel in DELETED:
            continue
        dp = WORK / rel
        dp.parent.mkdir(parents=True, exist_ok=True)
        # 26.3: item modify / data 里的 SNBT function: -> type:
        txt = p.read_text(encoding='utf-8')
        dp.write_text(fix_snbt(txt), encoding='utf-8')
        rep['func_from_fork'] += 1

    # 3b. 用户成就树: fork 里存在但上游骨架缺失的成就(用户自定义成就树,
    #     上游重组成 display/ 目录), 转换 26.3 格式后加入, 保留用户手写的中文标题
    adv_added = 0
    for fp in (F / 'data/mt/advancement').rglob('*.json'):
        rel = fp.relative_to(F).as_posix()
        if (WORK / rel).exists():
            continue
        try:
            obj = read_json(fp)
            obj = C.convert_advancement(obj)
            write_json(WORK / rel, obj)
            adv_added += 1
        except Exception:
            pass
    rep['user_adv_added'] = adv_added

    # 4. 新增文件: fork 版本 + 格式转换
    for rel in ADDED:
        fp = F / rel
        if not fp.exists():
            continue
        dp = WORK / rel
        dp.parent.mkdir(parents=True, exist_ok=True)
        if fp.suffix.lower() == '.json':
            try:
                obj = read_json(fp)
                obj = convert_fork_only(obj, json_kind(rel))
                write_json(dp, obj)
            except Exception:
                shutil.copy2(fp, dp)
        else:
            shutil.copy2(fp, dp)
        rep['added'] += 1

    # 5. 机制 JSON: 待细化 (先统计)
    #    纯翻译 JSON 保持上游骨架不动; 机制 JSON 用上游骨架(后续按类型移植数值)
    # 6. 剔除被删 hacks 的引用
    for p in list(WORK.rglob('*.json')):
        try:
            obj = read_json(p)
        except Exception:
            continue
        hstats = {'removed_refs': 0}
        new = SH.strip_hack_refs(obj, hstats)
        if hstats['removed_refs']:
            write_json(p, new)
            rep['hack_refs_removed'] += hstats['removed_refs']

    # 7. 打包
    zip_path = OUTDIR / 'MineTreasure-v4-skeleton-upstream.zip'
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(WORK.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(WORK).as_posix())
    print('built:', zip_path)
    print('report:', dict(rep))
    print('files:', len(list(WORK.rglob('*'))))


if __name__ == '__main__':
    build()
