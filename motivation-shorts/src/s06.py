import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA
from toon import toon_walk

D1, DK = 'DAY 1', 'DAY 1000'
BLU = hexrgb('#3DB8FF')
LX, RX = -190.0, 190.0
ACTS = [(1.0, 5.4, 'PUSH-UPS'), (5.6, 10.0, 'RUNNING'), (10.2, 14.6, 'READING'), (14.8, 19.2, 'SPEAKING')]
TW = 19.4                  # Day 1000 turns to the wall
CRACK, THRU, HAND, UP, BUMP = 20.9, 21.5, 22.0, 22.6, 23.3
END = 26.6


def pushup(x, f, d, shake=0.0):
    """plank on the floor; d = 0 arms straight, 1 chest down"""
    y = lerp(-46, -28, d) + shake
    sk = make_skel((x, y), 1.28, f, (0, 0), (0, 0), legs=((x - 70 * f, 0), (x - 66 * f, 0)), head_tilt=-0.9)
    for e, h, ox in (('eA', 'hA', 0), ('eB', 'hB', -6)):
        hand = (sk['neck'][0] + (4 + ox) * f, 0)
        el, hd = ik(sk['neck'], hand, Body.UARM, Body.FARM, -f)
        sk[e], sk[h] = el, hd
    return sk


def P_read(x, f, t, down=0.45):
    return make_skel((x, -70), 0.08, f, (0.9, 2.2), (0.8, 2.1), legs=((x + 9 * f, 0), (x - 8 * f, 0)), head_tilt=down)


def P_mic(x, f, t):
    w = math.sin(t * 5)
    return make_skel((x, -72), -0.05, f, (1.4, 2.6), (1.2 + 0.6 * w, 1.8 + 0.4 * w), legs=((x + 14 * f, 0), (x - 12 * f, 0)), head_tilt=-0.15)


def P_offer(x, f, t):
    return make_skel((x, -60), 0.5, f, (1.0, 1.15), (0.3, 0.8), legs=((x + 18 * f, 0), (x - 20 * f, 0)), head_tilt=0.3)


def P_bump(x, f, t, t0):
    k = back_out(prog(t, t0, t0 + 0.35))
    return make_skel((x, -70), 0.05, f, (lerp(0.3, 1.55, k), lerp(0.6, 1.6, k)), (0.1, 0.3), legs=((x + 12 * f, 0), (x - 10 * f, 0)), head_tilt=-0.1)


def l_pose(t, t0, ch):
    x, f = LX, 1
    a1, a2, a3, a4 = ACTS
    if t < a1[0]:
        return P_stand(ch.T, x / G, f, t)
    if t < a1[1]:
        if t < 2.7:
            d = 0.5 - 0.5 * math.cos(prog(t, 1.2, 2.6) * math.pi * 2)
            return pushup(x, f, d * 0.9, shake=1.5 * math.sin(t * 50))
        return lie_skel(x + 10, 0, f)
    if t < a2[1]:
        if t < 7.6:
            return toon_walk(x, 0, f, sprint=0.15, lean=0.2, dist=(t - a2[0]) * 70)
        return P_tired(ch.T, x / G, f, t)
    if t < a3[1]:
        if t < 11.9:
            return P_read(x, f, t, 0.45 + 0.4 * prog(t, 11.0, 11.9))
        return lie_skel(x + 10, 0, f)
    return P_cover(ch.T, x / G, f, t)


