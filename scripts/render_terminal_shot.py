#!/usr/bin/env python3
"""Render a readable dark terminal-style PNG. Fixed width, wrapped lines."""
from __future__ import annotations

import argparse
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

MAX_COLS = 96
FONT_SIZE = 16
LINE_H = 22
PAD_X = 16
PAD_Y = 14
TITLE_H = 30
WIDTH = 980


def load_font(size: int = FONT_SIZE):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/usr/share/fonts/truetype/ubuntu/UbuntuMono-R.ttf",
    ):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def wrap_lines(text: str) -> list[str]:
    out: list[str] = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if raw == "":
            out.append("")
            continue
        # keep leading prompt markers readable when wrapping
        prefix = ""
        body = raw
        if raw.startswith("$ "):
            prefix = "$ "
            body = raw[2:]
        chunks = textwrap.wrap(
            body,
            width=MAX_COLS - len(prefix),
            replace_whitespace=False,
            drop_whitespace=False,
            break_long_words=True,
            break_on_hyphens=False,
        ) or [""]
        out.append(prefix + chunks[0])
        for c in chunks[1:]:
            out.append(("  " if prefix else "") + c)
    return out


def line_color(line: str) -> tuple[int, int, int]:
    s = line.strip()
    if s.startswith("$") or s.startswith("ubuntu@"):
        return (80, 250, 123)
    if any(x in line for x in ("Error", "error", "CrashLoop", "500", "0/1", "Internal Server")):
        return (255, 121, 121)
    if "1/1" in line and "Running" in line:
        return (166, 226, 46)
    if '"status": "ok"' in line or '"status":"ok"' in line or "successfully" in line.lower():
        return (166, 226, 46)
    if s.startswith("#") or s.startswith("---"):
        return (139, 233, 253)
    return (230, 230, 230)


def render(text: str, out: Path, title: str | None = None) -> None:
    font = load_font()
    lines = wrap_lines(text)
    title_text = f"ubuntu@minikube — {title}" if title else "ubuntu@minikube"
    height = TITLE_H + PAD_Y * 2 + LINE_H * (len(lines) + 1)
    img = Image.new("RGB", (WIDTH, height), (24, 24, 24))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, WIDTH, TITLE_H], fill=(45, 45, 45))
    draw.ellipse([12, 8, 22, 18], fill=(255, 95, 86))
    draw.ellipse([28, 8, 38, 18], fill=(255, 189, 46))
    draw.ellipse([44, 8, 54, 18], fill=(39, 201, 63))
    draw.text((70, 7), title_text, fill=(200, 200, 200), font=font)

    y = TITLE_H + PAD_Y
    for line in lines:
        draw.text((PAD_X, y), line, fill=line_color(line), font=font)
        y += LINE_H

    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
    print(f"wrote {out} ({WIDTH}x{height})")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("infile")
    ap.add_argument("outfile")
    ap.add_argument("--title", default=None)
    args = ap.parse_args()
    text = Path(args.infile).read_text(encoding="utf-8", errors="replace")
    render(text, Path(args.outfile), args.title)


if __name__ == "__main__":
    main()
