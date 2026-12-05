# -*- coding: utf-8 -*-
"""human-move.py —— 拟人曲线鼠标移动（官方通道版；几何纯函数迁自 PlayWright human_move.py）。

源形态（PlayWright human_move.py）：Python playwright 经裸 CDP 用 page.mouse.move
逐航点驱动。核心价值是纯几何：二次贝塞尔 + 垂直随机控制点 + smoothstep 缓起缓停 +
中间航点抖动 + 不等速步进（首尾不抖、终点精准落点），gen_path 纯函数不碰浏览器。

官方通道等价形态（tidb7 探针定性）：在 run-code 载荷里同步 Playwright page.mouse
逐点移动，航点列表由本脚本算好并序列化进载荷；每步间在页外 Python 侧 sleep 不可
（同一 run-code 调用内 Python 驱动不了 Node page 对象），故用「逐航点一次 run-code」
形态——每航点一次官方 mouse move，Python 侧按不等速节律 sleep。代价是命令数 =
航点数（默认 24），适合短程拟人移动；长距离/高频用官方 mousemove 直线命令。

纪律边界：只移动自有会话页面的鼠标，不向用户日常浏览器发注入；终点坐标由调用方
给（视口像素），不写死。终点精准由 gen_path 末点保证；中间点抖动默认 ±2px。
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import time


def _cli(session, *args, timeout=180):
    cmd = ["cmd.exe", "/c", "npx", "-y", "@playwright/cli@latest", "-s=" + session] + list(args)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or ""), (p.stderr or "")
    except Exception as e:
        return 127, "", repr(e)


def _bezier2(p0, p1, p2, t):
    u = 1.0 - t
    x = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0]
    y = u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]
    return x, y


def _ctrl_point(p0, p2, curvature):
    dx = p2[0] - p0[0]
    dy = p2[1] - p0[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    off = curvature * length * random.uniform(-1.0, 1.0)
    mx = (p0[0] + p2[0]) / 2.0
    my = (p0[1] + p2[1]) / 2.0
    return (mx + nx * off, my + ny * off)


def _smoothstep(t):
    return t * t * (3.0 - 2.0 * t)


def gen_path(x0, y0, x1, y1, steps=24, jitter=2.0, curvature=0.3):
    """纯函数：返回从 (x0,y0) 到 (x1,y1) 的拟人航点列表（含首尾，共 steps+1 个）。

    与源同形：贝塞尔弯曲 + smoothstep 缓起缓停 + 中间航点抖动；首尾不抖、终点精准。
    """
    p0 = (float(x0), float(y0))
    p2 = (float(x1), float(y1))
    if steps < 2:
        steps = 2
    ctrl = _ctrl_point(p0, p2, curvature)
    waypoints = []
    for i in range(steps + 1):
        raw = i / float(steps)
        te = _smoothstep(raw)
        u = 1.0 - te
        x = u * u * p0[0] + 2 * u * te * ctrl[0] + te * te * p2[0]
        y = u * u * p0[1] + 2 * u * te * ctrl[1] + te * te * p2[1]
        if i == steps:
            x, y = p2
        elif i != 0:
            x += random.uniform(-jitter, jitter)
            y += random.uniform(-jitter, jitter)
        waypoints.append((x, y))
    return waypoints


def _move_point(session, x, y, click=False):
    code = (
        "async page => {\n"
        "  await page.mouse.move(%r, %r);\n" % (x, y)
    )
    if click:
        code += (
            "  await page.mouse.down();\n"
            "  await page.waitForTimeout(40);\n"
            "  await page.mouse.up();\n"
        )
    code += "  return true;\n}"
    fd, path = tempfile.mkstemp(suffix=".js", prefix="human-move-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(code)
        return _cli(session, "run-code", "--filename", path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def cmd_move(args):
    if not args.session:
        print(json.dumps({"ok": False, "error": "--session 必填（playwright-cli 命名会话）"}, ensure_ascii=False))
        return 2
    if args.url and not args.current:
        rc, so, se = _cli(args.session, "open", args.url)
        if rc != 0:
            print(json.dumps({"ok": False, "error": "open 失败", "rc": rc, "out": (so + se)[:1000]}, ensure_ascii=False))
            return 2
    if args.frm:
        try:
            fx, fy = [float(v) for v in args.frm.split(",")]
        except Exception:
            print(json.dumps({"ok": False, "error": "--from 需为 x,y"}, ensure_ascii=False))
            return 2
    else:
        fx, fy = 0.0, 0.0
    try:
        tx, ty = [float(v) for v in args.to.split(",")]
    except Exception:
        print(json.dumps({"ok": False, "error": "--to 需为 x,y"}, ensure_ascii=False))
        return 2

    pts = gen_path(fx, fy, tx, ty, steps=args.steps, jitter=args.jitter, curvature=args.curvature)
    base = args.duration / max(1, len(pts))
    moved = 0
    for i, (px, py) in enumerate(pts):
        is_last = (i == len(pts) - 1)
        rc, so, se = _move_point(args.session, px, py, click=(args.click and is_last))
        if rc != 0:
            print(json.dumps({"ok": False, "error": "第 %d 航点移动失败" % i, "rc": rc, "moved": moved,
                              "out": (so + se)[:1000]}, ensure_ascii=False))
            return 2
        moved += 1
        dt = base * random.uniform(0.5, 1.5)
        if not is_last and random.random() < 0.08:
            dt += random.uniform(0.05, 0.18)
        if dt > 0:
            time.sleep(dt)
    print(json.dumps({"ok": True, "from": [fx, fy], "to": [tx, ty], "steps": len(pts),
                      "click": bool(args.click)}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser(description="拟人曲线鼠标移动（官方 playwright-cli 通道，逐航点移动）")
    ap.add_argument("url", nargs="?", help="目标 URL；省略且带 --current 时移动当前活动页鼠标")
    ap.add_argument("--current", action="store_true", help="在当前活动标签页上移动（不导航）")
    ap.add_argument("--session", required=False, default=None, help="playwright-cli 命名会话（--dry-run 时可省略）")
    ap.add_argument("--from", dest="frm", default=None, help="起点 x,y（省略则用 0,0）")
    ap.add_argument("--to", required=True, help="终点 x,y（必填，视口像素）")
    ap.add_argument("--steps", type=int, default=24, help="航点数量（今日官方通道每航点一次命令，慎设过大）")
    ap.add_argument("--jitter", type=float, default=2.0, help="每步抖动幅度（像素）")
    ap.add_argument("--curvature", type=float, default=0.3, help="弯曲强度（相对直线长度比例）")
    ap.add_argument("--duration", type=float, default=0.7, help="总耗时（秒）")
    ap.add_argument("--click", action="store_true", help="到达后点击")
    ap.add_argument("--dry-run", action="store_true", help="只算路径不驱动浏览器（打印航点回执）")
    args = ap.parse_args()

    if args.dry_run:
        try:
            fx, fy = [float(v) for v in args.frm.split(",")] if args.frm else (0.0, 0.0)
            tx, ty = [float(v) for v in args.to.split(",")]
        except Exception:
            print(json.dumps({"ok": False, "error": "坐标需为 x,y"}, ensure_ascii=False))
            sys.exit(2)
        pts = gen_path(fx, fy, tx, ty, steps=args.steps, jitter=args.jitter, curvature=args.curvature)
        print(json.dumps({"ok": True, "dry_run": True, "points": [[round(x, 1), round(y, 1)] for x, y in pts]},
                         ensure_ascii=False))
        sys.exit(0)

    if not args.session:
        print(json.dumps({"ok": False, "error": "--session 必填（playwright-cli 命名会话）；只看路径用 --dry-run 不必给会话"}, ensure_ascii=False))
        sys.exit(2)
    sys.exit(cmd_move(args))


if __name__ == "__main__":
    main()
