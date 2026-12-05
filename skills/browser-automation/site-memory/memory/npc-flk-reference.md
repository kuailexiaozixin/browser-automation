---
name: 国家法律法规数据库 flk.npc.gov.cn
summary: POST list 检索：pageNum 从 1 起、total 随 pageSize 换值、分类只认叶节点、enumData 为树
tags: [npc, flk, playwright-cli, 法规库]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 实测，2026-12-05（playwright-cli 复用本地 Edge）。

## 站点事实
- `POST https://flk.npc.gov.cn/law-search/search/list`，JSON 体含 `searchRange/searchType(1 精确/2 模糊)/searchContent/pageNum（从 1 起）/pageSize（上限 100）/orderByParam/flfgCodeId/zdjgCodeId/sxx/gbrq/sxrq/gbrqYear/xgzlSearch`。
- 响应在 `data.total/data.rows`；行含 `bbbs/title/gbrq/sxrq/sxx/flfgCodeId/zdjgCodeId`，标题含 `<em>` 高亮须剥标签。
- `total` 随 `pageSize/pageNum` 换值，须本地取齐去重计数，不引用接口 `total` 作总量。
- 分类只认叶节点（父节点 101 返回 0）；`gbrq` 须补零 `YYYY-MM-DD`，单端日期补界。
- `GET /law-search/search/enumData` 返回 `data.flfgfl` 树（`codeIdList/children`）；详情 `GET /law-search/search/flfgDetails?bbbs=`，下载 `/law-search/download/pc?format=docx|pdf&bbbs=`。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 标题检索框 | placeholder「请输入」文本框 | `input[placeholder="请输入"]`（本轮 id 为框架生成、**不入记**） | 无 | 主文档，count≥1 | 接口直达 |
| 精确/模糊 | radio 文本「精确」「模糊」 | `input[type="radio"]` | 无 | 主文档，各 1 | 接口 `searchType` |
| 类别计数块 | 文本「法律 305」等 | 无已验稳定选择器 | 无 | 主文档 | 以接口分类树为准 |
| 等待条件 | 等结果行 `title` 出现或接口 200 | — | — | — | 接口直达 |

## 会话与凭据
- 登录探针：首页含「标题/精确/模糊/高级检索」与类别计数即匿名可用；本轮未见登录墙拦截检索接口。
- cookie/storage：`context.cookies(https://flk.npc.gov.cn)` 为空数组；`localStorage`/`sessionStorage` 键名为空——匿名检索不依赖会话存储。
- 获取方式：无 token 依赖，直接页面上下文 POST 并回读 `data.rows`。
- 不做：不写凭据（本轮无凭据可记）；遇墙标记受阻。

## 交互流程
- 同域打开首页 → POST `list`（`pageNum` 从 1 起，`sxx=[3]` 已生效）→ 剥 `<em>` → 精确全称复核。
- 分类须叶节点：先读 `enumData` 树取叶 `codeId` 再拼参。
- 失败分诊：200 但 `total=0`→查叶节点与日期补零；模糊首屏非目标法→精确复核，不以首屏定性；排序不信 `orderByParam`，本地按 `gbrq/score` 排。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch`；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie 名单→`page.context().cookies()`（只记名称/标志）。证据留档：本轮未另存截图/HAR，md 只记结论数字与断言（未留档）。

**Why:** 页面可读不能推断接口可用。
**How to apply:** 接口直达优先，UI 路径作回退；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-05

企业所得税法模糊 size5 `total=274`/size10 `total=252`（随分页换值）；精确全称 `total=2`；父节点 101 归零；`enumData.flfgfl` 为树。结论：valid（总数随分页变化已入记）。
