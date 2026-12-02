import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

Y, NB = 'YOU', 'NEIGHBOR'
GRN, ORG = hexrgb('#7CFF6B'), hexrgb('#FFA94D')
SEED = 5.6                    # mound (s)
YEARS = [0.0, 4.6, 7.3, 10.0, 14.0]       # start of year 1..5
GIVEUP, AGAIN = 11.3, 13.0
ROOTS, SHOOT, TOWER = 14.0, 17.2, 19.4
END = 25.6


def year_of(t):
    return max(i + 1 for i, y in enumerate(YEARS) if t >= y)


def P_water(T, s, t, f=1):
    x = s * G
    k = 0.5 + 0.5 * math.sin(t * 3)
    return make_skel((x, -68), 0.25, f, (1.25 + 0.1 * k, 1.5), (1.0, 1.4), legs=((x + 12 * f, 0), (x - 10 * f, 0)), head_tilt=0.35)


def P_lookup(T, s, t, f=1):
    x = s * G
    return make_skel((x, -70), -0.3, f, (0.6, 1.2), (-0.3, 0.2), legs=((x + 12 * f, 0), (x - 14 * f, 0)), head_tilt=-0.8)


def P_point_laugh(T, s, t, f=-1):
    x = s * G
    l = abs(math.sin(t * 8))
    return make_skel((x, -68 + 2 * l), 0.15 + 0.15 * l, f, (1.55, 1.6), (0.9, 2.2 + 0.3 * l), legs=((x + 12 * f, 0), (x - 12 * f, 0)), head_tilt=-0.1 - 0.2 * l)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'day'
    hook = 'HE WATERED IT FOR 5 YEARS'

    def make_cta(self):
        self.cta = CTA('like_snow', END + 2.6, GRN, 'KEEP WATERING.', 'tap like = 1 drop of water', col2=None, seed=9, snow=False)

    def setup(self):
        self.T = Terrain([('flat', 80)], start=-40)
        self.chars = [
            Char(Y, GRN, 0, [(0, SEED - 1.9), (40, SEED - 1.9)],
                 [(0, CUSTOM(lambda t, t0, ch: P_kneel(ch.T, ch.s(t), 1, 0.2))), (2.0, CUSTOM(lambda t, t0, ch: P_water(ch.T, ch.s(t), t))),
                  (GIVEUP, SIT(1)), (AGAIN, CUSTOM(lambda t, t0, ch: P_water(ch.T, ch.s(t), t))),
                  (ROOTS, CUSTOM(lambda t, t0, ch: P_think(ch.T, ch.s(t), 1, t))), (SHOOT, CUSTOM(lambda t, t0, ch: P_lookup(ch.T, ch.s(t), t))),
                  (TOWER + 1.6, VICTORY(1))]),
            Char(NB, ORG, 1, [(0, 13.5), (40, 13.5)],
                 [(0, CUSTOM(lambda t, t0, ch: P_kneel(ch.T, ch.s(t), -1, 0.2))), (2.0, AT(P_stand, facing=-1)),
                  (3.0, CUSTOM(lambda t, t0, ch: P_point_laugh(ch.T, ch.s(t), t))), (5.2, AT(P_stand, facing=-1)),
                  (7.6, CUSTOM(lambda t, t0, ch: P_point_laugh(ch.T, ch.s(t), t))), (9.4, CUSTOM(lambda t, t0, ch: P_phone(ch.T, ch.s(t), -1, t, sitting=True))),
                  (SHOOT + 0.3, CUSTOM(lambda t, t0, ch: P_lookup(ch.T, ch.s(t), t, -1))), (TOWER + 2.0, CUSTOM(lambda t, t0, ch: P_point_laugh(ch.T, ch.s(t), t)))]),
        ]

    def bamboo_h(self, t):
        return 1500 * ease(prog(t, SHOOT, TOWER)) ** 0.8

    def watering(self, t):
        return (2.2 < t < GIVEUP) or (AGAIN + 0.2 < t < ROOTS)

    def rain(self, t):
        return prog(t, 4.8, 5.2) * (1 - prog(t, 7.0, 7.3))

    def snow(self, t):
        return prog(t, 7.4, 7.8) * (1 - prog(t, 9.8, 10.1))

    def dawn(self, t):
        return 0.0

    def sat(self, t):
        k = prog(t, 7.4, 9.9) * 0.35 + prog(t, 10.0, GIVEUP + 1) * 0.15
        return lerp(1.25 - k, 1.5, ease(prog(t, SHOOT, SHOOT + 1.0)))

    def cam_target(self, t):
        if t < ROOTS:
            return (SEED * G + 40, -140, 1.55)
        if t < SHOOT:
            k = ease(prog(t, ROOTS, ROOTS + 0.7))
            return (SEED * G, lerp(-140, 150, k), lerp(1.55, 1.7, k))
        if t < TOWER + 0.6:
            return (SEED * G, -60 - self.bamboo_h(t) * 0.85, 1.15)
        k = ease(prog(t, TOWER + 0.6, TOWER + 2.0))
        return (SEED * G + 60, lerp(-60 - 1500 * 0.85, -260, k), lerp(1.15, 1.25, k))

    # ---------------------------------------------------------------- world
    def world_mid(self, ctx, t, cam):
        mx = SEED * G
        # the root cutaway: years of growth nobody could see
        cut = ease(prog(t, ROOTS, ROOTS + 0.5)) * (1 - ease(prog(t, SHOOT + 0.6, SHOOT + 1.2)))
        if cut > 0:
            ctx.rectangle(mx - 260, 2, 520, 380 * cut); ctx.set_source_rgba(0.36, 0.24, 0.14, 0.97); ctx.fill()
            for k in range(14):
                ctx.arc(mx - 240 + k * 37, 40 + (k * 53) % 300, 6 + k % 4, 0, 6.3); ctx.set_source_rgba(0.3, 0.2, 0.12, 1); ctx.fill()
            grow = ease(prog(t, ROOTS + 0.2, ROOTS + 2.0))
            r = random.Random(4)

            def root(x, y, ang, ln, depth):
                if depth > 4 or ln < 10:
                    return
                x2, y2 = x + math.cos(ang) * ln * grow, y + math.sin(ang) * ln * grow
                ctx.move_to(x, y); ctx.line_to(x2, y2)
                ctx.set_source_rgba(1, 0.92, 0.6, 0.95); ctx.set_line_width(max(1.5, 9 - depth * 2)); ctx.stroke()
                for _ in range(2):
                    root(x2, y2, ang + r.uniform(-0.7, 0.7), ln * r.uniform(0.55, 0.8), depth + 1)
            for a in (1.2, 1.57, 1.9, 0.6, 2.5):
                root(mx, 4, a, 120, 0)
            rg = cairo.RadialGradient(mx, 120, 10, mx, 120, 300)
            rg.add_color_stop_rgba(0, 1, 0.9, 0.5, 0.25 * grow); rg.add_color_stop_rgba(1, 1, 0.9, 0.5, 0)
            ctx.set_source(rg); ctx.rectangle(mx - 260, 2, 520, 380 * cut); ctx.fill()
        # soil mound
        ctx.move_to(mx - 50, 0); ctx.curve_to(mx - 30, -26, mx + 30, -26, mx + 50, 0); ctx.close_path()
        ctx.set_source_rgb(0.4, 0.26, 0.15); ctx.fill()
        # wet patch grows darker each year
        if t > 2.3:
            ctx.move_to(mx - 40, 0); ctx.curve_to(mx - 20, -16, mx + 20, -16, mx + 40, 0); ctx.close_path()
            ctx.set_source_rgba(0.2, 0.12, 0.08, 0.6); ctx.fill()
        # the bamboo explodes upwards
        h = self.bamboo_h(t)
        if h > 1:
            for k, (dx, hk, w) in enumerate(((0, 1.0, 22), (-38, 0.8, 18), (36, 0.88, 18), (-70, 0.55, 14), (68, 0.62, 14))):
                hh = h * hk
                g = cairo.LinearGradient(mx + dx - w / 2, 0, mx + dx + w / 2, 0)
                g.add_color_stop_rgb(0, 0.2, 0.55, 0.2); g.add_color_stop_rgb(0.5, 0.45, 0.85, 0.35); g.add_color_stop_rgb(1, 0.18, 0.5, 0.18)
                ctx.rectangle(mx + dx - w / 2, -hh, w, hh); ctx.set_source(g); ctx.fill()
                y = 0
                while y < hh:
                    ctx.rectangle(mx + dx - w / 2 - 2, -y - 4, w + 4, 6); ctx.set_source_rgb(0.15, 0.4, 0.15); ctx.fill()
                    if int(y / 90 + k) % 2 == 0 and y > 60:
                        sd = 1 if int(y / 90) % 2 else -1
                        ctx.move_to(mx + dx, -y); ctx.curve_to(mx + dx + sd * 30, -y - 30, mx + dx + sd * 70, -y - 20, mx + dx + sd * 90, -y - 5)
                        ctx.curve_to(mx + dx + sd * 60, -y + 5, mx + dx + sd * 30, -y + 2, mx + dx, -y)
                        ctx.set_source_rgb(0.35, 0.78, 0.3); ctx.fill()
                    y += 90
        # the neighbour's flowers: fast to bloom, fast to die
        nx = 13.5 * G - 70
        for cyc, (a, b) in enumerate(((0.8, 6.0), (7.0, 12.0), (12.5, 40))):
            if a < t < b + 0.8:
                up = ease(prog(t, a, a + 0.8))
                wilt = ease(prog(t, b, b + 0.8))
                for k in range(3):
                    fx = nx - 34 + k * 34
                    hgt = 70 * up * (1 - 0.6 * wilt)
                    lean = wilt * 1.1 * (1 if k % 2 else -1)
                    tx, ty = fx + math.sin(lean) * hgt, -math.cos(lean) * hgt
                    ctx.move_to(fx, 0); ctx.line_to(tx, ty); ctx.set_source_rgb(*mix((0.3, 0.7, 0.3), (0.5, 0.45, 0.3), wilt)); ctx.set_line_width(4); ctx.stroke()
                    col = mix((1, 0.35, 0.55), (0.45, 0.35, 0.3), wilt)
                    for p in range(5):
                        ang = p / 5 * 2 * math.pi + t * 0.5
                        ctx.arc(tx + math.cos(ang) * 10 * up, ty + math.sin(ang) * 10 * up, 7 * up, 0, 6.3); ctx.set_source_rgb(*col); ctx.fill()
                    ctx.arc(tx, ty, 6 * up, 0, 6.3); ctx.set_source_rgb(1, 0.85, 0.3); ctx.fill()

    def char_fx(self, ctx, t, ch, sk):
        if ch.name != Y or not self.watering(t):
            return
        hx, hy = sk['hA']
        ctx.save(); ctx.translate(hx, hy)
        rrect(ctx, -6, -10, 44, 30, 6); ctx.set_source_rgb(0.3, 0.55, 0.9); ctx.fill()
        ctx.move_to(36, -4); ctx.line_to(62, -20); ctx.set_line_width(6); ctx.stroke()
        ctx.arc(10, -14, 12, math.pi, 0); ctx.set_line_width(4); ctx.stroke()
        ctx.restore()
        mx = SEED * G
        for k in range(7):
            p = ((t * 2.2) + k / 7) % 1
            x = lerp(hx + 62, mx, p)
            y = lerp(hy - 20, -10, p) - 30 * math.sin(math.pi * p)
            ctx.arc(x, y, 3.5, 0, 6.3); ctx.set_source_rgba(0.5, 0.8, 1, 0.9); ctx.fill()

    def tag_alpha(self, t, ch):
        return prog(t, 0.8, 1.2) * (1 - prog(t, SHOOT, SHOOT + 0.3)) + prog(t, TOWER + 1.5, TOWER + 1.8)

    def shakes(self):
        return [(GIVEUP + 0.4, 5, 0.25), (SHOOT, 12, 1.0), (TOWER, 8, 0.4)]

    def flashes(self):
        return [(SHOOT, 0.45), (ROOTS, 0.25)]

    def mood_map(self):
        return {
            Y: [(0, 'hopeful'), (2.0, 'smile'), (4.6, 'focus'), (7.3, 'determined'), (10.0, 'tired'), (GIVEUP, 'cry'), (AGAIN, 'determined'),
                (ROOTS, 'shock'), (ROOTS + 1.2, 'hopeful'), (SHOOT, 'shock'), (TOWER + 0.4, 'proud'), (TOWER + 1.6, 'grin')],
            NB: [(0, 'smile'), (3.0, 'laugh'), (5.2, 'smug'), (7.6, 'laugh'), (9.4, 'smug'), (SHOOT + 0.3, 'shock'), (TOWER + 2.0, 'laugh')],
        }

    def bubble(self, ctx, t, t0, t1, name, s):
        if not (t0 < t < t1 + 0.2):
            return
        a = prog(t, t0, t0 + 0.12) * (1 - prog(t, t1, t1 + 0.2))
        x, y = self.head_screen(t, name)
        x, y = clamp(x - 20, 280, 800), y - 190
        w = text_width(ctx, s, 36, FONT_B) + 50
        rrect(ctx, x - w / 2, y - 38, w, 76, 34); ctx.set_source_rgba(1, 1, 1, 0.95 * a); ctx.fill()
        text(ctx, s, x, y, 36, (0.2, 0.12, 0.05), a, font=FONT_B)

    def overlay(self, ctx, t):
        header(ctx, t, '1 SEED  ·  5 YEARS', "WHY ISN'T IT GROWING?", counter=('YEAR %d' % year_of(t), (0.6, 1, 0.5)), until=SHOOT)
        self.bubble(ctx, t, 3.2, 4.4, NB, 'mine already bloomed lol')
        self.bubble(ctx, t, 7.8, 9.2, NB, 'still nothing? give up')
        caption(ctx, t, 5.0, 7.1, 'YEAR 2: NOTHING', 420, 64, (1, 1, 1))
        caption(ctx, t, 7.6, 9.8, 'YEAR 3: NOTHING', 420, 64, (1, 1, 1))
        fading_stamp(ctx, t, GIVEUP + 0.2, AGAIN - 0.2, '4 YEARS. NOTHING.', W / 2, 420, 62, (1, 0.25, 0.3))
        caption(ctx, t, AGAIN + 0.1, ROOTS - 0.1, 'he watered it anyway.', 420, 58, GRN, font=FONT_B)
        caption(ctx, t, ROOTS + 0.6, SHOOT - 0.1, 'BUT UNDER THE GROUND...', 330, 64, (1, 0.9, 0.6), glow=(1, 0.7, 0.3))
        caption(ctx, t, ROOTS + 1.4, SHOOT - 0.1, 'it was growing roots.', 420, 58, (1, 1, 1), font=FONT_B)
        if SHOOT < t < TOWER + 1.4:
            ft = int(90 * ease(prog(t, SHOOT, TOWER)) ** 0.8)
            text(ctx, '%d FT' % ft, W / 2, 330, 140, GRN, 1 - prog(t, TOWER + 1.1, TOWER + 1.4), glow=GRN, stroke=10,
                 scale=1 + 0.05 * math.sin(t * 20))
            text(ctx, 'in 6 weeks', W / 2, 450, 60, (1, 1, 1), prog(t, SHOOT + 0.4, SHOOT + 0.6) * (1 - prog(t, TOWER + 1.1, TOWER + 1.4)), font=FONT_B, stroke=6)
        caption(ctx, t, TOWER + 1.5, END - 0.2, "YOU'RE NOT FAILING.", 330, 90, GRN, glow=GRN)
        caption(ctx, t, TOWER + 2.1, END - 0.2, "you're growing roots.", 440, 62, (1, 1, 1), font=FONT_B)
        end_card(ctx, t, END, ['KEEP', 'WATERING.'], None, 'what are you growing right now?', title_col=GRN,
                 cast=[(NB, ORG, 'facepalm'), (Y, GRN, 'flex')])

    def step_sfx(self, ch, t):
        return None

    def audio(self, m):
        m.add('amb_birds', 0, 0.45, length=4.8, fin=0.5, fout=0.6)
        m.add('grab', 0.4, 0.4); m.add('thud', 0.9, 0.3); m.add('thud', 1.3, 0.3); m.add('sparkle', 1.6, 0.3)
        for t0 in (2.3, AGAIN + 0.3):
            m.add('splash', t0, 0.4); m.add('splash', t0 + 1.2, 0.3)
        for i, y in enumerate(YEARS[1:]):
            m.add('pageflip', y, 0.6); m.add('swoosh', y, 0.4); m.add('tick', y + 0.1, 0.4)
        m.add('sparkle', 1.0, 0.4); m.add('pop', 3.2, 0.5); m.add('pop', 7.8, 0.5)
        m.add('rain', 4.8, 0.5, length=2.5, fin=0.3, fout=0.4); m.add('thunder', 5.3, 0.6)
        m.add('wind', 7.4, 0.5, length=2.7, fin=0.3, fout=0.4)
        m.add('down', 6.0, 0.3); m.add('down', 12.0, 0.3)
        m.add('clock', 10.0, 0.35, length=AGAIN - 10, fin=0.3, fout=0.3)
        m.add('heartbeat', GIVEUP, 0.7); m.add('heartbeat', GIVEUP + 0.8, 0.6)
        m.add('amb_cave', ROOTS, 0.45, length=SHOOT - ROOTS, fin=0.3, fout=0.3)
        m.add('crumble', ROOTS + 0.3, 0.5); m.add('darkrise', ROOTS + 0.5, 0.45)
        m.add('riser', SHOOT - 1.6, 0.6)
        m.add('boom', SHOOT, 1.0); m.add('crumble', SHOOT, 0.7); m.add('dash', SHOOT + 0.1, 0.7); m.add('whoosh', SHOOT + 0.3, 0.6)
        for k in range(8):
            m.add('creak', SHOOT + 0.25 * k, 0.25, rate=1 + 0.08 * k)
        m.add('gasp', SHOOT + 0.4, 0.5)
        m.add('gong', TOWER, 0.5); m.add('cheer', TOWER + 0.2, 0.4); m.add('levelup', TOWER + 0.3, 0.5)
        m.add('amb_birds', TOWER, 0.5, length=self.DUR - TOWER, fin=1, fout=1)
        m.add('swoosh', END, 0.6)
        for i in range(2):
            m.add('pop', END + 0.7 + i * 0.22, 0.55, rate=1 + i * 0.07)


if __name__ == '__main__':
    main(V, 'out3/07_the_bamboo.mp4')
