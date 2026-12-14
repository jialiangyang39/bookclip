"""Command line: python -m bookclip plan examples/santi.json --out out/"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import check_ledger, load_brief, render_srt, render_storyboard


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bookclip", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="build storyboard + subtitles from a brief")
    plan.add_argument("brief", help="path to the book brief JSON")
    plan.add_argument("--out", default="out", help="output directory (default: out)")
    plan.add_argument("--seconds", type=float, default=60.0, help="target duration")
    plan.add_argument("--ledger", help="published-books ledger JSON to dedupe against")
    args = parser.parse_args(argv)

    brief = load_brief(args.brief, target_seconds=args.seconds)
    if args.ledger and check_ledger(brief, args.ledger):
        print(f"already published, skipping: 《{brief.title}》{brief.author}")
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "storyboard.md").write_text(render_storyboard(brief), encoding="utf-8")
    (out / "subtitles.srt").write_text(render_srt(brief), encoding="utf-8")
    print(
        f"《{brief.title}》{len(brief.narration)} chars, "
        f"{brief.total_seconds:.0f}s, 6 scenes -> {out}/storyboard.md, {out}/subtitles.srt"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
