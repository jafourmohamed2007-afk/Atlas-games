import sys; sys.path.insert(0, '.')
from scene import *
from cta import CTA

C, Dn, F, O = 'COURAGE', 'DOUBT', 'FEAR', 'OVERTHINKING'
RC, BL, OR, PU = hexrgb('#FF5E3A'), hexrgb('#8FA8FF'), hexrgb('#FFB13D'), hexrgb('#C77DFF')
EDGE = 14          # first gap tread
FAR = 17           # first tread on the other side
END = 26.4


def P_skid(T, s, t):
    x, y = s * G, T.y(s)
    w = t * 16
    return make_skel((x, y - 62), -0.45, 1, (2.2 + 0.9 * math.sin(w), 2.6), (1.6 + 0.9 * math.sin(w + 2), 2.0),
                     legs=((x + 22, y), (x - 16, y)), head_tilt=0.5)


def P_shiver(T, s, t):
    sk = P_stand(T, s, 1, t, lean=-0.05)
    sk = make_skel(sk['hip'], -0.05, 1, (0.3, 0.5), (-0.2, 0.4), legs=((s * G + 8, T.y(s)), (s * G - 8, T.y(s))), head_tilt=0.45)
    return skel_xform(sk, 0, 0, 0, 1.6 * math.sin(t * 45), 0)


def jump_pose(t, t0, t1, x0, x1, apex, land_hang=True):
    u = prog(t, t0, t1)
    x = lerp(x0, x1, u)
    y = -60 - apex * math.sin(math.pi * min(u, 1) * (0.85 if land_hang else 1.0))
    return P_air(x, y, 1, tuck=0.6 * math.sin(math.pi * u), reach=0.4 + 0.6 * u if land_hang else 0.6)


