#!/usr/bin/env node
/**
 * 工作室跨项目通用「一键微信小游戏 Dev 自动发版流水线」(Zero-Hardcode · Unity/Tuanjie & PixiJS 双引擎支持)
 *
 * 完整执行 4 步闭环（绝不关闭已打开的团结/Unity GUI 编辑器）：
 *   [0/3] 四端版本号单一真相源同步：自动递增 X.Y.(Z+1) 并回写 ProjectSettings.bundleVersion / package.json
 *   [1/3] 影子工程增量导出微信小游戏（自动探测 WxMiniGame.Export、自动改写相对 file:.. UPM 路径、拷回 wechat-minigame/）
 *   [2/3] 增量上传首包 + StreamingAssets 至 CDN 并验证 HTTP 200
 *   [3/3] 经微信开发者工具官方 HTTP v2 服务端口直传微信公众平台（同一版本号，可选 --preview 出真机预览码）
 *
 * 常用命令：
 *   node release_wx.mjs --project /path/to/game --desc "feat: 迭代说明"
 *   node release_wx.mjs --project /path/to/game --ver 1.1.0 --desc "里程碑版本"
 *   node release_wx.mjs --project /path/to/game --skip-export --desc "仅补传CDN与微信"
 *   node release_wx.mjs --project /path/to/game --require-greenlight --desc "绿灯项目自动发版"
 */
import fs from 'fs';
import os from 'os';
import path from 'path';
import { spawnSync } from 'child_process';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const UPLOAD_WX_SCRIPT = path.join(__dirname, 'upload_wx.mjs');
const VERSIONS_DIR = path.join(os.homedir(), '.config', 'wechat-devtools-upload', 'versions');

