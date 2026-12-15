---
name: 税屋网WAF无限debugger与反格式化
summary: 调研：acw_sc__v2新版混淆含无限debugger（Function动态构造"debugger;return s['charCodeAt'](0)"）与反格式化暗桩（检测函数toString索引）；本项目遇挑战即停手标记，不逆向绕过
tags: [税屋, shui5, acw_sc__v2, 无限debugger, 反格式化, 混淆, 逆向]
kind: reference
noteTypes: [reference]
---

来源：全网调研（K哥爬虫/吾爱破解/博客园 acw_sc__v2 逆向），非本轮实测生成。**仅记录识别特征与处置纪律，不提供绕过步骤**。

## 站点事实

- 调研的混淆反调试机制（识别用）：
  - **无限 debugger**：动态构造 Function 注入 `debugger`——形如 `Function('s','i', Math.random()+z+"; debugger;return s['charCodeAt'](0);")`，通过 `Math.random.constructor` 绕过 Function 关键字检测；开发者工具打开即反复断下。
  - **反格式化暗桩**：检测关键函数 `toString()` 的索引/正则（如 `b.toString().indexOf("debugger")`、`/\{[\s\S]*[\/\*]{2}[\s\S]*\}/gm`），格式化代码后索引错位→结果错误/死循环（调研：浏览器中函数 toString 是压缩一行，本地格式化后偏移量对不上）。
  - **环境检测**：Error 堆栈指纹、navigator.webdriver、node 环境检测，影响随机因子/参数值。
  - **新版算法**：自定义 LCG 替换 Math.random（可预测伪随机）+ 魔改 fill 打乱数组 + 类 Fisher-Yates 洗牌 + 拼接转小写。
- **本项目处置纪律**：遇挑战页/无限 debugger，**不绕过、不伪造 cookie**——等浏览器自然放行窗口或走搜狗线索（14 篇）；本库记录机制仅为识别"这是风控挑战"而非"如何破解"。

## 界面定位

- 挑战页 JS 特征词：`debugger`、`charCodeAt`、`Math.random.constructor`、`getRenderData`、`arg1`。

## 会话与凭据

- 不打印/不留存 arg1/cookie 值；只记机制形态。

## 交互流程

遇反调试处置：1) 识别挑战页（16 篇）→ 2) 见无限 debugger/反格式化特征 → 3) **停手**，不在自动化里硬刚混淆 → 4) 标记受阻 + 记录形态 → 5) 等自然放行或站外线索回核。

## 七件套取证

- 本轮未进入逆向调试（只用放行态 goto 取数据）；识别挑战用 renderData/aliyun_waf_aa 判定即可，无需碰 debugger。

## 复核记录

- 2026-12-15：机制来自调研交叉印证，标 reference（识别知识）；本轮实测未触发需调试的场景（放行态 goto 顺利）。
