# CPU 性能采样（V8 CPU profiler）

## 判据（why，工具无关）

定位 JS 性能瓶颈靠**采样而非猜测**：在一段时间里按固定间隔记录调用栈，统计每个函数的自耗时（self time），耗时占比高的就是热点。判据是**先采样定位热点，再优化**——不靠直觉改代码。

- **采样间隔越小越精细**，但开销也越大，按需要设；
- **采样窗口要覆盖目标操作**：先 start，再执行要分析的操作，最后 stop；
- **profile 是可落盘的结构化数据**：CDP 返回的 `profile` 对象序列化即 `.cpuprofile`，可留档或在 DevTools 里打开。

**为什么采样胜于猜测**：JS 慢的表象是整页卡顿、输入延迟、动画掉帧——这些都是症状而非位置。凭直觉改代码（比如"大概是这个循环慢"）优化的是假设，不是热点；改完若快了分不清是真因还是测时偶然，若没快又无法排除其他假设。采样把"哪个函数吃掉了多少自耗时"变成可计数的证据，优化动作因此可验证、可回滚——先定位、再动手，每一步都对着同一份 profile 复核。

**为什么采样窗口必须恰好包住目标操作**：窗口外的无关代码（初始化、其他组件计时器、上一交互的尾巴）会稀释热点占比，窗口内没跑到的操作则完全没数据。先 start、只做目标操作、再 stop，等于把统计口径锁死在"这一次操作"上；窗口放宽，结论就混进别人的耗时里。

**为什么间隔要权衡**：间隔太小（<10µs 级）采样点过密，自身开销开始扰动被测对象；间隔太大则短热点整段漏采，统计偏差大。100µs 一档是粗定位够用、短命热点靠加跑次数补的起点，精修时再按热点时长细化。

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
