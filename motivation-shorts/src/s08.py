import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

E, M, K = 'EGO', 'MOTIVATION', 'KINDNESS'
RED, YEL, PNK = hexrgb('#FF3B4E'), hexrgb('#FFD23F'), hexrgb('#FF8FB1')
GO = 2.3
DOOR = 52
TRIP = 6.5
HELP0, HELP1 = 7.1, 8.4
ARRIVE_E, ARRIVE_KM = 12.1, 20.1
PUSH0, OPEN0, OPEN1 = 20.7, 21.4, 23.0
END = 27.0


def P_fall(t, t0, s0, s_land):
    u = prog(t, t0, t0 + 0.5)
    if u < 1:
        x = lerp(s0, s_land, u) * G
        y = -50 - 40 * math.sin(math.pi * u * 0.7)
        curl = kneel_skel(0, 0, 1, 1.0)
        c = skel_center(curl)
        return skel_xform(curl, c[0], c[1], 2.2 * u, x - c[0], y - c[1] + 10 * u)
    return lie_skel(s_land * G, 0, 1)


def P_push(x, t, strain=1.0, f=1):
    sh = 1.2 * math.sin(t * 40) * strain
    return make_skel((x + sh, -62), 0.65 * f / abs(f), f, (1.45, 1.6), (1.35, 1.55), legs=((x + 6 * f, 0), (x - 30 * f, 0)), head_tilt=-0.2)


def P_wave(x, t, f=-1):
    w = math.sin(t * 10)
    return make_skel((x, -70), 0.0, f, (2.6 + 0.3 * w, 2.9 + 0.4 * w), (0.1, 0.4), legs=((x + 9 * f, 0), (x - 8 * f, 0)), head_tilt=-0.1)


