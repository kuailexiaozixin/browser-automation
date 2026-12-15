#!/usr/bin/env node
// 校验 site-memory/memory/ 下笔记结构（见 ../SKILL.md 质量闸口）：
// - reference 类须含六节：站点事实/界面定位/会话与凭据/交互流程/七件套取证/复核记录
// - 禁快照 ref（e15 形态）、禁凭据值形态（Bearer 实值 / cookie 名=值长串）
// - INDEX.md 每行文件名须有对应磁盘文件，磁盘笔记除 INDEX 外须被索引
// 用法：node verify-notes.mjs [--runtime-base <dir>] [file.md ...]
import { existsSync, readFileSync, readdirSync } from 'fs';
import { join } from 'path';
import { getRuntimeContext, parseFrontmatter, parseArgs } from './memory-core.mjs';

const args = parseArgs(process.argv.slice(2));
const { memoryRoot } = getRuntimeContext({ runtimeBase: args['runtime-base'] });
const SECTIONS = ['## 站点事实', '## 界面定位', '## 会话与凭据', '## 交互流程', '## 七件套取证', '## 复核记录'];
const REF_RE = /\be\d{1,4}\b(?=\s*\|)/; // 表格行中的 e15 类编号
const SECRET_RES = [
  /Bearer\s+[A-Za-z0-9._-]{16,}/,
  /(?:cookie|token|secret|password)\s*[:=]\s*['"][^'"]{12,}['"]/i,
];

function checkNote(filePath, name) {
  const errors = [];
  const text = readFileSync(filePath, 'utf8');
  const { frontmatter } = parseFrontmatter(text);
  if (!frontmatter.name || !frontmatter.summary || !frontmatter.kind) {
    errors.push(`${name}: frontmatter 缺 name/summary/kind`);
  }
  if (frontmatter.kind === 'reference') {
    for (const s of SECTIONS) {
      if (!text.includes(s)) errors.push(`${name}: 缺小节 ${s}`);
    }
  }
  if (REF_RE.test(text)) errors.push(`${name}: 疑似快照 ref 编号，须改为语义定位器`);
  for (const re of SECRET_RES) {
    if (re.test(text)) errors.push(`${name}: 疑似凭据值形态，禁止入记（只记名称/标志）`);
  }
  return errors;
}

let files;
if (args._ && args._.length) {
  files = args._.map(f => join(memoryRoot, f));
} else {
  files = readdirSync(memoryRoot)
    .filter(f => f.endsWith('.md') && f !== 'INDEX.md')
    .sort()
    .map(f => join(memoryRoot, f));
}

const allErrors = [];
for (const fp of files) {
  const name = fp.split(/[\\/]/).pop();
  if (!existsSync(fp)) { allErrors.push(`${name}: 文件不存在`); continue; }
  allErrors.push(...checkNote(fp, name));
}

// INDEX 一致性
const indexPath = join(memoryRoot, 'INDEX.md');
const disk = new Set(readdirSync(memoryRoot).filter(f => f.endsWith('.md') && f !== 'INDEX.md'));
if (existsSync(indexPath)) {
  const indexed = new Set(
    readFileSync(indexPath, 'utf8').split(/\r?\n/)
      .map(l => l.replace(/^- /, '').split(/\s+—\s+/)[0].trim())
      .filter(Boolean),
  );
  // 正向：根目录笔记须在 disk；带路径的子库指针（如 csdn/INDEX.md）用 existsSync 校验真实存在
  for (const f of indexed) {
    const hasSlash = f.includes('/') || f.includes('\\');
    if (hasSlash ? !existsSync(join(memoryRoot, f)) : !disk.has(f)) {
      allErrors.push(`INDEX.md: 索引指向不存在的文件 ${f}`);
    }
  }
  // 反向：根目录笔记须全部被索引（子库笔记由各自子库 INDEX 负责）
  for (const f of disk) if (!indexed.has(f)) allErrors.push(`INDEX.md: 未索引磁盘文件 ${f}`);
}

if (allErrors.length) {
  console.log(JSON.stringify({ ok: false, checked: files.length, errors: allErrors }, null, 2));
  process.exit(1);
}
console.log(JSON.stringify({ ok: true, checked: files.length, memoryRoot }, null, 2));
