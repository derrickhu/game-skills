#!/usr/bin/env node
/**
 * 微信小游戏全自动版本上传工具（零依赖・零私钥・基于微信开发者工具官方 HTTP v2 服务端口）
 *
 * 全机只需在微信开发者工具开启一次「设置 → 安全设置 → 服务端口」，
 * 工作室所有微信小游戏（code_2 / code_3 / xiaochu2 / ...）即可免私钥、免 IP 白名单、免手动点上传！
 *
 * 常用命令：
 *   node tools/upload_wx.mjs --check                         自检服务端口、登录状态、CDN 首包与包体
 *   node tools/upload_wx.mjs --dry-run                       本地包体与 CDN 预检（不上传）
 *   node tools/upload_wx.mjs                                 自动递增版本号并上传到微信公众平台
 *   node tools/upload_wx.mjs --ver 1.0.20 --desc "排行榜升级"  指定版本号与备注上传
 *   node tools/upload_wx.mjs --preview                       生成真机预览二维码 PNG
 *   node tools/upload_wx.mjs --open                          在微信开发者工具中打开当前导出目录
 *   node tools/upload_wx.mjs --with-cdn                      先增量传 CDN 再上传微信版本
 *   node tools/upload_wx.mjs --project /path/to/minigame     上传任意其他游戏工程（跨项目通用）
 */
import fs from 'fs';
import os from 'os';
import path from 'path';
import http from 'http';
import https from 'https';
import { execFileSync, spawnSync } from 'child_process';
import { fileURLToPath } from 'url';
import { verifyWxUpload } from './wx_git_sync.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const DEFAULT_ROOT = path.resolve(__dirname, '..');

const STATE_DIR = path.join(os.homedir(), '.config', 'wechat-devtools-upload');
const VERSIONS_DIR = path.join(STATE_DIR, 'versions');
const LOCKS_DIR = path.join(STATE_DIR, 'locks');
const DEVTOOLS_SESSION_FILE = path.join(STATE_DIR, 'devtools_session.json');
const DEVTOOLS_APP_PATH = '/Applications/wechatwebdevtools.app';
const DEVTOOLS_AUTO_RECYCLE_PROJECTS = 4;
const DEVTOOLS_AUTO_RECYCLE_RENDERERS = 24;

function parseArgs(argv) {
  const args = {
    project: '',
    ver: '',
    desc: '',
    port: 0,
    qrOut: '',
    check: false,
    dryRun: false,
    preview: false,
    open: false,
    withCdn: false,
    skipCdnCheck: false,
    cleanup: false,
    keepOpen: false,
    noAutoReset: false,
    help: false,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => (i + 1 < argv.length ? argv[++i] : '');
    if (a === '--project' || a === '-p') args.project = next();
    else if (a === '--ver' || a === '-v' || a === '--version') args.ver = next();
    else if (a === '--desc' || a === '-d') args.desc = next();
    else if (a === '--port') args.port = Number(next()) || 0;
    else if (a === '--qr-out') args.qrOut = next();
    else if (a === '--check') args.check = true;
    else if (a === '--dry-run') args.dryRun = true;
    else if (a === '--preview') args.preview = true;
    else if (a === '--open') args.open = true;
    else if (a === '--with-cdn') args.withCdn = true;
    else if (a === '--skip-cdn-check') args.skipCdnCheck = true;
    else if (a === '--cleanup') args.cleanup = true;
    else if (a === '--keep-open') args.keepOpen = true;
    else if (a === '--no-auto-reset') args.noAutoReset = true;
    else if (a === '--help' || a === '-h') args.help = true;
  }
  return args;
}

function printHelp() {
  console.log(`
微信小游戏全自动版本上传工具（微信开发者工具官方 HTTP v2，零私钥・全游戏通用）

用法:
  node tools/upload_wx.mjs [选项]

选项:
  --check                  自检开发者工具服务端口、登录状态、CDN 首包与代码包体
  --dry-run                仅执行本地导出结构、包体上限与首包 CDN 预检（不上传）
  --ver, -v <版本号>       指定版本号（默认按 AppID 自动递增 1.0.N）
  --desc, -d <备注>        指定版本备注（默认取最新 git 提交说明）
  --preview                生成真机预览二维码 PNG（不传开发版本）
  --open                   在微信开发者工具中打开项目目录
  --with-cdn               上传前自动跑一次 node tools/upload_cdn.mjs
  --skip-cdn-check         跳过首包 CDN HTTP 200 预检
  --cleanup                清理陈旧 /tmp/wx_clean_upload_* 并优雅复位微信开发者工具多窗口
  --keep-open              上传后保留开发者工具窗口，跳过自动窗口回收检查
  --no-auto-reset          遇多窗口上限时不自动 /v2/quit 复位，直接报错退出
  --port <端口号>          显式指定服务端口（默认自动读取 .ide 文件）
  环境变量 WX_SKIP_RELEASE_REPORT=1  仅跳过微信上传后的 GameOS 版本中心上报
  环境变量 WX_CLEAN_UPLOAD=1  旧窗口失去响应时从逐文件核对的临时副本上传
  --project, -p <目录>     指定含 project.config.json 的小游戏导出目录（跨项目通用）
`);
}

function resolveProjectDir(explicit) {
  if (explicit) {
    const abs = path.resolve(explicit);
    if (fs.existsSync(path.join(abs, 'project.config.json'))) return abs;
    if (fs.existsSync(path.join(abs, 'minigame', 'project.config.json'))) return path.join(abs, 'minigame');
    throw new Error(`目录缺少 project.config.json: ${abs}`);
  }
  const candidates = [
    path.join(process.cwd(), 'wechat-minigame', 'minigame'),
    path.join(DEFAULT_ROOT, 'wechat-minigame', 'minigame'),
    path.join(process.cwd(), 'build', 'wechat'),
    process.cwd(),
  ];
  for (const dir of candidates) {
    if (fs.existsSync(path.join(dir, 'project.config.json'))) return dir;
  }
  throw new Error('未找到包含 project.config.json 的微信小游戏导出目录，请先导出或用 --project 指定。');
}

function readJson(file) {
  return JSON.parse(fs.readFileSync(file, 'utf-8'));
}

function compareSemver(a, b) {
  const pa = a.split('.').map(Number);
  const pb = b.split('.').map(Number);
  for (let i = 0; i < 3; i++) {
    if ((pa[i] || 0) !== (pb[i] || 0)) return (pa[i] || 0) - (pb[i] || 0);
  }
  return 0;
}

function readProjectSemver(repoDir) {
  const ps = path.join(repoDir, 'ProjectSettings', 'ProjectSettings.asset');
  if (fs.existsSync(ps)) {
    const m = fs.readFileSync(ps, 'utf-8').match(/^\s*bundleVersion:\s*v?(\d+\.\d+\.\d+)/m);
    if (m) return m[1];
  }
  const pkg = path.join(repoDir, 'package.json');
  if (fs.existsSync(pkg)) {
    try {
      const v = String(readJson(pkg).version || '').replace(/^v/i, '').trim();
      if (/^\d+\.\d+\.\d+$/.test(v)) return v;
    } catch (_) {}
  }
  return '';
}

