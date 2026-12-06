#!/usr/bin/env node
/**
 * 微信小程序上线前全自动 Fail-Closed QA 门禁脚本（零外部依赖，跨项目通用）
 *
 * 覆盖五层验收：
 *   1. project.config.json / app.json / pages / tabBar / custom-tab-bar / usingComponents 结构完整性
 *   2. 全部 JS 语法检查（node --check）+ 微信开发者工具 v2.02 Babel enhance 缺 helper（arrayWithHoles 等）阻断扫描
 *   3. 微信官方 wcc / wcsc 真实编译器编译 + 编译后 $gwx() VDOM 沙箱渲染 + minifyWXML 自闭合 <view/> 禁令
 *   4. Node MiniProgram 沙箱全页全组件启动冒烟测试（App.onLaunch + 全 pages onLoad/onShow + 全 components）
 *   5. 微信开发者工具真实模拟器 boot_diag 检查（如提供 --diag-key 或存在模拟器诊断记录，检出任何 onError/wx://not-found 即阻断）
 *
 * 用法：
 *   node verify_wx_miniprogram.mjs --project /path/to/miniprogram [--diag-key babysaver_boot_diag] [--require-sim]
 */
import fs from 'fs';
import os from 'os';
import path from 'path';
import vm from 'vm';
import { execFileSync } from 'child_process';
import { createRequire } from 'module';

const require = createRequire(import.meta.url);

const WCC_BIN = '/Applications/wechatwebdevtools.app/Contents/Resources/app.asar.unpacked/node_modules/wcc-exec/wcc';
const WCSC_BIN = '/Applications/wechatwebdevtools.app/Contents/Resources/app.asar.unpacked/node_modules/wcc-exec/wcsc';

function parseArgs(argv) {
  const args = { project: '', diagKey: '', requireSim: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--project' || a === '-p') args.project = argv[++i] || '';
    else if (a === '--diag-key') args.diagKey = argv[++i] || '';
    else if (a === '--require-sim') args.requireSim = true;
  }
  return args;
}

function walkFiles(dir, extFilter, out = []) {
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    if (ent.name === 'node_modules' || ent.name === '.git') continue;
    const p = path.join(dir, ent.name);
    if (ent.isDirectory()) walkFiles(p, extFilter, out);
    else if (!extFilter || extFilter(ent.name)) out.push(p);
  }
  return out;
}

