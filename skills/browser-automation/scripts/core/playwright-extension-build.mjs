// 最小构建件 v4（定稿）：纯 rollup + TypeScript 编译器 API + 静态拷贝
// 背景：esbuild JS API 在 Windows 上会 spawn bin/esbuild（无扩展名脚本）⇒ EFTYPE；
//       ESBUILD_BINARY_PATH 指向 @esbuild/win32-x64 的 exe 也不被 vite 接受。
//       故全程不走 esbuild 子进程：TS/TSX 用 TypeScript 编译器 API（node_modules/typescript）转译，
//       构建走 vite 的 rollup 引擎（esbuild:false）。
// 自包含：extDir 取 script 所在目录（不写死绝对路径），node_modules 缺失时报错提示先 npm install。
import { resolve, dirname } from 'node:path';
import { mkdirSync, copyFileSync, readdirSync, readFileSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const extDir = dirname(fileURLToPath(import.meta.url));
const distDir = resolve(extDir, 'dist');
const nmDir = resolve(extDir, 'node_modules');

function copyDir(src, dst) {
  mkdirSync(dst, { recursive: true });
  for (const e of readdirSync(src, { withFileTypes: true })) {
    const s = resolve(src, e.name), d = resolve(dst, e.name);
    if (e.isDirectory()) copyDir(s, d);
    else copyFileSync(s, d);
  }
}

async function main() {
  // 依赖自检：vite / typescript 必须在 node_modules 里（先 npm install --no-save）
  const vitePkg = resolve(nmDir, 'vite/package.json');
  const tsPkg = resolve(nmDir, 'typescript/lib/typescript.js');
  if (!existsSync(vitePkg)) {
    console.error('[build] missing node_modules/vite. Run first: npm install --no-save --no-audit --no-fund vite@^6 typescript@^5 react@^18 react-dom@^18');
    process.exit(2);
  }
  const haveTs = existsSync(tsPkg);

  const vitePath = resolve(nmDir, 'vite/dist/node/index.js');
  const { build } = await import(pathToFileURL(vitePath).href);

  // TS/TSX 转译插件：TypeScript 编译器 API（node_modules/typescript/lib/typescript.js）
  let ts = null;
  if (haveTs) {
    try { ts = await import(pathToFileURL(tsPkg).href); } catch { ts = null; }
  }
  if (!ts) console.warn('[build] typescript not found, TS files will pass through untranspiled');
  const tsPlugin = {
    name: 'ts-transform',
    transform(code, id) {
      if (!ts) return null;
      if (!/\.(ts|tsx)$/.test(id) || id.includes('node_modules')) return null;
      const out = ts.transpileModule(code, {
        compilerOptions: {
          target: ts.ScriptTarget.ESNext,
          module: ts.ModuleKind.ESNext,
          jsx: ts.JsxEmit.ReactJSX,
          esModuleInterop: true,
          sourceMap: false,
        },
        fileName: id,
      });
      return { code: out.outputText, map: null };
    },
  };

  const base = {
    logLevel: 'info',
    configFile: false,
    plugins: [tsPlugin],
    esbuild: false, // 彻底禁用 vite 的 esbuild 预构建/转换（spawn EFTYPE 根因）
    build: {
      outDir: distDir,
      emptyOutDir: false,
      minify: false,
      modulePreload: false,
      rollupOptions: {
        input: {
          connect: resolve(extDir, 'src/ui/connect.html'),
          manage: resolve(extDir, 'src/ui/manage.html'),
        },
        output: {
          entryFileNames: 'lib/ui/[name].js',
          chunkFileNames: 'lib/ui/[name].js',
          assetFileNames: 'lib/ui/[name].[ext]',
        },
      },
    },
  };

  // client（ui html 入口）
  const r1 = await build({ ...base, root: resolve(extDir, 'src/ui') });
  if (r1 && r1.errors && r1.errors.length) {
    console.error('client build errors:', r1.errors.slice(0, 5));
    process.exit(1);
  }
  // service worker（lib 模式）
  const r2 = await build({
    ...base,
    root: extDir,
    build: {
      outDir: distDir,
      emptyOutDir: false,
      minify: false,
      lib: { entry: resolve(extDir, 'src/background.ts'), fileName: 'lib/background', formats: ['es'] },
      rollupOptions: { output: { inlineDynamicImports: true } },
    },
  });
  if (r2 && r2.errors && r2.errors.length) {
    console.error('sw build errors:', r2.errors.slice(0, 5));
    process.exit(1);
  }
  // 静态拷贝：icons + manifest
  copyDir(resolve(extDir, 'icons'), resolve(distDir, 'icons'));
  copyFileSync(resolve(extDir, 'manifest.json'), resolve(distDir, 'manifest.json'));
  console.log('COPY icons + manifest done');
  console.log('DIST tree:');
  for (const e of readdirSync(distDir)) console.log('  ' + e);
  // 校验 manifest key
  const m = JSON.parse(readFileSync(resolve(distDir, 'manifest.json'), 'utf8'));
  console.log('manifest key present=' + Boolean(m.key) + ' name=' + m.name + ' version=' + m.version);
}

main().catch((e) => { console.error('BUILD FAILED:', e.message); process.exit(1); });
