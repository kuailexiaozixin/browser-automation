---
name: GitHub RAW正文直取
summary: https://raw.githubusercontent.com/{o}/{r}/{ref}/{path} 纯文本直取(无base64/无JSON)，本轮SKILL.md 200/text;charset=utf-8/54232字节；contents的download_url即此；公开仓库匿名可读、私密需token；ref可branch/tag/sha
tags: [GitHub, RAW, raw.githubusercontent, download_url]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16。

## 站点事实

- URL：`https://raw.githubusercontent.com/<owner>/<repo>/<ref>/<path>`，直接返回文件**纯文本**（无 JSON 包裹、无 base64），`content-type: text/plain; charset=utf-8`。
- 本轮 SKILL.md → http=200、54232 字节，与 contents API 的 size 一致。
- `ref` 可是分支名/tag/完整 commit sha——**固定 sha 可取历史版本**（可复现）。
- contents API 单文件的 `download_url` 就是 raw 链接；大文件（contents>1MB 拒）走 raw。
- 公开仓库匿名可读；私密仓库需 token（`Authorization: Bearer`）。
- raw 是 CDN 缓存，刚推送的内容可能需数秒传播。

## 界面定位

- 无 UI；网页 blob 页"Raw"按钮对应。

## 会话与凭据

- 公开无需 token；私密/高限流带 token。

## 交互流程

已知 path → 拼 raw URL（ref 用 sha 可复现）→ 直读文本 → 失败回退 contents API。

## 七件套取证

curl raw URL；或 `gh api repos/{o}/{r}/contents/{path} --jq .download_url` 拿链接再 curl。

## 复核记录

2026-12-16：raw 200/54232 字节实测。valid。
