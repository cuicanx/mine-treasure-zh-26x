# 矿山宝藏 26.3 实测 Bug 修复报告

## 已修复的问题

### 1. 掉率异常（开箱物品极少、几乎只有面包）✅
**根因**：上游 1.6.5 宝箱表的 rolls 读取 `mt:settings` 的 `3.initial` 路径，而用户 fork 的设置函数写入的是 `loot_table_rolls.initial`。两者不匹配 → rolls 读到不存在值 → 默认极小 → 几乎不开东西，只剩基础条目（面包）。

**修复**：95 个宝箱表的路径统一为 `loot_table_rolls.initial`，与设置函数一致。

### 2. 统计榜首假数据 / 在线玩家 Top10 bug ✅
**根因**：玩家进服时 `database/set` 把 storage 里的统计数据清零，但读回逻辑只在离服时（`name/check`）触发，导致宝藏计数、挖掘数在重进后丢失。另外 `player_load` 里 5 行"自己读自己写"是无效 no-op。

**修复**：
- 新建 `database/load.mcfunction`，从 storage 读回 8 项统计
- `player_load` 在清零前先 `database/get` + `database/load`
- 删除无效 no-op
- 榜首并列时取最近玩家（`sort=nearest`，避免随机）
- 统计面板榜首后追加显示其具体数量（原来只显示玩家名，无法验证真假）

### 3. 首次挖掘弹两个"矿山宝藏"进度 ✅
**根因**：数据包里有两套成就树并存——用户 fork 的 `treasure_advancements/root.json`（标题"矿山宝藏"）和上游的 `display/_stats/root.json`（标题也是"矿山宝藏"），且两树有大量同名成就。同一事件触发两套成就，各弹一个 toast。

**修复**：删除上游 `display/` 整棵成就树（261 个），只保留用户自己的成就树。成就数从 2504 降到 2243，无悬空 parent 引用。

### 4. 说明书领取机制不统一 ✅
**根因**：两套系统——指令 `/trigger mt_get_book` 是 60 秒冷却，界面按钮 `/trigger mt_claim_guide` 用"游戏内累计时长/天"算法，实际约 56 分钟且受整数截断影响。

**修复**：统一为 60 分钟（72000 tick）：
- `book/give` 冷却从 1200 tick 改为 72000 tick
- `guide/claim` 改为走统一冷却系统
- 所有提示文案统一为"60分钟冷却"

### 5. 附魔书命名看不懂 ✅
**根因**：之前润色把附魔名当成成就名来"有趣化"，产生了"半条命3""监守者杀手！""野蛮之力！"等梗名/喊话名。

**修复**：4 个子代理之一按原版规范重命名 46 个附魔：
- 梗名改用途名：半条命3→锋利强化、监守者杀手！→监守者克星、2秒窗口期→手雷
- 去除感叹号/省略号
- 11 个空名按 ID 补全：地刺、超级钻探、治疗花朵、动能冲击、死灵术、紧迫感等
- 保留 26 个原本就清晰的名字

### 6. 名称缩写 ✅
`[矿山]` 前缀统一为 `[矿山宝藏]`。

### 7. 说明书翻译 ✅
用户 fork 的旧机翻按序号严重错位（英文"0.6 Attack Speed"对应旧中文"8 攻击伤害"），已完全按英文原文重译 + 4 个子代理润色，贴合中文语境与 MC 国服术语，1134 条词典、替换 5597 处、残留英文 0。

## 验证结果

```
Done (167s)!
Loaded 2243 advancements
Registry errors: 0   Parse errors: 0   Unbound refs: 0
```

## GitHub

仓库：https://github.com/cuicanx/mine-treasure-zh-26x
- 构建流程、翻译词典、成品数据包、报告均已上传
- 2 次提交（初始 + bug 修复）

## 待用户实测确认

- **统计读回**：修复逻辑已就位（storage NBT 验证过 UUID 路径一致），但需要玩家实际进服→挖宝藏→退出→重进，确认计数保留。
- **掉率**：路径已修复，需要实测确认开箱数量恢复正常。

## 文件

- 最终数据包：`datapack_inspect/merged_output/MineTreasure-1.6.5-zh-final-26.3.zip`
- 已部署：`D:\正式服测试\world\datapacks\`
- 修复脚本：`fix_bugs.py`（幂等，可重复运行）
