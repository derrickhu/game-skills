"""Local tests only. Neither builds nor contacts a platform."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import codex_game
import codex_sync


class CodexIntegration(unittest.TestCase):
    def test_entry_preserves_instructions(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"HOME": tmp, "CODEX_HOME": tmp}):
            path = Path(tmp) / "AGENTS.md"
            path.write_text("Personal rules\n")
            self.assertTrue(codex_sync.sync())
            self.assertFalse((Path(tmp) / ".agents").exists())
            codex_sync.sync(True)
            self.assertTrue(path.read_text().startswith("Personal rules\n"))
            self.assertEqual(codex_sync.sync(True), [])
            path.write_text(path.read_text().replace(codex_sync.END, ""))
            with self.assertRaises(ValueError):
                codex_sync.sync(True)

    def test_direction_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            def route(mode, task):
                plan = codex_game.plan(Path(tmp), mode, True, task)
                self.assertFalse(plan["missing"])
                self.assertNotIn("command", plan["delivery"])
                return [Path(x).parent.name for x in plan["read"]]
            art = "game-art-direction"
            visual = route("visual", "更新首页")
            self.assertLess(visual.index(art), visual.index("game-art-pipeline"))
            self.assertEqual(visual.count(art), 1)
            self.assertIn(art, route("review", "这批图标太亮，配色不和谐，只想听建议"))
            self.assertIn(art, route("change", "结算页面的按钮和图标没有质感"))
            for prompt in ("做一次美术评审", "太亮了", "不和谐", "没有之前的有立体感和质感", "首页的彩蛋还是灰灰的"):
                with self.subTest(prompt=prompt):
                    self.assertIn(art, route("review", prompt))
            self.assertNotIn(art, route("review", "检查音效质感和声道"))
            self.assertNotIn(art, route("review", "美术、音效和包体完整性体检"))
            self.assertNotIn(art, route("change", "修复按钮点击无效"))
            for mode in ("ops", "pub", "governance"):
                self.assertNotIn(art, route(mode, "复盘游戏美术风格"))

    def test_routing_and_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp).resolve()
            def git(*args):
                subprocess.run(["git", "-C", str(p), *args], check=True, capture_output=True)
            git("init", "-b", "main")
            git("-c", "user.email=test@example.invalid", "-c", "user.name=test", "-c",
                "commit.gpgsign=false", "commit", "--allow-empty", "-m", "test")
            (p / "package.json").write_text('{"dependencies":{"pixi.js":"8"}}')
            def plan(mode, local=False):
                result = codex_game.plan(p, mode, local, "游戏反馈")
                self.assertFalse(result["missing"])
                return result
            self.assertEqual(plan("change")["engine"], "pixijs-ts")
            self.assertEqual(plan("change")["delivery"]["status"], "no-wx-fingerprint")
            (p / "wechat-minigame").mkdir()
            (p / "ProjectSettings").mkdir()
            (p / "ProjectSettings/ProjectVersion.txt").touch()
            visual = plan("visual")
            self.assertEqual(visual["engine"], "unity-tuanjie")
            self.assertIn("--platform wx", visual["delivery"]["command"])
            self.assertNotIn("--require-greenlight", visual["delivery"]["command"])
            for mode in ("ops", "pub", "review", "governance"):
                self.assertNotIn("command", plan(mode)["delivery"])
            self.assertNotIn("command", plan("change", True)["delivery"])
            git("switch", "-c", "codex/test")
            self.assertEqual(plan("change")["delivery"]["status"], "defer-until-main")


if __name__ == "__main__":
    unittest.main()
