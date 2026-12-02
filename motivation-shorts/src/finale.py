"""End-of-video cast scene in the stick-figure skill's style: every character comes back and does its own
action (planting a flag, KO with circling stars, crying, sleeping, shrugging, high-fiving...), with the
skill's cartoon effects (burst, star, puff, sweat, sparkle, tears, Zzz)."""
import math, random
import cairo
from engine import make_skel, mix, clamp, lerp, ease, ease_out, back_out, prog, text, FONT, FONT_B
from toon import draw_toon, ellipse, INK, U

TAU = 2 * math.pi


# ------------------------------------------------------------------ effects (lib.js)

def _fs(ctx, fill, lw, stroke=INK):
    if fill:
        ctx.set_source_rgb(*fill); ctx.fill_preserve()
    ctx.set_source_rgb(*stroke); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()


def burst(ctx, x, y, r, n=11, fill=(1, 0.82, 0.23), seed=5, inner=0.55, alpha=1.0):
    if r <= 1 or alpha <= 0:
        return
    R = random.Random(seed)
    ctx.push_group()
    for i in range(n * 2):
        a = i / (n * 2) * TAU
        rr = r * inner * (0.85 + R.random() * 0.3) if i % 2 else r * (0.8 + R.random() * 0.4)
        (ctx.move_to if i == 0 else ctx.line_to)(x + math.cos(a) * rr, y + math.sin(a) * rr)
    ctx.close_path(); _fs(ctx, fill, r * 0.07)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)


def star5(ctx, x, y, r, rot=0.0, fill=(1, 0.88, 0.3)):
    for i in range(10):
        a = rot - math.pi / 2 + i * math.pi / 5
        rr = r * 0.45 if i % 2 else r
        (ctx.move_to if i == 0 else ctx.line_to)(x + math.cos(a) * rr, y + math.sin(a) * rr)
    ctx.close_path(); _fs(ctx, fill, r * 0.18)


def puff(ctx, x, y, r, col=(0.95, 0.94, 0.9), seed=3, alpha=1.0):
    if alpha <= 0 or r <= 1:
        return
    R = random.Random(seed)
    blobs = []
    for _ in range(6):
        a = R.random() * TAU; d = r * (0.3 + R.random() * 0.5)
        blobs.append((x + math.cos(a) * d, y + math.sin(a) * d * 0.7, r * (0.35 + R.random() * 0.3)))
    ctx.push_group()
    for b in blobs:
        ctx.new_sub_path(); ctx.arc(b[0], b[1], b[2], 0, TAU)
    ctx.set_source_rgb(*INK); ctx.set_line_width(r * 0.12); ctx.stroke()
    for b in blobs:
        ctx.new_sub_path(); ctx.arc(b[0], b[1], b[2], 0, TAU)
    ctx.set_source_rgb(*col); ctx.fill()
    for b in blobs:
        ctx.new_sub_path(); ctx.arc(b[0] - b[2] * 0.1, b[1] - b[2] * 0.25, b[2] * 0.5, 0, TAU)
    ctx.set_source_rgba(1, 1, 1, 0.55); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)


def sweat(ctx, x, y, s, a=1.0):
    if a <= 0:
        return
    ctx.push_group()
    ctx.move_to(x, y - s); ctx.curve_to(x + s * 0.5, y - s * 0.3, x + s * 0.5, y + s * 0.4, x, y + s * 0.55)
    ctx.curve_to(x - s * 0.5, y + s * 0.4, x - s * 0.5, y - s * 0.3, x, y - s); ctx.close_path()
    _fs(ctx, (0.56, 0.85, 1), s * 0.16)
    ctx.new_sub_path(); ctx.arc(x - s * 0.12, y + s * 0.05, s * 0.14, 0, TAU); ctx.set_source_rgb(1, 1, 1); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)


def sparkle(ctx, x, y, r, a=1.0):
    if a <= 0 or r <= 0.5:
        return
    ctx.push_group()
    ctx.move_to(x, y - r); ctx.curve_to(x, y, x, y, x + r, y); ctx.curve_to(x, y, x, y, x, y + r)
    ctx.curve_to(x, y, x, y, x - r, y); ctx.curve_to(x, y, x, y, x, y - r); ctx.close_path()
    ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve(); ctx.set_source_rgba(1, 0.9, 0.47, 0.9); ctx.set_line_width(r * 0.08); ctx.stroke()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)


# ------------------------------------------------------------------ poses (local: feet at y=0, x=0 centre)

