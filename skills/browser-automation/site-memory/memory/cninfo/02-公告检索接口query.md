---
name: 巨潮资讯 公告检索接口 query
summary: POST www.cninfo.com.cn/new/hisAnnouncement/query（参数走query string）匿名200，表单application/x-www-form-urlencoded，响应含announcements[]/totalAnnouncement/hasMore/categoryList
tags: [巨潮资讯, cninfo, hisAnnouncement, query, 检索接口]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；早期精炼手册内容融入本库。

## 站点事实

- 主检索接口：`POST https://www.cninfo.com.cn/new/hisAnnouncement/query`，参数可挂 **query string**（本轮 `URLSearchParams` 拼在 URL 后，POST 空 body，200 成功），也可表单体（早期手册）。
- 本轮实测深市按日期段 `2026-12-01~2026-12-15`：`totalAnnouncement=21191`、`announcements[]` 30 条、`hasMore=true`。
- 响应顶层键（本轮全表）：`classifiedAnnouncements`/`totalSecurities`/`totalAnnouncement`/`totalRecordNum`/`announcements`/`categoryList`/`hasMore`/`totalpages`。
- `categoryList` 是分类元数据（配合 05 篇 category 代码）；`totalpages` 总页数。

## 界面定位

接口直达优先；无稳定 DOM 表格选择器，不依赖页面渲染。

## 会话与凭据

匿名可读；请求头 `X-Requested-With: XMLHttpRequest`、`Accept: application/json, text/javascript, */*; q=0.01`（本轮验证可用）。

## 交互流程

构造 query string 参数 → POST（带头）→ JSON 解析 `announcements[]` → 逐条取 `adjunctUrl`/`announcementId`。跨域失败改用页面现成请求 `response-body`（早期手册做法）。

## 七件套取证

`run-code --filename` 内 `fetch(url,{method:'POST',headers})` + base64 回执；本轮 request 实测返回 3011 字节回执、解码 892 字。

## 复核记录

2026-12-15：query 200、`totalAnnouncement=21191`（日期段收窄，不同于早期全量 239082）、30 条、顶层键 8 个——均实测成立。valid。
