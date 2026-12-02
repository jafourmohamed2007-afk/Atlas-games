import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

A20, A35, A60 = 'AGE 20', 'AGE 35', 'AGE 60'
GRY, BLU, GLD = hexrgb('#A8B3CF'), hexrgb('#6FA8FF'), hexrgb('#FFC34D')
FLAT, NUP = 10, 24
OLD_GO = 3.6
REST0, REST1 = 14.2, 15.8
V_OLD = 1.42
END = 30.2


def old_gait(T, s, t, f=1):
    sk = step_gait(T, s, f, lean=0.28, head=0.2)
    return sk


def P_old_rest(T, s, t):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 60 + 1.5 * math.sin(t * 4)), 0.55, 1, (0.9, 0.6), (0.4, 0.3), legs=((x + 14, y), (x - 10, y)), head_tilt=0.3)


def P_watch(T, s, t):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 70), 0.05, 1, (0.9, 2.4), (1.2, 2.0), legs=((x + 9, y), (x - 8, y)), head_tilt=0.45)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'dusk'
    hook = 'HE STARTED AT 60. TOO LATE?'

    def make_cta(self):
        self.cta = CTA('cane_sub', END + 2.6, GLD, 'NEVER TOO LATE', 'to hit subscribe', col2=None, seed=12)

    def setup(self):
        self.T = Terrain([('flat', FLAT), ('up', NUP), ('flat', 30)])
        t_st = OLD_GO + (FLAT - 6) / V_OLD
        s_rest = FLAT + (REST0 - t_st) * V_OLD
        self.top_t = REST1 + (FLAT + NUP - s_rest) / V_OLD
        top_s = FLAT + NUP
        old_path = [(0, 6.6), (OLD_GO, 6.6), (REST0, s_rest), (REST1, s_rest), (self.top_t, top_s), (self.top_t + 1.2, top_s + 1.5), (40, top_s + 1.5)]
        self.inspire = self.top_t + 2.4
        self.chars = [
            Char(A60, GLD, 0, old_path,
                 [(0, AT(P_stand, ph=0, lean=0.25)), (OLD_GO, CUSTOM(lambda t, t0, ch: old_gait(ch.T, ch.s(t), t))),
                  (REST0, CUSTOM(lambda t, t0, ch: P_old_rest(ch.T, ch.s(t), t))), (REST1, CUSTOM(lambda t, t0, ch: old_gait(ch.T, ch.s(t), t))),
                  (self.top_t + 1.25, VICTORY(1, 0.85))]),
            Char(A35, BLU, 1, [(0, 4.1), (2.2, 4.1), (7.4, FLAT + 4.2), (40, FLAT + 4.2)],
                 [(0, AT(P_stand, ph=1)), (2.2, MOVE()), (7.4, CUSTOM(lambda t, t0, ch: P_watch(ch.T, ch.s(t), t))),
                  (8.8, SIT(-1))]),
            Char(A20, GRY, 2, [(0, 1.6), (self.inspire + 0.6, 1.6), (self.inspire + 2.6, 7.2), (40, 7.2)],
                 [(0, CUSTOM(lambda t, t0, ch: P_phone(ch.T, ch.s(t), 1, t, sitting=True))), (self.inspire, GETUP(1)),
                  (self.inspire + 0.6, MOVE())]),
        ]

    def dawn(self, t):
        return ease(prog(t, self.top_t - 1.5, self.top_t + 1.5)) * 0.9

    def cam_target(self, t):
        if t < 2.2:
            return self.follow([A20, A35, A60], t, zoom=1.9)
        if t < 7.0:
            return self.follow([A35, A20], t, maxsc=1.9)
        if t < 9.6:
            return self.follow([A35], t, zoom=1.95)
        if t < self.top_t + 1.8:
            return self.follow([A60], t, zoom=2.05 if t < 18 else 1.85)
        if t < self.inspire - 0.3:
            return self.follow([A60], t, zoom=1.7, dy=-60)
        return self.follow([A20], t, zoom=2.0)

    def char_fx(self, ctx, t, ch, sk):
        if ch.name == A60 and t < self.top_t + 1.25:
            hx, hy = sk['hA']
            s = ch.s(t)
            gx = hx + 16
            gy = ch.T.y((gx) / G)
            ctx.move_to(hx, hy - 4); ctx.line_to(gx, gy)
            ctx.set_source_rgba(0.75, 0.55, 0.3, 1); ctx.set_line_width(5); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
            ctx.move_to(hx - 6, hy - 6); ctx.line_to(hx + 4, hy - 8)
            ctx.stroke()
        if ch.name == A20 and t < self.inspire + 0.3:
            hx, hy = sk['hA']
            rg = cairo.RadialGradient(hx, hy, 0, hx, hy, 50)
            rg.add_color_stop_rgba(0, 0.5, 0.75, 1, 0.5); rg.add_color_stop_rgba(1, 0.5, 0.7, 1, 0)
            ctx.set_source(rg); ctx.arc(hx, hy, 50, 0, 6.3); ctx.fill()
            ctx.save(); ctx.translate(hx, hy); ctx.rotate(-0.3)
            rrect(ctx, -6, -10, 12, 20, 2); ctx.set_source_rgba(0.75, 0.88, 1, 0.95); ctx.fill(); ctx.restore()

    def style(self, t, ch):
        if ch.name == A35 and t > 9.0:
            g = ease(prog(t, 9.0, 9.6))
            return gray(ch.col, 0.75 * g), 1 - 0.7 * g, 1 - 0.25 * g
        if ch.name == A20 and t < self.inspire:
            return gray(ch.col, 0.5), 0.4, 0.9
        return ch.col, 1.0, 1.0

    def shakes(self):
        return [(self.top_t + 1.3, 8, 0.35)]

    def flashes(self):
        return [(self.top_t + 1.35, 0.4), (self.inspire + 0.6, 0.25)]

    def bubble(self, ctx, t, t0, t1, name, s):
        if not (t0 < t < t1 + 0.2):
            return
        a = prog(t, t0, t0 + 0.15) * (1 - prog(t, t1, t1 + 0.2))
        x, y = self.head_screen(t, name)
        x, y = clamp(x + 40, 260, 820), y - 140
        w = text_width(ctx, s, 34, FONT_B) + 50
        rrect(ctx, x - w / 2, y - 38, w, 76, 34); ctx.set_source_rgba(1, 1, 1, 0.95 * a); ctx.fill()
        ctx.move_to(x - 30, y + 36); ctx.line_to(x - 50, y + 70); ctx.line_to(x - 5, y + 36); ctx.close_path(); ctx.fill()
        text(ctx, s, x, y, 34, (0.2, 0.12, 0.05), a, font=FONT_B)

    def mood_map(self):
        return {
            A20: [(0, 'smug'), (2.4, 'smug'), (4.6, 'laugh'), (6.8, 'smug'), (self.top_t, 'shock'), (self.inspire, 'hopeful'), (self.inspire + 0.6, 'determined')],
            A35: [(0, 'tired'), (4.6, 'laugh'), (7.6, 'sad'), (self.top_t, 'shock'), (self.top_t + 1.2, 'hopeful')],
            A60: [(0, 'hopeful'), (OLD_GO, 'determined'), (REST0, 'tired'), (REST1, 'determined'), (self.top_t, 'proud'), (self.top_t + 0.5, 'grin')],
        }

    def overlay(self, ctx, t):
        header(ctx, t, '3 AGES  ·  1 STAIRCASE', 'IS IT TOO LATE?', until=self.top_t + 1.0)
        self.bubble(ctx, t, 2.4, 3.8, A20, "I've got time")
        self.bubble(ctx, t, 7.6, 8.9, A35, "it's too late for me")
        caption(ctx, t, OLD_GO, 6.8, 'HE STARTED AT 60.', 300, 84, GLD, glow=GLD)
        caption(ctx, t, 4.6, 6.8, 'everyone laughed.', 400, 54, font=FONT_B)
        fading_stamp(ctx, t, 9.0, 10.6, 'AGE 35: GAVE UP', W / 2, 330, 52, (1, 0.25, 0.3), sub='"too late to start"')
        caption(ctx, t, 10.9, REST0, 'ONE STEP. THEN ANOTHER.', 300, 64, GLD, glow=GLD)
        caption(ctx, t, REST0 + 0.2, REST1, 'he rested...', 300, 60, (1, 1, 1), font=FONT_B)
        caption(ctx, t, REST1 + 0.1, self.top_t - 0.2, '...but never stopped.', 300, 62, GLD, glow=GLD)
        if t > self.top_t + 1.3:
            caption(ctx, t, self.top_t + 1.3, self.inspire - 0.2, 'HE MADE IT.', 300, 104, (1, 0.9, 0.55), glow=(1, 0.7, 0.2))
        caption(ctx, t, self.inspire + 0.1, END - 0.2, 'and someone finally started.', 300, 54, (1, 1, 1), font=FONT_B)
        caption(ctx, t, self.inspire + 0.9, END - 0.2, 'DAY 1.', 400, 100, GRY, glow=(0.7, 0.8, 1))
        end_card(ctx, t, END, ["IT'S NEVER", 'TOO LATE.'], [('start today.', GLD)], 'how old were you when you started?', title_col=GLD, cast=[(A20, GRY, 'jump'), (A35, BLU, 'clap'), (A60, GLD, 'flag')])

    def step_sfx(self, ch, t):
        return ('step_stone_a', 'step_stone_b') if ch.T.y(ch.s(t)) < 0 else ('step_gravel',)

    def build_audio(self, path):
        super().build_audio(path)

    def audio(self, m):
        m.add('amb_night', 0, 0.6, length=self.DUR, loop=True, fin=1, fout=1)
        m.add('wind', 3, 0.35, length=22, loop=True, fin=2, fout=2)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7)
        m.add('notif', 1.4, 0.55); m.add('pop', 2.4, 0.6); m.add('notif', 5.0, 0.4); m.add('notif', 12.0, 0.35); m.add('notif', 19.0, 0.35)
        m.add('hit', OLD_GO, 0.6); m.add('boo', 4.6, 0.3); m.add('trombone', 5.0, 0.2)
        # cane taps on every old step
        old = self.by[A60]
        last = math.floor(old.s(0))
        for i in range(1, int(self.DUR * FPS)):
            t = i / FPS
            k = math.floor(old.s(t))
            if k != last:
                m.add('cane', t + 0.08, 0.9, rate=random.Random(i).uniform(0.9, 1.1))
                last = k
        for tb in (6.5, 11.5, 17.0, 21.0):
            m.add('bones', tb, 0.45)
        m.add('pop', 7.6, 0.6); m.add('clock', 7.4, 0.4, length=1.6, fout=0.4); m.add('hit', 9.0, 0.6); m.add('down', 9.1, 0.4)
        m.add('heartbeat', REST0, 0.7); m.add('heartbeat', REST0 + 0.8, 0.7)
        m.add('clock', 10.5, 0.45, length=REST0 - 10.5, loop=True, fin=0.5, fout=0.5)
        m.add('clock', REST1, 0.35, length=self.top_t - REST1 - 1, loop=True, fin=0.5, fout=0.5)
        m.add('heartbeat', 19.0, 0.6); m.add('bones', 22.5, 0.5); m.add('gust', 17.5, 0.5)
        m.add('riser', self.top_t - 3.2, 0.4)
        m.add('amb_birds', self.top_t - 1.2, 0.5, length=self.DUR - self.top_t + 1.2, fin=1.5, fout=1)
        m.add('boom', self.top_t + 1.3, 0.9); m.add('applause', self.top_t + 1.35, 0.6); m.add('cheer', self.top_t + 1.4, 0.5)
        m.add('confetti', self.top_t + 1.4, 0.6)
        m.add('glass', self.inspire - 0.05, 0.25); m.add('levelup', self.inspire + 0.2, 0.6); m.add('chime', self.inspire + 0.9, 0.5)
        m.add('swoosh', END, 0.6); m.add('hit', END + 0.1, 0.5); m.add('hit', END + 0.35, 0.5); m.add('sparkle', END + 0.7, 0.5)


if __name__ == '__main__':
    main(V, 'out3/10_never_too_late.mp4')
