"""Offline tests: never use a real key, network, or generation credits."""
import io
import json
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

import generate_video as video
import vertex_tts
import vertex_video
import vidu_audio as audio


class ViduTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "nested" / "result.mp4"
        self.log = io.StringIO()
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(redirect_stdout(self.log))
        stack.enter_context(redirect_stderr(self.log))
        stack.enter_context(patch.object(video, "_opener", side_effect=AssertionError("network")))

    def test_vertex_compatibility(self):
        post = Mock(side_effect=[
            {"name": "operations/example"},
            {"done": True, "response": {"videos": [{"bytesBase64Encoded": "YWJj"}]}},
            {"candidates": [{"content": {"parts": [{"inlineData": {"data": "YWJj"}}]}}]},
        ])
        with patch.object(vertex_video.time, "sleep"):
            self.assertEqual(vertex_video.generate(post, vertex_video.FAST, {}, 10), b"abc")
        data, _ = vertex_tts.synthesize(post, vertex_tts.DEFAULT_MODEL, "花开了", "Kore", "calm", "zh-CN")
        self.assertEqual(data, b"abc")
        self.assertEqual([call.args[0] for call in post.call_args_list],
                         ["predictLongRunning", "fetchPredictOperation", "generateContent"])

    def test_video_modes(self):
        for images, endpoint in [
            ([], "text2video"),
            (["--image", "https://example.org/a"], "img2video"),
            (["--subject", "name=host,server_id=test,voice_id=voice"], "reference2video"),
            (["--mode", "start-end", "--image", "https://example.org/a",
              "--image", "https://example.org/b"], "start-end2video"),
        ]:
            with self.subTest(endpoint=endpoint), patch.object(video, "resolve_api_key") as key:
                args = ["--dry-run", "--output", str(self.out), "--prompt", "test", *images]
                self.assertEqual(video.main(args), 0)
                key.assert_not_called()
                self.assertIn("/ent/v2/" + endpoint, self.log.getvalue())
        self.assertFalse(self.out.parent.exists())

    def test_manifest_infers_modes_relative_to_manifest(self):
        (self.root / "a.png").write_bytes(b"fixture")
        manifest = self.root / "shots.json"
        manifest.write_text(json.dumps({"videos": [
            {"images": ["a.png"], "output": "image.mp4"},
            {"images": ["a.png", "a.png"], "prompt": "test", "output": "ref.mp4"},
            {"subjects": ["name=a,image=a.png"], "prompt": "@a", "output": "host.mp4"},
        ]}))
        self.assertEqual(video.main(["--manifest", str(manifest), "--dry-run"]), 0)
        self.assertEqual(self.log.getvalue().count("/img2video"), 1)
        self.assertEqual(self.log.getvalue().count("/reference2video"), 2)

    def test_audio_modes(self):
        for args, endpoint in [
            (["tts", "--voice", "a", "--text", "test"], "audio-tts"),
            (["sfx", "--duration", "5", "--prompt", "rain"], "text2audio"),
            (["lipsync", "--video-url", "https://example.org/a?private",
              "--audio-url", "https://example.org/b?private"], "lip-sync"),
        ]:
            with self.subTest(endpoint=endpoint), patch.object(audio, "resolve_api_key") as key:
                self.assertEqual(audio.main([*args, "--dry-run", "--out", str(self.out)]), 0)
                key.assert_not_called()
                self.assertIn("/ent/v2/" + endpoint, self.log.getvalue())
                self.assertNotIn("private", self.log.getvalue())
        self.assertFalse(self.out.parent.exists())

    def test_invalid_requests(self):
        for args in (["--cancel", "--task-id", "x"], ["--task-id", "x"], ["--credits"],
                     ["--mode", "start-end"], ["--duration", "17", "--prompt", "test"]):
            with self.subTest(args=args):
                self.assertNotEqual(video.main(["--dry-run", "-o", str(self.out), *args]), 0)
        with self.assertRaises(SystemExit):
            audio.main(["sfx", "--prompt", "x", "--duration", "11", "--out", "x.wav", "--dry-run"])

    def test_resume_only_queries_and_downloads(self):
        response = {"state": "success", "creations": [{"url": "https://example.org/a"}]}
        with patch.object(video, "resolve_api_key", return_value="fixture"), \
             patch.object(video, "_request", return_value=(200, response)) as req, \
             patch.object(video, "download_file", return_value=40) as download:
            self.out.parent.mkdir()
            self.assertEqual(video.main(["--task-id", "123", "-o", str(self.out)]), 0)
            self.assertEqual(req.call_count, 1)
            self.assertEqual(req.call_args.args[0], "GET")
            download.assert_called_once()
            self.assertEqual(json.loads(self.out.with_suffix(".vidu.json").read_text())["task_id"], "123")


if __name__ == "__main__":
    unittest.main()
