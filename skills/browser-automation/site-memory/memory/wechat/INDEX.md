---
name: 微信生态案例库导航
summary: 微信/公众号生态细节点案例库索引，23 篇正文按元宝检索/isearch页面/搜狗微信新入口/mp文章页/验证码/元数据/永久链接/反爬/合规/取证方法组织
tags: [微信, 公众号, wechat, mp.weixin, 搜狗微信, 元宝, 案例库, 索引]
kind: context
noteTypes: [context]
---

来源：browser-automation 七件套真机实测，2026-12-16（扩展通道 msedge，会话 wx），早期精炼手册内容融入本库；叠加全网调研（iTraceur/dsh-wechat-mp-search、Larrtroffen/general-chinese-data-search、BlueUncled/wechat-article-fetcher、lansine/weixin_search_skill、lxspider 搜狗微信案例）。

## 站点一句话

微信公众号是中文最大内容孤岛——不开放给通用搜索引擎，检索只有两条路：**元宝 `so.qq.com` 的 `weixin_vertical` 垂直档**（POST next-page，顶层 cards）与**搜狗微信新入口 `www.sogou.com/iweixin`**（SPA，本轮实测旧 `weixin.sogou.com/weixin` 已静默返空）。文章正文在 `mp.weixin.qq.com/s` 页，自动化浏览器会触发 `wappoc_appmsgcaptcha` 验证码跳转——**元宝/搜狗给签名链接、正文抓取是独立的第二道关**。

## 环境实况（本轮 2026-12-16）

- 元宝主路 POST next-page **可用**（200/ok:true/cards≈27）。
- 搜狗 `weixin.sogou.com/weixin` 空响应（http200 size0，受阻）；`www.sogou.com/iweixin` 扩展浏览器登录态 **可用**（正文11861字，真实结果，直链已是 mp.weixin 签名链接）。
- mp 签名链接在自动化浏览器触发 `wappoc_appmsgcaptcha`（target_url 暴露原链接），正文抓不到——需真人已过验证的会话或 HTTP 客户端。

## 文档导航（23 篇，按工作流取用）

| 主题 | 文档 | 何时读 |
|---|---|---|
| 生态总览 | [01-微信生态与检索路径](01-微信生态与检索路径.md) | 初识，判断走元宝还是搜狗 |
| 元宝主路 | [02-元宝next-page接口](02-元宝next-page接口.md) | POST 检索主接口 |
| 元宝参数 | [03-元宝参数与两枚头](03-元宝参数与两枚头.md) | weixin_vertical + x-original-uri |
| 元宝响应 | [04-元宝cards字段](04-元宝cards字段.md) | 解析命中卡片 |
| 元宝分页 | [05-元宝分页与antispider](05-元宝分页与antispider.md) | hasMore/uuid/timings |
| 搜狗新入口 | [06-搜狗iweixin新入口](06-搜狗iweixin新入口.md) | weixin.sogou.com/weixin 失效后的替代 |
| 搜狗旧入口 | [07-搜狗weixin旧入口失效墓碑](07-搜狗weixin旧入口失效墓碑.md) | 旧路径/CSS 全失效墓碑 |
| 搜狗结果 | [08-搜狗iweixin结果结构](08-搜狗iweixin结果结构.md) | SPA 结果条目 |
| 签名链接 | [09-微信签名链接形态](09-微信签名链接形态.md) | src=11/timestamp/signature |
| mp文章页 | [10-mp文章页服务端渲染](10-mp文章页服务端渲染.md) | 正文/元数据来源 |
| js_content | [11-js_content正文提取](11-js_content正文提取.md) | 正文容器与脚本干扰坑 |
| 元数据变量 | [12-元数据JS变量](12-元数据JS变量.md) | msg_title/biz/mid/idx/sn |
| 永久链接 | [13-永久链接与去重主键](13-永久链接与去重主键.md) | __biz/mid/idx/sn |
| 验证码 | [14-wappoc验证码跳转](14-wappoc验证码跳转.md) | 自动化触发/target_url |
| iPhone UA | [15-iPhone-UA直取](15-iPhone-UA直取.md) | HTTP客户端绕过浏览器验证码 |
| 老文删除 | [16-老文章删除与受限判定](16-老文章删除与受限判定.md) | 空正文/已删识别 |
| cookie | [17-cookie与登录态](17-cookie与登录态.md) | SNUID/cuid/会话 |
| 反爬限流 | [18-反爬限流与退避](18-反爬限流与退避.md) | 403/429/503/blocked |
| 链接白名单 | [19-直链白名单校验](19-直链白名单校验.md) | 只认 mp.weixin.qq.com |
| 去重 | [20-一稿多发与去重](20-一稿多发与去重.md) | 标题+日期+文号 |
| 合规 | [21-robots与合规边界](21-robots与合规边界.md) | 频率/版权/登录 |
| 取证方法 | [22-七件套取证方法](22-七件套取证方法.md) | 扩展通道/goto/base64 |
| isearch页面 | [23-元宝isearch微信文章tab](23-元宝isearch微信文章tab.md) | 元宝微信文章聚合页/curl骨架/JS完整结果 |

## 取证口径

扩展通道 `attach --extension=msedge`（避 cdp、不下载浏览器、复用已登录 Edge），绝对 URL fetch 或 goto + `run-code --filename` + base64 单行回执落盘解码；单会话串行低频。遇验证码/登录墙停手标记受阻，不绕过风控。
