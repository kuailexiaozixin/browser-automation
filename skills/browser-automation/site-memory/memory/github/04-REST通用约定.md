---
name: GitHub REST通用约定
summary: REST约定——base api.github.com、Accept:application/vnd.github+json、X-GitHub-Api-Version:2022-11-28、Bearer token；404=真不存在、401/403=认证/限流；contents API>1MB拒去raw；gh api自动带认证
tags: [GitHub, REST, 约定, media-type, gh-api]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16 + GitHub 官方 REST 文档。

## 站点事实

- base URL `https://api.github.com`，需头 `Accept: application/vnd.github+json`、`X-GitHub-Api-Version: 2022-11-28`（本轮实测带此三头成功）。
- 认证 `Authorization: Bearer <token>`；`gh api` 子命令自动带认证与头，优先用（本轮 `gh api repos/... --jq` 成功）。
- 状态码语义：`200` 成功、`404` 资源真不存在（contents 文件 genuinely absent）、`401/403` 认证失败或限流、`422` 搜索校验失败（无权 repo: 限定符）、`301` 资源迁移。
- contents API 单文件 **>1MB 拒绝**，引导走 `download_url`（raw 端点）。
- 分页用 `?page=&per_page=`，响应头 `Link` 给 next/prev/last。

## 界面定位

- 无 UI，纯接口。

## 会话与凭据

- token 现场取不落盘（02 篇）。

## 交互流程

优先 `gh api`（自带认证/头）→ 需自定义用 curl 带全头 → 读状态码/响应头分诊（21 篇）。

## 七件套取证

`gh api <path> --jq <filter>`；curl 带 Accept+Api-Version+Bearer。

## 复核记录

2026-12-16：REST 三头 + gh api 路径实测成功。valid。
