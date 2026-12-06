# browser-automation

浏览器自动化、Web 自动化测试、爬虫与逆向取证的 Agent Skill（遵循 [Agent Skills 开放标准](https://agentskills.io)）：自包含技能树，按任务形态在依赖边界内分流到子技能与文档。

安装后，AI 助手按 `SKILL.md` 的五步工作流（自动检测 → 成本分流与场景判定 → 取指引 → site-memory → 执行任务）完成从页面操作、测试生成到逆向取证的全链路。

## 安装

```bash
gh skill install kuailexiaozixin/browser-automation
```

或指定版本：

```bash
gh skill install kuailexiaozixin/browser-automation --pin v1.0.8
```

## 子技能与文档域

| 子技能 / 文档域 | 覆盖内容 |
|---|---|
| `subskills/playwright-cli/` | playwright-cli 操作基线与 references（会话、存储状态、运行代码、请求拦截、测试生成、追踪、录像等） |
| `subskills/chrome-devtools-mcp/` | 8 个专项子技能：chrome-devtools、chrome-devtools-cli、a11y-debugging、debug-optimize-lcp、memory-leak-debugging、cookie-debugging、troubleshooting、inspect-in-devtools |
| `subskills/cuawright-web/` | 一次一条 bash 驱动本地 Playwright，视觉自验证 |
| `site-memory/` | 持久记忆子系统（强制启用，Markdown 存储、索引与语义召回） |
| `references/` | 四域判据文档：浏览器自动化操作、Web自动化测试、爬虫、逆向（含各域 README 逐篇路由） |

## 工具入口

统一入口 `scripts/run.py <工具名>`（33 个工具，见 `references/toolbox.md`），物理目录按职责分在 `scripts/`（core/cdp/extract/evidence/scaffold/security/audit），调整物理结构不影响调用方。

## 本仓发布口径

本仓是技能的**虚拟发布树**：根为 `skills/browser-automation/`（gh skill 虚拟树），本地源树结构保持不动，经同步后以 `git push` + `gh skill publish` 发布，发布后以远端 tree sha 等值回查为准。

## License

MIT，见 [LICENSE](LICENSE)。
