---
name: 北交所上市公司列表读取
summary: 北交所官网nqxxCnzq.do JSONP首载可用（xxzqdm/xxzqjc等字段），重复fetch被反爬返回{msg}；东财降级fs=m:0+t:81+t:82+t:83已失效(rc102)，改m:0+t:81(total6708)
tags: [北交所, bse, 上市公司, JSONP, 降级源, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 exchange_scraper.py 北交所段。

## 站点事实

- 上市公司页 `https://www.bse.cn/nq/listedcompany.html` 可达，标题「股票列表 - 北京证券交易所」（页面 1 console error/1 warning）。
- **官网主接口** `POST https://www.bse.cn/nqxxController/nqxxCnzq.do`，JSONP 回调（页面用 `callback=jQuery<时间戳>`，响应 `jQuery...([{content:[...]}])`）。页面首次加载触发的请求（本轮 #490）200 且返回完整数据：`[0].content[]` 每条形如 `{xxzqdm:"920000", xxzqjc:"安徽凤凰", xxhyzl:"汽车制造业", xxssdq:"安徽省", xxgprq/xxfxrq:"20201223", xxdtjg:6.75, xxjsrq:"20261210", xxzbqs:"国元证券..."}`。
- 字段名是 `xx` 前缀（`xxzqdm` 代码 / `xxzqjc` 名称 / `xxhyzl` 行业 / `xxssdq` 地区 / `xxdtjg` 当日价 / `xxzbqs` 主办券商）——**上游脚本映射的 `zqdm/zqjc/ssrq` 等无 xx 前缀键名对不上**，复用须按实际字段取。
- **反爬特征**：同一 JSONP URL 在页面首载后可取完整数据，但本轮在页面上下文重复 `fetch`（GET 与 POST 均试）返回 `{"msg":...}`（限流/校验信号），非稳定可复刻取数；不宜高频轮询。
- 字典接口 `GET /listedDictionary/getDic.do?callback=...&dictCode=profession_type|district2`（200）供筛选项。
- **东财降级源**（仓库主推的可靠备用）：`https://push2.eastmoney.com/api/qt/clist/get`。本轮实测——仓库写的 `fs=m:0+t:81+t:82+t:83` 返回 `rc:102, data:null`（**已失效**）；`fs=m:0+t:81` 返回 `rc:0, total:6708`, 首条 `f12:"873649"`（北交所股票）；`fs=b:MK0101` 返回 `total:211` 但首条 `02701` 是指数代码（北证指数成分，非个股）。**降级应改用 `m:0+t:81`**。
- 筛选参数（官网，只记名称）：`page/typejb/xxfcbj/xxzqdm/sortfield/sorttype/pagesize`。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 股票列表 | 页面股票表格（代码/名称/行业） | 未稳定登记（以 JSONP content[] 为准） | 未登记 | 主文档 | 读 nqxxCnzq 或东财 clist |
| 筛选项 | 行业/地区下拉 | 未登记 | — | 主文档 | 读 getDic.do |
| 等待条件 | 等 JSONP content[] 非空 | — | — | 首载请求优先 | 东财 clist 降级 |

## 会话与凭据
- 登录探针：官网页可达且首载 nqxxCnzq 返回 content[] 即访客可用；无需登录。
- 获取方式（只记名称）：官网 JSONP `callback`/`page`/`typejb`/`xxfcbj`/`pagesize`；东财 `fs`/`pn`/`pz`/`fid`/`fields`。
- 请求头（上游，只记名称）：官网 Referer `bse.cn/nq/listedcompany.html`、User-Agent；东财 Referer `quote.eastmoney.com`。
- 获取方式：官网首载从 `requests`/`response-body` 读现成 JSONP（重复 fetch 会被 {msg} 拦）；稳定取数优先东财 clist（`fs=m:0+t:81`，goto 端点直读，rc:0/total）。
- 不做：不高频轮询官网接口、不带出凭据。

## 交互流程
- 官网：`goto` listedcompany.html → 从 `requests` 取首载 nqxxCnzq 请求 → `response-body` 读 JSONP → 剥回调取 `[0].content[]`，按 `xxzqdm/xxzqjc/xxhyzl` 取字段。
- 降级：`goto` 东财 clist（`fs=m:0+t:81&fields=f12,f14,...`）→ 断言 `rc:0` + `data.total` + `data.diff[]`。
- 失败分诊：官网重复 fetch 返回 {msg} → 判定反爬，改用首载 response-body 或东财降级；东财 `rc:102/data:null` → fs 参数失效，换 `m:0+t:81`；`b:MK0101` 首条是指数代码 → 不是个股列表，别用。
- 限速：官网接口勿重复请求；东财 clist 低频。

## 七件套取证
- 接口与计数→`playwright-cli goto` + `requests`/`response-body`（官网 #490）、`goto` 端点 + `eval`（东财）；JSONP 剥壳→`run-code` base64 回执。
- 关键断言（2026-12-10）：官网页标题正确、首载 nqxxCnzq 200+content[](安徽凤凰 920000 等字段)、重复 fetch 返回 {msg}；东财 `m:0+t:81+t:82+t:83` rc:102、`m:0+t:81` rc:0/total6708/首条873649、`b:MK0101` total211/首条02701(指数)。
- 证据指针：本轮未另存截图/HAR（未留档），断言来自 response-body 与 eval。

## 复核记录 2026-12-10 23:19

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finm2），route=extension，未用 cdp。
- 断言：官网首载可用+重复受限、东财fs参数漂移——均实测成立。
- 结论：valid（官网首载 + 东财 `m:0+t:81` 降级）；官网重复 fetch 取数 unknown（反爬 {msg}）。上游 exchange_scraper.py 两处须修：字段名加 xx 前缀、东财降级 fs 改 `m:0+t:81`。
