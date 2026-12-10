---
name: 天天基金净值与估值读取
summary: 天天基金详情页SSR直出净值+内嵌Data_netWorthTrend历史数组（6063条）；api.fund/f10/lsjz跨域fetch被拦、裸goto需Referer(ErrCode:-999)
tags: [天天基金, 基金净值, eastmoney, lsjz, SSR, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 eastmoney_scraper.py 基金净值段。

## 站点事实

- 基金详情页 `https://fund.eastmoney.com/<6位代码>.html` 可达，如 000001 标题「华夏成长混合(000001)基金净值_估值_行情走势—天天基金网」（页面 8 console error/9 warning，不影响取数）。
- **主取数路径（SSR + 内嵌数据，访客可用）**：详情页服务端直出「单位净值 (2026-12-10) 1.0610 0.57% / 累计净值 3.6340」；页面内嵌 `window.Data_netWorthTrend` 为历史单位净值数组（本轮 000001 共 **6063 条**，元素 `{x:毫秒时间戳, y:净值, equityReturn:日涨跌幅, unitMoney:分红}`，last `{x:1796832000000, y:1.061, equityReturn:0.57}`）；`window.Data_ACWorthTrend` 为累计净值数组（object）。取数只需 `goto` 详情页 + `page.evaluate` 读全局数组，不需任何接口。
- 历史净值 API `https://api.fund.eastmoney.com/f10/lsjz?fundCode=<6位>&pageIndex=1&pageSize=<n>&startDate=&endDate=`：响应 `{Data:{LSJZList:[...]}, TotalCount, ErrCode, ...}`，行字段含 `FSRQ/DWJZ/LJJZ/JZZZL` 等。但本轮两种自动化取法均失败——裸 `goto` 返回 `ErrCode:-999`（缺 Referer）、基金页上下文 `fetch` 报 `Failed to fetch`（跨子域 CORS）。该 API 需从 `api.fund.eastmoney.com` 原生环境带 Referer 调用，自动化优先走 SSR 内嵌数据。
- 实时估值接口 `https://fundgz.1234567.com.cn/js/<code>.js`（JSONP）：裸 `goto` 返回错误页（「页面不存在」），非稳定端点，本轮标 unknown。
- 净值日期口径：单位净值为最近交易日（本轮 2026-12-10），历史数组 `x` 为 epoch 毫秒。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 单位净值 | 正文「单位净值 (日期) 数值 涨幅」 | 未登记（SSR 文本） | 未登记 | 主文档 | 读 `Data_netWorthTrend` 末项 |
| 累计净值 | 正文「累计净值 数值」 | — | — | 主文档 | 读 `Data_ACWorthTrend` |
| 历史净值数据 | 内嵌全局数组 | `window.Data_netWorthTrend` | — | 页面脚本，6063 条 | 页面内 `eval`/`run-code` 读取 |
| 等待条件 | 等 `Data_netWorthTrend` 为数组 | — | — | goto 后立即可读 | — |

## 会话与凭据
- 登录探针：`goto` 详情页能读到「单位净值」文本 + `Data_netWorthTrend` 数组即访客可用；无需登录。
- 获取方式（只记名称）：lsjz 参数 `fundCode/pageIndex/pageSize/startDate/endDate`；页面代码为 6 位数字（上游 `.zfill(6)`）。
- 请求头（上游，只记名称）：lsjz 需 Referer `fund.eastmoney.com/f10/`；本轮自动化未用到。
- 不做：不绕过 -999/跨域限制、不带出凭据。

## 交互流程
- 取数：`goto https://fund.eastmoney.com/<code>.html` → `run-code` 读 `window.Data_netWorthTrend`（末项为最新净值）+ `document.body.innerText` 取单位/累计净值文本。
- 失败分诊：详情页 404/无净值文本 → 代码不存在或非开放式基金；lsjz `ErrCode:-999`→缺 Referer（改走 SSR）；`Failed to fetch`→跨子域 CORS（改走 SSR）；估值 JS 错误页→端点失效，不用。
- 限速：SSR 单次 goto 即可取全历史，无需翻页/高频请求。

## 七件套取证
- 页面数据与内嵌数组→`playwright-cli goto` + `run-code --filename`（`page.evaluate` 读 `window.Data_netWorthTrend`），base64 单行回执解码。
- 关键断言（2026-12-10）：详情页 000001 标题正确、SSR 单位净值 1.0610/日期 2026-12-10、`Data_netWorthTrend` 6063 条/last{y:1.061,equityReturn:0.57}/first{y:1}、`Data_ACWorthTrend` 存在；lsjz 裸 goto ErrCode:-999、页内 fetch Failed、fundgz JS 错误页。
- 证据指针：本轮未另存截图/HAR（未留档），断言来自 base64 回执与 `eval`。

## 复核记录 2026-12-10 23:18

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finm2），route=extension，未用 cdp。
- 断言：SSR + 内嵌数组可用、两条 API 路受阻——均实测成立。
- 结论：valid（SSR/内嵌数据取数）；lsjz/fundgz 两路 unknown（本轮被 CORS/-999/错误页拦，不写可用断言）。上游 eastmoney_scraper.py 的 lsjz 直取在自动化环境不可靠，应优先 SSR 内嵌数据。
