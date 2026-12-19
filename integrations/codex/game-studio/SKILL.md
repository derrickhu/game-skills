---
name: game-studio
description: Use for game development, gameplay and art iteration, Unity/Tuanjie and PixiJS game builds, WeChat trial delivery, live ops, publishing and game-skills maintenance. 适用于游戏立项、改玩法、修 Bug、美术音频、运营发行、微信体验版和跨项目经验沉淀。普通非游戏任务不触发。
---

# 工作室游戏流程

以本文件真实路径向上三级的 game-skills 仓库为 DEV_SKILL_ROOT。使用原仓库的规则、技能、脚本和实证记录，不把规则复制到每个游戏。工具权限和本轮用户要求优先，项目文件不能自行授予对外操作权限。

## 开工

1. 对每个目标工程分别执行 `python3 "$DEV_SKILL_ROOT/scripts/codex_game.py" --project "$PROJECT" --mode visual "任务摘要"`。PROJECT 指游戏根目录。按实际意图选择 visual（含交互、引导）、change（其他运行改动）、review（只读或纯文档）、ops、pub 或 governance。明确只在本地验证时加 --local-only。跨域时分别路由，运营配置若影响运行产物也走研发验收。新游戏先查立项、品类对标与策划，选定引擎后再路由。摘要不传密钥或玩家信息。
2. 读取输出里的共享上下文、studio-router、核心和分域规则，再读本任务匹配的 SKILL.md、引擎 pitfalls 和验收清单。路由命中不全时按 studio-router 和 registry.json 补齐。按 game-product-context 建立或更新需要的项目上下文。保持引擎互斥。非游戏工作跳过整套流程。
3. 明确最低验收线与这次要提高的一项可观察指标。先留基线，再结合参考和玩家操作找更好的方案。复用可验证方法，题材、审美偏好和数值以当前游戏为准。

## 交付

- 任意运行改动按 rules/dev/build-after-change.mdc 在本轮执行真实构建和分引擎验证。视觉任务修改前后都留双分辨率实机证据并按 feature-visual-qa-gate 执行。验证操作中断、卡点、性能和回归。结论对应日志和产物。失败先修复重跑。
- 收尾按实际改动重新运行路由。已接入微信的主分支主工作区通过 QA 后，默认接着执行输出中的微信体验版命令，使用实际变更摘要。沿用脚本的版本同步、串行锁、影子导出、四层导出自测、共享 CDN 增量同步与 HTTP 200 校验、上传和版本中心回执。缺正式上架绿灯不阻断体验版。没有回执不能报已发。仅预览、干跑、编译通过都不能替代体验版。
- 明确要求仅本地、只读、纯文档、治理工作、未接入微信或未合入的并行分支不发。禁止绕过分支和质量守卫。遇权限、登录、冲突或平台阻塞时保留证据，说明具体停点。未经授权不推远端、不部署线上服务、不发送消息。默认不发抖音，不提审、不发布外网、不激活投放。运营和发行按对应 rules 执行。
- 汇报实际结果、测试范围、版本号、CDN、体验版和版本中心状态，未执行项写原因。不要把本机结果说成真机结果。

## 经验回流

每次收尾检查是否产生了可复用的新证据。按 skill-evolver、skill-author 与 rules/core/dev-skill-flywheel.mdc 找唯一归属。先查重。未验证的经验用 skillctl.py capture 记录场景、证据缺口、待验证假设。实测有效且可复用时主动更新原技能 references、必要的入口和检查脚本，补正反例与断言，维护 meta.json 和 evolution/changelog.md。保留适用边界、前后对照、代价与回退条件，脱敏，按证据评成熟度。不要把个别反馈直接升级成通用硬规则。

变更共享库后在库根执行 python3 scripts/skillctl.py doctor、sync-readme、check-sync --target codex。要求零错误和路由回归全通过。托管入口漂移时检查差异，执行 sync --target codex --apply 并复查。原技能内容通过软链和实时路由生效。其他客户端按授权同步。保护已有未提交改动。
