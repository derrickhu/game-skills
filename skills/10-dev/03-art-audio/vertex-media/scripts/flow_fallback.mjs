#!/usr/bin/env node
/**
 * Google Flow (https://flow.google.com/) automatic fallback runner for vertex-media.
 *
 * Uses a dedicated persistent Chrome profile (~/.config/vertex/flow-profile) so users
 * sign in once in real Google Chrome (`node flow_fallback.mjs login`), and subsequent
 * video (Veo 3.1 - Lite / Omni 1.2 Flash) & image (Nano Banana 3) generations can fall
 * back cleanly when Vertex AI hits HTTP 403 Spend cap / 429 quota limits.
 *
 * Strict compliance:
 * - Never bypasses authentication, anti-bot gates, or CAPTCHAs.
 * - Exits cleanly with code 41 (FLOW_AUTH_REQUIRED) or 42 (FLOW_VERIFICATION_REQUIRED)
 *   so the caller can prompt the user to sign in or complete verification manually.
 */

import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { execFileSync, spawn } from 'node:child_process';
import { createRequire } from 'node:module';

const HOME = os.homedir();
const VERTEX_CONFIG_DIR = path.join(HOME, '.config', 'vertex');
const VERTEX_CONFIG_PATH = path.join(VERTEX_CONFIG_DIR, 'config.json');
const FLOW_PROFILE_DIR = process.env.FLOW_PROFILE_DIR || path.join(VERTEX_CONFIG_DIR, 'flow-profile');
const FLOW_STATE_PATH = path.join(VERTEX_CONFIG_DIR, 'flow-state.json');
const FLOW_BASE_URL = 'https://flow.google.com/';
const CHROME_MAC_BIN = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const EXIT_AUTH_REQUIRED = 41;
const EXIT_VERIFICATION_REQUIRED = 42;

const IMAGE_RATIO_MAP = {
  '1:1': ['1:1 头像', '1:1'],
  '9:16': ['9:16 故事', '9:16'],
  '16:9': ['16:9 宽屏', '16:9'],
  '3:4': ['3:4 纵向', '3:4'],
  '4:3': ['4:3 电视', '4:3'],
  '2:3': ['2:3 海报', '2:3'],
  '3:2': ['3:2 照片', '3:2'],
  '4:5': ['4:5 社交', '4:5'],
  '5:4': ['5:4 印刷', '5:4'],
  '21:9': ['21:9 电影宽屏', '21:9'],
};

function log(msg) {
  process.stdout.write(`[flow-fallback] ${msg}\n`);
}

function logErr(msg) {
  process.stderr.write(`[flow-fallback] ${msg}\n`);
}

function parseArgs(argv) {
  const args = argv.slice(2);
  const cmd = args[0] && !args[0].startsWith('-') ? args.shift() : 'help';
  const opts = {};
  for (let i = 0; i < args.length; i += 1) {
    const token = args[i];
    if (!token.startsWith('-')) continue;
    const key = token.replace(/^-+/, '');
    const next = args[i + 1];
    if (!next || next.startsWith('--')) {
      opts[key] = true;
    } else {
      opts[key] = next;
      i += 1;
    }
  }
  return { cmd, opts };
}

function loadFlowState() {
  try {
    if (fs.existsSync(FLOW_STATE_PATH)) {
      return JSON.parse(fs.readFileSync(FLOW_STATE_PATH, 'utf8'));
    }
  } catch {
    // ignore corrupt state
  }
  return {};
}

function saveFlowState(patch) {
  try {
    fs.mkdirSync(VERTEX_CONFIG_DIR, { recursive: true });
    const next = { ...loadFlowState(), ...patch, updatedAt: new Date().toISOString() };
    fs.writeFileSync(FLOW_STATE_PATH, JSON.stringify(next, null, 2), 'utf8');
  } catch {
    // non-fatal
  }
}

function checkTcpPort(host, port, timeoutMs = 600) {
  return new Promise((resolve) => {
    const sock = new net.Socket();
    let settled = false;
    const done = (ok) => {
      if (settled) return;
      settled = true;
      try { sock.destroy(); } catch {}
      resolve(ok);
    };
    sock.setTimeout(timeoutMs);
    sock.once('connect', () => done(true));
    sock.once('timeout', () => done(false));
    sock.once('error', () => done(false));
    sock.connect(port, host);
  });
}

