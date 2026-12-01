import math
import random
import sys
import time
from bisect import bisect_left, bisect_right



MESSAGE = "Você é como uma miosótis"
SUBTEXT = "linda e inesquecível"
MSG_POS_X = 0.70
MSG_POS_Y = 0.78
MSG_PIXEL_SIZE = 10

FONT_SIZE = 8
FPS = 30
INITIAL_PAUSE = 0.8
STEM_DURATION = 9.0
BLOOM_DURATION = 4.2

RAMP = " .:-=+*#%@"

COLOR_STEM_DARK = (56, 90, 38)
COLOR_STEM_LIGHT = (166, 196, 102)
COLOR_SPROUT = (222, 250, 176)
COLOR_PINK = (200, 128, 214)
COLOR_YELLOW = (255, 210, 52)
COLOR_ORANGE = (255, 160, 40)
COLOR_WHITE = (240, 246, 255)
COLOR_TEXT = (100, 145, 225)

DW, DH = 100.0, 133.0

CURVE = [(46, 137), (44, 126), (40, 115), (36, 105), (35, 96), (37.5, 88),
         (41, 80), (45, 71), (48, 62), (50, 52), (51, 43), (52, 34),
         (52.5, 27), (53, 23)]
JUNCTION = (37.5, 88)

FLOWERS = [
    dict(c=(68, 16), R=9.5, z=1, aspect=0.88, tilt=0.90, rot=0.70, color=(92, 142, 242), delay=0.3),
    dict(c=(34, 14), R=8.4, z=1, aspect=0.90, tilt=-0.40, rot=0.30, color=(96, 142, 244), delay=0.5),
    dict(c=(44, 26), R=12.9, z=4, aspect=0.97, tilt=0.10, rot=0.25, color=(82, 134, 240), delay=0.6),
    dict(c=(79, 28), R=8.4, z=0, aspect=0.62, tilt=1.20, rot=1.00, color=(86, 138, 244), delay=0.2),
    dict(c=(68, 38), R=10.6, z=3, aspect=0.88, tilt=0.90, rot=0.70, color=(92, 142, 242), delay=0.0),
    dict(c=(25, 37), R=9.5, z=2, aspect=0.92, tilt=0.50, rot=0.10, color=(96, 146, 246), delay=0.3),
    dict(c=(50, 46), R=9.0, z=5, aspect=0.75, tilt=-0.90, rot=0.40, color=(90, 140, 242), delay=0.4),
    dict(c=(34, 54), R=10.6, z=4, aspect=0.96, tilt=0.20, rot=-0.20, color=(84, 134, 240), delay=0.2),
    dict(c=(77, 53), R=10.6, z=3, aspect=0.88, tilt=-0.30, rot=-0.60, color=(80, 130, 238), delay=0.1),
    dict(c=(62, 58), R=7.8, z=1, aspect=0.60, tilt=-1.20, rot=-0.30, color=(100, 150, 244), delay=0.5),
    dict(c=(46, 64), R=8.4, z=3, aspect=0.80, tilt=0.60, rot=0.90, color=(96, 146, 246), delay=0.0),
    dict(c=(37, 76), R=11.2, z=4, aspect=0.96, tilt=0.10, rot=0.25, color=(82, 134, 240), delay=0.0),
    dict(c=(61, 73), R=9.0, z=2, aspect=0.62, tilt=1.55, rot=0.80, color=(92, 142, 244), delay=0.1),
]

EXTRAS = []


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = clamp(t)
    return (int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def scale_color(c, k):
    return (min(255, int(c[0] * k)), min(255, int(c[1] * k)), min(255, int(c[2] * k)))


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def inv_ease_in_out(g):
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = (lo + hi) / 2
        if ease_in_out(mid) < g:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def hash2(a, b):
    return (((a * 73856093) ^ (b * 19349663)) & 1023) / 1023.0


_BAYER_RAW = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
BAYER = [[(v + 0.5) / 16 - 0.5 for v in row] for row in _BAYER_RAW]


def ramp_char(q, col, row):
    q += BAYER[row & 3][col & 3] * 0.08
    i = int(q * 10)
    return RAMP[9 if i > 9 else (0 if i < 0 else i)]


def _normalize3(x, y, z):
    m = math.sqrt(x * x + y * y + z * z)
    return (x / m, y / m, z / m)


LIGHT_DIR = _normalize3(-0.45, -0.60, 0.66)


def light(nx, ny, nz):
    return max(0.0, nx * LIGHT_DIR[0] + ny * LIGHT_DIR[1] + nz * LIGHT_DIR[2])


def cylinder_shade(lateral, nx, ny):
    z = math.sqrt(max(0.0, 1 - lateral * lateral))
    return clamp(0.30 + 0.80 * light(lateral * nx, lateral * ny, z))


def catmull_rom(points, per_seg=40):
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for j in range(per_seg):
            t = j / per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t
                                    + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                                    + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                             for k in range(2)))
    out.append(points[-1])
    return out


