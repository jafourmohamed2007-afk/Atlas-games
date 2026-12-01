"""Secondary-motion layer: springs on upper-body joints (follow-through, overshoot), hip momentum,
idle breathing/sway, bone-length preservation and motion trails. Feet stay exactly where the gait puts them."""
import math
from engine import PTS, Body, mix, lerp

# joint: (frequency Hz, damping ratio)
PARAMS = {
    'neck': (8.5, 0.75),
    'head': (4.5, 0.6),
    'eA': (5.5, 0.7), 'eB': (5.5, 0.7),
    'hA': (3.6, 0.55), 'hB': (3.6, 0.55),
    'kA': (13.0, 0.9), 'kB': (13.0, 0.9),
}
HIP = (10.0, 0.8)
CHAIN = [('neck', 'hip'), ('head', 'neck'), ('eA', 'neck'), ('hA', 'eA'), ('eB', 'neck'), ('hB', 'eB')]


def _sub(a, b): return (a[0] - b[0], a[1] - b[1])
def _add(a, b): return (a[0] + b[0], a[1] + b[1])


def _norm(v, L):
    d = math.hypot(*v)
    if d < 1e-6:
        return (0.0, -L)
    return (v[0] / d * L, v[1] / d * L)


def life(sk, t, ph):
    """idle breathing + subtle sway added to any pose"""
    b = math.sin(t * 2.3 + ph)
    s2 = math.sin(t * 1.3 + ph * 2.1)
    out = dict(sk)
    out['neck'] = (sk['neck'][0] + 0.4 * s2, sk['neck'][1] - 0.9 * b)
    out['head'] = (sk['head'][0] + 0.6 * s2, sk['head'][1] - 1.1 * b)
    for k, sgn in (('hA', 1), ('hB', -1)):
        out[k] = (sk[k][0] + 0.7 * math.sin(t * 1.1 + ph + sgn), sk[k][1] + 0.6 * math.sin(t * 1.4 + ph * 0.5 + sgn))
    return out


class SkelSpring:
    def __init__(self, dt=1 / 60):
        self.dt = dt
        self.cache = {}

    def _init(self, tgt):
        st = {'hip': [tgt['hip'], (0.0, 0.0)]}
        for j in PARAMS:
            st[j] = [_sub(tgt[j], tgt['hip']), (0.0, 0.0)]
        return st

    def _step(self, st, tgt, h):
        # hips follow the gait exactly (feet are planted, so lagging hips would stretch the legs)
        st['hip'] = [tgt['hip'], (0.0, 0.0)]
        for j, (f, z) in PARAMS.items():
            p, v = st[j]
            target = _sub(tgt[j], tgt['hip'])
            if math.hypot(*_sub(target, p)) > 160:
                st[j] = [target, (0.0, 0.0)]
                continue
            w = 2 * math.pi * f
            a = (w * w * (target[0] - p[0]) - 2 * z * w * v[0], w * w * (target[1] - p[1]) - 2 * z * w * v[1])
            v = (v[0] + a[0] * h, v[1] + a[1] * h)
            st[j] = [(p[0] + v[0] * h, p[1] + v[1] * h), v]

    def _build(self, st, tgt):
        hip = st['hip'][0]
        raw = {j: _add(hip, st[j][0]) for j in PARAMS}
        raw['hip'] = hip
        for f in ('fA', 'fB'):
            raw[f] = tgt[f]
        raw['facing'] = tgt['facing']
        return rigid(raw, hint=tgt)

    def get(self, key, t, target_fn, ph=0.0, alive=True):
        fn = (lambda tt: life(target_fn(tt), tt, ph)) if alive else target_fn
        c = self.cache.get(key)
        if c is None or t < c['t'] - 1e-6 or t - c['t'] > 0.25:
            t0 = max(0.0, t - 1.0)
            st = self._init(fn(t0))
            cur = t0
            hist = []
        else:
            st, cur, hist = c['st'], c['t'], c['hist']
        while cur < t - 1e-9:
            h = min(self.dt, t - cur)
            cur += h
            self._step(st, fn(cur), h)
        sk = self._build(st, fn(t))
        hist = (hist + [(t, sk)])[-6:]
        self.cache[key] = {'t': cur, 'st': st, 'hist': hist}
        return sk

    def trail(self, key, n=3, step=1):
        """previous skeletons (newest first) for afterimages"""
        c = self.cache.get(key)
        if not c:
            return []
        h = c['hist'][:-1][::-1]
        return [s for _, s in h[0:n * step:step]]


