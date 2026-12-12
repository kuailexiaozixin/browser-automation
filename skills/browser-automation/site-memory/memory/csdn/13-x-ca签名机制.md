---
name: CSDN x-ca 签名机制（阿里云网关风格）
summary: bizapi 用 x-ca-key/nonce/signature/signature-headers 四头做 HMAC-SHA256 签名；stringToSign=方法\nAccept\n\nContent-Type\n\n头\n路径；本轮复算 401 HMAC does not match——公开 key/secret 已失效
tags: [CSDN, x-ca, HMAC-SHA256, 签名, bizapi, 逆向, 失效墓碑]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12（WebCrypto 复算 HMAC）；全网调研（x-ca-signature 研究、csdn2md、Go 逆向教程、acedatacloud 连接器）。

## 站点事实

- **四头**（实测无签名请求触发 401 揭示）：
  - `x-ca-key`：API key（调研旧值 `203803574`）
  - `x-ca-nonce`：每次请求新生成的 UUID
  - `x-ca-signature`：HMAC-SHA256 签名的 base64
  - `x-ca-signature-headers`：参与签名的头名（调研固定 `x-ca-key,x-ca-nonce`）
- **stringToSign 结构**（调研 + 本轮复算串，实测串如下）：

```
GET\n*/*\n\n\n\nx-ca-key:203803574\nx-ca-nonce:<uuid>\n/blog-console-api/v3/editor/getArticle?id=<id>&model_type=
```

  即：`<方法>\n<Accept>\n<Content-MD5空>\n<Content-Type>\n<Date空>\n<x-ca-key行>\n<x-ca-nonce行>\n<path?query>`。**注意**：调研 csdn2md 版本在 Content-Type 位置放 `application/json;charset=UTF-8`（有值），本轮复算用空（与另一教程一致）——不同接口/版本 content-type 位置不同，这是失败原因之一。
- 算法：`base64(hmac_sha256(stringToSign, appSecret))`。调研 secret 旧值 `9znpamsyl2c7cdrr9sas0le9vbc3r6ba`。
- 网关风格：阿里云 API Gateway 的 x-ca 签名（acedatacloud 连接器也这么标注）。

## 墓碑（本轮实测失效）

- 用 WebCrypto `crypto.subtle.importKey('raw', enc(secret), {name:'HMAC',hash:'SHA-256'})` + `sign` 精确复算，带四头请求 `bizapi.csdn.net/blog-console-api/v3/editor/getArticle?id=172163178&model_type=`，返回 **401 `{"message":"HMAC signature does not match"}`**。
- 无签名时返回 **401 `{"message":"X-Ca-Key is not exist"}`**（两次错误原文均为实测）。
- **结论**：公开教程的固定 key/secret 与签名串模板**已过期**，不可照搬。要用编辑器 API 必须从当前页面 JS 现场定位真实 key/secret 与签名函数（深入 JS 逆向，且属持续对抗）。公开文章读取用 SSR DOM（04 篇），不依赖签名。

## 界面定位

| 项 | 定位 |
|---|---|
| 签名头 | fetch headers 四头 |
| 真实 key/secret | 页面 JS 中搜寻固定值（本轮未取，留作深度逆向） |
| 复算 | `crypto.subtle`（run-code 隔离上下文可用，已实测） |

## 会话与凭据

- 签名 + 本人 cookie 双条件；cookie 不记值（17 篇）。

## 交互流程（签名逆向工作流）

1. 确认目标是否 bizapi（01 篇）——是则要签名。
2. 从**当前页面 JS** 现场取 x-ca-key/secret（搜常量、下断点追 nonce/signature 生成函数），不照搬公开值。
3. 按当前 JS 的 stringToSign 顺序拼串（Content-Type/Date 位置因版本而异，务必以现场 JS 为准）。
4. WebCrypto 复算 → 请求 → 校验 code；401 HMAC mismatch 说明串或密钥不对，回到第 2 步。
5. 失败即立墓碑、回退 SSR，不伪造数据。

## 七件套取证

- `run-code --filename`：`crypto.randomUUID()`、`crypto.subtle.sign` 全可用（实测）；结果 base64 回执。
- 关键断言（2026-12-12）：无签名→"X-Ca-Key is not exist"；复算→"HMAC signature does not match"。

## 协同

- 编辑器 API → 07 篇；域名分流 → 01 篇；SSR 替代 → 04 篇；反爬边缘 → 14 篇。

## 复核记录

- 2026-12-12 首建并立墓碑：公开 key/secret 复算失败，签名串两处版本差异已记录。

## 来源标注

- 判据：错误原文实测；算法结构调研交叉，细节随官方 JS 变更。
- 命令：playwright-cli 实时帮助为准。
