# 报告、轨迹与失败诊断（reporting / trace）

## 判据（why，工具无关）

测试结果只有"能诊断"才有价值。判据：

- **报告分层**：终端 reporter（list/line/dot）给人即时反馈；机器可读 reporter（json/junit）给 CI 与仪表盘；HTML 报告给失败复盘。按用途组合，而不是只留一种。
- **trace 是失败回放的真相源**：trace 记录动作、DOM 快照、网络、控制台。失败时看 trace 比看日志快——它回答"当时页面到底长什么样、点了哪里、哪个请求失败了"。
- **证据取舍**：`trace: on-first-retry` + 失败截图/视频，平衡诊断价值与产物体积；全程 `trace: on` 会产生大量文件，通常只在排查期临时开。
- **分片用 blob 汇总**：分片各跑各的，HTML 报告需先合并 blob 才有完整视图；直接对分片开 HTML 会得到空报告。
- **保留截图依赖**：HTML 报告引用 `test-results/` 里的截图，删掉它报告里就没图了——上传 artifact 时两个目录都要留。
- **trace 查看器**：失败 trace 用查看器打开，能逐帧回放、看 DOM 差异与网络瀑布。

**为什么 trace 是诊断的真相源、日志只是辅助**：日志记录的是"代码自述做了什么"，trace 记录的是"页面上实际发生了什么"——两者不一致时日志先错。失败定位的成本大头不在读日志，而在回答"当时页面长什么样、点在哪个元素、哪个请求以什么状态回来"，这三问日志都答不了、trace 全答。先看 trace 再看日志，是把昂贵的试错循环换成一次定位。

**为什么 reporter 必须分层、不能只留一种**：一种 reporter 只能服务一类读者——终端输出给正在盯着看的人（要即时、要紧凑）、json/junit 给 CI 与看板（要结构化、可聚合）、HTML 给事后复盘（要可点开证据）。只留一种必然在另外两类场景盲：只留终端输出，CI 无法聚合统计；只留 json，失败复盘要自己拼证据。分层不是多写配置，是每种产物各有一个不可替代的读者。

**为什么证据要按失败概率取舍、不能全程开 trace**：trace 的诊断价值只在失败时兑现，平时全程开是纯税：每条 trace 都是一份 DOM 快照 + 网络 + 视频，磁盘、CI 上传与留存成本随用例数线性膨胀，而它们八成为绿用例、从不会被打开。`on-first-retry` 只在"初次失败后重试时"开，把重演成本压到失败子集上——诊断信息不丢（重试录的就是同一失败），体积却降一个数量级。

## 工具做法（how）

工具：Playwright Test runner（七件套之一）。

**1）运行时选择 reporter**：

```bash
npx playwright test --reporter=list
npx playwright test --reporter=json          # 机器可读，可 --output 指定文件
npx playwright test --reporter=line          # 紧凑终端输出
```

**2）配置 trace 与截图策略**：config 的 `use` 里设 `trace: 'on-first-retry'`、`screenshot: 'only-on-failure'`、`video: 'retain-on-failure'`。

**3）查看失败 trace**：`npx playwright show-trace <trace.zip>` 打开查看器。查看器 Network 页签点选请求行（虚拟列表行，定位类名/文案以实时 DOM 为准）后，详情层有 `Copy request` 下拉，三项实测（1.65.2）：`Copy as cURL`（终端复现）、`Copy as Fetch`（代码复现）、`Copy as Playwright`（生成 Playwright 请求调用）；点击均写入剪贴板并显示 `Copied` 提示（读剪贴板回验在自动化页上下文可能被浏览器权限拒绝，以提示出现为准）。离线静态托管查看器目录再拼 `?trace=<路径>` 参数不可靠（trace 须经服务下发）—优先用官方 `show-trace` 自带服务。

**4）产物目录**：报告默认在 `playwright-report/`，失败产物在 `test-results/`；CI 两者都上传。

**补位：chrome-devtools-mcp（无报告时的即时轨迹）**

不写用例、只想临时看一段操作的网络与性能时，cdm 可直接录：`screencast_start` / `screencast_stop` 录屏，`performance_start_trace` / `performance_stop_trace` + `performance_analyze_insight`
收集与归因性能轨迹，`list_console_messages` 取控制台。这些都是从 MCP 工具面取的能力，`pageId`
现读不写死。

## 来源标注

判据 = 测试报告分层、失败诊断证据链与产物管理原则，工具无关；命令 = 取自 Playwright Test runner 命令面，参数以实时 `--help` 为准；cdm 补位取自其工具面。`Copy as` 三项 = 本机 1.65.2 实测（官方 `show-trace` 服务 + 扩展桥驱动查看器点击三项，菜单与 `Copied` 提示均出现）。