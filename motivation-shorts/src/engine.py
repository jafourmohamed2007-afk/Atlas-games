"""Neon stickman motivation-edit engine: lanes of climbers/runners, rendered with cairo, piped to ffmpeg."""
import math, random, subprocess
import cairo, numpy as np

W, H, FPS = 1080, 1920, 30
FONT = "Inter Display Black"
FONT_B = "Inter Display ExtraBold"


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def back_out(t):
    t = clamp(t)
    c = 1.9
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def prog(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def mix(c1, c2, t):
    return tuple(lerp(a, b, t) for a, b in zip(c1, c2))


def gray(c, amt):
    g = sum(c) / 3 * 0.8
    return mix(c, (g, g, g), amt)


# ---------------------------------------------------------------- skeleton

def ik(hip, foot, a, b, facing):
    """Two-bone IK; knee bends toward facing."""
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]
    d = math.hypot(dx, dy)
    d = min(d, a + b - 0.01)
    d = max(d, 1e-3)
    ca = clamp((a * a + d * d - b * b) / (2 * a * d), -1, 1)
    ang = math.atan2(dy, dx)
    off = math.acos(ca)
    # knee forward: in screen coords y down, facing +1 => knee toward +x
    k1 = (hip[0] + a * math.cos(ang - off), hip[1] + a * math.sin(ang - off))
    k2 = (hip[0] + a * math.cos(ang + off), hip[1] + a * math.sin(ang + off))
    knee = k1 if (k1[0] - k2[0]) * facing > 0 else k2
    fx = hip[0] + (dx / max(math.hypot(dx, dy), 1e-3)) * min(math.hypot(dx, dy), a + b)
    fy = hip[1] + (dy / max(math.hypot(dx, dy), 1e-3)) * min(math.hypot(dx, dy), a + b)
    return knee, (fx, fy)


class Body:
    TORSO, NECK, HEAD = 52, 7, 15
    UARM, FARM, THIGH, SHIN = 30, 29, 37, 36


def limb(origin, a1, a2, l1, l2, facing):
    """absolute angles: 0 = straight down, positive = forward (toward facing)."""
    e = (origin[0] + facing * l1 * math.sin(a1), origin[1] + l1 * math.cos(a1))
    h = (e[0] + facing * l2 * math.sin(a2), e[1] + l2 * math.cos(a2))
    return e, h


def make_skel(hip, lean, facing, armA, armB, legs=None, legang=None, head_tilt=0.0):
    """lean: torso angle from vertical (rad, + forward). armA/B: (upper, fore) abs angles.
    legs: ((footA),(footB)) world points for IK, or legang: ((thigh,shin),(thigh,shin))."""
    B = Body
    neck = (hip[0] + facing * B.TORSO * math.sin(lean), hip[1] - B.TORSO * math.cos(lean))
    hl = lean + head_tilt
    head = (neck[0] + facing * (B.NECK + B.HEAD) * math.sin(hl), neck[1] - (B.NECK + B.HEAD) * math.cos(hl))
    eA, hA = limb(neck, armA[0], armA[1], B.UARM, B.FARM, facing)
    eB, hB = limb(neck, armB[0], armB[1], B.UARM, B.FARM, facing)
    if legs is not None:
        kA, fA = ik(hip, legs[0], B.THIGH, B.SHIN, facing)
        kB, fB = ik(hip, legs[1], B.THIGH, B.SHIN, facing)
    else:
        kA, fA = limb(hip, legang[0][0], legang[0][1], B.THIGH, B.SHIN, facing)
        kB, fB = limb(hip, legang[1][0], legang[1][1], B.THIGH, B.SHIN, facing)
    return dict(hip=hip, neck=neck, head=head, eA=eA, hA=hA, eB=eB, hB=hB, kA=kA, fA=fA, kB=kB, fB=fB, facing=facing)


PTS = ['hip', 'neck', 'head', 'eA', 'hA', 'eB', 'hB', 'kA', 'fA', 'kB', 'fB']


def skel_lerp(s1, s2, t):
    out = {k: (lerp(s1[k][0], s2[k][0], t), lerp(s1[k][1], s2[k][1], t)) for k in PTS}
    out['facing'] = s2['facing'] if t > 0.5 else s1['facing']
    return out


def skel_xform(s, cx, cy, ang, dx=0, dy=0):
    c, si = math.cos(ang), math.sin(ang)
    out = {}
    for k in PTS:
        x, y = s[k][0] - cx, s[k][1] - cy
        out[k] = (cx + x * c - y * si + dx, cy + x * si + y * c + dy)
    out['facing'] = s['facing']
    return out


