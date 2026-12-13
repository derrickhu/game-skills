# 微信小程序（原生 WXML/WXSS/JS）开发前防坑 & 上线前自测清单

适用：所有原生微信小程序项目（如 `babySaver` GameOS 移动管理端/幸运呱管理小程序及工具类小程序，`project.config.json` 中 `compileType === "miniprogram"`）。

---

## 一、致命级防崩溃红线（实证踩坑沉淀）

1. **禁止触发微信开发者工具 v2.02 Babel `enhance` 缺失 helper 崩溃（P0）**
   - 当 `project.config.json` 开启 `"es6": true, "enhance": true` 且 `"nodeModules": false`（未引入 `@babel/runtime`）时：
     - **严禁**使用数组解构（`const [a, b] = arr`、`.then(([a, b]) => ...)`）→ 微信 Babel 会生成 `require('@babel/runtime/helpers/arrayWithHoles')`，运行期直接抛出 `module '@babel/runtime/helpers/arrayWithHoles.js' is not defined` 与 `Component is not found in path "wx://not-found"`，导致整页打不开！
     - **严禁**使用展开运算符（`...arr`）与对象计算属性名（`{ [k]: v }`）→ 改用 `pair[0]/pair[1]`、`slice()`、`forEach()`、`reduce()` 与 `const p = {}; p[k] = v`。
2. **`App.onLaunch()` 严禁无保护调用 `getApp()`（P0）**
   - 基础库 3.x 在 `App.onLaunch()` 执行期间，直接调 `getApp()` 返回 `undefined`（必须传 `getApp({ allowDefault: true })` 并判空 `app && app.globalData`）；若在 `onLaunch` 里抛出未捕获异常，真机可能直接卡死白屏。
3. **`app.json` 必须保留 `entryPagePath` 与 `"lazyCodeLoading": "requiredComponents"`（P0）**
   - 删掉 `lazyCodeLoading` 会让微信在冷启动时同步执行全工程所有页面与未用组件，任一非首页模块异常都会直接炸毁冷启动！
   - 清理下线页面时，必须同步删除未引用的死组件目录，并确保 `tabBar.list` 的 2~5 项全部注册在 `pages[]` 且与 `custom-tab-bar` 下标一致。
4. **`minifyWXML: true` 下禁止非空元素自闭合 `<view ... />` 与行内数组字面量（P1）**
   - 上传压缩阶段（`minifyWXML: true`）严禁写 `<view class="dot" />`，一律写标准闭合 `<view class="dot"></view>`；`wx:for` 不写 `{{[1,2,3]}}`，改为 `data` 数组。
   - WXSS 避免仅写 `inset: 0` 或仅写 `calc(... + env(safe-area-inset-bottom))`，需给 `top/right/bottom/left: 0` 与常规 `padding-bottom` 兜底值。

---

## 二、上线前必跑门禁与真实模拟器验证

上传前必须先执行五层 Fail-Closed 门禁脚本（已集成进 `upload_wx.mjs`，未过 0 P0 自动拦截上传）：

```bash
# 1. 跑五层 QA 门禁（app.json + JS/Babel 扫雷 + 官方 wcc/wcsc + VDOM + Node 冷启 + 真实模拟器诊断）
node "$DEV_SKILL_ROOT/skills/10-dev/05-qa/game-qa-verification/scripts/verify_wx_miniprogram.mjs" \
  --project <小程序工程目录> \
  --diag-key <工程_boot_diag> \
  --require-sim

# 2. 读取真实微信开发者工具模拟器启动与错误诊断
python3 "$DEV_SKILL_ROOT/skills/10-dev/04-platform/wechat-devtools-logs/scripts/read_logs.py" \
  --key <工程_boot_diag>
```

验收通过标准：
- `verify_wx_miniprogram.mjs` **exit code 0**（0 P0 错误）；
- 真实微信开发者工具模拟器中主流程及全部 Tab / 关键详情页均完整 `onShow` → `onReady` → 数据加载成功，且 `App.onError` / `onUnhandledRejection` / `onPageNotFound` 全部为 **0**。