def r_pose(t, t0, ch):
    x, f = RX, -1
    a1, a2, a3, a4 = ACTS
    if t < a1[0]:
        return P_stand(ch.T, x / G, f, t)
    if t < a1[1]:
        d = 0.5 - 0.5 * math.cos((t - a1[0] - 0.2) * 2 * math.pi * 1.6)
        return pushup(x, f, d if t > a1[0] + 0.2 else 0)
    if t < a2[1]:
        return toon_walk(x, 0, f, sprint=0.9, dist=(t - a2[0]) * 260)
    if t < a3[1]:
        return P_read(x, f, t)
    return P_mic(x, f, t)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'night'
    hook = 'SAME PERSON. 999 DAYS APART.'

    def make_cta(self):
        self.cta = CTA('third_try', END + 2.6, BLU, 'DAY 1 STARTS NOW.', 'even if subscribing takes 3 tries', col2=None, seed=8)

    def setup(self):
        self.T = Terrain([('flat', 60)], start=-40)
        r_path = [(0, RX / G), (TW + 0.2, RX / G), (CRACK, 0.9), (THRU - 0.1, 0.9), (HAND, -2.6), (40, -2.6)]
        self.chars = [
            Char(D1, BLU, 1, [(0, LX / G), (40, LX / G)],
                 [(0, CUSTOM(l_pose)), (UP, GETUP(1)), (BUMP, CUSTOM(lambda t, t0, ch: P_bump(LX, 1, t, t0)))]),
            Char(DK, BLU, 0, r_path,
                 [(0, CUSTOM(r_pose)), (TW, CUSTOM(lambda t, t0, ch: P_stand(ch.T, RX / G, -1, t))), (TW + 0.2, MOVE()),
                  (CRACK, CUSTOM(lambda t, t0, ch: P_bump(ch.s(t) * G, -1, t, t0))), (THRU - 0.1, MOVE()),
                  (HAND, CUSTOM(lambda t, t0, ch: P_offer(ch.s(t) * G, -1, t))), (UP + 0.3, AT(P_stand, facing=-1)),
                  (BUMP, CUSTOM(lambda t, t0, ch: P_bump(ch.s(t) * G, -1, t, t0)))]),
        ]

    def act(self, t):
        for i, (a, b, n) in enumerate(ACTS):
            if a - 0.2 <= t < b + 0.2:
                return i
        return None

    def cam_target(self, t):
        if t < TW:
            return (0, -120, 1.42)
        if t < HAND:
            return (40, -130, 1.55)
        return (-120, -130, 1.9)

    def world_extra(self, ctx, t, cam):
        # left half stays cold and grey until Day 1000 reaches through
        k = 1 - ease(prog(t, UP, BUMP + 0.4))
        ctx.rectangle(-2000, -900, 2000, 1800); ctx.set_source_rgba(0.0, 0.0, 0.02, 0.55 * k); ctx.fill()
        g = cairo.RadialGradient(RX, -200, 20, RX, -200, 520)
        g.add_color_stop_rgba(0, 0.25, 0.6, 1, 0.22); g.add_color_stop_rgba(1, 0.2, 0.5, 1, 0)
        ctx.set_source(g); ctx.arc(RX, -200, 520, 0, 6.3); ctx.fill()
        i = self.act(t)
        if i == 1:
            # treadmill lines show who is really moving
            for side, x0, v in ((-1, LX, 70), (1, RX, 260)):
                for k2 in range(8):
                    xx = x0 + ((k2 * 40 + t * v * side) % 320) - 160
                    ctx.move_to(xx, 8); ctx.line_to(xx + 18, 8); ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(4); ctx.stroke()
        if i == 3:
            # spotlight on the right
            ctx.move_to(RX - 30, -700); ctx.line_to(RX + 30, -700); ctx.line_to(RX + 130, 0); ctx.line_to(RX - 130, 0); ctx.close_path()
            ctx.set_source_rgba(1, 0.95, 0.7, 0.12); ctx.fill()

    def world_mid(self, ctx, t, cam):
        # the divider between the two lives
        if t < THRU + 0.3:
            cr = prog(t, CRACK, CRACK + 0.15)
            br = prog(t, THRU - 0.15, THRU + 0.3)
            a = 1 - br
            ctx.rectangle(-4, -700, 8, 700); ctx.set_source_rgba(0.75, 0.85, 1, 0.8 * a); ctx.fill()
            for k in range(3):
                ctx.rectangle(-4 - k * 5, -700, 8 + k * 10, 700); ctx.set_source_rgba(0.5, 0.7, 1, 0.08 * a); ctx.fill()
            if cr > 0:
                r = random.Random(5)
                for k in range(9):
                    y0 = -120 + r.uniform(-20, 20)
                    ctx.move_to(0, y0)
                    x, y = 0, y0
                    for _ in range(4):
                        x += r.uniform(-1, 1) * 30 * cr; y += r.uniform(-1, 1) * 40 * cr
                        ctx.line_to(x, y)
                ctx.set_source_rgba(1, 1, 1, 0.9 * a); ctx.set_line_width(2.5); ctx.stroke()
            if br > 0:
                r = random.Random(9)
                for k in range(26):
                    ang = r.uniform(-math.pi, 0) - 0.0
                    sp = r.uniform(150, 420)
                    x = math.cos(ang) * sp * br * (1 if r.random() > 0.3 else -1)
                    y = -120 + math.sin(ang) * sp * br + 500 * br * br
                    ctx.save(); ctx.translate(x, min(y, -4)); ctx.rotate(r.uniform(0, 6) + br * 6)
                    ctx.move_to(-8, -5); ctx.line_to(9, -3); ctx.line_to(2, 8); ctx.close_path()
                    ctx.set_source_rgba(0.8, 0.9, 1, 0.8 * (1 - br * 0.6)); ctx.fill(); ctx.restore()
        i = self.act(t)
        # book stack grows on the right while reading
        if i == 2 or (t > ACTS[2][0] and t < TW):
            n = int(1 + 9 * prog(t, ACTS[2][0], ACTS[2][1]))
            for k in range(n):
                rrect(ctx, RX - 120 + (k % 2) * 4, -12 - k * 12, 60, 11, 2)
                ctx.set_source_rgb(*[(0.9, 0.3, 0.3), (0.3, 0.6, 0.95), (0.95, 0.8, 0.3), (0.4, 0.85, 0.5)][k % 4]); ctx.fill()
        # left: the single book ends up on his face
        if i == 2 and t > 11.9:
            rrect(ctx, LX + 70, -18, 46, 12, 2); ctx.set_source_rgb(0.3, 0.6, 0.95); ctx.fill()

    def world_front(self, ctx, t, cam):
        i = self.act(t)
        if i == 3:
            # audience on the right cheers; nobody on the left
            r = random.Random(2)
            for k in range(9):
                x = RX - 170 + k * 40 + r.uniform(-6, 6)
                hop = abs(math.sin(t * 8 + k)) * 8
                ctx.arc(x, 70 - hop, 15, 0, 6.3); ctx.set_source_rgb(0.05, 0.05, 0.1); ctx.fill()
                rrect(ctx, x - 16, 84 - hop, 32, 60, 8); ctx.fill()
                if k % 3 == 0:
                    ctx.move_to(x + 10, 80 - hop); ctx.line_to(x + 24, 46 - hop - 6 * math.sin(t * 9 + k)); ctx.set_source_rgb(0.05, 0.05, 0.1); ctx.set_line_width(6); ctx.stroke()

    def char_fx(self, ctx, t, ch, sk):
        i = self.act(t)
        hx, hy = sk['hA']
        if i == 2 and not (ch.name == D1 and t > 11.9):
            rrect(ctx, hx - (40 if sk['facing'] < 0 else 0), hy - 30, 42, 32, 3); ctx.set_source_rgb(0.3, 0.6, 0.95); ctx.fill()
        if i == 3 and ch.name == DK:
            rrect(ctx, hx - 5, hy - 34, 10, 30, 4); ctx.set_source_rgb(0.2, 0.2, 0.25); ctx.fill()
            ctx.arc(hx, hy - 38, 9, 0, 6.3); ctx.set_source_rgb(0.6, 0.6, 0.65); ctx.fill()

    def style(self, t, ch):
        if ch.name == D1:
            g = 0.55 * (1 - ease(prog(t, UP, BUMP + 0.3)))
            return gray(ch.col, g), 1 - 0.8 * g, 1.0
        return ch.col, 1.2, 1.0

    def tag_alpha(self, t, ch):
        return 0.0

    def shakes(self):
        return [(2.75, 6, 0.25), (THRU, 9, 0.4), (BUMP + 0.3, 7, 0.3)]

    def flashes(self):
        return [(THRU, 0.35), (BUMP + 0.3, 0.3)]

    def mood_map(self):
        a1, a2, a3, a4 = ACTS
        return {
            D1: [(0, 'worried'), (a1[0], 'strain'), (2.7, 'ko'), (a2[0], 'tired'), (7.6, 'tired'), (a3[0], 'focus'), (11.2, 'tired'), (11.9, 'sleep'),
                 (a4[0], 'scared'), (CRACK, 'shock'), (HAND + 0.2, 'hopeful'), (UP, 'smile'), (BUMP + 0.3, 'grin')],
            DK: [(0, 'focus'), (a1[0], 'determined'), (a2[0], 'focus'), (a3[0], 'smile'), (a4[0], 'grin'), (TW, 'worried'), (TW + 0.5, 'determined'),
                 (HAND, 'smile'), (BUMP + 0.3, 'grin')],
        }

    def overlay(self, ctx, t):
        header(ctx, t, 'SAME PERSON  ·  999 DAYS APART', 'DAY 1 or DAY 1000?', until=TW)
        if t < CRACK:
            a = prog(t, 0.4, 0.8) * (1 - prog(t, CRACK - 0.4, CRACK))
            text(ctx, 'DAY 1', 270, 300, 58, (0.7, 0.72, 0.8), a, stroke=6)
            text(ctx, 'DAY 1000', 810, 300, 58, BLU, a, glow=BLU, stroke=6)
        i = self.act(t)
        if i is not None:
            a0, a1_, name = ACTS[i]
            a = prog(t, a0, a0 + 0.2) * (1 - prog(t, a1_ - 0.1, a1_ + 0.2))
            text(ctx, name, W / 2, 390, 44, (1, 0.85, 0.5), a, stroke=5, scale=lerp(1.4, 1, ease_out(prog(t, a0, a0 + 0.25))))
            if i == 0:
                l = '1' if t > 2.2 else '0'
                r = str(min(50, int(prog(t, a0 + 0.3, a1_ - 0.2) * 50)))
                l2, r2 = 'push-up', 'push-ups'
            elif i == 1:
                l, r = '200m', '%.1f km' % (10 * prog(t, a0, a1_ - 0.3))
                l2, r2 = 'then stopped', 'easy pace'
            elif i == 2:
                l, r = '1 page', str(int(1 + 99 * prog(t, a0, a1_ - 0.3)))
                l2, r2 = 'zzz...', 'books read'
            else:
                l, r = '0', '%d' % int(500 * prog(t, a0, a1_ - 0.3))
                l2, r2 = 'confidence', 'people listening'
            text(ctx, l, 270, 1420, 92, (0.75, 0.75, 0.82), a, stroke=7)
            text(ctx, l2, 270, 1500, 38, (0.75, 0.75, 0.82), a, font=FONT_B, stroke=4)
            text(ctx, r, 810, 1420, 92, BLU, a, glow=BLU, stroke=7)
            text(ctx, r2, 810, 1500, 38, (1, 1, 1), a, font=FONT_B, stroke=4)
        caption(ctx, t, TW + 0.2, CRACK - 0.1, 'but wait...', 400, 70, (1, 1, 1), font=FONT_B)
        caption(ctx, t, HAND, END - 0.2, 'DAY 1000', 330, 104, BLU, glow=BLU)
        caption(ctx, t, HAND + 0.6, END - 0.2, 'was once Day 1 too.', 440, 62, (1, 1, 1), font=FONT_B)
        caption(ctx, t, BUMP + 0.5, END - 0.2, "you're only 999 days away.", 520, 50, (1, 0.85, 0.5), font=FONT_B)
        end_card(ctx, t, END, ['START', 'DAY 1', 'TODAY.'], None, 'what day are you on?', title_col=BLU,
                 cast=[(D1, gray(BLU, 0.3), 'cheer'), (DK, BLU, 'thumbs')])

    def step_sfx(self, ch, t):
        return ('step_gravel',) if t > TW else None

    def audio(self, m):
        a1, a2, a3, a4 = ACTS
        m.add('amb_night', 0, 0.35, length=self.DUR, loop=True, fin=1, fout=1)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.6)
        m.add('bones', 1.6, 0.4); m.add('gasp', 2.2, 0.4); m.add('thump', 2.75, 0.8); m.add('trombone', 3.0, 0.25)
        for k in range(14):
            m.add('tick', a1[0] + 0.5 + k * 0.62, 0.35, rate=1.2)
        for k in range(16):
            m.add('step_run', a2[0] + k * 0.26, 0.28, pan=0.5)
        for k in range(5):
            m.add('step_gravel', a2[0] + k * 0.42, 0.25, pan=-0.5)
        m.add('heartbeat', 7.7, 0.7); m.add('heartbeat', 8.5, 0.6)
        for k in range(6):
            m.add('pageflip', a3[0] + 0.3 + k * 0.7, 0.4, pan=0.4)
        m.add('snore', 12.0, 0.5)
        m.add('applause', a4[0] + 0.3, 0.55, length=a4[1] - a4[0], fin=0.5, fout=0.8); m.add('cheer', a4[0] + 1.5, 0.35)
        m.add('megaphone', a4[0] + 0.1, 0.12)
        m.add('aww', 16.5, 0.25)
        m.add('riser', TW, 0.4); m.add('glass', CRACK, 0.6); m.add('crumble', CRACK + 0.05, 0.4)
        m.add('glass', THRU, 0.9); m.add('boom', THRU, 0.7)
        m.add('grab', HAND + 0.4, 0.5); m.add('levelup', UP + 0.2, 0.6)
        m.add('hit', BUMP + 0.3, 0.7); m.add('sparkle', BUMP + 0.35, 0.6); m.add('cheer2', BUMP + 0.4, 0.45)
        m.add('amb_birds', UP, 0.4, length=self.DUR - UP, fin=1.5, fout=1)
        m.add('swoosh', END, 0.6)
        for i in range(2):
            m.add('pop', END + 0.7 + i * 0.22, 0.55, rate=1 + i * 0.07)


if __name__ == '__main__':
    main(V, 'out3/06_day1_vs_day1000.mp4')
