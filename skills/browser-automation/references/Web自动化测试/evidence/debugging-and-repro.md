# 调试与缺陷复现（debugging / repro）

## 判据（why，工具无关）

这一篇回答"测试失败/发现缺陷后，怎么排查并留下可复查的证据"。表单、上传下载、多语言等**具体 UI 主题的测法**在 `quality/forms-and-i18n.md`；录制证据的**产物规范**在 `recording-evidence.md`。

- **边探索边记录，不要先探完再补**：发现问题的当场就写进报告；会话中断时已发现的问题才不会丢。
- **可复现才成立**：记录前先重试一次确认能稳定复现；不能稳定复现的不算有效问题。
- **失败先复现、再看证据**：本地重复、单 worker 跑、看 trace/控制台，按 `flaky-triage.md` 的顺序排查；不要一上来就改代码。
- **证据强度与问题类型匹配**：
  - 交互/行为类（功能、UX、操作后才出现的控制台错误）：需要"逐步截图 + 复现视频 + 编号步骤"，让人只看报告就能重演；
  - 静态/加载即见类（错字、占位文本、截断、错位、加载时就有的控制台错误）：一张带标注的截图足够，不必录视频。
- **控制台错误要分级**：不是所有 console error 都是 bug（第三方脚本、预期 404）；按来源与影响分级，只把相关错误当失败信号。
- **截图与步骤一一映射**：每个编号步骤引用对应截图，读者无需打开浏览器即可按图复现。
- **数量服从质量**：5 个证据完整的问题胜过 20 个描述含糊的问题；报告汇总数必须与实际问题条目一致。
- **快照用对模式**：只看可交互元素用交互快照；读页面正文/数据用内容快照。不要在"元素是否存在/是否加载完"上用截图判断——快照更快、更省。
- **以用户身份测试**：只读浏览器观察到的现象，不读被测应用源码；像真人一样走完整流程（增改删）、输入真实数据、定期检查控制台。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（七件套之一）。会话用 `-s=<session>` 命名。

**1）定向与逐页检查**：

```
playwright-cli -s=<session> goto <目标地址>
playwright-cli -s=<session> snapshot                  # 读页面内容、结构（可交互元素带 ref）
playwright-cli -s=<session> eval "() => [...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].map(e=>({tag:e.tagName,id:e.id,name:e.getAttribute('aria-label')||e.textContent.trim().slice(0,40)}))"  # 只要可交互元素清单时用 eval 只读提取
playwright-cli -s=<session> console                   # 列出控制台消息
```

**2）失败诊断**：用 `tracing-start` / `tracing-stop` 留轨迹、`console` 看报错；Test runner 的 `show-trace` 打开查看器。排查决策树见 `flaky-triage.md`。

**3）缺陷证据**：静态问题一张截图即可（`screenshot --filename <绝对路径>`，路径需 `--filename` 指定而非位置参数）；交互问题配"逐步截图 + 编号步骤"。**录制能力（动作脚本/轨迹/视频）的完整命令与产物规范见 `recording-evidence.md`**，本篇不重复。

**4）报告**：每条问题一个编号块，写清复现步骤（每步引用截图）、实际/预期、严重级别、证据路径；最后核对汇总计数与实际条目一致。

**补位：chrome-devtools-mcp（需要带堆栈的控制台、元素截图、日志点时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` / `uid` / `msgid` 取自实时页面列表、快照与消息列表，不写死。

- `list_console_messages { pageId, types?, includeStackTraces?, pageSize?, pageIdx? }`：`includeStackTraces` 让报错带上堆栈、直接定位源码行——比 playwright-cli 的 `console` 更适合定位"报错来自哪里"。`types` 用工具面的枚举值。
- `get_console_message { pageId, msgid }`：单条消息完整参数与堆栈，作为某个缺陷的佐证。
- `take_screenshot { pageId, uid?, filePath?, format?, quality? }`：按 `uid` 截单个元素（如出错组件），有损格式减小体积。
- `set_logpoints { pageId, logpoints }`：在指定位置打日志点、不改页面源码，抓运行到某处时的变量值。
- `lighthouse_audit { pageId, mode, device? }`：对当前页快速跑无障碍 / 最佳实践评分，结果作为线索、仍需人工复现确认。

参数以工具面为准。

**页面错误直读（1.56+，1.65.2 实测）**：`await page.pageErrors()` 返回未捕获错误列表、`await page.consoleMessages()` 返回控制台消息（同为 Promise）；缺陷复现断言“页面零未捕获错误/无 error 级控制台”优先直读，回执须区分“空列表（真零）”与“接口不可用（抛错）”，不可混读。带堆栈定位仍用下方 cdm 补位。


## 来源标注

判据 = 探索式测试与缺陷报告（repro-first、证据分级、以用户身份验证）+ 失败诊断顺序 + 控制台分级，工具无关；命令 = 取自 playwright-cli 命令面；带堆栈控制台、元素截图、审计快扫、日志点的补位工具取自 chrome-devtools-mcp 工具面，参数以实时帮助 / 工具面为准。录制证据链见 `recording-evidence.md`，表单/上传下载/i18n 见 `quality/forms-and-i18n.md`。
