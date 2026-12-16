---
name: GitHub Releases读取
summary: Releases端点族list/latest/by-tag/id，release含tag_name/draft/prerelease/immutable/upload_url/tarball_url/zipball_url/body/assets；本仓assets_count=0(gh skill publish只建release不传asset)，by-tag可用
tags: [GitHub, Releases, latest, by-tag, assets, immutable]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 真机实测，2026-12-16（gh api，仓库 kuailexiaozixin/browser-automation）；全网调研（GitHub 官方 releases 文档）。

## 站点事实

- 端点族（`repos/{owner}/{repo}/releases...`）：`GET /releases`（列表）、`/releases/latest`（最新正式版，跳 draft/prerelease）、`/releases/tags/{tag}`（按 tag）、`/releases/{id}`。
- release 顶层 21 键：assets/assets_url/author/body/created_at/draft/html_url/id/**immutable**/name/node_id/prerelease/published_at/tag_name/tarball_url/target_commitish/updated_at/**upload_url**/url/zipball_url。
- `upload_url` 带 `{?name,label}` 模板（上传 asset 用）；`immutable` 新字段表发布物不可变。
- 本轮：`latest` → tag_name=v1.0.88、draft=false、prerelease=false、**assets_count=0**（gh skill publish 只建 release，不上传 asset，印证）、by tag v1.0.88 → id 484395872。

## 界面定位

- 纯 API，无页面 CSS；网页版在 `github.com/{o}/{r}/releases`。

## 会话与凭据

- 公开仓库 releases 匿名可读；私有仓需 repo scope。本轮 gh token（repo scope）读取。

## 交互流程

要最新版本查 `/releases/latest` → 要指定版本查 `/releases/tags/{tag}` → 要下载 asset 从 `assets[].browser_download_url` 取（本仓为空）→ 源码包用 tarball_url/zipball_url 或 codeload（27 篇）。

## 七件套取证

`gh api "repos/$R/releases/latest" --jq '{tag_name,assets_count:(.assets|length),...}'`；注意 `.assets[0]` 为空时勿直接取键（jq 报 "keys cannot be applied to null"），先判 length。

## 复核记录

2026-12-16：实测 latest/by-tag/list、21 键结构、assets_count=0。valid。

**Why:** latest 会跳预发布/草稿，by-tag 才是精确版本。
**How to apply:** 按版本取数用 tag，查最新稳定版用 latest。
