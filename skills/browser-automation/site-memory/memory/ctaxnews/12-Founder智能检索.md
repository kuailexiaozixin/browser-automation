---
name: 中国税网 Founder智能检索
summary: 首页搜索表单action=search.ctaxnews.com.cn/founder/SearchServlet.do(POST,字段content/search/siteID)是方正Founder智能检索；本轮fetch该域Failed(跨域/不可达)，与xy/Search.do是两条独立路
tags: [中国税网, ctaxnews, Founder, SearchServlet, 智能检索, 墓碑]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；现有精炼手册（表单 action 记录）。

## 站点事实

- 首页搜索表单：`action="http://search.ctaxnews.com.cn/founder/SearchServlet.do"`、`method=post`、字段 `content`（text，placeholder「财税智能检索」）/`search`（submit）/两个 `siteID`（hidden）——方正 Founder 智能检索系统。
- **本轮实测**：页面内 `fetch('https://search.ctaxnews.com.cn/founder/SearchServlet.do', {method:'POST',...})` → **`TypeError: fetch failed`**（跨域到独立子域或该接口不可达）。标墓碑，不判为"检索主路"。
- **与 xy/Search.do 是两条独立路**：`xy/Search.do` 本轮 200 可用（02 篇），是可靠主路；Founder 接口作观察，不依赖。

## 界面定位

表单 UI 作回退；接口主路用 xy/Search.do。

## 会话与凭据

匿名可读，无登录墙。

## 交互流程

fetch Founder 记失败原文，主路走 xy/Search.do。


## 七件套取证

fetch Founder 失败记原文；主路 xy/Search.do。

## 复核记录（墓碑）

2026-12-15：Founder SearchServlet fetch failed（跨域/不可达），主路仍 xy/Search.do。受阻墓碑。

**Why:** 表单 action 不等于可用接口。
**How to apply:** 检索走 xy/Search.do，Founder 仅在 UI 回退时观察。
