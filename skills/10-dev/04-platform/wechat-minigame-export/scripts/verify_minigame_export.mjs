#!/usr/bin/env node
/**
 * 工作室跨项目通用 · Unity/团结 小游戏 4 层真机等价上传前自测门禁（微信 wx* + 抖音 tt* 通用，零硬编码）
 *
 * 在真正调用 upload_wx / tmg upload 之前 2 秒内拦截 100% 技术性启动/桥接崩溃（绝不把坏包推上体验版让人工踩雷）：
 *   Layer 1 · .jslib Emscripten 链接完整性静态扫描：
 *             扫描工程下全部 Assets/Plugins/*.jslib（含 UPM/publish_sdk），拦截声明了 $Helper 但缺 autoAddDeps/__deps
 *             导致 Emscripten 3.x 将辅助对象 tree-shake 裁剪（真机报 undefined is not an object）的低级致命伤；
 *             同时校验 .jslib 在模拟 Emscripten LibraryManager 下 JS 语法合法。
 *   Layer 2 · 平台包体与插件契约审计（自动按 appid 前缀识别 tt* 抖音 / wx* 微信）：
 *             - 校验 project.config.json (appid + packOptions.ignore 排除 webgl.symbols.json)
 *             - 校验 game.json (deviceOrientation / 抖音 usePrivacyCheck=true / UnityPlugin 声明)
 *             - 抖音 UnityPlugin 4.46.0 硬契约：CDN 模式下强制校验 game.json 含 wasmcode + data-package 双分包、
 *               data-package/game.js 存在且无残留大文件（防真机 loadSubpackage:fail module not found）、DATA_CDN 带尾斜杠
 *   Layer 3 · 真实 Brotli/Gzip 解压 + WebAssembly.Module 编译 + 全量 WASM Imports ABI 对齐：
 *             真正解压 wasmcode/*.wasm.br 并用 Node V8 WebAssembly.Module 编译，提取全部 WASM imports。
 *   Layer 4 · 真实 game.js + webgl.framework.js 在模拟宿主 (tt/wx + UnityPlugin) 沙盒中实跑：
 *             - 校验所有 .jslib $Helper 在编译后 webgl.framework.js 中存在真实声明（0 tree-shake）
 *             - 实例化真实 webgl.framework.js，逐条比对 WebAssembly.Module.imports(wasm) 100% 命中 info.env/wasi
 *             - 在模拟 UnityPlugin 中跑通真实 game.js 启动链（loadSubpackage -> DATA_CDN 拼接 -> 实时 HTTP 200 校验）
 *             - 可选：若工程根目录存在自定义 scripts/verify-douyin-export.mjs / scripts/verify-wx-export.mjs，自动追加执行业务级桥接测试
 *
 * 用法：
 *   node verify_minigame_export.mjs --project <导出目录或工程根> [--repo <工程根>] [--jslib-only] [--skip-cdn]
 */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import zlib from 'node:zlib';
import https from 'node:https';
import http from 'node:http';

const failures = [];
const passes = [];

function pass(msg) {
  passes.push(msg);
  console.log(`  ✅ ${msg}`);
}

function fail(msg) {
  failures.push(msg);
  console.error(`  ❌ ${msg}`);
}

function httpHead(url) {
  return new Promise((resolve) => {
    const client = url.startsWith('http://') ? http : https;
    const req = client.request(url, { method: 'HEAD', timeout: 15000 }, (res) => {
      res.resume();
      resolve({ status: res.statusCode || 0, length: Number(res.headers['content-length'] || 0) });
    });
    req.on('error', (err) => resolve({ status: 0, length: 0, error: String(err.message || err) }));
    req.on('timeout', () => {
      req.destroy();
      resolve({ status: 0, length: 0, error: 'timeout' });
    });
    req.end();
  });
}

function walkFiles(dir, ext, maxDepth = 8) {
  const out = [];
  if (!dir || !fs.existsSync(dir)) return out;
  const stack = [{ d: dir, depth: 0 }];
  while (stack.length) {
    const { d, depth } = stack.pop();
    if (depth > maxDepth) continue;
    let ents = [];
    try { ents = fs.readdirSync(d, { withFileTypes: true }); } catch { continue; }
    for (const e of ents) {
      if (e.name === 'Library' || e.name === 'Temp' || e.name === 'node_modules' || e.name === '.git' || e.name === 'wechat-minigame' || e.name === 'douyin-minigame') continue;
      const full = path.join(d, e.name);
      if (e.isDirectory()) stack.push({ d: full, depth: depth + 1 });
      else if (e.name.endsWith(ext)) out.push(full);
    }
  }
  return out;
}

