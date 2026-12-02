"""Character look + walk from the stick-figure skill (claude-animation-skills/skills/stick-figure, chars.js):
bean torso with stripes, big white head with a cartoon face (eyes, brows, mouth, blink, expressions),
thick ink limbs, round hands, oval feet, contact shadow. Proportions are the skill's (leg = .31 units),
scaled so one leg = 73 px like the old skeleton, so every existing pose keeps working.
The walk is the skill's walkLegs / walkArms cycle, phase-locked to the distance walked (feet don't skate)."""
import math
import cairo
from engine import Body, mix, clamp, lerp, make_skel

U = (Body.THIGH + Body.SHIN) / 0.31          # px per skill unit (~235)
INK = (0.133, 0.11, 0.133)
HEADC, HEAD_SH = (0.965, 0.95, 0.918), (0.863, 0.835, 0.792)
HIP_Y, SH_Y, T_TOP, T_BOT, HEAD_Y = 0.30, 0.535, 0.62, 0.27, 0.765
HR = 0.19 * U
TW = 0.25 * U
LIMB = 0.028 * U
LW = 0.017 * U


def _rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def _sub(a, b): return (a[0] - b[0], a[1] - b[1])
def _add(a, b): return (a[0] + b[0], a[1] + b[1])


def _unit(v):
    d = math.hypot(*v) or 1.0
    return (v[0] / d, v[1] / d)


