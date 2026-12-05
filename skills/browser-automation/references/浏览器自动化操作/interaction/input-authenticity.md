# 输入真实性：isTrusted 与行为痕迹（input authenticity）

## 判据（why，工具无关）

站点判断"这一下是不是真人操作"，最便宜也最可靠的一刀是事件的 `isTrusted`——这是浏览器内部槽，JS 改不动（覆写 getter 只能骗过自己写的代码）。判据：

- **真输入通道产出 `isTrusted=true`**：命令式工具的输入命令（click / dblclick / press / mousemove 等）走浏览器输入域，页面收到的是可信事件；**页内 `dispatchEvent(new MouseEvent(...))` 产出 `isTrusted=false`**——两者在页面眼里完全不同。
- **动作要不要过"行为关"决定用哪条路**：需要让页面/风控相信是真人操作时，必须走真输入通道，不要用 `el.click()` 或合成事件凑；只是触发一个纯前端开关（展开 details 之类），合成事件更省事。
- **真事件有完整形状，合成事件缺前奏**：真点击是成序的事件对（pointerdown → mousedown → pointerup → mouseup → click），带 `pointerType`、`detail`、小数坐标；合成事件构造参数写什么就是什么，浏览器不补形状（`pointerType` 不存在、`detail=0`、坐标是写死值）。
- **不要凭想象列痕迹清单**：流传的"人形判据"里有些并不成立（如某字段根本不存在、某 API 的取值条件被误传）。要写进判据的行为特征，先在自有页面上读回真实事件形状再下结论。

## 工具做法（how，七件套命令形态）

**1）用真输入通道操作**（命令自带可信事件）：

```
playwright-cli -s=<session> click <target>
playwright-cli -s=<session> dblclick <target>
playwright-cli -s=<session> press <key>
```

**2）读回页面看到的行为痕迹**（在自有页面装监听，只读）：

在被测页（或自有 fixture）捕获阶段记录事件字段：

```
playwright-cli -s=<session> eval "() => { window.__cap=null; document.addEventListener('click',
  e => window.__cap={type:e.type,isTrusted:e.isTrusted,detail:e.detail,pointerType:e.pointerType||null}, true); }"
playwright-cli -s=<session> click <target>
playwright-cli -s=<session> eval "() => window.__cap"
# 真输入读回：isTrusted=true, detail=1, pointerType="mouse" —— 事件形状完整
```

**3）合成事件对照**（仅在自有页面做对照实验，不用于骗过行为关）：

```
playwright-cli -s=<session> eval "() => { let r='na'; const b=document.querySelector('<target>');
  b.addEventListener('click',e=>{r=e.isTrusted},{once:true});
  b.dispatchEvent(new MouseEvent('click',{bubbles:true})); return {isTrusted:r}; }"
# 读回 isTrusted=false —— 与真输入的区别一目了然
```

**扩展模式的加成**：连接用户日常浏览器时，操作发生在真实窗口里，输入事件来自真实输入通道，配合真实指纹与登录态（`fingerprint-observe.md`），整体比干净实例更难与真人区分。

## 来源标注

`isTrusted` 是不可伪造的浏览器内部槽、真输入与合成事件的形状差异——属浏览器事件模型原理，工具无关；`click` / `dblclick` / `press` / `eval` 属 playwright-cli 工具面，参数现读不写死。行为痕迹结论以自有页面读回为准，不照搬流传清单。
