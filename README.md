# Mine Treasure 26.3 中文智能迁移版

矿山宝藏（Mine Treasure）数据包的 26.3 适配与本地化工程。

## 成品

- `build/MineTreasure-1.6.5-zh-final-26.3.zip` —— 可直接放入 `world/datapacks` 使用

特性：
- 基于上游 1.6.5（26.3）骨架，含上游全部修复（图腾、击退、辰砂/硫磺、名称修复）
- 保留原 fork 的全部自定义：宝箱冷却/刷新、统计排行榜、自定义成就树、指南书、92 个宝箱新增生存物资池
- 尊重原 fork 的删除：5 个破坏领地的作弊器（黑匠/巨型传送门/掠夺者前哨站/传送门房间/废弃传送门）及其引用全部剔除
- 全新中文翻译：4 个子代理两轮翻译 + 润色，贴合中文语境与 MC 国服术语
- 附魔名按原版规范命名，能看懂用途
- 说明书领取统一 60 分钟冷却
- 修复统计读回、掉率路径断裂、排行榜健壮性

## 适配方法论

以官方 1.6.3 为基准做三方对比，把 fork 改动精确分类：

| 类别 | 数量 | 处理 |
|---|---|---|
| 纯翻译改动 | 309 | 不移植（旧机翻错位严重，重做） |
| 机制改动 | 356 | 移植 |
| 新增文件 | 47 | 移植 |
| 删除文件 | 25 | 保持删除 |

以上游 1.6.5 为骨架，只把"用户真正改过的东西"移植过去。详见 `docs/矿山宝藏重新适配报告.md`。

## 构建流程

在包含 `audit_fork`（用户 fork 解压）、`base163`（官方 1.6.3 解压）、`audit_up`（官方 1.6.5 解压）的工作目录下：

```bash
python tools/merge_v4.py          # 以上游为骨架, 移植函数/成就/新增, 剔除删除项
python tools/merge_loot_changes.py # 移植用户对宝箱的条目/池增删
python tools/merge_translations.py # 应用中文翻译
python tools/fix_bugs.py           # 实测 bug 修复集合
```

产物在 `merged_output/`。

## 工具说明

- `converter263.py` —— 26.1→26.3 JSON 结构转换引擎（loot_table/advancement/enchantment/predicate）
- `transplant_zh.py` —— 中文显示串移植（按字段名+序号对齐）
- `strip_hacks.py` —— 剔除对已删除作弊器/rune 的引用
- `merge_v4.py` —— 主构建脚本
- `merge_loot_changes.py` —— 宝箱池/条目差异移植
- `merge_translations.py` —— 翻译应用
- `fix_bugs.py` —— 实测 bug 修复

## 翻译

`translations/` 目录包含：
- `translation_full_zh.json` —— 完整英中词典（1134 条）
- `translation_part{1-4}_polished.json` —— 4 片润色后的翻译
- `ench_rename.json` —— 附魔规范化命名

## 验证

```
Done (167s)!
Loaded 2504 advancements
Registry errors: 0   Parse errors: 0   Unbound refs: 0
```
