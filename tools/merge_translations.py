"""合并 4 份翻译, 校验完整性, 应用到 v4_work 骨架."""
from pathlib import Path
import json, sys
sys.path.insert(0, r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46')
import transplant_zh as T

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
WORK = BASE / 'v4_work'

# 合并翻译
trans = {}
for i in range(1, 5):
    src = BASE / f'translation_part{i}.json'
    zh = BASE / f'translation_part{i}_polished.json'
    s = json.loads(src.read_text(encoding='utf-8'))
    z = json.loads(zh.read_text(encoding='utf-8'))
    missing = set(s) - set(z)
    extra = set(z) - set(s)
    print(f'part{i}: src={len(s)} zh={len(z)} missing={len(missing)} extra={len(extra)}')
    if missing or extra:
        print('  MISSING sample:', list(missing)[:5])
        print('  EXTRA sample:', list(extra)[:5])
    trans.update(z)

print('total translations:', len(trans))
(BASE / 'translation_full_zh.json').write_text(json.dumps(trans, ensure_ascii=False, indent=2), encoding='utf-8')


# 应用翻译到骨架: 递归替换显示字段里的英文
def apply(obj, stats):
    for owner, key in T.display_slots(obj):
        v = owner[key]
        if v in trans:
            owner[key] = trans[v]
            stats['replaced'] += 1
        elif v.strip() and not T.CJK(v) and sum(c.isalpha() for c in v) >= 4:
            if not v.startswith(('minecraft:', 'mt:', '#', '$', '%')):
                stats['untranslated'] += 1
                if stats['untranslated'] <= 20:
                    stats['samples'].append(v)
    return obj


stats = {'replaced': 0, 'untranslated': 0, 'samples': []}
for p in list(WORK.rglob('*.json')):
    try:
        obj = json.loads(p.read_text(encoding='utf-8'))
    except Exception:
        continue
    before = json.dumps(obj, ensure_ascii=False)
    new = apply(obj, stats)
    after = json.dumps(new, ensure_ascii=False)
    if before != after:
        p.write_text(json.dumps(new, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

print('replaced strings:', stats['replaced'])
print('untranslated:', stats['untranslated'])
for s in stats['samples']:
    print('  UNZH:', s)