def _stand(f=1, lean=0.03, armA=(-0.15, 0.1), armB=(0.15, 0.25), y=-70, tilt=0.0, x=0.0, spread=9):
    return make_skel((x, y), lean, f, armA, armB, legs=((x + spread * f, 0), (x - (spread - 2) * f, 0)), head_tilt=tilt)


def pose(action, u, f=1, ph=0.0):
    """returns (skeleton, face, extra state)"""
    w = math.sin(u * 7 + ph)
    if action == 'flag':
        r = ease(prog(u, 0.6, 1.0))
        hop = abs(math.sin(u * 5)) * 10 * prog(u, 1.2, 1.4)
        sk = make_skel((0, -70 - hop), 0.02, f, (lerp(0.4, 2.7, r), lerp(0.8, 2.9, r)), (0.3, 0.6 + 0.2 * w),
                       legs=((12 * f, -hop), (-10 * f, -hop)), head_tilt=-0.15)
        return sk, 'grin', {'flag': r}
    if action == 'jump':
        k = abs(math.sin(u * 5.2 + ph))
        hop = k * 46 * prog(u, 0.5, 0.7)
        sk = make_skel((0, -66 - hop), -0.05, f, (2.6 + 0.3 * w, 3.0), (-2.6 - 0.3 * w, -3.0),
                       legang=((0.25 * k, -0.6 * k + 0.25 * k), (-0.25 * k, -0.25 * k - 0.6 * k)) if hop > 4 else None,
                       legs=None if hop > 4 else ((12, 0), (-12, 0)), head_tilt=-0.1)
        return sk, 'grin', {'peak': k}
    if action == 'cheer':
        sk = make_skel((0, -70 + 2 * abs(w)), 0.0, f, (2.4 + 0.4 * w, 2.9), (-2.4 + 0.4 * w, -2.9), legs=((12, 0), (-12, 0)), head_tilt=-0.15)
        return sk, 'grin', {}
    if action == 'flex':
        sk = make_skel((0, -70 + 1.5 * math.sin(u * 9)), -0.06, f, (1.6, 3.1), (-1.6, -3.1), legs=((16, 0), (-16, 0)), head_tilt=-0.15)
        return sk, 'smug', {}
    if action == 'thumbs':
        sk = make_skel((0, -70), 0.03, f, (1.4, 2.9 + 0.1 * w), (0.15, 0.3), legs=((10 * f, 0), (-9 * f, 0)), head_tilt=-0.1)
        return sk, 'grin', {'thumb': 1}
    if action == 'clap':
        c = abs(math.sin(u * 9 + ph))
        sk = make_skel((0, -70), 0.04, f, (1.1, 1.9 - 0.35 * c), (1.1, 1.9 + 0.35 * c), legs=((10 * f, 0), (-9 * f, 0)), head_tilt=-0.1)
        return sk, 'grin', {'clap': c}
    if action == 'shh':
        sk = make_skel((0, -70), 0.0, f, (0.6, 2.95), (0.1, 0.3), legs=((9 * f, 0), (-8 * f, 0)), head_tilt=0.05)
        return sk, 'smug', {'shh': 1}
    if action == 'wave':
        sk = make_skel((0, -70), 0.02, f, (2.5, 2.7 + 0.5 * math.sin(u * 10 + ph)), (0.15, 0.3), legs=((10 * f, 0), (-9 * f, 0)), head_tilt=-0.1)
        return sk, 'smile', {}
    if action == 'hi5':
        # walk together then slap hands overhead
        k = ease(prog(u, 0.5, 1.15))
        x = lerp(-60 * f, 0, k)
        hit = prog(u, 1.15, 1.3)
        sk = make_skel((x, -70), lerp(0.1, -0.05, hit), f, (lerp(0.3, 2.45, k), lerp(0.4, 2.6, k)), (0.2, 0.5),
                       legs=((x + 12 * f, 0), (x - 10 * f, 0)), head_tilt=-0.15)
        return sk, 'grin' if u > 1.15 else 'smile', {'hi5': hit, 'x': x}
    if action == 'shrug':
        s_ = 0.5 + 0.5 * math.sin(u * 3.2 + ph)
        sk = make_skel((0, -70 + 2 * s_), 0.0, f, (1.25, 0.2 - 0.3 * s_), (-1.25, -0.2 + 0.3 * s_), legs=((10, 0), (-10, 0)), head_tilt=0.15 * s_)
        return sk, dict(eyes='half', mouth='flat', browUp=1), {'sweat': 1}
    if action == 'facepalm':
        sk = make_skel((0, -68), 0.18, f, (0.7, 2.85), (0.1, 0.25), legs=((10 * f, 0), (-9 * f, 0)), head_tilt=0.45 + 0.05 * w)
        return sk, dict(eyes='squint', mouth='frown'), {'sweat': 1}
    if action == 'shiver':
        sh = 2.2 * math.sin(u * 45)
        sk = make_skel((sh, -60), 0.35, f, (1.3, 2.9), (1.1, 2.8), legs=((14 + sh, 0), (-10 + sh, 0)), head_tilt=0.3)
        return sk, 'shock', {'sweat': 1}
    if action == 'think':
        sk = make_skel((0, -70), 0.05, f, (0.9, 2.5), (0.6, 1.9), legs=((9 * f, 0), (-8 * f, 0)), head_tilt=0.3 + 0.05 * math.sin(u * 2))
        return sk, dict(eyes='normal', mouth='flat', look=(0.5 * f, -0.8), browOne=1), {'q': 1}
    if action == 'shout':
        sk = make_skel((0, -72 + 1.5 * abs(w)), -0.1, f, (1.3, 2.3), (1.4 + 0.2 * w, 2.7), legs=((14 * f, 0), (-14 * f, 0)), head_tilt=-0.3)
        return sk, 'shout', {'lines': 1}
    if action == 'cry':
        sob = math.sin(u * 22) * 1.3
        sk = make_skel((0, -8 + sob), 0.55, f, (0.55, 2.5), (0.7, 2.7), legs=((44 * f, 0), (34 * f, 0)), head_tilt=0.55)
        return sk, 'cry', {'tears': 1}
    if action == 'dizzy':
        sk = make_skel((0, -8), 0.2 + 0.05 * math.sin(u * 4), f, (0.9, 1.5), (0.5, 0.8), legs=((50 * f, 0), (40 * f, 0)), head_tilt=0.15 * math.sin(u * 4))
        return sk, 'dizzy', {'stars': 1}
    if action in ('ko', 'sleep'):
        b = math.sin(u * 2.2)
        sk = make_skel((0, -9 + 0.8 * b), -1.5 * f / abs(f), f, (-1.4, -1.5), (-1.3, -1.7), legang=((1.45, 1.5), (1.4, 1.55)))
        return sk, ('ko' if action == 'ko' else 'sleep'), ({'stars': 1} if action == 'ko' else {'zzz': 1})
    return _stand(f), 'smile', {}


