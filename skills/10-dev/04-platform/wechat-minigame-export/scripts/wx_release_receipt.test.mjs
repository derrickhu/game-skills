import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { releaseTarget, kitDataUrl, syncTrial } from './wx_release_receipt.mjs';

const target = { gameKey: 'example', appId: 'wx-example' };
const endpoint = 'https://example.invalid/api/manage/releases/report';
const payload = {
  app_id: target.appId, platform: 'wechat', version: '1.0.10', description: 'test',
  cdn_data_url: 'https://cdn.invalid/abc.data.bin.br', package_size_kb: 321, git_commit: 'abc1234',
};
const row = { ...payload, game_key: target.gameKey, id: 42, stage: 'trial_uploaded' };
const old = { ...row, id: 2, version: '1.0.9' };
const game = { game_key: target.gameKey, wechat_app_id: target.appId };

function mock(releases, onPost, overrides = {}) {
  const calls = [];
  async function request(url, options) {
    const method = options.method || 'GET';
    calls.push(method);
    assert.equal(options.redirect, 'error');
    if (method === 'GET') {
      assert.equal(String(url), endpoint.replace('report', 'example?platform=wechat'));
      return Response.json({ ok: true, platform: 'wechat', game, releases, ...overrides });
    }
    assert.equal(String(url), endpoint);
    assert.deepEqual(JSON.parse(options.body), payload);
    return onPost(releases);
  }
  return { calls, run: () => syncTrial(target, endpoint, 'test', JSON.stringify(payload), request) };
}

test('one registration and readback, then no write on repeat', async () => {
  const m = mock([old], rows => {
    rows.unshift(row);
    return Response.json({ ok: true, release: row });
  });
  assert.equal((await m.run()).id, row.id);
  assert.equal((await m.run()).id, row.id);
  assert.deepEqual(m.calls, ['GET', 'POST', 'GET', 'GET']);
});

test('ambiguous timeout reads back without reposting', async () => {
  const m = mock([old], rows => { rows.unshift(row); throw new Error('timeout'); });
  assert.equal((await m.run()).id, row.id);
  assert.deepEqual(m.calls, ['GET', 'POST', 'GET']);
});

test('successful HTTP response with stale list does not confirm registration', async () => {
  const m = mock([old], () => Response.json({ ok: true, release: row }));
  await assert.rejects(m.run(), /未确认/);
  assert.deepEqual(m.calls, ['GET', 'POST', 'GET']);
});

test('never overwrite mismatched, newer, duplicate, or conflicted records', async () => {
  for (const rows of [[{ ...row, git_commit: 'fffffff' }], [{ ...row, version: '1.0.11' }],
    [row, row], [{ ...row, wx_build_conflict: true }]]) {
    const m = mock(rows);
    await assert.rejects(m.run(), /不一致/);
    assert.deepEqual(m.calls, ['GET']);
  }
  const wrongApp = mock([], null, { game: { ...game, wechat_app_id: 'other' } });
  await assert.rejects(wrongApp.run(), /不匹配/);
  assert.deepEqual(wrongApp.calls, ['GET']);
});

test('a matching record already under review stays untouched', async () => {
  const m = mock([{ ...row, stage: 'audit_submitted' }]);
  assert.equal((await m.run()).stage, 'audit_submitted');
  assert.deepEqual(m.calls, ['GET']);
});

test('project opt-in, app binding and WXGameKit file name', t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'wx-release-test-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  assert.equal(releaseTarget(root, target.appId), null);
  fs.writeFileSync(path.join(root, 'wechat-release.json'), JSON.stringify(target));
  assert.deepEqual(releaseTarget(root, target.appId), target);
  assert.throws(() => releaseTarget(root, 'other'), /不匹配/);
  fs.mkdirSync(path.join(root, 'wx-game-kit'));
  const data = { fileMD5: 'abc', isCompressed: true };
  for (const sub of [false, true]) {
    data.loadFromSubpackage = sub;
    fs.writeFileSync(path.join(root, 'wx-game-kit', 'config.json'), JSON.stringify({
      network: { dataFileCDN: 'https://cdn.invalid/' }, launch: { data },
    }));
    assert.equal(kitDataUrl(root), sub ? '' : payload.cdn_data_url);
  }
});