def resample(pts, n):
    d = [0.0]
    for i in range(1, len(pts)):
        d.append(d[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total, out, j = d[-1], [], 0
    for k in range(n):
        target = total * k / (n - 1)
        while j < len(d) - 2 and d[j + 1] < target:
            j += 1
        seg = (d[j + 1] - d[j]) or 1.0
        u = (target - d[j]) / seg
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * u,
                    pts[j][1] + (pts[j + 1][1] - pts[j][1]) * u))
    return out, total


def tangents(pts):
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[max(0, i - 3)], pts[min(n - 1, i + 3)]
        d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
        out.append(((b[0] - a[0]) / d, (b[1] - a[1]) / d))
    return out


def quad_bezier(p0, c, p1, t):
    mt = 1 - t
    return (mt * mt * p0[0] + 2 * mt * t * c[0] + t * t * p1[0],
            mt * mt * p0[1] + 2 * mt * t * c[1] + t * t * p1[1])


class Drawing:
    def tube_layer(self, pts, radii):
        W, H, A = self.W, self.H, self.A
        tans = tangents(pts)
        n = len(pts)
        layer = {}
        for i, (pt, r) in enumerate(zip(pts, radii)):
            tx, ty = tans[i]
            nx, ny = -ty, tx
            rev = i / (n - 1)
            for row in range(int((pt[1] - r) / A) - 1, int((pt[1] + r) / A) + 2):
                if row < 0 or row >= H:
                    continue
                for col in range(int(pt[0] - r) - 1, int(pt[0] + r) + 2):
                    if col < 0 or col >= W:
                        continue
                    dx = col + 0.5 - pt[0]
                    dy = (row + 0.5) * A - pt[1]
                    if dx * dx + dy * dy > r * r:
                        continue
                    key = row * W + col
                    old = layer.get(key)
                    if old is None or old[0] > rev:
                        lateral = (dx * nx + dy * ny) / r
                        shade = clamp(cylinder_shade(lateral, nx, ny) + (hash2(col, row) - 0.5) * 0.14)
                        layer[key] = (rev, shade, lateral)
        cells = [(k, v[0], v[1], v[2]) for k, v in layer.items()]
        cells.sort(key=lambda c: c[1])
        return cells

    def static_glow(self, C, Rpx):
        W, H, A = self.W, self.H, self.A
        cells = []
        reach = Rpx * 2.3
        s2 = 2 * (0.9 * Rpx) ** 2
        for row in range(max(0, int((C[1] - reach) / A)), min(H, int((C[1] + reach) / A) + 1)):
            for col in range(max(0, int(C[0] - reach)), min(W, int(C[0] + reach) + 1)):
                dx = col + 0.5 - C[0]
                dy = (row + 0.5) * A - C[1]
                d2 = dx * dx + dy * dy
                g0 = math.exp(-d2 / s2)
                if g0 > 0.07 and hash2(col * 3 + 1, row * 7 + 2) < g0 * 1.15:
                    cells.append((row * W + col, g0, math.sqrt(d2)))
        return cells

    def draw_layer(self, buf, cells, revs, g, head=False, hairs=False):
        W = self.W
        nvis = bisect_right(revs, g)
        h0 = bisect_left(revs, g - 0.018) if head and g < 0.995 else nvis
        for i in range(nvis):
            key, rev, shade, lateral = cells[i]
            if i >= h0:
                buf[key] = ("@", COLOR_SPROUT)
                continue
            row, col = divmod(key, W)
            color = mix(COLOR_STEM_DARK, COLOR_STEM_LIGHT, shade)
            if hairs and (lateral > 0.72 or lateral < -0.72) and hash2(col + 11, row + 5) < 0.32:
                buf[key] = ("'`,."[int(hash2(col, row + 9) * 4) % 4], scale_color(color, 0.85))
            else:
                buf[key] = (ramp_char(0.30 + 0.62 * shade, col, row), color)

    def ellipsoid(self, out, cx, cy, dx, dy, L, Wd, c_dark, c_light, noise=0.0):
        W, H, A = self.W, self.H, self.A
        hl = L / 2.0
        if hl < 0.8:
            return
        reach = hl + 1.5
        for row in range(int((cy - reach) / A) - 1, int((cy + reach) / A) + 2):
            if row < 0 or row >= H:
                continue
            py = (row + 0.5) * A - cy
            for col in range(int(cx - reach) - 1, int(cx + reach) + 2):
                if col < 0 or col >= W:
                    continue
                px = col + 0.5 - cx
                ta = (px * dx + py * dy) / hl
                if ta <= -1 or ta >= 1:
                    continue
                c = -px * dy + py * dx
                hw = (Wd / 2) * math.sqrt(1 - ta * ta) * (1 - 0.30 * ta)
                if hw <= 0.05 or abs(c) > hw:
                    continue
                lateral = c / hw
                nx = -dy * lateral + dx * ta * 0.4
                ny = dx * lateral + dy * ta * 0.4
                nz = math.sqrt(max(0.0, 1 - lateral * lateral - (0.4 * ta) ** 2))
                shade = 0.28 + 0.85 * light(nx, ny, nz)
                if noise:
                    shade += (hash2(col, row) - 0.5) * noise
                shade = clamp(shade)
                out[row * W + col] = (ramp_char(0.25 + 0.65 * shade, col, row), mix(c_dark, c_light, shade))

    def flower(self, out, f, Re, swirl, rot, aspect, tilt, base):
        W, H, A = self.W, self.H, self.A
        tint = f["tint"]
        cx, cy = f["C"]
        ca, sa = math.cos(tilt), math.sin(tilt)
        reach = Re * 1.05 + 1.0
        if Re > 3:
            r_yellow = max(0.14 * Re, 1.2)
            r_orange = r_yellow * 1.35
            r_ring = max(0.30 * Re, 2.4)
        else:
            r_yellow = r_orange = r_ring = 0.0
        pale = mix(tint, (255, 255, 255), 0.45)
        for row in range(int((cy - reach) / A) - 1, int((cy + reach) / A) + 2):
            if row < 0 or row >= H:
                continue
            py = (row + 0.5) * A - cy
            for col in range(int(cx - reach) - 1, int(cx + reach) + 2):
                if col < 0 or col >= W:
                    continue
                px = col + 0.5 - cx
                x = px * ca + py * sa
                y = (-px * sa + py * ca) / aspect
                r = math.hypot(x, y)
                if r > Re:
                    continue
                key = row * W + col
                if r < r_yellow:
                    out[key] = ("@", mix(COLOR_YELLOW, (255, 240, 150), 1 - r / r_yellow))
                    continue
                if r < r_orange:
                    out[key] = ("%", COLOR_ORANGE)
                    continue
                if r < r_ring:
                    pc = math.atan2(y, x) - rot
                    if abs(math.cos(2.5 * pc)) > 0.78:
                        out[key] = ("@", COLOR_WHITE)
                    else:
                        out[key] = ("%", pale)
                    continue
                phi = math.atan2(y, x) - rot + swirl * (r / Re)
                m = abs(math.cos(2.5 * phi))
                rho = Re * (0.54 + 0.46 * m ** 0.45) * (1 - 0.07 * math.exp(-(1 - m) * 45))
                if r > rho:
                    continue
                u = r / Re
                edge = r / rho
                shade = 0.34 + 0.52 * m ** 0.8
                if m < 0.13 and u > 0.42:
                    continue
                if m < 0.20:
                    shade *= 0.70
                if u > 0.35:
                    shade += 0.045 * math.cos(phi * 15)
                shade *= 1 - 0.50 * clamp((edge - 0.80) / 0.20)
                shade += 0.16 * (1 - u)
                rr = math.hypot(px, py) + 1e-6
                shade += 0.08 * u * (-(px * LIGHT_DIR[0] + py * LIGHT_DIR[1]) / rr)
                shade *= 0.95 + 0.05 * math.sin(math.floor(phi * 5 / 6.2832 + 0.5) * 2.4)
                shade = clamp(shade)
                rgb = mix(scale_color(base, 0.52 + 0.66 * shade), tint, clamp(1 - u / 0.70) * 0.55)
                out[key] = (ramp_char(0.24 + 0.66 * shade, col, row), rgb)


