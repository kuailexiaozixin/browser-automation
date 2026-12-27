#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""self-check.py —— 技能自回归门（离线、只读、不启浏览器不杀进程）。

断言面（任一失败 exit=1）：
  S1 SKILL 关键段在位（路由优先级 / 版本锁 / 本地构建+Edge 注册路径 / 扩展 ID / 标签收尾铁律）
  S2 run.py 工具映射完整（TOOLS 非空、install-extension 在列、run.py 可执行 help）
  S3 install 脚本 CheckOnly 离线可跑（调 powershell -CheckOnly，exit=0 且含 'No changes made.'；含 Edge 定位腿断言 S3.4）
  S4 构建链可复现（build.mjs 在位 + dist/manifest.json 在位 + manifest key 钉死 + 关键段含 esbuild 绕法）
  S5 几何纯函数离线可验证（human-move.py 在位 + --dry-run 出航点回执，不碰浏览器）

用法：python scripts/run.py self-check
      python scripts/audit/self-check.py   （直接调）
输出：逐条 PASS/FAIL 到 stdout，末行汇总；全部 PASS exit=0，任一 FAIL exit=1。
只读：不写文件、不启浏览器、不杀进程（S3 调 install 脚本的 -CheckOnly，本身 NoRelaunch 只读）。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # scripts/audit
ROOT = HERE.parent.parent                        # 技能根（browser-automation）
SKILL = ROOT / "SKILL.md"
RUNPY = ROOT / "scripts" / "run.py"
INSTALL = ROOT / "scripts" / "core" / "install-playwright-extension.ps1"
BUILD = ROOT / "playwright-extension" / "build.mjs"
DIST_MANIFEST = ROOT / "playwright-extension" / "dist" / "manifest.json"
EXT_ID = "mmlmfjhmonkocbjadbfplnigmagldckm"

results = []  # (id, desc, ok, detail)


def check(sid, desc, ok, detail=""):
    results.append((sid, desc, bool(ok), detail))
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {sid} {desc}" + (f"  ({detail})" if detail and not ok else ""))


def read_text(p):
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return ""


# ---- S1 SKILL 关键段 -------------------------------------------------------
sk = read_text(SKILL)
check("S1.1", "SKILL 存在", bool(sk), f"len={len(sk)}")
S1_KEYS = {
    "S1.2 路由优先级（extension>channel>cache>cdp）": "extension` > `channel` > `cache` > `cdp`",
    "S1.3 版本锁（playwright-cli 0.1.25）": "@playwright/cli@0.1.25",
    "S1.4 本地构建+Edge 注册路径段": "本地构建 + Edge 注册路径",
    "S1.5 扩展 ID 钉死": EXT_ID,
    "S1.6 不走 esbuild 构建铁律": "不走 esbuild 子进程",
    "S1.7 浏览器生命周期铁律（复用现有、绝不误关）": "浏览器生命周期铁律",
    "S1.8 及时关标签页纪律段": "自己新开的标签页/标签组必须收尾清干净、用完即关",
}
for sid, needle in S1_KEYS.items():
    check(sid, "SKILL 含「" + needle + "」", needle in sk)

# ---- S2 run.py 工具映射 ----------------------------------------------------
run_src = read_text(RUNPY)
check("S2.1", "run.py 存在", bool(run_src))
check("S2.2", "run.py TOOLS 映射含 install-extension", "install-extension" in run_src)
check("S2.3", "run.py 无参默认 CheckOnly 注入", "rest = [\"-CheckOnly\"]" in run_src.replace("'", '"'))
# TOOLS 键无重复（dict 字面量重复键=后者静默覆盖前者，历史坑：check-coverage 曾连写两行）
_tk = re.findall(r'"([\w-]+)"\s*:\s*\(', run_src)
_tdup = [k for k in set(_tk) if _tk.count(k) > 1]
check("S2.5", "run.py TOOLS 无重复键（%d 唯一）" % len(_tk), not _tdup,
      "dup=%s" % _tdup if _tdup else "")
