"""Animated, per-video call to action: the video's own hero performs it (subscribe / like / save / bell / share / comment)."""
import math, random
from engine import *
from dyn import SkelSpring, speed_of
from toon import draw_toon, toon_glow

S = 2.3            # hero scale on screen
GY = 1330          # ground line (screen y)
SPRING = SkelSpring()


def L(x):          # screen x -> local x
    return x / S


def LY(y):         # screen y -> local y (ground = 0)
    return (y - GY) / S


# ------------------------------------------------------------------ poses (local coords, ground y = 0)

def walk(x, lean=0.0, sprint=0.0, f=1, g=30.0):
    s = x / g
    sk = climb_skel(s, g, 0, 2, sprint=sprint, lean_extra=lean)
    sk = skel_xform(sk, 0, 0, 0, x - sk['hip'][0], 0)
    return mirror(sk, x) if f < 0 else sk


def run(x, sprint=0.8, f=1):
    sk = run_skel(x / 52, 52, sprint=sprint)
    sk = skel_xform(sk, 0, 0, 0, x - sk['hip'][0], 0)
    return mirror(sk, x) if f < 0 else sk


def stand(x, f=1, lean=0.03):
    return make_skel((x, -70), lean, f, (-0.15, 0.1), (0.15, 0.25), legs=((x + 9 * f, 0), (x - 7 * f, 0)))


def press(x, ext, f=1, height=0.0):
    """arm pushes forward; ext 0 = cocked, 1 = extended. height raises the arm (radians)"""
    up = 1.57 + height
    return make_skel((x, -70), lerp(0.05, 0.22, ext), f, (lerp(0.9, up, ext), lerp(2.5, up, ext)), (-0.3, 0.4),
                     legs=((x + 18 * f, 0), (x - 16 * f, 0)))


def fist_pump(x, r, f=1):
    return victory_skel(x, 0, f, raise_t=r)


def air(x, y, tuck=0.4, reach=0.8, f=1):
    return make_skel((x, y), -0.05, f, (lerp(1.2, 3.0, reach), lerp(1.8, 3.05, reach)), (lerp(-0.6, 0.3, reach), lerp(0.2, 0.8, reach)),
                     legang=((0.3 + 0.9 * tuck, -0.2 - 1.2 * tuck), (-0.2 + 0.5 * tuck, -0.5 - 0.8 * tuck)))


def sit(x, f=1, slump=0.0):
    return make_skel((x, -8), 0.2 + 0.4 * slump, f, (0.9, 1.6), (0.5, 0.9), legs=((x + 52 * f, 0), (x + 42 * f, 0)), head_tilt=0.3 * slump)


def sleep(x):
    return make_skel((x, -9), -1.5, 1, (-1.4, -1.5), (-1.3, -1.7), legang=((1.45, 1.5), (1.4, 1.55)))


def push(x, f=1, strain=0.0, t=0.0):
    return make_skel((x + 1.2 * math.sin(t * 40) * strain, -62), 0.65, f, (1.45, 1.6), (1.35, 1.55), legs=((x + 6 * f, 0), (x - 30 * f, 0)), head_tilt=-0.2)


def typing(x, t):
    a = math.sin(t * 22)
    return make_skel((x, -70), 0.25, 1, (0.9 + 0.12 * a, 1.6), (0.9 - 0.12 * a, 1.6), legs=((x + 9, 0), (x - 8, 0)), head_tilt=0.35)


def shh(x, f=1):
    return make_skel((x, -70), 0.0, f, (0.5, 2.85), (0.1, 0.3), legs=((x + 9 * f, 0), (x - 8 * f, 0)), head_tilt=0.05)


def thumbs(x, f=1):
    return make_skel((x, -70), -0.05, f, (1.0, 2.6), (0.1, 0.3), legs=((x + 12 * f, 0), (x - 12 * f, 0)), head_tilt=-0.15)


def old_walk(x):
    return walk(x, lean=0.28, g=26.0)


class Track:
    """keyframed pose track: [(t, fn(u)->skel)], blended with ease over `blend` seconds"""

    def __init__(self, keys, blend=0.28):
        self.keys, self.blend = keys, blend

    def __call__(self, u):
        idx = 0
        for i, (t0, fn) in enumerate(self.keys):
            if u >= t0:
                idx = i
        t0, fn = self.keys[idx]
        sk = fn(u)
        if idx > 0 and u - t0 < self.blend:
            prev = self.keys[idx - 1][1](t0)
            sk = skel_lerp(prev, sk, ease((u - t0) / self.blend))
        return sk


# ------------------------------------------------------------------ icons

