---
name: 上交所查询接口（JSONP script 攻克）
summary: 上交所 query.sse.com.cn 真正端点族是 commonQuery.do/commonSoaQuery.do，须用script标签JSONP加载（fetch必失败）；个股查询与公告访客可读
tags: [上交所, sse, 股票列表, 公告, JSONP, script注入, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 exchange_scraper.py。

## 站点事实

- 主站 `https://www.sse.com.cn/` 可达，标题「首页 | 上海证券交易所」（页面 1 条 console error）。
- 栏目页可达：「公司概况」`https://www.sse.com.cn/assortment/stock/list/info/company/index.shtml`、「最新公告」`https://www.sse.com.cn/disclosure/listedinfo/announcement/`（标题均正常），但页面未直接暴露 query 接口请求（可能 SSR 或延迟加载）。
- **关键更正（2026-12-10 晚攻克）**：上游脚本的 `security/stock/getStockListData.do` 与 `queryCompanyBulletin.do` 已失效（裸 goto 均"系统繁忙"）——但上交所页面实际用的是**另一组端点族**：`GET https://query.sse.com.cn/commonQuery.do` 与 `commonSoaQuery.do`，带 `jsonCallBack=<回调名>&sqlId=<SQLID>` 等参数，由页面原生 `<script>` 加载。之前攻错端点才判受阻。
- **个股查询**：`commonQuery.do?jsonCallBack=<cb>&isPagination=false&sqlId=COMMON_SSE_ZQLX_C&SEC_CODE=600519&_=<ts>` → JSONP 回调体 `{...,result:[{SEC_CODE:"600519",SUB_TYPE:"ASH",SEC_NAME_FULL:"贵州茅台",...}]}`（本轮 result 1 条，真值）。
- **公告查询**：`queryCompanyBulletinNew.do?jsonCallBack=<cb>&isPagination=true&pageHelp.pageSize=10&pageHelp.pageNo=1&SECURITY_CODE=600519&...` → `pageHelp.data[][]`（二维）含 `TITLE/SSEDATE/SECURITY_NAME/URL/BULLETIN_TYPE_DESC`（本轮贵州茅台 2026-11-28 董事会公告）。
- 其他可见 sqlId（公司概况页触发，均 200）：`RZRQ_HZ_INFO`、`BS_KCB_GGLL_NEW`、`JYGKXX_ZL`、`COMMON_SSE_CP_GPJCTPZ_GPLB_*`、`COMMON_SSE_PL_XBRL_TOP10SHAREHOLDERS` 等——可见接口族覆盖面广。
- 接口是 **JSONP 型**：响应为 `<回调名>( {...} )`，**必须用 `<script>` 标签加载并在页面注册同名全局回调捕获**；页面上下文 `fetch` 恒 `Failed to fetch`（CORS，非站点失效）。
- 旧错误形态（失效端点）：`({"jsonCallBack":"jsonpCallback","success":"false","error":"系统繁忙...","errorType":"ExceptionInterceptor"})`。
- 股票列表全量 `sqlId=COMMON_SSE_GP_GPLB_C` 经 commonQuery.do 本轮 `total:0`（该 sqlId 可能已迁走/需特定上下文），未写可用断言。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 公司概况/最新公告页 | 导航栏目文本 | 未稳定登记 | 未登记 | 主文档可达 | 仅作连通性判据 |
| 数据表格 | 由 query 接口填充 | — | — | 由 commonQuery.do 注入 | 从 requests/response-body 读现成响应 |
| 等待条件 | 等 JSONP 回调数据到位 | — | — | script 注入后 | callback 触发即数据到达 |

## 会话与凭据
- 登录探针：公司概况页 `...?COMPANY_CODE=600519` 可达且触发 commonQuery.do 返回 `result[]` 含 SEC_NAME_FULL 即访客可用；无需登录。
- 接口参数（只记名称）：`jsonCallBack/sqlId/isPagination/SEC_CODE/SECURITY_CODE/pageHelp.pageSize/pageHelp.pageNo/pageHelp.beginPage/pageHelp.cacheSize/_`（时间戳）。
- 获取方式：`goto` 公司概况页 → `requests` 找 commonQuery.do / queryCompanyBulletinNew.do → `response-body` 读 JSONP 剥壳；或 `run-code` 用 `<script>` 标签注入 URL 并注册同名全局回调捕获（本轮实测成功）。fetch 恒失败，勿用。
- 不做：不用 fetch 攻 JSONP、不伪造 Referer、不代登录。

## 交互流程
- 攻克路径（2026-12-10 晚，替换早间失败结论）：①`goto` 公司概况页 `...index.shtml?COMPANY_CODE=600519` → 页面原生发出多个 commonQuery.do/commonSoaQuery.do（均 200）；②从 `requests` 读现成 URL + `response-body` 读 JSONP 响应；③或 `run-code` 内 `<script src=<JSONP URL>>` + `window[回调名]=data=>...` 捕获——本轮个股查询 result 1 条（贵州茅台）实测成功。
- **早间失败原因（标 stale，已修正）**：攻的是失效端点 `getStockListData.do`/`queryCompanyBulletin.do`（"系统繁忙"）+ 用 fetch 攻 JSONP（`Failed to fetch`）——端点与取法都错，非站点不可用。
- 失败分诊：`Failed to fetch` → JSONP 端点勿用 fetch，改 script 标签；"系统繁忙" → 端点已失效，换 commonQuery.do 族；`total:0` → sqlId 迁走/需上下文，不写可用断言。
- 结论：个股查询 + 公告访客态可用（JSONP script）；全量股票列表 sqlId=COMMON_SSE_GP_GPLB_C total:0 仍 unknown。

## 七件套取证
- 接口发现→`playwright-cli goto` 公司概况页 + `requests`（筛 query.sse.com.cn）+ `response-body` 读 JSONP 原文；JSONP 捕获→`run-code --filename` 动态 `<script>` 标签 + `window[回调名]` 全局捕获（base64 回执）。
- 关键断言（2026-12-10 晚）：公司概况页触发 commonQuery.do/commonSoaQuery.do/queryCompanyBulletinNew.do 均 200；个股查询 result 1 条{600519,贵州茅台}（script 捕获）；公告 pageHelp.data[][] 含董事会决议；fetch 复刻均 Failed（证实 JSONP）。早间失效端点断言见复核记录（已 stale）。
- 证据指针：本轮未另存截图/HAR（未留档），断言来自 response-body 与 base64 回执。

## 复核记录 2026-12-10 22:51（早间，已 stale）

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finmem），route=extension。
- 断言：主站可达 valid；query 数据接口受阻（失败已穷尽 5 种绕行）——当时如实标为受阻。
- 结论：**此条关于"数据接口受阻"的判定已在当晚被推翻（stale）**——根因是攻错端点 + 用错取法，见下条。页面可达 valid 保留。

## 复核记录 2026-12-10 23:38（晚间攻坚成功，推翻受阻判定）

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finm4），route=extension，未用 cdp。
- 突破口：`goto` 公司概况页 `.../company/index.shtml?COMPANY_CODE=600519` → requests 暴露真正的接口族 `query.sse.com.cn/commonQuery.do`（#65 等）、`commonSoaQuery.do`（#67 等）、`queryCompanyBulletinNew.do`（#69），均 200（此前攻的 getStockListData.do/queryCompanyBulletin.do 是失效端点）。
- 断言：commonQuery.do 个股查询 `COMMON_SSE_ZQLX_C&SEC_CODE=600519` → JSONP result 1 条 {SEC_CODE:600519, SEC_NAME_FULL:贵州茅台}（script 注入捕获成功）；公告 queryCompanyBulletinNew.do → pageHelp.data[][] 含贵州茅台 2026-11-28 董事会决议公告（response-body 原文）；fetch 复刻两端点均 Failed to fetch（证实 JSONP 只能 script 加载）。
- 全量股票列表 `COMMON_SSE_GP_GPLB_C` 经 commonQuery.do total:0（unknown，未写可用断言）。
- 结论：valid（个股查询/公告 JSONP script 取数 + 接口族更正）；全量列表 unknown。上游 exchange_scraper.py 的端点（getStockListData.do 等）已失效，须改用 commonQuery.do 族 + JSONP script 加载。
