---
name: GitHub Search总览
summary: Search族五端点repositories/code/issues/commits/users各有独立限流(search桶/code_search桶)；统一q限定符语法、page/per_page分页、total_count+items[]响应；本轮实测repos/commits/users有结果、code/issues为0(仓库实际无匹配)
tags: [GitHub, Search, 搜索, 总览]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16 + GitHub Search 文档。

## 站点事实

- Search 五端点：`/search/repositories`、`/search/code`、`/search/issues`（Issue+PR 共用）、`/search/commits`、`/search/users`（另有 `/search/repos`, `topics`, `labels`）。
- 统一响应顶层 `total_count` + `incomplete_results` + `items[]`。
- 限流：search 桶匿名10/min·token30/min；**code_search 单独桶 token10/min**。
- 本轮实测：`search/repositories`（q=browser-automation user:kuailexiaozixin）total=1、`search/commits`（q=... site-memory）total=3、`search/users`（q=kuailexiaozixin）total=2、`search/code`/`search/issues` total=0（仓库实际无匹配/无 issue）。**0 不是失败**，是真实无结果。

## 界面定位

- 无 UI；网页搜索框是另一路径（页面内）。

## 会话与凭据

- code_search 必须认证（或仅公开资源可匿名，但 2026 起多需 token）。

## 交互流程

按目标选端点 → 构 q 限定符（11 篇）→ 检查 total_count/items → 翻页。

## 七件套取证

`gh api "search/repositories?q=..."` 或 curl + token。

## 复核记录

2026-12-16：五端点实测，区分"真实 0 结果"与"限流失败"。valid。
