"""Core planning logic. Standard library only, no network, no API keys.

Input is a small JSON brief written by a human (title, author, six
narration beats, one visual idea per beat). Output is a storyboard
Markdown file plus an SRT subtitle track whose timings are allocated
in proportion to narration length. BookClip deliberately does not
invent facts about a book: every spoken line comes from the brief.
"""
from __future__ import annotations

import json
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


@dataclass
class Scene:
    name: str
    label_zh: str
    narration: str
    visual: str
    seconds: float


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
        f"# 《{brief.title}》60 秒推荐视频 — 文案与分镜",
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
        lines += [
            f"### 场{i} {scene.label_zh}（{scene.name}，约 {scene.seconds:.1f} 秒）",
            "",
            f"配音：{scene.narration}",
            "",
            f"画面提示词：{scene.visual} {VISUAL_GUARDRAIL}",
            "",
        ]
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
    blocks, cursor = [], 0.0
    for i, scene in enumerate(brief.scenes, 1):
        start, end = cursor, cursor + scene.seconds
        blocks.append(f"{i}\n{_srt_time(start)} --> {_srt_time(end)}\n{scene.narration}\n")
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
        f"{hook}。60 秒讲清《{brief.title}》为什么值得读。",
    ]
    if brief.tags:
        lines += ["", " ".join(f"#{t}" for t in brief.tags)]
    lines.append("")
    return "\n".join(lines)
