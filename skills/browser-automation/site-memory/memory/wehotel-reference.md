---
name: 锦江 WeHotel 酒店取数
summary: WeHotel 匿名可读列表与房价，但日期参数大小写敏感、cityCode 为字母数字码、卡片有重复同 href 链接
tags: [锦江, WeHotel, 酒店, 抓取, URL参数, 品牌]
kind: reference
noteTypes: [reference]
---

来源：browser-harness domain-skills；上游实测日期 2026-04-29。

## 实时复核 2026-12-04（通过）

- 列表 canonical URL（`checkinDate/checkoutDate` 小写、`cityCode=AR04567`、`extend=1,2,0,0,0,0`）匿名直开成功，标题"锦江酒店WeHotel官网"，未跳登录；页面有"登录注册"文案但不是登录墙。
- `a[href*=HotelDetail]` 中文本为"查看详情"的链接可稳定拿到 hotelId；实测首个为 `JJ1087`。
- 详情 URL 用大写 `checkInDate/checkOutDate` 直开成功，标题仍为"锦江酒店WeHotel官网"，正文含房价；正文能读到酒店名、地址、评分和简介。
- 上游关于参数大小写、cityCode 字母数字码、详情房价表的描述在本次复核中成立。

## 入口与参数

- 列表：`https://www.bestwehotel.com/HotelSearch/?checkinDate=YYYY-MM-DD&checkoutDate=YYYY-MM-DD&cityCode={code}&cityName={URL编码中文}&queryWords=&extend=1,2,0,0,0,0`
- 详情：`https://www.bestwehotel.com/HotelDetail/?hotelId=JJ{digits}&checkInDate=YYYY-MM-DD&checkOutDate=YYYY-MM-DD&extend=1,2,0,0,0,0`
- **日期参数大小写不一致**：列表用 `checkinDate`/`checkoutDate`（小写 i/d），详情用 `checkInDate`/`checkOutDate`（大写 I/D）。写错会静默回退默认日期，不报错。
- `cityCode` 是字母数字码，不是数字；上海为 `AR04567`，其他码通过首页表单落地后从 URL 读取并缓存。
- `hotelId` 形如 `JJ` 加数字；锦江集团多品牌（锦江、维也纳、7天、锦江之星、麗枫、希岸、昆仑、丽笙等）都走同一 `/HotelDetail/?hotelId=JJ...` 结构。
- 首页默认目的地是上海且日期会随当天变化；不要直接信预填日期，显式传 URL 参数。

## 站点事实

## 访问与提取

- 匿名可访问列表和详情，无登录墙、无 schema 门槛；但页面是 SPA，`http_get` 只能拿到壳，必须用浏览器会话。
- 没有可用的 `window.__INITIAL_STATE__`、`__NUXT__`、`__NEXT_DATA__`、`__APOLLO_STATE__`；酒店数据在 XHR 加载后的组件状态里，用 DOM 提取。
- 列表卡片可靠入口是文本为"查看详情"的 `a[href*=HotelDetail]`。同一 `hotelId` 会对应多个同 href 的链接（图片位、酒店名、查看详情），需向上找到同时含名称链接的最小容器，再按文本去重。
- 卡片文本可抽：酒店名、`x.x/5` 评分、豪华型/高档型/舒适型/经济型、距市中心公里数、`¥价格 起`、地址、设施标签。
- 详情页房价是扁平表格：房型、早餐、取消政策、人数上限、房价、预订按钮；每行通常只有一个 `¥价格`，没有原价/现价三元组。酒店名在正文页头，不在 title 里。
- 正文里的"价格区间-"是 UI 元素，不是数据，别把它当成价格来源。

**Why:** WeHotel 是几个国内酒店入口里最宽松的，但参数大小写和重复链接会让脚本静默拿错日期或重复记录。
**How to apply:** 列表和详情分别复制对应的日期参数大小写；已知 `cityCode` 时直接构造 canonical URL；列表按"查看详情"锚点回溯卡片并去重，详情直接吃房价表。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 酒店详情链接 | link「查看详情」 | `a[href*=HotelDetail]`（文本为查看详情者稳定取 `hotelId`；同 `hotelId` 多链接重复） | 未登记 | 列表页主文档 | 向上找含名称链接的最小容器后按文本去重 |
| 详情房价行 | 房型/价格行 | 扁平表格行（每行通常单个 `¥价格`） | 未登记 | 详情页主文档 | 正文区文本抽取 |
| 等待条件 | 等 XHR 酒店数据加载后 | — | — | SPA 壳未就绪时取数为空 | 等组件渲染再抽 |

## 会话与凭据
- 登录探针：页面有「登录注册」文案不等于登录墙；列表/详情匿名可读即开源取数成立（2026-12-04 复核通过）。
- cookie 名称（2026-12-05 本轮页面读名）：`sensorsdata2015jssdkcross`、`HWWAFSESID`、`HWWAFSESTIME`（统计/WAF 类，只记名称）。
- 获取方式：匿名直开 canonical URL 即可，日期参数必须按列表/详情分别用对大小写；错误大小写静默回退默认日期、不报错，须回读最终 URL 核对。
- 不做：不代登录、不写凭据值。

## 交互流程
- 构造列表 canonical URL（小写 `checkinDate/checkoutDate`）直开 → 以「查看详情」锚点回溯卡片去重取 `hotelId` → 详情 URL（大写 `checkInDate/checkOutDate`）直开取房价表。
- 失败分诊：日期回退默认→大小写写错，改参数再直开并回读 URL；卡片重复计数→按 `hotelId` 去重；正文无价格→先等 XHR 就绪再抽。

## 七件套取证
- 列表/详情以页面渲染后 DOM 抽取为准（无 `__INITIAL_STATE__` 等全局状态，已实测）；`hotelId` 以链接 href 回读为准。证据：本轮未另存截图（未留档）。

## 复核记录 2026-12-04 18:24

- 列表 canonical URL 与详情 URL 再次实测通过；首个 hotelId 仍为 `JJ1087`，详情正文含房价。
- 参数大小写与 `cityCode=AR04567` 规则未变。

## 复核记录 2026-12-05（回填）

- 首页 `https://www.bestwehotel.com/` 可达，标题「锦江酒店WeHotel官网」，正文含登录注册与搜索区（目的地/入住日期），cookie 名录 3 枚已记名。列表/详情数字沿用 2026-12-04（首个 `hotelId=JJ1087`），本轮未重测，标 unknown。结论：valid（首页）、unknown（列表详情本轮数字）。