def buffer_update(buf, d):
    for k, v in d.items():
        buf[k] = v


class Scene(Drawing):
    def __init__(self, cols, rows, cell_aspect=2.0):
        self.A = cell_aspect
        S = max(0.35, min(cols / DW, rows * cell_aspect / DH))
        self.S = S
        self.W = int(DW * S)
        self.H = int(DH * S / cell_aspect)
        W, H, A = self.W, self.H, cell_aspect

        dense = catmull_rom([(x * S, y * S) for x, y in CURVE])
        _, total_length = resample(dense, 50)
        n = int(total_length / 0.45)
        self.stem, _ = resample(dense, n)
        jx, jy = JUNCTION[0] * S, JUNCTION[1] * S
        junction_idx = min(range(n), key=lambda i: (self.stem[i][0] - jx) ** 2 + (self.stem[i][1] - jy) ** 2)
        radii = []
        for i in range(n):
            r_stem = lerp(2.1, 1.45, min(1.0, i / max(1, junction_idx)))
            r_axis = lerp(1.05, 0.60, clamp((i - junction_idx) / max(1, n - 1 - junction_idx)))
            radii.append(lerp(r_stem, r_axis, ease_in_out((i - (junction_idx - 10)) / 20.0)) * S)
        self.stem_cells = self.tube_layer(self.stem, radii)
        self.stem_revs = [c[1] for c in self.stem_cells]

        self.flowers = []
        for i, f in enumerate(FLOWERS):
            C = (f["c"][0] * S, f["c"][1] * S)
            Rpx = f["R"] * S
            color = mix(f["color"], (140, 190, 255), 0.22)
            a0 = min(range(junction_idx, n), key=lambda k: (self.stem[k][0] - C[0]) ** 2 + (self.stem[k][1] - C[1]) ** 2)
            target = (C[0], C[1] + min(0.4 * abs(C[0] - self.stem[a0][0]), 7.0 * S))
            ai = min(range(junction_idx, n), key=lambda k: (self.stem[k][0] - target[0]) ** 2 + (self.stem[k][1] - target[1]) ** 2)
            S0 = self.stem[ai]
            start = min(ai / (n - 1), 0.94)
            finish = start + 0.06
            dx, dy = C[0] - S0[0], C[1] - S0[1]
            pedicel_len = math.hypot(dx, dy) or 1.0
            sign = 1 if i % 2 == 0 else -1
            mid = ((S0[0] + C[0]) / 2 - dy / pedicel_len * pedicel_len * 0.10 * sign,
                   (S0[1] + C[1]) / 2 + dx / pedicel_len * pedicel_len * 0.10 * sign)
            nb = max(8, int(pedicel_len * 1.6 / 0.45))
            pts = [quad_bezier(S0, mid, C, k / nb) for k in range(nb + 1)]
            cells = self.tube_layer(pts, [0.72 * S] * len(pts))
            d = (C[0] - mid[0], C[1] - mid[1])
            m = math.hypot(*d) or 1.0
            t_end = INITIAL_PAUSE + STEM_DURATION * inv_ease_in_out(min(1.0, finish))
            self.flowers.append(dict(
                f, C=C, Rpx=Rpx, start=start, span=0.06, cells=cells,
                revs=[c[1] for c in cells], dir=(d[0] / m, d[1] / m),
                t0=t_end + 0.5 + f["delay"], cache=None, idx=i, color=color,
                tint=mix(color, (226, 238, 255), 0.75),
                glow=self.static_glow(C, Rpx)))
        self.z_order = sorted(range(len(self.flowers)), key=lambda k: self.flowers[k]["z"])
        self.t_msg = max(f["t0"] for f in self.flowers) + BLOOM_DURATION * 0.55

        self.extras = []
        for e in EXTRAS:
            self.extras.append(dict(e, C=(e["c"][0] * S, e["c"][1] * S),
                                    L=e["L"] * S, W=e["W"] * S))

        rnd = random.Random(7)
        self.dust = [(rnd.uniform(0, W), rnd.uniform(0, H * A),
                      rnd.uniform(1.2, 3.6), rnd.uniform(0, 6.28)) for _ in range(int(110 * S))]

    def render(self, t):
        W, H, A = self.W, self.H, self.A
        S = self.S
        buf = [None] * (W * H)
        g = ease_in_out((t - INITIAL_PAUSE) / STEM_DURATION)

        fade = clamp((t - 4.0) / 6.0)
        if fade > 0:
            for x, y, v, ph in self.dust:
                yy = (y - v * t) % (H * A)
                br = (0.5 + 0.5 * math.sin(t * 0.9 + ph)) * fade
                if br < 0.15:
                    continue
                k = 0.35 + 0.65 * br
                buf[int(yy / A) * W + int(x)] = (
                    "." if br < 0.55 else ":", (int(60 * k), int(105 * k), int(205 * k)))

        if g > 0:
            self.draw_layer(buf, self.stem_cells, self.stem_revs, g, head=True, hairs=True)

            for f in self.flowers:
                prog = clamp((g - f["start"]) / f["span"])
                if prog > 0:
                    self.draw_layer(buf, f["cells"], f["revs"], ease_in_out(prog))

            for e in self.extras:
                parent = self.flowers[e["parent"]]
                s = ease_out((clamp((g - parent["start"]) / parent["span"]) - 0.5) / 0.5)
                if s > 0.2:
                    L, Wd = e["L"] * s, e["W"] * s
                    cx = e["C"][0] + e["d"][0] * (L - e["L"]) / 2
                    cy = e["C"][1] + e["d"][1] * (L - e["L"]) / 2
                    out = {}
                    self.ellipsoid(out, cx, cy, e["d"][0], e["d"][1], L, Wd,
                                   scale_color(e["color"], 0.5), scale_color(e["color"], 1.3), noise=0.5)
                    buffer_update(buf, out)

            for k in self.z_order:
                f = self.flowers[k]
                prog = clamp((g - f["start"]) / f["span"])
                if prog <= 0:
                    continue
                b = clamp((t - f["t0"]) / BLOOM_DURATION)
                if b >= 1.0:
                    if f["cache"] is None:
                        f["cache"] = {}
                        self.flower(f["cache"], f, f["Rpx"], 0.0, f["rot"], f["aspect"], f["tilt"], f["color"])
                    buffer_update(buf, f["cache"])
                    continue
                out = {}
                sb = clamp((prog - 0.8) / 0.2)
                C, R, d = f["C"], f["Rpx"], f["dir"]
                if sb > 0 and b < 0.40:
                    size = (0.45 + 0.55 * ease_out(b / 0.30)) * sb
                    color2 = mix(COLOR_PINK, f["color"], clamp(b / 0.4))
                    self.ellipsoid(out, C[0], C[1], d[0], d[1], R * 1.25 * size, R * 0.66 * size,
                                   scale_color(color2, 0.45), scale_color(color2, 1.25))
                if b > 0.18:
                    eb = clamp((b - 0.18) / 0.82)
                    Re = f["Rpx"] * ease_out(eb)
                    if Re > 1.0:
                        opening = ease_in_out(eb)
                        base = mix(COLOR_PINK, f["color"], ease_in_out(clamp(eb * 1.7)))
                        self.flower(out, f, Re, 3.4 * (1 - opening), f["rot"] + 1.4 * (1 - opening),
                                  lerp(0.40, f["aspect"], ease_out(eb)), f["tilt"], base)
                buffer_update(buf, out)

        glow = {}
        for i, f in enumerate(self.flowers):
            gi = ease_in_out((t - f["t0"]) / (BLOOM_DURATION * 0.9))
            if gi <= 0:
                continue
            gi *= 0.34 * (0.9 + 0.1 * math.sin(t * 1.7 + i))
            tau = (t - (f["t0"] + BLOOM_DURATION * 0.55)) / 1.6
            ring = 0 < tau < 1
            if ring:
                rr = f["Rpx"] * (0.8 + 1.1 * tau)
                ra = 0.32 * (1 - tau)
            for key, g0, dd in f["glow"]:
                if buf[key] is not None:
                    continue
                v = g0 * gi
                if ring:
                    v += ra * math.exp(-((dd - rr) / 1.3) ** 2)
                if v > glow.get(key, 0):
                    glow[key] = v
        for key, v in glow.items():
            if v > 0.07:
                k = min(1.0, v / 0.30)
                buf[key] = ("." if v < 0.17 else ":", (int(34 * k), int(78 * k), int(200 * k)))
        return buf

    def msg_alphas(self, t):
        a = [clamp((t - self.t_msg - i * 0.14) / 1.4) for i in range(len(MESSAGE))]
        sub = clamp((t - self.t_msg - len(MESSAGE) * 0.14 - 0.6) / 1.5) if SUBTEXT else 0.0
        return a, sub


