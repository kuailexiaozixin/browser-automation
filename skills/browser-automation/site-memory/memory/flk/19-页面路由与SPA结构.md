---
name: flk 页面路由与SPA结构
summary: SPA页面路由/index/search/advanceSearch/detail?id=bbbs/detail2.html?id=；首屏正文短靠XHR填充；detail?id与detail2.html两形态；接口直达优先UI回退
tags: [flk, npc, 页面路由, SPA, detail, advanceSearch]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测（首页）+ 全网调研（cn-law-hub 路由表）。

## 站点事实

- SPA 页面路由（调研 + 本轮）：
  - `https://flk.npc.gov.cn/index` — 首页
  - `/search` — 检索结果页
  - `/advanceSearch` — 高级检索
  - `/detail?id=<bbbs>` — 法规详情（新，32位hex bbbs）
  - `/detail2.html?id=<bbbs>` — 备用详情形态（调研列，可能兼容旧 id）
- 首页 `https://flk.npc.gov.cn/` 本轮标题「国家法律法规数据库」、正文 446 字、UTF-8——首屏是 SPA 骨架 + 少量 SSR 计数，**数据靠 XHR**（aggregateData/list 等）填充。
- 页面 URL 中的 `id` 就是 bbbs（与 API 一致），可直接从 URL 取 bbbs 调详情/下载。

## 界面定位

- 首页检索框 placeholder「请输入」（现有主库记，id 为框架生成不入记）；精确/模糊 radio；类别计数块。

## 会话与凭据

- 匿名。

## 交互流程

1. goto 页面建同域上下文（必要时取 URL 里的 bbbs）。
2. 取数以 API 直达优先，UI 仅核选择器/展示。

## 七件套取证

- goto + eval 取样；接口 fetch 落盘。

## 复核记录

- 2026-12-15：首页 SPA 骨架确认、路由表来自调研。valid（路由为调研、首页为本轮）。
