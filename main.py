#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy - procedural cozy indie-game icon art.

Draws one square PNG (768x768) of the cutest tiny robot buddy holding
a cup of coffee, written to /output/entry.png. Pure Pillow drawing:
no external assets, no network. Drawn at 2x and downscaled for
smooth, clean edges.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

S = 1536          # supersampled canvas size
OUT = 768         # final output size
OUT_PATH = "/output/entry.png"

# Warm cozy palette
CREAM = (255, 244, 224)
CREAM_DARK = (247, 226, 196)
WALL = (255, 238, 210)
TABLE = (214, 164, 110)
TABLE_DARK = (190, 138, 88)
TEAL = (94, 190, 178)
TEAL_DARK = (58, 148, 138)
TEAL_LIGHT = (140, 216, 206)
MINT = (168, 226, 214)
CREAM_FACE = (255, 251, 240)
INK = (64, 52, 44)
COFFEE = (122, 74, 43)
COFFEE_LIGHT = (166, 110, 66)
CUP_WHITE = (255, 252, 246)
CUP_BLUE = (126, 196, 222)
BLUSH = (255, 150, 150)
GOLD = (255, 190, 92)
RED = (235, 96, 84)

img = Image.new("RGB", (S, S), WALL)
d = ImageDraw.Draw(img, "RGBA")


def rr(box, rad, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=rad, fill=fill, outline=outline, width=width)


def ell(box, fill=None, outline=None, width=1):
    d.ellipse(box, fill=fill, outline=outline, width=width)


def poly(points, fill=None, outline=None):
    d.polygon(points, fill=fill, outline=outline)


def arc(box, start, end, fill, width):
    d.arc(box, start=start, end=end, fill=fill, width=width)


def soft_shadow(cx, cy, rx, ry, alpha=70):
    """Soft elliptical shadow on its own layer, blurred."""
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(90, 60, 30, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(18))
    img.paste(layer, (0, 0), layer)


# ---- background: warm wall, sun glow, floor line, table ----
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse([S * 0.08, S * 0.02, S * 0.98, S * 0.92],
           fill=(255, 214, 140, 110))
glow = glow.filter(ImageFilter.GaussianBlur(90))
img.paste(glow, (0, 0), glow)

# dotted wallpaper charm: tiny coffee beans / dots
for gx in range(90, S, 190):
    for gy in range(80, int(S * 0.62), 190):
        ell([gx, gy, gx + 16, gy + 16], fill=(232, 196, 150, 120))

# floor band
d.rectangle([0, int(S * 0.78), S, S], fill=TABLE)
d.rectangle([0, int(S * 0.78), S, int(S * 0.78) + 10], fill=TABLE_DARK)
# table top highlight
d.rectangle([0, int(S * 0.78) + 10, S, int(S * 0.78) + 26],
            fill=(228, 182, 128))

# window light rays (soft, top-left)
rays = Image.new("RGBA", (S, S), (0, 0, 0, 0))
rd = ImageDraw.Draw(rays)
rd.polygon([(0, 0), (S * 0.42, 0), (S * 0.72, S * 0.78), (S * 0.30, S * 0.78)],
           fill=(255, 255, 255, 34))
rd.polygon([(S * 0.55, 0), (S, 0), (S, S * 0.55), (S * 0.86, S * 0.78)],
           fill=(255, 255, 255, 22))
img.paste(rays, (0, 0), rays)

# ---- robot proportions (center x = S/2) ----
CX = S // 2
# head: big round, slightly squashed
HEAD = [CX - 300, 330, CX + 300, 930]
# body: small rounded trapezoid-ish capsule below head
BODY = [CX - 235, 880, CX + 235, 1230]

# ground shadow under the robot
soft_shadow(CX, 1290, 330, 46, alpha=80)

# ---- little feet (peeking under the body) ----
ell([CX - 190, 1190, CX - 60, 1280], fill=TEAL_DARK)
ell([CX + 60, 1190, CX + 190, 1280], fill=TEAL_DARK)
ell([CX - 175, 1200, CX - 75, 1245], fill=(255, 255, 255, 90))

# ---- arms (drawn before body so shoulders tuck behind) ----
# left arm: raised, waving hello
d.line([(CX - 225, 1000), (CX - 380, 830)], fill=TEAL_DARK, width=64)
d.line([(CX - 225, 1000), (CX - 380, 830)], fill=TEAL, width=46)
# waving hand: three little fingers
for fx, fy in [(-392, 800), (-360, 776), (-326, 772)]:
    ell([CX + fx - 26, fy - 26, CX + fx + 26, fy + 26], fill=CREAM_FACE,
        outline=TEAL_DARK, width=5)

# right arm: bent forward, holding the coffee cup
d.line([(CX + 225, 1000), (CX + 330, 1060)], fill=TEAL_DARK, width=64)
d.line([(CX + 225, 1000), (CX + 330, 1060)], fill=TEAL, width=46)

# ---- body ----
rr(BODY, 130, fill=TEAL, outline=TEAL_DARK, width=10)
# belly panel (cream) with tiny heart
rr([CX - 165, 960, CX + 165, 1180], 90, fill=CREAM_FACE,
   outline=TEAL_DARK, width=7)
# heart on belly
hx, hy = CX, 1065
poly([(hx - 52, hy - 6), (hx, hy + 52), (hx + 52, hy - 6)],
     fill=RED)
