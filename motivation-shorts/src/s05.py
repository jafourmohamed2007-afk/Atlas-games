import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA
from toon import draw_face, face_of

Y, PH = 'YOU', 'YOUR PHONE'
TEA, PUR = hexrgb('#4DFFC3'), hexrgb('#8C6BFF')
COUCH, BELL, DESK, DOOR, DRAWER = 2.5, 6.5, 10.0, 15.5, -1.8
DING1, DING2, DING3 = 4.9, 13.0, 18.9
SCREEN = 20.5
THROW = 21.9
END = 27.2


def P_couch(T, s, t, f=1):
    x = s * G
    return make_skel((x, -42), 0.35, f, (0.6, 2.4), (0.7, 2.3), legs=((x + 46 * f, 0), (x + 36 * f, 0)), head_tilt=0.55 + 0.03 * math.sin(t * 3))


def P_curl(T, s, t, f=1):
    x = s * G
    c = 0.5 + 0.5 * math.sin(t * 6)
    return make_skel((x, -70), 0.02, f, (0.15, lerp(0.3, 2.7, c)), (0.1, 0.25), legs=((x + 11 * f, 0), (x - 9 * f, 0)), head_tilt=-0.05)


def P_read(T, s, t, f=1):
    x = s * G
    return make_skel((x, -70), 0.1, f, (0.9, 2.2), (0.8, 2.1), legs=((x + 9 * f, 0), (x - 8 * f, 0)), head_tilt=0.45)


def P_dragged(T, s, t, f=1):
    """pulled backwards, still reaching for what he wanted"""
    x = s * G
    k = math.sin(t * 25) * 1.5
    return make_skel((x, -64 + k), 0.45, f, (1.55, 1.6), (-1.3, -1.25), legs=((x + 26 * f, 0), (x + 4 * f, 0)), head_tilt=-0.1)


def P_pull(T, s, t, f=-1):
    x = s * G
    k = math.sin(t * 25)
    return make_skel((x, -62), -0.4, f, (-1.35 + 0.05 * k, -1.3), (-1.2, -1.15), legs=((x + 22 * f, 0), (x - 18 * f, 0)), head_tilt=0.1)


def P_ding(T, s, t, f=1):
    x = s * G
    w = math.sin(t * 14)
    return make_skel((x, -72 + 2 * abs(w)), -0.08, f, (2.6 + 0.4 * w, 2.9), (2.4 - 0.4 * w, 2.7), legs=((x + 13 * f, 0), (x - 13 * f, 0)), head_tilt=-0.2)


def P_throw(T, s, t, t0, f=-1):
    x = s * G
    k = ease(prog(t, t0, t0 + 0.35))
    return make_skel((x, -68), lerp(-0.2, 0.35, k), f, (lerp(-2.3, 1.9, k), lerp(-2.0, 2.0, k)), (0.2, 0.4), legs=((x + 16 * f, 0), (x - 16 * f, 0)), head_tilt=0.0)


