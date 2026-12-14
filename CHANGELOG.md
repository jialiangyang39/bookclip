# Changelog

## 2026-12-14
- Batch mode: `python -m bookclip batch <dir>` plans every brief in a
  folder, skipping books already in the published ledger.
- Cover copy: each plan now also writes `cover.md` (cover headline from
  the hook line, post caption, hashtags).
- Tests: 7 passing (added cover-copy and batch/ledger coverage).

## 2026-12-14 (initial release)
- Six-scene storyboard + proportional SRT subtitles from a JSON brief,
  published-ledger dedupe, fake-text visual guardrails.