def P_slump_door(x, t):
    """sitting with back against the door, facing left"""
    return make_skel((x, -8), -0.25, -1, (0.5, 1.4), (0.4, 1.2), legs=((x - 52, 0), (x - 40, 0)), head_tilt=0.45)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'dusk'
    hook = 'THE DOOR NEEDS 2. WHO HELPS?'

    def make_cta(self):
        self.cta = CTA('share_push', END + 2.6, PNK, 'SHARE THIS', 'with someone who lifted you up', col2=RED, seed=10)

    def setup(self):
        self.T = Terrain([('flat', 400)])
        dx = DOOR * G - 30          # stand-in-front x
        trip_s = 3 + 4.5 * (TRIP - 2.3) + 0.5
        self.trip_s = trip_s
        land = trip_s + 2.0
        self.m_land = land
        e_path = [(0, 5.6), (GO, 5.6), (ARRIVE_E, DOOR - 2.1), (15.0, DOOR - 2.1), (15.6, DOOR - 3.5), (16.0, DOOR - 3.5), (16.4, DOOR - 2.1),
                  (21.0, DOOR - 2.1), (21.4, DOOR - 4.5), (24.3, DOOR - 4.5), (25.6, DOOR + 3.5), (40, DOOR + 3.5)]
        m_path = [(0, 3.1), (GO, 3.1), (TRIP, trip_s), (TRIP + 0.5, land), (HELP1 + 0.2, land), (ARRIVE_KM, DOOR - 2.1), (OPEN1, DOOR - 2.1),
                  (24.2, DOOR + 2.2), (40, DOOR + 2.2)]
        k_stop = land - 1.4
        k_path = [(0, 0.6), (GO, 0.6), (HELP0 - 0.1, k_stop), (HELP1 + 0.2, k_stop), (ARRIVE_KM, DOOR - 3.0), (OPEN1, DOOR - 3.0),
                  (23.9, DOOR + 1.4), (40, DOOR + 1.4)]

        def ego_door(t, t0, ch):
            x = ch.s(t) * G
            if t < 15.0:
                return P_push(x, t, 1.0)
            if t < 16.0:
                return P_shout(ch.T, ch.s(t), 1, t)
            if t < 16.6:
                return MOVE(gait='run', sprint=1)(t, t0, ch)
            if t < 17.4:
                return P_push(x, t, 1.5)
            return P_slump_door(x, t)

        self.chars = [
            Char(E, RED, 2, e_path,
                 [(0, AT(P_stand, ph=1)), (GO, MOVE(gait='run', sprint=0.5)), (ARRIVE_E, CUSTOM(ego_door)),
                  (21.0, MOVE()), (21.45, CUSTOM(lambda t, t0, ch: make_skel((ch.s(t) * G, -70), 0.1, 1, (0.1, 0.3), (-0.1, 0.2),
                                                                             legs=((ch.s(t) * G + 9, 0), (ch.s(t) * G - 8, 0)), head_tilt=0.4))),
                  (24.3, MOVE(head=0.3))]),
            Char(M, YEL, 1, m_path,
                 [(0, AT(P_stand, ph=2)), (GO, MOVE(gait='run', sprint=0.4)),
                  (TRIP, CUSTOM(lambda t, t0, ch: P_fall(t, TRIP, self.trip_s, self.m_land))), (HELP1 - 0.4, GETUP(1)),
                  (HELP1 + 0.2, MOVE(lean=0.1)), (ARRIVE_KM, CUSTOM(lambda t, t0, ch: P_stand(ch.T, ch.s(t), 1, t))),
                  (PUSH0, CUSTOM(lambda t, t0, ch: P_push(ch.s(t) * G, t, 1.0 if t < OPEN0 + 0.5 else 0.3))), (OPEN1, MOVE())]),
            Char(K, PNK, 0, k_path,
                 [(0, AT(P_stand, ph=3)), (GO, MOVE(gait='run', sprint=0.3)), (HELP0 - 0.1, AT(P_tired)),
                  (HELP0 + 0.3, CUSTOM(lambda t, t0, ch: make_skel((ch.s(t) * G, -55), 0.75, 1, (1.1, 1.3), (0.6, 0.9),
                                                                    legs=((ch.s(t) * G + 18, 0), (ch.s(t) * G - 18, 0))))),
                  (HELP1 + 0.2, MOVE()), (ARRIVE_KM, CUSTOM(lambda t, t0, ch: P_stand(ch.T, ch.s(t), 1, t))),
                  (PUSH0, CUSTOM(lambda t, t0, ch: P_push(ch.s(t) * G, t, 1.0 if t < OPEN0 + 0.5 else 0.3))), (OPEN1, MOVE()),
                  (23.95, CUSTOM(lambda t, t0, ch: P_wave(ch.s(t) * G, t, -1)))]),
        ]

    def door_open(self, t):
        return ease(prog(t, OPEN0, OPEN1))

    def dawn(self, t):
        return 0.0

    def world_mid(self, ctx, t, cam):
        pass

    def world_front(self, ctx, t, cam):
        x = DOOR * G + 10
        o = self.door_open(t)
        r0, r1 = -0.8, 3.0
        Hd, TH = 330, 70
        lift = o * (Hd + 40)
        F = (r0 * DX, r0 * DY); B = (r1 * DX, r1 * DY)
        # light pouring through when open
        if o > 0:
            rg = cairo.RadialGradient(x + 200, -150, 10, x + 200, -150, 700)
            rg.add_color_stop_rgba(0, 1, 0.92, 0.7, 0.6 * o); rg.add_color_stop_rgba(1, 1, 0.85, 0.6, 0)
            ctx.set_source(rg); ctx.rectangle(x - 700, -1200, 1800, 2600); ctx.fill()
        # pillars / frame (always)
        for (px, w) in ((x - 26, 22), (x + TH + 4, 22)):
            ctx.rectangle(px + F[0], F[1] - Hd - 70, w, Hd + 70); ctx.set_source_rgb(0.30, 0.22, 0.26); ctx.fill()
        ctx.move_to(x - 26 + F[0], F[1] - Hd - 70); ctx.line_to(x + TH + 26 + F[0], F[1] - Hd - 70)
        ctx.line_to(x + TH + 26 + B[0], B[1] - Hd - 70); ctx.line_to(x - 26 + B[0], B[1] - Hd - 70); ctx.close_path()
        ctx.set_source_rgb(0.45, 0.33, 0.36); ctx.fill()
        # the gate block (rises when opened)
        y0, y1 = -Hd - lift, -lift
        ctx.save()
        ctx.rectangle(x - 40 + F[0], F[1] - Hd - 70, TH + 80 + (B[0] - F[0]), Hd + 70 + 30 + (F[1] - B[1]))
        ctx.clip()
        # left side face
        ctx.move_to(x + F[0], y0 + F[1]); ctx.line_to(x + B[0], y0 + B[1]); ctx.line_to(x + B[0], y1 + B[1]); ctx.line_to(x + F[0], y1 + F[1])
        ctx.close_path(); ctx.set_source_rgb(0.20, 0.15, 0.20); ctx.fill()
        # front face
        ctx.rectangle(x + F[0], y0 + F[1], TH, Hd); ctx.set_source_rgb(0.32, 0.25, 0.30); ctx.fill()
        for k in range(1, 6):
            ctx.move_to(x + F[0], y0 + F[1] + k * Hd / 6); ctx.line_to(x + F[0] + TH, y0 + F[1] + k * Hd / 6)
        ctx.set_source_rgba(0, 0, 0, 0.35); ctx.set_line_width(2); ctx.stroke()
        # glowing seam
        ctx.move_to(x + F[0], y0 + F[1]); ctx.line_to(x + B[0], y0 + B[1]); ctx.move_to(x + F[0], y1 + F[1]); ctx.line_to(x + F[0], y0 + F[1])
        ctx.set_source_rgba(1, 0.75, 0.55, 0.9); ctx.set_line_width(3); ctx.stroke()
        if o < 0.05:
            ctx.save(); ctx.translate(x + F[0] + TH / 2, F[1] - Hd / 2); ctx.rotate(-math.pi / 2)
            text(ctx, 'NEEDS 2 TO OPEN', 0, 0, 24, (1, 0.9, 0.8), 0.85, font=FONT_B)
            ctx.restore()
        ctx.restore()
        sx, sy = x + TH / 2 + (F[0] + B[0]) / 2, (F[1] + B[1]) / 2 - Hd - 120
        rrect(ctx, sx - 150, sy - 32, 300, 64, 10); ctx.set_source_rgba(0.08, 0.05, 0.08, 0.95); ctx.fill_preserve()
        ctx.set_source_rgba(1, 0.8, 0.5, 1); ctx.set_line_width(3); ctx.stroke()
        text(ctx, 'THE FINISH', sx, sy, 34, (1, 0.85, 0.55), 1, glow=(1, 0.6, 0.3))

    def cam_target(self, t):
        if t < GO + 0.4:
            return self.follow([E, M, K], t, zoom=2.0)
        if t < 6.0:
            return self.follow([E, M, K], t, maxsc=1.9)
        if t < 9.0:
            return self.follow([M, K, E], t, maxsc=1.9) if t < 7.6 else self.follow([M, K], t, zoom=2.0)
        if t < 11.0:
            return self.follow([M, K], t, zoom=1.9)
        if t < 17.8:
            return self.follow([E], t, zoom=1.7, dy=-90)
        if t < 19.0:
            return self.follow([M, K], t, zoom=1.9)
        return (DOOR * G - 20, -170, 1.55 if t < 24 else 1.45)

    def style(self, t, ch):
        if ch.name == E and 17.4 < t < 21.0:
            g = ease(prog(t, 17.4, 18.0)) * (1 - ease(prog(t, 20.4, 21.0)))
            return gray(ch.col, 0.7 * g), 1 - 0.6 * g, 1
        return ch.col, 1.0, 1.0

    def shakes(self):
        return [(TRIP + 0.5, 7, 0.3), (16.6, 8, 0.35), (OPEN0, 10, 1.4)]

    def flashes(self):
        return [(OPEN1 - 0.2, 0.4)]

    def bubble(self, ctx, t, t0, t1, name, s):
        if not (t0 < t < t1 + 0.2):
            return
        a = prog(t, t0, t0 + 0.15) * (1 - prog(t, t1, t1 + 0.2))
        x, y = self.head_screen(t, name)
        x, y = clamp(x + 20, 230, 850), y - 140
        w = text_width(ctx, s, 34, FONT_B) + 50
        rrect(ctx, x - w / 2, y - 38, w, 76, 34); ctx.set_source_rgba(1, 1, 1, 0.95 * a); ctx.fill()
        ctx.move_to(x - 30, y + 36); ctx.line_to(x - 50, y + 70); ctx.line_to(x - 5, y + 36); ctx.close_path(); ctx.fill()
        text(ctx, s, x, y, 34, (0.25, 0.08, 0.1), a, font=FONT_B)

    def mood_map(self):
        return {
            E: [(0, 'smug'), (GO, 'smug'), (6.9, 'annoyed'), (ARRIVE_E, 'smug'), (15.0, 'angry'), (16.2, 'strain'), (17.5, 'sad'), (OPEN0, 'shock'), (23.95, 'hopeful'), (25.0, 'smile')],
            M: [(0, 'grin'), (GO, 'grin'), (TRIP, 'shock'), (TRIP + 0.4, 'cry'), (HELP1, 'hopeful'), (HELP1 + 0.6, 'smile'), (PUSH0, 'strain'), (OPEN0 + 0.4, 'grin')],
            K: [(0, 'smile'), (GO, 'smile'), (TRIP, 'worried'), (HELP0, 'smile'), (ARRIVE_KM, 'hopeful'), (PUSH0, 'strain'), (OPEN0 + 0.4, 'grin')],
        }

    def overlay(self, ctx, t):
        header(ctx, t, '3 RUNNERS  ·  1 DOOR', 'WHO GETS THROUGH?', until=END - 1)
        self.bubble(ctx, t, 6.9, 8.0, E, 'not my problem')
        caption(ctx, t, HELP0 + 0.2, 10.8, 'KINDNESS STOPPED TO HELP', 300, 60, PNK, glow=PNK)
        caption(ctx, t, 11.0, ARRIVE_E - 0.1, 'and fell way behind...', 300, 52, font=FONT_B)
        caption(ctx, t, ARRIVE_E + 0.3, 15.0, 'EGO ARRIVED FIRST', 300, 70, RED, glow=RED)
        self.bubble(ctx, t, 15.0, 16.0, E, 'OPEN!!')
        caption(ctx, t, 17.5, 19.8, "IT WON'T OPEN ALONE.", 300, 66, (1, 0.85, 0.7))
        self.bubble(ctx, t, ARRIVE_KM + 0.1, PUSH0 - 0.05, K, 'together?')
        fading_stamp(ctx, t, OPEN0 + 0.3, OPEN1 + 0.3, 'IT OPENED.', W / 2, 330, 96, (1, 0.85, 0.4), rot=-0.03)
        self.bubble(ctx, t, 23.95, 25.0, K, 'come on, you too!')
        caption(ctx, t, 25.2, END - 0.1, 'KINDNESS OPENED THE DOOR', 330, 58, PNK, glow=PNK)
        caption(ctx, t, 25.7, END - 0.1, 'for everyone.', 420, 58, font=FONT_B)
        end_card(ctx, t, END, ['BE KIND.'], [("you'll need", (1, 1, 1)), ('each other.', PNK)], 'tag someone who helped you up', title_col=PNK, cast=[(E, RED, 'clap'), (M, YEL, 'hi5', 1), (K, PNK, 'hi5', -1)])

    def step_sfx(self, ch, t):
        return ('step_run',) if abs(ch.speed_fn(t)) > 3 else ('step_gravel',)

    def audio(self, m):
        m.add('amb_night', 0, 0.4, length=self.DUR, loop=True, fin=1, fout=1)
        m.add('amb_cave', 10, 0.25, length=12, fin=2, fout=2)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7); m.add('whistle', GO, 0.7)
        m.add('hit', TRIP + 0.1, 0.6); m.add('thud', TRIP + 0.5, 0.9); m.add('aww', TRIP + 0.7, 0.45)
        m.add('pop', 6.9, 0.6); m.add('dash', 7.0, 0.5)
        m.add('grab', HELP0 + 0.5, 0.8); m.add('chime', HELP1, 0.55); m.add('sparkle', HELP1 + 0.1, 0.4)
        m.add('hit', ARRIVE_E + 0.3, 0.5)
        for k in range(5):
            m.add('door_thud', ARRIVE_E + 0.3 + k * 0.55, 0.6, rate=0.9 + 0.05 * k)
        m.add('megaphone', 15.0, 0.12); m.add('pop', 15.0, 0.6)
        m.add('door_thud', 16.7, 0.9); m.add('hit', 16.7, 0.5); m.add('boo', 17.5, 0.25)
        m.add('clock', 17.8, 0.3, length=2.3, fout=0.4)
        m.add('pop', ARRIVE_KM + 0.1, 0.6)
        m.add('door_creak', OPEN0 - 0.1, 1.0); m.add('crumble', OPEN0, 0.45); m.add('riser', OPEN0 - 0.5, 0.35)
        m.add('boom', OPEN1 - 0.2, 0.8); m.add('sparkle', OPEN1 - 0.1, 0.7); m.add('cheer2', OPEN1, 0.5)
        m.add('amb_birds', OPEN1 - 0.4, 0.45, length=self.DUR - OPEN1 + 0.4, fin=1, fout=1)
        m.add('pop', 23.95, 0.6); m.add('aww', 24.4, 0.4); m.add('applause', 25.4, 0.5)
        m.add('swoosh', END, 0.6); m.add('hit', END + 0.1, 0.5); m.add('hit', END + 0.7, 0.5); m.add('hit', END + 0.92, 0.5)


if __name__ == '__main__':
    main(V, 'out3/08_kindness_opens_the_door.mp4')
