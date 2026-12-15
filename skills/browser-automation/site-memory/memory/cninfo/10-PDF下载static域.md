---
name: 巨潮资讯 PDF下载static域
summary: PDF走独立CDN GET https://static.cninfo.com.cn/{adjunctUrl}，本轮攻克(200/application/pdf/magic %PDF-/156870字节)，http与https均可；与查询域www分离，支持Range断点续传
tags: [巨潮资讯, cninfo, PDF下载, static域, Range断点]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15（攻克早期手册 unknown 点）；全网调研（baostock.NET 支持 Range、alwqx/sec DownloadPDF）。

## 站点事实

- **PDF 下载端点（本轮攻克）**：`GET https://static.cninfo.com.cn/<adjunctUrl>`，其中 adjunctUrl 是 query 返回的相对路径（本轮 `finalpage/2026-12-15/1225728932.PDF`）。
- 本轮实测：`http://` 与 `https://` 两版均 200、`content-type: application/pdf`、magic `25 50 44 46 2d`（`%PDF-`）、长度 156870 字节、`isPDF=true`——**PDF 下载确认可用**（早期手册标 unknown，本轮转正）。
- 查询域 `www` 与 PDF 域 `static` 分离（调研：防火墙策略可能不同）。
- 支持 `Range` 断点续传（调研 baostock.NET `DownloadPdfToFileAsync(resume=true)`）。
- 极少数老公告 adjunctUrl 返回 302 跳另一 CDN 域（调研），失败改用浏览器直连。

## 界面定位

页面"公告下载"捕获链接无用（调研），PDF 直链靠 adjunctUrl 拼 static 域；"全屏"看浏览器地址可得完整链接。

## 会话与凭据

匿名可下，无登录墙。

## 交互流程

query 取 adjunctUrl → 拼 static 域 → GET 下载 → 校验 `%PDF-` magic → 落盘（大文件用 Range 续传）。

## 七件套取证

`run-code` 内 fetch PDF → arrayBuffer → 取 magic/长度/ct，base64 回执（只回执元信息，不回执整个 PDF）。

## 复核记录

2026-12-15：PDF 下载 200/`%PDF-`/156870字节，http+https 均通——**unknown 转 valid**。valid。
