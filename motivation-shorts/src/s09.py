import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

LD, QT = 'LOUD', 'QUIET'
ORG, WHT = hexrgb('#FF6A3D'), hexrgb('#CFE3FF')
GO = 2.0
FLAT = 12
NUP = 40
END = 27.4
BUBBLES = [(3.0, "I'M GONNA BE RICH!"), (4.6, 'WATCH ME!'), (6.2, 'NEXT YEAR, FOR SURE!'), (12.8, 'STARTING MONDAY!'),
           (14.4, "I'M BASICALLY THERE"), (16.0, 'TRUST ME!')]
DROP = 21.4


def P_mega(T, s, t, f=1):
    x, y = s * G, T.y(s)
    w = math.sin(t * 8)
    return make_skel((x, y - 70 + 1.5 * abs(w)), -0.12, f, (1.3, 2.3), (2.4 + 0.5 * w, 2.9), legs=((x + 14 * f, y), (x - 14 * f, y)), head_tilt=-0.3)


def P_lookup(T, s, t):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 70), -0.25, 1, (0.2, 0.3), (-0.1, 0.2), legs=((x + 10, y), (x - 10, y)), head_tilt=-0.7)


def P_sit_edge(T, s, t):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 8), -0.05, 1, (-0.5, -0.2), (-0.6, -0.3), legs=((x + 46, y + 2), (x + 38, y + 2)), head_tilt=-0.15)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'night'

    def make_cta(self):
        self.cta = CTA('quiet_sub', END + 2.6, WHT, 'subscribe quietly.', 'let the results talk', col2=None, seed=11)

    def setup(self):
        self.T = Terrain([('flat', FLAT), ('up', NUP), ('flat', 30)])
        self.top_t = GO + (FLAT + NUP - 8) / 2.05
        top_s = FLAT + NUP
        self.chars = [
            Char(LD, ORG, 1, [(0, 5), (40, 5)],
                 [(0, AT(P_stand, ph=1)), (2.6, CUSTOM(lambda t, t0, ch: P_mega(ch.T, ch.s(t), t))),
                  (DROP, CUSTOM(lambda t, t0, ch: P_lookup(ch.T, ch.s(t), t)))]),
            Char(QT, WHT, 0, [(0, 8), (GO, 8), (self.top_t, top_s), (self.top_t + 1.0, top_s + 2.0), (40, top_s + 2.0)],
                 [(0, AT(P_stand, ph=2)), (GO, MOVE(head=0.1)), (self.top_t + 1.05, CUSTOM(lambda t, t0, ch: P_stand(ch.T, ch.s(t), 1, t))),
                  (self.top_t + 1.6, CUSTOM(lambda t, t0, ch: P_sit_edge(ch.T, ch.s(t), t)))]),
        ]
        r = random.Random(8)
        self.crowd = [(r.uniform(-14, 2.5) * G, r.uniform(0.8, 1.15), r.random(), r.random()) for _ in range(40)]

    def dawn(self, t):
        return ease(prog(t, self.top_t - 1.0, self.top_t + 3.0))

    def cam_target(self, t):
        L = self.by[LD]; Q = self.by[QT]
        if t < GO + 0.8:
            return self.follow([LD, QT], t, zoom=2.0, dy=-40)
        if t < 8.0:
            return self.follow([LD], t, zoom=1.7, dy=-70)
        if t < 12.4:
            return self.follow([QT], t, zoom=2.0)
        if t < 17.2:
            return self.follow([LD], t, zoom=1.65, dy=-70)
        if t < DROP - 0.3:
            return self.follow([QT], t, zoom=1.9)
        if t < DROP + 1.6:
            return self.follow([LD], t, zoom=2.1, dy=-60)
        return self.follow([QT], t, zoom=lerp(1.9, 1.5, prog(t, DROP + 1.6, 26)), dy=-80)

    def world_mid(self, ctx, t, cam):
        cx, cy, sc = cam
        bx, by = 0, -30
        bleachers(ctx, cx, sc, y=-30)
        for (px, ps, ph, c) in self.crowd:
            X = 5 * G + px + bx
            if abs(X - cx) > W / sc / 2 + 80:
                continue
            clap = abs(math.sin(t * 9 + ph * 7)) * 5 if any(0 < t - bt < 1.3 for bt, _ in BUBBLES) else 0
            Y = by - clap
            col = mix((0.12, 0.1, 0.2), (0.25, 0.2, 0.35), c)
            ctx.arc(X, Y - 62 * ps, 13 * ps, 0, 6.3); ctx.set_source_rgb(*col); ctx.fill()
            rrect(ctx, X - 14 * ps, Y - 48 * ps, 28 * ps, 50 * ps, 8); ctx.fill()

    def char_fx(self, ctx, t, ch, sk):
        if ch.name != LD or t < 2.6:
            return
        if t < DROP + 0.05:
            hx, hy = sk['hA']
            nx, ny = sk['head']
            ang = math.atan2(hy - ny, hx - nx) * 0 + (-0.25 if True else 0)
            ctx.save(); ctx.translate(hx, hy); ctx.rotate(ang)
            ctx.move_to(-6, -7); ctx.line_to(34, -20); ctx.line_to(34, 20); ctx.line_to(-6, 7); ctx.close_path()
            ctx.set_source_rgba(1, 0.85, 0.6, 1); ctx.fill_preserve(); ctx.set_source_rgba(0.4, 0.2, 0.1, 1); ctx.set_line_width(2); ctx.stroke()
            ctx.restore()
            if any(0 < t - bt < 0.5 for bt, _ in BUBBLES):
                for k in range(3):
                    r = 20 + k * 18 + ((t * 80) % 18)
                    ctx.arc(hx + 34, hy - 8, r, -0.6, 0.6); ctx.set_source_rgba(1, 0.8, 0.5, 0.5 - k * 0.15); ctx.set_line_width(3); ctx.stroke()
        else:
            u = prog(t, DROP, DROP + 0.45)
            x0 = ch.s(t) * G + 40
            y = lerp(-110, -6, u ** 2)
            ctx.save(); ctx.translate(x0 + 20 * u, y); ctx.rotate(2.5 * u)
            ctx.move_to(-6, -7); ctx.line_to(34, -20); ctx.line_to(34, 20); ctx.line_to(-6, 7); ctx.close_path()
            ctx.set_source_rgba(1, 0.85, 0.6, 1); ctx.fill(); ctx.restore()

    def tag_alpha(self, t, ch):
        return prog(t, 0.8, 1.2)

    def shakes(self):
        return [(DROP + 0.45, 6, 0.3)]

    def bubble(self, ctx, t, t0, t1, name, s, col=(0.25, 0.08, 0.05)):
        if not (t0 < t < t1 + 0.2):
            return
        a = prog(t, t0, t0 + 0.12) * (1 - prog(t, t1, t1 + 0.2))
        x, y = self.head_screen(t, name)
        x, y = clamp(x + 60, 260, 820), y - 160
        sz = 40
        w = text_width(ctx, s, sz, FONT) + 60
        sc = lerp(1.3, 1, ease_out(prog(t, t0, t0 + 0.2)))
        ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
        rrect(ctx, -w / 2, -44, w, 88, 40); ctx.set_source_rgba(1, 1, 1, 0.96 * a); ctx.fill()
        ctx.move_to(-40, 42); ctx.line_to(-70, 84); ctx.line_to(-10, 42); ctx.close_path(); ctx.fill()
        text(ctx, s, 0, 0, sz, col, a)
        ctx.restore()

    def mood_map(self):
        return {
            LD: [(0, 'smug'), (2.6, 'shout'), (DROP, 'shock'), (DROP + 1.0, 'sad')],
            QT: [(0, 'focus'), (GO, 'determined')],
        }

    def overlay(self, ctx, t):
        header(ctx, t, 'SAME GOAL  ·  2 STYLES', 'LOUD vs QUIET', until=self.top_t)
        for bt, s in BUBBLES:
            self.bubble(ctx, t, bt, bt + 1.3, LD, s)
        caption(ctx, t, 3.2, 7.6, 'LOUD GOT ALL THE ATTENTION', 250, 52, ORG, glow=ORG)
        caption(ctx, t, 8.3, 12.2, 'QUIET SAID NOTHING.', 250, 66, WHT, glow=WHT)
        caption(ctx, t, 9.4, 12.2, 'just worked.', 340, 54, font=FONT_B)
        caption(ctx, t, 13.0, 17.0, 'DAY 200: STILL TALKING', 250, 58, ORG, glow=ORG)
        caption(ctx, t, 17.4, DROP - 0.4, 'DAY 300: ALMOST THERE', 250, 58, WHT, glow=WHT)
        self.bubble(ctx, t, DROP + 0.4, DROP + 1.5, LD, '...wait. WHAT?', col=(0.1, 0.1, 0.3))
        if t > self.top_t + 1.6:
            caption(ctx, t, self.top_t + 1.6, END - 0.2, 'MOVE IN SILENCE.', 300, 92, WHT, glow=(0.6, 0.8, 1))
            caption(ctx, t, self.top_t + 2.4, END - 0.2, 'let success make the noise.', 400, 54, (1, 0.9, 0.7), font=FONT_B)
        end_card(ctx, t, END, ['TALK LESS.', 'DO MORE.'], [(LD, ORG), ('or', (0.8, 0.8, 0.85)), (QT, WHT)], 'which one are you?', cast=[(LD, ORG, 'shout'), (QT, WHT, 'shh')])

    def step_sfx(self, ch, t):
        return ('step_stone_a', 'step_stone_b')

    def audio(self, m):
        m.add('amb_night', 0, 0.35, length=self.DUR, loop=True, fin=1, fout=1)
        m.add('amb_crowd', 2.5, 0.4, length=5.6, fin=0.5, fout=0.8)
        m.add('amb_crowd', 12.6, 0.4, length=4.8, fin=0.5, fout=0.8)
        m.add('swoosh', 0.2, 0.6); m.add('hit', 0.35, 0.7)
        for bt, s in BUBBLES:
            m.add('megaphone', bt - 0.05, 0.18, rate=random.Random(int(bt * 10)).uniform(0.9, 1.15))
            m.add('pop', bt, 0.7)
            m.add('applause', bt + 0.5, 0.35, length=1.6, fout=0.6)
        m.add('boo', 16.2, 0.2)
        m.add('clock', 8.2, 0.4, length=4.0, fin=0.3, fout=0.5)
        m.add('clock', 17.3, 0.35, length=3.8, fin=0.3, fout=0.5, rate=1.2)
        m.add('glitch', DROP, 0.4); m.add('scratch', DROP + 0.05, 0.7); m.add('thud', DROP + 0.45, 0.6); m.add('gasp', DROP + 0.5, 0.5)
        m.add('amb_birds', self.top_t - 0.5, 0.55, length=self.DUR - self.top_t + 0.5, fin=2, fout=1)
        m.add('sparkle', self.top_t + 1.1, 0.6); m.add('chime', self.top_t + 1.7, 0.5)
        m.add('boom', self.top_t + 1.6, 0.6)
        m.add('swoosh', END, 0.6); m.add('hit', END + 0.1, 0.5); m.add('hit', END + 0.35, 0.5)
        for i in range(3):
            m.add('pop', END + 0.7 + i * 0.22, 0.5, rate=1 + i * 0.06)


if __name__ == '__main__':
    main(V, 'out3/09_move_in_silence.mp4')
