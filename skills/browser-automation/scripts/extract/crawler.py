#!/usr/bin/env python3
"""crawler.py - 零依赖轻量爬虫引擎（Python 标准库）。

用途：把爬虫的通用机制（合规/限速/去重/调度/边界/重试/输出/续爬）封装成
一条命令，让"批量抓取"不必每次从零编排。只做 HTTP 静态抓取——需要 JS 渲染
或登录态的页面，用七件套里的浏览器工具（playwright-cli / Playwright 库）处理，
本工具不重复实现浏览器。

只用 Python 标准库，不安装任何依赖、不下载浏览器。

子命令：
  crawl   按规则抓取一批 URL（BFS/DFS + 深度/域/路径边界 + robots + 限速 + 去重）
  retry   对单个 URL 做错误分类 + 退避重试（演示 429/5xx 的处理）
  resume  从 checkpoint 继续未完成的抓取
  extract 对已抓取的 HTML 做字段提取（CSS 选择器语义的最小实现 + 正则兜底）

典型用法：
  python scripts/run.py crawler crawl --seed http://example.com --max-pages 20 \
      --depth 2 --delay 1 --out ./out
  python scripts/run.py crawler crawl --seed <url> --checkpoint ./ck.json --out ./out
"""
import argparse
import asyncio
import csv
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from collections import deque
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

UA = "Mozilla/5.0 (compatible; SkillCrawler/1.0; +https://example.com/bot)"


def norm(url: str) -> str:
    """规范化 URL：去 fragment、排序 query、补默认端口/斜杠，用于去重。"""
    p = urllib.parse.urlsplit(url)
    scheme = p.scheme.lower()
    host = (p.hostname or "").lower()
    port = p.port
    default = {"http": 80, "https": 443}.get(scheme)
    netloc = host if (port is None or port == default) else f"{host}:{port}"
    query = "&".join(sorted(q for q in p.query.split("&") if q))
    path = p.path or "/"
    return urllib.parse.urlunsplit((scheme, netloc, path, query, ""))


def same_host(url: str, seed_host: str, allow_external: bool) -> bool:
    if allow_external:
        return True
    try:
        return (urllib.parse.urlsplit(url).hostname or "").lower() == seed_host
    except Exception:
        return False


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.title = None
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "a" and d.get("href"):
            self.links.append(d["href"])
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title and self.title is None:
            self.title = data.strip()


def load_robots(base: str, enabled: bool):
    if not enabled:
        return None
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(urllib.parse.urljoin(base, "/robots.txt"))
    try:
        rp.read()
        return rp
    except Exception:
        return None


def fetch(url: str, timeout: int, retries: int, backoff: float):
    """错误分类重试：网络错误/5xx/429 退避重试，4xx（除429）不重试。"""
    attempt = 0
    last = None
    while attempt <= retries:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                return {"ok": True, "status": r.status, "headers": dict(r.headers),
                        "body": body, "final_url": r.geturl()}
        except urllib.error.HTTPError as e:
            last = {"ok": False, "status": e.code,
                    "retry_after": e.headers.get("Retry-After")}
            if e.code == 429 or 500 <= e.code < 600:
                wait = float(e.headers.get("Retry-After") or (backoff * (2 ** attempt)))
                time.sleep(min(wait, 60))
                attempt += 1
                continue
            return last  # 4xx 不重试
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = {"ok": False, "status": 0, "err": str(e)}
            time.sleep(min(backoff * (2 ** attempt), 60))
            attempt += 1
    return last


def save_checkpoint(path, frontier, seen, count):
    Path(path).write_text(json.dumps({
        "frontier": list(frontier), "seen": list(seen), "count": count,
        "saved_at": datetime.now(timezone.utc).isoformat(),
    }, ensure_ascii=False), encoding="utf-8")


