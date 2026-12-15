# Changelog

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
