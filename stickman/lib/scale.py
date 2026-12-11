"""Balança de néon (#015 scale): poste central com mostrador, braço que inclina, dois pratos pendurados
por cordas, cada um com o seu letreiro. A inclinação é o placar da luta (theta > 0 = prato da DIREITA desce).

    B = Balance(pivot=(540, 795), arm=275, hang=380)
    (lx, ly), (rx, ry) = B.ends(theta)
    cx, rim = B.pan(side, theta, sway)       # side -1 esquerda, +1 direita; rim = y do topo do prato
    B.draw_post(ctx, gctx, floor, theta, pulse)
    B.draw_beam(ctx, gctx, theta, pulse, sway_l, sway_r)
    B.draw_pan(ctx, gctx, cx, rim, col, label, ...)
"""
import math

import cairo

from .core import FONT, draw_text, text_width

STEEL = (0.80, 0.82, 0.92)


def _neon_line(ctx, gctx, pts, col, width, alpha=1.0, glow=0.55, dark=True):
    for c, wd, rgba in (((ctx, width + 7, (0, 0, 0, 0.7 * alpha)) if dark else (None, 0, None)),
                        (gctx, width * 2.6, (*col, glow * alpha)), (ctx, width, (*col, alpha)),
                        (ctx, width * 0.38, (1, 1, 1, 0.8 * alpha))):
        if c is None:
            continue
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgba(*rgba)
        c.set_line_width(wd)
        c.move_to(*pts[0])
        for q in pts[1:]:
            c.line_to(*q)
        c.stroke()


