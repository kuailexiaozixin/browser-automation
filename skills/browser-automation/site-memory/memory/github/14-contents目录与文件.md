---
name: GitHub contents目录与文件
summary: GET /repos/{o}/{r}/contents/{path}目录返[{name,type,size,download_url,path}]、单文件返{content(base64),encoding,size,download_url}；本轮memory目录40条目、SKILL.md size54232/encoding base64；>1MB拒去download_url
tags: [GitHub, contents, 目录, base64, download_url]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16。

## 站点事实

- 端点：`GET /repos/{owner}/{repo}/contents/<path>?ref=<branch|tag|sha>`。
- **目录**响应：数组 `[{name, path, type(file|dir|symlink|submodule), size, sha, html_url, download_url}]`；本轮 `skills/browser-automation/site-memory/memory` → 40 条目（INDEX.md + 各 reference）。
- **单文件**响应：`{name, path, size, sha, encoding:"base64", content:"<base64含换行>", download_url, html_url}`；本轮 SKILL.md size=54232、encoding=base64、content 在位。
- content 是 base64 且每 60 字符换行，解码前先去换行；UTF-8 文本解码后读。
- **>1MB 文件**：contents API 拒（error 提示走 download_url/raw）。
- 路径含中文/特殊字符要 URL 编码（本轮中文文件名用 curl 自动处理）。

## 界面定位

- 无 UI；网页 blob 页对应。

## 会话与凭据

- token 提升限流；公开仓库匿名可读。

## 交互流程

列目录→按 name/type 找目标→单文件取 content base64→解码→或直接用 download_url 拿 raw。

## 七件套取证

`gh api repos/{o}/{r}/contents/{path} --jq '.[].name'`；`gh api ... --jq '.content' | tr -d '\n' | base64 -d`。

## 复核记录

2026-12-16：目录 40 条目 + 单文件 base64 实测。valid。
