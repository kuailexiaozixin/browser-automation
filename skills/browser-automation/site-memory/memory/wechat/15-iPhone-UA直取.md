---
name: iPhone-UA直取正文
summary: curl/requests带iPhone UA + Referer:https://weixin.sogou.com/直取mp签名链接可得正文（本轮curl文章页32KB SSR），验证码只拦浏览器不拦HTTP客户端；签名URL约8分钟时效须尽快、间隔≥1s
tags: [微信, iPhone-UA, curl, 签名链接, 直取]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测（curl 32KB SSR，2026-12-16）；全网调研（general-chinese-data-search、wechat-article-fetcher）。

## 站点事实

- **正文直取法**（调研 + 本轮 curl 验证）：
  ```
  UA='Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1'
  curl -s -A "$UA" -H 'Referer: https://weixin.sogou.com/' '<签名链接>' -o article.html
  ```
  - 本轮 curl（iPhone UA）取 mp 文章页返回 **32103 字节 SSR HTML**（含 wechat meta）——印证 HTTP 客户端不被验证码拦。
  - 微信验证码（`wappoc_appmsgcaptcha`）只拦自动化浏览器，requests/curl 直取可过（14 篇原理）。
- 签名链接约 8 分钟时效（09 篇），提取后尽快抓；批量间隔 ≥1s（微信高频风控）。
- 解析 `id="js_content"` + JS 变量（11/12 篇）。

## 界面定位

- 正文 `div#js_content`、元数据 JS 变量（11/12 篇）。

## 会话与凭据

- 公开无需登录；iPhone UA 是行为伪装（非凭据）。

## 交互流程

检索拿签名链接 → curl/requests + iPhone UA 直取（不用自动化浏览器 goto）→ 解析正文/元数据 → 空正文判失败（16 篇）→ 间隔 ≥1s。

## 七件套取证

curl（系统网络）+ iPhone UA；本轮实证 curl 32KB，浏览器验证码，二选一对照。

## 复核记录

2026-12-16：curl iPhone UA 得 32KB SSR、浏览器手机验证码，对照确认。valid。

**Why:** 浏览器走验证码、HTTP 客户端通畅，是微信文章抓取的关键分流。
**How to apply:** 正文默认 curl/requests，浏览器仅检索。
