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

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const DEFAULT_ROOT = path.resolve(__dirname, '..');

const STATE_DIR = path.join(os.homedir(), '.config', 'wechat-devtools-upload');
const VERSIONS_DIR = path.join(STATE_DIR, 'versions');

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
  --port <端口号>          显式指定服务端口（默认自动读取 .ide 文件）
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

/**
 * 防止微信开发者工具因以下两个已知坑把 Unity wasmcode 分包上传成 0.00 MB (13 字节) 导致真机永久卡「初始化中」：
 *   1) project.config.json 未显式关闭 ignoreUploadUnusedFiles/ignoreDevUnusedFiles 时，DevTools 本地配置可能误过滤动态加载的 .wasm.br；
 *   2) 影子导出 rsync --delete 覆盖已打开的 DevTools 工程目录后，Electron Chokidar 文件索引偶现丢掉新建/重命名的 wasmcode/*.wasm.br。
 * 在上传前显式写回安全配置，并规范权限 + 刷新各非空分包目录 mtime，促使文件监听立即重扫分包。
 */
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
      fs.writeFileSync(projCfgPath, JSON.stringify(projCfg, null, 2) + '\n', 'utf-8');
      console.log('🔧 已在 project.config.json 显式关闭 ignoreUploadUnusedFiles / ignoreDevUnusedFiles（保护 Unity 动态 WASM 分包）');
    }
  }

  const now = new Date();
  for (const sub of sizes?.subRoots || []) {
    const subDir = path.join(projectDir, sub.root.replace(/\/+$/, ''));
    if (!fs.existsSync(subDir)) continue;
    try {
      for (const ent of fs.readdirSync(subDir, { withFileTypes: true })) {
        if (!ent.isFile()) continue;
        const fp = path.join(subDir, ent.name);
        try {
          const st = fs.statSync(fp);
          if ((st.mode & 0o777) === 0o600) fs.chmodSync(fp, 0o644);
          fs.utimesSync(fp, now, now);
        } catch (_) {}
      }
      // 触发一次目录项变更事件（创建即删），强制已打开的 DevTools 窗口重建该分包目录索引
      const marker = path.join(subDir, '.wx_subpkg_sync_probe');
      fs.writeFileSync(marker, '1');
      fs.unlinkSync(marker);
    } catch (_) {}
  }
}