# S2.6 映射里每个目标脚本在位 + .py 语法可解析（防悬空映射 / 语法腐）
import ast
_tool_map = re.findall(r'"([\w-]+)"\s*:\s*\(\s*"([^"]+)"\s*,\s*"(python|node|powershell)"\s*\)', run_src)
_miss, _synbad = [], []
for _name, _rel, _runner in _tool_map:
    _sp = HERE.parent / _rel                       # scripts/<rel>
    if not _sp.is_file():
        _miss.append(_name)
        continue
    if _runner == "python":
        try:
            ast.parse(_sp.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError as _e:
            _synbad.append(( _rel, _e.lineno ))
check("S2.6a", "run.py TOOLS 目标脚本全部在位（%d 项）" % len(_tool_map), not _miss,
      "missing=%s" % _miss if _miss else "")
check("S2.6b", "run.py 映射的 .py 脚本语法可解析", not _synbad,
      "syntax=%s" % _synbad if _synbad else "")
# S2.7 闭世界：scripts/<子目录> 下的脚本集合 ≡ TOOLS 映射的目标集合（双向，防草件与悬空）
# 历史坑：Edge 定位二分期的 dbg2-5.ps1 曾留在 scripts/core/ 里随包发布；
# 且首版判据写成 suffix not in ('py','mjs','ps1')（suffix 带点）⇒ 一个都没扫到、恒 PASS（空洞门）。
_tool_rel = {_rel for _n, _rel, _r in _tool_map}
_disk_rel = set()
for _sub in sorted(d.name for d in (HERE.parent).iterdir() if d.is_dir()):
    for _f in sorted((HERE.parent / _sub).iterdir()):
        if _f.is_file() and _f.suffix.lower().lstrip(".") in ("py", "mjs", "ps1"):
            _disk_rel.add("%s/%s" % (_sub, _f.name))
_orphan = sorted(_disk_rel - _tool_rel)
_dangling = sorted(_tool_rel - _disk_rel)
check("S2.7", "scripts/<子目录> 脚本集合 ≡ TOOLS 映射（扫到 %d 份 / 映射 %d 项）"
      % (len(_disk_rel), len(_tool_rel)),
      bool(_disk_rel) and not _orphan and not _dangling,
      "orphan=%s dangling=%s" % (_orphan, _dangling) if (_orphan or _dangling) else "")
# 跑 help 确认工具可列
try:
    hp = subprocess.run([sys.executable, str(RUNPY), "help"], capture_output=True, text=True,
                        timeout=30, encoding="utf-8", errors="replace")
    tools = len(re.findall(r"^  \w", hp.stdout or "", re.M))
    check("S2.4", f"run.py help 可执行（列 {tools} 工具）", hp.returncode == 0 and tools >= 25,
          f"rc={hp.returncode} tools={tools}")
except Exception as e:
    check("S2.4", "run.py help 可执行", False, repr(e))

# ---- S3 install 脚本 CheckOnly 离线可跑 ----------------------------------
check("S3.1", "install 脚本存在", INSTALL.is_file())
try:
    cp = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                         "-File", str(INSTALL), "-CheckOnly"],
                        capture_output=True, text=True, timeout=60,
                        encoding="utf-8", errors="replace")
    out = (cp.stdout or "") + (cp.stderr or "")
    check("S3.2", "install -CheckOnly 退出 0", cp.returncode == 0, f"rc={cp.returncode}")
    check("S3.3", "CheckOnly 只读确认（No changes made）", "No changes made." in out)
    # Edge 定位腿：注册表 App Paths\msedge.exe 优先（32 位宿主里 GetEnvironmentVariable 取 32 位目录值不可靠）
    check("S3.4", "Edge 定位腿在位（CheckOnly 报 Edge found）",
          "Edge executable found=True" in out,
          "CheckOnly 未报 Edge found=True（Edge 定位腿退化）")
except Exception as e:
    check("S3.2", "install -CheckOnly 可跑", False, repr(e))

# ---- S4 构建链可复现（自动下载上游源码 + Windows 安全构建模板）-------------
# playwright-extension/ 是安装期自动下载的上游源码树，发布树不含该目录；
# 发布树克隆通过「自动下载链」四门（S4.A1~S4.A4）保障端用户可一键构建，而非死路。
BUILD_TEMPLATE = ROOT / "scripts" / "core" / "playwright-extension-build.mjs"
inst_src = read_text(INSTALL)
tpl_src = read_text(BUILD_TEMPLATE)
check("S4.A1", "Windows 安全构建模板在位", BUILD_TEMPLATE.is_file())
check("S4.A2", "构建模板含 esbuild 绕法 + TypeScript 编译器 API",
      ("esbuild: false" in tpl_src or "esbuild:false" in tpl_src) and "transpileModule" in tpl_src)
