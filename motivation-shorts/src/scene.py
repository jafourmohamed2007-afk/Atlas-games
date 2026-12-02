"""Single-scene engine: every character shares one 2.5D world (depth rows), SFX-only audio mixer."""
import math, random, subprocess, os, sys
import numpy as np
from engine import *
from dyn import SkelSpring, speed_of
from toon import draw_toon, toon_glow, toon_walk, HR, HEAD_Y, HIP_Y, U as TU

G = 40
DX, DY = 0, 0          # world offset per depth row
SR = 44100
_x = np.arange(256) / 255.0
LUT = np.clip(255 * (_x + 0.22 * (_x - 0.5) * (1 - abs(2 * _x - 1)) * 2 * 0.5 + 0.0), 0, 255).astype(np.int16)
LUT = np.clip((LUT.astype(np.float32) - 128) * 1.08 + 126, 0, 255).astype(np.int16)
_rg = np.random.default_rng(7)
GRAIN = [(_rg.standard_normal((H, W)) * 4.5).astype(np.int16) for _ in range(4)]
SFX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sfx')


# ================================================================ terrain

class Terrain:
    """segments: ('flat', n) ('up', n) ('down', n) ('gap', n). One unit = one tread of width G."""

    def __init__(self, segs, R=24, start=-60):
        self.R = R
        self.start = start
        hs, gaps = [], []
        y = 0.0
        for kind, n in segs:
            for _ in range(n):
                if kind == 'up':
                    y -= R
                elif kind == 'down':
                    y += R
                hs.append(y)
                gaps.append(kind == 'gap')
        self.hs, self.gaps = hs, gaps
        self.n = len(hs)

    def h(self, i):
        i = int(i)
        if i < 0:
            return 0.0
        if i >= self.n:
            return self.hs[-1]
        return self.hs[i]

    def gap(self, i):
        i = int(i)
        return 0 <= i < self.n and self.gaps[i]

    def y(self, s):
        return self.h(math.floor(s))

    def index_of(self, kind_count):
        return kind_count


# ================================================================ gaits & poses (world coords, row 0)

HIP_H = 57


LMAX = (Body.THIGH + Body.SHIN) * 0.965


def _reach_y(x, foot):
    dx = min(abs(foot[0] - x), LMAX - 1)
    return foot[1] - math.sqrt(LMAX * LMAX - dx * dx)


def upright_hip(hx, planted, a, b, f, sprint=0.0):
    """highest hip the legs can actually reach (no crouching): stance foot always, swing foot near its ground contacts"""
    y_pl = _reach_y(hx, planted)
    w = abs(math.cos(math.pi * f)) ** 2
    y_sw = _reach_y(hx, a if f < 0.5 else b)
    return max(y_pl, lerp(y_pl, y_sw, w)) + 5 * sprint


def flat_at(T, s):
    k = math.floor(s)
    return T.h(k - 1) == T.h(k) == T.h(k + 1) == T.h(k + 2) and not (T.gap(k) or T.gap(k + 1))


def step_gait(T, s, facing=1, sprint=0.0, lean=0.0, head=0.0, arms=None):
    if flat_at(T, s) and arms is None:
        return toon_walk(s * G, T.y(s), facing, sprint=sprint, lean=lean, head=head)
    if facing >= 0:
        k = math.floor(s); f = s - k
        a, b = k - 1, k + 1
    else:
        k = math.ceil(s); f = k - s
        a, b = k + 1, k - 1
    foot = lambda i: (i * G + 0.5 * G, T.h(i))
    pl, fa, fb = foot(k), foot(a), foot(b)
    rise = max(0.0, fa[1] - fb[1])
    lift = math.sin(math.pi * f) * (11 + rise * 0.38 + 9 * sprint)
    sw = (lerp(fa[0], fb[0], ease(f)), lerp(fa[1], fb[1], ease(f)) - lift)
    hx = s * G + facing * 0.12 * G
    hip = (hx, upright_hip(hx, pl, fa, fb, f, sprint))
    up = 1 if (T.h(b) < T.h(k)) else 0
    ln = 0.06 + 0.15 * sprint + lean * 0.7 + 0.05 * up + 0.04 * math.sin(2 * math.pi * (k + f))
    head = head - 0.05 * math.sin(2 * math.pi * (k + f))
    ph = math.pi * (k + f)
    swA = math.sin(ph) * (0.6 + 0.6 * sprint)
    bend = 0.9 + 0.5 * sprint
    armA, armB = (swA, swA + bend), (-swA, -swA + bend)
    if arms:
        armA, armB = arms
    legs = (sw, pl) if k % 2 == 0 else (pl, sw)
    if k % 2:
        armA, armB = armB, armA
    sk = make_skel(hip, ln, facing, armA, armB, legs=legs, head_tilt=head)
    sk['_walk'] = dict(sprint=sprint, lean=lean + 0.06 * up, head=head * 0.5)
    return sk


def run_gait(T, s, facing=1, sprint=0.3, stride=58):
    if flat_at(T, s):
        return toon_walk(s * G, T.y(s), facing, sprint=max(sprint, 0.6))
    x = s * G
    sk = run_skel(x / stride, stride, sprint=sprint)
    sk = skel_xform(sk, 0, 0, 0, x - sk['hip'][0], T.y(s))
    if facing < 0:
        sk = mirror(sk, x)
    sk['hip'] = (x + facing * 4, sk['hip'][1])
    sk['_walk'] = dict(sprint=max(sprint, 0.55), lean=0.08, head=0.0)
    return sk


def P_stand(T, s, facing=1, t=0.0, ph=0.0, lean=0.03):
    x = s * G
    y = T.y(s)
    return make_skel((x, y - 70 + 1.8 * math.sin(t * 3 + ph)), lean, facing, (-0.15, 0.1), (0.15, 0.25),
                     legs=((x + 9 * facing, y), (x - 7 * facing, y)))


def P_sit(T, s, facing=-1, head_down=1.0, t=0.0, sob=0.0):
    k = math.floor(s)
    x, y = k * G + 0.5 * G, T.h(k)
    yl = T.h(k + facing) if T.h(k + facing) > y else y
    foot = (x + facing * 44, yl)
    sk = make_skel((x, y - 6), 0.55 * head_down + 0.1, facing, (0.55, 2.5), (0.7, 2.7),
                   legs=(foot, (foot[0] - facing * 10, foot[1])), head_tilt=0.55 * head_down)
    if sob:
        sk = skel_xform(sk, 0, 0, 0, 0, 1.2 * math.sin(t * 22) * sob)
    return sk


def P_tired(T, s, facing=1, t=0.0):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 62 + 2 * math.sin(t * 6)), 1.0, facing, (0.35, 0.05), (0.45, 0.1),
                     legs=((x + 14 * facing, y), (x - 10 * facing, y)), head_tilt=-0.3)


