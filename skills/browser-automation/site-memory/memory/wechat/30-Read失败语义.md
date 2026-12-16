---
name: Read失败语义
summary: Read失败须语义化分类——verify_required(验证页)/deleted(已删)/blocked(风控)/expired(临时链接过期)/invalid(非公众号链接)/network；不把失败伪装成"无结果"，退出码区分
tags: [微信, 失败语义, verify_required, deleted, expired, 退出码]
kind: reference
noteTypes: [reference]
---

来源：全网调研（wechat-article-reader 失败原因、wechat-article-for-ai CAPTCHA 检测、Echo-wechat-skill FAQ）；本轮实测验证页判据。

## 站点事实

- 失败语义分类（调研 + 实测）：
  - `verify_required` — 验证页（"环境异常/完成验证"），本机可浏览器手动过或换网络；退出码 3
  - `deleted` — 文章已删（"该内容已被发布者删除"）
  - `blocked` — 风控拦截（freq control/频繁），调大 delay 或歇几分钟
  - `expired` — 临时链接过期（带 `timestamp=&signature=` 的签名链接），换永久 `/s/` 短链
  - `invalid` — 非公众号链接，退出码 2
  - `network` — 网络错误，退出码 4
- **不把失败伪装成空正文**：判据看 `js_content` 是否存在 + 失败文案，而不是只判"正文为空"。
- 本轮实测成功页无验证文案（verify 命中 0），失败语义据此分型。

## 界面定位

- 验证页文案「环境异常」「完成验证」；删除页「该内容已被发布者删除」。

## 会话与凭据

- 验证/风控与 IP 和频率相关，非凭据问题。

## 交互流程

GET 文章 → 判 js_content → 无则按失败文案归类 → verify/blocked 停手标记、expired 换永久链、deleted 记墓碑。

## 七件套取证

curl 落盘后 grep 失败文案分类；退出码语义化回执。

## 复核记录

2026-12-16：验证页判据实测 + 失败语义调研汇编。valid。