check("S4.A3", "install 脚本含上游自动下载链（GitHub trees/blobs + Ensure-ExtensionSource）",
      all(k in inst_src for k in ("api.github.com/repos/$upstreamRepo/git/trees/",
                                  "api.github.com/repos/$upstreamRepo/git/blobs/",
                                  "function Ensure-ExtensionSource",
                                  "playwright-extension-build.mjs")))
check("S4.A4", "自动下载链不破坏 CheckOnly 只读语义",
      "function Ensure-ExtensionSource" in inst_src
      and "Ensure-ExtensionSource -TargetDir" not in inst_src.split("if ($CheckOnly)")[0])

_HAS_SRC = BUILD.is_file()
_HAS_BUILD = _HAS_SRC and DIST_MANIFEST.is_file()
if _HAS_SRC and not _HAS_BUILD:
    # 中间态陷阱：含 build.mjs 却缺 dist/ 时 -SkipBuild 不可用；但自动下载链已能重建源码。
    check("S4.0", "构建链中间态（有源码缺 dist）处置明确", False,
          "build.mjs 在位但 dist/manifest.json 缺失：可删掉源码树让 install-extension 自动重下载，或附 dist/")
if _HAS_BUILD:
    check("S4.1", "build.mjs 在位", BUILD.is_file())
    check("S4.2", "dist/manifest.json 在位", DIST_MANIFEST.is_file())
    try:
        m = json.loads(DIST_MANIFEST.read_text(encoding="utf-8", errors="replace"))
        check("S4.3", "manifest key 钉死（非空）", bool(m.get("key")), f"version={m.get('version')}")
    except Exception as e:
        check("S4.3", "manifest 可解析", False, repr(e))
    bld = read_text(BUILD)
    check("S4.4", "build.mjs 含 esbuild 绕法（esbuild:false）", "esbuild: false" in bld or "esbuild:false" in bld)
    check("S4.5", "build.mjs 走 TypeScript 编译器 API", "transpileModule" in bld)
else:
    print("[SKIP] S4 本地构建产物: playwright-extension 源码树不在位（发布树克隆），自动下载链四门已检")

# ---- S5 几何纯函数离线可验证（human-move gen_path 纯函数不碰浏览器）--------
HUMAN_MOVE = ROOT / "scripts" / "extract" / "human-move.py"
check("S5.1", "human-move.py 在位", HUMAN_MOVE.is_file())
try:
    hp2 = subprocess.run([sys.executable, str(RUNPY), "human-move", "--to", "100,200", "--dry-run"],
                        capture_output=True, text=True, timeout=30,
                        encoding="utf-8", errors="replace")
    hjson = json.loads((hp2.stdout or "").strip().splitlines()[-1]) if (hp2.stdout or "").strip() else {}
    ok5 = (hp2.returncode == 0 and hjson.get("ok") is True and hjson.get("dry_run") is True
           and isinstance(hjson.get("points"), list) and len(hjson["points"]) >= 2)
    check("S5.2", "human-move --dry-run 纯几何离线可跑（出航点回执）", ok5,
          f"rc={hp2.returncode} pts={len(hjson.get('points') or [])}")
except Exception as e:
    check("S5.2", "human-move --dry-run 可跑", False, repr(e))

# ---- S6 install 文档与 build 链一致（防 toolbox 再次写「未实跑」漂移）-----
toolbox = read_text(ROOT / "references" / "toolbox.md")
check("S6.1", "toolbox.md 在位", bool(toolbox))
check("S6.2", "toolbox install-extension 行与 build 链一致（已实跑打通，不写「未实跑」）",
      ("已迁 + 实跑打通" in toolbox) and ("未实跑" not in toolbox))

