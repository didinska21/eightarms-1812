#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot: an octopus chef running a busy ramen counter.
Drawn 100% with the Python standard library.
Renders at 2x and box-downscales to a deterministic 1024x1024 PNG."""
import math, os, struct, zlib

SS = 2
W = 1024 * SS
H = 1024 * SS

def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))

class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)
        self.seed = 1234567

    def rnd(self):
        self.seed = (self.seed * 1103515245 + 12345) & 0x7FFFFFFF
        return self.seed / 0x7FFFFFFF

    def _span(self, y, x0, x1, col, alpha=255):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0); x1 = min(W - 1, x1)
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.buf[i:i + n * 3] = bytes(col) * n
        else:
            a = alpha / 255.0; b = 1.0 - a
            r, g, bl = col
            buf = self.buf
            for k in range(i, i + n * 3, 3):
                buf[k] = int(buf[k] * b + r * a)
                buf[k + 1] = int(buf[k + 1] * b + g * a)
                buf[k + 2] = int(buf[k + 2] * b + bl * a)

    def vgrad(self, y0, y1, top, bottom):
        y0i, y1i = int(y0 * SS), int(y1 * SS)
        for y in range(max(0, y0i), min(H, y1i)):
            t = (y - y0i) / max(1, y1i - y0i)
            col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self._span(y, 0, W - 1, col)

    def rect(self, x, y, w, h, col, alpha=255):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, int(x * SS), int((x + w) * SS) - 1, col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=255):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), col, alpha)

    def circle(self, cx, cy, r, col, alpha=255):
        self.ellipse(cx, cy, r, r, col, alpha)

    def rrect(self, x, y, w, h, r, col, alpha=255):
        self.rect(x + r, y, w - 2 * r, h, col, alpha)
        self.rect(x, y + r, w, h - 2 * r, col, alpha)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col, alpha)

    def poly(self, pts, col, alpha=255):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(p)):
                x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i]), int(xs[i + 1]), col, alpha)

    def line(self, x1, y1, x2, y2, w, col, alpha=255):
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L * w / 2, dx / L * w / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, alpha)
        self.circle(x1, y1, w / 2, col, alpha)
        self.circle(x2, y2, w / 2, col, alpha)

    def curve(self, p0, p1, p2, w, col, alpha=255, taper=0.0):
        steps = 60
        prev = None
        for i in range(steps + 1):
            t = i / steps
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            r = w / 2 * (1 - taper * t)
            self.circle(x, y, max(0.6, r), col, alpha)
            prev = (x, y)

    def arc(self, cx, cy, rx, ry, a0, a1, w, col, alpha=255):
        steps = 70
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a), w / 2, col, alpha)

    def speckles(self, x, y, w, h, n, rmin, rmax, col, alpha=255):
        for _ in range(n):
            self.circle(x + self.rnd() * w, y + self.rnd() * h,
                        rmin + self.rnd() * (rmax - rmin), col, alpha)

    def save(self, path):
        out = bytearray(1024 * 1024 * 3)
        buf = self.buf
        for y in range(1024):
            r0 = (2 * y) * W * 3
            r1 = (2 * y + 1) * W * 3
            o = y * 1024 * 3
            for x in range(1024):
                i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
                out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
                out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
                out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
        raw = bytearray()
        for y in range(1024):
            raw.append(0)
            raw += out[y * 3072:(y + 1) * 3072]
        def chunk(tag, data):
            c = struct.pack(">I", len(data)) + tag + data
            return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(png)
        return len(png)

def steam(cv, x, y, s=1.0):
    for dx in (-26, 0, 26):
        cv.curve((x + dx * s, y), (x + (dx - 22) * s, y - 52 * s),
                 (x + (dx + 8) * s, y - 104 * s), 13 * s, C("#ffffff"), 150)

def bowl(cv, x, y, r, broth="#e8a33d"):
    cv.ellipse(x, y + r * 0.52, r * 0.42, r * 0.16, C("#3a1c10"), 90)
    cv.poly([(x - r, y), (x + r, y), (x + r * 0.62, y + r * 0.78), (x - r * 0.62, y + r * 0.78)], C("#28418c"))
    cv.ellipse(x, y + r * 0.78, r * 0.62, r * 0.18, C("#1c2f66"))
    cv.ellipse(x, y, r, r * 0.30, C("#f4ead8"))
    cv.ellipse(x, y, r * 0.86, r * 0.23, C(broth))
    cv.ellipse(x - r * 0.34, y - r * 0.02, r * 0.20, r * 0.13, C("#ffffff"))       # egg
    cv.circle(x - r * 0.34, y - r * 0.02, r * 0.10, C("#f59b23"))
    cv.circle(x + r * 0.36, y, r * 0.16, C("#ffffff"))                              # narutomaki
    cv.arc(x + r * 0.36, y, r * 0.09, r * 0.09, 0, 5.2, r * 0.05, C("#ef7d9b"))
    for i in range(5):                                                              # noodle swirls
        cv.arc(x - r * 0.1 + i * r * 0.09, y + r * 0.05, r * 0.10, r * 0.05,
               3.4, 6.0, r * 0.045, C("#f7d774"))
    cv.speckles(x - r * 0.7, y - r * 0.14, r * 1.4, r * 0.24, 16, 2.2, 3.6, C("#57a64b"))

def draw(cv):
    # Scene: giant octopus centre, eight arms radial, each with its own job.
    # --- warm kitchen: dark wall, noren, lanterns, shelf ---
    cv.vgrad(0, 800, C("#4a2c20"), C("#6e3b22"))
    cv.vgrad(800, 1024, C("#8a5a2b"), C("#5f3a17"))
    for i in range(5):
        cv.rect(i * 208 + 6, 0, 196, 118, C("#28418c"))
        cv.circle(i * 208 + 104, 58, 30, C("#f4ead8"), 235)
        cv.circle(i * 208 + 104, 58, 17, C("#28418c"))
    cv.rect(0, 118, 1024, 10, C("#3a1c10"))
    for lx in (150, 512, 874):  # paper lanterns with glow
        cv.circle(lx, 208, 104, C("#ffb84d"), 52)
        cv.line(lx, 128, lx, 152, 6, C("#2b1a10"))
        cv.ellipse(lx, 212, 62, 58, C("#f28c3c"))
        cv.ellipse(lx, 212, 62, 58, C("#f7a94f"), 0)
        for k in (-38, -19, 0, 19, 38):
            cv.arc(lx, 212, 62, 58, math.radians(90 + k), math.radians(270 - k), 4, C("#c96a24"), 160)
        cv.ellipse(lx - 18, 192, 26, 34, C("#ffd98a"), 190)
        cv.rect(lx - 20, 146, 40, 12, C("#7c431e")); cv.rect(lx - 20, 266, 40, 12, C("#7c431e"))
    cv.rect(36, 330, 230, 14, C("#5f3a17"))  # left shelf jars
    for jx, jc in [(70, "#d64541"), (126, "#57a64b"), (182, "#f2c14e"), (232, "#e8e0cc")]:
        cv.rrect(jx - 22, 272, 44, 58, 10, C(jc)); cv.rect(jx - 24, 262, 48, 12, C("#7c431e"))
    cv.rect(758, 330, 230, 14, C("#5f3a17"))  # right shelf bowls
    for bx in (806, 884, 956):
        cv.poly([(bx - 34, 300), (bx + 34, 300), (bx + 20, 330), (bx - 20, 330)], C("#f4ead8"))
        cv.ellipse(bx, 300, 34, 9, C("#28418c"))

    # ================= 8 ARMS (drawn first, head on top) =================
    arms = [
        ((345, 500), (205, 470), (212, 600)),    # 1 stir the pot
        ((330, 415), (180, 320), (208, 398)),    # 2 lift noodles
        ((340, 600), (150, 660), (128, 742)),    # 3 pour broth kettle
        ((405, 690), (300, 815), (338, 848)),    # 4 serve a bowl
        ((625, 700), (745, 845), (828, 872)),    # 5 wipe counter
        ((685, 605), (855, 620), (878, 688)),    # 6 egg + naruto plate
        ((695, 505), (850, 610), (745, 742)),    # 7 ring the bell
        ((685, 410), (855, 320), (878, 388)),    # 8 pour tea
    ]
    for w, col in [(70, C("#8e2f28")), (56, C("#e4573d"))]:
        for p0, p1, p2 in arms:
            cv.curve(p0, p1, p2, w, col)
    for p0, p1, p2 in arms:  # suckers
        for t in (0.35, 0.55, 0.75, 0.92):
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            cv.circle(x, y + 12, 8, C("#ffd9c4"), 220)

    # ================= HEAD + BODY =================
    cv.ellipse(512, 742, 205, 150, C("#8e2f28"))
    cv.ellipse(512, 730, 205, 150, C("#e4573d"))
    cv.poly([(408, 640), (616, 640), (656, 852), (368, 852)], C("#f7f1e2"))  # apron
    cv.poly([(408, 640), (616, 640), (626, 700), (398, 700)], C("#e8dcc2"))
    cv.circle(512, 768, 34, C("#d64541")); cv.circle(512, 768, 20, C("#f7f1e2"))  # apron crest
    cv.ellipse(512, 408, 238, 226, C("#8e2f28"))
    cv.ellipse(512, 396, 238, 226, C("#ef6a4a"))
    cv.ellipse(440, 300, 150, 118, C("#f78a63"), 200)
    for sx, sy, sr in [(368, 330, 20), (640, 300, 16), (672, 420, 22), (352, 452, 15), (596, 222, 13)]:
        cv.circle(sx, sy, sr, C("#d64541"), 150)
    # hachimaki headband + fluttering tails
    cv.poly([(706, 268), (806, 214), (820, 262), (724, 316)], C("#f7f1e2"))
    cv.poly([(712, 312), (812, 300), (806, 348), (720, 352)], C("#e8dcc2"))
    cv.poly([(282, 300), (742, 300), (748, 366), (276, 366)], C("#f7f1e2"))
    cv.poly([(282, 300), (742, 300), (744, 322), (280, 322)], C("#ffffff"))
    cv.circle(512, 333, 27, C("#d64541"))
    # focused face: eyes locked down-left on the pot, set mouth, sweat drop
    for ex in (438, 578):
        cv.ellipse(ex, 452, 42, 48, C("#ffffff"))
        cv.circle(ex - 14, 466, 19, C("#26221e"))
        cv.circle(ex - 20, 458, 7, C("#ffffff"))
    cv.line(392, 392, 478, 416, 15, C("#8e2f28"))
    cv.line(632, 392, 546, 416, 15, C("#8e2f28"))
    cv.arc(512, 548, 30, 20, math.radians(15), math.radians(165), 9, C("#8e2f28"))
    cv.ellipse(392, 530, 34, 20, C("#f28c7a"), 170)
    cv.ellipse(632, 530, 34, 20, C("#f28c7a"), 170)
    cv.poly([(700, 400), (724, 448), (700, 472), (676, 448)], C("#7fd4de"))  # sweat
    cv.circle(700, 452, 16, C("#a8e4ee"))

    # ================= PROPS AT EACH ARM'S END =================
    # 1+2: the great pot, ladle stirring, noodles lifted high
    cv.ellipse(198, 756, 158, 40, C("#3a1c10"), 100)
    cv.poly([(52, 648), (344, 648), (316, 786), (80, 786)], C("#5a6068"))
    cv.poly([(52, 648), (344, 648), (336, 700), (60, 700)], C("#7d858f"))
    cv.ellipse(198, 648, 146, 38, C("#3c4148"))
    cv.ellipse(198, 644, 132, 32, C("#e8a33d"))
    cv.speckles(92, 626, 212, 34, 26, 3, 6, C("#f7c65c"))
    cv.speckles(100, 630, 196, 28, 14, 2.2, 3.6, C("#57a64b"))
    steam(cv, 198, 606, 1.15)
    cv.line(212, 600, 262, 660, 13, C("#8a5a2b"))            # ladle handle
    cv.ellipse(272, 668, 26, 15, C("#c8ccd2"))
    for i in range(9):                                       # lifted noodle strands
        x = 128 + i * 11
        cv.curve((x + 44, 398), (x + 26, 500), (x, 622), 6, C("#f7d774"))
    cv.line(150, 420, 262, 352, 9, C("#5f3a17"))             # chopsticks
    cv.line(166, 438, 282, 382, 9, C("#7c4a1e"))
    # 3: kettle pouring broth into a waiting bowl
    cv.ellipse(128, 742, 58, 48, C("#28418c"))
    cv.ellipse(112, 722, 34, 26, C("#3d5cb0"))
    cv.poly([(168, 716), (226, 762), (196, 786), (150, 752)], C("#28418c"))  # spout
    cv.arc(128, 700, 40, 30, math.radians(180), math.radians(360), 10, C("#1c2f66"))
    cv.curve((212, 776), (196, 820), (178, 852), 9, C("#f2b04e"))            # broth stream
    # 8: teapot pouring tea into a cup on its stand
    cv.rect(806, 540, 168, 14, C("#5f3a17")); cv.rect(876, 554, 14, 60, C("#5f3a17"))
    cv.ellipse(878, 388, 62, 50, C("#3e8e5a"))
    cv.ellipse(860, 366, 36, 26, C("#57a64b"))
    cv.poly([(824, 372), (762, 420), (792, 444), (838, 410)], C("#3e8e5a"))
    cv.arc(878, 342, 42, 30, math.radians(180), math.radians(360), 11, C("#2c6b42"))
    cv.curve((770, 430), (798, 478), (842, 502), 11, C("#e0a44a"))            # tea stream
    cv.poly([(812, 500), (896, 500), (882, 540), (826, 540)], C("#f4ead8"))  # cup
    cv.ellipse(854, 500, 42, 11, C("#c98a3d"))
    # 6: plate of egg halves + narutomaki
    cv.ellipse(878, 716, 86, 26, C("#f4ead8")); cv.ellipse(878, 710, 86, 26, C("#ffffff"))
    for ex in (836, 884):
        cv.ellipse(ex, 698, 26, 19, C("#ffffff")); cv.circle(ex, 698, 12, C("#f59b23"))
    cv.circle(930, 700, 17, C("#ffffff")); cv.arc(930, 700, 10, 10, 0, 5.2, 5, C("#ef7d9b"))
    # 7: service bell, just rung
    cv.ellipse(745, 800, 52, 18, C("#8a6a1e"))
    cv.ellipse(745, 782, 44, 32, C("#f2c14e")); cv.ellipse(729, 766, 20, 14, C("#ffe08a"))
    cv.circle(745, 748, 9, C("#c9962b"))
    for r in (66, 88):
        cv.arc(745, 776, r, r * 0.8, math.radians(-140), math.radians(-40), 6, C("#ffd98a"), 210)

    for gx, gy in [(212, 600), (208, 398), (878, 688), (745, 742)]:
        cv.circle(gx, gy, 20, C("#8e2f28")); cv.circle(gx, gy, 15, C("#ef6a4a"))
    # ================= COUNTER + SERVED BOWLS =================
    cv.rect(0, 800, 1024, 224, C("#8a5a2b"))
    cv.rect(0, 800, 1024, 26, C("#b07a36"))
    for i in range(6):
        cv.rect(30 + i * 172, 856, 140, 140, C("#7c4a1e"))
        cv.rect(42 + i * 172, 868, 116, 116, C("#8a5a2b"))
    bowl(cv, 178, 862, 92)          # broth bowl (arm 3's target)
    steam(cv, 178, 838, 0.8)
    bowl(cv, 512, 892, 108)         # hero bowl centre-front
    steam(cv, 512, 862, 1.0)
    bowl(cv, 338, 848, 66)          # arm 4 serving this one forward
    steam(cv, 338, 826, 0.65)
    # arms 4+5 redrawn over the counter so the jobs read
    for w, col in [(64, C("#8e2f28")), (50, C("#e4573d"))]:
        cv.curve((405, 760), (295, 815), (292, 852), w, col)
        cv.curve((640, 770), (760, 838), (830, 842), w, col)
    cv.circle(292, 852, 22, C("#8e2f28")); cv.circle(292, 852, 16, C("#ef6a4a"))
    # 5: wiping cloth + shine arcs on the counter top
    cv.poly([(782, 818), (874, 806), (894, 856), (802, 870)], C("#7fd4de"))
    cv.poly([(782, 818), (874, 806), (882, 830), (792, 842)], C("#a8e4ee"))
    cv.circle(834, 840, 22, C("#8e2f28")); cv.circle(834, 840, 16, C("#ef6a4a"))
    for r in (44, 68):
        cv.arc(840, 838, r, r * 0.45, math.radians(200), math.radians(330), 6, C("#ffffff"), 200)
    cv.speckles(60, 820, 900, 60, 40, 1.6, 3.0, C("#ffd98a"), 160)  # warm sparkle

if __name__ == "__main__":
    n = Canvas()
    draw(n)
    print(n.save("/output/entry.png"))
