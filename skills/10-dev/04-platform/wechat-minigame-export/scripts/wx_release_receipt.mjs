// Opt-in verification of the existing studio ledger. No DevTools or audit calls.
import fs from 'node:fs';
import path from 'node:path';

export function releaseTarget(root, appid) {
  const file = path.join(root, 'wechat-release.json');
  if (!fs.existsSync(file)) return null;
  const target = JSON.parse(fs.readFileSync(file, 'utf8'));
  if (target.appId !== appid || typeof target.gameKey !== 'string' || !/^[a-zA-Z0-9_-]+$/.test(target.gameKey)) {
    throw new Error('微信导出 AppID 或游戏标识与 wechat-release.json 不匹配');
  }
  return target;
}

export function kitDataUrl(projectDir) {
  const config = path.join(projectDir, 'wx-game-kit', 'config.json');
  if (!fs.existsSync(config)) return '';
  const kit = JSON.parse(fs.readFileSync(config, 'utf8'));
  const data = kit.launch?.data;
  const base = kit.network?.dataFileCDN;
  if (data?.loadFromSubpackage || !base || !data?.fileMD5) return '';
  const name = data.fileMD5 + '.data.bin' + (data.isCompressed ? '.br' : '');
  return [base.replace(/\/+$/, ''), data.subPrefix, name].filter(Boolean).join('/');
}

export async function syncTrial({ gameKey, appId }, endpoint, auth, body, request = fetch) {
  const data = JSON.parse(body);
  if (data.app_id !== appId || data.platform !== 'wechat' || !/^\d+\.\d+\.\d+$/.test(data.version)) {
    throw new Error('待登记版本与微信项目不匹配');
  }
  const detail = new URL('./' + gameKey + '?platform=wechat', endpoint);
  if (detail.protocol !== 'https:') throw new Error('版本中心需要 HTTPS');
  const headers = { Authorization: auth, 'Content-Type': 'application/json' };
  const options = () => ({ headers, redirect: 'error', signal: AbortSignal.timeout(15000) });
  async function latest() {
    const response = await request(detail, options());
    if (!response.ok) throw new Error('版本列表读取失败 HTTP ' + response.status);
    const list = await response.json();
    if (!list.ok || list.platform !== 'wechat' || list.game?.game_key !== gameKey ||
        list.game.wechat_app_id !== appId || !Array.isArray(list.releases)) {
      throw new Error('版本列表与当前微信项目不匹配');
    }
    const matches = list.releases.filter(r => r.version === data.version);
    const top = list.releases[0];
    if (!matches.length && (!top || data.version.localeCompare(top.version, 'en', { numeric: true }) > 0)) return null;
    if (matches.length !== 1 || matches[0] !== top || top.game_key !== gameKey || top.platform !== 'wechat' ||
        top.wx_build_conflict || top.description !== data.description.trim().slice(0, 500) ||
        top.cdn_data_url !== data.cdn_data_url || top.package_size_kb !== data.package_size_kb ||
        top.git_commit !== data.git_commit) {
      throw new Error('最新记录与上传包不一致，请核对已有版本，禁止覆盖或重复上报');
    }
    return top;
  }

  // A second write with the same version can lock the original QA record.
  const existing = await latest();
  if (existing) return existing;
  let result;
  try {
    const res = await request(endpoint, { ...options(), method: 'POST', body });
    if (res.ok) result = await res.json();
  } catch {
    // A timed-out POST may already have succeeded. Only read back, never retry the write.
  }
  const record = await latest();
  if (!record || (result && (!result.ok || result.release?.id !== record.id))) {
    throw new Error('未确认本次版本登记回执');
  }
  return record;
}