function peekNextVersion(appid, explicitVer, repoDir) {
  if (explicitVer) return explicitVer.trim().replace(/^v/i, '');
  const file = path.join(VERSIONS_DIR, `${appid}.json`);
  let prev = '1.0.0';
  if (fs.existsSync(file)) {
    try {
      const data = readJson(file);
      if (data && typeof data.version === 'string' && /^\d+\.\d+\.\d+$/.test(data.version)) {
        prev = data.version;
      }
    } catch (_) {}
  }
  const projVer = repoDir ? readProjectSemver(repoDir) : '';
  // 若构建流水线已在导出前递增了 bundleVersion / package.json version，直接沿用该构建号确保四端一致
  if (projVer && compareSemver(projVer, prev) > 0) return projVer;
  const base = projVer && compareSemver(projVer, prev) > 0 ? projVer : prev;
  const [maj, min, pat] = base.split('.').map(Number);
  return `${maj}.${min}.${pat + 1}`;
}

function saveVersionRecord(appid, version, desc, port) {
  fs.mkdirSync(VERSIONS_DIR, { recursive: true });
  const file = path.join(VERSIONS_DIR, `${appid}.json`);
  const record = {
    appid,
    version,
    desc,
    engine: `devtools-http:${port}`,
    uploadedAt: new Date().toISOString(),
  };
  fs.writeFileSync(file, JSON.stringify(record, null, 2) + '\n', 'utf-8');
}

function buildDefaultDesc(repoDir) {
  const now = new Date();
  const stamp = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')} ${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
  try {
    const msg = execFileSync('git', ['log', '-1', '--pretty=%h %s'], {
      cwd: repoDir,
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
    if (msg) return `${msg.slice(0, 48)} (${stamp})`;
  } catch (_) {}
  return `自动构建上传 (${stamp})`;
}

function isIgnored(relPosix, projCfg) {
  if (relPosix.endsWith('.DS_Store') || relPosix.startsWith('node_modules/')) return true;
  const list = projCfg?.packOptions?.ignore;
  if (!Array.isArray(list)) return false;
  const segs = relPosix.split('/');
  for (const item of list) {
    if (!item || !item.value) continue;
    if (item.type === 'folder' && segs.includes(item.value.replace(/^\/+|\/+$/g, ''))) return true;
    if (item.type === 'suffix' && relPosix.endsWith(item.value)) return true;
    if (item.type === 'file' && relPosix === item.value.replace(/^\/+/, '')) return true;
  }
  return false;
}

function measurePackageSizes(projectDir, projCfg, gameJson) {
  const subRoots = (gameJson?.subpackages || []).map((s) => ({
    name: s.name || s.root,
    root: String(s.root || '').replace(/^\/+|\/+$/g, '') + '/',
    bytes: 0,
    files: 0,
  }));
  let mainBytes = 0;
  let mainFiles = 0;
  let ignoredBytes = 0;

  function dirSize(d) {
    let total = 0;
    for (const ent of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, ent.name);
      total += ent.isDirectory() ? dirSize(p) : ent.isFile() ? fs.statSync(p).size : 0;
    }
    return total;
  }

  function walk(dir, relBase) {
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, ent.name);
      const rel = relBase ? `${relBase}/${ent.name}` : ent.name;
      if (ent.isDirectory()) {
        if (isIgnored(rel + '/', projCfg) || isIgnored(rel, projCfg)) {
          ignoredBytes += dirSize(full);
          continue;
        }
        walk(full, rel);
      } else if (ent.isFile()) {
        const sz = fs.statSync(full).size;
        if (isIgnored(rel, projCfg)) {
          ignoredBytes += sz;
          continue;
        }
        const sub = subRoots.find((s) => rel.startsWith(s.root));
        if (sub) {
          sub.bytes += sz;
          sub.files++;
        } else {
          mainBytes += sz;
          mainFiles++;
        }
      }
    }
  }

  walk(projectDir, '');
  return { mainBytes, mainFiles, subRoots, ignoredBytes };
}

function headUrlOnce(urlStr, timeoutMs = 8000) {
  return new Promise((resolve) => {
    const lib = urlStr.startsWith('https:') ? https : http;
    const req = lib.request(urlStr, { method: 'HEAD', timeout: timeoutMs }, (res) => {
      res.resume();
      resolve({ status: res.statusCode || 0, length: Number(res.headers['content-length'] || 0) });
    });
    req.on('error', (err) => resolve({ status: 0, error: err.message }));
    req.on('timeout', () => {
      req.destroy();
      resolve({ status: 0, error: 'timeout' });
    });
    req.end();
  });
}

async function headUrl(urlStr, attempts = 5) {
  let last = { status: 0, error: 'unknown' };
  for (let i = 0; i < attempts; i++) {
    // 刚传完 COS 首包后 CDN 边缘节点有 1~3 秒同步延迟，用 ?probe= 避免负缓存并等待生效
    const probeUrl = i === 0 ? urlStr : `${urlStr}${urlStr.includes('?') ? '&' : '?'}probe=${Date.now()}`;
    last = await headUrlOnce(probeUrl);
    if (last.status === 200) return last;
    if (i + 1 < attempts) await new Promise((r) => setTimeout(r, 2000));
  }
  return last;
}

function parseUnityCdnFirstPackage(projectDir) {
  const gameJsPath = path.join(projectDir, 'game.js');
  if (!fs.existsSync(gameJsPath)) return null;
  const text = fs.readFileSync(gameJsPath, 'utf-8');
  const cdnMatch = text.match(/DATA_CDN\s*:\s*['"]([^'"]+)['"]/);
  const md5Match = text.match(/DATA_FILE_MD5\s*:\s*['"]([^'"]+)['"]/);
  const nameMatch = text.match(/GAME_NAME\s*:\s*['"]([^'"]+)['"]/);
  const subpkgMatch = text.match(/loadDataPackageFromSubpackage\s*:\s*(true|false)/);
  const compressMatch = text.match(/compressDataPackage\s*:\s*(true|false)/);
  if (!cdnMatch || !md5Match) return null;
  if (subpkgMatch && subpkgMatch[1] === 'true') return null;
  const cdn = cdnMatch[1].replace(/\/+$/, '');
  const md5 = md5Match[1];
  const gameName = nameMatch ? nameMatch[1] : 'webgl';
  const compressed = compressMatch && compressMatch[1] === 'true';
  const fileName = compressed
    ? `${md5}.${gameName}.data.unityweb.bin.br`
    : `${md5}.${gameName}.data.unityweb.bin.txt`;
  return { url: `${cdn}/${fileName}`, fileName, md5 };
}

