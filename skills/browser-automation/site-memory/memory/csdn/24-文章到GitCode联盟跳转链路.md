---
name: CSDN 文章到 GitCode 的联盟跳转链路
summary: CSDN 文章正文"免费下载链接"是 link.gitcode.com/i/<hash> 短链，302 跳到带 utm_source/from_id/from_link 的 gitcode 镜像 URL；from_id=文章ID、from_link=短链hash，登录态加 isLogin=1
tags: [CSDN, GitCode, 联盟跳转, 短链, utm, from_id, from_link, link.gitcode.com]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12（登录态 Edge）。样本：CSDN 文章 `gitblog_00353/article/details/157830452`（标题「FastHTML-Example 安全最佳实践：防止 XSS 与 CSRF 攻击的完整方案」）→ 正文"免费下载链接" → `link.gitcode.com` 短链 → GitCode 镜像 `gh_mirrors/fa/fasthtml-example`。另见根目录 `gitcode-mirror-reference.md`。

## 站点事实

- CSDN 技术文章（尤其带"免费下载/源码下载"引导的）正文里嵌 `https://link.gitcode.com/i/<hash>` 短链，锚文本形如「【免费下载链接】fasthtml-example ...」。本样本文章共有 31 个 `<a>` 链接，其中多条指向 `link.gitcode.com`（hash `eec8bc2610a8eadad5fbbdaf0873a1e0`、`6b77932bc5022ff911f21ec932f6d592`、`3d86c72a2a9cc9fbf15709c7da3a1cd0` 等）。
- 短链带参数 `?uuid_tt_dd=<长ID>&isLogin=1&from_id=<文章ID>`：`from_id=157830452` 就是来源文章 ID，`isLogin=1` 由登录态注入，`uuid_tt_dd` 是投放/追踪 ID。
- **短链 302 实测**：`page.request.get('https://link.gitcode.com/i/eec8bc2610a8eadad5fbbdaf0873a1e0?isLogin=1&from_id=157830452', {maxRedirects:0})` → `status 302`、`Location: https://gitcode.com/gh_mirrors/fa/fasthtml-example/?utm_source=gitcode_aigc_v1_t0&index=top&type=card&&isLogin=1&from_id=157830452&from_link=eec8bc2610a8eadad5fbbdaf0873a1e0`。
- **链路字段对应关系**（本轮坐实）：
  - 用户给的 GitCode URL 参数 `from_id=157830452` = CSDN 文章 ID；
  - `from_link=eec8bc2610a8eadad5fbbdaf0873a1e0` = 短链 hash；
  - `uuid_tt_dd=10_37518642490-1797046604667-404932` 在文章短链与最终 URL 中一致（追踪 ID 透传）；
  - `utm_source=gitcode_aigc_v1_t0`、`index=top`、`type=card` 是落地页的投放位标记。
- 这是 CSDN → GitCode(AtomGit) 的**联盟/导流链路**：文章侧用短链追踪点击，落地侧用 utm 标记投放位；两个链接本质是"同一推广活动的一头一尾"。
- 落地镜像页品牌为 AtomGit，声明"实时同步 GitHub 仓库、仅国内加速"，原仓库 `github.com/AnswerDotAI/fasthtml-example`。

## 界面定位

| 环节 | 语义定位 | 取值方式 | 作用域/count | 回退 |
|---|---|---|---|---|
| 文章正文短链 | 锚文本「【免费下载链接】...」 | `#content_views a` / `#article_content a` 过滤 `link.gitcode.com` | 主文档，本样本多条 | 遍历所有 `<a>` 找 hash |
| 短链 hash | URL 路径末段 | `href.match(/link\.gitcode\.com\/i\/([a-f0-9]+)/)[1]` | — | 从 `from_link` 反推 |
| 最终落地 URL | 302 Location 头 | `page.request.get(short,{maxRedirects:0}).headers()['location']` | HTTP 层 | 真 goto 后读 `location.href` |
| 文章 ID | URL 路径 | `location.pathname.match(/details\/(\d+)/)[1]` | 主文档 | 全局 `articleId` |

## 会话与凭据

- 短链 `isLogin=1` 由登录态注入：本轮扩展连用户日常已登录 Edge，文章页 `UserName`/`AU` cookie 在位（只记名不记值）；访客态短链仍可 302，只是不带 `isLogin=1`。
- 只记 cookie 名、追踪 ID 形态，不记任何真实凭据值。

## 交互流程（链路还原工作流）

1. 打开 CSDN 文章，等 SSR 正文（`h1.title-article` + `#content_views` 出现）。
2. 从正文 `<a>` 里过滤 `link.gitcode.com/i/<hash>`，记录 hash 与 `uuid_tt_dd`/`from_id` 参数。
3. 用 `page.request.get(短链, {maxRedirects:0})` 读 302 `Location`，得到最终 GitCode URL。
4. 对照 `from_id`（=文章ID）、`from_link`（=短链hash）、`uuid_tt_dd`（透传追踪 ID）三者一致性，确认链路同源。
5. 如需看落地页内容，`goto` 最终 URL（用 `domcontentloaded`，见 gitcode 篇的异步加载要点）。

## 七件套取证

- 连通：`playwright-cli -s=csdn2 attach --extension=msedge --no-tab-group --config=<edge.json>`（避 cdp、复用已登录 Edge、Edge 路径 config 见 gitcode 篇）。
- 取数：`run-code --filename` 内 `page.evaluate` 读文章 `<a>` 列表 + 全局 `articleId`；`page.request.get(...,{maxRedirects:0})` 读短链 302。
- 关键断言（2026-12-12）：文章 `articleId=157830452`、标题/正文 SSR（`contentViews.textLen=5082`）、`tags=[]`（本篇无标签，与有标签文章不同）、31 个链接含多条 `link.gitcode.com` 短链、短链 302 到带 `from_id/from_link/uuid_tt_dd` 的镜像 URL、登录态 `UserName`/`AU` 在位、风控 `bc_bot_*` 五件套在位。
- 载荷回执一律 base64 单行防截断。

## 复核记录

- 2026-12-12 首测：完整还原"文章→短链→镜像落地"链路，字段对应一致，valid。

## 来源标注

- 判据：DOM 链接 + HTTP 302 响应头实测；联盟/导流定性为基于参数对应关系的合理推断，非官方声明。
