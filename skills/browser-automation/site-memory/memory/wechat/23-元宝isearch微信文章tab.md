---
name: 元宝isearch微信文章tab页面
summary: GET so.qq.com/isearch?tab=weixin_article 是元宝微信文章聚合页——浏览器JS渲染后完整结果(本轮5946字/120个mp链接)，curl无JS仅4758字节SPA骨架；带sourceid/sessiontime/bddn/brnd/s_from参数，Next.js RSC(__next_f)
tags: [微信, 元宝, isearch, weixin_article, Next.js, SSR骨架]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16（会话 wx2，用户提供的 URL 实例），早期精炼手册曾记"GET /isearch 仅第三档 SSR 骨架，不作主路"——本轮修正并细化。

## 站点事实

- 页面：`GET https://so.qq.com/isearch?tab=weixin_article&sourceid=16_01_03&last_sourceid=16_01_03&sessiontime=<13位>&bddn=<16位>&brnd=<16位>&s_from=wangye&query=<词>`，标题「<词> - 元宝搜索」。
- **修正旧断言**：早期手册记"/isearch 仅 SSR 骨架，不作主路"——本轮实测**浏览器 JS 渲染后是完整结果页**：正文 **5946 字**、`a[href*="mp.weixin.qq.com"]` **120 个**、真实公众号文章（标题/来源/日期/摘要）。准确表述是：**curl 无 JS 仅 4758 字节 SPA 骨架（无结果），浏览器渲染后完整**——不是"骨架页不可用"，而是"必须 JS 渲染"。
- 页面 tab：`AI模式/全部/学术科普/公众号/视频/图片/组织机构/主流媒体`（"公众号"对应 weixin_article）。
- **技术栈 Next.js RSC**：`window.__next_f.push([...])` 流式注入、`search.sogoucdn.com/searchweb/_next/static/chunks/`，结果经 React Server Components 注入（非简单 window 数据变量）。
- URL 参数：`sourceid`/`last_sourceid`（来源位，`16_01_03`）、`sessiontime`/`bddn`/`brnd`（会话/设备标识）、`s_from=wangye`（来源页）——与搜狗 iweixin 参数（06 篇）高度相似。

## 界面定位

- 结果 `a[href*="mp.weixin.qq.com"]`（本轮 120）；旧搜狗 CSS 类在此页同样不适用。
- 搜索入口 tab 区（公众号）；等待条件：JS 渲染完成 + mp 链接出现。

## 会话与凭据

- cookie 本轮 6 个：`SNUID` + `a_pk__02`/`a_sk__07__0WEB0783R2JURDUU`/`a_sk__05`/`a_pk__04`/`a_sk__10`（与 17 篇元宝 cookie 一致）。
- 反爬接口 `/newanti/uigs` + `/newanti/approve`（见 05 篇补全）。

## 交互流程

扩展 goto isearch（带完整参数）→ 等 JS 渲染 → 页面触发 newanti/uigs → newanti/approve（ret=OK 放行）→ 结果注入 → evaluate 取 mp 链接 → 白名单（19 篇）→ mp 正文（15 篇）。curl 直取只能拿骨架，不作主路。

## 七件套取证

扩展 goto + evaluate（base64 落盘解码，本轮正文5946字/120链接）；curl 对照 4758 字节骨架；requests 观察 newanti 接口族。

## 复核记录

2026-12-16：isearch 浏览器完整结果（5946字/120链接）、curl 4758骨架、Next.js RSC、newanti 接口族——均实测。修正早期"仅骨架"为"curl骨架/浏览器完整"。valid。

**Why:** 早期"仅骨架"表述会误导 Agent 放弃这条可用路径。
**How to apply:** 用扩展浏览器 goto + 等渲染，别用 curl/isearch 直取判无结果。
