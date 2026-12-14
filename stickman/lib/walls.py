"""#018 walls (série "YOU vs."): duas paredes de tijolos néon que deslizam e fecham o espaço à volta do YOU.

- `Wall`: parede vista de frente (cara dos tijolos), tijolos néon a desvanecer para o escuro em cima, arestas
  néon, marcas de mãos (`hand_print`) e fissuras (`CrackTree`); `Wall.shards` = tijolos de luz a voar no fim.
- `GoldCrack`: racha dourada com um fio de luz (loop aberto visual) que cresce até a parede rebentar por ali.
- Poses: `front_brace_pose` (de frente, braços abertos a travar as duas paredes; quando aperta, cotovelos para
  baixo) e `xbrace_pose` (aliado em X entre as paredes: mãos e pés nas faces interiores, como numa chaminé).
- HUD: `meter` (SPACE LEFT com algarismos em células fixas: não dançam a correr) + `dimension` (cota ◀▶ entre
  as paredes), `draw_ecg` (linha de ECG discreta) e `heartbeats`.
- Cor: `grade` (saturação/ganhos em numpy, no frame final), `vignette`, `golden_world` (o espaço aberto do fim).
"""
import math
import random

import cairo
import numpy as np

from .core import THIN, W, H, clamp, draw_text, lerp, smooth, text_width
from . import stick as S
from .neon import _outer_joint


def _rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def _poly(c, pts):
    c.move_to(*pts[0])
    for q in pts[1:]:
        c.line_to(*q)