def icon_bell(ctx, cx, cy, s, col, ring=0.0, t=0.0):
    ctx.save(); ctx.translate(cx, cy - s * 0.55); ctx.rotate(0.35 * ring * math.sin(t * 26)); ctx.translate(0, s * 0.55)
    ctx.move_to(-s * 0.5, s * 0.32)
    ctx.curve_to(-s * 0.38, s * 0.2, -s * 0.38, -0.05 * s, -s * 0.36, -0.12 * s)
    ctx.arc(0, -0.12 * s, s * 0.36, math.pi, 0)
    ctx.curve_to(s * 0.38, -0.05 * s, s * 0.38, s * 0.2, s * 0.5, s * 0.32)
    ctx.close_path(); ctx.set_source_rgb(*col); ctx.fill()
    ctx.arc(0, s * 0.43, s * 0.11, 0, 6.3); ctx.fill()
    ctx.arc(0, -0.52 * s, s * 0.07, 0, 6.3); ctx.fill()
    ctx.restore()
    if ring > 0:
        for k in (1, 2):
            for sg in (-1, 1):
                ctx.arc(cx, cy, s * (0.55 + 0.18 * k), (-0.5 if sg > 0 else math.pi - 0.5) + 0.25, (0.5 if sg > 0 else math.pi + 0.5) - 0.25)
                ctx.set_source_rgba(*col, 0.7 * ring / k); ctx.set_line_width(5); ctx.stroke()


def icon_thumb(ctx, cx, cy, s, col):
    rrect(ctx, cx - s * 0.48, cy - s * 0.02, s * 0.2, s * 0.5, s * 0.05); ctx.set_source_rgb(*col); ctx.fill()
    ctx.move_to(cx - s * 0.22, cy - s * 0.02); ctx.line_to(cx - s * 0.02, cy - s * 0.5); ctx.curve_to(cx + s * 0.12, cy - s * 0.55, cx + s * 0.14, cy - s * 0.4, cx + s * 0.08, cy - s * 0.12)
    ctx.line_to(cx + s * 0.38, cy - s * 0.12); ctx.curve_to(cx + s * 0.5, cy - s * 0.1, cx + s * 0.48, cy + s * 0.05, cx + s * 0.4, cy + s * 0.08)
    ctx.line_to(cx + s * 0.32, cy + s * 0.48); ctx.line_to(cx - s * 0.22, cy + s * 0.48); ctx.close_path(); ctx.fill()


def icon_bookmark(ctx, cx, cy, s, col, filled=True):
    ctx.move_to(cx - s * 0.3, cy - s * 0.45); ctx.line_to(cx + s * 0.3, cy - s * 0.45); ctx.line_to(cx + s * 0.3, cy + s * 0.45)
    ctx.line_to(cx, cy + s * 0.2); ctx.line_to(cx - s * 0.3, cy + s * 0.45); ctx.close_path()
    ctx.set_source_rgb(*col)
    if filled:
        ctx.fill()
    else:
        ctx.set_line_width(7); ctx.stroke()


def icon_share(ctx, cx, cy, s, col):
    ctx.move_to(cx - s * 0.4, cy + s * 0.3)
    ctx.curve_to(cx - s * 0.35, cy - s * 0.15, cx - s * 0.05, cy - s * 0.15, cx + s * 0.15, cy - s * 0.15)
    ctx.set_source_rgb(*col); ctx.set_line_width(s * 0.14); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
    ctx.move_to(cx + s * 0.1, cy - s * 0.42); ctx.line_to(cx + s * 0.45, cy - s * 0.15); ctx.line_to(cx + s * 0.1, cy + s * 0.12); ctx.close_path(); ctx.fill()


def check(ctx, x, y, s, col):
    ctx.move_to(x - s * 0.5, y); ctx.line_to(x - s * 0.15, y + s * 0.35); ctx.line_to(x + s * 0.5, y - s * 0.35)
    ctx.set_source_rgb(*col); ctx.set_line_width(s * 0.22); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()


def sub_button(ctx, cx, cy, done, squash=0.0, w=380, h=112, label='SUBSCRIBE'):
    """done: 0..1 morph from red SUBSCRIBE to grey SUBSCRIBED"""
    sx, sy = 1 + 0.1 * squash, 1 - 0.18 * squash
    ctx.save(); ctx.translate(cx, cy); ctx.scale(sx, sy)
    col = mix((0.93, 0.12, 0.16), (0.24, 0.24, 0.28), done)
    if done < 0.5:
        rg = cairo.RadialGradient(0, 0, 10, 0, 0, w * 0.8)
        rg.add_color_stop_rgba(0, *col, 0.35); rg.add_color_stop_rgba(1, *col, 0)
        ctx.set_source(rg); ctx.arc(0, 0, w * 0.8, 0, 6.3); ctx.fill()
    rrect(ctx, -w / 2, -h / 2 + 8, w, h, h / 2); ctx.set_source_rgba(0, 0, 0, 0.45); ctx.fill()
    rrect(ctx, -w / 2, -h / 2, w, h, h / 2); ctx.set_source_rgb(*col); ctx.fill()
    if done < 0.5:
        text(ctx, label, 0, 2, 46, (1, 1, 1), 1)
    else:
        check(ctx, -w * 0.33, 0, 34, (1, 1, 1))
        text(ctx, 'SUBSCRIBED', 28, 2, 42, (1, 1, 1), 1)
    ctx.restore()


