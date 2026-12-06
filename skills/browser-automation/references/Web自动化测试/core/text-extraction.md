# 文本获取：从元素里取出文本的四种方法（text extraction）

## 判据（why，工具无关）

根据「取得元素」与「取得文本」两层分工，本篇只谈后一层。定位到元素之后，"怎么把文本取出来"是独立一环。Playwright 提供四种取文本方式，选错的后果是断言 flaky 或取到不该取的内容：

- **`textContent()` 取全部文本，含被 CSS 隐藏的节点**：它返回元素及子元素的原始文本，不做可见性过滤、不规整空白。适合断言"完整文本/SEO 文本/隐藏字段"，或事后自行清洗。
- **`innerText()` 只取可见文本并格式化**：它反映用户实际看到的文本——`display:none` / `visibility:hidden` 的内容不计入，多余空白与换行会被规整。适合断言"用户看到的文案"。
- **两者不可混用**：用 `textContent` 断言可见文案会把隐藏文本带进来导致失败；用 `innerText` 断言完整文本会漏掉隐藏内容。判据是**先问"要可见还是全部"，再选方法**。
- **批量用 `allTextContents()` / `allInnerTexts()`**：对一组匹配元素一次性取文本数组，比逐个取更省；两者的可见/全部之分同上。
- **筛选后再取，而不是取回再筛**：用 `:visible` 伪类、`filter({ hasText })`（可接正则）先把元素收窄，再取文本，避免把隐藏项/无关项取回来。
- **`evaluate()` 兜底**：需要自定义组合（取属性+文本拼装、跨元素聚合、正则清洗）时，用页面内脚本直接产出结构化结果，省掉多次往返。

**为什么先问"要可见还是全部"再选方法、两种取法不可混用**：`textContent` 与 `innerText` 返回的不是同一份数据的两种格式，而是两个不同的对象——前者是 DOM 子树的原始文本总和（含 `display:none` 节点、原始空白），后者是渲染后用户实际看到的文本（隐藏内容不计、空白已规整）。断言可见文案若用 `textContent`，隐藏文本会混进来误报；断言完整文本若用 `innerText`，隐藏字段（SEO 文本、隐藏表单值）会被漏掉。问题从来不是"哪种取法更好"，而是"这条断言要的是哪个对象"——先答这个问题，方法选择自然唯一。

**为什么筛选要在取之前收窄、自定义组合才下沉到 `evaluate()`**：取回全部再筛的问题不在慢，在证据污染：隐藏项混在结果里，筛选条件写错时断言可能在错误子集上变绿，看起来通过、实际测了别的东西。`:visible`、`filter({ hasText })` 先把元素集收窄到断言真正要的范围，取到的文本与断言对象一一对应。`evaluate()` 是兜底而非默认：属性拼装、跨元素聚合、正则清洗这类组合，定位器文本 API 表达不了，但一旦下沉到页面脚本，取法语义（可见/全部）也跟着被绕开——所以下沉只用于定位器确实表达不了的组合，且下沉后要显式声明取的是哪种。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（交互式探索）与 Playwright Test runner（断言）。以下取值均为占位，按目标页面现读。

### 取得元素：从浏览器里取出元素对象（与取文本同构）

取文本之前，先要把元素本身拿到手。浏览器 DevTools 元素面板的右键「复制」菜单给出六种取法，它们与取文本的四种方法同为"同一问题的不同切面"，各有其成立条件：

| 取法 | 拿到什么 | 何时优先 |
|---|---|---|
| 复制元素（Copy element） | 完整 HTML（含标签与属性） | 留证 / 喂给离线解析器（`crawler extract`）时：它是唯一带完整属性的形态 |
| 复制 outerHTML | 同上（与复制元素等价） | 同上 |
| 复制 selector | CSS 选择器字符串 | 登记定位器时——但 DevTools 生成的常带结构链，需按 locator-and-waiting 判据稳定化后再用 |
| 复制 JS 路径 | `document.querySelectorAll(...)` 形式的可执行表达式 | 在控制台/`eval` 里直接复现该元素时：它自带外壳，不用改写就能跑 |
| 复制样式（Copy styles） | 元素的 CSS 声明块（**不含**计算样式） | 核对作者样式从何而来时；要"最终生效值"则用下方的计算样式读回 |
| 复制 XPath | 结构路径表达式 | CSS 表达不了的场景才用，并按登记表要求记**验证过**的代表式 |

