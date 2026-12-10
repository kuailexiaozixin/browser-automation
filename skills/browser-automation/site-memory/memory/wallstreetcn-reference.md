---
name: 华尔街见闻资讯读取
summary: 华尔街见闻 API 主域已漂移到 api-one-wscn.awtmt.com（旧 api-one.wallstreetcn.com 失效）；information-flow/lives/hot 端点访客可用，code=20000
tags: [华尔街见闻, wallstreetcn, wscn, 快讯, 舆情, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 wallstreetcn_scraper.py。

## 站点事实

- 落地页 `https://wallstreetcn.com/` 可达，标题「华尔街见闻 - 7x24财经资讯_股票_债券_外汇_黄金_实时快讯」，访客可读（页面 2 条 console error，不影响取数）。
- **关键漂移**：上游脚本写的 `api-one.wallstreetcn.com/apiv1` 本轮页面内 `fetch` 全部 `Failed to fetch`（CORS 拒绝），裸 `goto` 无响应体——该域名已不是页面数据源。页面真实请求走 **`https://api-one-wscn.awtmt.com/apiv1`**（2026-12-10 实测，requests #108-136）。
- 快讯流 `GET /apiv1/content/information-flow?accept=article,live&limit=10&cursor=&action=upglide`：`code:20000`(OK)、`data.item_count=13`、`data.items[]`(13 条)、`data.next_cursor` 存在；`resource_type` 取值 `article`/`live` 混合。
- 快讯 `GET /apiv1/content/lives?channel=global-channel&limit=10`：`code:20000`、`data.items[]`(10 条)、`data.next_cursor`/`polling_cursor`。
- 热榜 `GET /apiv1/content/articles/hot?period=all`：`code:20000`、`data` 键为 `day_items`/`offline_ids`/`week_items`。
- 轮播 `GET /apiv1/content/carousel/information-flow?channel=global&limit=5` 亦在页面请求中（200）。
- 成功判据是 `code:20000`（不是 0），失败非此值。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 信息流条目 | 首页实时流，article/live 混排 | 未稳定登记（以 API items 为准） | 未登记 | 主文档，information-flow 返回 13 条 | 直接读 API 响应 |
| 快讯条目 | lives items | — | — | 10 条 | `goto` 端点读正文 |
| 等待条件 | 等 `code:20000` + items 数组 | — | — | 接口直达优先 | `goto` 端点直读 JSON 文本 |

## 会话与凭据
- 登录探针：`code:20000` + items 非空即访客可用；无需登录。
- 请求形态：`channel` 参数（`global-channel`/`global`）、`limit`（上限 100）、`cursor`（翻页游标，从 `next_cursor` 取）、`accept`（article/live/topic/ad/chart 逗号分隔）——只记参数名。
- 获取方式：`goto https://wallstreetcn.com/` 后页面脚本从 `api-one-wscn.awtmt.com` 取数；或直接 `goto` 该 API 端点读 `document.body.innerText`（JSON 文本，已实测可读）。在 api 域页面上下文内同源 `fetch` 三个端点均成功。
- 不做：不代登录、不构造签名、不用旧 `api-one.wallstreetcn.com` 域作判据。

## 交互流程
- `goto https://api-one-wscn.awtmt.com/apiv1/content/information-flow?accept=article,live&limit=10&cursor=&action=upglide` → 读 body JSON → 取 `data.items` 与 `next_cursor`。
- 翻页：把 `next_cursor` 作为 `cursor` 再请求；快讯流用 `/content/lives` 的 `next_cursor`/`polling_cursor`。
- 失败分诊：旧域 `Failed to fetch` → 换 `api-one-wscn.awtmt.com`；`goto` 端点无正文 → 回落地页看 requests 现成 URL；`code!=20000` → 查 channel/limit 参数。
- 限速：上游设 `rate_limit`，本轮串行 3 次请求未见限流。

## 七件套取证
- 接口与计数→`playwright-cli goto` 端点 + `run-code --filename` 页面内 `fetch`，base64 单行回执解码；页面原生接口清单→`requests`（#108-136）。
- 关键断言（2026-12-10）：新域 information-flow code=20000/13 条/含 article+live/有 next_cursor；articles/hot code=20000/day_items+week_items；lives code=20000/10 条/有 cursor；旧域 fetch 全 Failed。
- 证据指针：本轮未另存截图/HAR（未留档），断言数字来自 base64 回执与 `response-body`。

## 复核记录 2026-12-10 22:47

- 环境：playwright-cli 0.1.25，扩展通道 `msedge`（session=finmem），route=extension。
- 断言：新域三端点 code=20000 + 计数、旧域失效——均实测成立。
- 结论：valid（新域可用 + 旧域失效漂移）。上游脚本旧域名需更新为新域名才可用。
