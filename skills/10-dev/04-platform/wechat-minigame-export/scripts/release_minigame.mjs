#!/usr/bin/env node
/**
 * 工作室跨项目统一「小游戏自动发版流水线」(微信 + 抖音 一体化 · 共享 CDN · Unity/Tuanjie & PixiJS 双引擎)
 *
 * 一套脚本打通微信 & 抖音，绝不关闭已打开的团结/Unity GUI 编辑器：
 *   [0/4] 主分支守卫 + 项目级跨进程串行锁 + 单一真相源版本号同步（ProjectSettings.bundleVersion & package.json & Loading 封面）
 *   [1/4] 影子工程增量导出（微信走 WxMiniGame.Export；抖音自动注入缓存的官方 TTSDK 隔离影子导出 DyMiniGame.Export，零冲突）
 *   [2/4] 统一共享 CDN 增量上传（微信与抖音共用同一套 CloudBase CDN，首包按 MD5 共存、StreamingAssets/立绘/分享图只传一次）
 *   [3/4] 统一通道上传 upload_minigame.mjs（wx* 走微信 HTTP v2；tt* 走抖音官方 tmg 无头直传并输出测试二维码 PNG）
 *
 * 常用命令：
 *   node release_minigame.mjs --project /path/to/game --platform wx --desc "迭代说明"
 *   node release_minigame.mjs --project /path/to/game --platform dy --desc "抖音测试版" --channel 1
 *   node release_minigame.mjs --project /path/to/game --platform all --desc "双端同步发版"
 *   node release_minigame.mjs --project /path/to/game --platform dy --export-only
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { ensureTtsdk } from './ensure_ttsdk.mjs';
import { prepareWxSync } from './wx_git_sync.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const UPLOAD_MINIGAME_SCRIPT = path.join(__dirname, 'upload_minigame.mjs');
const WX_VERSIONS_DIR = path.join(os.homedir(), '.config', 'wechat-devtools-upload', 'versions');
const DY_VERSIONS_DIR = path.join(os.homedir(), '.config', 'douyin-devtools-upload', 'versions');
const RELEASE_LOCKS_DIR = path.join(os.homedir(), '.config', 'wechat-devtools-upload', 'locks');

function parsePlatformList(raw) {
  const s = (raw || 'wx').toLowerCase().trim();
  if (s === 'all' || s === 'both') return ['wx', 'dy'];
  const items = s.split(',').map((x) => x.trim()).filter(Boolean);
  const out = [];
  for (const x of items) {
    if (x === 'wx' || x === 'wechat') out.push('wx');
    else if (x === 'dy' || x === 'douyin' || x === 'tt') out.push('dy');
    else throw new Error(`不支持的 --platform 值: ${x}（可选 wx / dy / all）`);
  }
  return [...new Set(out.length ? out : ['wx'])];
}

function parseArgs(argv) {
  const args = {
    project: process.cwd(),
    platform: 'wx',
    channel: '',
    ver: '',
    desc: '',
    shadowDir: process.env.WX_SHADOW_DIR || '',
    dyShadowDir: process.env.DY_SHADOW_DIR || '',
    executeMethod: '',
    tuanjieBin: process.env.TUANJIE_BIN || process.env.UNITY_BIN || '',
    skipExport: false,
    skipCdn: false,
    skipUpload: false,
    exportOnly: false,
    preview: false,
    qrOut: '',
    requireGreenlight: false,
    allowBranchRelease: false,
    noWaitLock: false,
    lockWait: 600,
    dryRunGuard: false,
    holdLockMs: 0,
    help: false,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => (i + 1 < argv.length ? argv[++i] : '');
    if (a === '--project' || a === '-p') args.project = next();
    else if (a === '--platform') args.platform = next();
    else if (a === '--channel') args.channel = next();
    else if (a === '--ver' || a === '-v' || a === '--version') args.ver = next();
    else if (a === '--desc' || a === '-d') args.desc = next();
    else if (a === '--shadow-dir') args.shadowDir = next();
    else if (a === '--dy-shadow-dir') args.dyShadowDir = next();
    else if (a === '--execute-method') args.executeMethod = next();
    else if (a === '--tuanjie-bin') args.tuanjieBin = next();
    else if (a === '--qr-out' || a === '-o') args.qrOut = next();
    else if (a === '--skip-export') args.skipExport = true;
    else if (a === '--skip-cdn') args.skipCdn = true;
    else if (a === '--skip-upload') args.skipUpload = true;
    else if (a === '--export-only') args.exportOnly = true;
    else if (a === '--preview') args.preview = true;
    else if (a === '--require-greenlight') args.requireGreenlight = true;
    else if (a === '--allow-branch-release') args.allowBranchRelease = true;
    else if (a === '--no-wait-lock') args.noWaitLock = true;
    else if (a === '--lock-wait') args.lockWait = Math.max(0, Number(next()) || 600);
    else if (a === '--dry-run-guard') args.dryRunGuard = true;
    else if (a === '--hold-lock-ms') args.holdLockMs = Math.max(0, Number(next()) || 0);
    else if (a === '--help' || a === '-h') args.help = true;
  }
  if (args.exportOnly) args.skipUpload = true;
  return args;
}

function realpathSafe(p) {
  try {
    return fs.realpathSync(p);
  } catch {
    return path.resolve(p);
  }
}

function gitProbe(argv, cwd) {
  const r = spawnSync('git', argv, { cwd, encoding: 'utf-8' });
  return { status: r.status ?? 1, stdout: (r.stdout || '').trim(), stderr: (r.stderr || '').trim() };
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

function sleepMs(ms) {
  const sab = new SharedArrayBuffer(4);
  const ia = new Int32Array(sab);
  Atomics.wait(ia, 0, 0, ms);
}

function assertMainReleaseGuard(repoRoot, args, platforms) {
  if (args.allowBranchRelease || args.exportOnly) {
    if (args.allowBranchRelease) {
      console.log('⚠️  已显式开启 --allow-branch-release，跳过主分支/主工作区发版守卫');
    }
    return;
  }
  const top = gitProbe(['rev-parse', '--show-toplevel'], repoRoot);
  if (top.status !== 0) return;

  const gitDirRaw = gitProbe(['rev-parse', '--git-dir'], repoRoot).stdout;
  const commonDirRaw = gitProbe(['rev-parse', '--git-common-dir'], repoRoot).stdout;
  const gitDir = realpathSafe(path.resolve(repoRoot, gitDirRaw));
  const commonDir = realpathSafe(path.resolve(repoRoot, commonDirRaw));
  const branch = gitProbe(['branch', '--show-current'], repoRoot).stdout;

  // 抖音指定独立测试通道 (--channel 1..24) 时不影响主通道，但仍建议主分支发版
  if (gitDir !== commonDir) {
    throw new Error(
      `严禁在并行任务 worktree 直接发版（当前目录=${repoRoot}, 分支=${branch || 'detached'}, 平台=${platforms.join(',')}）！\n` +
        '请先执行 wt_task.mjs land 合入主分支再发版；临时联调可加 --allow-branch-release（抖音建议同时配 --channel 1..24）。',
    );
  }

  let defaultBranch = '';
  const sym = gitProbe(['symbolic-ref', 'refs/remotes/origin/HEAD'], repoRoot);
  if (sym.status === 0 && sym.stdout) {
    const m = sym.stdout.match(/^refs\/remotes\/origin\/(.+)$/);
    if (m) defaultBranch = m[1];
  }
  if (!defaultBranch) {
    for (const cand of ['main', 'master']) {
      if (gitProbe(['show-ref', '--verify', `refs/heads/${cand}`], repoRoot).status === 0) {
        defaultBranch = cand;
        break;
      }
    }
  }
  if (defaultBranch && branch !== defaultBranch) {
    throw new Error(
      `严禁在非主分支直接发版（当前分支=${branch || 'detached'}，默认主分支=${defaultBranch}）！\n` +
        '请先合入主分支再发版；如确需分支真机联调请显式传 --allow-branch-release。',
    );
  }
}

function acquireReleaseLock(repoRoot, args, platforms) {
  const slug = path.basename(repoRoot).replace(/[^a-zA-Z0-9_-]/g, '_');
  const lockDir = path.join(RELEASE_LOCKS_DIR, `${slug}.lock`);
  fs.mkdirSync(RELEASE_LOCKS_DIR, { recursive: true });

  const deadline = Date.now() + args.lockWait * 1000;
  const staleSec = 2700;
  const pollMs = args.lockWait <= 15 ? 250 : 5000;
  let announced = false;

  while (true) {
    try {
      fs.mkdirSync(lockDir);
      fs.writeFileSync(
        path.join(lockDir, 'owner.json'),
        JSON.stringify(
          {
            pid: process.pid,
            repo: slug,
            platforms,
            project: repoRoot,
            desc: args.desc || '',
            host: os.hostname(),
            startedAt: new Date().toISOString(),
          },
          null,
          2,
        ) + '\n',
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

    let holder = null;
    try {
      const raw = JSON.parse(fs.readFileSync(path.join(lockDir, 'owner.json'), 'utf-8'));
      const ageSec = Math.max(0, Math.round((Date.now() - Date.parse(raw.startedAt || 0)) / 1000));
      holder = { ...raw, ageSec, alive: isPidAlive(raw.pid) };
    } catch {
      const stat = fs.existsSync(lockDir) ? fs.statSync(lockDir) : null;
      const ageSec = stat ? Math.max(0, Math.round((Date.now() - stat.mtimeMs) / 1000)) : staleSec + 1;
      holder = { pid: 0, ageSec, alive: false };
    }

    if (!holder.alive || holder.ageSec > staleSec) {
      console.log(`⚠️  检测到陈旧发版锁 (${slug}, pid=${holder.pid}, age=${holder.ageSec}s)，自动回收...`);
      fs.rmSync(lockDir, { recursive: true, force: true });
      continue;
    }

    if (args.noWaitLock || Date.now() >= deadline) {
      throw new Error(
        `项目 ${slug} 已有正在进行的发版任务 (pid=${holder.pid}, age=${holder.ageSec}s, desc="${holder.desc || ''}")，` +
          (args.noWaitLock ? '已按 --no-wait-lock 中止。' : `排队等待 ${args.lockWait}s 超时。`),
      );
    }

    if (!announced) {
      announced = true;
      console.log(
        `⏳ [串行发版队列] 项目 ${slug} 正由 pid=${holder.pid} 发版中，已自动排队等待释放（最多 ${args.lockWait}s）...`,
      );
    }
    sleepMs(pollMs);
  }
}

function run(cmd, argv, cwd) {
  console.log(`\n▶ ${cmd} ${argv.join(' ')}`);
  const r = spawnSync(cmd, argv, { cwd, stdio: 'inherit' });
  if (r.status !== 0) {
    throw new Error(`命令执行失败 (exit ${r.status}): ${cmd} ${argv.join(' ')}`);
  }
}

function compareSemver(a, b) {
  const pa = a.split('.').map(Number);
  const pb = b.split('.').map(Number);
  for (let i = 0; i < 3; i++) {
    if ((pa[i] || 0) !== (pb[i] || 0)) return (pa[i] || 0) - (pb[i] || 0);
  }
  return 0;
}

function readProjectEditorVersion(engineRoot) {
  if (!engineRoot) return '';
  const pv = path.join(engineRoot, 'ProjectSettings', 'ProjectVersion.txt');
  if (!fs.existsSync(pv)) return '';
  try {
    const raw = fs.readFileSync(pv, 'utf-8');
    const m = raw.match(/^\s*m_EditorVersion:\s*(\S+)/m);
    return m ? m[1].trim() : '';
  } catch {
    return '';
  }
}

function compareVersionNamesDesc(a, b) {
  return b.localeCompare(a, undefined, { numeric: true, sensitivity: 'base' });
}

function resolveTuanjieBinary(explicit, engineRoot = '') {
  if (explicit && fs.existsSync(explicit)) return explicit;

  const projectVer = readProjectEditorVersion(engineRoot);
  const hubRoots = [
    { root: '/Applications/Tuanjie/Hub/Editor', app: 'Tuanjie.app', bin: 'Tuanjie' },
    { root: '/Applications/Unity/Hub/Editor', app: 'Unity.app', bin: 'Unity' },
  ];

  // 1. 优先按工程 ProjectVersion.txt 精确匹配 Tuanjie Hub / Unity Hub 版本
  if (projectVer) {
    for (const h of hubRoots) {
      const exact = path.join(h.root, projectVer, h.app, 'Contents', 'MacOS', h.bin);
      if (fs.existsSync(exact)) return exact;
    }
  }

  // 2. 兼容独立安装的 /Applications/Tuanjie/Tuanjie.app
  const standaloneTuanjie = '/Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie';
  if (fs.existsSync(standaloneTuanjie)) return standaloneTuanjie;

  // 3. 按自然版本号倒序扫描 Tuanjie Hub / Unity Hub（确保 2022.3.62t18 > 2022.3.62t8）
  for (const h of hubRoots) {
    if (!fs.existsSync(h.root)) continue;
    const dirs = fs.readdirSync(h.root).sort(compareVersionNamesDesc);
    for (const d of dirs) {
      const bin = path.join(h.root, d, h.app, 'Contents', 'MacOS', h.bin);
      if (fs.existsSync(bin)) return bin;
    }
  }
  return '';
}

function detectEngine(repoRoot) {
  if (fs.existsSync(path.join(repoRoot, 'ProjectSettings', 'ProjectVersion.txt'))) {
    return { engine: 'unity', engineRoot: repoRoot };
  }
  if (fs.existsSync(path.join(repoRoot, 'unity', 'ProjectSettings', 'ProjectVersion.txt'))) {
    return { engine: 'unity', engineRoot: path.join(repoRoot, 'unity') };
  }
  if (fs.existsSync(path.join(repoRoot, 'package.json'))) {
    return { engine: 'pixi', engineRoot: repoRoot };
  }
  throw new Error(`无法识别工程引擎类型（未找到 ProjectSettings/ProjectVersion.txt 或 package.json）: ${repoRoot}`);
}

function findFileRecursive(dir, filename, maxDepth = 5, depth = 0) {
  if (depth > maxDepth || !fs.existsSync(dir)) return '';
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    if (ent.name.startsWith('.') || ent.name === 'Library' || ent.name === 'node_modules') continue;
    const full = path.join(dir, ent.name);
    if (ent.isFile() && ent.name === filename) return full;
    if (ent.isDirectory()) {
      const found = findFileRecursive(full, filename, maxDepth, depth + 1);
      if (found) return found;
    }
  }
  return '';
}

function detectUnityExportMethod(engineRoot, platform, explicit) {
  if (explicit) return explicit;
  const file = platform === 'dy' ? 'DyMiniGame.cs' : 'WxMiniGame.cs';
  const cls = platform === 'dy' ? 'DyMiniGame' : 'WxMiniGame';
  const cs = findFileRecursive(path.join(engineRoot, 'Assets'), file, 5);
  if (!cs) {
    throw new Error(`未在 ${engineRoot}/Assets 下找到 ${file}，请先创建或通过 --execute-method 指定导出方法`);
  }
  const src = fs.readFileSync(cs, 'utf-8');
  const nsMatch = src.match(/^\s*namespace\s+([A-Za-z0-9_.]+)/m);
  return nsMatch ? `${nsMatch[1]}.${cls}.Export` : `${cls}.Export`;
}

function findExportDir(repoRoot, engineRoot, platform) {
  const candidates =
    platform === 'dy'
      ? [
          path.join(engineRoot, 'douyin-minigame'),
          path.join(repoRoot, 'douyin-minigame'),
          path.join(repoRoot, 'build', 'douyin'),
        ]
      : [
          path.join(engineRoot, 'wechat-minigame', 'minigame'),
          path.join(repoRoot, 'wechat-minigame', 'minigame'),
          path.join(repoRoot, 'build', 'wechat'),
          path.join(repoRoot, 'dist-wx'),
          path.join(repoRoot, 'build-wx'),
          path.join(repoRoot, 'minigame'),
          repoRoot,
        ];
  for (const c of candidates) {
    if (fs.existsSync(path.join(c, 'project.config.json'))) return c;
  }
  return candidates[0];
}

function readAppIds(repoRoot, engineRoot) {
  const ids = [];
  for (const p of ['wx', 'dy']) {
    const dir = findExportDir(repoRoot, engineRoot, p);
    const cfg = path.join(dir, 'project.config.json');
    if (fs.existsSync(cfg)) {
      try {
        const id = String(JSON.parse(fs.readFileSync(cfg, 'utf-8')).appid || '').trim();
        if (id) ids.push({ platform: p, appid: id });
      } catch {}
    }
  }
  const dyPlatCfg = path.join(repoRoot, 'platform', 'douyin', 'project.config.json');
  if (fs.existsSync(dyPlatCfg) && !ids.some((x) => x.platform === 'dy')) {
    try {
      const id = String(JSON.parse(fs.readFileSync(dyPlatCfg, 'utf-8')).appid || '').trim();
      if (id) ids.push({ platform: 'dy', appid: id });
    } catch {}
  }
  return ids;
}

function resolveNextVersion(repoRoot, engineRoot, engine, explicitVer) {
  if (explicitVer) {
    const clean = explicitVer.trim().replace(/^v/i, '');
    if (!/^\d+\.\d+\.\d+$/.test(clean)) throw new Error(`版本号格式需为 X.Y.Z: ${explicitVer}`);
    return clean;
  }
  let highest = '1.0.0';
  const bumpCheck = (v) => {
    if (v && /^\d+\.\d+\.\d+$/.test(v) && compareSemver(v, highest) > 0) highest = v;
  };
  const ps = path.join(engineRoot, 'ProjectSettings', 'ProjectSettings.asset');
  if (fs.existsSync(ps)) {
    const m = fs.readFileSync(ps, 'utf-8').match(/^\s*bundleVersion:\s*v?(\d+\.\d+\.\d+)/m);
    if (m) bumpCheck(m[1]);
  }
  const pkg = path.join(repoRoot, 'package.json');
  if (fs.existsSync(pkg)) {
    try {
      bumpCheck(String(JSON.parse(fs.readFileSync(pkg, 'utf-8')).version || '').replace(/^v/i, ''));
    } catch {}
  }
  for (const { platform, appid } of readAppIds(repoRoot, engineRoot)) {
    const recDir = platform === 'dy' ? DY_VERSIONS_DIR : WX_VERSIONS_DIR;
    const recFile = path.join(recDir, `${appid}.json`);
    if (fs.existsSync(recFile)) {
      try {
        bumpCheck(String(JSON.parse(fs.readFileSync(recFile, 'utf-8')).version || ''));
      } catch {}
    }
  }
  const [maj, min, pat] = highest.split('.').map(Number);
  return `${maj}.${min}.${pat + 1}`;
}

function syncVersionToProject(repoRoot, engineRoot, ver) {
  const ps = path.join(engineRoot, 'ProjectSettings', 'ProjectSettings.asset');
  if (fs.existsSync(ps)) {
    const raw = fs.readFileSync(ps, 'utf-8');
    const next = raw.replace(/^(\s*bundleVersion:\s*).*$/m, `$1${ver}`);
    if (next !== raw) {
      fs.writeFileSync(ps, next, 'utf-8');
      console.log(`✅ 已同步 ProjectSettings.bundleVersion = ${ver}`);
    }
  }
  const pkgPath = path.join(repoRoot, 'package.json');
  if (fs.existsSync(pkgPath)) {
    const raw = fs.readFileSync(pkgPath, 'utf-8');
    const next = raw.replace(/^(\s*"version"\s*:\s*")[^"]*(")/m, `$1${ver}$2`);
    if (next !== raw) {
      fs.writeFileSync(pkgPath, next, 'utf-8');
      console.log(`✅ 已同步 package.json version = ${ver}`);
    }
  }
}

function composeLoadingCoverIfConfigured(repoRoot, engineRoot, ver) {
  const loadingCfg = path.join(engineRoot, 'loading-cover.json');
  if (!fs.existsSync(loadingCfg)) return;
  try {
    const parsed = JSON.parse(fs.readFileSync(loadingCfg, 'utf-8'));
    if (!parsed || !parsed.kvPath) {
      console.log('ℹ️ loading-cover.json 未声明 kvPath，跳过通用合成器（沿用工程自带封面脚本）');
      return;
    }
  } catch {
    return;
  }
  const candidates = [
    path.resolve(__dirname, '../../../02-engine/minigame-ui-ux/scripts/compose_loading_cover.py'),
    path.join(os.homedir(), '.gemini/config/plugins/game-skills/skills/minigame-ui-ux/scripts/compose_loading_cover.py'),
  ];
  const compositor = candidates.find((p) => fs.existsSync(p));
  if (!compositor) return;
  const pyBin = fs.existsSync('/usr/bin/python3') ? '/usr/bin/python3' : 'python3';
  run(pyBin, [compositor, '--config', loadingCfg, '--base-dir', engineRoot, '--version', ver, '--skip-game-js'], repoRoot);
}

function resolveShadowDir(repoRoot, platform, args, glData) {
  if (platform === 'dy' && args.dyShadowDir) return args.dyShadowDir;
  if (platform === 'wx' && args.shadowDir) return args.shadowDir;
  const slug = path.basename(repoRoot).replace(/[^a-zA-Z0-9_-]/g, '_');
  const shadowBase =
    process.platform === 'darwin'
      ? path.join(os.homedir(), 'Library', 'Caches', 'studio-minigame-shadows')
      : path.join(os.homedir(), '.cache', 'studio-minigame-shadows');
  if (platform === 'wx') {
    const glShadow = glData?.autoPublishOnDevIteration?.shadowDir;
    // 禁止沿用 /tmp 下的旧影子目录（macOS 定时清理 /tmp 会静默删毁 Library/Artifacts 导致微信包缺图！）
    if (glShadow && typeof glShadow === 'string' && !glShadow.startsWith('/tmp/') && !glShadow.startsWith('/private/tmp/')) {
      return glShadow;
    }
    return path.join(shadowBase, `${slug}_wx_shadow`);
  }
  return path.join(shadowBase, `${slug}_dy_shadow`);
}

function listDiskResourcesArtImages(engineRoot) {
  const artRoot = path.join(engineRoot, 'Assets', 'Resources', 'Art');
  if (!fs.existsSync(artRoot)) return [];
  const exts = new Set(['.png', '.jpg', '.jpeg']);
  const results = [];
  const walk = (dir) => {
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      if (ent.name.startsWith('.')) continue;
      const full = path.join(dir, ent.name);
      if (ent.isDirectory()) walk(full);
      else if (ent.isFile() && exts.has(path.extname(ent.name).toLowerCase())) {
        const rel = path.relative(engineRoot, full).split(path.sep).join('/');
        results.push(rel);
      }
    }
  };
  walk(artRoot);
  return results.sort();
}

function auditUnityExportResourcesCompleteness(engineRoot, logFile) {
  const diskImages = listDiskResourcesArtImages(engineRoot);
  if (!fs.existsSync(logFile)) {
    return { ok: true, diskCount: diskImages.length, packedCount: 0, missingImages: [], missingArtifactsCount: 0 };
  }
  const txt = fs.readFileSync(logFile, 'utf-8');
  let missingArtifactsCount = 0;
  for (const m of txt.matchAll(/Unregistered\s+(\d+)\s+artifacts?\s+that\s+had\s+missing\s+hashed\s+content\s+file/gi)) {
    missingArtifactsCount += Number(m[1] || 0);
  }
  if (diskImages.length === 0) {
    return {
      ok: missingArtifactsCount === 0,
      diskCount: 0,
      packedCount: 0,
      missingImages: [],
      missingArtifactsCount,
    };
  }
  const reportIdx = txt.lastIndexOf('Build Report');
  const reportText = reportIdx >= 0 ? txt.slice(reportIdx) : '';
  const packedSet = new Set();
  for (const m of reportText.matchAll(/^\s*[\d.]+\s+[kmg]?b\s+[\d.]+%\s+(Assets\/Resources\/Art\/[^\r\n]+)/gim)) {
    packedSet.add(m[1].trim());
  }
  // 仅当日志含 Build Report 明细时按逐文件精确比对；若含缺失 hashed artifact 也一律拦截
  const hasDetailList = packedSet.size > 0;
  const missingImages = hasDetailList ? diskImages.filter((rel) => !packedSet.has(rel)) : [];
  const ok = missingArtifactsCount === 0 && (!hasDetailList || missingImages.length === 0);
  return {
    ok,
    diskCount: diskImages.length,
    packedCount: packedSet.size,
    missingImages,
    missingArtifactsCount,
    hasDetailList,
  };
}

function rewriteShadowManifestFileDeps(engineRoot, shadowDir, extraDeps = {}) {
  const shadowManifest = path.join(shadowDir, 'Packages', 'manifest.json');
  if (!fs.existsSync(shadowManifest)) return;
  const data = JSON.parse(fs.readFileSync(shadowManifest, 'utf-8'));
  const deps = data.dependencies || {};
  let changed = false;
  for (const [k, v] of Object.entries(deps)) {
    if (typeof v === 'string' && v.startsWith('file:.')) {
      const rel = v.slice('file:'.length);
      const abs = path.resolve(engineRoot, 'Packages', rel);
      deps[k] = `file:${abs}`;
      changed = true;
    }
  }
  for (const [k, v] of Object.entries(extraDeps)) {
    if (deps[k] !== v) {
      deps[k] = v;
      changed = true;
    }
  }
  if (changed) {
    data.dependencies = deps;
    fs.writeFileSync(shadowManifest, JSON.stringify(data, null, 2) + '\n', 'utf-8');
    console.log('✅ 已同步影子工程 manifest.json 依赖路径' + (Object.keys(extraDeps).length ? ` (+${Object.keys(extraDeps).join(', ')})` : ''));
  }
}

function stripWxAsmdefRefsInShadow(shadowAssetsDir) {
  const walk = (dir) => {
    if (!fs.existsSync(dir)) return;
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, ent.name);
      if (ent.isDirectory()) walk(full);
      else if (ent.isFile() && ent.name.endsWith('.asmdef')) {
        try {
          const obj = JSON.parse(fs.readFileSync(full, 'utf-8'));
          if (Array.isArray(obj.references) && obj.references.includes('Wx')) {
            obj.references = obj.references.filter((r) => r !== 'Wx');
            fs.writeFileSync(full, JSON.stringify(obj, null, 2) + '\n', 'utf-8');
            console.log(`  [dy-shadow] 已剥离 ${path.relative(shadowAssetsDir, full)} 中的 Wx 引用（隔离 WX/TT SDK 零冲突）`);
          }
        } catch {}
      }
    }
  };
  walk(shadowAssetsDir);
}

function seedShadowLibraryApfs(engineRoot, shadowDir) {
  const dstLib = path.join(shadowDir, 'Library');
  const srcLib = path.join(engineRoot, 'Library');
  if (fs.existsSync(dstLib) || !fs.existsSync(srcLib) || process.platform !== 'darwin') return;
  console.log(`⚡ 首次创建影子工程，正在通过 macOS APFS 零拷贝克隆 Library 加速导入...`);
  const r = spawnSync('cp', ['-c', '-R', srcLib, dstLib], { encoding: 'utf-8' });
  if (r.status !== 0) {
    fs.rmSync(dstLib, { recursive: true, force: true });
    console.log(`ℹ️  APFS 零拷贝未生效，将由团结按需生成 Library`);
  }
}

function findUnifiedCdnScript(repoRoot, engineRoot) {
  const candidates = [
    path.join(repoRoot, 'scripts', 'upload-unity-cdn.mjs'),
    path.join(repoRoot, 'scripts', 'upload-unity-wx-cdn.mjs'),
    path.join(engineRoot, 'tools', 'upload_cdn.mjs'),
    path.join(repoRoot, 'tools', 'upload_cdn.mjs'),
    path.join(repoRoot, 'scripts', 'upload_cdn.mjs'),
    path.join(repoRoot, 'scripts', 'upload_cdn.js'),
  ];
  return candidates.find((p) => fs.existsSync(p)) || '';
}

async function exportUnityPlatform(repoRoot, engineRoot, platform, targetVer, args, glData) {
  const tuanjie = resolveTuanjieBinary(args.tuanjieBin, engineRoot);
  if (!tuanjie) throw new Error('未找到团结/Unity 编辑器二进制，请设置 TUANJIE_BIN 或 --tuanjie-bin');
  const executeMethod = detectUnityExportMethod(engineRoot, platform, args.executeMethod);
  const shadowDir = resolveShadowDir(repoRoot, platform, args, glData);
  fs.mkdirSync(shadowDir, { recursive: true });
  seedShadowLibraryApfs(engineRoot, shadowDir);

  const label = platform === 'dy' ? '抖音小游戏' : '微信小游戏';
  console.log(`\n=== [1/3] 影子工程导出${label}（GUI 编辑器无需关闭）===\n  Shadow: ${shadowDir}\n  Method: ${executeMethod}`);

  const excludes = [
    '--exclude=Library',
    '--exclude=Temp',
    '--exclude=Build',
    '--exclude=Builds',
    '--exclude=wechat-minigame',
    '--exclude=douyin-minigame',
    '--exclude=Logs',
    '--exclude=.git',
    '--exclude=tmp',
    '--exclude=scripts',
  ];
  if (platform === 'dy') {
    excludes.push(
      '--exclude=Assets/WX-WASM-SDK-V2',
      '--exclude=Assets/WX-WASM-SDK-V2.meta',
      '--exclude=Packages/com.qq.weixin.minigame',
      '--exclude=Packages/com.bytedance.starksdk',
      '--exclude=Packages/com.bytedance.ttsdk',
    );
  }
  run('rsync', ['-a', '--delete', ...excludes, `${engineRoot}/`, `${shadowDir}/`], repoRoot);

  if (platform === 'dy') {
    const ttsdkPath = await ensureTtsdk();
    // 关键实证：团结 2022.3 在 WeixinMiniGame 模式下会自动屏蔽名为 com.bytedance.starksdk 的内置子平台包，
    // 且只读 file: 依赖在 zip 缺 .meta 时会跳过加载 dll；以嵌入式包挂载为 Packages/com.bytedance.ttsdk 即可零冲突全量加载！
    const embeddedDst = path.join(shadowDir, 'Packages', 'com.bytedance.ttsdk');
    fs.rmSync(path.join(shadowDir, 'Packages', 'com.bytedance.starksdk'), { recursive: true, force: true });
    fs.mkdirSync(embeddedDst, { recursive: true });
    run('rsync', ['-a', '--delete', `${ttsdkPath}/`, `${embeddedDst}/`], repoRoot);
    const embeddedPkg = path.join(embeddedDst, 'package.json');
    if (fs.existsSync(embeddedPkg)) {
      const pj = JSON.parse(fs.readFileSync(embeddedPkg, 'utf-8'));
      if (pj.name !== 'com.bytedance.ttsdk') {
        pj.name = 'com.bytedance.ttsdk';
        fs.writeFileSync(embeddedPkg, JSON.stringify(pj, null, 2) + '\n', 'utf-8');
      }
    }
    console.log('✅ 已在抖音影子工程嵌入式挂载官方字节 TTSDK -> Packages/com.bytedance.ttsdk');
    stripWxAsmdefRefsInShadow(path.join(shadowDir, 'Assets'));
    // 移除影子 manifest 中的微信/旧 starksdk 依赖
    const shadowManifest = path.join(shadowDir, 'Packages', 'manifest.json');
    if (fs.existsSync(shadowManifest)) {
      const mData = JSON.parse(fs.readFileSync(shadowManifest, 'utf-8'));
      if (mData.dependencies) {
        delete mData.dependencies['com.qq.weixin.minigame'];
        delete mData.dependencies['com.bytedance.starksdk'];
      }
      fs.writeFileSync(shadowManifest, JSON.stringify(mData, null, 2) + '\n', 'utf-8');
    }
  }
  rewriteShadowManifestFileDeps(engineRoot, shadowDir);

  // 拷贝可选导出后补丁脚本到影子根目录
  for (const patchName of ['patch-unity-wx-export.py', 'patch-unity-dy-export.py']) {
    const srcPatch = path.join(repoRoot, 'scripts', patchName);
    if (fs.existsSync(srcPatch)) {
      fs.mkdirSync(path.join(shadowDir, 'scripts'), { recursive: true });
      fs.copyFileSync(srcPatch, path.join(shadowDir, 'scripts', patchName));
    }
  }

  for (const lock of ['Temp/UnityLockfile', 'Library/ArtifactDB-lock', 'Library/SourceAssetDB-lock', 'Library/ShaderCache.db-lock']) {
    const f = path.join(shadowDir, lock);
    if (fs.existsSync(f)) fs.unlinkSync(f);
  }

  const logDir = path.join(repoRoot, 'tmp', 'release_gate');
  fs.mkdirSync(logDir, { recursive: true });
  const logFile = path.join(logDir, `${platform}_export_v${targetVer.replace(/\./g, '_')}.log`);
  const runTuanjieExport = (targetLog) => {
    for (const lock of ['Temp/UnityLockfile', 'Library/ArtifactDB-lock', 'Library/SourceAssetDB-lock', 'Library/ShaderCache.db-lock']) {
      const f = path.join(shadowDir, lock);
      if (fs.existsSync(f)) fs.unlinkSync(f);
    }
    try {
      run(
        tuanjie,
        [
          '-batchmode',
          '-nographics',
          '-quit',
          '-buildTarget',
          'WeixinMiniGame',
          '-projectPath',
          shadowDir,
          '-executeMethod',
          executeMethod,
          '-logFile',
          targetLog,
        ],
        repoRoot,
      );
    } catch (err) {
      if (fs.existsSync(targetLog)) {
        const tail = fs.readFileSync(targetLog, 'utf-8').split('\n').slice(-80).join('\n');
        console.error(`\n[导出日志末尾 80 行: ${targetLog}]\n${tail}`);
      }
      throw err;
    }
  };

  runTuanjieExport(logFile);

  // 强制完整性门禁：检测影子 Library 缓存损坏或 Assets/Resources/Art 漏打图；异常时自动销毁影子 Library 纯净重导一次，仍不完整则 Fail-Closed 阻断发版！
  let audit = auditUnityExportResourcesCompleteness(engineRoot, logFile);
  if (!audit.ok) {
    console.warn(
      `\n⚠️  [Shadow Library 完整性告警] 检测到导出资产异常：` +
        `missingArtifacts=${audit.missingArtifactsCount}, Resources/Art=${audit.packedCount}/${audit.diskCount} (缺失 ${audit.missingImages.length} 张)` +
        (audit.missingImages.length ? `\n   示例缺失: ${audit.missingImages.slice(0, 8).join(', ')}` : '') +
        `\n   正在清空影子工程 Library 并执行 100% 纯净重导自愈...`,
    );
    fs.rmSync(path.join(shadowDir, 'Library'), { recursive: true, force: true });
    fs.rmSync(path.join(shadowDir, 'Temp'), { recursive: true, force: true });
    runTuanjieExport(logFile);
    audit = auditUnityExportResourcesCompleteness(engineRoot, logFile);
    if (!audit.ok) {
      throw new Error(
        `[Fail-Closed 阻断] 纯净重导后仍检测到美术资产缺失：` +
          `missingArtifacts=${audit.missingArtifactsCount}, Resources/Art=${audit.packedCount}/${audit.diskCount} ` +
          `(缺失 ${audit.missingImages.length} 张，如: ${audit.missingImages.slice(0, 10).join(', ')})。严禁上传残缺包体！`,
      );
    }
  }
  if (audit.diskCount > 0 && audit.hasDetailList) {
    console.log(`✅ [Resources/Art 完整性门禁] ${audit.packedCount}/${audit.diskCount} (100.0%) 美术原图已完整打入首包，0 缺失缓存产物`);
  }

  const outRel = platform === 'dy' ? 'douyin-minigame' : 'wechat-minigame';
  fs.mkdirSync(path.join(engineRoot, outRel), { recursive: true });
  run('rsync', ['-a', '--delete', `${shadowDir}/${outRel}/`, `${engineRoot}/${outRel}/`], repoRoot);

  // 微信分包目录权限与时间戳刷新：防止已打开的微信开发者工具在 rsync --delete 后文件索引脱节漏打 wasmcode/*.wasm.br
  if (platform === 'wx') {
    const wasmDir = path.join(engineRoot, outRel, 'minigame', 'wasmcode');
    if (fs.existsSync(wasmDir)) {
      const now = new Date();
      for (const ent of fs.readdirSync(wasmDir, { withFileTypes: true })) {
        if (!ent.isFile()) continue;
        const fp = path.join(wasmDir, ent.name);
        try {
          if ((fs.statSync(fp).mode & 0o777) === 0o600) fs.chmodSync(fp, 0o644);
          fs.utimesSync(fp, now, now);
        } catch {}
      }
    }
  }

  const shadowSa = path.join(shadowDir, 'Assets', 'StreamingAssets');
  if (fs.existsSync(shadowSa)) {
    fs.mkdirSync(path.join(engineRoot, 'Assets', 'StreamingAssets'), { recursive: true });
    run('rsync', ['-a', '--delete', `${shadowSa}/`, `${engineRoot}/Assets/StreamingAssets/`], repoRoot);
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    console.log(
      '用法: node release_minigame.mjs --project <工程目录> [--platform wx|dy|all] [--channel 1..24] [--ver X.Y.Z] [--desc "迭代说明"] [--export-only] [--skip-export] [--skip-cdn] [--preview] [--require-greenlight] [--allow-branch-release]',
    );
    process.exit(0);
  }

  const platforms = parsePlatformList(args.platform);
  const repoRoot = path.resolve(args.project);
  if (!fs.existsSync(repoRoot)) {
    throw new Error(`工程目录不存在: ${repoRoot}`);
  }

  assertMainReleaseGuard(repoRoot, args, platforms);

  const glPath = path.join(repoRoot, 'docs', 'release-greenlight.json');
  let glData = null;
  if (fs.existsSync(glPath)) {
    try {
      glData = JSON.parse(fs.readFileSync(glPath, 'utf-8'));
    } catch {}
  }
  if (args.requireGreenlight && !(glData && glData.greenlight === true)) {
    console.log(`[release_minigame] 项目 ${path.basename(repoRoot)} 尚未点亮品质绿灯，跳过自动发版。`);
    process.exit(0);
  }

  const releaseLock = acquireReleaseLock(repoRoot, args, platforms);
  try {
    const { engine, engineRoot } = detectEngine(repoRoot);
    let targetVer = args.ver ? args.ver.trim().replace(/^v/i, '') : '';

    if (args.dryRunGuard) {
      targetVer = resolveNextVersion(repoRoot, engineRoot, engine, args.ver);
      if (args.holdLockMs > 0) sleepMs(args.holdLockMs);
      console.log(
        `✅ [dry-run-guard] 主分支守卫与串行发版锁校验通过 (repo=${path.basename(repoRoot)}, engine=${engine}, platforms=${platforms.join(',')}, nextVer=v${targetVer})`,
      );
      return;
    }

    const syncWx = prepareWxSync(repoRoot, engineRoot, args, platforms);
    if (!args.skipExport) {
      targetVer = resolveNextVersion(repoRoot, engineRoot, engine, args.ver);
      console.log(
        `=== [0/3] 四端版本号统一同步：v${targetVer} (${path.basename(repoRoot)} / ${engine} / 平台=${platforms.join('+')}) ===`,
      );
      syncVersionToProject(repoRoot, engineRoot, targetVer);
      composeLoadingCoverIfConfigured(repoRoot, engineRoot, targetVer);

      for (const p of platforms) {
        if (engine === 'unity') {
          await exportUnityPlatform(repoRoot, engineRoot, p, targetVer, args, glData);
        } else {
          const pkg = JSON.parse(fs.readFileSync(path.join(repoRoot, 'package.json'), 'utf-8'));
          const scripts = pkg.scripts || {};
          const buildScript =
            p === 'dy'
              ? scripts['build:dy']
                ? 'build:dy'
                : scripts['build:douyin']
                  ? 'build:douyin'
                  : 'build'
              : scripts['build:wx']
                ? 'build:wx'
                : scripts['build:wechat']
                  ? 'build:wechat'
                  : 'build';
          console.log(`\n=== [1/3] 构建 PixiJS / TS ${p === 'dy' ? '抖音' : '微信'}小游戏包 (${buildScript}) ===`);
          run('npm', ['run', buildScript], repoRoot);
        }
      }
    } else {
      console.log('=== [1/3] 跳过导出（使用现有导出目录）===');
    }

    // Complete the source handoff even if CDN or platform upload later fails.
    if (syncWx && !args.skipExport && engine === 'unity') {
      run(process.execPath, [path.join(__dirname, 'verify_minigame_export.mjs'),
        '--project', findExportDir(repoRoot, engineRoot, 'wx'), '--repo', repoRoot, '--skip-cdn'], repoRoot);
    }
    syncWx?.(targetVer);

    // 微信与抖音共享同一套 CloudBase CDN，只上传一次！
    if (!args.skipCdn) {
      const cdnScript = findUnifiedCdnScript(repoRoot, engineRoot);
      if (cdnScript) {
        console.log(`\n=== [2/3] 统一共享 CDN 增量上传 (${path.relative(repoRoot, cdnScript)}) ===`);
        run(process.execPath, [cdnScript], repoRoot);
      } else {
        console.log('\n=== [2/3] 未检出 CDN 上传脚本，跳过 ===');
      }
    } else {
      console.log('\n=== [2/3] 已按参数跳过 CDN 上传 ===');
    }

    if (!args.skipUpload) {
      for (const p of platforms) {
        const exportDir = findExportDir(repoRoot, engineRoot, p);
        console.log(`\n=== [3/3] 统一自动上传 ${p === 'dy' ? '抖音' : '微信'}小游戏 (${exportDir}) ===`);
        const upArgs = [UPLOAD_MINIGAME_SCRIPT, '--project', exportDir, '--platform', p];
        if (targetVer) upArgs.push('--ver', targetVer);
        if (args.desc) upArgs.push('--desc', args.desc);
        if (p === 'dy' && args.channel) upArgs.push('--channel', args.channel);
        if (args.qrOut) upArgs.push('--qr-out', args.qrOut);
        run(process.execPath, upArgs, repoRoot);

        if (args.preview && p === 'wx') {
          const qrOut =
            args.qrOut || path.join(repoRoot, 'tmp', 'release_gate', 'wechat_preview_qr.png');
          fs.mkdirSync(path.dirname(qrOut), { recursive: true });
          run(
            process.execPath,
            [UPLOAD_MINIGAME_SCRIPT, '--project', exportDir, '--platform', p, '--preview', '--qr-out', qrOut],
            repoRoot,
          );
        }
      }
    }

    console.log(
      `\n🎉 统一小游戏自动发版全流程完成！（项目=${path.basename(repoRoot)} · 平台=${platforms.join('+')} · 版本=v${targetVer || 'auto'}）`,
    );
    if (platforms.includes('dy')) {
      console.log(
        '👉 抖音测试版与测试二维码已自动同步至「GameOS Web / 幸运呱管理小程序 · 版本管理」；提审与发外网严格由负责人手动触发。',
      );
    }
  } finally {
    releaseLock();
  }
}

main().catch((err) => {
  console.error(`\n❌ 发版流程中止：${err?.message || err}`);
  process.exit(1);
});
