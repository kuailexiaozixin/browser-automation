#!/usr/bin/env python3
"""with-server.py - 管理被测应用的服务器生命周期，在其就绪后执行命令，结束后清理。

用途：自动化本地 Web 应用时，"启动服务→等就绪→跑自动化→停服务"是固定套路。
本工具把这段生命周期封装成一条命令，用端口探活判定就绪（不依赖特定框架）。
只用 Python 标准库，不安装任何东西；启动命令由调用方给出（shell 执行，支持 cd/&&）。

用法：
  python with-server.py --server "npm run dev" --port 5173 -- python automation.py
  python with-server.py --server "python -m http.server 8000" --port 8000 \
      --server "cd backend && npm start" --port 3000 -- python test.py
  python with-server.py --help

约定：
  --server 与 --port 可重复，数量必须一一对应；-- 之后是要执行的命令（原样透传）。
  就绪判据 = 目标端口可建立 TCP 连接；超时则报错并清理已启动的服务。
  无论被执行命令成功或失败， finally 都会终止所有已启动服务（先 terminate，超时 kill）。
"""
import argparse
import os
import socket
import subprocess
import sys
import time

IS_WINDOWS = os.name == "nt"


def port_ready(port: int, timeout: float = 2.0) -> bool:
    """TCP 探活：能否连上 127.0.0.1:<port>。"""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except (OSError, ConnectionError):
        return False


def wait_until_ready(port: int, deadline: float, poll: float = 0.5) -> bool:
    """轮询端口直到就绪或超时。"""
    end = time.time() + deadline
    while time.time() < end:
        if port_ready(port):
            return True
        time.sleep(poll)
    return False


def launch(cmd: str):
    """启动一个服务进程（shell 执行以支持 cd/&&），独立进程组便于整组清理。"""
    kwargs = {"shell": True}
    if IS_WINDOWS:
        # 独立进程组：shell 只是父进程，真正服务是子进程；终止时需杀整棵树。
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    return subprocess.Popen(cmd, **kwargs)


def stop(proc) -> None:
    """终止整个服务进程树（含 shell 派生的子进程）。"""
    if proc.poll() is None:
        if IS_WINDOWS:
            # taskkill /T 递归杀子进程；系统自带命令，非第三方依赖。
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/F", "/T"],
                           capture_output=True)
        else:
            try:
                os.killpg(proc.pid, 15)
            except (ProcessLookupError, PermissionError):
                pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except OSError:
            pass
    except OSError:
        pass


def main() -> None:
    ap = argparse.ArgumentParser(description="管理被测服务器生命周期并在其就绪后执行命令")
    ap.add_argument("--server", action="append", dest="servers", required=True,
                    help="启动服务的命令，可重复（如 'npm run dev'）")
    ap.add_argument("--port", action="append", dest="ports", type=int, required=True,
                    help="对应服务的端口，与 --server 一一对应")
    ap.add_argument("--timeout", type=int, default=30, help="每个服务就绪超时秒数（默认 30）")
    ap.add_argument("--poll", type=float, default=0.5, help="端口探活间隔秒数（默认 0.5）")
    ap.add_argument("command", nargs=argparse.REMAINDER, help="服务就绪后执行的命令（-- 之后）")
    args = ap.parse_args()

    if len(args.servers) != len(args.ports):
        print("ERR --server 与 --port 数量必须一致", file=sys.stderr)
        sys.exit(2)
    command = args.command[1:] if args.command and args.command[0] == "--" else args.command
    if not command:
        print("ERR 缺少 '-- <命令>'：服务就绪后要执行的命令", file=sys.stderr)
        sys.exit(2)

    procs = []
    try:
        for cmd, port in zip(args.servers, args.ports):
            procs.append(launch(cmd))
            if not wait_until_ready(port, args.timeout, args.poll):
                raise RuntimeError(f"服务在 {args.timeout}s 内未就绪: port={port} cmd={cmd!r}")
        # 服务已就绪，执行命令（原样透传，继承当前环境）
        rc = subprocess.run(command).returncode
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        rc = 1
    finally:
        for p in procs:
            stop(p)
    sys.exit(rc)


if __name__ == "__main__":
    main()
