---
name: 携程国内酒店列表与详情
summary: 携程六参数 URL 本轮可不跳登录但有 13 张卡片价格为空；首页完整参数路径有 12 张卡片且价格区间可见
tags: [携程, ctrip, 酒店, 抓取, URL参数, 反爬]
kind: guidance
noteTypes: [guidance]
---

来源：browser-harness domain-skills；上游实测日期 2026-04-29。

## 实时复核 2026-12-04

- 早上直连六参数 canonical URL 曾跳 `passport.ctrip.com` 登录；18:24 再测同一六参数入口**未跳登录**，页面自动追加 `v2_mod=48&v2_version=E`，`.list-item` 计数为 13，标题为上海酒店列表。
- 但六参数直连结果中，卡片名称与评分可读，价格正则抽到空数组；页面正文有价格区间文本。说明当前价格 DOM 形态可能变化，不能只靠旧 `¥\d+` 正则断言价格。
- 首页表单路径仍匿名可用：目的地输入"上海"→`Enter`→坐标点击"搜索"，最终 URL 含 `cityName/destName/searchWord/searchType/optionId/searchValue/checkin/checkout/crn/listFilters/curr/locale/old/v2_mod/v2_version`；本轮 `.list-item` 计数为 12，正文有 `¥0 - ¥1,900+` 等价格区间。
- "搜索"按钮仍是宽 `div`，坐标点击有效；目的地输入框 placeholder 为"目的地"。

## 可用入口

国内酒店列表 canonical URL：

`https://hotels.ctrip.com/hotels/list?flexType=1&cityId={n}&provinceId=0&districtId=0&countryId=1&checkin=YYYY-MM-DD&checkout=YYYY-MM-DD`

- `countryId=1` 表示国内；首页默认标签可能是海外酒店，不要在首页读价格。
- 已知 `cityId`：北京 `1`、上海 `2`、深圳 `30`、广州 `32`。
- 2026-12-04 18:24 再测：简化形式 `?city=2&...` 仍应避免；六参数 canonical URL 这次未跳登录并自动追加 `v2_mod/v2_version`，但卡片价格抽取为空。首页表单完整参数路径仍是最稳的匿名入口。
- 详情页：`https://hotels.ctrip.com/hotel/{hotelId}.html?checkin=...&checkout=...`，服务端会规范化到 `/hotels/detail/?...`，两者数据一致，且免登录可读完整房价。
- 若只有城市名，驱动首页表单：目的地输入框按 placeholder 匹配"目的地|城市|酒店"，输入后 `Enter` 选首个联想；"搜索" 是 `<div>`，用坐标点击更稳。该流程会补齐参数并留下可用 cookie。

## 取数事实

- 页面是 SPA：页面壳后由 XHR 加载酒店，`http_get` 拿不到列表。数据在 React 组件状态里，`window._objAllSearchResult` 为空，没有 `__NEXT_DATA__`/`__APOLLO_STATE__`/`__INITIAL_STATE__`；用 DOM 提取。
- 列表卡片是 `.list-item`。卡片没有 `data-id`，也没有详情 `<a href>`；要进详情页只能坐标点击卡片，或从外部维护 hotelId 映射。
- 价格文本形如 `¥原价 ¥现价 起`；"起"表示最低房价，不等于最终成交价。
- 详情页房价行同样用 `¥原价 ¥现价` 结构；找文本恰为"预订"的按钮/链接向上找房价卡。
- 不存在的 hotelId 会返回 200 和通用标题，但正文无价格；用正文是否存在 `¥\d+` 判定。

## 提取陷阱

- 点评数如 `1,234条点评` 会被 `¥\s*\d+` 误命中，产生幽灵价格 `¥1`、`¥5`。先剔除千分位数字与 `\d+条点评`，再抽价格。
- 看到 `passport.ctrip.com/user/login?backurl=...` 说明 URL schema 不对或会话可疑。不要代填凭据；回到首页表单重走，或请用户交互登录。
- 首页默认海外酒店、"暂无价格"、预选新加坡/普吉岛日期，都不是国内数据。

**Why:** 携程的登录门槛与价格渲染会随会话/参数形态波动；同日六参数入口先跳登录后又可读，但价格 DOM 不稳定。
**How to apply:** 优先用首页表单生成完整 URL；价格抽取失败时检查正文价格区间与 DOM 变化，不要直接断言无价格；遇登录页重走表单，不输入账号密码。

## 复核记录 2026-12-06（景区评论模块，公众号文章主张核验）

- 来源文章（Selenium 爬携程景区评论）主张：评论容器 `#commentModule`、评论文本 `.commentDetail`、时间 `.commentTime`、翻页 `li.ant-pagination-next`。
- 实测（古窑民俗博览区 61145，游客态）：`commentDetail=10`、`commentTime=10`、`ant-pagination-next=1`、`commentModule=1`——**四选择器全部 valid，游客态可读首屏评论**；文章的 Selenium 滚动/翻页循环可由 playwright-cli 同构替代（scrollIntoView + click）。
- 结论：valid（评论模块首屏 DOM）、unknown（301 页翻页稳定性，未连翻）。

## 复核记录 2026-12-05（回填）

- 首页 `https://hotels.ctrip.com/` 可达，标题为海外酒店页（默认海外标签），正文含上海日期区与「暂无价格」海外卡片，cookie 名录已记名（节选）。国内列表/价格结论沿用 2026-12-04，本轮未重走表单路径，标 unknown。结论：valid（首页海外默认态）、unknown（国内路径本轮）。