def skel_center(s):
    xs = [s[k][0] for k in PTS]
    ys = [s[k][1] for k in PTS]
    return (sum(xs) / len(xs), sum(ys) / len(ys))


def draw_skel(ctx, s, color, alpha=1.0, glow=1.0, width=7.0):
    core = mix(color, (1, 1, 1), 0.55)
    back = mix(color, (0.05, 0.05, 0.1), 0.35)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    sA, sB = s.get('sA', s['neck']), s.get('sB', s['neck'])
    pA, pB = s.get('pA', s['hip']), s.get('pB', s['hip'])

    def path_far():
        ctx.move_to(*sB); ctx.line_to(*s['eB']); ctx.line_to(*s['hB'])
        ctx.move_to(*pB); ctx.line_to(*s['kB']); ctx.line_to(*s['fB'])
        if 'tB' in s:
            ctx.line_to(*s['tB'])

    def path_near():
        if 'mid' in s:
            # the spine bends at the waist and the chest
            hp, md, nk = s['hip'], s['mid'], s['neck']
            ctx.move_to(*hp)
            ctx.curve_to(*[c for c in (lerp(hp[0], 2 * md[0] - (hp[0] + nk[0]) / 2, 2 / 3), lerp(hp[1], 2 * md[1] - (hp[1] + nk[1]) / 2, 2 / 3),
                                       lerp(nk[0], 2 * md[0] - (hp[0] + nk[0]) / 2, 2 / 3), lerp(nk[1], 2 * md[1] - (hp[1] + nk[1]) / 2, 2 / 3),
                                       nk[0], nk[1])])
        else:
            ctx.move_to(*s['hip']); ctx.line_to(*s['neck'])
        if 'sA' in s:
            ctx.move_to(*sB); ctx.line_to(*sA)
            ctx.move_to(*pB); ctx.line_to(*pA)
        ctx.move_to(*sA); ctx.line_to(*s['eA']); ctx.line_to(*s['hA'])
        ctx.move_to(*pA); ctx.line_to(*s['kA']); ctx.line_to(*s['fA'])
        if 'tA' in s:
            ctx.line_to(*s['tA'])

    def head():
        ctx.new_sub_path(); ctx.arc(s['head'][0], s['head'][1], Body.HEAD, 0, 2 * math.pi)

    # glow
    if glow > 0:
        for wmul, a in ((5.5, 0.05), (3.6, 0.08), (2.3, 0.16)):
            ctx.set_source_rgba(*color, a * alpha * glow)
            ctx.set_line_width(width * wmul)
            path_far(); path_near(); ctx.stroke()
            head(); ctx.set_line_width(width * wmul); ctx.stroke()
    ctx.set_line_width(width)
    ctx.set_source_rgba(*back, alpha); path_far(); ctx.stroke()
    ctx.set_source_rgba(*core, alpha); path_near(); ctx.stroke()
    head(); ctx.set_source_rgba(*mix(color, (0, 0, 0), 0.75), alpha); ctx.fill_preserve()
    ctx.set_source_rgba(*core, alpha); ctx.set_line_width(width * 0.9); ctx.stroke()


# ---------------------------------------------------------------- gait on stairs (r=0 => flat ground)

def tread_y(i, r):
    return -i * r


def stairs_y_at(x, g, r):
    """surface y at world x."""
    return -math.floor(x / g) * r


def climb_skel(s, g, r, speed, facing=1, lean_extra=0.0, sprint=0.0, t=0.0, head_tilt=0.0):
    """s = progress in steps (float). Feet on tread centers; one step per unit of s."""
    k = math.floor(s)
    f = s - k
    hipH = 57 - 6 * sprint
    def foot_on(i):
        return (i * g + 0.5 * g, tread_y(i, r))
    if r == 0:
        # running / walking on flat: stride = g per step
        pass
    planted = foot_on(k)
    a = foot_on(k - 1)
    b = foot_on(k + 1)
    sw = ease(f)
    lift = math.sin(math.pi * f) * (18 + max(r, 0) * 0.9 + 14 * sprint)
    swing = (lerp(a[0], b[0], sw), lerp(a[1], b[1], sw) - lift)
    hx = s * g + 0.12 * g
    L = (Body.THIGH + Body.SHIN) * 0.965
    ry = lambda ft: ft[1] - math.sqrt(L * L - min(abs(ft[0] - hx), L - 1) ** 2)
    y_pl = ry(planted)
    w = abs(math.cos(math.pi * f)) ** 2
    hip = (hx, max(y_pl, lerp(y_pl, ry(a if f < 0.5 else b), w)) + 5 * sprint)
    lean = 0.18 + 0.25 * sprint + lean_extra + (0.08 if r else 0)
    ph = math.pi * (k + f)
    swingA = math.sin(ph) * (0.6 + 0.6 * sprint)
    bend = 0.9 + 0.5 * sprint
    armA = (swingA, swingA + bend)
    armB = (-swingA, -swingA + bend)
    if k % 2 == 0:
        legs = (swing, planted)
    else:
        legs = (planted, swing)
        armA, armB = armB, armA
    sk = make_skel(hip, lean, 1, armA, armB, legs=legs, head_tilt=head_tilt)
    if facing == -1:
        sk = mirror(sk, 0)
    return sk