def confetti(ctx, u, cx, cy, n=70, seed=3):
    if u <= 0 or u > 2.6:
        return
    r = random.Random(seed)
    cols = [(1, 0.85, 0.3), (0.3, 0.9, 1), (1, 0.4, 0.5), (0.6, 1, 0.5), (0.8, 0.5, 1)]
    for i in range(n):
        ang = r.uniform(-math.pi, 0)
        sp = r.uniform(500, 1100)
        x = cx + math.cos(ang) * sp * u
        y = cy + math.sin(ang) * sp * u + 900 * u * u
        ctx.save(); ctx.translate(x, y); ctx.rotate(u * r.uniform(6, 14))
        ctx.rectangle(-7, -4, 14, 8); ctx.set_source_rgba(*r.choice(cols), clamp(1.6 - u * 0.6)); ctx.fill(); ctx.restore()


def float_text(ctx, u, s, x, y, col, size=60):
    if 0 < u < 1.4:
        text(ctx, s, x, y - 160 * ease_out(u), size, col, 1 - prog(u, 0.8, 1.4), glow=col, stroke=6)


# ------------------------------------------------------------------ the CTA scene

class CTA:
    def __init__(self, kind, t0, col, title, sub, col2=None, dur=4.6, seed=1, snow=True):
        self.snow = snow
        self.kind, self.t0, self.col, self.col2 = kind, t0, col, col2 or col
        self.title, self.sub, self.dur, self.seed = title, sub, dur, seed
        self.cues = []
        self.build()

    # each kind defines: self.tracks [(key, Track, col)], self.events (named times), self.cues (sfx)
    def build(self):
        k = self.kind
        c = self.cues
        BX, BY = 700, 1050
        self.btn = (BX, BY)
        hx = L(BX - 190) - 58           # hip x so the extended hand meets the button's left edge
        self.ev = {}
        if k == 'sub_press':
            self.ev = dict(hit=1.62)
            tr = Track([(0, lambda u: walk(lerp(-60, hx, ease_out(prog(u, 0, 1.25))))), (1.25, lambda u: stand(hx)),
                        (1.35, lambda u: press(hx, ease(prog(u, 1.35, 1.6)) ** 2)), (1.85, lambda u: press(hx, 0.4)),
                        (2.15, lambda u: fist_pump(hx, back_out(prog(u, 2.15, 2.5)), 1))])
            self.tracks = [('h', tr, self.col)]
            c += [('steps', 0.1, 0.35), ('swoosh', 1.4, 0.5), ('pop', 1.62, 0.9), ('hit', 1.62, 0.6), ('ding', 1.9, 0.8), ('ding', 2.25, 0.6),
                  ('confetti', 2.2, 0.7), ('levelup', 2.3, 0.6)]
        elif k == 'like_snow':
            BX, BY = 690, 1040
            self.btn = (BX, BY)
            hx = L(BX - 95) - 58
            self.ev = dict(hit=2.0)
            tr = Track([(0, lambda u: walk(lerp(-60, hx, ease_out(prog(u, 0, 1.6))), lean=0.45)), (1.6, lambda u: stand(hx, lean=0.2)),
                        (1.75, lambda u: press(hx, ease(prog(u, 1.75, 2.0)) ** 2, height=-0.1)), (2.3, lambda u: thumbs(hx))])
            self.tracks = [('h', tr, self.col)]
            c += [('wind', 0, 0.35, 4.6), ('step_snow', 0.3, 0.4), ('step_snow', 0.75, 0.4), ('step_snow', 1.2, 0.4),
                  ('pop', 2.0, 0.9), ('coin', 2.05, 0.6), ('sparkle', 2.1, 0.6), ('gust', 2.6, 0.4)]
        elif k == 'jump_sub':
            BX, BY = 700, 860
            self.btn = (BX, BY)
            self.ev = dict(hit=1.18)
            x0, x1, x2 = L(80), L(420), L(760)

            def jump(u):
                p = prog(u, 0.85, 1.55)
                x = lerp(x1, x2, p)
                y = -70 - 260 * math.sin(math.pi * p)
                return air(x, y, tuck=0.6 * math.sin(math.pi * p), reach=0.2 + 0.8 * clamp(p * 2))
            tr = Track([(0, lambda u: run(lerp(x0 - 60, x1, prog(u, 0, 0.85)))), (0.85, jump), (1.55, lambda u: stand(x2)),
                        (1.8, lambda u: fist_pump(x2, back_out(prog(u, 1.8, 2.15))))], blend=0.15)
            self.tracks = [('h', tr, self.col)]
            c += [('step_run', 0.15, 0.4), ('step_run', 0.4, 0.4), ('step_run', 0.65, 0.4), ('jump', 0.85, 0.8), ('swoosh', 0.9, 0.6),
                  ('pop', 1.18, 0.9), ('hit', 1.18, 0.7), ('thump', 1.55, 0.8), ('ding', 1.45, 0.7), ('confetti', 1.85, 0.7), ('cheer2', 1.9, 0.5)]
        elif k == 'comment':
            self.ev = dict(type0=1.05, type1=2.1, send=2.45)
            hx = L(190)
            tr = Track([(0, lambda u: run(lerp(-40, hx, ease_out(prog(u, 0, 0.9))), sprint=0.6)), (0.9, lambda u: stand(hx)),
                        (1.0, lambda u: typing(hx, u)), (2.3, lambda u: press(hx, ease(prog(u, 2.3, 2.45)), height=-0.25)),
                        (2.7, lambda u: fist_pump(hx, back_out(prog(u, 2.7, 3.0))))])
            t2 = Track([(0, lambda u: stand(L(1200), -1)), (2.9, lambda u: walk(lerp(L(1200), L(860), ease_out(prog(u, 2.9, 3.7))), f=-1)),
                        (3.7, lambda u: thumbs(L(860), -1))])
            self.tracks = [('h', tr, self.col), ('h2', t2, self.col2)]
            c += [('step_run', 0.15, 0.4), ('step_run', 0.45, 0.4), ('slide', 0.7, 0.5), ('typing', 1.05, 0.8), ('pop', 2.45, 0.9),
                  ('chime', 2.5, 0.6), ('sparkle', 2.6, 0.5), ('step_gravel', 3.1, 0.3), ('step_gravel', 3.45, 0.3), ('coin', 3.75, 0.5)]
        elif k == 'save_nap':
            BX, BY = 700, 1040
            self.btn = (BX, BY)
            hx = L(BX - 70) - 58
            self.ev = dict(hit=1.85)
            tr = Track([(0, lambda u: walk(lerp(-60, hx, ease_out(prog(u, 0, 1.5))))), (1.5, lambda u: stand(hx)),
                        (1.62, lambda u: press(hx, ease(prog(u, 1.62, 1.85)) ** 2)), (2.25, lambda u: sit(hx - 20, 1, 0.2)),
                        (2.75, lambda u: sleep(hx - 60))], blend=0.35)
            self.tracks = [('h', tr, self.col)]
            c += [('step_gravel', 0.3, 0.35), ('step_gravel', 0.75, 0.35), ('step_gravel', 1.2, 0.35), ('pop', 1.85, 0.8),
                  ('chime', 1.9, 0.7), ('thump', 2.5, 0.4), ('snore', 2.9, 0.6), ('amb_birds', 0, 0.3, 4.6)]
        elif k == 'third_try':
            hx = L(BX - 190) - 58
            self.ev = dict(try1=0.95, try2=2.2, hit=3.25)

            def fallback(u, t0):
                p = prog(u, t0, t0 + 0.35)
                return skel_lerp(press(hx, 1), sit(hx - 30, 1, 0.3), ease(p))
            tr = Track([(0, lambda u: run(lerp(-60, hx, prog(u, 0, 0.75)), sprint=0.7)), (0.75, lambda u: press(hx, ease(prog(u, 0.75, 0.95)) ** 2)),
                        (1.05, lambda u: fallback(u, 1.05)), (1.6, lambda u: stand(hx - 10)),
                        (2.0, lambda u: press(hx, ease(prog(u, 2.0, 2.2)) ** 2)), (2.3, lambda u: fallback(u, 2.3)),
                        (2.75, lambda u: stand(hx - 10)), (3.05, lambda u: press(hx, ease(prog(u, 3.05, 3.25)) ** 2)),
                        (3.5, lambda u: fist_pump(hx, back_out(prog(u, 3.5, 3.85))))])
            self.tracks = [('h', tr, self.col)]
            c += [('step_run', 0.2, 0.4), ('step_run', 0.5, 0.4), ('boing', 0.95, 0.8), ('thump', 1.3, 0.6), ('trombone', 1.35, 0.25),
                  ('bones', 1.6, 0.5), ('boing', 2.2, 0.8), ('thump', 2.55, 0.6), ('gasp', 2.6, 0.4), ('drumroll', 2.75, 0.5, 0.5),
                  ('pop', 3.25, 0.9), ('hit', 3.25, 0.7), ('ding', 3.45, 0.7), ('confetti', 3.5, 0.7), ('cheer2', 3.55, 0.6)]
        elif k == 'bell_stairs':
            self.ev = dict(hit=2.5)
            self.stairs = (L(300), 5, 44, 24)          # start x (local), n, tread, rise

            def climb(u):
                p = prog(u, 0.5, 2.1)
                x0, n, g, r = self.stairs
                s = p * (n + 0.5)
                sk = climb_skel(s, g, r, 2)
                return skel_xform(sk, 0, 0, 0, x0, 0)

            def ring(u):
                x0, n, g, r = self.stairs
                x = x0 + (n + 0.5) * g
                y = -n * r
                e = abs(math.sin(prog(u, 2.3, 3.2) * math.pi * 3)) if u < 3.2 else 0
                return make_skel((x, y - 70), -0.1, 1, (lerp(2.4, 2.9, e), lerp(2.8, 3.1, e)), (0.2, 0.4), legs=((x + 12, y), (x - 12, y)), head_tilt=-0.4)
            tr = Track([(0, lambda u: walk(lerp(L(-60), self.stairs[0] - 10, prog(u, 0, 0.5)))), (0.5, climb), (2.2, ring),
                        (3.4, lambda u: skel_xform(fist_pump(0, back_out(prog(u, 3.4, 3.75)), 1), 0, 0, 0,
                                                    self.stairs[0] + (self.stairs[1] + 0.5) * self.stairs[2], -self.stairs[1] * self.stairs[3]))])
            self.tracks = [('h', tr, self.col)]
            c += [('step_stone_a', 0.6, 0.4), ('step_stone_b', 0.95, 0.4), ('step_stone_a', 1.3, 0.4), ('step_stone_b', 1.65, 0.4),
                  ('step_stone_a', 2.0, 0.4), ('elev_ding', 2.5, 0.9), ('ding', 2.75, 0.7), ('elev_ding', 3.0, 0.6), ('sparkle', 3.4, 0.5),
                  ('levelup', 3.5, 0.5)]
        elif k == 'share_push':
            self.ev = dict(go=1.6, done=3.0)
            self.block_x = lambda u: lerp(560, 760, ease(prog(u, 1.6, 3.0)))
            def pusher(off, ph):
                def f(u):
                    bx = L(self.block_x(u) - 210) - 34 + off * 1.8
                    if u < 1.3:
                        return walk(lerp(-80 + off, bx, ease_out(prog(u, 0, 1.3))))
                    if u < 3.0:
                        return push(bx, 1, strain=1.0 if u > 1.5 else 0.4, t=u + ph)
                    return fist_pump(bx, back_out(prog(u, 3.15, 3.5)))
                return f
            self.tracks = [('h2', Track([(0, pusher(-34, 1.3))]), self.col2), ('h', Track([(0, pusher(0, 0))]), self.col)]
            c += [('step_gravel', 0.3, 0.35), ('step_gravel', 0.7, 0.35), ('step_gravel', 1.1, 0.35), ('door_creak', 1.6, 0.6),
                  ('crumble', 1.7, 0.3), ('boom', 3.0, 0.7), ('swoosh', 3.05, 0.6), ('sparkle', 3.1, 0.6), ('aww', 3.3, 0.4), ('confetti', 3.2, 0.6)]
        elif k == 'quiet_sub':
            hx = L(BX - 190) - 58
            self.ev = dict(hit=1.95)
            tr = Track([(0, lambda u: walk(lerp(-60, hx, ease_out(prog(u, 0, 1.6))), g=26)), (1.6, lambda u: stand(hx)),
                        (1.75, lambda u: press(hx, ease(prog(u, 1.75, 1.95)) ** 2)), (2.4, lambda u: shh(hx, 1)),
                        (3.4, lambda u: walk(lerp(hx, hx + 260, prog(u, 3.4, 4.6)), g=26))], blend=0.35)
            self.tracks = [('h', tr, self.col)]
            c += [('step_stone_a', 0.4, 0.25), ('step_stone_b', 0.9, 0.25), ('step_stone_a', 1.4, 0.25), ('tick', 1.95, 0.7),
                  ('amb_night', 0, 0.35, 4.6)]
        elif k == 'cane_sub':
            hx = L(BX - 190) - 78
            self.ev = dict(hit=2.55)

            def tap(u):
                e = abs(math.sin(prog(u, 2.2, 2.8) * math.pi * 2))
                return make_skel((hx, -66), 0.3, 1, (lerp(0.9, 1.45, e), lerp(1.2, 1.5, e)), (0.3, 0.4), legs=((hx + 14, 0), (hx - 12, 0)), head_tilt=0.1)
            tr = Track([(0, lambda u: old_walk(lerp(-60, hx, prog(u, 0, 2.0)))), (2.05, tap),
                        (3.1, lambda u: fist_pump(hx, back_out(prog(u, 3.1, 3.5)) * 0.85))], blend=0.35)
            self.tracks = [('h', tr, self.col)]
            c += [('cane', 0.3, 0.7), ('cane', 0.85, 0.7), ('cane', 1.4, 0.7), ('cane', 1.95, 0.7), ('bones', 2.1, 0.5),
                  ('cane', 2.4, 0.9), ('pop', 2.55, 0.9), ('ding', 2.8, 0.7), ('applause', 3.1, 0.5), ('confetti', 3.15, 0.6)]

    # ------------------------------------------------------------------
    def hero(self, key, track, u, ph):
        return SPRING.get('cta_' + self.kind + key, u, track, ph=ph)

    def draw(self, ctx, t):
        u = t - self.t0
        if u < 0:
            return
        a = ease(prog(u, 0, 0.35))
        # backdrop
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, 0.02, 0.02, 0.05); g.add_color_stop_rgb(0.6, *mix((0.03, 0.03, 0.07), self.col, 0.10))
        g.add_color_stop_rgb(1, 0.01, 0.01, 0.03)
        ctx.save(); ctx.push_group()
        ctx.set_source(g); ctx.paint()
        rg = cairo.RadialGradient(W / 2, 1050, 40, W / 2, 1050, 900)
        rg.add_color_stop_rgba(0, *self.col, 0.16); rg.add_color_stop_rgba(1, *self.col, 0)
        ctx.set_source(rg); ctx.paint()
        k = self.kind
        BX, BY = self.btn
        # ground
        if k != 'jump_sub':
            ctx.move_to(0, GY); ctx.line_to(W, GY)
            for lw, al in ((12, 0.12), (3, 0.8)):
                ctx.move_to(0, GY); ctx.line_to(W, GY); ctx.set_source_rgba(*self.col, al); ctx.set_line_width(lw); ctx.stroke()
        else:
            for (x0, x1) in ((0, 470), (620, W)):
                ctx.rectangle(x0, GY, x1 - x0, 400); ctx.set_source_rgb(0.08, 0.07, 0.12); ctx.fill()
                ctx.move_to(x0, GY); ctx.line_to(x1, GY); ctx.set_source_rgba(*self.col, 0.85); ctx.set_line_width(3); ctx.stroke()
        if k == 'bell_stairs':
            x0, n, gg, r = self.stairs
            ctx.save(); ctx.translate(0, GY); ctx.scale(S, S)
            ctx.move_to(x0, 0)
            for i in range(n + 1):
                ctx.line_to(x0 + i * gg, -i * r); ctx.line_to(x0 + (i + 1) * gg, -i * r)
            ctx.line_to(x0 + (n + 3) * gg, -n * r); ctx.line_to(x0 + (n + 3) * gg, 0); ctx.close_path()
            ctx.set_source_rgb(0.1, 0.1, 0.16); ctx.fill_preserve(); ctx.set_source_rgba(*self.col, 0.8); ctx.set_line_width(1.5); ctx.stroke()
            ctx.restore()
        if k == 'like_snow' and self.snow:
            r = random.Random(4)
            for _ in range(160):
                x0_, y0_, sp = r.random(), r.random(), r.uniform(0.6, 1.5)
                xx = ((x0_ - u * 0.5 * sp) % 1) * W; yy = ((y0_ + u * 0.2 * sp) % 1) * H
                ctx.move_to(xx, yy); ctx.line_to(xx + 30 * sp, yy - 4); ctx.set_source_rgba(1, 1, 1, 0.45 * sp); ctx.set_line_width(2.5 * sp); ctx.stroke()
        # ---- buttons / props (behind hero)
        ev = self.ev
        if k in ('sub_press', 'jump_sub', 'quiet_sub', 'cane_sub', 'third_try'):
            hit = ev['hit']
            done = ease(prog(u, hit + 0.05, hit + 0.25))
            sq = math.exp(-max(0, u - hit) * 12) * (u >= hit)
            bx = BX
            if k == 'third_try':
                for tt in (ev['try1'], ev['try2']):
                    if u >= tt:
                        d = u - tt
                        bx += 160 * math.exp(-d * 4) * math.sin(d * 9) * (d < 1.2)
                if u > ev['try1'] - 0.3:
                    n = 1 + (u > ev['try2'] - 0.3) + (u > ev['hit'] - 0.3)
                    text(ctx, 'TRY %d' % n, BX, BY - 120, 46, (1, 0.85, 0.4), 1, stroke=5, glow=(1, 0.6, 0.2))
                for tt in (ev['try1'], ev['try2']):
                    if 0 < u - tt < 0.9:
                        text(ctx, 'NOPE', bx + 40, BY - 210 - 60 * (u - tt), 64, (1, 0.3, 0.35), 1 - prog(u - tt, 0.5, 0.9), stroke=6)
            sub_button(ctx, bx, BY, done, sq)
            if done > 0.5 and k != 'quiet_sub':
                ring = math.exp(-max(0, u - hit - 0.25) * 1.5)
                sc_ = back_out(prog(u, hit + 0.15, hit + 0.45))
                ctx.save(); ctx.translate(BX + 290, BY); ctx.scale(sc_, sc_)
                icon_bell(ctx, 0, 0, 80, (1, 1, 1), ring=ring, t=u); ctx.restore()
            if k == 'cane_sub':
                pass
        if k == 'like_snow':
            hit = ev['hit']
            on = prog(u, hit, hit + 0.08)
            sq = math.exp(-max(0, u - hit) * 10) * (u >= hit)
            ctx.save(); ctx.translate(BX, BY); ctx.scale(1 + 0.25 * sq, 1 + 0.25 * sq)
            ctx.arc(0, 0, 92, 0, 6.3); ctx.set_source_rgb(*mix((0.2, 0.2, 0.26), self.col, on)); ctx.fill()
            icon_thumb(ctx, 0, 6, 110, (1, 1, 1)); ctx.restore()
            float_text(ctx, u - hit, '+1', BX + 60, BY - 120, self.col, 80)
        if k == 'save_nap':
            hit = ev['hit']
            on = prog(u, hit, hit + 0.1)
            sq = math.exp(-max(0, u - hit) * 10) * (u >= hit)
            ctx.save(); ctx.translate(BX, BY); ctx.scale(1 + 0.25 * sq, 1 + 0.25 * sq)
            rrect(ctx, -90, -90, 180, 180, 40); ctx.set_source_rgb(*mix((0.2, 0.2, 0.26), self.col, on * 0.5)); ctx.fill()
            icon_bookmark(ctx, 0, 0, 120, self.col if on > 0.5 else (1, 1, 1), filled=on > 0.5); ctx.restore()
            float_text(ctx, u - hit, 'SAVED', BX, BY - 130, self.col, 54)
            if u > 2.9:
                for kk in range(3):
                    life = ((u - 2.9) * 0.7 + kk / 3) % 1
                    text(ctx, 'z', 300 + life * 60, GY - 120 - life * 150, 40 + 30 * life, (1, 1, 1), (1 - life) * 0.9, font=FONT_B)
        if k == 'bell_stairs':
            x0, n, gg, r = self.stairs
            bxs = (x0 + (n + 1.6) * gg) * S
            bys = GY + (-n * r - 205) * S
            hit = ev['hit']
            ring = math.exp(-max(0, u - hit) * 1.2) * (u >= hit)
            icon_bell(ctx, bxs, bys, 120, mix((1, 1, 1), (1, 0.85, 0.3), ring), ring=ring, t=u)
            if u >= hit:
                float_text(ctx, u - hit, 'NOTIFICATIONS ON', W / 2 - 60, bys + 330, self.col, 46)
        if k == 'comment':
            bx0, by0, bw, bh = 330, 920, 690, 120
            rrect(ctx, bx0, by0, bw, bh, 26); ctx.set_source_rgba(0.12, 0.12, 0.17, 1); ctx.fill_preserve()
            ctx.set_source_rgba(*self.col, 0.7); ctx.set_line_width(3); ctx.stroke()
            msg = 'HARD WORK. always.'
            nch = int(len(msg) * prog(u, ev['type0'], ev['type1']))
            if nch == 0:
                text(ctx, 'Add a comment...', bx0 + 30, by0 + bh / 2, 36, (0.6, 0.6, 0.7), 1, anchor='l', font=FONT_B)
            else:
                text(ctx, msg[:nch] + ('|' if int(u * 4) % 2 and u < ev['send'] else ''), bx0 + 30, by0 + bh / 2, 40, (1, 1, 1), 1, anchor='l', font=FONT_B)
            ctx.arc(bx0 + bw - 60, by0 + bh / 2, 36, 0, 6.3); ctx.set_source_rgb(*(self.col if u > ev['send'] else (0.3, 0.3, 0.4))); ctx.fill()
            ctx.move_to(bx0 + bw - 74, by0 + bh / 2 - 18); ctx.line_to(bx0 + bw - 40, by0 + bh / 2); ctx.line_to(bx0 + bw - 74, by0 + bh / 2 + 18); ctx.close_path()
            ctx.set_source_rgb(1, 1, 1); ctx.fill()
            if u > ev['send']:
                p = ease_out(prog(u, ev['send'], ev['send'] + 0.5))
                yy = lerp(by0, 700, p)
                rrect(ctx, 200, yy - 50, 680, 100, 24); ctx.set_source_rgba(1, 1, 1, 0.95 * p); ctx.fill()
                text(ctx, '@you:  HARD WORK. always.', 230, yy, 36, (0.1, 0.1, 0.15), p, anchor='l', font=FONT_B)
                if u > ev['send'] + 0.5:
                    hs = back_out(prog(u, ev['send'] + 0.5, ev['send'] + 0.8))
                    ctx.save(); ctx.translate(840, yy - 40); ctx.scale(hs, hs)
                    ctx.move_to(0, 12); ctx.curve_to(-30, -10, -16, -30, 0, -14); ctx.curve_to(16, -30, 30, -10, 0, 12)
                    ctx.set_source_rgb(1, 0.3, 0.4); ctx.fill(); ctx.restore()
        if k == 'share_push':
            bx = self.block_x(u)
            ctx.save(); ctx.translate(bx, GY - 150)
            rrect(ctx, -210, -150, 420, 300, 40); ctx.set_source_rgb(*mix((0.22, 0.2, 0.28), self.col, 0.35 * prog(u, ev['done'], ev['done'] + 0.2))); ctx.fill()
            icon_share(ctx, 0, -20, 170, (1, 1, 1))
            text(ctx, 'SHARE', 0, 100, 48, (1, 1, 1), 1)
            ctx.restore()
            if u > ev['done']:
                for kk in range(6):
                    p = prog(u, ev['done'] + kk * 0.08, ev['done'] + 0.9 + kk * 0.08)
                    ang = -2.4 + kk * 0.35
                    x = bx + math.cos(ang) * 600 * p; y = GY - 200 + math.sin(ang) * 600 * p
                    ctx.save(); ctx.translate(x, y); ctx.scale(0.5, 0.5); icon_share(ctx, 0, 0, 90, (*self.col,)[:3]); ctx.restore()
        # ---- heroes
        ctx.save(); ctx.translate(0, GY); ctx.scale(S, S)
        for i, (key, tr, col) in enumerate(self.tracks):
            sk = self.hero(key, tr, u, ph=i * 1.7)
            sp = speed_of(SPRING, 'cta_' + self.kind + key)
            if sp > 160:
                for j, gs in enumerate(SPRING.trail('cta_' + self.kind + key, 2)):
                    draw_toon(ctx, gs, col, alpha=0.18 / (j + 1), face='grin', t=t, seed=i)
            lying = abs(math.atan2(sk['neck'][0] - sk['hip'][0], sk['hip'][1] - sk['neck'][1])) > 1.1
            toon_glow(ctx, sk, col, 1.0)
            draw_toon(ctx, sk, col, face='sleep' if lying else ('strain' if sp > 160 else 'grin'), t=t, seed=i * 1.3, shadow_y=0)
            if k == 'cane_sub' and key == 'h':
                hx_, hy_ = sk['hA']
                if u < 2.05:
                    gx, gy = hx_ + 14, 0
                else:
                    tx, ty = L(BX - 190), LY(BY)
                    e = clamp((u - 2.05) / 0.2)
                    gx, gy = lerp(hx_ + 14, tx, e), lerp(0, ty + 10, e)
                    if u > 3.1:
                        e2 = clamp((u - 3.1) / 0.3)
                        gx, gy = lerp(gx, hx_ + 6, e2), lerp(gy, hy_ - 60, e2)
                ctx.move_to(hx_, hy_); ctx.line_to(gx, gy)
                ctx.set_source_rgb(0.78, 0.58, 0.32); ctx.set_line_width(4.5); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        ctx.restore()
        # ---- front fx
        hit = ev.get('hit', ev.get('send', ev.get('done', 99)))
        if k not in ('quiet_sub', 'save_nap') and u > hit:
            confetti(ctx, u - hit - 0.15, BX, BY - 80, seed=self.seed)
        if 0 <= u - hit < 0.25 and k != 'quiet_sub':
            ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - (u - hit) / 0.25)); ctx.paint()
        # ---- titles
        ta = prog(u, 0.15, 0.45)
        sc_ = lerp(1.5, 1, ease_out(prog(u, 0.15, 0.5)))
        size = 98 if len(self.title) < 15 else (84 if len(self.title) < 19 else 70)
        text(ctx, self.title, W / 2, 380, size, (1, 1, 1), ta, glow=self.col, stroke=8, scale=sc_)
        text(ctx, self.sub, W / 2, 490, 48, mix((1, 1, 1), self.col, 0.4), prog(u, 0.5, 0.8), font=FONT_B, stroke=6)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(a); ctx.restore()

    def audio(self, m, offset=0.0):
        base = self.t0 + offset
        m.add('swoosh', base, 0.6)
        m.add('hit', base + 0.2, 0.5)
        for cue in self.cues:
            name, tt, vol = cue[0], cue[1], cue[2]
            length = cue[3] if len(cue) > 3 else None
            m.add(name, base + tt, vol, length=length, loop=bool(length and name.startswith(('amb', 'wind'))),
                  fin=0.3 if length else 0, fout=0.6 if length else 0)
