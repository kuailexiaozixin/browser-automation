---
name: 中国货币网LPR利率读取
summary: LPR最新走bk-lpr.json（1Y3.00/5Y3.50），历史走LprHis POST须带startDate/endDate（仓库只传pageNum会返回空records）
tags: [中国货币网, chinamoney, LPR, 利率, shibor, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 market_data_scraper.py。

## 站点事实

- LPR 页面 `https://www.chinamoney.com.cn/chinese/bklpr/` 可达，标题「LPR_贷款市场报价利率_LPR报价行名单_中国货币网」（页面 4 console error，不影响取数）。
- 所有接口返回统一包络 `{head:{rep_code:"200", tstext:"2026-12-10 23:16:21", ...}, data:{...}, records:[...]}`；成功判据 `head.rep_code=="200"`。
- **最新 LPR（页面现成主路径）**：`POST https://www.chinamoney.com.cn/r/cms/www/chinamoney/data/currency/bk-lpr.json`（页面实际带 `?t=时间戳`）；`data.showDateCN="2026-11-20 9:00"`、`records=[{termCode:"1Y", shibor:"3.00", shibIdUpDown:"---"}, {termCode:"5Y", shibor:"3.50", shibIdUpDown:"---"}]`（字段名沿用 shibor 但实际是 LPR 值）。
- **历史 LPR**：`POST https://www.chinamoney.com.cn/ags/ms/cm-u-bk-currency/LprHis`，JSON body `{startDate, endDate, pageNum, pageSize}`，页面上下文 fetch 可用。本轮带 `{startDate:"2025-01-01", endDate:"2026-12-10", pageNum:1, pageSize:10}` → `rep_code:200`、`records` 12 条、每条形如 `{1Y:"3.00", 5Y:"3.50", showDateEN:"20 Nov 2026", showDateCN:"2026-11-20"}`。
- **关键修正**：仓库脚本 `get_lpr_rates` 只传 `{pageNum, pageSize}`（无日期），本轮复测该形态 `records:[]`（空）；**必须带 startDate/endDate 才有历史记录**。页面另用 `LprChrtS`/`LprChrtCSV`（带 startDate）作图，也可作历史源。
- 页面辅助接口（本轮 requests，均 200）：`/r/cms/chinese/chinamoney/html/currency/lpr-cn.html`、`lpr-chart-cn.html`。
- 历史区间口径：LPR 自 2019-08 改革，页面 showDate 示例「2021-12 - 2026-11」。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 最新LPR展示 | 页面 LPR 报价表（1Y/5Y） | 未稳定登记（以 bk-lpr.json records 为准） | 未登记 | 主文档 | 读 bk-lpr.json |
| 报价行名单 | 页面 LPR 报价行列表 | — | — | 主文档 | 仅页面可见 |
| 等待条件 | 等 `rep_code:200` + records | — | — | 接口直达优先 | goto 落地页看现成请求 |

## 会话与凭据
- 登录探针：`bk-lpr.json` 返回 `rep_code:200` + records 含 1Y/5Y 即访客可用；无需登录。
- 请求形态（只记名称）：bk-lpr.json 用 POST（可带 `t` 时间戳）；LprHis JSON body 用 `startDate/endDate/pageNum/pageSize`；LprChrtS 用 `startDate`。
- 请求头（上游，只记名称）：Referer `www.chinamoney.com.cn`、X-Requested-With XMLHttpRequest。
- 获取方式：`goto` LPR 页 → 页面上下文 `fetch` bk-lpr.json（最新）/ LprHis（历史，带日期）；同域 POST 不被 CORS 拦（本轮实测）。
- 不做：不带出凭据、不构造签名字段。

## 交互流程
- 最新：`goto` LPR 页 → `fetch bk-lpr.json`（POST）→ 取 `records`（1Y/5Y 的 shibor 字段即 LPR 值）+ `data.showDateCN`。
- 历史：`fetch LprHis`（POST json，带 startDate/endDate/pageNum/pageSize）→ 取 `records[]`（每行 {1Y,5Y,showDateCN}）→ 按 showDateCN 排序。
- 失败分诊：records 空 → 检查 LprHis 是否漏传 startDate/endDate（仓库脚本此坑）；`rep_code!=200` → 查端点路径；跨域 fetch 失败 → goto 端点或页面现成请求 response-body。
- 限速：本轮串行 4 次请求未见限流；页面对重复加 `t` 时间戳绕缓存。

## 七件套取证
- 接口与计数→`playwright-cli goto` + `run-code --filename` 页面内 `fetch`，base64 回执解码；页面现成接口→`requests`/`response-body`（#296/313）。
- 关键断言（2026-12-10）：bk-lpr.json rep_code=200/showDateCN=2026-11-20 9:00/records[1Y=3.00,5Y=3.50]；LprHis 带日期 rep_code=200/records 12 条/首条{1Y:3.00,5Y:3.50,showDateCN:2026-11-20}；仓库无日期形态 records 空。
- 证据指针：本轮未另存截图/HAR（未留档），断言来自 base64 回执与 response-body。

## 复核记录 2026-12-10 23:17

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finm2），route=extension，未用 cdp。
- 断言：最新/历史两路可用 + 仓库无日期形态失效——均实测成立。
- 结论：valid（bk-lpr.json 最新 + LprHis 带日期历史）。上游 market_data_scraper.py 的 LprHis 调用须补 startDate/endDate 才能取到历史。
