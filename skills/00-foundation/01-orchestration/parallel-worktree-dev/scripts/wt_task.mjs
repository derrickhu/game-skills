#!/usr/bin/env node
/**
 * 工作室跨项目「并行任务 Worktree 隔离 + 串行合入队列 (Merge Queue)」通用 CLI
 * Zero-Dependency · macOS APFS CoW 秒级克隆 Unity Library / node_modules · 兼容 Unity/团结 & PixiJS/Node
 *
 * 核心设计原则：
 *   1. 同级目录深度隔离：默认将 worktree 建在主仓同级 `.wt-<repo>-<slug>`，
 *      与主仓目录深度完全一致，所有相对路径 `file:../publish_sdk` / `file:../../../publish_sdk`
 *      零改写即开即用，不产生任何脏 diff。
 *   2. macOS APFS Copy-on-Write（`cp -c -R`）：1~2 秒零额外空间克隆 Unity `Library/` 与 `node_modules/`，
 *      自动剔除 Unity 锁文件，杜绝多任务重导入或缓存互踩。
 *   3. Fail-Closed 串行合入队列（`land`）：跨进程原子锁 → 拉齐 main → rebase → 变基后二次门禁验收
 *      → fast-forward 合并进 main → push 远端 → 自动清理 worktree（可选衔接 `--release` 串行发版）。
 *
 * 常用命令：
 *   node wt_task.mjs status [--project <repo>] [--json]
 *   node wt_task.mjs start <slug> [--project <repo>] [--base <ref>] [--no-clone-lib] [--no-clone-nm]
 *   node wt_task.mjs land [--project <worktree>] [--verify "<cmd>"] [--skip-verify] [--no-push] [--release --desc "..."]
 *   node wt_task.mjs clean [--project <repo>] [--slug <slug> | --all-merged] [--force]
 */
import fs from 'fs';
import os from 'os';
import path from 'path';
import { spawnSync } from 'child_process';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const RELEASE_WX_SCRIPT = path.resolve(
  __dirname,
  '../../../../10-dev/04-platform/wechat-minigame-export/scripts/release_wx.mjs',
);
const RELEASE_LOCKS_DIR = path.join(os.homedir(), '.config', 'wechat-devtools-upload', 'locks');

function detectActiveDevToolsPortSync() {
  if (process.platform !== 'darwin') return 0;
  const base = path.join(os.homedir(), 'Library', 'Application Support', '微信开发者工具');
  if (!fs.existsSync(base)) return 0;
  const candidates = [];
  try {
    for (const ent of fs.readdirSync(base, { withFileTypes: true })) {
      if (!ent.isDirectory()) continue;
      const defDir = path.join(base, ent.name, 'Default');
      const ideFile = path.join(defDir, '.ide');
      if (!fs.existsSync(ideFile)) continue;
      const port = Number(fs.readFileSync(ideFile, 'utf-8').trim());
      if (!Number.isInteger(port) || port <= 1024 || port >= 65536) continue;
      const statusFile = path.join(defDir, '.ide-status');
      const statusOn = fs.existsSync(statusFile) && fs.readFileSync(statusFile, 'utf-8').trim() === 'On';
      candidates.push({ port, statusOn, mtime: fs.statSync(ideFile).mtimeMs });
    }
  } catch (_) {}
  candidates.sort((a, b) => Number(b.statusOn) - Number(a.statusOn) || b.mtime - a.mtime);
  return candidates[0]?.port || 0;
}

function closeDevToolsForWorktree(wtRoot) {
  const port = detectActiveDevToolsPortSync();
  if (!port || !wtRoot || !fs.existsSync(wtRoot)) return;
  const candidates = [
    wtRoot,
    path.join(wtRoot, 'wechat-minigame', 'minigame'),
    path.join(wtRoot, 'unity', 'wechat-minigame', 'minigame'),
    path.join(wtRoot, 'build', 'wechat'),
  ];
  for (const dir of candidates) {
    if (!fs.existsSync(path.join(dir, 'project.config.json'))) continue;
    try {
      const qs = new URLSearchParams({ project: dir });
      spawnSync('curl', ['-sS', '--max-time', '3', `http://127.0.0.1:${port}/v2/close?${qs.toString()}`], {
        stdio: 'ignore',
      });
    } catch (_) {}
  }
}

