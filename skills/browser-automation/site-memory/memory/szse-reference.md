---
name: 深圳证券交易所法律规则 www.szse.cn
summary: 落地页 SSR 入口可达；业务规则检索走表单体 POST，JSON 体网关分流，日期为 epoch 毫秒
tags: [szse, playwright-cli, 深交所]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 实测，2026-12-05（playwright-cli 复用本地 Edge）。

## 站点事实
- 落地页 `https://www.szse.cn/www/lawrules/` SSR 入口（https），含 `curTitle`；`currentMenuId` 字面量未见不判不可用。
- 十一业务规则通道走表单体 `POST /api/search/content`（`channelCode=currentMenuId`、`index=lawrules`）；JSON 体走 `/owssearch/content`，日期 epoch 毫秒（UTC+8）。
- 七通道 SSR + 快照约 122 条为入口层口径；离线索引法（先 build 再 query）与页面层两路，引用须注明口径。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 桌面检索框 | placeholder「请输入关键字」 | `#pcSearchInput` | 无 | 主文档，count=1 | 接口表单体 |
| 移动检索框 | 同上 | `#mobileSearchInput` | 无 | 主文档，count=1 | 桌面优先 |
| 精确/模糊与范围 | 文本「精确/模糊/标题」、范围单选 | `input[name="searchtype"]` | 无 | 主文档 | 接口参数 |
| 最新规则区 | 列表标题+日期文本 | 无已验 class | 无 | 主文档 | 表单体接口 |
| 等待条件 | 等检索框与规则列表出现 | — | — | — | 接口直达 |

## 会话与凭据
- 登录探针：落地页含「法律规则搜索」与检索框即入口可用；本轮 `context.cookies('https://www.szse.cn')` 为空，检索不依赖会话 cookie。
- 获取方式：页面层只作连通性判据；业务规则取数走表单体接口并回读状态与条数。
- 失效症状：`currentMenuId` 字面量缺失≠不可用（本轮实测）；以表单体响应为准。
- 不做：不把快照条数冒充接口总量。

## 交互流程
- 开落地页验 `#pcSearchInput` 与规则列表 → 表单体 POST（`index=lawrules`）→ epoch 毫秒转 UTC+8 显示 → 条文回原文页。
- JSON 体 400→改表单体走 `/owssearch/content` 网关口径，不判站点故障。
- 失败分诊：列表为空→核 `channelCode` 与日期格式；快照与接口条数不一致→注明口径差异。

## 七件套取证
- 接口与计数→`playwright-cli run-code` 页面上下文 `fetch`；元素→snapshot 语义定位 + 页面求值核 `count()`；cookie 名单→`page.context().cookies()`（只记名称/标志）。证据留档：本轮未另存截图/HAR，md 只记结论数字与断言（未留档）。

**Why:** 页面可读不能推断接口可用。
**How to apply:** 接口直达优先，UI 路径作回退；遇登录/挑战页停手标记受阻，不绕过风控。

## 复核记录 2026-12-05

落地页含 `curTitle`，桌面检索框 `#pcSearchInput` 在位；cookie 为空。结论：valid。

## 复核记录 2026-12-10 22:54（金融爬虫仓库复核）

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finverify），route=extension，未用 cdp。
- 落地页 `https://www.szse.cn/www/lawrules/` 可达，标题「深圳证券交易所-法律规则」、`#pcSearchInput`/`#mobileSearchInput` 均在位、正文含「法律规则」（base64 回执实测）；`context.cookies` 本轮未重测。
- `curTitle` 选择器本轮未命中（SSR 属性，非关键断言）；表单体检索接口本轮未触发（落地页未自动发请求），沿用 2026-12-05 valid。
- 结论：valid（落地页与检索框在位）；表单体接口与 curTitle 本轮标 unknown（未测），按纪律保留原文不擅改。