ell([hx - 58, hy - 52, hx - 2, hy + 6], fill=RED)
ell([hx + 2, hy - 52, hx + 58, hy + 6], fill=RED)
# three little rivet dots on the body
for bx in (CX - 130, CX, CX + 130):
    ell([bx - 12, 1225 - 40, bx + 12, 1225 - 16], fill=TEAL_DARK)

# ---- antenna ----
d.line([(CX, 330), (CX, 210)], fill=TEAL_DARK, width=16)
ell([CX - 42, 148, CX + 42, 232], fill=GOLD, outline=TEAL_DARK, width=8)
ell([CX - 18, 164, CX + 6, 190], fill=(255, 255, 255, 200))

# ---- head ----
ell(HEAD, fill=TEAL, outline=TEAL_DARK, width=10)
# face screen: big cream rounded panel
rr([CX - 245, 430, CX + 245, 830], 120, fill=CREAM_FACE,
   outline=TEAL_DARK, width=7)
# soft top-light on the head
ell([CX - 260, 340, CX + 260, 470], fill=(255, 255, 255, 60))

# ---- face: big happy eyes, smile, blush ----
# eyes
for ex in (CX - 128, CX + 128):
    ell([ex - 62, 560, ex + 62, 700], fill=INK)
    ell([ex - 20, 585, ex + 28, 640], fill=(255, 255, 255))
    ell([ex - 42, 640, ex - 14, 668], fill=(255, 255, 255, 220))
# happy closed-eye arcs above the eyes
arc([CX - 190, 520, CX - 66, 640], 200, 340, INK, 14)
arc([CX + 66, 520, CX + 190, 640], 200, 340, INK, 14)
# smile
arc([CX - 78, 700, CX + 78, 800], 15, 165, INK, 16)
# blush cheeks
ell([CX - 238, 700, CX - 158, 748], fill=BLUSH)
ell([CX + 158, 700, CX + 238, 748], fill=BLUSH)
# little ear caps
ell([CX - 322, 560, CX - 268, 660], fill=GOLD, outline=TEAL_DARK, width=8)
ell([CX + 268, 560, CX + 322, 660], fill=GOLD, outline=TEAL_DARK, width=8)

# ---- coffee cup in the right hand ----
CUP = [CX + 300, 940, CX + 520, 1140]
# saucer
ell([CX + 268, 1128, CX + 552, 1176], fill=CUP_WHITE,
    outline=CUP_BLUE, width=7)
# cup body (slightly tapered)
cup_pts = [(CX + 310, 950), (CX + 510, 950), (CX + 492, 1130),
           (CX + 328, 1130)]
poly(cup_pts, fill=CUP_WHITE)
d.line(cup_pts + [cup_pts[0]], fill=CUP_BLUE, width=7, joint="curve")
# coffee surface
ell([CX + 312, 934, CX + 508, 972], fill=COFFEE)
ell([CX + 330, 940, CX + 470, 964], fill=COFFEE_LIGHT)
# cup band + tiny bean logo
d.rectangle([CX + 316, 1010, CX + 504, 1064], fill=CUP_BLUE)
ell([CX + 388, 1018, CX + 432, 1056], fill=COFFEE)
arc([CX + 398, 1024, CX + 422, 1050], 90, 270, COFFEE_LIGHT, 6)
# handle
arc([CX + 470, 990, CX + 580, 1090], 270, 90, CUP_BLUE, 16)
# fingers curled around the cup
for fy in (990, 1030, 1070):
    ell([CX + 296, fy - 22, CX + 344, fy + 22], fill=CREAM_FACE,
        outline=TEAL_DARK, width=5)

# ---- steam: three lazy curls above the cup ----
def steam(x0, y0, amp, phase):
    pts = []
    for t in range(0, 101):
        y = y0 - t * 2.4
        x = x0 + amp * math.sin(t / 12.0 + phase)
        pts.append((x, y))
    d.line(pts, fill=(255, 255, 255, 235), width=13, joint="curve")


steam(CX + 360, 920, 26, 0.0)
steam(CX + 410, 905, 30, 1.6)
steam(CX + 460, 920, 24, 3.1)

# ---- sparkles and a tiny floating heart ----
def sparkle(cx, cy, r, color):
    poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
          (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
          (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
          (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)], fill=color)


sparkle(240, 300, 34, GOLD)
sparkle(1290, 260, 28, GOLD)
sparkle(1330, 700, 22, (255, 255, 255, 220))
sparkle(200, 1080, 24, (255, 255, 255, 200))
# floating heart near the waving hand
hx, hy = 250, 640
poly([(hx - 30, hy - 4), (hx, hy + 30), (hx + 30, hy - 4)], fill=RED)
ell([hx - 33, hy - 30, hx - 1, hy + 4], fill=RED)
ell([hx + 1, hy - 30, hx + 33, hy + 4], fill=RED)

# ---- vignette: gentle warm edge ----
vig = Image.new("RGBA", (S, S), (0, 0, 0, 0))
vd = ImageDraw.Draw(vig)
vd.rounded_rectangle([0, 0, S, S], radius=60,
                     outline=(190, 130, 70, 60), width=26)
img.paste(vig, (0, 0), vig)

# ---- save ----
final = img.convert("RGB").resize((OUT, OUT), Image.LANCZOS)
os.makedirs("/output", exist_ok=True)
final.save(OUT_PATH, format="PNG", optimize=True)
print("saved", OUT_PATH, final.size, final.mode)