# ---------- parede ----------
class Wall:
    """Parede de tijolos vista de frente. side=-1: à esquerda do espaço (a face interior é a da direita);
    side=+1: à direita. Coordenadas locais: u = distância à face interior (0..width), y = mundo."""

    def __init__(self, side, width, top, floor, bw=50, bh=26, seed=0):
        self.side, self.w, self.top, self.floor = side, width, top, floor
        self.bw, self.bh = bw, bh
        r = random.Random(seed)
        self.bricks = []                      # (u0, u1, y0, y1, shade, fase)
        n = int(math.ceil((floor - top) / bh))
        for i in range(n):
            y1 = floor - i * bh
            y0 = y1 - bh
            u = -(i % 2) * bw / 2
            while u < width - 1:
                u0, u1 = max(0.0, u), min(width, u + bw)
                if u1 - u0 > 8:
                    self.bricks.append((u0, u1, y0, y1, r.uniform(0.0, 1.0), r.uniform(0, 6.28)))
                u += bw

    def x(self, inner, u):
        return inner + self.side * u

    def span(self, inner):
        a, b = inner, inner + self.side * self.w
        return min(a, b), max(a, b)

    def fade(self, y, reach=1150.0):
        """Luz que vem do chão: 1 em baixo, a desvanecer até 0 a `reach` px de altura."""
        return clamp((y - (self.floor - reach)) / reach) ** 1.6

    def draw(self, ctx, gctx, inner, col, t, light=1.0, edge=1.0, inner_glow=1.0, alpha=1.0, hide=None):
        """hide(u, y) -> True para não desenhar esse tijolo (já voou)."""
        x0, x1 = self.span(inner)
        top, fl = self.top, self.floor
        lg = cairo.LinearGradient(0, top, 0, fl)
        lg.add_color_stop_rgba(0, 0.006, 0.006, 0.010, alpha)
        lg.add_color_stop_rgba(0.55, 0.014, 0.014, 0.020, alpha)
        lg.add_color_stop_rgba(1, 0.030, 0.030, 0.040, alpha)
        if hide is None:
            ctx.rectangle(x0, top, x1 - x0, fl - top)
            ctx.set_source(lg)
            ctx.fill()
        lite = tuple(c + (1 - c) * 0.35 for c in col)
        g = 2.2
        for (u0, u1, y0, y1, sh, ph) in self.bricks:
            yc = (y0 + y1) / 2
            f = self.fade(yc)
            if hide is not None and hide((u0 + u1) / 2, yc):
                continue
            if hide is not None:                       # sem corpo inteiro: cada tijolo leva o seu fundo
                ctx.rectangle(min(self.x(inner, u0), self.x(inner, u1)), y0, abs(u1 - u0), y1 - y0)
                ctx.set_source_rgba(0.02, 0.02, 0.03, alpha)
                ctx.fill()
            near = 1 + inner_glow * 0.9 * math.exp(-u0 / 26.0)            # a fenda ilumina a aresta interior
            a = alpha * light * f * (0.42 + 0.30 * sh) * near
            if a < 0.012:
                continue
            bx0, bx1 = sorted((self.x(inner, u0), self.x(inner, u1)))
            _rrect(ctx, bx0 + g, y0 + g, bx1 - bx0 - 2 * g, y1 - y0 - 2 * g, 3.0)
            k = (0.05 + 0.05 * sh) * f * light
            ctx.set_source_rgba(col[0] * k, col[1] * k, col[2] * k, alpha)
            ctx.fill_preserve()
            ctx.set_source_rgba(*lite, min(1.0, a))
            ctx.set_line_width(1.5)
            ctx.stroke()
            if gctx is not None and a > 0.05:
                _rrect(gctx, bx0 + g, y0 + g, bx1 - bx0 - 2 * g, y1 - y0 - 2 * g, 3.0)
                gctx.set_source_rgba(*col, min(1.0, a * 0.55))
                gctx.set_line_width(3.2)
                gctx.stroke()
        # arestas néon (a interior mais viva: é onde a luz da fenda bate)
        if hide is None:
            for xx, k in ((inner, 1.0), (inner + self.side * self.w, 0.45)):
                eg = cairo.LinearGradient(0, top, 0, fl)
                eg.add_color_stop_rgba(0, *col, 0.0)
                eg.add_color_stop_rgba(0.45, *col, 0.25 * k * edge * alpha)
                eg.add_color_stop_rgba(1, *col, 0.95 * k * edge * alpha)
                for c, wd in ((gctx, 9), (ctx, 2.4)):
                    if c is None:
                        continue
                    c.new_path()
                    c.move_to(xx, top)
                    c.line_to(xx, fl)
                    c.set_source(eg)
                    c.set_line_width(wd)
                    c.stroke()
                ctx.new_path()
                ctx.move_to(xx, fl - 420)
                ctx.line_to(xx, fl)
                ctx.set_source_rgba(*lite, 0.55 * k * edge * alpha)
                ctx.set_line_width(1.0)
                ctx.stroke()

    def shards(self, inner, origin, seed, power=1.0, up=0.0):
        """Tijolos -> estilhaços (para rebentar no fim): [(cx, cy, w, h, vx, vy, w_rot, atraso, sh)]."""
        r = random.Random(seed)
        out = []
        ox, oy = origin
        for (u0, u1, y0, y1, sh, ph) in self.bricks:
            bx0, bx1 = sorted((self.x(inner, u0), self.x(inner, u1)))
            cx, cy = (bx0 + bx1) / 2, (y0 + y1) / 2
            if self.fade(cy) < 0.02 and r.random() < 0.7:
                continue
            dx, dy = cx - ox, cy - oy
            d = math.hypot(dx, dy) + 1e-3
            sp = power * r.uniform(500, 1100) * (0.45 + 0.55 * math.exp(-d / 420))
            vx = dx / d * sp * 0.65 + self.side * r.uniform(260, 720) * power
            vy = dy / d * sp * 0.40 - r.uniform(40, 300) * power - 0.3 * up
            delay = d / 2600.0
            out.append((cx, cy, bx1 - bx0, y1 - y0, vx, vy, r.uniform(-9, 9), delay, sh, self.fade(cy)))
        return out


