import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, rmSync, writeFileSync, realpathSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { prepareWxSync, verifyWxUpload } from './wx_git_sync.mjs';

function fixture(t) {
  const base = realpathSync(mkdtempSync(path.join(tmpdir(), 'wx-source-')));
  t.after(() => rmSync(base, { recursive: true, force: true }));
  const root = path.join(base, 'game'), remote = path.join(base, 'repo.git');
  const git = (...args) => execFileSync('git', args, { cwd: root, encoding: 'utf8', stdio: 'pipe' }).trim();
  const write = (f, s) => writeFileSync(path.join(root, f), s);
  mkdirSync(root);
  git('init', '-q', '-b', 'main');
  git('init', '-q', '--bare', '-b', 'main', remote);
  git('config', 'user.name', 'QA');
  git('config', 'user.email', 'test@example.invalid');
  git('config', 'commit.gpgsign', 'false');
  git('remote', 'add', 'origin', remote);
  git('config', 'gameStudio.wxReleaseOrigin', remote);
  write('package.json', JSON.stringify({ version:'1.0.0', scripts:{ build:'node -e "process.exit(0)"' } }, null, 2));
  write('game.js', 'v1');
  git('add', 'game.js', 'package.json');
  git('commit', '-qm', 'baseline');
  git('push', 'origin', 'main');
  const head = () => git('rev-parse', 'HEAD');
  const remoteHead = () => git('ls-remote', 'origin', 'refs/heads/main').split(/\s+/)[0];
  const prepare = (args = {}, platforms = ['wx']) => prepareWxSync(root, root, args, platforms);
  return { base, root, git, write, head, remoteHead, prepare };
}

test('unified WeChat export actually commits version + reviewed paths and verifies the remote', t => {
  const { base, root, git, write, head, remoteHead } = fixture(t);
  write('game.js', 'v2');
  git('add', 'game.js');
  mkdirSync(path.join(root, 'docs'));
  write('docs/draft.md', 'pending review');
  const script = fileURLToPath(new URL('./release_wx.mjs', import.meta.url));
  const output = execFileSync(process.execPath, [script, '--project', root, '--export-only', '--skip-cdn', '--ver', '1.0.1'],
    { encoding:'utf8', cwd:root, env:{ ...process.env, HOME:base, WX_GIT_LOCAL_ONLY:'' } });
  assert.ok(output.includes('[wx-git] origin/main = ' + head()));
  assert.equal(remoteHead(), head());
  assert.equal(git('show', 'HEAD:game.js'), 'v2');
  assert.equal(JSON.parse(git('show', 'HEAD:package.json')).version, '1.0.1');
  assert.equal(git('status', '--porcelain'), '?? docs/');
  assert.equal(verifyWxUpload(root), head());
});

test('unreviewed changes, staged keys or changed index stop the handoff', t => {
  const { git, write, head, remoteHead, prepare } = fixture(t);
  const finish = prepare();
  write('game.js', 'v2');
  assert.throws(() => prepare(), /暂存/);
  git('add','game.js');
  assert.throws(() => finish('1.0.1'), /构建期间/);
  write('key.pem','not a key');
  git('add','key.pem');
  assert.throws(() => prepare(), /私有/);
  assert.equal(remoteHead(), head());
});

test('dry runs, non-WeChat, no local authorization and branch work do not publish', t => {
  const { git, prepare } = fixture(t);
  assert.equal(prepare({dryRunGuard:true}), undefined);
  assert.equal(prepare({},['dy']), undefined);
  git('switch','-c','task/example');
  assert.throws(() => prepare(), /主干/);
  git('config','gameStudio.wxReleaseOrigin','somewhere-else');
  assert.throws(() => prepare(), /目标/);
  git('config','--unset','gameStudio.wxReleaseOrigin');
  assert.equal(prepare(), undefined);
});

test('direct uploads cannot race ahead of Git and a divergent remote is never overwritten', t => {
  const { root, git, prepare, write, remoteHead, head } = fixture(t);
  const original = head();
  write('game.js', 'elsewhere');
  git('commit', '-qam', 'other');
  assert.throws(() => verifyWxUpload(root), /不一致/);
  const other = head();
  git('push','origin','main');
  git('switch','-c','master',original);
  git('branch','-m','main','backup');
  git('branch','-m','main');
  write('game.js', 'local');
  git('add', 'game.js');
  assert.throws(() => prepare()('1.0.0'), /git push/);
  assert.equal(remoteHead(), other);
  assert.notEqual(head(), other);
});

test('Unity tracked version and cover sync together, but an unrelated concurrent settings change is refused', t => {
  const { root, git, write, prepare, head, remoteHead } = fixture(t);
  mkdirSync(path.join(root, 'ProjectSettings'));
  const ps = 'ProjectSettings/ProjectSettings.asset';
  write(ps, 'PlayerSettings:\n  bundleVersion: 1.0.0\n');
  write('loading-cover.json', JSON.stringify({ outputs:{ unityCover:'cover.jpg' } }));
  write('cover.jpg','first');
  git('add',ps,'loading-cover.json','cover.jpg');
  git('commit','-qm','Unity project');
  const finish=prepare();
  write(ps,'PlayerSettings:\n  bundleVersion: 1.0.3\n');
  write('package.json',git('show','HEAD:package.json').replace('1.0.0','1.0.3'));
  write('cover.jpg','second');
  assert.equal(finish('1.0.3'),head());
  assert.equal(git('show','HEAD:cover.jpg'),'second');
  const another=prepare();
  write(ps,'PlayerSettings:\n  bundleVersion: 1.0.3\n  other: 1\n');
  assert.throws(() => another('1.0.3'), /额外改动/);
  assert.equal(remoteHead(),head());
});

test('explicit local test builds do not push, but cannot bypass checks for a real upload', t => {
  const { root, git, prepare, head, remoteHead }=fixture(t);
  const old=process.env.WX_GIT_LOCAL_ONLY;
  try {
    process.env.WX_GIT_LOCAL_ONLY='1';
    assert.throws(() => prepare(), /仅本地验证/);
    assert.equal(prepare({exportOnly:true,skipCdn:true}),undefined);
  } finally {
    if (old === undefined) delete process.env.WX_GIT_LOCAL_ONLY;
    else process.env.WX_GIT_LOCAL_ONLY=old;
  }
  assert.equal(prepare({skipExport:true})(),head());
  assert.equal(verifyWxUpload(root),remoteHead());
  assert.equal(git('status','--porcelain'),'');
});
