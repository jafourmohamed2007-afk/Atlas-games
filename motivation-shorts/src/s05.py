import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

O, B = 'OBSESSION', 'BALANCE'
PUR, TEA = hexrgb('#B85CFF'), hexrgb('#4DFFC3')
GO = 2.2
O_STAG, O_FALL = 14.2, 15.3
R1, R1e, R2, R2e, R3, R3e = 7.0, 9.0, 11.8, 14.6, 17.6, 18.6
HELP0, HELP1 = 22.6, 24.0
TOP_T = 27.2
END = 28.2
SUMMIT = 58


def P_drink(T, s, t):
    x, y = s * G, T.y(s)
    tip = 0.4 + 0.2 * math.sin(t * 3)
    return make_skel((x, y - 8), 0.15, 1, (2.3, 3.0 + tip * 0.3), (0.6, 1.4), legs=((x + 50, y), (x + 40, y)), head_tilt=-0.5)


def P_sleep(T, s, t):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 9 + 0.8 * math.sin(t * 2)), -1.5, 1, (-1.4, -1.5), (-1.3, -1.7), legang=((1.45, 1.5), (1.4, 1.55)))


def P_stretch(T, s, t, t0):
    x, y = s * G, T.y(s)
    r = ease(prog(t, t0, t0 + 0.4))
    sw = 0.25 * math.sin((t - t0) * 6)
    return make_skel((x, y - 70), sw * r, 1, (lerp(0.2, 2.9, r), lerp(0.3, 3.0, r)), (lerp(-0.2, 2.9, r), lerp(0.2, 3.0, r)),
                     legs=((x + 16, y), (x - 16, y)))