def draw_shards(ctx, gctx, items, age, col, gold, g=2300.0, life=1.0):
    """Tijolos de luz a voar: aquecem até dourado, rodam, caem e apagam-se. Os que ainda não partiram ficam
    no sítio com o aspeto de parede (néon fino + fundo escuro)."""
    lite = tuple(c + (1 - c) * 0.35 for c in col)
    for (cx, cy, w, h, vx, vy, wr, delay, sh, fd) in items:
        a_ = age - delay
        if a_ > life:
            continue
        if a_ < 0:
            _rrect(ctx, cx - w / 2 + 2.2, cy - h / 2 + 2.2, w - 4.4, h - 4.4, 3.0)
            ctx.set_source_rgba(0.02, 0.02, 0.03, 1.0)
            ctx.fill_preserve()
            ctx.set_source_rgba(*lite, min(1.0, 0.55 * fd))
            ctx.set_line_width(1.5)
            ctx.stroke()
            continue
        x = cx + vx * a_
        y = cy + vy * a_ + 0.5 * g * a_ * a_
        heat = smooth(a_ / 0.12)
        c = tuple(lerp(col[i], gold[i], heat) for i in range(3))
        alpha = (1 - smooth((a_ - 0.35) / (life - 0.35))) * (0.35 + 0.65 * min(1.0, fd * 2.5))
        sc = 1 - 0.35 * smooth(a_ / life)
        for cc in (ctx, gctx):
            cc.save()
            cc.translate(x, y)
            cc.rotate(wr * a_)
            cc.scale(sc, sc)
        _rrect(ctx, -w / 2 + 2, -h / 2 + 2, w - 4, h - 4, 3)
        ctx.set_source_rgba(c[0] * 0.35, c[1] * 0.3, c[2] * 0.2, alpha * (0.4 + 0.5 * heat))
        ctx.fill_preserve()
        ctx.set_source_rgba(min(1, c[0] + 0.2), min(1, c[1] + 0.2), min(1, c[2] + 0.2), alpha)
        ctx.set_line_width(2.0)
        ctx.stroke()
        _rrect(gctx, -w / 2, -h / 2, w, h, 4)
        gctx.set_source_rgba(*c, alpha * (0.35 + 0.65 * heat))
        gctx.fill()
        for cc in (ctx, gctx):
            cc.restore()


# ---------- marcas de mãos ----------
_FINGERS = ((-4.6, 7.5), (-1.55, 9.6), (1.55, 9.0), (4.6, 7.0))


def hand_print(ctx, gctx, x, y, size, ang, col, alpha, glow=1.0, mirror=1):
    """Marca de mão néon (palma + 4 dedos + polegar) com os dedos na direção `ang` (rad, 0 = para cima)."""
    if alpha <= 0.01:
        return
    k = size / 20.0
    lite = tuple(c + (1 - c) * 0.45 for c in col)
    for c in (ctx, gctx):
        c.save()
        c.translate(x, y)
        c.rotate(ang)
        c.scale(k * mirror, k)
    for c, extra, rgba in ((gctx, 2.6, (*col, min(1.0, alpha * glow))), (ctx, 0.0, (*col, 0.55 * alpha)),
                           (ctx, -1.6, (*lite, 0.9 * alpha))):
        c.set_source_rgba(*rgba)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        _rrect(c, -6 - extra / 2, -4 - extra / 2, 12 + extra, 12 + extra, 4)
        if extra >= 0:
            c.fill()
        else:
            c.set_line_width(1.0)
            c.stroke()
        c.set_line_width(3.3 + extra if extra >= 0 else 1.2)
        for fx, L in _FINGERS:
            c.move_to(fx, -3.5)
            c.line_to(fx, -3.5 - L)
        c.move_to(5.2, 3.5)
        c.line_to(10.2, -2.0)
        c.stroke()
    for c in (ctx, gctx):
        c.restore()


# ---------- fissuras ----------
class CrackTree:
    """Fissura que nasce em (u, y) da parede e cresce em ziguezague (growth 0..1), com ramos."""

    def __init__(self, u, y, ang, length, seed, branches=3, wmax=150):
        r = random.Random(seed)
        self.segs = []                        # (p0, p1, nascimento 0..1)

        def walk(p, a, L, b0, b1, depth):
            n = max(2, int(L / 13))
            pts = [p]
            for i in range(n):
                a += r.uniform(-0.55, 0.55)
                q = (pts[-1][0] + math.cos(a) * L / n, pts[-1][1] + math.sin(a) * L / n)
                q = (clamp(q[0], 4, wmax - 4), q[1])
                pts.append(q)
            for i in range(n):
                self.segs.append((pts[i], pts[i + 1], lerp(b0, b1, i / n), lerp(b0, b1, (i + 1) / n)))
            if depth > 0:
                for _ in range(branches if depth == 2 else 1):
                    j = r.randint(1, n - 1)
                    bb = lerp(b0, b1, j / n)
                    walk(pts[j], a + r.choice((-1, 1)) * r.uniform(0.6, 1.1), L * r.uniform(0.3, 0.5),
                         bb, min(1.0, bb + (b1 - b0) * 0.6), depth - 1)

        walk((u, y), ang, length, 0.0, 1.0, 2)

    def draw(self, ctx, gctx, wall, inner, growth, col, alpha=1.0, width=1.0):
        if growth <= 0 or alpha <= 0.01:
            return
        lite = tuple(c + (1 - c) * 0.5 for c in col)
        for c, wd, rgba in ((ctx, 3.4 * width, (0, 0, 0, 0.75 * alpha)), (gctx, 3.0 * width, (*col, 0.5 * alpha)),
                            (ctx, 1.1 * width, (*lite, 0.85 * alpha))):
            if c is None:
                continue
            c.new_path()
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_source_rgba(*rgba)
            c.set_line_width(wd)
            for p0, p1, b0, b1 in self.segs:
                if growth <= b0:
                    continue
                u = clamp((growth - b0) / max(1e-6, b1 - b0))
                q = (lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u))
                c.move_to(wall.x(inner, p0[0]), p0[1])
                c.line_to(wall.x(inner, q[0]), q[1])
            c.stroke()


