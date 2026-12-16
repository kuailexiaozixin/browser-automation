---
name: 互动数据getappmsgext
summary: 阅读量/点赞/在看/赞赏走mp/getappmsgext POST——appmsgstat.{read_num,like_num,old_like_num,real_read_num}+reward_total_count，评论mp/appmsg_comment的elected_comment_total_cnt；须appmsg_token+cookie客户端密钥，反爬base_resp.ret=301
tags: [微信, 阅读量, getappmsgext, appmsg_token, 反爬301]
kind: reference
noteTypes: [reference]
---

来源：全网调研（Pursue Wind 第6节、Masako、wechatarticles ArticlesInfo、wechat-spider）；本轮未实测（需客户端密钥 L4），如实标注。

## 站点事实

- 阅读数/点赞接口（调研）：`POST https://mp.weixin.qq.com/mp/getappmsgext`，参数 `__biz/mid/sn/idx` + `appmsg_token` + cookie；body 须含 `is_only_read=1&is_temp_url=0&appmsg_type=9`（缺 appmsg_type 拿不到 like_num）。
  - 新改版：参数改由 appmsg_token 关联文章，其它参数固定（`uin=777&key=777`）。
  - 返回：`appmsgstat.{read_num,like_num,old_like_num(在看),real_read_num}`、`reward_total_count`(赞赏)、`reward_head_imgs`。
- 评论数：`mp/appmsg_comment` → `elected_comment_total_cnt`（未开评论区则无此接口）。
- **反爬**：爬一段时间后返回 `{"base_resp":{"ret":301,"errmsg":"default"}}`，歇一会恢复；按微信号限制，换 IP 无效，大规模需多微信号（调研）。
- **能力边界（L4）**：阅读/点赞/评论/划线需客户端密钥（`key`/`pass_ticket`/`appmsg_token`），等价于装证书——**本库不做、不绕过**，仅记录机制。
- 本轮实测文章元数据里 `ct=1654852603`（epoch秒）等可读，但互动数据需客户端密钥未取。

## 界面定位

- 文章页底部互动区（阅读/点赞/在看数由微信客户端自动加载，浏览器直接打开看不到数字——需抓包/接口）。

## 会话与凭据

- L4：需 `appmsg_token` + cookie 客户端密钥（等价装证书）——本库不实测、不绕过。

## 交互流程

（机制记录，非本库执行）从文章 URL 取 __biz/mid/sn/idx → POST getappmsgext（带 appmsg_token+cookie）→ 读 appmsgstat 各计数字段。本库能力边界止于记录，不取互动数据。

## 七件套取证

本库不做 L4 实测；仅记录接口形态与 ret=301 反爬信号供识别。

## 复核记录

2026-12-16：互动数据接口与字段调研汇编，标注 L4 能力边界。valid。
