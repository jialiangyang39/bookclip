"""Command line: python -m bookclip plan examples/santi.json --out out/"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import (
    check_ledger,
    load_brief,
    render_cover_copy,
    render_srt,
    render_storyboard,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bookclip", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="build storyboard + subtitles from a brief")
    plan.add_argument("brief", help="path to the book brief JSON")
    plan.add_argument("--out", default="out", help="output directory (default: out)")
    plan.add_argument("--seconds", type=float, default=60.0, help="target duration")
    plan.add_argument("--ledger", help="published-books ledger JSON to dedupe against")
    batch = sub.add_parser("batch", help="plan every brief JSON in a directory")
    batch.add_argument("directory", help="directory holding brief JSON files")
    batch.add_argument("--out", default="out", help="output root (default: out)")
    batch.add_argument("--seconds", type=float, default=60.0, help="target duration")
    batch.add_argument("--ledger", help="published-books ledger JSON to dedupe against")
    args = parser.parse_args(argv)
    if args.command == "batch":
        return _batch(args)

    try:
        brief = load_brief(args.brief, target_seconds=args.seconds)
    except (OSError, ValueError) as e:
        print(f"error: cannot load brief {args.brief}: {e}", file=sys.stderr)
        return 1
    try:
        published = bool(args.ledger and check_ledger(brief, args.ledger))
    except (OSError, ValueError) as e:
        print(f"error: cannot read ledger {args.ledger}: {e}", file=sys.stderr)
        return 1
    if published:
        print(f"already published, skipping: 《{brief.title}》{brief.author}")
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "storyboard.md").write_text(render_storyboard(brief), encoding="utf-8")
    (out / "subtitles.srt").write_text(render_srt(brief), encoding="utf-8")
    (out / "cover.md").write_text(render_cover_copy(brief), encoding="utf-8")
    print(
        f"《{brief.title}》{len(brief.narration)} chars, "
        f"{brief.total_seconds:.0f}s, 6 scenes -> {out}/storyboard.md, "
        f"{out}/subtitles.srt, {out}/cover.md"
    )
    return 0


def _batch(args) -> int:
    """Plan every *.json brief in a directory, one output folder each.

    Books already in the ledger are skipped, not failed, so a daily
    cron can point at a growing briefs folder safely.
    """
    briefs = sorted(Path(args.directory).glob("*.json"))
    if not briefs:
        print(f"no brief JSON files in {args.directory}")
        return 1
    done = skipped = failed = 0
    for path in briefs:
        try:
            brief = load_brief(path, target_seconds=args.seconds)
        except (OSError, ValueError) as e:
            print(f"skip (invalid brief): {path.name}: {e}", file=sys.stderr)
            failed += 1
            continue
        try:
            published = bool(args.ledger and check_ledger(brief, args.ledger))
        except (OSError, ValueError) as e:
            print(f"error: cannot read ledger {args.ledger}: {e}",
                  file=sys.stderr)
            return 1
        if published:
            print(f"skip (published): 《{brief.title}》")
            skipped += 1
            continue
        out = Path(args.out) / path.stem
        out.mkdir(parents=True, exist_ok=True)
        (out / "storyboard.md").write_text(render_storyboard(brief), encoding="utf-8")
        (out / "subtitles.srt").write_text(render_srt(brief), encoding="utf-8")
        (out / "cover.md").write_text(render_cover_copy(brief), encoding="utf-8")
        print(f"planned: 《{brief.title}》-> {out}/")
        done += 1
    print(f"batch done: {done} planned, {skipped} skipped, {failed} failed")
    return 1 if failed and not done else 0


if __name__ == "__main__":
    sys.exit(main())
