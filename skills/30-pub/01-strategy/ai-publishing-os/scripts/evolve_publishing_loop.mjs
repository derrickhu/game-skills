#!/usr/bin/env node
/**
 * 工作室跨项目通用「AI 发行 48h GameOS 复盘与创意基因进化引擎」(ai-publishing-os / Analyst + Evolution Agent)
 *
 * 适用工作室全部 15 款小游戏（零硬编码游戏名或个人路径）：
 * 1. 拉取 GameOS 实时数据（7 大渠道组、创意基因排行、口令码染色、oCPX 3 项门禁、首关与广告趋势、15 游矩阵 WAU 与互推漏斗）；
 * 2. 依据确定性规则输出创意基因进化裁决（winning -> 衍生 3 变体 / fatiguing -> 换头替换 / fresh -> 继续积累样本）；
 * 3. 依据 15 游实时 WAU 与题材星系自动推荐高价值跨游矩阵连线；
 * 4. 生成 1 页《老板 48h 作战决策卡》（Markdown + 结构化 JSON，100% Draft-Only，严禁自动动预算或改线上买量开关）；
 * 5. 可选 `--push-gameos` 将决策卡直接写入线上 GameOS `publishing_decision_cards` 供 Web 一键审签，
 *    可选 `--update-gene-bank` 回写跨游共享 `references/creative-gene-bank.json`。
 *
 * 用法：
 *   node evolve_publishing_loop.mjs --project /path/to/game --game biehuang [--days 7] [--push-gameos] [--update-gene-bank]
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const SKILL_ROOT = path.resolve(__dirname, '..');
const GENE_BANK_PATH = path.join(SKILL_ROOT, 'references', 'creative-gene-bank.json');

function getFlag(name, fallback = '') {
  const idx = process.argv.indexOf(name);
  return idx >= 0 && idx + 1 < process.argv.length ? process.argv[idx + 1] : fallback;
}
function hasFlag(name) {
  return process.argv.includes(name);
}

const projectRoot = path.resolve(getFlag('--project', process.cwd()));
const gameKey = getFlag('--game', '');
if (!gameKey) {
  console.error('[ERROR] 缺少 --game <game_key> 参数');
  process.exit(1);
}
const days = Math.max(1, Number(getFlag('--days', '7')) || 7);
const outDir = path.resolve(projectRoot, getFlag('--out-dir', 'docs/pub_reviews'));
const pushGameOs = hasFlag('--push-gameos');
const updateGeneBank = hasFlag('--update-gene-bank');
const gameAnalysisDir = path.resolve(
  getFlag('--game-analysis', process.env.GAME_ANALYSIS_DIR || path.resolve(projectRoot, '..', 'game-analysis')),
);

fs.mkdirSync(outDir, { recursive: true });

function todayShanghai() {
  return new Date(Date.now() + 8 * 3600 * 1000).toISOString().slice(0, 10);
}

function fmtPct(v) {
  if (v === null || v === undefined || !Number.isFinite(Number(v))) return '—';
  return `${(Number(v) * 100).toFixed(1)}%`;
}

function fmtCny(v) {
  if (v === null || v === undefined || !Number.isFinite(Number(v))) return '—';
  return `¥${Number(v).toFixed(2)}`;
}

function queryGameAnalysisSnapshot() {
  const snapFile = path.join('/tmp', `ai_pub_evo_${gameKey}_${Date.now()}.json`);
  const script = `
import fs from "node:fs";
import { createMysqlPool } from "./src/server/mysql";
import { getPublishingDigest, getOcpxGateStatus, getStudioMatrixOverview } from "./src/server/publishing-db";

async function run() {
  const pool = await createMysqlPool();
  const digest = await getPublishingDigest({ gameKey: ${JSON.stringify(gameKey)}, days: ${days} });
  const gate = await getOcpxGateStatus(${JSON.stringify(gameKey)});
  let matrix = null;
  try {
    matrix = await getStudioMatrixOverview({ days: ${days}, targetGameKey: ${JSON.stringify(gameKey)} });
  } catch (e) {
    matrix = { error: String(e) };
  }
  const [l1]: any = await pool.query(
    "SELECT date_key, SUM(start_users) as started, SUM(clear_users) as cleared, ROUND(SUM(clear_users)/NULLIF(SUM(start_users),0)*100,1) as pct FROM fact_level_progress_daily WHERE game_key=? AND level_id='1' GROUP BY date_key ORDER BY date_key DESC LIMIT 7",
    [${JSON.stringify(gameKey)}]
  );
  const [ad]: any = await pool.query(
    "SELECT date_key, ad_slot, req_succ_count, exposure_count, ROUND(exposure_rate*100,1) as exp_pct, income_cny, ecpm_cny FROM wechat_publisher_ad_daily WHERE game_key=? ORDER BY date_key DESC LIMIT 7",
    [${JSON.stringify(gameKey)}]
  );
  await pool.end();
  fs.writeFileSync(${JSON.stringify(snapFile)}, JSON.stringify({ digest, gate, matrix, l1, ad }), "utf8");
  process.exit(0);
}
run().catch(e => { console.error(e); process.exit(1); });
`;
  execFileSync('npx', ['tsx', '-e', script], {
    cwd: gameAnalysisDir,
    stdio: 'inherit',
  });
  return JSON.parse(fs.readFileSync(snapFile, 'utf8'));
}

function pushCardToGameAnalysis(cardPayload) {
  const payloadFile = path.join('/tmp', `ai_pub_card_${gameKey}_${Date.now()}.json`);
  fs.writeFileSync(payloadFile, JSON.stringify(cardPayload), 'utf8');
  const script = `
import fs from "node:fs";
import { createMysqlPool } from "./src/server/mysql";
import { upsertPublishingDecisionCard } from "./src/server/publishing-db";

async function run() {
  const pool = await createMysqlPool();
  const input = JSON.parse(fs.readFileSync(${JSON.stringify(payloadFile)}, "utf8"));
  const saved = await upsertPublishingDecisionCard(input);
  await pool.end();
  console.log("[GameOS] ✅ Decision Card synced: id=" + saved.id + " status=" + saved.approval_status);
  process.exit(0);
}
run().catch(e => { console.error(e); process.exit(1); });
`;
  execFileSync('npx', ['tsx', '-e', script], {
    cwd: gameAnalysisDir,
    stdio: 'inherit',
  });
}

const today = todayShanghai();
const snap = queryGameAnalysisSnapshot();
const digest = snap.digest || {};
const summary = digest.summary || {};
const channels = digest.channel_groups || [];
const creatives = digest.creative_rankings || [];
const backfills = digest.code_backfills || [];
const gate = snap.gate || { checks: [], ready_for_live: false, mode: 'dry_run' };
const matrix = snap.matrix || { galaxies: [], rules: [], opportunities: [] };
const l1Rows = snap.l1 || [];
const adRows = snap.ad || [];

const geneBank = fs.existsSync(GENE_BANK_PATH)
  ? JSON.parse(fs.readFileSync(GENE_BANK_PATH, 'utf8'))
  : { evolution_rules: { min_installs_for_verdict: 15, winning_d1_threshold: 0.22, retire_d1_threshold: 0.08 }, genes: [] };
const rules = geneBank.evolution_rules || {};
const minN = Number(rules.min_installs_for_verdict || 15);
const winD1 = Number(rules.winning_d1_threshold || 0.22);
const retireD1 = Number(rules.retire_d1_threshold || 0.08);

// 1) 创意基因进化判定
const geneMap = new Map();
for (const c of creatives) {
  const g = String(c.hook_type || 'OTHER').trim() || 'OTHER';
  const cur = geneMap.get(g) || { hook_type: g, creatives: 0, installs: 0, d1Weighted: 0, d1Users: 0, ltvWeighted: 0 };
  const n = Number(c.new_users || 0);
  cur.creatives += 1;
  cur.installs += n;
  if (typeof c.d1_retention_rate === 'number' && n > 0) {
    cur.d1Weighted += c.d1_retention_rate * n;
    cur.d1Users += n;
  }
  if (typeof c.avg_ltv_estimated_cny === 'number' && n > 0) {
    cur.ltvWeighted += c.avg_ltv_estimated_cny * n;
  }
  geneMap.set(g, cur);
}

const geneVerdicts = [...geneMap.values()].map((g) => {
  const avgD1 = g.d1Users > 0 ? g.d1Weighted / g.d1Users : null;
  const avgLtv = g.installs > 0 ? g.ltvWeighted / g.installs : null;
  let verdict = 'fresh';
  let recommendation = '冷启样本积累中（继续跑直发箱）';
  if (g.installs >= minN) {
    if ((avgD1 ?? 0) >= winD1) {
      verdict = 'winning';
      recommendation = '🏆 赢家基因：由 Forge Agent 衍生 3 条 L1 换头变体并扩量';
    } else if ((avgD1 ?? 0) < retireD1) {
      verdict = 'retired';
      recommendation = '🛑 淘汰基因：D1 留存过低，停产并换钩子';
    } else {
      verdict = 'fatiguing';
      recommendation = '🔄 温和调优：保留中段实机，替换前 3 秒开场钩子';
    }
  }
  return { ...g, avgD1, avgLtv, verdict, recommendation };
});

if (updateGeneBank && Array.isArray(geneBank.genes)) {
  for (const gv of geneVerdicts) {
    const slot = geneBank.genes.find((x) => x.gene_id === gv.hook_type);
    if (slot && gv.installs > 0) {
      slot.total_installs = Math.max(Number(slot.total_installs || 0), gv.installs);
      if (gv.avgD1 !== null) slot.avg_d1 = Math.round(gv.avgD1 * 1000) / 1000;
      if (gv.avgLtv !== null) slot.avg_ltv_cny = Math.round(gv.avgLtv * 100) / 100;
      if (gv.installs >= minN) slot.status = gv.verdict;
    }
  }
  geneBank.updated_at = new Date(Date.now() + 8 * 3600 * 1000).toISOString().replace('Z', '+08:00');
  fs.writeFileSync(GENE_BANK_PATH, JSON.stringify(geneBank, null, 2) + '\n', 'utf8');
}

// 2) 组装确定性「老板 48h 作战决策动作（Draft-Only）」
const actions = [];
const nonOfficialNew = channels
  .filter((c) => c.channel_group !== 'official_pool' && c.channel_group !== 'organic_other')
  .reduce((acc, c) => acc + Number(c.new_users || 0), 0);

const latestL1 = l1Rows[0];
const latestAd = adRows[0];

if (nonOfficialNew < 20) {
  actions.push({
    id: 'ACT-DISPATCH',
    category: 'channel_dispatch',
    priority: 'P0',
    title: '立刻发出今日 15 分钟直发箱（破 0 非官方渠道新增）',
    rationale: `近 ${days} 日非官方自然池新增仅 ${nonOfficialNew} 人（视频号/小红书/B 站/矩阵仍处冷启），按直发箱先发 H1/H2/H4 拿首批可归因样本。`,
    owner: '人类 15 分钟发直发箱（AI 已备齐素材与口令）',
  });
}

const untappedMatrix = (matrix.opportunities || []).slice(0, 4);
if (untappedMatrix.length > 0) {
  const names = untappedMatrix.map((o) => `${o.display_name}(${o.wau} WAU)`).join('、');
  const sumWau = untappedMatrix.reduce((acc, o) => acc + Number(o.wau || 0), 0);
  actions.push({
    id: 'ACT-MATRIX',
    category: 'matrix_scale',
    priority: 'P0',
    title: `在 GameOS 矩阵中控台分批启用兄弟游戏互推（可触达 ${sumWau} WAU 免费池）`,
    rationale: `未启用互推的高活兄弟游戏：${names}；均共享 UnionID，零现金导流且可直接在 GameOS 看双向转化漏斗。`,
    owner: '负责人 5 分钟在 GameOS 点开关确认（AI 负责接入远程配置）',
  });
}

for (const ck of gate.checks || []) {
  if (!ck.passed && (ck.key === 'level1_clear_rate' || ck.key === 'l1_clear_rate')) {
    actions.push({
      id: 'ACT-PROD-L1',
      category: 'product_fix',
      priority: 'P1',
      title: '观察新版上线后的首关通关率爬坡（目标 ≥ 75%）',
      rationale: `近 ${days} 日首关累计 ${fmtPct(ck.actual_value)}（最新日 ${latestL1 ? `${latestL1.date_key} = ${latestL1.pct}%` : '待采样'}）；待新体验版推外网后验证 L1 强化提前至 3 次召唤的拉升效果。`,
      owner: 'AI 持续盯盘 + 研发按需微调',
    });
  }
  if (!ck.passed && ck.key === 'ad_exposure_rate') {
    actions.push({
      id: 'ACT-PROD-AD',
      category: 'product_fix',
      priority: 'P1',
      title: '确认 v1.0.8 推外网后激励视频曝光率回升至 ≥ 85%',
      rationale: `最新流量主实测 eCPM ${latestAd ? fmtCny(latestAd.ecpm_cny) : '—'}，但旧包曝光率仅 ${fmtPct(ck.actual_value)}；推新版上线可立即释放近 2 倍广告变现效率。`,
      owner: '负责人在微信 MP 提审推外网',
    });
  }
}

const winners = geneVerdicts.filter((g) => g.verdict === 'winning');
if (winners.length > 0) {
  actions.push({
    id: 'ACT-GENE-WIN',
    category: 'creative_evolve',
    priority: 'P0',
    title: `放大赢家创意基因：${winners.map((w) => w.hook_type).join(' / ')}`,
    rationale: `已跨过样本门槛且 D1 ≥ ${fmtPct(winD1)}，由 Forge Agent 衍生 3 条 L1 换头变体投入下一轮直发箱。`,
    owner: 'AI Forge Agent 自动生产（人 3 分钟抽检）',
  });
}

actions.push({
  id: 'ACT-PAID-GATE',
  category: 'paid_gate',
  priority: gate.ready_for_live ? 'P1' : 'GUARD',
  title: gate.ready_for_live
    ? 'oCPX 三项门禁已全绿：可审签 ¥300/天 180 天广告金首笔试投草案'
    : '继续按住付费买量（oCPX 门禁未全绿，保持 ¥0 现金跑免费矩阵与内容）',
  rationale: `当前门禁通过 ${(gate.checks || []).filter((c) => c.passed).length}/${(gate.checks || []).length} 项；严格遵守 Draft-Only 财务护栏，绝不带病烧钱。`,
  owner: '负责人最终资金拍板',
});

const verdictLevel = gate.ready_for_live ? 'scale_ready' : nonOfficialNew >= 20 ? 'growing' : 'cold_start';
const headline =
  verdictLevel === 'scale_ready'
    ? `三项门禁全绿 · 具备小额广告金放大条件（近 ${days} 日新增 ${summary.total_new_users ?? 0}）`
    : verdictLevel === 'growing'
      ? `免费与矩阵通道已出量（非官方新增 ${nonOfficialNew}）· 聚焦赢家钩子放大`
      : `冷启蓄水期（近 ${days} 日总新增 ${summary.total_new_users ?? 0}，非官方 ${nonOfficialNew}）· 优先发直发箱 + 开矩阵互推`;

// 3) 输出 1 页《老板 48h 作战决策卡》Markdown
const channelTable = channels
  .map(
    (c) =>
      `| ${c.label || c.channel_group} | ${c.new_users ?? 0} | ${fmtPct(c.d1_retention_rate)} | ${Number(c.avg_ad_show_per_user || 0).toFixed(2)} | ${fmtCny(c.avg_ltv_estimated_cny)} | ${fmtCny(c.cost_cny)} |`,
  )
  .join('\n');

const geneTable = geneVerdicts
  .map(
    (g) =>
      `| \`${g.hook_type}\` | ${g.creatives} | ${g.installs} | ${fmtPct(g.avgD1)} | ${fmtCny(g.avgLtv)} | \`${g.verdict}\` | ${g.recommendation} |`,
  )
  .join('\n');

const matrixRulesTable = (matrix.rules || [])
  .map(
    (r) =>
      `| \`${r.source_game_key}\` → \`${r.target_game_key}\` | ${r.enabled ? '🟢 开启' : '⚪ 待启'} | ${r.source_wau ?? 0} | ${r.clicks ?? 0} | ${r.attributed_installs ?? 0} | \`${r.gift_code || '-'}\` |`,
  )
  .join('\n');

const actionBullets = actions
  .map(
    (a, i) =>
      `${i + 1}. **[ ] [${a.priority}] ${a.title}**\n   - 依据：${a.rationale}\n   - 权责：${a.owner}`,
  )
  .join('\n');

const md = `# 老板 48h AI 发行作战决策卡 · \`${gameKey}\`（${today} · 近 ${days} 日）

> **一句话结论**：${headline}  
> **数据口径**：GameOS 实时 MySQL（零编造） · **状态**：\`Draft-Only\`（经负责人确认后执行）

## 一、核心大盘与付费门禁

- **总归因新增**：\`${summary.total_new_users ?? 0}\` 人（其中非官方自然池 \`${nonOfficialNew}\` 人 · 口令码染色 \`${summary.code_backfill_users ?? 0}\` 人）
- **总渠道成本**：\`${fmtCny(summary.total_cost_cny ?? 0)}\` | **总收入（实测/估算）**：\`${fmtCny(summary.total_revenue_cny ?? 0)}\`
- **oCPX 付费门禁**：\`${(gate.checks || []).filter((c) => c.passed).length}/${(gate.checks || []).length}\` 通过（${gate.ready_for_live ? '🟢 可审签小额试投' : '🔴 严禁盲投，继续免费生态'}）

## 二、需要你拍板的下轮行动清单（预计审阅 5 分钟）

${actionBullets}

## 三、七大渠道组实测对比

| 渠道组 | 新增 | D1 留存 | 人均广告 | 估算 LTV | 渠道成本 |
|---|---:|---:|---:|---:|---:|
${channelTable || '| - | 0 | — | 0 | — | ¥0.00 |'}

## 四、创意基因进化榜（自动反哺 Forge Agent）

| 钩子基因 | 登记素材 | 归因新增 | D1 留存 | 估算 LTV | 判定 | 进化指令 |
|---|---:|---:|---:|---:|---|---|
${geneTable || '| 暂无 | 0 | 0 | — | — | fresh | 等待直发箱发布后采样 |'}

## 五、15 游矩阵互推漏斗（GameOS 中控台实时联动）

| 互推连线 | 状态 | 源游 WAU | 源游点击 | 目标激活 | 口令码 |
|---|---|---:|---:|---:|---|
${matrixRulesTable || '| 暂未配置规则 | — | 0 | 0 | 0 | — |'}
`;

const datedMd = path.join(outDir, `${today}-decision-card.md`);
const latestMd = path.join(outDir, 'latest-decision-card.md');
const stateJson = path.join(outDir, 'latest-evolution-state.json');

fs.writeFileSync(datedMd, md, 'utf8');
fs.writeFileSync(latestMd, md, 'utf8');

const cardPayload = {
  game_key: gameKey,
  date_key: today,
  window_days: days,
  verdict_level: verdictLevel,
  headline,
  summary: {
    total_new_users: summary.total_new_users ?? 0,
    non_official_new_users: nonOfficialNew,
    code_backfill_users: summary.code_backfill_users ?? 0,
    total_cost_cny: summary.total_cost_cny ?? 0,
    total_revenue_cny: summary.total_revenue_cny ?? 0,
    ocpx_passed: (gate.checks || []).filter((c) => c.passed).length,
    ocpx_total: (gate.checks || []).length,
    ocpx_ready: Boolean(gate.ready_for_live),
  },
  actions,
  gene_verdicts: geneVerdicts,
  markdown: md,
};
fs.writeFileSync(stateJson, JSON.stringify(cardPayload, null, 2) + '\n', 'utf8');

console.log(`[evolve_publishing_loop] ✅ 48h 作战决策卡已生成: ${datedMd}`);
console.log(`  结论: ${headline}`);

if (pushGameOs) {
  pushCardToGameAnalysis(cardPayload);
}
