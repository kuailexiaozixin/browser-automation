# 安全治理（governance 子域索引）

| 文档 | 何时读 |
|---|---|
| [agent-safety.md](agent-safety.md) | 涉及不可信数据、盲重放、决策事实保护、ref 时效、敏感操作确认、决策四态与一次性令牌时 |
| [browser-lifecycle-discipline.md](browser-lifecycle-discipline.md) | 浏览器生命周期：复用现有/保持打开/绝不误关/不重启；扩展模式优先、CDP 兜底 ws://、detach 而非 close |
| [extension-connection.md](extension-connection.md) | 要用官方自动化扩展复用真实登录态时：detect 识别→attach 连接（本地中继）→eval/state-save/tab-list 调用 |
| [extension-inventory.md](extension-inventory.md) | 要知道浏览器装了"各种扩展"各自能否识别/连接/调用时：本地目录枚举 + 权限判可连性 + 扩展内部层/浏览器级 CDP 的调用边界 |

## 来源标注

- 来源 = 本文件是域导航索引，列出域内篇目与路由；篇目内容判据见各篇自身「来源标注」节。
