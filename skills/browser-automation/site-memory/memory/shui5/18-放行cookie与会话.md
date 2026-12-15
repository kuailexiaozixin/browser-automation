---
name: 税屋网放行cookie与会话纪律
summary: 放行态cookie实测3个（acw_sc__v2/ssxmod_itna/ssxmod_itna2），acw约60分钟有效；复用已放行浏览器导航、不伪造cookie、失效等窗口不循环刷新
tags: [税屋, shui5, acw_sc__v2, ssxmod, cookie, 会话, 放行]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；早期 shui5 站点手册。

## 站点事实

- **放行态 cookie 实测名单（本轮，首页）**：`acw_sc__v2`、`ssxmod_itna`、`ssxmod_itna2`。
  - 早期记录还含 `bdshare_ty`（共享组件），本轮未出现（可能未触发/过期）——以实测为准。
  - `acw_sc__v2`：WAF 放行关键，绑定 www.shui5.cn，非 HttpOnly，有效约 60 分钟（早期实测+调研）。
  - `ssxmod_itna`/`ssxmod_itna2`：`.shui5.cn` 域，站点统计类 cookie。
- **获取方式**：浏览器自然访问领放行 cookie（挑战页 JS 自动 setCookie + reload）；本项目不伪造、不手工构造（15/17 篇纪律）。
- **失效症状**：首页/文章同回挑战页（renderData，16 篇）；此时等放行窗口，不循环刷新（循环刷新可能加重风控）。
- 复用策略：用扩展通道 `attach --extension=msedge` 连用户日常浏览器，通常已放行，省去等窗口。

## 界面定位

- cookie 探针：`page.context().cookies()` 或 `document.cookie.split(';')`（只取名字）。

## 会话与凭据

- 只记 cookie **名**，值禁入记忆（凭据纪律）；acw_sc__v2 值每次放行不同，不写死。

## 交互流程

放行会话工作流：1) attach 已登录/已放行浏览器 → 2) goto 首页验放行（02 篇）→ 3) 放行则整轮复用同一会话导航 → 4) 中途见挑战页=放行失效，等窗口或结束，不伪造 → 5) 收尾 detach --close-tabs + postflight。

## 七件套取证

- cookie 名：`eval "() => document.cookie.split(';').map(x=>x.trim().split('=')[0])"`（只回执名字数组，不含值）。

## 复核记录

- 2026-12-15：放行态仅 3 cookie（无 bdshare_ty），acw 约 60 分钟，复用浏览器放行均实测/沿袭确认。valid。
