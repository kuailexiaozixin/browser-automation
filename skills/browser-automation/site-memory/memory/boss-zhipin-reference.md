---
name: BOSS直聘职位与沟通取数
summary: BOSS直聘 /wapi 接口状态波动：同日出现 code 37 与 code 0；薪资字段可为空，筛项接口仍可用，聊天需登录
tags: [BOSS直聘, 招聘, 职位搜索, 聊天, API, 反爬]
kind: reference
noteTypes: [reference]
---

来源：browser-harness domain-skills；上游实测日期 2026-05-01。

## 实时复核 2026-12-04

- 首页按 IP 重定向到 `https://www.zhipin.com/guangzhou/?seoRefer=index`；标题正常，但职位卡片 `li.job-card-box` 计数为 0，页面存在登录提示。
- `/web/geek/jobs?ka=open_joblist` 可打开且标题正常，但 `li.job-card-box` 同样为 0。
- `GET /wapi/zpgeek/pc/all/filter/conditions.json` 仍返回 `code: 0`，筛选项字典可用（经验/薪资/学历/规模等键仍在）。
- `GET /wapi/zpgeek/pc/recommend/job/list.json` 同日出现状态波动：早先返回 `code: 37` 无 `jobList`；18:24 再测返回 `code: 0`、`count: 15`、`hasMore: true`，但 `salaryDesc` 为空。
- 职位详情接口也出现 `code: 0` 但 `salary` 为空；筛项字典 `code: 0` 稳定可用。
- 搜索页 URL 曾被加上 `_security_check=...` 参数，说明风控校验会改变会话状态。
- `/web/geek/chat` 跳转 `/web/user/` 登录页，`.friend-content` 为 0；聊天读取必须在登录会话中验证。

**当前结论：**接口路径与筛项字典可复用，但职位列表/详情的可用性和薪资字段会波动；不要把空 `salaryDesc` 当作真实薪资，也不要一次性断言匿名路径永久失效。

## 站点入口

- 首页：`https://www.zhipin.com/` → 按 IP 重定向到城市页 `/{city}/`，导航后先看最终 URL。
- 职位搜索：`https://www.zhipin.com/web/geek/jobs`；带预设入口可加 `ka=open_joblist`。
- 公司页：`https://www.zhipin.com/gongsi/{companyId}~.html`。
- 消息：`https://www.zhipin.com/web/geek/chat`；个人中心：`/web/geek/recommend`。
- 特殊频道：`/school/`、`/returnee_jobs/`、`/overseas/`、`/accessible_job/`、Youle 社区。

## 站点事实

## 取数路线（接口轴）

站点是 Vue SPA，没有 SSR JSON blob。`/wapi/` 接口需要真实浏览器会话 cookie，`http_get` 不可用；先打开 zhipin 页面并等待 hydration，再用浏览器内 `fetch()` 取接口。2026-12-04 实测匿名会话不足以取职位列表（code 37），登录态为前提条件。

- 职位列表：`GET /wapi/zpgeek/pc/recommend/job/list.json`
  - 参数：`page`、`pageSize`、`city`（数字码）、`experience`、`degree`、`salary`、`industry`、`scale`、`jobType`、`encryptExpectId`、`mixExpectType`、`expectInfo`。
  - 页面真实请求会带上全部筛选参数，即使为空；默认浏览用空字符串，非零筛选值若缺少有效 `encryptExpectId` 可能返回 `200404`。
  - 结果在 `zpData.jobList[]`，薪资字段是真实可读的 `salaryDesc`。
- 筛选项字典：`GET /wapi/zpgeek/pc/all/filter/conditions.json`，用于取城市、经验、学历、薪资、行业、规模等代码。
- 城市码：`GET /wapi/zpgeek/common/data/city/site.json`。已知：上海 `101020100`、北京 `101010100`、广州 `101280100`、深圳 `101280200`。
- ~~职位详情~~（2026-12-06 已删除：访客态详情路径穷尽失败，见复核记录墓碑行；`job/detail.json?securityId` 亦未能在访客态验证，待登录态重估）。
- 消息历史：`GET /wapi/zpchat/geek/historyMsg?bossId={bossId}&maxMsgId=0&c=20&page=1&src=0`。
  - `bossId` 来自点击会话后的 performance 资源条目或 WebSocket 数据，格式与职位列表的 `encryptBossId` 不同。
  - 翻页用 `maxMsgId`（上一批最小 `mid`），不要依赖 `page`。
  - 消息正文 `body.type=1` 是文本，`body.type=8` 是职位卡；职位卡薪资同样是可读真值。
- 会话列表本身由 `ws6.zhipin.com` WebSocket 加载，没有 REST 列表接口；只能读 DOM `.friend-content` 或监听 WebSocket。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 职位卡片 | 职位条目（标题文本） | `li.job-card-box`（2026-12-04 计数 0，登录提示态） | 本轮未逐条登记 | 主文档 | 接口直达优先；计数 0 不判站点故障 |
| 薪资（**禁用 DOM**） | — | `.job-salary` 私有区字体加密，`textContent` 乱码 | — | 主文档 | 只认接口 `salaryDesc` |
| 搜索框 | textbox「搜索职位、公司」 | `input[placeholder="搜索职位、公司"]` | 未登记 | 主文档 | 直接构造 `/web/geek/jobs` URL |
| 会话条目 | 会话列表项 | `.friend-content`（登录态需复验） | 未登记 | 主文档（WS 加载） | 登录态下 DOM 直读 |
| 等待条件 | 等 hydration 后再发请求 | — | — | 禁写死秒数作唯一等待 | 先开 zhipin 页等就绪再 `fetch` |