# ---- S8 subskills 文件完整性（files 登记字节/哈希 与实际一致，防子技能漂移）---
import hashlib
skdir = ROOT / "subskills"
_sources_p = skdir / "SOURCES.json"
check("S8.1", "subskills/SOURCES.json 在位可解析", _sources_p.is_file())
try:
    src2 = json.loads(read_text(_sources_p))
    badfiles = []
    total = 0
    for e in src2.get("entries", []):
        base = skdir / e.get("dest", "")
        for f in e.get("files", []):
            p = base / f.get("path", "")
            total += 1
            if not p.is_file():
                badfiles.append((e.get("dest", ""), f.get("path", ""), "missing"))
                continue
            data = p.read_bytes()
            exp_bytes = f.get("bytes")
            exp_sha = (f.get("sha256") or "").lower()
            act_sha = hashlib.sha256(data).hexdigest()
            if exp_bytes and len(data) != exp_bytes:
                badfiles.append((e.get("dest", ""), f.get("path", ""), "bytes"))
            if exp_sha and act_sha != exp_sha:
                badfiles.append((e.get("dest", ""), f.get("path", ""), "sha"))
    check("S8.2", "SOURCES.json files 登记字节/哈希 与磁盘一致（%d 文件）" % total,
          not badfiles, "mism=%s" % badfiles[:5] if badfiles else "")
except Exception as e:
    check("S8.2", "subskills 文件完整性可检", False, repr(e))

# ---- S9 references 跨域 .md 链接可达（相对链接不指向缺失文件，防文档漂移）--
import os as _os
ref_root = ROOT / "references"
_broken = []
_md_files = [p for p in ref_root.rglob("*.md")]
for f in _md_files:
    _dir = f.parent
    for m in re.finditer(r'\]\(([^)#]+\.md)\)', read_text(f)):
        _tgt = m.group(1)
        if _tgt.startswith(("http://", "https://")):
            continue
        _res = _os.path.normpath(_os.path.join(str(_dir), _tgt))
        if not _os.path.exists(_res):
            _broken.append(str(f.relative_to(ROOT)) + " -> " + _tgt)
check("S9.1", "references 跨域 .md 链接全可达（%d 文件扫描）" % len(_md_files),
      not _broken, "broken=%s" % _broken[:5] if _broken else "")

# ---- S10 vendor 家族 references 跨域 .md 链接可达（补 S9 只扫顶层 references/ 的盲区）--
import os as _os10
FAMILIES = ["chrome-devtools-mcp", "cuawright-web", "playwright-cli"]
_fam_files = []
for _fam in FAMILIES:
    _base = ROOT / "subskills" / _fam
    if _base.is_dir():
        _fam_files += [p for p in _base.rglob("*.md")]
_fam_broken = []
for _f in _fam_files:
    _dir = _f.parent
    for _m in re.finditer(r'\]\(([^)#]+\.md)\)', read_text(_f)):
        _t = _m.group(1)
        if _t.startswith(("http://", "https://")):
            continue
        _r = _os10.path.normpath(_os10.path.join(str(_dir), _t))
        if not _os10.path.exists(_r):
            _fam_broken.append(str(_f.relative_to(ROOT)) + " -> " + _t)
check("S10.1", "vendor 家族 references 跨域 .md 链接全可达（%d 文件扫描）" % len(_fam_files),
      not _fam_broken, "broken=%s" % _fam_broken[:5] if _fam_broken else "")


# ---- S12 不写不稳定计数（篇/件/门类自引用数字禁止入文档，正文同步指向清单本体）
import re as _re12
_c12 = _re12.findall(r"\d+\s*(?:篇|件工具|件自带工具|门离线门|门全 PASS|门全在)", sk)
check("S12.1", "SKILL.md 不写篇/件/门类不稳定计数（发现 " + str(len(_c12)) + " 处）", len(_c12) == 0,
      "SKILL.md 出现 %d 处计数形（%s）；体量指向清单本体，不钉数字" % (len(_c12), ", ".join(_c12[:5])))
