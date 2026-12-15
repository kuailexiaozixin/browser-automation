---
name: acw_sc__v2旧版算法（arg1→unsbox→hexXor）
summary: 旧版acw_sc__v2：隐藏textarea给arg1，String.unsbox按固定40元素置换表重排，再hexXor固定密钥3000176000856006061501533003690027800375得cookie，约60分钟有效
tags: [税屋, shui5, acw_sc__v2, unsbox, hexXor, arg1, 阿里WAF, 逆向]
kind: reference
noteTypes: [reference]
---

来源：全网调研（K哥爬虫/吾爱破解/博客园多篇 acw_sc__v2 逆向），早期 shui5 站点手册（放行约60分钟）。**本库只记录机制原理与识别特征，不提供绕过实现**——按项目纪律遇挑战页标记受阻、不伪造 cookie。

## 站点事实

- 阿里系 WAF 基础风控 cookie `acw_sc__v2`：所有阿里系站点（含税屋使用的 WAF）通用算法，有效约 60 分钟。
- **旧版生成链**（调研一致）：
  1. 首次请求返回含隐藏 `<textarea>` 的页面，内有 `arg1`（每次可变，如 `4CD777C77BD9A85B0A7911CE02E9D0D00B4D6694`）。
  2. `String.prototype.unsbox()`：用固定 40 元素置换表 `[0xf,0x23,0x1d,0x18,0x21,0x10,0x1,0x26,0xa,0x9,0x13,0x1f,0x28,0x1b,0x16,0x17,0x19,0xd,0x6,0xb,0x27,0x12,0x14,0x8,0xe,0x15,0x20,0x1a,0x2,0x1e,0x7,0x4,0x11,0x5,0x3,0x1c,0x22,0x25,0xc,0x24]` 把 arg1 按位置重排。
  3. `String.prototype.hexXor(key)`：与固定密钥 `3000176000856006061501533003690027800375` 逐字节异或（16进制两位一组）。
  4. 结果即 `acw_sc__v2` cookie 值，由 `reload()` 设置后刷新页面（setCookie max-age=3600）。
- 识别：页面含 `reload(x)`/`setCookie("acw_sc__v2",x)` 函数调用、`arg1` 变量。
- **处置纪律**：本项目不逆向伪造该 cookie，遇挑战页等浏览器自然放行窗口（18 篇）。

## 界面定位

- 隐藏 textarea（含 arg1）、`getRenderData()` 函数（新版亦见）。

## 会话与凭据

- acw_sc__v2 为风控 cookie，只记名称/时效，值不入记忆。

## 交互流程

遇旧版挑战处置：1) 识别 arg1/unsbox/hexXor 结构 → 2) **不伪造**，改由已放行浏览器导航或等窗口 → 3) 记录受阻与识别特征，不写绕过代码。

## 七件套取证

- 识别用 `eval "() => ({hasArg1:/arg1/.test(document.body.innerHTML), ta:[...document.querySelectorAll('textarea')].map(t=>t.id)})"`。

## 复核记录

- 2026-12-15：算法原理来自调研（多篇交叉印证），非本轮实测生成；本轮实测见的是新版 renderData 挑战（16 篇）。标 reference（机制）。