# ------------------------------------------------------------------ the scene

def draw_cast(ctx, t, t0, cast, gy=1650, scale=1.32, tag=True, from_y=None):
    """cast: list of (name, colour, action[, facing]). Drawn in screen space at the bottom of the end card."""
    n = len(cast)
    if n == 0 or t < t0:
        return
    xs = [lerp(200, 880, (i + 0.5) / n) if n > 1 else 540 for i in range(n)]
    if n == 2:
        xs = [330, 750]
    for i, entry in enumerate(cast):
        name, col, action = entry[:3]
        f = entry[3] if len(entry) > 3 else (1 if xs[i] < 540 else -1)
        ts = t0 + 0.25 + i * 0.16
        if t < ts:
            continue
        from scene import _cue
        _cue('cast:' + action, ts + 0.28)
        u = t - ts
        # drop in from above with a squash and a dust puff
        land = 0.28
        dy = -(1 - ease(min(1, u / land)) ** 1) * 520 if u < land else 0.0
        sq = 1.0
        if land <= u < land + 0.25:
            k = (u - land) / 0.25
            sq = 1 - 0.18 * math.sin(math.pi * k) * (1 - k)
        sk, face, ex = pose(action, max(0.0, u - land), f, ph=i * 1.3)
        x0 = xs[i]
        ctx.save()
        ctx.translate(x0, gy + dy)
        ctx.scale(scale, scale * sq)
        # floor shadow
        if dy > -200:
            ellipse(ctx, 0, 2, 0.2 * U * (1 + dy / 600), 0.03 * U); ctx.set_source_rgba(0, 0, 0, 0.35); ctx.fill()
        if action == 'flag':
            _flag(ctx, sk, col, t, ex['flag'], f)
        if action == 'jump' and ex['peak'] > 0.97 and u > land + 0.5:
            burst(ctx, 0, -230, 70, fill=mix(col, (1, 1, 1), 0.3), seed=int(t * 10), alpha=0.9)
        draw_toon(ctx, sk, col, face=face, t=t, seed=i * 2.1)
        hx, hy = _head(sk)
        if ex.get('stars'):
            for k in range(3):
                a = t * 4 + k * TAU / 3
                star5(ctx, hx + math.cos(a) * 52, hy - 52 + math.sin(a) * 12, 11, rot=t * 3)
        if ex.get('zzz'):
            for k in range(3):
                p = ((t * 0.6) + k / 3) % 1
                text(ctx, 'Z', hx + 30 + p * 50, hy - 40 - p * 90, int(20 + 16 * p), (0.85, 0.9, 1), (1 - p) * 0.9, font=FONT)
        if ex.get('sweat'):
            p = (t * 0.9 + i * 0.3) % 1
            sweat(ctx, hx + 46 * f, hy - 30 + p * 30, 13, a=1 - p)
        if ex.get('tears'):
            for k in range(2):
                p = (t * 1.6 + k * 0.5) % 1
                sweat(ctx, hx + (k * 2 - 1) * 18 + 10 * f, hy + 10 + p * 70, 7, a=1 - p)
        if ex.get('q'):
            text(ctx, '?', hx + 50 * f, hy - 70 + 4 * math.sin(t * 3), 48, (1, 1, 1), 0.95, stroke=5)
        if ex.get('lines'):
            for k in range(3):
                a = -0.5 + k * 0.5
                r0 = 60 + ((t * 120) % 25)
                ctx.move_to(hx + f * math.cos(a) * r0, hy + math.sin(a) * r0)
                ctx.line_to(hx + f * math.cos(a) * (r0 + 22), hy + math.sin(a) * (r0 + 22))
                ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(4); ctx.stroke()
        if ex.get('hi5', 0) > 0 and f > 0:
            hp = ex['hi5']
            burst(ctx, ex['x'] + 60, -300, 60 * ease_out(hp) * (1 - prog(t - ts - land, 1.6, 2.0)), fill=(1, 0.85, 0.25), seed=2)
        if ex.get('thumb') or action in ('flag', 'cheer', 'flex'):
            for k in range(3):
                p = ((t * 0.8) + k / 3 + i * 0.2) % 1
                sparkle(ctx, (k - 1) * 70 + 20 * math.sin(k * 3 + t), -260 - p * 60, 14 * math.sin(math.pi * p), a=1)
        if land <= u < land + 0.5:
            pa = 1 - (u - land) / 0.5
            puff(ctx, -60, -12, 26 * (1 + (u - land) * 2), seed=i + 3, alpha=pa)
            puff(ctx, 60, -12, 26 * (1 + (u - land) * 2), seed=i + 7, alpha=pa)
        ctx.restore()
        if tag:
            a = prog(t, ts + 0.3, ts + 0.6)
            ty = gy - 290 * scale if action not in ('ko', 'sleep', 'cry', 'dizzy') else gy - 150 * scale
            from scene import name_tag
            name_tag(ctx, x0, ty, name, col, a, size=30)