def P_victory(T, s, facing=1, t=0.0, t0=0.0, amt=1.0):
    x, y = s * G, T.y(s)
    return victory_skel(x, y, facing, raise_t=back_out(prog(t, t0, t0 + 0.45)) * amt, breathe=2.5 * math.sin(t * 2.7))


def P_flex(T, s, facing=-1, t=0.0):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 70 + 2 * math.sin(t * 9)), -0.08, facing, (1.6, 3.0), (-1.6, -3.0),
                     legs=((x + 16, y), (x - 16, y)), head_tilt=-0.2)


def P_kneel(T, s, facing=1, slump=1.0):
    k = math.floor(s)
    return kneel_skel(k * G + 0.5 * G, T.h(k), facing, slump)


def P_lie(T, s, facing=1, slope_fn=None):
    k = math.floor(s)
    x, y = k * G + 0.5 * G, T.h(k)
    sk = lie_skel(x, y + (0 if T.h(k + 1) == y else 6), facing)
    dy = T.h(k + 2 * facing) - T.h(k - 2 * facing)
    ang = math.atan2(dy, 4 * G * facing) if facing > 0 else -math.atan2(dy, -4 * G)
    ang = math.atan2(T.h(k + facing) - T.h(k - facing), 2 * G) * facing
    return skel_xform(sk, sk['hip'][0], sk['hip'][1], ang * 0.8)


def P_cover(T, s, facing=1, t=0.0):
    """kneeling, arms over head, shivering (fear)"""
    k = math.floor(s)
    x, y = s * G, T.h(k)
    sh = 1.5 * math.sin(t * 40)
    return make_skel((x + sh, y - 38), 0.9, facing, (0.6, 3.1), (0.8, 3.2), legang=((0.05, -1.55), (-0.1, -1.6)), head_tilt=0.6)


def P_think(T, s, facing=1, t=0.0):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 70), 0.0, facing, (0.7, 2.9), (0.4, 1.3), legs=((x + 9 * facing, y), (x - 8 * facing, y)),
                     head_tilt=-0.15 + 0.05 * math.sin(t * 2))


def P_shout(T, s, facing=1, t=0.0):
    """loud talker: arms waving, leaning back"""
    x, y = s * G, T.y(s)
    w = math.sin(t * 9)
    return make_skel((x, y - 70 + 2 * abs(w)), -0.12, facing, (2.2 + 0.6 * w, 2.8 + 0.4 * w), (1.0 - 0.5 * w, 2.2),
                     legs=((x + 14 * facing, y), (x - 14 * facing, y)), head_tilt=-0.35)


def P_phone(T, s, facing=1, t=0.0, sitting=False):
    x, y = s * G, T.y(s)
    if sitting:
        return make_skel((x, y - 8), 0.45, facing, (0.6, 2.4), (0.7, 2.3), legs=((x + facing * 52, y), (x + facing * 42, y)), head_tilt=0.5)
    return make_skel((x, y - 70), 0.12, facing, (0.5, 2.3), (0.6, 2.2), legs=((x + 8 * facing, y), (x - 8 * facing, y)), head_tilt=0.55)


def P_air(x, y, facing=1, tuck=0.0, reach=1.0):
    return make_skel((x, y), -0.05, facing, (lerp(1.2, 3.0, reach), lerp(1.8, 3.05, reach)), (lerp(-0.6, 2.9, reach), lerp(0.2, 3.0, reach)),
                     legang=((0.3 + 0.9 * tuck, -0.2 - 1.2 * tuck), (-0.2 + 0.5 * tuck, -0.5 - 0.8 * tuck)))


def P_hang(hx, hy, facing=1, swing=0.0):
    sk = make_skel((hx - facing * 18 + swing, hy + 115), -0.08, facing, (3.0, 3.1), (2.95, 3.12),
                   legang=((0.15, 0.05), (-0.1, -0.2)))
    return skel_xform(sk, 0, 0, 0, hx - sk['hA'][0], hy - sk['hA'][1])


def P_prone_reach(T, s, facing=-1):
    k = math.floor(s)
    x, y = s * G, T.h(k)
    return make_skel((x, y - 8), 1.5, facing, (-0.05, 0.0), (0.05, 0.08), legang=((-1.5, -1.55), (-1.58, -1.6)), head_tilt=0.35)


def tumble(T, s0, nsteps, u, facing=-1):
    """mid-tumble down the terrain (u 0..1)"""
    sp = s0 - nsteps * (u ** 1.3)
    curl = kneel_skel(0, 0, facing, 1.0)
    c = skel_center(curl)
    cx = sp * G + 0.5 * G
    cy = T.y(sp) - 40 - abs(math.sin(u * math.pi * 3)) * 26
    return skel_xform(curl, c[0], c[1], -2 * math.pi * 1.6 * u ** 1.2, cx - c[0], cy - c[1])


# ================================================================ characters & states

class Char:
    def __init__(self, name, col, row, speed, track, label=None, gait='walk', start=0.0):
        self.name, self.col, self.row = name, col, row
        self.label = label if label is not None else name
        self.speed_fn = speed
        self.track = track          # list of (t0, fn(t, t0, ch) -> skel)
        self.gait = gait
        self.start = start
        self.S = None
        self.tint = None            # fn(t) -> (color, glow, alpha)

    def integrate(self, dur):
        n = int(dur * FPS) + 3
        if isinstance(self.speed_fn, list):
            pts = self.speed_fn
            ts = np.array([p[0] for p in pts]); ss = np.array([p[1] for p in pts])
            tt = np.arange(n) / FPS
            self.S = np.interp(tt, ts, ss)
            S = self.S
            self.speed_fn = lambda t, S=S: (S[min(len(S) - 1, int(t * FPS) + 1)] - S[max(0, int(t * FPS) - 1)]) * FPS / 2
            return
        self.S = np.zeros(n)
        acc = self.start
        for i in range(n):
            self.S[i] = acc
            acc += self.speed_fn(i / FPS) / FPS

    def s(self, t):
        x = clamp(t * FPS, 0, len(self.S) - 2)
        i = int(x)
        return lerp(self.S[i], self.S[i + 1], x - i)

    def facing(self, t):
        v = self.speed_fn(t)
        return -1 if v < -0.01 else 1

    def skel(self, t, blend=0.22):
        tr = self.track
        idx = 0
        for i, (t0, fn) in enumerate(tr):
            if t >= t0:
                idx = i
        t0, fn = tr[idx]
        sk = fn(t, t0, self)
        if idx > 0 and t - t0 < blend:
            pt0, pfn = tr[idx - 1]
            prev = pfn(t0, pt0, self)
            sk = skel_lerp(prev, sk, ease((t - t0) / blend))
        return sk


