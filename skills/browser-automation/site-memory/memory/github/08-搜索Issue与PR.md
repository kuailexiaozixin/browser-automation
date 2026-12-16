---
name: GitHub 搜索Issue与PR
summary: GET /search/issues?q=repo:<r>+is:issue|pr+state:open|closed+<词>，Issue与PR共用端点(is:issue/is:pr)；返回items[].number/title/state/html_url/user/labels；本轮该仓库无Issue(total=0)属真实空
tags: [GitHub, 搜索Issue, 搜索PR, search-issues]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16 + 官方 Search 文档。

## 站点事实

- 端点：`GET /search/issues?q=<限定符+词>`，Issue 与 PR **共用**（`is:issue` / `is:pr` 区分）。
- 常用限定符：`repo:`、`is:issue|pr|open|closed|locked|unlocked`、`author:`、`assignee:`、`label:`、`milestone:`、`created:`、`updated:`、`comments:>=N`、`state:`。
- 响应 `items[]`：`number`/`title`/`state`/`html_url`/`user.login`/`labels[]`/`comments`/`created_at`/`pull_request`（PR 才有）。
- 本轮 `q=repo:kuailexiaozixin/browser-automation+is:issue` → total=0——该仓库确实未开 Issue，属真实空结果。

## 界面定位

- 无 UI；网页 Issues 标签页是另一路径。

## 会话与凭据

- search 桶限流（03 篇）。

## 交互流程

构 q（repo+is:issue/pr+state+词）→ 读 items[] → 需正文再走 Read（`repos/{o}/{r}/issues/{n}`）。

## 七件套取证

`gh api "search/issues?q=..." --jq '.items[]|.number'`。

## 复核记录

2026-12-16：Issue 搜索 total=0（真实空），valid。
