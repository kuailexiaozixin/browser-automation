---
name: 中国税网 cookie与匿名
summary: 首页cookie实测两个统计类sensorsdata2015jssdkcross/sajssdk_2015_cross_new_user(非HttpOnly,与现有手册一致)；检索与正文匿名可读、不依赖cookie值
tags: [中国税网, ctaxnews, cookie, 匿名, 统计cookie]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；现有精炼手册。

## 站点事实

- 本轮首页 `document.cookie` 名清单（只记名）：`sensorsdata2015jssdkcross`、`sajssdk_2015_cross_new_user`——两个都是**统计类 SDK cookie**（神策 sensorsdata），非 HttpOnly，与现有手册一致。
- **检索/正文匿名可读**：Search.do（02 篇）、详情页（08 篇）、period.xml（13 篇）均匿名 200，不依赖这些统计 cookie 的值。
- **不做**：不写统计 cookie 值、不拿它当登录判据。

## 界面定位

首页导航含「政策法规」即匿名可用。

## 会话与凭据

统计 cookie 不作判据，不写其值。

## 交互流程

document.cookie 取名 / context.cookies() 看 HttpOnly 标志。


## 七件套取证

`page.evaluate(() => document.cookie)` 取名，或 `context.cookies()` 看 HttpOnly 标志。

## 复核记录

2026-12-15：两统计 cookie 确认，匿名可用。valid。