class V(Video):
    DUR = END + 2.6 + 5.0
    theme = 'canyon'
    hook = 'WHO JUMPS FIRST?'

    def make_cta(self):
        self.cta = CTA('jump_sub', END + 2.6, RC, 'JUMP FIRST.', 'hit subscribe & start today', col2=None, seed=5)

    def setup(self):
        self.T = Terrain([('flat', EDGE), ('gap', FAR - EDGE), ('flat', 80)])
        J0, J1 = 18.9, 19.5

        def courage_jump(t, t0, ch):
            if t < J1:
                return jump_pose(t, J0, J1, 13.6 * G, FAR * G - 24, 115)
            slip = 9 * prog(t, 19.7, 19.8) * (1 - prog(t, 20.0, 20.3))
            hang = P_hang(FAR * G + 4, 0 + slip, 1, swing=4 * math.sin(t * 9) * (1 - prog(t, 19.6, 20.4)))
            if t < 20.4:
                return skel_xform(hang, 0, 0, 0, 1.3 * math.sin(t * 40) * prog(t, 19.7, 19.8), 0)
            kn = P_kneel(self.T, FAR + 0.6, 1, 0.4)
            if t < 21.0:
                return skel_lerp(hang, kn, ease(prog(t, 20.4, 21.0)))
            return skel_lerp(kn, P_stand(self.T, FAR + 1.0, 1, t), ease(prog(t, 21.0, 21.35)))

        def doubt_jump(t, t0, ch):
            if t < 24.1:
                return jump_pose(t, 23.6, 24.1, 13.6 * G, 18.9 * G, 120, land_hang=False)
            return P_stand(self.T, 18.9, 1, t)

        self.chars = [
            Char(C, RC, 0, [(0, 1.1), (2.2, 1.1), (6.0, 13.3), (16.5, 13.3), (17.7, 7.5), (17.9, 7.5), (18.9, 13.6), (J0, 13.6), (21.3, FAR + 1.0), (30, FAR + 1.0)],
                 [(0, AT(P_stand)), (2.2, MOVE()), (6.0, AT(P_stand)), (15.5, CUSTOM(lambda t, t0, ch: P_shiver(ch.T, ch.s(t0), t))),
                  (16.5, MOVE()), (17.75, AT(P_stand)), (17.9, MOVE(gait='run', sprint=1)), (J0, CUSTOM(courage_jump)),
                  (21.6, VICTORY(1))]),
            Char(Dn, BL, 1, [(0, 3.6), (2.2, 3.6), (6.0, 12.1), (11.4, 12.1), (12.9, 8.5), (13.2, 8.5), (14.2, 13.45), (14.9, 13.45),
                            (15.6, 11.3), (22.6, 11.3), (23.6, 13.6), (24.1, 18.9), (30, 18.9)],
                 [(0, AT(P_stand, ph=1)), (2.2, MOVE()), (6.0, AT(P_stand)), (11.4, MOVE()), (12.95, AT(P_stand)),
                  (13.2, MOVE(gait='run', sprint=1)), (14.2, CUSTOM(lambda t, t0, ch: P_skid(ch.T, ch.s(t0), t))),
                  (14.9, MOVE()), (15.65, SIT(1)), (22.5, GETUP(1)), (22.9, MOVE(gait='run', sprint=1)),
                  (23.6, CUSTOM(doubt_jump)), (24.4, VICTORY(1))]),
            Char(F, OR, 2, [(0, 6.1), (2.2, 6.1), (6.0, 10.9), (7.6, 10.9), (8.6, 7.6), (40, 7.6)],
                 [(0, AT(P_stand, ph=2)), (2.2, MOVE()), (6.0, AT(P_stand)), (6.5, AT(P_cover)), (7.6, MOVE()), (8.65, SIT(1, sob=True))]),
            Char(O, PU, 3, [(0, -1.4), (2.2, -1.4), (6.0, 9.6), (8.5, 9.6), (9.0, 8.6), (9.6, 9.6), (10.1, 8.6), (10.6, 9.6),
                           (11.1, 8.6), (11.6, 9.2), (40, 9.2)],
                 [(0, AT(P_stand, ph=3)), (2.2, MOVE()), (6.0, AT(P_think)), (8.5, MOVE()), (11.6, CUSTOM(lambda t, t0, ch: P_think(ch.T, ch.s(t0), 1, t)))]),
        ]
        self.fail = {F: 8.7, O: 11.6}

    def dawn(self, t): return ease(prog(t, 19.0, 23.0))

    def cam_target(self, t):
        if t < 2.2:
            return self.follow([C, Dn, F, O], t, zoom=2.0)
        if t < 6.0:
            cx, cy, z = self.follow([C, Dn, F, O], t, maxsc=1.8)
            return cx + 120 * prog(t, 4.5, 6), cy, z
        if t < 15.4:
            return (14.4 * G, -110, 1.95)
        if t < 22.4:
            return self.follow([C], t, zoom=1.85, dy=-30) if t < 18.6 else (16.2 * G, -100, 1.85)
        return (17.2 * G, -120, 1.75)

    def style(self, t, ch):
        f = self.fail.get(ch.name)
        if f and t > f:
            g = ease(prog(t, f, f + 0.6))
            return gray(ch.col, 0.75 * g), 1 - 0.7 * g, 1 - 0.25 * g
        if ch.name == Dn and 15.6 < t < 22.5:
            g = ease(prog(t, 15.6, 16.2)) * (1 - ease(prog(t, 22.5, 22.9)))
            return gray(ch.col, 0.75 * g), 1 - 0.7 * g, 1 - 0.25 * g
        return ch.col, 1.0, 1.0

    def world_front(self, ctx, t, cam):
        # the dream flag on the far side
        fx, fy = 21.5 * G + 3 * DX, 3 * DY
        glow = 0.6 + 0.4 * math.sin(t * 3)
        rg = cairo.RadialGradient(fx + 30, fy - 150, 0, fx + 30, fy - 150, 160)
        rg.add_color_stop_rgba(0, 1, 0.85, 0.3, 0.35 * glow); rg.add_color_stop_rgba(1, 1, 0.8, 0.3, 0)
        ctx.set_source(rg); ctx.arc(fx + 30, fy - 150, 160, 0, 6.3); ctx.fill()
        ctx.move_to(fx, fy); ctx.line_to(fx, fy - 210); ctx.set_source_rgba(0.9, 0.9, 0.95, 1); ctx.set_line_width(5); ctx.stroke()
        wv = math.sin(t * 5) * 6
        ctx.move_to(fx, fy - 210); ctx.curve_to(fx + 40, fy - 200 + wv, fx + 80, fy - 215 - wv, fx + 120, fy - 195)
        ctx.line_to(fx + 120, fy - 145); ctx.curve_to(fx + 80, fy - 165 - wv, fx + 40, fy - 150 + wv, fx, fy - 160); ctx.close_path()
        ctx.set_source_rgba(1, 0.82, 0.3, 1); ctx.fill()
        text(ctx, 'DREAM', fx + 60, fy - 180, 22, (0.25, 0.12, 0.05), 1, font=FONT)

    def shakes(self):
        return [(14.2, 6, 0.4), (19.5, 10, 0.35), (21.6, 8, 0.35), (24.1, 8, 0.35)]

    def flashes(self):
        return [(21.65, 0.4), (24.45, 0.3)]

    def tag_alpha(self, t, ch):
        return prog(t, 0.8, 1.2)

    def bubble(self, ctx, t, t0, t1, name, s, col=(1, 1, 1)):
        if not (t0 < t < t1 + 0.2):
            return
        a = prog(t, t0, t0 + 0.15) * (1 - prog(t, t1, t1 + 0.2))
        x, y = self.head_screen(t, name)
        x, y = clamp(x + 40, 260, 820), y - 150
        w = text_width(ctx, s, 34, FONT_B) + 50
        rrect(ctx, x - w / 2, y - 38, w, 76, 34); ctx.set_source_rgba(1, 1, 1, 0.95 * a); ctx.fill()
        ctx.move_to(x - 30, y + 36); ctx.line_to(x - 50, y + 70); ctx.line_to(x - 5, y + 36); ctx.close_path(); ctx.fill()
        text(ctx, s, x, y, 34, (0.15, 0.08, 0.2), a, font=FONT_B)

    def mood_map(self):
        return {
            C: [(0, 'smile'), (6.0, 'worried'), (16.5, 'scared'), (17.9, 'strain'), (18.9, 'shock'), (21.3, 'grin')],
            Dn: [(0, 'annoyed'), (6.0, 'worried'), (12.9, 'scared'), (14.2, 'shock'), (15.65, 'cry'), (21.5, 'hopeful'), (22.9, 'determined')],
            F: [(0, 'worried'), (6.0, 'scared'), (8.6, 'shock'), (9.4, 'cry')],
            O: [(0, 'think'), (6.0, 'worried'), (8.5, 'scared'), (11.6, 'sad')],
        }

    def overlay(self, ctx, t):
        header(ctx, t, '4 MINDS  ·  1 GAP', 'WHO MAKES IT ACROSS?', until=5.6)
        caption(ctx, t, 5.8, 7.6, 'THE GAP', 300, 110, (1, 0.8, 0.5), glow=(1, 0.5, 0.2))
        caption(ctx, t, 6.2, 7.6, 'between you and your dream', 400, 46, font=FONT_B)
        for (tt, nm, s, sub) in ((8.7, F, 'FEAR: STAYED', 'safe... and stuck forever'), (11.3, O, 'OVERTHINKING: STILL THINKING', 'planned it 1000 times'),
                                 (14.6, Dn, 'DOUBT: STOPPED AT THE EDGE', 'so close'),):
            fading_stamp(ctx, t, tt, tt + 1.9, s, W / 2, 330, 48 if len(s) < 22 else 40, (1, 0.25, 0.3), sub=sub)
        self.bubble(ctx, t, 8.6, 9.4, O, 'what if I fall?')
        self.bubble(ctx, t, 9.5, 10.3, O, 'is it too far?')
        self.bubble(ctx, t, 10.4, 11.2, O, 'maybe tomorrow...')
        caption(ctx, t, 16.9, 18.7, 'COURAGE WAS SCARED TOO.', 330, 64, (1, 0.75, 0.6), glow=RC)
        caption(ctx, t, 17.4, 18.7, 'he jumped anyway.', 420, 50, font=FONT_B)
        if t > 21.6:
            caption(ctx, t, 21.6, 23.1, 'HE MADE IT.', 330, 100, (1, 0.85, 0.4), glow=(1, 0.6, 0.2))
        if t > 24.3:
            caption(ctx, t, 24.3, END - 0.2, 'and doubt followed.', 330, 64, BL, glow=BL)
            caption(ctx, t, 24.9, END - 0.2, 'COURAGE IS CONTAGIOUS.', 430, 66, (1, 0.85, 0.4), glow=(1, 0.6, 0.2))
        end_card(ctx, t, END, ['BE THE ONE', 'WHO JUMPS', 'FIRST.'], None, 'tag someone who needs to jump', title_col=(1, 0.85, 0.5), cast=[(F, OR, 'shiver'), (O, PU, 'think'), (Dn, BL, 'clap'), (C, RC, 'jump')])

    def step_sfx(self, ch, t):
        return ('step_gravel',)

    def audio(self, m):
        m.add('amb_cave', 0, 0.55, length=19.5, loop=True, fin=1, fout=2)
        m.add('amb_birds', 19.5, 0.5, length=10.5, fin=2.5, fout=1)
        m.add('swoosh', 0.3, 0.6); m.add('hit', 0.45, 0.7)
        m.add('boom', 5.8, 0.6); m.add('gust', 6.0, 0.5)
        m.add('heartbeat', 6.5, 0.9); m.add('gasp', 6.6, 0.35); m.add('down', 8.7, 0.5); m.add('hit', 8.7, 0.5)
        m.add('clock', 8.5, 0.55, length=3.2, fout=0.4)
        for tb in (8.6, 9.5, 10.4):
            m.add('pop', tb, 0.6, rate=1 + (tb - 8) * 0.05)
        m.add('hit', 11.3, 0.5); m.add('trombone', 11.4, 0.3)
        m.add('slide', 14.2, 0.8); m.add('crumble', 14.25, 0.6); m.add('gasp', 14.3, 0.45); m.add('splash', 16.3, 0.45)
        m.add('hit', 14.9, 0.5); m.add('aww', 15.0, 0.35)
        m.add('heartbeat', 15.5, 1.0); m.add('heartbeat', 16.3, 1.0)
        m.add('riser', 17.4, 0.45); m.add('swoosh', 18.9, 0.8); m.add('jump', 18.9, 0.7)
        m.add('grab', 19.5, 1.0); m.add('crumble', 19.7, 0.7); m.add('gasp', 19.72, 0.5)
        m.add('bones', 20.4, 0.5); m.add('thump', 21.0, 0.6)
        m.add('boom', 21.6, 0.9); m.add('applause', 21.65, 0.45); m.add('sparkle', 21.7, 0.6)
        m.add('dash', 22.9, 0.6); m.add('jump', 23.6, 0.7); m.add('swoosh', 23.65, 0.6); m.add('thump', 24.1, 0.8)
        m.add('cheer2', 24.4, 0.7); m.add('confetti', 24.45, 0.7); m.add('chime', 24.9, 0.5)
        m.add('swoosh', END, 0.6); m.add('hit', END + 0.1, 0.5); m.add('hit', END + 0.35, 0.5); m.add('boom', END + 0.6, 0.6)


if __name__ == '__main__':
    main(V, 'out3/03_courage_jumps_first.mp4')
