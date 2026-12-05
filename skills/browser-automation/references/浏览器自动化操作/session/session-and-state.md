# 会话隔离与登录态保持（session & state）

## 判据（why，工具无关）

这一篇回答"用哪个会话、登录态怎么跨运行复用"。**等待策略**是另一个主题，完整判据在 `Web自动化测试/core/locator-and-waiting.md`，本篇不重复。

- **用自己的会话，不碰共享会话**：默认无名会话是机器上所有 agent 共用的一个浏览器，且跨对话持续存在。在其中工作可能接管别人的页面、或把人类用户留开的页面导航走。判据：**任务开始前先确定一个稳定的会话名，每条命令都带上它**。
- **会话名要稳定**：同一工作区应得到同一个会话名；不要依赖 shell 环境变量跨命令传递会话名——很多 agent 每条命令都在新 shell 里执行，上一条 `export` 到下一条就没了，命令会退回默认会话。要么每条命令显式写会话名，要么确保所有命令在同一 shell 内。
- **登录态要跨运行保持**：登录后的存储状态（cookie / localStorage）可导出成文件，下次运行时导入，避免每次重新登录。敏感凭据通过命令行参数传递会泄进 shell 历史与进程列表，优先用状态文件或运行时读取。
- **元素引用会失效**：快照给出的引用在同一文档内的更新后仍有效；一旦导航到新文档（包括点击引起的导航），旧引用报"no longer loaded"，必须重新取快照。快照里缺预期元素，多半是还在加载——等待后重新快照（等待方法见 `locator-and-waiting.md`）。
- **快照优先于截图**：读页面用快照，省时省 token；只有用户要求或 DOM 无法表达（如 canvas）时才截图。不要用截图判断"元素是否存在/是否加载完"。
- **凭据导出物按机密对待**：导出的状态文件含活动会话，不入版本库、用完清理。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（七件套之一）。会话用 `-s=<session>` 命名；会话名由使用者按任务自定并保持稳定。

**1）会话隔离**：每条命令带 `-s=<session>`；需要确认当前会话与标签时用标签列表：

```
playwright-cli -s=<session> open <地址>
playwright-cli -s=<session> tab-list
```

**2）登录态跨运行保持**：登录后导出存储状态，下次打开前导入：

```
playwright-cli -s=<session> state-save <绝对路径>/auth-state.json   # 导出当前存储状态（含登录态）
playwright-cli -s=<session> state-load <绝对路径>/auth-state.json   # 导入，恢复登录态
playwright-cli -s=<session> cookie-list                              # 查看 cookie（核对登录态）
playwright-cli -s=<session> cookie-get <名称>                        # 取单个 cookie
```

导出后把状态文件当机密处理。需要清理会话数据时用 `delete-data`。

**3）引用失效的处理**：页面变化后重新取快照，用新引用操作：

```
playwright-cli -s=<session> snapshot
playwright-cli -s=<session> click <新引用>
```

**补位：chrome-devtools-mcp（凭据友好的导航时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` 取自页面列表，不写死。

- `navigate_page { pageId, type, url?, ignoreCache?, handleBeforeUnload? }`：导航时可显式处理 beforeunload、忽略缓存；需要在认证场景下带自定义头时用 `emulate { pageId, extraHttpHeaders }`，把凭据作为模拟头传入而非拼进 URL。

（独立等待命令 `wait_for` 的补位在 `Web自动化测试/core/locator-and-waiting.md`，属等待主题。）参数以工具面为准，凭据不入版本库、用完清理。

## 来源标注

判据 = 会话隔离、登录态持久化的通行自动化原则（引用失效、快照优先），工具无关；命令 = 取自 playwright-cli 命令面；凭据友好导航的补位工具取自 chrome-devtools-mcp 工具面，参数以实时帮助 / 工具面为准。等待策略见 `Web自动化测试/core/locator-and-waiting.md`。
