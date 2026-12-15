---
name: 中国税网 检索接口 Search.do
summary: GET https://www.ctaxnews.com.cn/xy/Search.do 匿名200(JSON)，响应键start/foundNum/article；企业所得税q foundNum=3496、每页20条；须带X-Requested-With头
tags: [中国税网, ctaxnews, Search.do, 检索接口, JSON]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；现有精炼手册（早期实测）。

## 站点事实

- **主检索接口**：`GET https://www.ctaxnews.com.cn/xy/Search.do`，匿名 200，`content-type: application/json;charset=UTF-8`。
- 页面上下文 fetch 带 `X-Requested-With: XMLHttpRequest` 头（与现有手册一致）。
- 响应顶层三键：`start`（起始行）、`foundNum`（命中总数）、`article[]`（结果数组）。
- 本轮实测：`q=企业所得税&pageNo=1&siteID=2&channel=1` → `foundNum=3496`、`start=0`、`article` 20 条（50 参数未给，默认每页 20）。

## 界面定位

接口直达，无 DOM 依赖；UI 搜索框（`input[name=content]`, placeholder「财税智能检索」）作回退。

## 会话与凭据

匿名可读，统计 cookie 不作判据。

## 交互流程

`goto` 主站 → 页面内 `fetch Search.do?q=<词>&pageNo=1&siteID=2&channel=1` → 断言 `foundNum` 与 `article.length` → 逐页 pageNo 递增（05 篇）。

## 七件套取证

`run-code --filename` 内 fetch，base64 落盘解码；响应 JSON 直接 `await r.json()`。

## 复核记录

2026-12-15：foundNum=3496（较早期 3485 增长，索引持续更新），20 条/页。valid。

**Why:** 页面可读不推断接口可用，接口直达优先。
**How to apply:** 先测 Search.do，失败再回退 UI。