def _head(sk):
    from toon import HEAD_Y, HIP_Y
    hip, neck = sk['hip'], sk['neck']
    d = math.hypot(neck[0] - hip[0], neck[1] - hip[1]) or 1
    k = (HEAD_Y - HIP_Y) * U / d
    return hip[0] + (neck[0] - hip[0]) * k, hip[1] + (neck[1] - hip[1]) * k


def _flag(ctx, sk, col, t, r, f):
    """flag pole held in the raised near hand, cloth waving in the character colour"""
    if r <= 0.02:
        return
    hx, hy = sk['hA']
    top = (hx + f * 6, hy - 150)
    ctx.move_to(hx - f * 2, hy + 40); ctx.line_to(*top)
    ctx.set_source_rgb(*INK); ctx.set_line_width(7); ctx.stroke()
    ctx.move_to(*top)
    for k in range(9):
        x = top[0] + f * k * 11
        y = top[1] + 5 * math.sin(t * 8 - k * 0.7) + k * 0.6
        ctx.line_to(x, y)
    for k in range(8, -1, -1):
        x = top[0] + f * k * 11
        y = top[1] + 52 + 5 * math.sin(t * 8 - k * 0.7 + 0.4) + k * 0.6
        ctx.line_to(x, y)
    ctx.close_path(); _fs(ctx, col, 4)
    star5(ctx, top[0] + f * 44, top[1] + 27 + 4 * math.sin(t * 8 - 3), 12, fill=(1, 1, 1))