function usage() {
  console.log(`用法: node wt_task.mjs <command> [options]

命令:
  status | list     检查主工作区与所有活跃并行 worktree、锁状态与隔离建议
  start <slug>      创建同级隔离 worktree (.wt-<repo>-<slug>) 与分支 task/<slug>，APFS 秒级克隆缓存
  land              串行合入队列：加合并锁 → 拉齐 main → rebase → 二次验证门禁 → ff-only 推 main → 清理 worktree
  clean             清理已合入或指定的 worktree 与本地分支

通用参数:
  -p, --project <dir>   目标仓库或 worktree 目录（默认当前目录）
  --json                status 命令输出 JSON

start 参数:
  --base <ref>          基于指定分支/提交创建（默认 origin/<defaultBranch> 或本地主分支）
  --dir <path>          自定义 worktree 路径（默认主仓同级 .wt-<repo>-<slug>）
  --no-fetch            跳过 git fetch origin
  --no-clone-lib        跳过 Unity Library APFS 零拷贝克隆
  --no-clone-nm         跳过 node_modules APFS 零拷贝克隆

land 参数:
  --verify "<cmd>"      显式指定变基后验收命令（不传则自动探测 unity:verify / verify / test / build）
  --skip-verify         跳过变基后验收（仅限纯文档或用户明确豁免）
  --no-push             合并回本地 main 但暂不 git push
  --keep-wt             合并后保留 worktree 与分支
  --release             合并推送 main 后自动衔接绿灯工程串行微信发版 (release_wx.mjs --require-greenlight)
  --desc "<text>"       配合 --release 使用的发版说明
  --lock-wait <sec>     等待合并队列锁的最长秒数（默认 180）

clean 参数:
  --slug <slug>         清理指定任务 slug
  --all-merged          批量清理所有已完全合入默认主分支的干净 worktree
  --force               强制清理含未提交改动或未合入提交的 worktree
`);
}

function parseArgs(argv) {
  const cmd = argv[0] && !argv[0].startsWith('-') ? argv[0] : '';
  const startIdx = cmd ? 1 : 0;
  const opts = {
    cmd,
    positional: [],
    project: process.cwd(),
    base: '',
    dir: '',
    verify: '',
    desc: '',
    slug: '',
    lockWait: 180,
    json: false,
    noFetch: false,
    noCloneLib: false,
    noCloneNm: false,
    skipVerify: false,
    noPush: false,
    keepWt: false,
    release: false,
    allMerged: false,
    force: false,
    help: false,
  };
  for (let i = startIdx; i < argv.length; i++) {
    const a = argv[i];
    const next = () => (i + 1 < argv.length ? argv[++i] : '');
    if (a === '-h' || a === '--help') opts.help = true;
    else if (a === '-p' || a === '--project') opts.project = next();
    else if (a === '--base') opts.base = next();
    else if (a === '--dir') opts.dir = next();
    else if (a === '--verify') opts.verify = next();
    else if (a === '--desc' || a === '-d') opts.desc = next();
    else if (a === '--slug') opts.slug = next();
    else if (a === '--lock-wait') opts.lockWait = Math.max(0, Number(next()) || 180);
    else if (a === '--json') opts.json = true;
    else if (a === '--no-fetch') opts.noFetch = true;
    else if (a === '--no-clone-lib') opts.noCloneLib = true;
    else if (a === '--no-clone-nm') opts.noCloneNm = true;
    else if (a === '--skip-verify') opts.skipVerify = true;
    else if (a === '--no-push') opts.noPush = true;
    else if (a === '--keep-wt') opts.keepWt = true;
    else if (a === '--release') opts.release = true;
    else if (a === '--all-merged') opts.allMerged = true;
    else if (a === '--force') opts.force = true;
    else if (!a.startsWith('-')) opts.positional.push(a);
    else throw new Error(`未知参数: ${a}`);
  }
  return opts;
}

function execGit(args, cwd, { allowFail = false, inherit = false } = {}) {
  const r = spawnSync('git', args, {
    cwd,
    encoding: 'utf-8',
    stdio: inherit ? 'inherit' : 'pipe',
  });
  if (r.status !== 0 && !allowFail) {
    const detail = (r.stderr || r.stdout || '').trim();
    throw new Error(`git ${args.join(' ')} 失败 (exit ${r.status})${detail ? `: ${detail}` : ''}`);
  }
  return {
    status: r.status ?? 1,
    stdout: (r.stdout || '').trim(),
    stderr: (r.stderr || '').trim(),
  };
}

function runShell(command, cwd) {
  console.log(`\n▶ ${command}  (cwd=${cwd})`);
  const r = spawnSync(command, { cwd, shell: true, stdio: 'inherit' });
  return r.status ?? 1;
}

function realpathSafe(p) {
  try {
    return fs.realpathSync(p);
  } catch {
    return path.resolve(p);
  }
}

function detectRepoContext(inputDir) {
  const cwd = path.resolve(inputDir);
  if (!fs.existsSync(cwd)) {
    throw new Error(`目标目录不存在: ${cwd}`);
  }
  const top = execGit(['rev-parse', '--show-toplevel'], cwd).stdout;
  const gitDirRaw = execGit(['rev-parse', '--git-dir'], cwd).stdout;
  const commonDirRaw = execGit(['rev-parse', '--git-common-dir'], cwd).stdout;
  const gitDir = realpathSafe(path.resolve(cwd, gitDirRaw));
  const commonDir = realpathSafe(path.resolve(cwd, commonDirRaw));
  const currentRoot = realpathSafe(top);
  const isLinkedWorktree = gitDir !== commonDir;

  const wtList = parseWorktreeList(currentRoot);
  const mainRoot = wtList.length > 0 ? realpathSafe(wtList[0].path) : currentRoot;
  const repoName = path.basename(mainRoot);
  const hasOrigin = execGit(['remote', 'get-url', 'origin'], mainRoot, { allowFail: true }).status === 0;
  const defaultBranch = detectDefaultBranch(mainRoot, hasOrigin);
  const engineInfo = detectEngine(mainRoot);

  return {
    currentRoot,
    mainRoot,
    gitDir,
    commonDir,
    isLinkedWorktree,
    repoName,
    hasOrigin,
    defaultBranch,
    worktrees: wtList,
    ...engineInfo,
  };
}

