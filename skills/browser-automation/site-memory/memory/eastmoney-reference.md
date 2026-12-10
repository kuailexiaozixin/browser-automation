---
name: 东方财富 A 股列表与财务报表取数
summary: 东财四路访客可用：push2 股票列表（total 5567）、datacenter 财务报表（三 reportName success）、行业研报 industry.jshtml（SSR 50 行/页→详情→PDF 直链可下）、getNewsByColumns 宏观政策新闻；datacenter-web 跨子域 CORS 须 goto 直读
tags: [东方财富, eastmoney, A股, 财务报表, 行业研报, PDF, 接口, JSONP, CORS]
kind: reference
noteTypes: [reference]
---

来源：公众号文章《金融大数据分析：1.1 财务数据爬取》（requests 全流程爬 A 股财务数据）+《揭秘！金融从业者福利！5万+行业研究报告数据爬取方案》（Selenium 爬行业研报，mp.weixin.qq.com/s/1m86_PgGav4JS3U_RCJvSA）；2026-12-06 七件套首建，2026-12-09 扩展通道复核并完善行业研报路径。

## 站点事实

- 数据中心首页 `https://data.eastmoney.com/` 访客可达（标题「数据中心 _ 东方财富网」）。
- **股票列表接口**：`https://82.push2.eastmoney.com/api/qt/clist/get`（文章写 http，实测 https 同样直读）。
  - 参数：`pn`（页码）/`pz`（页大小）/`po=1`/`np=1`/`ut=bd1d9ddb04089700cf9c27f6f7426281`（公开固定 token，只记形态）/`fltt=2`/`invt=2`/`fid=f3`/`fs=m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23`（全 A 股筛选）/`fields=f12,f14`（代码/名称）/`_=时间戳`。
  - 实测（首建 2026-12-06）：200、非 JSONP（fetch 直接受 JSON）、`data.total=5566`、`data.diff[]` 真值（688709 成都华微）；翻页按 total 终止（文章逻辑成立）。2026-12-10 复核 `total` 已增至 **5567**（新股上市正常波动，见复核记录）——以实时 `total` 为准，勿写死。JSONP 形态（`jQuery…({...})`）存在但 fetch 直调不触发，剥壳逻辑备用即可。
- **财务报表接口**：`https://datacenter-web.eastmoney.com/api/data/v1/get`。
  - 参数：`reportName`（`RPT_DMSK_FN_INCOME` 利润表 / `RPT_DMSK_FN_BALANCE` 资产负债表 / `RPT_DMSK_FN_CASHFLOW` 现金流量表，三者独立实测均 `success:true, code:0`）/`columns=ALL`/`filter=(SECUCODE="600160.SH")`/`pageNumber`/`pageSize`/`sortColumns=REPORT_DATE&sortTypes=-1`。
  - 记录键（实测前 10）：`SECUCODE, SECURITY_CODE, INDUSTRY_CODE, ORG_CODE, SECURITY_NAME_ABBR, INDUSTRY_NAME, MARKET, SECURITY_TYPE_CODE, TRADE_MARKET_CODE, DATE_TYPE_CODE`；REPORT_DATE 排序生效。
  - **SECUCODE 格式**（文章规则实测合理）：6 位补零后 6 开头加 `.SH`、否则 `.SZ`。
- **文章瑕疵**：`report_types` 把「主要财务指标」与「利润表」都映射到 `RPT_DMSK_FN_INCOME`——两者至少其一为误映射，复用时勿按文章字典照抄。

