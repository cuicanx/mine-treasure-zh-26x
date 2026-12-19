"""
上游 26.3 骨架 + fork 中文显示串移植.
递归遍历两棵树, 按显示字段(text/fallback/title/description/name)的文档顺序,
把 fork 中的中文串填入上游对应槽位.
"""
import json

CJK = lambda s: any('\u4e00' <= c <= '\u9fff' for c in s)
DISPLAY_KEYS = {'text', 'fallback', 'title', 'description', 'name'}


def is_display_text(s):
    """判断是否为可显示的文本(而非资源键/技术标识符)."""
    if not isinstance(s, str):
        return False
    if not s.strip():
        return True  # 空白 lore 行也算显示槽位
    if ':' in s and not CJK(s):  # minecraft:xxx / mt:xxx 资源键
        return False
    if s.startswith(('#', '$', '%')):
        return False
    return True


def display_slots(o, out=None, key=None):
    """返回显示字段值的引用列表(按文档顺序), 排除资源键字段."""
    if out is None:
        out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k in DISPLAY_KEYS and isinstance(v, str) and is_display_text(v):
                out.append((o, k))
            else:
                display_slots(v, out, k)
    elif isinstance(o, list):
        for v in o:
            display_slots(v, out, key)
    return out


def display_values(o):
    """返回显示字段的字符串值(按文档顺序)."""
    return [o[k] for o, k in display_slots(o)]


def transplant(fork_obj, up_obj):
    """把 fork 的中文显示串按字段名+序号填入上游骨架.
    按字段名分组对齐 (text 对 text, lore 对 lore...), 避免跨字段错位.
    """
    # 按字段名分组: {key: [(owner, key, value), ...]}
    def group(o):
        g = {}
        if o is None:
            return g
        # 用一个可变包装遍历, 收集 (owner,key)
        slots = display_slots(o)
        for owner, key in slots:
            g.setdefault(key, []).append((owner, key, owner[key]))
        return g

    fg = group(fork_obj)
    ug = group(up_obj)
    n = 0
    for key, f_items in fg.items():
        u_items = ug.get(key, [])
        if not u_items:
            continue
        # fork 中该字段的中文串
        zh = [v for _, _, v in f_items if CJK(v)]
        if not zh:
            continue
        # 填入上游同字段槽位(按序), 只填非中文的
        zi = 0
        for owner, k, v in u_items:
            if zi >= len(zh):
                break
            if not CJK(v) and is_display_text(v):
                owner[k] = zh[zi]
                zi += 1
                n += 1
    return up_obj, n
