#!/usr/bin/env python3
"""gif2fetch: PNG/JPG/GIF/WebP to colored terminal art, with animation."""
import argparse, itertools, os, shutil, subprocess, sys, time
from PIL import Image, ImageOps

from . import __version__

RAMP = " .:-=+*#%@"
RESET = "\x1b[0m"


def color(rgb, mode, bg=False):
    base = 48 if bg else 38
    if mode == "true":
        return f"\x1b[{base};2;{rgb[0]};{rgb[1]};{rgb[2]}m"
    r, g, b = (round(v / 255 * 5) for v in rgb)
    return f"\x1b[{base};5;{16 + 36 * r + 6 * g + b}m"


def render(img, a):
    # terminal cells are about twice as tall as wide
    w = a.width
    h = max(1, round(img.height / img.width * w / 2))
    if a.height and h > a.height:
        h = a.height
        w = max(1, round(img.width / img.height * h * 2))
    rows = 2 if a.blocks else 1
    small = img.resize((w, h * rows), Image.LANCZOS)
    px = small.load()
    lines = []
    for y in range(h):
        out, last = [], None
        for x in range(w):
            if a.blocks:
                top, bot = px[x, y * 2], px[x, y * 2 + 1]
                t, b = top[3] >= 128, bot[3] >= 128
                if t and b:
                    code, ch = color(top, a.color) + color(bot, a.color, True), "▀"
                elif t:
                    code, ch = color(top, a.color), "▀"
                elif b:
                    code, ch = color(bot, a.color), "▄"
                else:
                    code, ch = "", " "
            else:
                r, g, bl, al = px[x, y]
                lum = (0.299 * r + 0.587 * g + 0.114 * bl) / 255
                if a.invert:
                    lum = 1 - lum
                ch = a.chars[int(lum * (len(a.chars) - 1) + 0.5)] if al >= 128 else " "
                code = "" if a.color == "none" or ch == " " else color((r, g, bl), a.color)
                if ch == " ":
                    code = ""
            if code != last:
                out.append(RESET + code)
                last = code
            out.append(ch)
        lines.append("".join(out) + RESET)
    return lines, w


def load(path):
    im = Image.open(path)
    frames = []
    for i in range(getattr(im, "n_frames", 1)):
        im.seek(i)
        im.load()
        ms = im.info.get("duration") or 100
        frames.append((ImageOps.exif_transpose(im.convert("RGBA")), ms / 1000))
    return frames


def fetch_info():
    try:
        r = subprocess.run(["fastfetch", "--logo", "none", "--pipe", "false"],
                           capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit(f"could not run fastfetch: {e}")
    return r.stdout.rstrip("\n").split("\n")


def play(frames, width, info, loops, speed):
    height = max(len(frames[0][0]), len(info))
    # hide cursor, disable line wrap
    sys.stdout.write("\x1b[?25l\x1b[?7l")
    try:
        counter = itertools.count() if loops == 0 else range(loops)
        first = True
        for _ in counter:
            for lines, delay in frames:
                if not first:
                    sys.stdout.write(f"\x1b[{height}F")
                first = False
                for i in range(height):
                    art = lines[i] if i < len(lines) else " " * width
                    side = "   " + info[i] if i < len(info) else ""
                    sys.stdout.write(art + side + RESET + "\x1b[K\n")
                sys.stdout.flush()
                time.sleep(delay / speed)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\x1b[?7h")


def main():
    p = argparse.ArgumentParser(prog="gif2fetch", description=__doc__)
    p.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    p.add_argument("image")
    p.add_argument("-w", "--width", type=int, default=40)
    p.add_argument("-H", "--height", type=int, help="maximum rows")
    p.add_argument("-b", "--blocks", action="store_true", help="half blocks, sharper")
    p.add_argument("-c", "--color", choices=["true", "256", "none"], default="true")
    p.add_argument("--chars", default=RAMP, help="dark to light")
    p.add_argument("-i", "--invert", action="store_true", help="for light themes")
    p.add_argument("-o", "--output", help="save the first frame for fastfetch")
    p.add_argument("-f", "--fetch", action="store_true", help="animate beside fastfetch info")
    p.add_argument("-l", "--loops", type=int, default=0, help="0 = until Ctrl+C")
    p.add_argument("-s", "--speed", type=float, default=1.0)
    a = p.parse_args()
    if a.blocks and a.color == "none":
        p.error("--blocks needs color")
    if a.width < 1 or a.speed <= 0 or not a.chars:
        p.error("width, speed and chars must be non-empty and positive")

    try:
        source = load(a.image)
    except OSError as e:
        sys.exit(f"cannot open image: {e}")
    # keep the art shorter than the terminal so redrawing does not smear
    if not a.height and not a.output and sys.stdout.isatty():
        a.height = max(1, shutil.get_terminal_size().lines - 2)
    if a.output:
        source = source[:1]
    frames, width = [], a.width
    for img, delay in source:
        lines, width = render(img, a)
        frames.append((lines, delay))

    if a.output:
        lines = frames[0][0]
        with open(a.output, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"saved {a.output}. In your fastfetch config.jsonc:\n"
              f'"logo": {{ "type": "file-raw", "source": "{os.path.abspath(a.output)}", '
              f'"width": {width}, "height": {len(lines)} }}')
        return

    info = fetch_info() if a.fetch else []
    if not sys.stdout.isatty() or (len(frames) == 1):
        lines = frames[0][0]
        for i in range(max(len(lines), len(info))):
            art = lines[i] if i < len(lines) else " " * width
            print(art + ("   " + info[i] if i < len(info) else "") + RESET)
        return
    play(frames, width, info, a.loops, a.speed)


if __name__ == "__main__":
    main()