function detectDefaultBranch(mainRoot, hasOrigin) {
  if (hasOrigin) {
    const sym = execGit(['symbolic-ref', 'refs/remotes/origin/HEAD'], mainRoot, { allowFail: true });
    if (sym.status === 0 && sym.stdout) {
      const m = sym.stdout.match(/^refs\/remotes\/origin\/(.+)$/);
      if (m) return m[1];
    }
  }
  for (const cand of ['main', 'master']) {
    if (execGit(['show-ref', '--verify', `refs/heads/${cand}`], mainRoot, { allowFail: true }).status === 0) {
      return cand;
    }
  }
  const cur = execGit(['branch', '--show-current'], mainRoot, { allowFail: true }).stdout;
  return cur || 'main';
}

function detectEngine(repoRoot) {
  if (fs.existsSync(path.join(repoRoot, 'ProjectSettings', 'ProjectVersion.txt'))) {
    return { engine: 'unity', engineRel: '.' };
  }
  if (fs.existsSync(path.join(repoRoot, 'unity', 'ProjectSettings', 'ProjectVersion.txt'))) {
    return { engine: 'unity', engineRel: 'unity' };
  }
  if (fs.existsSync(path.join(repoRoot, 'package.json'))) {
    return { engine: 'node', engineRel: '.' };
  }
  return { engine: 'generic', engineRel: '.' };
}

