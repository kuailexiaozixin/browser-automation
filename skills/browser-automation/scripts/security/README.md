# scripts/security —— 安全与审批组

（本文件由 `references/toolbox.md` 拆分而来；命令参数以工具自身 `--help` 为准，端口/路径等运行时传参、不写死。）

## approval-token.py —— 敏感操作审批令牌（confirmation gating 的落地）

把敏感操作的确认做成绑定"操作 + 关键参数 + 来源"的一次性令牌：签发后校验并消费，消费后即失效，防止"批准被重放"。只用 Python 标准库（secrets/hashlib/hmac 语义），不引入依赖。

```bash
python scripts/run.py approval-token decision
python scripts/run.py approval-token issue --action <操作> --params '<关键参数JSON>' --origin <来源> --ttl <秒>
python scripts/run.py approval-token verify --token '<签发JSON>' --action <操作> --params '<关键参数JSON>'
python scripts/run.py approval-token consume --token '<签发JSON>' --action <操作> --params '<关键参数JSON>' --state <已消费记录文件>
```

`decision` 打印四态（ALLOW/CONFIRM/DENY/HANDOFF）；`verify` 只校验不消费；`consume` 校验并消费（成功仅一次，需一个本地 JSON 数组记录已消费的 nonce）。令牌含 SHA256 参数摘要、monotonic 有效期；参数被改、来源/操作不符、过期、重复消费都会拒绝。判据见 `agent-safety.md` 的 confirmation gating 段。

---
