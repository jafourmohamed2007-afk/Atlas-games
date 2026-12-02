import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

C, J, GS, CF = 'YOU', 'JEALOUSY', 'GOSSIP', 'COMFORT'
CYA, GRN, ORG, PUR = hexrgb('#33E1FF'), hexrgb('#9BE15D'), hexrgb('#FFA94D'), hexrgb('#B98CFF')
RIM = -330.0                 # top of the pit
WALL = 430.0                 # right wall x
TRY1, YANK1 = 2.2, 4.2
TRY2, YANK2 = 5.6, 7.7
BUILD0, BUILD1 = 11.2, 14.6
CLIMB0, OUT = 14.9, 17.3
LOWER, HELP1, HELP2 = 18.6, 20.0, 21.8
END = 25.4


def P_climb(x, y, t, f=1):
    """on the wall / ladder: hands up on the rungs, knees bent, alternating"""
    p = math.sin(t * 9)
    sk = make_skel((x, y), -0.05, f, (2.75 + 0.25 * p, 3.05), (2.75 - 0.25 * p, 3.05),
                   legang=((0.55 + 0.4 * p, -0.9 - 0.5 * p), (0.55 - 0.4 * p, -0.9 + 0.5 * p)), head_tilt=-0.35)
    return sk


def P_fall(x, y, u, f=1):
    return make_skel((x, y), -0.3 - 0.4 * u, f, (2.6, 2.9), (2.2, 2.6), legang=((0.6, -0.4), (0.2, -0.3)), head_tilt=-0.6)


def P_grab_up(x, t, f=1, y=0.0):
    k = math.sin(t * 18)
    return make_skel((x, y - 70), -0.12, f, (2.85 + 0.08 * k, 3.1), (2.65 - 0.08 * k, 3.0), legs=((x + 14 * f, y), (x - 12 * f, y)), head_tilt=-0.5)


def P_at(x, y, f=1, t=0.0, lean=0.03):
    return make_skel((x, y - 70 + 1.5 * math.sin(t * 3)), lean, f, (-0.15, 0.1), (0.15, 0.25), legs=((x + 9 * f, y), (x - 7 * f, y)))


def P_hammer(x, t, f=1):
    k = abs(math.sin(t * 7))
    return make_skel((x, -46), 0.75, f, (lerp(2.2, 0.9, k), lerp(2.4, 1.0, k)), (0.9, 1.4), legang=((0.1, -1.6), (-0.15, -1.6)), head_tilt=0.3)


def P_reach_down(x, y, t, f=-1):
    return make_skel((x, y - 50), 0.95, f, (1.55, 1.2), (1.35, 1.2), legs=((x - 10 * f, y), (x - 32 * f, y)), head_tilt=0.4)