**行业研报取数（第二篇微信文章，2026-12-09 扩展通道实测 valid）**
- 列表页：`https://data.eastmoney.com/report/industry.jshtml`（标题「行业研报」，SSR 直出 `#industry_table`，访客可用）。文章里的「XX财富网」即东方财富。另注 `hyyb.html` 同构。
- 列表结构：`#industry_table table tbody tr` 每页 **50 行**（文章 XPath 全 valid，各 count=50）：`td[2]/a`=行业名（如「电网设备」，href 指 boardlist）、`td[5]/a`=报告名+详情链接（`/report/zw_industry.jshtml?infocode=AP…`，这是要进的下一层）、`td[8]/a`=机构（`/report/orgpublish.jshtml?orgcode=…`）、`td[10]`=日期。
- 分页：`#gotopageindex`（跳转输入）+ `#industry_table_pager div form input`（2 个）+「下一页」a=1；pager 文本形如「1 2 3 4 5 … **713** 下一页 跳转到」。文章写 1041 页/5 万+ 是 2025-03 时点值，**以当前 pager 为准**（2026-12-09 实测 713 页）。
- 详情页：`/report/zw_industry.jshtml?infocode=<AP编号>`，SSR 直出 h1=报告标题；PDF 链接选择器 `div > span.to-link > a.pdf-link`（count=1，比宽松 `a.pdf-link`=2 更稳），文本「查看PDF原文」，href=`https://pdf.dfcfw.com/pdf/H3_<infocode>_1.pdf?<ts>.pdf`。
- **修正文章断言**：文章称「PDF 下载不下来、被反爬封禁，只能存链接用迅雷下载」——实测 `page.request.get` 该直链 → 200、`application/pdf`、**926720 字节、`%PDF` 头**，带普通浏览器 UA 即可直下，此断言**已失效**；复用时可直接下载（低频）。

## 界面定位

| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| —（三路均直达/SSR 优先） | — | — | — | — | `goto` 端点直读正文 |
| 研报列表行 | 行业/报告名/机构/日期 | `#industry_table table tbody tr`（50） | XPath `//*[@id="industry_table"]/table/tbody/tr/td[2 or 5 or 8]/a`、`td[10]` | 列表页，各 count=50 | SSR 直读，无需 Selenium |
| 研报详情链接 | 报告名锚点 | `#industry_table td:nth-child(5) a`（href `/report/zw_industry.jshtml?infocode=…`） | 同上 td[5]/a | 列表页，count=50 | 取 href 进详情页 |
| PDF 原文链接 | 文本「查看PDF原文」 | `div > span.to-link > a.pdf-link`（count=1） | 无 | 详情页，count=1 | 宽松 `a.pdf-link`=2，取精确选择器 |
| 翻页跳转 | 页码输入+提交 | `#gotopageindex`、`#industry_table_pager div form input`（2） | `//a[contains(text(),"下一页")]` | 列表页 | 接口直读分页更稳 |

## 会话与凭据

- 登录探针：三路（股票列表 / 财务报表 / 行业研报）访客态均可用，无需登录；`ut` token 为公开形态值，非凭据。文章第二篇带了一长串 Cookie（qgqp_b_id/HAList/st_* 等），实测**不需要**——匿名 `page.request` 即可取列表、详情与 PDF。
- 获取方式：**列表接口**任意东财页上下文 fetch（跨子域 push2 实测未被 CORS 拦）或 goto 直读；**报表接口必须 `goto` 端点直读**——`datacenter-web.eastmoney.com` 与 `data.eastmoney.com` 跨子域，页面内 fetch 报 `Failed to fetch`（CORS，实测）。
- cookie 名录：本轮未列举（unknown，无必要）。

## 交互流程

- 列表：fetch/goto `clist/get` pz=5 试读 → 断言 `data.total` 与 `diff[]` → 按 total 翻页（`pn` 递增），低频（≥0.5s 间隔）。
- 报表：`goto` `data/v1/get?reportName=…&filter=(SECUCODE="…")` → 断言 `success:true` 与 `result.data[]` → 按 `REPORT_DATE` 倒序取最新。
- 研报：goto `industry.jshtml` → 断言 `#industry_table tbody tr`=50 → 每行取 `td[2]/td[5]/td[8]/td[10]`（行业/报告名+href/机构/日期）→ 取 `td[5]/a[href]` 拼详情 URL → goto 详情页 → 取 `div > span.to-link > a.pdf-link` 的 href 为 PDF 直链 →（可选）带浏览器 UA 低频直下 PDF → 翻页用 `#gotopageindex` 提交或「下一页」，以 pager 总页（当前 713）终止。全程 SSR 直读，**无需 Selenium/ChromeDriver**（文章用 Selenium 是其选型，非站点要求）。
- 失败分诊：页面内 fetch `Failed to fetch` → 跨子域 CORS，改 `goto` 直读（雪球同型先例）；`success:false` → 查 reportName 拼写与 SECUCODE 格式；JSONP 文本 → 剥壳再 parse。

## 七件套取证

- `playwright-cli run-code` 页面上下文 fetch（列表）+ `goto` 直读正文 parse（报表），2026-12-06 实测回执已录上方数字。
- 单会话低频（列表 1 次 + 报表 3 次），未存截图/HAR。

