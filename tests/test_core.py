import json
import tempfile
import unittest
from pathlib import Path

from bookclip.core import check_ledger, load_brief, render_srt, render_storyboard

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


if __name__ == "__main__":
    unittest.main()
