---
name: 公众号Read读取总览
summary: 公众号Read分四层——单篇正文(公开HTML本地可读)/元数据(JS变量)/历史列表(profile_ext,需登录密钥)/互动数据(getappmsgext,需客户端密钥)；检索(Search)与读取(Read)是两阶段，各有独立入口
tags: [微信, 公众号, Read, 读取, 两阶段]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-16；全网调研（wechat-article-reader、wechat-article-for-ai、wechat_spider 原理扫盲帖、Masako 采集实战）。

> 本库前 23 篇以 **Search（检索）** 为主；24 篇起系统补充 **Read（读取）** 维度。两阶段独立：Search 拿链接，Read 取内容。

## 站点事实

- 公众号数据按**所需凭据**分四层（Read 能力边界）：
  - **L1 单篇正文/元数据**：公开 HTML，本地网络 + 浏览器 UA 可读（25 篇）；无需登录。
  - **L2 图片/音视频**：正文媒体，图片禁带外站 Referer（26 篇），视频需浏览器会话签名（29 篇）。
  - **L3 批量/合集**：URL 列表或合集接口（33 篇）；无需登录但受频率限制。
  - **L4 历史列表/互动数据**：`profile_ext`（31 篇）/`getappmsgext`（32 篇），需 `key`/`pass_ticket`/`appmsg_token` 客户端密钥（等价装证书）——**本库不实现、不绕过**，仅记录机制与替代。
- Search 与 Read 解耦：元宝/搜狗检索（01-23）只给链接，链接可能是临时签名链接（09 篇、30 篇 expired），Read 时优先换永久 `/s/` 短链或长链 `__biz&mid&idx&sn`。

## 界面定位

- 成功页：`id="js_content"` + `var msg_title` 在位。
- 验证页：「环境异常/完成验证」文案（25 篇）。

## 会话与凭据

- L1-L3 匿名 + 本机网络；L4 需客户端密钥（本库不做）。

## 交互流程

Read 主线：拿链接 → 判永久/临时 → 本地 GET（25）→ 解析元数据（12 篇）与正文（11/27 篇）→ 媒体本地化（26/28/29 篇）→ 失败按语义记录（30 篇）→ 批量走合集/列表（33 篇）。L4 需求走替代路径。

## 七件套取证

本地 curl 落盘 + base64 解码（避终端打印大 HTML）；扩展通道 goto 用于需 JS/会话的场景；全程避 cdp、复用已登录 Edge。

## 复核记录

2026-12-16：Read 四层能力边界梳理 + 本地读取实测，valid。

**Why:** 四层按凭据分级，避免在 L4（需装证书）上徒劳或越界。
**How to apply:** 先判目标属哪层；L1-L3 放手做，L4 记录机制并走替代。