class Glyphs:
    def __init__(self, font):
        self.f = font
        self.cache = {}

    def get(self, c, rgb):
        k = (c, rgb[0] >> 3, rgb[1] >> 3, rgb[2] >> 3)
        s = self.cache.get(k)
        if s is None:
            s = self.f.render(c, True, ((k[1] << 3) | 4, (k[2] << 3) | 4, (k[3] << 3) | 4))
            self.cache[k] = s
        return s


def get_arg(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return int(sys.argv[i + 1])
    return default


def main():
    import pygame
    pygame.init()
    pygame.display.set_caption("Miosótis — não-me-esqueças")

    font_size = max(5, min(18, get_arg("--font", FONT_SIZE)))
    font_names = "consolas,dejavusansmono,menlo,couriernew,liberationmono,monospace"
    font = pygame.font.SysFont(font_names, font_size)
    cell_w = max(3, font.size("M")[0])
    cell_h = max(5, font.get_height())
    glyphs = Glyphs(font)

    info = pygame.display.Info()
    height = get_arg("--altura", int(info.current_h * 0.88))
    width = get_arg("--largura", int(height * 0.76))
    window_size = (width, height)
    fullscreen = False
    screen = pygame.display.set_mode(window_size, pygame.RESIZABLE)

    def build_scene():
        w, h = screen.get_size()
        return Scene(max(60, w // cell_w), max(40, h // cell_h), cell_h / cell_w)

    def make_msg_font(h):
        scale = max(2, h // 300)
        try:
            f = pygame.font.SysFont("consolas,dejavusansmono,couriernew,menlo,monospace", MSG_PIXEL_SIZE, bold=True)
        except Exception:
            f = pygame.font.Font(None, MSG_PIXEL_SIZE + 6)
        return f, scale

    def pixel_surface(fm, text, color):
        f, scale = fm
        sf = f.render(text, False, color)
        return pygame.transform.scale(sf, (sf.get_width() * scale, sf.get_height() * scale))

    scene = build_scene()
    msg_font = make_msg_font(screen.get_height())
    clock = pygame.time.Clock()
    t0 = time.perf_counter()
    running = True
    while running:
        now = time.perf_counter() - t0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_r:
                t0 = time.perf_counter()
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_s:
                pygame.image.save(screen, "miosotis_%d.png" % int(time.time()))
            elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_f:
                fullscreen = not fullscreen
                if fullscreen:
                    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                else:
                    screen = pygame.display.set_mode(window_size, pygame.RESIZABLE)
                scene, msg_font = build_scene(), make_msg_font(screen.get_height())
            elif ev.type == pygame.VIDEORESIZE and not fullscreen:
                window_size = (ev.w, ev.h)
                screen = pygame.display.set_mode(window_size, pygame.RESIZABLE)
                scene, msg_font = build_scene(), make_msg_font(screen.get_height())

        buf = scene.render(now)
        W = scene.W
        ox = (screen.get_width() - W * cell_w) // 2
        oy = (screen.get_height() - scene.H * cell_h) // 2
        screen.fill((0, 0, 0))
        blits = []
        for i, cell in enumerate(buf):
            if cell is not None:
                row, col = divmod(i, W)
                blits.append((glyphs.get(cell[0], cell[1]), (ox + col * cell_w, oy + row * cell_h)))
        screen.blits(blits, False)

        if MESSAGE:
            alphas, sub = scene.msg_alphas(now)
            if alphas and alphas[0] > 0:
                f, scale = msg_font
                total_width = f.size(MESSAGE)[0] * scale
                x = ox + int(MSG_POS_X * W * cell_w - total_width / 2)
                y = oy + int(MSG_POS_Y * scene.H * cell_h)
                for i, c in enumerate(MESSAGE):
                    if alphas[i] > 0 and c != " ":
                        k = ease_in_out(alphas[i]) * (0.9 + 0.1 * math.sin(now * 1.5 - i * 0.5))
                        screen.blit(pixel_surface(msg_font, c, scale_color(COLOR_TEXT, k)),
                                  (x + f.size(MESSAGE[:i])[0] * scale, y))
                if SUBTEXT and sub > 0:
                    surf = pixel_surface(msg_font, SUBTEXT, scale_color(COLOR_TEXT, 0.7 * ease_in_out(sub)))
                    screen.blit(surf, (ox + int(MSG_POS_X * W * cell_w - surf.get_width() / 2),
                                     y + f.get_height() * scale + 6))

        pygame.display.flip()
        clock.tick(FPS)
    pygame.quit()


if __name__ == "__main__":
    main()
