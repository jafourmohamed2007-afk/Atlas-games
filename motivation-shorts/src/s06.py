import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

PS, PF, CM = 'PERSISTENCE', 'PERFECTIONIST', 'COMPLAINER'
BLU, PNK, ORG = hexrgb('#3DB8FF'), hexrgb('#FF6BD6'), hexrgb('#FFA94D')
GO = 2.3
HURDLES = [19.8, 31.8, 43.8, 55.8, 67.8, 79.8]
FIN = 92
END = 26.0
V_RUN = 6.5


def jump(t, t0, t1, s0, s1, clean=True, h=72):
    u = prog(t, t0, t1)
    x = lerp(s0, s1, u) * G
    if clean or u < 0.45:
        y = -60 - h * math.sin(math.pi * u)
        sk = P_air(x, y, 1, tuck=0.5 * math.sin(math.pi * u), reach=0.25)
        return sk
    return None


def P_fall(t, t0, s0, s_land):
    """tripped: pitch forward, land face down"""
    u = prog(t, t0, t0 + 0.5)
    if u < 1:
        x = lerp(s0, s_land, u) * G
        y = -50 - 40 * math.sin(math.pi * u * 0.7)
        curl = kneel_skel(0, 0, 1, 1.0)
        c = skel_center(curl)
        return skel_xform(curl, c[0], c[1], 2.2 * u, x - c[0], y - c[1] + 10 * u)
    return lie_skel(s_land * G, 0, 1)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'day'

    def make_cta(self):
        self.cta = CTA('third_try', END + 2.6, BLU, 'NEVER QUIT.', 'even if subscribing takes 3 tries', col2=None, seed=8)

    def setup(self):
        self.T = Terrain([('flat', 400)])
        H = HURDLES
        # persistence timeline: (kind, t0) built by hand
        self.ps_events = []
        p = [(0, 0.4), (GO, 0.4)]
        t = GO; s = 3

        def run_to(target):
            nonlocal t, s
            dt = (target - s) / V_RUN
            t += dt; s = target; p.append((t, s))

        def clean(land):
            nonlocal t, s
            self.ps_events.append(('clean', t, s, land))
            t += 0.42; s = land; p.append((t, s))

        def fail(land, lie):
            nonlocal t, s
            self.ps_events.append(('fail', t, s, land, lie))
            t += 0.55; s = land; p.append((t, s))
            t += lie; p.append((t, s))
            self.ps_events.append(('getup', t))
            t += 0.5; p.append((t, s))

        run_to(H[0] - 0.5); fail(H[0] + 2.2, 0.6)
        run_to(H[1] - 0.5); fail(H[1] + 2.2, 1.0)
        run_to(H[2] - 0.5); clean(H[2] + 2.7)
        run_to(H[3] - 0.5); fail(H[3] + 2.2, 1.9)
        run_to(H[4] - 0.5); clean(H[4] + 2.7)
        run_to(H[5] - 0.5); clean(H[5] + 2.7)
        run_to(FIN); self.fin_t = t
        p.append((t + 0.6, FIN + 2.5)); p.append((40, FIN + 2.5))
        self.knock = {}

        track = [(0, AT(P_stand)), (GO, MOVE(gait='run', sprint=0.4))]
        fails = 0
        for ev in self.ps_events:
            if ev[0] == 'clean':
                _, t0, s0, land = ev
                track.append((t0, CUSTOM(lambda t, a, ch, t0=t0, s0=s0, land=land: jump(t, t0, t0 + 0.42, s0, land))))
                track.append((t0 + 0.42, MOVE(gait='run', sprint=0.4)))
            elif ev[0] == 'fail':
                _, t0, s0, land, lie = ev
                fails += 1
                self.knock[(0, len(self.knock))] = t0 + 0.2
                track.append((t0, CUSTOM(lambda t, a, ch, t0=t0, s0=s0, land=land: jump(t, t0, t0 + 0.42, s0, land, clean=False) or P_fall(t, t0 + 0.19, s0 + 0.5, land))))
            else:
                _, t0 = ev
                track.append((t0, GETUP(1)))
                track.append((t0 + 0.5, MOVE(gait='run', sprint=0.4)))
        track.append((self.fin_t + 0.6, VICTORY(1)))
        self.fail_times = [ev[1] for ev in self.ps_events if ev[0] == 'fail']
        self.getups = [ev[1] for ev in self.ps_events if ev[0] == 'getup']
        self.cleans = [ev[1] for ev in self.ps_events if ev[0] == 'clean']

        pf_t0 = GO + (HURDLES[0] - 0.5 - 4) / V_RUN
        self.pf_t0 = pf_t0
        pf = [(0, 2.9), (GO, 2.9), (pf_t0, HURDLES[0] - 0.5), (pf_t0 + 0.55, HURDLES[0] + 2.2), (7.6, HURDLES[0] + 2.2), (11.5, HURDLES[0] - 12), (40, HURDLES[0] - 12)]
        cm = [(0, 5.4), (GO, 5.4), (4.6, 16.5), (40, 16.5)]
        s0pf = HURDLES[0] - 0.5
        self.chars = [
            Char(PS, BLU, 0, p, track),
            Char(PF, PNK, 1, pf,
                 [(0, AT(P_stand, ph=1)), (GO, MOVE(gait='run', sprint=0.4)),
                  (pf_t0, CUSTOM(lambda t, a, ch: jump(t, pf_t0, pf_t0 + 0.42, s0pf, HURDLES[0] + 2.2, clean=False) or P_fall(t, pf_t0 + 0.19, s0pf + 0.5, HURDLES[0] + 2.2))),
                  (6.0, GETUP(1)), (6.5, CUSTOM(lambda t, a, ch: P_shout(ch.T, ch.s(a), -1, t))), (7.6, MOVE())]),
            Char(CM, ORG, 2, cm,
                 [(0, AT(P_stand, ph=2)), (GO, MOVE(gait='run', sprint=0.1)), (4.6, CUSTOM(lambda t, a, ch: P_shout(ch.T, ch.s(a), 1, t))),
                  (8.2, CUSTOM(lambda t, a, ch: P_phone(ch.T, ch.s(a), 1, t, sitting=True)))]),
        ]
        r = random.Random(11)
        self.crowd = [(r.uniform(-30, 200) * G, r.uniform(0.8, 1.15), r.random(), r.random()) for _ in range(380)]

    def knocked(self, row, hi, t):
        if row == 0:
            idx = [0, 1, 3]
            if hi in idx:
                return prog(t, self.fail_times[idx.index(hi)] + 0.15, self.fail_times[idx.index(hi)] + 0.45)
        if row == 1 and hi == 0:
            return prog(t, self.pf_t0 + 0.15, self.pf_t0 + 0.45)
        return 0

    def world_mid(self, ctx, t, cam):
        cx, cy, sc = cam
        bx, by = 0, -34
        bleachers(ctx, cx, sc)
        for (px, ps, ph, c) in self.crowd:
            if abs(px - cx) > W / sc / 2 + 80:
                continue
            jmp = abs(math.sin(t * (5 + ph * 3) + ph * 9)) * 7
            X = px + bx; Y = by - 6 - jmp
            col = mix((0.25, 0.3, 0.45), (0.45, 0.5, 0.65), c)
            ctx.arc(X, Y - 62 * ps, 13 * ps, 0, 6.3); ctx.set_source_rgb(*col); ctx.fill()
            rrect(ctx, X - 14 * ps, Y - 48 * ps, 28 * ps, 50 * ps, 8); ctx.fill()
        ctx.rectangle(cx - 2000, by - 2, 4000, 6); ctx.set_source_rgba(1, 1, 1, 0.7); ctx.fill()
        # hurdles (back rows first)
        for row in (0,):
            for hi, hs in enumerate(HURDLES):
                x = hs * G + 0.5 * G + row * DX
                if abs(x - cx) > W / sc / 2 + 100:
                    continue
                y = row * DY
                k = max(self.knocked(0, hi, t), self.knocked(1, hi, t))
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                for px in (-6, 6):
                    ctx.move_to(x + px * 0.6, y); ctx.line_to(x + px * 0.6, y - 72 * (1 - 0.0 * k))
                ctx.set_source_rgba(0.85, 0.85, 0.9, 1); ctx.set_line_width(4); ctx.stroke()
                ang = 1.35 * k
                bx0, by0 = x, y - 72
                ex = bx0 + 34 * math.cos(ang); ey = by0 + 72 * math.sin(ang) * 0.95
                ctx.move_to(bx0 - 4, by0); ctx.line_to(ex + 4, ey)
                ctx.set_source_rgba(1, 1, 1, 1); ctx.set_line_width(12); ctx.stroke()
                ctx.move_to(bx0 - 4, by0); ctx.line_to(ex + 4, ey)
                ctx.set_source_rgba(1, 0.25, 0.3, 1); ctx.set_line_width(12); ctx.set_dash([10, 10]); ctx.stroke(); ctx.set_dash([])
        fx = FIN * G
        if abs(fx - cx) < 1200:
            finish_gate(ctx, fx)

    def cam_target(self, t):
        if t < GO + 0.4:
            return self.follow([PS, PF, CM], t, zoom=2.0)
        if t < 5.0:
            return self.follow([PS, PF, CM], t, maxsc=1.9)
        if 6.4 < t < 7.8:
            return self.follow([PF, PS], t, maxsc=1.9)
        if 7.8 < t < 8.8:
            return self.follow([CM], t, zoom=1.9)
        return self.follow([PS], t, zoom=1.95, dy=-30)

    def style(self, t, ch):
        f = {PF: 7.6, CM: 8.3}.get(ch.name)
        if f and t > f:
            g = ease(prog(t, f, f + 0.6))
            return gray(ch.col, 0.85 * g), 1 - 0.8 * g, 1 - 0.3 * g
        return ch.col, 1.0, 1.0

    def shakes(self):
        return [(ft + 0.6, 8, 0.3) for ft in self.fail_times] + [(self.fin_t + 0.6, 8, 0.35)]

    def flashes(self):
        return [(self.fin_t + 0.65, 0.35)]

    def bubble(self, ctx, t, t0, t1, name, s):
        if not (t0 < t < t1 + 0.2):
            return
        a = prog(t, t0, t0 + 0.15) * (1 - prog(t, t1, t1 + 0.2))
        x, y = self.head_screen(t, name)
        x, y = clamp(x + 40, 260, 820), y - 140
        w = text_width(ctx, s, 34, FONT_B) + 50
        rrect(ctx, x - w / 2, y - 38, w, 76, 34); ctx.set_source_rgba(1, 1, 1, 0.95 * a); ctx.fill()
        ctx.move_to(x - 30, y + 36); ctx.line_to(x - 50, y + 70); ctx.line_to(x - 5, y + 36); ctx.close_path(); ctx.fill()
        text(ctx, s, x, y, 34, (0.25, 0.1, 0.05), a, font=FONT_B)

    def mood_map(self):
        ps = [(0, 'focus'), (GO, None)]
        for ft, gu in zip(self.fail_times, self.getups + [99] * 3):
            ps += [(ft, 'shock'), (ft + 0.5, 'cry'), (gu - 0.4, 'determined'), (gu + 0.6, None)]
        ps += [(self.fin_t, 'grin')]
        return {
            PS: sorted(ps, key=lambda e: e[0]),
            PF: [(0, 'smug'), (GO, 'focus'), (6.5, 'shock'), (7.0, 'cry')],
            CM: [(0, 'annoyed'), (4.6, 'angry'), (8.4, 'annoyed')],
        }

    def overlay(self, ctx, t):
        header(ctx, t, '3 RUNNERS  ·  6 HURDLES', 'WHO FINISHES?', until=self.fin_t + 0.5)
        nf = sum(1 for ft in self.fail_times if t > ft + 0.5)
        if t > GO:
            text(ctx, 'FAILS: %d' % nf, W / 2, 240, 58, (1, 0.4, 0.45) if nf else (1, 1, 1), prog(t, GO, GO + 0.3) * (1 - prog(t, self.fin_t + 0.5, self.fin_t + 0.9)),
                 glow=(1, 0.3, 0.3) if nf else None, stroke=6, scale=1 + 0.3 * max([0] + [1 - prog(t, ft + 0.5, ft + 0.8) for ft in self.fail_times if t > ft + 0.5]))
        for i, ft in enumerate(self.fail_times):
            fading_stamp(ctx, t, ft + 0.55, ft + 1.6, 'FAIL #%d' % (i + 1), W / 2, 360, 80, (1, 0.25, 0.3))
        for ct in self.cleans:
            fading_stamp(ctx, t, ct + 0.3, ct + 1.1, 'CLEARED!', W / 2, 360, 76, (0.4, 1, 0.6), rot=0.04)
        self.bubble(ctx, t, 4.7, 5.7, CM, 'too high!')
        self.bubble(ctx, t, 5.8, 6.8, CM, 'not fair!')
        self.bubble(ctx, t, 6.9, 8.0, CM, 'who put these here?!')
        self.bubble(ctx, t, 6.5, 7.5, PF, "it's ruined!")
        fading_stamp(ctx, t, 7.7, 9.3, 'PERFECTIONIST: QUIT', W / 2, 480, 44, (1, 0.25, 0.3), sub='1 mistake was enough')
        fading_stamp(ctx, t, 8.4, 9.8, 'COMPLAINER: NEVER TRIED', W / 2, 600, 44, (1, 0.25, 0.3))
        g3 = self.fail_times[2]
        caption(ctx, t, g3 + 1.7, self.getups[2], 'EVERYONE SAID QUIT.', 480, 64, (1, 0.8, 0.8))
        caption(ctx, t, self.getups[2], self.getups[2] + 1.5, 'HE GOT UP. AGAIN.', 480, 72, BLU, glow=BLU)
        if t > self.fin_t + 0.6:
            caption(ctx, t, self.fin_t + 0.6, END - 0.2, '3 FAILS. 1 FINISH.', 360, 86, (1, 0.9, 0.55), glow=(1, 0.7, 0.2))
        end_card(ctx, t, END, ['FAILING IS', 'PART OF', 'WINNING.'], None, 'how many times did you fail this year?', title_col=BLU, cast=[(PF, PNK, 'cry'), (CM, ORG, 'shout'), (PS, BLU, 'jump')])

    def step_sfx(self, ch, t):
        return ('step_run',) if abs(ch.speed_fn(t)) > 3 else ('step_gravel',)

    def audio(self, m):
        m.add('amb_crowd', 0, 0.5, length=self.DUR, loop=True, fin=0.5, fout=1)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7); m.add('whistle', GO - 0.1, 0.8)
        for ft in self.fail_times + [self.pf_t0]:
            m.add('jump', ft, 0.5); m.add('hit', ft + 0.2, 0.7); m.add('tumble', ft + 0.2, 0.5, length=0.7); m.add('thud', ft + 0.55, 0.8)
            m.add('gasp', ft + 0.25, 0.45)
        for i, ft in enumerate(self.fail_times):
            m.add('down', ft + 0.6, 0.45); m.add(['aww', 'aww', 'boo'][i], ft + 0.8, 0.45)
        for gt in self.getups:
            m.add('bones', gt, 0.5); m.add('chime', gt + 0.3, 0.45)
        for ct in self.cleans:
            m.add('jump', ct, 0.6); m.add('swoosh', ct + 0.05, 0.6); m.add('cheer2', ct + 0.3, 0.55); m.add('coin', ct + 0.3, 0.5)
        for tb in (4.7, 5.8, 6.9):
            m.add('pop', tb, 0.6); m.add('megaphone', tb, 0.15)
        m.add('glass', 7.6, 0.5); m.add('trombone', 7.8, 0.35); m.add('notif', 8.3, 0.6)
        m.add('heartbeat', self.fail_times[2] + 1.0, 0.9); m.add('heartbeat', self.fail_times[2] + 1.8, 1.0)
        m.add('riser', self.getups[2], 0.4); m.add('drumroll', self.fin_t - 2.0, 0.4, length=2.0)
        m.add('boom', self.fin_t + 0.6, 0.9); m.add('cheer', self.fin_t + 0.6, 0.8); m.add('confetti', self.fin_t + 0.65, 0.6)
        m.add('applause', self.fin_t + 1.0, 0.5)
        m.add('swoosh', END, 0.6); m.add('hit', END + 0.1, 0.5); m.add('hit', END + 0.35, 0.5); m.add('boom', END + 0.6, 0.6)


if __name__ == '__main__':
    main(V, 'out3/06_he_failed_3_times.mp4')