def mirror(s, cx):
    out = {k: (2 * cx - s[k][0], s[k][1]) for k in PTS}
    out['facing'] = -s['facing']
    return out


def run_skel(s, stride, sprint=0.0, t=0.0):
    """flat-ground running; s = steps taken."""
    k = math.floor(s)
    f = s - k
    hipH = 66
    bob = abs(math.sin(math.pi * f))
    hip = (s * stride, -hipH - 4 * bob + 3)
    lean = 0.22 + 0.2 * sprint
    ph = math.pi * s
    sw = math.sin(ph)
    # leg angles (absolute): thigh swings, shin folds behind on recovery
    thighA = 0.75 * sw * (1 + 0.3 * sprint)
    thighB = -thighA
    shinA = thighA - (0.4 + 1.2 * max(0.0, -math.cos(ph))) * (1 if sw < 0.6 else 0.6)
    shinB = thighB - (0.4 + 1.2 * max(0.0, math.cos(ph))) * (1 if -sw < 0.6 else 0.6)
    armA = (-sw * 0.9, -sw * 0.9 + 1.5)
    armB = (sw * 0.9, sw * 0.9 + 1.5)
    return make_skel(hip, lean, 1, armA, armB, legang=((thighA, shinA), (thighB, shinB)))


def stand_skel(x, y, facing=1, breathe=0.0, lean=0.03):
    hip = (x, y - 70 + breathe)
    legs = ((x + 9 * facing, y), (x - 7 * facing, y))
    return make_skel(hip, lean, facing, (-0.15, 0.1), (0.15, 0.25), legs=legs)


def sit_skel(x, y, facing, r, g, head_down=1.0):
    """sitting on a step: hip on tread at (x,y), facing downhill (feet on lower tread)."""
    hip = (x, y - 6)
    foot = (x + facing * 44, y + r)
    legs = ((foot[0], foot[1]), (foot[0] - facing * 10, foot[1]))
    sk = make_skel(hip, 0.55 * head_down + 0.1, facing, (0.55, 2.5), (0.7, 2.7), legs=legs, head_tilt=0.55 * head_down)
    return sk


def kneel_skel(x, y, facing, slump=1.0):
    """kneeling: knee on ground at y."""
    hip = (x, y - 38)
    sk = make_skel(hip, 0.3 + 0.5 * slump, facing, (-0.15 * slump, -0.05), (-0.3, -0.2),
                   legang=((0.05, -1.55), (-0.15, -1.6)), head_tilt=0.5 * slump)
    return sk


def lie_skel(x, y, facing):
    """face down, lying along ground: body horizontal."""
    hip = (x, y - 7)
    sk = make_skel(hip, 1.5, facing, (1.4, 1.6), (1.65, 1.7), legang=((-1.48, -1.5), (-1.55, -1.52)), head_tilt=0.05)
    return sk


def victory_skel(x, y, facing, raise_t=1.0, breathe=0.0):
    hip = (x, y - 70 + breathe)
    legs = ((x + 16 * facing, y), (x - 14 * facing, y))
    upA = lerp(0.2, 3.0, raise_t)
    sk = make_skel(hip, lerp(0.05, -0.08, raise_t), facing, (upA, upA + lerp(0.6, 0.05, raise_t)),
                   (lerp(-0.2, -2.6, raise_t), lerp(0.2, -2.9, raise_t)), legs=legs, head_tilt=-0.25 * raise_t)
    return sk


# ---------------------------------------------------------------- text

