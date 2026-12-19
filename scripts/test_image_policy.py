"""Check image defaults offline without consuming image or Vertex quotas."""
from pathlib import Path
import unittest

import codex_game
import skillctl


class ImagePolicy(unittest.TestCase):
    def test_both_hosts_receive_image_rule(self):
        root = Path(__file__).resolve().parents[1]
        rule = "rules/dev/vertex-image-proxy.mdc"
        self.assertIn(rule, codex_game.plan(root, 'visual', True, '竖屏地图生图')['read'])
        body = (root / rule).read_text().split("---", 2)[-1].strip()
        agents = skillctl.render_antigravity_agents_md(skillctl.discover_rules())
        visible = agents.encode("utf-8")[:skillctl.ANTIGRAVITY_RULE_BYTE_LIMIT]
        self.assertIn(body.encode("utf-8"), visible)
        for term in ("Codex", "Antigravity", "内置生图模型", "额度耗尽", "不预先运行", "安全拒绝"):
            self.assertIn(term, body)

    def test_stale_priority(self):
        def rejected(line):
            return any(pattern.search(line) for pattern, _ in skillctl.DRIFT_RULES)
        for line in ("生图（Vertex AI 优先）", "Codex 生图优先用 Vertex",
                     "Antigravity 生图时，优先走 Vertex", "所有项目要生图、生音乐时，优先用本技能"):
            self.assertTrue(rejected(line), line)
        for line in ("Codex 和 Antigravity 生图默认内置 GenerateImage",
                     "音乐、视频、配音优先走 Vertex", "Cursor 的图片任务沿用 Vertex",
                     "内置生图额度耗尽后，按需使用 Vertex"):
            self.assertFalse(rejected(line), line)


if __name__ == "__main__":
    unittest.main()
