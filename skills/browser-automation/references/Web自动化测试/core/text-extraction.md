# 文本获取：从元素里取出文本的四种方法（text extraction）

## 判据（why，工具无关）

定位到元素之后，"怎么把文本取出来"是独立一环。Playwright 提供四种取文本方式，选错的后果是断言 flaky 或取到不该取的内容：

- **`textContent()` 取全部文本，含被 CSS 隐藏的节点**：它返回元素及子元素的原始文本，不做可见性过滤、不规整空白。适合断言"完整文本/SEO 文本/隐藏字段"，或事后自行清洗。
- **`innerText()` 只取可见文本并格式化**：它反映用户实际看到的文本——`display:none` / `visibility:hidden` 的内容不计入，多余空白与换行会被规整。适合断言"用户看到的文案"。
- **两者不可混用**：用 `textContent` 断言可见文案会把隐藏文本带进来导致失败；用 `innerText` 断言完整文本会漏掉隐藏内容。判据是**先问"要可见还是全部"，再选方法**。
- **批量用 `allTextContents()` / `allInnerTexts()`**：对一组匹配元素一次性取文本数组，比逐个取更省；两者的可见/全部之分同上。
- **筛选后再取，而不是取回再筛**：用 `:visible` 伪类、`filter({ hasText })`（可接正则）先把元素收窄，再取文本，避免把隐藏项/无关项取回来。
- **`evaluate()` 兜底**：需要自定义组合（取属性+文本拼装、跨元素聚合、正则清洗）时，用页面内脚本直接产出结构化结果，省掉多次往返。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（交互式探索）与 Playwright Test runner（断言）。以下取值均为占位，按目标页面现读。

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

## 来源标注

判据来自浏览器 DOM 文本语义（`textContent` 含隐藏节点、`innerText` 反映渲染后可见文本）与"先收窄再取值"的提取原则，工具无关；命令取自 playwright-cli 的 `run-code`/`eval` 与 Playwright 的定位器文本 API（`textContent`/`innerText`/`allTextContents`/`allInnerTexts`/`filter`/`evaluateAll`），参数以工具实时帮助为准，选择器与正则按目标页面现读。