**为什么这六种取法必须分开用、不能互替**：它们产出的对象类型不同——HTML 是文本快照、selector 是定位描述符、JS 路径是可执行表达式、样式是声明清单、计算样式是运行时生效值。互替的典型灾难：拿 selector 写文本断言（定位对了但取法错了）；拿 DevTools 生成的 selector 直接长用（结构链随 DOM 微调就断，正是 locator-and-waiting 判据第 5 级"最后手段"的由来）；拿 CSS 声明冒充生效样式（继承与层叠的结果不在快照里，核对"样式是否真的生效"要用下方读回的计算样式）。

**取得元素后的回验（与取文本同律）**：元素路径类取法（selector / JS 路径 / XPath）一律先 `count()` 或取 `textContent` 比对唯一性与内容，再进断言；HTML 类取法落盘后先走离线解析核字段计数，再消费。复制只是"取到"，回验才算"取对"。

**取得元素与取得文本的分界**：本节解决"拿到元素对象及其定位描述符"；拿到之后取哪种文本（可见/全部/批量）转本篇下方四种方法。顺序上先定位、再取对象、后取文本，三层各判一次，任意一层错了都在该层暴露，不会顺到最终断言才爆。

**1）单个元素取文本**：

```
playwright-cli -s=<session> run-code "async page => ({
  all: await page.locator('<选择器>').textContent(),      // 含隐藏、原样空白
  visible: await page.locator('<选择器>').innerText()      // 仅可见、已格式化
})"
```

**2）批量取文本**：

```
playwright-cli -s=<session> run-code "async page => ({
  allList: await page.locator('<列表项选择器>').allTextContents(),
  visibleList: await page.locator('<列表项选择器>').allInnerTexts()
})"
```

**3）筛选后再取**：

```
playwright-cli -s=<session> run-code "async page => ({
  visible: await page.locator('<选择器>:visible').allInnerTexts(),
  regex: await page.locator('<容器选择器>')
    .filter({ hasText: /<正则>/ })
    .locator('<子项选择器>').allInnerTexts()
})"
```

**4）evaluate 自定义提取**：

```
playwright-cli -s=<session> run-code "async page =>
  await page.locator('<列表项选择器>')
    .evaluateAll(els => els.map(e => e.textContent.trim()))"
```

**5）断言里取文本**（Test runner）：可见文案用 `await expect(locator).toHaveText(...)`；要按可见文本断言时底层即 `innerText` 语义，需要完整文本时先 `textContent()` 再断言。

**补位：chrome-devtools-mcp**：`evaluate_script { pageId, function }` 可在页面内执行等价的 `textContent`/`innerText`/`querySelectorAll` 取文本，作为命令式工具之外的即时核对；`pageId` 现读不写死。

**取样式回验（补位）**：核对"样式是否真的生效"时，读计算样式而非声明快照——`get_css_styles { pageId, uid, properties? }` 按属性读 `getComputedStyle` 的生效值并附来源链（`uid` 必须是元素节点，不能用根文档节点，见 locator-and-waiting.md）；它与上节「复制样式」区别在于：后者是 DevTools 静态声明文本，前者是运行时生效值，两者不一致时以计算样式为准（层叠与继承的裁决已在其中）。

## 来源标注

判据来自浏览器 DOM 文本语义（`textContent` 含隐藏节点、`innerText` 反映渲染后可见文本）、「先收窄再取值」的提取原则与 DevTools 复制菜单的六种取法分工（元素/outerHTML 留证、selector 登记、JS 路径复现、样式核对、XPath 兜底），工具无关；命令取自 playwright-cli 的 `run-code`/`eval` 与 Playwright 的定位器文本 API（`textContent`/`innerText`/`allTextContents`/`allInnerTexts`/`filter`/`evaluateAll`），参数以工具实时帮助为准，选择器与正则按目标页面现读。