# ---- S11 文档闭包：refs 无孤岛 / 工具全在 toolbox / subskills 全被 SKILL 提名 ----
# 空洞门教训（S2.7 首版）：判据必须带「扫到多少」的非空断言，否则一个都没扫到也恒 PASS。
_sk_txt = read_text(ROOT / "SKILL.md")
_ref_md = sorted(ref_root.rglob("*.md"))
_ref_txt = {p: read_text(p) for p in _ref_md}
_islands = []
for _p in _ref_md:
    _rel = str(_p.relative_to(ROOT))
    _base = _p.name
    if _rel in _sk_txt or _base in _sk_txt:
        continue
    if any(_base in _t for _q, _t in _ref_txt.items() if _q != _p):
        continue
    _islands.append(_rel)
check("S11.1", "references 无孤岛篇（%d 篇，每篇都能从 SKILL.md 或别的篇走到）" % len(_ref_md),
      len(_ref_md) >= 50 and not _islands, "islands=%s" % _islands[:5] if _islands else "")
# S11.2：run.py 每个工具名都必须在 toolbox.md 里有一行（文档闭包，防「工具加了但文档没跟」）
# 用 _tool_map 里已解析的工具名（S2.6 已核过映射表）
_tb_txt = read_text(ROOT / "references" / "toolbox.md")
_tool_names = [n for n, _rel, _r in _tool_map]
_undoc = [t for t in _tool_names if t not in _tb_txt]
check("S11.2", "run.py 全部 %d 工具都在 toolbox.md 有一行" % len(_tool_names),
      len(_tool_names) >= 25 and not _undoc, "undoc=%s" % _undoc if _undoc else "")
# S11.3：subskills/ 下每个子技能目录名都必须在 SKILL.md 被提名
_sub_dirs = [d for d in sorted((ROOT / "subskills").iterdir()) if d.is_dir()]
_missed = [d.name for d in _sub_dirs if d.name not in _sk_txt]
check("S11.3", "subskills/ 全部 %d 个子技能都在 SKILL.md 被提名" % len(_sub_dirs),
      len(_sub_dirs) >= 2 and not _missed, "missed=%s" % _missed if _missed else "")
# ---- S7 subskills/SOURCES.json 内部一致（entries origin 与 sources 版本对齐）---
check("S7.1", "SOURCES.json 在位可解析", _sources_p.is_file())
try:
    src = json.loads(read_text(_sources_p))
    src_map = {k: v.get("version") for k, v in src.get("sources", {}).items()}
    mism = []
    for e in src.get("entries", []):
        pkg = e.get("package")
        pv = e.get("packageVersion") or e.get("version")
        # origin 形 npm:pkg@ver —— 取 @ 后版本号与 packageVersion 比对
        o = e.get("origin", "")
        if o.startswith("npm:") and pkg:
            # origin 形 npm:<scope>/<name>@ver —— 取最后一个 @ 后版本号（scope 前缀含 @，
            # split('@',1) 会误把 @scope 当分隔点）
            v = o.rsplit("@", 1)[1]
            if v and pv and v != pv:
                mism.append((e.get("dest", ""), o, pv))
        if pkg in src_map and pv and src_map[pkg] and src_map[pkg] != pv:
            mism.append((e.get("dest", ""), "sources:" + src_map[pkg], pv))
    check("S7.2", "SOURCES.json entries 版本与 sources 一致（无 origin/packageVersion 错配）",
          not mism, "mism=%s" % mism if mism else "")
except Exception as e:
    check("S7.2", "SOURCES.json 版本一致可解析", False, repr(e))

# ---- S6 文档与资产静态契约（离线只读；由 check-contracts 工具承载）----------
try:
    cp = subprocess.run([sys.executable, str(HERE / "check_skill_contracts.py")],
                        capture_output=True, text=True, timeout=30,
                        encoding="utf-8", errors="replace")
    for ln in (cp.stdout or "").splitlines():
        if ln.startswith("[FAIL]"):
            print("    " + ln)
    check("S6.1", "SKILL 纪律与路由静态契约（check-contracts）",
          cp.returncode == 0, "rc=%d" % cp.returncode)
except Exception as e:
    check("S6.1", "SKILL 纪律与路由静态契约（check-contracts）", False, repr(e))

# ---- 汇总 -----------------------------------------------------------------
bad = [r for r in results if not r[2]]
print(f"\n=== self-check: {len(results)} checks, {len(bad)} failed ===")
for r in bad:
    print(f"  FAIL {r[0]} {r[1]} :: {r[3]}")
sys.exit(1 if bad else 0)
