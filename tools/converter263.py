"""
Minecraft 26.1 -> 26.3 数据包 JSON 结构转换器
覆盖: loot_table / advancement / predicate / enchantment
用法: 从 build 脚本 import convert_json(obj, kind)
"""
import json

CJK = lambda s: any('\u4e00' <= c <= '\u9fff' for c in s)

# 需要 minecraft: 前缀的条件/提供器类型
NS_TYPES = {
    'entity_scores', 'entity_properties', 'damage_source_properties', 'location_check',
    'random_chance', 'inverted', 'weather_check', 'time_check', 'all_of', 'any_of',
    'value_check', 'int_value_check', 'match_tool', 'reference', 'table_bonus',
    'binomial', 'uniform', 'constant', 'score', 'storage', 'loot_table',
}


def nstype(v):
    if isinstance(v, str) and v in NS_TYPES:
        return 'minecraft:' + v
    return v


def is_range(o):
    """是否为 {min,max} 数值范围 (旧格式)."""
    return (isinstance(o, dict) and ('min' in o or 'max' in o)
            and 'type' not in o and all(k in ('min', 'max') for k in o))


def conv_range(o):
    """{min,max} -> {type:uniform,min,max}."""
    if is_range(o):
        return {'type': 'minecraft:uniform', **o}
    return o


def conv_float_provider(o):
    """旧 score provider -> 26.3 mul(from_int(score), scale)."""
    if not isinstance(o, dict):
        return o
    if o.get('type') == 'minecraft:score' or o.get('type') == 'score':
        scale = o.get('scale', 1)
        target = o.get('target', 'this')
        score = o.get('score')
        base = {'type': 'score', 'target': target, 'score': score}
        if scale == 1:
            return base
        return {'type': 'minecraft:mul', 'inputs': [
            {'type': 'minecraft:from_int', 'input': base}, scale]}
    return o


def conv_condition(o):
    """递归转换 condition 谓词 (26.1 -> 26.3)."""
    if isinstance(o, dict):
        # condition -> type
        if 'condition' in o and 'type' not in o:
            o['type'] = nstype(o.pop('condition'))
        elif 'type' in o:
            o['type'] = nstype(o['type'])

        # entity_properties 的 predicate 内 type(实体ID) -> entity_type
        if o.get('type') == 'minecraft:entity_properties' and isinstance(o.get('predicate'), dict):
            pred = o['predicate']
            if 'type' in pred and 'entity_type' not in pred:
                et = pred.pop('type')
                if isinstance(et, str) and et.startswith('minecraft:'):
                    pred['entity_type'] = et
                else:
                    pred['type'] = et

        # type_specific -> minecraft:type_specific/player
        if 'type_specific' in o:
            ts = o.pop('type_specific')
            if isinstance(ts, dict):
                ts.pop('type', None)
            o['minecraft:type_specific/player'] = ts

        # time_check 需 clock
        if o.get('type') in ('minecraft:time_check', 'time_check') and 'clock' not in o:
            o['clock'] = 'minecraft:overworld'

        # value_check -> int_value_check
        if o.get('type') in ('minecraft:value_check', 'value_check'):
            o['type'] = 'minecraft:int_value_check'
            if isinstance(o.get('value'), dict):
                v = o['value']
                if v.get('type') == 'minecraft:score':
                    v['type'] = 'score'
                v.pop('scale', None)
                v.pop('target', None) if False else None
                # target.this 写法保持
            if 'range' in o:
                o['test'] = o.pop('range')

        # tags[].id 加 #
        if isinstance(o.get('tags'), list):
            for t in o['tags']:
                if isinstance(t, dict) and isinstance(t.get('id'), str) and not t['id'].startswith('#'):
                    t['id'] = '#' + t['id']

        # block_state_property -> match_block (26.3)
        if o.get('type') in ('minecraft:block_state_property', 'block_state_property'):
            block = o.pop('block', None)
            props = o.pop('properties', None)
            o.clear()
            o['type'] = 'minecraft:match_block'
            if block is not None:
                o['blocks'] = block
            if props is not None:
                o['state'] = props

        # recipe -> recipes
        if 'recipe' in o and 'recipes' not in o:
            r = o.pop('recipe')
            o['recipes'] = [r] if isinstance(r, str) else r
        # loot_table -> loot_tables (在条件里)
        if 'loot_table' in o and 'loot_tables' not in o and 'value' not in o:
            o['loot_tables'] = o.pop('loot_table')

        # 数值范围
        for k in ('min', 'max'):
            if k in o and 'type' not in o:
                pass
        for k, v in list(o.items()):
            if k in ('min', 'max') and isinstance(v, (int, float)):
                continue
            if k == 'value' and is_range(v):
                o[k] = conv_range(v)
            else:
                conv_condition(v)
    elif isinstance(o, list):
        for v in o:
            conv_condition(v)


