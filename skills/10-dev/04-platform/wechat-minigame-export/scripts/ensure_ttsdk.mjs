#!/usr/bin/env node
/**
 * 自动获取并缓存字节官方 Unity/团结 抖音小游戏转换包 `com.bytedance.starksdk` (TTSDK)。
 * 数据源：团结引擎内置官方版本列表 API `https://bgutools.bytedance.com/v2/ttsdk_version_list`
 * 缓存路径：`~/.config/minigame-export/sdks/com.bytedance.starksdk-<version>`
 *
 * 用法：
 *   node ensure_ttsdk.mjs                  返回本地缓存路径（缺则自动下载解压最新 stable 版）
 *   node ensure_ttsdk.mjs --version 6.9.8  指定版本号
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import https from 'node:https';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const SDK_CACHE_ROOT = path.join(os.homedir(), '.config', 'minigame-export', 'sdks');
const VERSION_LIST_URL = 'https://bgutools.bytedance.com/v2/ttsdk_version_list';

function httpGetBuffer(urlStr, redirects = 5) {
  return new Promise((resolve, reject) => {
    const req = https.get(urlStr, { timeout: 60000 }, (res) => {
      if (res.statusCode >= 300 && res.statusCode < 400 && res.headers.location && redirects > 0) {
        res.resume();
        resolve(httpGetBuffer(res.headers.location, redirects - 1));
        return;
      }
      if (res.statusCode !== 200) {
        res.resume();
        reject(new Error(`HTTP ${res.statusCode} fetching ${urlStr}`));
        return;
      }
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => resolve(Buffer.concat(chunks)));
    });
    req.on('error', reject);
    req.on('timeout', () => req.destroy(new Error(`timeout fetching ${urlStr}`)));
  });
}

function findCachedSdk(wantedVer = '') {
  if (!fs.existsSync(SDK_CACHE_ROOT)) return '';
  const dirs = fs
    .readdirSync(SDK_CACHE_ROOT)
    .filter((d) => d.startsWith('com.bytedance.starksdk-'))
    .sort()
    .reverse();
  for (const d of dirs) {
    if (wantedVer && d !== `com.bytedance.starksdk-${wantedVer}`) continue;
    const full = path.join(SDK_CACHE_ROOT, d);
    if (fs.existsSync(path.join(full, 'package.json'))) return full;
  }
  return '';
}

export async function ensureTtsdk({ version = '', forceDownload = false } = {}) {
  if (!forceDownload) {
    const existing = findCachedSdk(version);
    if (existing) return existing;
  }

  fs.mkdirSync(SDK_CACHE_ROOT, { recursive: true });
  const raw = (await httpGetBuffer(VERSION_LIST_URL)).toString('utf-8');
  const json = JSON.parse(raw);
  const versions = json?.data?.versions || [];
  if (!versions.length) throw new Error('字节官方 TTSDK 版本列表为空');

  const picked = version
    ? versions.find((v) => v.version === version)
    : versions.find((v) => v.tag === 'stable') || versions[0];
  if (!picked || !picked.url) {
    throw new Error(`未在官方版本列表中找到 TTSDK ${version || 'stable'}`);
  }

  const targetDir = path.join(SDK_CACHE_ROOT, `com.bytedance.starksdk-${picked.version}`);
  if (!forceDownload && fs.existsSync(path.join(targetDir, 'package.json'))) {
    return targetDir;
  }

  const tmpZip = path.join(os.tmpdir(), `com.bytedance.starksdk-${picked.version}-${Date.now()}.zip`);
  const tmpDir = path.join(os.tmpdir(), `com.bytedance.starksdk-${picked.version}-${Date.now()}`);
  try {
    console.error(`[ensure_ttsdk] 正在下载官方字节 TTSDK v${picked.version} ...`);
    const buf = await httpGetBuffer(picked.url);
    fs.writeFileSync(tmpZip, buf);
    fs.mkdirSync(tmpDir, { recursive: true });
    const uz = spawnSync('unzip', ['-q', '-o', tmpZip, '-d', tmpDir], { encoding: 'utf-8' });
    if (uz.status !== 0) {
      throw new Error(`解压 TTSDK 失败: ${uz.stderr || uz.stdout}`);
    }
    if (!fs.existsSync(path.join(tmpDir, 'package.json'))) {
      throw new Error(`TTSDK 解压结果缺少 package.json: ${tmpDir}`);
    }
    fs.rmSync(targetDir, { recursive: true, force: true });
    fs.cpSync(tmpDir, targetDir, { recursive: true });
    console.error(`[ensure_ttsdk] ✅ 已缓存官方 TTSDK v${picked.version} -> ${targetDir}`);
    return targetDir;
  } finally {
    fs.rmSync(tmpZip, { force: true });
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

const isCli = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isCli) {
  let ver = '';
  let force = false;
  for (let i = 2; i < process.argv.length; i++) {
    if ((process.argv[i] === '--version' || process.argv[i] === '-v') && process.argv[i + 1]) {
      ver = process.argv[++i];
    } else if (process.argv[i] === '--force') {
      force = true;
    }
  }
  ensureTtsdk({ version: ver, forceDownload: force })
    .then((p) => console.log(p))
    .catch((err) => {
      console.error(`❌ [ensure_ttsdk] ${err?.message || err}`);
      process.exit(1);
    });
}
