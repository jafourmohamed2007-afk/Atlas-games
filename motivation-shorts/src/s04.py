import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

E, HN, TW = 'EGO', 'HONESTY', 'TEAMWORK'
RED, GRN, BLU = hexrgb('#FF3B4E'), hexrgb('#5BE37D'), hexrgb('#3DB8FF')
GO = 2.0
TRIP = 5.6
HELP0, HELP1 = 6.6, 8.2
WIN = 9.4
FIN = 16.0
POD = 20.5                 # podium (s)
Y1, Y10 = 12.8, 18.6       # time skips
WALK, ARRIVE = 21.8, 25.0
FIRE = 33.0                # campfire (s)
END = 28.0


def P_podium(T, s, t, t0, f=1, dull=0.0):
    x, y = s * G, -42
    r = back_out(prog(t, t0, t0 + 0.4)) * (1 - dull)
    b = 1.5 * math.sin(t * 2.5)
    return make_skel((x, y - 70 + b), lerp(0.03, 0.2, dull), f, (lerp(0.3, 2.8, r), lerp(0.9, 2.95, r)), (lerp(0.2, -2.5, r), lerp(0.4, -2.8, r)),
                     legs=((x + 12 * f, y), (x - 10 * f, y)), head_tilt=lerp(-0.2 * r, 0.45, dull))


def P_sit_pod(T, s, t):
    x, y = s * G + 26, -42
    return make_skel((x, y - 4), 0.5, 1, (0.6, 1.9), (0.4, 1.6), legs=((x + 30, 0), (x + 20, 0)), head_tilt=0.55)


