---
name: 证监会基金 XBRL 电子披露 eid.csrc.gov.cn
summary: 老 advanced_search_xbrl.do 仍可用（aoData 分页取 uploadInfoId），instance_html_view.do 302 到结构化 XBRL HTML；微信文章《如何爬取基金定期报告》方法 2026-12-09 复核全 valid
tags: [csrc, eid, 基金, XBRL, 定期报告, 微信公众号]
kind: reference
noteTypes: [reference]
---

来源：微信文章《如何爬取基金定期报告》（mp.weixin.qq.com/s/W9PC_eFHYCcTn2iwZ2HLJA，作者 雪风的风雪，2025-07-06）提出的方法，browser-automation 2026-12-09 真机复核（playwright-cli 扩展通道 attach --extension=msedge，page.request 取接口 + page.evaluate 核 DOM）。文章核心断言全部成立；细节差异见文末。

## 站点事实

- 直达最佳路径：首页 `http://eid.csrc.gov.cn/fund/disclose/index.html`（**仅 http 可达**，https 握手 SEC_E_INTERNAL_ERROR / ERR_SSL_PROTOCOL_ERROR；Edge 扩展对 http 明文导航报 ERR_BLOCKED_BY_CLIENT，须用 `page.request` node 层取数，勿走页面 goto）。标题「公募基金-资本市场统一信息披露平台」。站点已改版，XBRL 公告 UI 走 `xbrl_affiche_subpage.html` 子页，但文章的老接口仍可用。
- 检索主路 `GET /fund/disclose/advanced_search_xbrl.do`，参数 `aoData=<JSON 数组>`（DataTables 1.10 风格 `[{name,value},...]`），实测 200。
  - 参数表（必填标 *）：`iDisplayStart*` 行偏移（0 起）、`iDisplayLength*` 每页条数、`reportTypeCode*` 报告类型码、`reportYear*` 年份；`fundType`/`fundCompanyShortName`/`fundCode`/`fundShortName`/`startUploadDate`/`endUploadDate` 可选留空；`sEcho` 任意。
  - 响应顶层 `iTotalRecords`/`iTotalDisplayRecords`/`aaData`/`sEcho`；结果数组 `aaData[]`；计数锚点 `iTotalRecords`。行字段：`uploadInfoId`(报告主 id)、`fundId`、`fundCode`、`fundShortName`、`organName`、`reportYear`、`uploadDate`、`reportSendDate`、`reportDesp`、`classificationCode`、`fundSign`。
  - 分页口径：`iDisplayStart` 是行偏移（0/5 两页 id 无重叠实测成立）；`iDisplayLength` 控每页条数（5→5 行，20→20 行）；`iTotalRecords` 与 `iTotalDisplayRecords` 均为总数、不随分页变化（FB030010+2024=11576）；换 `reportYear` 改总数（2023=10492、2024=11576）。`sEcho` 回显服务端计数（请求 1 回显 2），非请求原值，勿作断言。
  - 负形态：空 `aoData=[]` → 200 但 `aaData` 空、`iTotalRecords` undefined（用于失败分诊判据）。
- 字典接口 `POST /fund/disclose/xbrlAfficheSearchData.json`，体 `reportTypeStatus=01`，实测 200。顶层 `yearList`(30 值，2026..1997)、`fundTypeList`(9 类)、`reportTypeList`(42 项)、`correctionAnnouncementCode`、`netDate`(当日=2026-12-09)。报告类型码：年报 `FB010010`、中期 `FB020010`、一/二/三/四季度 `FB030010/020/030/040`；大类 `FA`(募集)`FB`(运作)`FC`(临时)。`reportTypeCode` 权威取值为此字典，勿手写。
- 正文取法 `GET /fund/disclose/instance_html_view.do?instanceid=<uploadInfoId>`：302 重定向到 `/xbrl/REPORT/HTML/{year}/{code}/...html`（instanceid=16037215 → `.../2024/FB030010/CN_60190000_970016_FB030010_20240003/...html`），落地 HTML 实测 107490 字节、188 个 `<table>`、含"资产配置"——结构化 XBRL 表格可按标签/`<table>` 提取。
- 数据窗口与去重：文章口径——季报季度结束 15 工作日内、半年报 8/30 前、年报次年 3/31 前披露；按执行日期定报告期，勿全历史扫；公告偶有修订需临时补抓。去重键 `uploadInfoId`。

## 界面定位

| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 首页 XBRL 公告链接 | `a` id=xbrlAfficheLink，onclick=initPage('xbrl_affiche') | `#xbrlAfficheLink` | 无 | 首页 count=1（实测） | 接口直达 |
| 首页导航页签 | `a[onclick*="initPage"]` | `a[onclick*="initPage"]` | 无 | 首页 count=7（实测） | 接口直达 |
| XBRL 公告文本链接 | `a` 文本「XBRL公告」 | 无稳定 class | 无 | 首页 count=1（实测） | `#xbrlAfficheLink` |
| 报告年度下拉 | `select` 名 reportYear | `#reportYear` | 无 | **子页** count=1（首页 count=0，实测） | 字典 `yearList` |
| 报告类型下拉 | `select` 名 reportTypeCode | `#reportTypeCode` | 无 | **子页** count=1（首页 count=0，实测） | 字典 `reportTypeList` |
| 基金类型下拉 | `select` 名 fundType | `#fundType` | 无 | **子页** count=1（实测） | 接口传 `fundType` |
| 文本查询框组 | `input` fundCode/fundShortName/fundCompanyShortName + 起止日期 | `#fundCode`,`#fundShortName`,`#fundCompanyShortName`,`#startUploadDate`,`#endUploadDate` | 无 | 子页各 count=1，input 合计 6（实测） | 接口传字段 |
| 公告表格 | table-list 容器 | `.table-list` | 无 | 子页 count=1（实测） | 接口 `aaData` |
| 等待条件 | 等字典接口 200 与检索接口 `aaData` 返回 | — | — | — | 页面渲染非必需（接口型站） |