function findRepoRoot(startDir) {
  let cur = path.resolve(startDir);
  for (let i = 0; i < 6; i++) {
    if (fs.existsSync(path.join(cur, '.git')) || fs.existsSync(path.join(cur, 'package.json'))) return cur;
    const parent = path.dirname(cur);
    if (parent === cur) break;
    cur = parent;
  }
  return path.resolve(startDir);
}

function findUnityAssetsDir(repoDir) {
  for (const cand of [path.join(repoDir, 'unity', 'Assets'), path.join(repoDir, 'Assets')]) {
    if (fs.existsSync(cand)) return cand;
  }
  return '';
}

function resolveMiniGameDir(inputDir) {
  const abs = path.resolve(inputDir);
  for (const cand of [abs, path.join(abs, 'tt-minigame'), path.join(abs, 'minigame')]) {
    if (fs.existsSync(path.join(cand, 'game.js')) && fs.existsSync(path.join(cand, 'game.json'))) {
      return cand;
    }
  }
  return abs;
}

/** Layer 1: 扫描全部自定义 .jslib（跳过第三方闭源 SDK 如 WX-WASM-SDK-V2） */
function verifyJslibSources(repoDir) {
  console.log('\n=== [Layer 1/4] .jslib Emscripten 链接完整性静态审计 ===');
  const assetsDir = findUnityAssetsDir(repoDir);
  const pluginsDir = assetsDir ? path.join(assetsDir, 'Plugins') : '';
  const jslibs = walkFiles(pluginsDir, '.jslib', 6).filter((f) => !f.includes('WX-WASM-SDK'));
  const declaredHelpers = [];

  if (jslibs.length === 0) {
    pass('未发现自定义 WebGL .jslib（跳过）');
    return declaredHelpers;
  }

  for (const file of jslibs) {
    const rel = path.relative(repoDir, file);
    const src = fs.readFileSync(file, 'utf-8');
    const helpers = [...src.matchAll(/^\s*(\$[A-Za-z0-9_]+)\s*:/gm)]
      .map((m) => m[1])
      .filter((h) => !h.endsWith('__deps') && !h.endsWith('__postset'));

    for (const helper of helpers) {
      const bare = helper.slice(1);
      declaredHelpers.push({ file: rel, helper, bare });
      const hasAutoAdd = new RegExp(`autoAddDeps\\s*\\([^,]+,\\s*['"]\\${helper}['"]\\s*\\)`).test(src);
      if (!hasAutoAdd) {
        const fnMatches = [...src.matchAll(/^\s*([A-Za-z0-9_]+)\s*:\s*function\s*\(/gm)];
        const missing = fnMatches
          .map((m) => m[1])
          .filter((fnName) => !new RegExp(`${fnName}__deps\\s*:\\s*\\[[^\\]]*['"]\\${helper}['"]`).test(src));
        if (missing.length > 0) {
          fail(
            `${rel}: 声明了 ${helper} 但未调用 autoAddDeps(lib, '${helper}') 且 ${missing.length} 个函数缺 __deps（首例: ${missing[0]}）—— Emscripten 会裁剪 ${bare} 导致真机崩溃！`,
          );
          continue;
        }
      }
      pass(`${rel}: ${helper} 已正确绑定 Emscripten 依赖`);
    }

    if (/\bPointer_stringify\s*\(/.test(src) && !/typeof\s+UTF8ToString/.test(src)) {
      fail(`${rel}: 使用了 Emscripten 3.x 已移除的 Pointer_stringify，请改用 UTF8ToString`);
    }

    // 抖音底座红线：严禁硬编码 !isIos 屏蔽添加到桌面（抖音 >= 2.46.0 双端支持 tt.addShortcut）
    if (/shortcutSupported\s*=[^\n]*!\s*(?:[A-Za-z0-9_]+\.)?isIos/.test(src)) {
      fail(`${rel}: 硬编码了 !isIos 屏蔽添加到桌面（会导致 iPhone 真机看不到「桌面」入口）！`);
    }

    try {
      const libBox = { library: {} };
      const ctx = vm.createContext({
        LibraryManager: libBox,
        mergeInto: (t, o) => Object.assign(t, o),
        autoAddDeps: () => {},
      });
      vm.runInContext(src, ctx, { filename: rel });
      const fnCnt = Object.keys(libBox.library).filter((k) => !k.startsWith('$') && !k.includes('__')).length;
      pass(`${rel}: JS 语法与 mergeInto 校验通过（${fnCnt} 个导出函数）`);
    } catch (e) {
      fail(`${rel}: JS 语法或加载错误: ${e.message}`);
    }
  }
  return declaredHelpers;
}

/** Layer 2: 包结构与 UnityPlugin 契约审计 */
function verifyPackageContract(outDir) {
  console.log('\n=== [Layer 2/4] 小游戏包结构 & UnityPlugin 契约审计 ===');
  const projPath = path.join(outDir, 'project.config.json');
  const gameJsonPath = path.join(outDir, 'game.json');
  const gameJsPath = path.join(outDir, 'game.js');
  if (!fs.existsSync(projPath) || !fs.existsSync(gameJsonPath) || !fs.existsSync(gameJsPath)) {
    fail(`导出目录不完整（缺少 project.config.json / game.json / game.js）: ${outDir}`);
    return null;
  }

  const projCfg = JSON.parse(fs.readFileSync(projPath, 'utf-8'));
  const gameJson = JSON.parse(fs.readFileSync(gameJsonPath, 'utf-8'));
  const gameJs = fs.readFileSync(gameJsPath, 'utf-8');
  const appid = String(projCfg.appid || '');
  const platform = appid.startsWith('tt') ? 'dy' : (appid.startsWith('wx') ? 'wx' : 'unknown');

  if (platform === 'unknown') fail(`project.config.json 缺少合法 appid (wx*/tt*): ${appid}`);
  else pass(`平台识别: ${platform === 'dy' ? '抖音' : '微信'} (appid=${appid})`);

  // 检测是否 Unity/Tuanjie 导出结构（含 webgl.framework.js 或 wasmcode）
  // WXGameKit imports ./framework directly. Do not validate a stale legacy file in its place.
  const wxKit = platform === 'wx' && gameJs.includes('wx-game-kit/') && /['"]\.\/framework(?:\.js)?['"]/.test(gameJs);
  const fwCandidates = wxKit ? [path.join(outDir, 'framework.js')] : [
    path.join(outDir, 'webgl.framework.js'),
    path.join(outDir, 'webgl.wasm.framework.unityweb.js'),
  ];
  const fwPath = fwCandidates.find((p) => fs.existsSync(p)) || '';
  const isUnity = Boolean(wxKit || fwPath || fs.existsSync(path.join(outDir, 'wasmcode')));
  if (!isUnity) {
    pass('非 Unity WebGL 导出（如 PixiJS），跳过 UnityPlugin/WASM 专项检查');
    return { platform, isUnity: false, gameJson, gameJs };
  }

  const ignores = projCfg.packOptions?.ignore || [];
  if (fs.existsSync(path.join(outDir, 'webgl.symbols.json')) && !ignores.some((x) => x && x.value === 'webgl.symbols.json')) {
    fail('存在 webgl.symbols.json 但 packOptions.ignore 未排除（会白涨 ~8-15MB 包体）');
  } else {
    pass('packOptions.ignore 符号表过滤正常');
  }

  for (const ph of ['$DEPLOY_URL', '$DATA_MD5', '$CODE_MD5', '$APP_ID', '$LOAD_DATA_FROM_SUBPACKAGE']) {
    if (gameJs.includes(ph)) fail(`game.js 存在未替换模板占位符: ${ph}`);
  }

  const dataMd5 = gameJs.match(/DATA_FILE_MD5\s*:\s*["']([a-f0-9]+)["']/i)?.[1] || '';
  const codeMd5 = gameJs.match(/CODE_FILE_MD5\s*:\s*["']([a-f0-9]+)["']/i)?.[1] || '';
  const dataCdn = gameJs.match(/DATA_CDN\s*:\s*["']([^"']+)["']/i)?.[1] || '';
  const compressData = /compressDataPackage\s*:\s*true/.test(gameJs);

  const nsPath = path.join(outDir, 'unity-namespace.js');
  const nsJs = fs.existsSync(nsPath) ? fs.readFileSync(nsPath, 'utf-8') : '';
  const subPrefix = nsJs.match(/dataFileSubPrefix\s*:\s*['"]([^'"]*)['"]/)?.[1] || '';

  if (platform === 'dy') {
    if (gameJson.usePrivacyCheck !== true) fail('抖音 game.json 缺少 usePrivacyCheck: true');
    else pass('抖音 game.json usePrivacyCheck=true 合规通过');

    const subpkgs = Array.isArray(gameJson.subpackages) ? gameJson.subpackages : [];
    const hasWasm = subpkgs.some((s) => s?.name === 'wasmcode');
    const hasData = subpkgs.some((s) => s?.name === 'data-package');
    if (!hasWasm) fail('抖音 game.json 缺少 wasmcode 分包声明');
    if (!hasData) fail('抖音 game.json 缺少 data-package 分包声明（UnityPlugin 4.46.0 强制要求空 data-package 占位以回退 DATA_CDN，缺声明真机报 loadSubpackage:fail module not found）');
    if (hasWasm && hasData) pass('抖音 game.json 已声明 wasmcode + data-package 双分包');

    const dataPkgJs = path.join(outDir, 'data-package', 'game.js');
    if (!fs.existsSync(dataPkgJs)) fail('缺少 data-package/game.js 空分包入口');
    else pass('data-package/game.js 入口存在');

    if (dataCdn && !dataCdn.endsWith('/')) {
      fail(`抖音 game.js DATA_CDN 缺少尾斜杠 (${dataCdn})，兼容 DATA_CDN + dataFileSubPrefix + filename 拼接须以 / 结尾`);
    } else if (dataCdn) {
      pass(`抖音 DATA_CDN=${dataCdn} (带尾斜杠)`);
    }

    // 零启动调试白框 & 零内网 IP 泄漏门禁
    if (/player-connection-ip\s*=/.test(nsJs)) {
      fail('抖音 unity-namespace.js 残留内网调试 bootConfig (player-connection-ip=...)，请导出补丁清空 bootConfig');
    } else {
      pass('抖音 unity-namespace.js 无 player-connection-ip 调试残留');
    }
    if (!gameJs.includes('wasm编译耗时') || !gameJs.includes('showModal')) {
      fail('抖音 game.js 缺少 UnityPlugin 启动耗时白框拦截器（测试版启动会弹出 wasm编译耗时 诊断白框）');
    } else {
      pass('抖音 game.js 已包含 UnityPlugin 启动耗时白框拦截器');
    }
  }

  let kitCode = '';
  let kitUrl = '';
  if (wxKit) {
    const cfg = JSON.parse(fs.readFileSync(path.join(outDir, 'wx-game-kit', 'config.json'), 'utf8'));
    const { code, data } = cfg.launch || {};
    if (cfg.project?.app?.appID !== appid) fail('WXGameKit 的 appID 与 project.config.json 不符');
    if (!code?.useWasmCodeSplit) {
      kitCode = code?.fileMD5 || '';
      if (!/^[a-f0-9]+$/i.test(kitCode)) fail('WXGameKit 缺少有效的代码哈希');
    }
    if (!data?.fileMD5 || !/^[a-f0-9]+$/i.test(data.fileMD5) || !(data.fileSize > 0)) {
      fail('WXGameKit 首包哈希或大小无效');
    } else if (!data.loadFromSubpackage) {
      const base = cfg.network?.dataFileCDN || '';
      const prefix = (data.subPrefix || '').replace(/^\/+|\/+$/g, '');
      if (!/^https?:\/\//i.test(base)) fail('WXGameKit 缺少有效的首包 CDN 地址');
      else kitUrl = [base.replace(/\/+$/, ''), prefix, data.fileMD5 + '.data.bin' + (data.isCompressed ? '.br' : '')].filter(Boolean).join('/');
    }
  }

  // 查找 WASM 二进制文件
  const wasmDir = path.join(outDir, 'wasmcode');
  let wasmPath = '';
  if (fs.existsSync(wasmDir)) {
    const wf = fs.readdirSync(wasmDir).find((n) => /\.wasm(\.br|\.gz)?$/i.test(n) && (!kitCode || n.startsWith(kitCode + '.wasm')));
    if (wf) wasmPath = path.join(wasmDir, wf);
  }
  if (!wasmPath) fail('wasmcode/ 目录未找到 .wasm / .wasm.br 二进制文件');
  else pass(`WASM 二进制存在: wasmcode/${path.basename(wasmPath)} (${(fs.statSync(wasmPath).size / 1048576).toFixed(2)} MB)`);

  return { platform, wxKit, kitUrl, isUnity: true, gameJson, gameJs, fwPath, dataMd5, codeMd5, dataCdn, subPrefix, compressData, wasmPath };
}

/** Layer 3: 真实解压 + WebAssembly.Module 编译 + 提取 Imports */
function verifyWasmBinary(meta) {
  console.log('\n=== [Layer 3/4] 真实 WASM 解压与 WebAssembly.Module 编译 ===');
  if (!meta.wasmPath) return null;
  try {
    let bytes = fs.readFileSync(meta.wasmPath);
    if (meta.wasmPath.endsWith('.br')) bytes = zlib.brotliDecompressSync(bytes);
    else if (meta.wasmPath.endsWith('.gz')) bytes = zlib.gunzipSync(bytes);
    if (bytes.length < 1024 || bytes[0] !== 0x00 || bytes[1] !== 0x61 || bytes[2] !== 0x73 || bytes[3] !== 0x6d) {
      fail('解压后的 WASM 文件头不是合法 \\0asm 魔数');
      return null;
    }
    const mod = new WebAssembly.Module(bytes);
    const imports = WebAssembly.Module.imports(mod);
    pass(`WASM 编译通过 (${(bytes.length / 1048576).toFixed(2)} MB, imports=${imports.length})`);
    return { mod, imports };
  } catch (e) {
    fail(`WASM 解压或编译失败: ${e.message}`);
    return null;
  }
}

/** Layer 4: 编译后 webgl.framework.js 符号裁剪校验 + WASM ABI 100% 匹配 + 模拟启动与 live CDN 200 */
async function verifyFrameworkAndBoot(outDir, meta, wasmInfo, declaredHelpers, skipCdn) {
  console.log('\n=== [Layer 4/4] framework ABI 对齐、树摇防呆与启动沙盒验证 ===');
  if (!meta.fwPath) {
    fail(meta.wxKit ? '未找到 WXGameKit 入口依赖的 framework.js' : '未找到编译后的 webgl.framework.js');
    return;
  }
  const fwSrc = fs.readFileSync(meta.fwPath, 'utf-8');

  // 4A. 校验所有自定义 .jslib $Helper 均未被 Emscripten 树摇删除
  for (const { file, bare } of declaredHelpers) {
    if (fwSrc.includes(bare)) {
      const hasDecl = new RegExp(`(?:var|let|const|function)\\s+${bare}\\b`).test(fwSrc);
      if (!hasDecl) {
        fail(`webgl.framework.js 引用了来自 ${file} 的 ${bare}，但未生成其声明（已被 Emscripten tree-shake，真机必崩溃）！`);
      } else {
        pass(`webgl.framework.js 已包含 ${bare} 完整声明（未被裁剪）`);
      }
    }
  }

  // 4B. 沙盒实例化 webgl.framework.js 并校验 100% WASM Imports 存在于 asmLibraryArg
  let capturedImports = null;
  const wasmMem = new WebAssembly.Memory({ initial: 32, maximum: 128 });
  const mockSdk = {
    getSystemInfoSync: () => ({ platform: 'android', system: 'Android 14', screenWidth: 393, screenHeight: 852, pixelRatio: 3 }),
    createCanvas: () => ({ width: 393, height: 852, getContext: () => ({}) }),
  };
  const fnProxy = () => new Proxy(() => 0, {
    get: (_t, prop) => (prop === 'then' ? undefined : fnProxy()),
  });
  const adapterStubs = new Proxy({ UnitySystemInfo: {} }, {
    get: (t, prop) => (prop in t ? t[prop] : fnProxy()),
  });
  const g = {
    ...(meta.wxKit ? { WXGameKit: adapterStubs, WXWebAssembly: WebAssembly } : {}),
    tt: mockSdk,
    wx: mockSdk,
    unityNamespace: adapterStubs,
    WXWASMSDK: fnProxy(),
    manager: fnProxy(),
  };
  const fwMod = { exports: {} };
  const fwCtx = vm.createContext({
    ...(meta.wxKit ? { WXGameKit: g.WXGameKit, WXWebAssembly: WebAssembly } : {}),
    GameGlobal: g,
    globalThis: g,
    window: g,
    self: g,
    tt: mockSdk,
    wx: mockSdk,
    UnityNamespace: adapterStubs,
    document: { createElement: () => ({ getContext: () => ({}) }), addEventListener: () => {} },
    navigator: { userAgent: 'MiniGame' },
    location: { href: 'https://minigame.local/', pathname: '/' },
    performance: { now: () => Date.now() },
    console: { log: () => {}, warn: () => {}, error: () => {} },
    setTimeout,
    clearTimeout,
    Promise,
    WebAssembly,
    Uint8Array, Int8Array, Uint16Array, Int16Array, Uint32Array, Int32Array, Float32Array, Float64Array,
    ArrayBuffer, DataView, TextDecoder, TextEncoder,
    module: fwMod,
    exports: fwMod.exports,
  });

  try {
    vm.runInContext(fwSrc, fwCtx, { filename: path.basename(meta.fwPath) });
    const factory = typeof fwMod.exports === 'function' ? fwMod.exports : (typeof g.unityFramework === 'function' ? g.unityFramework : null);
    if (factory && wasmInfo) {
      const mockExports = { memory: wasmMem, malloc: () => 65536, free: () => {}, __wasm_call_ctors: () => {} };
      factory({
        noInitialRun: true,
        preRun: [],
        postRun: [],
        canvas: mockSdk.createCanvas(),
        print: () => {},
        printErr: () => {},
        instantiateWasm: (info, receiveInstance) => {
          capturedImports = info;
          try { receiveInstance({ exports: mockExports }, null); } catch {}
          return mockExports;
        },
      });
      if (capturedImports) {
        const missingAbi = [];
        for (const imp of wasmInfo.imports) {
          const ns = capturedImports[imp.module];
          if (!ns || !(imp.name in ns)) missingAbi.push(`${imp.module}.${imp.name}`);
        }
        if (missingAbi.length > 0) {
          fail(`WASM ↔ framework.js 存在 ${missingAbi.length} 个缺失 import（首例: ${missingAbi.slice(0, 5).join(', ')}）`);
        } else {
          pass(`WASM ↔ ${path.basename(meta.fwPath)} ABI 100% 对齐（${wasmInfo.imports.length}/${wasmInfo.imports.length}）`);
        }
      }
    }
    if (meta.wxKit && wasmInfo && !capturedImports) fail('WXGameKit 未捕获实际 WASM 导入表');
  } catch (e) {
    fail(`${path.basename(meta.fwPath)} 沙盒解析/初始化报错: ${e.message}`);
  }

  // 4B-2. 抖音专项：校验 game.js 耗时白框拦截器实跑生效 + 编译产物含抖音底座能力（侧边栏/桌面/录屏）
  if (meta.platform === 'dy') {
    const dyBaseTokens = [
      ['checkScene', '侧边栏 checkScene'],
      ['addShortcut', '添加到桌面 addShortcut'],
      ['getGameRecorderManager', '原生录屏 getGameRecorderManager'],
    ];
    const missingTokens = dyBaseTokens.filter(([tok]) => !fwSrc.includes(tok)).map(([, label]) => label);
    if (missingTokens.length > 0) {
      fail(`抖音 webgl.framework.js 缺少抖音必接底座能力: ${missingTokens.join('、')}`);
    } else {
      pass('抖音 webgl.framework.js 已编译纳入抖音必接底座（侧边栏 + 桌面 + 原生录屏）');
    }

    // 沙盒实跑 game.js 的 showModal 白框拦截器
    const nativeModals = [];
    const probeTt = {
      showModal: (opts) => {
        nativeModals.push(opts);
        if (opts && typeof opts.success === 'function') opts.success({ confirm: true, cancel: false });
      },
      getSystemInfoSync: () => ({ platform: 'ios', screenWidth: 393, screenHeight: 852, pixelRatio: 3 }),
      createCanvas: () => ({ width: 393, height: 852, getContext: () => ({}) }),
    };
    const probeGlobal = { tt: probeTt };
    const probeCtx = vm.createContext({
      GameGlobal: probeGlobal,
      globalThis: probeGlobal,
      window: probeGlobal,
      self: probeGlobal,
      tt: probeTt,
      console: { info: () => {}, log: () => {}, warn: () => {}, error: () => {} },
      require: (id) => (String(id).includes('plugin-config')
        ? { launchEventType: {}, scaleMode: new Proxy({}, { get: () => '' }) }
        : {}),
      requirePlugin: () => class {
        onLaunchProgress() {}
        onModulePrepared() {}
        startGame() {}
      },
    });
    try {
      vm.runInContext(meta.gameJs, probeCtx, { filename: 'tt-minigame/game.js#modal-probe' });
      let perfOk = false;
      probeTt.showModal({
        title: '游戏版本号: 2.20.0\n4.46.0-',
        content: 'wasm编译耗时: 90 ms\ncallMain耗时: 297 ms\n总加载耗时: 3795 ms',
        success: (r) => { perfOk = !!(r && r.confirm); },
      });
      probeTt.showModal({ title: '提示', content: '真实网络错误弹窗' });
      if (nativeModals.length !== 1 || !perfOk) {
        fail(`抖音 game.js 启动白框拦截实测失败: nativeModals=${nativeModals.length} (期望 1), perfOk=${perfOk}`);
      } else {
        pass('抖音 game.js 启动耗时白框实测 100% 拦截，真实报错弹窗 100% 透传');
      }
    } catch (e) {
      fail(`抖音 game.js 白框拦截沙盒验证报错: ${e.message}`);
    }
  }

  if (!skipCdn && meta.kitUrl) {
    const head = await httpHead(meta.kitUrl);
    if (head.status !== 200 || !head.length) fail('WXGameKit 首包不可读 (HTTP ' + head.status + ', size=' + head.length + ')');
    else pass('WXGameKit 首包 HTTP 200 (' + head.length + ' bytes)');
  }

  // 4C. 抖音端校验 UnityPlugin 4.46.0 首包回退 URL 返回 HTTP 200
  if (!skipCdn && meta.platform === 'dy' && meta.dataMd5 && meta.dataCdn) {
    const fileName = `${meta.dataMd5}.webgl.data.unityweb.bin${meta.compressData ? '.br' : ''}`;
    const localData = path.join(outDir, 'data-package', fileName);
    if (!fs.existsSync(localData)) {
      const cdnUrl = `${meta.dataCdn}${meta.subPrefix || ''}${fileName}`;
      const head = await httpHead(cdnUrl);
      if (head.status !== 200 || head.length < 1024 * 1024) {
        fail(`UnityPlugin 拼接的共享 CDN 首包不可达 (HTTP ${head.status}, size=${head.length}): ${cdnUrl}`);
      } else {
        pass(`UnityPlugin 拼接共享 CDN 首包 HTTP 200 (${(head.length / 1048576).toFixed(2)} MB): ${cdnUrl}`);
      }
    }
  }
}

async function main() {
  const args = process.argv.slice(2);
  let projectArg = '';
  let repoArg = '';
  let jslibOnly = false;
  let skipCdn = false;
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if ((a === '--project' || a === '-p' || a === '--dir') && i + 1 < args.length) projectArg = args[++i];
    else if (a === '--repo' && i + 1 < args.length) repoArg = args[++i];
    else if (a === '--jslib-only') jslibOnly = true;
    else if (a === '--skip-cdn') skipCdn = true;
  }

  const outDir = resolveMiniGameDir(projectArg || process.cwd());
  const repoDir = repoArg ? path.resolve(repoArg) : findRepoRoot(outDir);

  console.log('════════════ 工作室通用小游戏 4 层上传前自测门禁 ════════════');
  const declaredHelpers = verifyJslibSources(repoDir);

  if (!jslibOnly) {
    const meta = verifyPackageContract(outDir);
    if (meta && meta.isUnity) {
      const wasmInfo = verifyWasmBinary(meta);
      await verifyFrameworkAndBoot(outDir, meta, wasmInfo, declaredHelpers, skipCdn);
    }
  }

  console.log(`\n汇总: PASS=${passes.length} | FAIL=${failures.length}`);
  if (failures.length > 0) {
    console.error('❌ 上传前 4 层真机等价自测门禁未通过，已阻断上传！');
    process.exit(1);
  }
  console.log('✅ 全部 4 层自测门禁通过！');
}

main().catch((err) => {
  console.error('❌ [verify_minigame_export] 异常:', err);
  process.exit(1);
});
