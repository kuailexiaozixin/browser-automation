---
name: 巨潮资讯 详情页disclosure
summary: GET www.cninfo.com.cn/new/disclosure/detail?stock=代码,orgId&announcementId=&orgId= → 200 text/html(SSR,8630字节)，author meta=深圳证券信息有限公司，含PDF内联展示
tags: [巨潮资讯, cninfo, disclosure, 详情页, SSR]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（alwqx/sec detailURL）。

## 站点事实

- 详情接口：`GET https://www.cninfo.com.cn/new/disclosure/detail?stock=<代码,orgId>&announcementId=<id>&orgId=<orgId>&announcementTime=<date>`。
- 本轮实测：200、`text/html;charset=utf-8`、8630 字节（`text/html;charset=utf-8`），是**SSR 页面**（含公共头部样式、`<meta name="author" content="深圳证券信息有限公司">`、`meta renderer=webkit`）。
- 页面含 PDF 内联展示（早期博客：点"全屏"可见完整 PDF URL）。
- 详情页与 query/PDF 是三种形态：query=JSON、detail=HTML、PDF=二进制——按目标选端点。

## 界面定位

详情页 DOM 可见标题/正文/PDF 预览；但取数优先 query 接口（结构化）。

## 会话与凭据

匿名可读。

## 交互流程

要公告元信息/列表→query；要看原文版式→detail；要下载→static PDF。三者按 announcementId/adjunctUrl 关联。

## 七件套取证

fetch detail 读 status/ct/长度/head 元信息，base64 回执。

## 复核记录

2026-12-15：detail 200/HTML/8630字节/author meta 实测成立。valid。