def MOVE(sprint=0.0, lean=0.0, head=0.0, gait=None):
    def f(t, t0, ch):
        T = ch.T
        g = gait or ch.gait
        fc = ch.facing(t)
        if g == 'run':
            return run_gait(T, ch.s(t), fc, sprint=sprint)
        return step_gait(T, ch.s(t), fc, sprint=sprint, lean=lean, head=head)
    return f


def AT(pose, **kw):
    """static pose at the character's position when the state began"""
    def f(t, t0, ch):
        return pose(ch.T, ch.s(t0), t=t, **kw) if 't' in pose.__code__.co_varnames else pose(ch.T, ch.s(t0), **kw)
    return f


def VICTORY(facing=1, amt=1.0):
    return lambda t, t0, ch: P_victory(ch.T, ch.s(t0), facing, t, t0 + 0.05, amt)


def SIT(facing=-1, sob=False):
    return lambda t, t0, ch: P_sit(ch.T, ch.s(t0), facing, ease(prog(t, t0 + 0.2, t0 + 0.9)), t, 1.0 * sob * prog(t, t0 + 1, t0 + 1.3))


def TUMBLE(nsteps=7, dur=0.75, facing=-1):
    def f(t, t0, ch):
        s0 = ch.s(t0)
        u = prog(t, t0, t0 + dur)
        if u < 1:
            return tumble(ch.T, s0, nsteps, u, facing)
        return P_lie(ch.T, s0 - nsteps, facing)
    return f


def COLLAPSE(facing=1):
    def f(t, t0, ch):
        s0 = ch.s(t0)
        kn = P_kneel(ch.T, s0, facing, 1.0)
        lie = P_lie(ch.T, s0 + 0.3 * facing, facing)
        if t < t0 + 0.4:
            return kn
        p = prog(t, t0 + 0.4, t0 + 0.9)
        knee = kn['kA']
        fall = skel_xform(kn, knee[0], knee[1], 1.1 * p ** 2 * facing)
        return skel_lerp(fall, lie, ease(prog(p, 0.6, 1.0)))
    return f


def GETUP(facing=1):
    def f(t, t0, ch):
        s0 = ch.s(t0)
        kn = P_kneel(ch.T, s0, facing, 0.5)
        st = P_stand(ch.T, s0, facing, t)
        return skel_lerp(kn, st, ease(prog(t, t0 + 0.3, t0 + 0.7))) if t > t0 + 0.3 else kn
    return f


def CUSTOM(fn):
    return lambda t, t0, ch: fn(t, t0, ch)


# ================================================================ backgrounds

THEMES = {
    'night': dict(top=(0.01, 0.01, 0.05), mid=(0.05, 0.04, 0.12), bot=(0.10, 0.07, 0.18), mt=(0.06, 0.05, 0.12), mt2=(0.03, 0.03, 0.07),
                  slab=(0.10, 0.10, 0.17), edge=(0.75, 0.8, 1.0)),
    'storm': dict(top=(0.03, 0.04, 0.07), mid=(0.10, 0.12, 0.16), bot=(0.18, 0.2, 0.25), mt=(0.14, 0.16, 0.21), mt2=(0.08, 0.09, 0.13),
                  slab=(0.55, 0.6, 0.7), edge=(0.85, 0.92, 1.0)),
    'dusk': dict(top=(0.05, 0.03, 0.12), mid=(0.32, 0.12, 0.25), bot=(0.75, 0.35, 0.3), mt=(0.18, 0.08, 0.16), mt2=(0.08, 0.04, 0.09),
                  slab=(0.12, 0.08, 0.14), edge=(1.0, 0.75, 0.6)),
    'city': dict(top=(0.01, 0.01, 0.04), mid=(0.04, 0.03, 0.1), bot=(0.12, 0.06, 0.18), mt=(0.05, 0.04, 0.1), mt2=(0.03, 0.03, 0.06),
                 slab=(0.09, 0.09, 0.13), edge=(0.6, 0.85, 1.0)),
    'canyon': dict(top=(0.04, 0.02, 0.08), mid=(0.25, 0.1, 0.12), bot=(0.55, 0.25, 0.15), mt=(0.25, 0.1, 0.08), mt2=(0.14, 0.06, 0.05),
                   slab=(0.28, 0.14, 0.1), edge=(1.0, 0.7, 0.45)),
    'day': dict(top=(0.25, 0.45, 0.85), mid=(0.55, 0.72, 0.95), bot=(0.85, 0.9, 0.98), mt=(0.45, 0.55, 0.7), mt2=(0.3, 0.42, 0.55),
                slab=(0.22, 0.24, 0.32), edge=(1, 1, 1)),
}
SUNRISE = dict(top=(0.12, 0.14, 0.38), mid=(0.95, 0.55, 0.38), bot=(1, 0.82, 0.5), mt=(0.45, 0.25, 0.35), mt2=(0.28, 0.15, 0.22),
               slab=(0.2, 0.13, 0.18), edge=(1, 0.9, 0.7))

_STARS = stars(77, 120)
_MT1 = mountains(101, 30)
_MT2 = mountains(202, 30)
_rr = random.Random(5)
_BUILD = []
_x = -3000
while _x < 30000:
    _w = _rr.uniform(70, 170)
    _BUILD.append((_x, _w, _rr.uniform(0.25, 0.95)))
    _x += _w + _rr.uniform(6, 40)


def theme_col(theme, key, dawn):
    return mix(THEMES[theme][key], SUNRISE[key], dawn)


def draw_sky(ctx, theme, cam, t, dawn=0.0, city=False, star_amt=1.0):
    cx, cy, sc = cam
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *theme_col(theme, 'top', dawn))
    g.add_color_stop_rgb(0.55, *theme_col(theme, 'mid', dawn))
    g.add_color_stop_rgb(1, *theme_col(theme, 'bot', dawn))
    ctx.set_source(g); ctx.paint()
    sa = star_amt * (1 - dawn) * (0 if theme == 'day' else 1)
    if sa > 0.01:
        for (u, v, sz, ph) in _STARS:
            ctx.arc(((u * W - cx * 0.02) % W), v * H * 0.55, sz, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, (0.3 + 0.35 * math.sin(t * 2 + ph)) * sa); ctx.fill()
    if dawn > 0.01:
        sx, sy = W * 0.66, lerp(1250, 520, dawn)
        rg = cairo.RadialGradient(sx, sy, 0, sx, sy, 850)
        rg.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.55 * dawn); rg.add_color_stop_rgba(1, 1, 0.7, 0.4, 0)
        ctx.set_source(rg); ctx.paint()
        ctx.arc(sx, sy, 125, 0, 2 * math.pi); ctx.set_source_rgba(1, 0.94, 0.74, dawn); ctx.fill()
    hz = 1080 + (-cy) * 0.12
    draw_mountain_layer(ctx, 0, 0, W, H, cx * 1.5, 0, _MT2, 0.1, hz, 360, theme_col(theme, 'mt', dawn), 1)
    if city:
        bc = theme_col(theme, 'mt2', dawn)
        for (bx, bw, bh) in _BUILD:
            X = bx - cx * 0.35
            if -200 < X < W + 50:
                top = hz + 120 - bh * 420
                ctx.rectangle(X, top, bw, H - top); ctx.set_source_rgb(*bc); ctx.fill()
                rr = random.Random(int(bx))
                for wy in range(int(top + 14), int(hz + 200), 24):
                    for wx in range(int(X + 10), int(X + bw - 10), 19):
                        if rr.random() < 0.25:
                            ctx.rectangle(wx, wy, 7, 11); ctx.set_source_rgba(1, 0.85, 0.5, 0.5 * (1 - dawn * 0.6)); ctx.fill()
    else:
        draw_mountain_layer(ctx, 0, 0, W, H, cx * 1.5, 0, _MT1, 0.25, hz + 140, 260, theme_col(theme, 'mt2', dawn), 1)


