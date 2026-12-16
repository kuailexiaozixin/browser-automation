---
name: 搜狗weixin旧入口失效墓碑
summary: 旧路径weixin.sogou.com/weixin?type=2&query=本轮curl返回http200但size0(静默空响应)、扩展浏览器body全空；旧CSS选择器.news-box/.txt-box/h3在iweixin新页全0——旧入口与旧选择器一并失效
tags: [微信, 搜狗, weixin旧入口, 失效, 墓碑]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16；按 site-memory 失败处置纪律留墓碑。

## 站点事实

- 旧检索路径 `https://weixin.sogou.com/weixin?type=2&query=<词>&page=1`：本轮 curl 返回 **http=200 但 size=0**（静默空响应），扩展浏览器 goto 后 `document.body.innerText` 长度 0、title 空、readyState=complete。
- 旧资料 CSS 选择器（`.news-box`/`.news-list li`/`.txt-box h3 a`/`.vrwrap`/`.result`/`h3`）在新 iweixin 页计数全 **0**——选择器随站点改版全失效。
- 判定：不是网络层阻断（curl 通），是端点本身返回空 + 页面结构改版。

## 界面定位

- 旧入口无有效 DOM；改走 www.sogou.com/iweixin（06 篇）。

## 会话与凭据

- 与凭据无关（匿名/登录均空）。

## 交互流程

遇旧路径空响应 → 不反复重试 → 切 iweixin 新入口（06 篇）；旧 CSS 选择器不再用，改 `<a href*="mp.weixin.qq.com/s?src=11">`。

## 七件套取证

curl（http/size）确认空响应 + 扩展 eval（body 长度）双验证。

## 复核记录

2026-12-16：旧路径 size0、body 空、旧 CSS 全 0。墓碑，valid。

**Why:** 旧资料/旧脚本还在用 weixin.sogou.com/weixin，本轮证伪。
**How to apply:** 新会话直接用 iweixin，不碰旧路径。
