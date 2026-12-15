---
name: flk 站点与API架构
summary: 国家法律法规数据库是SPA，数据走law-search/* JSON API（匿名可读无登录墙）；页面路由/index/search/advanceSearch/detail?id=bbbs；API族list/enumData/aggregateData/details/download等
tags: [flk, npc, 站点架构, SPA, law-search, API族]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（cn-law-hub api_reference）。

## 站点事实

- 国家法律法规数据库 `https://flk.npc.gov.cn/`，全国人大常委会办公厅主办，标题「国家法律法规数据库」。页面是 SPA（`data-server-rendered` 风格），首屏正文短（本轮 446 字），数据全靠 XHR 加载。
- **页面路由**（调研）：`/index` 首页、`/search` 检索、`/advanceSearch` 高级检索、`/detail?id=<bbbs>` 详情、`/detail2.html?id=<bbbs>` 备用详情。
- **API 基址** `https://flk.npc.gov.cn/law-search/*`，本轮实测匿名 `fetch(credentials:'omit')` 全部 200，**无登录墙、无需 token/cookie**（cookie 为空）。
- **API 族**（本轮实测可用 + 调研）：
  - `POST /search/list` — 检索（02 篇）
  - `GET /search/enumData` — 分类树（06 篇）
  - `GET /index/aggregateData` — 首页聚合（05 篇）
  - `GET /search/flfgDetails?bbbs=` — 详情（11 篇）
  - `GET /download/pc?format=&bbbs=` — 签名下载（15 篇）
  - 调研另有 `hitDisplay`/`xgzl`/`prompts/search`/`download/batch`（本轮部分 code500，见 21 篇墓碑）

## 界面定位

- 首页顶部：说明/纠错 + 标题；检索区「标题/精确/模糊/高级检索」；类别计数区；新法速递；热门查询/下载。
- 等待条件：API 200 即数据到位，UI 元素作回退定位。

## 会话与凭据

- 匿名：cookie 实测空数组、localStorage 空、sessionStorage 仅 `__imt_handshake_page_id`（探针值，非凭据）——检索/详情/下载均不依赖登录。
- 只记 cookie 名、不记值（本轮无可记凭据）。

## 交互流程

1. `attach` 扩展会话 → `goto https://flk.npc.gov.cn/`（建同域上下文）。
2. `run-code --filename` 内绝对 URL `fetch` 各 `/law-search/*` 接口，base64 落盘解码。
3. 页面 UI 仅在需核选择器/展示时用，取数以 API 为准。

## 七件套取证

- 全部断言来自页面上下文 `fetch` + base64 落盘解码（避终端展示噪声）。扩展通道避 cdp，复用本机现成 Edge。

## 复核记录

- 2026-12-15：8 个 API 端点逐一实测，匿名可达、无 WAF 拦检索（下载签名 URL 正常）。valid。