async function isProxyReachable(proxyUrl) {
  if (!proxyUrl) return false;
  try {
    const u = new URL(proxyUrl);
    const host = u.hostname || '127.0.0.1';
    const port = Number(u.port || 80);
    return await checkTcpPort(host, port, 600);
  } catch {
    return false;
  }
}

async function detectActiveProxy(explicitProxy) {
  if (explicitProxy && (await isProxyReachable(explicitProxy))) {
    return explicitProxy;
  }
  try {
    if (fs.existsSync(VERTEX_CONFIG_PATH)) {
      const cfg = JSON.parse(fs.readFileSync(VERTEX_CONFIG_PATH, 'utf8'));
      if (cfg.proxy && (await isProxyReachable(cfg.proxy))) {
        return cfg.proxy;
      }
    }
  } catch {
    // ignore
  }
  try {
    const out = execFileSync('/usr/sbin/scutil', ['--proxy'], { encoding: 'utf8', timeout: 3000 });
    for (const [en, hk, pk] of [
      ['HTTPEnable', 'HTTPProxy', 'HTTPPort'],
      ['HTTPSEnable', 'HTTPSProxy', 'HTTPSPort'],
    ]) {
      if (new RegExp(`${en}\\s*:\\s*1\\b`).test(out)) {
        const hm = out.match(new RegExp(`${hk}\\s*:\\s*(\\S+)`));
        const pm = out.match(new RegExp(`${pk}\\s*:\\s*(\\d+)`));
        if (hm && pm && (hm[1] === '127.0.0.1' || hm[1] === 'localhost')) {
          const cand = `http://${hm[1]}:${pm[1]}`;
          if (await isProxyReachable(cand)) return cand;
        }
      }
    }
  } catch {
    // ignore
  }
  for (const port of [7897, 7898, 7890]) {
    const cand = `http://127.0.0.1:${port}`;
    if (await isProxyReachable(cand)) return cand;
  }
  return '';
}

function loadPlaywright() {
  const require = createRequire(import.meta.url);
  const candidates = [
    process.env.PLAYWRIGHT_MODULE,
    'playwright-core',
    'playwright',
    path.join(HOME, '.config', 'vertex', 'flow-runner', 'node_modules', 'playwright-core'),
    path.join(HOME, '.config', 'vertex', 'flow-runner', 'node_modules', 'playwright'),
    path.join(HOME, 'dk_proj', 'game-analysis', 'scripts', 'release-runner', 'node_modules', 'playwright-core'),
    path.join(HOME, 'dk_proj', 'game-analysis', 'scripts', 'release-runner', 'node_modules', 'playwright'),
  ].filter(Boolean);

  for (const cand of candidates) {
    try {
      const mod = require(cand);
      if (mod?.chromium) return mod;
    } catch {
      // try next
    }
  }
  throw new Error(
    'Playwright not found. Install playwright-core (e.g. npm --prefix ~/.config/vertex/flow-runner install playwright-core) or set PLAYWRIGHT_MODULE.',
  );
}

function readPromptArg(opts) {
  if (opts['prompt-file']) {
    return fs.readFileSync(opts['prompt-file'], 'utf8').trim();
  }
  return String(opts.prompt || '').trim();
}

function mapVideoModelName(rawModel) {
  const m = String(rawModel || '').trim().toLowerCase();
  if (!m) return 'Veo 3.1 - Lite';
  if (m.includes('omni')) return 'Omni 1.2 Flash';
  if (m.includes('veo') && (m.includes('lite') || m.includes('fast') || m.includes('3.1'))) {
    // Under Flow UI, Veo 3.1 - Lite costs 5 credits; if user explicitly requests Omni, pick Omni.
    return 'Veo 3.1 - Lite';
  }
  return String(rawModel).trim();
}

function mapImageModelName(rawModel) {
  const m = String(rawModel || '').trim().toLowerCase();
  if (!m) return 'Nano Banana 3';
  if (m.includes('2.1')) return 'Nano Banana 2.1';
  if (m.includes('2 lite') || m.includes('lite')) return 'Nano Banana 2 Lite';
  if (m.includes('pro')) return 'Nano Banana 3';
  if (m.includes('nano banana')) return String(rawModel).trim();
  // Default Vertex image models map cleanly to Nano Banana 3 (0 credits on Ultra)
  return 'Nano Banana 3';
}