def rrect_path(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def ellipse(ctx, x, y, rx, ry, rot=0.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(max(rx, 0.01), max(ry, 0.01))
    ctx.new_sub_path(); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()


# ------------------------------------------------------------------ faces

FACES = {
    'smile': dict(eyes='normal', mouth='smile'),
    'focus': dict(eyes='normal', mouth='flat', browAng=0.25, pupil=0.55),
    'grin': dict(eyes='happy', mouth='grin', browUp=1),
    'sad': dict(eyes='normal', mouth='frown', browAng=-0.3, look=(0, 0.6)),
    'cry': dict(eyes='squint', mouth='frown', browAng=-0.35),
    'shock': dict(eyes='wide', mouth='o', browUp=1.2),
    'smug': dict(eyes='smug', mouth='smirk', browOne=1),
    'tired': dict(eyes='half', mouth='flat', look=(0, 0.4)),
    'ko': dict(eyes='x', mouth='o'),
    'dizzy': dict(eyes='spiral', mouth='o'),
    'angry': dict(eyes='normal', mouth='teeth', browAng=0.45, pupil=0.6),
    'sleep': dict(eyes='squint', mouth='flat'),
    'shout': dict(eyes='squint', mouth='grin', browAng=0.35),
    'think': dict(eyes='normal', mouth='flat', look=(0.5, -0.8), browOne=1),
    'laugh': dict(eyes='happy', mouth='grin', browUp=0.6),
    'scared': dict(eyes='wide', mouth='frown', browAng=-0.35, browUp=1),
    'proud': dict(eyes='happy', mouth='smile', browUp=0.5),
    'determined': dict(eyes='normal', mouth='flat', browAng=0.38, pupil=0.6),
    'strain': dict(eyes='squint', mouth='teeth', browAng=0.4),
    'worried': dict(eyes='normal', mouth='frown', browAng=-0.3, look=(0.3, 0.2)),
    'hopeful': dict(eyes='normal', mouth='smile', browAng=-0.2, browUp=0.8, look=(0.4, -0.6)),
    'annoyed': dict(eyes='half', mouth='frown', browAng=0.3),
}


def face_of(name, t=0.0, seed=0.0, look=None):
    f = dict(FACES.get(name, FACES['smile']))
    # blink every ~3.4 s
    ph = (t + seed * 1.37) % 3.4
    f['blink'] = 1.0 if ph < 0.11 else 0.0
    if look is not None and 'look' not in FACES.get(name, {}):
        f['look'] = look
    return f


def _line(ctx, x1, y1, x2, y2, w, col=INK):
    ctx.move_to(x1, y1); ctx.line_to(x2, y2); ctx.set_source_rgb(*col); ctx.set_line_width(w); ctx.stroke()


def draw_face(ctx, hr, f, t=0.0, turn=0.0):
    """head-local coords, head centre at 0,0, units = px (skill numbers * U)"""
    ex, ey, er = 0.072 * U, -0.005 * U, 0.042 * U
    look = f.get('look', (0, 0))
    kind = f.get('eyes', 'normal')
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for side in (-1, 1):
        x, y = side * ex + turn * 0.06 * U, ey
        if kind == 'squint':
            ctx.move_to(x - side * 0.035 * U, y - 0.03 * U); ctx.line_to(x + side * 0.03 * U, y); ctx.line_to(x - side * 0.035 * U, y + 0.03 * U)
            ctx.set_source_rgb(*INK); ctx.set_line_width(0.015 * U); ctx.stroke(); continue
        if kind == 'happy':
            ctx.new_sub_path(); ctx.arc(x, y + 0.015 * U, 0.032 * U, math.pi * 1.1, math.pi * 1.9)
            ctx.set_source_rgb(*INK); ctx.set_line_width(0.015 * U); ctx.stroke(); continue
        if kind == 'spiral':
            rot = t * 9 * side
            a = 0.0
            first = True
            while a < 14:
                r = (0.004 + a * 0.0032) * U
                px, py = x + math.cos(a + rot) * r, y + math.sin(a + rot) * r
                (ctx.move_to if first else ctx.line_to)(px, py); first = False
                a += 0.3
            ctx.set_source_rgb(*INK); ctx.set_line_width(0.011 * U); ctx.stroke(); continue
        if kind == 'x':
            d = 0.03 * U
            _line(ctx, x - d, y - d, x + d, y + d, 0.018 * U); _line(ctx, x + d, y - d, x - d, y + d, 0.018 * U); continue
        r = er * 1.3 if kind == 'wide' else er
        pr = r * 0.3 if kind == 'wide' else f.get('pupil', 0.45) * r
        blink = f.get('blink', 0)
        ry = r * (1 - blink * 0.92)
        ctx.save()
        ellipse(ctx, x, y, r, ry); ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
        ctx.set_source_rgb(*INK); ctx.set_line_width(0.013 * U); ctx.stroke()
        ellipse(ctx, x, y, r, ry); ctx.clip()
        px, py = x + look[0] * r * 0.45, y + look[1] * r * 0.45
        ctx.new_sub_path(); ctx.arc(px, py, pr, 0, 6.3); ctx.set_source_rgb(*INK); ctx.fill()
        if pr > 0.012 * U:
            ctx.new_sub_path(); ctx.arc(px - pr * 0.35, py - pr * 0.35, pr * 0.3, 0, 6.3); ctx.set_source_rgb(1, 1, 1); ctx.fill()
        if kind in ('smug', 'half'):
            ctx.rectangle(x - r - 2, y - r - 2, r * 2 + 4, r * (0.9 if kind == 'half' else 1.05)); ctx.set_source_rgb(*HEADC); ctx.fill()
            yy = y - r * (0.1 if kind == 'half' else -0.05)
            _line(ctx, x - r, yy, x + r, yy, 0.014 * U)
        ctx.restore()
    if f.get('brow', True) is not False:
        by = ey - 0.07 * U - f.get('browUp', 0) * 0.03 * U
        ba = f.get('browAng', 0)
        for side in (-1, 1):
            x = side * ex + turn * 0.06 * U
            up = 0.03 * U if f.get('browOne') == side else 0
            ctx.save(); ctx.translate(x, by - up); ctx.rotate(side * ba)
            ctx.move_to(-0.03 * U, 0.006 * U); ctx.curve_to(-0.01 * U, -0.004 * U, 0.01 * U, -0.004 * U, 0.03 * U, 0.006 * U)
            ctx.set_source_rgb(*INK); ctx.set_line_width(0.014 * U); ctx.stroke(); ctx.restore()
    mx, my = turn * 0.06 * U, 0.085 * U
    m = f.get('mouth', 'smile')
    ctx.set_line_width(0.014 * U); ctx.set_source_rgb(*INK)
    if m == 'smile':
        ctx.new_sub_path(); ctx.arc(mx, my - 0.04 * U, 0.045 * U, 0.5, math.pi - 0.5); ctx.stroke()
    elif m == 'flat':
        _line(ctx, mx - 0.03 * U, my, mx + 0.03 * U, my, 0.014 * U)
    elif m == 'frown':
        ctx.new_sub_path(); ctx.arc(mx, my + 0.04 * U, 0.04 * U, math.pi + 0.6, -0.6); ctx.stroke()
    elif m == 'smirk':
        ctx.move_to(mx - 0.035 * U, my + 0.005 * U); ctx.curve_to(mx - 0.005 * U, my + 0.02 * U, mx + 0.02 * U, my + 0.01 * U, mx + 0.045 * U, my - 0.02 * U); ctx.stroke()
    elif m == 'o':
        ellipse(ctx, mx, my + 0.005 * U, 0.02 * U, 0.026 * U); ctx.set_source_rgb(0.35, 0.12, 0.14); ctx.fill_preserve()
        ctx.set_source_rgb(*INK); ctx.set_line_width(0.012 * U); ctx.stroke()
    elif m in ('grin', 'teeth'):
        w, h = (0.06 * U, 0.045 * U) if m == 'teeth' else (0.058 * U, 0.042 * U)

        def mp():
            if m == 'grin':
                ctx.move_to(mx - w, my - 0.015 * U)
                ctx.curve_to(mx - w / 3, my - 0.008 * U, mx + w / 3, my - 0.008 * U, mx + w, my - 0.015 * U)
                ctx.curve_to(mx + w * 0.85, my + h * 1.4, mx + w * 0.3, my + h * 1.35, mx, my + h * 1.3)
                ctx.curve_to(mx - w * 0.3, my + h * 1.35, mx - w * 0.85, my + h * 1.4, mx - w, my - 0.015 * U)
                ctx.close_path()
            else:
                rrect_path(ctx, mx - w * 0.7, my - h / 2, w * 1.4, h, 0.012 * U)
        mp(); ctx.set_source_rgb(*((0.48, 0.15, 0.19) if m == 'grin' else (1, 1, 1))); ctx.fill()
        ctx.save(); mp(); ctx.clip()
        if m == 'teeth':
            _line(ctx, mx - w, my, mx + w, my, 0.008 * U)
            for i in range(-2, 3):
                _line(ctx, mx + i * 0.017 * U, my - h, mx + i * 0.017 * U, my + h, 0.008 * U)
        else:
            ctx.rectangle(mx - w, my - 0.03 * U, w * 2, 0.03 * U); ctx.set_source_rgb(1, 1, 1); ctx.fill()
            ellipse(ctx, mx, my + h * 1.25, w * 0.5, h * 0.45); ctx.set_source_rgb(0.91, 0.44, 0.48); ctx.fill()
        ctx.restore()
        mp(); ctx.set_source_rgb(*INK); ctx.set_line_width(0.013 * U); ctx.stroke()


# ------------------------------------------------------------------ the figure

def draw_toon(ctx, sk, col, alpha=1.0, glow=1.0, face='smile', t=0.0, seed=0.0, stripe=None, sil=None, shadow_y=None, rim=True):
    """draw a skeleton dict (hip, neck, head, eA, hA, eB, hB, kA, fA, kB, fB, facing) in the skill's style.
    The torso, shoulders and head sit on the hip->neck axis; limb angles come from the skeleton."""
    f = sk.get('facing', 1) or 1
    hip, neck = sk['hip'], sk['neck']
    up = _unit(_sub(neck, hip))
    ang = math.atan2(up[0], -up[1])            # torso lean (0 = upright)
    side = (-up[1], up[0])                      # perpendicular, "screen right" when upright
    P = lambda a, b: (hip[0] + side[0] * a * U - up[0] * (-b) * U * 0 + up[0] * b * U, hip[1] + side[1] * a * U + up[1] * b * U)
    # skeleton head direction relative to the spine -> head tilt
    hd = _unit(_sub(sk['head'], neck))
    tilt = math.atan2(hd[0], -hd[1]) - ang
    tilt = (tilt + math.pi) % (2 * math.pi) - math.pi
    tilt = clamp(tilt, -0.7, 0.7)
    ink = sil or INK
    rim = mix(col, (1, 1, 1), 0.45) if rim is True else rim
    lc = mix(col, (1, 1, 1), 0.0)
    ctx.save()
    if shadow_y is not None and abs(ang) > 0.9:
        # a lying body rests on its big head instead of sinking it through the floor
        hc0 = (hip[0] + up[0] * (HEAD_Y - HIP_Y) * U, hip[1] + up[1] * (HEAD_Y - HIP_Y) * U)
        lift = hc0[1] + HR - shadow_y
        if lift > 0:
            ctx.translate(0, -lift * min(1.0, (abs(ang) - 0.9) / 0.3))
    ctx.push_group()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    # contact shadow
    if shadow_y is not None and sil is None:
        lowest = max(sk['fA'][1], sk['fB'][1])
        k = clamp(1 - (shadow_y - lowest) / 160, 0.2, 1)
        ellipse(ctx, (sk['fA'][0] + sk['fB'][0]) / 2, shadow_y + 2, 0.2 * U * k, 0.035 * U * k)
        ctx.set_source_rgba(0, 0, 0, 0.35 * k); ctx.fill()
    # anchors: hips +-.055, shoulders +-.1 on the torso axis (A = near side)
    hipA, hipB = P(0.055 * f, HIP_Y - HIP_Y), P(-0.055 * f, 0)
    shY = SH_Y - HIP_Y
    shA, shB = P(0.1 * f, shY), P(-0.1 * f, shY)

    def limb(root, src_root, e, h, w):
        d1, d2 = _sub(sk[e], src_root), _sub(sk[h], sk[e])
        pe = _add(root, d1)
        ph = _add(pe, d2)
        ctx.move_to(*root); ctx.line_to(*pe); ctx.line_to(*ph)
        if rim and sil is None:
            # light rim so ink limbs read on the night scenes
            ctx.set_source_rgb(*rim); ctx.set_line_width(w + 0.012 * U); ctx.stroke_preserve()
        ctx.set_source_rgb(*ink); ctx.set_line_width(w); ctx.stroke()
        return pe, ph, d2

    def foot(pe, ph, d2, sgn):
        sh = _unit(d2)
        # the foot points forward and lies flat when it is on the ground
        a = math.atan2(sh[0], sh[1])
        fang = clamp(-a * 0.6 * f, -0.9, 0.9)
        ellipse(ctx, ph[0] + f * 0.026 * U * math.cos(fang), ph[1] + 0.004 * U, 0.044 * U, 0.022 * U, fang * f)
        if rim and sil is None:
            ctx.set_source_rgb(*rim); ctx.set_line_width(0.012 * U); ctx.stroke_preserve()
        ctx.set_source_rgb(*ink); ctx.fill()

    # far leg + far arm behind the body
    pe, ph, d2 = limb(hipB, hip, 'kB', 'fB', LIMB); foot(pe, ph, d2, -1)
    pe, ph, d2 = limb(hipA, hip, 'kA', 'fA', LIMB); foot(pe, ph, d2, 1)
    pe, ph, _ = limb(shB, neck, 'eB', 'hB', LIMB)
    ctx.new_sub_path(); ctx.arc(ph[0], ph[1], 0.03 * U, 0, 6.3)
    if rim and sil is None:
        ctx.set_source_rgb(*rim); ctx.set_line_width(0.012 * U); ctx.stroke_preserve()
    ctx.set_source_rgb(*ink); ctx.fill()
    # torso bean
    ctx.save()
    ctx.translate(*hip); ctx.rotate(ang)
    ty0, ty1 = -(T_TOP - HIP_Y) * U, (HIP_Y - T_BOT) * U
    def torso():
        ctx.new_path()
        x, y, w, h = -TW / 2, ty0, TW, ty1 - ty0
        rt, rb = 0.1 * U, 0.12 * U
        ctx.move_to(x + rt, y); ctx.line_to(x + w - rt, y); ctx.arc(x + w - rt, y + rt, rt, -math.pi / 2, 0)
        ctx.line_to(x + w, y + h - rb); ctx.arc(x + w - rb, y + h - rb, rb, 0, math.pi / 2)
        ctx.line_to(x + rb, y + h); ctx.arc(x + rb, y + h - rb, rb, math.pi / 2, math.pi)
        ctx.line_to(x, y + rt); ctx.arc(x + rt, y + rt, rt, math.pi, 1.5 * math.pi); ctx.close_path()
    torso(); ctx.set_source_rgb(*(sil or col)); ctx.fill()
    if sil is None:
        ctx.save(); torso(); ctx.clip()
        if stripe is not None:
            ctx.set_source_rgb(*stripe)
            for i in range(6):
                ctx.rectangle(-TW, ty0 + 0.035 * U + i * 0.07 * U, TW * 2, 0.035 * U); ctx.fill()
        # cel shade on the back side + highlight
        ctx.set_source_rgba(30 / 255, 10 / 255, 40 / 255, 0.2)
        if f > 0:
            ctx.rectangle(-TW / 2 - 2, ty0, TW * 0.38, ty1 - ty0)
        else:
            ctx.rectangle(TW / 2 - TW * 0.38, ty0, TW * 0.38 + 2, ty1 - ty0)
        ctx.fill()
        ctx.restore()
        torso(); ctx.set_source_rgb(*INK); ctx.set_line_width(LW); ctx.stroke()
    ctx.restore()
    # near arm in front
    pe, ph, _ = limb(shA, neck, 'eA', 'hA', LIMB)
    ctx.new_sub_path(); ctx.arc(ph[0], ph[1], 0.03 * U, 0, 6.3)
    if rim and sil is None:
        ctx.set_source_rgb(*rim); ctx.set_line_width(0.012 * U); ctx.stroke_preserve()
    ctx.set_source_rgb(*ink); ctx.fill()
    # head
    hc = P(0, HEAD_Y - HIP_Y)
    ctx.save(); ctx.translate(*hc); ctx.rotate(ang + tilt)
    if sil is not None:
        ctx.new_sub_path(); ctx.arc(0, 0, HR, 0, 6.3); ctx.set_source_rgb(*sil); ctx.fill()
    else:
        ctx.new_sub_path(); ctx.arc(0, 0, HR, 0, 6.3); ctx.set_source_rgb(*HEADC); ctx.fill()
        ctx.save(); ctx.new_sub_path(); ctx.arc(0, 0, HR, 0, 6.3); ctx.clip()
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        ctx.new_sub_path(); ctx.arc(0, 0, HR + 3, 0, 6.3); ctx.new_sub_path(); ctx.arc(-0.045 * U * f * -1 * -1 - 0.0, -0.04 * U, HR, 0, 6.3)
        ctx.set_source_rgb(*HEAD_SH); ctx.fill(); ctx.restore()
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        # coloured headband in the character colour so each mind stays recognisable
        ctx.save(); ctx.new_sub_path(); ctx.arc(0, 0, HR, 0, 6.3); ctx.clip()
        ctx.rectangle(-HR - 2, -HR * 0.78, 2 * HR + 4, HR * 0.3); ctx.set_source_rgb(*col); ctx.fill()
        ctx.restore()
        ctx.new_sub_path(); ctx.arc(0, 0, HR, 0, 6.3); ctx.set_source_rgb(*INK); ctx.set_line_width(LW); ctx.stroke()
        fc = face if isinstance(face, dict) else face_of(face, t, seed, look=(0.55 * f, 0))
        draw_face(ctx, HR, fc, t, turn=0.6 * f)
    ctx.restore()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)
    ctx.restore()


def toon_glow(ctx, sk, col, a):
    """soft coloured halo behind the figure so it reads on the dark night scenes"""
    if a <= 0:
        return
    hip, neck = sk['hip'], sk['neck']
    up = _unit(_sub(neck, hip))
    hc = (hip[0] + up[0] * (HEAD_Y - HIP_Y) * U, hip[1] + up[1] * (HEAD_Y - HIP_Y) * U)
    cx, cy = (hip[0] + hc[0]) / 2, (hip[1] + hc[1]) / 2 + 10
    g = cairo.RadialGradient(cx, cy, 10, cx, cy, 0.62 * U)
    g.add_color_stop_rgba(0, *col, 0.28 * a); g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g); ctx.arc(cx, cy, 0.62 * U, 0, 6.3); ctx.fill()


