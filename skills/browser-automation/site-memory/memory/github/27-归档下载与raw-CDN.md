---
name: GitHub 归档下载与raw CDN
summary: 源码归档codeload.github.com/{o}/{r}/{zip|tar.gz}/refs/{heads|tags}/{ref}(本轮zip/refs/heads/main→200 application/zip)；API archive_link返回302临时URL；raw.githubusercontent.com纯文本、gist.githubusercontent.com gist raw
tags: [GitHub, codeload, raw.githubusercontent, 归档下载, CDN]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 真机实测，2026-12-16（curl + gh api）；全网调研（GitHub 官方 archive 文档）。

## 站点事实

- **源码归档**（不占 API 额度）：`https://codeload.github.com/{owner}/{repo}/{zip|tar.gz}/refs/{heads|tags}/{ref}`。
  - 本轮 `zip/refs/heads/main` → HTTP 200、`application/zip`（HEAD 请求 size=0 正常，GET 才有 body）。
  - tag 用 `refs/tags/{tag}`；格式换 `tar.gz`。
- **API 归档**：`GET repos/{o}/{r}/zipball/{ref}` / `tarball/{ref}` → 302 到临时 URL（短时有效），curl 需 `-L`。
- **raw CDN**：`raw.githubusercontent.com/{o}/{r}/{ref}/{path}` → 文件**纯文本**（本轮 README.md 直接返回正文），无 JSON 包装、不占 API 额度。
- **gist raw**：`gist.githubusercontent.com/{user}/{gist_id}/raw/{rev}/{filename}`（见 28 篇 raw_url）。

## 界面定位

- 纯 CDN/HTTP 端点，无页面 CSS。

## 会话与凭据

- 公开仓归档/raw 匿名可读；私有仓 raw 需 token（codeload 私有仓也要鉴权）。

## 交互流程

要源码包 → codeload（优先，直链）或 API zipball（302 跟 Location）→ 解压；要单文件纯文本 → raw.githubusercontent（最快，不耗额度）；要完整文件+元数据 → 走 contents（14 篇）。

## 七件套取证

`curl -sIL "https://codeload.github.com/$R/zip/refs/heads/main" -w "http=%{http_code} type=%{content_type}"`；raw 用 `curl -sL raw.githubusercontent.com/...`。

## 复核记录

2026-12-16：codeload zip 200/application/zip、raw README 纯文本实测。valid。

**Why:** 归档/raw 走独立 CDN 不占 core 额度，批量取文件优先它们。
**How to apply:** 大文件/整包下选用 codeload，单文件选用 raw。
