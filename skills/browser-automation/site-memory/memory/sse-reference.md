---
name: 上交所查询接口（访客态受阻）
summary: 上交所 query.sse.com.cn 接口裸goto返回"系统繁忙"、页面上下文fetch跨域失败；需原生JSONP脚本环境，访客态自动化未接入
tags: [上交所, sse, 股票列表, 公告, JSONP, 受阻, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 exchange_scraper.py。

## 站点事实

- 主站 `https://www.sse.com.cn/` 可达，标题「首页 | 上海证券交易所」（页面 1 条 console error）。
- 栏目页可达：「公司概况」`https://www.sse.com.cn/assortment/stock/list/info/company/index.shtml`、「最新公告」`https://www.sse.com.cn/disclosure/listedinfo/announcement/`（标题均正常），但页面未直接暴露 query 接口请求（可能 SSR 或延迟加载）。
- 股票列表端点 `GET https://query.sse.com.cn/security/stock/getStockListData.do`：裸 `goto` 缺参返回 `success:false / error:"系统繁忙..." / errorType:"ExceptionInterceptor"`；带上游完整参数（`jsonCallBack=jsonpCallback&sqlId=COMMON_SSE_GP_GPLB_C&isPagination=false&pageHelp.*`）仍返回"系统繁忙"。
- 公告端点 `GET https://query.sse.com.cn/security/stock/queryCompanyBulletin.do`：同样返回"系统繁忙"（带 productId/securityType/reportType2 等完整参数）。
- 接口是 **JSONP 型**（参数 `jsonCallBack=jsonpCallback`，响应形如 `( {"jsonCallBack":...,"success":...} )`），需页面原生 `<script>` 加载。
- 响应形态（有错误时）：`({"jsonCallBack":"jsonpCallback","success":"false","error":"系统繁忙...","errorType":"ExceptionInterceptor"})`——"系统繁忙"是反爬/参数校验失败信号，非数据为空。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 公司概况/最新公告页 | 导航栏目文本 | 未稳定登记 | 未登记 | 主文档可达 | 仅作连通性判据 |
| 数据表格 | 由 query 接口填充 | — | — | 本轮未取到 | 接口受阻，无 DOM 断言 |
| 等待条件 | 不适用（接口未接入） | — | — | — | — |

## 会话与凭据
- 登录探针：主站/栏目页可达；query 数据接口本轮访客态未接入（"系统繁忙"）。
- 请求头（上游脚本，只记名称）：`Referer: https://www.sse.com.cn/`、`X-Requested-With: XMLHttpRequest`、`Accept: application/json, text/javascript, */*; q=0.01`。
- 接口参数（上游，只记名称）：`jsonCallBack/sqlId/isPagination/securityType/reportType2/reportType/beginDate/endDate/productId/pageHelp.pageSize/pageHelp.pageNo/pageHelp.beginPage/pageHelp.endPage/pageHelp.cacheSize`。
- 获取方式（上游意图）：`http_get` 带 Referer 读 JSONP 并剥壳；本轮在浏览器自动化环境未成功。
- 不做：不伪造 Referer 绕过、不代登录。

## 交互流程
- 已穷尽绕行（2026-12-10）：①页面上下文 `fetch`（带完整头 + XHR 头）→ `Failed to fetch`（CORS）；②裸 `goto` 完整参数 → "系统繁忙"；③裸 `goto` 带 sqlId → "系统繁忙"；④目标栏目页找现成请求 → 无 query 请求暴露；⑤run-code 内 goto+fetch（完整头）→ `Failed to fetch`。均失败。
- 失败分诊：见"系统繁忙"→ 判为 JSONP/Referer 反爬，停手标记，不以"数据为空"结论；`Failed to fetch`→ 跨域限制。
- 结论：query.sse.com.cn 访客态自动化未接入；如需数据，改走巨潮资讯（cninfo，沪市 column=sse，已验证可用）或东方财富行情接口。

## 七件套取证
- 页面可达性→`playwright-cli goto` + `requests`；接口形态→`goto` 端点读 `document.body.innerText`；跨域→`run-code --filename` 页面内 fetch（base64 回执）。
- 关键断言（2026-12-10）：主站/栏目页标题正常；query 两端点裸 goto 均"系统繁忙"；页面上下文 fetch 均 Failed；响应含 jsonCallBack（JSONP）。证据来自 eval body 文本与 base64 回执。
- 证据指针：本轮未另存截图/HAR（未留档）。

## 复核记录 2026-12-10 22:51

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finmem），route=extension。
- 断言：主站可达 valid；query 数据接口受阻（失败已穷尽 5 种绕行）——如实标为受阻，不写可用断言。
- 结论：valid（页面可达 / 接口 JSONP 形态 / 受阻判定）；数据接口 unknown。按失败处置纪律保留受阻记录（有实测错误原文），待登录态或原生脚本环境重估。
