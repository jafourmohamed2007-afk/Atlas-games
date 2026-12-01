import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

SC, CP, CN = 'SHORTCUT', 'COPYCAT', 'CONSISTENCY'
LIM, PNK, CYA = hexrgb('#D4FF3D'), hexrgb('#FF7AC8'), hexrgb('#33E1FF')
GO = 2.3
EX = 10.2 * G            # elevator centre x (world, row 2.5 plane)
EROW = 2.6
DOOR_OPEN, DOOR_CLOSE, RISE0, RISE1, STUCK = 3.1, 4.6, 4.9, 11.6, 12.0
STOP_Y = -430
END = 26.6
NSTEP = 26
R_ = 30


def elev_y(t):
    if t < RISE0:
        return 0.0
    if t < RISE1:
        return lerp(0, STOP_Y + 12, ease(prog(t, RISE0, RISE1)))
    if t < STUCK:
        return STOP_Y + 12
    d = t - STUCK
    return STOP_Y + 12 + 18 * (1 - math.exp(-d * 9)) + 6 * math.exp(-d * 5) * math.sin(d * 30)


def stand_xy(x, y, f, t, ph=0.0, phone=False):
    if phone:
        return make_skel((x, y - 70), 0.12, f, (0.5, 2.3), (0.6, 2.2), legs=((x + 8 * f, y), (x - 8 * f, y)), head_tilt=0.55)
    return make_skel((x, y - 70 + 1.8 * math.sin(t * 3 + ph)), 0.03, f, (-0.15, 0.1), (0.15, 0.25), legs=((x + 9 * f, y), (x - 7 * f, y)))


def bang_xy(x, y, f, t):
    w = abs(math.sin(t * 9))
    return make_skel((x, y - 70), 0.15, f, (lerp(1.2, 1.7, w), lerp(2.2, 1.7, w)), (lerp(2.0, 1.6, 1 - w), lerp(2.6, 1.6, 1 - w)),
                     legs=((x + 14 * f, y), (x - 14 * f, y)), head_tilt=0.1)


