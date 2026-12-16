---
name: 历史文章列表profile_ext
summary: 公众号历史列表mp/profile_ext——action=home首屏HTML(var msgList约10条)、action=getmsg后续JSON(offset/count/can_msg_continue/next_offset)；须uin/key/pass_ticket/appmsg_token客户端密钥(key约十几分钟/appmsg_token约3.5h过期)，type=49才图文
tags: [微信, 历史文章, profile_ext, getmsg, appmsg_token]
kind: reference
noteTypes: [reference]
---

来源：全网调研（Masako 采集实战、ii0/wechat-spider-1、capsane/WechatArticleSpider）；本轮未实测（需登录密钥，属 L4），如实标注。

## 站点事实

- 历史列表接口（调研，均 `mp.weixin.qq.com/mp/profile_ext`）：
  - `action=home&__biz=<biz>&scene=124` — 首屏 HTML，内嵌 `var msgList = ...`（约 10 条）+ 公众号名称/头像/认证/简介 + `var username = "gh_xxx"`
  - `action=getmsg&__biz=&f=json&offset=&count=10&is_ok=1&scene=124&uin=&key=&pass_ticket=&appmsg_token=` — 后续 JSON，`next_offset` 翻页、`can_msg_continue`（1 可续/0 到底）
- 列表条目结构：`app_msg_ext_info`（title/content_url/cover/digest/is_multi/multi_app_msg_item_list/source_url）+ `comm_msg_info`（datetime unix秒/`type=49` 图文）；**只取 type=49**，视频/语音/文本格式不同且无意义。
- **凭据门槛（L4）**：`uin`/`key`/`pass_ticket`/`appmsg_token` 须从微信客户端抓包获取；`key` 约十几分钟过期、`appmsg_token` 约 3.5 小时过期；采集几百条会封 IP（需多号+代理）。
- 公众号二维码：`open.weixin.qq.com/qr/code?username=gh_xxx`（username 来自 home 页变量）。
- **本库不实现 L4**（需装证书/抓包/客户端密钥，超出浏览器自动化边界），仅记录机制；全量历史用**合集接口**或批量 URL 列表替代。

## 界面定位

- home 页 `var msgList`（首屏约10条）、`var username = "gh_xxx"`；getmsg 返回 JSON 的 `list[]`/`next_offset`/`can_msg_continue`。

## 会话与凭据

- L4 需 `uin`/`key`/`pass_ticket`/`appmsg_token` 客户端密钥（key 约十几分钟、appmsg_token 约3.5小时过期）——本库不实测、不提供绕过。

## 交互流程

（机制记录，非本库执行）home 取首屏+凭据 → getmsg 按 next_offset 翻页 → 过滤 type=49 → 提取 content_url。本库替代路径：合集/URL 列表（33 篇）。

## 七件套取证

本库不做 L4 实测（超出边界）；仅记录接口形态供识别。

## 复核记录

2026-12-16：历史列表机制调研汇编，标注 L4 能力边界与本库不做。valid。
