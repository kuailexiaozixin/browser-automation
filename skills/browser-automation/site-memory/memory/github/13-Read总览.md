---
name: GitHub Read总览
summary: Read族五路径——contents(列目录/单文件base64)/git-trees(递归树)/RAW(纯文本)/GraphQL(一次多资源)/网页DOM；本轮全部实测可用(contents 40条目/trees 495/raw 200/GraphQL text)，与Search互补
tags: [GitHub, Read, 读取, contents, 总览]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16 + 官方文档。

## 站点事实

- Read 族路径（本轮全部实测可用）：
  - **contents API** `GET /repos/{o}/{r}/contents/{path}`：列目录（本轮 memory 目录 40 条目）/单文件（base64 content+download_url）。
  - **git/trees** `GET /repos/{o}/{r}/git/trees/{ref}?recursive=1`：递归树（本轮 495 条目、truncated=false）。
  - **RAW** `https://raw.githubusercontent.com/{o}/{r}/{ref}/{path}`：纯文本（本轮 SKILL.md 200/54232 字节）。
  - **GraphQL** `POST /graphql`：一次查多资源（本轮 repo+name+stars+Blob.byteSize/text 成功）。
  - **网页 DOM**：扩展读仓库页/README（18 篇）。
- Search 找"在哪"，Read 取"是什么"——两族限流/端点独立。
- contents 单文件 >1MB 拒，走 raw download_url。

## 界面定位

- 网页 blob 页可见文件内容；API 无 UI。

## 会话与凭据

- token 提升限流（03 篇）；raw 公开仓库匿名可读。

## 交互流程

已知路径→Read 直取；不知路径→先 Search/trees 定位→Read。大目录优先 git/trees 一次拿全，避免逐目录 contents。

## 七件套取证

`gh api repos/{o}/{r}/contents/{path}` / `git/trees/{ref}?recursive=1`；curl raw；GraphQL POST。

## 复核记录

2026-12-16：五路径全实测可用，valid。
