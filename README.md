# BookClip

把一本书的简报变成一条 60 秒竖屏荐书视频的**生产计划**：六场分镜、纯配音稿、带时间轴的字幕、画面生成提示词。纯 Python 标准库，零依赖、零 API Key、不联网。

*BookClip turns a short human-written book brief into a production plan for a 60-second vertical book-recommendation video: a six-scene storyboard, a clean narration script, timed SRT subtitles, and image/video prompts. Pure Python standard library — no dependencies, no API keys, no network.*

## 为什么做这个 / Why

我每天做信息流和主页短视频，想把“每天推荐一本书”做成一条稳定流水线：选题去重 → 文案 → 分镜 → AI 画面 → 配音 → 字幕 → 发布。试跑第一条（《三体》，1080×1920、55.8 秒）时踩了两个坑，BookClip 把教训固化成了工具：

1. **画面里会长出假文字。** 只写“无字幕”拦不住控制台、书页、屏幕这类道具自带的乱码字。所以每条画面提示词都强制追加“一切物体表面无文字、无字母、无符号”，并避开自带文字的道具。
2. **时长靠手算不准。** 六场配音按字数比例自动分配秒数，总时长精确等于目标值，字幕时间轴随之生成，不用逐场掐表。
3. **单场太长会拖。** 节奏拆解实测：一个镜头撑过约 8 秒、尤其压在干货旁白上，观感明显发拖。所以每拍封顶 8 秒：单场超时自动在中点拆成两拍（更长则均分多拍），第二拍起标注“推近/换景别”，配音与字幕随之切分，总时长不变。

还有一条原则：**工具不编造书的事实。** 每一句配音都来自人写的简报，销量、评分、奖项不许工具自己发挥。

## 快速开始 / Quick start

```bash
git clone <this-repo>
cd bookclip
python3 -m bookclip plan examples/santi.json --out out
# 《三体》262 chars, 60s, 6 scenes -> out/storyboard.md, out/subtitles.srt
```

可选：发布前查重，避免同一本书推荐两次。

```bash
python3 -m bookclip plan examples/santi.json --ledger published_books.json
# 已发布过则退出码为 2 并跳过
```

## 简报格式 / Brief format

一份 JSON：书名、作者、标签，以及恰好六场（钩子 / 冲突 / 人物 / 主题 / 判断 / 收尾），每场一句到两句配音 + 一句画面想法。见 [`examples/santi.json`](examples/santi.json)，这是真实试跑用过的那份。

## 输出 / Output

- `storyboard.md` — 纯配音稿（可直接喂 TTS）、六场分镜与画面提示词、标签
- `subtitles.srt` — 按配音字数比例分配时间的字幕轨
- `cover.md` — 封面大字（取自钩子句）与发布文案

## 测试 / Tests

```bash
python3 -m unittest discover -s tests -v
```

## 路线图 / Roadmap

- [ ] 接 TTS（配音时长回填后重排字幕）
- [ ] ffmpeg 合成：画面片段 + 配音 + 字幕烧录
- [ ] 发布账本自动追加与选题池管理
- [ ] 更多分镜模板（人物传记、工具书、小说各一套节奏）

## 许可 / License

MIT

## Batch mode & cover copy

Plan a whole folder of briefs at once (already-published books in the
ledger are skipped, so a daily job can point at a growing folder):

```bash
python -m bookclip batch briefs/ --out out/ --ledger published.json
```

Each book gets `storyboard.md`, `subtitles.srt`, and `cover.md` —
cover headline taken from the hook line, plus a ready-to-post caption
with hashtags. Nothing on the cover is invented beyond the brief.
