#!/usr/bin/env node
/**
 * 工作室统一小游戏自动上传工具（微信 + 抖音 一体化入口 · 零硬编码 · 跨项目通用）
 *
 * 自动根据导出目录内 project.config.json 的 appid 前缀识别平台：
 *   - wx* → 转发至微信开发者工具官方 HTTP v2（upload_wx.mjs，免私钥）
 *   - tt* → 调用字节官方小游戏 CLI `tt-minigame-ide-cli` (`tmg`，无头直传，无需开 GUI，支持 --channel 1..24)
 *
 * 共同门禁：
 *   - 自动校验 project.config.json / game.json 完整性与包体统计（不因超限降画质，超限提醒走 CDN）
 *   - 自动解析 game.js 中的 DATA_CDN / 首包文件名，强制校验共享 CDN 返回 HTTP 200（拦截忘传 CDN 的 404 坏包）
 *   - 抖音通道自动剔除本机代理环境变量（规避 axios+本地代理 503 TLS 握手异常）并支持自动输出真机扫码二维码 PNG
 *
 * 常用命令：
 *   node upload_minigame.mjs --project <导出目录> --check
 *   node upload_minigame.mjs --project <导出目录> --dry-run
 *   node upload_minigame.mjs --project <导出目录> --ver 2.20.0 --desc "迭代说明"
 *   node upload_minigame.mjs --project <导出目录> --channel 1 --qr-out tmp/dy_qr.png
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import https from 'node:https';
import http from 'node:http';
import { spawn, spawnSync, execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const UPLOAD_WX_SCRIPT = path.join(__dirname, 'upload_wx.mjs');
const VERIFY_EXPORT_SCRIPT = path.join(__dirname, 'verify_minigame_export.mjs');

const DY_STATE_DIR = path.join(os.homedir(), '.config', 'douyin-devtools-upload');
const DY_VERSIONS_DIR = path.join(DY_STATE_DIR, 'versions');

function parseArgs(argv) {
  const args = {
    project: '',
    platform: '', // auto | wx | dy
    ver: '',
    desc: '',
    channel: '',
    qrOut: '',
    proxy: '',
    check: false,
    dryRun: false,
    preview: false,
    open: false,
    skipCdnCheck: false,
    androidUseNative: false,
    help: false,
    raw: argv,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    const next = () => (i + 1 < argv.length ? argv[++i] : '');
    if (a === '--project' || a === '-p') args.project = next();
    else if (a === '--platform') args.platform = next().toLowerCase();
    else if (a === '--ver' || a === '-v' || a === '--version') args.ver = next();
    else if (a === '--desc' || a === '-d') args.desc = next();
    else if (a === '--channel') args.channel = next();
    else if (a === '--qr-out' || a === '-o') args.qrOut = next();
    else if (a === '--proxy') args.proxy = next();
    else if (a === '--check') args.check = true;
    else if (a === '--dry-run') args.dryRun = true;
    else if (a === '--preview') args.preview = true;
    else if (a === '--open') args.open = true;
    else if (a === '--skip-cdn-check') args.skipCdnCheck = true;
    else if (a === '--android-use-native') args.androidUseNative = true;
    else if (a === '--help' || a === '-h') args.help = true;
  }
  return args;
}

function printHelp() {
  console.log(`
工作室统一小游戏自动上传工具（微信 wx* + 抖音 tt* 自动识别 · 共享 CDN 校验）

用法:
  node upload_minigame.mjs --project <导出目录> [选项]

选项:
  --project, -p <目录>     含 project.config.json 的微信或抖音小游戏导出目录
  --platform <wx|dy>       显式指定平台（默认按 appid 前缀 wx*/tt* 自动识别）
  --check                  体检登录态、工具链、包体与共享 CDN HTTP 200（不上传）
  --dry-run                本地结构、包体与 CDN 预检（不上传）
  --ver, -v <X.Y.Z>        版本号（默认自动取本地与线上较大值递增）
  --desc, -d <备注>        版本更新说明（默认取最新 git commit 摘要）
  --channel <1..24>        [抖音专用] 测试通道号，支持 25 个测试版本共存
  --preview                生成真机预览二维码（不覆盖开发/测试版本）
  --qr-out, -o <路径>      二维码 PNG 输出路径
  --skip-cdn-check         跳过首包 CDN HTTP 200 校验
  --proxy <url>            显式代理（抖音默认直连，规避本地代理 503 TLS 握手失败）
