"""Render a looping pixel animation over the supplied static city backdrop."""
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FRAMES = 80
STARS = [(145, 39), (279, 63), (401, 24), (519, 32), (692, 17),
         (842, 68), (1002, 49), (1110, 83), (1183, 16)]


def frame(backdrop, i):
    scene = backdrop.copy()
    pen = ImageDraw.Draw(scene)
    if i % 10 < 5:
        pen.rectangle((365, 218, 377, 221), "#51faff")
    for j, (x, y) in enumerate(STARS):
        phase = 2 * pi * ((2 + j % 3) * i / FRAMES + j * .37)
        radius = round((1 + cos(phase)) ** 2)
        pen.line((x-radius, y, x+radius, y), "#cdbeff")
        pen.line((x, y-radius, x, y+radius), "#fff2d9")
    for start, x, y in [(6, 630, 5), (49, 1031, 13)]:
        age = i - start
        if 0 <= age < 16:
            for j, color in enumerate(("#fff5ec", "#fac9f0", "#b099ec", "#866cd7")):
                t = age - j
                if 0 <= t < 13:
                    px, py = x - 9*t, y + 3*t
                    pen.line((px, py, px+9, py-3), color, 2)
    # Short glints drift across the sun's reflection.
    for j in range(12):
        phase = 2 * pi * (i / FRAMES * 3 + .29*j)
        x = 852 + round(20 * sin(phase + j) + 8 * cos(phase))
        y = 250 + j * 5
        pen.line((x, y, x + round(7 + 6*sin(phase)), y), "#ffdfa1", 2)
    return scene


def main():
    with Image.open(ASSETS / "profile-still.png") as source:
        backdrop = source.convert("RGB").resize((1200, 400), Image.Resampling.LANCZOS)
    # Use one palette across frames to keep the skyline still and encode only deltas.
    palette = frame(backdrop, 0).quantize(256)
    frames = [frame(backdrop, i).quantize(palette=palette, dither=Image.Dither.NONE)
              for i in range(FRAMES)]
    frames[0].save(ASSETS / "profile-motion.gif", save_all=True, append_images=frames[1:],
                   duration=100, loop=0, disposal=1, optimize=True)


if __name__ == "__main__":
    main()
