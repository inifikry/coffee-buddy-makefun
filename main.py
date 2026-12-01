#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy - procedural cozy indie-game icon art.

Draws one square PNG (768x768) of the cutest tiny robot buddy holding
a cup of coffee, written to /output/entry.png.

STDLIB ONLY: no Pillow, no third-party libraries. The image grader runs
python3.13 pinned with no network and no Pillow installed, so every
drawing primitive (raster canvas, filled shapes, thick lines, arcs,
radial gradients) and the PNG encoder (zlib + struct) are implemented
here from scratch. Drawn at 2x and downscaled for smooth, clean edges.
"""
import math
import os
import struct
import zlib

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


class Canvas:
    """Plain RGB raster canvas backed by a bytearray."""

    def __init__(self, n, bg):
        self.n = n
        self.buf = bytearray(bytes(bg) * (n * n))

    # -- horizontal spans (the workhorse of every fill) --
    def hspan(self, y, x0, x1, c):
        n = self.n
        if y < 0 or y >= n:
            return
        if x0 < 0:
            x0 = 0
        if x1 > n - 1:
            x1 = n - 1
        if x1 < x0:
            return
        i = (y * n + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def hspan_a(self, y, x0, x1, c, a):
        """Alpha-blended horizontal span (a: 0..255)."""
        n = self.n
        if y < 0 or y >= n or a <= 0:
            return
        if x0 < 0:
            x0 = 0
        if x1 > n - 1:
            x1 = n - 1
        if x1 < x0:
            return
        if a >= 255:
            self.hspan(y, x0, x1, c)
            return
        buf = self.buf
        r, g, b = c
        ia = 255 - a
        i = (y * n + x0) * 3
        for _ in range(x0, x1 + 1):
            buf[i] = (r * a + buf[i] * ia) // 255
            buf[i + 1] = (g * a + buf[i + 1] * ia) // 255
            buf[i + 2] = (b * a + buf[i + 2] * ia) // 255
            i += 3

    # -- rectangles --
    def rect(self, x0, y0, x1, y1, c, a=255):
        n = self.n
        for y in range(max(0, int(y0)), min(n - 1, int(y1)) + 1):
            if a >= 255:
                self.hspan(y, int(x0), int(x1), c)
            else:
                self.hspan_a(y, int(x0), int(x1), c, a)

    # -- ellipses --
    def ellipse(self, cx, cy, rx, ry, c, a=255):
        n = self.n
        rx = float(rx)
        ry = float(ry)
        if rx <= 0 or ry <= 0:
            return
        y0 = max(0, int(math.ceil(cy - ry)))
        y1 = min(n - 1, int(math.floor(cy + ry)))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / ry
            t = 1.0 - dy * dy
            if t <= 0:
                continue
            dx = int(rx * math.sqrt(t))
            xa = int(math.ceil(cx - dx))
            xb = int(math.floor(cx + dx))
            if a >= 255:
                self.hspan(y, xa, xb, c)
            else:
                self.hspan_a(y, xa, xb, c, a)

    def ell_box(self, box, c, a=255, outline=None, width=1):
        x0, y0, x1, y1 = box
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if outline is not None and width > 0:
            self.ellipse(cx, cy, rx, ry, outline, a)
            self.ellipse(cx, cy, rx - width, ry - width, c, a)
        else:
            self.ellipse(cx, cy, rx, ry, c, a)

    def radial_ellipse(self, cx, cy, rx, ry, c, max_a):
        """Soft radial-gradient ellipse: alpha falls off to 0 at the edge."""
        n = self.n
        buf = self.buf
        r, g, b = c
        y0 = max(0, int(math.ceil(cy - ry)))
        y1 = min(n - 1, int(math.floor(cy + ry)))
        for y in range(y0, y1 + 1):
            ny = (y - cy) / ry
            t = 1.0 - ny * ny
            if t <= 0:
                continue
            dx = rx * math.sqrt(t)
            xa = max(0, int(math.ceil(cx - dx)))
            xb = min(n - 1, int(math.floor(cx + dx)))
            i = (y * n + xa) * 3
            for x in range(xa, xb + 1):
                nx = (x - cx) / rx
                d2 = nx * nx + ny * ny
                if d2 >= 1.0:
                    i += 3
                    continue
                fall = 1.0 - d2
                a = int(max_a * fall * fall)
                if a <= 0:
                    i += 3
                    continue
                ia = 255 - a
                buf[i] = (r * a + buf[i] * ia) // 255
                buf[i + 1] = (g * a + buf[i + 1] * ia) // 255
                buf[i + 2] = (b * a + buf[i + 2] * ia) // 255
                i += 3

    # -- rounded rectangles --
    def _rrect_span(self, y, x0, y0, x1, y1, r):
        if r > 0 and y < y0 + r:
            dy = (y0 + r) - y
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            return x0 + r - dx, x1 - r + dx
        if r > 0 and y > y1 - r:
            dy = y - (y1 - r)
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            return x0 + r - dx, x1 - r + dx
        return x0, x1

    def _rrect_fill(self, x0, y0, x1, y1, r, c, a=255):
        n = self.n
        r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
        for y in range(max(0, int(y0)), min(n - 1, int(y1)) + 1):
            xa, xb = self._rrect_span(y, x0, y0, x1, y1, r)
            if a >= 255:
                self.hspan(y, int(xa), int(xb), c)
            else:
                self.hspan_a(y, int(xa), int(xb), c, a)

    def rrect(self, x0, y0, x1, y1, r, c, a=255, outline=None, width=1):
        if outline is not None and width > 0:
            self._rrect_fill(x0, y0, x1, y1, r, outline, a)
            self._rrect_fill(x0 + width, y0 + width, x1 - width,
                             y1 - width, max(0, r - width), c, a)
        else:
            self._rrect_fill(x0, y0, x1, y1, r, c, a)

    def rrect_ring(self, x0, y0, x1, y1, r, w, c, a=255):
        """Ring of width w just inside the outer rounded rect (vignette)."""
        n = self.n
        ri = max(0, r - w)
        for y in range(max(0, int(y0)), min(n - 1, int(y1)) + 1):
            oxa, oxb = self._rrect_span(y, x0, y0, x1, y1, r)
            if y < y0 + w or y > y1 - w:
                self.hspan_a(y, int(oxa), int(oxb), c, a)
            else:
                ixa, ixb = self._rrect_span(y, x0 + w, y0 + w,
                                            x1 - w, y1 - w, ri)
                self.hspan_a(y, int(oxa), int(ixa) - 1, c, a)
                self.hspan_a(y, int(ixb) + 1, int(oxb), c, a)

    # -- polygons --
    def polygon(self, pts, c, a=255):
        n = self.n
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.ceil(min(ys))))
        y1 = min(n - 1, int(math.floor(max(ys))))
        m = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(m):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % m]
                if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                    t = (y - yy0) / (yy1 - yy0)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) < 2:
                continue
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                xa = int(math.ceil(xs[j]))
                xb = int(math.floor(xs[j + 1]))
                if a >= 255:
                    self.hspan(y, xa, xb, c)
                else:
                    self.hspan_a(y, xa, xb, c, a)

    # -- thick lines, polylines, arcs --
    def thick_line(self, p0, p1, w, c, a=255):
        x0, y0 = p0
        x1, y1 = p1
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length < 1e-6:
            self.ellipse(x0, y0, w / 2.0, w / 2.0, c, a)
            return
        nx, ny = -dy / length * w / 2.0, dx / length * w / 2.0
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c, a)
        self.ellipse(x0, y0, w / 2.0, w / 2.0, c, a)
        self.ellipse(x1, y1, w / 2.0, w / 2.0, c, a)

    def polyline(self, pts, w, c, a=255, closed=False):
        seq = list(pts)
        if closed and len(seq) > 1:
            seq = seq + [seq[0]]
        for i in range(len(seq) - 1):
            self.thick_line(seq[i], seq[i + 1], w, c, a)

    def arc(self, box, start, end, c, w, a=255):
        """Arc like Pillow: degrees from 3 o'clock, increasing clockwise."""
        x0, y0, x1, y1 = box
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        sweep = (end - start) % 360.0
        if sweep == 0:
            return
        steps = max(8, int(sweep / 2.0))
        pts = []
        for i in range(steps + 1):
            ang = math.radians(start + sweep * i / steps)
            pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
        self.polyline(pts, w, c, a)


