import json
import tempfile
import unittest
from pathlib import Path

from bookclip.cli import main as cli_main
from bookclip.core import (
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
        self.assertEqual(board.count("No text, letters, symbols"), 6)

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


    def test_plan_missing_brief_returns_error_not_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = cli_main(["plan", str(Path(tmp) / "nope.json"),
                           "--out", str(Path(tmp) / "out")])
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