def text(ctx, s, x, y, size, color=(1, 1, 1), alpha=1.0, font=FONT, anchor='c', glow=None, stroke=0,
         scale=1.0, rot=0.0, spacing=0.0):
    if alpha <= 0.002 or scale <= 0.001:
        return 0
    ctx.save()
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ext = ctx.text_extents(s)
    tw = ext.x_advance + spacing * (len(s) - 1)
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(scale, scale)
    ox = {'c': -tw / 2, 'l': 0, 'r': -tw}[anchor]
    oy = size * 0.36

    def path():
        cx = ox
        if spacing == 0:
            ctx.move_to(ox, oy); ctx.text_path(s)
        else:
            for ch in s:
                ctx.move_to(cx, oy); ctx.text_path(ch)
                cx += ctx.text_extents(ch).x_advance + spacing
    if glow:
        for lw, a in ((size * 0.5, 0.06), (size * 0.3, 0.1), (size * 0.14, 0.2)):
            path(); ctx.set_source_rgba(*glow, a * alpha); ctx.set_line_width(lw)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    if stroke:
        path(); ctx.set_source_rgba(0, 0, 0, 0.85 * alpha); ctx.set_line_width(stroke)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    path(); ctx.set_source_rgba(*color, alpha); ctx.fill()
    ctx.restore()
    return tw * scale


def text_width(ctx, s, size, font=FONT):
    ctx.save()
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    w = ctx.text_extents(s).x_advance
    ctx.restore()
    return w


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def stamp(ctx, s, x, y, size, color, t, rot=-0.08, sub=None, sub_size=None):
    """slam-in stamp box."""
    if t <= 0:
        return
    sc = lerp(2.6, 1.0, ease_out(t * 3)) if t < 0.34 else 1.0
    a = clamp(t * 6)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(sc, sc)
    tw = text_width(ctx, s, size)
    pw, ph = tw + size * 0.7, size * 1.35
    rrect(ctx, -pw / 2, -ph / 2, pw, ph, size * 0.18)
    ctx.set_source_rgba(0.02, 0.02, 0.04, 0.72 * a); ctx.fill_preserve()
    ctx.set_source_rgba(*color, a); ctx.set_line_width(size * 0.12); ctx.stroke()
    text(ctx, s, 0, 0, size, color, a, glow=color)
    if sub:
        text(ctx, sub, 0, ph * 0.5 + (sub_size or size * 0.5) * 0.95, sub_size or size * 0.5, (1, 1, 1), a * 0.92,
             font=FONT_B, stroke=6)
    ctx.restore()


# ---------------------------------------------------------------- environment

class Rain:
    def __init__(self, n=160, seed=1):
        rnd = random.Random(seed)
        self.drops = [(rnd.random(), rnd.random(), rnd.uniform(0.6, 1.4)) for _ in range(n)]

    def draw(self, ctx, x0, y0, w, h, t, amt, wind=0.25):
        if amt <= 0:
            return
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for (u, v, sp) in self.drops:
            yy = ((v + t * 1.6 * sp) % 1.0) * (h + 80) - 40
            xx = ((u + t * 0.25 * sp * wind) % 1.0) * (w + 60) - 30
            L = 26 * sp
            ctx.move_to(x0 + xx, y0 + yy)
            ctx.line_to(x0 + xx - L * wind, y0 + yy + L)
            ctx.set_source_rgba(0.75, 0.85, 1.0, 0.28 * amt * sp)
            ctx.set_line_width(1.6 * sp)
            ctx.stroke()


def stars(seed, n):
    rnd = random.Random(seed)
    return [(rnd.random(), rnd.random(), rnd.uniform(0.6, 2.2), rnd.random() * 6.28) for _ in range(n)]


def mountains(seed, n=14):
    rnd = random.Random(seed)
    pts = []
    x = 0
    for i in range(n):
        pts.append((x, rnd.uniform(0.2, 1.0)))
        x += rnd.uniform(0.6, 1.4)
    return pts, x


def draw_mountain_layer(ctx, x0, y0, w, h, camx, camy, layer, par, base_y, height, color, alpha):
    pts, total = layer
    span = 420.0
    off = (camx * par) % (total * span)
    ctx.move_to(x0, y0 + h)
    for rep in range(-1, 3):
        for (px, py) in pts:
            X = x0 + (px + rep * total) * span - off
            Y = y0 + base_y - py * height + camy * par * 0.0
            if -span < X - x0 < w + span:
                ctx.line_to(X, Y)
    ctx.line_to(x0 + w, y0 + h)
    ctx.close_path()
    ctx.set_source_rgba(*color, alpha)
    ctx.fill()


# ---------------------------------------------------------------- output

class Writer:
    def __init__(self, path, fps=FPS, w=W, h=H):
        self.p = subprocess.Popen(
            ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{w}x{h}', '-r', str(fps),
             '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', path],
            stdin=subprocess.PIPE)

    def write(self, surf):
        surf.flush()
        self.p.stdin.write(bytes(surf.get_data()))

    def close(self):
        self.p.stdin.close()
        self.p.wait()