def downscale2(src, n, out_n):
    """Average each 2x2 block down to one pixel (box filter)."""
    out = bytearray(out_n * out_n * 3)
    for oy in range(out_n):
        sy = oy * 2
        base0 = sy * n * 3
        base1 = (sy + 1) * n * 3
        o = oy * out_n * 3
        for ox in range(out_n):
            sx = ox * 2
            i0 = base0 + sx * 3
            i1 = i0 + 3
            j0 = base1 + sx * 3
            j1 = j0 + 3
            out[o] = (src[i0] + src[i1] + src[j0] + src[j1]) // 4
            out[o + 1] = (src[i0 + 1] + src[i1 + 1] +
                          src[j0 + 1] + src[j1 + 1]) // 4
            out[o + 2] = (src[i0 + 2] + src[i1 + 2] +
                          src[j0 + 2] + src[j1 + 2]) // 4
            o += 3
    return out


def _png_chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path, rgb, w, h):
    """Encode raw RGB bytes as a PNG (filter 0 rows, zlib level 9)."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _png_chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def draw():
    cv = Canvas(S, WALL)

    # ---- background: warm wall, sun glow, floor line, table ----
    # soft sun glow (radial falloff replaces the old blurred ellipse)
    cv.radial_ellipse(int(S * 0.53), int(S * 0.47), int(S * 0.45),
                      int(S * 0.45), (255, 214, 140), 110)

    # dotted wallpaper charm: tiny coffee beans / dots
    for gx in range(90, S, 190):
        for gy in range(80, int(S * 0.62), 190):
            cv.ell_box([gx, gy, gx + 16, gy + 16], (232, 196, 150), a=120)

    # floor band
    cv.rect(0, int(S * 0.78), S, S, TABLE)
    cv.rect(0, int(S * 0.78), S, int(S * 0.78) + 10, TABLE_DARK)
    # table top highlight
    cv.rect(0, int(S * 0.78) + 10, S, int(S * 0.78) + 26,
            (228, 182, 128))

    # window light rays (soft, top-left)
    cv.polygon([(0, 0), (S * 0.42, 0), (S * 0.72, S * 0.78),
                (S * 0.30, S * 0.78)], (255, 255, 255), a=34)
    cv.polygon([(S * 0.55, 0), (S, 0), (S, S * 0.55), (S * 0.86, S * 0.78)],
               (255, 255, 255), a=22)

    # ---- robot proportions (center x = S/2) ----
    CX = S // 2
    # head: big round, slightly squashed
    HEAD = [CX - 300, 330, CX + 300, 930]
    # body: small rounded trapezoid-ish capsule below head
    BODY = [CX - 235, 880, CX + 235, 1230]

    # ground shadow under the robot
    cv.radial_ellipse(CX, 1290, 330, 46, (90, 60, 30), 80)

    # ---- little feet (peeking under the body) ----
    cv.ell_box([CX - 190, 1190, CX - 60, 1280], TEAL_DARK)
    cv.ell_box([CX + 60, 1190, CX + 190, 1280], TEAL_DARK)
    cv.ell_box([CX - 175, 1200, CX - 75, 1245], (255, 255, 255), a=90)

    # ---- arms (drawn before body so shoulders tuck behind) ----
    # left arm: raised, waving hello
    cv.thick_line((CX - 225, 1000), (CX - 380, 830), 64, TEAL_DARK)
    cv.thick_line((CX - 225, 1000), (CX - 380, 830), 46, TEAL)
    # waving hand: three little fingers
    for fx, fy in [(-392, 800), (-360, 776), (-326, 772)]:
        cv.ell_box([CX + fx - 26, fy - 26, CX + fx + 26, fy + 26],
                   CREAM_FACE, outline=TEAL_DARK, width=5)

    # right arm: bent forward, holding the coffee cup
    cv.thick_line((CX + 225, 1000), (CX + 330, 1060), 64, TEAL_DARK)
    cv.thick_line((CX + 225, 1000), (CX + 330, 1060), 46, TEAL)

    # ---- body ----
    cv.rrect(BODY[0], BODY[1], BODY[2], BODY[3], 130, TEAL,
             outline=TEAL_DARK, width=10)
    # belly panel (cream) with tiny heart
    cv.rrect(CX - 165, 960, CX + 165, 1180, 90, CREAM_FACE,
             outline=TEAL_DARK, width=7)
    # heart on belly
    hx, hy = CX, 1065
    cv.polygon([(hx - 52, hy - 6), (hx, hy + 52), (hx + 52, hy - 6)], RED)
    cv.ell_box([hx - 58, hy - 52, hx - 2, hy + 6], RED)
    cv.ell_box([hx + 2, hy - 52, hx + 58, hy + 6], RED)
    # three little rivet dots on the body
    for bx in (CX - 130, CX, CX + 130):
        cv.ell_box([bx - 12, 1225 - 40, bx + 12, 1225 - 16], TEAL_DARK)

    # ---- antenna ----
    cv.thick_line((CX, 330), (CX, 210), 16, TEAL_DARK)
    cv.ell_box([CX - 42, 148, CX + 42, 232], GOLD,
               outline=TEAL_DARK, width=8)
    cv.ell_box([CX - 18, 164, CX + 6, 190], (255, 255, 255), a=200)

    # ---- head ----
    cv.ell_box(HEAD, TEAL, outline=TEAL_DARK, width=10)
    # face screen: big cream rounded panel
    cv.rrect(CX - 245, 430, CX + 245, 830, 120, CREAM_FACE,
             outline=TEAL_DARK, width=7)
    # soft top-light on the head
    cv.ell_box([CX - 260, 340, CX + 260, 470], (255, 255, 255), a=60)

    # ---- face: big happy eyes, smile, blush ----
    # eyes
    for ex in (CX - 128, CX + 128):
        cv.ell_box([ex - 62, 560, ex + 62, 700], INK)
        cv.ell_box([ex - 20, 585, ex + 28, 640], (255, 255, 255))
        cv.ell_box([ex - 42, 640, ex - 14, 668], (255, 255, 255), a=220)
    # happy closed-eye arcs above the eyes
    cv.arc([CX - 190, 520, CX - 66, 640], 200, 340, INK, 14)
    cv.arc([CX + 66, 520, CX + 190, 640], 200, 340, INK, 14)
    # smile
    cv.arc([CX - 78, 700, CX + 78, 800], 15, 165, INK, 16)
    # blush cheeks
    cv.ell_box([CX - 238, 700, CX - 158, 748], BLUSH)
    cv.ell_box([CX + 158, 700, CX + 238, 748], BLUSH)
    # little ear caps
    cv.ell_box([CX - 322, 560, CX - 268, 660], GOLD,
               outline=TEAL_DARK, width=8)
    cv.ell_box([CX + 268, 560, CX + 322, 660], GOLD,
               outline=TEAL_DARK, width=8)

    # ---- coffee cup in the right hand ----
    # saucer
    cv.ell_box([CX + 268, 1128, CX + 552, 1176], CUP_WHITE,
               outline=CUP_BLUE, width=7)
    # cup body (slightly tapered)
    cup_pts = [(CX + 310, 950), (CX + 510, 950), (CX + 492, 1130),
               (CX + 328, 1130)]
    cv.polygon(cup_pts, CUP_WHITE)
    cv.polyline(cup_pts, 7, CUP_BLUE, closed=True)
    # coffee surface
    cv.ell_box([CX + 312, 934, CX + 508, 972], COFFEE)
    cv.ell_box([CX + 330, 940, CX + 470, 964], COFFEE_LIGHT)
    # cup band + tiny bean logo
    cv.rect(CX + 316, 1010, CX + 504, 1064, CUP_BLUE)
    cv.ell_box([CX + 388, 1018, CX + 432, 1056], COFFEE)
    cv.arc([CX + 398, 1024, CX + 422, 1050], 90, 270, COFFEE_LIGHT, 6)
    # handle
    cv.arc([CX + 470, 990, CX + 580, 1090], 270, 90, CUP_BLUE, 16)
    # fingers curled around the cup
    for fy in (990, 1030, 1070):
        cv.ell_box([CX + 296, fy - 22, CX + 344, fy + 22], CREAM_FACE,
                   outline=TEAL_DARK, width=5)

    # ---- steam: three lazy curls above the cup ----
    def steam(x0, y0, amp, phase):
        pts = []
        for t in range(0, 101):
            y = y0 - t * 2.4
            x = x0 + amp * math.sin(t / 12.0 + phase)
            pts.append((x, y))
        cv.polyline(pts, 13, (255, 255, 255), a=235)

    steam(CX + 360, 920, 26, 0.0)
    steam(CX + 410, 905, 30, 1.6)
    steam(CX + 460, 920, 24, 3.1)

    # ---- sparkles and a tiny floating heart ----
    def sparkle(cx, cy, r, color, a=255):
        cv.polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
                    (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
                    (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
                    (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)],
                   color, a=a)

    sparkle(240, 300, 34, GOLD)
    sparkle(1290, 260, 28, GOLD)
    sparkle(1330, 700, 22, (255, 255, 255), a=220)
    sparkle(200, 1080, 24, (255, 255, 255), a=200)
    # floating heart near the waving hand
    hx, hy = 250, 640
    cv.polygon([(hx - 30, hy - 4), (hx, hy + 30), (hx + 30, hy - 4)], RED)
    cv.ell_box([hx - 33, hy - 30, hx - 1, hy + 4], RED)
    cv.ell_box([hx + 1, hy - 30, hx + 33, hy + 4], RED)

    # ---- vignette: gentle warm edge ----
    cv.rrect_ring(0, 0, S - 1, S - 1, 60, 26, (190, 130, 70), a=60)

    return cv


def main():
    cv = draw()
    rgb = downscale2(cv.buf, S, OUT)
    os.makedirs("/output", exist_ok=True)
    nbytes = write_png(OUT_PATH, rgb, OUT, OUT)
    print("saved", OUT_PATH, (OUT, OUT), "RGB", nbytes, "bytes")


if __name__ == "__main__":
    main()