class GoldCrack:
    """A racha dourada (loop aberto): nasce em (u, y) da parede, cresce para cima e para baixo com ramos;
    sai luz quente por ela. `growth` 0..1."""

    def __init__(self, u, y, seed, length=560, wmax=150):
        r = random.Random(seed)
        self.origin = (u, y)
        self.segs = []                        # (p0, p1, b0, b1, largura relativa)

        def walk(p, a, L, b0, b1, wk, depth):
            n = max(3, int(L / 16))
            pts = [p]
            for i in range(n):
                a += r.uniform(-0.6, 0.6)
                q = (clamp(pts[-1][0] + math.cos(a) * L / n, 6, wmax - 6), pts[-1][1] + math.sin(a) * L / n)
                pts.append(q)
            for i in range(n):
                self.segs.append((pts[i], pts[i + 1], lerp(b0, b1, i / n), lerp(b0, b1, (i + 1) / n),
                                  wk * (1 - 0.6 * i / n)))
            if depth > 0:
                for _ in range(3 if depth == 2 else 1):
                    j = r.randint(1, n - 1)
                    bb = lerp(b0, b1, j / n)
                    walk(pts[j], a + r.choice((-1, 1)) * r.uniform(0.7, 1.3), L * r.uniform(0.3, 0.55),
                         bb, min(1.0, bb + 0.45), wk * 0.6, depth - 1)

        walk((u, y), -math.pi / 2 + 0.15, length * 0.55, 0.0, 1.0, 1.0, 2)     # para cima
        walk((u, y), math.pi / 2 - 0.1, length * 0.45, 0.0, 0.85, 0.9, 2)      # para baixo

    def draw(self, ctx, gctx, wall, inner, growth, t, gold=(1.0, 0.80, 0.34), light=1.0, alpha=1.0):
        if growth <= 0 or alpha <= 0.01:
            return
        ox, oy = wall.x(inner, self.origin[0]), self.origin[1]
        # bafo de luz quente à volta (na camada de brilho)
        R = 50 + 300 * growth
        rg = cairo.RadialGradient(ox, oy, 0, ox, oy, R)
        rg.add_color_stop_rgba(0, *gold, min(1.0, (0.18 + 0.7 * growth ** 1.5) * light * alpha))
        rg.add_color_stop_rgba(1, *gold, 0)
        gctx.set_source(rg)
        gctx.arc(ox, oy, R, 0, 2 * math.pi)
        gctx.fill()
        flick = 0.85 + 0.15 * math.sin(t * 13.0) * math.sin(t * 7.3)
        wg = 0.8 + 3.6 * growth ** 1.6
        hot = (1.0, 0.96, 0.82)
        for c, wd, rgba in ((gctx, 7 + 16 * growth, (*gold, min(1.0, 0.9 * light * alpha))),
                            (ctx, 2.2 * wg + 1.5, (*gold, min(1.0, 0.9 * alpha * flick))),
                            (ctx, 0.9 * wg, (*hot, min(1.0, alpha * flick)))):
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.set_source_rgba(*rgba)
            for p0, p1, b0, b1, wk in self.segs:
                if growth <= b0:
                    continue
                u = clamp((growth - b0) / max(1e-6, b1 - b0))
                q = (lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u))
                c.new_path()
                c.move_to(wall.x(inner, p0[0]), p0[1])
                c.line_to(wall.x(inner, q[0]), q[1])
                c.set_line_width(max(0.6, wd * wk))
                c.stroke()

    def points(self, wall, inner, growth, n=12, seed=0):
        """Pontos vivos da racha (para emitir faíscas/pó dourado)."""
        r = random.Random(seed)
        live = [s for s in self.segs if growth > s[2]]
        if not live:
            return []
        out = []
        for _ in range(n):
            p0, p1, b0, b1, wk = r.choice(live)
            u = r.random()
            out.append((wall.x(inner, lerp(p0[0], p1[0], u)), lerp(p0[1], p1[1], u)))
        return out


