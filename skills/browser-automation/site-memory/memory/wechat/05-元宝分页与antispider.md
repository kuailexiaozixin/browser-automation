---
name: 元宝分页与antispider
summary: 元宝响应hasMore控制翻页、page递增；顶层uuid/searchUuid/antispiderToken/timings/containerName/cost为本轮新观察字段（不做判据，仅记录）；串行低频不混综合档
tags: [微信, 元宝, 分页, hasMore, antispiderToken]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16；早期精炼手册内容融入本库。

## 站点事实

- `hasMore` 布尔控制是否继续翻页，`page` 递增（body 与 query string 都传）。
- 本轮新观察顶层字段：`uuid`/`searchUuid`（检索会话标识）、`antispiderToken`（反爬令牌）、`timings`/`cost`（耗时）、`containerName`——**不做判据，仅记录形态**，勿依赖易变字段。
- 垂直档与综合档口径不同，勿混记（03 篇）。

## 界面定位

- 无翻页 CSS（接口）；按 hasMore 驱动。

## 会话与凭据

- 同域上下文 + 两枚头（03 篇）。

## 交互流程

page=1 POST → 收 cards → hasMore=true 则 page+1 串行（加 delay）→ hasMore=false 停；遇 ok 非 true/卡空停手核头。

## 七件套取证

run-code 循环 fetch（串行），base64 回执；不并发轰炸。

## 复核记录

2026-12-16：hasMore/uuid/antispiderToken 等字段观察到；分页逻辑沿用。valid。

**Why:** antispiderToken 等是易变字段，写死会频繁失效。
**How to apply:** 只用 hasMore 做翻页判据，其余字段仅记录不依赖。
