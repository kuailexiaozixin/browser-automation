# 浏览器 API 能力测试（geolocation / 权限 / 剪贴板 / 通知 / 媒体）

## 判据（why，工具无关）

有些测试要验证的不只是页面内容，而是**浏览器 API 的行为**：定位、权限、剪贴板、通知、摄像头/麦克风。这类测试的判据和 DOM 测试不同：

- **能力要在真实 origin（安全上下文）上测**：剪贴板、地理定位等 API 依赖安全上下文与权限授权；在 `about:blank` 这类无 origin 页面上，`navigator.clipboard` 可能不存在、定位请求会被直接拒绝——**这不是代码错，是前置条件不满足**。测试前先导航到目标站点的真实 URL（`http://localhost` 或 `https`），再设权限。
- **权限在上下文创建时或显式授予**：地理定位、剪贴板读写、通知等权限要么在 `newContext` 时声明，要么用 `context.grantPermissions()` 显式授予；不授权就调 API 会被拒。
- **模拟值由配置注入**：定位坐标、语言、时区等由上下文配置给出，不是页面里改——这样得到的是"浏览器认为的地理位置"，与真实 API 行为一致。
- **媒体设备受运行模式限制**：摄像头/麦克风在无头环境里通常没有设备，`mediaDevices` 可能是 undefined；这类能力要按"真机 + 授权"测，测不到就如实说明环境限制，不臆造。
- **通知 API 存在 ≠ 通知可达**：`Notification` 对象存在只说明浏览器支持该 API，实际能否弹通知取决于权限与平台。

**为什么能力测试必须先满足安全上下文与权限、再谈 API 行为**：这类 API 的拒绝分三种来源——上下文不满足（无 origin 或非安全上下文）、权限未授予、真实能力缺失（设备或平台不支持），三者的症状码却常长得一模一样（`denied`、`undefined`、直接抛错）。在 `about:blank` 上测剪贴板得到"不存在"，与"无头环境没设备"测媒体得到"undefined"，读起来都是失败，却一个是测试前置条件没搭好、一个是环境真实缺口。在不满足前置条件的页面上调 API，测到的永远是拒绝路径、永远测不到行为本身——先导航到真实 origin、再显式授权，把前两种拒绝源排除掉，剩下的失败才是浏览器 API 的真实行为。

**为什么模拟值必须由上下文配置注入而不是页面内篡改**：页面里写 `navigator.geolocation = {...}` 改的是页面 JS 眼中的对象，浏览器内部的定位栈、权限状态机、时间源一概不认——测到的既不是真实 API 行为，也不是页面在真实用户面前的行为，是一段自欺的表演。上下文级注入（`newContext` 给坐标、给权限）让浏览器自己认为"用户在这里"，页面走的是与真机完全相同的代码路径，读回的坐标才是浏览器上报值。顺带一提，`Notification` 存在只证明引擎支持该 API，权限与平台允许与否是另外两件事，把"对象存在"当"通知可达"下结论同样是把一层事实当三层事实在用。

## 工具做法（how，七件套命令形态）

工具：Playwright 库 / Playwright Test runner（七件套之一），用脚本或用例配置浏览器上下文。值一律占位或现读，不写死。

**1）地理定位 + 权限**（newContext 注入坐标 + 授权）：

```
const ctx = await browser.newContext({
  geolocation: { latitude: <纬度>, longitude: <经度> },
  permissions: ['geolocation'],
});
const page = await ctx.newPage();
await page.goto('<目标站点URL>');              // 必须在真实 origin 上测
const loc = await page.evaluate(() => new Promise(res =>
  navigator.geolocation.getCurrentPosition(
    p => res({ lat: p.coords.latitude, lon: p.coords.longitude }),
    () => res('denied'))));                    // 读回浏览器上报的坐标
```

**2）剪贴板**（安全上下文 + clipboard 权限 + 读写）：

```
const ctx = await browser.newContext({ permissions: ['clipboard-read', 'clipboard-write'] });
const page = await ctx.newPage();
await page.goto('<目标站点URL>');              // http://localhost 或 https
await page.evaluate(() => navigator.clipboard.writeText('<文本>'));
const text = await page.evaluate(() => navigator.clipboard.readText());
```

**3）通知 / 媒体能力探测**（先确认 API 是否存在与权限）：

```
await page.evaluate(() => typeof Notification);          // 通知 API
await page.evaluate(() => typeof navigator.mediaDevices); // 媒体设备 API（无头可能为 undefined）
await ctx.grantPermissions(['notifications']);           // 需要时显式授权
```

**4）Test runner 写法**：上述能力也可在用例里用 `test.use({ ... })` 或自定义 fixture 配置上下文；权限用 `context.grantPermissions()` 在用例内授予。

**补位：chrome-devtools-mcp**：`emulate` 可在已连接页面上设置地理定位等环境参数，`evaluate_script` 可在页面里读写剪贴板/读 API 状态；适合"单次设置/读取、不想写脚本"的场景。`take_snapshot` / `list_console_messages` 用于核对 UI 反馈与报错。补位工具同样以实时工具面为准。

## 来源标注

判据 = 浏览器 API（安全上下文、权限模型、模拟值注入）的通用原理，工具无关；命令 = 取自 Playwright 库 / Test runner 的公开 API 与 chrome-devtools-mcp 工具面，参数以所用版本实时帮助为准。文中坐标、文本、URL 均为占位或现读，不写死。媒体/通知能力受运行模式与平台限制，测不到时如实说明。
