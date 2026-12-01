import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

TA, HW, LZ = 'TALENT', 'HARD WORK', 'LAZY'
GOLD, CYA, GRY = hexrgb('#FFD23F'), hexrgb('#33E1FF'), hexrgb('#9AA0B5')
GO = 2.3
FIN = 152
NAP0, WAKE, SPR = 9.0, 17.0, 17.35
PHOTO = 23.5            # real time of the freeze
HOLD = 1.6
END = 28.6


def remap(t):
    if t < PHOTO:
        return t
    if t < PHOTO + HOLD:
        return PHOTO
    return t - HOLD


def P_sleep(T, s, t):
    x, y = s * G, T.y(s)
    sk = make_skel((x, y - 9), -1.5, 1, (-1.4, -1.5), (-1.3, -1.7), legang=((1.45, 1.5), (1.4, 1.55)), head_tilt=0.0)
    return skel_xform(sk, 0, 0, 0, 0, 0.8 * math.sin(t * 2.2))


def P_laugh(T, s, t):
    x, y = s * G, T.y(s)
    b = abs(math.sin(t * 12))
    return make_skel((x, y - 68 - 2 * b), -0.25 - 0.1 * b, -1, (0.5, 2.3), (0.3, 1.8), legs=((x - 12, y), (x + 12, y)), head_tilt=-0.4)


