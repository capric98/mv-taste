# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10"]
# ///
"""Assemble still panels on the song's frame grid. See references/animatic.md."""

import argparse
import json
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


INK, TEXT, MUTED, ACCENT = "#101922", "#F5F4EF", "#B4C4D1", "#FFB471"


def clock(frame, fps):
    minutes, cs = divmod(round(frame * 100 / fps), 6000)
    return f"{minutes:02}:{cs // 100:02}.{cs % 100:02}"


def font_path():
    for name in ("/System/Library/Fonts/Hiragino Sans GB.ttc", "C:/Windows/Fonts/msyh.ttc",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if Path(name).is_file():
            return name
    raise SystemExit("请用 --font 指定能显示分镜文字的字体文件。")


def frame_size(size):
    w, h = size
    width = 1024 if w >= h else 720
    return width, 2 * round(width * h / w / 2)


def draw_panels(args, work, data, fps, cuts):
    panels = data["panels"]
    font = args.font or font_path()
    large, normal, small = (ImageFont.truetype(font, n) for n in (32, 24, 20))
    title = data.get("title", "动态分镜")
    status = "带原声" if args.audio else "无声预演"
    pages = (len(panels) + 5) // 6
    for i, panel in enumerate(panels):
        start, stop = cuts[i:i + 2]
        shot, note = panel["shot"], panel["note"]
        if not shot.strip() or "\n" in shot or normal.getlength(shot) > 88:
            raise ValueError(f"第 {i + 1} 格请使用简短镜号，如 C03。")
        t = clock(start, fps)
        with Image.open(args.board.parent / panel["image"]) as source:
            if i == 0:
                w, h = frame_size(source.size)
                cols, tw = (2, 600) if w >= h else (3, 450)
                th = round(tw * h / w)
            if abs(source.height * w / source.width - h) > 2:
                raise ValueError(f"{shot} 画幅不一致，请按成片画幅准备分镜。")
            image = source.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)

        # All panels, even a one-frame insert, remain readable on the contact sheet.
        cell = i % 6
        if cell == 0:
            rows = (min(6, len(panels) - i) + cols - 1) // cols
            sheet = Image.new("RGB", ((tw + 32) * cols + 32, 98 + (th + 112) * rows), INK)
            draw = ImageDraw.Draw(sheet)
            meta = f"{status}     /     {fps} fps     /     {i // 6 + 1:02} / {pages:02}"
            if "\n" in title or large.getlength(title) + small.getlength(meta) > sheet.width - 96:
                raise ValueError("请缩短总览图标题。")
            draw.text((32, 47), title, TEXT, large, anchor="lm")
            draw.text((sheet.width - 32, 47), meta, MUTED, small, anchor="rm")
        x, y = 32 + cell % cols * (tw + 32), 98 + cell // cols * (th + 112)
        sheet.paste(image.resize((tw, th), Image.Resampling.LANCZOS), (x, y))
        draw.text((x, y + th + 27), shot, ACCENT, normal, anchor="lm")
        span = f"{t}  –  {clock(stop, fps)}"
        draw.text((x + tw, y + th + 27), span, MUTED, small, anchor="rm")
        if not note.strip() or normal.getlength(note) > tw or "\n" in note:
            raise ValueError(f"{shot} 请把说明缩短到一行。")
        draw.text((x, y + th + 65), note, TEXT, normal, anchor="lm")
        if cell == 5 or i == len(panels) - 1:
            sheet.save(work / f"board-{i // 6 + 1:02}.jpg", quality=92)

        if not args.clean:
            card = Image.new("RGB", (w, h + 72), INK)
            card.paste(image)
            bar = ImageDraw.Draw(card)
            bar.text((24, h + 36), shot, ACCENT, normal, anchor="lm")
            if stop - start >= fps:
                bar.text((122, h + 36), note, TEXT, normal, anchor="lm")
            bar.text((w - 24, h + 36), t, MUTED, small, anchor="rm")
            image = card
        image.save(work / f"{i}.png")


def streams(path):
    output = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path])
    return json.loads(output)["streams"]


def encode(work, fps, cuts, audio):
    lines = []
    for i, (start, stop) in enumerate(zip(cuts, cuts[1:])):
        # Round absolute boundaries once so fractional frame rates don't accumulate drift.
        us = round(stop * 1_000_000 / fps) - round(start * 1_000_000 / fps)
        entry = f"file {i}.png\noption framerate {fps}\n"
        lines.append(entry + f"duration {us}us\n")

    # The last timestamp ends the final hold. Don't include its extra frame.
    (work / "list.ffconcat").write_text("".join(lines) + entry, encoding="ascii")
    length = cuts[-1] - cuts[0]
    movie = work / "animatic.mp4"
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-f", "concat", "-safe", "0",
           "-i", work / "list.ffconcat"]
    if audio:
        # The default NMR coder can stall on isolated transients in a mono track.
        cmd += [
            "-ss", f"{float(cuts[0] / fps):.9f}", "-t", f"{float(length / fps):.9f}",
            "-i", audio, "-map", "0:v:0", "-map", "1:a:0",
            "-c:a", "aac", "-aac_coder", "fast", "-b:a", "192k",
        ]
    subprocess.run(cmd + [
        "-vf", f"fps={fps},trim=end_frame={length}", "-c:v", "libx264",
        "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", movie,
    ], check=True)
    tracks = streams(movie)
    if int(tracks[0]["nb_frames"]) != length or Fraction(tracks[0]["avg_frame_rate"]) != fps:
        raise ValueError("导出帧数或帧率与分镜表不符。")
    if audio and (len(tracks) < 2 or abs(Fraction(tracks[1]["duration"]) * fps - length) > 1):
        raise ValueError("音频长度与分镜不符，请检查原声和选段起止帧。")
    return movie


def build(args, work):
    data = json.loads(args.board.read_text(encoding="utf-8"))
    fps = Fraction(str(data["fps"]))
    cuts = [p["frame"] for p in data["panels"]] + [data["end"]]
    if len(cuts) < 2 or fps <= 0 or any(type(f) is not int or f < 0 for f in cuts):
        raise ValueError("需要分镜、正帧率和从 0 开始计数的非负整数帧号。")
    if any(b <= a for a, b in zip(cuts, cuts[1:])):
        raise ValueError("画面起始帧和 end 必须严格递增。")
    if args.audio:
        track = next((s for s in streams(args.audio) if s["codec_type"] == "audio"), None)
        if not track or ("duration" in track and Fraction(track["duration"]) * fps < cuts[-1] - 1):
            raise ValueError("原声缺失或音频长度不足，请检查全曲起点和 end。")
    draw_panels(args, work, data, fps, cuts)
    movie = encode(work, fps, cuts, args.audio)
    args.output.mkdir()
    for path in [movie, *sorted(work.glob("board-*.jpg"))]:
        print(path.rename(args.output / path.name))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path, help="分镜表 JSON")
    parser.add_argument("output", type=Path, help="新建的审看目录")
    parser.add_argument("--audio", type=Path, help="从全曲第 0 帧开始的原声")
    parser.add_argument("--font", help="中文字体路径")
    parser.add_argument("--clean", action="store_true", help="视频隐藏说明栏，保留总览图")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("输出目录已存在，请换用新版本目录。")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
            build(args, Path(temp))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
