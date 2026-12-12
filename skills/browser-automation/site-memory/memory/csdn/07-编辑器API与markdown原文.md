---
name: CSDN 编辑器 API 与 markdown 原文（含签名失效墓碑）
summary: bizapi 编辑器 getArticle 返回 markdowncontent 原文，但须 x-ca 签名且登录 cookie；调研的公开 key/secret 本轮复算得 401 HMAC does not match（已失效），勿照搬
tags: [CSDN, 编辑器API, markdowncontent, getArticle, x-ca, 失效墓碑]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12；全网调研（x-ca-signature 研究、csdn2md、Go 逆向教程）。

## 站点事实

- **接口**：`GET https://bizapi.csdn.net/blog-console-api/v3/editor/getArticle?id=<articleId>&model_type=`；返回 JSON，含 `data.title`/`data.content`（HTML）/`data.markdowncontent`（**markdown 原文**）——这是导出原始 markdown 的最佳来源（比抓 DOM 再转 markdown 保真）。
- **前置条件**：① 登录态 cookie（作者本人 cookie 才能取自己文章的原文）；② x-ca 签名四头（`x-ca-key`/`x-ca-nonce`/`x-ca-signature`/`x-ca-signature-headers`）。缺签名实测返回 `401 {"message":"X-Ca-Key is not exist"}`（见 13 篇）。
- **文章列表接口**（配合取 id）：`GET https://bizapi.csdn.net/blog/phoenix/console/v1/article/list?page=2&pageSize=20`（调研资料）与 `https://blog.csdn.net/community/home-api/v1/get-business-list?page=1&size=5&businessType=blog&username=<u>`（本轮实测后者在登录态下触发 521，见 10 篇）。

## 墓碑（失效断言，勿照搬）

- **调研资料给出的固定 `x-ca-key=203803574`、secret=`9znpamsyl2c7cdrr9sas0le9vbc3r6ba`、签名串 `GET\n*/*\n\n\n\nx-ca-key:…\nx-ca-nonce:…\n<path?query>`，本轮用 WebCrypto HMAC-SHA256 精确复算并请求，返回 `401 {"message":"HMAC signature does not match"}`**——说明 key/secret 或签名细节已变更，公开教程的常量**已失效**。错误原文与复算串已留证（见 13 篇）。结论：编辑器 API 目前**不可稳定复现**，除非从当前页面 JS 里现取真实 key/secret（属另一层深度逆向）。
- 替代：公开文章正文用 SSR DOM 直读（04 篇），不依赖此接口。

## 界面定位

| 目标 | 定位 |
|---|---|
| markdown 原文 | editor API `data.markdowncontent`（需签名+本人 cookie） |
| 文章 id | 详情页全局 `articleId` / 热榜 `productId` |

## 会话与凭据

- 必须作者本人登录 cookie；他人文章取 markdown 原文不应也不易成功（权限边界）。
- cookie 属机密，只记名称/标志，不记录值（见 17 篇）。

## 交互流程（取原文工作流）

1. 优先 SSR DOM 直读正文（04 篇）——多数场景足够。
2. 确需 markdown 原文：从当前编辑器页 JS 现场取真实 x-ca key/secret（不照搬公开常量），生成签名四头，带本人 cookie 请求 getArticle。
3. 若签名失败（401 HMAC does not match）：如实记墓碑，回退 SSR，不伪造原文。

## 七件套取证

- `run-code --filename` 内 WebCrypto `crypto.subtle.importKey`/`sign` 复算 HMAC（`crypto` 在 run-code 隔离上下文可用，已实测）。
- 关键断言（2026-12-12）：无签名 → 401 "X-Ca-Key is not exist"；复算签名 → 401 "HMAC signature does not match"。

## 协同

- 签名算法结构 → 13 篇；SSR 替代 → 04 篇；cookie → 17 篇。

## 复核记录

- 2026-12-12 首建并同时立墓碑：公开 key/secret 复算失败，标记失效。

## 来源标注

- 判据：接口与失效均为实测 + 调研交叉；签名细节随官方 JS 变更，须现取。
- 命令：playwright-cli 实时帮助为准。