def P_five(T, s, f, t, t0):
    x, y = s * G, T.y(s)
    r = back_out(prog(t, t0, t0 + 0.3))
    return make_skel((x, y - 70), 0.0, f, (lerp(0.2, 2.5, r), lerp(0.3, 2.7, r)), (-0.2, 0.2), legs=((x + 12 * f, y), (x - 12 * f, y)))


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'city'
    city = True

    def make_cta(self):
        self.cta = CTA('comment', END - HOLD + 2.6, CYA, 'COMMENT BELOW', 'talent or hard work?', col2=GOLD, seed=6)

    def setup(self):
        self.T = Terrain([('flat', 400)])
        hw_fin_t = GO + (FIN - 4) / 7.0
        self.hw_fin_t = hw_fin_t
        ta_path = [(0, 5), (GO, 5), (8.3, 5 + 11.5 * (8.3 - GO)), (8.8, 5 + 11.5 * (8.3 - GO) + 2.5), (SPR, 5 + 11.5 * (8.3 - GO) + 2.5),
                   (hw_fin_t + 0.06, FIN), (hw_fin_t + 0.9, FIN + 6), (40, FIN + 6)]
        self.nap_s = ta_path[3][1]
        hw_path = [(0, 2.6), (GO, 2.6), (hw_fin_t, FIN), (hw_fin_t + 0.9, FIN + 4.5), (40, FIN + 4.5)]
        self.chars = [
            Char(TA, GOLD, 1, ta_path,
                 [(0, AT(P_stand, ph=1)), (GO, MOVE(gait='run', sprint=1)), (8.3, MOVE(gait='walk')), (8.8, CUSTOM(lambda t, t0, ch: P_laugh(ch.T, ch.s(t0), t))),
                  (NAP0, CUSTOM(lambda t, t0, ch: P_sleep(ch.T, ch.s(t0), t))), (WAKE, CUSTOM(lambda t, t0, ch: P_stand(ch.T, ch.s(t0), 1, t))),
                  (SPR, MOVE(gait='run', sprint=1)), (hw_fin_t + 0.9, CUSTOM(lambda t, t0, ch: P_tired(ch.T, ch.s(t0), 1, t))),
                  (25.0, CUSTOM(lambda t, t0, ch: P_five(ch.T, ch.s(t0), -1, t, 25.0)))]),
            Char(HW, CYA, 0, hw_path,
                 [(0, AT(P_stand, ph=2)), (GO, MOVE(gait='run', sprint=0.2)), (hw_fin_t + 0.9, VICTORY(1)),
                  (25.0, CUSTOM(lambda t, t0, ch: P_five(ch.T, ch.s(t0), 1, t, 25.0)))]),
            Char(LZ, GRY, 2, [(0, 2), (40, 2)],
                 [(0, CUSTOM(lambda t, t0, ch: P_phone(ch.T, ch.s(t), 1, t, sitting=True)))]),
        ]
        r = random.Random(11)
        self.crowd = [(r.uniform(-30, 400) * G, r.uniform(0.8, 1.15), r.random(), r.random()) for _ in range(520)]

    def cam_target(self, t):
        if t < GO + 0.5:
            return self.follow([TA, HW, LZ], t, zoom=2.0)
        if t < 5.5:
            return self.follow([TA, HW], t, maxsc=1.8)
        if t < 10.6:
            return self.follow([TA], t, zoom=1.8)
        if t < 13.8:
            return self.follow([HW, TA], t, maxsc=1.8)
        if t < 15.8:
            return self.follow([HW], t, zoom=1.9)
        if t < 20.0:
            return self.follow([TA], t, zoom=1.8 if t < 17.4 else 1.6)
        if t < 21.5:
            return self.follow([HW], t, zoom=1.7)
        return self.follow([TA, HW], t, maxsc=1.9)

    def frame(self, ctx, t):
        T = remap(t)
        super().frame(ctx, T)
        if PHOTO <= t < PHOTO + HOLD + 0.3:
            k = 1 - prog(t, PHOTO + HOLD, PHOTO + HOLD + 0.3)
            ctx.set_source_rgba(0.95, 0.95, 1, 0.18 * k); ctx.paint()
            stamp(ctx, 'PHOTO FINISH', W / 2, 360, 92, (1, 1, 1), (t - PHOTO) * 1.0, rot=-0.04)
            if t > PHOTO + 0.7:
                text(ctx, 'by 0.03 seconds...', W / 2, 480, 56, (1, 0.9, 0.6), prog(t, PHOTO + 0.7, PHOTO + 0.9) * k, font=FONT_B, stroke=6)
            if t < PHOTO + 0.15:
                ctx.set_source_rgba(1, 1, 1, 0.8 * (1 - (t - PHOTO) / 0.15)); ctx.paint()

    def world_extra(self, ctx, t, cam):
        pass

    def world_mid(self, ctx, t, cam):
        cx, cy, sc = cam
        bx, by = 0, -34
        bleachers(ctx, cx, sc)
        # crowd behind the barrier
        for (px, ps, ph, c) in self.crowd:
            if abs(px - cx) > W / sc / 2 + 80:
                continue
            jump = abs(math.sin(t * (5 + ph * 3) + ph * 9)) * 8 * (1 if (t > 22 or abs(px - self.hip(self.by[HW], t)[0]) < 300) else 0.3)
            X = px + bx; Y = by - 6 - jump
            col = mix((0.08, 0.07, 0.15), (0.2, 0.18, 0.3), c)
            ctx.arc(X, Y - 62 * ps, 13 * ps, 0, 6.3); ctx.set_source_rgb(*col); ctx.fill()
            rrect(ctx, X - 14 * ps, Y - 48 * ps, 28 * ps, 50 * ps, 8); ctx.fill()
            if c > 0.93 and math.sin(t * 7 + ph * 20) > 0.97:
                ctx.arc(X + 10, Y - 50, 8, 0, 6.3); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill()
        # barrier
        ctx.rectangle(cx - 2000, by - 2, 4000, 6); ctx.set_source_rgba(0.6, 0.7, 0.9, 0.6); ctx.fill()
        # distance markers
        for k in range(20, 400, 25):
            x = k * G + 2 * DX
            if abs(x - cx) < 900:
                text(ctx, '%dm' % (k * 2), x, 2 * DY - 4, 18, (1, 1, 1), 0.35, font=FONT_B)
        fx = FIN * G
        if abs(fx - cx) < 1200:
            finish_gate(ctx, fx)

    def char_fx(self, ctx, t, ch, sk):
        v = abs(ch.speed_fn(t))
        if v > 9:
            rr = random.Random(int(t * 12) + ch.row)
            for _ in range(6):
                yy = sk['hip'][1] + rr.uniform(-90, 40)
                xx = sk['hip'][0] - rr.uniform(60, 200)
                ctx.move_to(xx, yy); ctx.line_to(xx - rr.uniform(40, 120), yy)
                ctx.set_source_rgba(*ch.col, 0.4); ctx.set_line_width(3); ctx.stroke()
        if ch.name == TA and NAP0 + 0.3 < t < WAKE:
            for k in range(3):
                life = (t * 0.6 + k / 3) % 1
                hx, hy = sk['head']
                text(ctx, 'z', hx + 20 + life * 40, hy - 20 - life * 80, 20 + 14 * life, (1, 1, 1), (1 - life) * 0.9, font=FONT_B)

    def shakes(self):
        return [(WAKE, 6, 0.3), (self.hw_fin_t, 8, 0.3)]

    def tag_alpha(self, t, ch):
        return prog(t, 0.8, 1.2)

    def mood_map(self):
        return {
            TA: [(0, 'smug'), (GO, 'smug'), (8.8, 'laugh'), (NAP0, 'sleep'), (WAKE, 'shock'), (SPR, 'strain'), (PHOTO, 'shock'), (PHOTO + 1.0, 'sad')],
            HW: [(0, 'focus'), (GO, 'determined'), (19.6, 'strain'), (PHOTO, 'shock'), (PHOTO + 0.8, 'grin')],
            LZ: [(0, 'sleep')],
        }

    def overlay(self, ctx, t):
        T = remap(t)
        if t >= PHOTO and t < PHOTO + HOLD:
            return
        header(ctx, T, '3 RUNNERS  ·  1 RACE', 'TALENT vs HARD WORK', until=PHOTO - 0.3)
        if GO - 0.3 < T < GO + 0.6:
            p = prog(T, GO - 0.3, GO + 0.6)
            text(ctx, 'GO!', W / 2, 820, 240, (1, 1, 1), (1 - p) ** 0.6, glow=(0.3, 1, 0.6), scale=lerp(0.6, 1.6, p), stroke=10)
        fading_stamp(ctx, T, 3.2, 5.2, 'LAZY: DIDN\'T EVEN START', W / 2, 330, 46, (1, 0.25, 0.3), sub='still scrolling')
        caption(ctx, T, 6.0, 8.0, 'TALENT IS WAY AHEAD', 330, 70, GOLD, glow=GOLD)
        caption(ctx, T, 8.9, 10.8, '"I don\'t even need to try"', 340, 58, (1, 0.9, 0.6), font=FONT_B)
        caption(ctx, T, 11.0, 13.8, 'HARD WORK KEEPS GOING', 330, 66, CYA, glow=CYA)
        caption(ctx, T, 13.9, 16.6, 'while talent sleeps...', 340, 58, font=FONT_B)
        caption(ctx, T, WAKE, 18.8, 'TALENT WOKE UP', 330, 80, GOLD, glow=GOLD)
        caption(ctx, T, 19.6, PHOTO - 0.1, 'IT\'S GOING TO BE CLOSE', 330, 66, (1, 1, 1), glow=(1, 0.5, 0.4))
        if T > PHOTO + 0.05:
            caption(ctx, T, PHOTO + 0.05, END - 0.2, 'HARD WORK WINS', 330, 96, CYA, glow=CYA)
            caption(ctx, T, 24.6, END - 0.2, 'respect.', 440, 60, (1, 1, 1), font=FONT_B)
        end_card(ctx, T, END - HOLD, ['HARD WORK', 'BEATS TALENT'], [('when talent', (1, 1, 1)), ("doesn't work hard.", GOLD)], 'talent or hard work?', cast=[(LZ, GRY, 'sleep'), (TA, GOLD, 'facepalm'), (HW, CYA, 'flex')])

    def step_sfx(self, ch, t):
        return ('step_run',) if abs(ch.speed_fn(t)) > 3 else ('step_gravel',)

    def build_audio(self, path):
        # footsteps need the time remap: render steps in anim time then shift
        mx = Mixer(self.DUR)
        rnd = random.Random(3)
        for ch in self.chars:
            last = math.floor(ch.s(0) * G / 58)
            for i in range(1, int(self.DUR * FPS)):
                t = i / FPS
                T = remap(t)
                if PHOTO <= t < PHOTO + HOLD:
                    continue
                k = math.floor(ch.s(T) * G / 58)
                if k != last:
                    v = abs(ch.speed_fn(T))
                    mx.add('step_run', t, (0.3 - 0.05 * ch.row) * clamp(v / 8, 0.5, 1.2), rate=rnd.uniform(0.9, 1.15))
                    last = k
        self.audio(mx)
        self.cta.audio(mx, offset=HOLD)
        mx.write(path)

    def audio(self, m):
        R = lambda T: T if T < PHOTO else T + HOLD
        m.add('amb_crowd', 0, 0.45, length=PHOTO, loop=True, fin=0.5)
        m.add('amb_crowd', PHOTO + HOLD, 0.45, length=self.DUR - PHOTO - HOLD, loop=True, fout=1.0)
        m.add('amb_city', 0, 0.3, length=self.DUR, loop=True, fin=1, fout=1)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7)
        m.add('gun', GO, 0.9); m.add('applause', GO + 0.1, 0.35)
        m.add('notif', 3.2, 0.6); m.add('notif', 4.4, 0.5); m.add('hit', 3.2, 0.5)
        m.add('dash', 3.0, 0.6); m.add('gasp', 6.2, 0.3)
        m.add('boo', 9.0, 0.35); m.add('snore', 10.0, 0.7); m.add('snore', 12.4, 0.6); m.add('snore', 14.8, 0.6)
        m.add('swoosh', 10.8, 0.5)
        m.add('alarm', WAKE - 0.4, 0.8); m.add('boing', WAKE, 0.6); m.add('dash', SPR, 0.8)
        m.add('heartbeat', 20.0, 0.9); m.add('heartbeat', 21.0, 1.0); m.add('drumroll', 20.6, 0.5, length=2.9)
        m.add('shutter', PHOTO, 1.0); m.add('boom', PHOTO, 0.7)
        m.add('hit', PHOTO + 0.7, 0.4)
        m.add('cheer', PHOTO + HOLD, 0.8); m.add('applause', PHOTO + HOLD + 0.2, 0.6); m.add('confetti', PHOTO + HOLD, 0.6)
        m.add('hit', R(25.15), 0.8); m.add('sparkle', R(25.2), 0.5)
        m.add('swoosh', R(END - HOLD), 0.6); m.add('pop', R(END - HOLD) + 0.7, 0.6); m.add('pop', R(END - HOLD) + 0.92, 0.6)


if __name__ == '__main__':
    main(V, 'out3/04_talent_vs_hard_work.mp4')