# ---------- poses ----------
def _ik_pick(a, target, l1, l2, low=True):
    j1, e1 = S.ik2(a, target, l1, l2, 1)
    j2, e2 = S.ik2(a, target, l1, l2, -1)
    if low:
        return (j1, e1) if j1[1] >= j2[1] else (j2, e2)
    return (j1, e1) if j1[1] <= j2[1] else (j2, e2)


def front_brace_pose(gy, x, hand_l, hand_r, squat=0.0, arm=1.45, stance=16, head_drop=0.0):
    """De FRENTE, de braços abertos a travar as duas paredes com as palmas (mãos nos pontos dados).
    Quando o espaço aperta, os cotovelos dobram PARA BAIXO (encostados ao corpo); squat dobra os joelhos
    para fora; head_drop baixa a cabeça (cansaço)."""
    K = S.K
    foot_l, foot_r = (x - stance * K, gy), (x + stance * K, gy)
    hip = (x, gy - (50 - 20 * squat) * K)
    neck = (x, hip[1] - S.TORSO * (1 - 0.08 * squat))
    head = (x, neck[1] - S.HEAD_R - 4 * K + head_drop * 8 * K)
    p = {"hip": hip, "neck": neck, "head": head}
    for s, ft in (("L", foot_l), ("R", foot_r)):
        p["knee" + s], p["foot" + s] = _outer_joint(hip, ft, S.THIGH, S.SHIN, x)
    for s, hd in (("L", hand_l), ("R", hand_r)):
        p["elb" + s], p["hand" + s] = _ik_pick(neck, hd, S.UPPER * arm, S.FORE * arm, low=True)
    return p


def open_arms_pose(gy, x, t=0.0, arm=1.3, breath=0.0, ang=50.0):
    """De FRENTE, de pé, braços bem abertos em V para cima (espaço para crescer); breath 0..1 = respirar."""
    K = S.K
    hip = (x, gy - 50 * K)
    neck = (x, hip[1] - S.TORSO - breath * 2.5 * K)
    head = (x, neck[1] - S.HEAD_R - 4 * K)
    p = {"hip": hip, "neck": neck, "head": head}
    A = (S.UPPER + S.FORE) * arm * 0.97
    for s, sg in (("L", -1), ("R", 1)):
        p["knee" + s], p["foot" + s] = _outer_joint(hip, (x + sg * 19 * K, gy), S.THIGH, S.SHIN, x)
        a = math.radians(ang + 2.5 * breath) + 0.02 * math.sin(t * 2.1 + sg)
        hand = (x + sg * A * math.sin(a), neck[1] - A * math.cos(a))
        p["elb" + s], p["hand" + s] = _ik_pick(neck, hand, S.UPPER * arm, S.FORE * arm, low=True)
    return p


def xbrace_pose(cx, hip_y, half_gap, arm=1.45, reach=0.95, spread=1.0):
    """Aliado em X entre as paredes (vista de frente): mãos e pés nas faces interiores (cx ± half_gap),
    joelhos para fora e para cima, cotovelos para baixo; spread 0..1 (0 = a cair a pique, membros juntos)."""
    K = S.K
    hip = (cx, hip_y)
    neck = (cx, hip_y - S.TORSO)
    head = (cx, neck[1] - S.HEAD_R - 4 * K)
    p = {"hip": hip, "neck": neck, "head": head}
    L = (S.THIGH + S.SHIN) * reach
    A = (S.UPPER + S.FORE) * arm * reach
    hg = max(3.0, half_gap * spread + 3 * (1 - spread))
    for s, sg in (("L", -1), ("R", 1)):
        fx = min(hg, L * 0.985)
        foot = (cx + sg * fx, hip_y + math.sqrt(max(0.0, L * L - fx * fx)))
        p["knee" + s], p["foot" + s] = _ik_pick(hip, foot, S.THIGH, S.SHIN, low=False)
        ax = min(hg, A * 0.985)
        hand = (cx + sg * ax, neck[1] - math.sqrt(max(0.0, A * A - ax * ax)))
        p["elb" + s], p["hand" + s] = _ik_pick(neck, hand, S.UPPER * arm, S.FORE * arm, low=True)
    return p


