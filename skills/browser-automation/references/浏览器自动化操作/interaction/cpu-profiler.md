# CPU 性能采样（V8 CPU profiler）

## 判据（why，工具无关）

定位 JS 性能瓶颈靠**采样而非猜测**：在一段时间里按固定间隔记录调用栈，统计每个函数的自耗时（self time），耗时占比高的就是热点。判据是**先采样定位热点，再优化**——不靠直觉改代码。

- **采样间隔越小越精细**，但开销也越大，按需要设；
- **采样窗口要覆盖目标操作**：先 start，再执行要分析的操作，最后 stop；
- **profile 是可落盘的结构化数据**：CDP 返回的 `profile` 对象序列化即 `.cpuprofile`，可留档或在 DevTools 里打开。

## 工具做法（how，七件套命令形态）

**方式一：本技能 `cdp send` 发 CDP Profiler 命令**（发任意 Domain.method）：

```
python scripts/run.py cdp send "Profiler.enable" '{}' --url-key <页面关键字>
python scripts/run.py cdp send "Profiler.setSamplingInterval" '{"interval":100}' --url-key <页面关键字>
python scripts/run.py cdp send "Profiler.start" '{}' --url-key <页面关键字>
# ...执行要采样的页面操作（点击/滚动/输入等）...
python scripts/run.py cdp send "Profiler.stop" '{}' --url-key <页面关键字>
```

`Profiler.stop` 返回的 `profile` 对象即 `.cpuprofile` 内容。

**方式二：Playwright 库 newCDPSession**：

```
const session = await context.newCDPSession(page);
await session.send('Profiler.enable');
await session.send('Profiler.setSamplingInterval', { interval: 100 });   // 100µs
await session.send('Profiler.start');
// ... await page.click(...) 等目标操作 ...
const { profile } = await session.send('Profiler.stop');
// profile.nodes 按 hitCount 聚合即各函数自耗时
```

**方式三：chrome-devtools-mcp 的高层性能工具**：`performance_start_trace` / `performance_stop_trace` / `performance_analyze_insight` / `lighthouse_audit`（工具面内，参数现读不写死）。Core Web Vitals（CLS/LCP/INP/TTFB）的只读观测见 `Web自动化测试/verification/modern-web-verification.md`。

## 来源标注

CDP `Profiler` domain（enable/setSamplingInterval/start/stop）与 Playwright `context.newCDPSession` 均为标准接口，采样热点统计方法工具无关；命令取自七件套工具面，参数以实时帮助为准。
