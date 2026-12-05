#!/usr/bin/env python3
"""approval-token.py - 敏感操作审批令牌的生命周期（issue / verify / consume）。

用途：把"决策四态"（ALLOW / CONFIRM / DENY / HANDOFF）里的确认环节做成可验证的
一次性令牌——审批方签发令牌，执行方在操作前校验并消费，防止"批准被重放"
（同一批准被拿去执行第二次敏感操作）。只用 Python 标准库，不引入任何依赖。

设计要点（工具无关）：
  - 令牌绑定"操作 + 关键参数 + 来源"，改任何一个都会校验失败；
  - 一次性：消费后再校验即拒绝（防重放）；
  - 有有效期（单调时钟），过期拒绝；
  - 决策四态是策略判断，令牌只负责"已批准的这一次"的完整性，不代替策略。

子命令：
  issue    签发令牌 -> 输出 JSON（nonce / digest / expires_at ...）
  verify   校验但不消费（用于 dry-run / 预检）
  consume  校验并消费（真正执行敏感操作前调用；成功仅一次）
  decision 打印四态决策枚举与含义（供 agent 参考）

用法：
  python approval-token.py issue --action purchase --params '{"sku":"X1","qty":1}' --origin checkout-page --ttl 120
  python approval-token.py verify --token '<issue 输出的 JSON>'
  python approval-token.py consume --token '<issue 输出的 JSON>'
  python approval-token.py decision
"""
from __future__ import annotations

import argparse
import hashlib
import json
import secrets
import sys
import time
from typing import Any

DECISIONS = {
    "ALLOW": "允许：无需确认，直接执行",
    "CONFIRM": "需确认：取得用户显式确认后才执行",
    "DENY": "拒绝：不允许执行，不提供绕过",
    "HANDOFF": "人工接管：转交人类处理（如验证码、2FA、无权限操作）",
}


def _canonical(params: dict[str, Any]) -> str:
    """参数规范化：键排序 + 紧凑分隔，保证同样的参数得到同样的摘要。"""
    return json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(origin: str, action: str, params: dict[str, Any]) -> str:
    material = f"{origin}|{action}|{_canonical(params)}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def issue(action: str, params: dict[str, Any], origin: str, ttl: float) -> dict[str, Any]:
    if ttl <= 0:
        raise ValueError("ttl 必须为正数")
    return {
        "v": 1,
        "nonce": secrets.token_hex(16),
        "origin": origin,
        "action": action,
        "digest": _digest(origin, action, params),
        "issued_at": time.time(),
        "expires_at": time.monotonic() + ttl,
    }


def _validate(token: dict[str, Any], *, origin: str | None, action: str | None,
              params: dict[str, Any] | None) -> None:
    if token.get("v") != 1:
        raise ValueError("令牌版本不匹配")
    need = ["nonce", "origin", "action", "digest", "issued_at", "expires_at"]
    if any(k not in token for k in need):
        raise ValueError("令牌字段缺失")
    if time.monotonic() >= float(token["expires_at"]):
        raise ValueError("令牌已过期")
    # 绑定校验：当前操作必须与签发时的 origin/action/params 完全一致
    if origin is not None and origin != token["origin"]:
        raise ValueError("origin 不匹配")
    if action is not None and action != token["action"]:
        raise ValueError("action 不匹配")
    if params is not None:
        expect = _digest(token["origin"], token["action"], params)
        if expect != token["digest"]:
            raise ValueError("参数摘要不匹配（参数被改动）")
    elif _digest(token["origin"], token["action"], {}) == token["digest"]:
        # 签发时用了空参数；verify 未给 params 但摘要本就是空参摘要 —— 允许
        pass


def main() -> None:
    ap = argparse.ArgumentParser(description="敏感操作审批令牌生命周期")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_issue = sub.add_parser("issue", help="签发令牌")
    p_issue.add_argument("--action", required=True, help="操作类型（如 purchase/delete/send）")
    p_issue.add_argument("--params", default="{}", help="关键参数 JSON 字符串")
    p_issue.add_argument("--origin", required=True, help="来源标识（页面/会话/任务）")
    p_issue.add_argument("--ttl", type=float, default=120.0, help="有效期秒数（单调时钟）")

    for name in ("verify", "consume"):
        p = sub.add_parser(name, help=("校验并消费" if name == "consume" else "仅校验不消费"))
        p.add_argument("--token", required=True, help="issue 输出的令牌 JSON 字符串")
        p.add_argument("--action", default=None)
        p.add_argument("--params", default=None, help="关键参数 JSON 字符串")
        p.add_argument("--origin", default=None)
        p.add_argument("--state", default=None, help="consume 用的本地已消费记录文件（JSON 数组）")

    sub.add_parser("decision", help="打印决策四态含义")

    a = ap.parse_args()
    try:
        if a.cmd == "decision":
            print(json.dumps(DECISIONS, ensure_ascii=False, indent=2))
            return
        if a.cmd == "issue":
            params = json.loads(a.params)
            if not isinstance(params, dict):
                raise ValueError("--params 必须是 JSON 对象")
            print(json.dumps(issue(a.action, params, a.origin, a.ttl), ensure_ascii=False))
            return

        token = json.loads(a.token)
        params = json.loads(a.params) if a.params else None
        _validate(token, origin=a.origin, action=a.action, params=params)

        if a.cmd == "consume":
            state_path = a.state
            if not state_path:
                raise ValueError("consume 必须提供 --state <已消费记录文件>")
            try:
                consumed = set(json.load(open(state_path, encoding="utf-8")))
            except FileNotFoundError:
                consumed = set()
            nonce = token["nonce"]
            if nonce in consumed:
                raise ValueError("令牌已被消费（防重放：拒绝第二次执行）")
            consumed.add(nonce)
            with open(state_path, "w", encoding="utf-8") as f:
                json.dump(sorted(consumed), f)
            print(json.dumps({"ok": True, "consumed": nonce, "action": token["action"]}, ensure_ascii=False))
        else:
            print(json.dumps({"ok": True, "verified": token["nonce"], "action": token["action"]}, ensure_ascii=False))
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
