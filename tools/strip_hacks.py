"""
从上游骨架中剔除用户对 5 个破坏领地作弊器的引用.
用户在 fork 中删除了这些 hacks 及所有对它们的战利品表引用:
  blacksmith, giant_ruined_portal, pillager_outpost, portal_room, ruined_portal
"""
REMOVED_HACKS = {
    'blacksmith', 'giant_ruined_portal', 'pillager_outpost', 'portal_room', 'ruined_portal'
}

# 用户 fork 里还删除了这两个 rune 战利品表, 同样要剔除引用
REMOVED_LOOT_TABLES = REMOVED_HACKS | {'dripstone_rain', 'sponge_master'}


def strip_hack_refs(obj, stats):
    """递归删除 value 指向被移除 hacks 的 loot_table 条目, 返回新对象."""
    if isinstance(obj, dict):
        # 命中: {type: minecraft:loot_table, value: mt:hacks/xxx}
        if obj.get('type') == 'minecraft:loot_table' and isinstance(obj.get('value'), str):
            v = obj['value']
            if v.startswith('mt:hacks/') or v.startswith('mt:runes/'):
                name = v.split('/', 1)[1]
                if name in REMOVED_LOOT_TABLES:
                    stats['removed_refs'] += 1
                    return None
        new = {}
        for k, val in obj.items():
            r = strip_hack_refs(val, stats)
            if r is None:
                continue
            new[k] = r
        return new
    elif isinstance(obj, list):
        out = []
        for item in obj:
            r = strip_hack_refs(item, stats)
            if r is None:
                continue
            out.append(r)
        return out
    return obj
