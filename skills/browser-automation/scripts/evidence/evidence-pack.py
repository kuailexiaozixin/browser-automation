#!/usr/bin/env python3
"""evidence-pack.py - 把散落的截图/录制/trace 按步骤整理成证据报告目录。

用途：落地"缺陷复现 / 录制证据链"判据——每个问题配编号步骤 + 对应证据文件，
生成结构化的报告目录与清单 md，让人无需打开浏览器即可按图复现。
只使用 Python 标准库，只读源目录、只写目标目录，不改动原始证据文件（复制而非移动）。

输入的 steps.json 形如：
  {
    "title": "问题标题",
    "steps": [
      {"n": 1, "desc": "打开页面", "files": ["/path/to/01.png"]},
      {"n": 2, "desc": "点击提交", "files": ["/path/to/02.png", "/path/to/clip.webm"]}
    ]
  }

输出目录结构：
  <out>/
    manifest.md        # 步骤 + 相对证据路径 + 校验值
    evidence/          # 复制进来的证据文件（按步骤前缀重命名）
    index.json         # 机器可读清单

用法：
  python evidence-pack.py steps.json --out ./report
  python evidence-pack.py steps.json --out ./report --title "覆盖标题"
"""
import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def pack(steps_data, out_dir, title_override=None):
    title = title_override or steps_data.get("title") or "证据报告"
    steps = steps_data.get("steps", [])
    out = Path(out_dir)
    ev = out / "evidence"
    ev.mkdir(parents=True, exist_ok=True)

    manifest = ["# " + str(title), ""]
    manifest.append(f"生成时间：{datetime.now(timezone.utc).replace(tzinfo=None).isoformat()}Z")
    manifest.append("")
    index = {"title": title, "steps": [], "generatedAt": datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z"}
    copied = 0

    for step in sorted(steps, key=lambda s: s.get("n", 0)):
        n = step.get("n", "?")
        desc = step.get("desc", "")
        manifest.append(f"## 步骤 {n}：{desc}")
        entry = {"n": n, "desc": desc, "files": []}
        for f in step.get("files", []):
            src = Path(f)
            if not src.is_file():
                manifest.append(f"- (缺失) {f}")
                entry["files"].append({"source": str(f), "missing": True})
                continue
            suffix = src.suffix.lower() or ".bin"
            name = f"step{n:02d}_{copied:02d}{suffix}" if isinstance(n, int) else f"step_{copied:02d}{suffix}"
            dst = ev / name
            shutil.copy2(src, dst)
            copied += 1
            rel = f"evidence/{name}"
            manifest.append(f"- [{name}]({rel}) · sha256={sha256(dst)[:16]}…")
            entry["files"].append({"path": rel, "sha256": sha256(dst), "bytes": dst.stat().st_size})
        manifest.append("")
        index["steps"].append(entry)

    (out / "manifest.md").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "out": str(out), "steps": len(index["steps"]), "files": copied}


def main():
    ap = argparse.ArgumentParser(description="把截图/录制/trace 按步骤整理成证据报告目录")
    ap.add_argument("steps", help="步骤描述 JSON 文件")
    ap.add_argument("--out", required=True, help="输出报告目录")
    ap.add_argument("--title", default=None, help="覆盖报告标题")
    args = ap.parse_args()
    try:
        data = json.loads(Path(args.steps).read_text(encoding="utf-8"))
        result = pack(data, args.out, args.title)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