function stripJsCommentsAndStrings(src) {
  // 粗略剥离单行/多行注释与正则字面量，避免把注释或正则误报为解构/展开语法
  return src
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/(^|[^:\\])\/\/.*$/gm, '$1')
    .replace(/\/(?![/*])(?:\\.|[^/\\\n])+\/[gimsuy]*/g, '""');
}

function readLatestSimDiag(diagKey) {
  const base = path.join(os.homedir(), 'Library', 'Application Support', '微信开发者工具');
  if (!fs.existsSync(base)) return null;
  let bestFile = null;
  let bestMtime = 0;
  for (const hash of fs.readdirSync(base)) {
    const storeDir = path.join(base, hash, 'WeappSimulator', 'WeappStorage');
    if (!fs.existsSync(storeDir)) continue;
    for (const f of fs.readdirSync(storeDir)) {
      if (!f.startsWith('storage_') || !f.endsWith('.json')) continue;
      const full = path.join(storeDir, f);
      try {
        const raw = fs.readFileSync(full, 'utf8');
        if (diagKey && !raw.includes(diagKey)) continue;
        if (!diagKey && !raw.includes('_boot_diag')) continue;
        const st = fs.statSync(full);
        if (st.mtimeMs > bestMtime) {
          bestMtime = st.mtimeMs;
          bestFile = full;
        }
      } catch (_) {}
    }
  }
  if (!bestFile) return null;
  const json = JSON.parse(fs.readFileSync(bestFile, 'utf8'));
  const found = [];
  for (const slot of Object.values(json)) {
    if (!slot || typeof slot !== 'object') continue;
    for (const [k, v] of Object.entries(slot)) {
      if ((diagKey && k === diagKey) || (!diagKey && k.endsWith('_boot_diag'))) {
        found.push({ key: k, data: String((v && v.data) || ''), mtimeMs: bestMtime, file: bestFile });
      }
    }
  }
  return found[0] || null;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const projectDir = path.resolve(args.project || process.cwd());
  const projCfgPath = path.join(projectDir, 'project.config.json');
  if (!fs.existsSync(projCfgPath)) {
    console.error(`❌ 缺少 project.config.json: ${projCfgPath}`);
    process.exit(1);
  }
  const projCfg = JSON.parse(fs.readFileSync(projCfgPath, 'utf8'));
  if (projCfg.compileType && projCfg.compileType !== 'miniprogram') {
    console.log(`ℹ️ 当前工程 compileType=${projCfg.compileType}，跳过小程序专用门禁。`);
    process.exit(0);
  }

  const mpRoot = path.resolve(projectDir, projCfg.miniprogramRoot || '.');
  const appJsonPath = path.join(mpRoot, 'app.json');
  const errors = [];
  const warnings = [];

  console.log(`=== 微信小程序 QA 交付门禁 (${projCfg.projectname || projCfg.appid || path.basename(projectDir)}) ===`);
  console.log(`  目录: ${mpRoot}`);

  // ── Gate 1: app.json / pages / tabBar / usingComponents ──
  if (!fs.existsSync(appJsonPath)) {
    errors.push(`缺少 app.json: ${appJsonPath}`);
  }
  const appJson = fs.existsSync(appJsonPath) ? JSON.parse(fs.readFileSync(appJsonPath, 'utf8')) : {};
  const pages = Array.isArray(appJson.pages) ? appJson.pages : [];
  if (!pages.length) errors.push('app.json pages 数组为空');
  const entryPage = appJson.entryPagePath || pages[0];
  if (entryPage && !pages.includes(entryPage)) {
    errors.push(`entryPagePath (${entryPage}) 未在 pages[] 中注册`);
  }
  if (appJson.lazyCodeLoading !== 'requiredComponents') {
    warnings.push('建议在 app.json 开启 "lazyCodeLoading": "requiredComponents"，避免冷启全量注入引发首屏失败');
  }

  const componentPaths = new Set();
  for (const p of pages) {
    for (const ext of ['.js', '.json', '.wxml', '.wxss']) {
      const f = path.join(mpRoot, p + ext);
      if (!fs.existsSync(f)) errors.push(`页面缺少文件: ${p}${ext}`);
    }
    const pJsonPath = path.join(mpRoot, p + '.json');
    if (fs.existsSync(pJsonPath)) {
      try {
        const pj = JSON.parse(fs.readFileSync(pJsonPath, 'utf8'));
        const using = pj.usingComponents || {};
        for (const [compName, compRef] of Object.entries(using)) {
          const clean = String(compRef || '').replace(/^\//, '');
          const resolved = compRef.startsWith('/')
            ? path.join(mpRoot, clean)
            : path.resolve(path.dirname(pJsonPath), clean);
          const rel = path.relative(mpRoot, resolved);
          componentPaths.add(rel);
          for (const ext of ['.js', '.json', '.wxml']) {
            if (!fs.existsSync(resolved + ext)) {
              errors.push(`页面 ${p} 引用的组件 ${compName} (${compRef}) 缺少 ${rel}${ext}`);
            }
          }
        }
      } catch (e) {
        errors.push(`JSON 语法错误: ${p}.json (${e.message})`);
      }
    }
  }

  if (appJson.tabBar) {
    const list = appJson.tabBar.list || [];
    if (list.length < 2 || list.length > 5) {
      errors.push(`tabBar.list 数量须为 2~5 个，当前为 ${list.length}`);
    }
    for (const item of list) {
      if (!pages.includes(item.pagePath)) {
        errors.push(`tabBar.list 页面未在 pages[] 中注册: ${item.pagePath}`);
      }
    }
    if (appJson.tabBar.custom) {
      componentPaths.add('custom-tab-bar/index');
      for (const ext of ['.js', '.json', '.wxml', '.wxss']) {
        if (!fs.existsSync(path.join(mpRoot, 'custom-tab-bar/index' + ext))) {
          errors.push(`tabBar.custom=true 但缺少 custom-tab-bar/index${ext}`);
        }
      }
    }
  }

  // 检查全部 JSON 合法性
  for (const jf of walkFiles(mpRoot, (n) => n.endsWith('.json'))) {
    try {
      JSON.parse(fs.readFileSync(jf, 'utf8'));
    } catch (e) {
      errors.push(`JSON 解析失败: ${path.relative(mpRoot, jf)} (${e.message})`);
    }
  }
  console.log(`  [Gate 1] 配置与组件引用: ${pages.length} 页, ${componentPaths.size} 组件`);

  // ── Gate 2: JS 语法 + Babel enhance helper 防崩扫描 ──
  const jsFiles = walkFiles(mpRoot, (n) => n.endsWith('.js'));
  const enhanceWithoutNodeModules =
    Boolean(projCfg.setting && projCfg.setting.es6 && projCfg.setting.enhance) &&
    !Boolean(projCfg.setting && projCfg.setting.nodeModules);

  for (const jf of jsFiles) {
    const rel = path.relative(mpRoot, jf);
    try {
      execFileSync(process.execPath, ['--check', jf], { stdio: 'pipe' });
    } catch (e) {
      errors.push(`JS 语法错误: ${rel}\n${(e.stderr || e.message || '').toString().trim()}`);
    }
    if (enhanceWithoutNodeModules) {
      const cleaned = stripJsCommentsAndStrings(fs.readFileSync(jf, 'utf8'));
      const lines = cleaned.split('\n');
      lines.forEach((line, idx) => {
        if (
          /\b(?:const|let|var)\s*\[/.test(line) ||
          /\(\s*\[[^\]]+\][^)]*\)\s*=>/.test(line) ||
          /\bfunction\b[^(]*\(\s*\[/.test(line)
        ) {
          errors.push(
            `[Babel Helper P0] ${rel}:${idx + 1} 使用数组解构，在 enhance=true 且无 node_modules 时微信开发者工具 v2.02 会触发缺 @babel/runtime/helpers/arrayWithHoles 崩溃（请改为下标读取 pair[0]/pair[1]）`,
          );
        }
        if (/\.\.\.(?!\s*$)/.test(line) && !/['"`].*\.\.\./.test(line)) {
          errors.push(
            `[Babel Helper P0] ${rel}:${idx + 1} 使用展开运算符 (...)，在 enhance=true 且无 node_modules 时可能触发缺 @babel/runtime/helpers 崩溃（请改为 .slice()/.forEach()/reduce）`,
          );
        }
        if (/\{\s*\[[^\]]+\]\s*:/.test(line)) {
          errors.push(
            `[Babel Helper P0] ${rel}:${idx + 1} 使用计算属性名 { [k]: v }，在 enhance=true 时触发 defineProperty helper（请改为先建对象再 patch[k]=v）`,
          );
        }
      });
    }
  }
  console.log(`  [Gate 2] JS 语法 & Babel Helper 扫雷: 检查 ${jsFiles.length} 个 JS 文件`);

  // ── Gate 3: 官方 wcc / wcsc 编译 + VDOM 沙箱渲染 + minifyWXML 禁令 ──
  const wxmlFiles = walkFiles(mpRoot, (n) => n.endsWith('.wxml')).map((f) => path.relative(mpRoot, f)).sort();
  const wxssFiles = walkFiles(mpRoot, (n) => n.endsWith('.wxss')).map((f) => path.relative(mpRoot, f)).sort();
  const minifyWxml = Boolean(projCfg.setting && projCfg.setting.minifyWXML);

  for (const rel of wxmlFiles) {
    const src = fs.readFileSync(path.join(mpRoot, rel), 'utf8');
    if (minifyWxml && /<view\b[^>]*\/>/.test(src)) {
      errors.push(`[minifyWXML P0] ${rel} 含自闭合 <view ... />，在 minifyWXML=true 压缩上传时易破坏节点嵌套，请改为 <view ...></view>`);
    }
  }

  if (fs.existsSync(WCC_BIN) && wxmlFiles.length) {
    try {
      const wccOut = execFileSync(WCC_BIN, ['-d', ...wxmlFiles], { cwd: mpRoot, maxBuffer: 32 * 1024 * 1024 }).toString('utf8');
      const sandbox = { window: {}, console };
      sandbox.global = sandbox;
      vm.runInNewContext(wccOut, sandbox);
      for (const rel of wxmlFiles) {
        const fn = sandbox.$gwx(rel);
        if (typeof fn !== 'function') {
          errors.push(`wcc 编译后缺少模板入口: ${rel}`);
          continue;
        }
        fn({}, {}, {});
      }
      console.log(`  [Gate 3a] 官方 wcc 编译 + VDOM 沙箱渲染: ${wxmlFiles.length} 个 WXML 全部通过`);
    } catch (e) {
      errors.push(`wcc 编译/渲染失败: ${(e.stderr || e.message || '').toString().slice(0, 400)}`);
    }
  } else {
    warnings.push('未检测到微信官方 wcc 编译器，跳过原生 WXML 编译校验');
  }

  if (fs.existsSync(WCSC_BIN) && wxssFiles.length) {
    try {
      execFileSync(WCSC_BIN, ['-db', ...wxssFiles], { cwd: mpRoot, maxBuffer: 32 * 1024 * 1024 });
      console.log(`  [Gate 3b] 官方 wcsc 编译: ${wxssFiles.length} 个 WXSS 全部通过`);
    } catch (e) {
      errors.push(`wcsc 编译失败: ${(e.stderr || e.message || '').toString().slice(0, 400)}`);
    }
  }

  // ── Gate 4: Node MiniProgram 沙箱冷启冒烟（检测 App.onLaunch 崩、getApp() 未就绪、全页启动） ──
  try {
    const storage = {};
    const regPages = {};
    const regComps = {};
    let regApp = null;
    let appReady = false;
    global.App = (opts) => { regApp = opts; };
    global.Page = (opts) => { regPages[global.__curFile] = opts; };
    global.Component = (opts) => { regComps[global.__curFile] = opts; };
    // 严格模拟微信基础库 3.x：App.onLaunch 期间不传 { allowDefault: true } 时 getApp() 返回 undefined！
    global.getApp = (opts) => {
      if (!appReady && !(opts && opts.allowDefault)) return undefined;
      return regApp || { globalData: {} };
    };
    global.wx = {
      env: { USER_DATA_PATH: path.join(os.tmpdir(), 'wx_qa_smoke') },
      getStorageSync: (k) => storage[k] || '',
      setStorageSync: (k, v) => { storage[k] = v; },
      getFileSystemManager: () => ({
        accessSync: () => { throw new Error('ENOENT'); },
        mkdirSync: () => {},
        writeFile: ({ success }) => success && success(),
      }),
      getWindowInfo: () => ({ pixelRatio: 2, windowWidth: 390, windowHeight: 844 }),
      getDeviceInfo: () => ({ platform: 'ios' }),
      getSystemInfoSync: () => ({ platform: 'ios' }),
      showShareMenu: () => {},
      setNavigationBarTitle: () => {},
      showToast: () => {},
      showLoading: () => {},
      hideLoading: () => {},
      showModal: () => {},
      stopPullDownRefresh: () => {},
      switchTab: () => {},
      navigateTo: () => {},
      createSelectorQuery: () => ({
        in() { return this; },
        select() { return this; },
        fields() { return this; },
        boundingClientRect() { return this; },
        exec(cb) { cb && cb([null]); },
      }),
      request: (opts) => {
        opts.success && opts.success({ statusCode: 200, data: { ok: true, games: [], accounts: [], claim_codes: [] } });
      },
    };

    const appJs = path.join(mpRoot, 'app.js');
    if (fs.existsSync(appJs)) {
      require(appJs);
      if (!regApp) throw new Error('app.js 未调用 App()');
      if (typeof regApp.onLaunch === 'function') regApp.onLaunch({ path: entryPage || '', scene: 1001 });
      appReady = true;
      if (typeof regApp.onShow === 'function') regApp.onShow({ path: entryPage || '' });
    }
    for (const p of pages) {
      global.__curFile = p;
      require(path.join(mpRoot, p + '.js'));
      const def = regPages[p];
      if (!def) throw new Error(`${p}.js 未调用 Page()`);
      const inst = Object.assign({
        data: JSON.parse(JSON.stringify(def.data || {})),
        setData(patch, cb) { Object.assign(this.data, patch); cb && cb(); },
        getTabBar() { return { setData() {} }; },
      }, def);
      if (typeof inst.onLoad === 'function') inst.onLoad({});
      if (typeof inst.onShow === 'function') inst.onShow();
    }
    for (const c of componentPaths) {
      global.__curFile = c;
      require(path.join(mpRoot, c + '.js'));
      if (!regComps[c]) throw new Error(`${c}.js 未调用 Component()`);
    }
    // 检查 boot_diag 是否在沙箱中报了 app-launch-err
    for (const [k, v] of Object.entries(storage)) {
      if (k.endsWith('_boot_diag') && /app-launch-err|app-onError/.test(String(v))) {
        errors.push(`Node 沙箱冷启检测到内部异常 (${k}):\n${String(v)}`);
      }
    }
    console.log(`  [Gate 4] Node 沙箱全页全组件冷启冒烟: App + ${pages.length} 页 + ${componentPaths.size} 组件全部通过`);
  } catch (e) {
    errors.push(`Node 沙箱冷启崩溃: ${(e && (e.stack || e.message)) || e}`);
  }

  // ── Gate 5: 真实微信开发者工具模拟器 boot_diag 核查 ──
  const simDiag = readLatestSimDiag(args.diagKey);
  if (simDiag) {
    const ageSec = Math.round((Date.now() - simDiag.mtimeMs) / 1000);
    const lines = simDiag.data.split('\n');
    const bad = lines.filter((l) => /app-launch-err|app-onError|app-unhandled|wx:\/\/not-found|arrayWithHoles|MiniProgramError/i.test(l));
    if (bad.length) {
      errors.push(`真实模拟器日志 (${simDiag.key}, ${ageSec}s前) 发现运行期报错:\n  ${bad.join('\n  ')}`);
    } else if (!/boot-ok/.test(simDiag.data)) {
      warnings.push(`真实模拟器日志 (${simDiag.key}, ${ageSec}s前) 未见 boot-ok 标记`);
    } else {
      console.log(`  [Gate 5] 真实模拟器诊断 (${simDiag.key}, ${ageSec}s前): boot-ok 且 0 运行期报错`);
    }
  } else if (args.requireSim) {
    errors.push(`--require-sim 已开启，但未在微信开发者工具模拟器存储中找到 ${args.diagKey || '*_boot_diag'}`);
  } else {
    warnings.push('未发现模拟器 *_boot_diag 记录；发版前建议在微信开发者工具模拟器实际跑一遍全部 Tab');
  }

  for (const w of warnings) console.warn(`  ⚠️ ${w}`);
  if (errors.length) {
    console.error(`\n❌ 微信小程序 QA 门禁未通过（${errors.length} 项 P0 阻断）：`);
    for (const err of errors) console.error(`  - ${err}`);
    process.exit(1);
  }
  console.log('\n✅ 微信小程序 QA 五层门禁全部 GREEN（0 P0 缺陷），允许上传！');
}

main();
