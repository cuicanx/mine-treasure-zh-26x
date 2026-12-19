"""
护符次数上限提升 + 持续时间降低 (在 v4_work 上执行, 幂等)

用户要求: 传说护符每天上限 3 次 (原 1 次), 其他稀有度相应调整,
          上限提高的同时持续时间适当降低.

调整方案 (次数 ×3, 时长约 ÷2):
  普通: 5 次/天 → 15 次/天, 时长 20秒 → 12秒
  稀有: 3 次/天 → 9 次/天,  时长 90秒 → 50秒
  史诗: 2 次/天 → 6 次/天,  时长 240秒 → 130秒
  传说: 1 次/天 → 3 次/天,  时长 450秒 → 240秒

设计意图: 提高使用频率但缩短单次持续, 总覆盖时间大致相当,
          使护符收益更分散, 避免一次性长时间堆叠导致的暴利峰值.
"""
from pathlib import Path
import collections

BASE = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect')
WORK = BASE / 'v4_work'
rep = collections.Counter()

# 新参数: (每日上限, 持续秒数)
PARAMS = {
    'common': (15, 12),
    'rare': (9, 50),
    'epic': (6, 130),
    'legendary': (3, 240),
}


def read_text(p):
    return p.read_text(encoding='utf-8')


def write_text(p, s):
    p.write_text(s, encoding='utf-8')


def adjust_limits():
    import re
    for charm, (limit, duration) in PARAMS.items():
        p = WORK / f'data/mt/function/mechanics/charm/{charm}/use.mcfunction'
        s = read_text(p)
        # 替换 "matches N.." 为新上限 (两处: 提示行 + 执行行)
        s = re.sub(
            rf'(score @s mt\.charm_{charm}_d matches )\d+(\.\.)',
            rf'\g<1>{limit}\g<2>',
            s,
        )
        write_text(p, s)
        rep['limits_adjusted'] += 1


def adjust_durations():
    import re
    for charm, (limit, duration) in PARAMS.items():
        p = WORK / f'data/mt/function/gacha/charm/{charm}_apply.mcfunction'
        s = read_text(p)
        s = re.sub(
            r'(scoreboard players add @s mt\.luck )\d+',
            rf'\g<1>{duration}',
            s,
        )
        write_text(p, s)
        rep['durations_adjusted'] += 1


if __name__ == '__main__':
    adjust_limits()
    adjust_durations()
    print('report:', dict(rep))
