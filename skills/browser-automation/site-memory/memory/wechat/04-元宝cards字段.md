---
name: 元宝cards字段
summary: 元宝顶层cards是命中列表，含mp.weixin.qq.com直链；卡片字段取标题/摘要/公众号/日期；直链主机白名单校验后回mp页取正文
tags: [微信, 元宝, cards, 卡片字段, 直链]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16；早期精炼手册内容融入本库。

## 站点事实

- `cards` 是命中数组（本轮 27），每条是卡片对象，含 `mp.weixin.qq.com` 文章直链。
- 卡片承载：标题、摘要/正文片段、公众号名、日期——日期字段本地筛（垂直档不执行 timeFilter，03 篇）。
- 直链形态：**元宝给的也可能是 mp.weixin 签名链接**（`src=11&timestamp&signature`，见 09 篇），需主机白名单校验（19 篇）。

## 界面定位

- cards 无 CSS（接口响应对象）；raw 卡片以 JSON 解析，按字段取 title/url/date。

## 会话与凭据

- 同域上下文（03 篇）；只记 cookie 名。

## 交互流程

读 `j.cards` → 逐条取直链 → 主机白名单 → 去重（20 篇）→ 回 mp 页提正文（11 篇）。cards 空先核两枚头/tab（03 篇）。

## 七件套取证

run-code fetch + base64 回执；卡片字段解析在约方侧做。

## 复核记录

2026-12-16：cards=27，直链 mp.weixin 形态确认。valid。
