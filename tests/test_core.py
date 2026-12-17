import json
import tempfile
import unittest
from pathlib import Path

from bookclip.cli import main as cli_main
from bookclip.core import (
    MAX_BEAT_SECONDS,
    Scene,
    check_ledger,
    load_brief,
    render_cover_copy,
    render_srt,
    render_storyboard,
)

EXAMPLE = Path(__file__).parent.parent / "examples" / "santi.json"


class BookClipTest(unittest.TestCase):
    def test_example_brief_allocates_exactly_60_seconds(self):
        brief = load_brief(EXAMPLE)
        self.assertEqual(len(brief.scenes), 6)
        self.assertAlmostEqual(brief.total_seconds, 60.0, places=6)
        self.assertTrue(all(s.seconds > 0 for s in brief.scenes))

    def test_storyboard_carries_guardrail_and_narration(self):
        brief = load_brief(EXAMPLE)
        board = render_storyboard(brief)
        self.assertIn("《三体》", board)
        self.assertIn(brief.narration, board)
        total_beats = sum(len(s.beats) for s in brief.scenes)
        self.assertEqual(board.count("No text, letters, symbols"), total_beats)

    def test_srt_is_contiguous_and_ends_at_target(self):
        brief = load_brief(EXAMPLE)
        srt = render_srt(brief)
        self.assertIn("00:00:00,000 -->", srt)
        self.assertIn("--> 00:01:00,000", srt)

    def test_wrong_scene_count_is_rejected(self):
        data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        data["scenes"] = data["scenes"][:5]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "brief.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_brief(path)

    def test_ledger_dedupe(self):
        brief = load_brief(EXAMPLE)
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "published.json"
            self.assertFalse(check_ledger(brief, ledger))
            ledger.write_text(
                json.dumps([{"title": "三体", "author": "刘慈欣"}], ensure_ascii=False),
                encoding="utf-8",
            )
            self.assertTrue(check_ledger(brief, ledger))


    def test_cover_copy_uses_hook(self):
        brief = load_brief(EXAMPLE)
        cover = render_cover_copy(brief)
        self.assertIn(brief.scenes[0].narration.strip().rstrip("。！？!?"), cover)
        self.assertIn("《三体》· 刘慈欣", cover)

    def test_batch_skips_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "briefs"
            src.mkdir()
            (src / "santi.json").write_text(
                EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
            ledger = Path(tmp) / "published.json"
            ledger.write_text(
                json.dumps([{"title": "三体", "author": "刘慈欣"}],
                           ensure_ascii=False), encoding="utf-8")
            out = Path(tmp) / "out"
            rc = cli_main(["batch", str(src), "--out", str(out),
                           "--ledger", str(ledger)])
            self.assertEqual(rc, 0)
            self.assertFalse((out / "santi").exists())
            rc = cli_main(["batch", str(src), "--out", str(out)])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "santi" / "cover.md").exists())


    def test_long_scene_splits_at_midpoint_with_push_in(self):
        scene = Scene("theme", "主题", "第一句话讲背景。第二句话讲转折，"
                      "第三句话讲后果。", "visual", 12.6)
        beats = scene.beats
        self.assertEqual(len(beats), 2)
        self.assertTrue(all(b.seconds <= MAX_BEAT_SECONDS for b in beats))
        self.assertAlmostEqual(sum(b.seconds for b in beats), 12.6, places=6)
        self.assertEqual(beats[0].camera_zh, "原景别")
        self.assertIn("推近/换景别", beats[1].camera_zh)
        self.assertEqual("".join(b.narration for b in beats), scene.narration)

    def test_very_long_scene_every_beat_within_cap(self):
        scene = Scene("conflict", "冲突", "很长的一场配音。" * 10, "visual", 25.0)
        beats = scene.beats
        self.assertGreaterEqual(len(beats), 4)
        self.assertTrue(all(b.seconds <= MAX_BEAT_SECONDS for b in beats))
        self.assertAlmostEqual(sum(b.seconds for b in beats), 25.0, places=6)

    def test_short_scene_stays_single_beat(self):
        scene = Scene("hook", "钩子", "一句话。", "visual", 8.0)
        self.assertEqual(len(scene.beats), 1)
        self.assertEqual(scene.beats[0].seconds, 8.0)

    def test_example_brief_beats_all_within_cap(self):
        brief = load_brief(EXAMPLE)
        for scene in brief.scenes:
            for beat in scene.beats:
                self.assertLessEqual(beat.seconds, MAX_BEAT_SECONDS)
        board = render_storyboard(brief)
        if any(len(s.beats) > 1 for s in brief.scenes):
            self.assertIn("中点推近/换景别", board)

    def test_plan_missing_brief_returns_error_not_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = cli_main(["plan", str(Path(tmp) / "nope.json"),
                           "--out", str(Path(tmp) / "out")])
            self.assertEqual(rc, 1)

    def test_non_default_duration_labels_follow_target(self):
        brief = load_brief(EXAMPLE, target_seconds=30)
        self.assertIn("30 秒推荐视频", render_storyboard(brief))
        self.assertIn("30 秒讲清", render_cover_copy(brief))
        self.assertNotIn("60 秒", render_storyboard(brief))

    def test_non_positive_target_seconds_rejected(self):
        for bad in (0, -5):
            with self.assertRaises(ValueError):
                load_brief(EXAMPLE, target_seconds=bad)

    def test_malformed_ledger_returns_error_not_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "published.json"
            ledger.write_text("{not json", encoding="utf-8")
            rc = cli_main(["plan", str(EXAMPLE), "--out",
                           str(Path(tmp) / "out"), "--ledger", str(ledger)])
            self.assertEqual(rc, 1)

    def test_batch_skips_invalid_brief_and_continues(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "briefs"
            src.mkdir()
            (src / "bad.json").write_text("{not json", encoding="utf-8")
            (src / "santi.json").write_text(
                EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
            out = Path(tmp) / "out"
            rc = cli_main(["batch", str(src), "--out", str(out)])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "santi" / "storyboard.md").exists())


if __name__ == "__main__":
    unittest.main()
