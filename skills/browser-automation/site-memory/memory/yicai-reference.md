---
name: 第一财经站内搜索读取
summary: 第一财经 /api/ajax/getSearchResult 访客可读（status1/results.numFound/results.docs[]）；关键词正常encodeURIComponent即可，页面URL双重编码非必需
tags: [第一财经, yicai, 站内搜索, 财经媒体, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 sentiment_sources.json（第一财经 yicai.com，authoritative 类）。

## 站点事实

- 首页 `https://www.yicai.com/` 可达；搜索页 `https://www.yicai.com/search?keys=<关键词>` 可达，标题「站内搜索」（页面 6 console error，不影响取数）。
- **搜索主接口** `GET https://www.yicai.com/api/ajax/getSearchResult?page=<0起>&pagesize=<n>&keys=<关键词>&type=<0全文>`：200，返回 `{status:1, message:"ok", results:{numFound, docs:[...]}}`。本轮 keys=节能环保 → `numFound:481`、`docs` 20 条；keys=券商 → `numFound:7205`、`docs` 5 条（pagesize=5）。
- `docs[]` 每条字段：`author`(数组)/`channelid`/`creationDate`(相对时间如"32分钟前"/"昨天 20:10")/`desc`/`id`/`newsDisplayType`/`pdfUrl`/`previewImage`(相对路径)/`source`(如"第一财经")/`tags`(分号串)/`title`/`topics`/`typeo`/`url`(相对路径 `/news/<id>.html`)/`weight`。
- **编码口径**：页面地址栏 keys 是双重编码（`%25E8...`），但接口实测**正常 `encodeURIComponent` 单次编码即可**（本轮 fetch 单编码"券商"返回 7205 条），复用时用单编码。
- 搜索页正文可见「你在全文中搜索X，我们共找到N条结果」，与 `numFound` 一致——可作页面断言。
- 页面辅助接口（本轮 requests，均 200）：`/api/ajax/getnavs`（导航 HTML 片段）、`/api/ajax/getranklistbykeys`、`amsapi.yicai.com/search`（广告位，非结果）。
- 详情页 URL 由 `url` 相对路径拼 `https://www.yicai.com` 得到（如 `/news/103477377.html`）。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 搜索结果条目 | 标题+摘要+来源+时间 | 未稳定登记（以 API docs[] 为准） | 未登记 | 接口返回 20 条/页 | 直接读 getSearchResult |
| 结果总数文本 | 「共找到N条结果」 | — | — | 主文档 | 读 results.numFound |
| 分类Tab | 全文/标题/新闻/视频/图集/快讯 | 未登记 | — | 主文档 | `type` 参数切换 |
| 等待条件 | 等 `status:1` + docs[] | — | — | 接口直达优先 | goto 搜索页读正文 |

## 会话与凭据
- 登录探针：`status:1` + `results.docs` 非空即访客可用；无需登录。
- 请求参数（只记名称）：`page`（0 起）/`pagesize`/`keys`/`type`（0=全文）；`creationDate` 是相对时间串，需自行换算绝对时间。
- 获取方式：`goto` 搜索页 → 页面上下文 `fetch /api/ajax/getSearchResult`（同域不被 CORS 拦，本轮实测）；或 `goto` 端点直读 `document.body.innerText`。
- 不做：不带出凭据、不把广告位 amsapi 结果当搜索结果。

## 交互流程
- 搜索：`goto` 搜索页（或直接 fetch）→ `fetch getSearchResult?page=0&pagesize=20&keys=<encodeURIComponent>&type=0` → 解析 `results.numFound` 与 `docs[]`（id/title/desc/source/creationDate/url）。
- 详情：`url` 相对路径拼 `https://www.yicai.com` → goto 详情页。
- 翻页：`page` 递增（0 起），以 `numFound`/`pagesize` 估算总页数终止。
- 失败分诊：`status!=1` → 查 keys 编码与参数；docs 空 → 换关键词或 type；跨域 fetch 失败 → goto 端点直读。
- 限速：本轮串行 2 次请求未见限流。

## 七件套取证
- 接口与计数→`playwright-cli goto` + `run-code --filename` 页面内 `fetch`（base64 回执）；页面断言→`eval document.body.innerText`；页面现成接口→`requests`/`response-body`（#32）。
- 关键断言（2026-12-10）：搜索页标题「站内搜索」；getSearchResult 200/status1/节能 环保 numFound481/docs20/首条 id103477377 source第一财经 url /news/103477377.html；单编码"券商" numFound7205/docs5；页面正文「共找到481条」。
- 证据指针：本轮未另存截图/HAR（未留档），断言来自 base64 回执与 response-body。

## 复核记录 2026-12-10 23:33

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finm3），route=extension，未用 cdp。
- 断言：搜索接口可用 + 单编码口径 + 页面总数一致——均实测成立。
- 结论：valid（站内搜索取数）。上游 sentiment_sources.json 只登记 homepage/search_urls，本轮补齐了真实 API 端点与响应结构。
