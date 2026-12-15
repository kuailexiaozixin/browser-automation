---
name: 税屋网robots与合规边界
summary: 税屋robots.txt本轮fetch同回WAF挑战页（未取到真实规则）；合规上尊重WAF放行机制、不伪造cookie不绕验证、串行低频、内容仅供学习研究
tags: [税屋, shui5, robots, 合规, 频率, 版权]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（站点内容定位）。

## 站点事实

- **robots.txt 实测**：`fetch('https://www.shui5.cn/robots.txt')` 本轮返回 WAF 挑战页（renderData，见 16/20 篇），**未取到真实 robots 规则**——在放行态用 goto 导航 `/robots.txt` 亦被 WAF 介入（本站把非常规路径也纳入挑战）。故本库**不臆测 robots 内容**，标 unknown。
- 合规边界（项目纪律）：
  - **不绕过风控**：遇 acw_sc__v2 挑战页不伪造 cookie、不逆向生成、不反复刷新撞放行；等浏览器自然窗口或走站外线索（14 篇）。
  - **不碰敏感操作**：本站以阅读为主，无登录写操作；如需登录（问答互动）须用户确认。
  - **串行低频**：栏目/文章逐条 goto，控制频率（避免并发轰炸触发更严风控）。
  - **用途合规**：法规文本有版权，抓取内容仅供学习研究/内部检索，不商用转载；涉税事项以官方最新文件为准（调研站点亦自述"具体涉税事项以官方文件及主管税务机关口径为准"）。

## 界面定位

- robots 路径 `/robots.txt`；挑战响应见 renderData。

## 会话与凭据

- 不伪造放行 cookie（18 篇）；只记 cookie 名。

## 交互流程

合规取证工作流：1) 先 goto 验放行 → 2) 放行则串行低频取数 → 3) 遇挑战等窗口/站外线索，不绕 → 4) robots 取不到即标 unknown，不臆测 → 5) 结果注明来源与"以官方为准"。

## 七件套取证

- robots 尝试：`goto /robots.txt` 后 eval body head；见挑战即记 unknown（落盘解码）。

## 复核记录

- 2026-12-15：robots.txt 本轮取到挑战页（真实规则未取到，标 unknown）；合规边界沿用项目纪律。valid（受阻记录）。
