import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA
from toon import draw_toon, toon_walk

Y, DR = 'YOU', 'YOUR DREAM'
ORA, GLD = hexrgb('#FF8A3D'), hexrgb('#FFD23F')
# time loop: each morning is shorter than the last (the days blur together)
LOOPS = [(1.0, 4.8), (5.8, 3.9), (9.7, 3.3)]
L4 = 13.0                   # the 4th alarm
REACH = 13.55               # the hand stops in mid-air
SIT, STAND, POP = 16.3, 17.0, 17.4
WALK0, DOOR_T = 18.1, 22.4
END = 26.0
CLOCK = (262.0, -86.0)
BED_X0, BED_X1, BED_Y = -40.0, 215.0, -44.0
DOOR_X = 600.0


def day_of(t):
    for i, (ts, d) in enumerate(LOOPS):
        if t < ts + d - 0.4:
            return i + 1
    return 4


def loop_at(t):
    """(index, local time) of the loop playing at t, or (None, 0)"""
    for i, (ts, d) in enumerate(LOOPS):
        if ts <= t < ts + d:
            return i, t - ts
    return None, 0.0


def P_bed(t, reach=0.0):
    sk = lie_skel(95, BED_Y, 1)
    b = math.sin(t * 1.6)
    sk = skel_xform(sk, sk['hip'][0], sk['hip'][1], 0, 0, 0.8 * b)
    if reach > 0:
        n = sk['neck']
        rest = sk['hA']
        tgt = (lerp(rest[0], CLOCK[0] - 6, reach), lerp(rest[1], CLOCK[1] - 14 - 30 * math.sin(math.pi * reach) * 0.6, reach))
        sk['hA'] = tgt
        sk['eA'] = ((n[0] + tgt[0]) / 2, min(n[1], tgt[1]) - 22)
    return sk


def P_sit_edge(t):
    x = 175
    return make_skel((x, BED_Y - 6), 0.12, 1, (0.4, 0.9), (0.3, 0.8), legs=((x + 30, 0), (x + 20, 0)), head_tilt=0.25)


def P_up(t, t0):
    x = 190
    r = back_out(prog(t, t0, t0 + 0.45))
    return make_skel((x, -70), lerp(0.1, -0.05, r), 1, (lerp(0.2, 2.6, r), lerp(0.4, 2.9, r)), (lerp(-0.1, -2.6, r), lerp(0.2, -2.9, r)),
                     legs=((x + 12, 0), (x - 12, 0)), head_tilt=-0.2 * r)


