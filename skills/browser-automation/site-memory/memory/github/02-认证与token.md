---
name: GitHub 认证与token
summary: gh本机已登录(keyring)auth status查scopes；gh auth token取token(只内存不落memory)；匿名60/h、PAT5000/h，token scopes本轮gist/read:org/repo/workflow；"未登录"多为环境变量假象
tags: [GitHub, 认证, token, scopes, gh-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16；用户长期背景（本机 gh 一直登录，"未登录"多为环境变量缺失假象）。

## 站点事实

- 本机 `gh auth status`：`Logged in to github.com account kuailexiaozixin (keyring)`，Active account=true，Token scopes=`gist/read:org/repo/workflow`（本轮）。
- `gh auth token` 可取 token（本轮长度 40）——**只在进程内存/临时变量用，绝不写入 memory 或文档**。
- 匿名请求绑源 IP，限额 60/h；PAT 认证限额 5000/h（03 篇）。
- 会话偶报"未登录"多为环境变量（`APPDATA`/`GH_TOKEN`）缺失的假象，先补环境变量再判。

## 界面定位

- 网页登录态与 API token 独立：网页看 Dashboard 仓库列表，API 看 `/user` 或 `gh auth status`。

## 会话与凭据

- 只记 cookie/scopes 名，不记 token 值、不记 cookie 值。token 用 `gh auth token` 现场取。

## 交互流程

先 `gh auth status` 确认登录与 scopes → 需要 API 时 `TOK=$(gh auth token)` 注入进程 → 用完即弃，不落盘。

## 七件套取证

bash 里 `TOK=$(powershell ... 环境变量)` 或 `gh auth token`；curl `-H "Authorization: Bearer $TOK"`。

## 复核记录

2026-12-16：gh 登录态、scopes、token 可用性实测确认。valid。
