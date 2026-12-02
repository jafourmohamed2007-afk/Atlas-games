import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

M, E, O, D = 'MOTIVATION', 'EGO', 'OBSESSION', 'DISCIPLINE'
YEL, RED, PUR, CYA = hexrgb('#FFD23F'), hexrgb('#FF3B4E'), hexrgb('#B85CFF'), hexrgb('#33E1FF')
GO = 2.4
M_STOP, E_FLEX, E_SLIP, O_FALL = 7.6, 11.8, 12.6, 18.6
END = 28.0


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'night'
    hook = 'ONLY 1 MAKES IT. WHICH ONE?'

    def make_cta(self):
        self.cta = CTA('sub_press', END + 2.6, CYA, 'CHOOSE DISCIPLINE.', 'subscribe for daily motivation', col2=None, seed=3)

    def setup(self):
        self.T = Terrain([('flat', 8), ('up', 45), ('flat', 30)])
        sp = lambda f: f
        self.chars = [
            Char(M, YEL, 3, lambda t: 0 if t < GO else (3.2 if t < 6.6 else 3.2 * (1 - prog(t, 6.6, M_STOP)) ** 1.5),
                 [(0, AT(P_stand, ph=0)), (GO, MOVE()), (6.6, MOVE(lean=0.2)), (M_STOP + 0.1, SIT(-1, sob=True))]),
            Char(E, RED, 2, lambda t: 0 if t < GO else (2.9 if t < 11.0 else (4.2 if t < E_FLEX else 0)),
                 [(0, AT(P_stand, ph=1)), (GO, MOVE()), (11.0, MOVE(sprint=1)), (E_FLEX, AT(P_flex, facing=-1)),
                  (E_SLIP, TUMBLE(7, 0.75, -1))]),
            Char(O, PUR, 1, lambda t: 0 if t < GO else (lerp(2.6, 3.15, prog(t, GO, 17.8)) if t < 17.8 else 3.15 * (1 - prog(t, 17.8, O_FALL)) ** 2),
                 [(0, AT(P_stand, ph=2)), (GO, MOVE(sprint=0.5)), (17.8, MOVE(sprint=0.2, lean=0.35)), (O_FALL, COLLAPSE(1))]),
            Char(D, CYA, 0, lambda t: 0 if t < GO else (2.2 if t < 25.1 else 2.2 * (1 - prog(t, 25.1, 25.6))),
                 [(0, AT(P_stand, ph=3)), (GO, MOVE()), (25.7, VICTORY(1))]),
        ]
        for c in self.chars:
            c.start = 1.0 + c.row * 2.3
        self.fail = {M: M_STOP + 0.4, E: E_SLIP + 0.8, O: O_FALL + 0.9}


    def day(self, t):
        p = clamp((t - GO) / (25.1 - GO))
        return 1 + int(364 * p ** 1.4)

    def dawn(self, t): return ease(prog(t, 21.5, 26.0))
    def rain(self, t): return prog(t, 6.5, 7.0) * (1 - prog(t, 20.5, 22))

    def cam_target(self, t):
        if t < GO + 1:
            return self.follow([M, E, O, D], t, zoom=2.1)
        if t < 9.5:
            return self.follow([M, E, O, D], t, maxsc=2.0)
        if t < 15:
            return self.follow([E, O, D], t, maxsc=2.0) if t < 11 else self.follow([E, D], t, maxsc=2.0)
        if t < 22.5:
            return self.follow([O, D], t, maxsc=2.0)
        return self.follow([D], t, zoom=lerp(1.9, 2.2, prog(t, 22.5, 26)))

    def style(self, t, ch):
        f = self.fail.get(ch.name)
        if f and t > f:
            g = ease(prog(t, f, f + 0.6))
            return gray(ch.col, 0.85 * g), 1 - 0.8 * g, 1 - 0.3 * g
        return ch.col, 1.0, 1.0

    def char_fx(self, ctx, t, ch, sk):
        if ch.name == O and t < O_FALL + 0.8:
            inten = (0.3 + 0.9 * prog(t, GO, 17.8)) * (1 - prog(t, O_FALL, O_FALL + 0.8))
            if t > 17.8:
                inten *= 0.5 + 0.5 * abs(math.sin(t * 23))
            pul = 0.7 + 0.3 * math.sin(t * 13)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for lw, a in ((70, 0.05), (40, 0.09)):
                ctx.move_to(*sk['hip']); ctx.line_to(*sk['neck']); ctx.line_to(*sk['head'])
                ctx.set_source_rgba(1, 0.5, 0.35, a * inten * pul); ctx.set_line_width(lw); ctx.stroke()
            rr = random.Random(int(t * 24))
            for _ in range(int(12 * inten)):
                bx, by = sk[rr.choice(['neck', 'head', 'hA', 'hB'])]
                ctx.move_to(bx + rr.uniform(-12, 12), by); ctx.rel_line_to(rr.uniform(-5, 5), -rr.uniform(12, 40))
                ctx.set_source_rgba(1, 0.6, 0.3, 0.7 * inten); ctx.set_line_width(3); ctx.stroke()
        if ch.name == E and E_FLEX + 0.2 < t < E_SLIP:
            # camera flashes around ego
            for k in range(3):
                tf = E_FLEX + 0.25 + k * 0.17
                if 0 <= t - tf < 0.12:
                    hx, hy = sk['head']
                    rg = cairo.RadialGradient(hx, hy, 0, hx, hy, 160)
                    rg.add_color_stop_rgba(0, 1, 1, 1, 0.8); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
                    ctx.set_source(rg); ctx.arc(hx, hy, 160, 0, 6.3); ctx.fill()

    def shakes(self):
        return [(E_SLIP + 0.75, 12, 0.4), (O_FALL + 0.85, 9, 0.4), (25.75, 10, 0.4)]

    def flashes(self):
        return [(6.5, 0.5), (14.8, 0.35), (25.8, 0.45)]

    def tag_alpha(self, t, ch):
        return prog(t, 0.8, 1.2) * (1 - prog(t, 22.5, 23.0) * (ch.name != D))

    def mood_map(self):
        return {
            M: [(0, 'smile'), (GO, 'hopeful'), (6.5, 'worried'), (M_STOP, 'cry')],
            E: [(0, 'smug'), (GO, 'smug'), (11.0, 'shout'), (E_FLEX, 'smug'), (E_SLIP, 'shock'), (E_SLIP + 0.75, 'ko')],
            O: [(0, 'angry'), (GO, 'angry'), (14.8, 'strain'), (17.8, 'tired'), (O_FALL, 'ko')],
            D: [(0, 'focus'), (GO, None), (6.5, 'determined'), (25.7, 'grin')],
        }

    def overlay(self, ctx, t):
        header(ctx, t, '4 MINDS  ·  365 DAYS  ·  1 STAIRCASE', 'WHO REACHES THE TOP?',
               counter=('DAY %d' % (self.day(t) if t > GO else 1), (1, 0.9, 0.55)), until=25.6)
        if GO - 0.3 < t < GO + 0.6:
            p = prog(t, GO - 0.3, GO + 0.6)
            text(ctx, 'GO!', W / 2, 820, 240, (1, 1, 1), (1 - p) ** 0.6, glow=(0.3, 1, 0.6), scale=lerp(0.6, 1.6, p), stroke=10)
        for (nm, tt, s, sub) in ((M, M_STOP + 0.4, 'QUIT · DAY %d' % self.day(M_STOP + 0.4), 'it rained. the feeling faded.'),
                                 (E, E_SLIP + 0.8, 'FELL · DAY %d' % self.day(E_SLIP + 0.8), 'needed an audience'),
                                 (O, O_FALL + 0.9, 'BURNED OUT · DAY %d' % self.day(O_FALL + 0.9), 'no rest. no balance.')):
            if tt < t < tt + 2.6:
                x, y = self.head_screen(t, nm)
                fading_stamp(ctx, t, tt, tt + 2.2, s, clamp(x, 300, 780), clamp(y - 150, 380, 1500), 46, (1, 0.25, 0.3), sub=sub)
        if t > 25.8:
            ef = 1 - prog(t, END - 0.2, END + 0.2)
            ctx.push_group()
            stamp(ctx, 'DAY 365', W / 2, 330, 92, (1, 0.85, 0.35), t - 25.8, rot=-0.04)
            ctx.pop_group_to_source(); ctx.paint_with_alpha(ef)
            caption(ctx, t, 26.1, END - 0.2, 'DISCIPLINE', 480, 116, CYA, glow=CYA)
            caption(ctx, t, 26.8, END - 0.2, 'just kept showing up.', 590, 58, font=FONT_B)
        end_card(ctx, t, END, ['WHICH ONE', 'ARE YOU?'], [(M, YEL), (E, RED), (O, PUR), (D, CYA)], 'tell me in the comments', cast=[(M, YEL, 'cry'), (E, RED, 'ko'), (O, PUR, 'sleep'), (D, CYA, 'flag')])

    def step_sfx(self, ch, t):
        if self.T.y(ch.s(t)) == 0 or t > 25.1:
            return ('step_gravel',)
        return ('step_stone_a', 'step_stone_b')

    def audio(self, m):
        m.add('amb_night', 0, 0.5, length=7.0, loop=True, fin=0.5, fout=1.0)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7)
        for i in range(4):
            m.add('pop', 0.85 + i * 0.12, 0.5, rate=1 + i * 0.08)
        m.add('drumroll', 0.9, 0.35, length=1.5, fout=0.3)
        m.add('boxbell', GO, 0.7)
        m.add('rain', 6.4, 0.45, length=15.5, loop=True, fin=0.6, fout=1.5)
        m.add('thunder', 6.45, 0.9); m.add('lightning', 6.5, 0.5)
        m.add('down', 7.7, 0.5); m.add('aww', 8.0, 0.5)
        m.add('hit', M_STOP + 0.4, 0.6)
        m.add('dash', 11.0, 0.6)
        for k in range(3):
            m.add('shutter', E_FLEX + 0.25 + k * 0.17, 0.8, rate=1 + 0.05 * k)
        m.add('gasp', E_SLIP, 0.6); m.add('tumble', E_SLIP, 1.0); m.add('thump', E_SLIP + 0.72, 0.9)
        m.add('boom', E_SLIP + 0.75, 0.6); m.add('trombone', E_SLIP + 1.0, 0.35)
        m.add('thunder', 14.8, 0.6)
        m.add('fire_ignite', 15.0, 0.6)
        m.add('heartbeat', 17.3, 1.0); m.add('heartbeat', 18.0, 0.9)
        m.add('fire', O_FALL, 0.8); m.add('thud', O_FALL + 0.85, 0.9); m.add('hit', O_FALL + 0.9, 0.6)
        m.add('amb_birds', 21.5, 0.55, length=10, fin=2.5, fout=1.5)
        m.add('riser', 21.8, 0.5)
        m.add('boom', 25.75, 0.9); m.add('applause', 25.8, 0.55); m.add('confetti', 25.8, 0.6); m.add('sparkle', 26.1, 0.6)
        m.add('swoosh', END, 0.6)
        for i in range(4):
            m.add('pop', END + 0.7 + i * 0.22, 0.55, rate=1 + i * 0.07)


if __name__ == '__main__':
    main(V, 'out3/01_who_reaches_the_top.mp4')
