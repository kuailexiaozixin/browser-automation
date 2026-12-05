#!/usr/bin/env python3
"""pw-scaffold.py - 生成 Playwright 自动化测试项目的骨架模板（config / POM / CI）。

用途：把"测试工程化"的判据落成可直接改用的模板骨架。本工具只生成文件，
不安装任何依赖、不运行测试；生成后用 `python -m py_compile`/结构检查校验。
只使用 Python 标准库。

生成的东西基于通行的最佳实践，且刻意标注"按项目实际调整"的地方：
  - playwright.config.*：测试目录、超时、并发、重试、报告器、baseURL 占位
  - POM：页面对象骨架（locator 集中、业务方法、断言分离）
  - CI：工作流骨架（安装依赖→安装浏览器→跑测试→上传报告）

用法：
  python pw-scaffold.py --lang node --out ./e2e
  python pw-scaffold.py --lang python --out ./e2e --with-ci
  python pw-scaffold.py --lang node --out ./e2e --with-ci --base-url https://example.com

输出目录（已存在文件不覆盖）：
  <out>/playwright.config.{js,py}
  <out>/pages/<name>.page.{js,py}
  <out>/tests/<name>.spec.{js,py}
  <out>/.github/workflows/e2e.yml        （--with-ci）
"""
import argparse
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

TEMPLATES = {
    "node": {
        "config": "playwright.config.js",
        "page": "pages/sample.page.js",
        "spec": "tests/sample.spec.js",
        "config_body": """// Playwright 配置骨架 —— 按项目实际调整
// @ts-check
const { defineConfig, devices } = require('@playwright/test');

module.exports = defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: '__BASE_URL__',
    trace: 'on-first-retry',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
});
""",
        "page_body": """// 页面对象（POM）骨架 —— 定位器集中、业务方法、断言分离
class SamplePage {
  constructor(page) {
    this.page = page;
    // 优先语义定位器（role/label/text/testid），CSS 仅作兜底
    this.heading = page.getByRole('heading');
    this.submit = page.getByRole('button', { name: 'Submit' });
  }
  async open(path = '/') {
    await this.page.goto(path);
    await this.heading.waitFor({ state: 'visible' });
  }
  async submitForm() {
    // 输入前读回关键事实并比对（见 agent-safety.md）
    await this.submit.click();
  }
}
module.exports = { SamplePage };
""",
        "spec_body": """// 用例骨架 —— 在测试里断言，等待交给 web-first 断言自动重试
const { test, expect } = require('@playwright/test');
const { SamplePage } = require('../pages/sample.page');

test('sample flow', async ({ page }) => {
  const p = new SamplePage(page);
  await p.open('/');
  await expect(p.heading).toBeVisible();
});
""",
    },
    "python": {
        "config": "playwright.config.py",
        "page": "pages/sample_page.py",
        "spec": "tests/test_sample.py",
        "config_body": """# Playwright(Pytest) 配置骨架 —— 按项目实际调整
# 浏览器路径/视口等按运行时读取，不写死；base_url 用占位
BASE_URL = "__BASE_URL__"
VIEWPORT = {"width": 1280, "height": 900}
HEADLESS = True
TRACE_ON_FAILURE = True
# pytest 插件 fixture（browser/page/context）按所用版本配置
""",
        "page_body": """# 页面对象（POM）骨架 —— 定位器集中、业务方法、断言分离
class SamplePage:
    def __init__(self, page):
        self.page = page
        self.heading = page.get_by_role("heading")
        self.submit = page.get_by_role("button", name="Submit")

    def open(self, path="/"):
        self.page.goto(path)
        self.heading.wait_for(state="visible")

    def submit_form(self):
        # 输入前读回关键事实并比对（见 agent-safety.md）
        self.submit.click()
""",
        "spec_body": """# 用例骨架 —— 等待交给断言/显式 wait，不用固定 sleep
def test_sample_flow(page):
    from pages.sample_page import SamplePage
    p = SamplePage(page)
    p.open("/")
    assert p.heading.is_visible()
""",
    },
}


