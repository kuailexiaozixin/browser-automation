---
name: 力扣用户公开数据 GraphQL 取数
summary: 力扣 leetcode.cn/graphql/ 访客态可用：userPublicProfile 三种载荷形态（JSON body POST / query-string POST / GET）均 200 返回 acTotal；页面会话自带 csrftoken
tags: [力扣, leetcode, GraphQL, 刷题数, 公开接口, 访客态]
kind: reference
noteTypes: [reference]
---

来源：公众号文章《爬虫基本原理介绍、实现以及问题解决》（requests POST `userPublicProfile` 查询 `submissionProgress.acTotal`）；2026-12-06 七件套实测核验。

## 站点事实

- 首页 `https://leetcode.cn/` 访客可达，标题「力扣 (LeetCode) 全球极客挚爱的技术成长平台」。
- GraphQL 端点 `https://leetcode.cn/graphql/`，公开操作 `userPublicProfile`：
  - query：`query userPublicProfile($userSlug: String!) { userProfilePublicProfile(userSlug: $userSlug) { username submissionProgress { acTotal } } }`
  - 响应：`{"data":{"userProfilePublicProfile":{"username":"LeetCode","submissionProgress":{"acTotal":65}}}}`（实测真值）。
- **三种载荷形态均 200 可用**（实测）：①标准 JSON body POST（`content-type: application/json`）；②文章式 query-string POST（payload urlencode 拼在 URL 后，body 空）；③GET + query-string。任选其一，推荐 ①。
- 访客 cookie 自带 `csrftoken`（页面可读名录：`lc-theme`、`csrftoken`、`uuuserid`）——同源页面上下文 fetch 自动携带，无需手工取 csrf。

## 界面定位

| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| —（接口直达优先） | — | — | — | — | `goto` 首页建会话后页面内 fetch |

## 会话与凭据

- 登录探针：本操作无需登录（访客态实测通过）；公开 profile 查询不依赖登录 cookie。
- cookie 名录（访客，页面可读）：`lc-theme`、`csrftoken`、`uuuserid`（只记名称）。
- 获取方式：`goto https://leetcode.cn/` 建会话 → 页面上下文 `fetch('/graphql/', …)` 同源直调。
- 限频：文章称大量访问触发频次限制（未实测——本笔记只做低频读取，不压测不代理）；遇 429/非 200 停手降频，不做 IP 轮换（文章的代理方案不属七件套口径）。

## 交互流程

- `goto` 首页 → 同源 `fetch` POST JSON body（operation_name/query/variables 三键）→ 断言 `data.userProfilePublicProfile.submissionProgress.acTotal` 数值型。
- 失败分诊：非 200 或 `errors` 键 → 检查 userSlug 是否存在（不存在返 errors 而非 404）；频次限制 → 停手降频；跨域场景不存在（端点与页面同源）。

## 七件套取证

- `playwright-cli run-code` 页面上下文 `fetch` 三形态回执（2026-12-06 实测，status 200 + acTotal 65）；cookie 名录经 `document.cookie` 读名。
- 文章的 requests 直连路线在浏览器会话内等价成立；未存截图/HAR。

## 复核记录 2026-12-06（首建）

- 文章主张核验：端点/操作名/query/`acTotal` 字段全部 valid（实测 acTotal=65）；三种载荷形态均可用（文章只写 POST+query-string，实测 GET 也可）。
- Referer 头：页面上下文 fetch 自动携带，未单独设置即成功（文章显式设 Referer 属 requests 场景需要）。
- 结论：valid（访客态公开 profile 查询）；限频阈值与批量取数 unknown（不做压测）。