def draw_terrain(ctx, T, cam, nrows, theme, dawn, col_edge=None, top_from=None):
    cx, cy, sc = cam
    edge = col_edge or theme_col(theme, 'edge', dawn)
    slab = theme_col(theme, 'slab', dawn)
    r0, r1 = -0.8, nrows - 0.2
    F = (r0 * DX, r0 * DY)
    B = (r1 * DX, r1 * DY)
    half = (W / sc) / 2 + 200
    i0 = math.floor((cx - half) / G) - 2
    i1 = math.floor((cx + half) / G) + 2
    order = sorted(range(i0, i1 + 1), key=lambda i: -T.h(i))
    topc = mix(slab, (1, 1, 1), 0.10)
    risc = mix(slab, (0, 0, 0), 0.25)
    for i in order:
        if T.gap(i):
            continue
        h = T.h(i)
        hp = T.h(i - 1)
        if not T.gap(i - 1) and hp > h:   # up riser facing viewer-left
            ctx.move_to(i * G + F[0], hp + F[1]); ctx.line_to(i * G + F[0], h + F[1])
            ctx.line_to(i * G + B[0], h + B[1]); ctx.line_to(i * G + B[0], hp + B[1]); ctx.close_path()
            ctx.set_source_rgb(*risc); ctx.fill()
        if T.gap(i - 1):   # wall face beside a gap
            ctx.move_to(i * G + F[0], 2000); ctx.line_to(i * G + F[0], h + F[1])
            ctx.line_to(i * G + B[0], h + B[1]); ctx.line_to(i * G + B[0], 2000); ctx.close_path()
            ctx.set_source_rgb(*risc); ctx.fill()
        ctx.move_to(i * G + F[0], h + F[1]); ctx.line_to((i + 1) * G + F[0], h + F[1])
        ctx.line_to((i + 1) * G + B[0], h + B[1]); ctx.line_to(i * G + B[0], h + B[1]); ctx.close_path()
        ctx.set_source_rgb(*topc); ctx.fill()
        if DY != 0:
            ctx.move_to(i * G + B[0], h + B[1]); ctx.line_to((i + 1) * G + B[0], h + B[1])
            ctx.set_source_rgba(*edge, 0.25); ctx.set_line_width(2); ctx.stroke()
    # front face
    bottom = cy + (H / sc) + 400
    for i in range(i0, i1 + 1):
        if T.gap(i):
            continue
        h = T.h(i)
        ctx.rectangle(i * G + F[0] - 0.5, h + F[1], G + 1, bottom - h)
    gr = cairo.LinearGradient(0, cy - 300, 0, cy + 700)
    gr.add_color_stop_rgb(0, *mix(slab, (0, 0, 0), 0.45)); gr.add_color_stop_rgb(1, 0.01, 0.01, 0.02)
    ctx.set_source(gr); ctx.fill()
    # neon front edge
    for lw, a in ((10, 0.12), (3, 0.85)):
        for i in range(i0, i1 + 1):
            if T.gap(i):
                continue
            h = T.h(i)
            ctx.move_to(i * G + F[0], h + F[1]); ctx.line_to((i + 1) * G + F[0], h + F[1])
            if not T.gap(i + 1) and T.h(i + 1) != h:
                ctx.line_to((i + 1) * G + F[0], T.h(i + 1) + F[1])
            if T.gap(i + 1):
                ctx.line_to((i + 1) * G + F[0], h + F[1] + 600)
            if T.gap(i - 1):
                ctx.move_to(i * G + F[0], h + F[1]); ctx.line_to(i * G + F[0], h + F[1] + 600)
        ctx.set_source_rgba(*edge, a); ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()


class Snow:
    def __init__(self, n=600, seed=3):
        r = random.Random(seed)
        self.p = [(r.random(), r.random(), r.uniform(0.5, 1.6)) for _ in range(n)]

    def draw(self, ctx, t, amt, wind=1.0):
        if amt <= 0.01:
            return
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for (u, v, sp) in self.p:
            w = 0.3 + 2.4 * amt * wind
            xx = ((u - t * 0.3 * sp * w) % 1.0) * (W + 100) - 50
            yy = ((v + t * 0.16 * sp + 0.04 * math.sin(t * 3 + u * 20)) % 1.0) * H
            L = 4 + 34 * amt * sp * wind
            ctx.move_to(xx, yy); ctx.line_to(xx + L, yy - L * 0.12)
            ctx.set_source_rgba(0.93, 0.96, 1, 0.5 * sp * min(1, amt + 0.3)); ctx.set_line_width(3 * sp); ctx.stroke()


RAIN = Rain(420, 9)
SNOW = Snow()


# ================================================================ audio mixer

_cache = {}


def load_sfx(name):
    if name not in _cache:
        p = os.path.join(SFX_DIR, name + '.mp3')
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'],
                             capture_output=True, check=True).stdout
        _cache[name] = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    return _cache[name]


class Mixer:
    def __init__(self, dur):
        self.dur = dur
        self.buf = np.zeros((int(dur * SR) + SR, 2), np.float32)

    def add(self, name, t, vol=1.0, rate=1.0, pan=0.0, fin=0.0, fout=0.0, length=None, loop=False):
        a = load_sfx(name)
        if rate != 1.0:
            n = int(len(a) / rate)
            idx = np.linspace(0, len(a) - 1, n)
            a = np.stack([np.interp(idx, np.arange(len(a)), a[:, c]) for c in (0, 1)], 1).astype(np.float32)
        if loop and length:
            need = int(length * SR)
            reps = need // len(a) + 1
            a = np.tile(a, (reps, 1))[:need]
        elif length:
            a = a[:int(length * SR)]
        a = a.copy() * vol
        if pan:
            a[:, 0] *= min(1, 1 - pan); a[:, 1] *= min(1, 1 + pan)
        if fin > 0:
            k = min(len(a), int(fin * SR)); a[:k] *= np.linspace(0, 1, k)[:, None]
        if fout > 0:
            k = min(len(a), int(fout * SR)); a[-k:] *= np.linspace(1, 0, k)[:, None]
        i0 = int(t * SR)
        if i0 >= len(self.buf):
            return
        i1 = min(len(self.buf), i0 + len(a))
        self.buf[i0:i1] += a[:i1 - i0]

    def write(self, path):
        b = self.buf[:int(self.dur * SR)]
        rms = np.sqrt((b ** 2).mean()) + 1e-9
        b = b * (10 ** (-15 / 20) / rms)
        b = np.tanh(b * 1.1) / np.tanh(1.1)
        b = np.clip(b, -0.98, 0.98)
        n = len(b)
        fade = int(0.4 * SR)
        b[-fade:] *= np.linspace(1, 0, fade)[:, None]
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', path],
                       input=b.astype(np.float32).tobytes(), check=True)


