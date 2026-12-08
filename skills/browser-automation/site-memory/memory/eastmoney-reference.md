---
name: 东方财富 A 股列表与财务报表取数
summary: 东财两个公开接口访客可用：push2 股票列表（total 5566，f12/f14 真值）与 datacenter 财务报表（三 reportName 均 success）；datacenter-web 跨子域 CORS 须 goto 直读
tags: [东方财富, eastmoney, A股, 财务报表, 接口, JSONP, CORS]
kind: reference
noteTypes: [reference]
---

来源：公众号文章《金融大数据分析：1.1 财务数据爬取》（requests 全流程爬 A 股财务数据）；2026-12-06 七件套实测核验。

## 站点事实

- 数据中心首页 `https://data.eastmoney.com/` 访客可达（标题「数据中心 _ 东方财富网」）。
- **股票列表接口**：`https://82.push2.eastmoney.com/api/qt/clist/get`（文章写 http，实测 https 同样直读）。
  - 参数：`pn`（页码）/`pz`（页大小）/`po=1`/`np=1`/`ut=bd1d9ddb04089700cf9c27f6f7426281`（公开固定 token，只记形态）/`fltt=2`/`invt=2`/`fid=f3`/`fs=m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23`（全 A 股筛选）/`fields=f12,f14`（代码/名称）/`_=时间戳`。
  - 实测：200、非 JSONP（fetch 直接受 JSON）、`data.total=5566`、`data.diff[]` 真值（688709 成都华微）；翻页按 total 终止（文章逻辑成立）。JSONP 形态（`jQuery…({...})`）存在但 fetch 直调不触发，剥壳逻辑备用即可。
- **财务报表接口**：`https://datacenter-web.eastmoney.com/api/data/v1/get`。
  - 参数：`reportName`（`RPT_DMSK_FN_INCOME` 利润表 / `RPT_DMSK_FN_BALANCE` 资产负债表 / `RPT_DMSK_FN_CASHFLOW` 现金流量表，三者独立实测均 `success:true, code:0`）/`columns=ALL`/`filter=(SECUCODE="600160.SH")`/`pageNumber`/`pageSize`/`sortColumns=REPORT_DATE&sortTypes=-1`。
  - 记录键（实测前 10）：`SECUCODE, SECURITY_CODE, INDUSTRY_CODE, ORG_CODE, SECURITY_NAME_ABBR, INDUSTRY_NAME, MARKET, SECURITY_TYPE_CODE, TRADE_MARKET_CODE, DATE_TYPE_CODE`；REPORT_DATE 排序生效。
  - **SECUCODE 格式**（文章规则实测合理）：6 位补零后 6 开头加 `.SH`、否则 `.SZ`。
- **文章瑕疵**：`report_types` 把「主要财务指标」与「利润表」都映射到 `RPT_DMSK_FN_INCOME`——两者至少其一为误映射，复用时勿按文章字典照抄。

## 界面定位

| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| —（两接口均直达优先） | — | — | — | — | `goto` 端点直读正文 |

## 会话与凭据

- 登录探针：两接口访客态可用（本轮 200/success 全过），无需登录；`ut` token 为公开形态值，非凭据。
- 获取方式：**列表接口**任意东财页上下文 fetch（跨子域 push2 实测未被 CORS 拦）或 goto 直读；**报表接口必须 `goto` 端点直读**——`datacenter-web.eastmoney.com` 与 `data.eastmoney.com` 跨子域，页面内 fetch 报 `Failed to fetch`（CORS，实测）。
- cookie 名录：本轮未列举（unknown，无必要）。

## 交互流程

- 列表：fetch/goto `clist/get` pz=5 试读 → 断言 `data.total` 与 `diff[]` → 按 total 翻页（`pn` 递增），低频（≥0.5s 间隔）。
- 报表：`goto` `data/v1/get?reportName=…&filter=(SECUCODE="…")` → 断言 `success:true` 与 `result.data[]` → 按 `REPORT_DATE` 倒序取最新。
- 失败分诊：页面内 fetch `Failed to fetch` → 跨子域 CORS，改 `goto` 直读（雪球同型先例）；`success:false` → 查 reportName 拼写与 SECUCODE 格式；JSONP 文本 → 剥壳再 parse。

## 七件套取证

- `playwright-cli run-code` 页面上下文 fetch（列表）+ `goto` 直读正文 parse（报表），2026-12-06 实测回执已录上方数字。
- 单会话低频（列表 1 次 + 报表 3 次），未存截图/HAR。

## 复核记录 2026-12-06（首建）

- 文章主张核验：两接口 URL/参数/报表名/SECUCODE 格式/翻页终止条件全部 valid（实测真值）；「主要财务指标」映射瑕疵已记。
- 限频阈值 unknown（文章称 0.5-0.8s 间隔可稳定，未压测）；并发抓全 A 股属批量任务，遵守低频纪律不在本案例复现。
- 结论：valid（两接口访客态读取）。
