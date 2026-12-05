---
name: 微信读书自动阅读
summary: 微信读书需微信扫码登录；自动阅读用本地进度文件续读，按滚动、翻章、读完标记三步推进
tags: [微信读书, weread, 自动阅读, 登录, 进度]
kind: guidance
noteTypes: [guidance]
---

来源：browser-harness domain-skills；上游实测日期 2026-05-06。

## 实时复核 2026-12-04

- 首页 `https://weread.qq.com/` 公开可读，标题"微信读书"，正文含"登录"字样；但 `[class*=login]`、`[class*=qrcode]` 选择器未命中。登录检测需增加正文文本判断，不能只靠 class。
- 新书榜 `/web/category/newbook` 公开可读，标题"新书榜-微信读书"，可实时取到书名列表（实测首条为"我在电诈园区当卧底"）；该页登录相关 class 命中。
- 阅读器、翻章、读完标记、进度续读均未验证，因为当前会话未登录微信读书。

## 入口与登录

- 首页：`https://weread.qq.com/`
- 榜单：`/web/category/rising`、`/web/category/hot_search`、`/web/category/newbook`
- 书籍详情：`/web/bookDetail/{BOOK_ID}`
- 阅读器：`/web/reader/{BOOK_ID}k{CHAPTER_HASH}`，直接访问会跳到对应章节。
- 阅读功能需要微信扫码登录。上游检测方式：查找 `[class*=login]`、`[class*=Login]`、`[class*=qrcode]`、`[class*=QRCode]`；2026-12-04 实测首页这些 class 未命中但正文有“登录”，因此还需用 `document.body.innerText` 包含“登录”/“扫码”做兜底。登录后通常长期保持，除非清理浏览器数据。

## 进度状态

用本地进度文件记录：书名、作者、当前章节 URL、`reading|finished` 状态、已完成章节、最后阅读日期。规则：

- 无进度或状态为 `finished` → 从 `/web/category/newbook` 实时取当前榜首书，记录后开始读。
- 有 `reading` 书 → 恢复到保存的阅读器 URL 继续读。
- 每轮固定时长（上游示例为一分钟）后保存进度退出，下一轮再续，不无限跑。

新书榜榜首会变，必须每次实时读取，不要缓存书名。

## 阅读循环

- 每 3–5 秒随机间隔 `window.scrollBy(0, 100)`；过快滚动可能触发检测。
- 找"下一章"：在 `button`、`a`、`[role=button]`、`[class*=next]` 中按文本包含"下一章"筛选；按钮在页底，需先滚入视口再点。
- 当前章节名可从 `document.title` 按 `" - "` 切分取得。
- 读完信号：文本含"全书完"或"已读完"；随后找"标记读完"/"标记已读"并点击，把状态写为 `finished`。
- 保存完整章节 URL，因为每章 hash 不同，便于精确恢复。

**Why:** 微信读书的阅读位置由章节 URL 和本地状态共同决定，且登录必须由用户扫码；只靠页面滚动而不记录进度，下一轮无法续读。
**How to apply:** 先确认登录；无进度/已读完才选新书榜首；每轮滚动+翻章+标记读完，结束前把书名、作者、URL、章节和状态写回进度文件。

## 复核记录 2026-12-04 18:24

- 首页公开可读，正文含“登录”但登录 class 未命中；新书榜公开可读，能取到书名列表。
- 阅读器、翻章与读完标记仍未验证（未登录）。

## 复核记录 2026-12-05（回填）

- 首页 `https://weread.qq.com/` 可达，标题「微信读书」，`readyState=complete`，正文含「登录」与热搜/榜单区，cookie 名录已记名（设备类）。阅读器流程仍未验证（未扫码登录），标 unknown。结论：valid（首页公开读）、unknown（阅读流程）。
