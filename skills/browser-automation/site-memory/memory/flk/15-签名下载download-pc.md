---
name: flk 签名下载 download-pc
summary: GET /law-search/download/pc?format=docx|pdf&bbbs= 匿名200，data.url是flkoss.obs-bj2.cucloud.cn签名URL(X-Amz-Signature)、data.urlIn内网不可用；本轮宪法docx/pdf均成功；pdf无版本时可能空data须回退docx
tags: [flk, npc, download, 签名URL, oss, docx, pdf]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（cn-law-hub、nigo-skills）。

## 站点事实

- `GET https://flk.npc.gov.cn/law-search/download/pc?format=<docx|pdf>&bbbs=<bbbs>` 匿名 200、`code:200`、`msg:"操作成功"`、`data:{url, urlIn}`。
- **本轮实测**：宪法 docx → `data.url` 形如 `https://flkoss.obs-bj2.cucloud.cn/prod/19821204/...docx?response-content-disposition=attachment...&X-Amz-Signature=...`（带签名）；`data.urlIn` 是内网 `172.16.*` 地址（不可外用）。pdf 同样成功（宪法有 pdf 版）。
- 下载文件：用 `data.url`（签名 OSS URL）GET，带 User-Agent；`urlIn` 忽略。
- **回退**：调研"部分法规无 pdf 版时 format=pdf 返回 200 但 data 空"，此时回退 docx。
- **不要用** flfgDetails 的 `ossFile.*Path` 直接拼 URL（返回 SPA 首页，13 篇）。

## 界面定位

- 详情页下载按钮链路 → download API → 签名 URL。

## 会话与凭据

- 匿名取签名 URL；批量下载注意 WAF cookie（18 篇）。

## 交互流程

1. flfgDetails 确认有 pdf 否（ossFile）。
2. download/pc?format=docx（或 pdf）→ data.url。
3. GET data.url 存文件；空 data 回退 docx。

## 七件套取证

- GET + base64 回执记 urlHead/签名标志；实际文件下载用 fetch(arrayBuffer) 或页面下载。

## 复核记录

- 2026-12-15：宪法 docx/pdf 签名 URL 均成功。valid。