## 复核记录 2026-12-06（首建）

- 文章主张核验：两接口 URL/参数/报表名/SECUCODE 格式/翻页终止条件全部 valid（实测真值）；「主要财务指标」映射瑕疵已记。
- 限频阈值 unknown（文章称 0.5-0.8s 间隔可稳定，未压测）；并发抓全 A 股属批量任务，遵守低频纪律不在本案例复现。
- 结论：valid（两接口访客态读取）。

## 复核记录 2026-12-09（完善·行业研报路径）

- 第二篇微信文章核验：列表页 `industry.jshtml` SSR 直出、文章四 XPath 各 count=50 且列语义吻合、50 行/页、详情链接 `zw_industry.jshtml?infocode=AP…`、`div > span.to-link > a.pdf-link` 选择器有效——全部 valid。
- **两处修正**：① 分页数文章 1041→实测 713（时点值，以 pager 为准）；② PDF「下载被封、只能存链接」断言失效——匿名 `page.request` 带浏览器 UA 直下 200/application/pdf/926720 字节。
- 取证工具：playwright-cli 扩展通道（msedge，token 注入 + PLAYWRIGHT_MCP_EXECUTABLE_PATH 兜底），`goto` + `page.evaluate` + `page.request`，未用 cdp。
- 结论：valid（三路访客态读取 + PDF 直下）。

## 复核记录 2026-12-10 23:32（资讯端点族——上游 news/regulatory/research_report scraper）

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finm3），route=extension，未用 cdp。基于上游 news_scraper.py/regulatory_scraper.py/research_report_scraper.py 里的资讯端点族实测。
- **可用**：宏观/政策新闻 `GET np-listapi.eastmoney.com/comm/web/getNewsByColumns?client=web&biz=web_news_col&column=345&order=1&needInteractData=0&page_index=1&page_size=5&req_trace=<ts>` → 200、`code:"1"`/`message:success`、`data:{page_index,list,totle_hits,page_size}`（注意字段名拼写 `totle_hits`）、`list[]` 5 条含 summary/title/showTime/mediaName/url/uniqueUrl/code。column=345=宏观政策，页面正文可见对应新闻（如中央经济工作会议）。`fetch`/`goto` 均可用。
- **失效（3 个，勿照抄上游脚本）**：
  - `GET np-listapi.eastmoney.com/comm/web/getGeneralNews`（category=category_stock/category_news 均试）→ **404 Whitelabel Error Page**，端点整体失效。
  - `GET search-api.eastmoney.com/search/jsonp`（keyword/type=cmsArticle）→ 页面内 fetch `Failed to fetch`、裸 goto **403 Forbidden（IIS）**，不可用于自动化取数。
  - `GET datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_BROKER_NEWS` → **`success:false, code:9501 "报表配置不存在,RPT_BROKER_NEWS"`**，报表名已失效（同族 RPT_DMSK_FN_* 仍可用，见上）。
- 结论：valid（getNewsByColumns 宏观政策新闻）；三端点失效已记墓碑（有 404/403/9501 原文），上游脚本对应函数复用前应改端点。此前 push2 股票列表 total 5567、财务报表 pages56 已于 2026-12-10 22:53 复核 valid。

## 复核记录 2026-12-10 22:53（金融爬虫仓库复核）

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finverify，config 指向 Edge exe），route=extension，未用 cdp。
- 股票列表 `82.push2.eastmoney.com/api/qt/clist/get`（同参数）本轮 `goto` 直读：`rc:0`、`data.total=5567`（较 2026-12-09 的 5566 微增，属新股上市正常波动）、`data.diff[]` 5 条真值（688203 海正生材等）。
- 财务报表 `datacenter-web.eastmoney.com/api/data/v1/get`（RPT_DMSK_FN_INCOME / filter SECUCODE=600160.SH / pageSize=2）本轮 `goto` 直读：`result.pages:56`、`result.data[]` 含 SECUCODE/SECURITY_CODE/SECURITY_NAME_ABBR=巨化股份/REPORT_DATE 等，与记录字段一致。
- 结论：valid（列表 + 报表两路仍可用，总数随上市微增属预期）；行业研报/PDF 路本轮未重测，沿用 2026-12-09 valid。