/**
 * 工作室全线 Unity/团结 WeChatWASM 导出桥接自动兜底补丁（幂等）：
 *   1) unity-sdk/utils.js：AuthSetting 不被 ResType.AuthSetting={} 删空（修复 WX.GetSetting / WX.OpenSetting）
 *   2) unity-sdk/sdk.js：getGameClubData 剥离空/null subKey，按微信官方规范传 [{ type: 1 }, ...]
 *   3) unity-sdk/sdk.js：fail(res) 在 formatResponse 清理前把 errno/errCode 拼入 errMsg（保留 112 隐私码）
 */
function patchUnityWeChatSdkBridge(projectDir) {
  const sdkDir = path.join(projectDir, 'unity-sdk');
  if (!fs.existsSync(sdkDir)) return;
  const utilsPath = path.join(sdkDir, 'utils.js');
  const sdkPath = path.join(sdkDir, 'sdk.js');
  const patched = [];

  if (fs.existsSync(utilsPath)) {
    let src = fs.readFileSync(utilsPath, 'utf-8');
    if (!src.includes("if (type === 'AuthSetting') {")) {
      const anchor = '    const conf = ResType[type];';
      if (src.includes(anchor)) {
        src = src.replace(anchor, "    if (type === 'AuthSetting') {\n        return data;\n    }\n" + anchor);
        fs.writeFileSync(utilsPath, src, 'utf-8');
        patched.push('utils.js(AuthSetting)');
      }
    }
  }

  if (fs.existsSync(sdkPath)) {
    let src = fs.readFileSync(sdkPath, 'utf-8');
    let changed = false;
    if (!src.includes("lowerFunctionName === 'getGameClubData'")) {
      const anchor = '        // specialJS';
      if (src.includes(anchor)) {
        src = src.replace(
          anchor,
          anchor +
            "\n        if (lowerFunctionName === 'getGameClubData' && Array.isArray(config.dataTypeList)) {\n" +
            "            config.dataTypeList = config.dataTypeList.map((item) => {\n" +
            "                if (item && (item.subKey === null || item.subKey === '')) {\n" +
            '                    return { type: item.type };\n' +
            '                }\n' +
            '                return item;\n' +
            '            });\n' +
            '        }',
        );
        changed = true;
      }
    }
    if (!src.includes('res.errno !== undefined ? res.errno : res.errCode')) {
      const anchor = '            fail(res) {\n                formatResponse(failType, res);';
      if (src.includes(anchor)) {
        src = src.replace(
          anchor,
          '            fail(res) {\n' +
            "                if (res && typeof res === 'object') {\n" +
            '                    const errCode = res.errno !== undefined ? res.errno : res.errCode;\n' +
            "                    if (errCode !== undefined && typeof res.errMsg === 'string' && !res.errMsg.includes('errno')) {\n" +
            '                        res.errMsg = `${res.errMsg} (errno ${errCode})`;\n' +
            '                    }\n' +
            '                }\n' +
            '                formatResponse(failType, res);',
        );
        changed = true;
      }
    }
    if (changed) {
      fs.writeFileSync(sdkPath, src, 'utf-8');
      patched.push('sdk.js(gameClub+errno)');
    }
  }

  if (patched.length > 0) {
    console.log(`🔧 已自动修补 WeChatWASM 桥接层: ${patched.join(', ')}`);
  }
}

function httpGetJson(urlStr, timeoutMs = 240000, maxRedirects = 40) {
  const deadline = Date.now() + timeoutMs;
  const step = (currentUrl, remaining) =>
    new Promise((resolve, reject) => {
      const leftMs = Math.max(1000, deadline - Date.now());
      const req = http.get(currentUrl, { timeout: leftMs }, (res) => {
        const status = res.statusCode || 0;
        const loc = res.headers?.location;
        if ((status === 301 || status === 302 || status === 303 || status === 307 || status === 308) && loc && remaining > 0) {
          res.resume();
          const nextUrl = new URL(loc, currentUrl).toString();
          step(nextUrl, remaining - 1).then(resolve, reject);
          return;
        }
        const chunks = [];
        res.on('data', (c) => chunks.push(c));
        res.on('end', () => {
          const raw = Buffer.concat(chunks).toString('utf-8');
          let json = null;
          try { json = JSON.parse(raw); } catch (_) {}
          resolve({ status, raw, json });
        });
      });
      req.on('error', reject);
      req.on('timeout', () => req.destroy(new Error(`HTTP timeout: ${currentUrl}`)));
    });
  return step(urlStr, maxRedirects);
}

async function detectDevToolsServicePort(explicitPort = 0) {
  const candidates = [];
  if (explicitPort > 1024 && explicitPort < 65536) {
    candidates.push({ port: explicitPort, statusOn: true, mtime: Date.now(), ideFile: '--port' });
  }
  const base = path.join(os.homedir(), 'Library', 'Application Support', '微信开发者工具');
  if (fs.existsSync(base)) {
    for (const ent of fs.readdirSync(base, { withFileTypes: true })) {
      if (!ent.isDirectory()) continue;
      const defDir = path.join(base, ent.name, 'Default');
      const ideFile = path.join(defDir, '.ide');
      if (!fs.existsSync(ideFile)) continue;
      const port = Number(fs.readFileSync(ideFile, 'utf-8').trim());
      if (!Number.isInteger(port) || port <= 1024 || port >= 65536) continue;
      const statusFile = path.join(defDir, '.ide-status');
      const statusOn = fs.existsSync(statusFile) && fs.readFileSync(statusFile, 'utf-8').trim() === 'On';
      candidates.push({ port, statusOn, mtime: fs.statSync(ideFile).mtimeMs, ideFile });
    }
  }
  candidates.sort((a, b) => Number(b.statusOn) - Number(a.statusOn) || b.mtime - a.mtime);
  for (const c of candidates) {
    try {
      const res = await httpGetJson(`http://127.0.0.1:${c.port}/v2/islogin`, 3000);
      if (res.status === 200) {
        const loggedIn = Boolean(res.json && res.json.login === true);
        return { port: c.port, loggedIn, ideFile: c.ideFile };
      }
    } catch (_) {}
  }
  return null;
}

function mb(bytes) {
  return `${(bytes / 1048576).toFixed(2)} MB`;
}

function assertDevToolsOk(actionLabel, res) {
  if (res.status !== 200) {
    const detail = res.json?.message || res.raw || `HTTP ${res.status}`;
    throw new Error(`DevTools ${actionLabel}失败 (HTTP ${res.status}): ${detail}`);
  }
  if (res.json && typeof res.json.code === 'number' && res.json.code !== 0 && res.json.code !== 200) {
    throw new Error(`DevTools ${actionLabel}报错 (code ${res.json.code}): ${res.json.message || res.raw}`);
  }
}

