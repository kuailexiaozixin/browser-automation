---
name: 小红书搜索与笔记打开
summary: 小红书上游记录了 search_result 与 token 化笔记路径，但 2026-12-04 游客态直达搜索被重定向，需在登录态复验
tags: [小红书, xiaohongshu, 搜索, 排序, xsec_token, 抓取]
kind: guidance
noteTypes: [guidance]
---

来源：browser-harness domain-skills。

## 实时复核 2026-12-04（游客态）

- 直达 `https://www.xiaohongshu.com/search_result?keyword=...&source=web_explore_feed` 被重定向到 `https://www.xiaohongshu.com/explore?source=tourist_search`，标题为"小红书 - 你的生活兴趣社区"。
- `window.__INITIAL_STATE__.search.feeds._value` 不存在，feedCount=0，noteCount=0；筛选面板与 `排序依据/最新` 控件均未出现。
- `explore` 页未找到 `input[placeholder="搜索小红书"]`，首页搜索框路径在游客态同样不可用。
- 结论：当前游客态无法验证搜索、排序与 token 化笔记路径。上游策略保留为"登录态假设"，需在已登录 Edge 中重测；不要把它当作当前可用事实。

## 搜索入口

- 发现页：`https://www.xiaohongshu.com/explore`
- 搜索结果：`https://www.xiaohongshu.com/search_result?keyword={URL编码关键词}&source=web_explore_feed`
- 自动化优先直接构造 `search_result` URL，不要依赖首页搜索框。首页输入框有重复 DOM 节点，直接赋 `value` 可能被清空，`type_text()` 也可能写不进去。
- 页面顶部渠道 tab：`全部`、`图文`、`视频`、`用户`。结果页有时带 `type=51` 或其他 `source` 值，只要结果正常就不算异常。
- 不要只看 `Enter` 是否按下；确认 URL 变成 `search_result` 或结果网格出现后再继续。

## 排序与筛选

- 当前桌面布局里，`最新` 不是 `综合` 旁边的顶层 tab；它在右上角 `筛选` 面板的 `排序依据` 中。
- `排序依据` 包含：`综合`、`最新`、`最多点赞`、`最多评论`、`最多收藏`。面板里还有 `笔记类型`、`发布时间`、`搜索范围`、`位置距离`。
- 同一个 pill 文本可能有隐藏副本；全局搜 `最新` 容易点到不可见节点。应限定到含 `排序依据` 的 `.filters` 区块，在内部选文本为 `最新` 且 `aria-hidden != "true"` 的可见 `.tags` 节点再 `.click()`。
- 选中 `最新` 后，触发按钮文案会变成 `已筛选`；以结果网格和激活态为准，不要只依赖 `window.__INITIAL_STATE__.search.searchContext.sort`。
- 刷新后可能短暂出现骨架屏，等结果卡片真正出现再抽取。

## 笔记结果与打开

- 当前渲染的笔记在 `window.__INITIAL_STATE__.search.feeds._value`；数组里可能混入热搜模块，只有带 `noteCard` 的才是笔记。
- 常用字段：`id`、`xsecToken`、`noteCard.displayTitle`、`noteCard.user.nickname`。
- 不要直接打开 `https://www.xiaohongshu.com/explore/{id}`；新标签打开裸 URL 可能跳 404 或 app-only 门槛。
- 正确做法：在结果页点可见卡片，得到带 token 的 URL：
  `https://www.xiaohongshu.com/explore/{id}?xsec_token={token}&xsec_source=pc_search`
- 已有 feed 状态时，也可用 `id`、`xsecToken` 直接拼出上述 token 化 URL，无需再点一次卡片。
- 笔记正文可先用 `document.body.innerText` 做初筛，通常含正文、话题、时间、互动数和部分评论；但要确认正文真的渲染，并注意导航/页脚噪声。

**Why:** 小红书的搜索框与排序控件都有重复 DOM，裸笔记链接又缺少鉴权 token；按可见语义节点和 token 化 URL 操作能显著降低失败率。
**How to apply:** 搜索直达 `search_result`；切`最新`时限定 `排序依据` 区块选可见节点；重开笔记必须保留 `xsec_token`。

## 复核记录 2026-12-04 18:24

- 游客态直达 `search_result` 仍重定向到 `explore?source=tourist_search`。
- `window.__INITIAL_STATE__.search.feeds._value` 不存在，筛选面板与排序控件不可见；登录态路径仍未验证。

## 复核记录 2026-12-05（回填）

- `https://www.xiaohongshu.com/explore` 可达，标题「小红书 - 你的生活兴趣社区」，正文含登录入口（游客态），cookie 名录已记名。搜索/排序/token 路径仍待登录态复验，本轮未登录，标 unknown。结论：valid（explore 游客态）、unknown（登录态搜索）。


## 复核记录 2026-12-06（usersearch 主张核验 + 删除裁定）

实测与绕行（七件套单会话扩展模式，访客态）：`www.xiaohongshu.com` 重定向 **rednote.com**（海外分流）；裸 POST `edith…/usersearch` 406 `{"code":-1}`（签名拒绝）；rednote 站内搜索框 placeholder=「登录探索更多内容」——**搜索本身被登录墙阻止**，监听触发条件不成立；edith 域在海外站分流为 `webapi.rednote.com`（监听到 `v2/user/me`、`system/config`、`zones`、`global/config` 均 200）。

**删除裁定（2026-12-06，穷尽访客态手段后）**：`usersearch` 用户列表路径在访客态经裸调、站内触发、监听三路均不可达，相关路径记录已按令移除；待用户本人登录后重估，成功前不再以 unknown 占用本笔记。
