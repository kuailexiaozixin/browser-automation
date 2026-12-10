---
name: 财联社电报与资讯读取
summary: 财联社电报 /api/cache 端点访客可读（errno0、roll_data 20 条）；sign 签名非必需，页面 /api/sw POST 亦可用
tags: [财联社, cls, 电报, 舆情, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 cls_scraper.py。

## 站点事实

- 电报落地页 `https://www.cls.cn/telegraph` 可达，标题「财联社A股24小时电报-上市公司动态-今日股市行情报道」，访客可读正文（页面有 6 条 console error，不影响取数）。
- 电报主数据端点 `https://www.cls.cn/api/cache?app=CailianpressWeb&name=telegraph&os=web&sv=8.7.9&sign=<32位hex>`（GET）本轮 200、`errno:0`、`data.roll_data` 返回 20 条。首条字段：`id/type/title/brief/content/ctime/author/reading_num/level/images/audio_url/subjects/jpush/sub_titles`。`level` 取值为 `A`(重要)/`B`(中)/`C`(一般)，本轮首条为 `C`。
- 增量端点 `https://www.cls.cn/api/cache?app=CailianpressWeb&lastTime=<ctime>&name=telegraphList&os=web&sv=8.7.9&sign=<hex>`（GET）用于翻页/滚动加载，`lastTime` 取上批最后一条 `ctime`。
- 页面真实接口带 `sign` 签名参数（如 `sv=8.7.9`），但实测**去掉 `&sign=...` 后仍 200、`errno:0`**——签名非强制校验项（2026-12-10 本轮）。
- 另一条路：上游脚本用 `POST https://www.cls.cn/api/sw`，JSON body `{app:"CailianpressWeb", os:"web", sv:"8.4.6", type:"telegram"}`，响应取 `data.roll_data`；与页面 GET `/api/cache` 并存。
- 页面辅助端点（本轮 requests 可见，均 200）：`/v3/depth/banner`、`/v1/roll/recommend/conf`、`/v2/web/ad`；行情在 `x-quote.cls.cn` 子域。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 电报列表项 | 「电报」正文条目，含标题+时间+level | 未稳定登记（以 `roll_data` 接口为准） | 未登记 | 主文档，接口返回 20 条 | 直接读 `/api/cache` 响应，不依赖 DOM |
| 详情链接 | 由 `id` 拼 `/telegraph/detail/<id>` | — | — | 主文档 | 无 id 则不拼 |
| 等待条件 | 等 `/api/cache` 响应 `errno:0` | — | — | 接口直达优先 | `goto` 端点读正文 |

## 会话与凭据
- 登录探针：电报列表访客可读（`/api/cache` 返回 `errno:0` + roll_data）即视为可用；无需登录。
- 存储清单：请求参数名 `app/os/sv/sign/lastTime/name`（只记名称，不记值）；页面 cookie 为访客态，未登记登录凭据。
- 获取方式：先 `goto https://www.cls.cn/telegraph` 建立同域上下文，再页面内 `fetch` 端点；或 `goto` 端点直读 `document.body.innerText`。
- 不做：不代登录、不绕风控、不构造 sign（实测非必需）。

## 交互流程
- `goto` 电报落地页 → 从 `performance.getEntriesByType('resource')` 取本页已发出的 `/api/cache?...name=telegraph` URL（含现成 sign）→ 页面内 `fetch` 复刻 → 解析 `data.roll_data`（取 id/title/ctime/level/reading_num）。
- 翻页：用首/末条 `ctime` 作 `lastTime` 请求 `name=telegraphList` 端点。
- 失败分诊：页面内跨子域 `Failed to fetch`（如行情 x-quote 域）→ 改 `goto` 端点直读；返回 `errno!=0` → 查参数是否缺 `app/os/sv`。
- 限速：本轮串行 2 次请求未见限流；大规模采集须控频（上游设 Referer + 合理 UA）。

## 七件套取证
- 接口与计数→`playwright-cli goto` + `run-code --filename` 页面内 `fetch`，载荷用 base64 单行回执解码；页面原生接口→`requests`/`response-body` 核对状态码与响应键（本轮 request#57/61 均 200）。
- 关键断言（2026-12-10）：`/api/cache?name=telegraph` → status 200 / errno 0 / roll_data 20 条 / 首条 level=C；去 sign → status 200 / errno 0。
- 证据指针：本轮未另存截图/HAR（未留档），断言数字来自 `response-body` 与 base64 回执。

## 复核记录 2026-12-10 22:45

- 环境：playwright-cli 0.1.25，扩展通道 `msedge`（session=finmem，单会话长连，无 tab-group），route=extension。
- 断言：telegraph `/api/cache` 200/errno0/20 条、firstLevel=C、去 sign 仍 200/errno0——均实测成立。
- 结论：valid（全部断言）。上游脚本的 `/api/sw` POST 路本轮未重测，标 unknown（沿用上游记录）。
