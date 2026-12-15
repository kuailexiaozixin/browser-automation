---
name: acw_sc__v2新版挑战（renderData）
summary: 新版WAF挑战页：meta aliyun_waf_aa + 隐藏textarea#renderData内JSON{"l1":"var arg1='...'","l2":"GET|POST"}，arg1每次不同、l2反映原请求方法；本轮批量fetch全部同回此页
tags: [税屋, shui5, acw_sc__v2, renderData, aliyun_waf_aa, 新版WAF, arg1]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；新版算法调研（K哥爬虫/吾爱破解2025-2026）。

## 站点事实

- **本轮实测的新版挑战页**（批量 fetch 时全部同回，HTTP 200、content-type text/html; charset=utf-8、长度约 23682 字节）：

```
<textarea id="renderData" style="display:none">
  {"l1":"var arg1='5c0cdbd0...'","l2":"GET"}
</textarea>
<!doctype html><html><head><meta charset="utf-8">
<meta name="aliyun_waf_aa" content="1adb65ab2eec0824754c04a19aa316e0">
<script>function getRenderData(){return document.getElementById("renderData").innerHTML}...
```

- **关键字段**：`renderData` textarea 内 JSON：`l1` 是 JS 代码串（`var arg1='<32位hex>';`，每次请求 arg1 不同）；`l2` 是原请求方法（GET/POST，实测 POST 搜索请求回 l2=POST）。
- `aliyun_waf_aa` meta 值本轮固定（`1adb65ab...`），`getRenderData()` 函数从 textarea 取数据。
- **触发条件实测**：放行态下，页面内 `fetch` 同一个站点的 robots.txt/搜索/标签/栏目/不存在路径，**全部同回挑战页**（arg1 各异、l2 对应方法）——说明放行 cookie 不授权同页 XHR 首次请求（20 篇细化）。而页面 `goto` 导航可读（02 篇）。
- 新版算法调研：arg1 经魔改 LCG 伪随机 + fill 打乱 + Fisher-Yates 洗牌 + 拼接转小写生成 acw_sc__v2；含无限 debugger 与反格式化暗桩（17 篇）。

## 界面定位

| 元素 | 形态 | 说明 |
|---|---|---|
| 挑战数据 | `textarea#renderData` | JSON l1/l2 |
| WAF标记 | `meta[aliyun_waf_aa]` | 阿里云 WAF |
| 取数函数 | `getRenderData()` | 从 textarea 读 |

## 会话与凭据

- 挑战态即未放行该 XHR；处置走页面导航或等窗口，不伪造 cookie。arg1/l2 值不入记忆（风控数据）。

## 交互流程

新版挑战识别工作流：1) fetch/导航后取 body head → 2) 若见 `renderData`+`aliyun_waf_aa` → 判挑战 → 3) 区分场景：goto 导航遇挑战=放行过期（等窗口）；fetch 遇挑战=XHR 未授权（改导航）→ 4) 记录形态原文，不绕过。

## 七件套取证

- 识别 eval：`() => ({render:!!document.querySelector('textarea#renderData'), aa:(document.querySelector('meta[name=aliyun_waf_aa]')||{}).content, l1:document.querySelector('#renderData')?.value})`（落盘解码，值不长期留存）。

## 复核记录

- 2026-12-15：新版挑战结构（renderData/aliyun_waf_aa/getRenderData）、批量 fetch 全触发、arg1/l2 形态均实测确认——**修正早期"旧版arg1+hexXor"为"新版renderData"现值**。valid。