def P_fire_sit(T, s, f, t, ph):
    x, y = s * G, 0
    l = abs(math.sin(t * 7 + ph))
    return make_skel((x, y - 8 - 2 * l), 0.15 - 0.15 * l, f, (1.0 + 0.4 * l, 1.9), (0.5, 1.2 + 0.5 * l), legs=((x + 46 * f, y), (x + 36 * f, y)), head_tilt=-0.25 * l)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'dusk'
    hook = 'HE WON. KEEP WATCHING.'

    def make_cta(self):
        self.cta = CTA('comment', END + 2.6, BLU, 'COMMENT BELOW', 'win alone or win together?', col2=GRN, seed=6)

    def setup(self):
        self.T = Terrain([('flat', 120)])
        hn_trip = 2.8 + 2.0 * (TRIP - GO)
        self.hn_fall = hn_trip + 0.6
        e_path = [(0, 0.4), (GO, 0.4), (WIN, FIN + 0.5), (WIN + 0.8, POD), (WALK, POD), (ARRIVE, FIRE - 4.6), (40, FIRE - 4.6)]
        h_path = [(0, 2.8), (GO, 2.8), (TRIP, hn_trip), (TRIP + 0.5, self.hn_fall), (HELP1 + 0.2, self.hn_fall), (Y1 - 0.2, FIN + 0.2),
                  (Y1, FIRE + 2.2), (40, FIRE + 2.2)]
        t_path = [(0, -1.2), (GO, -1.2), (HELP0, self.hn_fall - 1.0), (HELP1 + 0.2, self.hn_fall - 1.0), (Y1 - 0.2, FIN - 1.0),
                  (Y1, FIRE - 2.2), (40, FIRE - 2.2)]
        self.chars = [
            Char(E, RED, 0, e_path,
                 [(0, AT(P_stand, ph=0)), (GO, MOVE(sprint=0.6)), (TRIP - 0.25, CUSTOM(self.shove)), (TRIP + 0.25, MOVE(sprint=0.8)),
                  (WIN + 0.8, CUSTOM(lambda t, t0, ch: P_podium(ch.T, POD, t, t0))),
                  (Y1, CUSTOM(lambda t, t0, ch: P_podium(ch.T, POD, t, t0 - 5, dull=0.7))),
                  (Y10, CUSTOM(lambda t, t0, ch: P_sit_pod(ch.T, POD, t))), (WALK - 0.4, CUSTOM(lambda t, t0, ch: P_podium(ch.T, POD, t, t0 - 5, dull=1.0))),
                  (WALK, MOVE(lean=0.15, head=0.3)), (ARRIVE, AT(P_stand))]),
            Char(HN, GRN, 1, h_path,
                 [(0, AT(P_stand, ph=1)), (GO, MOVE(sprint=0.4)), (TRIP, COLLAPSE(1)), (HELP1 - 0.3, GETUP(1)), (HELP1 + 0.2, MOVE(lean=0.1)),
                  (Y1, CUSTOM(lambda t, t0, ch: P_fire_sit(ch.T, ch.s(t), -1, t, 0.0))), (ARRIVE + 0.3, VICTORY(-1))]),
            Char(TW, BLU, 2, t_path,
                 [(0, AT(P_stand, ph=2)), (GO, MOVE(sprint=0.4)), (HELP0, CUSTOM(lambda t, t0, ch: P_kneel(ch.T, ch.s(t), 1, 0.3))),
                  (HELP1 - 0.2, AT(P_stand)), (HELP1 + 0.2, MOVE(lean=0.1)),
                  (Y1, CUSTOM(lambda t, t0, ch: P_fire_sit(ch.T, ch.s(t), 1, t, 1.7))), (ARRIVE - 0.3, CUSTOM(self.wave))]),
        ]
        r = random.Random(3)
        self.crowd = [(r.uniform(-6, 24) * G, r.uniform(0.85, 1.15), r.random(), r.random()) for _ in range(46)]

    def shove(self, t, t0, ch):
        x = ch.s(t) * G
        k = math.sin(math.pi * prog(t, t0, t0 + 0.5))
        return make_skel((x, -64), 0.35, 1, (lerp(0.6, 1.55, k), lerp(1.0, 1.6, k)), (lerp(0.2, 1.4, k), lerp(0.6, 1.5, k)),
                         legs=((x + 22, 0), (x - 20, 0)), head_tilt=-0.1)

    def wave(self, t, t0, ch):
        x = ch.s(t) * G
        return make_skel((x, -70), 0.0, -1, (2.5, 2.7 + 0.5 * math.sin(t * 10)), (0.15, 0.3), legs=((x - 10, 0), (x + 9, 0)), head_tilt=-0.1)

    # ---------------------------------------------------------------- look
    def dawn(self, t):
        return 0.0

    def sat(self, t):
        # Ego's lonely years lose their colour; the reunion brings it back
        if Y1 <= t < WALK:
            k = 0.35 if t < Y10 else 0.7
            return 1.25 - k * prog(t, Y1 if t < Y10 else Y10, (Y1 if t < Y10 else Y10) + 0.6)
        return lerp(0.55, 1.35, prog(t, ARRIVE - 0.5, ARRIVE + 1.0)) if t >= WALK else 1.25

    def cam_target(self, t):
        if t < GO + 0.5:
            return self.follow([E, HN, TW], t, zoom=1.9)
        if t < TRIP + 0.6:
            return self.follow([E, HN], t, zoom=2.1)
        if t < HELP1 + 0.4:
            return self.follow([HN, TW, E], t, weights=[2, 2, 1], maxsc=1.8)
        if t < Y1:
            return (POD * G - 60, -170, 1.75)
        if t < 15.6:
            return (POD * G, -150, 2.0)
        if t < Y10:
            return (FIRE * G, -110, 1.9)
        if t < WALK:
            return (POD * G + 20, -120, 2.15)
        if t < ARRIVE - 0.8:
            return self.follow([E], t, zoom=1.85, dy=-50)
        return self.follow([E, HN, TW], t, zoom=1.75, dy=-50)

    def world_mid(self, ctx, t, cam):
        cx, cy, sc = cam
        if t < Y1:
            bleachers(ctx, cx, sc, y=-30)
            for (px, ps, ph, c) in self.crowd:
                if abs(px - cx) > W / sc / 2 + 60:
                    continue
                cheer = abs(math.sin(t * 9 + ph * 7)) * 6 if WIN < t < Y1 else 0
                col = mix((0.22, 0.12, 0.22), (0.4, 0.25, 0.35), c)
                ctx.arc(px, -30 - 62 * ps - cheer, 13 * ps, 0, 6.3); ctx.set_source_rgb(*col); ctx.fill()
                rrect(ctx, px - 14 * ps, -30 - 48 * ps - cheer, 28 * ps, 50 * ps, 8); ctx.fill()
            finish_gate(ctx, FIN * G, 'FINISH')
        # podium
        px = POD * G
        dust = prog(t, Y1, Y10 + 2)
        rrect(ctx, px - 60, -42, 120, 42, 4); ctx.set_source_rgb(*mix((0.95, 0.78, 0.25), (0.35, 0.32, 0.3), dust)); ctx.fill()
        text(ctx, '1', px, -21, 30, mix((0.4, 0.25, 0.05), (0.2, 0.2, 0.2), dust))
        if t > Y1:
            # spider web on the forgotten podium
            a = prog(t, Y10, Y10 + 1)
            ctx.move_to(px + 60, -42)
            for k in range(5):
                ang = math.pi / 2 + k * math.pi / 8
                ctx.move_to(px + 60, -42); ctx.line_to(px + 60 + math.cos(ang) * 30, -42 + math.sin(ang) * 30)
            ctx.set_source_rgba(0.9, 0.9, 0.95, 0.5 * a); ctx.set_line_width(1.5); ctx.stroke()
        # campfire
        fx = FIRE * G
        if t > Y1 - 0.1:
            for k in range(3):
                rg = cairo.RadialGradient(fx, -30, 5, fx, -30, 260)
                rg.add_color_stop_rgba(0, 1, 0.6, 0.2, 0.22); rg.add_color_stop_rgba(1, 1, 0.5, 0.2, 0)
                ctx.set_source(rg); ctx.arc(fx, -30, 260, 0, 6.3); ctx.fill()
            for a in (-0.3, 0.3):
                ctx.save(); ctx.translate(fx, -6); ctx.rotate(a)
                rrect(ctx, -34, -6, 68, 12, 6); ctx.set_source_rgb(0.4, 0.24, 0.12); ctx.fill(); ctx.restore()
            for k in range(5):
                h = 40 + 18 * math.sin(t * 9 + k * 1.7)
                w = 16 - k * 2
                ctx.move_to(fx - w + k * 3 - 6, -8); ctx.curve_to(fx - w, -8 - h * 0.6, fx + 4 * math.sin(t * 7 + k), -8 - h, fx + 2 * math.sin(t * 7 + k), -8 - h)
                ctx.curve_to(fx + w, -8 - h * 0.5, fx + w, -8, fx - w + k * 3 + 6, -8)
                ctx.set_source_rgba(1, 0.45 + 0.1 * k, 0.1 + 0.05 * k, 0.85); ctx.fill()
            for k in range(6):
                p = ((t * 0.7) + k / 6) % 1
                ctx.arc(fx + 20 * math.sin(k * 2.3 + t * 2), -50 - p * 160, 2.5 * (1 - p), 0, 6.3); ctx.set_source_rgba(1, 0.7, 0.3, 1 - p); ctx.fill()

    def char_fx(self, ctx, t, ch, sk):
        if ch.name != E or t < WIN + 0.8:
            return
        dull = prog(t, Y1, Y1 + 0.5) * 0.5 + prog(t, Y10, Y10 + 0.5) * 0.5
        if t < ARRIVE + 0.4:
            hx, hy = sk['hA']
        else:
            # he lets go of the trophy: it falls and stays on the ground
            u = prog(t, ARRIVE + 0.4, ARRIVE + 0.8)
            hx, hy = (FIRE - 4.6) * G + 36, lerp(-60, -6, u ** 2)
        col = mix((1, 0.82, 0.25), (0.45, 0.42, 0.38), dull)
        ctx.save(); ctx.translate(hx, hy - 4)
        rot = 0.0 if t < ARRIVE + 0.4 else 1.4 * prog(t, ARRIVE + 0.4, ARRIVE + 0.8)
        ctx.rotate(rot)
        ctx.move_to(-20, -46); ctx.line_to(20, -46); ctx.curve_to(20, -20, 8, -12, 4, -10); ctx.line_to(4, 0); ctx.line_to(12, 6); ctx.line_to(-12, 6)
        ctx.line_to(-4, 0); ctx.line_to(-4, -10); ctx.curve_to(-8, -12, -20, -20, -20, -46); ctx.close_path()
        ctx.set_source_rgb(*col); ctx.fill_preserve(); ctx.set_source_rgb(0.3, 0.2, 0.05); ctx.set_line_width(2.5); ctx.stroke()
        for sgn in (-1, 1):
            ctx.arc(sgn * 22, -36, 9, 0, 6.3); ctx.set_source_rgb(*col); ctx.set_line_width(4); ctx.stroke()
        if t > Y10:
            ctx.move_to(-6, -44); ctx.line_to(2, -32); ctx.line_to(-3, -24); ctx.line_to(4, -14)
            ctx.set_source_rgb(0.15, 0.12, 0.1); ctx.set_line_width(2.5); ctx.stroke()
        if t < Y1:
            for k in range(3):
                p = ((t * 0.9) + k / 3) % 1
                from finale import sparkle
                sparkle(ctx, -30 + k * 30, -60 - p * 40, 9 * math.sin(math.pi * p))
        ctx.restore()

    def style(self, t, ch):
        if ch.name == E and Y1 < t < ARRIVE - 0.5:
            g = prog(t, Y1, Y1 + 0.6) * 0.4 + prog(t, Y10, Y10 + 0.6) * 0.35
            return gray(ch.col, g), 1 - g, 1.0
        return ch.col, 1.0, 1.0

    def tag_alpha(self, t, ch):
        return prog(t, 0.8, 1.2)

    def shakes(self):
        return [(TRIP + 0.55, 8, 0.3), (WIN + 0.8, 7, 0.3), (Y1, 6, 0.25), (Y10, 6, 0.25), (ARRIVE + 0.8, 6, 0.3)]

    def flashes(self):
        return [(WIN + 0.8, 0.35), (Y1 - 0.05, 0.5), (Y10 - 0.05, 0.5)]

    def mood_map(self):
        return {
            E: [(0, 'smug'), (GO, 'focus'), (TRIP - 0.3, 'smug'), (TRIP + 0.5, 'strain'), (WIN, 'laugh'), (Y1, 'smug'), (Y1 + 1.4, 'tired'),
                (Y10, 'sad'), (WALK - 0.4, 'worried'), (ARRIVE, 'hopeful'), (ARRIVE + 0.9, 'grin')],
            HN: [(0, 'smile'), (GO, 'focus'), (TRIP, 'shock'), (TRIP + 0.6, 'cry'), (HELP1 - 0.3, 'hopeful'), (HELP1 + 0.4, 'smile'),
                 (Y1, 'laugh'), (ARRIVE - 0.8, 'shock'), (ARRIVE, 'grin')],
            TW: [(0, 'smile'), (GO, 'focus'), (TRIP + 0.1, 'worried'), (HELP0, 'smile'), (Y1, 'laugh'), (ARRIVE - 0.8, 'hopeful'), (ARRIVE, 'grin')],
        }

    def time_card(self, ctx, t, t0, s):
        if not (t0 - 0.15 < t < t0 + 1.5):
            return
        a = prog(t, t0 - 0.15, t0) * (1 - prog(t, t0 + 1.2, t0 + 1.5))
        ctx.rectangle(0, 0, W, H); ctx.set_source_rgba(0, 0, 0, 0.75 * a); ctx.fill()
        text(ctx, s, W / 2, H * 0.42, 110, (1, 1, 1), a, glow=(0.7, 0.8, 1), stroke=8, scale=lerp(1.3, 1, ease_out(prog(t, t0, t0 + 0.3))))

    def overlay(self, ctx, t):
        header(ctx, t, '3 RUNNERS  ·  1 TROPHY', 'WHO REALLY WON?', until=WIN)
        fading_stamp(ctx, t, TRIP + 0.4, TRIP + 2.0, 'EGO CHEATED', W / 2, 330, 60, (1, 0.25, 0.3), sub='pushed honesty down')
        caption(ctx, t, TRIP + 2.1, WIN - 0.1, 'TEAMWORK STOPPED', 330, 66, BLU, glow=BLU)
        caption(ctx, t, WIN + 0.8, Y1 - 0.4, 'EGO WINS.', 330, 112, RED, glow=RED)
        caption(ctx, t, WIN + 1.4, Y1 - 0.4, 'the crowd went wild.', 440, 54, font=FONT_B)
        self.time_card(ctx, t, Y1, '1 YEAR LATER')
        caption(ctx, t, Y1 + 1.5, 15.6, 'the crowd left.', 330, 70, (0.85, 0.85, 0.9), font=FONT_B)
        caption(ctx, t, 15.9, Y10 - 0.3, 'they built something.', 330, 70, (1, 0.8, 0.5), font=FONT_B)
        self.time_card(ctx, t, Y10, '10 YEARS LATER')
        caption(ctx, t, Y10 + 1.5, WALK - 0.1, 'a trophy. and no one to show it to.', 330, 46, (0.85, 0.85, 0.9), font=FONT_B)
        caption(ctx, t, ARRIVE + 0.4, END - 0.2, 'WINNING ALONE', 330, 96, (1, 1, 1), glow=(1, 0.6, 0.4))
        caption(ctx, t, ARRIVE + 1.0, END - 0.2, 'is still losing.', 440, 64, (1, 0.8, 0.5), font=FONT_B)
        end_card(ctx, t, END, ['WHO REALLY', 'WON?'], None, 'trophy or friends?', title_col=(1, 0.85, 0.5),
                 cast=[(HN, GRN, 'clap'), (E, RED, 'hi5', 1), (TW, BLU, 'hi5', -1)])

    def step_sfx(self, ch, t):
        return ('step_run',) if t < Y1 else ('step_gravel',)

    def audio(self, m):
        m.add('amb_crowd', 0.5, 0.45, length=Y1 - 0.5, fin=1, fout=0.4)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7); m.add('whistle', GO, 0.6)
        m.add('swoosh', TRIP - 0.2, 0.6); m.add('hit', TRIP + 0.05, 0.8); m.add('tumble', TRIP + 0.1, 0.8); m.add('thud', TRIP + 0.55, 0.8)
        m.add('gasp', TRIP + 0.3, 0.5); m.add('boo', TRIP + 0.8, 0.35)
        m.add('grab', HELP0 + 0.2, 0.5); m.add('aww', HELP1, 0.4)
        m.add('boxbell', WIN, 0.7); m.add('cheer', WIN + 0.2, 0.6); m.add('applause', WIN + 0.3, 0.6); m.add('confetti', WIN + 0.8, 0.6)
        m.add('sparkle', WIN + 0.9, 0.6)
        m.add('glitch', Y1 - 0.1, 0.4); m.add('swoosh', Y1, 0.6); m.add('clock', Y1 + 0.2, 0.35, length=1.2)
        m.add('amb_night', Y1, 0.4, length=self.DUR - Y1, loop=True, fin=0.5, fout=1)
        m.add('fire', Y1 + 2.8, 0.45, length=END - Y1 - 2.8, loop=True, fin=0.5, fout=1)
        m.add('cheer2', 16.2, 0.25)
        m.add('glitch', Y10 - 0.1, 0.4); m.add('swoosh', Y10, 0.6); m.add('wind', Y10 + 0.2, 0.4, length=3.0, fin=0.5, fout=0.8)
        m.add('heartbeat', WALK - 0.5, 0.6)
        m.add('riser', WALK + 0.5, 0.35)
        m.add('thud', ARRIVE + 0.8, 0.6); m.add('glass', ARRIVE + 0.8, 0.3)
        m.add('chime', ARRIVE + 0.4, 0.6); m.add('cheer2', ARRIVE + 0.9, 0.45); m.add('sparkle', ARRIVE + 1.0, 0.5)
        m.add('swoosh', END, 0.6)
        for i in range(3):
            m.add('pop', END + 0.7 + i * 0.22, 0.55, rate=1 + i * 0.07)


if __name__ == '__main__':
    main(V, 'out3/04_the_trophy.mp4')
