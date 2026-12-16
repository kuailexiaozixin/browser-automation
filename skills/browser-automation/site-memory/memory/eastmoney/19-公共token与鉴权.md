---
name: 东方财富 公共token与鉴权
summary: 东财统一PUBLIC匿名+公共ut token——行情bd1d9ddb04089700cf9c27f6f7426281、K线/资金流/北向b2884a393a59ad64002292a3e90d46a5、appkey e9166c...；token非凭据，UA必带
tags: [东方财富, eastmoney, ut token, 鉴权, PUBLIC]
kind: reference
noteTypes: [reference]
---

来源：全网调研（eastmoney-cli API.md、OpenCLI 东财站点记忆、Vibe-Research）；本轮未逐 token 实测。

## 站点事实

- **PUBLIC + browser:false**：东财接口纯 HTTP JSON，无需登录态/浏览器模拟。
- **ut token 非全局唯一**（调研）：
  - 行情 quote.js/rank.js 用 `ut=bd1d9ddb04089700cf9c27f6f7426281`
  - K线 kline.js / 资金流 money-flow.js / 北向用 `ut=b2884a393a59ad64002292a3e90d46a5`
  - 另有 appkey `e9166c7e9cdfad3aa3fd7d93b757e9b1`（从 zixuan/build/index.js 提取）
  - 建议**照抄最相似适配器的 token**；报错/返空先换 token 试。
- `- ud1d9...` 写错形态无效，注意逐字。
- `User-Agent: Mozilla/5.0` 必带（不加偶发被拦），Referer 指 quote/data 域。
- token 是**公开固定值**（只记形态，非用户凭据）。

## 界面定位

无 DOM；请求头/参数构造环节。

## 会话与凭据

匿名PUBLIC；ut/UA 非凭据，不写用户 cookie 值。

## 交互流程

按接口类型选 ut（行情/K线分别）→ 带 UA + Referer → 取数 → 返空先换 token/查 UA。

## 七件套取证

调研汇编；本轮 datacenter 报表不带 ut 亦成功（报表接口对 ut 不敏感），push2 系列本轮不可达未逐 token 验证。

## 复核记录

2026-12-15/16：token/UA 配方依多源调研；本轮报表接口成功（UT 非必需），push2 系列未实测，标 valid（调研）。
