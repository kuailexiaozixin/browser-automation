---
name: GitHub Gist读取
summary: Gist端点族gists/gists-public/gists-id/gists-id-comments/revision；详情files是对象(key→{type,size,truncated,raw_url})，raw_url在gist.githubusercontent.com含revision sha；truncated须走raw_url
tags: [GitHub, Gist, raw_url, truncated, gist.githubusercontent]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 真机实测，2026-12-16（gh token 含 gist scope）；全网调研（GitHub 官方 gists 文档、octokit endpoints）。

## 站点事实

- 端点族：`GET /gists`（登录者 gist，匿名则全部 public）、`/gists/public`（按更新排序，分页上限 3000）、`/gists/{id}`、`/gists/{id}/comments`、`/gists/{id}/{sha}`（取某 revision）。
- 详情 `files` 是**对象**（不是数组），key 是文件名 → `{type, size, truncated, raw_url, content}`。
- `raw_url` 形如 `gist.githubusercontent.com/{user}/{gist_id}/raw/{revision_sha}/{filename}`，含 revision sha（对应历史版本）。
- `truncated=true` 时 `content` 被截断，须走 `raw_url` 取全文。
- 本轮实测：登录用户 1 个 secret gist（public=false），files 文件名 `Blank snippet (1).EXCEL.yaml`，type=text/x-yaml、size=1444、truncated=false；`comments=0`。

## 界面定位

- 纯 API；网页在 `gist.github.com/{user}/{gist_id}`。

## 会话与凭据

- 公开 gist 匿名可读；列出登录者 gist 需 token（gist scope）。本轮 gh token 含 gist scope。

## 交互流程

`/gists` 列 → 取 gist_id → `/gists/{id}` 读 files → 小文件直接读 `content`、truncated 走 `raw_url` → 需历史版本用 revision 端点。

## 七件套取证

`gh api "gists/$GID" --jq '{id,public,files:[(.files|to_entries[]|{key,type:.value.type,size:.value.size,truncated:.value.truncated,raw_url:.value.raw_url})]}'`。

## 复核记录

2026-12-16：实测 gists 列表 + 详情，files 对象结构/raw_url/truncated 字段确认。valid。

**Why:** files 是对象且大文件 content 会截断，按数组取或只读 content 都会漏。
**How to apply:** 遍历用 to_entries，全文走 raw_url。
