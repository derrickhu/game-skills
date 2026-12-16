# 工作室公司主体档案与本地 Studio Vault 查阅协议（脱敏公开真源）

本文件为 `game-skills` 全域 Skill（研发、运营、发行、合规备案、软著、微信认证）提供**统一、脱敏的公司主体公开信息与本地账号库查阅约定**。

> [!CAUTION]
> **密钥零入库铁律**：本仓库及所有游戏 Git 仓库**严禁**写入任何登录密码、`AppSecret`、`SecretKey`、AI `API Key`、身份证号、银行卡口令、社保密码或 Cookie/Token。以上全部敏感凭据统一存放在本机隔离的 **Studio Vault 本地 SQLite 库**（`~/.config/luckygua-studio-vault/vault.db`，目录 `0700`、文件 `0600`）。

---

## 一、公司公开主体信息（工商登记与备案通用口径）

| 字段 | 标准口径（脱敏公开项） |
|---|---|
| **企业全称** | 深圳幸运呱科技有限公司 |
| **英文名称** | Shenzhen Luckygua Technology Co., Ltd. |
| **统一社会信用代码（税号）** | `91440300MAK8WUD0XB` |
| **机构类型** | 企业 → 企业法人 |
| **注册地址** | 深圳市宝安区西乡街道劳动社区前海科兴科学园7号楼820 |
| **邮政编码** | `518102` |
| **开户银行** | 中国光大银行股份有限公司深圳前海湾支行（对公账号在本地 Vault 查阅） |
| **法定代表人** | 徐爱萍 |
| **微信认证 / 备案首选联系人** | 徐艳（微信认证主体验证方式优先选 **`电子营业执照`**） |
| **备案 / 业务常用邮箱** | 小程序备案联系人邮箱 `3569139382@qq.com` · 法人备案邮箱 `pansy_xy@126.com` · 注册邮箱 `364629673@qq.com` · Apple 邮箱 `rosaligxu@gmail.com` |
| **统一 CloudBase CDN 根域** | `https://726f-rosa-env-d7grf78r5dbd37323-1414200063.tcb.qcloud.la` |
| **统一 CloudBase 云托管域** | `https://rosa-env-d7grf78r5dbd37323.service.tcloudbase.com` |
| **本机资质证件目录约定** | `~/Documents/幸运呱/公司资质/证件/`（含营业执照副本与授权联系人证件） |

---

## 二、工作室小游戏矩阵公开标识（AppID / 原始 ID / 工程映射）

| 小游戏名 | `gameKey` | 本地工程 | 微信原始 ID | 微信 `AppID` | 抖音 `AppID` | TapTap / 快手 `AppID` |
|---|---|---|---|---|---|---|
| 灵宠消消塔 | `petTower` | `xiaochu2` | `gh_8250ac79325d` | `wx53b03390106eff65` | `tt64d6126bfab7cc5502` | `tapmca67ygmmvlggie` / `ks715509394616067233` |
| 宋江别慌张 | `biehuang` | `code_2` | `gh_8083af22f2dc` | `wxde332003e4d0ef23` | — | — |
| 花花妙屋 | `huahua` | `game2D_huahua` | `gh_13c6f1f6036f` | `wx67b4d58810df8bba` | `ttdcecaa51428b884502` | `ks684828619946232724` |
| 别捞水果 | `hotpot` | `hot-pot` | `gh_497e747c4409` | `wxe56f9e1228fd4b5b` | — | — |
| 无尽纹章 | `wujin_wenzhang` | `srpg-rosa` | `gh_2dbb1bc76a7f` | `wx66bc130bc0543621` | `tt0dfa7b479384039202` | — |
| 彩珠五连 | `caizhu` | `caizhu-rosa` | `gh_4c5d655f67e8` | `wx19255301c4f7232e` | `tte87b9ec6760d1aa402` | — |
| 扫荡菜场 | `jiancai` | `jiancai-rosa` | `gh_189b815a6a19` | `wx41ac821080ff87f9` | `tt6fa7191af1dbdcc202` | — |
| 村口大战外星人 | `cunkou` | `code_3` | `gh_8452aecadf17` | `wx4afec790790030e8` | `tt5b402dfdc53db6ff07` | — |
| 墨字防线 | `blackrosa` | `black-rosa` | `gh_dcdfbd1c2f69` | `wxad27f529c95e582c` | — | — |
| 翻盘女王 | `duanju` | `game2D_duanju` | `gh_e4ade05d4ef7` | `wx0a212a8e12191122` | — | — |
| 无限列车守则 | `train` | — | `gh_da652fb07f8a` | `wx2d10f756ca7074ea` | — | — |
| 刷宝大侠 | `mohuo` | `code_4` | `gh_e3b08a1ea03b` | `wx4a84339b407db603` | — | — |
| 末日囤货狂 | `mori` | `mori-rosa` | `gh_e23fa38560ed` | `wx06d4ac75bc87dec2` | — | — |
| 一裙又一裙 | `cat` | `game2D_cat` | `gh_af8d9ff9d9fd` | `wxd7e8bab5c9f43673` | — | — |
| 营救宋江 | `songjiang_rescue` | — | `gh_7c312523e111` | `wxe1acde0de051578b` | — | — |
| 奶油捏捏消 | `cream` | — | `gh_05bdaf834c71` | `wxea7d98de649f5f58` | — | — |
| 小孩宝 | `xiaohaibao` | — | — | `wx7a8deed6885553a7` | — | — |
| 储备账号 #1 / #2 | — | — | — | `wxd46805667e880a5e` / `wxd2971652f7d2f1ea` | — | — |

---

## 三、本地 Studio Vault 站点与安全查询协议

全工作室开发账号、密码、AppSecret、云账号与 AI 许可统一由独立本地站点 **`studio-vault`** 管理（代码位于工作区同级 `studio-vault/`，数据库位于 `~/.config/luckygua-studio-vault/vault.db`）：

- **本机 Web 管理面板（仅监听 `127.0.0.1`）**：`http://127.0.0.1:4399`
- **Skills / Agent 脱敏只读查询（推荐优先使用，绝不打印密码/密钥）**：
  ```bash
  # 查看公司公开档案与库统计
  python3 "$STUDIO_VAULT_ROOT/vault_cli.py" summary
  python3 "$STUDIO_VAULT_ROOT/vault_cli.py" company

  # 按游戏名 / gameKey / AppID 查询公开标识与备案状态
  python3 "$STUDIO_VAULT_ROOT/vault_cli.py" game 刷宝大侠
  ```
- **HTTP 脱敏只读接口**：`GET http://127.0.0.1:4399/api/public/company` 与 `GET http://127.0.0.1:4399/api/public/games`。
- **敏感凭据使用原则**：仅当用户在明确授权的本机操作流程（如配置本机 `.env`、填报官方备案/微信认证表单）中要求读取对应密钥或证件时，方可在本机按需查阅 `~/.config/luckygua-studio-vault/vault.db`，且**严禁回写进任何 Git 仓库或公开文档**。
