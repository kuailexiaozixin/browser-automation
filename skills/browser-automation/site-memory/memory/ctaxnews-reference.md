---
name: 中国税网搜索与数字报
summary: Search.do 响应键 start/foundNum/article；匹配域靠换参数名；数字报无站内检索须扫 period.xml 版面
tags: [ctaxnews, playwright-cli, 中国税网, 数字报]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 实测，2026-12-05（playwright-cli 复用本地 Edge）。

## 站点事实
- `GET https://www.ctaxnews.com.cn/xy/Search.do`，匹配域换参数名 `q/title/content/keyword/author/subtitle`（`q` 盖掉其余五枚）；翻页只认 `pageNo`，`sort` 只收 `date/score`/空串，`siteID` 只有 2、`channel` 1/2。
- 响应顶层 `start/foundNum/article`；行含 `articleid/enpcontent/title/date/subtitle/Abstract`。
- 正文页以 `<!--enpcontent-->(.*?)<!--/enpcontent-->` 取正文；一稿多发按「标题+日期+文号」去重；索引自 2021-01-04 起，改版前三段 URL 缺目录 500。
- 数字报 `ctaxnews.net.cn` 无站内检索：整月清单 `/paper/pc/layout/YYYYMM/period.xml` 给各日 `period_id/paper_id/front_page`，逐日扫版面；猜版面 URL 404 时回清单核对。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 首页搜索表单 | 搜索区 | `form#formsearch`（`action=http://search.ctaxnews.com.cn/founder/SearchServlet.do`，method post） | 无 | 主文档，count=1 | 接口 `Search.do` |
| 正文标记 | 正文文本区 | 无 class 容器（`.content/.article/.detail` 计数 0） | 无 | 主文档整页 HTML 正则 | 接口行 `enpcontent` |
| 版面清单 | XML 文档树文本 | 无 | 无 | `period.xml` 整档 | 逐日清单回查 |
| 等待条件 | 等 `enpcontent` 标记出现 | — | — | — | 接口行直读 |

## 会话与凭据
- 登录探针：首页导航含「政策法规」且接口 200 即匿名可用；未见登录跳转。
- cookie 名单：`sajssdk_2015_cross_new_user`、`sensorsdata2015jssdkcross`（均非 HttpOnly，统计类）——检索不依赖其值。
- 获取方式：页面上下文带 `X-Requested-With: XMLHttpRequest` 头 fetch；统计 cookie 不作登录判据。
- 不做：不写统计 cookie 值；遇墙标记受阻。

## 交互流程
- 打开首页 → `fetch Search.do`（先 `q` 再 `title` 对照）→ 断言 `foundNum` 与 `article` 行数 → 正文页核 `enpcontent`。
- 数字报：先读 `period.xml` 定当日 `front_page` → 再访版面页；猜 URL 404 不判故障。
- 失败分诊：`foundNum=0`→换匹配域参数名；500→查 `sort/channel/siteID` 越界；同稿多发→标题+日期+文号去重。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch`；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie 名单→`page.context().cookies()`（只记名称/标志）。证据留档：本轮未另存截图/HAR，md 只记结论数字与断言（未留档）。

**Why:** 页面可读不能推断接口可用。
**How to apply:** 接口直达优先，UI 路径作回退；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-05

企业所得税 `q foundNum=3485`、`title foundNum=260`、50 行可取；正文 `enpcontent` 计数 4/310 字；`period.xml` 可读。结论：valid。