def sit_xy(x, y, f, t):
    return make_skel((x, y - 8), 0.45, f, (0.6, 2.4), (0.7, 2.3), legs=((x + f * 52, y), (x + f * 42, y)), head_tilt=0.5)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'city'
    city = True

    def make_cta(self):
        self.cta = CTA('bell_stairs', END + 2.6, CYA, 'TURN ON THE BELL', 'one step a day. no shortcuts.', col2=None, seed=9)

    def setup(self):
        self.T = Terrain([('flat', 14), ('up', NSTEP), ('flat', 30)], R=R_)
        cn_v = 1.7
        t_stairs = GO + (14 - 3) / cn_v
        self.top_t = t_stairs + NSTEP / cn_v
        self.pass_t = t_stairs + (abs(STOP_Y) / R_) / cn_v

        def rider(row, xoff, ph, kind):
            def f(t, t0, ch):
                x = EX + xoff - row * DX + EROW * DX
                y = elev_y(t) - row * DY + EROW * DY
                if t < STUCK + 0.3:
                    return stand_xy(x, y, 1 if kind == 'sc' else -1, t, ph, phone=(kind == 'cp' and t > 5.5))
                if kind == 'sc':
                    return bang_xy(x, y, -1, t) if t < 19.5 else sit_xy(x - 10, y, 1, t)
                return sit_xy(x, y, -1, t)
            return f

        def walk_in(row, xoff):
            # path: walk along ground to the elevator door then step back into it
            return [(0, 3 + 2.5 * row), (GO, 3 + 2.5 * row), (DOOR_OPEN + 0.2, (EX + xoff) / G - 0.1), (40, (EX + xoff) / G - 0.1)]

        self.chars = [
            Char(SC, LIM, 2, walk_in(2, -22), [(0, AT(P_stand, ph=1)), (GO, MOVE()), (DOOR_OPEN + 0.25, CUSTOM(rider(2, -22, 1, 'sc')))]),
            Char(CP, PNK, 1, walk_in(1, 24), [(0, AT(P_stand, ph=2)), (GO, MOVE()), (DOOR_OPEN + 0.25, CUSTOM(rider(1, 24, 2, 'cp')))]),
            Char(CN, CYA, 0, [(0, 3), (GO, 3), (self.top_t, 14 + NSTEP), (self.top_t + 0.6, 14 + NSTEP + 1.2), (40, 14 + NSTEP + 1.2)],
                 [(0, AT(P_stand, ph=3)), (GO, MOVE()), (self.top_t + 0.65, VICTORY(1))]),
        ]

    def dawn(self, t): return ease(prog(t, self.top_t - 1.5, self.top_t + 1.5))

    def cam_target(self, t):
        if t < GO + 0.6:
            return self.follow([SC, CP, CN], t, zoom=2.0)
        if t < 5.0:
            return (EX + 100, -150, 1.8)
        ex, ey = EX + EROW * DX, elev_y(t) + EROW * DY - 90
        cx, cy = self.hip(self.by[CN], t)
        if t < 12.8:
            return ((ex + cx) / 2 + 40, (ey + cy) / 2 - 20, clamp(W / (abs(ex - cx) + 520), 1.0, 1.7))
        if t < 14.0:
            return (ex + 40, ey - 10, 1.9)
        if t < self.top_t - 0.5:
            return ((ex + cx) / 2 + 40, (ey + cy) / 2 - 30, clamp(W / (abs(ex - cx) + 520), 1.0, 1.7))
        return (cx + 60, cy - 60, 1.85)

    def world_extra(self, ctx, t, cam):
        ox, oy = EROW * DX, EROW * DY
        x0, x1 = EX - 70 + ox, EX + 70 + ox
        top = -NSTEP * R_ - 120 + oy
        # shaft rails
        for x in (x0 - 8, x1 + 8):
            ctx.move_to(x, oy); ctx.line_to(x, top)
        ctx.set_source_rgba(0.55, 0.6, 0.75, 0.9); ctx.set_line_width(6); ctx.stroke()
        for k in range(0, 14):
            y = oy - k * 65
            ctx.move_to(x0 - 8, y); ctx.line_to(x1 + 8, y - 65)
        ctx.set_source_rgba(0.5, 0.55, 0.7, 0.25); ctx.set_line_width(2); ctx.stroke()
        ey = elev_y(t) + oy
        ctx.move_to(EX + ox, top); ctx.line_to(EX + ox, ey - 200)
        ctx.set_source_rgba(0.7, 0.7, 0.8, 0.8); ctx.set_line_width(2); ctx.stroke()
        # cabin
        stuck = t > STUCK
        flick = 1.0 if not stuck else (0.35 + 0.65 * (math.sin(t * 37) > 0.2 if t < STUCK + 2.5 else 0.45))
        rrect(ctx, x0, ey - 200, x1 - x0, 200, 6)
        ctx.set_source_rgba(0.5 * flick + 0.05, 0.6 * flick + 0.05, 0.8 * flick + 0.08, 0.22); ctx.fill_preserve()
        ctx.set_source_rgba(0.85, 0.9, 1, 0.9); ctx.set_line_width(4); ctx.stroke()
        rg = cairo.RadialGradient(EX + ox, ey - 190, 0, EX + ox, ey - 190, 160)
        rg.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.35 * flick); rg.add_color_stop_rgba(1, 1, 0.95, 0.8, 0)
        ctx.set_source(rg); ctx.rectangle(x0, ey - 200, x1 - x0, 200); ctx.fill()
        ctx.move_to(x0, ey); ctx.line_to(x1, ey); ctx.set_source_rgba(0.9, 0.9, 1, 1); ctx.set_line_width(7); ctx.stroke()
        # sign
        text(ctx, 'EXPRESS ↑' if not stuck else 'OUT OF ORDER', EX + ox, ey - 222, 22,
             (0.6, 1, 0.6) if not stuck else (1, 0.3, 0.3), 1 if not stuck else (0.5 + 0.5 * (math.sin(t * 8) > 0)), font=FONT_B, glow=(1, 0.2, 0.2) if stuck else (0.3, 1, 0.4))
        if stuck and t < STUCK + 1.5:
            rr = random.Random(int(t * 30))
            for _ in range(10):
                sx, sy = EX + ox + rr.uniform(-60, 60), ey - 200 + rr.uniform(-10, 10)
                ctx.move_to(sx, sy); ctx.rel_line_to(rr.uniform(-30, 30), rr.uniform(-30, 10))
                ctx.set_source_rgba(1, 0.9, 0.4, 0.9); ctx.set_line_width(2.5); ctx.stroke()
        # ground doors
        op = ease(prog(t, DOOR_OPEN, DOOR_OPEN + 0.3)) * (1 - ease(prog(t, DOOR_CLOSE, DOOR_CLOSE + 0.3)))
        if t < RISE0 + 0.2:
            w = (x1 - x0) / 2 * (1 - op)
            ctx.rectangle(x0, oy - 200, w, 200); ctx.rectangle(x1 - w, oy - 200, w, 200)
            ctx.set_source_rgba(0.6, 0.65, 0.78, 0.95); ctx.fill()

    def tag_alpha(self, t, ch):
        return prog(t, 0.8, 1.2)

    def style(self, t, ch):
        if ch.name in (SC, CP) and t > STUCK + 1.0:
            g = ease(prog(t, STUCK + 1.0, STUCK + 1.6))
            return gray(ch.col, 0.7 * g), 1 - 0.7 * g, 1 - 0.2 * g
        return ch.col, 1.0, 1.0

    def shakes(self):
        return [(STUCK, 12, 0.4), (self.top_t + 0.7, 8, 0.35)]

    def flashes(self):
        return [(STUCK, 0.35), (self.top_t + 0.7, 0.35)]

    def mood_map(self):
        return {
            SC: [(0, 'smug'), (DOOR_OPEN, 'smug'), (8.6, 'laugh'), (STUCK, 'shock'), (STUCK + 1.5, 'annoyed'), (20.0, 'sad')],
            CP: [(0, 'smile'), (DOOR_OPEN, 'smug'), (8.6, 'laugh'), (STUCK, 'shock'), (STUCK + 1.5, 'worried'), (20.0, 'sad')],
            CN: [(0, 'focus'), (GO, 'determined'), (8.6, 'annoyed'), (11.0, 'determined'), (STUCK + 0.3, 'focus')],
        }

    def overlay(self, ctx, t):
        header(ctx, t, 'STAIRS  vs  ELEVATOR', 'WHO GETS TO THE TOP?', until=self.top_t)
        caption(ctx, t, 3.6, 5.2, '2 TOOK THE SHORTCUT', 290, 66, LIM, glow=LIM)
        caption(ctx, t, 5.6, 8.0, '1 TOOK THE STAIRS', 290, 66, CYA, glow=CYA)
        caption(ctx, t, 8.6, 11.6, '"see you at the top, loser"', 300, 54, (1, 1, 0.7), font=FONT_B)
        fading_stamp(ctx, t, STUCK + 0.1, STUCK + 2.8, 'STUCK.', W / 2, 330, 110, (1, 0.25, 0.3))
        caption(ctx, t, 14.8, self.pass_t - 0.3, 'ONE STEP AT A TIME...', 300, 62, CYA, glow=CYA)
        caption(ctx, t, self.pass_t - 0.2, self.pass_t + 2.4, 'HE PASSED THEM.', 300, 82, (1, 1, 1), glow=CYA)
        caption(ctx, t, 20.2, self.top_t - 0.1, 'still waiting for the elevator...', 300, 50, LIM, font=FONT_B)
        if t > self.top_t + 0.6:
            caption(ctx, t, self.top_t + 0.6, END - 0.2, 'CONSISTENCY', 330, 112, CYA, glow=CYA)
            caption(ctx, t, self.top_t + 1.2, END - 0.2, 'no shortcuts. just steps.', 430, 54, font=FONT_B)
        end_card(ctx, t, END, ["THERE'S NO", 'ELEVATOR', 'TO SUCCESS.'], [('take the stairs.', CYA)], 'shortcut or stairs?', cast=[(SC, LIM, 'facepalm'), (CP, PNK, 'shrug'), (CN, CYA, 'flag')])

    def audio(self, m):
        m.add('amb_city', 0, 0.45, length=self.DUR, loop=True, fin=1, fout=1)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7)
        m.add('elev_ding', DOOR_OPEN - 0.1, 0.8); m.add('swoosh', DOOR_OPEN, 0.4); m.add('swoosh', DOOR_CLOSE, 0.4)
        m.add('elev_hum', RISE0, 0.55, length=RISE1 - RISE0 + 0.4, loop=True, fin=0.3, fout=0.3)
        m.add('notif', 5.8, 0.6); m.add('notif', 8.0, 0.5); m.add('coin', 9.0, 0.3)
        m.add('elev_stop', STUCK, 1.0); m.add('spark', STUCK, 0.8); m.add('powerdown', STUCK + 0.1, 0.6); m.add('glitch', STUCK + 0.2, 0.5)
        m.add('gasp', STUCK + 0.3, 0.4); m.add('trombone', STUCK + 1.2, 0.35)
        for k in range(6):
            m.add('door_thud', 13.3 + k * 0.22 + (0.6 if k > 2 else 0), 0.35, rate=1.3)
        m.add('clock', 14.0, 0.35, length=6.0, loop=True, fout=0.6)
        m.add('swoosh', self.pass_t - 0.2, 0.6); m.add('levelup', self.pass_t - 0.1, 0.6)
        m.add('elev_ding', 21.0, 0.25, rate=0.7)
        m.add('amb_birds', self.top_t - 1.5, 0.5, length=self.DUR - self.top_t + 1.5, fin=1.5, fout=1)
        m.add('riser', self.top_t - 3.2, 0.4)
        m.add('boom', self.top_t + 0.65, 0.9); m.add('applause', self.top_t + 0.7, 0.5); m.add('confetti', self.top_t + 0.7, 0.6)
        m.add('swoosh', END, 0.6)
        for i in range(4):
            m.add('hit', END + 0.1 + i * 0.25, 0.45)

    def step_sfx(self, ch, t):
        return ('step_stone_a', 'step_stone_b') if ch.name == CN else ('step_gravel',)


if __name__ == '__main__':
    main(V, 'out3/07_the_shortcut.mp4')