# ---------- HUD ----------
def _fixed_layout(ctx, txt, size, font, cell, dot):
    from .core import _face
    _face(ctx, font, False)
    ctx.set_font_size(size)
    items, total = [], 0.0
    for ch in txt:
        adv = ctx.text_extents(ch).x_advance
        if ch.isdigit():
            wd = cell * size
        elif ch == ".":
            wd = dot * size
        elif ch == " ":
            wd = 0.22 * size
        else:
            wd = adv
        items.append((ch, wd, adv))
        total += wd
    return items, total


def draw_fixed(ctx, txt, cx, y, size, col, alpha, font=THIN, cell=0.62, dot=0.30, glow=1.0, halo=0.7,
               unit=None, unit_size=None):
    """Algarismos em células de largura fixa, centrado em cx (com unidade mais pequena à direita).
    Halo escuro (lê-se sobre as paredes) + brilho por traços largos + enchimento."""
    from .core import _face
    items, total = _fixed_layout(ctx, txt, size, font, cell, dot)
    us = unit_size or size * 0.42
    uw = 0.0
    if unit:
        _face(ctx, font, False)
        ctx.set_font_size(us)
        uw = ctx.text_extents(unit).x_advance + 0.12 * size
    x = cx - (total + uw) / 2
    ctx.new_path()
    _face(ctx, font, False)
    ctx.set_font_size(size)
    for ch, wd, adv in items:
        ctx.move_to(x + (wd - adv) / 2, y)
        ctx.text_path(ch)
        x += wd
    if unit:
        _face(ctx, font, False)
        ctx.set_font_size(us)
        ctx.move_to(x + 0.12 * size, y)
        ctx.text_path(unit)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for lw, rgba in ((size * 0.20, (0, 0, 0, 0.55 * halo * alpha)), (size * 0.30, (*col, 0.05 * glow * alpha)),
                     (size * 0.16, (*col, 0.10 * glow * alpha)), (size * 0.07, (*col, 0.22 * glow * alpha))):
        ctx.set_source_rgba(*rgba)
        ctx.set_line_width(lw)
        ctx.stroke_preserve()
    lite = tuple(c + (1 - c) * 0.35 for c in col)
    ctx.set_source_rgba(*lite, alpha)
    ctx.fill()


def meter(ctx, cx, y, txt, col, alpha=1.0, size=84, label="SPACE LEFT", unit="m", glow=1.0, label_alpha=None):
    """Medidor no topo: etiqueta fina espaçada + número grande de dígitos fixos."""
    if alpha <= 0.01:
        return
    la = alpha if label_alpha is None else label_alpha
    ls = 21
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        draw_text(ctx, label, cx + ls * 0.25 + ox, y - size * 0.98 + oy, ls, (0, 0, 0, 0.6 * la), ls * 0.5,
                  "center", font=THIN)
    draw_text(ctx, label, cx + ls * 0.25, y - size * 0.98, ls, (0.80, 0.80, 0.86, 0.9 * la), ls * 0.5, "center",
              font=THIN)
    draw_fixed(ctx, txt, cx, y, size, col, alpha, glow=glow, unit=unit)