ref 纪律：快照 ref（e15）为会话临时编号，未写入；上表 CSS 均经 `page.evaluate` 核 `querySelectorAll().length`。

## 会话与凭据

- 登录探针：正形态——字典接口 200 且 `yearList` 非空（实测 30）、检索接口 200 且 `aaData` 非空（实测 5 行）；负形态——空 `aoData=[]` 时 `aaData` 空且 `iTotalRecords` undefined。两形态实测齐全，全程匿名，无登录墙。
- 存储清单：`context.cookies('http://eid.csrc.gov.cn')` 实测空数组（匿名态无持久 cookie）；`instance_html_view.do` 302 响应头下发 `acw_tc`(Path=/,HttpOnly,Max-Age=1800)、`tgw_l7_route`(Path=/)——网关加速类，只记名称与标志，不记值。
- 获取方式：cookie 用 `page.context().cookies()` / CDP `Network.getCookies`（HttpOnly 用 `document.cookie` 读不到属正常）。本轮取数不依赖 cookie。
- 保存与复用：匿名可读，无需 storageState；连接通道用 playwright-cli 扩展（`attach --extension=msedge`，token 取自用户级持久环境注入进程 + `--config` 指定 x86 Edge 路径），固定单会话名长连、`--no-tab-group`。
- 不做：不代登录、不绕验证码、不写 cookie 值；Edge 对 http 明文导航的 ERR_BLOCKED_BY_CLIENT 用 `page.request` node 层绕，不视为站点故障。

## 交互流程

- 取数最短路径：字典 `POST xbrlAfficheSearchData.json` → 定 `reportTypeCode`+`reportYear` → 循环 `iDisplayStart`(+`iDisplayLength`) GET `advanced_search_xbrl.do` → 累计 `aaData` 达 `iTotalRecords` 停 → 每行 `uploadInfoId` 作 `instanceid` 拼正文接口 → 302 落地 XBRL HTML → 按标签/`<table>` 提数据。
- 动作→等待→断言：`page.request.get(检索, params={aoData})` → 等 200 → 断言 `aaData.length>0` 且 `iTotalRecords` 为数字；`page.request.get(正文, maxRedirects:5)` → 等 200 → 断言落地正文 `<table>` 计数>0。
- 分页循环：`iDisplayStart=0` 起，步长=`iDisplayLength`；`len(累计)>=iTotalRecords` 即停（文章口径）。
- 失败分诊：`aaData` 空→核 `reportTypeCode`/`reportYear` 与字典取值（空 `aoData` 是已知负形态）；https 握手失败或 ERR_SSL_PROTOCOL_ERROR→固定用 http；Edge 报 ERR_BLOCKED_BY_CLIENT→改 `page.request` 取，不 goto 页面；`instance_html_view.do` 404→instanceid 无效或报告下线（实例 id=1 曾 404 且 Location 指向历史 2008 报告）；连读被掐→降频。
- 限速纪律：文章主张自实现轻量 RateLimiter（预设间隔内限请求数、异步任务队列 + 历史发送时间判定），串行间隔单发；本轮仅少量取样未压测，勿高频扫全库。

## 七件套取证

- 接口与计数→playwright-cli `run-code` 内 `page.request.get/post`（字典 200/years=30/types=42；检索 200/total=11576/rows=5；空 aoData 200/rows=0；正文 200/len=107490/tables=188/asset=true）。
- 元素与 a11y→`page.evaluate(() => document.querySelectorAll(sel).length)` 核 CSS count（首页 `#xbrlAfficheLink`=1、`a[onclick*="initPage"]`=7；子页 8 个下拉/框各=1、`.table-list`=1、input=6）；本轮未用 snapshot 取 a11y 树，语义定位取文本/id/onclick，已在元素登记表双形态留痕（语义+CSS）。
- cookie→`page.context().cookies()`（实测 []，只记名称/标志）。
- 证据指针：本轮未另存截图/trace/HAR（md 只记结论数字与断言，未留档）；微信原文由 Loomy 内置浏览器读取标题与正文。

**Why:** 微信文章方法可能过时、站点已改版；真机复核确认老接口仍可用，但 sEcho 回显、https 不通、Edge 拦 http 导航、reportType 码须查字典、下拉框在子页等细节与原文/直觉不同。
**How to apply:** 接口直达优先，UI 首页仅作连通性判据；reportTypeCode 查字典不手写；固定 http + `page.request`；匿名串行低频；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-09

匿名访客态（playwright-cli 扩展通道 attach --extension=msedge，固定会话 csrcxbrl、--no-tab-group）。字典 200/years=30/types=42/netDate=2026-12-09；检索 FB030010/2024 200/total=11576/rows=5；iDisplayStart 0/5 无重叠、iDisplayLength=20 回 20 行（curl 复核）；FB010010/2024 total=12131、2023 total=10492；空 aoData 200/rows=0/total=undefined；正文 instanceid=16037215 302→HTML len=107490/tables=188/asset=true。DOM：首页 #xbrlAfficheLink=1、a[onclick*="initPage"]=7，子页 8 控件各=1、.table-list=1、input=6；cookies=[]。结论：valid（文章核心方法成立；细节差异见 Why）。
