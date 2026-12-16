---
name: 元宝next-page检索接口
summary: POST so.qq.com/searchweb/api/search/next-page?query=&page= 是公众号检索主路——sp.tab=weixin_vertical、体query/page/sp、头x-original-uri；本轮实测200/ok:true/cards27，顶层cards（data.cards已失效）
tags: [微信, 元宝, so.qq.com, next-page, weixin_vertical]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16（会话 wx），早期精炼手册内容融入本库。

## 站点事实

- 主接口：`POST https://so.qq.com/searchweb/api/search/next-page?query=<词>&page=<n>`，body JSON `{query, page, sp:{tab:"weixin_vertical"}}`。
- 本轮实测：先在 `so.qq.com` 域建上下文，`credentials:'include'` POST → status 200、`ok:true`、**顶层 `cards`（27 条）**；`data.cards` 旧路径已失效（dataKeys 空）。
- 响应顶层键（本轮）：`ok/cards/hasMore/uuid/searchUuid/antispiderToken/timings/containerName/cost`——比现有案例多出 antispiderToken/timings 等新字段。
- 综合档 `sp={}` 非同一路，勿混记口径。

## 界面定位

- 无稳定结果 CSS（接口取数）；元宝首页搜索框 `input[placeholder*="输入关键词"]`（id/name 空）。
- 等待条件：接口 200 且 `cards` 非空。

## 会话与凭据

- 需先开 `so.qq.com` 同域页再带两枚头 POST（03 篇）；异域上下文直连易失败。
- cookie 只记名（17 篇）。

## 交互流程

同域开 so.qq.com → 带 `weixin_vertical`+`x-original-uri` POST → 读顶层 `cards` → 主机白名单校验（19 篇）→ 回 mp 页取正文。

## 七件套取证

`run-code` 页面上下文 `fetch(...,{method:'POST',headers,body,credentials:'include'})`，base64 单行回执落盘解码。

## 复核记录

2026-12-16：cards=27（早期 28，浮动正常），顶层 cards 确认、data.cards 失效。valid。

**Why:** 页面可读≠接口可用，且响应结构会变（data.cards→cards）。
**How to apply:** 始终读顶层 cards，遇空先核两枚头与 tab。