class Balance:
    def __init__(self, pivot=(540, 795), arm=275, hang=380, pan_hw=125, bowl=46):
        self.px, self.py = pivot
        self.arm, self.hang, self.hw, self.bowl = arm, hang, pan_hw, bowl

    def ends(self, theta):
        a = math.radians(theta)
        c, s = math.cos(a) * self.arm, math.sin(a) * self.arm
        return (self.px - c, self.py - s), (self.px + c, self.py + s)

    def pan(self, side, theta, sway=0.0):
        e = self.ends(theta)[0 if side < 0 else 1]
        return e[0] + sway, e[1] + self.hang

    def max_tilt(self, floor):
        """Inclinação em que o fundo do prato que desce bate no chão."""
        rim0 = self.py + self.hang
        return math.degrees(math.asin(min(1.0, (floor - self.bowl - rim0) / self.arm)))

    # ---------- desenho ----------
    def draw_post(self, ctx, gctx, floor, theta, pulse=0.0, col_l=(1, 0.8, 0.3), col_r=(0.8, 0.1, 0.14),
                  light=1.0):
        """Poste, base e mostrador semicircular (metade esquerda na cor do sonho, direita na das desculpas)
        com o ponteiro preso ao braço (inclina para o lado que está a ganhar)."""
        x, y = self.px, self.py
        ctx.move_to(x - 82, floor)
        ctx.line_to(x - 40, floor - 40)
        ctx.line_to(x + 40, floor - 40)
        ctx.line_to(x + 82, floor)
        ctx.close_path()
        ctx.set_source_rgb(0.018, 0.018, 0.026)
        ctx.fill()
        _neon_line(ctx, gctx, [(x - 82, floor), (x - 40, floor - 40), (x + 40, floor - 40), (x + 82, floor)],
                   STEEL, 2.6, 0.85, 0.35 + 0.25 * pulse)
        ctx.rectangle(x - 9, y, 18, floor - 40 - y)
        ctx.set_source_rgb(0.02, 0.02, 0.03)
        ctx.fill()
        for xx in (x - 9, x + 9):
            _neon_line(ctx, gctx, [(xx, y + 20), (xx, floor - 40)], STEEL, 2.2, 0.8, 0.3 + 0.25 * pulse)
        # mostrador
        R = 78
        for a0, a1, col in ((math.pi, 1.5 * math.pi, col_l), (1.5 * math.pi, 2 * math.pi, col_r)):
            for c, wd, al in ((gctx, 16, (0.35 + 0.4 * pulse) * light), (ctx, 5, 0.85 * light)):
                c.set_source_rgba(*col, al)
                c.set_line_width(wd)
                c.new_sub_path()
                c.arc(x, y, R, a0 + 0.04, a1 - 0.04)
                c.stroke()
        for k in range(-4, 5):
            a = -math.pi / 2 + k * math.pi / 10
            ctx.set_source_rgba(*STEEL, 0.5)
            ctx.set_line_width(2)
            ctx.move_to(x + math.cos(a) * (R - 16), y + math.sin(a) * (R - 16))
            ctx.line_to(x + math.cos(a) * (R - 6), y + math.sin(a) * (R - 6))
            ctx.stroke()
        a = -math.pi / 2 + math.radians(theta) * 1.6        # ponteiro (exagerado para se ler)
        tip = (x + math.cos(a) * (R - 4), y + math.sin(a) * (R - 4))
        _neon_line(ctx, gctx, [(x, y), tip], (1, 1, 1), 3.4, 1.0, 0.7)

    def draw_beam(self, ctx, gctx, theta, pulse=0.0, sway=(0.0, 0.0), alpha=1.0):
        (lx, ly), (rx, ry) = self.ends(theta)
        _neon_line(ctx, gctx, [(lx, ly), (rx, ry)], STEEL, 7, alpha, 0.5 + 0.35 * pulse)
        for side, (ex, ey) in ((-1, (lx, ly)), (1, (rx, ry))):        # cordas até às bordas do prato
            cx, rim = self.pan(side, theta, sway[0 if side < 0 else 1])
            for dx in (-self.hw, self.hw):
                _neon_line(ctx, gctx, [(ex, ey), (cx + dx, rim)], STEEL, 1.8, 0.75 * alpha, 0.25 + 0.2 * pulse,
                           dark=False)
            for c, r, rgba in ((ctx, 9, (0.02, 0.02, 0.03, alpha)), (ctx, 9, None)):
                c.arc(ex, ey, r, 0, 2 * math.pi)
                if rgba:
                    c.set_source_rgba(*rgba)
                    c.fill()
                else:
                    c.set_source_rgba(*STEEL, alpha)
                    c.set_line_width(2.4)
                    c.stroke()
        ctx.arc(self.px, self.py, 14, 0, 2 * math.pi)
        ctx.set_source_rgb(0.02, 0.02, 0.03)
        ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.9 * alpha)
        ctx.set_line_width(3)
        ctx.stroke()

    def draw_pan(self, ctx, gctx, cx, rim, col, label, label_col=None, light=1.0, pulse=0.0, hot=0.0):
        """Prato: tabuleiro com aro de néon na cor do lado e taça por baixo com o letreiro à frente.
        light 0..1 (apaga o néon na crise), hot 0..1 (explosão de luz: o prato fica a arder)."""
        hw, d = self.hw, self.bowl
        bw = hw * 0.68
        ctx.move_to(cx - hw, rim)
        ctx.curve_to(cx - hw, rim + d * 0.6, cx - bw, rim + d, cx - bw + 10, rim + d)
        ctx.line_to(cx + bw - 10, rim + d)
        ctx.curve_to(cx + bw, rim + d, cx + hw, rim + d * 0.6, cx + hw, rim)
        ctx.close_path()
        path = ctx.copy_path()
        lg = cairo.LinearGradient(0, rim, 0, rim + d)
        lg.add_color_stop_rgba(0, col[0] * 0.25, col[1] * 0.25, col[2] * 0.25, 0.95)
        lg.add_color_stop_rgba(1, 0.015, 0.015, 0.02, 0.95)
        ctx.set_source(lg)
        ctx.fill()
        if hot > 0:
            ctx.append_path(path)
            ctx.set_source_rgba(1, 0.92, 0.6, 0.55 * hot)
            ctx.fill()
        gl = (0.35 + 0.35 * pulse) * light + hot
        gctx.append_path(path)
        gctx.set_source_rgba(*col, min(1, 0.55 * gl))
        gctx.set_line_width(14)
        gctx.stroke()
        ctx.append_path(path)
        ctx.set_source_rgba(*col, 0.35 + 0.6 * light)
        ctx.set_line_width(3.2)
        ctx.stroke()
        _neon_line(ctx, gctx, [(cx - hw - 6, rim), (cx + hw + 6, rim)], col, 5, 0.4 + 0.6 * light, min(1, 0.7 * gl))
        lc = label_col or col
        size = 30
        sp = 3
        w = text_width(ctx, label, size, sp, FONT)
        if w > bw * 2 + 30:
            size *= (bw * 2 + 30) / w
            sp *= (bw * 2 + 30) / w
        ty = rim + d * 0.5 + size * 0.36
        a = 0.3 + 0.7 * light
        draw_text(gctx, label, cx, ty, size, (*lc, min(1, (0.5 + 0.5 * pulse) * light + hot)), sp, "center")
        draw_text(ctx, label, cx, ty, size, (*lc, a), sp, "center")
        draw_text(ctx, label, cx, ty, size, (1, 1, 1, 0.35 * a + 0.4 * hot), sp, "center")


