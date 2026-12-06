# 内联框架与影子 DOM（iframe / shadow DOM）

## 判据（why，工具无关）

- **iframe 是独立文档**：同源 iframe 里的内容不在主页面 DOM 树里，要进入该 frame 的上下文再定位；直接在主页面找内部元素会落空。
- **跨域 iframe 受同源策略约束**：主页面脚本读不到跨域 frame 内部（从主页面用脚本访问其内部文档会抛错）；必须在对应 frame 上下文里操作，不能从主页面强行读取。自动化工具通常提供"进入 frame 上下文"的能力，用它而非主页面脚本。
- **坐标是 frame-local**：frame 内元素的坐标相对 frame 自身，点击若用"整页绝对坐标"会偏；用 frame 内的定位器操作最稳。
- **开放的 shadow root 会被定位器穿透**：对 open shadow DOM，标准定位器能直接命中影子里的元素，也可从宿主元素逐层向下定位；closed shadow root 则不可穿透。

**为什么 iframe 元素必须在 frame 上下文里找**：iframe 是独立文档，有自己的 DOM 树与全局对象。主页面 DOM 里根本不存在它的内部元素——在主页上下文里搜，搜到的只是空集，结论却像是"元素不存在"。进入 frame 上下文不是迁就工具，而是对象本就活在那里；找错上下文和找错页面一样，错了就必然落空。

**为什么跨域时只能用 frame 定位器而非主页面脚本**：同源策略是浏览器在页面脚本层强制的安全边界，主页面脚本跨域读 frame 内容会被拦截抛错。自动化工具提供的 frame 上下文定位是浏览器为自动化留的通道，它工作在策略之外的层；用主页面脚本硬读，等于拿被策略禁止的路径去验证被策略保护的对象，失败是必然的而非操作问题。

**为什么坐标不能跨 frame 复用**：坐标相对各自文档的原点。frame 在主页面的位置与 frame 内部元素的偏移是两段独立的位移，若把 frame 内坐标当整页坐标用，必然偏掉一个 frame 的偏移量。用 frame 内的定位器表达"找这个元素"，坐标系由工具在同一文档内统一，不需要手算位移。

## 工具做法（how，七件套命令形态）

工具：playwright-cli。

**1）先看结构**：`snapshot` 会把 iframe 列为节点，其内部元素以独立 ref（形如 `f1e2`）呈现。

```
playwright-cli -s=<session> snapshot
```

**2）进入 frame 上下文读取内部元素**：用 `run-code`（其内部是用 Playwright 标准 API 写的片段）。

```
playwright-cli -s=<session> run-code "async page => { const f = page.frames().find(fr => fr !== page.mainFrame()); return await f.locator('#inner').innerText(); }"
```

做法：从 `page.frames()` 里找到目标 frame，再用该 frame 的 `locator` 操作。按 URL 找特定 frame 时可用 `fr.url().includes('...')` 过滤。

**3）跨域 iframe 的处理**：不要从主页面用脚本读它内部（会被同源策略拦）；改用 frame 上下文的定位器：

```
playwright-cli -s=<session> run-code "async page => { const f = page.frames().find(fr => fr.url().includes('_fx2')); return await f.locator('#xmsg').innerText(); }"
```

**4）开放 shadow DOM 直接穿透定位**：

```
playwright-cli -s=<session> run-code "async page => await page.locator('#shadowBtn').innerText()"
playwright-cli -s=<session> run-code "async page => await page.locator('#host').locator('button').innerText()"
```

第一种从页面直接定位影子内按钮，第二种从宿主逐层定位；对 open shadow root 两者都有效。

**补位：chrome-devtools-mcp（需要按 uid 定位元素、跨 frame 执行脚本时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` 取自实时页面列表、`uid` 取自快照，不写死。

- `take_snapshot { pageId, verbose? }`：产出带 `uid` 编号的无障碍树（形如 `N_M`）， iframe 内元素也在其中；`uid` 是后续工具操作的定位凭据，页面变化后要重新取。
- `evaluate_script { pageId, function }`：在页面上下文执行脚本；需要跨 frame 读取时用脚本内的 frame 遍历，注意遵守同源策略。
- `get_css_styles { pageId, uid, computedProperties? }`：按 `uid` 读某元素的计算样式与来源样式表，可用于确认影子 DOM 元素最终生效的样式。

这些是 playwright-cli 以 `ref` / 选择器定位之外的补位（用 `uid` 定位 + 结构化样式读取）；参数以工具面为准。

**命令参数来源**：`snapshot` / `run-code` 及 `page.frames()`、`frame.locator()`、`page.locator()` 均为 playwright-cli 提供的命令与标准 API；补位工具取自 chrome-devtools-mcp 工具面。参数以工具实时帮助 / 工具面为准。

## 来源标注

- 判据性质：iframe 独立文档、同源策略、frame-local 坐标、open/closed shadow root 可穿透性——均为浏览器 DOM 与安全模型通用原理，工具无关。
- 命令来源：上述命令与代码片段取自 playwright-cli 命令面（`run-code` 使用其标准 Playwright API）；`uid` 定位与结构化样式读取的补位工具取自 chrome-devtools-mcp 工具面。参数均以工具实时帮助 / 工具面为准。