def load_checkpoint(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return deque(tuple(x) for x in d["frontier"]), set(d["seen"]), d.get("count", 0)


def cmd_crawl(args):
    seed = norm(args.seed)
    seed_host = urllib.parse.urlsplit(seed).hostname or ""
    rp = load_robots(seed, not args.ignore_robots)
    allowed = []
    if args.allow:
        allowed = [re.compile(x) for x in args.allow]
    denied = [re.compile(x) for x in (args.deny or [])]

    ckpt = args.checkpoint
    if args.resume and ckpt and Path(ckpt).exists():
        frontier, seen, count = load_checkpoint(ckpt)
    else:
        frontier = deque([(seed, 0)])
        seen = set()
        count = 0

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows_f = open(out_dir / "items.jsonl", "a", encoding="utf-8")
    errors_f = open(out_dir / "errors.jsonl", "a", encoding="utf-8")
    last_fetch = 0.0

    try:
        while frontier and count < args.max_pages:
            url, depth = frontier.popleft() if args.strategy == "bfs" else frontier.pop()
            if url in seen:
                continue
            seen.add(url)
            if depth > args.depth:
                continue
            if not same_host(url, seed_host, args.external):
                continue
            if any(p.search(url) for p in denied):
                continue
            if allowed and not any(p.search(url) for p in allowed):
                continue

            # robots 合规
            if rp:
                try:
                    if not rp.can_fetch(UA, url):
                        continue
                except Exception:
                    pass

            # 限速：robots crawl-delay 与 --delay 取大者
            delay = max(args.delay, float(rp.crawl_delay(UA) or 0) if rp else 0)
            wait = delay - (time.time() - last_fetch)
            if wait > 0:
                time.sleep(wait)
            last_fetch = time.time()

            res = fetch(url, args.timeout, args.retries, args.backoff)
            if not res["ok"]:
                errors_f.write(json.dumps({"url": url, **res}, ensure_ascii=False) + "\n")
                continue

            parser = LinkParser()
            text = res["body"].decode("utf-8", errors="replace")
            parser.feed(text)
            digest = hashlib.sha256(res["body"]).hexdigest()[:16]
            rows_f.write(json.dumps({
                "url": url, "depth": depth, "title": parser.title,
                "status": res["status"], "sha256_16": digest,
                "bytes": len(res["body"]),
            }, ensure_ascii=False) + "\n")
            count += 1

            # 发现新链接入队
            if depth < args.depth:
                for href in parser.links:
                    nxt = norm(urllib.parse.urljoin(url, href))
                    if nxt not in seen and nxt.startswith(("http://", "https://")):
                        frontier.append((nxt, depth + 1))

            if ckpt and count % args.checkpoint_every == 0:
                save_checkpoint(ckpt, frontier, seen, count)
    finally:
        if ckpt:
            save_checkpoint(ckpt, frontier, seen, count)
        rows_f.close()
        errors_f.close()

    print(json.dumps({"ok": True, "fetched": count, "out": str(out_dir),
                      "frontier_left": len(frontier)}, ensure_ascii=False))


def cmd_retry(args):
    res = fetch(args.url, args.timeout, args.retries, args.backoff)
    # body 是 bytes，不可 JSON 序列化；重试观测只需元信息
    res.pop("body", None)
    print(json.dumps(res, ensure_ascii=False))


class FieldParser(HTMLParser):
    """最小字段提取：按 id/class 收集文本，正则兜底。"""
    def __init__(self, selectors):
        super().__init__()
        self.selectors = selectors
        self.stack = []
        self.found = {s: [] for s in selectors}
        self._capture = None

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        for s in self.selectors:
            key = s.lstrip("#.")
            if (s.startswith("#") and d.get("id") == key) or (s.startswith(".") and key in (d.get("class") or "").split()):
                self._capture = s
        self.stack.append((tag, self._capture))

    def handle_data(self, data):
        if self._capture and data.strip():
            self.found[self._capture].append(data.strip())

    def handle_endtag(self, tag):
        if self.stack:
            popped = self.stack.pop()
            if popped[1] == self._capture and not any(x[1] for x in self.stack):
                self._capture = None


def cmd_extract(args):
    src = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    selectors = args.selectors.split(",") if args.selectors else []
    p = FieldParser(selectors)
    p.feed(src)
    result = {s: v for s, v in p.found.items() if v}
    if args.regex:
        for name, pattern in (x.split("=", 1) for x in args.regex.split(",")):
            result[name] = re.findall(pattern, src)
    print(json.dumps(result, ensure_ascii=False))


def cmd_store(args):
    """演示持久化存储后端：sqlite3 / dbm / shelve / json —— 全部 Python 标准库。
    把 items.jsonl 的行写入所选后端，并读回验证。证明"存储后端"可完全自造。"""
    import sqlite3, dbm, shelve
    rows = []
    src = Path(args.input)
    if src.is_file():
        for line in src.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    if not rows:
        print(json.dumps({"ok": False, "err": "输入无有效 JSONL 行"}, ensure_ascii=False))
        return

    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    if args.backend == "sqlite":
        con = sqlite3.connect(str(target))
        con.execute("create table if not exists items(url text primary key, data text)")
        for r in rows:
            con.execute("insert or replace into items values(?,?)",
                        (r.get("url", ""), json.dumps(r, ensure_ascii=False)))
            n += 1
        con.commit()
        n = con.execute("select count(*) from items").fetchone()[0]
        con.close()
    elif args.backend == "dbm":
        d = dbm.open(str(target), "c")
        for i, r in enumerate(rows):
            d[str(i)] = json.dumps(r, ensure_ascii=False); n += 1
        n = len(d.keys()); d.close()
    elif args.backend == "shelve":
        sh = shelve.open(str(target))
        for i, r in enumerate(rows):
            sh[str(i)] = r; n += 1
        n = len(sh); sh.close()
    else:  # json
        target.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        n = len(rows)
    print(json.dumps({"ok": True, "backend": args.backend, "rows": n,
                      "out": str(target)}, ensure_ascii=False))


class _MW:
    """责任链中间件基类：on_request / on_response 可覆写。"""
    def __init__(self, nxt=None):
        self.nxt = nxt
    def process(self, req):
        req = self.on_request(dict(req))
        res = self.nxt.process(req) if self.nxt else {"status": 200}
        return self.on_response(dict(res))
    def on_request(self, req): return req
    def on_response(self, res): return res


class _UA(_MW):
    def __init__(self, uas, nxt=None):
        super().__init__(nxt); self.uas = uas; self.i = 0
    def on_request(self, req):
        req["headers"] = dict(req.get("headers") or {})
        req["headers"]["User-Agent"] = self.uas[self.i % len(self.uas)]
        self.i += 1
        return req


class _Header(_MW):
    def __init__(self, headers, nxt=None):
        super().__init__(nxt); self.headers = headers
    def on_request(self, req):
        req["headers"] = {**(req.get("headers") or {}), **self.headers}
        return req


class _Log(_MW):
    def on_response(self, res):
        res["logged"] = True
        return res


def cmd_middleware(args):
    """演示可插拔中间件管道：UA 轮换 / 自定义头 / 日志（责任链）。
    证明 scrapy 式 middleware pipeline 可用标准库数十行自造。"""
    uas = [u.strip() for u in args.uas.split(",") if u.strip()] or ["SkillCrawler/1.0"]
    headers = {}
    for h in (args.header or []):
        if "=" in h:
            k, v = h.split("=", 1); headers[k] = v
    pipe = _UA(uas, _Header(headers, _Log()))
    req = {"url": args.url}
    res = pipe.process(req)
    # 展示管道对请求与响应的实际作用：UA/自定义头/日志标记
    print(json.dumps({"processed_url": args.url, "logged": res.get("logged"),
                      "ua_pool_size": len(uas),
                      "note": "责任链中间件已按 on_request→内层→on_response 顺序执行"},
                     ensure_ascii=False))


def cmd_async(args):
    """用 asyncio + run_in_executor 包装标准库 urllib 做有界并发抓取。
    证明"异步引擎可用标准库自造"（不依赖 aiohttp 等第三方）。"""
    async def one(url):
        def _get():
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            try:
                with urllib.request.urlopen(req, timeout=args.timeout) as r:
                    return {"url": url, "status": r.status, "bytes": len(r.read())}
            except Exception as e:
                return {"url": url, "err": str(e)[:120]}
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, _get)

    async def run():
        sem = asyncio.Semaphore(args.concurrency)
        async def bounded(u):
            async with sem:
                return await one(u)
        return await asyncio.gather(*[bounded(u) for u in args.urls])

    print(json.dumps(asyncio.run(run()), ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description="零依赖轻量爬虫引擎")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("crawl", help="按规则抓取一批 URL")
    c.add_argument("--seed", required=True)
    c.add_argument("--strategy", choices=["bfs", "dfs"], default="bfs")
    c.add_argument("--depth", type=int, default=1)
    c.add_argument("--max-pages", type=int, default=20)
    c.add_argument("--delay", type=float, default=0.5)
    c.add_argument("--timeout", type=int, default=15)
    c.add_argument("--retries", type=int, default=2)
    c.add_argument("--backoff", type=float, default=1.0)
    c.add_argument("--allow", action="append", help="允许 URL 的正则（可重复）")
    c.add_argument("--deny", action="append", help="禁止 URL 的正则（可重复）")
    c.add_argument("--external", action="store_true", help="允许跨站")
    c.add_argument("--ignore-robots", action="store_true")
    c.add_argument("--out", required=True)
    c.add_argument("--checkpoint")
    c.add_argument("--resume", action="store_true")
    c.add_argument("--checkpoint-every", type=int, default=5)

    r = sub.add_parser("retry", help="单 URL 错误分类退避重试")
    r.add_argument("url")
    r.add_argument("--timeout", type=int, default=15)
    r.add_argument("--retries", type=int, default=2)
    r.add_argument("--backoff", type=float, default=1.0)

    e = sub.add_parser("extract", help="对 HTML 做字段提取")
    e.add_argument("--file")
    e.add_argument("--selectors", help="逗号分隔的 #id/.class 选择器")
    e.add_argument("--regex", help="逗号分隔的 name=pattern")

    st = sub.add_parser("store", help="持久化存储后端（sqlite/dbm/shelve/json，纯标准库）")
    st.add_argument("--input", required=True, help="JSONL 文件")
    st.add_argument("--backend", choices=["sqlite", "dbm", "shelve", "json"], default="sqlite")
    st.add_argument("--out", required=True)

    mw = sub.add_parser("middleware", help="责任链中间件管道演示（UA轮换/自定义头/日志）")
    mw.add_argument("--url", required=True)
    mw.add_argument("--uas", help="逗号分隔的 UA 池")
    mw.add_argument("--header", action="append", help="自定义头 k=v（可重复）")

    ac = sub.add_parser("async", help="asyncio+标准库 urllib 有界并发抓取")
    ac.add_argument("urls", nargs="+")
    ac.add_argument("--concurrency", type=int, default=4)
    ac.add_argument("--timeout", type=int, default=15)

    a = ap.parse_args()
    if a.cmd == "crawl":
        cmd_crawl(a)
    elif a.cmd == "retry":
        cmd_retry(a)
    elif a.cmd == "extract":
        cmd_extract(a)
    elif a.cmd == "store":
        cmd_store(a)
    elif a.cmd == "middleware":
        cmd_middleware(a)
    elif a.cmd == "async":
        cmd_async(a)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        sys.exit(1)
