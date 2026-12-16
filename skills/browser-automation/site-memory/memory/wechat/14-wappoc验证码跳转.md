---
name: wappoc验证码跳转
summary: 自动化浏览器goto mp签名链接触发302到/mp/wappoc_appmsgcaptcha?poc_token=&target_url=<原签名链接>，title变微信公众平台、正文空无元数据；target_url暴露真实签名链接；验证码只拦浏览器不拦HTTP客户端
tags: [微信, wappoc, 验证码, target_url, 302]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16（本轮核心证据）；全网调研（wechat-article-fetcher 原理）。

## 站点事实

- **本轮实测铁证**：扩展浏览器 `goto` 搜狗给的 mp 签名链接 → 实际 URL 变为
  `https://mp.weixin.qq.com/mp/wappoc_appmsgcaptcha?poc_token=HDEH...&target_url=https%3A%2F%2Fmp.weixin.qq.com%2Fs%3Fsrc%3D11%26timestamp%3D...`
  - `document.title` = 「微信公众平台」、body 长度 0、`msg_*` 全空、`#js_content` 无。
  - **`target_url` 参数暴露了原始签名链接**（URL decode 后即完整 src=11 签名 URL）——这是调研提到的绕过入口。
- 机制：微信 `wappoc_appmsgcaptcha` 是**行为检测**（自动化浏览器指纹/无真人交互触发），**只拦浏览器，不拦 HTTP 客户端**（curl/requests + iPhone UA 直取签名链接可得正文，15 篇）。
- 现有案例的 `page-markdown --filter js_content` 只有在真人已过验证的会话里才拿得到正文。

## 界面定位

- 验证码页 `#js_content` 空、title「微信公众平台」、URL 含 `/mp/wappoc_appmsgcaptcha`。

## 会话与凭据

- 与登录凭据无关（行为检测）；用户日常浏览器若已过验证可能直接可读。

## 交互流程

检索拿签名链接 → **正文抓取优先 HTTP 客户端**（15 篇），不在自动化浏览器 goto（触发验证码）→ 若必须浏览器则用真人已过验证会话 → 遇验证码页停手不绕过。

## 七件套取证

本轮扩展 goto 捕获验证码 URL + target_url（base64 落盘）；curl 对照文章页 32KB SSR（10 篇）。

## 复核记录

2026-12-16：验证码 302 + target_url 实证、正文空。valid。

**Why:** 自动化浏览器 goto 必触发验证码，误以为文章不可读。
**How to apply:** 正文走 HTTP 客户端，浏览器仅检索/回退。
