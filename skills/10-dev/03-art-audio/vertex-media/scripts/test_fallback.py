#!/usr/bin/env python3
"""Unit tests for vertex-media multi-tier fallback logic (Flow + edge-tts)."""
import os
import sys
import unittest

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import generate as vg  # noqa: E402


class TestFallbackLogic(unittest.TestCase):
    def test_quota_and_spend_cap_detection(self):
        self.assertTrue(
            vg.is_quota_or_cap_error(
                'HTTP 403 {"error":{"code":403,"message":"Spend cap breached for project: projects/684515047104 for service: aiplatform.googleapis.com"}}'
            )
        )
        self.assertTrue(vg.is_quota_or_cap_error("HTTP 429 RESOURCE_EXHAUSTED"))
        self.assertTrue(vg.is_quota_or_cap_error("BILLING_DISABLED on project"))
        self.assertFalse(vg.is_quota_or_cap_error("HTTP 400 Invalid argument: bad aspectRatio"))
        self.assertFalse(vg.is_quota_or_cap_error("HTTP 404 model not found"))

    def test_strip_speech_direction_and_tone_rate(self):
        text, rate = vg.strip_speech_direction("用快速激动的旁白说：「高俅堵门了，满星武松一拳清屏！」")
        self.assertEqual(text, "高俅堵门了，满星武松一拳清屏！")
        self.assertEqual(rate, "+10%")

        text2, rate2 = vg.strip_speech_direction("用平静低沉的旁白说：夜色渐浓，梁山灯火通明。")
        self.assertEqual(text2, "夜色渐浓，梁山灯火通明。")
        self.assertEqual(rate2, "-6%")

        text3, rate3 = vg.strip_speech_direction("微信搜宋江别慌张，免下载即玩", explicit_rate="+12%")
        self.assertEqual(text3, "微信搜宋江别慌张，免下载即玩")
        self.assertEqual(rate3, "+12%")

    def test_resolve_edge_voice(self):
        self.assertEqual(vg.resolve_edge_voice("Kore", "zh-CN"), "zh-CN-YunxiNeural")
        self.assertEqual(vg.resolve_edge_voice("Fenrir", "zh-CN"), "zh-CN-YunjianNeural")
        self.assertEqual(vg.resolve_edge_voice("Aoede", "zh-CN"), "zh-CN-XiaoyiNeural")
        self.assertEqual(vg.resolve_edge_voice("zh-CN-XiaoxiaoNeural", "zh-CN"), "zh-CN-XiaoxiaoNeural")
        self.assertEqual(vg.resolve_edge_voice("Kore", "en-US"), "en-US-AndrewNeural")

    def test_vidu_script_paths_resolved(self):
        self.assertTrue(os.path.exists(vg.VIDU_VIDEO_SCRIPT))
        self.assertTrue(os.path.exists(vg.VIDU_AUDIO_SCRIPT))


if __name__ == "__main__":
    unittest.main()
