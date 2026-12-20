#!/usr/bin/env python3
"""browser-automation · 工作流第一项：自动检测。

职责：只做「读取现实」——识别系统 / 浏览器 / Python / Node.js 环境，
探测七件套与 PlayWright Extension 的安装与版本，核对 subskills 新旧，
输出结构化 JSON（事实 + 路由建议 + 安装/更新指引），供上层决策。

设计约束（对应第一项要求）：
  - 仅依赖 Python 标准库，不引入任何第三方自动化工具，不下载/安装浏览器。
  - 所有路径、版本、可用性一律运行时探测；本文件不写死任何用户机器的值。
  - 优先复用用户已有环境，优先本地已装 Edge；非必要不下载。

用法：
  python scripts/detect.py                 # 完整检测（默认，只读）
  python scripts/detect.py extension       # 单独自动检测 PlayWright Extension（是否安装/token/建议）
  python scripts/detect.py install         # 自动安装检测到的缺失工具（仅四件）
  python scripts/detect.py update           # 升级过时的可升级工具后复检
  python scripts/detect.py sync-subskills   # 检测并按安装包字节刷新过时的子技能
  python scripts/detect.py help             # 打印工具实时帮助的调用方式（不复制文档）
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SUBSKILLS = ROOT / "subskills"
SOURCES = SUBSKILLS / "SOURCES.json"
EXT_ID = "mmlmfjhmonkocbjadbfplnigmagldckm"

# 七件套 + 两个运行时。pkg 为 npm 包名；py 为 Python 模块名。
TOOLS = {
    "playwright":          {"kind": "python", "py": "playwright", "bins": []},
    "playwright-cli":      {"kind": "npm", "pkg": "@playwright/cli", "bins": ["playwright-cli"]},
    "playwright-mcp":      {"kind": "npm", "pkg": "@playwright/mcp", "bins": ["playwright-mcp"]},
    "playwright-test":     {"kind": "npm", "pkg": "@playwright/test", "bins": []},
    "chrome-devtools-mcp": {"kind": "npm", "pkg": "chrome-devtools-mcp", "bins": ["chrome-devtools", "chrome-devtools-mcp"]},
}
# PlayWright Extension 由用户在浏览器商店安装，agent 不代装；这里只探测。

VER = re.compile(r"(\d+\.\d+(?:\.\d+)?(?:[-+][0-9A-Za-z.\-]+)?)")


def ver(text: str) -> str | None:
    m = VER.search(text or "")
    return m.group(1) if m else None


def run(cmd: list[str], timeout: int = 25) -> dict:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return {"rc": p.returncode, "out": (p.stdout or "").strip(), "err": (p.stderr or "").strip()}
    except FileNotFoundError:
        return {"rc": 127, "out": "", "err": "command not found"}
    except subprocess.TimeoutExpired:
        return {"rc": 124, "out": "", "err": "timeout"}


def which(names: list[str]) -> str | None:
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    return None


def cmp_ver(a: str | None, b: str | None) -> int:
    """粗略版本比较：a>b 返回 1，a<b 返回 -1，相等 0。仅用于新旧判断。"""
    def nums(v):
        return [int(x) if x.isdigit() else 0 for x in re.split(r"[.\-+]", ver(v) or "0")]
    if not a: return -1 if b else 0
    if not b: return 1
    x, y = nums(a), nums(b)
    for i in range(max(len(x), len(y))):
        xi = x[i] if i < len(x) else 0
        yi = y[i] if i < len(y) else 0
        if xi != yi:
            return 1 if xi > yi else -1
    return 0


# ---------- 运行时 ----------
def probe_node() -> dict:
    node = which(["node"])
    npm = which(["npm"])
    npx = which(["npx"])
    nv = ver(run([node, "--version"])["out"]) if node else None
    return {
        "node": node, "nodeVersion": nv, "nodeMajor": int(nv.split(".")[0]) if nv else None,
        "npm": npm, "npx": npx,
    }


def probe_python() -> dict:
    py = sys.executable
    pv = ver(run([py, "--version"])["out"])
    return {"executable": py, "version": pv}


def npm_global_root(node_env: dict) -> str | None:
    if not node_env.get("npm"):
        return None
    r = run([node_env["npm"], "root", "-g"])
    return r["out"] if r["rc"] == 0 and r["out"] else None


# ---------- 浏览器 ----------
def browser_candidates() -> dict:
    s = platform.system()
    home = Path.home()
    if s == "Windows":
        pfs = {os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")}
        pfs = {p for p in pfs if p}
        edge = [f"{p}\\Microsoft\\Edge\\Application\\msedge.exe" for p in pfs]
        chrome = [f"{p}\\Google\\Chrome\\Application\\chrome.exe" for p in pfs]
    elif s == "Darwin":
        edge = [str(home / "Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
        chrome = [str(home / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    else:
        edge = ["/usr/bin/microsoft-edge", "/usr/bin/microsoft-edge-stable"]
        chrome = ["/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
                  "/usr/bin/chromium", "/usr/bin/chromium-browser"]
    return {"edge": edge, "chrome": chrome}


def exe_version(exe: str | None) -> str | None:
    if not exe:
        return None
    if platform.system() == "Windows":
        ps = which(["powershell", "powershell.exe"])
        if ps:
            cmd = ("(Get-Item -LiteralPath '%s').VersionInfo.ProductVersion" % exe.replace("'", "''"))
            r = run([ps, "-NoProfile", "-NonInteractive", "-Command", cmd], timeout=30)
            return ver(r["out"])
    return ver(run([exe, "--version"], timeout=15)["out"])


def first_existing(paths: list[str]) -> str | None:
    for p in paths:
        if p and Path(p).is_file():
            return p
    return None


def probe_browsers() -> dict:
    c = browser_candidates()
    edge = first_existing(c["edge"])
    chrome = first_existing(c["chrome"])
    preferred = edge or chrome  # Edge 优先
    return {
        "edge": edge, "chrome": chrome,
        "preferredExe": preferred,
        "preferredChannel": "msedge" if edge else ("chrome" if chrome else None),
        "version": exe_version(preferred),
    }


# ---------- PlayWright Extension ----------
def _running_user_data_dirs() -> list[tuple[str, Path]]:
    """从运行中浏览器进程的命令行解析真实 --user-data-dir。

    这是最可靠的来源：环境变量 LOCALAPPDATA/USERPROFILE 在沙箱或重定向环境下
    可能指向假目录（实测：进程用 C:\\Users\\<真实用户>\\...，环境变量被重定向），
    只看环境变量会漏检用户日常浏览器里已装的 Extension。
    Windows 上 --user-data-dir 常出现在 crashpad 子进程而非主进程，所以要扫全部进程。
    """
    found: list[tuple[str, Path]] = []
    names = ("msedge.exe", "chrome.exe") if platform.system() == "Windows" else ("msedge", "chrome", "chromium")
    try:
        if platform.system() == "Windows":
            import subprocess as _sp
            ps = _sp.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "Get-CimInstance Win32_Process -Filter \"name='msedge.exe' or name='chrome.exe'\" | "
                 "ForEach-Object { $_.CommandLine }"],
                capture_output=True, text=True, timeout=15, encoding="utf-8", errors="replace")
            lines = ps.stdout.splitlines()
        else:
            r = run(["ps", "-eo", "args", "--no-headers"], timeout=15)
            lines = r["out"].splitlines()
    except Exception:
        lines = []
    for ln in lines:
        low = ln.lower()
        if not any(n in low for n in names):
            continue
        # 值形态多样（实测）：`--user-data-dir=C:\...\Edge\User Data" /prefetch:4`
        # （值以引号收尾、开头无引号；路径含空格 "User Data"）。统一取等号后整段，
        # 先按引号切第一段，无引号再按空格切第一段。不要用反向引用 group，
        # 否则可选引号为空时会把 "User Data" 从空格截断成 "User"。
        m = re.search(r'--user-data-dir=(.+)', ln)
        if not m:
            continue
        tail = m.group(1).strip()
        val = tail.split('"', 1)[0] if '"' in tail else tail.split(" ", 1)[0]
        val = val.strip().strip('"')
        if not val:
            continue
        p = Path(val)
        if not p.is_dir():
            continue
        channel = "msedge" if "msedge" in low else "chrome"
        found.append((channel, p))
    return found


def extension_token() -> tuple[str, str]:
    """探测 PlayWright Extension 认证 token，返回 (source, value)。

    先看当前进程环境；Windows 上再看用户级持久化环境（setx 写入注册表，
    只有设置之后启动的进程才继承——本进程可能是设置前启动的，需主动读）。
    """
    key = "PLAYWRIGHT_MCP_EXTENSION_TOKEN"
    v = os.environ.get(key)
    if v:
        return "process", v
    if platform.system() == "Windows":
        try:
            r = run(["powershell", "-NoProfile", "-Command",
                     f"[Environment]::GetEnvironmentVariable('{key}','User')"], timeout=15)
            lines = (r.get("out") or "").strip().splitlines()
            if lines and lines[0].strip():
                return "user-persisted", lines[0].strip()
        except (OSError, ValueError):
            pass
    return "none", ""


def user_data_dirs() -> list[tuple[str, Path]]:
    """候选 user-data-dir：运行中进程（真实）优先，环境变量路径兜底。去重。"""
    candidates = _running_user_data_dirs()
    s = platform.system()
    if s == "Windows":
        la = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
        up = Path(os.environ.get("USERPROFILE", Path.home()))
        candidates += [
            ("msedge", la / "Microsoft/Edge/User Data"),
            ("chrome", la / "Google/Chrome/User Data"),
            ("msedge", up / "AppData/Local/Microsoft/Edge/User Data"),
            ("chrome", up / "AppData/Local/Google/Chrome/User Data"),
        ]
    elif s == "Darwin":
        app = Path.home() / "Library/Application Support"
        candidates += [("msedge", app / "Microsoft Edge"), ("chrome", app / "Google/Chrome")]
    else:
        cfg = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        candidates += [("msedge", cfg / "microsoft-edge"), ("chrome", cfg / "google-chrome")]
    seen, out = set(), []
    for channel, d in candidates:
        key = str(d).lower()
        if key not in seen:
            seen.add(key)
            out.append((channel, d))
    return out


def probe_extension() -> dict:
    matches, scanned = [], []
    for channel, d in user_data_dirs():
        try:
            profiles = [x for x in os.listdir(d)
                        if x == "Default" or re.fullmatch(r"Profile \d+", x)]
        except OSError:
            continue
        for prof in sorted(profiles, key=lambda p: (p != "Default", p)):
            pd = d / prof
            by_dir = (pd / "Extensions" / EXT_ID).is_dir()
            by_prefs = False
            if not by_dir:
                for fn in ("Preferences", "Secure Preferences"):
                    f = pd / fn
                    try:
                        if f.is_file() and f.stat().st_size <= 8_388_608:
                            data = json.loads(f.read_text("utf-8"))
                            settings = (data.get("extensions") or {}).get("settings") or {}
                            by_prefs = EXT_ID in settings or any(
                                re.search(r"playwright", str((v.get("manifest") or {}).get("name", "")), re.I)
                                for v in settings.values() if isinstance(v, dict))
                            if by_prefs:
                                break
                    except (OSError, ValueError):
                        pass
            if by_dir or by_prefs:
                matches.append({"channel": channel, "profile": prof,
                                "userDataDir": str(d),
                                "evidence": "extensions-dir" if by_dir else "prefs-record"})
            scanned.append({"channel": channel, "userDataDir": str(d)})
    # scanned 去重（同一 userDataDir 可能被多个进程命令行解析出多次）
    seen_scan, uniq_scanned = set(), []
    for s in scanned:
        k = (s["channel"], s["userDataDir"].lower())
        if k not in seen_scan:
            seen_scan.add(k)
            uniq_scanned.append(s)
    tok_src, tok_val = extension_token()
    return {
        "detected": bool(matches), "matches": matches, "scanned": uniq_scanned,
        "extensionId": EXT_ID,
        "tokenConfigured": bool(tok_val),
        "tokenSource": tok_src,
    }


# ---------- 七件套安装与版本 ----------
def probe_tools(node_env: dict) -> dict:
    out = {}
    # Playwright（Python 库）
    pv = ver(run([sys.executable, "-m", "playwright", "--version"], timeout=20)["out"])
    out["playwright"] = {"installed": bool(pv), "version": pv,
                         "manager": "pip", "latest": None, "outdated": False}
    # 每个 npm 工具：先取包目录版本，再逐个尝试命令行 bin（覆盖非标准安装位置）。
    root = npm_global_root(node_env)
    for name, spec in TOOLS.items():
        if spec["kind"] != "npm":
            continue
        pkg = spec["pkg"]
        local = None
        source = None
        if root:
            pj = Path(root) / pkg / "package.json"
            try:
                local = json.loads(pj.read_text("utf-8")).get("version")
                source = "npm-global-root"
            except (OSError, ValueError):
                pass
        # 命令行探测优先：它以用户 PATH 为准，覆盖自定义全局前缀（如 D:\npm）。
        for b in spec.get("bins", []):
            bp = which([b])
            if not bp:
                continue
            bv = ver(run([bp, "--version"], timeout=15)["out"])
            if bv:
                if not local or cmp_ver(bv, local) >= 0:
                    local, source = bv, f"bin:{b}"
                break
        out[name] = {
            "installed": bool(local),
            "version": ver(local) if local else None,
            "source": source,
            "manager": "npm",
            "package": pkg,
        }

    # 最新版（联网，失败不致命）
    for name, spec in TOOLS.items():
        if spec["kind"] != "npm":
            continue
        pkg = spec["pkg"]
        lv = None
        if node_env.get("npm"):
            r = run([node_env["npm"], "view", pkg, "version"], timeout=20)
            lv = ver(r["out"]) if r["rc"] == 0 else None
        out[name]["latest"] = lv
        out[name]["outdated"] = bool(lv and cmp_ver(out[name].get("version"), lv) < 0)
    return out


# ---------- 浏览器缓存 ----------
def probe_cache() -> dict:
    d = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or
             (Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local")) / "ms-playwright"
              if platform.system() == "Windows" else Path.home() / ".cache/ms-playwright"))
    downloaded = []
    try:
        downloaded = sorted({re.sub(r"-\d+$", "", x) for x in os.listdir(d)
                             if re.match(r"^(chromium|firefox|webkit|chromium_headless_shell)", x)})
    except OSError:
        pass
    return {"dir": str(d), "exists": d.is_dir(), "downloaded": downloaded,
            "reusable": d.is_dir() and bool(downloaded)}


# ---------- 子技能新旧 ----------
def probe_subskills(tools: dict) -> dict:
    if not SOURCES.is_file():
        return {"available": False, "items": [], "note": "未找到 subskills/SOURCES.json"}
    try:
        data = json.loads(SOURCES.read_text("utf-8"))
    except (OSError, ValueError) as e:
        return {"available": False, "items": [], "note": f"SOURCES.json 无法解析: {e}"}

    items = []
    for key, src in (data.get("sources") or {}).items():
        kind = src.get("kind")
        recorded = ver(src.get("version"))
        item = {"key": key, "kind": kind, "recordedVersion": recorded,
                "origin": src.get("origin")}
        if kind == "npm":
            tool = tools.get(key, {})
            local = tool.get("version")
            if not local:
                item.update(status="unavailable", action="install tool then sync-subskills")
            elif cmp_ver(local, recorded) > 0:
                item.update(status="stale", localVersion=local,
                            action=f"python scripts/detect.py sync-subskills  # {key}")
            else:
                item.update(status="current", localVersion=local, action="none")
        elif kind == "git-vendor":
            item.update(status="pinned", action="manual: 更新 pins 并带外取证字节")
        else:
            item.update(status="unknown", action="none")
        items.append(item)

    # 字节漂移核对（对每个 entry 的 files 重新 sha256）
    drift = []
    for entry in data.get("entries") or []:
        base = SUBSKILLS / entry.get("dest", "")
        for f in entry.get("files") or []:
            fp = base / f.get("path", "")
            try:
                raw = fp.read_bytes()
                ok = (len(raw) == f.get("bytes") and
                      hashlib.sha256(raw).hexdigest() == f.get("sha256"))
                if not ok:
                    drift.append(str(fp.relative_to(ROOT)))
            except OSError:
                drift.append(str(fp.relative_to(ROOT)) if fp.is_absolute() else entry.get("dest"))
    return {"available": True, "items": items, "drift": drift,
            "needsSync": any(i["status"] == "stale" for i in items) or bool(drift)}


# ---------- 路由与指引 ----------
def decide(browser: dict, ext: dict, cache: dict, tools: dict, node_env: dict) -> dict:
    cli_ok = tools["playwright-cli"]["installed"] or bool(node_env.get("npx"))
    mcp_ok = tools["playwright-mcp"]["installed"] or bool(node_env.get("npx"))
    has_browser = bool(browser["preferredExe"])
    if ext["detected"] and (cli_ok or mcp_ok):
        route = "extension"
    elif has_browser and cli_ok:
        route = "channel"
    elif cache["reusable"]:
        route = "cache"
    elif has_browser and mcp_ok:
        route = "cdp"
    elif cli_ok or mcp_ok:
        route = "headless-download"  # 受下载门禁约束，非必要不执行
    else:
        route = "none"
    return {
        "route": route,
        "downloadGate": {
            "allowed": route == "headless-download" and not has_browser and not cache["reusable"],
            "reason": ("已有浏览器或缓存，禁止下载" if has_browser or cache["reusable"]
                       else "仅当无任何浏览器/缓存且工具可用时才可下载"),
        },
    }


def guidance(tools: dict, ext: dict, subs: dict) -> dict:
    install = []
    if not tools["playwright"]["installed"]:
        install.append("pip install playwright   # 或复用已有副本；非必要不装")
    for name, spec in TOOLS.items():
        if spec["kind"] == "npm" and not tools[name]["installed"]:
            install.append(f"npm install -g {spec['pkg']}@latest")
    if not ext["detected"]:
        install.append(
            "PlayWright Extension：在浏览器扩展商店安装（扩展 ID " + EXT_ID +
            "），建议启用以复用登录态；装后从扩展页复制 token 设 PLAYWRIGHT_MCP_EXTENSION_TOKEN")
    update = [f"npm install -g {spec['pkg']}@latest" for name, spec in TOOLS.items()
              if spec["kind"] == "npm" and tools[name].get("outdated")]
    return {
        "install": install,
        "update": update,
        "subskills": (["python scripts/detect.py sync-subskills"] if subs.get("needsSync") else []),
        "extensionRecommended": not ext["detected"],
    }


def run_tools_help() -> str:
    """取 playwright CLI 顶层帮助文本，失败返回空串。
    Windows 上 npx 是 .cmd，需要经 cmd /c 解析（run() 直调会 FileNotFound）。
    """
    if platform.system() == "Windows":
        r = run(["cmd", "/c", "npx", "playwright", "--help"], timeout=40)
    else:
        r = run(["npx", "playwright", "--help"], timeout=40)
    return r.get("out", "") if r.get("rc") == 0 else ""

def probe_test_agents(tools: dict) -> dict:
    """Playwright Agents 就绪度：Test runner 版本（Agents 需 >=1.56）、
    init-agents 子命令、run-test-mcp-server 子命令。Agents 不替代 runner，
    只是其上游作者层；未就绪时降级到 playwright-cli 手工生成流。"""
    ver_v = tools.get("playwright-test", {}).get("version")
    ok_ver = bool(ver_v and cmp_ver(ver_v, "1.56.0") >= 0)
    init_ok = run_test_ok = False
    if ok_ver:
        # init-agents 在顶层帮助可见；run-test-mcp-server 是隐藏命令，
        # 须单独取其 --help（版本变了以实时帮助为准，不写死枚举）。
        r = run_tools_help()
        init_ok = "init-agents" in r
        r2 = run(["cmd", "/c", "npx", "playwright", "run-test-mcp-server", "--help"], timeout=40) if platform.system() == "Windows" else run(["npx", "playwright", "run-test-mcp-server", "--help"], timeout=40)
        run_test_ok = r2.get("rc") == 0 and "run-test-mcp-server" in (r2.get("out", "") + r2.get("err", ""))
    return {
        "runnerVersion": ver_v,
        "agentsCapableVersion": ok_ver,
        "initAgents": init_ok,
        "runTestMcpServer": run_test_ok,
        "ready": bool(ok_ver and init_ok and run_test_ok),
        "note": ("Agents 就绪：可在被测仓库 init-agents 后串行 planner→generator→healer"
                 if ok_ver and init_ok and run_test_ok else
                 "Agents 未就绪：升级 @playwright/test 至 >=1.56 后复检；生成测试走 playwright-cli 手工流"),
    }

def detect() -> dict:
    node = probe_node()
    py = probe_python()
    browser = probe_browsers()
    ext = probe_extension()
    tools = probe_tools(node)
    cache = probe_cache()
    subs = probe_subskills(tools)
    agents = probe_test_agents(tools)
    decision = decide(browser, ext, cache, tools, node)
    return {
        "skill": "browser-automation", "phase": "1-自动检测",
        "system": {"platform": platform.system(), "release": platform.release(),
                   "machine": platform.machine(), "python": py},
        "node": node,
        "browsers": browser,
        "playwrightExtension": ext,
        "tools": tools,
        "testAgents": agents,
        "cache": cache,
        "subskills": subs,
        **decision,
        "guidance": guidance(tools, ext, subs),
    }


# ---------- 动作 ----------
def do_extension() -> dict:
    """专门、独立地自动检测 PlayWright Extension：是否安装、在哪个浏览器/profile、
    token 是否配置，并给出可执行的下一步建议。供第一项单独执行。
    """
    ext = probe_extension()
    browser = probe_browsers()
    advice = []
    if ext["detected"]:
        advice.append("Extension 已检测到：优先用 playwright-cli / playwright-mcp 的 extension 模式复用登录态")
        if not ext["tokenConfigured"]:
            advice.append("未配置 PLAYWRIGHT_MCP_EXTENSION_TOKEN：到扩展页复制 token 并设为环境变量，否则 attach 可能无超时挂起")
    else:
        advice.append("未检测到 Extension：建议在浏览器扩展商店安装 Playwright Extension 以复用日常浏览器的登录态")
        advice.append(f"扩展 ID：{ext['extensionId']}（由本脚本运行时给出，不写死在文档）")
        advice.append("安装后在扩展页复制 token 设为 PLAYWRIGHT_MCP_EXTENSION_TOKEN；agent 不代改浏览器")
    if browser["preferredExe"]:
        advice.append(f"本地默认浏览器（优先复用其登录态）：{browser['preferredChannel']} @ {browser['preferredExe']}")
    return {
        "skill": "browser-automation", "phase": "1-自动检测/Extension",
        "playwrightExtension": ext,
        "defaultBrowser": browser,
        "advice": advice,
    }


def do_install() -> dict:
    """自动安装检测到的缺失工具（Playwright / cli / mcp / test / cdm 五件）。

    逐件安装、失败隔离；只装依赖边界内的工具，绝不下载浏览器或装重型工具。
    安装后复检，如实回报每件工具的 installed 状态。
    """
    node = probe_node()
    tools = probe_tools(node)
    installed, skipped, failed = [], [], []

    # Playwright（Python 库）
    if tools["playwright"]["installed"]:
        skipped.append({"name": "playwright", "reason": "已安装"})
    else:
        r = run([sys.executable, "-m", "pip", "install", "playwright"], timeout=300)
        (installed if r["rc"] == 0 else failed).append(
            {"name": "playwright", "rc": r["rc"], "err": r["err"][-300:] or r["out"][-300:]})

    # npm 件（cli / mcp / test / cdm）
    for name, spec in TOOLS.items():
        if spec["kind"] != "npm":
            continue
        if tools[name]["installed"]:
            skipped.append({"name": name, "reason": "已安装"})
            continue
        if not node.get("npm"):
            failed.append({"name": name, "rc": 127, "err": "未找到 npm"})
            continue
        r = run([node["npm"], "install", "-g", f"{spec['pkg']}@latest"], timeout=300)
        (installed if r["rc"] == 0 else failed).append(
            {"name": name, "rc": r["rc"], "err": r["err"][-300:] or r["out"][-300:]})

    after = probe_tools(probe_node())
    still_missing = [n for n, spec in TOOLS.items()
                     if not after.get(n, {}).get("installed")]
    return {
        "ok": not failed and not still_missing,
        "installed": installed, "skipped": skipped, "failed": failed,
        "stillMissing": still_missing,
        "note": "仅安装依赖边界内的工具；如需浏览器由用户按体积知情后另行处理",
        "report": detect(),
    }


def do_update() -> dict:
    """强制更新工具到 latest，随后自动按新工具字节刷新子技能。

    工具与子技能是配套的：subskills 逐字节来自已安装 npm 包的 skills/，
    版本必须与工具版本对齐。只升工具不同步子技能会让二者失配
    （probe_subskills 报 stale/needsSync）；故更新成功后串起 sync-subskills，
    把「强制更新工具 → 根据工具更新子技能」固化为一步。git-vendor 子技能
    仍按设计跳过（带外更新）。
    """
    node = probe_node()
    if not node.get("npm"):
        return {"ok": False, "error": "未找到 npm，无法升级"}
    done, failed = [], []
    for name, spec in TOOLS.items():
        if spec["kind"] != "npm":
            continue
        r = run([node["npm"], "install", "-g", f"{spec['pkg']}@latest"], timeout=180)
        (done if r["rc"] == 0 else failed).append(
            {"name": name, "rc": r["rc"], "err": r["err"][:200]})
    # 工具更新成功后，按新工具字节自动同步子技能（顺序固化：工具先行、子技能随后）。
    subskill_sync = do_sync_subskills() if not failed else {
        "ok": False, "skipped": [],
        "note": "工具更新存在失败，未同步子技能；待工具全部就绪后再 sync-subskills",
    }
    return {"ok": not failed and subskill_sync.get("ok", False),
            "updated": done, "failed": failed,
            "subskills": subskill_sync, "report": detect()}


def do_sync_subskills() -> dict:
    """按已安装 npm 包的 skills/ 目录逐字节刷新过时子技能（不改上游字节）。

    布局通用：`skills/<技能名>/` 下含 SKILL.md 与可能的 references/。
    以 SOURCES.json 的 entries[] 为准逐条复制——兼容
    "包名=技能名（如 playwright-cli，压平一层）" 与
    "一个包含多个技能（如 chrome-devtools-mcp）" 两种布局。
    """
    node = probe_node()
    root = npm_global_root(node)
    if not SOURCES.is_file() or not root:
        return {"ok": False, "error": "缺少 SOURCES.json 或 npm 全局目录"}
    data = json.loads(SOURCES.read_text("utf-8"))
    pre = probe_subskills(probe_tools(node))
    stale = {i["key"]: i for i in pre["items"] if i["status"] == "stale"}
    synced_entries, skipped = [], []

    for src_key, src in (data.get("sources") or {}).items():
        if src.get("kind") != "npm":
            skipped.append({"key": src_key, "reason": "git-vendor/其他源需带外更新"})
            continue
        if src_key not in stale:
            st = next((i for i in pre["items"] if i["key"] == src_key), {})
            skipped.append({"key": src_key, "reason": st.get("status", "unknown")})
            continue
        pkg = src["package"]
        skill_root = Path(root) / pkg / "skills"
        if not skill_root.is_dir():
            skipped.append({"key": src_key, "reason": "安装包内无 skills/ 目录"})
            continue

        # 逐 entry 复制（entry.dest 即 subskills 下的相对路径，末段为技能名）
        for entry in data.get("entries") or []:
            if entry.get("source") != src_key:
                continue
            name = entry.get("name")
            src_dir = skill_root / name
            dst_dir = SUBSKILLS / entry["dest"]
            if not src_dir.is_dir():
                skipped.append({"key": src_key, "reason": f"包内无 skills/{name}"})
                continue
            if dst_dir.exists():
                shutil.rmtree(dst_dir)
            shutil.copytree(src_dir, dst_dir)
            # 重算 files 清单（bytes + sha256），保持 SOURCES.json 与字节一致
            files = []
            for fp in sorted(dst_dir.rglob("*")):
                if fp.is_file():
                    raw = fp.read_bytes()
                    files.append({
                        "path": fp.relative_to(dst_dir).as_posix(),
                        "bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest(),
                    })
            entry["files"] = files
            new_ver = stale[src_key].get("localVersion", src.get("version"))
            entry["packageVersion"] = new_ver
            # origin 必须与 packageVersion 同步重写，否则 self-check S7.2 报 origin/packageVersion 错配
            entry["origin"] = f"npm:{pkg}@{new_ver}"
            synced_entries.append(entry["dest"])

        src["version"] = stale[src_key].get("localVersion", src.get("version"))
        src["origin"] = f"npm:{pkg}@{src['version']}"

    if not synced_entries:
        return {"ok": True, "synced": [], "skipped": skipped,
                "note": "无可同步的过时子技能（stale 项均无法从安装包定位），未改动任何文件",
                "report": probe_subskills(probe_tools(node))}
    from datetime import datetime, timezone
    data["syncedAt"] = datetime.now(timezone.utc).replace(tzinfo=None).isoformat() + "Z"
    SOURCES.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "synced": synced_entries, "skipped": skipped,
            "note": "已按安装包字节刷新过时子技能并重算 files 的 sha256/bytes",
            "report": probe_subskills(probe_tools(node))}


HELP = """工具参数以实时帮助为准（不复制文档，避免过时）：
  playwright-cli --help
  playwright-cli <command> --help
  npx -y @playwright/mcp@latest --help
  npx -y @playwright/test@latest test --help
  npx -y chrome-devtools-mcp@latest --help
"""


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "detect"
    if cmd == "detect":
        result = detect()
    elif cmd == "extension":
        result = do_extension()
    elif cmd == "install":
        result = do_install()
    elif cmd == "update":
        result = do_update()
    elif cmd == "sync-subskills":
        result = do_sync_subskills()
    elif cmd == "help":
        sys.stdout.write(HELP)
        return
    else:
        result = {"ok": False, "error": f"unknown command: {cmd}"}
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