def speed_of(spring, key):
    c = spring.cache.get(key)
    if not c or len(c['hist']) < 2:
        return 0.0
    (t1, a), (t2, b) = c['hist'][-2], c['hist'][-1]
    if t2 - t1 <= 0:
        return 0.0
    return math.hypot(b['hip'][0] - a['hip'][0], b['hip'][1] - a['hip'][1]) / (t2 - t1)


# ---------------------------------------------------------------- fixed bone lengths
B_TORSO, B_HEAD = Body.TORSO, Body.NECK + Body.HEAD
B_UARM, B_FARM, B_THIGH, B_SHIN = Body.UARM, Body.FARM, Body.THIGH, Body.SHIN


def _two_bone(root, mid_hint, end, a, b, facing, side_hint=None):
    """place `mid` so |root-mid| = a and |mid-end| = b, keeping the hint's bend side; end pulled in if out of reach"""
    dx, dy = end[0] - root[0], end[1] - root[1]
    d = math.hypot(dx, dy)
    lo, hi = abs(a - b) + 0.5, a + b - 0.05
    if d < 1e-6:
        dx, dy, d = 0.0, 1.0, 1.0
    dc = min(max(d, lo), hi)
    ux, uy = dx / d, dy / d
    end2 = (root[0] + ux * dc, root[1] + uy * dc)
    ca = max(-1.0, min(1.0, (a * a + dc * dc - b * b) / (2 * a * dc)))
    along, perp = a * ca, a * math.sqrt(max(0.0, 1 - ca * ca))
    if side_hint is not None:
        sg = side_hint
    else:
        side = (mid_hint[0] - root[0]) * uy - (mid_hint[1] - root[1]) * ux
        sg = 1.0 if side > 0 else -1.0
    mid = (root[0] + ux * along + uy * perp * sg, root[1] + uy * along - ux * perp * sg)
    return mid, end2


def _side(root, mid, end, a, facing, forward):
    """stable bend side taken from the clean pose; nearly-straight limbs default to a natural bend"""
    ux, uy = end[0] - root[0], end[1] - root[1]
    d = math.hypot(ux, uy) or 1.0
    side = ((mid[0] - root[0]) * uy - (mid[1] - root[1]) * ux) / d
    if abs(side) < 0.12 * a:
        return (1.0 if uy >= 0 else -1.0) * (facing if forward else -facing)
    return 1.0 if side > 0 else -1.0


def rigid(sk, hint=None):
    """re-impose exact bone lengths on any skeleton (fixes shrinking limbs during blends)"""
    hint = hint or sk
    hip = sk['hip']
    f = sk.get('facing', 1)
    out = {'hip': hip, 'facing': f}
    out['neck'] = _add(hip, _norm(_sub(sk['neck'], hip), B_TORSO))
    out['head'] = _add(out['neck'], _norm(_sub(sk['head'], sk['neck']), B_HEAD))
    for e, h in (('eA', 'hA'), ('eB', 'hB')):
        sd = _side(hint['neck'], hint[e], hint[h], B_UARM, f, forward=False)
        out[e], out[h] = _two_bone(out['neck'], sk[e], sk[h], B_UARM, B_FARM, f, sd)
    for k, ft in (('kA', 'fA'), ('kB', 'fB')):
        sd = _side(hint['hip'], hint[k], hint[ft], B_THIGH, f, forward=True)
        out[k], out[ft] = _two_bone(hip, sk[k], sk[ft], B_THIGH, B_SHIN, f, sd)
    return out
