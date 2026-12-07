# browser-automation

用于**浏览器自动化操作、Web 自动化测试、爬虫和网页逆向**的 Agent Skill（遵循 [Agent Skills 开放标准](https://agentskills.io)）。自包含技能树，按任务形态在依赖边界内分流到子技能与文档，AI 助手安装后即可按 `SKILL.md` 的五步工作流完成从页面操作、测试生成到逆向取证的全链路。

## 核心功能

- **浏览器自动化操作**：复用用户日常浏览器（Edge/Chrome）登录态做页面操作、表单填写、截图取证、请求拦截、网络与控制台取证；优先经浏览器扩展通道附加运行中的浏览器，替代扩展/CDP 不可用时自动降级。
- **Web 自动化测试**：Playwright Test runner 全用法（fixture/POM/参数化/分片/trace/报告），官方三 Agents（planner/generator/healer）生成与维护测试套件的初始化与工具面，页面状态检索、失败诊断与产物管理。
- **爬虫**：静态列表翻页、接口分页游标、懒加载与无限滚动、字段提取与校验、限频纪律；接口直达优先、DOM 计数兜底。
- **网页逆向**：加密参数调用链还原、加密数据提取、签名链路分析、localStorage/会话指纹取证、风险墙（验证码/登录墙/设备指纹）判定与分诊。
- **站点记忆（site-memory）**：把每个站点的可复跑事实（接口/定位器/会话/流程/取证）沉淀为带质量闸口的 Markdown 案例，跨会话语义召回，失败案例留失效记录避免重复试错。

## 技能组成

```
browser-automation/
├── SKILL.md                      # 主入口：五步工作流（检测→成本分流→取指引→site-memory→执行）
│                                 #   硬纪律：浏览器生命周期、单会话长连、Post-Flight 终检
├── subskills/
│   ├── playwright-cli/           # playwright-cli 操作基线（attach/会话/运行代码/请求拦截/测试生成/追踪）
│   ├── chrome-devtools-mcp/      # DevTools 专项：a11y 调试、LCP 优化、内存泄漏、cookie 调试等
│   ├── cuawright-web/            # 一次一条 bash 驱动本地 Playwright，视觉自验证
│   └── site-memory/              # 站点记忆子系统（六节信息清单、SOP、质量闸口脚本）
├── references/                   # 四域判据文档（各域 README 逐篇路由，何时读哪篇）
│   ├── 浏览器自动化操作/          # 会话礼仪、生命周期治理、交互手册
│   ├── Web自动化测试/            # runner（Test runner/Agents）、core、runtime、quality、evidence、infrastructure
│   ├── 爬虫/                     # 采集、翻页、提取、存储
│   ├── 逆向/                     # 加密流还原、hook、取证
│   └── toolbox.md                # 跨域工具箱总索引 + 附录（工具实测面与坑）
├── scripts/                      # 统一入口 run.py <工具名>，按职责分域：
│   ├── core/                     # 检测（七件套/扩展/Agents 就绪度）、凭据、扩展安装器
│   ├── cdp/                      # CDP/扩展通道：Post-Flight 标签终检清理脚本等
│   ├── extract/ evidence/        # 提取与取证打包
│   ├── scaffold/ security/       # 脚手架与安全
│   └── audit/                    # self-check 全量自检（安装后跑一遍即知环境是否就绪）
└── site-memory/memory/           # 站点案例库（示例：BOSS直聘/雪球/力扣/东方财富/政务站点等，含失效案例墓碑）
```

**七件套依赖边界**：Playwright、playwright-cli、playwright-mcp、Playwright Test runner、ChromeDevTools、chrome-devtools-mcp，外加 Python / Node.js 两个运行时。技能的所有工具面都在此边界内，不引入外部抓取框架。

## 安装

### 1. 安装技能

```bash
gh skill install kuailexiaozixin/browser-automation
```

或指定版本：

```bash
gh skill install kuailexiaozixin/browser-automation --pin v1.0.8
```

### 2. 环境前置

- **Node.js**（含 npm）：扩展通道与 DevTools MCP 运行时。
- **Python 3.13+**：`scripts/run.py` 统一工具入口与自检脚本。
- **Edge/Chrome 浏览器**：本机已装的日常浏览器即可，技能**不会下载或安装新浏览器**。

### 3. 首次自检

```bash
python scripts/run.py detect          # 七件套/扩展通道/Agents 就绪度全量检测
python scripts/audit/self-check.py    # 全量自检（构建链、工具箱、文档域、站点记忆）
```

检测输出 `route`（extension 为优）与各组件版本；浏览器扩展未安装时，`install-extension` 子命令会自动构建并注册（商店装不了时走本地构建，产物在 `playwright-extension/dist/`；纯构建期依赖按需拉取，运行时只加载 dist）。

### 4. 开始使用

让 AI 助手直接读 `SKILL.md` 即可；典型指令如：

- 「用这个技能帮我抓取某站列表」→ 走五步主线，接口直达优先；
- 「给这个页面生成 Playwright 测试」→ Web自动化测试域，Test runner 或 Agents 路径分流；
- 「这个接口的签名怎么生成的」→ 逆向域，加密流还原手册。

## 行为纪律（要点）

- 复用现有浏览器、保持打开、断开用 detach；禁止为每轮任务新建连接（单会话长连）。
- 任务结束必须跑 Post-Flight 终检脚本清点自动化遗留页签与标签组，`groups=0, junkLeft=0` 才算收尾。
- 不代登录、不绕验证码；遇登录墙如实标记受阻，请用户本人处理。
- 站点案例写入须经质量闸口（`site-memory/scripts/verify-notes.mjs`）；失效内容留墓碑行，不虚构。

## 本仓发布口径

本仓是技能的**虚拟发布树**：根为 `skills/browser-automation/`（gh skill 虚拟树），本地源树结构保持不动，经同步后以 `git push` + `gh skill publish` 发布，发布后以远端 tree sha 等值回查为准。

## License

MIT，见 [LICENSE](LICENSE)。