# ================================================================ screen helpers

def name_tag(ctx, x, y, s, col, a, size=26):
    if a <= 0.01:
        return
    text(ctx, s, x, y, size, col, a, font=FONT_B, glow=col, stroke=5)


def end_card(ctx, t, t0, title_lines, opts=None, prompt=None, title_col=(1, 1, 1), cast=None):
    if t < t0:
        return
    if cast:
        from finale import draw_cast
        if opts and all(isinstance(o[0], str) and o[0] in [c[0] for c in cast] or o[0] == 'or' for o in opts):
            opts = None          # the characters themselves replace the list of names
    p = ease(prog(t, t0, t0 + 0.45))
    ctx.rectangle(0, 0, W, H); ctx.set_source_rgba(0.01, 0.01, 0.03, 0.82 * p); ctx.fill()
    y = 560
    for i, ln in enumerate(title_lines):
        a = prog(t, t0 + 0.1 + i * 0.25, t0 + 0.35 + i * 0.25)
        text(ctx, ln, W / 2, y + i * 125, 112, title_col, a, stroke=8, glow=title_col,
             scale=lerp(1.4, 1, ease_out(prog(t, t0 + 0.1 + i * 0.25, t0 + 0.4 + i * 0.25))))
    y2 = y + len(title_lines) * 125 + 70
    if opts:
        for i, (s, c) in enumerate(opts):
            a = prog(t, t0 + 0.7 + i * 0.22, t0 + 0.95 + i * 0.22)
            text(ctx, s, W / 2, y2 + i * 100, 70, c, a, glow=c, stroke=6,
                 scale=lerp(1.5, 1, ease_out(prog(t, t0 + 0.7 + i * 0.22, t0 + 1.0 + i * 0.22))))
        y2 += len(opts) * 100 + 30
    if prompt:
        a = prog(t, t0 + 1.8, t0 + 2.1) * (0.75 + 0.25 * math.sin(t * 6))
        text(ctx, prompt, W / 2, y2 + 20, 46, (0.85, 0.85, 0.9), a, font=FONT_B)
    if cast:
        draw_cast(ctx, t, t0, cast, gy=1700)


def header(ctx, t, kicker, title, counter=None, until=99, glow=(1, 0.85, 0.4)):
    a = 1 - prog(t, until, until + 0.4)
    if a <= 0:
        return
    text(ctx, kicker, W / 2, 80, 30, (0.85, 0.85, 0.92), a, font=FONT_B, spacing=2, stroke=4)
    sc = lerp(1.18, 1.0, ease_out(prog(t, 0.0, 0.35))) * (1 + 0.025 * math.sin(t * 5) * (1 - prog(t, 2.5, 3.0)))
    text(ctx, title, W / 2, 152, 70 if len(title) < 22 else 60, (1, 1, 1), a, glow=glow, scale=sc, stroke=6)
    if counter:
        s, col = counter
        text(ctx, s, W / 2, 240, 60, col, prog(t, 1.0, 1.3) * a, glow=col, stroke=5)


CUES = {}
CAST_SFX = {
    'flag': [('swoosh', 0.5, 0.4), ('boom', 0.95, 0.3), ('sparkle', 1.0, 0.4)], 'jump': [('boing', 0.5, 0.4), ('boing', 1.1, 0.35), ('cheer2', 0.6, 0.3)],
    'cheer': [('cheer2', 0.4, 0.35)], 'flex': [('sparkle', 0.5, 0.4), ('bones', 0.4, 0.3)], 'thumbs': [('ding', 0.4, 0.45)],
    'clap': [('applause', 0.35, 0.35)], 'shh': [('tick', 0.4, 0.4)], 'wave': [('pop', 0.4, 0.4)], 'hi5': [('hit', 1.15, 0.6), ('sparkle', 1.2, 0.4)],
    'shrug': [('boing', 0.5, 0.25)], 'facepalm': [('hit', 0.45, 0.35), ('trombone', 0.6, 0.2)], 'shiver': [('heartbeat', 0.4, 0.4)],
    'think': [('tick', 0.4, 0.35), ('tick', 0.8, 0.35)], 'shout': [('megaphone', 0.35, 0.12)], 'cry': [('aww', 0.4, 0.3)],
    'dizzy': [('tick', 0.4, 0.3), ('boing', 0.5, 0.25)], 'ko': [('bones', 0.35, 0.4)], 'sleep': [('snore', 0.4, 0.4)],
}


def _cue(kind, t0):
    CUES[(kind, round(t0, 2))] = 1


def caption(ctx, t, t0, t1, s, y=330, size=64, col=(1, 1, 1), glow=None, font=FONT):
    if t < t0 or t > t1 + 0.3:
        return
    _cue('cap_big' if font == FONT and size >= 60 else 'cap', t0)
    a = prog(t, t0, t0 + 0.08) * (1 - prog(t, t1, t1 + 0.22))
    # viral pop: overshoot in, tiny settle wobble, quick squash out
    k = prog(t, t0, t0 + 0.32)
    sc = lerp(1.75, 1, back_out(k)) if k < 1 else 1 + 0.015 * math.sin((t - t0) * 6)
    sc *= 1 - 0.25 * prog(t, t1, t1 + 0.22)
    text(ctx, s, W / 2, y, size, col, a, font=font, stroke=9 if font == FONT else 7, glow=glow, scale=sc)


def fading_stamp(ctx, t, t0, t1, s, x, y, size, col, rot=-0.05, sub=None):
    if t < t0 or t > t1 + 0.4:
        return
    k = 1 - prog(t, t1, t1 + 0.4)
    _cue('stamp', t0)
    ctx.push_group()
    # comic impact burst behind every verdict
    from finale import burst
    bk = ease_out(prog(t, t0, t0 + 0.18))
    burst(ctx, x, y, size * 1.7 * bk * (1 + 0.04 * math.sin(t * 20)), n=13, fill=mix(col, (1, 0.85, 0.2), 0.45), seed=int(t0 * 7), inner=0.62, alpha=0.85)
    stamp(ctx, s, x, y, size, col, t - t0, rot=rot, sub=sub, sub_size=int(size * 0.6))
    ctx.pop_group_to_source(); ctx.paint_with_alpha(k)