def spotlight(ctx, x_top, x, y, half_w, col, alpha):
    """Cone de luz de teatro de cima até (x, y) com poça elíptica."""
    if alpha <= 0.002:
        return
    lg = cairo.LinearGradient(0, 0, 0, y)
    lg.add_color_stop_rgba(0, *col, 0.0)
    lg.add_color_stop_rgba(1, *col, alpha)
    ctx.move_to(x_top - 20, 0)
    ctx.line_to(x_top + 20, 0)
    ctx.line_to(x + half_w, y)
    ctx.line_to(x - half_w, y)
    ctx.close_path()
    ctx.set_source(lg)
    ctx.fill()
    rg = cairo.RadialGradient(x, y, 0, x, y, half_w * 1.1)
    rg.add_color_stop_rgba(0, *col, alpha * 1.6)
    rg.add_color_stop_rgba(1, *col, 0)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(1, 0.22)
    ctx.translate(-x, -y)
    ctx.arc(x, y, half_w * 1.1, 0, 2 * math.pi)
    ctx.set_source(rg)
    ctx.fill()
    ctx.restore()


# ---------- YOU a puxar o prato por uma corda (#015 v2) ----------
def _unit(v):
    n = math.hypot(*v) or 1.0
    return (v[0] / n, v[1] / n)


def _rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def _pick(S, a, target, l1, l2, key):
    j1, e1 = S.ik2(a, target, l1, l2, 1)
    j2, e2 = S.ik2(a, target, l1, l2, -1)
    return (j1, e1) if key(j1) >= key(j2) else (j2, e2)


