---
name: 陈版主论坛 bbs.auditdog.cn
summary: 匿名 REST 同域 fetch：recent/search 均可用，须先打开同域页、限流 30/min、days 上限 3
tags: [bbs, chenyiwei, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 实测，2026-12-05（playwright-cli 复用本地 Edge）。

## 站点事实
- `https://bbs.auditdog.cn/api/public/{recent,search,detail,related,tags,by-tag,references,ref-posts,topics,penalties}` 匿名 REST；`recent` 的 `days` 上限 3，限流 30/min/IP。
- 须同域页面上下文 fetch（先开首页）；异域上下文跨域 fetch 失败，不作不可用判据。
- `recent` 返回 `days/page/pageSize/total/count/hasMore/results`；`search` 返回 `keyword/page/pageSize/scope/count/hasMore/fallback/semantic_*/highlight_terms/results`，行含 `title/link`（含 `thread-*.html` 外链）。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 首页检索区 | 文本「陈版主实务问答检索」/范围「全部/标题/提问/回复」 | 无已验稳定 id（以接口为准） | 无 | 主文档，链接约 32 | 接口直达（推荐） |
| 最近问答列表 | 条目标题文本 | 无已验 class | 无 | 主文档 | `recent` 接口 |
| 等待条件 | 等接口 200 | — | — | — | 同域上下文 |

## 会话与凭据
- 登录探针：接口 200 且 `count/hasMore` 齐全即匿名可用；无登录拦截。
- cookie 名单：`sv_vid`（**HttpOnly**，须 `context.cookies()` 读）——只记名称，不作检索依赖。
- 获取方式：先开同域首页领会话，再同域 fetch；跨域失败先回同域，不判站点故障。
- 不做：不写 cookie 值；限流停手。

## 交互流程
- 开首页 → 同域 `fetch search/recent`（留间隔）→ 读 `results` → 外链回原帖核对。
- 失败分诊：跨域报错→回同域；`total=0`（recent）→窗口无新帖，接口仍可用，以 `search` 复核；429/限流→拉间隔单发。
- 限速：30/min/IP 上限，串行并留间隔。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch`；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie 名单→`page.context().cookies()`（只记名称/标志）。证据留档：本轮未另存截图/HAR，md 只记结论数字与断言（未留档）。

**Why:** 页面可读不能推断接口可用。
**How to apply:** 接口直达优先，UI 路径作回退；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-05

`search?q=增值税` 200、`count=10/hasMore=true`；`recent?days=3 total=0`（窗口无新帖）。结论：valid。