def conditions_to_condition(conditions):
    """conditions:[...] -> condition:{...} (26.3 condition 只能是对象)."""
    if not isinstance(conditions, list):
        conv_condition(conditions)
        return conditions
    conv_condition(conditions)
    if len(conditions) == 1:
        return conditions[0]
    return {'type': 'minecraft:all_of', 'terms': conditions}


def functions_to_modifier(functions):
    """functions:[...] -> modifier (26.3 modifier 可为数组, 保持数组)."""
    conv_condition(functions)
    return functions


def convert_loot_recursive(o, key=None):
    """递归转换 loot table 任意深度: conditions->condition, functions->modifier,
    function->type, count range->uniform, 条件数组->单对象."""
    if isinstance(o, dict):
        # 先处理键重命名 (用新键存储)
        actions = []
        for k, v in o.items():
            if k == 'conditions':
                actions.append(('condition', conditions_to_condition(v)))
            elif k == 'functions':
                actions.append(('modifier', functions_to_modifier(v)))
            elif k == 'condition' and isinstance(v, list):
                actions.append(('condition', conditions_to_condition(v)))
            elif k == 'modifier' and isinstance(v, list):
                # modifier 数组内逐元素处理 function->type
                for m in v:
                    if isinstance(m, dict) and 'function' in m and 'type' not in m:
                        m['type'] = m.pop('function')
                actions.append(('modifier', v))
        for newk, newv in actions:
            if newk not in o or o[newk] != newv:
                o.pop('conditions', None)
                o.pop('functions', None)
                o[newk] = newv
        # function -> type (loot modifier 内). 26.1 用 function 作类型键, 26.3 用 type.
        # 若同时存在 type(旧容器类型, 如 shulker_box), 用 function 覆盖它.
        if 'function' in o:
            fn = o.pop('function')
            o['type'] = fn
        # set_loot_table: 26.1 用 name + type(容器), 26.3 用 loot_table_id
        if o.get('type') == 'minecraft:set_loot_table':
            if 'name' in o and 'loot_table_id' not in o:
                o['loot_table_id'] = o.pop('name')
            o.pop('container', None)
            # 容器类型键(chest/shulker_box 等若残留在别的键) 移除
            for k in ('block', 'entity'):
                if k in o and isinstance(o[k], str) and o[k].startswith('minecraft:'):
                    pass
        # set_enchantments: 每个附魔的等级范围 -> uniform (26.3)
        if 'enchantments' in o and isinstance(o['enchantments'], dict):
            for en, lv in list(o['enchantments'].items()):
                if is_range(lv):
                    o['enchantments'][en] = conv_range(lv)
        # 数值范围 -> uniform (count/value/amount/加成的范围字段)
        for k in ('count', 'value', 'amount', 'damage', 'duration'):
            if k in o and is_range(o[k]):
                o[k] = conv_range(o[k])
        # limit: {min: {min,max}} -> {min: uniform} (26.3)
        if 'limit' in o and isinstance(o['limit'], dict):
            for lk in ('min', 'max'):
                if lk in o['limit'] and is_range(o['limit'][lk]):
                    o['limit'][lk] = conv_range(o['limit'][lk])
            if is_range(o['limit']):
                o['limit'] = conv_range(o['limit'])
        # score provider
        for k in ('value', 'count'):
            if k in o and isinstance(o[k], dict) and o[k].get('type') in ('minecraft:score', 'score'):
                o[k] = conv_float_provider(o[k])
        # 通用条件字段转换
        conv_condition(o)
        # 继续递归所有值
        for v in o.values():
            convert_loot_recursive(v, None)
    elif isinstance(o, list):
        for v in o:
            convert_loot_recursive(v, None)


