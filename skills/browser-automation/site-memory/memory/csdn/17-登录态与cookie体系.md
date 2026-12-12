---
name: CSDN 登录态识别与 cookie 体系
summary: 扩展连的是用户日常浏览器（登录态），实测身份 cookie UserName/UserNick/AU/UN/BT/p_uid/csdn_newcert_<u>；登录探针看头像/用户名；只记 cookie 名不记值
tags: [CSDN, 登录态, cookie, UserName, AU, 身份识别, 机密]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12（扩展通道复用用户日常浏览器，登录态）。

## 站点事实

- 本轮扩展 `attach --extension=msedge` 连的是**用户日常浏览器**，天然登录态。证据：cookie 含 `UserName`/`UserNick`/`AU`/`UN`/`BT`/`p_uid`/`csdn_newcert_weixin_43693509`（认证凭证），首页请求 `uid=weixin_43693509`，文章页 `.article-info-box` 显示"墨衍会员"（会员标识）。
- **身份 cookie 名与语义**（只记名，不记值）：
  - `UserName`：登录用户名（如 weixin_43693509）
  - `UserNick`：用户昵称
  - `AU`：认证字段
  - `UN`：用户名相关
  - `BT`：类型/令牌
  - `p_uid`：平台 UID
  - `csdn_newcert_<username>`：新认证凭证（按用户名命名）
- **登录探针**：页面有头像元素（`.avatar-img`/`.user-avatar`/`img[class*=avatar]` 命中 true），头部用户名区可读（样本 "CSDN官方博客"）；cookie 有 UserName 系列即已登录。
- **机密纪律**：cookie 值是凭据（等同临时身份证，调研教程反复强调不外泄）；只记名称/标志，不记录值——verify-notes 的 SECRET_RES 正则也禁 `cookie=...长串`。

## 界面定位

| 目标 | 定位 |
|---|---|
| 登录态判定 | cookie 含 UserName/csdn_newcert_* 或头像元素在位 |
| 用户名 | `UserName` cookie 名后缀 / 头部用户名区 |
| 会员标识 | `.article-info-box` 文本（如"墨衍会员"） |

## 会话与凭据

- 复用登录态价值：能看会员内容、关注态、互动态（12/19 篇），且不触发重新登录的风控。
- 但登录态 ≠ 免疫反爬（14/16 篇）；批量 fetch 仍可能 521。
- 凭据绝不入记忆/脚本/版本库（母 SKILL + verify-notes 纪律）。

## 交互流程（登录态判定工作流）

1. `eval` 取 cookie **名列表** + 头像元素存在性 → 判是否登录态。
2. 需要身份用户名时取 `UserName` cookie 名后缀或头部文本，只用于判断，不记录值。
3. 需登录态的读取（会员/VIP/关注态）在此会话下进行；写操作走安全闸门（12 篇）。
4. 未登录时的登录动作属客观边界（扫码/验证码 agent 不代做，见 18 篇）。

## 七件套取证

- `run-code --filename`：`page.evaluate` 取 cookie 名 + `hasAvatar`（实测 true）+ header 文本（"CSDN官方博客"）。
- 关键断言（2026-12-12）：身份 cookie 七项在位；hasAvatar=true；`uid=weixin_43693509`。

## 协同

- 风控 cookie → 16 篇；登录页/客观边界 → 18 篇；VIP → 19 篇；写操作闸门 → 12 篇。

## 复核记录

- 2026-12-12 首建：登录态身份 cookie 名清单 + 头像探针实测。

## 来源标注

- 判据：cookie 名/头像实测，工具无关；值属机密不入记。
- 命令：playwright-cli 实时帮助为准。
