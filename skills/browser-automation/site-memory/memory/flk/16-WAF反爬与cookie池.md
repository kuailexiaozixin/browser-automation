---
name: flk WAF反爬与cookie池
summary: flk批量突发下载触发网宿WAF(wzws)JS挑战、间歇超时；调研靠真实浏览器采cookie池+自适应退避；本轮检索/详情/单次下载匿名无挑战，突发场景标受限
tags: [flk, npc, WAF, wzws, cookie池, 反爬, 退避]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测（本轮无挑战）+ 全网调研（china-law-obtain wzws cookie 池、nigo-skills 下载超时）。**仅记录识别与合规处置，不提供绕过实现。**

## 站点事实

- 本轮实测：检索/详情/单次下载匿名 `fetch` 均 200，**无挑战、无验证码**；cookie 空、localStorage 空。
- 调研（china-law-obtain）：**突发下载**触发网宿 WAF（`wzws` 相关）JS 挑战，其 `flk_cookie.py` 用真实浏览器采 cookie 池、下载器轮换 + 自适应退避。
- 调研（nigo-skills）：批量下载有间歇性超时（`The read operation timed out`），系 flk 反爬触发；建议 delay 0.5-1 秒、超时条目断点续跑。
- **合规处置**（项目纪律）：低频、发现挑战/超时即停手标记受阻，不用脚本伪造 WAF cookie 绕过；确需大批量走官方渠道或接受受限。

## 界面定位

- 挑战页形态未在本轮复现（单次操作未触发）；如遇 JS 挑战页（非 JSON 响应）即判受阻。

## 会话与凭据

- 检索无需凭据；突发下载可能需浏览器原生 cookie（客观边界，不伪造）。

## 交互流程

1. 单次/低频取数（本轮可行）。
2. 批量下载：delay 0.5-1s + 断点续跑（调研经验）。
3. 遇挑战/超时：标记受阻停手，不硬闯。

## 七件套取证

- 本轮 base64 落盘；批量态断言来自调研（非本轮实测，明确标注）。

## 复核记录

- 2026-12-15：单次匿名全通、无挑战；批量反爬为调研知识。valid（分层记录）。
