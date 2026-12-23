"""Optional local asset builder; Pillow required only for regenerating the banner."""
from pathlib import Path
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 960, 232
NAVY = (11, 22, 40)
GOLD = (232, 199, 125)
CREAM = (244, 241, 233)
MUTED = (169, 184, 202)


def font(size, bold=False):
    for name in (("DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf") if bold
                 else ("DejaVuSans.ttf", "Arial.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def blend(a, b, t):
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))


def frame(i, n):
    t = i/n
    phase = 2*pi*t
    image = Image.new("RGB", (W,H), NAVY)
    d = ImageDraw.Draw(image)
    for y in range(H):
        shade = blend(NAVY, (22, 39, 62), .24*sin(pi*y/H)**2)
        d.line((0,y,W,y), fill=shade)
    d.rounded_rectangle((1,1,W-2,H-2), radius=18, outline=(53,69,92), width=2)
    # Slow, moving highlight across the top border; no flashing.
    x = 42 + (W-84)*(0.5-0.5*cos(phase))
    d.line((28,22,W-28,22), fill=(55,61,70), width=1)
    d.line((max(28,x-32),22,min(W-28,x+32),22), fill=GOLD, width=2)
    d.text((37,42), "ATHARVA TELKAR", font=font(44,True), fill=CREAM)
    d.text((40,101), "A builder by skill. A strategist by mindset.", font=font(20), fill=GOLD)
    d.text((40,142), "TECHNOLOGY  /  BUSINESS  /  FINANCE", font=font(13,True), fill=MUTED)
    # Three constant-width phrases cycle without changing the identity text.
    phrases=("Think business.", "Build products.", "Create value.")
    segment = int(t*3)
    d.text((40,183), phrases[segment], font=font(19,True), fill=CREAM)
    # A stylized orbit is decorative, not a visual representation of financial data.
    cx,cy=798,116
    for rx,ry in [(122,77),(91,54),(57,31)]:
        d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry), outline=(54,69,88), width=1)
    for j,(rx,ry) in enumerate([(122,77),(91,54),(57,31)]):
        a=phase*(1 if j!=1 else -1)+j*2*pi/3
        px,py=cx+rx*cos(a),cy+ry*sin(a)
        d.ellipse((px-5,py-5,px+5,py+5), fill=GOLD)
        d.line((cx,cy,px,py),fill=(94,85,64),width=1)
    d.ellipse((cx-25,cy-25,cx+25,cy+25),fill=(20,36,58),outline=GOLD,width=1)
    d.text((cx,cy), "AT", font=font(17,True), fill=GOLD, anchor="mm")
    return image


def main():
    # 9.6 seconds: 3.2 seconds per phrase, 80 frames, seamless orbit loop.
    frames=[frame(i,80).quantize(colors=96) for i in range(80)]
    frames[0].save(ROOT/"assets/profile-motion.gif", save_all=True,
                   append_images=frames[1:], duration=120, loop=0,
                   optimize=True, disposal=2)
    frames[0].convert("RGB").save(ROOT/"assets/profile-still.png")


if __name__ == "__main__":
    main()
