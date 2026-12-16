---
name: GitHub Events活动流
summary: Events端点族events(公开,延迟30s-6h非实时)/repos-o-r-events/users-u-events-public/orgs-o-events；event含{type,created_at,actor.login,repo.name,payload}；本仓events为ReleaseEvent、用户events跨仓PushEvent/ReleaseEvent
tags: [GitHub, Events, 活动流, 延迟, payload]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 真机实测，2026-12-16；全网调研（GitHub 官方 activity/events 文档、OpenAPI events 描述）。

## 站点事实

- 端点族：`GET /events`（全站公开事件）、`/repos/{owner}/{repo}/events`（仓库事件）、`/users/{u}/events/public`（用户公开事件）、`/orgs/{org}/events`（组织事件）、`/users/{u}/received_events`（登录者收到的事件）。
- **官方注：非实时**——事件延迟 30 秒到 6 小时，不要做实时监控。
- 每条 event：`{id, type, actor:{login}, repo:{name}, payload, created_at, public}`。
- type 常见：PushEvent / ReleaseEvent / IssuesEvent / PullRequestEvent / CreateEvent / WatchEvent / ForkEvent。
- 本轮实测：本仓 `repos/$R/events` 最近两条都是 ReleaseEvent（对应 v1.0.88/v1.0.87 发布）；用户 `users/kuailexiaozixin/events/public` 跨仓 PushEvent(nanobot-installer-ci) + ReleaseEvent(browser-automation)。

## 界面定位

- 纯 API；无页面 CSS（网页版 github.com/{u}?tab=overview 展示部分）。

## 会话与凭据

- 公开事件匿名可读；received_events 等需登录。本轮 gh token 读取。

## 交互流程

按范围选端点（全站/仓库/用户/组织）→ 读 type 判事件类型 → 从 payload 取细节（PushEvent.payload.commits、ReleaseEvent.payload.release）→ 注意延迟，勿当实时。

## 七件套取证

`gh api "repos/$R/events?per_page=2" --jq '[.[]|{type,created_at,actor:.actor.login,repo:.repo.name}]'`。

## 复核记录

2026-12-16：实测 repo events + user public events，type/actor/repo 字段确认，ReleaseEvent 与发布时点吻合。valid。

**Why:** 事件有延迟且 payload 结构随 type 变，按 type 分流解析。
**How to apply:** 做活动摘要按 type 聚合，勿按时间实时判断。