# ------------------------------------------------------------------ the skill's walk cycle

def walk_legs(ph, amp=0.55):
    """chars.js walkLegs: (thigh, knee) per leg; thigh + = forward, knee <= 0 bends the shin back"""
    L = (math.sin(ph) * amp + 0.05, -max(0.0, math.sin(ph + 1)) * 0.7)
    R = (-math.sin(ph) * amp + 0.05, -max(0.0, -math.sin(ph + 1)) * 0.7)
    return L, R


def walk_arms(ph, amp=0.6):
    return (0.3 - math.sin(ph) * amp, -0.3), (0.3 + math.sin(ph) * amp, -0.3)


STRIDE = 2 * 2 * (Body.THIGH + Body.SHIN) * math.sin(0.5) * 0.92     # ground covered per cycle


def toon_walk(x, ground_y, facing=1, sprint=0.0, lean=0.0, head=0.0, dist=None):
    """flat-ground walk/run in the skill's style, phase-locked to the distance walked"""
    amp = 0.55 + 0.3 * sprint
    stride = STRIDE * (1 + 0.55 * sprint)
    d = x if dist is None else dist
    ph = 2 * math.pi * d / stride
    (la, lk), (ra, rk) = walk_legs(ph, amp)
    lk *= 1 + 0.6 * sprint; rk *= 1 + 0.6 * sprint
    am = 0.6 + 0.35 * sprint
    aa, ba = 0.05 - math.sin(ph) * am, 0.05 + math.sin(ph) * am
    ae = be = -(0.3 + 1.0 * sprint)            # elbows bend forward, hard when running
    # leg vertical extent -> the lowest foot touches the ground (natural bob)
    th, sh = Body.THIGH, Body.SHIN
    ext = lambda a, k: th * math.cos(a) + sh * math.cos(a + k)
    hip_y = ground_y - max(ext(la, lk), ext(ra, rk)) - 1
    hip_y -= abs(math.sin(ph)) * 6 * sprint      # flight bounce when running
    ln = 0.05 + 0.18 * sprint + lean
    # skill angles: shin = thigh + knee (knee negative -> shin behind thigh -> knee forward)
    sk = make_skel((x, hip_y), ln, facing, (aa, aa + ae * -1), (ba, ba + be * -1),
                   legang=((la, la + lk), (ra, ra + rk)), head_tilt=head - 0.5 * ln)
    sk['_walk'] = 1
    return sk