async function detectAuthOrChallenge(page) {
  const url = page.url();
  if (/accounts\.google\.com/i.test(url)) {
    return { blocked: 'auth', reason: `Redirected to Google Sign-In (${url})` };
  }
  if (/flow\.google\.com\/about/i.test(url)) {
    return { blocked: 'auth', reason: 'Not signed in to Google Flow (landed on /about)' };
  }
  const bodySnippet = await page
    .evaluate(() => (document.body?.innerText || '').slice(0, 1200))
    .catch(() => '');
  if (/使用 Google Flow 创建|Create with Flow|Sign in to continue/i.test(bodySnippet)) {
    return { blocked: 'auth', reason: 'Landing/Sign-in gate visible on Flow page' };
  }
  const hasCaptcha = await page
    .locator('iframe[src*="recaptcha"], iframe[title*="reCAPTCHA"], #captcha, [class*="captcha"]')
    .first()
    .isVisible()
    .catch(() => false);
  if (hasCaptcha || /verify you are human|unusual traffic|人机身份验证/i.test(bodySnippet)) {
    return { blocked: 'verification', reason: 'Human verification / CAPTCHA detected on page' };
  }
  return { blocked: null, reason: '' };
}

async function clickFirstVisible(page, locators, clickOpts = {}) {
  for (const loc of locators) {
    try {
      const count = await loc.count();
      if (count > 0) {
        const first = loc.first();
        if (await first.isVisible().catch(() => false)) {
          await first.click(clickOpts);
          return true;
        }
      }
    } catch {
      // try next
    }
  }
  return false;
}