# 工程结构骨架（--with-structure 时生成）：fixture / 标签 / setup 三类常见结构。
STRUCTURE = {
    "node": {
        "fixture": ("tests/fixtures.js", """// 自定义 fixture 骨架：管资源生命周期，小而可组合\nconst base = require('@playwright/test').test;\n\nexports.test = base.extend({\n  // worker 级：每个 worker 一个实例，适合昂贵资源\n  workerTag: [async({}, use) => {\n    const tag = 'worker-' + Math.random().toString(36).slice(2, 8);\n    await use(tag);\n  }, { scope: 'worker' }],\n  // test 级：每个用例一个隔离数据集\n  user: async ({}, use) => {\n    const user = 'user-' + Math.random().toString(36).slice(2, 8);\n    await use(user);\n    // teardown：清理该用户数据\n  },\n});\n"""),
        "tags": ("tests/tags.spec.js", """// 标签筛选骨架：PR 跑 @smoke，nightly 跑全集\nconst { test, expect } = require('@playwright/test');\n\ntest('冒烟 @smoke', async ({ page }) => {\n  // 用 --grep \"@smoke\" 挑跑；--grep-invert 排除\n  expect(true).toBe(true);\n});\ntest('慢测 @slow', async ({ page }) => {\n  expect(true).toBe(true);\n});\n"""),
        "setup": ("tests/global-setup.js", """// 一次性全局准备骨架：起服务/登录/迁移，成功再跑用例\nmodule.exports = async () => {\n  // 例如：写登录态到文件、等待服务就绪\n  // 注意：能用 worker fixture 隔离的，优先用 fixture 而非 globalSetup\n};\n"""),
    },
    "python": {
        "fixture": ("tests/conftest.py", """# pytest fixture 骨架：管资源生命周期，小而可组合\nimport pytest\n\n@pytest.fixture(scope="worker")\ndef worker_tag():\n    return "worker-" + __import__("uuid").uuid4().hex[:8]\n\n@pytest.fixture\ndef user():\n    u = "user-" + __import__("uuid").uuid4().hex[:8]\n    yield u\n    # teardown：清理该用户数据\n"""),
        "tags": ("tests/test_tags.py", """# 标签筛选骨架：用 -m 挑跑/排除\nimport pytest\n\n@pytest.mark.smoke\ndef test_smoke(page):\n    assert True\n\n@pytest.mark.slow\ndef test_slow(page):\n    assert True\n"""),
        "setup": ("tests/global_setup.py", """# 一次性全局准备骨架（按所用 pytest 插件约定接入）\ndef pytest_configure(config):\n    # 起服务/等待就绪/写登录态\n    # 能用 fixture 隔离的优先用 fixture\n    pass\n"""),
    },
}


def write_keep(path: Path, content: str) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


# 清单/覆盖度骨架（--with-manifest 时生成）：机器可读字段固定，值用占位。
MANIFEST = {
    "ui-test-manifest.json": {
        "project": {"name": "<项目名>", "frontendFramework": "<框架>", "backendFramework": None, "testFramework": "playwright"},
        "pages": [{"id": "<页面ID>", "name": "<页面名>", "route": "<路由>",
                    "uiElements": {"buttons": [], "links": [], "forms": [], "tables": [], "dialogs": []},
                    "apiDependencies": [], "flows": [], "proposedTests": []}],
    },
    "ui-test-coverage.json": {
        "summary": {"coverageLevel": "missing", "scores": {},"totals": {}},
        "pages": [{"route": "<路由>", "coverageLevel": "missing", "covered": [], "missing": [], "testFiles": []}],
        "crossPageFlows": [],
    },
    "ui-selector-audit.json": {
        "summary": {"selectorStabilityLevel": "low", "filesScanned": 0,
                     "interactiveElements": 0, "stableElements": 0, "missingStableSelectors": 0},
        "files": [], "recommendations": [],
    },
}


def main():
    ap = argparse.ArgumentParser(description="生成 Playwright 测试项目骨架模板")
    ap.add_argument("--lang", choices=["node", "python"], default="node")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--with-ci", action="store_true", help="同时生成 CI 工作流骨架")
    ap.add_argument("--with-structure", action="store_true", help="同时生成 fixture/标签/setup 工程结构骨架")
    ap.add_argument("--with-manifest", action="store_true", help="同时生成清单/覆盖度/选择器审计骨架(JSON)")
    ap.add_argument("--base-url", default="https://example.com", help="baseURL 占位值")
    a = ap.parse_args()

    base = Path(a.out)
    t = TEMPLATES[a.lang]
    files = {
        t["config"]: t["config_body"].replace("__BASE_URL__", a.base_url),
        t["page"]: t["page_body"],
        t["spec"]: t["spec_body"],
    }
    if a.with_ci:
        runner = "npm ci && npx playwright install" if a.lang == "node" else "pip install -r requirements.txt && playwright install"
        testcmd = "npx playwright test" if a.lang == "node" else "pytest"
        files[".github/workflows/e2e.yml"] = f"""# CI 工作流骨架 —— 按实际 CI 平台调整
name: e2e
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: {{ node-version: 20 }}
      - run: {runner}
      - run: {testcmd}
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: playwright-report
          path: playwright-report/
"""

    written, skipped = [], []
    for rel, content in files.items():
        p = base / rel
        (written if write_keep(p, content) else skipped).append(rel)
    if a.with_structure:
        for rel, content in STRUCTURE[a.lang].values():
            p = base / rel
            (written if write_keep(p, content) else skipped).append(rel)
    if a.with_manifest:
        import json as _json
        for rel, obj in MANIFEST.items():
            p = base / "reports" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            content = _json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
            (written if write_keep(p, content) else skipped).append("reports/" + rel)

    print(__import__("json").dumps({
        "ok": True, "lang": a.lang, "out": str(base),
        "written": written, "skipped": skipped,
        "note": "模板骨架，按项目实际调整；本工具不安装依赖、不运行测试",
    }, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"ERR {e}", file=sys.stderr)
        sys.exit(1)
