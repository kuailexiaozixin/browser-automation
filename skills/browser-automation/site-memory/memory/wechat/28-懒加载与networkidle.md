---
name: 懒加载与networkidle
summary: Read取全文须触发懒加载——滚动到底使图片data-src→src、视频/音频加载；等待用networkidle而非硬sleep；本轮实测data-src24处须滚动/直取
tags: [微信, 懒加载, networkidle, 滚动, data-src]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测（data-src 24处）+ 全网调研（wechat-article-for-ai networkidle、wechat-article-down SCROLL_SCRIPT）。

## 站点事实

- 微信文章**正文首屏即 SSR**（无需等正文），但**图片/媒体懒加载**——`img` 真实地址在 `data-src`，需滚动到视区才写入 `src`。
- 取全文策略：
  - 浏览器路径：加载后**反复滚动到底**触发所有懒加载（wechat-article-down 的 SCROLL_SCRIPT），再提 data-src。
  - 等待用 `networkidle`（无网络活动 500ms）而非硬编码 sleep（wechat-article-for-ai）——更稳更快。
  - 直取路径：curl 拿 SSR HTML 后直接从 `data-src` 正则提（本轮实测 24 张），无需滚动。
- 本轮实测文章 data-src 24 处、音频 mpvoice 8、视频 mpvideo 4（懒加载媒体）。

## 界面定位

- `img[data-src]`、视频 `mp-common-video`、音频 `mp-common-voice`。

## 会话与凭据

- 无需登录；滚动/等待仅影响媒体完整度。

## 交互流程

goto 文章 → networkidle → 滚动到底触发懒加载 → evaluate 提 data-src/媒体 → 落盘；或 curl SSR 直取 data-src。

## 七件套取证

run-code evaluate 返回 data-src 数组 base64；对比滚动前后数量验证懒加载生效。

## 复核记录

2026-12-16：data-src 24/音频8/视频4 实测，懒加载方案汇编。valid。