def P_lounge(x, t, f=1):
    return make_skel((x, -9), -1.2, f, (-1.2, -2.4), (-1.0, -2.3), legs=((x - 60 * f, 0), (x - 56 * f, 0)), head_tilt=0.1)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'night'
    hook = "THEY WON'T LET HIM LEAVE"

    def make_cta(self):
        self.cta = CTA('quiet_sub', END + 2.6, CYA, 'CLIMB QUIETLY.', 'subscribe & leave the bucket', col2=None, seed=11)

    def setup(self):
        self.T = Terrain([('flat', 60)], start=-40)
        cx = WALL - 30
        self.chars = [
            Char(C, CYA, 0, [(0, 5.5), (1.6, 5.5), (TRY1, cx / G), (8.6, cx / G), (9.6, 7.0), (BUILD0 - 0.5, 7.0), (BUILD0, (WALL - 70) / G),
                             (CLIMB0, (WALL - 70) / G), (CLIMB0 + 0.3, (WALL - 36) / G), (OUT, (WALL - 36) / G), (OUT + 0.6, (WALL + 70) / G), (40, (WALL + 70) / G)],
                 [(0, AT(P_stand, ph=0)), (1.6, MOVE()), (TRY1, CUSTOM(self.c_try)), (9.0, AT(P_tired)), (9.6, SIT(1)),
                  (BUILD0 - 0.5, MOVE()), (BUILD0, CUSTOM(lambda t, t0, ch: P_hammer(ch.s(t) * G, t))), (CLIMB0, CUSTOM(self.c_climb)),
                  (OUT + 0.6, CUSTOM(lambda t, t0, ch: victory_skel((WALL + 70), RIM, -1, back_out(prog(t, t0, t0 + 0.4))))),
                  (LOWER, CUSTOM(lambda t, t0, ch: P_reach_down(WALL + 40, RIM, t))), (HELP2 + 1.6, CUSTOM(lambda t, t0, ch: P_at(WALL + 70, RIM, -1, t)))]),
            Char(J, GRN, 1, [(0, 3.2), (3.6, 3.2), (YANK1 - 0.1, (WALL - 70) / G), (YANK2 + 0.6, (WALL - 70) / G), (YANK2 + 1.6, (WALL - 210) / G), (CLIMB0 - 0.6, (WALL - 210) / G), (CLIMB0, (WALL - 95) / G), (40, (WALL - 95) / G)],
                 [(0, CUSTOM(lambda t, t0, ch: P_phone(ch.T, ch.s(t), 1, t, sitting=True))), (3.6, MOVE(sprint=0.6)),
                  (YANK1 - 0.1, CUSTOM(lambda t, t0, ch: P_grab_up(ch.s(t) * G, t))), (YANK1 + 0.6, AT(P_shout)),
                  (YANK2 - 0.4, CUSTOM(lambda t, t0, ch: P_grab_up(ch.s(t) * G, t))), (YANK2 + 0.6, MOVE()),
                  (BUILD0, CUSTOM(lambda t, t0, ch: P_shout(ch.T, ch.s(t), 1, t))), (CLIMB0 - 0.6, MOVE()), (CLIMB0, CUSTOM(lambda t, t0, ch: P_grab_up(ch.s(t) * G, t))),
                  (OUT, AT(P_stand)), (LOWER + 0.6, CUSTOM(self.j_climb))]),
            Char(GS, ORG, 2, [(0, 1.0), (TRY2 + 0.8, 1.0), (YANK2 - 0.3, (WALL - 130) / G), (YANK2 + 0.7, (WALL - 130) / G), (YANK2 + 1.7, (WALL - 290) / G), (HELP1, (WALL - 290) / G), (HELP1 + 0.4, (WALL - 90) / G), (40, (WALL - 90) / G)],
                 [(0, AT(P_shout)), (TRY2 + 0.8, MOVE(sprint=0.6)), (YANK2 - 0.3, CUSTOM(lambda t, t0, ch: P_grab_up(ch.s(t) * G, t))),
                  (YANK2 + 0.7, MOVE()), (YANK2 + 1.7, CUSTOM(lambda t, t0, ch: P_shout(ch.T, ch.s(t), 1, t))), (OUT, AT(P_stand)), (HELP1, MOVE()), (HELP1 + 0.4, CUSTOM(self.g_climb))]),
            Char(CF, PUR, 3, [(0, 1.4), (40, 1.4)],
                 [(0, CUSTOM(lambda t, t0, ch: P_lounge(ch.s(t) * G, t)))]),
        ]

    # climbing out by hand (fails twice)
    def c_try(self, t, t0, ch):
        x = WALL - 30
        for (a, yk, top) in ((TRY1, YANK1, -200), (TRY2, YANK2, -260)):
            if a <= t < yk + 0.6:
                if t < yk:
                    y = lerp(-70, top, ease(prog(t, a, yk)))
                    return P_climb(x, y, t)
                u = prog(t, yk, yk + 0.5)
                return P_fall(x - 10, lerp(top, -40, u ** 2), u)
            if yk + 0.6 <= t < (TRY2 if a == TRY1 else 99):
                return lie_skel(x - 60, 0, -1) if t < yk + 1.1 else P_at(x, 0, -1, t)
        return P_at(x, 0, -1, t)

    def c_climb(self, t, t0, ch):
        x = WALL - 36
        y = lerp(-70, RIM - 70, ease(prog(t, CLIMB0 + 0.3, OUT)))
        return P_climb(x, y, t)

    def j_climb(self, t, t0, ch):
        x = WALL - 36
        if t < LOWER + 0.6 + 1.5:
            return P_climb(x, lerp(-70, RIM - 60, ease(prog(t, LOWER + 0.6, LOWER + 2.1))), t)
        return P_at(WALL + 140, RIM, -1, t)

    def g_climb(self, t, t0, ch):
        x = WALL - 36
        if t < HELP1 + 0.4 + 1.5:
            return P_climb(x, lerp(-70, RIM - 60, ease(prog(t, HELP1 + 0.4, HELP1 + 1.9))), t)
        return P_at(WALL + 205, RIM, -1, t)

    def ladder_n(self, t):
        return int(8 * prog(t, BUILD0 + 0.3, BUILD1))

    def sat(self, t):
        return lerp(0.95, 1.45, ease(prog(t, OUT, OUT + 1.0)))

    def dawn(self, t):
        return ease(prog(t, OUT - 0.5, OUT + 1.5)) * 0.85

    def cam_target(self, t):
        if t < CLIMB0:
            return (220, -170, 1.55)
        if t < OUT + 0.6:
            return (WALL - 40, lerp(-200, RIM - 60, ease(prog(t, CLIMB0, OUT))), 1.7)
        if t < LOWER:
            return (WALL + 40, RIM - 80, 1.85)
        if t < HELP2 + 1.0:
            return (WALL - 10, -250, 1.4)
        return (WALL + 120, RIM - 60, 1.6)

    def world_extra(self, ctx, t, cam):
        # pit walls: dark inside, light up on the rim
        ctx.rectangle(-700, RIM, 700 + WALL, -RIM); ctx.set_source_rgb(0.05, 0.04, 0.09); ctx.fill()
        for k in range(30):
            r = random.Random(k)
            ctx.arc(r.uniform(-600, WALL), r.uniform(RIM + 20, -10), r.uniform(6, 22), 0, 6.3); ctx.set_source_rgba(0.1, 0.08, 0.15, 1); ctx.fill()
        # the light far above
        g = cairo.LinearGradient(0, RIM - 300, 0, RIM + 200)
        g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.0); g.add_color_stop_rgba(0.6, 1, 0.85, 0.5, 0.14); g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
        ctx.rectangle(-700, RIM - 300, 700 + WALL, 500); ctx.set_source(g); ctx.fill()

    def world_mid(self, ctx, t, cam):
        # right wall + the outside ground on the rim
        ctx.rectangle(WALL, RIM, 900, 900); ctx.set_source_rgb(0.12, 0.1, 0.16); ctx.fill()
        ctx.rectangle(WALL, RIM - 6, 900, 10); ctx.set_source_rgb(*mix((0.4, 0.4, 0.5), (0.5, 0.85, 0.4), self.dawn(t))); ctx.fill()
        ctx.rectangle(-700, RIM - 6, 120, 10); ctx.fill()
        ctx.rectangle(-720, RIM, 140, 700); ctx.set_source_rgb(0.12, 0.1, 0.16); ctx.fill()
        # the ladder, plank by plank
        n = self.ladder_n(t)
        if n > 0 and t < 40:
            lx = WALL - 36
            top = -n * 44 if t < BUILD1 else RIM - 20
            for sx in (-24, 24):
                ctx.rectangle(lx + sx - 4, top, 8, -top); ctx.set_source_rgb(0.65, 0.45, 0.25); ctx.fill()
            rungs = n if t < BUILD1 else 8
            for k in range(rungs):
                y = -20 - k * (44 if t < BUILD1 else (-RIM) / 8)
                ctx.rectangle(lx - 26, y - 4, 52, 8); ctx.set_source_rgb(0.75, 0.55, 0.3); ctx.fill()
        # loose planks pile while building
        if t < BUILD1:
            for k in range(max(0, 8 - n)):
                ctx.save(); ctx.translate(250 + k * 6, -6 - k * 7); ctx.rotate(0.1 * (k % 3 - 1))
                ctx.rectangle(-40, -4, 80, 8); ctx.set_source_rgb(0.6, 0.42, 0.24); ctx.fill(); ctx.restore()
        # comfort's pillow
        rrect(ctx, -30, -20, 70, 22, 10); ctx.set_source_rgb(0.85, 0.8, 0.95); ctx.fill()

    def char_fx(self, ctx, t, ch, sk):
        if ch.name == C and BUILD0 < t < BUILD1:
            hx, hy = sk['hA']
            ctx.save(); ctx.translate(hx, hy); ctx.rotate(-0.6 + 0.8 * abs(math.sin(t * 7)))
            ctx.rectangle(-3, -30, 6, 34); ctx.set_source_rgb(0.5, 0.35, 0.2); ctx.fill()
            rrect(ctx, -12, -38, 24, 12, 3); ctx.set_source_rgb(0.6, 0.6, 0.65); ctx.fill(); ctx.restore()

    def style(self, t, ch):
        if ch.name == CF and t > OUT + 1:
            g = prog(t, HELP2, HELP2 + 0.8) * 0.6
            return gray(ch.col, g), 1 - g, 1.0
        return ch.col, 1.0, 1.0

    def tag_alpha(self, t, ch):
        return prog(t, 0.6, 1.0)

    def shakes(self):
        return [(YANK1 + 0.5, 8, 0.3), (YANK2 + 0.5, 9, 0.3), (OUT + 0.6, 9, 0.4)]

    def flashes(self):
        return [(OUT + 0.6, 0.4)]

    def mood_map(self):
        return {
            C: [(0, 'hopeful'), (TRY1, 'determined'), (YANK1, 'shock'), (YANK1 + 0.6, 'ko'), (YANK1 + 1.1, 'sad'), (TRY2, 'strain'), (YANK2, 'shock'),
                (YANK2 + 0.6, 'ko'), (9.0, 'tired'), (9.6, 'sad'), (10.6, 'think'), (BUILD0 - 0.5, 'determined'), (BUILD0, 'focus'),
                (CLIMB0, 'strain'), (OUT + 0.6, 'grin'), (LOWER - 0.6, 'think'), (LOWER, 'smile'), (HELP2, 'grin')],
            J: [(0, 'smug'), (3.6, 'angry'), (YANK1 + 0.6, 'laugh'), (YANK2 + 0.6, 'laugh'), (BUILD0, 'laugh'), (CLIMB0, 'angry'), (OUT, 'shock'),
                (LOWER, 'worried'), (LOWER + 0.6, 'strain'), (LOWER + 2.2, 'grin')],
            GS: [(0, 'shout'), (TRY2 + 0.8, 'angry'), (YANK2 + 0.7, 'shout'), (OUT, 'shock'), (HELP1 + 0.4, 'strain'), (HELP1 + 1.9, 'grin')],
            CF: [(0, 'sleep'), (5.0, 'smug'), (9.4, 'smile'), (OUT, 'sleep'), (HELP2, 'sad')],
        }

    def bubble(self, ctx, t, t0, t1, name, s):
        if not (t0 < t < t1 + 0.2):
            return
        a = prog(t, t0, t0 + 0.12) * (1 - prog(t, t1, t1 + 0.2))
        x, y = self.head_screen(t, name)
        x, y = clamp(x, 280, 800), y - 170
        w = text_width(ctx, s, 34, FONT_B) + 50
        rrect(ctx, x - w / 2, y - 36, w, 72, 32); ctx.set_source_rgba(1, 1, 1, 0.95 * a); ctx.fill()
        text(ctx, s, x, y, 34, (0.2, 0.12, 0.05), a, font=FONT_B)

    def overlay(self, ctx, t):
        header(ctx, t, '4 PEOPLE  ·  1 PIT', "WHY CAN'T HE GET OUT?", until=OUT)
        self.bubble(ctx, t, YANK1 + 0.6, YANK1 + 1.6, J, 'where do YOU think you\'re going?')
        self.bubble(ctx, t, YANK2 + 0.7, YANK2 + 1.8, GS, "you'll never make it")
        fading_stamp(ctx, t, YANK2 + 0.5, YANK2 + 1.6, 'PULLED BACK DOWN.', W / 2, 400, 56, (1, 0.25, 0.3))
        self.bubble(ctx, t, 9.6, 10.8, CF, "stay... it's cozy here")
        caption(ctx, t, 10.2, BUILD0 - 0.1, "it's not the climb.", 330, 66, (1, 1, 1), font=FONT_B)
        caption(ctx, t, 10.8, BUILD0 - 0.1, "it's the people pulling you down.", 410, 46, (1, 0.8, 0.6), font=FONT_B)
        caption(ctx, t, BUILD0 + 0.3, CLIMB0 - 0.1, 'SO HE STOPPED ARGUING', 330, 64, CYA, glow=CYA)
        caption(ctx, t, BUILD0 + 1.0, CLIMB0 - 0.1, 'and started building.', 420, 56, (1, 1, 1), font=FONT_B)
        fading_stamp(ctx, t, OUT + 0.6, LOWER - 0.4, 'OUT.', W / 2, 400, 120, (0.4, 1, 0.6), rot=0.04)
        caption(ctx, t, LOWER + 0.1, HELP2 - 0.1, 'then he did something they never did...', 330, 44, (1, 1, 1), font=FONT_B)
        caption(ctx, t, HELP2 + 0.2, END - 0.2, "DON'T PULL PEOPLE DOWN.", 330, 66, CYA, glow=CYA)
        caption(ctx, t, HELP2 + 0.8, END - 0.2, 'pull them up.', 430, 74, (1, 0.9, 0.6), font=FONT_B)
        end_card(ctx, t, END, ['WHO IS IN', 'YOUR BUCKET?'], None, 'tag someone who pulled you up', title_col=CYA,
                 cast=[(CF, PUR, 'sleep'), (GS, ORG, 'clap'), (J, GRN, 'clap'), (C, CYA, 'flag')])

    def step_sfx(self, ch, t):
        return ('step_gravel',)

    def audio(self, m):
        m.add('amb_cave', 0, 0.5, length=OUT + 0.5, loop=True, fin=0.5, fout=1)
        m.add('typing', 0.3, 0.2, length=2.0)
        for a, yk in ((TRY1, YANK1), (TRY2, YANK2)):
            for k in range(int((yk - a) / 0.35)):
                m.add('grab', a + 0.2 + k * 0.35, 0.25, rate=random.Random(k).uniform(0.9, 1.2))
            m.add('grab', yk - 0.05, 0.6); m.add('scratch', yk, 0.5); m.add('whoosh', yk + 0.05, 0.5)
            m.add('thump', yk + 0.5, 0.9); m.add('bones', yk + 0.55, 0.4); m.add('boo', yk + 0.8, 0.25)
        m.add('megaphone', 0.6, 0.08); m.add('down', 9.6, 0.4)
        for k in range(10):
            m.add('impact' if k % 2 else 'thud', BUILD0 + 0.3 + k * 0.33, 0.4, rate=random.Random(k).uniform(0.9, 1.2))
        m.add('creak', BUILD1 - 0.2, 0.5)
        for k in range(7):
            m.add('step_wood', CLIMB0 + 0.35 + k * 0.32, 0.4)
        m.add('riser', CLIMB0, 0.4)
        m.add('boom', OUT + 0.6, 0.8); m.add('levelup', OUT + 0.7, 0.6); m.add('cheer2', OUT + 0.8, 0.35)
        m.add('amb_birds', OUT + 0.2, 0.55, length=self.DUR - OUT, fin=1, fout=1)
        m.add('creak', LOWER + 0.2, 0.5); m.add('chime', LOWER + 0.4, 0.5)
        for k in range(5):
            m.add('step_wood', LOWER + 0.7 + k * 0.3, 0.35)
            m.add('step_wood', HELP1 + 0.5 + k * 0.3, 0.35)
        m.add('sparkle', LOWER + 2.2, 0.5); m.add('sparkle', HELP1 + 2.0, 0.5); m.add('applause', HELP2 + 0.3, 0.35)
        m.add('snore', HELP2 + 0.2, 0.35)
        m.add('swoosh', END, 0.6)
        for i in range(3):
            m.add('pop', END + 0.7 + i * 0.22, 0.55, rate=1 + i * 0.07)


if __name__ == '__main__':
    main(V, 'out3/09_the_bucket.mp4')
