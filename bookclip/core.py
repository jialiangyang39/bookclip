"""Core planning logic. Standard library only, no network, no API keys.

Input is a small JSON brief written by a human (title, author, six
narration beats, one visual idea per beat). Output is a storyboard
Markdown file plus an SRT subtitle track whose timings are allocated
in proportion to narration length. BookClip deliberately does not
invent facts about a book: every spoken line comes from the brief.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

SCENE_NAMES = ["hook", "conflict", "character", "theme", "judgment", "closing"]
SCENE_LABELS_ZH = ["钩子", "冲突", "人物", "主题", "判断", "收尾"]

# Learned the hard way on a real test render: "no captions" does not stop
# generated props (consoles, book pages, screens) from carrying fake text.
# Every visual prompt therefore bans text on surfaces and steers away
# from text-bearing props altogether.
VISUAL_GUARDRAIL = (
    "Vertical 9:16. No text, letters, symbols, logos, watermarks or "
    "texture-like pseudo-text on any surface in frame; avoid consoles, "
    "open book pages, screens and instrument panels, which tend to "
    "generate fake lettering."
)


# Pacing rule learned from a rhythm analysis of the first test render:
# a single shot held past ~8 seconds drags, especially over dense
# narration. Cap every beat at 8 seconds; a longer scene is split at
# its midpoint (recursively, via equal parts) and the following beat
# pushes in / changes shot scale instead of holding the same frame.
MAX_BEAT_SECONDS = 8.0


@dataclass
class Beat:
    index: int  # 1-based within its scene
    narration: str
    seconds: float
    camera_zh: str  # 原景别 for the first beat, 推近/换景别 afterwards


def _split_narration(text: str, parts: int) -> list[str]:
    """Split narration into `parts` chunks, preferring punctuation
    boundaries near each proportional split point."""
    if parts == 1:
        return [text]
    cuts: list[int] = []
    for k in range(1, parts):
        ideal = round(len(text) * k / parts)
        best = min(
            range(max(1, ideal - 8), min(len(text) - 1, ideal + 8) + 1),
            key=lambda i: (text[i - 1] not in "。！？；，、", abs(i - ideal)),
        )
        cuts.append(best)
    chunks, prev = [], 0
    for cut in cuts + [len(text)]:
        chunks.append(text[prev:cut])
        prev = cut
    return chunks


@dataclass
class Scene:
    name: str
    label_zh: str
    narration: str
    visual: str
    seconds: float

    @property
    def beats(self) -> list[Beat]:
        """Scene split into beats of at most MAX_BEAT_SECONDS each.

        A scene over the cap is split into equal parts (midpoint for
        two), so every beat is <= 8s and the total is preserved.
        """
        parts = max(1, math.ceil(self.seconds / MAX_BEAT_SECONDS))
        each = round(self.seconds / parts, 1)
        durations = [each] * parts
        durations[-1] = round(self.seconds - each * (parts - 1), 1)
        narrations = _split_narration(self.narration, parts)
        return [
            Beat(
                index=i + 1,
                narration=narrations[i],
                seconds=durations[i],
                camera_zh="原景别" if i == 0 else "中点推近/换景别",
            )
            for i in range(parts)
        ]


@dataclass
class Brief:
    title: str
    author: str
    scenes: list[Scene]
    tags: list[str]

    @property
    def narration(self) -> str:
        return "".join(s.narration for s in self.scenes)

    @property
    def total_seconds(self) -> float:
        return sum(s.seconds for s in self.scenes)


def _allocate_seconds(narrations: list[str], target: float) -> list[float]:
    weights = [max(len(n), 1) for n in narrations]
    total = sum(weights)
    seconds = [round(target * w / total, 1) for w in weights]
    # Absorb rounding drift into the longest scene so the total is exact.
    drift = round(target - sum(seconds), 1)
    longest = max(range(len(seconds)), key=lambda i: weights[i])
    seconds[longest] = round(seconds[longest] + drift, 1)
    return seconds


def load_brief(path: str | Path, target_seconds: float = 60.0) -> Brief:
    if target_seconds <= 0:
        raise ValueError(f"target_seconds must be positive, got {target_seconds}")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    for field in ("title", "author", "scenes"):
        if not data.get(field):
            raise ValueError(f"brief is missing required field: {field}")
    raw_scenes = data["scenes"]
    if len(raw_scenes) != len(SCENE_NAMES):
        raise ValueError(
            f"brief needs exactly {len(SCENE_NAMES)} scenes "
            f"({'/'.join(SCENE_NAMES)}), got {len(raw_scenes)}"
        )
    narrations, visuals = [], []
    for i, scene in enumerate(raw_scenes):
        narration = (scene.get("narration") or "").strip()
        visual = (scene.get("visual") or "").strip()
        if not narration or not visual:
            raise ValueError(f"scene {i + 1} needs both narration and visual")
        narrations.append(narration)
        visuals.append(visual)
    seconds = _allocate_seconds(narrations, target_seconds)
    scenes = [
        Scene(SCENE_NAMES[i], SCENE_LABELS_ZH[i], narrations[i], visuals[i], seconds[i])
        for i in range(len(SCENE_NAMES))
    ]
    return Brief(data["title"], data["author"], scenes, list(data.get("tags", [])))


def render_storyboard(brief: Brief) -> str:
    lines = [
        f"# 《{brief.title}》{brief.total_seconds:.0f} 秒推荐视频 — 文案与分镜",
        "",
        f"作者：{brief.author}",
        f"配音稿字数：{len(brief.narration)} 字，目标时长 {brief.total_seconds:.0f} 秒",
        "",
        "## 纯配音稿（TTS 只读这一版）",
        "",
        brief.narration,
        "",
        "## 六场分镜",
        "",
    ]
    for i, scene in enumerate(brief.scenes, 1):
        beats = scene.beats
        lines += [
            f"### 场{i} {scene.label_zh}（{scene.name}，约 {scene.seconds:.1f} 秒"
            + (f"，拆 {len(beats)} 拍）" if len(beats) > 1 else "）"),
            "",
        ]
        for beat in beats:
            camera = (
                ""
                if beat.index == 1
                else "Push in / change shot scale at the midpoint; "
                "do not hold the previous framing. "
            )
            lines += [
                f"- 拍{beat.index}（{beat.camera_zh}，约 {beat.seconds:.1f} 秒）",
                f"  配音：{beat.narration}",
                f"  画面提示词：{camera}{scene.visual} {VISUAL_GUARDRAIL}",
            ]
        lines.append("")
    if brief.tags:
        lines += ["## 标签", "", " ".join(f"#{t}" for t in brief.tags), ""]
    return "\n".join(lines)


def _srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def render_srt(brief: Brief) -> str:
    # One subtitle block per beat, so captions turn over with the
    # midpoint push-in instead of sitting through a long scene.
    blocks, cursor, i = [], 0.0, 0
    for scene in brief.scenes:
        for beat in scene.beats:
            i += 1
            start, end = cursor, cursor + beat.seconds
            blocks.append(
                f"{i}\n{_srt_time(start)} --> {_srt_time(end)}\n{beat.narration}\n"
            )
            cursor = end
    return "\n".join(blocks)


def check_ledger(brief: Brief, ledger_path: str | Path) -> bool:
    """True if this title+author already appears in the published ledger."""
    path = Path(ledger_path)
    if not path.exists():
        return False
    entries = json.loads(path.read_text(encoding="utf-8") or "[]")
    return any(
        e.get("title") == brief.title and e.get("author") == brief.author
        for e in entries
    )


def render_cover_copy(brief: Brief) -> str:
    """Cover text + post caption, derived only from the brief itself.

    The hook line becomes the cover headline; nothing is invented, so
    the cover never promises something the video does not say.
    """
    hook = brief.scenes[0].narration.strip().rstrip("。！？!?")
    lines = [
        f"# 《{brief.title}》封面与发布文案",
        "",
        "## 封面大字（取自钩子句）",
        "",
        hook,
        "",
        f"## 封面小字",
        "",
        f"《{brief.title}》· {brief.author}",
        "",
        "## 发布文案",
        "",
        f"{hook}。{brief.total_seconds:.0f} 秒讲清《{brief.title}》为什么值得读。",
    ]
    if brief.tags:
        lines += ["", " ".join(f"#{t}" for t in brief.tags)]
    lines.append("")
    return "\n".join(lines)
