# Changelog

## 2026-12-17
- Duration labels follow `--seconds`: storyboard title and cover
  caption no longer hardcode "60 秒" when a different target duration
  is planned; non-positive target durations are rejected.
- A malformed published-books ledger now prints a one-line error and
  exits 1 instead of a traceback (plan and batch).
- Tests: 16 passing (added duration-label, target validation, and
  malformed-ledger coverage).

## 2026-12-15 (pacing)
- Beat cap: no single shot over 8 seconds. A scene allocated more
  than 8s is split at its midpoint into equal beats (more beats for
  very long scenes), later beats annotated push-in / change shot
  scale; narration and SRT blocks split with the beats, total
  duration unchanged. Rule from a rhythm analysis of the first test
  render (one 10.4s shot over the densest narration dragged).
- Tests: 13 passing (added beat-cap coverage).

## 2026-12-15
- Friendlier CLI errors: a missing or malformed brief now prints a
  one-line error and exits 1 instead of a traceback; batch mode skips
  invalid briefs, reports them, and keeps planning the rest.
- README: list `cover.md` in the output section.
- Tests: 9 passing (added CLI error-path and batch-resilience coverage).

## 2026-12-14
- Batch mode: `python -m bookclip batch <dir>` plans every brief in a
  folder, skipping books already in the published ledger.
- Cover copy: each plan now also writes `cover.md` (cover headline from
  the hook line, post caption, hashtags).
- Tests: 7 passing (added cover-copy and batch/ledger coverage).

## 2026-12-14 (initial release)
- Six-scene storyboard + proportional SRT subtitles from a JSON brief,
  published-ledger dedupe, fake-text visual guardrails.
