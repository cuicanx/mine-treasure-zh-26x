#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v11：温和提高收益曲线底噪，适配人均十几万~百万的服务器。
BASE: 0.12 -> 0.14 (120000 -> 140000)
SPAN 保持 0.18 (7200000)

效果（p_scaled，最终概率还要 ×0.0000014 的转换系数）：
  total=10万  t=10  : 264000 (26.4%) -> 284000 (28.4%)
  total=100万 t=100 : 171428 (17.1%) -> 191428 (19.1%)
  total=500万 t=500 : 133333 (13.3%) -> 153333 (15.3%)
"""
from pathlib import Path

WORK = Path(r'C:\Users\21724\WorkBuddy\2026-11-14-13-35-46\datapack_inspect\v4_work')
p = WORK / 'data/mt/function/curve/recalc.mcfunction'
s = p.read_text(encoding='utf-8')
s = s.replace('# p_scaled = 120000 (BASE=0.12) + frac',
              '# p_scaled = 140000 (BASE=0.14) + frac')
s = s.replace('scoreboard players set @s mt.curve_p 120000',
              'scoreboard players set @s mt.curve_p 140000')
p.write_text(s, encoding='utf-8')
print('curve base raised to 0.14')