## 页面信号

- 职位卡片 DOM：`li.job-card-box`；标题 `.job-name`，公司 `.boss-name`，地点 `.company-location`，标签 `.tag-list li`。
- 薪资 DOM `.job-salary` 使用私有区 Unicode 字体编码，`textContent` 是乱码；**不要从 DOM 取薪资**。
- 聊天左侧筛选 `.chat-user.v2 .label-list li`；会话 `.friend-content`；消息 `.message-item`，自己发的带 `item-myself`，对方带 `item-friend`；`.time`、`.text`、`.message-status` 可读。
- "搜索职位、公司" 输入框：`input[placeholder="搜索职位、公司"]`。
- 登录后才显示用户菜单，含"切换为招聘者/切换为求职者"，双身份 UI 完全不同。

## 会话与凭据
- 登录探针：`/web/geek/chat` 跳 `/web/user/` 登录页且 `.friend-content` 为 0 = 未登录；筛项字典 `code:0` 可用不代表已登录。
- cookie 名称：本轮未用 `context.cookies()` 全量列举（未验，unknown）；`/wapi/` 需真实浏览器会话 cookie 同源 `fetch`，裸请求不可用。
- 获取方式：同域页面上下文 `fetch` 携带会话；需要名录时用 `context.cookies()` / CDP `Network.getCookies` 只记名称不记值（HttpOnly 以页面脚本读不到属正常）。
- 刷新信号：URL 出现 `_security_check` 参数 = 风控校验改会话，须重走页面就绪流程；`code:37` = 会话不足以读列表。
- 不做：不代登录、不写凭据值；聊天读取须用户本人登录会话。

## 交互流程
- `goto` zhipin 首页等 hydration → 同域 `fetch` 筛项字典（断言 `code:0`）→ 取城市码 → `fetch` 职位列表（断言 `zpData.jobList`，薪资只认 `salaryDesc`，为空不判无薪）→ 详情用 `securityId` 非 `encryptJobId`。
- 失败分诊：`code:37`/空 `jobList`→会话不足，停手标记（勿断言永久失效）；非零筛选缺 `encryptExpectId` 返 `200404`→补期望或用空筛选；`_security_check` 跳转→重开页面等就绪；聊天 `.friend-content=0`→未登录处理。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch` 回读状态与业务码；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie→`context.cookies()`（只记名称）。
- 证据留档：2026-12-05 本轮为六节回填，未另存截图/HAR（未留档）；历史复核数字见下。

## 注意事项

- 打开页面后 `wait(2-3)` 再调接口；SPA hydration 前会话未就绪。
- 站点可能在加载后跳到 `about:blank`；导航后尽快在同一执行上下文完成接口调用。
- 列表分页不可靠：`page=2` 常返回空，即使 `hasMore=true`；换城市/经验/薪资筛选取新结果，不要深翻页。
- 城市 URL slug 是拼音（`/shanghai/`），API 城市码是数字；两者不可混用。
- 未经用户明确许可，不要发送任何聊天消息；本笔记只记录读取路径。

**Why:** BOSS直聘把关键字段藏在鉴权接口里，DOM 薪资被字体编码，按页面文本抓会得到乱码或空值。
**How to apply:** 先进入 zhipin 页面建立会话，再在浏览器内请求 `/wapi/`；职位/详情用 `securityId`，聊天用 `bossId` + `maxMsgId`，薪资只信 API 字段。

## 复核记录 2026-12-05（回填）

- 六节回填：接口轴事实沿用 2026-12-04 实测（筛项字典 `code:0`、列表 `code:37`/`code:0` 波动、`salaryDesc` 可空）；会话轴 cookie 名录本轮未全量列举，标 unknown。结论：unknown（接口数字未在本轮重测，待单会话复跑更新）。


## 复核记录 2026-12-06（公众号文章主张核验 + 绕行轮 + 删除裁定）

来源文章主张：`search/joblist.json` 搜索接口、详情 `/job_detail/{encryptJobId}.html` 去参直开、访客态可访、封禁判据「请稍候」、正文容器 `.job-sec-text`。

实测与绕行（七件套单会话扩展模式，访客态，多轮）：
- 访客搜索被跳 `/web/user/` 登录页；`search/joblist.json` 页内 fetch 因站点销毁上下文/关页未能取到业务码（多轮复现）。
- **绕行成功（recommend 波动窗口）**：`GET /wapi/zpgeek/pc/recommend/job/list.json?page=1&pageSize=3` 返 `code:0`、`jobList` 15 条真实岗位（首条「微信秒剪-Agent强化学习训练框架开发工程师」，`salaryDesc` 空）——推荐列表访客态可用且给出有效 `encryptJobId`/`securityId`。
- **详情路径穷尽失败（已按令删除相关内容）**：文章示例 ID 404+`_security_check`；recommend 完整 ID 直开详情连续两轮被站点强制关页（`Target page closed`）；连同首轮共 5+ 次尝试无一成功。`.job-sec-text`、「请稍候」判据随之删除，待登录态重估后再入记。
- `search/suggestion.json` 端点 404（路径不存在）；页面监听到的访客可用 wapi：`webtopbanner/query`、`agreement/update/tip`、`resume/parser/querybar`、`common/data/city/site`、`zpCommon/data/industry|city`（均 200）。

结论：访客态可用面=推荐列表+公共字典；搜索列表与详情均被登录/风控门槛拦截。文章"访客可采集"主张已失效；失败内容已删除，不以 unknown 长期占用笔记。
