---
name: 税务总局 cookie与登录探针
summary: 匿名检索无需登录（credentials:omit也200）；cookie名单本轮实测ariauseGraymode/_yfxkpy_ssid_10009148（名称带动态数字后缀，与旧记录不同）；HttpOnly项须context.cookies()读、document.cookie读不到属正常
tags: [国家税务总局, chinatax, cookie, HttpOnly, 登录探针, 匿名]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；现有主库 chinatax-reference.md；全网调研（JSESSIONID）。

## 站点事实

- **匿名检索**：search5/关联/清单 API `credentials:'omit'` 实测 200，不依赖登录 cookie（01/02 篇）。
- **本轮 cookie 名**（`document.cookie`，只记名）：`ariauseGraymode`、`_yfxkpy_ssid_10009148`。
  - **与现有主库差异**：主库记 `_yfxkpy_ssid_10003701`/`bm29000002`；本轮是 `_yfxkpy_ssid_10009148`——**`_yfxkpy_ssid_` 后数字是动态站点/会话后缀，会变**，勿写死具体值。
  - `ariauseGraymode`：灰度模式标记（ariause）。
- **HttpOnly**（主库实测）：`bm29000002`（www.chinatax.gov.cn，HttpOnly，`document.cookie` 读不到属正常，须 `context.cookies()`/CDP 读）；本轮 `document.cookie` 未见它正印证 HttpOnly 特性。均 SameSite=Lax（主库）。
- **登录探针**：页面正文含"登录"链接即未登录态（首页/页眉）；正文含导航+正文即接口可用。取数不因未登录受阻。
- JSESSIONID 首次调用会设（调研），非必需。

## 界面定位

- 页眉"登录"链接 = 未登录探针；匿名态可正常检索。

## 会话与凭据

- 只记 cookie 名/标志，不记值；HttpOnly 项别用页面脚本判"不存在"。

## 交互流程

cookie 处理工作流：1) 匿名 fetch 取数（无需登录）→ 2) 需读 cookie 名单用 `page.context().cookies()`（含 HttpOnly）→ 3) `document.cookie` 读不到 HttpOnly 属正常 → 4) 动态数字后缀的 cookie 名只记模式 → 5) 遇登录墙才标记受阻（本站基本不遇）。

## 七件套取证

- `page.context().cookies()` 取全量（名/domain/httpOnly/sameSite），`document.cookie` 仅非 HttpOnly。

## 复核记录

- 2026-12-15：本轮 cookie 名（含动态后缀）、匿名可读、HttpOnly 现象均实测确认；修正主库固定 cookie 名为动态模式。valid。
