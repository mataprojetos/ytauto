"""Cena em primeira pessoa (FPV) a correr numa estrada néon, com visão em túnel, e pop-up "LIKE / FOLLOW".
Do #008 dream (final: entramos na cabeça da Obsession, que continua a correr).

    road = FPVRoad(col, seed)
    road.draw(ctx, gctx, u, ph, pulse, beat_i)     # u = s desde o início da cena, ph = fase da passada (rad)
    tunnel(ctx, cx, cy, pulse)                     # vinheta forte (visão em túnel), por cima de tudo menos texto
    like_follow(ctx, gctx, t, t0, pulse)           # pop-up com toque animado em LIKE e depois em FOLLOW
"""
import math
import random

import cairo

from .core import H, W, clamp, draw_text, lerp, ramp, text_width

FOCAL = 520.0


class FPVRoad:
    def __init__(self, col, seed=3, horizon=880):
        self.col, self.hz = col, horizon
        r = random.Random(seed)
        self.rays = [dict(a=r.uniform(0, 2 * math.pi), r0=r.uniform(0, 1), v=r.uniform(0.9, 1.6),
                          l=r.uniform(60, 200)) for _ in range(70)]
        self.city = []
        x = -700
        while x < 700:
            w = r.uniform(18, 60)
            self.city.append((x, w, r.uniform(20, 120), [(r.uniform(0.1, 0.9), r.uniform(0.1, 0.9), r.random() < 0.5)
                                                         for _ in range(int(w / 9))]))
            x += w + r.uniform(0, 8)

    def vp(self, ph):
        """Ponto de fuga com o balanço da corrida (sobe/desce em cada passo, oscila de lado)."""
        return W / 2 + 10 * math.sin(ph), self.hz - 16 * abs(math.sin(ph)) + 8

    def draw(self, ctx, gctx, u, ph, pulse, beat_i, speed=22.0):
        col = self.col
        vx, vy = self.vp(ph)
        # céu e brilho no horizonte
        lg = cairo.LinearGradient(0, 0, 0, vy)
        lg.add_color_stop_rgb(0, 0.0, 0.0, 0.01)
        lg.add_color_stop_rgb(1, col[0] * 0.22, col[1] * 0.16, col[2] * 0.25)
        ctx.set_source(lg)
        ctx.rectangle(0, 0, W, vy)
        ctx.fill()
        rg = cairo.RadialGradient(vx, vy, 0, vx, vy, 520)
        rg.add_color_stop_rgba(0, *col, 0.30 + 0.15 * pulse)
        rg.add_color_stop_rgba(1, *col, 0)
        gctx.set_source(rg)
        gctx.arc(vx, vy, 520, 0, 2 * math.pi)
        gctx.fill()
        # cidade ao longe (cresce devagar: aproximamo-nos)
        k = 1.0 + 0.05 * u
        on = beat_i % 2 == 0
        for x, w, h, wins in self.city:
            X, Wd, Hh = vx + x * k, w * k, h * k
            ctx.set_source_rgba(0.035, 0.03, 0.05, 1)
            ctx.rectangle(X, vy - Hh, Wd - 2, Hh)
            ctx.fill()
            for (a, b, grp) in wins:
                lit = 0.35 + (0.55 * pulse if grp == on else 0)
                ctx.set_source_rgba(1.0, 0.85, 0.6, lit)
                ctx.rectangle(X + a * Wd, vy - b * Hh, 2.2 * k, 2.6 * k)
                ctx.fill()
        # estrada
        ctx.move_to(vx - 6, vy)
        ctx.line_to(vx + 6, vy)
        ctx.line_to(W + 1500, H)
        ctx.line_to(-1500, H)
        ctx.close_path()
        lg = cairo.LinearGradient(0, vy, 0, H)
        lg.add_color_stop_rgb(0, 0.05, 0.045, 0.07)
        lg.add_color_stop_rgb(1, 0.012, 0.012, 0.018)
        ctx.set_source(lg)
        ctx.fill()
        for side in (-1, 1):                      # bordas néon da estrada
            for c, wd, a in ((gctx, 10 + 6 * pulse, 0.7 + 0.3 * pulse), (ctx, 3, 0.95)):
                c.set_source_rgba(*col, a)
                c.set_line_width(wd)
                c.move_to(vx + side * 6, vy)
                c.line_to(W / 2 + side * (W / 2 + 1500), H)
                c.stroke()
        # tracejado central e candeeiros (profundidade z; avançam à velocidade da corrida)
        z_off = (u * speed) % 6.0
        for i in range(40):
            z0 = 1.2 + i * 6.0 - z_off
            if z0 <= 0.5:
                continue
            z1 = z0 + 2.5
            y0, y1 = vy + FOCAL * 1.6 / z0, vy + FOCAL * 1.6 / z1
            w0, w1 = 26 / z0 * 4, 26 / z1 * 4
            ctx.move_to(vx - w0 / 2, y0)
            ctx.line_to(vx + w0 / 2, y0)
            ctx.line_to(vx + w1 / 2, y1)
            ctx.line_to(vx - w1 / 2, y1)
            ctx.close_path()
            ctx.set_source_rgba(0.9, 0.9, 0.95, clamp(0.85 - z0 / 120) * clamp((z0 - 0.5) / 6) * (0.7 + 0.3 * pulse))
            ctx.fill()
        zl = (u * speed) % 9.0
        for i in range(14):
            z = 1.0 + i * 9.0 - zl
            if z <= 0.6:
                continue
            for side in (-1, 1):
                x = vx + side * FOCAL * 3.2 / z
                yb = vy + FOCAL * 1.6 / z
                ht = FOCAL * 4.2 / z
                a = clamp(1.2 - z / 110)
                ctx.set_source_rgba(0.22, 0.22, 0.27, a)
                ctx.set_line_width(max(1.0, 22 / z))
                ctx.move_to(x, yb)
                ctx.line_to(x, yb - ht)
                ctx.line_to(x - side * ht * 0.18, yb - ht)
                ctx.stroke()
                lx, ly = x - side * ht * 0.18, yb - ht + 4 / z * 3
                rr = max(2.0, 60 / z) * (1 + 0.35 * pulse)
                rg = cairo.RadialGradient(lx, ly, 0, lx, ly, rr * 3)
                rg.add_color_stop_rgba(0, 1.0, 0.9, 0.75, a * (0.35 + 0.4 * pulse))
                rg.add_color_stop_rgba(1, 1.0, 0.9, 0.75, 0)
                ctx.set_source(rg)
                ctx.arc(lx, ly, rr * 3, 0, 2 * math.pi)
                ctx.fill()
                gctx.set_source_rgba(1.0, 0.88, 0.7, a * (0.5 + 0.5 * pulse))
                gctx.arc(lx, ly, rr, 0, 2 * math.pi)
                gctx.fill()
        # riscos de velocidade radiais (mais fortes na batida)
        for s in self.rays:
            rr = ((s["r0"] + u * s["v"] * 1.4) % 1.0)
            r0 = 160 + rr * rr * 1100
            a = (0.12 + 0.45 * pulse) * clamp(rr * 3) * (1 - rr)
            dx, dy = math.cos(s["a"]), math.sin(s["a"])
            for c, wd, al in ((gctx, 5, a), (ctx, 1.6, a * 0.8)):
                c.set_source_rgba(*col, al)
                c.set_line_width(wd)
                c.move_to(vx + dx * r0, vy + dy * r0)
                c.line_to(vx + dx * (r0 + s["l"]), vy + dy * (r0 + s["l"]))
                c.stroke()

    def arms(self, ctx, gctx, ph, col, glow=1.0):
        """Os braços da personagem a balançar à frente da câmara (punhos néon a entrar por baixo)."""
        for side, sh in ((-1, 0.0), (1, math.pi)):
            s = math.sin(ph + sh)
            hx = W / 2 + side * (300 - 70 * s)
            hy = H - 120 - 330 * max(0.0, s) - 60
            ex, ey = W / 2 + side * 470, H + 40
            for c, wd, rgba in ((gctx, 40, (*col, 0.6 * glow)), (ctx, 34, (0, 0, 0, 0.8)),
                                (ctx, 18, (*col, 1.0)), (ctx, 7, tuple(v + (1 - v) * 0.6 for v in col) + (1.0,))):
                c.set_line_cap(cairo.LINE_CAP_ROUND)
                c.set_source_rgba(*rgba)
                c.set_line_width(wd)
                c.move_to(ex, ey)
                c.line_to(hx, hy)
                c.stroke()
                c.arc(hx, hy, wd * 1.7, 0, 2 * math.pi)
                c.fill()


