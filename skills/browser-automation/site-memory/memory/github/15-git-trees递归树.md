---
name: GitHub git-trees递归树
summary: GET /repos/{o}/{r}/git/trees/{ref}?recursive=1一次取全树[{path,type,size,sha,url}]、truncated标志；本轮main树495条目truncated=false；比逐目录contents高效，配合single-file读内容
tags: [GitHub, git-trees, 递归, truncated]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16。

## 站点事实

- 端点：`GET /repos/{owner}/{repo}/git/trees/<tree_sha|branch|tag>?recursive=1`。
- 响应：`{sha, truncated, tree:[{path, mode, type(blob|tree|commit), size, sha, url}]}`。
- 本轮 `git/trees/main?recursive=1` → **tree 495 条目、truncated=false**（仓库全树一次拿全）。
- **truncated=true** 表示树太大被截断（>100000 条目或 >7MB），须改用非递归逐层遍历。
- tree 条目只有 path/sha/size，**无文件内容**——拿到目标 path 后用 contents（14 篇）或 raw（16 篇）取内容。
- 目录级条目 type=tree、文件=blob；可按 path 前缀过滤子目录。

## 界面定位

- 无 UI。

## 会话与凭据

- token 提升限流。

## 交互流程

`git/trees/{ref}?recursive=1` 一次拿全 → 检查 truncated → 按 path 过滤 → 对目标 blob 用 contents/raw 取内容。

## 七件套取证

`gh api "repos/{o}/{r}/git/trees/main?recursive=1" --jq '.tree[].path'`。

## 复核记录

2026-12-16：递归树 495 条目、truncated=false 实测。valid。