def dimension(ctx, xl, xr, y, col, alpha=1.0, tick=18):
    """Cota entre as faces interiores das paredes: ◀——▶ por dentro (ou ▶| |◀ por fora se for estreito)."""
    if alpha <= 0.01:
        return
    ctx.new_path()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    w = xr - xl
    lite = tuple(c + (1 - c) * 0.3 for c in col)
    strokes = []
    for xx in (xl, xr):
        strokes.append([(xx, y - tick / 2), (xx, y + tick / 2)])
    heads = []
    if w > 52:
        strokes.append([(xl + 3, y), (xr - 3, y)])
        heads = [((xl + 3, y), 1), ((xr - 3, y), -1)]
    else:
        strokes.append([(xl - 40, y), (xl - 3, y)])
        strokes.append([(xr + 3, y), (xr + 40, y)])
        heads = [((xl - 3, y), -1), ((xr + 3, y), 1)]
    for lw, rgba in ((6, (0, 0, 0, 0.5 * alpha)), (4.5, (*col, 0.18 * alpha)), (1.6, (*lite, alpha))):
        ctx.set_source_rgba(*rgba)
        ctx.set_line_width(lw)
        for st in strokes:
            ctx.new_path()
            _poly(ctx, st)
            ctx.stroke()
        for (hx, hy), d in heads:                        # d=+1 ponta virada para a esquerda
            ctx.new_path()
            ctx.move_to(hx, hy)
            ctx.line_to(hx + d * 11, hy - 6)
            ctx.line_to(hx + d * 11, hy + 6)
            ctx.close_path()
            if lw < 2:
                ctx.fill()
            else:
                ctx.stroke()


def _g(x, s):
    return math.exp(-0.5 * (x / s) ** 2)


def ecg_value(tau, beats):
    v = 0.0
    for b, amp in beats:
        d = tau - b
        if -0.3 < d < 0.45:
            v += amp * (0.12 * _g(d + 0.17, 0.025) - 0.16 * _g(d + 0.028, 0.008) + 1.0 * _g(d, 0.011)
                        - 0.34 * _g(d - 0.032, 0.010) + 0.24 * _g(d - 0.22, 0.045))
    return v


def draw_ecg(ctx, x0, x1, y, t, beats, speed, col, alpha=1.0, amp=44.0, step=1.5):
    """Linha de ECG a correr (o presente está em x1, o passado à esquerda a desvanecer)."""
    if alpha <= 0.01:
        return
    pts = []
    x = x0
    while x <= x1:
        pts.append((x, y - amp * ecg_value(t - (x1 - x) / speed, beats)))
        x += step
    lg = cairo.LinearGradient(x0, 0, x1, 0)
    lg.add_color_stop_rgba(0, *col, 0)
    lg.add_color_stop_rgba(0.55, *col, 0.35 * alpha)
    lg.add_color_stop_rgba(1, *col, alpha)
    lite = tuple(c + (1 - c) * 0.45 for c in col)
    lg2 = cairo.LinearGradient(x0, 0, x1, 0)
    lg2.add_color_stop_rgba(0, *lite, 0)
    lg2.add_color_stop_rgba(0.55, *lite, 0.4 * alpha)
    lg2.add_color_stop_rgba(1, *lite, alpha)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for lw, src in ((7.0, None), (3.2, lg), (1.3, lg2)):
        ctx.new_path()
        _poly(ctx, pts)
        if src is None:
            ctx.set_source_rgba(*col, 0.10 * alpha)
        else:
            ctx.set_source(src)
        ctx.set_line_width(lw)
        ctx.stroke()
    cx, cy = pts[-1]
    rg = cairo.RadialGradient(cx, cy, 0, cx, cy, 16)
    rg.add_color_stop_rgba(0, *lite, alpha)
    rg.add_color_stop_rgba(0.3, *col, 0.6 * alpha)
    rg.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(rg)
    ctx.arc(cx, cy, 16, 0, 2 * math.pi)
    ctx.fill()


# ---------- cor ----------
def grade(surf, sat=1.0, gain=(1.0, 1.0, 1.0), add=(0.0, 0.0, 0.0)):
    """Graduação de cor do frame final (BGRA em memória): saturação, ganhos e soma por canal (RGB)."""
    if sat == 1.0 and gain == (1.0, 1.0, 1.0) and add == (0.0, 0.0, 0.0):
        return
    surf.flush()
    w, h = surf.get_width(), surf.get_height()
    buf = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())
    view = buf[:, :w, :3]
    a = view.astype(np.float32)
    if sat != 1.0:
        lum = a[..., 0] * 0.114 + a[..., 1] * 0.587 + a[..., 2] * 0.299
        a -= lum[..., None]
        a *= sat
        a += lum[..., None]
    a *= np.array([gain[2], gain[1], gain[0]], np.float32)
    if add != (0.0, 0.0, 0.0):
        a += np.array([add[2], add[1], add[0]], np.float32) * 255.0
    np.clip(a, 0, 255, out=a)
    view[:] = a.astype(np.uint8)
    surf.mark_dirty()