def P_reach_down(T, s, t):
    x, y = s * G, T.y(s)
    return make_skel((x, y - 55), 0.7, 1, (1.0, 1.2), (0.5, 0.9), legs=((x + 18, y), (x - 18, y)))


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'night'

    def make_cta(self):
        self.cta = CTA('save_nap', END + 2.6, TEA, 'SAVE THIS.', "for the days you're burning out", col2=None, seed=7)

    def setup(self):
        self.T = Terrain([('flat', 6), ('up', 9), ('flat', 4), ('up', 5), ('flat', 4), ('up', 5), ('flat', 4), ('up', 8), ('flat', 40)])
        o_end = 3 + 3.3 * (O_STAG - GO)
        o_path = [(0, 3.2), (GO, 3.2), (O_STAG, o_end), (O_FALL, o_end + 1.6), (HELP1, o_end + 1.6), (TOP_T, SUMMIT + 1.2), (40, SUMMIT + 1.2)]
        self.o_fall_s = o_end + 1.6
        v = 3.0
        s1 = 2 + v * (R1 - GO); s2 = s1 + v * (R2 - R1e); s3 = s2 + v * (R3 - R2e)
        b_path = [(0, 0.6), (GO, 0.6), (R1, s1), (R1e, s1), (R2, s2), (R2e, s2), (R3, s3), (R3e, s3),
                  (HELP0 - 0.3, self.o_fall_s - 1.4), (HELP1, self.o_fall_s - 1.4), (TOP_T, SUMMIT), (40, SUMMIT)]
        self.chars = [
            Char(O, PUR, 1, o_path,
                 [(0, AT(P_stand, ph=1)), (GO, MOVE(sprint=0.6)), (O_STAG, MOVE(sprint=0.1, lean=0.4)), (O_FALL, COLLAPSE(1)),
                  (HELP0 + 0.4, GETUP(1)), (HELP1, MOVE(lean=0.1)), (TOP_T + 0.05, VICTORY(1, 0.8))]),
            Char(B, TEA, 0, b_path,
                 [(0, AT(P_stand, ph=2)), (GO, MOVE()), (R1, CUSTOM(lambda t, t0, ch: P_drink(ch.T, ch.s(t0), t))), (R1e, MOVE()),
                  (R2, CUSTOM(lambda t, t0, ch: P_sleep(ch.T, ch.s(t0), t))), (R2e, MOVE()),
                  (R3, CUSTOM(lambda t, t0, ch: P_stretch(ch.T, ch.s(t0), t, t0))), (R3e, MOVE()),
                  (HELP0 - 0.3, CUSTOM(lambda t, t0, ch: P_reach_down(ch.T, ch.s(t0), t))), (HELP1, MOVE()), (TOP_T + 0.05, VICTORY(1))]),
        ]

    def day_amt(self, t):
        return 0.5 - 0.5 * math.cos(2 * math.pi * (t - 13.0) / 9.0)

    def dawn(self, t):
        d = self.day_amt(t) * 0.85
        return lerp(d, 1.0, ease(prog(t, 23, 26)))

    def cam_target(self, t):
        if t < GO + 0.6:
            return self.follow([O, B], t, zoom=2.1)
        if t < 6.5:
            return self.follow([O, B], t, maxsc=1.9)
        if t < 9.2:
            return self.follow([B], t, zoom=2.0) if t < 8.2 else self.follow([O], t, zoom=1.8)
        if t < 12.0:
            return self.follow([O, B], t, maxsc=1.9)
        if t < 14.0:
            return self.follow([B], t, zoom=2.0)
        if t < 17.4:
            return self.follow([O], t, zoom=2.0)
        if t < 20.5:
            return self.follow([B], t, zoom=1.9)
        return self.follow([O, B], t, maxsc=2.0)

    def char_fx(self, ctx, t, ch, sk):
        if ch.name == O and t < O_FALL + 0.6:
            inten = (0.4 + 0.8 * prog(t, GO, O_STAG)) * (1 - prog(t, O_FALL, O_FALL + 0.6))
            if t > O_STAG:
                inten *= 0.5 + 0.5 * abs(math.sin(t * 25))
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for lw, a in ((70, 0.05), (40, 0.09)):
                ctx.move_to(*sk['hip']); ctx.line_to(*sk['neck']); ctx.line_to(*sk['head'])
                ctx.set_source_rgba(1, 0.5, 0.35, a * inten); ctx.set_line_width(lw); ctx.stroke()
            rr = random.Random(int(t * 24))
            for _ in range(int(10 * inten)):
                bx, by = sk[rr.choice(['neck', 'head', 'hA', 'hB'])]
                ctx.move_to(bx + rr.uniform(-12, 12), by); ctx.rel_line_to(rr.uniform(-5, 5), -rr.uniform(12, 40))
                ctx.set_source_rgba(1, 0.6, 0.3, 0.7 * inten); ctx.set_line_width(3); ctx.stroke()
        if ch.name == B and R1 + 0.2 < t < R1e:
            hx, hy = sk['hA']
            ctx.save(); ctx.translate(hx, hy); ctx.rotate(2.4)
            rrect(ctx, -7, -26, 14, 30, 4); ctx.set_source_rgba(0.5, 0.85, 1, 0.9); ctx.fill(); ctx.restore()
        if ch.name == B and R2 + 0.3 < t < R2e:
            for k in range(3):
                life = (t * 0.6 + k / 3) % 1
                hx, hy = sk['head']
                text(ctx, 'z', hx + 20 + life * 40, hy - 20 - life * 80, 20 + 14 * life, (1, 1, 1), (1 - life) * 0.9, font=FONT_B)
        if ch.name == B and t > TOP_T + 0.05 or ch.name == O and t > TOP_T + 0.05:
            pass

    def style(self, t, ch):
        if ch.name == O and O_FALL + 0.6 < t < HELP0 + 0.6:
            g = ease(prog(t, O_FALL + 0.6, O_FALL + 1.2)) * (1 - ease(prog(t, HELP0 + 0.2, HELP0 + 0.6)))
            return gray(ch.col, 0.8 * g), 1 - 0.75 * g, 1 - 0.25 * g
        return ch.col, 1.0, 1.0

    def shakes(self):
        return [(O_FALL + 0.85, 9, 0.35), (TOP_T + 0.1, 8, 0.35)]

    def flashes(self):
        return [(TOP_T + 0.15, 0.4)]

    def world_front(self, ctx, t, cam):
        fx, fy = (SUMMIT + 3) * G + 1.5 * DX, self.T.h(SUMMIT) + 1.5 * DY
        ctx.move_to(fx, fy); ctx.line_to(fx, fy - 200); ctx.set_source_rgba(0.9, 0.9, 0.95, 1); ctx.set_line_width(5); ctx.stroke()
        wv = math.sin(t * 5) * 6
        ctx.move_to(fx, fy - 200); ctx.curve_to(fx + 40, fy - 190 + wv, fx + 80, fy - 205 - wv, fx + 110, fy - 185)
        ctx.line_to(fx + 110, fy - 140); ctx.curve_to(fx + 80, fy - 160 - wv, fx + 40, fy - 145 + wv, fx, fy - 155); ctx.close_path()
        ctx.set_source_rgba(0.3, 1, 0.75, 1); ctx.fill()
        text(ctx, 'GOAL', fx + 55, fy - 172, 24, (0.05, 0.2, 0.12), 1)

    def mood_map(self):
        return {
            O: [(0, 'angry'), (GO, 'strain'), (R1, 'smug'), (11.0, 'tired'), (O_STAG, 'dizzy'), (O_FALL, 'ko'), (HELP0, 'shock'), (HELP1, 'hopeful'), (HELP1 + 0.8, 'tired'), (TOP_T, 'proud')],
            B: [(0, 'smile'), (GO, 'focus'), (R1, 'smile'), (R2, 'sleep'), (R2e, 'focus'), (R3, 'smile'), (R3e, 'determined'), (HELP0 - 0.4, 'worried'), (HELP0 + 0.4, 'smile'), (TOP_T, 'grin')],
        }

    def overlay(self, ctx, t):
        day = 1 + int(max(0, t - 2.0) / 9.0 * 1.0 + 0.0)
        header(ctx, t, 'SAME MOUNTAIN  ·  2 STRATEGIES', 'OBSESSION vs BALANCE', until=TOP_T)
        if t > 1.0 and t < TOP_T:
            a = prog(t, 1.0, 1.3)
            hrs_o = int(max(0, min(t, O_FALL) - GO) * 5.2)
            sleep_b = 8 * (1 + int(max(0, t - R2e) > 0))
            text(ctx, '%s: %dh awake' % (O, hrs_o), W / 2, 238, 40, PUR if t < O_FALL else (0.6, 0.6, 0.65), a, font=FONT_B, glow=PUR, stroke=5)
            text(ctx, '%s: rests when needed' % B, W / 2, 290, 36, TEA, a, font=FONT_B, glow=TEA, stroke=5)
        fading_stamp(ctx, t, R1, R1 + 1.6, 'BALANCE: WATER BREAK', W / 2, 400, 44, TEA, rot=0.03, sub='"I\'m losing ground..."')
        fading_stamp(ctx, t, R2 + 0.3, R2e - 0.2, 'BALANCE: SLEEPS 8 HOURS', W / 2, 400, 44, TEA, rot=-0.03, sub='obsession keeps going')
        fading_stamp(ctx, t, O_FALL + 0.9, O_FALL + 3.0, 'OBSESSION: BURNED OUT', W / 2, 400, 48, (1, 0.25, 0.3), sub='72 hours with no rest')
        caption(ctx, t, R3e, 21.6, 'BALANCE IS STILL FRESH', 400, 62, TEA, glow=TEA)
        caption(ctx, t, HELP0, HELP1 + 1.3, 'AND HELPED HIM UP', 400, 70, (1, 1, 1), glow=TEA)
        if t > TOP_T:
            caption(ctx, t, TOP_T + 0.1, END - 0.2, 'THEY BOTH MADE IT.', 330, 78, (1, 0.9, 0.55), glow=(1, 0.7, 0.2))
        end_card(ctx, t, END, ['REST IS', 'PART OF', 'THE WORK.'], None, 'when did you last rest?', title_col=TEA, cast=[(O, PUR, 'thumbs'), (B, TEA, 'wave')])

    def audio(self, m):
        # alternate night / morning ambience with the cycle
        for k in range(0, 31):
            pass
        m.add('amb_night', 0, 0.6, length=31, loop=True, fin=1, fout=1)
        m.add('wind', 0, 0.3, length=31, loop=True, fin=1, fout=1)
        m.add('amb_birds', 6.5, 0.45, length=4.0, fin=1.2, fout=1.2)
        m.add('amb_birds', 15.5, 0.45, length=4.0, fin=1.2, fout=1.2)
        m.add('amb_birds', 22.5, 0.6, length=8.5, fin=2, fout=1)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7); m.add('boxbell', GO, 0.6)
        m.add('fire_ignite', GO + 0.2, 0.5)
        m.add('clock', 3.0, 0.3, length=11, loop=True, rate=1.6, fout=0.5)
        m.add('chime', R1, 0.5); m.add('hit', R1, 0.5)
        m.add('snore', R2 + 0.5, 0.6); m.add('snore', R2 + 1.6, 0.55); m.add('hit', R2 + 0.3, 0.5)
        m.add('heartbeat', 12.5, 0.8); m.add('heartbeat', 13.4, 0.9); m.add('heartbeat', 14.2, 1.0)
        m.add('glitch', O_STAG, 0.5); m.add('powerdown', O_STAG + 0.4, 0.7)
        m.add('thud', O_FALL + 0.85, 0.9); m.add('hit', O_FALL + 0.9, 0.6); m.add('aww', O_FALL + 1.1, 0.45)
        m.add('sparkle', R3, 0.5); m.add('bones', R3 + 0.2, 0.6)
        m.add('grab', HELP0 + 0.4, 0.8); m.add('levelup', HELP0 + 0.8, 0.6); m.add('aww', HELP0 + 0.6, 0.4)
        m.add('riser', 24.3, 0.4)
        m.add('boom', TOP_T + 0.1, 0.9); m.add('applause', TOP_T + 0.15, 0.55); m.add('confetti', TOP_T + 0.15, 0.6)
        m.add('swoosh', END, 0.6); m.add('hit', END + 0.1, 0.5); m.add('hit', END + 0.35, 0.5); m.add('boom', END + 0.6, 0.6)


if __name__ == '__main__':
    main(V, 'out3/05_obsession_vs_balance.mp4')
