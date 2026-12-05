---
name: 国家税务总局政策检索 search5 与 fgk 详情
summary: search5 分页从 0 起、每页卡 10；结果在 searchResultAll.searchTotal，清单走 getFileListByCodeId，fgk 正文在 .arc_cont
tags: [chinatax, playwright-cli, search5, fgk]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 实测，2026-12-05（playwright-cli 复用本地 Edge）。

## 站点事实
- `GET https://www.chinatax.gov.cn/search5/search/s`，`siteCode=bm29000002`，`pageNum` 从 0 起，`pageSize` 给 20 仍只回 10 行（上限卡 10）。
- 结果数组在 `searchResultAll.searchTotal`，总数在 `searchResultAll.total`；八个 `*List` 分面同层，标题含 `<span>` 高亮须剥标签。
- 带十枚文件类 `label` 与去 `label` 的 `total` 差异大（须分别记录）；空格多词任一命中，须本地 AND 收敛。
- `POST /getFileListByCodeId`（表单体 `codeId/channelId/page/size`，`page` 从 1 起）返回 `results.data.total/results`；七栏 channelId 见 tax-analysis-skill 的 `tax_gov_list.py`。
- `suggestFGK` 可达但可为空列表，不作判据。fgk 详情页正文容器 `.arc_cont`（取最后处），`.zscont` 为容器注释；`characterSet=UTF-8`。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 搜索结果条目 | link 含法规标题文本 | `a[href*="content.html"]` | 本轮未逐条登记（长路径易漂，优先语义） | 主文档，count≥1 | 按标题文本 `find` |
| 结果总数区 | 文本「共…条」类计数 | 无稳定 id 已验 | 无 | 主文档 | 以接口 `total` 为准 |
| fgk 正文 | 正文区文本 | `.arc_cont`（count=1/页样例） | 无 | 主文档 | `.zscont` 仅容器、不用 |
| 等待条件 | 等结果链接出现或接口 200 | — | — | 禁写死秒数作唯一等待 | 接口直达替代 UI 等待 |

## 会话与凭据
- 登录探针：正文含「登录」链接即未登录态（fgk 页眉），正文含站内导航与正文即接口可用；search5 无凭据 `credentials:omit` 亦 200（匿名开源检索）。
- cookie 名单（本轮 `context.cookies()`，只记名称）：`_yfxkpy_ssid_10003701`（`.www.chinatax.gov.cn`，非 HttpOnly）、`ariauseGraymode`（`.chinatax.gov.cn`，非 HttpOnly）、`bm29000002`（`www.chinatax.gov.cn`，**HttpOnly**，`document.cookie` 读不到属正常，须 `context.cookies()`/CDP 读）；均 `SameSite=Lax`。
- 获取方式：接口取数不依赖登录 cookie，直接页面上下文 `fetch` 并回读状态；HttpOnly 项禁止以页面脚本判不存在。
- 不做：不代登录、不写凭据值；遇登录墙仅标记受阻。

## 交互流程
- `goto` www 首页 → 页面上下文 `fetch search5`（`pageNum=0`）→ 断言 200 与 `searchResultAll.searchTotal` 非空 → 剥 `<span>` 后取标题/链接。
- 清单路径：`POST getFileListByCodeId`（`page` 从 1 起）→ 断言 `results.data.results` 非空 → 逐条回原文页核对时效效力。
- 失败分诊：200 但 `searchTotal` 为空→换词/去 label 分别试，不判站点故障；正文长度异常→重取 `.arc_cont` 最后处；登录跳转→停手标记受阻。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch`；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie 名单→`page.context().cookies()`（只记名称/标志）。证据留档：本轮未另存截图/HAR，md 只记结论数字与断言（未留档）。

**Why:** 页面可读不能推断接口可用。
**How to apply:** 接口直达优先，UI 路径作回退；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-05

企业所得税 `total=361`、10 行（带 label）；法律栏 `total=75`；fgk 样例 `.arc_cont/.zscont` 并存、正文 3585 字。结论：valid。