def vignette(ctx, k, cx=W / 2, cy=H * 0.55, r0=260.0, r1=1150.0, col=(0, 0, 0)):
    if k <= 0.002:
        return
    rg = cairo.RadialGradient(cx, cy, r0, cx, cy, r1)
    rg.add_color_stop_rgba(0, *col, 0)
    rg.add_color_stop_rgba(0.6, *col, 0.45 * k)
    rg.add_color_stop_rgba(1, *col, k)
    ctx.set_source(rg)
    ctx.paint()


# ---------- o espaço aberto (fim) ----------
_MOTES = [(random.Random(300 + i).uniform(0, W), random.Random(400 + i).uniform(0, 1),
           random.Random(500 + i).uniform(14, 46), random.Random(600 + i).uniform(1.2, 3.4)) for i in range(90)]


def _hills(seed, base, amp, n=11):
    r = random.Random(seed)
    return [(-60 + i * (W + 120) / n, base - r.uniform(0.25, 1.0) * amp) for i in range(n + 1)]


_HILLS = [(_hills(71, 0, 70), (0.42, 0.22, 0.08)), (_hills(72, 0, 45), (0.26, 0.12, 0.04))]


def golden_world(ctx, gctx, k, t, horizon, floor_y, cx=W / 2, sun=1.0):
    """Céu quente imenso com o sol rente ao horizonte atrás do YOU, colinas ao longe e poeira dourada."""
    if k <= 0.005:
        return
    sky = cairo.LinearGradient(0, 0, 0, horizon)
    sky.add_color_stop_rgba(0, 0.035, 0.018, 0.008, k)
    sky.add_color_stop_rgba(0.40, 0.16, 0.075, 0.025, k)
    sky.add_color_stop_rgba(0.78, 0.55, 0.30, 0.10, k)
    sky.add_color_stop_rgba(1, 0.95, 0.70, 0.34, k)
    ctx.rectangle(0, 0, W, horizon)
    ctx.set_source(sky)
    ctx.fill()
    gr = cairo.LinearGradient(0, horizon, 0, floor_y)
    gr.add_color_stop_rgba(0, 0.62, 0.36, 0.13, k)
    gr.add_color_stop_rgba(1, 0.16, 0.08, 0.03, k)
    ctx.rectangle(0, horizon, W, floor_y - horizon)
    ctx.set_source(gr)
    ctx.fill()
    R = 520 * (0.85 + 0.15 * sun)
    sg = cairo.RadialGradient(cx, horizon, 0, cx, horizon, R)
    sg.add_color_stop_rgba(0, 1.0, 0.98, 0.88, k * sun)
    sg.add_color_stop_rgba(0.12, 1.0, 0.90, 0.62, 0.9 * k * sun)
    sg.add_color_stop_rgba(0.4, 1.0, 0.72, 0.32, 0.35 * k * sun)
    sg.add_color_stop_rgba(1, 1.0, 0.6, 0.2, 0)
    ctx.set_source(sg)
    ctx.arc(cx, horizon, R, 0, 2 * math.pi)
    ctx.fill()
    for pts, col in _HILLS:
        ctx.new_path()
        ctx.move_to(-60, horizon + 2)
        for x, y in pts:
            ctx.line_to(x, horizon + y)
        ctx.line_to(W + 60, horizon + 2)
        ctx.close_path()
        ctx.set_source_rgba(*col, 0.85 * k)
        ctx.fill()
    for x, ph, v, r in _MOTES:                       # poeira dourada a subir devagar
        span = floor_y - 120
        y = floor_y - ((ph * span + v * t) % span)
        a = k * 0.8 * (0.5 + 0.5 * math.sin(t * 2 + x))
        ctx.set_source_rgba(1, 0.95, 0.78, a)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()
        if gctx is not None:
            gctx.set_source_rgba(1, 0.8, 0.4, a * 0.6)
            gctx.arc(x, y, r * 2.2, 0, 2 * math.pi)
            gctx.fill()


def heartbeats(times, amps=None):
    """[(t, amp)] para o ECG."""
    if amps is None:
        amps = [1.0] * len(times)
    return list(zip(times, amps))

