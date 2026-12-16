---
name: GitHub compare比较端点
summary: GET repos/{o}/{r}/compare/{base}...{head} 比较两commit/tag/分支——status/ahead_by/behind_by/total_commits/files[]/commits[]；files[]含filename/status/additions/deletions/patch(统一diff)；本轮v1.0.87...v1.0.88 ahead_by1/files25
tags: [GitHub, compare, diff, patch, ahead_by]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 真机实测，2026-12-16（gh api compare v1.0.87...v1.0.88）；全网调研（GitHub 官方 compare 文档）。

## 站点事实

- 端点：`GET repos/{owner}/{repo}/compare/{basehead}`，如 `v1.0.87...v1.0.88`（**三点**=与共同祖先比较；GitHub 用三点，非 git 两点 `..` 语义）。也接受分支名/SHA。
- 返回：`status`（ahead/behind/diverged/identical）、`ahead_by`、`behind_by`、`total_commits`、`commits[]`、`files[]`。
- `files[]` 每条：`filename`/`status`（modified/added/removed/renamed）/`additions`/`deletions`/`changes`/`patch`（**统一 diff 文本**）/previous_filename。
- 本轮实测（v1.0.87...v1.0.88）：status=ahead、ahead_by=1、behind_by=0、total_commits=1、files_count=25，首文件 INDEX.md（modified, +2/-2, patch 1092 字符）。

## 界面定位

- 纯 API；网页对应 `github.com/{o}/{r}/compare/{base}...{head}`。

## 会话与凭据

- 公开仓匿名可读；大仓比较可能要求 token。本轮 gh token 读取。

## 交互流程

定 base/head（tag/分支/SHA）→ GET compare → 看 status/ahead_by 判断差异方向 → 读 files[].patch 拿具体 diff。注意 compare 默认只返回前 300 个文件（多文件须分页）。

## 七件套取证

`gh api "repos/$R/compare/v1.0.87...v1.0.88" --jq '{status,ahead_by,files_count:(.files|length),first_file:(.files[0]|{filename,status,additions,deletions})}'`。

## 复核记录

2026-12-16：实测两 tag 比较，status/ahead_by/files/patch 字段确认。valid。

**Why:** patch 是文本 diff，改动审阅/变更摘要可直接用它，无需逐文件下载。
**How to apply:** 版本差异审阅、发布说明生成优先 compare。