function ensureUnitySubpackageUploadReadiness(projectDir, projCfg, sizes) {
  const hasWasmSubpkg = (sizes?.subRoots || []).some((s) => s.name === 'wasmcode' || s.bytes >= 65536);
  const hasUnityFramework =
    fs.existsSync(path.join(projectDir, 'webgl.wasm.framework.unityweb.js')) ||
    fs.existsSync(path.join(projectDir, 'webgl.framework.js'));
  if (!hasWasmSubpkg && !hasUnityFramework) return;

  const projCfgPath = path.join(projectDir, 'project.config.json');
  if (fs.existsSync(projCfgPath) && projCfg && typeof projCfg === 'object') {
    projCfg.setting = projCfg.setting && typeof projCfg.setting === 'object' ? projCfg.setting : {};
    let cfgChanged = false;
    for (const key of ['ignoreUploadUnusedFiles', 'ignoreDevUnusedFiles']) {
      if (projCfg.setting[key] !== false) {
        projCfg.setting[key] = false;
        cfgChanged = true;
      }
    }
    if (cfgChanged) {
      fs.writeFileSync(projCfgPath, `${JSON.stringify(projCfg, null, 2)}\n`, 'utf-8');
      console.log('🔧 已在 project.config.json 显式关闭 ignoreUploadUnusedFiles / ignoreDevUnusedFiles（保护 Unity 动态 WASM 分包）');
    }
  }

  const now = new Date();
  for (const sub of sizes?.subRoots || []) {
    const subDir = path.join(projectDir, String(sub.root || sub.name).replace(/\/+$/, ''));
    if (!fs.existsSync(subDir)) continue;
    try {
      for (const ent of fs.readdirSync(subDir, { withFileTypes: true })) {
        if (!ent.isFile()) continue;
        const fp = path.join(subDir, ent.name);
        try {
          if ((fs.statSync(fp).mode & 0o777) === 0o600) fs.chmodSync(fp, 0o644);
          fs.utimesSync(fp, now, now);
        } catch (_) {}
      }
      const marker = path.join(subDir, '.wx_subpkg_sync_probe');
      fs.writeFileSync(marker, '1');
      fs.unlinkSync(marker);
    } catch (_) {}
  }
}

function findDroppedSubpackages(sz, sizes) {
  if (!sz || !Array.isArray(sz.packages) || !sizes || !Array.isArray(sizes.subRoots)) return [];
  const norm = (s) => String(s || '').replace(/^\/+|\/+$/g, '').toLowerCase();
  const dropped = [];
  for (const sub of sizes.subRoots) {
    if (!sub || sub.bytes < 256 * 1024) continue; // 忽略空占位分包（如 CDN 模式下空的 data-package）
    const subKey = norm(sub.root || sub.name);
    const nameKey = norm(sub.name);
    const matched = sz.packages.find((p) => {
      const pk = norm(p?.name);
      return pk && (pk === subKey || pk === nameKey);
    });
    const uploadedBytes = matched ? Number(matched.size || 0) : 0;
    if (uploadedBytes < Math.max(64 * 1024, Math.floor(sub.bytes * 0.5))) {
      dropped.push({ name: sub.name, root: sub.root, localBytes: sub.bytes, uploadedBytes });
    }
  }
  return dropped;
}

function createCleanUploadStageDir(projectDir, appid) {
  const stageDir = path.join(os.tmpdir(), `wx_clean_upload_${appid}_${Date.now()}`);
  const cpRes = spawnSync('cp', ['-c', '-R', projectDir, stageDir], { stdio: 'ignore' });
  if (cpRes.status !== 0 || !fs.existsSync(stageDir)) {
    fs.rmSync(stageDir, { recursive: true, force: true });
    fs.cpSync(projectDir, stageDir, { recursive: true });
  }
  const cfgPath = path.join(stageDir, 'project.config.json');
  if (fs.existsSync(cfgPath)) {
    try {
      const cfg = readJson(cfgPath);
      cfg.setting = cfg.setting || {};
      cfg.setting.ignoreUploadUnusedFiles = false;
      cfg.setting.ignoreDevUnusedFiles = false;
      fs.writeFileSync(cfgPath, `${JSON.stringify(cfg, null, 2)}\n`, 'utf-8');
    } catch (_) {}
  }
  return stageDir;
}

function isPidAlive(pid) {
  if (!Number.isInteger(pid) || pid <= 0) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch (err) {
    return err && err.code === 'EPERM';
  }
}

function hasOtherActiveReleaseLocks(selfRepoSlug = '') {
  if (!fs.existsSync(LOCKS_DIR)) return false;
  try {
    for (const ent of fs.readdirSync(LOCKS_DIR, { withFileTypes: true })) {
      if (!ent.isDirectory() || !ent.name.endsWith('.lock')) continue;
      const ownerPath = path.join(LOCKS_DIR, ent.name, 'owner.json');
      if (!fs.existsSync(ownerPath)) continue;
      try {
        const owner = readJson(ownerPath);
        if (!owner || !isPidAlive(Number(owner.pid))) continue;
        if (selfRepoSlug && owner.repo === selfRepoSlug) continue;
        if (Number(owner.pid) === process.pid || Number(owner.pid) === process.ppid) continue;
        return true;
      } catch (_) {}
    }
  } catch (_) {}
  return false;
}