def P_dream_pop(t):
    p = prog(t, POP, POP + 0.55)
    x = lerp(95, 255, p)
    y = lerp(-250, -70, p) - 120 * math.sin(math.pi * p)
    return P_air(x, y, 1, tuck=0.6 * math.sin(math.pi * p), reach=1 - p)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'city'
    hook = 'EVERY SNOOZE STEALS A DAY'

    def make_cta(self):
        self.cta = CTA('bell_stairs', END + 2.6, ORA, 'TURN ON THE BELL', 'your new alarm clock.', col2=None, seed=4)

    def setup(self):
        self.T = Terrain([('flat', 80)])
        self.chars = [
            Char(Y, ORA, 0, [(0, 4.75), (WALK0, 4.75), (DOOR_T, 15.6), (40, 15.6)],
                 [(0, CUSTOM(lambda t, t0, ch: P_bed(t, self.reach(t)))), (SIT, CUSTOM(lambda t, t0, ch: P_sit_edge(t))),
                  (STAND, CUSTOM(lambda t, t0, ch: P_up(t, STAND))), (WALK0, MOVE(lean=0.05)), (DOOR_T, AT(P_stand))]),
            Char(DR, GLD, 1, [(0, 6.4), (WALK0 + 0.15, 6.4), (DOOR_T + 0.2, 17.0), (40, 17.0)],
                 [(0, CUSTOM(lambda t, t0, ch: P_dream_pop(t))), (POP + 0.55, CUSTOM(lambda t, t0, ch: P_stand(ch.T, 6.4, 1, t))),
                  (WALK0 + 0.15, MOVE(sprint=0.2)), (DOOR_T + 0.2, AT(P_stand))]),
        ]

    # --- the snooze arm
    def reach(self, t):
        i, u = loop_at(t)
        if i is not None:
            return ease(prog(u, 0.45, 0.8)) * (1 - ease(prog(u, 1.0, 1.35)))
        if L4 <= t < SIT:
            return ease(prog(t, L4 + 0.3, REACH)) * 0.72 * (1 - ease(prog(t, 15.6, 16.2)))
        return 0.0

    def ringing(self, t):
        i, u = loop_at(t)
        if i is not None:
            return u < 0.85
        return L4 <= t < SIT + 0.2

    def clock_text(self, t):
        i, u = loop_at(t)
        if i is not None:
            d = LOOPS[i][1]
            if u < 1.6:
                return '6:00'
            k = ease(prog(u, 1.6, d - 0.9))
            m = int(lerp(6 * 60, 9 * 60 + 47, k))
            return '%d:%02d' % (m // 60, m % 60)
        if t < 1.0:
            return '5:59'
        return '6:00' if t < STAND + 1.5 else '6:01'

    def sat(self, t):
        # every snoozed morning drains the colour out of the world; getting up floods it back
        lost = sum(0.3 * ease(prog(t, ts + d - 1.0, ts + d - 0.4)) for ts, d in LOOPS)
        base = 1.25 - lost
        return lerp(base, 1.5, ease(prog(t, SIT, STAND + 0.4)))

    def dawn(self, t):
        return ease(prog(t, STAND, DOOR_T)) * 0.95

    def cam_target(self, t):
        if t < L4:
            return (170, -150, 1.65)
        if t < SIT:
            k = ease(prog(t, L4, REACH + 0.4))
            return (lerp(170, 215, k), lerp(-150, -110, k), lerp(1.65, 2.35, k))
        if t < WALK0:
            return (230, -140, 1.8)
        return self.follow([Y, DR], t, zoom=1.7, dy=-60)

    # --- room
    def world_extra(self, ctx, t, cam):
        cx, cy, sc = cam
        dn = self.dawn(t)
        wall = mix((0.07, 0.07, 0.13), (0.32, 0.24, 0.3), dn)
        ctx.rectangle(-900, -560, 2400, 560); ctx.set_source_rgb(*wall); ctx.fill()
        # window
        wx, wy, ww, wh = -10, -360, 190, 160
        g = cairo.LinearGradient(0, wy, 0, wy + wh)
        g.add_color_stop_rgb(0, *mix((0.02, 0.03, 0.1), (1.0, 0.62, 0.35), dn)); g.add_color_stop_rgb(1, *mix((0.08, 0.06, 0.2), (1.0, 0.85, 0.5), dn))
        ctx.rectangle(wx, wy, ww, wh); ctx.set_source(g); ctx.fill()
        ctx.arc(wx + 140 - 60 * dn, wy + 50 + 40 * dn, 18, 0, 6.3); ctx.set_source_rgb(*mix((0.9, 0.92, 1), (1, 0.9, 0.5), dn)); ctx.fill()
        ctx.rectangle(wx, wy, ww, wh); ctx.set_source_rgb(0.15, 0.12, 0.16); ctx.set_line_width(8); ctx.stroke()
        ctx.move_to(wx + ww / 2, wy); ctx.line_to(wx + ww / 2, wy + wh); ctx.move_to(wx, wy + wh / 2); ctx.line_to(wx + ww, wy + wh / 2); ctx.set_line_width(5); ctx.stroke()
        # calendar
        d = day_of(t)
        rrect(ctx, 330, -330, 110, 120, 8); ctx.set_source_rgb(0.95, 0.94, 0.9); ctx.fill()
        ctx.rectangle(330, -330, 110, 30); ctx.set_source_rgb(0.85, 0.2, 0.25); ctx.fill()
        text(ctx, 'DAY', 385, -315, 20, (1, 1, 1))
        text(ctx, str(d), 385, -255, 58, (0.15, 0.12, 0.16))
        # poster of the dream on the wall, fading each day
        fade = 1 - 0.25 * (d - 1) if t < SIT else 1.0
        rrect(ctx, 470, -350, 90, 120, 6); ctx.set_source_rgba(0.2, 0.18, 0.25, 1); ctx.fill()
        text(ctx, 'GOALS', 515, -330, 18, mix((0.5, 0.5, 0.55), GLD, fade))
        star_y = -280
        ctx.move_to(515, star_y - 26)
        for k in range(1, 11):
            a = -math.pi / 2 + k * math.pi / 5
            r = 26 if k % 2 == 0 else 11
            ctx.line_to(515 + math.cos(a) * r, star_y + math.sin(a) * r)
        ctx.close_path(); ctx.set_source_rgb(*mix((0.4, 0.4, 0.45), GLD, fade)); ctx.fill()
        # door
        op = ease(prog(t, DOOR_T - 1.0, DOOR_T - 0.2))
        ctx.rectangle(DOOR_X, -230, 90, 230); ctx.set_source_rgb(*mix((0.02, 0.02, 0.05), (1, 0.9, 0.6), op)); ctx.fill()
        if op > 0:
            lg = cairo.LinearGradient(DOOR_X, 0, DOOR_X - 380, 0)
            lg.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.45 * op); lg.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
            ctx.move_to(DOOR_X, -230); ctx.line_to(DOOR_X, 0); ctx.line_to(DOOR_X - 380, 0); ctx.line_to(DOOR_X - 140, -230); ctx.close_path()
            ctx.set_source(lg); ctx.fill()
        dw = 90 * (1 - 0.85 * op)
        ctx.rectangle(DOOR_X, -230, dw, 230); ctx.set_source_rgb(0.42, 0.26, 0.16); ctx.fill()
        ctx.arc(DOOR_X + dw - 14, -112, 5, 0, 6.3); ctx.set_source_rgb(0.95, 0.8, 0.3); ctx.fill()

    def world_mid(self, ctx, t, cam):
        # bed
        rrect(ctx, BED_X0 - 14, -150, 22, 150, 6); ctx.set_source_rgb(0.35, 0.22, 0.15); ctx.fill()
        ctx.rectangle(BED_X0, -40, BED_X1 - BED_X0, 26); ctx.set_source_rgb(0.35, 0.22, 0.15); ctx.fill()
        rrect(ctx, BED_X0, -62, BED_X1 - BED_X0, 26, 10); ctx.set_source_rgb(0.86, 0.88, 0.95); ctx.fill()
        for lx in (BED_X0 + 6, BED_X1 - 16):
            ctx.rectangle(lx, -16, 10, 16); ctx.set_source_rgb(0.3, 0.19, 0.12); ctx.fill()
        # nightstand + alarm clock
        ctx.rectangle(232, -62, 62, 62); ctx.set_source_rgb(0.3, 0.2, 0.14); ctx.fill()
        ring = self.ringing(t)
        ctx.save(); ctx.translate(*CLOCK)
        if ring:
            ctx.rotate(0.14 * math.sin(t * 70))
            rg = cairo.RadialGradient(0, 0, 10, 0, 0, 90); rg.add_color_stop_rgba(0, 1, 0.2, 0.2, 0.45); rg.add_color_stop_rgba(1, 1, 0.2, 0.2, 0)
            ctx.set_source(rg); ctx.arc(0, 0, 90, 0, 6.3); ctx.fill()
        for bx in (-14, 14):
            ctx.arc(bx, -26, 9, 0, 6.3); ctx.set_source_rgb(0.85, 0.2, 0.25); ctx.fill()
        rrect(ctx, -32, -22, 64, 44, 10); ctx.set_source_rgb(0.12, 0.12, 0.16); ctx.fill_preserve()
        ctx.set_source_rgb(0.85, 0.2, 0.25); ctx.set_line_width(4); ctx.stroke()
        late = self.clock_text(t) not in ('6:00', '5:59', '6:01')
        text(ctx, self.clock_text(t), 0, 1, 24, (1, 0.3, 0.3) if (late or ring) else (0.5, 1, 0.6), 1)
        ctx.restore()
        if ring:
            for k in range(3):
                a = -0.9 + k * 0.6 + 0.1 * math.sin(t * 30)
                r0 = 48 + (t * 90) % 16
                ctx.move_to(CLOCK[0] + math.cos(a) * r0, CLOCK[1] + math.sin(a) * r0)
                ctx.line_to(CLOCK[0] + math.cos(a) * (r0 + 18), CLOCK[1] + math.sin(a) * (r0 + 18))
                ctx.set_source_rgb(1, 0.4, 0.4); ctx.set_line_width(4); ctx.stroke()

    def world_front(self, ctx, t, cam):
        # blanket over the sleeper
        if t < SIT:
            rrect(ctx, BED_X0 + 8, -66, 130, 30, 12); ctx.set_source_rgb(0.25, 0.4, 0.75); ctx.fill()
        # the dream lives in a thought bubble and shrinks every snoozed morning
        if t < POP + 0.1:
            d = day_of(t)
            sz = [1.0, 0.75, 0.52, 0.34][d - 1]
            if t > SIT - 0.2:
                sz = lerp(0.34, 1.15, back_out(prog(t, SIT, POP)))
            cx_, cy_ = 95, -250
            col = gray(GLD, [0, 0.35, 0.6, 0.8][d - 1] * (1 - prog(t, SIT, POP)))
            for k, (dx, dy, r) in enumerate(((60, 150, 7), (75, 120, 11))):
                ctx.arc(cx_ + dx, cy_ + dy, r, 0, 6.3); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill()
            R = 95 * sz
            for (bx, by, br) in ((-0.6, 0.1, 0.55), (-0.2, -0.35, 0.6), (0.35, -0.3, 0.6), (0.65, 0.12, 0.5), (0, 0.3, 0.6)):
                ctx.new_sub_path(); ctx.arc(cx_ + bx * R, cy_ + by * R, br * R, 0, 6.3)
            ctx.set_source_rgba(1, 1, 1, 0.93); ctx.fill()
            if t < POP:
                ctx.save(); ctx.translate(cx_, cy_ + 45 * sz); ctx.scale(0.42 * sz, 0.42 * sz)
                sk = toon_walk(t * 90 % 400 - 200 + 200, 0, 1, sprint=0.8)
                sk = skel_xform(sk, 0, 0, 0, -sk['hip'][0], 0)
                draw_toon(ctx, sk, col, face='grin' if d < 3 else 'sad', t=t)
                ctx.restore()
            if t > POP - 0.05:
                from finale import burst
                burst(ctx, cx_, cy_, 120 * ease_out(prog(t, POP - 0.05, POP + 0.15)), fill=GLD, alpha=1 - prog(t, POP + 0.05, POP + 0.15))

    def char_fx(self, ctx, t, ch, sk):
        if ch.name == Y and t < SIT and not self.ringing(t) and self.reach(t) < 0.05:
            hx, hy = sk['head']
            for k in range(3):
                p = ((t * 0.5) + k / 3) % 1
                text(ctx, 'z', hx + 30 + p * 40, hy - 50 - p * 70, int(16 + 14 * p), (0.8, 0.85, 1), (1 - p) * 0.85)

    def style(self, t, ch):
        if ch.name == DR:
            return ch.col, 1.2, 1.0 if t > POP else 0.0
        return ch.col, 1.0, 1.0

    def tag_alpha(self, t, ch):
        if ch.name == DR:
            return prog(t, POP + 0.6, POP + 0.9)
        return prog(t, 0.6, 1.0) * (1 - prog(t, 1.4, 1.8)) + prog(t, WALK0, WALK0 + 0.3)

    def shakes(self):
        out = []
        for ts, d in LOOPS:
            out += [(ts + 0.82, 6, 0.25)]
        return out + [(STAND + 0.05, 9, 0.35), (POP + 0.1, 7, 0.3)]

    def flashes(self):
        return [(STAND + 0.05, 0.35)] + [(ts + d - 0.05, 0.25) for ts, d in LOOPS]

    def mood_map(self):
        m = [(0, 'sleep')]
        for ts, d in LOOPS:
            m += [(ts, 'annoyed'), (ts + 0.95, 'sleep'), (ts + d - 1.4, 'shock'), (ts + d - 0.7, 'sad')]
        m += [(L4, 'annoyed'), (REACH, 'worried'), (15.0, 'hopeful'), (SIT, 'determined'), (STAND, 'grin'), (WALK0, 'proud')]
        return {Y: m, DR: [(0, 'grin'), (WALK0, 'smile')]}

    def bubble_txt(self, ctx, t, t0, t1, s, x, y, size=36):
        if not (t0 < t < t1 + 0.2):
            return
        a = prog(t, t0, t0 + 0.12) * (1 - prog(t, t1, t1 + 0.2))
        w = text_width(ctx, s, size, FONT_B) + 50
        rrect(ctx, x - w / 2, y - 36, w, 72, 30); ctx.set_source_rgba(1, 1, 1, 0.95 * a); ctx.fill()
        text(ctx, s, x, y, size, (0.2, 0.12, 0.05), a, font=FONT_B)

    def overlay(self, ctx, t):
        header(ctx, t, '1 ALARM  ·  EVERY MORNING', "WHY CAN'T HE GET UP?", counter=('DAY %d' % day_of(t), (1, 0.7, 0.45)), until=SIT)
        lines = ['"5 more minutes..."', '"ok... just 5 more"', '"tomorrow. for real."']
        for i, (ts, d) in enumerate(LOOPS):
            self.bubble_txt(ctx, t, ts + 1.0, ts + 2.0, lines[i], 430, 1150)
            fading_stamp(ctx, t, ts + d - 1.4, ts + d - 0.4, ['LATE. AGAIN.', 'GYM: SKIPPED', 'DREAM: FADING'][i], W / 2, 420, 58, (1, 0.25, 0.3))
        caption(ctx, t, REACH + 0.3, SIT - 0.1, 'WHAT IF TODAY...', 400, 74, (1, 1, 1), glow=(1, 0.6, 0.4))
        caption(ctx, t, REACH + 1.0, SIT - 0.1, "you didn't?", 500, 64, ORA, font=FONT_B)
        caption(ctx, t, POP + 0.5, DOOR_T - 0.6, 'YOUR DREAM', 380, 92, GLD, glow=GLD)
        caption(ctx, t, POP + 1.1, DOOR_T - 0.6, 'was waiting for you to wake up.', 480, 50, font=FONT_B)
        caption(ctx, t, DOOR_T - 0.3, END - 0.2, "DON'T SNOOZE", 380, 104, ORA, glow=ORA)
        caption(ctx, t, DOOR_T + 0.2, END - 0.2, 'YOUR LIFE.', 500, 104, (1, 1, 1), glow=(1, 0.8, 0.5))
        end_card(ctx, t, END, ['WHAT TIME', 'DID YOU', 'WAKE UP?'], None, 'be honest in the comments', title_col=(1, 0.8, 0.55),
                 cast=[(Y, ORA, 'cheer'), (DR, GLD, 'jump')])

    def step_sfx(self, ch, t):
        return ('step_wood',)

    def audio(self, m):
        m.add('amb_night', 0, 0.35, length=STAND, fin=0.5, fout=1.0)
        m.add('snore', 0.2, 0.5)
        for i, (ts, d) in enumerate(LOOPS):
            m.add('alarm', ts, 0.7, length=0.85, fout=0.1, rate=1 + 0.05 * i)
            m.add('swoosh', ts + 0.55, 0.4); m.add('hit', ts + 0.82, 0.8); m.add('thud', ts + 0.85, 0.5)
            m.add('snore', ts + 1.2, 0.45)
            m.add('clock', ts + 1.6, 0.45, length=d - 2.4, rate=2.2, fin=0.1, fout=0.2)
            m.add('gasp', ts + d - 1.4, 0.45)
            m.add('scratch', ts + d - 0.15, 0.5); m.add('glitch', ts + d - 0.1, 0.4); m.add('pageflip', ts + d - 0.4, 0.6)
        m.add('alarm', L4, 0.7, length=SIT - L4 + 0.2, loop=True, fin=0.05, fout=0.3)
        m.add('heartbeat', REACH, 0.8); m.add('heartbeat', REACH + 0.8, 0.8); m.add('heartbeat', REACH + 1.6, 0.9)
        m.add('riser', 14.3, 0.5)
        m.add('creak', SIT, 0.5)
        m.add('boom', STAND + 0.05, 0.8); m.add('levelup', STAND + 0.1, 0.6)
        m.add('sparkle', POP, 0.7); m.add('pop', POP, 0.8); m.add('jump', POP, 0.5); m.add('thump', POP + 0.55, 0.6)
        m.add('door_creak', DOOR_T - 1.0, 0.6)
        m.add('amb_birds', DOOR_T - 1.2, 0.55, length=self.DUR - DOOR_T + 1.2, fin=1.5, fout=1)
        m.add('chime', DOOR_T + 0.2, 0.5)
        m.add('swoosh', END, 0.6)
        for i in range(2):
            m.add('pop', END + 0.7 + i * 0.22, 0.55, rate=1 + i * 0.07)


if __name__ == '__main__':
    main(V, 'out3/02_the_snooze_loop.mp4')
