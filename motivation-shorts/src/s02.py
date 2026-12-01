import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

X, F, M, D = 'EXCUSES', 'FEAR', 'MOTIVATION', 'DISCIPLINE'
GRN, ORA, YEL, CYA = hexrgb('#7CFF6B'), hexrgb('#FF8A3D'), hexrgb('#FFD23F'), hexrgb('#33E1FF')
GO = 2.3
X_TURN, F_FREEZE, M_PUSH, M_FALL = 5.3, 10.2, 14.3, 15.9
CALM0, CALM1 = 21.5, 23.5
D_STOP = 24.2
END = 28.2


def storm(t):
    return clamp(0.25 + 0.75 * prog(t, GO, 12)) * (1 - prog(t, CALM0, CALM1))


def P_pushed(T, s, t):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 68), -0.45, 1, (-1.8 + 0.4 * math.sin(t * 13), 0.4), (2.4 + 0.3 * math.sin(t * 20), 2.8),
                     legs=((x + 20, y), (x - 12 + 10 * math.sin(t * 14), y - 8 * abs(math.sin(t * 14)))))


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'storm'

    def make_cta(self):
        self.cta = CTA('like_snow', END + 2.6, CYA, 'KEEP WALKING.', "tap like if you'd never stop", col2=None, seed=4)

    def setup(self):
        self.T = Terrain([('flat', 400)])
        lean = lambda: 0.45
        self.chars = [
            Char(X, GRN, 3, lambda t: 0 if t < GO else (1.6 * (1 - 0.5 * prog(t, 4.2, X_TURN)) if t < X_TURN else -2.4 * prog(t, X_TURN, X_TURN + 0.4)),
                 [(0, AT(P_stand, ph=0)), (GO, MOVE(lean=0.2)), (X_TURN, MOVE(lean=0.05))], start=9.5),
            Char(F, ORA, 2, lambda t: 0 if t < GO else (1.6 * (1 - prog(t, 8.8, F_FREEZE)) if t < F_FREEZE else 0),
                 [(0, AT(P_stand, ph=1)), (GO, MOVE(lean=0.25)), (F_FREEZE, AT(P_cover))], start=7.2),
            Char(M, YEL, 1, lambda t: 0 if t < GO else (2.1 if t < M_PUSH else (lerp(2.1, -2.4, prog(t, M_PUSH, M_PUSH + 0.5)) if t < M_FALL else 0)),
                 [(0, AT(P_stand, ph=2)), (GO, MOVE(lean=0.3)), (M_PUSH, CUSTOM(lambda t, t0, ch: P_pushed(ch.T, ch.s(t), t))),
                  (M_FALL, SIT(1, sob=True))], start=4.9),
            Char(D, CYA, 0, lambda t: 0 if t < GO else (lerp(1.8, 1.15, storm(t)) * (1 - prog(t, D_STOP - 0.4, D_STOP))),
                 [(0, AT(P_stand, ph=3)), (GO, CUSTOM(lambda t, t0, ch: step_gait(ch.T, ch.s(t), 1, lean=0.5 * storm(t)))),
                  (D_STOP, AT(P_stand)), (D_STOP + 0.35, VICTORY(1, 0.95))], start=2.6),
        ]
        self.fail = {X: X_TURN + 1.6, F: F_FREEZE + 1.0, M: M_FALL + 0.4}
        r = random.Random(4)
        self.pines = [(r.uniform(-20, 400) * G, r.uniform(0.7, 1.4)) for _ in range(90)]

    def dawn(self, t): return ease(prog(t, CALM0, CALM1 + 1.5))
    def snow(self, t): return storm(t)

    def cam_target(self, t):
        if t < 4.5:
            return self.follow([X, F, M, D], t, zoom=2.0)
        if t < 8:
            return self.follow([X, F, M, D], t, maxsc=1.9)
        if t < 12:
            return self.follow([F, M, D], t, maxsc=1.9)
        if t < 18:
            return self.follow([M, D], t, maxsc=1.9)
        return self.follow([D], t, zoom=lerp(1.9, 2.2, prog(t, 18, 24)), dy=-60)

    def world_extra(self, ctx, t, cam):
        cx, cy, sc = cam
        by = 4 * DY - 4
        for (px, ps) in self.pines:
            if abs(px - cx) < 900 / sc + 200:
                X0 = px + 4 * DX
                hgt = 150 * ps
                ctx.move_to(X0, by - hgt); ctx.line_to(X0 - 40 * ps, by); ctx.line_to(X0 + 40 * ps, by); ctx.close_path()
                ctx.set_source_rgba(0.05, 0.07, 0.1, 0.95); ctx.fill()
                ctx.move_to(X0, by - hgt); ctx.line_to(X0 - 16 * ps, by - hgt * 0.6); ctx.line_to(X0 + 16 * ps, by - hgt * 0.6); ctx.close_path()
                ctx.set_source_rgba(0.9, 0.94, 1, 0.7); ctx.fill()

    def style(self, t, ch):
        f = self.fail.get(ch.name)
        if f and t > f:
            g = ease(prog(t, f, f + 0.6))
            a = 1 - 0.3 * g
            if ch.name == X:
                a *= 1 - prog(t, 9, 10)
            return gray(ch.col, 0.85 * g), 1 - 0.8 * g, a
        return ch.col, 1.0, 1.0

    def shakes(self):
        return [(M_FALL, 8, 0.3), (D_STOP + 0.4, 9, 0.4)]

    def flashes(self):
        return [(D_STOP + 0.45, 0.4)]

    def tag_alpha(self, t, ch):
        return prog(t, 0.8, 1.2) * (1 - prog(t, 19, 19.5) * (ch.name != D))

    def mood_map(self):
        return {
            X: [(0, 'annoyed'), (GO, 'annoyed'), (X_TURN, 'smug')],
            F: [(0, 'worried'), (GO, 'worried'), (8.8, 'scared'), (F_FREEZE, 'shock')],
            M: [(0, 'grin'), (GO, 'grin'), (8.0, 'focus'), (M_PUSH, 'shock'), (M_FALL, 'cry')],
            D: [(0, 'focus'), (GO, 'determined'), (D_STOP, 'proud'), (D_STOP + 0.35, 'grin')],
        }

    def overlay(self, ctx, t):
        st = storm(t)
        header(ctx, t, '4 MINDS  ·  1 STORM', 'WHO KEEPS WALKING?',
               counter=('WIND %d km/h  ·  %d°C' % (int(20 + 90 * st), -int(4 + 26 * st)), (0.75, 0.9, 1)), until=D_STOP)
        for (nm, tt, s, sub) in ((X, X_TURN + 0.5, 'WENT HOME', '"it\'s too cold today"'), (F, F_FREEZE + 0.6, 'FROZE', '"what if I fail?"'),
                                 (M, M_FALL + 0.3, 'BLOWN AWAY', 'the hype was gone')):
            if tt < t < tt + 2.6:
                x, y = self.head_screen(t, nm)
                fading_stamp(ctx, t, tt, tt + 2.2, s, clamp(x, 300, 780), clamp(y - 150, 400, 1400), 52, (1, 0.25, 0.3), sub=sub)
        caption(ctx, t, 18.0, 21.0, 'STILL WALKING', 360, 96, CYA, glow=CYA)
        caption(ctx, t, 18.8, 21.0, 'step. by. step.', 460, 56, font=FONT_B)
        if t > D_STOP + 0.4:
            caption(ctx, t, D_STOP + 0.4, END - 0.2, 'DISCIPLINE', 360, 120, CYA, glow=CYA)
            caption(ctx, t, D_STOP + 1.0, END - 0.2, "doesn't wait for", 470, 60, font=FONT_B)
            caption(ctx, t, D_STOP + 1.5, END - 0.2, 'good weather.', 545, 60, col=(1, 0.93, 0.7), font=FONT_B)
        end_card(ctx, t, END, ['WHICH ONE', 'ARE YOU?'], [(X, GRN), (F, ORA), (M, YEL), (D, CYA)], 'be honest in the comments', cast=[(X, GRN, 'shrug'), (F, ORA, 'shiver'), (M, YEL, 'dizzy'), (D, CYA, 'jump')])

    def step_sfx(self, ch, t):
        return ('step_snow',)

    def audio(self, m):
        m.add('wind', 0, 0.35, length=CALM1, loop=True, fin=1.0, fout=2.0)
        m.add('wind', 4, 0.35, length=CALM1 - 4, loop=True, fin=4, fout=2.0, rate=0.9)
        for tg in (6.0, 9.0, 12.5, 14.2, 17.5, 20.0):
            m.add('gust', tg, 0.7, rate=random.Random(int(tg)).uniform(0.9, 1.1))
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7)
        m.add('whistle', GO, 0.5)
        m.add('down', X_TURN + 0.5, 0.5); m.add('hit', X_TURN + 0.5, 0.6); m.add('door_thud', 8.2, 0.35)
        m.add('heartbeat', F_FREEZE, 1.0); m.add('heartbeat', F_FREEZE + 0.9, 0.9); m.add('hit', F_FREEZE + 0.6, 0.6)
        m.add('gust', M_PUSH, 1.0); m.add('swoosh', M_PUSH + 0.2, 0.8); m.add('thump', M_FALL, 0.9); m.add('aww', M_FALL + 0.4, 0.5)
        m.add('hit', M_FALL + 0.3, 0.6)
        m.add('riser', 18.0, 0.4)
        m.add('amb_birds', CALM0, 0.5, length=10, fin=3, fout=2)
        m.add('sparkle', CALM1, 0.6); m.add('chime', CALM1 + 0.3, 0.5)
        m.add('boom', D_STOP + 0.4, 0.9); m.add('sparkle', D_STOP + 0.5, 0.7); m.add('gong', D_STOP + 0.45, 0.4)
        m.add('swoosh', END, 0.6)
        for i in range(4):
            m.add('pop', END + 0.7 + i * 0.22, 0.55, rate=1 + i * 0.07)


if __name__ == '__main__':
    main(V, 'out3/02_who_keeps_walking.mp4')