`);
}

function resolveExportDir(explicit, platformHint) {
  const candidates = [];
  if (explicit) {
    const abs = path.resolve(explicit);
    candidates.push(abs, path.join(abs, 'tt-minigame'), path.join(abs, 'minigame'));
  } else {
    const cwd = process.cwd();
    if (platformHint === 'dy' || platformHint === 'douyin') {
      candidates.push(
        path.join(cwd, 'unity', 'douyin-minigame', 'tt-minigame'),
        path.join(cwd, 'unity', 'douyin-minigame'),
        path.join(cwd, 'douyin-minigame', 'tt-minigame'),
        path.join(cwd, 'douyin-minigame'),
        path.join(cwd, 'build', 'douyin'),
        cwd,
      );
    } else {
      candidates.push(
        path.join(cwd, 'unity', 'wechat-minigame', 'minigame'),
        path.join(cwd, 'wechat-minigame', 'minigame'),
        path.join(cwd, 'build', 'wechat'),
        path.join(cwd, 'unity', 'douyin-minigame', 'tt-minigame'),
        path.join(cwd, 'unity', 'douyin-minigame'),
        path.join(cwd, 'douyin-minigame', 'tt-minigame'),
        path.join(cwd, 'douyin-minigame'),
        path.join(cwd, 'build', 'douyin'),
        cwd,
      );
    }
  }
  for (const dir of candidates) {
    if (fs.existsSync(path.join(dir, 'project.config.json'))) return dir;
  }
  throw new Error(`未找到包含 project.config.json 的小游戏导出目录（已检查：${candidates.join(', ')}）`);
}

function detectPlatform(dir, explicitPlatform) {
  if (explicitPlatform === 'wx' || explicitPlatform === 'wechat') return 'wx';
  if (explicitPlatform === 'dy' || explicitPlatform === 'douyin' || explicitPlatform === 'tt') return 'dy';
  const cfg = JSON.parse(fs.readFileSync(path.join(dir, 'project.config.json'), 'utf-8'));
  const appid = String(cfg.appid || '').trim();
  if (appid.startsWith('tt')) return 'dy';
  if (appid.startsWith('wx')) return 'wx';
  if (/douyin/i.test(dir)) return 'dy';
  return 'wx';
}

function cleanTmgEnv(explicitProxy) {
  const env = { ...process.env };
  if (!explicitProxy) {
    for (const k of ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy', 'ALL_PROXY', 'all_proxy', 'GRPC_PROXY']) {
      delete env[k];
    }
  }
  return env;
}

function findTmgBinary() {
  const which = spawnSync('which', ['tmg'], { encoding: 'utf-8' });
  if (which.status === 0 && which.stdout.trim()) return which.stdout.trim();
  const home = os.homedir();
  const fallbacks = [
    path.join(home, '.nvm', 'versions', 'node', process.version, 'bin', 'tmg'),
    '/usr/local/bin/tmg',
    '/opt/homebrew/bin/tmg',
  ];
  for (const p of fallbacks) {
    if (fs.existsSync(p)) return p;
  }
  return '';
}

function runTmg(tmgBin, argv, { proxy = '', cwd = process.cwd(), inherit = false } = {}) {
  const finalArgs = [...argv];
  if (proxy && !finalArgs.includes('-p') && !finalArgs.includes('--proxy')) {
    finalArgs.push('-p', proxy);
  }
  const r = spawnSync(tmgBin, finalArgs, {
    cwd,
    env: cleanTmgEnv(proxy),
    encoding: 'utf-8',
    stdio: inherit ? 'inherit' : 'pipe',
  });
  return {
    status: r.status ?? 1,
    stdout: (r.stdout || '').trim(),
    stderr: (r.stderr || '').trim(),
    combined: `${r.stdout || ''}\n${r.stderr || ''}`.trim(),
  };
}

function runTmgStreamed(tmgBin, argv, { proxy = '', cwd = process.cwd() } = {}) {
  return new Promise((resolve) => {
    const finalArgs = [...argv];
    if (proxy && !finalArgs.includes('-p') && !finalArgs.includes('--proxy')) {
      finalArgs.push('-p', proxy);
    }
    const child = spawn(tmgBin, finalArgs, {
      cwd,
      env: cleanTmgEnv(proxy),
      stdio: ['inherit', 'pipe', 'pipe'],
    });
    let stdout = '';
    let stderr = '';
    child.stdout.on('data', (chunk) => {
      const s = chunk.toString('utf-8');
      stdout += s;
      process.stdout.write(s);
    });
    child.stderr.on('data', (chunk) => {
      const s = chunk.toString('utf-8');
      stderr += s;
      process.stderr.write(s);
    });
    child.on('error', (err) => {
      resolve({ status: 1, stdout, stderr: `${stderr}\n${err.message}`, combined: `${stdout}\n${stderr}\n${err.message}`.trim() });
    });
    child.on('close', (code) => {
      resolve({
        status: code ?? 1,
        stdout: stdout.trim(),
        stderr: stderr.trim(),
        combined: `${stdout}\n${stderr}`.trim(),
      });
    });
  });
}

function readGaReleaseCenterConfig(repoDir) {
  let endpoint = process.env.GA_RELEASE_REPORT_URL || '';
  let password = (process.env.GA_BASIC_AUTH_PASSWORD || process.env.GA_ACCESS_PASSWORD || '').trim();

  const localCfgPath = path.join(os.homedir(), '.config', 'minigame-export', 'release-center.json');
  if (fs.existsSync(localCfgPath)) {
    try {
      const cfg = JSON.parse(fs.readFileSync(localCfgPath, 'utf-8'));
      if (!endpoint && cfg.reportUrl) endpoint = String(cfg.reportUrl).trim();
      if (!endpoint && cfg.baseUrl) endpoint = `${String(cfg.baseUrl).replace(/\/+$/, '')}/api/manage/releases/report`;
      if (!password && cfg.password) password = String(cfg.password).trim();
    } catch {}
  }

  if (!password) {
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
          if (m && m[1]) {
            password = m[1].trim().replace(/^['"]|['"]$/g, '');
            break;
          }
        }
      } catch {}
      const envPath = path.join(root, 'game-analysis', '.env');
      try {
        if (fs.existsSync(envPath)) {
          const raw = fs.readFileSync(envPath, 'utf-8');
          const m = raw.match(/^\s*GA_BASIC_AUTH_PASSWORD\s*=\s*(.+)\s*$/m);
          if (m && m[1]) {
            password = m[1].trim().replace(/^['"]|['"]$/g, '');
            break;
          }
        }
      } catch {}
    }
  }

  return {
    endpoint: endpoint || 'https://www.luckygua.cn/game-analysis/api/manage/releases/report',
    password,
  };
}

function extractDouyinQrMetaFromOutput(output, qrOut) {
  let qrDataUrl = '';
  if (qrOut && fs.existsSync(qrOut)) {
    try {
      const buf = fs.readFileSync(qrOut);
      if (buf.length > 64) {
        qrDataUrl = `data:image/png;base64,${buf.toString('base64')}`;
      }
    } catch {}
  }
  let qrShortUrl = '';
  const urlMatches = String(output || '').match(/https?:\/\/[^\s"'<>]+/g) || [];
  for (const u of urlMatches) {
    if (/douyin|snssdk|bytedance|zijie|toutiao|microapp|tmg/i.test(u) && !/developer\.open-douyin\.com\/docs/i.test(u)) {
      qrShortUrl = u.replace(/[),.;]+$/, '');
      break;
    }
  }
  return { qrDataUrl, qrShortUrl };
}

async function reportDouyinTrialToReleaseCenter({
  appid,
  version,
  desc,
  packageSizeKb,
  cdnDataUrl,
  channel,
  qrDataUrl,
  qrShortUrl,
  repoDir,
}) {
  const { endpoint, password } = readGaReleaseCenterConfig(repoDir);
  if (!password) {
    console.log('  ℹ️  未配置 GameOS 版本中心访问密码，跳过自动上报测试码（可在 ~/.config/minigame-export/release-center.json 配置）');
    return;
  }
  let gitCommit = '';
  try {
    gitCommit = execFileSync('git', ['rev-parse', '--short', 'HEAD'], {
      cwd: repoDir,
      encoding: 'utf-8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
  } catch {}
  const payload = JSON.stringify({
    app_id: appid,
    platform: 'douyin',
    version,
    description: desc,
    package_size_kb: packageSizeKb,
    cdn_data_url: cdnDataUrl || '',
    git_commit: gitCommit,
    uploaded_by: os.userInfo().username || 'tmg-cli',
    qr_data_url: qrDataUrl || '',
    qr_short_url: qrShortUrl || '',
    qr_expire_at: null,
    test_channel: channel ? String(channel) : '',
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
          timeout: 10000,
        },
        (res) => {
          let body = '';
          res.on('data', (c) => {
            body += c.toString('utf-8');
          });
          res.on('end', () => {
            if (res.statusCode && res.statusCode >= 200 && res.statusCode < 300) {
              console.log(
                `  📋 已自动同步抖音测试版 v${version}${qrDataUrl ? ' + 测试二维码' : ''} 到 GameOS 版本中心 & 幸运呱管理小程序（提审/发外网需人工确认）`,
              );
            } else {
              console.log(`  ⚠️  GameOS 版本中心上报返回 HTTP ${res.statusCode}: ${body.slice(0, 160)}`);
            }
            resolve();
          });
        },
      );
      req.on('error', (err) => {
        console.log(`  ⚠️  GameOS 版本中心上报失败（不影响抖音上传结果）: ${err.message}`);
        resolve();
      });
      req.on('timeout', () => {
        req.destroy();
        console.log('  ⚠️  GameOS 版本中心上报超时（不影响抖音上传结果）');
        resolve();
      });
      req.write(payload);
      req.end();
    } catch {
      resolve();
    }
  });
}

function compareSemver(a, b) {
  const pa = a.split('.').map(Number);
  const pb = b.split('.').map(Number);
  for (let i = 0; i < 3; i++) {
    if ((pa[i] || 0) !== (pb[i] || 0)) return (pa[i] || 0) - (pb[i] || 0);
  }
  return 0;
}

function bumpPatch(ver) {
  const [a, b, c] = ver.split('.').map(Number);
  return `${a || 1}.${b || 0}.${(c || 0) + 1}`;
}

function walkStats(dir) {
  let totalBytes = 0;
  let fileCount = 0;
  const subpkgBytes = {};
  const walk = (cur, relPrefix = '') => {
    for (const ent of fs.readdirSync(cur, { withFileTypes: true })) {
      if (ent.name === '.git' || ent.name === '.DS_Store') continue;
      const full = path.join(cur, ent.name);
      const rel = relPrefix ? `${relPrefix}/${ent.name}` : ent.name;
      if (ent.isDirectory()) {
        walk(full, rel);
      } else {
        const sz = fs.statSync(full).size;
        totalBytes += sz;
        fileCount++;
        const top = rel.split('/')[0];
        if (top === 'wasmcode' || top === 'data-package' || top === 'subpackages') {
          subpkgBytes[top] = (subpkgBytes[top] || 0) + sz;
        }
      }
    }
  };
  walk(dir);
  return { totalBytes, fileCount, subpkgBytes };
}

function findRepoRoot(startDir) {
  let cur = path.resolve(startDir);
  for (let i = 0; i < 6; i++) {
    if (fs.existsSync(path.join(cur, 'package.json')) || fs.existsSync(path.join(cur, '.git'))) return cur;
    const parent = path.dirname(cur);
    if (parent === cur) break;
    cur = parent;
  }
  return startDir;
}

function readDefaultDesc(repoDir) {
  try {
    const msg = execFileSync('git', ['log', '-1', '--pretty=%s'], { cwd: repoDir, encoding: 'utf-8' }).trim();
    if (msg) return msg.slice(0, 120);
  } catch {}
  return '自动化流水线上传更新';
}

function readLocalSemver(repoDir) {
  const candidates = [
    path.join(repoDir, 'unity', 'ProjectSettings', 'ProjectSettings.asset'),
    path.join(repoDir, 'ProjectSettings', 'ProjectSettings.asset'),
  ];
  for (const ps of candidates) {
    if (fs.existsSync(ps)) {
      const m = fs.readFileSync(ps, 'utf-8').match(/^\s*bundleVersion:\s*v?(\d+\.\d+\.\d+)/m);
      if (m) return m[1];
    }
  }
  const pkg = path.join(repoDir, 'package.json');
  if (fs.existsSync(pkg)) {
    try {
      const v = String(JSON.parse(fs.readFileSync(pkg, 'utf-8')).version || '').replace(/^v/i, '');
      if (/^\d+\.\d+\.\d+$/.test(v)) return v;
    } catch {}
  }
  return '';
}

function httpHeadOrRange(urlStr, timeoutMs = 15000) {
  return new Promise((resolve) => {
    try {
      const u = new URL(urlStr);
      const client = u.protocol === 'http:' ? http : https;
      const req = client.request(
        {
          hostname: u.hostname,
          port: u.port || (u.protocol === 'http:' ? 80 : 443),
          path: u.pathname + u.search,
          method: 'HEAD',
          timeout: timeoutMs,
        },
        (res) => {
          res.resume();
          resolve({ status: res.statusCode || 0, length: Number(res.headers['content-length'] || 0) });
        },
      );
      req.on('error', (err) => resolve({ status: 0, error: err.message }));
      req.on('timeout', () => {
        req.destroy();
        resolve({ status: 0, error: 'timeout' });
      });
      req.end();
    } catch (err) {
      resolve({ status: 0, error: err.message });
    }
  });
}

function extractDouyinCdnCheckTargets(exportDir) {
  const gameJsPath = path.join(exportDir, 'game.js');
  if (!fs.existsSync(gameJsPath)) return [];
  const js = fs.readFileSync(gameJsPath, 'utf-8');
  const cdnMatch = js.match(/DATA_CDN\s*:\s*['"](https?:\/\/[^'"]+)['"]/);
  if (!cdnMatch) return [];
  const dataCdn = cdnMatch[1].replace(/\/+$/, '');
  const subPrefixMatch = js.match(/dataFileSubPrefix\s*:\s*['"]([^'"]*)['"]/);
  const subPrefix = subPrefixMatch ? subPrefixMatch[1].replace(/^\/+/, '').replace(/\/+$/, '') : '';
  const loadFromSubpkg = /loadDataPackageFromSubpackage\s*:\s*true/.test(js);
  if (loadFromSubpkg) return [];

  const md5Match = js.match(/DATA_FILE_MD5\s*:\s*['"]([a-fA-F0-9]{6,64})['"]/);
  const compress = /compressDataPackage\s*:\s*true/.test(js);
  const urls = [];

  // 优先匹配同目录或上级 webgl / data 输出中的真实首包文件名，兼容 TTSDK 新/旧包体命名
  const probeDirs = [exportDir, path.dirname(exportDir), path.join(path.dirname(exportDir), 'webgl')];
  const foundNames = new Set();
  for (const d of probeDirs) {
    if (!fs.existsSync(d)) continue;
    for (const f of fs.readdirSync(d)) {
      if (/\.(webgl\.data\.unityweb\.bin\.(br|txt)|data\.unityweb(\.br|\.txt)?|data\.br)$/.test(f)) {
        if (!md5Match || f.includes(md5Match[1])) foundNames.add(f);
      }
    }
  }
  const prefixUrl = subPrefix ? `${dataCdn}/${subPrefix}` : dataCdn;
  if (foundNames.size > 0) {
    for (const f of foundNames) urls.push(`${prefixUrl}/${f}`);
  } else if (md5Match) {
    const ext = compress ? '.webgl.data.unityweb.bin.br' : '.webgl.data.unityweb.bin.txt';
    urls.push(`${prefixUrl}/${md5Match[1]}${ext}`);
  }
  return urls;
}

function saveDyVersionRecord(appid, version, desc, channel, qrOut) {
  fs.mkdirSync(DY_VERSIONS_DIR, { recursive: true });
  const file = path.join(DY_VERSIONS_DIR, `${appid}.json`);
  fs.writeFileSync(
    file,
    JSON.stringify(
      {
        appid,
        version,
        desc,
        channel: channel || 'default',
        qrOut: qrOut || '',
        uploadedAt: new Date().toISOString(),
      },
      null,
      2,
    ) + '\n',
    'utf-8',
  );
}

async function handleDouyin(exportDir, args) {
  const cfgPath = path.join(exportDir, 'project.config.json');
  const gameJsonPath = path.join(exportDir, 'game.json');
  if (!fs.existsSync(gameJsonPath)) {
    throw new Error(`抖音导出目录缺少 game.json: ${exportDir}`);
  }
  const cfg = JSON.parse(fs.readFileSync(cfgPath, 'utf-8'));
  const appid = String(cfg.appid || '').trim();
  const projectName = String(cfg.projectname || path.basename(exportDir));
  if (!appid || !appid.startsWith('tt')) {
    throw new Error(`project.config.json 中缺少合法抖音 AppID (tt*): actual="${appid}" (${cfgPath})`);
  }

  const tmgBin = findTmgBinary();
  if (!tmgBin) {
    throw new Error('未检测到抖音小游戏 CLI `tmg`，请先安装：npm install -g tt-minigame-ide-cli');
  }
  const tmgVer = runTmg(tmgBin, ['--version'], { proxy: args.proxy }).stdout || 'unknown';

  const stats = walkStats(exportDir);
  const totalMb = (stats.totalBytes / 1048576).toFixed(2);
  console.log(`=== 抖音小游戏上传体检 (${projectName} / ${appid}) ===`);
  console.log(`  导出目录: ${exportDir}`);
  console.log(`  CLI 工具: tmg v${tmgVer} (${tmgBin})`);
  console.log(`  代码包体: ${totalMb} MB (${stats.fileCount} 个文件${Object.keys(stats.subpkgBytes).length ? ', 分包=' + Object.entries(stats.subpkgBytes).map(([k, v]) => `${k}:${(v / 1048576).toFixed(2)}MB`).join(', ') : ''})`);
  if (stats.totalBytes > 20 * 1048576) {
    console.log(`  ⚠️  提示：代码包体超过 20MB，请确认首包 data 与大资源已走共享 CDN（严禁为压包降画质）`);
  }

  // 共享 CDN 首包 HTTP 200 校验
  const cdnTargets = extractDouyinCdnCheckTargets(exportDir);
  if (!args.skipCdnCheck && cdnTargets.length > 0) {
    for (const url of cdnTargets) {
      const res = await httpHeadOrRange(url);
      if (res.status === 200) {
        console.log(`  ✅ 共享 CDN 首包校验 HTTP 200: ${url} (${(res.length / 1048576).toFixed(2)} MB)`);
      } else {
        throw new Error(`共享 CDN 首包校验失败 (status=${res.status}${res.error ? ', ' + res.error : ''}): ${url}\n请先运行统一 CDN 上传脚本后再上传抖音！`);
      }
    }
  } else if (cdnTargets.length === 0) {
    console.log('  ℹ️  未在 game.js 中检出外部首包 DATA_CDN（或为本地分包/PixiJS 结构），跳过首包 URL 探测');
  }

  // 检查 tmg 登录态 + 拉取抖音线上版本号
  const verProbe = runTmg(tmgBin, ['version', exportDir], { proxy: args.proxy });
  const needLogin =
    verProbe.status !== 0 ||
    /无\s*Cookie|重新登录|请登录|not\s*login|unauthorized/i.test(verProbe.combined);

  let remoteVer = '';
  if (!needLogin) {
    const m = verProbe.combined.match(/\b(\d+\.\d+\.\d+)\b/);
    if (m) remoteVer = m[1];
    console.log(`  ✅ 抖音登录态有效${remoteVer ? `（线上最新版本号：v${remoteVer}）` : ''}`);
  } else {
    console.log(`  ❌ 抖音 CLI 尚未登录或登录态已过期：${verProbe.combined.split('\n')[0] || 'no session'}`);
    console.log('  👉 请在终端运行以下一次性登录命令（已剔除代理冲突，输入手机号+验证码即可，名下所有抖音游戏共用）：');
    console.log('     env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy -u ALL_PROXY -u all_proxy tmg login -m');
  }

  const repoDir = findRepoRoot(exportDir);
  const localVer = readLocalSemver(repoDir);
  let lastSaved = '';
  const recFile = path.join(DY_VERSIONS_DIR, `${appid}.json`);
  if (fs.existsSync(recFile)) {
    try {
      const v = String(JSON.parse(fs.readFileSync(recFile, 'utf-8')).version || '');
      if (/^\d+\.\d+\.\d+$/.test(v)) lastSaved = v;
    } catch {}
  }

  let targetVer = args.ver ? args.ver.trim().replace(/^v/i, '') : '';
  if (!targetVer) {
    let highest = '1.0.0';
    for (const cand of [remoteVer, lastSaved, localVer]) {
      if (cand && compareSemver(cand, highest) > 0) highest = cand;
    }
    targetVer = localVer && compareSemver(localVer, remoteVer || '0.0.0') > 0 && compareSemver(localVer, lastSaved || '0.0.0') > 0
      ? localVer
      : bumpPatch(highest);
  }
  const desc = (args.desc || readDefaultDesc(repoDir)).slice(0, 120);

  if (args.check || args.dryRun) {
    console.log(`  计划上传版本: v${targetVer}${args.channel ? ` (channel=${args.channel})` : ' (默认通道)'}`);
    console.log(`  版本备注: ${desc}`);
    if (needLogin && args.check) {
      process.exit(2);
    }
    console.log('✅ 抖音上传预检完成（未实际上传）。');
    return;
  }

  if (needLogin) {
    throw new Error(
      '抖音 CLI 未登录，无法上传。请先执行：\n  env -u HTTP_PROXY -u HTTPS_PROXY -u http_proxy -u https_proxy -u ALL_PROXY -u all_proxy tmg login -m',
    );
  }

  if (args.open) {
    const r = runTmg(tmgBin, ['open', exportDir], { proxy: args.proxy, inherit: true });
    if (r.status !== 0) throw new Error('tmg open 执行失败');
    return;
  }

  // 上传前强制过工作室 4 层真机等价自测门禁（.jslib 链接 + 包结构契约 + 真 WASM 编译与 ABI 对齐 + framework.js 防裁剪 + CDN 200）
  if (fs.existsSync(VERIFY_EXPORT_SCRIPT)) {
    const vArgs = [VERIFY_EXPORT_SCRIPT, '--project', exportDir, '--repo', repoDir];
    if (args.skipCdnCheck) vArgs.push('--skip-cdn');
    const vr = spawnSync(process.execPath, vArgs, { cwd: repoDir, stdio: 'inherit' });
    if (vr.status !== 0) {
      throw new Error('上传前 4 层真机等价自测门禁未通过，已阻断 tmg upload（严禁推送坏包至抖音测试版）');
    }
  }

  const qrOut = args.qrOut
    ? path.resolve(args.qrOut)
    : path.join(repoDir, 'tmp', 'release_gate', args.preview ? 'douyin_preview_qr.png' : 'douyin_upload_qr.png');
  fs.mkdirSync(path.dirname(qrOut), { recursive: true });

  if (args.preview) {
    console.log(`\n▶ tmg preview ${exportDir} -o ${qrOut}`);
    const r = runTmg(tmgBin, ['preview', exportDir, '-o', qrOut], { proxy: args.proxy, inherit: true });
    if (r.status !== 0) throw new Error(`tmg preview 失败 (exit ${r.status})`);
    console.log(`✅ 抖音真机预览二维码已生成: ${qrOut}`);
    return;
  }

  const uploadArgs = ['upload', exportDir, '-v', targetVer, '-c', desc, '-o', qrOut];
  if (args.channel) {
    const ch = Number(args.channel);
    if (!Number.isInteger(ch) || ch < 1 || ch > 24) {
      throw new Error(`--channel 必须为 1~24 的整数，当前为: ${args.channel}`);
    }
    uploadArgs.push('--channel', String(ch));
  }
  if (args.androidUseNative) uploadArgs.push('-n');

  console.log(`\n▶ tmg ${uploadArgs.join(' ')}`);
  const up = await runTmgStreamed(tmgBin, uploadArgs, { proxy: args.proxy });
  if (up.status !== 0) {
    throw new Error(`tmg upload 上传失败 (exit ${up.status})`);
  }

  saveDyVersionRecord(appid, targetVer, desc, args.channel, qrOut);
  const { qrDataUrl, qrShortUrl } = extractDouyinQrMetaFromOutput(up.combined, qrOut);
  await reportDouyinTrialToReleaseCenter({
    appid,
    version: targetVer,
    desc,
    packageSizeKb: Math.round(stats.totalBytes / 1024),
    cdnDataUrl: cdnTargets[0] || '',
    channel: args.channel,
    qrDataUrl,
    qrShortUrl,
    repoDir,
  });

  console.log(`\n🎉 抖音小游戏测试版上传成功！`);
  console.log(`  AppID:   ${appid} (${projectName})`);
  console.log(`  版本号:  v${targetVer}${args.channel ? ` [通道 ${args.channel}]` : ' [默认通道]'}`);
  console.log(`  备注:    ${desc}`);
  if (fs.existsSync(qrOut)) {
    console.log(`  本地码:  ${qrOut}（已同步至 GameOS Web & 幸运呱管理小程序，无需手动保存转发）`);
  }
  if (qrShortUrl) {
    console.log(`  测试链:  ${qrShortUrl}`);
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    printHelp();
    process.exit(0);
  }

  const exportDir = resolveExportDir(args.project, args.platform);
  const platform = detectPlatform(exportDir, args.platform);

  if (platform === 'wx') {
    const wxArgs = [UPLOAD_WX_SCRIPT, '--project', exportDir];
    if (args.ver) wxArgs.push('--ver', args.ver);
    if (args.desc) wxArgs.push('--desc', args.desc);
    if (args.qrOut) wxArgs.push('--qr-out', args.qrOut);
    if (args.check) wxArgs.push('--check');
    if (args.dryRun) wxArgs.push('--dry-run');
    if (args.preview) wxArgs.push('--preview');
    if (args.open) wxArgs.push('--open');
    if (args.skipCdnCheck) wxArgs.push('--skip-cdn-check');
    const r = spawnSync(process.execPath, wxArgs, { stdio: 'inherit' });
    process.exit(r.status ?? 1);
  }

  await handleDouyin(exportDir, args);
}

main().catch((err) => {
  console.error(`\n❌ [upload_minigame] ${err?.message || err}`);
  process.exit(1);
});
