---
name: CSDN robots 与合规边界
summary: CSDN robots.txt 明确 User-agent __usage_ai-training Disallow /（禁 AI 训练抓取）；公开读接口匿名可达但受 521/403 反爬边缘约束，取证须守合规与频率
tags: [CSDN, robots, 合规, AI训练禁令, 反爬, 频率]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12。参照 `tamnd/csdn-cli` 反爬说明、多平台调研。

## 站点事实

- `https://www.csdn.net/robots.txt` 实测 200，全文 70 字节：

```
User-agent: *

Allow: /

User-agent: __usage_ai-training
Disallow: /
```

- **合规判据**：普通 UA（`*`）全站 `Allow: /`；但存在专门的 `__usage_ai-training` UA 段被 `Disallow: /`——说明 CSDN **明确禁止以 AI 训练为目的的抓取**。做站点取证/案例编写时应以"公开浏览器可见内容、低频、人工驱动"为边界，不伪装成训练爬虫批量拉取。
- 反爬边缘（`tamnd/csdn-cli` 文档交叉印证）：CSDN 的公开读接口（hot/search/article/user/posts/comments）都是匿名 GET、无请求签名，但前置一个反爬边缘，对判定为非浏览器的调用返回 **HTTP 521** 或 **403 `cdn_cgi_bs_bot` 挑战页/HTML challenge shell**。`comments` 接口守卫最严，数据中心 IP 下常返回粘滞 403。
- 频率：调研教程普遍建议逐篇 sleep 3–4 秒；本轮真机取证对单域接口批量 fetch 时，`userList`/`userInfo`/`comments` 立即触发 521（见 10/11/14 篇），而 `hot-rank`/`search` 稳定 200——说明**不同接口的边缘评分阈值不同**。

## 界面定位

| 检查项 | 定位 | 说明 |
|---|---|---|
| robots | `GET /robots.txt` | 纯文本，逐行判 UA 段 |
| 反爬拦截 | HTTP status 521 / 403 + body 含"安全验证"/`cdn_cgi_bs_bot`/混淆 JS | 见 14/15 篇 |

## 会话与凭据

- 本轮在**用户日常浏览器登录态**下取证（cookie 见 17 篇），但这不等于可绕开合规：登录态只影响"能看到什么"，不改变"应以何种频率/目的访问"。
- 敏感操作（点赞/收藏/关注/评论提交）属安全闸门，须用户显式确认，见 12 篇。

## 交互流程（合规工作流）

1. 先读 `robots.txt`，确认 UA 段与 Disallow 范围。
2. 以"公开浏览器可见、人工驱动、低频"为取证原则；不批量伪装训练爬虫。
3. 遇 521/403 挑战页：如实记为受阻，降低频率或换时间重试，**不伪造数据、不强解反爬**（强解属绕过风控，越界）。
4. 需要登录态才能看的内容：复用用户已登录会话，只读不写；写操作走安全闸门。

## 七件套取证

- `run-code --filename` 内 `fetch('https://www.csdn.net/robots.txt')` 取全文（70 字节，直接回执即可）。
- 反爬识别：`fetch` 返回 status 521 + body 含"请进行安全验证"或 `bv(`/`jq(` 混淆函数 → 判为挑战页（见 15 篇样本）。

## 协同

- 挑战页细节 → 14（521 安全验证）、15（混淆 JS）；风控指纹 → 16 篇。
- 写操作合规 → 12 篇；登录态边界 → 17/18 篇。

## 复核记录

- 2026-12-12 首建：robots 两段 UA 实测确认；`__usage_ai-training` 禁抓是明确的合规信号。

## 来源标注

- 判据（合规边界）：robots 原文 + 调研资料，工具无关。
- 命令：七件套实时帮助为准。