function parseArgs(argv) {
  const args = {
    project: process.cwd(),
    ver: '',
    desc: '',
    shadowDir: process.env.WX_SHADOW_DIR || '',
    executeMethod: '',
    tuanjieBin: process.env.TUANJIE_BIN || process.env.UNITY_BIN || '',
    skipExport: false,
    skipCdn: false,
    skipUpload: false,
    preview: false,
    qrOut: '',
    requireGreenlight: false,
    help: false,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => (i + 1 < argv.length ? argv[++i] : '');
    if (a === '--project' || a === '-p') args.project = next();
    else if (a === '--ver' || a === '-v' || a === '--version') args.ver = next();
    else if (a === '--desc' || a === '-d') args.desc = next();
    else if (a === '--shadow-dir') args.shadowDir = next();
    else if (a === '--execute-method') args.executeMethod = next();
    else if (a === '--tuanjie-bin') args.tuanjieBin = next();
    else if (a === '--qr-out') args.qrOut = next();
    else if (a === '--skip-export') args.skipExport = true;
    else if (a === '--skip-cdn') args.skipCdn = true;
    else if (a === '--skip-upload') args.skipUpload = true;
    else if (a === '--preview') args.preview = true;
    else if (a === '--require-greenlight') args.requireGreenlight = true;
    else if (a === '--help' || a === '-h') args.help = true;
  }
  return args;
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

function resolveTuanjieBinary(explicit) {
  if (explicit && fs.existsSync(explicit)) return explicit;
  const candidates = [
    '/Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie',
    '/Applications/Unity/Hub/Editor',
  ];
  if (fs.existsSync(candidates[0])) return candidates[0];
  if (fs.existsSync(candidates[1])) {
    const dirs = fs.readdirSync(candidates[1]).sort().reverse();
    for (const d of dirs) {
      const bin = path.join(candidates[1], d, 'Unity.app', 'Contents', 'MacOS', 'Unity');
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

function detectUnityExportMethod(engineRoot, explicit) {
  if (explicit) return explicit;
  const wxCs = findFileRecursive(path.join(engineRoot, 'Assets'), 'WxMiniGame.cs', 5);
  if (!wxCs) {
    throw new Error(`未在 ${engineRoot}/Assets 下找到 WxMiniGame.cs，请通过 --execute-method 指定导出方法`);
  }
  const src = fs.readFileSync(wxCs, 'utf-8');
  const nsMatch = src.match(/^\s*namespace\s+([A-Za-z0-9_.]+)/m);
  const clsMatch = src.match(/\bclass\s+(WxMiniGame)\b/);
  if (!clsMatch) {
    throw new Error(`未在 ${wxCs} 中找到 class WxMiniGame`);
  }
  return nsMatch ? `${nsMatch[1]}.WxMiniGame.Export` : 'WxMiniGame.Export';
}

function findWxMinigameDir(repoRoot, engineRoot) {
  const candidates = [
    path.join(engineRoot, 'wechat-minigame', 'minigame'),
    path.join(repoRoot, 'wechat-minigame', 'minigame'),
    path.join(repoRoot, 'dist-wx'),
    path.join(repoRoot, 'build-wx'),
    path.join(repoRoot, 'minigame'),
  ];
  for (const c of candidates) {
    if (fs.existsSync(path.join(c, 'project.config.json'))) return c;
  }
  return candidates[0];
}

function readAppId(repoRoot, engineRoot) {
  const wxDir = findWxMinigameDir(repoRoot, engineRoot);
  const projCfg = path.join(wxDir, 'project.config.json');
  if (fs.existsSync(projCfg)) {
    try {
      const id = JSON.parse(fs.readFileSync(projCfg, 'utf-8')).appid;
      if (id) return String(id).trim();
    } catch (_) {}
  }
  const cloudCfg = findFileRecursive(path.join(engineRoot, 'Assets'), 'CloudConfig.cs', 5);
  if (cloudCfg) {
    const m = fs.readFileSync(cloudCfg, 'utf-8').match(/(?:Wechat)?AppId\s*=\s*"(wx[a-zA-Z0-9]+)"/);
    if (m) return m[1].trim();
  }
  return '';
}

function resolveNextVersion(repoRoot, engineRoot, engine, explicitVer) {
  if (explicitVer) {
    const clean = explicitVer.trim().replace(/^v/i, '');
    if (!/^\d+\.\d+\.\d+$/.test(clean)) throw new Error(`版本号格式需为 X.Y.Z: ${explicitVer}`);
    return clean;
  }
  let curVer = '1.0.0';
  if (engine === 'unity') {
    const ps = path.join(engineRoot, 'ProjectSettings', 'ProjectSettings.asset');
    if (fs.existsSync(ps)) {
      const m = fs.readFileSync(ps, 'utf-8').match(/^\s*bundleVersion:\s*v?(\d+\.\d+\.\d+)/m);
      if (m) curVer = m[1];
    }
  } else {
    const pkg = path.join(repoRoot, 'package.json');
    if (fs.existsSync(pkg)) {
      try {
        const v = String(JSON.parse(fs.readFileSync(pkg, 'utf-8')).version || '');
        if (/^\d+\.\d+\.\d+$/.test(v)) curVer = v;
      } catch (_) {}
    }
  }
  let lastUploaded = '1.0.0';
  const appid = readAppId(repoRoot, engineRoot);
  if (appid) {
    const recFile = path.join(VERSIONS_DIR, `${appid}.json`);
    if (fs.existsSync(recFile)) {
      try {
        const v = String(JSON.parse(fs.readFileSync(recFile, 'utf-8')).version || '');
        if (/^\d+\.\d+\.\d+$/.test(v)) lastUploaded = v;
      } catch (_) {}
    }
  }
  const base = compareSemver(curVer, lastUploaded) >= 0 ? curVer : lastUploaded;
  const [maj, min, pat] = base.split('.').map(Number);
  return `${maj}.${min}.${pat + 1}`;
}

function syncVersionToProject(repoRoot, engineRoot, engine, ver) {
  if (engine === 'unity') {
    const ps = path.join(engineRoot, 'ProjectSettings', 'ProjectSettings.asset');
    if (fs.existsSync(ps)) {
      const raw = fs.readFileSync(ps, 'utf-8');
      const next = raw.replace(/^(\s*bundleVersion:\s*).*$/m, `$1${ver}`);
      if (next !== raw) {
        fs.writeFileSync(ps, next, 'utf-8');
        console.log(`✅ 已同步 ProjectSettings.bundleVersion = ${ver}（四端版本号单一真相源）`);
      }
    }
  } else {
    const pkgPath = path.join(repoRoot, 'package.json');
    if (fs.existsSync(pkgPath)) {
      const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf-8'));
      if (pkg.version !== ver) {
        pkg.version = ver;
        fs.writeFileSync(pkgPath, JSON.stringify(pkg, null, 2) + '\n', 'utf-8');
        console.log(`✅ 已同步 package.json version = ${ver}`);
      }
    }
  }
}

function resolveShadowDir(repoRoot, explicitShadow, greenlightData) {
  if (explicitShadow) return explicitShadow;
  const glShadow = greenlightData?.autoPublishOnDevIteration?.shadowDir;
  if (glShadow && typeof glShadow === 'string') return glShadow;
  const slug = path.basename(repoRoot).replace(/[^a-zA-Z0-9_-]/g, '_');
  const shortAlias = slug.replace(/^code_/, 'c');
  const legacyWarm = `/tmp/${shortAlias}_wx_shadow`;
  if (fs.existsSync(path.join(legacyWarm, 'Library'))) return legacyWarm;
  return `/tmp/${slug}_wx_shadow`;
}

function rewriteShadowManifestFileDeps(engineRoot, shadowDir) {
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
  if (changed) {
    fs.writeFileSync(shadowManifest, JSON.stringify(data, null, 2) + '\n', 'utf-8');
    console.log('✅ 已将影子工程 manifest.json 中的相对 file:.. 本地 UPM 依赖改写为绝对路径');
  }
}

function findCdnUploadScript(repoRoot, engineRoot) {
  const candidates = [
    path.join(engineRoot, 'tools', 'upload_cdn.mjs'),
    path.join(repoRoot, 'tools', 'upload_cdn.mjs'),
    path.join(repoRoot, 'scripts', 'upload_cdn.mjs'),
  ];
  return candidates.find((p) => fs.existsSync(p)) || '';
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    console.log('用法: node release_wx.mjs --project <工程目录> [--ver X.Y.Z] [--desc "迭代说明"] [--skip-export] [--skip-cdn] [--preview] [--require-greenlight]');
    process.exit(0);
  }

  const repoRoot = path.resolve(args.project);
  if (!fs.existsSync(repoRoot)) {
    console.error(`[ERROR] 工程目录不存在: ${repoRoot}`);
    process.exit(1);
  }

  // 检查品质绿灯标识（docs/release-greenlight.json）
  const glPath = path.join(repoRoot, 'docs', 'release-greenlight.json');
  let glData = null;
  if (fs.existsSync(glPath)) {
    try {
      glData = JSON.parse(fs.readFileSync(glPath, 'utf-8'));
    } catch (_) {}
  }
  if (args.requireGreenlight && !(glData && glData.greenlight === true)) {
    console.log(`[release_wx] 项目 ${path.basename(repoRoot)} 尚未点亮品质绿灯（${glPath} 不存在或 greenlight!=true），跳过自动发版。`);
    process.exit(0);
  }

  const { engine, engineRoot } = detectEngine(repoRoot);
  let targetVer = args.ver;

  if (!args.skipExport) {
    targetVer = resolveNextVersion(repoRoot, engineRoot, engine, args.ver);
    console.log(`=== [0/3] 四端版本号统一同步：v${targetVer} (${path.basename(repoRoot)} / ${engine}) ===`);
    syncVersionToProject(repoRoot, engineRoot, engine, targetVer);

    if (engine === 'unity') {
      const tuanjie = resolveTuanjieBinary(args.tuanjieBin);
      if (!tuanjie) throw new Error('未找到团结/Unity 编辑器二进制，请设置 TUANJIE_BIN 或 --tuanjie-bin');
      const executeMethod = detectUnityExportMethod(engineRoot, args.executeMethod);
      const shadowDir = resolveShadowDir(repoRoot, args.shadowDir, glData);
      fs.mkdirSync(shadowDir, { recursive: true });

      console.log(`\n=== [1/3] 影子工程导出微信小游戏（GUI 编辑器无需关闭）===\n  Shadow: ${shadowDir}\n  Method: ${executeMethod}`);
      run('rsync', [
        '-a', '--delete',
        '--exclude=Library', '--exclude=Temp', '--exclude=Build', '--exclude=Builds',
        '--exclude=wechat-minigame', '--exclude=Logs', '--exclude=.git', '--exclude=tmp',
        `${engineRoot}/`, `${shadowDir}/`,
      ], repoRoot);
      rewriteShadowManifestFileDeps(engineRoot, shadowDir);
      for (const lock of ['Temp/UnityLockfile', 'Library/ArtifactDB-lock', 'Library/SourceAssetDB-lock']) {
        const f = path.join(shadowDir, lock);
        if (fs.existsSync(f)) fs.unlinkSync(f);
      }

      const logDir = path.join(repoRoot, 'tmp', 'release_gate');
      fs.mkdirSync(logDir, { recursive: true });
      const logFile = path.join(logDir, `wx_export_v${targetVer.replace(/\./g, '_')}.log`);
      try {
        run(tuanjie, [
          '-batchmode', '-nographics', '-quit',
          '-buildTarget', 'WeixinMiniGame',
          '-projectPath', shadowDir,
          '-executeMethod', executeMethod,
          '-logFile', logFile,
        ], repoRoot);
      } catch (err) {
        if (fs.existsSync(logFile)) {
          const tail = fs.readFileSync(logFile, 'utf-8').split('\n').slice(-60).join('\n');
          console.error(`\n[导出日志末尾 60 行: ${logFile}]\n${tail}`);
        }
        throw err;
      }

      run('rsync', ['-a', '--delete', `${shadowDir}/wechat-minigame/`, `${engineRoot}/wechat-minigame/`], repoRoot);
      const shadowSa = path.join(shadowDir, 'Assets', 'StreamingAssets');
      if (fs.existsSync(shadowSa)) {
        run('rsync', ['-a', '--delete', `${shadowSa}/`, `${engineRoot}/Assets/StreamingAssets/`], repoRoot);
      }
    } else {
      console.log('\n=== [1/3] 构建 PixiJS / TS 微信小游戏包 ===');
      const pkg = JSON.parse(fs.readFileSync(path.join(repoRoot, 'package.json'), 'utf-8'));
      const scripts = pkg.scripts || {};
      const buildScript = scripts['build:wx'] ? 'build:wx' : (scripts['build:wechat'] ? 'build:wechat' : 'build');
      run('npm', ['run', buildScript], repoRoot);
    }
  } else {
    console.log('=== [1/3] 跳过导出（使用现有微信导出目录）===');
  }

  if (!args.skipCdn) {
    const cdnScript = findCdnUploadScript(repoRoot, engineRoot);
    if (cdnScript) {
      console.log(`\n=== [2/3] 增量上传首包与资源包至 CDN (${path.relative(repoRoot, cdnScript)}) ===`);
      run(process.execPath, [cdnScript], path.dirname(path.dirname(cdnScript)));
    } else {
      console.log('\n=== [2/3] 未检出 upload_cdn.mjs，跳过 CDN 上传 ===');
    }
  } else {
    console.log('\n=== [2/3] 已按参数跳过 CDN 上传 ===');
  }

  if (!args.skipUpload) {
    const wxDir = findWxMinigameDir(repoRoot, engineRoot);
    console.log(`\n=== [3/3] 全自动上传微信小游戏开发/体验版 (${wxDir}) ===`);
    const upArgs = [UPLOAD_WX_SCRIPT, '--project', wxDir];
    if (targetVer) upArgs.push('--ver', targetVer);
    if (args.desc) upArgs.push('--desc', args.desc);
    run(process.execPath, upArgs, repoRoot);

    if (args.preview) {
      const qrOut = args.qrOut || path.join(repoRoot, 'tmp', 'release_gate', 'wechat_preview_qr.png');
      fs.mkdirSync(path.dirname(qrOut), { recursive: true });
      run(process.execPath, [UPLOAD_WX_SCRIPT, '--project', wxDir, '--preview', '--qr-out', qrOut], repoRoot);
    }
  }

  console.log(`\n🎉 微信小游戏 Dev 自动发版全流程完成！（项目=${path.basename(repoRoot)} · 版本=v${targetVer || 'auto'}）`);
}

try {
  main();
} catch (err) {
  console.error(`\n❌ 发版流程中止：${err.message || err}`);
  process.exit(1);
}
