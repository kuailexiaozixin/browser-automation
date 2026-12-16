---
name: cookie与登录态
summary: 元宝so.qq.com cookie含cuid(HttpOnly须context.cookies()读)/SNUID/a_pk/a_sk等；搜狗iweixin本轮实测SNUID；SNUID/SUV是搜狗反爬校验核心、频繁访问弹验证码后换新；只记名不记值
tags: [微信, cookie, cuid, HttpOnly, SNUID, SUV]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16；早期精炼手册内容融入本库；全网调研（lxspider 搜狗微信案例）。

## 站点事实

- **元宝 so.qq.com cookie 名**（现有案例）：`cuid`（**HttpOnly**，须 `context.cookies()` 读，页面脚本判缺失会误报）、`SNUID`、`a_pk__02`、`a_sk__05`、`a_pk__04`、`a_sk__10`、`a_sk__07__0WEB0783R2JURDUU`——多数统计/设备类。
- **搜狗 iweixin 本轮实测**：`document.cookie` 只含 `SNUID`（登录态会话）。
- **SNUID/SUV 是搜狗反爬校验核心**（调研 lxspider）：服务端返回，初次访问即得；频繁访问弹图文验证码，完成验证后返回新 SNUID；SUV 来源校验宽松（真实参数即可，如 `pb.sogou.com/cl.gif` 取）。
- 只记 cookie **名**，不记值。

## 界面定位

- 登录探针：元宝 `ok:true` + cards 非空；搜狗 iweixin 正文非空；未登录≠无结果，先核参数/头。

## 会话与凭据

- HttpOnly 的 cuid 用 `page.context().cookies()` 读（只取名/标志）。

## 交互流程

同域开页 → 让服务端下发 cookie → 带 cookie 检索 → 遇验证码/403 换会话（18 篇）。

## 七件套取证

`page.context().cookies()`（HttpOnly 名）；document.cookie（非 HttpOnly 名）；均 base64 回执。

## 复核记录

2026-12-16：搜狗 iweixin cookie=SNUID；元宝 cookie 沿用早期记录。valid。
