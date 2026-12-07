#!/usr/bin/env node
/**
 * 兼容入口：直接转发至统一多端发版引擎 `release_minigame.mjs`（未传 --platform 时默认 wx）。
 * 所有已有 `--project / --ver / --desc / --require-greenlight / --preview / --dry-run-guard` 参数 100% 透传。
 */
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const unified = path.join(__dirname, 'release_minigame.mjs');
const argv = process.argv.slice(2);
const hasPlatform = argv.includes('--platform');
const finalArgs = hasPlatform ? [unified, ...argv] : [unified, '--platform', 'wx', ...argv];
const r = spawnSync(process.execPath, finalArgs, { stdio: 'inherit' });
process.exit(r.status ?? 1);
