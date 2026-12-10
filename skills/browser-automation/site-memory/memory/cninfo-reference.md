---
name: 巨潮资讯公告检索
summary: 巨潮 /new/hisAnnouncement/query 表单POST访客可读（totalAnnouncement 239082、announcements[] 含PDF直链）；与上游脚本字段一致
tags: [巨潮资讯, cninfo, 公告, PDF, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 cninfo_scraper.py。

## 站点事实

- 公告搜索落地页 `https://www.cninfo.com.cn/new/commonUrl/pageOfSearch?url=disclosure/list/search` 可达，标题「巨潮资讯网」（goto 后 https 化）。
- 公告查询端点 `POST https://www.cninfo.com.cn/new/hisAnnouncement/query`：200，表单体（application/x-www-form-urlencoded）字段 `pageNum=1&pageSize=30&column=szse&tabName=fulltext&plate=&stock=&searchkey=&secid=&category=&trade=&seDate=<起~止>&sortName=&sortType=&isHLtitle=true`。
- 响应顶层键：`classifiedAnnouncements`（本轮 null）、`totalSecurities`、`totalAnnouncement`（本轮 239082）、`totalRecordNum`、`announcements[]`。
- `announcements[]` 每条字段：`secCode/secName/orgId/announcementId/announcementTitle/announcementTime`(epoch 毫秒)/`adjunctUrl`(PDF 相对路径，如 `finalpage/2026-12-11/1225719673.PDF`)/`adjunctSize`/`adjunctType`=`PDF`/`columnId`/`pageColumn`/`announcementType`/`tileSecName` 等。
- PDF 下载端点（上游脚本）：`https://static.cninfo.com.cn/<adjunctUrl>` 与 `https://www.cninfo.com.cn/new/announcement/download?announceId=<id>`；本轮未验证下载，标 unknown。
- 板块代码（上游）：主板 `p`、创业板 `gem`、科创板 `kcb`、北交所 `bj`；`column=szse` 为深市全文、`sse` 为沪市（本轮页面默认 szse）。
- 访客可读：本轮空 searchkey（按日期段）即返回 239082 条总数与列表，无登录墙。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 公告列表 | 证券代码/名称/标题/时间表格 | 未稳定登记（以 API announcements[] 为准） | 未登记 | 接口返回 30 条/页 | 直接读 query 响应 |
| PDF 链接 | 由 adjunctUrl 拼 static 域名 | — | — | — | adjunctUrl 为空则无附件 |
| 等待条件 | 等 announcements[] 非空 | — | — | 接口直达优先 | goto 落地页看现成请求 |

## 会话与凭据
- 登录探针：`totalAnnouncement>0` 且 announcements[] 非空即访客可用；无需登录。
- 请求头（上游脚本，只记名称）：`X-Requested-With: XMLHttpRequest`、`Content-Type: application/x-www-form-urlencoded`、`Referer/Origin: www.cninfo.com.cn`。
- 表单参数：`pageNum/pageSize/column/tabName/plate/stock/searchkey/secid/category/trade/seDate/sortName/sortType/isHLtitle`（只记名称）；`seDate` 格式 `YYYY-MM-DD~YYYY-MM-DD`。
- 获取方式：`goto` 落地页 → 页面内 `fetch` 复刻 query（表单体）→ 解析 announcements[]；跨子域/跨域失败改 `goto` 端点或通过页面现成请求 `response-body` 读取（本轮用 `response-body` 读取页面真实请求 #1070）。
- 不做：不下载付费/权限公告、不带出凭据。

## 交互流程
- `goto` 搜索落地页 → 取页面 `/new/hisAnnouncement/query` 现成请求 → `request-body`/`response-body` 核对表单字段与响应键 → 解析公告列表与 adjunctUrl。
- 检索：按 `searchkey`（关键词）、`stock`（代码+orgId）、`seDate`（日期段）、`column`（市场）组合；分页用 `pageNum`/`pageSize`。
- 失败分诊：200 但 announcements 空 → 放宽 seDate/searchkey；跨域 fetch 失败 → 用页面现成请求 response-body 或 goto 端点。
- 限速：上游无强制节奏；批量检索建议串行。

## 七件套取证
- 接口字段/计数→`playwright-cli goto` + `requests`/`request-body`/`response-body`（本轮 request#1070）。
- 关键断言（2026-12-10）：query 200、totalAnnouncement=239082、announcements[] 30 条、字段含 adjunctUrl(PDF)/announcementTime(epoch毫秒)、表单体字段与上游脚本一致。
- 证据指针：本轮未另存截图/HAR（未留档），断言来自 request-body/response-body 原文。

## 复核记录 2026-12-10 22:50

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finmem），route=extension。
- 断言：端点/表单字段/响应结构/总数锚点——均实测成立，与上游 cninfo_scraper.py 一致。
- 结论：valid（检索接口）。PDF 下载端点 unknown（本轮未测）。