function findTruncatedUploadedSubpackages(sizes, sz) {
  const bad = [];
  if (!sz || !Array.isArray(sz.packages) || !sizes || !Array.isArray(sizes.subRoots)) return bad;
  const normPkgName = (raw) => String(raw || '').replace(/^\/+|\/+$/g, '');
  for (const sub of sizes.subRoots) {
    // 只强检 >= 64 KB 的真实内容分包（例如 4~6 MB 的 wasmcode）
    if (sub.bytes < 65536) continue;
    const expectedKey = normPkgName(sub.root || sub.name);
    const match = sz.packages.find((p) => {
      const k = normPkgName(p?.name);
      return k === expectedKey || k === normPkgName(sub.name);
    });
    const uploadedBytes = match && typeof match.size === 'number' ? match.size : 0;
    const minAcceptable = Math.floor(sub.bytes * 0.5);
    if (uploadedBytes < minAcceptable) {
      bad.push({ name: sub.name, localBytes: sub.bytes, uploadedBytes });
    }
  }
  return bad;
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

<<<<<<< Updated upstream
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

async function uploadViaDevToolsHttp(port, targetDir, version, desc) {
  const qs = new URLSearchParams({ project: targetDir, version, desc });
  let res = await httpGetJson(`http://127.0.0.1:${port}/v2/upload?${qs.toString()}`, 240000);
  // 微信开发者工具 Electron v2.02 已知缺陷：首次直接调 /v2/upload 跳过了 initElectronBackend，
  // 报 _winIdAndProjectPathMap；先调一次 /v2/preview?qr-format=base64 完成窗口映射预热后再重传即可 100% 命中。
  if (res.status !== 200 && /_winIdAndProjectPathMap|RENDERER_PROJECT/.test(res.raw || '')) {
    console.log(`[DevTools HTTP :${port}] 检测到 Electron 窗口映射未初始化，先调 /v2/preview 预热后再上传...`);
    const warmQs = new URLSearchParams({ project: targetDir, 'qr-format': 'base64' });
    await httpGetJson(`http://127.0.0.1:${port}/v2/preview?${warmQs.toString()}`, 120000).catch(() => null);
    await new Promise((r) => setTimeout(r, 1500));
    res = await httpGetJson(`http://127.0.0.1:${port}/v2/upload?${qs.toString()}`, 240000);
  }
  assertDevToolsOk('上传', res);
  return res;
}

=======
>>>>>>> Stashed changes
async function runDevToolsAction({ port, projectDir, appid, version, desc, preview, open, qrOut, sizes }) {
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

<<<<<<< Updated upstream
  console.log(`[DevTools HTTP :${port}] 正在上传版本 ${version} 到微信公众平台...`);
  let res = await uploadViaDevToolsHttp(port, projectDir, version, desc);
  let sz = res.json?.info?.size || res.json?.size;
  let dropped = findDroppedSubpackages(sz, sizes);

  // 微信开发者工具 GUI 长期打开项目后，fileUtils 内存索引与 WeappLocalData 容易陈旧，
  // 导致外部 rsync 覆盖 wasmcode/<hash>.wasm.br 后 DevTools 静默漏打（实传 0.00 MB，真机报 load wasm failed!）。
  // 命中时自动通过独立干净暂存目录重传并二次强校验，严禁静默交付 0 MB 坏包！
  if (dropped.length > 0) {
    const detail = dropped.map((d) => `${d.name}(本地 ${mb(d.localBytes)} → 实传 ${mb(d.uploadedBytes)})`).join(', ');
    console.warn(`⚠️ 检测到微信开发者工具漏打关键分包：${detail}`);
    console.warn('   自动克隆至干净隔离暂存目录重传（绕过 DevTools 旧窗口文件缓存，不关闭 GUI）...');
    let stageDir = '';
    try {
      stageDir = createCleanUploadStageDir(projectDir, appid);
      res = await uploadViaDevToolsHttp(port, stageDir, version, desc);
      sz = res.json?.info?.size || res.json?.size;
      dropped = findDroppedSubpackages(sz, sizes);
    } finally {
      if (stageDir) {
        try { fs.rmSync(stageDir, { recursive: true, force: true }); } catch (_) {}
      }
    }
    if (dropped.length > 0) {
      const stillBad = dropped.map((d) => `${d.name}(本地 ${mb(d.localBytes)} → 实传 ${mb(d.uploadedBytes)})`).join(', ');
      throw new Error(
        `[FAIL-CLOSED] 隔离目录重传后关键分包依然缺失：${stillBad}！\n` +
        `请检查 project.config.json 的 packOptions.ignore 或 game.json 的 subpackages 配置，严禁将缺 wasmcode 的坏包交付体验版！`
      );
    }
=======
  const qs = new URLSearchParams({ project: projectDir, version, desc });
  const doUpload = async () => {
    let res = await httpGetJson(`http://127.0.0.1:${port}/v2/upload?${qs.toString()}`, 240000);
    // 微信开发者工具 Electron v2.02 已知缺陷：首次直接调 /v2/upload 跳过了 initElectronBackend，
    // 报 _winIdAndProjectPathMap；先调一次 /v2/preview?qr-format=base64 完成窗口映射预热后再重传即可 100% 命中。
    if (res.status !== 200 && /_winIdAndProjectPathMap|RENDERER_PROJECT/.test(res.raw || '')) {
      console.log(`[DevTools HTTP :${port}] 检测到 Electron 窗口映射未初始化，先调 /v2/preview 预热后再上传...`);
      const warmQs = new URLSearchParams({ project: projectDir, 'qr-format': 'base64' });
      await httpGetJson(`http://127.0.0.1:${port}/v2/preview?${warmQs.toString()}`, 120000).catch(() => null);
      await new Promise((r) => setTimeout(r, 1500));
      res = await httpGetJson(`http://127.0.0.1:${port}/v2/upload?${qs.toString()}`, 240000);
    }
    assertDevToolsOk('上传', res);
    return res;
  };

  console.log(`[DevTools HTTP :${port}] 正在上传版本 ${version} 到微信公众平台...`);
  let res = await doUpload();
  let sz = res.json?.info?.size || res.json?.size;
  let badSubs = findTruncatedUploadedSubpackages(sizes, sz);

  // Fail-Closed 自愈：若 DevTools 实传分包异常缩水（例如 rsync 后 Chokidar 缓存陈旧导致 /wasmcode/=0.00 MB），
  // 自动关闭该工程的 DevTools 缓存窗口重建索引并重传一次；若仍异常则硬阻断，严禁把缺 WASM 的坏包放行到体验版！
  if (badSubs.length > 0) {
    const summary = badSubs.map((b) => `${b.name}(本地 ${mb(b.localBytes)} vs 实传 ${mb(b.uploadedBytes)})`).join(', ');
    console.warn(`⚠️  检测到微信开发者工具分包缓存脱节：${summary}`);
    console.warn(`🔄 正在关闭该工程在 DevTools 中的陈旧缓存窗口 (/v2/close) 并自动重传版本 ${version}...`);
    const closeQs = new URLSearchParams({ project: projectDir });
    await httpGetJson(`http://127.0.0.1:${port}/v2/close?${closeQs.toString()}`, 15000).catch(() => null);
    await new Promise((r) => setTimeout(r, 1800));
    res = await doUpload();
    sz = res.json?.info?.size || res.json?.size;
    badSubs = findTruncatedUploadedSubpackages(sizes, sz);
    if (badSubs.length > 0) {
      const retrySummary = badSubs.map((b) => `${b.name}(本地 ${mb(b.localBytes)} vs 实传 ${mb(b.uploadedBytes)})`).join(', ');
      throw new Error(
        `微信实传分包完整性门禁失败（Fail-Closed）：${retrySummary}！\n` +
        `该包缺失关键 WASM/资源分包，真机将永久卡在「初始化中」，已中止上报。请检查微信开发者工具项目设置与 wasmcode 目录后重试。`
      );
    }
    console.log('✅ 自动关闭陈旧窗口重传后，微信实传分包体积校验 100% 恢复正常！');
>>>>>>> Stashed changes
  }

  saveVersionRecord(appid, version, desc, port);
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
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    printHelp();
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

  const repoDir = path.resolve(projectDir, '..', '..');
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

  await runDevToolsAction({
    port: devtools.port,
    projectDir,
    appid,
    version,
    desc,
    preview: args.preview,
    open: args.open,
    qrOut: args.qrOut,
    sizes,
  });

  // 体验版上传成功后，静默异步上报至经分统一版本管理台账（最佳努力，绝不阻断上传主流程）
  if (!args.preview && !args.open && projectType === 'miniGame') {
    await reportTrialUploadToReleaseCenter({
      appid,
      version,
      desc,
      packageSizeKb: Math.round(totalCodeBytes / 1024),
      cdnDataUrl: cdnInfo?.url || '',
      repoDir,
    });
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
}) {
  const password = readGaBasicPassword(repoDir);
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
            console.log(`  📋 已自动同步体验版 v${version} 到经分版本管理中心`);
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