function parseWorktreeList(cwd) {
  const out = execGit(['worktree', 'list', '--porcelain'], cwd).stdout;
  if (!out) return [];
  const entries = [];
  let cur = null;
  for (const line of out.split('\n')) {
    if (!line.trim()) {
      if (cur) entries.push(cur);
      cur = null;
      continue;
    }
    if (line.startsWith('worktree ')) {
      if (cur) entries.push(cur);
      cur = { path: line.slice('worktree '.length).trim(), head: '', branch: '', detached: false, prunable: false };
    } else if (cur) {
      if (line.startsWith('HEAD ')) cur.head = line.slice(5).trim();
      else if (line.startsWith('branch ')) cur.branch = line.slice(7).trim().replace(/^refs\/heads\//, '');
      else if (line === 'detached') cur.detached = true;
      else if (line.startsWith('prunable')) cur.prunable = true;
    }
  }
  if (cur) entries.push(cur);
  return entries;
}

function getDirtyLines(dir) {
  if (!fs.existsSync(dir)) return [];
  const res = execGit(['status', '--porcelain'], dir, { allowFail: true });
  if (res.status !== 0 || !res.stdout) return [];
  return res.stdout.split('\n').filter(Boolean);
}

function getAheadBehind(dir, branch, baseRef) {
  if (!branch || !baseRef) return { ahead: 0, behind: 0 };
  const check = execGit(['rev-parse', '--verify', baseRef], dir, { allowFail: true });
  if (check.status !== 0) return { ahead: 0, behind: 0 };
  const r = execGit(['rev-list', '--left-right', '--count', `${baseRef}...${branch}`], dir, { allowFail: true });
  if (r.status !== 0 || !r.stdout) return { ahead: 0, behind: 0 };
  const parts = r.stdout.split(/\s+/).map(Number);
  return { behind: parts[0] || 0, ahead: parts[1] || 0 };
}

function isPidAlive(pid) {
  if (!pid || !Number.isInteger(pid) || pid <= 0) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch (err) {
    return err && err.code === 'EPERM';
  }
}

function readLockInfo(lockDir) {
  if (!fs.existsSync(lockDir)) return null;
  const infoPath = path.join(lockDir, 'owner.json');
  try {
    const info = JSON.parse(fs.readFileSync(infoPath, 'utf-8'));
    const ageSec = Math.max(0, Math.round((Date.now() - Date.parse(info.startedAt || 0)) / 1000));
    const alive = isPidAlive(info.pid);
    return { ...info, ageSec, alive, lockDir };
  } catch {
    const stat = fs.statSync(lockDir);
    const ageSec = Math.max(0, Math.round((Date.now() - stat.mtimeMs) / 1000));
    return { pid: 0, ageSec, alive: false, lockDir };
  }
}

function sleepMs(ms) {
  const sab = new SharedArrayBuffer(4);
  const ia = new Int32Array(sab);
  Atomics.wait(ia, 0, 0, ms);
}

function acquireAtomicLock(lockDir, meta, { waitSec = 180, staleSec = 1800, label = '锁' } = {}) {
  fs.mkdirSync(path.dirname(lockDir), { recursive: true });
  const deadline = Date.now() + waitSec * 1000;
  let announced = false;

  while (true) {
    try {
      fs.mkdirSync(lockDir);
      fs.writeFileSync(
        path.join(lockDir, 'owner.json'),
        JSON.stringify({ ...meta, pid: process.pid, host: os.hostname(), startedAt: new Date().toISOString() }, null, 2) + '\n',
        'utf-8',
      );
      let released = false;
      const release = () => {
        if (released) return;
        released = true;
        try {
          fs.rmSync(lockDir, { recursive: true, force: true });
        } catch {}
      };
      const onSig = (sig) => {
        release();
        process.exit(sig === 'SIGINT' ? 130 : 143);
      };
      process.once('SIGINT', onSig);
      process.once('SIGTERM', onSig);
      return () => {
        process.removeListener('SIGINT', onSig);
        process.removeListener('SIGTERM', onSig);
        release();
      };
    } catch (err) {
      if (!err || err.code !== 'EEXIST') throw err;
    }

    const holder = readLockInfo(lockDir);
    if (holder && (!holder.alive || holder.ageSec > staleSec)) {
      console.log(`⚠️  检测到陈旧/已退出进程的${label} (pid=${holder.pid}, age=${holder.ageSec}s)，自动回收...`);
      fs.rmSync(lockDir, { recursive: true, force: true });
      continue;
    }

    if (Date.now() >= deadline) {
      throw new Error(
        `等待${label}超时 (${waitSec}s)，当前持有者: pid=${holder?.pid} branch=${holder?.branch || '?'} startedAt=${holder?.startedAt || '?'}`,
      );
    }

    if (!announced) {
      announced = true;
      console.log(
        `⏳ 排队等待${label}释放 (holder pid=${holder?.pid}, branch=${holder?.branch || '?'}, age=${holder?.ageSec || 0}s, 最多等待 ${waitSec}s)...`,
      );
    }
    sleepMs(2000);
  }
}

function apfsCloneDir(src, dst, label) {
  if (!fs.existsSync(src)) return false;
  if (fs.existsSync(dst)) return true;
  if (process.platform !== 'darwin') {
    console.log(`ℹ️  非 macOS 环境，跳过 ${label} APFS 零拷贝克隆（将按需生成）`);
    return false;
  }
  const t0 = Date.now();
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  const r = spawnSync('cp', ['-c', '-R', src, dst], { encoding: 'utf-8' });
  if (r.status === 0) {
    const ms = Date.now() - t0;
    console.log(`⚡ APFS 零拷贝克隆 ${label} 完成 (${(ms / 1000).toFixed(2)}s, ~0 额外磁盘占用)`);
    return true;
  }
  try {
    fs.rmSync(dst, { recursive: true, force: true });
  } catch {}
  console.log(`⚠️  ${label} APFS 零拷贝未生效（可能非 APFS 卷），已跳过复制: ${(r.stderr || '').trim()}`);
  return false;
}

function stripUnityLocks(engineDir) {
  const locks = [
    'Temp/UnityLockfile',
    'Library/ArtifactDB-lock',
    'Library/SourceAssetDB-lock',
    'Library/ShaderCache.db-lock',
  ];
  for (const rel of locks) {
    const p = path.join(engineDir, rel);
    if (fs.existsSync(p)) {
      try {
        fs.unlinkSync(p);
      } catch {}
    }
  }
}

function checkRelativeFileDeps(wtDir, engineRel) {
  const broken = [];
  const checkJson = (jsonPath, baseDir) => {
    if (!fs.existsSync(jsonPath)) return;
    try {
      const data = JSON.parse(fs.readFileSync(jsonPath, 'utf-8'));
      for (const section of ['dependencies', 'devDependencies']) {
        const map = data[section] || {};
        for (const [k, v] of Object.entries(map)) {
          if (typeof v === 'string' && v.startsWith('file:.')) {
            const resolved = path.resolve(baseDir, v.slice('file:'.length));
            if (!fs.existsSync(resolved)) {
              broken.push(`${path.relative(wtDir, jsonPath)} -> ${k}: ${v} (解析至不存在路径 ${resolved})`);
            }
          }
        }
      }
    } catch {}
  };
  checkJson(path.join(wtDir, 'package.json'), wtDir);
  const manifestPath = path.join(wtDir, engineRel, 'Packages', 'manifest.json');
  checkJson(manifestPath, path.dirname(manifestPath));
  return broken;
}

function detectVerifyCommand(wtDir, engine, engineRel) {
  const pkgPath = path.join(wtDir, 'package.json');
  if (fs.existsSync(pkgPath)) {
    try {
      const scripts = JSON.parse(fs.readFileSync(pkgPath, 'utf-8')).scripts || {};
      if (scripts['unity:verify']) return 'npm run unity:verify';
      if (scripts.verify) return 'npm run verify';
      if (scripts.test && scripts.build) return 'npm test && npm run build';
      if (scripts.test) return 'npm test';
      if (scripts.build) return 'npm run build';
    } catch {}
  }
  const engPkg = path.join(wtDir, engineRel, 'package.json');
  if (engineRel !== '.' && fs.existsSync(engPkg)) {
    try {
      const scripts = JSON.parse(fs.readFileSync(engPkg, 'utf-8')).scripts || {};
      if (scripts.verify) return `npm --prefix ${engineRel} run verify`;
      if (scripts.test) return `npm --prefix ${engineRel} test`;
      if (scripts.build) return `npm --prefix ${engineRel} run build`;
    } catch {}
  }
  return '';
}

function cmdStatus(opts) {
  const ctx = detectRepoContext(opts.project);
  const baseRef = ctx.hasOrigin ? `origin/${ctx.defaultBranch}` : ctx.defaultBranch;
  const mergeLock = readLockInfo(path.join(ctx.commonDir, 'wt-locks', 'merge.lock'));
  const releaseLock = readLockInfo(path.join(RELEASE_LOCKS_DIR, `${ctx.repoName}.lock`));

  const items = ctx.worktrees.map((wt, idx) => {
    const abs = realpathSafe(wt.path);
    const dirty = getDirtyLines(abs);
    const ab = getAheadBehind(abs, wt.branch, baseRef);
    return {
      isMain: idx === 0,
      isCurrent: abs === ctx.currentRoot,
      path: abs,
      branch: wt.branch || (wt.detached ? '(detached)' : ''),
      head: wt.head.slice(0, 7),
      dirtyCount: dirty.length,
      dirtySample: dirty.slice(0, 5),
      ahead: ab.ahead,
      behind: ab.behind,
    };
  });

  const mainItem = items[0];
  const linkedCount = Math.max(0, items.length - 1);
  const needsIsolation = (mainItem && mainItem.dirtyCount > 0) || linkedCount > 0;
  const advice = needsIsolation
    ? `主工作区已有未提交改动(${mainItem?.dirtyCount || 0})或存在 ${linkedCount} 个并行任务，新任务请用 wt_task.mjs start <slug> 隔离开发`
    : '主工作区干净且无其他并行任务；单任务可直接开发，或多路并行可随时用 wt_task.mjs start <slug> 隔离';

  if (opts.json) {
    console.log(
      JSON.stringify(
        {
          repo: ctx.repoName,
          mainRoot: ctx.mainRoot,
          currentRoot: ctx.currentRoot,
          isLinkedWorktree: ctx.isLinkedWorktree,
          defaultBranch: ctx.defaultBranch,
          engine: ctx.engine,
          engineRel: ctx.engineRel,
          needsIsolation,
          advice,
          mergeLock,
          releaseLock,
          worktrees: items,
        },
        null,
        2,
      ),
    );
    return;
  }

  console.log(`=== 并行工作区状态：${ctx.repoName} (engine=${ctx.engine}, default=${ctx.defaultBranch}) ===`);
  for (const w of items) {
    const role = w.isMain ? '[MAIN]' : '[WT]  ';
    const cur = w.isCurrent ? ' ← current' : '';
    const dirtyTag = w.dirtyCount > 0 ? `dirty:${w.dirtyCount}` : 'clean';
    const abTag = w.ahead || w.behind ? ` (+${w.ahead}/-${w.behind} vs ${baseRef})` : '';
    console.log(`  ${role} ${w.branch.padEnd(26)} ${w.head}  ${dirtyTag.padEnd(9)} ${w.path}${abTag}${cur}`);
  }
  console.log(
    `  锁状态：mergeLock=${mergeLock ? `HELD(pid=${mergeLock.pid},alive=${mergeLock.alive})` : 'idle'} | releaseLock=${releaseLock ? `HELD(pid=${releaseLock.pid},alive=${releaseLock.alive})` : 'idle'}`,
  );
  console.log(`  建议：${advice}`);
}

function cmdStart(opts) {
  const slug = opts.positional[0] || opts.slug;
  if (!slug || !/^[a-z0-9][a-z0-9_-]{0,48}$/.test(slug)) {
    throw new Error('请提供合法的任务短名 <slug>（仅限小写字母、数字、-、_，如 wt_task.mjs start gm-wipe-fix）');
  }

  const ctx = detectRepoContext(opts.project);
  const branch = `task/${slug}`;
  const wtDir = opts.dir
    ? path.resolve(opts.dir)
    : path.join(path.dirname(ctx.mainRoot), `.wt-${ctx.repoName}-${slug}`);

  if (fs.existsSync(wtDir)) {
    throw new Error(`目标 worktree 目录已存在: ${wtDir}`);
  }
  if (execGit(['show-ref', '--verify', `refs/heads/${branch}`], ctx.mainRoot, { allowFail: true }).status === 0) {
    throw new Error(`分支 ${branch} 已存在；如要复用请清理旧分支或换一个 slug`);
  }

  if (ctx.hasOrigin && !opts.noFetch) {
    console.log(`▶ git fetch origin (${ctx.mainRoot})`);
    const fr = execGit(['fetch', 'origin'], ctx.mainRoot, { allowFail: true });
    if (fr.status !== 0) {
      console.log(`⚠️  git fetch origin 失败（可能离线），将基于本地分支创建: ${fr.stderr}`);
    }
  }

  let baseRef = opts.base;
  if (!baseRef) {
    const originMain = `origin/${ctx.defaultBranch}`;
    if (ctx.hasOrigin && execGit(['rev-parse', '--verify', originMain], ctx.mainRoot, { allowFail: true }).status === 0) {
      baseRef = originMain;
    } else {
      baseRef = ctx.defaultBranch;
    }
  }

  console.log(`=== 创建隔离并行任务：${ctx.repoName} / ${branch} ===`);
  console.log(`  基线: ${baseRef}`);
  console.log(`  目录: ${wtDir}`);
  execGit(['worktree', 'add', '-b', branch, wtDir, baseRef], ctx.mainRoot, { inherit: true });

  // 引擎缓存秒级 APFS 零拷贝克隆
  if (ctx.engine === 'unity' && !opts.noCloneLib) {
    const srcLib = path.join(ctx.mainRoot, ctx.engineRel, 'Library');
    const dstLib = path.join(wtDir, ctx.engineRel, 'Library');
    if (apfsCloneDir(srcLib, dstLib, `${ctx.engineRel === '.' ? '' : ctx.engineRel + '/'}Library`)) {
      stripUnityLocks(path.join(wtDir, ctx.engineRel));
    }
  }
  if (!opts.noCloneNm) {
    apfsCloneDir(path.join(ctx.mainRoot, 'node_modules'), path.join(wtDir, 'node_modules'), 'node_modules');
    if (ctx.engineRel !== '.') {
      apfsCloneDir(
        path.join(ctx.mainRoot, ctx.engineRel, 'node_modules'),
        path.join(wtDir, ctx.engineRel, 'node_modules'),
        `${ctx.engineRel}/node_modules`,
      );
    }
  }

  const brokenDeps = checkRelativeFileDeps(wtDir, ctx.engineRel);
  if (brokenDeps.length > 0) {
    console.log('\n⚠️  检测到自定义目录深度导致本地 file:.. 依赖失效（建议保留默认同级目录）：');
    for (const b of brokenDeps) console.log(`  - ${b}`);
  }

  console.log(`\n✅ 隔离工作区就绪！后续流程：`);
  console.log(`   1) 在 ${wtDir} 内完成开发、验证与 git commit`);
  console.log(`   2) 串行合入 main 并推远端：node "${__filename}" land --project "${wtDir}"`);
  console.log(`   3) 绿灯工程合入后自动发体验版：加 --release --desc "<迭代摘要>"`);
}

function cmdLand(opts) {
  const ctx = detectRepoContext(opts.project);
  if (!ctx.isLinkedWorktree) {
    throw new Error(
      `当前目录是主工作区 (${ctx.mainRoot})，land 命令仅用于将并行 worktree 分支串行合入 ${ctx.defaultBranch}。`,
    );
  }
  const taskBranch = execGit(['branch', '--show-current'], ctx.currentRoot).stdout;
  if (!taskBranch || taskBranch === ctx.defaultBranch) {
    throw new Error(`当前 worktree 分支无效 (${taskBranch || 'detached'})，无法合入 ${ctx.defaultBranch}`);
  }

  const wtDirty = getDirtyLines(ctx.currentRoot);
  if (wtDirty.length > 0) {
    throw new Error(
      `当前 worktree 存在 ${wtDirty.length} 处未提交改动，请先 git commit 再执行 land:\n  ${wtDirty.slice(0, 10).join('\n  ')}`,
    );
  }

  const lockDir = path.join(ctx.commonDir, 'wt-locks', 'merge.lock');
  const releaseLock = acquireAtomicLock(
    lockDir,
    { repo: ctx.repoName, branch: taskBranch, worktree: ctx.currentRoot },
    { waitSec: opts.lockWait, staleSec: 1800, label: '合并队列锁' },
  );

  let landedHead = '';
  try {
    console.log(`\n=== [1/5] 串行合入队列已锁定：${taskBranch} → ${ctx.defaultBranch} ===`);

    const mainBranch = execGit(['branch', '--show-current'], ctx.mainRoot).stdout;
    const mainDirty = getDirtyLines(ctx.mainRoot);
    const localMainBlockedReason =
      mainBranch !== ctx.defaultBranch
        ? `主工作区当前不在 ${ctx.defaultBranch}（实际在 ${mainBranch || 'detached'}）`
        : mainDirty.length > 0
          ? `主工作区 (${ctx.mainRoot}) 存在 ${mainDirty.length} 处未提交改动（并发编辑中）`
          : '';

    let remoteOnlyLand = false;
    if (localMainBlockedReason) {
      if (ctx.hasOrigin && !opts.noPush) {
        remoteOnlyLand = true;
        console.log(
          `⚠️  ${localMainBlockedReason}；自动切换「远端直推 Fast-Forward 合入」模式（不触碰主工作区，直接变基并快进推送至 origin/${ctx.defaultBranch}）`,
        );
      } else {
        throw new Error(
          `${localMainBlockedReason}，且未启用远端推送（hasOrigin=${ctx.hasOrigin}, noPush=${opts.noPush}），已熔断拒绝合并：\n  ${mainDirty.slice(0, 8).join('\n  ')}`,
        );
      }
    }

    const originMain = `origin/${ctx.defaultBranch}`;
    let rebaseTarget = ctx.defaultBranch;

    if (ctx.hasOrigin) {
      console.log(`\n=== [2/5] 拉齐远端 ${originMain} ===`);
      execGit(['fetch', 'origin'], remoteOnlyLand ? ctx.currentRoot : ctx.mainRoot, { inherit: true });
      const hasOriginMain =
        execGit(['rev-parse', '--verify', originMain], ctx.currentRoot, { allowFail: true }).status === 0;
      if (remoteOnlyLand) {
        if (!hasOriginMain) {
          throw new Error(`远端不存在 ${originMain}，无法在主工作区脏状态下执行远端快进合入`);
        }
        rebaseTarget = originMain;
      } else if (hasOriginMain) {
        execGit(['merge', '--ff-only', originMain], ctx.mainRoot, { inherit: true });
      }
    } else {
      console.log('\n=== [2/5] 无 origin 远端，基于本地主分支对齐 ===');
    }

    const abBefore = getAheadBehind(ctx.currentRoot, taskBranch, rebaseTarget);
    if (abBefore.ahead === 0) {
      throw new Error(`分支 ${taskBranch} 相对 ${rebaseTarget} 没有新提交，无需合并`);
    }

    console.log(`\n=== [3/5] 将 ${taskBranch} 变基至最新 ${rebaseTarget} (+${abBefore.ahead}/-${abBefore.behind}) ===`);
    const rb = execGit(['rebase', rebaseTarget], ctx.currentRoot, { allowFail: true });
    if (rb.status !== 0) {
      const conflicts = execGit(['diff', '--name-only', '--diff-filter=U'], ctx.currentRoot, { allowFail: true }).stdout;
      execGit(['rebase', '--abort'], ctx.currentRoot, { allowFail: true });
      throw new Error(
        `变基遇到冲突，已自动中止 rebase 保持工作区洁净！\n冲突文件：\n${conflicts || rb.stderr || rb.stdout}\n请在 ${ctx.currentRoot} 手动处理冲突后重新 land。`,
      );
    }

    console.log('\n=== [4/5] 变基后 Fail-Closed 门禁复验 ===');
    if (opts.skipVerify) {
      console.log('⚠️  已按 --skip-verify 跳过变基后复验');
    } else {
      const verifyCmd = opts.verify || detectVerifyCommand(ctx.currentRoot, ctx.engine, ctx.engineRel);
      if (verifyCmd) {
        const code = runShell(verifyCmd, ctx.currentRoot);
        if (code !== 0) {
          throw new Error(`变基后门禁验收失败 (exit ${code}): ${verifyCmd}；已阻止合入 ${rebaseTarget}！`);
        }
      } else {
        console.log('ℹ️  未自动探测到 package.json 验证脚本，跳过（建议通过 --verify 显式传入门禁命令）');
      }
    }

    if (remoteOnlyLand) {
      console.log(`\n=== [5/5] 远端 Fast-Forward 直推 ${originMain}（零触碰脏主工作区）===`);
      execGit(['push', 'origin', `HEAD:refs/heads/${ctx.defaultBranch}`], ctx.currentRoot, { inherit: true });
      execGit(['fetch', 'origin'], ctx.currentRoot, { allowFail: true });
      landedHead = execGit(['rev-parse', '--short', 'HEAD'], ctx.currentRoot).stdout;
      const verifiedInOrigin =
        execGit(['merge-base', '--is-ancestor', 'HEAD', originMain], ctx.currentRoot, { allowFail: true }).status === 0;
      if (!verifiedInOrigin) {
        throw new Error(`推送后校验失败：${originMain} 未包含提交 ${landedHead}`);
      }
      // 若之前推过临时远端任务分支，顺手清理防分支残留
      const remoteTaskRef = execGit(['ls-remote', '--heads', 'origin', taskBranch], ctx.currentRoot, { allowFail: true });
      if (remoteTaskRef.status === 0 && remoteTaskRef.stdout) {
        execGit(['push', 'origin', '--delete', taskBranch], ctx.currentRoot, { allowFail: true });
      }
      if (!opts.keepWt) {
        closeDevToolsForWorktree(ctx.currentRoot);
        execGit(['worktree', 'remove', '--force', ctx.currentRoot], ctx.mainRoot, { inherit: true });
        execGit(['branch', '-D', taskBranch], ctx.mainRoot, { inherit: true });
        execGit(['worktree', 'prune'], ctx.mainRoot, { allowFail: true });
        console.log(`🧹 已清理隔离工作区 ${ctx.currentRoot} 并删除已合入远端主干的分支 ${taskBranch}`);
      }
    } else {
      console.log(`\n=== [5/5] Fast-Forward 合入 ${ctx.defaultBranch}${opts.noPush || !ctx.hasOrigin ? '' : ' 并推送远端'} ===`);
      execGit(['merge', '--ff-only', taskBranch], ctx.mainRoot, { inherit: true });
      landedHead = execGit(['rev-parse', '--short', 'HEAD'], ctx.mainRoot).stdout;

      if (ctx.hasOrigin && !opts.noPush) {
        execGit(['push', 'origin', ctx.defaultBranch], ctx.mainRoot, { inherit: true });
      }

      if (!opts.keepWt) {
        closeDevToolsForWorktree(ctx.currentRoot);
        execGit(['worktree', 'remove', '--force', ctx.currentRoot], ctx.mainRoot, { inherit: true });
        execGit(['branch', '-d', taskBranch], ctx.mainRoot, { inherit: true });
        execGit(['worktree', 'prune'], ctx.mainRoot, { allowFail: true });
        console.log(`🧹 已清理隔离工作区 ${ctx.currentRoot} 并删除分支 ${taskBranch}`);
      }
    }
  } finally {
    releaseLock();
  }

  console.log(
    `\n🎉 合入完成！${ctx.repoName} ${ctx.defaultBranch} @ ${landedHead}${ctx.hasOrigin && !opts.noPush ? ` (已推送 origin/${ctx.defaultBranch})` : ' (仅本地合入)'}`,
  );
  if (getDirtyLines(ctx.mainRoot).length > 0 && ctx.hasOrigin && !opts.noPush) {
    console.log(
      `ℹ️  主工作区 (${ctx.mainRoot}) 当前仍有其他并行任务未提交改动；待其提交后执行 git pull --rebase 即可自动拉齐 ${landedHead}。`,
    );
  }

  if (opts.release) {
    if (getDirtyLines(ctx.mainRoot).length > 0 || execGit(['branch', '--show-current'], ctx.mainRoot).stdout !== ctx.defaultBranch) {
      throw new Error(
        `代码已安全合入 origin/${ctx.defaultBranch} @ ${landedHead}，但主工作区当前不洁净或不在 ${ctx.defaultBranch}，拒绝自动触发微信发版；请待主工作区拉齐洁净后在主目录运行 release_wx.mjs。`,
      );
    }
    if (!fs.existsSync(RELEASE_WX_SCRIPT)) {
      throw new Error(`未找到发版脚本: ${RELEASE_WX_SCRIPT}`);
    }
    console.log('\n=== [Post-Land] 衔接主分支绿灯串行微信发版流水线 ===');
    const relArgs = [RELEASE_WX_SCRIPT, '--project', ctx.mainRoot, '--require-greenlight'];
    if (opts.desc) relArgs.push('--desc', opts.desc);
    const r = spawnSync(process.execPath, relArgs, { cwd: ctx.mainRoot, stdio: 'inherit' });
    if (r.status !== 0) {
      throw new Error(`发版流水线失败 (exit ${r.status})，代码已安全合入 ${ctx.defaultBranch} @ ${landedHead}`);
    }
  }
}

function cmdClean(opts) {
  const ctx = detectRepoContext(opts.project);
  const targets = [];

  if (opts.slug) {
    const wantedBranch = `task/${opts.slug}`;
    const found = ctx.worktrees.slice(1).find((w) => w.branch === wantedBranch || path.basename(w.path).endsWith(`-${opts.slug}`));
    if (!found) throw new Error(`未找到匹配 slug=${opts.slug} 的 worktree`);
    targets.push(found);
  } else if (opts.allMerged) {
    for (const wt of ctx.worktrees.slice(1)) {
      if (!wt.branch) continue;
      const mergedLocal =
        execGit(['merge-base', '--is-ancestor', wt.branch, ctx.defaultBranch], ctx.mainRoot, { allowFail: true }).status === 0;
      const mergedOrigin =
        ctx.hasOrigin &&
        execGit(['merge-base', '--is-ancestor', wt.branch, `origin/${ctx.defaultBranch}`], ctx.mainRoot, { allowFail: true }).status === 0;
      if (mergedLocal || mergedOrigin) targets.push(wt);
    }
  } else {
    throw new Error('clean 请指定 --slug <slug> 或 --all-merged');
  }

  if (targets.length === 0) {
    console.log('ℹ️  没有符合清理条件的 worktree');
    execGit(['worktree', 'prune'], ctx.mainRoot, { allowFail: true });
    return;
  }

  for (const wt of targets) {
    const abs = realpathSafe(wt.path);
    const dirty = getDirtyLines(abs);
    const mergedLocal = wt.branch
      ? execGit(['merge-base', '--is-ancestor', wt.branch, ctx.defaultBranch], ctx.mainRoot, { allowFail: true }).status === 0
      : false;
    const mergedOrigin =
      wt.branch && ctx.hasOrigin
        ? execGit(['merge-base', '--is-ancestor', wt.branch, `origin/${ctx.defaultBranch}`], ctx.mainRoot, { allowFail: true }).status === 0
        : false;
    const merged = mergedLocal || mergedOrigin;
    if ((dirty.length > 0 || !merged) && !opts.force) {
      console.log(`⚠️  跳过 ${wt.branch || abs}（dirty=${dirty.length}, merged=${merged}；强删请加 --force）`);
      continue;
    }
    closeDevToolsForWorktree(abs);
    execGit(['worktree', 'remove', '--force', abs], ctx.mainRoot, { inherit: true });
    if (wt.branch) {
      execGit(['branch', opts.force || mergedOrigin ? '-D' : '-d', wt.branch], ctx.mainRoot, { allowFail: true });
    }
    console.log(`🧹 已清理 worktree: ${abs} (${wt.branch || 'detached'})`);
  }
  execGit(['worktree', 'prune'], ctx.mainRoot, { allowFail: true });
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help || !opts.cmd) {
    usage();
    process.exit(opts.help ? 0 : 1);
  }
  if (opts.cmd === 'status' || opts.cmd === 'list') cmdStatus(opts);
  else if (opts.cmd === 'start') cmdStart(opts);
  else if (opts.cmd === 'land') cmdLand(opts);
  else if (opts.cmd === 'clean') cmdClean(opts);
  else throw new Error(`未知子命令: ${opts.cmd}（支持 status / start / land / clean）`);
}

try {
  main();
} catch (err) {
  console.error(`\n❌ [wt_task] ${err.message || err}`);
  process.exit(1);
}
