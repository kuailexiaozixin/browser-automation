---
name: GitHub 速率查询端点 rate_limit
summary: GET rate_limit 独立不消耗额度，返回resources.core/search/graphql的limit/remaining/reset(epoch秒)；本轮实测core5000剩4911、graphql5000剩4980、search30；reset须按epoch判不硬编码
tags: [GitHub, rate_limit, 速率查询, reset, 额度]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 真机实测，2026-12-16（gh api rate_limit）；全网调研（GitHub 官方 rate limit 文档）。

## 站点事实

- `GET https://api.github.com/rate_limit`（gh: `gh api rate_limit`）——**查询本身不消耗 core 额度**，返回 `{resources:{core,search,graphql,integration,...}, rate}`。
- 每个桶含 `limit` / `remaining` / `reset`（reset 是 **epoch 秒**，须转本地时间判重置点，勿硬编码）。
- 本轮实测：`core limit=5000 remaining=4911 reset=1797406253`、`graphql 5000/4980`、`search 30/30`。
- `search` 与 `core` 分桶：Search API 命中 `search` 桶（匿名10/min、token30/min），其余 REST 命中 `core`（匿名60/h、token5000/h）——限流详见 03 篇。
- 响应还有顶层 `rate`（旧版兼容字段，与 core 同值），以 `resources` 为准。

## 界面定位

- 无页面 CSS，纯 API 端点。

## 会话与凭据

- 匿名可读（返回匿名桶额度）；带 gh token 返回登录桶额度（5000/h）。token 只内存，不落记忆。

## 交互流程

调 API 前先 `gh api rate_limit` 看 remaining → core 或 search 桶按端点类型判 → remaining 低则等 reset（epoch 秒）再续，勿硬撞 403。

## 七件套取证

`gh api rate_limit --jq '.resources | {core:[.core.limit,.core.remaining,.core.reset],...}'`；注意 Git Bash 下端点**不要带前导斜杠**（`/rate_limit` 被当路径，改 `rate_limit`）。

## 复核记录

2026-12-16：实测 core/graphql/search 三桶 limit/remaining/reset，查询不耗额度。valid。

**Why:** reset 是 epoch 秒且各桶独立，写死数值或混桶会误判限流。
**How to apply:** 每次批量取数前查对应桶 remaining，按 reset retry。