async function ensureProjectWorkspace(page, explicitProjectUrl) {
  const state = loadFlowState();
  const targetUrl = explicitProjectUrl || state.projectUrl || FLOW_BASE_URL;
  log(`Opening ${targetUrl}`);
  await page.goto(targetUrl, { waitUntil: 'domcontentloaded', timeout: 45000 });
  await page.waitForTimeout(3500);

  let check = await detectAuthOrChallenge(page);
  if (check.blocked) return check;

  // Dismiss cookie banner if present
  await clickFirstVisible(page, [
    page.getByRole('button', { name: /OK, got it|知道了|接受/i }),
  ]).catch(() => {});

  // If on dashboard rather than inside a /project/ URL, open existing project or click New Project
  if (!/flow\.google\.com\/project\//i.test(page.url())) {
    const existingProject = page.locator('a[href*="/project/"]').first();
    if (await existingProject.isVisible({ timeout: 2500 }).catch(() => false)) {
      await existingProject.click();
      await page.waitForURL(/flow\.google\.com\/project\//i, { timeout: 25000 }).catch(() => {});
      await page.waitForTimeout(2500);
    } else {
      const clickedNew = await clickFirstVisible(page, [
        page.getByRole('button', { name: /新建项目|New project|创建项目/i }),
        page.locator('button:has-text("新建项目"), button:has-text("New project")'),
      ]);
      if (clickedNew) {
        await page.waitForURL(/flow\.google\.com\/project\//i, { timeout: 25000 }).catch(() => {});
        await page.waitForTimeout(3000);
      }
    }
  }

  check = await detectAuthOrChallenge(page);
  if (check.blocked) return check;

  if (/flow\.google\.com\/project\//i.test(page.url())) {
    saveFlowState({ projectUrl: page.url() });
  }

  // Close right-side Flow Agent panel if open & ensure Flow Agent toggle is OFF so manual composer is active
  await clickFirstVisible(page, [
    page.locator('button[aria-label="关闭"], button[aria-label="Close"]').filter({ hasNotText: /取消/ }),
  ]).catch(() => {});
  await page.waitForTimeout(400);

  const agentSwitch = page.locator('button[aria-label="Flow 智能体"], button[aria-label="Flow Agent"]').first();
  if (await agentSwitch.isVisible({ timeout: 2500 }).catch(() => false)) {
    const pressed = await agentSwitch.getAttribute('aria-pressed').catch(() => null);
    if (pressed === 'true') {
      log('Turning off Flow Agent mode to use direct manual composer');
      await agentSwitch.click({ force: true });
      await page.waitForTimeout(600);
    }
  }

  const promptBox = page.locator('div.ProseMirror[role="textbox"][contenteditable="true"]').first();
  await promptBox.waitFor({ state: 'visible', timeout: 20000 });
  return { blocked: null, reason: '' };
}

async function openSettingsPopover(page) {
  const trigger = page.locator('button[aria-label="设置触发器"], button.settings-trigger-button').first();
  await trigger.waitFor({ state: 'visible', timeout: 15000 });
  await trigger.click({ force: true });
  await page.waitForTimeout(600);
}

async function closePopoverSafe(page) {
  await page.keyboard.press('Escape').catch(() => {});
  await page.waitForTimeout(300);
  // Ensure settings popover isn't blocking prompt input
  const stillOpen = await page.getByRole('radio', { name: 'x1' }).isVisible().catch(() => false);
  if (stillOpen) {
    const trigger = page.locator('button[aria-label="设置触发器"], button.settings-trigger-button').first();
    await trigger.click({ force: true }).catch(() => {});
    await page.waitForTimeout(300);
  }
}

async function selectModelInPopover(page, targetModelName) {
  const modelBtn = page.getByRole('button', { name: /选择模型系列|Select model/i }).first();
  if (!(await modelBtn.isVisible({ timeout: 3000 }).catch(() => false))) {
    log('Model selector button not found; keeping current model');
    return;
  }
  const currentText = (await modelBtn.innerText().catch(() => '')).trim();
  if (currentText.toLowerCase().includes(targetModelName.toLowerCase())) {
    log(`Model already selected: ${currentText}`);
    return;
  }
  await modelBtn.click({ force: true });
  await page.waitForTimeout(500);

  const escaped = targetModelName.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const option = page
    .locator('[role="menuitem"], [role="option"], [role="menuitemradio"], button')
    .filter({ hasText: new RegExp(escaped, 'i') })
    .first();
  if (await option.isVisible({ timeout: 3000 }).catch(() => false)) {
    await option.click({ force: true });
    await page.waitForTimeout(500);
    log(`Selected model: ${targetModelName}`);
  } else {
    log(`Model option "${targetModelName}" not visible; pressing Escape and keeping "${currentText}"`);
    await page.keyboard.press('Escape').catch(() => {});
  }
}

async function configureComposer(page, kind, opts) {
  await openSettingsPopover(page);

  if (kind === 'image') {
    await clickFirstVisible(page, [
      page.getByRole('radio', { name: /^图片$|^Image$/i }),
    ], { force: true });
    await page.waitForTimeout(400);

    // Aspect ratio
    const ratio = String(opts['aspect-ratio'] || '1:1').trim();
    const ratioBtn = page.locator('button[aria-label^="宽高比"], button[aria-label^="Aspect ratio"]').first();
    if (await ratioBtn.isVisible({ timeout: 3000 }).catch(() => false)) {
      const curLabel = (await ratioBtn.getAttribute('aria-label').catch(() => '')) || '';
      if (!curLabel.includes(ratio)) {
        await ratioBtn.click({ force: true });
        await page.waitForTimeout(400);
        const candidates = IMAGE_RATIO_MAP[ratio] || [ratio];
        let picked = false;
        for (const label of candidates) {
          const item = page.locator('[role="menuitemradio"], [role="menuitem"]').filter({ hasText: label }).first();
          if (await item.isVisible({ timeout: 1500 }).catch(() => false)) {
            await item.click({ force: true });
            picked = true;
            log(`Selected image aspect ratio: ${label}`);
            break;
          }
        }
        if (!picked) {
          await page.keyboard.press('Escape').catch(() => {});
        }
        await page.waitForTimeout(300);
      }
    }

    // Image model
    await selectModelInPopover(page, mapImageModelName(opts.model));

    // Image resolution (1K or 2K)
    const imgRes = String(opts.resolution || '1K').toUpperCase();
    if (imgRes === '1K' || imgRes === '2K') {
      await clickFirstVisible(page, [
        page.locator('[aria-label="图片分辨率"], [aria-label="Image resolution"]').getByRole('radio', { name: imgRes }),
        page.getByRole('radio', { name: new RegExp(`^${imgRes}$`, 'i') }),
      ], { force: true }).catch(() => {});
      await page.waitForTimeout(250);
    }
  } else {
    // Video mode
    await clickFirstVisible(page, [
      page.getByRole('radio', { name: /^视频$|^Video$/i }),
    ], { force: true });
    await page.waitForTimeout(400);

    // Sub-mode: Ingredients (素材) default, or Frames (帧) if explicitly requested
    const submode = String(opts.submode || 'ingredients').toLowerCase();
    const subRegex = submode === 'frames' ? /^帧$|^Frames$/i : /^素材$|^Ingredients$/i;
    await clickFirstVisible(page, [
      page.getByRole('radio', { name: subRegex }),
    ], { force: true }).catch(() => {});
    await page.waitForTimeout(300);

    // Aspect ratio: 16:9 or 9:16
    const ratio = String(opts['aspect-ratio'] || '9:16').trim() === '16:9' ? '16:9' : '9:16';
    await clickFirstVisible(page, [
      page.locator('[aria-label="宽高比"], [aria-label="Aspect ratio"]').getByRole('radio', { name: ratio }),
      page.getByRole('radio', { name: new RegExp(`^${ratio}$`) }),
    ], { force: true });
    await page.waitForTimeout(300);

    // Video model
    await selectModelInPopover(page, mapVideoModelName(opts.model));

    // Video resolution (generation tier is 360p or 720p; 1080p is applied on download menu)
    const genRes = String(opts.resolution || '720p').toLowerCase() === '360p' ? '360p' : '720p';
    await clickFirstVisible(page, [
      page.locator('[aria-label="视频分辨率"], [aria-label="Video resolution"]').getByRole('radio', { name: genRes }),
      page.getByRole('radio', { name: new RegExp(`^${genRes}$`, 'i') }),
    ], { force: true }).catch(() => {});
    await page.waitForTimeout(250);
  }

  // ALWAYS force output count x1 to avoid burning 2x–4x credits!
  const clickedX1 = await clickFirstVisible(page, [
    page.locator('[aria-label="输出数量"], [aria-label="Outputs per prompt"]').getByRole('radio', { name: 'x1' }),
    page.getByRole('radio', { name: /^x1$/i }),
  ], { force: true });
  if (!clickedX1) {
    throw new Error('Could not enforce x1 output count; aborting to protect Flow credits.');
  }
  await page.waitForTimeout(300);

  const costText = await page
    .locator('a[href*="g1_ai_credit_menu"]')
    .first()
    .innerText()
    .catch(() => '');
  if (costText) {
    log(`Confirmed generation cost at x1: ${costText.trim()}`);
  }

  await closePopoverSafe(page);
}

async function attachReferenceImage(page, imagePath) {
  if (!imagePath) return;
  const resolved = path.resolve(imagePath);
  if (!fs.existsSync(resolved)) {
    throw new Error(`Reference image not found: ${resolved}`);
  }
  log(`Attaching reference image: ${resolved}`);
  const addBtn = page
    .locator('button[aria-label="在提示框中添加素材"], button.add-menu-trigger, button[aria-label*="Add"]')
    .first();
  await addBtn.waitFor({ state: 'visible', timeout: 10000 });
  await addBtn.click({ force: true });
  await page.waitForTimeout(600);

  const uploadBtn = page
    .locator('button.sidebar-upload-btn, button:has-text("上传媒体"), button:has-text("Upload")')
    .first();
  await uploadBtn.waitFor({ state: 'visible', timeout: 10000 });

  const [chooser] = await Promise.all([
    page.waitForEvent('filechooser', { timeout: 15000 }),
    uploadBtn.click({ force: true }),
  ]);
  await chooser.setFiles(resolved);
  log('Reference image uploaded; waiting for Flow asset attachment...');
  await page.waitForTimeout(4000);
  await page.keyboard.press('Escape').catch(() => {});
  await page.waitForTimeout(500);
}

async function snapshotExistingMedia(page, kind) {
  return await page.evaluate((k) => {
    const tiles = Array.from(document.querySelectorAll('flow-grid-tile-container'));
    const ids = new Set();
    for (const t of tiles) {
      const img = t.querySelector('img[data-media-id]');
      if (img?.getAttribute('data-media-id')) ids.add(img.getAttribute('data-media-id'));
      const thumb = t.querySelector('img.thumbnail');
      if (thumb?.getAttribute('src')) ids.add(thumb.getAttribute('src'));
    }
    const kindCount = document.querySelectorAll(k === 'image' ? 'flow-image-tile' : 'flow-video-tile').length;
    return { totalTiles: tiles.length, kindCount, ids: Array.from(ids) };
  }, kind);
}

async function waitForNewCompletedTile(page, kind, beforeSnap, timeoutSec) {
  const deadline = Date.now() + timeoutSec * 1000;
  let sawPending = false;
  let lastPct = '';

  while (Date.now() < deadline) {
    const check = await detectAuthOrChallenge(page);
    if (check.blocked === 'verification') {
      const err = new Error(check.reason);
      err.exitCode = EXIT_VERIFICATION_REQUIRED;
      throw err;
    }

    const status = await page.evaluate(({ k, prevIds, prevKindCount }) => {
      const prevSet = new Set(prevIds);
      const pendingEls = Array.from(document.querySelectorAll('flow-pending-tile'));
      const pcts = pendingEls
        .map((el) => (el.querySelector('.loading-percentage')?.textContent || '').trim())
        .filter(Boolean);

      // Check for error banners / failed tiles
      const errText = Array.from(document.querySelectorAll('[role="alert"], .error-message, flow-error-tile'))
        .map((el) => (el.textContent || '').trim())
        .filter(Boolean)
        .join(' | ');

      const tiles = Array.from(document.querySelectorAll('flow-grid-tile-container'));
      let matchedIndex = -1;
      for (let i = 0; i < tiles.length; i += 1) {
        const t = tiles[i];
        if (t.querySelector('flow-pending-tile')) continue;
        if (k === 'image') {
          const img = t.querySelector('flow-image-tile img.image');
          if (!img) continue;
          const mid = img.getAttribute('data-media-id') || img.getAttribute('src') || '';
          if (mid && !prevSet.has(mid)) {
            matchedIndex = i;
            break;
          }
        } else {
          const vTile = t.querySelector('flow-video-tile');
          if (!vTile) continue;
          const thumb = vTile.querySelector('img.thumbnail');
          const src = thumb?.getAttribute('src') || '';
          if (src && !prevSet.has(src)) {
            matchedIndex = i;
            break;
          }
        }
      }

      const curKindCount = document.querySelectorAll(k === 'image' ? 'flow-image-tile' : 'flow-video-tile').length;
      if (matchedIndex === -1 && pendingEls.length === 0 && curKindCount > prevKindCount) {
        // Fallback: newest tile is index 0 in Flow grid
        matchedIndex = 0;
      }

      return {
        pendingCount: pendingEls.length,
        pcts,
        errText,
        matchedIndex,
        curKindCount,
      };
    }, { k: kind, prevIds: beforeSnap.ids, prevKindCount: beforeSnap.kindCount });

    if (status.pendingCount > 0) {
      sawPending = true;
      const pctStr = status.pcts.join(', ') || 'working';
      if (pctStr !== lastPct) {
        log(`Generating ${kind}... ${pctStr}`);
        lastPct = pctStr;
      }
    }

    if (status.matchedIndex >= 0 && status.pendingCount === 0) {
      log(`Generation completed! Target tile index=${status.matchedIndex}`);
      return status.matchedIndex;
    }

    if (sawPending && status.pendingCount === 0 && status.errText) {
      throw new Error(`Flow generation failed: ${status.errText}`);
    }

    await page.waitForTimeout(2500);
  }
  throw new Error(`Timed out waiting for Flow ${kind} generation after ${timeoutSec}s`);
}

async function downloadFromTile(page, tileIndex, kind, opts, outputPath) {
  const targetDir = path.dirname(path.resolve(outputPath));
  fs.mkdirSync(targetDir, { recursive: true });

  const requestedRes = String(opts.resolution || (kind === 'video' ? '720p' : '1K')).toLowerCase();
  const qualityMatchers =
    kind === 'image'
      ? requestedRes === '2k'
        ? [/2K/i, /1K/i, /原始|Original/i]
        : [/1K.*原始|1K/i, /原始|Original/i, /2K/i]
      : requestedRes === '1080p'
        ? [/1080p/i, /720p/i]
        : [/720p.*原始|720p/i, /1080p/i];

  let lastErr = null;
  for (let attempt = 1; attempt <= 3; attempt += 1) {
    try {
      await page.keyboard.press('Escape').catch(() => {});
      await page.waitForTimeout(300);

      const tile = page.locator('flow-grid-tile-container').nth(tileIndex);
      await tile.scrollIntoViewIfNeeded().catch(() => {});
      const hoverTarget = tile.locator(kind === 'image' ? 'flow-image-tile img.image' : 'flow-video-tile').first();
      await hoverTarget.hover({ force: true });
      await page.waitForTimeout(600);

      const moreBtn = tile
        .locator('button[aria-label="更多选项"], button[aria-label="More options"], button.mat-mdc-menu-trigger')
        .first();
      await moreBtn.waitFor({ state: 'visible', timeout: 8000 });
      await moreBtn.click({ force: true });
      await page.waitForTimeout(500);

      const dlMenuItem = page
        .locator('[role="menuitem"]')
        .filter({ hasText: /下载|Download/i })
        .first();
      await dlMenuItem.waitFor({ state: 'visible', timeout: 6000 });
      await dlMenuItem.hover({ force: true });
      await page.waitForTimeout(500);

      let chosenItem = null;
      for (const re of qualityMatchers) {
        const cand = page.locator('[role="menuitem"]').filter({ hasText: re }).first();
        if (await cand.isVisible({ timeout: 2000 }).catch(() => false)) {
          chosenItem = cand;
          break;
        }
      }
      if (!chosenItem) {
        // Fallback: click Download directly if no submenu exists
        chosenItem = dlMenuItem;
      }

      const chosenLabel = (await chosenItem.innerText().catch(() => '')).trim();
      log(`Downloading via "${chosenLabel}" (attempt ${attempt}/3)...`);

      const [download] = await Promise.all([
        page.waitForEvent('download', { timeout: 90000 }),
        chosenItem.click({ force: true }),
      ]);

      const suggested = download.suggestedFilename() || (kind === 'video' ? 'flow.mp4' : 'flow.jpg');
      const tmpPath = path.join(targetDir, `.flow_dl_${Date.now()}_${path.basename(suggested)}`);
      await download.saveAs(tmpPath);

      const stat = fs.statSync(tmpPath);
      if (stat.size < 1024) {
        fs.unlinkSync(tmpPath);
        throw new Error(`Downloaded file too small (${stat.size} bytes)`);
      }

      // If caller requested .png while Flow downloaded .jpg, transcode cleanly to PNG
      const outExt = path.extname(outputPath).toLowerCase();
      const dlExt = path.extname(tmpPath).toLowerCase();
      if (kind === 'image' && outExt === '.png' && (dlExt === '.jpg' || dlExt === '.jpeg' || dlExt === '.webp')) {
        try {
          execFileSync('/usr/bin/sips', ['-s', 'format', 'png', tmpPath, '--out', outputPath], { stdio: 'ignore' });
          fs.unlinkSync(tmpPath);
        } catch {
          fs.renameSync(tmpPath, outputPath);
        }
      } else {
        fs.renameSync(tmpPath, outputPath);
      }

      const finalStat = fs.statSync(outputPath);
      log(`Saved ${finalStat.size} bytes -> ${outputPath}`);
      return finalStat.size;
    } catch (err) {
      lastErr = err;
      logErr(`Download attempt ${attempt} failed: ${err.message}`);
      await page.waitForTimeout(2000);
    }
  }
  throw lastErr || new Error('Failed to download generated asset from Google Flow');
}

async function cmdLogin(opts) {
  const proxy = await detectActiveProxy(opts.proxy);
  fs.mkdirSync(FLOW_PROFILE_DIR, { recursive: true });
  log(`Profile dir: ${FLOW_PROFILE_DIR}`);
  log(`Proxy: ${proxy || '(direct / system)'}`);

  if (!fs.existsSync(CHROME_MAC_BIN)) {
    throw new Error(`Google Chrome not found at ${CHROME_MAC_BIN}`);
  }

  const chromeArgs = [
    `--user-data-dir=${FLOW_PROFILE_DIR}`,
    '--no-first-run',
    '--no-default-browser-check',
  ];
  if (proxy) chromeArgs.push(`--proxy-server=${proxy}`);
  chromeArgs.push(FLOW_BASE_URL);

  log('Launching genuine Google Chrome (zero automation flags so Google Sign-In works smoothly).');
  log('Please sign into your Google Flow account, verify you see the Flow dashboard, then close that Chrome window.');

  const child = spawn(CHROME_MAC_BIN, chromeArgs, { stdio: 'ignore', detached: false });
  await new Promise((resolve) => {
    child.on('exit', resolve);
  });
  log('Chrome closed. Session saved under ' + FLOW_PROFILE_DIR);
}

async function launchFlowContext(opts, defaultHeadless = true) {
  const { chromium } = loadPlaywright();
  const proxy = await detectActiveProxy(opts.proxy);
  fs.mkdirSync(FLOW_PROFILE_DIR, { recursive: true });

  const headless = opts.headed ? false : (opts.headless ? true : defaultHeadless);
  const launchOpts = {
    headless,
    acceptDownloads: true,
    viewport: { width: 1440, height: 920 },
  };
  if (fs.existsSync(CHROME_MAC_BIN)) {
    launchOpts.channel = 'chrome';
  }
  if (proxy) {
    launchOpts.proxy = { server: proxy };
  }
  log(`Launching Chrome (headless=${headless}, proxy=${proxy || 'direct'}, profile=${FLOW_PROFILE_DIR})`);
  const context = await chromium.launchPersistentContext(FLOW_PROFILE_DIR, launchOpts);
  const page = context.pages()[0] || (await context.newPage());
  return { context, page };
}

async function cmdStatus(opts) {
  const { context, page } = await launchFlowContext(opts, true);
  try {
    await page.goto(FLOW_BASE_URL, { waitUntil: 'domcontentloaded', timeout: 45000 });
    await page.waitForTimeout(3500);
    const check = await detectAuthOrChallenge(page);
    const state = loadFlowState();
    const out = {
      loggedIn: !check.blocked,
      blocked: check.blocked,
      reason: check.reason,
      url: page.url(),
      profileDir: FLOW_PROFILE_DIR,
      savedProjectUrl: state.projectUrl || null,
    };
    process.stdout.write(JSON.stringify(out, null, 2) + '\n');
    if (check.blocked === 'auth') process.exitCode = EXIT_AUTH_REQUIRED;
    if (check.blocked === 'verification') process.exitCode = EXIT_VERIFICATION_REQUIRED;
  } finally {
    await context.close().catch(() => {});
  }
}

async function cmdGenerate(kind, opts) {
  const prompt = readPromptArg(opts);
  const outputPath = opts.output || opts.o;
  if (!prompt) throw new Error('Missing --prompt or --prompt-file');
  if (!outputPath) throw new Error('Missing --output / -o');

  const timeoutSec = Number(opts.timeout || (kind === 'video' ? 360 : 180));
  const { context, page } = await launchFlowContext(opts, true);
  try {
    const wsCheck = await ensureProjectWorkspace(page, opts['project-url']);
    if (wsCheck.blocked === 'auth') {
      logErr(`AUTH REQUIRED: ${wsCheck.reason}`);
      logErr('Run once in terminal: node flow_fallback.mjs login');
      process.exitCode = EXIT_AUTH_REQUIRED;
      return;
    }
    if (wsCheck.blocked === 'verification') {
      logErr(`VERIFICATION REQUIRED: ${wsCheck.reason}`);
      process.exitCode = EXIT_VERIFICATION_REQUIRED;
      return;
    }

    await configureComposer(page, kind, opts);
    if (opts.image) {
      await attachReferenceImage(page, opts.image);
    }

    const beforeSnap = await snapshotExistingMedia(page, kind);

    const promptBox = page.locator('div.ProseMirror[role="textbox"][contenteditable="true"]').first();
    await promptBox.click({ force: true });
    await page.keyboard.press('Meta+A').catch(() => {});
    await page.keyboard.press('Backspace').catch(() => {});
    await page.keyboard.insertText(prompt);
    await page.waitForTimeout(500);

    const submitBtn = page
      .locator('button[type="submit"][aria-label="开始生成"], button[type="submit"].generate-icon-button')
      .first();
    await submitBtn.waitFor({ state: 'visible', timeout: 10000 });
    await submitBtn.click({ force: true });
    log(`Submitted ${kind} prompt (${prompt.length} chars)`);

    const tileIndex = await waitForNewCompletedTile(page, kind, beforeSnap, timeoutSec);
    await downloadFromTile(page, tileIndex, kind, opts, outputPath);
  } catch (err) {
    logErr(err.message || String(err));
    process.exitCode = err.exitCode || 1;
  } finally {
    await context.close().catch(() => {});
  }
}

function printHelp() {
  process.stdout.write(`Usage:
  node flow_fallback.mjs login [--proxy http://127.0.0.1:7898]
  node flow_fallback.mjs status [--headed]
  node flow_fallback.mjs image --prompt "..." --output out.png [--aspect-ratio 1:1] [--model "Nano Banana 3"] [--resolution 1K|2K] [--image ref.png] [--headed]
  node flow_fallback.mjs video --prompt "..." --output out.mp4 [--aspect-ratio 9:16] [--model "Veo 3.1 - Lite"|"Omni 1.2 Flash"] [--resolution 720p|1080p] [--image ref.png] [--headed]
`);
}

async function main() {
  const { cmd, opts } = parseArgs(process.argv);
  if (cmd === 'help' || opts.help || opts.h) {
    printHelp();
    return;
  }
  if (cmd === 'login') {
    await cmdLogin(opts);
    return;
  }
  if (cmd === 'status') {
    await cmdStatus(opts);
    return;
  }
  if (cmd === 'image' || cmd === 'video') {
    await cmdGenerate(cmd, opts);
    return;
  }
  throw new Error(`Unknown command: ${cmd}`);
}

main().catch((err) => {
  logErr(err.message || String(err));
  process.exit(err.exitCode || 1);
});