function getDevToolsMainPid() {
  if (process.platform !== 'darwin') return 0;
  try {
    const out = execFileSync('pgrep', ['-f', `${DEVTOOLS_APP_PATH}/Contents/MacOS/Electron`], {
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
    const first = Number(out.split(/\s+/)[0]);
    return Number.isInteger(first) && first > 0 ? first : 0;
  } catch (_) {
    return 0;
  }
}

function countDevToolsRenderers() {
  if (process.platform !== 'darwin') return 0;
  try {
    const out = execFileSync('pgrep', ['-f', 'wechatwebdevtools Helper \\(Renderer\\)'], {
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
    return out ? out.split(/\r?\n/).filter(Boolean).length : 0;
  } catch (_) {
    return 0;
  }
}

function cleanupStaleTempUploads(maxAgeMs = 30 * 60 * 1000) {
  const tmpDir = os.tmpdir();
  let removed = 0;
  try {
    const now = Date.now();
    for (const ent of fs.readdirSync(tmpDir, { withFileTypes: true })) {
      if (!ent.isDirectory() || !ent.name.startsWith('wx_clean_upload_')) continue;
      const full = path.join(tmpDir, ent.name);
      try {
        const st = fs.statSync(full);
        if (maxAgeMs <= 0 || now - st.mtimeMs >= maxAgeMs) {
          fs.rmSync(full, { recursive: true, force: true });
          removed++;
        }
      } catch (_) {}
    }
  } catch (_) {}
  if (removed > 0) {
    console.log(`🧹 已清理 ${removed} 个陈旧的微信上传临时目录 (/tmp/wx_clean_upload_*)`);
  }
  return removed;
}

function recordDevToolsOpenedProject(targetDir) {
  const pid = getDevToolsMainPid();
  if (!pid) return { pid: 0, count: 0 };
  let session = { pid, projects: [] };
  try {
    if (fs.existsSync(DEVTOOLS_SESSION_FILE)) {
      const prev = readJson(DEVTOOLS_SESSION_FILE);
      if (prev && Number(prev.pid) === pid && Array.isArray(prev.projects)) {
        session = { pid, projects: prev.projects };
      }
    }
  } catch (_) {}
  const norm = path.resolve(targetDir);
  if (!session.projects.includes(norm)) {
    session.projects.push(norm);
  }
  try {
    fs.mkdirSync(STATE_DIR, { recursive: true });
    fs.writeFileSync(DEVTOOLS_SESSION_FILE, `${JSON.stringify(session, null, 2)}\n`, 'utf-8');
  } catch (_) {}
  return { pid, count: session.projects.length };
}

function resetDevToolsSessionTracker(newPid = 0) {
  try {
    fs.mkdirSync(STATE_DIR, { recursive: true });
    fs.writeFileSync(DEVTOOLS_SESSION_FILE, `${JSON.stringify({ pid: newPid, projects: [] }, null, 2)}\n`, 'utf-8');
  } catch (_) {}
}

async function recycleDevToolsGracefully(port, reason, explicitPort = 0) {
  if (process.platform !== 'darwin' || !fs.existsSync(DEVTOOLS_APP_PATH)) {
    return null;
  }
  console.log(`🧹 [DevTools 用完即清] ${reason} → 通过官方 /v2/quit 优雅退出并后台重启...`);
  if (port) {
    await httpGetJson(`http://127.0.0.1:${port}/v2/quit`, 8000).catch(() => null);
  }
  const exitDeadline = Date.now() + 12000;
  while (Date.now() < exitDeadline) {
    if (!getDevToolsMainPid()) break;
    await new Promise((r) => setTimeout(r, 500));
  }
  if (getDevToolsMainPid()) {
    console.warn('⚠️ 微信开发者工具在 12s 内未完成退出（可能存在未关闭弹窗），跳过自动重启。');
    return null;
  }
  spawnSync('open', ['-g', '-a', DEVTOOLS_APP_PATH], { stdio: 'ignore' });
  const readyDeadline = Date.now() + 25000;
  while (Date.now() < readyDeadline) {
    await new Promise((r) => setTimeout(r, 1000));
    const fresh = await detectDevToolsServicePort(explicitPort);
    if (fresh && fresh.loggedIn) {
      resetDevToolsSessionTracker(getDevToolsMainPid());
      console.log(`✅ 微信开发者工具已洁净重启并恢复服务端口 :${fresh.port}（已登录，历史积压窗口已清零）`);
      return fresh;
    }
  }
  console.warn('⚠️ 微信开发者工具后台重启后 25s 内未就绪，请检查服务端口或登录态。');
  return null;
}

async function uploadViaDevToolsHttp(port, targetDir, version, desc, opts = {}) {
  let activePort = port;
  const doUpload = (p) => {
    const qs = new URLSearchParams({ project: targetDir, version, desc });
    return httpGetJson(`http://127.0.0.1:${p}/v2/upload?${qs.toString()}`, 240000);
  };
  const doWarmPreview = (p) => {
    const warmQs = new URLSearchParams({ project: targetDir, 'qr-format': 'base64' });
    return httpGetJson(`http://127.0.0.1:${p}/v2/preview?${warmQs.toString()}`, 120000).catch((e) => ({
      status: 0,
      raw: String(e?.message || e),
      json: null,
    }));
  };

  let res = await doUpload(activePort);
  let warmRes = null;
  // 微信开发者工具 Electron v2.02 已知缺陷：首次直接调 /v2/upload 跳过了 initElectronBackend，
  // 报 _winIdAndProjectPathMap；先调一次 /v2/preview?qr-format=base64 完成窗口映射预热后再重传即可 100% 命中。
  if (res.status !== 200 && /_winIdAndProjectPathMap|RENDERER_PROJECT/.test(res.raw || '')) {
    console.log(`[DevTools HTTP :${activePort}] 检测到 Electron 窗口映射未初始化，先调 /v2/preview 预热后再上传...`);
    warmRes = await doWarmPreview(activePort);
    const windowCapHit = /已经打开多个项目窗口了|打开过多/.test(`${warmRes?.raw || ''} ${res?.raw || ''}`);
    if (windowCapHit) {
      if (!opts.noAutoReset && !hasOtherActiveReleaseLocks(opts.selfRepoSlug)) {
        const fresh = await recycleDevToolsGracefully(
          activePort,
          '检测到多窗口上限（已经打开多个项目窗口了）',
          opts.explicitPort || 0,
        );
        if (fresh && fresh.port) {
          activePort = fresh.port;
          warmRes = await doWarmPreview(activePort);
          await new Promise((r) => setTimeout(r, 1500));
          res = await doUpload(activePort);
        }
      } else {
        throw new Error(
          `DevTools 预热失败：微信开发者工具已达多窗口上限（已经打开多个项目窗口了）。\n` +
          `请关闭多余窗口，或运行 node ${path.basename(__filename)} --cleanup 一键清理复位后重试。`,
        );
      }
    } else {
      await new Promise((r) => setTimeout(r, 1500));
      res = await doUpload(activePort);
    }
  }
  if (res.status !== 200 && warmRes && warmRes.status !== 200 && /_winIdAndProjectPathMap/.test(res.raw || '')) {
    const warmDetail = warmRes.json?.message || warmRes.raw || `HTTP ${warmRes.status}`;
    throw new Error(`DevTools 预热(/v2/preview)失败导致上传中断：${warmDetail}`);
  }
  assertDevToolsOk('上传', res);
  return { res, port: activePort };
}

async function postUploadCleanup(activePort, targetDir, { selfRepoSlug = '', explicitPort = 0, keepOpen = false, noAutoReset = false } = {}) {
  // 1. 最佳努力通知 DevTools 关闭本次项目窗口（兼容新版修复 /v2/close 的工具）
  try {
    const closeQs = new URLSearchParams({ project: targetDir });
    await httpGetJson(`http://127.0.0.1:${activePort}/v2/close?${closeQs.toString()}`, 5000).catch(() => null);
  } catch (_) {}

  // 2. 记录本轮 DevTools 进程累计打开窗口数；Electron v2.02 中 /v2/close 不回收窗口，
  //    达到安全阈值后在无并发发版锁前提下自动优雅复位，避免长期累积撞多窗口上限与吃满内存。
  const session = recordDevToolsOpenedProject(targetDir);
  const renderers = countDevToolsRenderers();
  if (keepOpen || noAutoReset) return;
  const isDisposableDir = targetDir.startsWith(os.tmpdir()) || path.basename(targetDir).startsWith('.wt-');
  const overThreshold = session.count >= DEVTOOLS_AUTO_RECYCLE_PROJECTS || renderers >= DEVTOOLS_AUTO_RECYCLE_RENDERERS;
  if ((isDisposableDir || overThreshold) && !hasOtherActiveReleaseLocks(selfRepoSlug)) {
    const why = isDisposableDir
      ? `已使用临时目录(${path.basename(targetDir)})上传完成`
      : `本轮累计窗口=${session.count} / 渲染进程=${renderers} 达回收阈值`;
    await recycleDevToolsGracefully(activePort, why, explicitPort);
  }
}

async function runDevToolsAction({ port, explicitPort = 0, selfRepoSlug = '', keepOpen = false, noAutoReset = false, projectDir, appid, version, desc, preview, open, qrOut, sizes }) {
  cleanupStaleTempUploads();
  if (open) {
    const qs = new URLSearchParams({ project: projectDir });
    console.log(`[DevTools HTTP :${port}] 正在打开项目 ${projectDir}...`);
    const res = await httpGetJson(`http://127.0.0.1:${port}/v2/open?${qs.toString()}`, 30000);
    assertDevToolsOk('打开项目', res);
    console.log('✅ 已在微信开发者工具中打开项目');
    return;
  }

  if (preview) {
    const dest = path.resolve(qrOut || path.join(process.cwd(), 'tools', `${appid}.preview.qrcode.png`));
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    const qs = new URLSearchParams({
      project: projectDir,
      'qr-format': 'image',
      'qr-output': dest,
    });
    console.log(`[DevTools HTTP :${port}] 正在生成真机预览二维码...`);
    const res = await httpGetJson(`http://127.0.0.1:${port}/v2/preview?${qs.toString()}`, 240000);
    assertDevToolsOk('预览', res);
    console.log(`✅ 预览二维码已生成: ${dest}`);
    return;
  }

  let activePort = port;
  let lastOpenedTarget = projectDir;
  console.log(`[DevTools HTTP :${activePort}] 正在上传版本 ${version} 到微信公众平台...`);
  let up = await uploadViaDevToolsHttp(activePort, projectDir, version, desc, { selfRepoSlug, explicitPort, noAutoReset });
  let res = up.res;
  activePort = up.port;
  let sz = res.json?.info?.size || res.json?.size;
  let dropped = findDroppedSubpackages(sz, sizes);

  // 微信开发者工具 GUI 长期打开项目后，fileUtils 内存索引与 WeappLocalData 容易陈旧，
  // 导致外部 rsync 覆盖 wasmcode/<hash>.wasm.br 后 DevTools 静默漏打（实传 0.00 MB，真机卡「初始化中」/报 load wasm failed!）。
  // 命中时依次采用双层自愈：① 独立干净暂存目录重传（不关 GUI）；② 若遇多窗口上限或仍缺失，自动 /v2/close 或复位重建索引再重传；
  // 二次强校验仍异常则 Fail-Closed 硬熔断，严禁静默交付 0 MB 坏包！
  if (dropped.length > 0) {
    const detail = dropped.map((d) => `${d.name}(本地 ${mb(d.localBytes)} → 实传 ${mb(d.uploadedBytes)})`).join(', ');
    console.warn(`⚠️ 检测到微信开发者工具漏打关键分包：${detail}`);
    console.warn('   自动克隆至干净隔离暂存目录重传（绕过 DevTools 旧窗口文件缓存，不关闭 GUI）...');
    let stageDir = '';
    try {
      stageDir = createCleanUploadStageDir(projectDir, appid);
      lastOpenedTarget = stageDir;
      up = await uploadViaDevToolsHttp(activePort, stageDir, version, desc, { selfRepoSlug, explicitPort, noAutoReset });
      res = up.res;
      activePort = up.port;
      sz = res.json?.info?.size || res.json?.size;
      dropped = findDroppedSubpackages(sz, sizes);
    } catch (stageErr) {
      console.warn(`   ⚠️ 隔离暂存目录重传受限（${stageErr?.message || stageErr}），回退为关闭该工程陈旧窗口重建索引...`);
    } finally {
      if (stageDir) {
        try {
          const closeStageQs = new URLSearchParams({ project: stageDir });
          await httpGetJson(`http://127.0.0.1:${activePort}/v2/close?${closeStageQs.toString()}`, 5000).catch(() => null);
        } catch (_) {}
        try { fs.rmSync(stageDir, { recursive: true, force: true }); } catch (_) {}
      }
    }
    if (dropped.length > 0) {
      console.warn(`🔄 正在关闭该工程在 DevTools 中的陈旧缓存窗口 (/v2/close) 并直接重传版本 ${version}...`);
      const closeQs = new URLSearchParams({ project: projectDir });
      await httpGetJson(`http://127.0.0.1:${activePort}/v2/close?${closeQs.toString()}`, 15000).catch(() => null);
      await new Promise((r) => setTimeout(r, 1800));
      lastOpenedTarget = projectDir;
      up = await uploadViaDevToolsHttp(activePort, projectDir, version, desc, { selfRepoSlug, explicitPort, noAutoReset });
      res = up.res;
      activePort = up.port;
      sz = res.json?.info?.size || res.json?.size;
      dropped = findDroppedSubpackages(sz, sizes);
    }
    if (dropped.length > 0) {
      const stillBad = dropped.map((d) => `${d.name}(本地 ${mb(d.localBytes)} → 实传 ${mb(d.uploadedBytes)})`).join(', ');
      throw new Error(
        `[FAIL-CLOSED] 双重自愈重传后关键分包依然缺失：${stillBad}！\n` +
        `请检查 project.config.json 的 packOptions.ignore 或 game.json 的 subpackages 配置，严禁将缺 wasmcode 的坏包交付体验版！`
      );
    }
    console.log('✅ 自愈重传后，微信实传关键分包体积校验 100% 恢复正常！');
  }

  saveVersionRecord(appid, version, desc, activePort);
  console.log(`✅ 上传成功！版本 ${version} 已推送至微信公众平台「版本管理 → 开发版本」`);
  console.log(`   备注: ${desc}`);
  if (sz) {
    const pkgs = Array.isArray(sz.packages)
      ? sz.packages.map((p) => `${p.name}=${mb(p.size)}`).join(' | ')
      : `total=${mb(sz.total)}`;
    console.log(`   微信实传包体: ${pkgs}`);
  } else if (res.raw && res.raw.trim() && res.raw.trim() !== '{}') {
    console.log('   返回:', res.raw.trim().slice(0, 400));
  }

  await postUploadCleanup(activePort, lastOpenedTarget, {
    selfRepoSlug,
    explicitPort,
    keepOpen,
    noAutoReset,
  });
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    printHelp();
    return;
  }
  if (args.cleanup) {
    cleanupStaleTempUploads(0);
    if (hasOtherActiveReleaseLocks()) {
      console.warn('⚠️ 检测到其他工程正在执行串行发版锁，跳过微信开发者工具重启回收以免中断对方上传。');
      return;
    }
    const cur = await detectDevToolsServicePort(args.port);
    if (!cur) {
      console.log('ℹ️ 微信开发者工具未运行或未开启服务端口，临时目录清理完成。');
      return;
    }
    await recycleDevToolsGracefully(cur.port, '手动执行 --cleanup 用完即清', args.port);
    return;
  }

  const projectDir = resolveProjectDir(args.project);
  const projCfgPath = path.join(projectDir, 'project.config.json');
  const gameJsonPath = path.join(projectDir, 'game.json');
  const projCfg = readJson(projCfgPath);
  const gameJson = fs.existsSync(gameJsonPath) ? readJson(gameJsonPath) : {};
  const appid = String(projCfg.appid || '').trim();
  if (!appid) throw new Error(`${projCfgPath} 缺少 appid`);
  const projectType = projCfg.compileType === 'game' ? 'miniGame' : 'miniProgram';

  if (args.withCdn && !args.check && !args.dryRun && !args.open) {
    const cdnScript = path.join(process.cwd(), 'tools', 'upload_cdn.mjs');
    const fallbackCdn = path.join(DEFAULT_ROOT, 'tools', 'upload_cdn.mjs');
    const targetCdn = fs.existsSync(cdnScript) ? cdnScript : fallbackCdn;
    if (fs.existsSync(targetCdn)) {
      console.log('▶ 先同步 CDN 首包与 StreamingAssets...');
      const r = spawnSync(process.execPath, [targetCdn], { stdio: 'inherit', cwd: path.dirname(path.dirname(targetCdn)) });
      if (r.status !== 0) throw new Error(`upload_cdn.mjs 执行失败 (exit ${r.status})`);
    }
  }

  const repoDir =
    [projectDir, path.resolve(projectDir, '..'), path.resolve(projectDir, '..', '..')].find(
      (d) =>
        fs.existsSync(path.join(d, '.git')) ||
        fs.existsSync(path.join(d, 'package.json')) ||
        fs.existsSync(path.join(d, 'ProjectSettings', 'ProjectSettings.asset')),
    ) || path.resolve(projectDir, '..', '..');
  const version = peekNextVersion(appid, args.ver, repoDir);
  const desc = args.desc || buildDefaultDesc(repoDir);
  const devtools = await detectDevToolsServicePort(args.port);
  const sizes = measurePackageSizes(projectDir, projCfg, gameJson);
  const totalCodeBytes = sizes.mainBytes + sizes.subRoots.reduce((s, x) => s + x.bytes, 0);
  const cdnInfo = parseUnityCdnFirstPackage(projectDir);
  const cdnCheck = cdnInfo ? await headUrl(cdnInfo.url) : null;

  console.log(`=== 微信小游戏自动上传预检 (${projCfg.projectname || appid}) ===`);
  console.log(`  AppID        : ${appid} (${projectType})`);
  console.log(`  导出目录     : ${projectDir}`);
  console.log(`  目标版本     : ${version} | 备注: ${desc}`);
  console.log(`  代码包体     : 主包 ${mb(sizes.mainBytes)} (${sizes.mainFiles} 文件)` +
    (sizes.subRoots.length ? ' | 分包 ' + sizes.subRoots.map((s) => `${s.name} ${mb(s.bytes)}`).join(', ') : '') +
    ` | 合计 ${mb(totalCodeBytes)} | 已忽略 ${mb(sizes.ignoredBytes)}`);
  if (sizes.mainBytes > 4 * 1048576) {
    console.warn(`  ⚠️ 主包超过微信 4 MB 上限 (${mb(sizes.mainBytes)})，上传可能触发 80051！`);
  }
  if (totalCodeBytes > 30 * 1048576) {
    console.warn(`  ⚠️ 代码总包超过微信 30 MB 上限 (${mb(totalCodeBytes)})，上传可能触发 80051！`);
  }
  if (cdnInfo) {
    const ok = cdnCheck && cdnCheck.status === 200;
    console.log(`  首包 CDN     : ${ok ? '✅ HTTP 200' : `❌ HTTP ${cdnCheck?.status || 0} (${cdnCheck?.error || '未上传'})`} → ${cdnInfo.fileName}`);
  }
  console.log(`  DevTools HTTP: ${devtools ? (devtools.loggedIn ? `✅ 端口 ${devtools.port} 已登录` : `⚠️ 端口 ${devtools.port} 未登录`) : '❌ 服务端口未开启或开发者工具未运行'}`);

  if (args.check) {
    if (!devtools || !devtools.loggedIn) {
      console.error('\n❌ 请保持微信开发者工具打开并登录，并在「设置 → 安全设置」开启「服务端口」。');
      process.exit(2);
    }
    console.log('\n✅ 本地自动上传通道已就绪，可直接运行 node tools/upload_wx.mjs 上传版本！');
    return;
  }

  // 首包 CDN 强校验：禁止把 CDN 404 的坏包传上微信后台
  if (!args.open && cdnInfo && !args.skipCdnCheck && (!cdnCheck || cdnCheck.status !== 200)) {
    throw new Error(
      `首包文件尚未在 CDN 生效（${cdnInfo.url} 返回 HTTP ${cdnCheck?.status || 0}），已拦截上传！\n` +
      `请先执行 node tools/upload_cdn.mjs，或追加 --with-cdn 自动同步 CDN 后上传。`
    );
  }

  if (args.dryRun) {
    for (const sub of sizes.subRoots) {
      if (sub.files === 0) throw new Error(`分包 ${sub.name} (${sub.root}) 为空`);
    }
    if (!fs.existsSync(path.join(projectDir, 'game.js'))) throw new Error('缺少 game.js 入口');
    if (!fs.existsSync(gameJsonPath)) throw new Error('缺少 game.json 配置');
    console.log('✅ 本地导出结构、分包、忽略规则、包体上限与首包 CDN 预检全部通过！');
    return;
  }

  if (!devtools || !devtools.loggedIn) {
    console.error('\n❌ 无法连接微信开发者工具服务端口。请确认开发者工具已打开登录，且「设置 → 安全设置 → 服务端口」为开启状态。');
    process.exit(2);
  }

  if (!args.preview && !args.open && projectType === 'miniGame') verifyWxUpload(repoDir);
  if (!args.open) {
    patchUnityWeChatSdkBridge(projectDir);
    ensureUnitySubpackageUploadReadiness(projectDir, projCfg, sizes);
    if (projectType === 'miniProgram') {
      const qaScript = path.resolve(__dirname, '..', '..', '..', '05-qa', 'game-qa-verification', 'scripts', 'verify_wx_miniprogram.mjs');
      if (fs.existsSync(qaScript)) {
        console.log('▶ 执行微信小程序上传前 QA 五层门禁（Fail-Closed）...');
        const qaRes = spawnSync(process.execPath, [qaScript, '--project', projectDir], { stdio: 'inherit' });
        if (qaRes.status !== 0) {
          throw new Error(`微信小程序 QA 门禁未通过（exit ${qaRes.status}），已拦截上传！请先修复上述 P0 阻断项。`);
        }
      }
    }
  }

  const uploadGame = !args.preview && !args.open && projectType === 'miniGame';
  const checkLedger = uploadGame && process.env.WX_SKIP_RELEASE_REPORT !== '1'
    && fs.existsSync(path.join(repoDir, 'wechat-release.json'));
  const ledger = checkLedger ? await import('./wx_release_receipt.mjs') : null;
  const target = ledger?.releaseTarget(repoDir, appid);
  const cdnDataUrl = cdnInfo?.url || ledger?.kitDataUrl(projectDir) || '';
  const selfRepoSlug = path.basename(repoDir).replace(/[^a-zA-Z0-9_-]/g, '_');
  const action = {
    port: devtools.port,
    explicitPort: args.port,
    selfRepoSlug,
    keepOpen: args.keepOpen,
    noAutoReset: args.noAutoReset,
    projectDir,
    appid,
    version,
    desc,
    preview: args.preview,
    open: args.open,
    qrOut: args.qrOut,
    sizes,
  };
  if (!args.preview && !args.open && projectType === 'miniGame' && process.env.WX_CLEAN_UPLOAD === '1') {
    // The original DevTools window may have been closed while its backend was busy.
    // Keep all preflight checks on the real export, then isolate only the upload window.
    const stage = fs.mkdtempSync(path.join(os.tmpdir(), 'wx_clean_upload_verified_'));
    try {
      fs.cpSync(projectDir, stage, { recursive: true, verbatimSymlinks: true });
      execFileSync('diff', ['-qr', projectDir, stage]);
      console.log('✅ 独立上传目录与已验收导出目录逐文件一致');
      await runDevToolsAction({ ...action, projectDir: stage, noAutoReset: true });
    } finally {
      const close = new URLSearchParams({ project: stage });
      await httpGetJson(`http://127.0.0.1:${devtools.port}/v2/close?${close}`, 5000).catch(() => null);
      fs.rmSync(stage, { recursive: true, force: true });
    }
  } else {
    await runDevToolsAction(action);
  }

  if (!uploadGame) return;
  if (process.env.WX_SKIP_RELEASE_REPORT === '1') {
    console.log('ℹ️ 本次微信上传跳过 GameOS 版本中心上报（WX_SKIP_RELEASE_REPORT=1）');
    return;
  }
  try {
    await reportTrialUploadToReleaseCenter({
      appid, version, desc, packageSizeKb: Math.round(totalCodeBytes / 1024),
      cdnDataUrl, repoDir, target, ledger,
    });
  } catch (error) {
    throw new Error(`微信 v${version} 已上传，版本中心同步未确认。请只核对或补报该版本，勿重传微信包。
${error.message}`);
  }
}

function readGaBasicPassword(repoDir) {
  if (process.env.GA_BASIC_AUTH_PASSWORD) return process.env.GA_BASIC_AUTH_PASSWORD.trim();
  if (process.env.GA_ACCESS_PASSWORD) return process.env.GA_ACCESS_PASSWORD.trim();
  // 优先读取线上 CloudRun 实际生效密码（Dockerfile / babySaver config.js），再回退 .env
  const workspaceRoots = [
    path.resolve(repoDir, '..'),
    path.resolve(process.cwd(), '..'),
    process.cwd(),
  ];
  for (const root of workspaceRoots) {
    const dockerPath = path.join(root, 'game-analysis', 'Dockerfile');
    try {
      if (fs.existsSync(dockerPath)) {
        const raw = fs.readFileSync(dockerPath, 'utf-8');
        const m = raw.match(/^\s*ENV\s+GA_BASIC_AUTH_PASSWORD\s*=\s*(.+)\s*$/m);
        if (m && m[1]) return m[1].trim().replace(/^['"]|['"]$/g, '');
      }
    } catch (_) {}
    const envPath = path.join(root, 'game-analysis', '.env');
    try {
      if (fs.existsSync(envPath)) {
        const raw = fs.readFileSync(envPath, 'utf-8');
        const m = raw.match(/^\s*GA_BASIC_AUTH_PASSWORD\s*=\s*(.+)\s*$/m);
        if (m && m[1]) return m[1].trim().replace(/^['"]|['"]$/g, '');
      }
    } catch (_) {}
  }
  return '';
}

async function reportTrialUploadToReleaseCenter({
  appid,
  version,
  desc,
  packageSizeKb,
  cdnDataUrl,
  repoDir,
  target,
  ledger,
}) {
  const password = readGaBasicPassword(repoDir);
  if (target && !password) throw new Error('未配置工作室版本中心凭据');
  if (!password) return;
  const endpoint =
    process.env.GA_RELEASE_REPORT_URL ||
    'https://www.luckygua.cn/game-analysis/api/manage/releases/report';
  let gitCommit = '';
  try {
    gitCommit = execFileSync('git', ['rev-parse', '--short', 'HEAD'], {
      cwd: repoDir,
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
  } catch (_) {}
  const payload = JSON.stringify({
    app_id: appid,
    platform: 'wechat',
    version,
    description: desc,
    package_size_kb: packageSizeKb,
    cdn_data_url: cdnDataUrl,
    git_commit: gitCommit,
    uploaded_by: os.userInfo().username || 'devtools',
    source: 'cli',
  });
  const authHeader = `Basic ${Buffer.from(`ga:${password}`).toString('base64')}`;
  if (target) {
    const row = await ledger.syncTrial(target, endpoint, authHeader, payload);
    console.log(`  📋 GameOS 版本中心已回读最新微信版本 v${row.version}（记录 ${row.id}，${row.stage}）`);
    return;
  }
  await new Promise((resolve) => {
    try {
      const u = new URL(endpoint);
      const lib = u.protocol === 'https:' ? https : http;
      const req = lib.request(
        u,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Content-Length': Buffer.byteLength(payload),
            Authorization: authHeader,
          },
          timeout: 6000,
        },
        (res) => {
          res.resume();
          if (res.statusCode && res.statusCode >= 200 && res.statusCode < 300) {
            console.log(`  📋 已自动同步体验版 v${version} 到 GameOS 版本中心`);
          }
          resolve();
        },
      );
      req.on('error', () => resolve());
      req.on('timeout', () => {
        req.destroy();
        resolve();
      });
      req.write(payload);
      req.end();
    } catch (_) {
      resolve();
    }
  });
}

main().catch((err) => {
  console.error('\n❌ 执行失败:', err?.message || err);
  process.exit(1);
});
