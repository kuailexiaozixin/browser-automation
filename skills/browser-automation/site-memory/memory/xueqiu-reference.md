---
name: 雪球行情与社区读取
summary: 雪球端点路径可用但访客态不稳定——预热后行情/搜索/热帖/热股普遍 400016；需在本人登录会话取数，401/400016 表示会话不足
tags: [雪球, playwright-cli, playwright-mcp, fetch, Cookie, 登录态]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套实测，2026-12-04。

## 站点事实

- 首页 `https://www.xueqiu.com/` 可达，标题“雪球 - 聪明的投资者都在这里”，页面有登录入口。
- 行情端点 `https://stock.xueqiu.com/v5/stock/quote.json?symbol=SH600519&extend=detail`：访客波动窗口曾返回 200（2026-12-04），但 2026-12-06 复核预热后普遍 `400/400016`（会话不足）——按登录态门槛处理，勿当作稳定公开端点，详见复核记录。
- 搜索端点 `https://xueqiu.com/stock/search.json?code=茅台&size=5` 直连会跳到带 token 的 `www.xueqiu.com/query/v1/search/stock.json`，返回 `stocks` 列表；不要把 token 写入记忆。
- 热帖端点 `https://xueqiu.com/v4/statuses/public_timeline_by_category.json?since_id=-1&max_id=-1&count=5&category=-1` 返回 `list`，其中每条的 `data` 是 JSON 字符串，需要二次解析。
- 热股端点 `https://stock.xueqiu.com/v5/stock/hot_stock/list.json?size=5&type=10` 返回 `data.items`。
- 腾讯行情 `https://qt.gtimg.cn/q=sh600519` 返回 GBK 文本，形如 `v_sh600519="..."`。
- 401 或错误码 `400016` 表示会话不足，需要用户本人登录。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 登录入口 | 「登录」类链接/按钮 | 未稳定登记（以正文「立即登录/注册」文本为准） | 未登记 | 主文档 | 正文文本判未登录 |
| 等待条件 | 等端点响应状态 | — | — | 接口直达优先，不依赖页面等待 | `goto` 端点直读 |

## 会话与凭据
- 登录探针：行情/热股公开端点 200 不代表已登录；`401` 或业务码 `400016` = 会话不足，须用户本人登录。
- cookie 名称（2026-12-05 本轮页面读名）：`cookiesu`、`device_id`、`smidV2`、`u`（设备/访客类，只记名称）。
- 获取方式：先 `goto` 雪球页建立站点 cookie，再页面上下文 `fetch`；跨子域失败改 `goto` 端点直读正文。名录核查用 `cookie-list --domain=xueqiu.com` 或 CDP，只记名称。
- URL token：搜索端点跳转参数名存在但**禁止记值**，只记端点形态。
- 不做：不代登录、不写凭据值。

## 交互流程
- `goto` 首页建会话 → 公开行情端点优先取数 → 搜索/热帖按同域原则（先同域页再请求，跨域失败改直连端点读正文）。
- 失败分诊：`401`/`400016`→会话不足停手（请用户登录）；跨子域 `Failed to fetch`→改 `goto` 端点；`data` 为 JSON 字符串→二次解析再取数。

## 七件套取证
- 接口→页面上下文 `fetch`/`goto` 直读回读状态码；cookie 名录→`cookie-list`（只记名称）。证据：本轮未另存截图/HAR（未留档）。

## 七件套用法

- `playwright-cli attach --extension=msedge --session=<name>` 复用 Edge 会话；先 `goto https://xueqiu.com/` 获取站点 Cookie。
- `playwright-cli eval` / `run-code` 在页面上下文发 `fetch`。`www.xueqiu.com` 与 `xueqiu.com` 属跨子域，页面内 fetch 可能报 `Failed to fetch`；此时改为 `goto` 端点直读 `document.body.innerText`。
- `playwright-cli cookie-list --domain=xueqiu.com` 或 CDP `Storage.getCookies` 可检查是否存在登录 Cookie；不要输出 Cookie 值。
- `playwright-mcp` 可用 `browser_navigate` / `browser_evaluate`；ChromeDevTools Network 可核对 401/403 与响应码。

**Why:** 行情公开端点与社区会话端点边界不同，且跨子域会触发 CORS；直连端点能绕开页面内 fetch 的跨域限制。
**How to apply:** 先取公开行情；社区数据用同一 Edge 会话直连端点，出现 401/400016 时请用户本人登录。

## 复核记录 2026-12-04 18:24

- 首页可达；行情端点与热股端点在页面内 fetch 返回 200。
- 搜索端点直连跳到带 token 的 `www.xueqiu.com/query/v1/search/stock.json`，热帖端点直连返回 `list`；页面内跨子域 fetch 仍可能 `Failed to fetch`。
- 本轮结果与此前记录一致。

## 复核记录 2026-12-05（回填）

- 首页 `https://www.xueqiu.com/` 可达，标题「雪球 - 聪明的投资者都在这里」，正文含登录注册（访客态）；cookie 名录已记名。行情/搜索端点数字沿用 2026-12-04，本轮未重测端点，标 unknown。结论：valid（首页与名录）、unknown（端点）。


## 复核记录 2026-12-06（公众号文章四组端点核验）

来源文章主张（requests.Session 预热路线）：`batch/quote.json`（symbol=SH000001,SZ399001,SZ399006,SH000688）、`hot_stock/list.json`（type=11/12/13）、`preipo/cn/query.json|preipo/hk/query.json|preipo/us/list.json`、`screener/screen.json`（order_by=follow/follow7d）。

本轮实测（七件套单会话扩展模式，访客态，`xueqiu.com/hq` 同域页内 fetch）：
- 首轮：`batch/quote.json` 双符号请求 200 可读（`data.items[].quote`：`name/current/percent/market_capital` 数值型）；九端点其余 8 个全部 `400 + error_code 400016`（会话不足）。
- 预热后重打（先 `goto` quote 端点再回 `/hq`）：**全部 9 个端点均 400/400016**，含首轮成功的 batch——说明 400016 边界不稳定，预热不能稳定解锁，这组端点实质按登录态门槛处理。
- 端点路径形态本身有效（错误体 `error_uri` 与请求路径一致，非 404）。

结论：文章四组端点路径与响应结构可信（路径存在、字段名与文章一致），但**访客态不可稳定读取**；`batch/quote` 曾在访客会话读出真值属波动窗口。复用判据不变：401/400016→请用户本人登录后取数。
