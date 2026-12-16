---
name: 搜狗iweixin新入口
summary: 微信检索搜狗新入口www.sogou.com/iweixin?tab=weixin_vertical&query=&page=，扩展浏览器登录态+JS渲染可用（本轮正文11861字真实结果），curl仅4974字节SPA骨架；结果直链已是mp.weixin签名链接
tags: [微信, 搜狗, iweixin, weixin_vertical, SPA]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16（会话 wx），本轮新增发现。

## 站点事实

- **当前入口**：`https://www.sogou.com/iweixin?tab=weixin_vertical&query=<词>&page=<n>`——搜狗微信检索已迁到 `www.sogou.com/iweixin`（首页表单 action 实证：`form[action*="www.sogou.com/iweixin"]`，隐藏 `tab=weixin_vertical`）。
- **本轮实测（扩展浏览器登录态）**：goto 后标题「<词> - 搜狗搜索」、正文 **11861 字**、真实结果（标题/摘要/公众号名/日期齐全）。
- **curl 直取只有 4974 字节 SPA 骨架**（`<script>` 动态 base 注入），无正文——须浏览器 JS 渲染。
- 结果直链本轮已是 `http://mp.weixin.qq.com/s?src=11&timestamp=&ver=&signature=&new=1`（签名链接），不再是旧资料的 `/link` 加密跳转（09 篇）。
- URL 参数含 `sessiontime/bddn/brnd/s_from=weixin_vertical/query`。

## 界面定位

- 结果 `<a href*="mp.weixin.qq.com/s?src=11">`（本轮 wxLinkCount=199）；旧 class（.news-box/.vrwrap/h3）全 0（07 篇）。
- 搜索框表单 action www.sogou.com/iweixin。

## 会话与凭据

- cookie 本轮 `SNUID`（17 篇）；需登录态 + JS 渲染。

## 交互流程

扩展 goto iweixin（带 query/page）→ 等 JS 渲染 → evaluate 取 mp 直链 → 白名单校验 → mp 正文关。curl 不可用作主路。

## 七件套取证

扩展 goto + evaluate + base64 落盘解码；大文本不终端直打。

## 复核记录

2026-12-16：iweixin 可用（11861字）、直链 mp 签名形态、旧 CSS 全失效。valid。
