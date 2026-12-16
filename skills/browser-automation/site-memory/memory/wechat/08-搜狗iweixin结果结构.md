---
name: 搜狗iweixin结果结构
summary: iweixin是SPA结果页——以a[href*="mp.weixin.qq.com/s?src=11"]取直链(本轮199个)，每条含标题/摘要/公众号名/日期；URL带sessiontime/bddn/brnd/s_from参数；旧CSS全失效
tags: [微信, 搜狗, iweixin, SPA, 结果结构]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16；本轮新增发现。

## 站点事实

- iweixin 结果页为 SPA，本轮 `<a href*="mp.weixin.qq.com/s?src=11">` 计 **199** 个（含标题链接与摘要链接重复指向同文）。
- 首条结果（「人工智能知识小课堂①」）直链：`http://mp.weixin.qq.com/s?src=11&timestamp=1797392146&ver=7151&signature=<长串>&new=1`；同文标题 a 与摘要 a 指向同一 url。
- 每条卡片可读：标题、摘要、公众号名（如"巴山石油人"/"盐城市数据局"）、日期（2026-07-23 等）。
- URL query：`tab=weixin_vertical/query/page/sessiontime/bddn/brnd/s_from=weixin_vertical`。

## 界面定位

- 结果直链 `<a href*="mp.weixin.qq.com/s?src=11">`（标题+摘要各一，按 href 去重）。
- 旧 CSS（.news-box/.vrwrap/.txt-box/h3）全 0（07 篇）。

## 会话与凭据

- cookie SNUID；登录态 + JS 渲染（06 篇）。

## 交互流程

goto iweixin → 等渲染 → 取所有 mp 直链 a → 按 href 去重 → 配卡片文本/日期 → 白名单 → mp 正文关。

## 七件套取证

扩展 evaluate 取 a[href]，base64 落盘。

## 复核记录

2026-12-16：199 直链、标题+摘要同 href、公众号/日期字段可读。valid。
