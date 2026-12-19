#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修复 26.3 中 `execute if data storage <id> <path> "string"` 解析失败的问题。

根因：Leaf/Paper 26.3 的 execute if/unless data storage 的 NBT 匹配参数
只接受 compound（以 { 开头），不接受裸字符串 tag。
正确写法：把 tier 字符串放进父路径做 compound 匹配：
    data storage mt:treasure data.tier "epic"
  -> data storage mt:treasure data{tier:"epic"}
    data storage mt:gacha tmp.tier "mythical"
  -> data storage mt:gacha tmp{tier:"mythical"}

同时修复构建脚本源与已生成的工作目录文件，保证可复现。
"""
from pathlib import Path
import re
import shutil
import zipfile

ROOT = Path(r"C:\Users\21724\WorkBuddy\2026-11-14-13-35-46")
WORK = ROOT / "datapack_inspect" / "v4_work"
OUT = ROOT / "datapack_inspect" / "merged_output" / "MineTreasure-1.6.5-zh-final-26.3.zip"

FILES = [
    ROOT / "gacha_system.py",
    ROOT / "daily_cap.py",
    ROOT / "gh_repo" / "tools" / "gacha_system.py",
    ROOT / "gh_repo" / "tools" / "daily_cap.py",
    WORK / "data/mt/function/gacha/pity/on_chest.mcfunction",
    WORK / "data/mt/function/gacha/cap/check_downgrade.mcfunction",
    WORK / "data/mt/function/gacha/cap/downgrade_one.mcfunction",
]

TIERS = r"(?:epic|legendary|mythical|rare)"
PAT_TREASURE = re.compile(r'data storage mt:treasure data\.tier ("' + TIERS + r'")')
PAT_TMP = re.compile(r'data storage mt:gacha tmp\.tier ("' + TIERS + r'")')


def patch(text: str):
    text, n1 = PAT_TREASURE.subn(
        lambda m: 'data storage mt:treasure data{tier:' + m.group(1) + '}', text)
    text, n2 = PAT_TMP.subn(
        lambda m: 'data storage mt:gacha tmp{tier:' + m.group(1) + '}', text)
    return text, n1 + n2


def main():
    total = 0
    for f in FILES:
        if not f.exists():
            print(f"[SKIP] missing {f}")
            continue
        old = f.read_text(encoding="utf-8")
        new, n = patch(old)
        if n:
            f.write_text(new, encoding="utf-8")
            total += n
            print(f"[FIX] {f.relative_to(ROOT)} : {n} 处")
        else:
            print(f"[OK ] {f.relative_to(ROOT)} : 无需修改")
    print(f"总计修复 {total} 处")

    # 校验：工作目录中不应再有裸字符串匹配
    leftovers = []
    for f in (WORK / "data/mt/function/gacha").rglob("*.mcfunction"):
        s = f.read_text(encoding="utf-8")
        if re.search(r'data storage (?:mt:treasure data|mt:gacha tmp)\.tier ("' + TIERS + r'")', s):
            leftovers.append(str(f))
    if leftovers:
        raise SystemExit("仍有未修复文件: " + ", ".join(leftovers))

    # 重新打包（保持数据包根目录结构）
    OUT.parent.mkdir(parents=True, exist_ok=True)
    backup = OUT.with_suffix(".zip.bak")
    if OUT.exists():
        shutil.copy2(OUT, backup)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(WORK.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(WORK).as_posix())
    print(f"[PACK] {OUT}  ({OUT.stat().st_size} bytes)")
    with zipfile.ZipFile(OUT) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit(f"压缩包损坏: {bad}")
        names = z.namelist()
        print(f"[CHECK] entries={len(names)} pack.mcmeta={'pack.mcmeta' in names}")


if __name__ == "__main__":
    main()