# ================================================================ the video runner

class Video:
    DUR = 30.0
    theme = 'night'
    city = False

    def __init__(self):
        self.chars = []
        self.setup()
        for c in self.chars:
            c.T = self.T
            c.integrate(self.DUR + 1)
        self._camtrack = None
        self.spring = SkelSpring()
        self.cta = None
        self.make_cta()

    # --- overridables
    def make_cta(self): pass
    def setup(self): pass
    def dawn(self, t): return 0.0
    def rain(self, t): return 0.0
    def snow(self, t): return 0.0
    def cam_target(self, t): raise NotImplementedError
    def overlay(self, ctx, t): pass
    def world_extra(self, ctx, t, cam): pass
    def world_front(self, ctx, t, cam): pass
    def world_mid(self, ctx, t, cam): pass
    def char_fx(self, ctx, t, ch, sk): pass
    def style(self, t, ch): return ch.col, 1.0, 1.0   # color, glow, alpha

    def mood_map(self):
        """{name: [(t, face or None), ...]} story emotions; None hands back to the automatic face"""
        return {}

    def face(self, t, ch):
        """the face follows the story: scripted moods first, then what the body is doing"""
        if not hasattr(self, '_moods'):
            self._moods = self.mood_map()
        cur = None
        for (tm, fc) in self._moods.get(ch.name, []):
            if t >= tm:
                cur = fc
        if cur is not None:
            return cur
        sk = self.pose(ch, t)
        col, glow, alpha = self.style(t, ch)
        hip, neck = sk['hip'], sk['neck']
        lean = math.atan2(neck[0] - hip[0], hip[1] - neck[1])
        ground = self.T.y(ch.s(t))
        low = ground - hip[1] < 32
        lying = abs(lean) > 1.1
        failed = glow < 0.6
        if failed:
            return 'ko' if lying else ('cry' if low else 'sad')
        if lying:
            return 'dizzy'
        if low:
            return 'tired'
        hd = self.toon_head(sk)
        if sk['hA'][1] < hd[1] and sk['hB'][1] < hd[1] + 40:
            return 'grin'
        sp = speed_of(self.spring, ch.name)
        if sp > 170:
            return 'strain'
        if sp > 35:
            return 'determined' if self.T.y(ch.s(t) + 1) < ground else 'focus'
        return 'smile'

    @staticmethod
    def toon_head(sk):
        hip, neck = sk['hip'], sk['neck']
        d = math.hypot(neck[0] - hip[0], neck[1] - hip[1]) or 1
        k = (HEAD_Y - HIP_Y) * TU / d
        return hip[0] + (neck[0] - hip[0]) * k, hip[1] + (neck[1] - hip[1]) * k
    def tag_alpha(self, t, ch): return prog(t, 0.8, 1.2)
    def shakes(self): return []
    def flashes(self): return []
    def audio(self, mx): pass
    def step_sfx(self, ch, t): return ('step_stone_a', 'step_stone_b')

    # --- helpers
    def hip(self, ch, t):
        x, y = ch.s(t) * G, ch.T.y(ch.s(t)) - 60
        return x + ch.row * DX, y + ch.row * DY

    def follow(self, names, t, zoom=None, minsc=1.0, maxsc=2.2, dy=-40, weights=None):
        pts = [self.hip(self.by[n], t) for n in names]
        ws = weights or [1] * len(pts)
        cx = sum(p[0] * w for p, w in zip(pts, ws)) / sum(ws)
        cy = sum(p[1] * w for p, w in zip(pts, ws)) / sum(ws) + dy
        if zoom is None:
            xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
            spread = max(max(xs) - min(xs) + 420, (max(ys) - min(ys) + 520) * W / (H * 0.55))
            zoom = clamp(W / spread, minsc, maxsc)
        return cx, cy, zoom

    @property
    def by(self):
        return {c.name: c for c in self.chars}

    def camtrack(self):
        if self._camtrack is None:
            n = int(self.DUR * FPS) + 2
            tr = []
            cur = None
            for i in range(n):
                tgt = self.cam_target(i / FPS)
                if cur is None:
                    cur = tgt
                else:
                    k = 0.12
                    cur = tuple(lerp(c, g, k) for c, g in zip(cur, tgt))
                tr.append(cur)
            self._camtrack = tr
        return self._camtrack

    def cam(self, t):
        tr = self.camtrack()
        x = clamp(t * FPS, 0, len(tr) - 2)
        i = int(x)
        cx, cy, sc = (lerp(a, b, x - i) for a, b in zip(tr[i], tr[i + 1]))
        # handheld drift + zoom punch on impacts
        cx += 7 * math.sin(t * 0.61) + 3 * math.sin(t * 1.73 + 1.1)
        cy += 5 * math.sin(t * 0.47 + 2.0) + 2 * math.sin(t * 1.31)
        punch = 0.0
        for (ts, amp, d) in self.shakes():
            if t >= ts:
                punch += 0.011 * amp * math.exp(-(t - ts) * 6.5) * min(1, (t - ts) / 0.04 + 0.2)
        punch += 0.14 * math.exp(-t * 5)          # snap-zoom on the first frame
        return cx, cy, sc * (1 + punch)

    def frame(self, ctx, t):
        cam = self.cam(t)
        cx, cy, sc = cam
        dawn = self.dawn(t)
        draw_sky(ctx, self.theme, cam, t, dawn, city=self.city)
        shx = shy = 0
        for (ts, amp, d) in self.shakes():
            if 0 <= t - ts < d:
                k = 1 - (t - ts) / d
                shx += math.sin(t * 90) * amp * k; shy += math.cos(t * 77) * amp * k
        ctx.save()
        ctx.translate(W / 2 + shx, H * 0.56 + shy)
        ctx.scale(sc, sc)
        ctx.translate(-cx, -cy)
        self.world_extra(ctx, t, cam)
        nrows = max(c.row for c in self.chars) + 1
        draw_terrain(ctx, self.T, cam, nrows, self.theme, dawn)
        self.world_mid(ctx, t, cam)
        heads = []
        for ch in sorted(self.chars, key=lambda c: -c.row):
            sk = self.pose(ch, t)
            col, glow, alpha = self.style(t, ch)
            if alpha <= 0.01:
                continue
            ctx.save()
            ctx.translate(ch.row * DX, ch.row * DY)
            self.char_fx(ctx, t, ch, sk)
            dark = 0.12 * ch.row
            dcol = mix(col, (0.05, 0.05, 0.1), dark)
            toon_glow(ctx, sk, dcol, glow * alpha)
            sp = speed_of(self.spring, ch.name)
            if sp > 230:
                for j, gs in enumerate(self.spring.trail(ch.name, 3)):
                    draw_toon(ctx, gs, dcol, alpha=alpha * min(1, (sp - 230) / 200) * 0.18 / (j + 1), face=self.face(t, ch), t=t, seed=ch.row)
            draw_toon(ctx, sk, dcol, alpha=alpha, glow=glow, face=self.face(t, ch), t=t, seed=ch.row * 1.7,
                      stripe=mix(dcol, (1, 1, 1), 0.55) if ch.row % 2 else None, shadow_y=self.T.y(ch.s(t)))
            ctx.restore()
            hx, hy = self.toon_head(sk)
            heads.append((ch, (hx + ch.row * DX), (hy + ch.row * DY)))
        self.world_front(ctx, t, cam)
        ctx.restore()
        # name tags in screen space
        for ch, hx, hy in heads:
            sx = W / 2 + shx + (hx - cx) * sc
            sy = H * 0.56 + shy + (hy - cy) * sc - (HR + 14) * sc - 18 - (ch.row % 2) * 34
            col, glow, alpha = self.style(t, ch)
            name_tag(ctx, sx, sy, ch.label, col, self.tag_alpha(t, ch) * min(1, alpha), size=int(clamp(17 * sc, 20, 32)))
        RAIN.draw(ctx, 0, 0, W, H, t, self.rain(t))
        SNOW.draw(ctx, t, self.snow(t))
        for (tf, a) in self.flashes():
            d = t - tf
            if 0 <= d < 0.45:
                ctx.set_source_rgba(1, 0.97, 0.9, a * (1 - d / 0.45) ** 2); ctx.paint()
        vg = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.75)
        vg.add_color_stop_rgba(0, 0, 0, 0, 0); vg.add_color_stop_rgba(1, 0, 0, 0, 0.45)
        ctx.set_source(vg); ctx.paint()
        self.overlay(ctx, t)
        if self.cta:
            self.cta.draw(ctx, t)
        self.viral_overlay(ctx, t)
        if t > self.DUR - 0.5:
            ctx.set_source_rgba(0, 0, 0, prog(t, self.DUR - 0.5, self.DUR)); ctx.paint()

    hook = 'WAIT FOR THE END'

    def impacts(self):
        return [ts for (ts, amp, d) in self.shakes() if amp >= 6]

    def viral_overlay(self, ctx, t):
        # impact frame: radial speed lines
        for ts in self.impacts():
            d = t - ts
            if 0 <= d < 0.32:
                k = 1 - d / 0.32
                r = random.Random(int(ts * 100))
                for i in range(34):
                    a = i / 34 * 2 * math.pi + r.uniform(-0.05, 0.05)
                    r0 = 520 + r.uniform(0, 160) - 120 * (1 - k)
                    ctx.move_to(W / 2 + math.cos(a) * r0, H * 0.5 + math.sin(a) * r0)
                    ctx.line_to(W / 2 + math.cos(a) * 1500, H * 0.5 + math.sin(a) * 1500)
                    ctx.set_source_rgba(1, 1, 1, 0.55 * k); ctx.set_line_width(r.uniform(3, 10)); ctx.stroke()
        # hook in the first seconds (retention)
        if t < 3.2 and self.hook:
            a = 1 - prog(t, 2.9, 3.2)
            sc = lerp(1.25, 1, back_out(prog(t, 0.0, 0.3))) * (1 + 0.04 * math.sin(t * 9))
            ctx.save(); ctx.translate(W / 2, 1640); ctx.scale(sc, sc)
            w = text_width(ctx, self.hook, 40, FONT) + 70
            rrect(ctx, -w / 2, -38, w, 76, 38); ctx.set_source_rgba(1, 0.2, 0.3, 0.92 * a); ctx.fill()
            text(ctx, self.hook, 0, 0, 40, (1, 1, 1), a, stroke=0)
            ctx.restore()
        # opening punch: flash from white instead of a fade from black

        # retention progress bar
        p = clamp(t / self.DUR)
        ctx.rectangle(0, H - 12, W, 12); ctx.set_source_rgba(1, 1, 1, 0.12); ctx.fill()
        g = cairo.LinearGradient(0, 0, W * p, 0)
        g.add_color_stop_rgb(0, 1, 0.25, 0.35); g.add_color_stop_rgb(1, 1, 0.8, 0.25)
        ctx.rectangle(0, H - 12, W * p, 12); ctx.set_source(g); ctx.fill()

    MOOD_SFX = {
        'shock': [('boing', 0.3, 1.25), ('gasp', 0.22, 1.0)], 'scared': [('gasp', 0.3, 1.0)], 'cry': [('aww', 0.22, 1.1)],
        'ko': [('bones', 0.35, 1.0), ('tick', 0.2, 1.6)], 'dizzy': [('tick', 0.25, 1.4), ('boing', 0.2, 0.8)],
        'grin': [('sparkle', 0.3, 1.0)], 'laugh': [('pop', 0.3, 0.8), ('pop', 0.25, 1.0)], 'proud': [('chime', 0.25, 1.0)],
        'strain': [('bones', 0.22, 1.2)], 'angry': [('hit', 0.25, 0.8)], 'smug': [('tick', 0.22, 0.9)], 'sleep': [('snore', 0.25, 1.0)],
        'determined': [('swoosh', 0.22, 1.2)], 'hopeful': [('chime', 0.2, 1.2)], 'sad': [('down', 0.18, 1.0)],
        'shout': [('megaphone', 0.1, 1.1)], 'worried': [('heartbeat', 0.25, 1.0)],
    }

    def auto_sfx(self, mx):
        """layered sound design that follows the picture: faces, name tags, camera whips, the hook, the end scene"""
        rnd = random.Random(11)
        moods = self.mood_map()
        for name, keys in moods.items():
            last = None
            for (tm, fc) in keys:
                if tm > 0.2 and isinstance(fc, str) and fc != last and tm < self.DUR - 8:
                    for j, (snd, vol, rate) in enumerate(self.MOOD_SFX.get(fc, [])):
                        mx.add(snd, tm + j * 0.06, vol, rate=rate * rnd.uniform(0.94, 1.06), pan=rnd.uniform(-0.3, 0.3))
                last = fc
        # name tags pop in one by one
        for i, ch in enumerate(sorted(self.chars, key=lambda c: c.row)):
            for k in range(1, int(4 * FPS)):
                if self.tag_alpha(k / FPS, ch) > 0.5:
                    mx.add('pop', k / FPS, 0.3, rate=1 + 0.08 * i)
                    break
        # whoosh on every fast camera move
        tr = self.camtrack()
        lastw = -9
        for i in range(2, len(tr) - 1):
            v = math.hypot(tr[i][0] - tr[i - 1][0], tr[i][1] - tr[i - 1][1]) * tr[i][2] + abs(tr[i][2] - tr[i - 1][2]) * 900
            if v > 14 and i / FPS - lastw > 1.2:
                mx.add('whoosh', i / FPS, 0.28, rate=rnd.uniform(0.9, 1.1)); lastw = i / FPS
        # the opening: title hit + hook notification
        mx.add('boom', 0.0, 0.35); mx.add('swoosh', 0.0, 0.4); mx.add('notif', 0.15, 0.5)
        # a riser builds into every verdict stamp
        for (kind, t0) in CUES:
            if kind == 'stamp' and t0 > 1.2:
                mx.add('riser', t0 - 1.0, 0.18, length=1.0, fout=0.1)
            if kind.startswith('cast:'):
                act = kind[5:]
                mx.add('thump', t0, 0.35); mx.add('pop', t0 + 0.02, 0.3)
                for (snd, dt, vol) in CAST_SFX.get(act, []):
                    mx.add(snd, t0 + dt, vol)

    def sat(self, t):
        """colour saturation of the final grade (1 = untouched, 0 = black and white)"""
        return 1.25

    def post(self, surf, t):
        """grade every frame: punchier contrast + saturation, film grain, RGB split on impacts"""
        surf.flush()
        a = np.ndarray((H, W, 4), np.uint8, surf.get_data())
        c = a[:, :, :3].astype(np.int32)
        c = LUT[c].astype(np.int32)
        g = (c[:, :, 2] * 77 + c[:, :, 1] * 150 + c[:, :, 0] * 29) >> 8
        sat = int(round(self.sat(t) * 64))
        c = g[:, :, None] + ((c - g[:, :, None]) * sat >> 6)
        c += GRAIN[int(t * FPS) % len(GRAIN)][:, :, None]
        ab = 0.0
        for ts in self.impacts():
            if 0 <= t - ts < 0.18:
                ab = max(ab, 14 * (1 - (t - ts) / 0.18))
        if ab >= 1:
            k = int(ab)
            c[:, :, 2] = np.roll(c[:, :, 2], k, axis=1)
            c[:, :, 0] = np.roll(c[:, :, 0], -k, axis=1)
        np.clip(c, 0, 255, out=c)
        a[:, :, :3] = c.astype(np.uint8)
        surf.mark_dirty()

    def to_screen(self, t, x, y):
        cx, cy, sc = self.cam(t)
        return W / 2 + (x - cx) * sc, H * 0.56 + (y - cy) * sc

    def pose(self, ch, t):
        T = ch.T
        return self.spring.get(ch.name, t, ch.skel, ph=ch.row * 1.9 + len(ch.name))

    def head_screen(self, t, name):
        ch = self.by[name]
        hx, hy = self.toon_head(self.pose(ch, t))
        return self.to_screen(t, hx + ch.row * DX, hy + ch.row * DY)

    def build_audio(self, path):
        mx = Mixer(self.DUR)
        # automatic footsteps
        rnd = random.Random(1)
        for ch in self.chars:
            last = math.floor(ch.s(0))
            for i in range(1, int(self.DUR * FPS)):
                t = i / FPS
                s = ch.s(t)
                k = math.floor(s)
                if k != last:
                    names = self.step_sfx(ch, t)
                    if names:
                        v = abs(ch.speed_fn(t))
                        vol = (0.32 - 0.05 * ch.row) * clamp(0.6 + v * 0.12, 0.6, 1.2)
                        mx.add(rnd.choice(names), t, vol, rate=rnd.uniform(0.9, 1.12), pan=clamp((self.hip(ch, t)[0] - self.cam(t)[0]) / 900, -0.6, 0.6))
                    last = k
        self.audio(mx)
        if not CUES:
            # cues are collected while drawing: run the overlay once per frame without rendering pixels
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8); c = cairo.Context(surf)
            for i in range(0, int(self.DUR * FPS), 2):
                self.overlay(c, i / FPS)
        for (kind, t0) in sorted(CUES):
            if kind == 'cap_big':
                mx.add('whoosh', max(0, t0 - 0.05), 0.35); mx.add('impact', t0 + 0.02, 0.22)
            elif kind == 'cap':
                mx.add('pop', t0, 0.3, rate=1.1)
            elif kind == 'stamp':
                mx.add('impact', t0, 0.45); mx.add('swoosh', max(0, t0 - 0.08), 0.3)
        for ts in self.impacts():
            mx.add('boom', ts, 0.25)
        self.auto_sfx(mx)
        if self.cta:
            self.cta.audio(mx)
        mx.write(path)

    def render(self, out, stills=None):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        if stills:
            for tt in stills:
                self.frame(ctx, tt); self.post(surf, tt); surf.write_to_png(f'{out}_{tt:05.2f}.png')
            return
        base = out[:-4]
        wr = Writer(base + '_v.mp4')
        for i in range(int(self.DUR * FPS)):
            self.frame(ctx, i / FPS); self.post(surf, i / FPS); wr.write(surf)
        wr.close()
        self.build_audio(base + '_a.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', base + '_v.mp4', '-i', base + '_a.wav', '-c:v', 'copy', '-c:a', 'aac',
                        '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
        os.remove(base + '_v.mp4'); os.remove(base + '_a.wav')


def main(VideoCls, default_out):
    v = VideoCls()
    args = sys.argv[1:]
    if args and args[0] == 'stills':
        v.render(args[1], [float(x) for x in args[2:]])
    elif args and args[0] == 'audio':
        v.build_audio(args[1])
    else:
        v.render(args[0] if args else default_out)


def finish_gate(ctx, fx, label='FINISH'):
    """flat 2D finish: checkered ground strip, two poles and a banner"""
    for j in range(3):
        for r in range(6):
            ctx.rectangle(fx + r * 8, -3 + j * 4 - 4, 8, 4)
            ctx.set_source_rgb(*((1, 1, 1) if (j + r) % 2 else (0.05, 0.05, 0.05))); ctx.fill()
    for px in (fx - 70, fx + 118):
        ctx.move_to(px, 0); ctx.line_to(px, -240)
        ctx.set_source_rgba(0.9, 0.9, 0.95, 1); ctx.set_line_width(6); ctx.stroke()
    rrect(ctx, fx - 80, -255, 208, 56, 8); ctx.set_source_rgba(0.06, 0.06, 0.1, 0.95); ctx.fill_preserve()
    ctx.set_source_rgba(1, 0.85, 0.35, 1); ctx.set_line_width(3); ctx.stroke()
    text(ctx, label, fx + 24, -227, 32, (1, 0.85, 0.35), 1, glow=(1, 0.7, 0.2))


def bleachers(ctx, cx, sc, y=-34):
    """dark stand behind the runners for crowds"""
    ctx.rectangle(cx - W / sc, y, 2 * W / sc, -y); ctx.set_source_rgba(0.04, 0.04, 0.08, 0.85); ctx.fill()