def tunnel(ctx, cx, cy, pulse, strength=1.0):
    """Visão em túnel: tudo escurece fora de um círculo à volta do ponto de fuga (respira com a batida)."""
    r0 = (300 + 40 * pulse)
    rg = cairo.RadialGradient(cx, cy, r0, cx, cy, 1150)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0)
    rg.add_color_stop_rgba(0.45, 0, 0, 0, 0.55 * strength)
    rg.add_color_stop_rgba(1, 0, 0, 0, 0.95 * strength)
    ctx.set_source(rg)
    ctx.paint()


def _rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def thumb_up(ctx, x, y, s, rgba):
    """Polegar para cima (desenhado por código)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.set_source_rgba(*rgba)
    _rrect(ctx, -0.50 * s, -0.05 * s, 0.22 * s, 0.55 * s, 0.05 * s)          # punho da manga
    ctx.fill()
    _rrect(ctx, -0.22 * s, -0.10 * s, 0.62 * s, 0.60 * s, 0.12 * s)          # mão
    ctx.fill()
    ctx.move_to(-0.18 * s, -0.08 * s)                                         # polegar
    ctx.curve_to(-0.05 * s, -0.30 * s, -0.02 * s, -0.55 * s, 0.08 * s, -0.58 * s)
    ctx.curve_to(0.22 * s, -0.60 * s, 0.22 * s, -0.35 * s, 0.14 * s, -0.10 * s)
    ctx.close_path()
    ctx.fill()
    ctx.restore()


def like_follow(ctx, gctx, t, t0, pulse, accent=(0.74, 0.34, 1.0), y=1300, t_like=0.45, t_follow=0.95):
    """Pop-up com dois botões: LIKE (toque -> LIKED) e FOLLOW (toque -> FOLLOWING ✓). Dentro de x 150–930."""
    age = t - t0
    if age < 0:
        return
    k = clamp(age / 0.3)
    sc = 1 + 1.7 * (k - 1) ** 3 + 2.7 * (k - 1) ** 2 if k < 1 else 1.0
    sc = max(0.0, sc) * (1 + 0.03 * pulse)
    a = clamp(age / 0.12)
    liked, followed = age >= t_like, age >= t_follow
    bw, bh, gap = 330, 104, 34
    x0 = W / 2 - 40 - (2 * bw + gap) / 2            # ligeiramente à esquerda (coluna dos botões do YouTube)
    ctx.save()
    gctx.save()
    for c in (ctx, gctx):
        c.translate(W / 2 - 40, y)
        c.scale(sc, sc)
        c.translate(-(W / 2 - 40), -y)
    for i, (label, done, lab2, fill) in enumerate(((("LIKE"), liked, "LIKED", (0.20, 0.55, 1.0)),
                                                   ("FOLLOW", followed, "FOLLOWING", (1.0, 0.18, 0.25)))):
        bx = x0 + i * (bw + gap)
        by = y - bh / 2
        tt = t_like if i == 0 else t_follow
        press = math.exp(-max(0.0, age - tt) / 0.08) if age >= tt else 0.0
        s2 = 1 - 0.08 * press
        ctx.save()
        ctx.translate(bx + bw / 2, y)
        ctx.scale(s2, s2)
        ctx.translate(-(bx + bw / 2), -y)
        _rrect(ctx, bx, by, bw, bh, bh / 2)
        if done:
            ctx.set_source_rgba(*fill, 0.95 * a)
        else:
            ctx.set_source_rgba(0.08, 0.08, 0.1, 0.92 * a)
        ctx.fill_preserve()
        ctx.set_source_rgba(*(fill if not done else (1, 1, 1)), 0.9 * a)
        ctx.set_line_width(3)
        ctx.stroke()
        txt = lab2 if done else label
        size = 40 if not (done and i == 1) else 34
        tw = text_width(ctx, txt, size, 2)
        icon = 52
        ix = bx + (bw - tw - icon - 14) / 2
        if i == 0:
            thumb_up(ctx, ix + icon / 2, y + 4, icon, (1, 1, 1, a))
        else:
            ctx.set_source_rgba(1, 1, 1, a)
            if done:                                         # visto
                ctx.set_line_width(7)
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.move_to(ix + 8, y)
                ctx.line_to(ix + 22, y + 15)
                ctx.line_to(ix + 46, y - 14)
                ctx.stroke()
            else:                                            # "+"
                ctx.rectangle(ix + 22, y - 20, 8, 40)
                ctx.rectangle(ix + 6, y - 4, 40, 8)
                ctx.fill()
        draw_text(ctx, txt, ix + icon + 14, y + size * 0.36, size, (1, 1, 1, a), 2)
        ctx.restore()
        gctx.set_source_rgba(*fill, (0.35 + 0.5 * press + (0.25 if done else 0)) * a)
        _rrect(gctx, bx, by, bw, bh, bh / 2)
        gctx.set_line_width(10)
        gctx.stroke()
        if 0 <= age - tt < 0.45:                              # toque: dedo/círculo a expandir
            q = (age - tt) / 0.45
            ctx.set_source_rgba(1, 1, 1, 0.55 * (1 - q) * a)
            ctx.arc(bx + bw * 0.72, y + 10, 18 + 60 * q, 0, 2 * math.pi)
            ctx.set_line_width(5)
            ctx.stroke()
            ctx.set_source_rgba(1, 1, 1, 0.8 * (1 - q) * a)
            ctx.arc(bx + bw * 0.72, y + 10, 16, 0, 2 * math.pi)
            ctx.fill()
    ctx.restore()
    gctx.restore()
