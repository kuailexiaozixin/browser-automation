---
name: 税屋网WAF全局痕迹
summary: 放行文章页window全局见_waf_traceid与_waf_nc_width=300（阿里WAF注入），挑战页meta aliyun_waf_aa=1adb65ab...；这些是WAF状态探针，非业务数据
tags: [税屋, shui5, WAF, _waf_traceid, _waf_nc_width, aliyun_waf_aa, 全局痕迹]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15。

## 站点事实

- **放行页 window 全局**（实测 `Object.keys(window).filter(/article|content|id/i)`）：`_waf_traceid`（本轮值为空串）、`_waf_nc_width`（实测 `300`）——阿里 WAF 注入的全局痕迹，与业务内容无关；注意**无 `articleId`**（与 CSDN 不同）。
- **挑战页 meta**：`aliyun_waf_aa` content 实测 `1adb65ab2eec0824754c04a19aa316e0`（本轮固定）。
- **挑战页取数函数**：`getRenderData()` 从 `textarea#renderData` 读 JSON（16 篇）。
- 这些 WAF 痕迹可作"页面是否经 WAF 处理"的旁证，但**判放行仍以正文形态为准**（02 篇），不单看 WAF 变量。

## 界面定位

| 痕迹 | 位置 | 本轮值 |
|---|---|---|
| `_waf_traceid` | window | 空串 |
| `_waf_nc_width` | window | 300 |
| `aliyun_waf_aa` | meta | 1adb65ab...（挑战页） |
| `articleId` | window | 不存在 |

## 会话与凭据

- WAF 痕迹非凭据，可记录形态；但不据此伪造放行。

## 交互流程

WAF 痕迹用途：1) 排查"为何取不到正文"时，看 `_waf_*`/`aliyun_waf_aa` 判断 WAF 介入 → 2) 结合 renderData 判挑战态 → 3) 走放行/受阻处置（02/16 篇），不把 WAF 变量当数据。

## 七件套取证

- `eval "() => ({traceid:typeof _waf_traceid!=='undefined'?_waf_traceid:null, nc:typeof _waf_nc_width!=='undefined'?_waf_nc_width:null, aa:(document.querySelector('meta[name=aliyun_waf_aa]')||{}).content||null})"`。

## 复核记录

- 2026-12-15：_waf_nc_width=300、_waf_traceid 空、aliyun_waf_aa 值、无 articleId 均实测确认。valid。
