# Aria 快照：页面结构指纹与断言（aria snapshots）

## 判据（why，工具无关)

Aria 快照把页面的**可访问性树**以 YAML 记录为结构"指纹"——节点角色（heading/button/list…）、可访问名称、关键属性、可见文本。它与视觉回归互补：视觉回归比"看起来一样"，Aria 快照比"结构一样"。判据：

- **结构验证用快照，不用截图**：页面迭代后要确认结构没被破坏（导航项顺序、关键按钮角色、列表项数量），比对 Aria 快照比截图更快、更稳、更省；截图受像素/字体/抗锯齿影响，快照只看语义结构。
- **快照是"结构契约"，不是"全文复制"**：把动态内容（时间戳、随机 ID、计数）写进快照会频繁误报。用**部分匹配**（只断言关心的子树）与**正则匹配**（断言动态文本格式）把噪声挡在外面。
- **改了结构就更新基线**：有意的结构变更先用 `--update-snapshots` 刷新基线再提交，避免把预期变更当失败；基线与代码一起进版本控制，改版可追溯。
- **快照断言属 Test runner，不属命令式 CLI**：命令式工具的 `snapshot` 用于**探索期**拿元素 ref 与页面结构；稳定后的**回归断言**用 Test runner 的 `toMatchAriaSnapshot()`——两者分工，不混用（见 `playwright-test-runner.md`）。

**为什么用可达性树而不是 DOM 结构做断言**：DOM 是实现细节，类名前缀、包裹层数一变快照全红，与用户完全无关；可达性树（role/name）是用户真正感知与操作的结构，改样式或重构包裹层不影响它。拿用户视角的结构比对回归，红信号才对应"用户能感知的变化"，维护成本与误报率同步下降。

**为什么探索与回归要分工**：探索期要的是结构速览与元素定位，命令式 snapshot 提供 ref 标记与实时可读的页面骨架，适合边走边看；回归期要的是可 diff、可审阅的基线断言，`toMatchAriaSnapshot()` 的快照进 git、改动逐行可见、审阅时能判断"这次结构变化是否预期"。混在一起用，要么探索时被基线文件绊住手脚，要么回归断言散落在脚本日志里无法审阅。

## 工具做法（how，七件套命令形态）

工具：Playwright Test runner（七件套之一，`@playwright/test`）。参数以实时帮助为准，值为占位、按目标页面现读。

**1）编程式生成快照**（`locator.ariaSnapshot()`）：

```
const snap = await page.locator('body').ariaSnapshot();
// 得到 YAML 结构指纹，形如：
// - heading "Products" [level=1]
// - list:
//   - listitem: Apple $10
//   - button "Add to Cart"
```

**2）完全匹配**（整段子树逐字对齐）：

```
await expect(page.getByRole('button', { name: 'Add to Cart' }))
  .toMatchAriaSnapshot('- button "Add to Cart"');
```

**3）部分匹配**（只断言关心的结构，省略动态节点）：把快照写成期望的子树，动态属性/节点不写进去即可。

**4）正则匹配动态文本**（日期、随机 ID）：Aria 快照里用正则表达可变文本，或用 `toHaveText(/regex/)` 对单个元素断言。

**5）生成与维护基线**：

```
# Codegen 录制时切到 Aria Snapshot 选项卡生成断言
# 有意结构变更后批量刷新基线：
npx playwright test --update-snapshots
# 快照未稳定时可加大超时（参数以实时帮助为准）
npx playwright test --timeout 10000
```

**何时用哪档**：组件库/关键路径 → 完全匹配；含时间戳/计数的动态区 → 部分匹配 + 正则；探索期 → 命令式 CLI `snapshot`（拿 ref，见 `interaction` 相应笔记）。

**补位：chrome-devtools-mcp**：需要核对"快照里看到的可访问结构"与浏览器 a11y 树是否一致时，用 cdm 的 `take_snapshot`（取可访问性快照）交叉验证；`pageId` 现读不写死。cdm 补的是"看一眼"，断言与基线维护仍用 Test runner。

## 来源标注

判据来自"可访问性树作为稳定结构契约"的原则与快照比截图更稳的工程实践，工具无关；命令取自 `@playwright/test` 的 `ariaSnapshot()` / `toMatchAriaSnapshot()` 与 CLI 的 `--update-snapshots`（参数以实时帮助为准）。
