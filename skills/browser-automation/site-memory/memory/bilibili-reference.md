---
name: B站站点导航与登录态
summary: B站常用入口、动态与个人空间的区别、视频页 hydration 等待和登录态识别，用于快速定位而非重复摸索
tags: [B站, bilibili, 导航, 登录态, 视频, 动态]
kind: reference
noteTypes: [reference]
---

来源：browser-harness domain-skills；上游实测日期 2026-05-01。

## 实时复核 2026-12-04

- 首页、搜索页、视频页公开可访问；搜索页 URL `search.bilibili.com/all?keyword=...` 与 tab 文案（综合/视频/番剧/影视/直播/专栏/用户）仍有效，搜索结果中的 BV 链接可直达视频页。
- 登录态检测选择器已漂移：`.header-entry-avatar`、`.header-login-entry` 未命中；当前游客态头部出现 `header-avatar-unlogin-wrap` / `header-avatar-unlogin-inner` / `header-avatar-unlogin-entry`。登录后头像选择器需另测。
- 视频工具栏 `.video-like`、`.video-coin`、`.video-share-wrap` 仍存在；`.video-collect` 未命中，页面也未见可见"收藏"文本控件，可能改为图标或其他类名。收藏相关自动化不要继续依赖旧选择器。
- 搜索结果卡片计数方式很宽泛时会把所有 `[class*=video-card]` 子元素都算进去，不宜作为结果条数使用。

## 核心 URL

- 首页推荐：`https://www.bilibili.com/`
- 关注的动态流：`https://t.bilibili.com/`
- 个人空间：`https://space.bilibili.com/{UID}`（UID 为纯数字）
- 观看历史：`https://www.bilibili.com/account/history`
- 稍后再看：`https://www.bilibili.com/watchlater/#/list`
- 消息：`https://message.bilibili.com/`
- 搜索：`https://search.bilibili.com/all?keyword={QUERY}`
- 热门：`/v/popular/all`；每周必看：`/v/popular/weekly?num={ISSUE}`；排行榜：`/v/popular/rank/all`
- 视频：`https://www.bilibili.com/video/{BV_ID}`；旧 `av{digits}` 仍可解析，新内容用 `BV` 前缀。
- 创作中心：`https://member.bilibili.com/platform/home`

个人空间子页：`/dynamic`、`/upload`、`/lists`、`/favlist`、`/bangumi`、`/settings`。内容分区常见路径如 `/c/douga`、`/c/game`、`/c/knowledge`、`/c/tech`、`/c/kichiku`、`/c/ent`。

## 站点事实

## 关键区分

- `t.bilibili.com` 是"我关注的人"的动态流；`space.bilibili.com/{UID}/dynamic` 是"某个用户"的动态。两者不是同一页。
- 观看历史与稍后再看分离；历史页可能显示"历史功能暂停中"，需点"继续记录历史"才恢复记录。
- 收藏页 `/favlist` 可能自动跳转到带 `fid` 的第一个收藏夹；要读全部收藏夹不要只信落地 URL。
- 硬币是每日免费获得，B币是真实货币购买；不要混用术语。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 登录区（游客态） | 头像/登录入口 | `[class*=header-avatar-unlogin]`（`header-avatar-unlogin-wrap/inner/entry`，2026-12-04 实测） | 未登记 | 主文档 | 正文含「登录」判未登录 |
| 点赞/投币/分享 | 工具栏按钮（图标） | `.video-like` / `.video-coin` / `.video-share-wrap`（2026-12-04 存在） | 未登记 | 视频页工具栏，load 后 hydration，先等再查 | — |
| 收藏控件 | — | `.video-collect` **未命中**（已漂移，勿依赖） | — | 视频页 | 按可见文本/新版结构重定位 |
| 个人空间统计 | 统计数值组 | `.nav-statistics` / `.nav-statistics__item` / `.nav-statistics__item-num` | 未登记 | 个人空间页 | — |
| 等待条件 | 等 load 后组件 hydration | — | — | 查询工具栏前先等 | 计数校验 |

## 登录态与页面信号

- 已登录：上游记录为 `.header-entry-avatar`；2026-12-04 游客态未命中，实际出现 `header-avatar-unlogin-*`。登录态头像与 UID 提取仍需在新版页面上复验。
- 未登录：上游记录为 `.header-login-entry`；2026-12-04 未命中，改用 `[class*=header-avatar-unlogin]` 或正文“登录”文本判断。
- 个人空间统计容器 `.nav-statistics`，子项 `.nav-statistics__item`，数值在 `.nav-statistics__item-num`。
- 视频播放器工具栏在 load 事件之后才 hydration；查询 `.video-like`、`.video-coin`、`.video-share-wrap` 前先 `wait(3)`。`.video-collect` 在 2026-12-04 未命中，收藏控件需按新版页面重新定位。
- 三连是长按点赞按钮触发点赞+投币+收藏；普通点击只点赞。
- 已登录会话下视频 URL 可能被追加 `?vd_source=`，可安全剥离。

**Why:** B站把"关注的动态"和"某人的动态"拆成两套 URL，且视频页组件异步渲染；直接用单一路径或过早取选择器容易拿错内容或空值。
**How to apply:** 先按目标选 `t.bilibili.com` 还是 `space.../dynamic`；读取视频页前等待组件渲染；从头像节点判断登录态并提取 UID。

## 会话与凭据
- 登录探针：游客态出现 `header-avatar-unlogin-*` 且正文含「登录」；登录态旧 `.header-entry-avatar` 2026-12-04 未命中，登录后形态 unknown，须登录会话复验。
- cookie 名称（2026-12-05 本轮 `document.cookie` 读名，只记名称）：`buvid3`、`b_nut`、`_uuid`、`buvid_fp`、`home_feed_column`、`user_site`、`buvid4`、`bili_ticket`、`bili_ticket_expires`、`CURRENT_FNVAL`、`CURRENT_QUALITY`、`rpdid`、`browser_resolution`、`bmg_af_switch`、`bmg_src_def_domain`、`bmg_af_sc`、`b_lsid`（设备/票据类，无登录值落记）。
- 获取方式：页面上下文读名录用 `document.cookie`（非 HttpOnly 者）；完整标志以 `context.cookies()` 为准。
- 不做：不代登录、不写凭据值。

## 交互流程
- 选对入口（`t.bilibili.com` 关注流 vs `space.../dynamic` 某人动态）→ 视频页先等 hydration 再查工具栏 → 登录探针正负两形态各判一次。
- 失败分诊：工具栏计数 0→未 hydration 完成，重等；`.video-collect` 未命中→选择器已漂移，停手重定位，不硬点；历史页提示暂停→点「继续记录历史」。

## 七件套取证
- 元素→snapshot + 页面求值核 `count()`；会话名录→页面脚本读名（只记名称）。证据：本轮未另存截图（未留档）。

## 复核记录 2026-12-04 18:24

- 首页、搜索页与视频页仍公开可访问；搜索 tab 与 BV 链接有效。
- 游客态登录区仍是 `header-avatar-unlogin-*`；视频工具栏 `.video-like`、`.video-coin`、`.video-share-wrap` 存在，`.video-collect` 仍缺失。
- 本轮未登录，字幕动作未验证。

## 复核记录 2026-12-05（回填）

- 首页 `https://www.bilibili.com/` 可达，标题「哔哩哔哩 (゜-゜)つロ 干杯~-bilibili」，`readyState=complete`，正文含「登录」（游客态）；cookie 名录 17 枚已记名。登录态头像/UID 与收藏控件仍 unknown。结论：valid（游客态与名录）、unknown（登录态）。
