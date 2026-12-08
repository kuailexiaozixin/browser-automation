---
name: 宁波市农业农村局市级新闻取数
summary: 宁波农局已 https 化改版：文章的 dataproxy.jsp 接口 https 下 404、页面无 dataproxy 内联引用、翻页控件 default_pgCurrentPage 不触发已知接口——文章路线失效
tags: [宁波农业农村局, 政务公开, dataproxy, jpage, 失效记录]
kind: reference
noteTypes: [reference]
---

来源：公众号文章《Python爬虫技巧 | 调整参数无需for循环即可爬多页》（2024 年 http 时代 dataproxy.jsp 批量取数）；2026-12-06 七件套实测判失效。

## 站点事实

- 栏目页 `https://nyncj.ningbo.gov.cn/col/col1229058288/index.html`（文章 http 地址现 301 至 https）访客可达，标题「市级」。
- **文章接口已失效**：`/module/jpage/dataproxy.jsp?startrecord=…&endrecord=…&perpage=…` POST（form: col/appid/webid=3431/columnid=1229058288/unitid=8748867/webname/permissiontype）——https 同源 fetch 返 **404（openresty）**；http 形态被混合内容/CORS 拦（`Failed to fetch`）。
- 页面逆向：**内联脚本零处引用 dataproxy/jpage/startrecord**（当前版本已移除该取数路径）；翻页控件为页码输入框 `INPUT.default_pgCurrentPage` + `SPAN.default_pgTotalPage`（大汉版通 jpage 标准件），改值+change/Enter 派发未产生任何 dataproxy 请求（监听 0 命中）。

## 界面定位

| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 页码输入 | 当前页码 | `input.default_pgCurrentPage`（实测在位） | 未登记 | `.page-content` | 触发函数未逆向成功，勿盲试 |
| 新闻列表 | 市级新闻 | 本轮未取到列表容器（首屏由 JS 或新接口渲染，未验） | — | 主文档 | 待重审 |

## 会话与凭据

- 无登录墙；失效原因=站点改版，非风控（404 与脚本缺失为证，无验证码/指纹挑战）。

## 交互流程

- 当前无可复读取数路线；如需取数须重新逆向新版站点真实数据流（监听真实翻页/首屏 XHR），本轮五轮尝试未命中（详见复核记录），不再盲试。

## 七件套取证

- 五轮实测（2026-12-06，单会话）：http fetch 拦截、https fetch 404、翻页链接排查、页码触发监听 0 命中、内联脚本逆向 0 引用——回执均已录。

## 复核记录 2026-12-06（首建）

- 文章主张核验：`dataproxy.jsp` 批量取数路线 **invalid**（站点 https 化改版，接口 404 + 脚本移除）；文章的 451 条/次、record XML 解析随之失效，不保留为可用事实。
- 结论：invalid（文章路线）、unknown（新版站点真实数据流，待重逆向）。