def tug_pose(S, fx, floor, anchor, lean=35.0, heave=0.0, tremble=(0.0, 0.0), toes=0.0):
    """Cabo de guerra, virado para a ESQUERDA: pé da frente em fx, anca atrás e baixa, corpo deitado para trás
    `lean` graus, braços esticados ao longo da corda até ao ponto `anchor` (onde a corda está presa).
    heave 0..1 = puxão (deita-se mais e baixa a anca); toes 0..1 = em bicos de pés (a corda já não chega).
    Devolve (pose, mãos)."""
    K = S.K
    lam = math.radians(lean + 12 * heave)
    leg = (S.THIGH + S.SHIN) * (0.86 - 0.12 * heave + 0.1 * toes)
    lift = 10 * K * toes
    foot_f, foot_b = (fx, floor), (fx + 20 * K, floor)
    hip = (fx + math.sin(lam) * leg + 8 * K + tremble[0], floor - lift - math.cos(lam) * leg + tremble[1])
    lt = lam - math.radians(8)
    neck = (hip[0] + math.sin(lt) * S.TORSO, hip[1] - math.cos(lt) * S.TORSO)
    arms = (S.UPPER + S.FORE) * 0.96
    u = _unit((anchor[0] - neck[0], anchor[1] - neck[1]))
    ha = (neck[0] + u[0] * arms, neck[1] + u[1] * arms)
    hb = (neck[0] + u[0] * (arms - 9 * K), neck[1] + u[1] * (arms - 9 * K))
    hd = _rot((math.sin(lt), -math.cos(lt)), 0.3 + 0.15 * heave)        # cabeça para trás, a fazer força
    head = (neck[0] + hd[0] * (S.HEAD_R + 4 * K), neck[1] + hd[1] * (S.HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    fl = (foot_f[0], foot_f[1] - lift)
    fr = (foot_b[0], foot_b[1] - lift * 0.6)
    for nm, ft in (("L", fl), ("R", fr)):
        p["knee" + nm], p["foot" + nm] = _pick(S, hip, ft, S.THIGH, S.SHIN, key=lambda j: -j[0])   # joelhos à frente
    p["elbL"], p["handL"] = _pick(S, neck, ha, S.UPPER, S.FORE, key=lambda j: j[1])
    p["elbR"], p["handR"] = _pick(S, neck, hb, S.UPPER, S.FORE, key=lambda j: j[1])
    return p, (ha, hb)


def rope_hang_pose(S, hand_a, hand_b, swing, t, pull=0.0, kick=1.0):
    """Pendurado na corda (mãos uma por cima da outra), corpo a baloiçar, pernas a espernear, cabeça para cima.
    pull 0..1 = tenta içar-se (cotovelos dobram)."""
    K = S.K
    dn = (math.sin(swing), math.cos(swing))
    hm = ((hand_a[0] + hand_b[0]) / 2, (hand_a[1] + hand_b[1]) / 2)
    A = (S.UPPER + S.FORE) * (0.93 - 0.4 * pull)
    neck = (hm[0] + dn[0] * A + 4 * K, hm[1] + dn[1] * A)
    td = _rot(dn, 0.25 * swing - 0.12)
    hip = (neck[0] + td[0] * S.TORSO, neck[1] + td[1] * S.TORSO)
    hd = _rot((-dn[0], -dn[1]), 0.45)
    head = (neck[0] + hd[0] * (S.HEAD_R + 4 * K), neck[1] + hd[1] * (S.HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    for nm, ph in (("L", 0.0), ("R", math.pi)):
        a_t = swing + 0.15 - 0.55 * kick * (0.5 + 0.5 * math.sin(9.5 * t + ph))     # coxa para a frente (-x)
        a_s = a_t + 0.5 + 0.5 * kick * (0.5 + 0.5 * math.sin(9.5 * t + ph + 1.2))   # canela dobra para trás
        knee = (hip[0] + math.sin(-a_t) * S.THIGH, hip[1] + math.cos(a_t) * S.THIGH)
        p["knee" + nm] = knee
        p["foot" + nm] = (knee[0] + math.sin(-a_t + a_s) * S.SHIN, knee[1] + math.cos(-a_t + a_s) * S.SHIN)
    for nm, hd_ in (("L", hand_a), ("R", hand_b)):
        p["elb" + nm], p["hand" + nm] = _pick(S, neck, hd_, S.UPPER, S.FORE, key=lambda j: -j[0])
    return p


def draw_rope(ctx, gctx, anchor, hands, length, floor, col, sway=0.0, alpha=1.0):
    """Corda de néon presa ao prato: esticada até às mãos e o resto pendurado (dobra no chão). Sem mãos = solta."""
    pts = [anchor]
    used = 0.0
    if hands is not None:
        pts.append(hands)
        used = math.hypot(hands[0] - anchor[0], hands[1] - anchor[1])
    rest = max(0.0, length - used)
    x, y = pts[-1]
    n = 8
    for i in range(1, n + 1):
        u = i / n
        nx, ny = x + sway * u * u * 0.4, y + rest * u
        if ny > floor - 2:                                       # deita-se no chão
            over = ny - (floor - 2)
            nx, ny = nx + over, floor - 2
        pts.append((nx, ny))
    _neon_line(ctx, gctx, pts, col, 3.0, alpha, 0.45)
    ex, ey = pts[-1]
    ctx.arc(ex, ey, 5, 0, 2 * math.pi)                           # nó na ponta
    ctx.set_source_rgba(*col, alpha)
    ctx.fill()


def strain_marks(ctx, gctx, head, r, col, t, alpha=1.0, side=1):
    """Três risquinhos de esforço a piscar à volta da cabeça."""
    if alpha <= 0:
        return
    for k, ang in enumerate((-0.9, -0.45, 0.0)):
        f = 0.5 + 0.5 * math.sin(t * 22 + k * 2.1)
        a = side * ang - math.pi / 2 + side * 0.9
        x0, y0 = head[0] + math.cos(a) * (r + 8), head[1] + math.sin(a) * (r + 8)
        x1, y1 = head[0] + math.cos(a) * (r + 18 + 6 * f), head[1] + math.sin(a) * (r + 18 + 6 * f)
        _neon_line(ctx, gctx, [(x0, y0), (x1, y1)], col, 2.4, alpha * (0.5 + 0.5 * f), 0.5, dark=False)
