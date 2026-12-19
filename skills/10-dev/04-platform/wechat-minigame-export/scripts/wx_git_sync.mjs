// Only the repository owner's local Git config can enable automatic writes.
// The caller reviews and stages the release paths before building. Never git add -A.
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, readFileSync, realpathSync } from 'node:fs';
import path from 'node:path';

const setting = 'gameStudio.wxReleaseOrigin';
const refuse = reason => { throw new Error('[wx-git] ' + reason); };
function git(root, ...args) {
  return execFileSync('git', args, {
    cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'],
    maxBuffer: 32 * 1024 * 1024, env: { ...process.env, GIT_TERMINAL_PROMPT: '0' },
  }).trimEnd();
}
function names(root, ...args) {
  return git(root, ...args, '-z').split('\0').filter(Boolean);
}
function binding(dir) {
  const result = spawnSync('git', ['config', '--local', '--get', setting], { cwd: dir, encoding: 'utf8' });
  if (result.status === 1) return null;
  if (result.status !== 0) {
    if (!existsSync(path.join(dir, '.git')) && result.status === 128) return null;
    refuse('无法读取本地 Git 配置。');
  }
  const root = realpathSync(git(dir, 'rev-parse', '--show-toplevel'));
  const url = result.stdout.trim();
  if (!url || git(root, 'remote', 'get-url', '--push', '--all', 'origin') !== url ||
      git(root, 'remote', 'get-url', 'origin') !== url) refuse('origin 与本机授权目标不一致。');
  const branch = git(root, 'branch', '--show-current');
  const gitDir = name => realpathSync(path.resolve(root, git(root, 'rev-parse', name)));
  if (!['main', 'master'].includes(branch) || gitDir('--git-dir') !== gitDir('--git-common-dir'))
    refuse('仅在主工作区主干同步。独立分支须由负责人确认合入，不能自动合并。');
  return { root, branch, url };
}

function checkScope(root, generated = new Set()) {
  const dirty = names(root, 'diff', '--name-only', '--no-renames').filter(f => !generated.has(f));
  const untracked = names(root, 'ls-files', '--others', '--exclude-standard')
    .filter(f => !f.startsWith('docs/'));
  const pending = dirty.concat(untracked);
  if (pending.length) refuse('先核对并按路径暂存本版改动，未纳入的文件有 ' + pending.slice(0, 6).join(', '));
  const staged = names(root, 'diff', '--cached', '--no-renames', '--name-only', '--diff-filter=ACMRT');
  const unsafe = staged.find(f => /(^|\/)(\.env(?:\..*)?|\.ssh|node_modules|Library|Temp|Logs|Builds?|tmp|wechat-minigame|douyin-minigame|project\.private\.config\.json)(\/|$)|\.(key|pem|p12|keystore|log)$/i.test(f));
  if (unsafe) refuse('暂存区含私有文件或构建产物 ' + unsafe);
}

function generatedFiles(root, engineRoot) {
  const paths = ['package.json', path.relative(root, path.join(engineRoot, 'ProjectSettings/ProjectSettings.asset'))];
  const config = path.join(engineRoot, 'loading-cover.json');
  if (existsSync(config)) {
    const { outputs = {} } = JSON.parse(readFileSync(config, 'utf8'));
    for (const key of ['unityCover', 'unityBarFill', 'unityBarHead', 'wechatCover']) {
      const file = outputs[key];
      if (typeof file === 'string' && /\.(png|jpe?g|webp)$/i.test(file))
        paths.push(path.relative(root, path.resolve(engineRoot, file)));
    }
  }
  const tracked = new Set(names(root, 'ls-files', '--cached'));
  return new Set(paths.filter(f => tracked.has(f)));
}

function verify({ root, branch }, expected) {
  const ref = 'refs/heads/' + branch;
  const remote = git(root, 'ls-remote', '--exit-code', '--heads', 'origin', ref).split(/\s+/)[0];
  if (remote !== expected || git(root, 'rev-parse', 'HEAD') !== expected)
    refuse('本机与远端提交不一致，不能报同步成功。');
  console.log('[wx-git] origin/' + branch + ' = ' + remote);
  return remote;
}

// Direct upload of an existing export may verify a commit but must not create one.
export function verifyWxUpload(dir) {
  const repo = binding(dir);
  if (!repo) return;
  checkScope(repo.root);
  if (names(repo.root, 'diff', '--cached', '--name-only').length)
    refuse('上传前仍有未提交内容，请先同步对应版本。');
  return verify(repo, git(repo.root, 'rev-parse', 'HEAD'));
}

export function prepareWxSync(repoRoot, engineRoot, args, platforms) {
  if (!platforms.includes('wx') || args.dryRunGuard) return;
  if (process.env.WX_GIT_LOCAL_ONLY === '1') {
    if (!args.exportOnly || !args.skipCdn) refuse('仅本地验证须同时指定 --export-only --skip-cdn。');
    console.log('[wx-git] 仅本地导出，未推送。');
    return;
  }
  const repo = binding(repoRoot);
  if (!repo) {
    console.warn('[wx-git] 未配置本机推送目标，须单独核对本版 Git 同步状态。');
    return;
  }
  const { root, branch, url } = repo;
  if (root !== realpathSync(repoRoot)) refuse('发版目录必须是 Git 仓库根目录。');
  if (args.skipExport) return () => verifyWxUpload(root);
  checkScope(root);
  const head = git(root, 'rev-parse', 'HEAD');
  const tree = git(root, 'write-tree');
  const generated = generatedFiles(root, engineRoot);
  // Only a version edit is automatic. An unrelated package or project settings
  // edit made during the export must be reviewed before it can leave the machine.
  const manifests = [...generated].filter(f => !/\.(png|jpe?g|webp)$/i.test(f));
  const snapshots = manifests.map(f => [f, readFileSync(path.join(root, f), 'utf8')]);
  return version => {
    const now = binding(root);
    if (now?.url !== url || now.branch !== branch || git(root, 'rev-parse', 'HEAD') !== head ||
        git(root, 'write-tree') !== tree) refuse('构建期间分支、提交或暂存区有变化，暂停同步。');
    checkScope(root, generated);
    for (const [file, before] of snapshots) {
      const pattern = file === 'package.json' ? /^(\s*"version"\s*:\s*")[^"]*(")/m : /^(\s*bundleVersion:\s*).*$/m;
      const expected = before.replace(pattern, (_, prefix) => prefix + version + (file === 'package.json' ? '"' : ''));
      if (readFileSync(path.join(root, file), 'utf8') !== expected)
        refuse('构建期间版本文件存在额外改动 ' + file);
    }
    const updates = names(root, 'diff', '--name-only', '--diff-filter=M').filter(f => generated.has(f));
    if (updates.length) git(root, '--literal-pathspecs', 'add', '-u', '--', ...updates);
    checkScope(root);
    if (names(root, 'diff', '--cached', '--name-only').length)
      git(root, 'commit', '-m', 'chore(wx): sync release v' + version);
    const sha = git(root, 'rev-parse', 'HEAD');
    // Normal fast-forward push only. A concurrent remote change must never be overwritten.
    try {
      git(root, 'push', '--no-follow-tags', 'origin', sha + ':refs/heads/' + branch);
    } catch {
      refuse('git push 失败，本地提交 ' + sha + ' 已保留。请核对远端进度和权限，勿强推或重新升版。');
    }
    return verify(repo, sha);
  };
}
