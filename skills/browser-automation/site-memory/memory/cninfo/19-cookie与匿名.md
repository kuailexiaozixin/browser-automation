---
name: 巨潮资讯 cookie与匿名
summary: query/PDF/detail/股票列表均匿名可读无登录墙；访问落地页会设常规统计/会话cookie，检索接口不依赖登录cookie；不写cookie值不代登录
tags: [巨潮资讯, cninfo, cookie, 匿名, 登录探针]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；早期精炼手册内容融入本库。

## 站点事实

- **匿名可读**：本轮 query（21191）、PDF（200）、detail（200）、szse_stock.json（6273）均在 `credentials:'omit'` 或页面上下文匿名 fetch 成功，**无登录墙、无验证码**。
- 本轮未单独采集 document.cookie 名清单（落地页 goto 慢，改用接口直取）——早期手册未记具体 cookie 名，如后续需要可补采。只记形态：常规统计/会话 cookie，**非 HttpOnly 关键凭据**。
- 登录探针：`totalAnnouncement>0` 且 `announcements[]` 非空即访客可用；无需登录。

## 界面定位

登录入口仅为页面角落，不影响取数。

## 会话与凭据

不写任何 cookie 值；不代登录；复用已登录浏览器仅为避免风控，非取数必需。

## 交互流程

直接匿名 fetch 接口；遇异常先看 status/响应键，不急于登录。

## 七件套取证

fetch omit credentials 验证匿名可读。

## 复核记录

2026-12-15：四类接口匿名 200 实测；cookie 名本轮未采集（如实标注）。valid（匿名）。
