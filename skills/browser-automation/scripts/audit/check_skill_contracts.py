#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_skill_contracts.py —— 技能文档与资产静态契约（离线、只读、零依赖）。

把 SKILL.md 中的自然语言纪律变成可执行红线，防止维护中漂移：
  C1 「全局纪律」唯一权威定义只出现一次
  C2 收尾章节含 post-flight 终检命令与 --ext-id 参数
  C3 SKILL.md 引用的 subskills/*/SKILL.md 文件真实存在
  C4 文档不写随内容漂移的阿拉伯数字计数（如「N 篇文档」「N 个笔记」）
  C5 站点记忆 schema 存在，且召回/写回两处均回指

用法：python scripts/run.py check-contracts
      python scripts/audit/check_skill_contracts.py
退出码：0 = 全过；1 = 存在违例（逐条输出 [FAIL] 与定位）。
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SKILL = ROOT / "SKILL.md"
SCHEMA = ROOT / "site-memory" / "_schema.md"

results = []


def check(cid, desc, ok, detail=""):
    results.append((cid, bool(ok), detail))
    print(("[PASS] " if ok else "[FAIL] ") + cid + " " + desc
          + (("  -> " + detail) if detail and not ok else ""))


def main():
    if not SKILL.is_file():
        check("C0", "SKILL.md 存在", False, str(SKILL))
        return 1
    sk = SKILL.read_text(encoding="utf-8", errors="replace")

    # C1 全局纪律唯一权威定义
    defs = re.findall(r"^##\s+全局纪律（", sk, re.M)
    check("C1", "「全局纪律」唯一权威定义只出现一次", len(defs) == 1,
          f"found={len(defs)}")

    # C2 收尾 post-flight 终检命令
    tail = sk.split("### 收尾：写回记忆 + post-flight 终检")[-1] if "### 收尾：写回记忆 + post-flight 终检" in sk else ""
    ok_pf = ("postflight-tabs-cleanup.mjs" in tail and "--ext-id=" in tail
             and "groups:0" in tail and "junkLeft:0" in tail)
    check("C2", "收尾含 post-flight 终检命令与判据", ok_pf,
          "tail 缺失或命令/判据不完整")

    # C3 subskills 路由表引用的子技能 SKILL.md 全部在位（路径可带家族层级）
    raw_refs = sorted(set(re.findall(r"`((?:[a-z0-9-]+/)+SKILL\.md)`", sk)))
    refs = [r if r.startswith("subskills/") else "subskills/" + r for r in raw_refs]
    missing = [r for r in refs if not (ROOT / r).is_file()]
    check("C3", f"SKILL.md 引用的 subskills 路由文件全部在位（{len(refs)} 项）",
          bool(refs) and not missing, "missing=" + ",".join(missing))

    # C4 不写不稳定计数（阿拉伯数字 + 量词 + 资源名）
    unstable = re.compile(r"\b\d+\s*(?:个|条|篇|份|项|张|套)\s*"
                          r"(?:文档|笔记|工具|脚本|文件|渠道|场景|子技能|站点手册|命令)")
    hits = [(i + 1, m.group()) for i, line in enumerate(sk.splitlines())
            for m in unstable.finditer(line)]
    check("C4", "SKILL.md 不含随内容漂移的阿拉伯数字计数", not hits,
          "; ".join(f"L{n}:{t}" for n, t in hits[:8]))

    # C5 站点记忆 schema 与两处回指
    has_schema = SCHEMA.is_file()
    schema_txt = SCHEMA.read_text(encoding="utf-8", errors="replace") if has_schema else ""
    has_status = all(s in schema_txt for s in ("ok", "title_only", "empty_confirmed"))
    backrefs = sk.count("_schema.md")
    check("C5", "站点记忆 schema 在位、含三态且召回/写回两处回指",
          has_schema and has_status and backrefs >= 2,
          f"schema={has_schema} status={has_status} backrefs={backrefs}")

    failed = sum(1 for _, ok, _ in results if not ok)
    print("---")
    print(f"{len(results) - failed}/{len(results)} PASS" if not failed
          else f"{failed} FAIL / {len(results)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