def convert_loot_table(obj):
    pools = obj.get('pools')
    if not isinstance(pools, list):
        return obj
    for pool in pools:
        if not isinstance(pool, dict):
            continue
        # rolls / bonus_rolls: range -> uniform
        for k in ('rolls', 'bonus_rolls'):
            if k in pool:
                v = pool[k]
                if is_range(v):
                    pool[k] = conv_range(v)
        # binomial.p : score -> mul(from_int(score), scale)
        rolls = pool.get('rolls')
        if isinstance(rolls, dict) and rolls.get('type') in ('minecraft:binomial', 'binomial'):
            p = rolls.get('p')
            if isinstance(p, dict) and p.get('type') in ('minecraft:score', 'score'):
                scale = p.get('scale', 1)
                base = {'type': 'score', 'target': p.get('target', 'this'), 'score': p.get('score')}
                rolls['p'] = {'type': 'minecraft:mul', 'inputs': [
                    {'type': 'minecraft:from_int', 'input': base}, scale]}
        # 递归处理整个 pool
        convert_loot_recursive(pool, None)
    return obj


def is_condition_obj(v):
    """判断是否为条件对象(带 type/condition 或已知谓词字段)."""
    if isinstance(v, dict):
        return ('type' in v or 'condition' in v or
                any(k in v for k in ('predicate', 'scores', 'nbt', 'equipment',
                                     'location', 'items', 'block', 'value', 'chance')))
    return False


def normalize_condition_field(v):
    """条件字段: list -> 单对象/all_of; 裸属性 -> entity_properties."""
    if isinstance(v, list):
        conv_condition(v)
        if len(v) == 1:
            return v[0]
        return {'type': 'minecraft:all_of', 'terms': v}
    if isinstance(v, dict):
        if 'type' in v or 'condition' in v:
            conv_condition(v)
            return v
        # 裸属性 (entity/player 直接写属性) -> entity_properties
        if any(k in v for k in ('nbt', 'equipment', 'predicates', 'location', 'flags', 'effects')):
            conv_condition(v)
            return {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': v}
        conv_condition(v)
    return v


def convert_advancement(obj):
    """26.1 -> 26.3 advancement."""
    criteria = obj.get('criteria')
    if isinstance(criteria, dict):
        for crit in criteria.values():
            if not isinstance(crit, dict):
                continue
            conds = crit.get('conditions')
            if isinstance(conds, dict):
                # 26.3: 除 items 外, 条件字段必须是单对象
                for k in list(conds.keys()):
                    if k in ('items', 'recipes', 'loot_tables'):
                        conv_condition(conds[k])
                        continue
                    conds[k] = normalize_condition_field(conds[k])
                conv_condition(conds)
    add_background(obj)
    return obj


def wrap_player(v):
    """player 条件 -> 26.3 entity_properties."""
    if isinstance(v, list):
        conv_condition(v)
        if len(v) == 1:
            v = v[0]
        else:
            return {'type': 'minecraft:all_of', 'terms': [wrap_player(x) for x in v]}
    if isinstance(v, dict):
        if 'type' in v:
            conv_condition(v)
            return v
        # bare properties
        return {'type': 'minecraft:entity_properties', 'entity': 'this', 'predicate': v}
    return v


def add_background(obj):
    """26.3: 可见根成就必须有 background."""
    if isinstance(obj, dict):
        if 'parent' not in obj and isinstance(obj.get('display'), dict):
            obj['display'].setdefault('background', 'minecraft:gui/advancements/backgrounds/stone')
        for v in obj.values():
            add_background(v)
    elif isinstance(obj, list):
        for v in obj:
            add_background(v)


def convert_enchantment(obj):
    effects = obj.get('effects')
    if isinstance(effects, dict):
        for variants in effects.values():
            if isinstance(variants, list):
                for var in variants:
                    if isinstance(var, dict) and 'requirements' in var:
                        var['requirements'] = conditions_to_condition(var['requirements'])
                    conv_condition(var)
    return obj


def convert_predicate(obj):
    conv_condition(obj)
    if isinstance(obj, list):
        if len(obj) == 1:
            return obj[0]
        return {'type': 'minecraft:all_of', 'terms': obj}
    return obj