def P_flung(t, t0):
    p = prog(t, t0, t0 + 0.55)
    x = lerp(COUCH * G - 30, DRAWER * G, p)
    y = lerp(-90, -40, p) - 120 * math.sin(math.pi * p)
    return P_air(x, y, -1, tuck=0.8 * math.sin(math.pi * p), reach=0.3)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'city'
    hook = 'HIS PHONE HAS OTHER PLANS'

    def make_cta(self):
        self.cta = CTA('save_nap', END + 2.6, TEA, 'SAVE THIS.', 'for the next time you reach for your phone', col2=None, seed=7)

    def setup(self):
        self.T = Terrain([('flat', 90)])
        y_path = [(0, COUCH), (1.8, COUCH), (3.3, BELL), (5.2, BELL), (6.9, COUCH), (8.9, COUCH), (11.6, DESK), (DING2 + 0.4, DESK),
                  (DING2 + 1.6, COUCH + 0.4), (16.2, COUCH + 0.4), (18.7, 11.6), (DING3 + 0.4, 11.6), (DING3 + 1.4, COUCH + 0.4),
                  (THROW - 0.5, COUCH + 0.4), (THROW, COUCH + 0.2), (23.0, COUCH + 0.2), (24.5, BELL), (40, BELL)]
        p_path = [(0, 0.4), (DING2 - 0.6, 0.4), (DING2, DESK - 1.6), (DING2 + 0.4, DESK - 1.6), (DING2 + 1.6, 0.9), (18.3, 0.9),
                  (DING3, 10.2), (DING3 + 0.4, 10.2), (DING3 + 1.4, 1.1), (40, 1.1)]
        self.chars = [
            Char(Y, TEA, 0, y_path,
                 [(0, AT(P_stand, ph=0)), (1.8, MOVE()), (3.3, CUSTOM(lambda t, t0, ch: P_curl(ch.T, ch.s(t), t))),
                  (DING1 + 0.1, CUSTOM(lambda t, t0, ch: P_stand(ch.T, ch.s(t), -1, t))), (5.2, MOVE()),
                  (6.9, CUSTOM(lambda t, t0, ch: P_couch(ch.T, ch.s(t), t))), (8.9, MOVE()),
                  (11.6, CUSTOM(lambda t, t0, ch: P_read(ch.T, ch.s(t), t))), (DING2 + 0.4, CUSTOM(lambda t, t0, ch: P_dragged(ch.T, ch.s(t), t))),
                  (DING2 + 1.6, CUSTOM(lambda t, t0, ch: P_couch(ch.T, ch.s(t), t))), (16.2, MOVE(lean=0.2, head=0.2)),
                  (DING3 + 0.3, CUSTOM(lambda t, t0, ch: P_prone_reach(ch.T, ch.s(t), 1))),
                  (DING3 + 1.4, CUSTOM(lambda t, t0, ch: P_couch(ch.T, ch.s(t), t))), (SCREEN + 0.9, GETUP(1)),
                  (THROW - 0.2, CUSTOM(lambda t, t0, ch: P_throw(ch.T, ch.s(t), t, THROW))), (THROW + 0.8, AT(P_stand)),
                  (23.0, MOVE()), (24.5, CUSTOM(lambda t, t0, ch: P_curl(ch.T, ch.s(t), t))), (25.6, CUSTOM(lambda t, t0, ch: P_flex(ch.T, ch.s(t), 1, t)))]),
            Char(PH, PUR, 1, p_path,
                 [(0, AT(P_stand, ph=1)), (DING1 - 0.3, CUSTOM(lambda t, t0, ch: P_ding(ch.T, ch.s(t), t))), (DING1 + 1.2, AT(P_stand)),
                  (DING2 - 0.6, MOVE(sprint=1)), (DING2, CUSTOM(lambda t, t0, ch: P_ding(ch.T, ch.s(t), t))),
                  (DING2 + 0.4, CUSTOM(lambda t, t0, ch: P_pull(ch.T, ch.s(t), t))), (DING2 + 1.6, AT(P_stand)),
                  (18.3, MOVE(sprint=1)), (DING3, CUSTOM(lambda t, t0, ch: P_kneel(ch.T, ch.s(t), 1, 0.2))),
                  (DING3 + 0.4, CUSTOM(lambda t, t0, ch: P_pull(ch.T, ch.s(t), t))), (DING3 + 1.4, AT(P_stand)),
                  (THROW + 0.15, CUSTOM(lambda t, t0, ch: P_flung(t, THROW + 0.15)))]),
        ]

    def cam_target(self, t):
        if t < SCREEN:
            return self.follow([Y, PH], t, maxsc=1.85, dy=-70)
        if t < THROW - 0.3:
            return self.follow([Y], t, zoom=2.3, dy=-60)
        if t < 23.0:
            return (COUCH * G - 40, -130, 1.8)
        return self.follow([Y], t, zoom=1.9, dy=-60)

    def sat(self, t):
        # the longer he scrolls, the greyer the room gets; locking the phone brings the colour back
        k = prog(t, 6.9, 8.9) * 0.25 + prog(t, DING2 + 1.6, 16.0) * 0.3 + prog(t, DING3 + 1.4, SCREEN) * 0.3
        return lerp(1.25 - k, 1.45, ease(prog(t, THROW + 0.6, THROW + 1.6)))

    # ---- room
    def world_extra(self, ctx, t, cam):
        ctx.rectangle(-900, -560, 2600, 560); ctx.set_source_rgb(0.08, 0.08, 0.15); ctx.fill()
        # window with the outside world (brightens once the phone is locked)
        dn = ease(prog(t, THROW + 0.6, THROW + 2.0))
        ctx.rectangle(470, -380, 200, 150)
        g = cairo.LinearGradient(0, -380, 0, -230)
        g.add_color_stop_rgb(0, *mix((0.05, 0.05, 0.15), (0.45, 0.75, 1), dn)); g.add_color_stop_rgb(1, *mix((0.1, 0.08, 0.2), (1, 0.85, 0.55), dn))
        ctx.set_source(g); ctx.fill()
        ctx.rectangle(470, -380, 200, 150); ctx.set_source_rgb(0.2, 0.16, 0.2); ctx.set_line_width(8); ctx.stroke()
        # wall clock that keeps jumping forward
        hrs = 0.0 + prog(t, 7.0, 8.9) * 2 + prog(t, DING2 + 1.6, 16.2) * 3 + prog(t, DING3 + 1.4, SCREEN) * 6
        ctx.arc(250, -350, 40, 0, 6.3); ctx.set_source_rgb(0.95, 0.94, 0.9); ctx.fill_preserve(); ctx.set_source_rgb(0.2, 0.16, 0.2); ctx.set_line_width(5); ctx.stroke()
        for (ln, a) in ((24, hrs / 12 * 2 * math.pi), (32, hrs * 2 * math.pi)):
            ctx.move_to(250, -350); ctx.line_to(250 + math.sin(a) * ln, -350 - math.cos(a) * ln); ctx.set_line_width(4); ctx.stroke()
        # door
        ctx.rectangle(DOOR * G, -230, 90, 230); ctx.set_source_rgb(0.42, 0.26, 0.16); ctx.fill()
        ctx.arc(DOOR * G + 14, -112, 5, 0, 6.3); ctx.set_source_rgb(0.95, 0.8, 0.3); ctx.fill()
        text(ctx, 'OUTSIDE', DOOR * G + 45, -250, 20, (0.8, 0.8, 0.85))

    def world_mid(self, ctx, t, cam):
        # couch
        x0 = COUCH * G - 60
        rrect(ctx, x0 - 10, -100, 150, 70, 16); ctx.set_source_rgb(0.55, 0.2, 0.3); ctx.fill()
        rrect(ctx, x0 - 20, -50, 170, 40, 12); ctx.set_source_rgb(0.65, 0.25, 0.35); ctx.fill()
        for lx in (x0 - 10, x0 + 125):
            ctx.rectangle(lx, -12, 10, 12); ctx.set_source_rgb(0.25, 0.15, 0.1); ctx.fill()
        # desk + book
        dx = DESK * G + 34
        ctx.rectangle(dx - 10, -78, 110, 12); ctx.set_source_rgb(0.4, 0.26, 0.15); ctx.fill()
        for lx in (dx - 6, dx + 86):
            ctx.rectangle(lx, -66, 10, 66); ctx.fill()
        if not (11.6 < t < DING2 + 0.5):
            rrect(ctx, dx + 20, -96, 56, 18, 3); ctx.set_source_rgb(0.25, 0.55, 0.9); ctx.fill()
        # drawer for the phone
        bx = DRAWER * G
        rrect(ctx, bx - 70, -96, 140, 96, 6); ctx.set_source_rgb(0.3, 0.2, 0.14); ctx.fill()
        rrect(ctx, bx - 60, -84, 120, 36, 4); ctx.set_source_rgb(0.36, 0.24, 0.16); ctx.fill()
        ctx.arc(bx, -66, 5, 0, 6.3); ctx.set_source_rgb(0.95, 0.8, 0.3); ctx.fill()
        if t > THROW + 0.75:
            k = back_out(prog(t, THROW + 0.75, THROW + 1.0))
            ctx.save(); ctx.translate(bx, -120); ctx.scale(k, k)
            ctx.arc(0, -14, 14, math.pi, 0); ctx.set_source_rgb(0.9, 0.9, 0.95); ctx.set_line_width(6); ctx.stroke()
            rrect(ctx, -20, -14, 40, 32, 6); ctx.set_source_rgb(1, 0.82, 0.25); ctx.fill()
            ctx.restore()
        # dumbbell on the floor when he's not holding it
        holding = 3.3 < t < DING1 + 0.1 or t > 24.5
        if not holding:
            self.dumbbell(ctx, BELL * G + 28, -8, 0)

    def dumbbell(self, ctx, x, y, a):
        ctx.save(); ctx.translate(x, y); ctx.rotate(a)
        ctx.rectangle(-22, -3, 44, 6); ctx.set_source_rgb(0.75, 0.75, 0.8); ctx.fill()
        for sx in (-24, 16):
            rrect(ctx, sx, -11, 8, 22, 3); ctx.set_source_rgb(0.2, 0.2, 0.25); ctx.fill()
        ctx.restore()

    def char_fx(self, ctx, t, ch, sk):
        if ch.name != Y:
            return
        hx, hy = sk['hA']
        if 3.3 < t < DING1 + 0.1 or t > 24.5:
            self.dumbbell(ctx, hx, hy, 0)
        if 11.6 < t < DING2 + 0.5:
            rrect(ctx, hx - 4, hy - 30, 46, 34, 3); ctx.set_source_rgb(0.25, 0.55, 0.9); ctx.fill()
        if self.scrolling(t):
            rg = cairo.RadialGradient(hx, hy, 0, hx, hy, 60)
            rg.add_color_stop_rgba(0, 0.6, 0.5, 1, 0.55); rg.add_color_stop_rgba(1, 0.6, 0.5, 1, 0)
            ctx.set_source(rg); ctx.arc(hx, hy, 60, 0, 6.3); ctx.fill()
            ctx.save(); ctx.translate(hx, hy); ctx.rotate(-0.3)
            rrect(ctx, -8, -13, 16, 26, 3); ctx.set_source_rgb(0.7, 0.65, 1); ctx.fill(); ctx.restore()

    def scrolling(self, t):
        return 7.0 < t < 8.9 or DING2 + 1.7 < t < 16.2 or DING3 + 1.5 < t < SCREEN + 0.9

    def world_front(self, ctx, t, cam):
        # the phone's head is a phone, with its own face on the screen
        ch = self.by[PH]
        col, glow, alpha = self.style(t, ch)
        if alpha < 0.02:
            return
        sk = self.pose(ch, t)
        hx, hy = self.toon_head(sk)
        lean = math.atan2(sk['neck'][0] - sk['hip'][0], sk['hip'][1] - sk['neck'][1])
        ctx.save(); ctx.translate(hx, hy); ctx.rotate(lean * 0.8)
        rrect(ctx, -46, -66, 92, 132, 16); ctx.set_source_rgb(0.12, 0.1, 0.18); ctx.fill()
        g = cairo.LinearGradient(0, -58, 0, 58)
        g.add_color_stop_rgb(0, 0.82, 0.86, 1); g.add_color_stop_rgb(1, 0.65, 0.6, 1)
        rrect(ctx, -38, -56, 76, 112, 10); ctx.set_source(g); ctx.fill()
        rrect(ctx, -12, -62, 24, 5, 2); ctx.set_source_rgb(0.05, 0.05, 0.08); ctx.fill()
        ctx.scale(0.62, 0.62)
        draw_face(ctx, 45, face_of(self.face(t, ch), t, 3.0, look=(0.5 * sk['facing'], 0)), t, turn=0.4 * sk['facing'])
        ctx.restore()
        # notification badges
        for t0, n in ((DING1 - 0.3, 1), (DING2 - 0.1, 12), (DING3 - 0.2, 99)):
            if t0 < t < t0 + 1.4:
                k = back_out(prog(t, t0, t0 + 0.2)) * (1 - prog(t, t0 + 1.2, t0 + 1.4))
                bx, by = hx + 48, hy - 70
                ctx.save(); ctx.translate(bx, by); ctx.scale(k, k)
                ctx.arc(0, 0, 30, 0, 6.3); ctx.set_source_rgb(1, 0.2, 0.3); ctx.fill()
                text(ctx, '+%d' % n, 0, 1, 26, (1, 1, 1))
                ctx.restore()

    def style(self, t, ch):
        if ch.name == PH:
            return ch.col, 1.1, 1.0 - prog(t, THROW + 0.6, THROW + 0.72)
        return ch.col, 1.0, 1.0

    def tag_alpha(self, t, ch):
        return prog(t, 0.8, 1.2)

    def shakes(self):
        return [(DING2 + 0.4, 6, 0.3), (DING3 + 0.35, 8, 0.3), (SCREEN, 9, 0.4), (THROW + 0.72, 9, 0.35)]

    def flashes(self):
        return [(SCREEN, 0.3), (THROW + 0.75, 0.3)]

    def mood_map(self):
        return {
            Y: [(0, 'grin'), (1.8, 'determined'), (3.3, 'strain'), (DING1 + 0.1, 'shock'), (5.2, 'smile'), (6.9, 'smug'), (8.9, 'determined'),
                (11.6, 'focus'), (DING2 + 0.1, 'shock'), (DING2 + 0.4, 'strain'), (DING2 + 1.6, 'tired'), (16.2, 'worried'), (DING3 + 0.3, 'shock'),
                (DING3 + 1.4, 'tired'), (SCREEN, 'shock'), (SCREEN + 0.9, 'angry'), (THROW + 0.8, 'determined'), (24.5, 'strain'), (25.6, 'grin')],
            PH: [(0, 'smug'), (DING1 - 0.3, 'grin'), (DING1 + 1.2, 'smug'), (DING2, 'shout'), (DING2 + 0.4, 'strain'), (DING2 + 1.6, 'laugh'),
                 (DING3, 'angry'), (DING3 + 1.4, 'smug'), (SCREEN + 0.9, 'shock'), (THROW, 'scared')],
        }

    def bubble(self, ctx, t, t0, t1, name, s):
        if not (t0 < t < t1 + 0.2):
            return
        a = prog(t, t0, t0 + 0.12) * (1 - prog(t, t1, t1 + 0.2))
        x, y = self.head_screen(t, name)
        x, y = clamp(x + 40, 280, 800), y - 200
        w = text_width(ctx, s, 36, FONT_B) + 50
        rrect(ctx, x - w / 2, y - 38, w, 76, 34); ctx.set_source_rgba(1, 1, 1, 0.95 * a); ctx.fill()
        ctx.move_to(x - 30, y + 36); ctx.line_to(x - 50, y + 70); ctx.line_to(x - 5, y + 36); ctx.close_path(); ctx.fill()
        text(ctx, s, x, y, 36, (0.2, 0.12, 0.05), a, font=FONT_B)

    def overlay(self, ctx, t):
        header(ctx, t, '1 GUY  ·  1 PHONE', 'WHO IS IN CONTROL?', until=SCREEN - 0.2)
        self.bubble(ctx, t, 0.8, 1.8, Y, 'today I get stuff done!')
        self.bubble(ctx, t, DING1 + 0.4, DING1 + 1.6, PH, 'psst... just 1 minute')
        fading_stamp(ctx, t, 7.6, 8.8, '2 HOURS LATER', W / 2, 400, 60, (1, 0.25, 0.3))
        self.bubble(ctx, t, DING2 + 0.1, DING2 + 1.4, PH, "you're missing out!!")
        fading_stamp(ctx, t, 15.0, 16.1, '5 HOURS LATER', W / 2, 400, 60, (1, 0.25, 0.3))
        self.bubble(ctx, t, 17.0, 18.3, Y, '*tiptoes*')
        self.bubble(ctx, t, DING3 + 0.1, DING3 + 1.2, PH, 'WHERE ARE YOU GOING?')
        if SCREEN < t < THROW:
            k = back_out(prog(t, SCREEN, SCREEN + 0.3)) * (1 - prog(t, THROW - 0.25, THROW))
            ctx.save(); ctx.translate(W / 2, 520); ctx.scale(k, k)
            rrect(ctx, -330, -120, 660, 240, 36); ctx.set_source_rgba(0.08, 0.06, 0.14, 0.95); ctx.fill_preserve()
            ctx.set_source_rgb(1, 0.25, 0.35); ctx.set_line_width(6); ctx.stroke()
            text(ctx, 'SCREEN TIME TODAY', 0, -62, 38, (0.85, 0.85, 0.95), font=FONT_B)
            text(ctx, '11h 52m', 0, 30, 120, (1, 0.3, 0.38), glow=(1, 0.2, 0.3))
            ctx.restore()
        fading_stamp(ctx, t, THROW + 0.75, THROW + 2.0, 'LOCKED.', W / 2, 400, 96, (1, 0.82, 0.25), rot=0.04)
        caption(ctx, t, 23.3, END - 0.2, 'YOUR LIFE', 330, 108, TEA, glow=TEA)
        caption(ctx, t, 23.8, END - 0.2, "isn't on that screen.", 440, 60, (1, 1, 1), font=FONT_B)
        end_card(ctx, t, END, ['WHO IS IN', 'CONTROL?'], None, 'drop your screen time below', title_col=TEA,
                 cast=[(PH, PUR, 'sleep'), (Y, TEA, 'flex')])

    def step_sfx(self, ch, t):
        return ('step_wood',)

    def audio(self, m):
        m.add('amb_city', 0, 0.3, length=self.DUR, loop=True, fin=1, fout=1)
        m.add('pop', 0.8, 0.6)
        m.add('grab', 3.3, 0.5)
        for k in range(3):
            m.add('bones', 3.6 + k * 0.5, 0.25)
        for t0 in (DING1 - 0.3, DING2 - 0.1, DING3 - 0.2):
            m.add('notif', t0, 0.9); m.add('notif', t0 + 0.25, 0.6); m.add('pop', t0 + 0.05, 0.6)
        m.add('thud', DING1 + 0.1, 0.4); m.add('swoosh', DING1 + 0.4, 0.4)
        m.add('slide', 6.9, 0.5)
        for tt in (7.2, 7.6, 8.0, 8.4, 14.8, 15.3, 15.8, 20.0):
            m.add('tick', tt, 0.35)
        m.add('clock', 7.5, 0.4, length=1.3, rate=2.0)
        m.add('pageflip', 11.8, 0.6); m.add('pageflip', 12.4, 0.5)
        m.add('grab', DING2 + 0.4, 0.6); m.add('scratch', DING2 + 0.45, 0.5); m.add('slide', DING2 + 0.5, 0.6, rate=0.8)
        m.add('clock', 14.9, 0.4, length=1.2, rate=2.2)
        m.add('steps', 16.4, 0.25, length=2.2)
        m.add('gasp', DING3 + 0.1, 0.5); m.add('thump', DING3 + 0.4, 0.7); m.add('slide', DING3 + 0.5, 0.6, rate=0.7)
        m.add('heartbeat', SCREEN, 0.9); m.add('boom', SCREEN, 0.5); m.add('glitch', SCREEN + 0.05, 0.4)
        m.add('swoosh', THROW + 0.15, 0.7); m.add('door_thud', THROW + 0.72, 0.8); m.add('zip', THROW + 0.9, 0.5); m.add('ding', THROW + 1.0, 0.6)
        m.add('levelup', THROW + 1.2, 0.5)
        m.add('amb_birds', THROW + 0.8, 0.5, length=self.DUR - THROW, fin=1.5, fout=1)
        m.add('grab', 24.5, 0.5); m.add('cheer2', 25.7, 0.4); m.add('sparkle', 25.7, 0.5)
        m.add('swoosh', END, 0.6)
        for i in range(2):
            m.add('pop', END + 0.7 + i * 0.22, 0.55, rate=1 + i * 0.07)


if __name__ == '__main__':
    main(V, 'out3/05_the_phone.mp4')
