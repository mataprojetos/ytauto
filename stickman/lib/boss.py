"""Boss GIGANTE de néon (#011 boss): silhueta enorme de perfil (virado para a esquerda, -x), olhos a
brilhar, cornos, espinhos nas costas, braço da frente articulado (patada / esmagar / apoio no chão),
racha no peito que cresce a cada golpe e explosão em fragmentos de luz. Tudo função dos parâmetros
(sem estado), para render em paralelo.

    g = geometry(floor_y, rise, crouch, flinch, breath, hand, back_hand, rear)
    draw(ctx, gctx, g, col, glow, eyes, crack, crack_col, spread)        # corpo + racha
    fragments(ctx, gctx, g, age, seed, cols)                              # explosão (age em s)
    capsule / smooth_closed: formas com contorno néon e interior escuro (apagam o brilho por trás).
"""
import math
import random

import cairo

from .core import clamp, lerp

DARK = (0.03, 0.018, 0.045)


def smooth_closed(ctx, pts, k=0.5):
    """Caminho fechado suave (Catmull-Rom) pelos pontos."""
    n = len(pts)
    ctx.move_to(*pts[0])
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3)
        ctx.curve_to(*c1, *c2, *p2)
    ctx.close_path()


def capsule(ctx, a, b, ra, rb):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    ctx.new_sub_path()
    ctx.arc(b[0], b[1], rb, ang - math.pi / 2, ang + math.pi / 2)
    ctx.arc(a[0], a[1], ra, ang + math.pi / 2, ang + 3 * math.pi / 2)
    ctx.close_path()


def _shape(ctx, gctx, path, col, glow, lw=5.0, alpha=1.0, shade=0.13):
    """Interior escuro (com degradê leve da cor por cima), contorno néon com núcleo claro;
    na camada de brilho apaga o que está por trás e desenha o halo do contorno."""
    path(ctx)
    ctx.set_source_rgba(*DARK, alpha)
    ctx.fill_preserve()
    x0, y0, x1, y1 = ctx.fill_extents()
    lg = cairo.LinearGradient(0, y0, 0, y1)
    lg.add_color_stop_rgba(0, *col, shade * alpha)
    lg.add_color_stop_rgba(1, *col, 0.02 * alpha)
    ctx.set_source(lg)
    ctx.fill_preserve()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(*col, alpha)
    ctx.set_line_width(lw)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*[c + (1 - c) * 0.6 for c in col], alpha)
    ctx.set_line_width(lw * 0.4)
    ctx.stroke()
    gctx.save()
    gctx.set_operator(cairo.OPERATOR_DEST_OUT)
    path(gctx)
    gctx.set_source_rgba(0, 0, 0, alpha)
    gctx.fill()
    gctx.restore()
    path(gctx)
    gctx.set_line_join(cairo.LINE_JOIN_ROUND)
    gctx.set_source_rgba(*col, min(1, glow) * alpha)
    gctx.set_line_width(lw * 3.2)
    gctx.stroke()


def _ik(a, target, l1, l2, prefer_x=1):
    """Cotovelo/joelho do lado com maior x*prefer_x."""
    dx, dy = target[0] - a[0], target[1] - a[1]
    d = max(1e-3, min(math.hypot(dx, dy), l1 + l2 - 1e-3))
    ux, uy = dx / max(1e-6, math.hypot(dx, dy)), dy / max(1e-6, math.hypot(dx, dy))
    x = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - x * x))
    end = (a[0] + ux * d, a[1] + uy * d)
    best = None
    for s in (1, -1):
        j = (a[0] + ux * x - uy * h * s, a[1] + uy * x + ux * h * s)
        if best is None or j[0] * prefer_x > best[0] * prefer_x:
            best = j
    return best, end


def geometry(floor_y, rise=1.0, crouch=0.0, flinch=0.0, breath=0.0, hand=None, back_hand=None, rear=0.0,
             x=800.0, scale=1.18):
    """Pontos do esqueleto do boss em coordenadas do ecrã. rise 0..1 (a sair do chão),
    crouch 0..1 (de joelho), flinch (recuo do golpe, px/30), rear 0..1 (empina-se para trás)."""
    S_ = scale
    loc = lambda q: (x + (q[0] - x) / S_, floor_y + (q[1] - floor_y) / S_)    # ecrã -> local
    dy = (1 - rise) * 1150                                  # sobe a partir do chão (unidades do monstro)
    P = (x + flinch * 26 + rear * 40, floor_y - 350 + 270 * crouch - 60 * rear + breath * 5 + dy)
    C = (P[0] - 130 - 30 * crouch + flinch * 22 + rear * 120, P[1] - 330 + 40 * crouch - 40 * rear + breath * 3)
    Hd = (C[0] - 135 + flinch * 18 + rear * 70, C[1] - 215 + 30 * crouch - 30 * rear + breath * 2)
    SF = (C[0] - 55, C[1] - 125)
    SB = (C[0] + 140, C[1] - 140)
    hand = loc(hand) if hand else (C[0] - 160, C[1] + 330)
    back_hand = loc(back_hand) if back_hand else (SB[0] + 120, SB[1] + 520)
    hand = (hand[0], hand[1] + dy)
    back_hand = (back_hand[0], back_hand[1] + dy)
    EF, HF = _ik(SF, hand, 330, 330, prefer_x=1)
    EB, HB = _ik(SB, back_hand, 330, 330, prefer_x=1)
    # pernas: a da frente ajoelha (joelho no chão à frente), a de trás dobra
    hipF, hipB = (P[0] - 50, P[1] + 10), (P[0] + 80, P[1] - 5)
    footF_st, footB = (P[0] - 165, floor_y + dy), (P[0] + 175, floor_y + dy)
    kF_st, fF_st = _ik(hipF, footF_st, 235, 235, prefer_x=-1)
    kF_kn, fF_kn = (P[0] - 200, floor_y - 34 + dy), (P[0] + 60, floor_y - 18 + dy)
    kF = (lerp(kF_st[0], kF_kn[0], crouch), lerp(kF_st[1], kF_kn[1], crouch))
    fF = (lerp(fF_st[0], fF_kn[0], crouch), lerp(fF_st[1], fF_kn[1], crouch))
    kB, fB = _ik(hipB, footB, 240, 240, prefer_x=-1)
    CR = (C[0] - 95, C[1] + 115)             # ponto da racha (peito/esterno)
    L = dict(P=P, C=C, Hd=Hd, SF=SF, SB=SB, EF=EF, HF=HF, EB=EB, HB=HB, hipF=hipF, hipB=hipB,
             kF=kF, fF=fF, kB=kB, fB=fB, CR=CR)
    scr = {k: (x + (v[0] - x) * S_, floor_y + (v[1] - floor_y) * S_) for k, v in L.items()}
    return dict(L=L, scr=scr, x=x, S=S_, floor=floor_y, dy=dy, **scr)


def _torso_pts(g):
    C, P = g["C"], g["P"]
    c = lambda dx, dy: (C[0] + dx, C[1] + dy)
    p = lambda dx, dy: (P[0] + dx, P[1] + dy)
    return [c(-175, -55), c(-95, -195), c(35, -250), c(195, -175), c(235, 15), p(150, -50), p(125, 45),
            p(-40, 75), p(-125, 15), c(-130, 205), c(-195, 75)]


def _torso(g):
    pts = _torso_pts(g)
    return lambda c: smooth_closed(c, pts)


def _head_pts(g):
    H = g["Hd"]
    h = lambda dx, dy: (H[0] + dx, H[1] + dy)
    return [h(-95, -10), h(-60, -70), h(10, -95), h(85, -60), h(110, 20), h(70, 95), h(-10, 120),
            h(-105, 105), h(-120, 55)]


def _horn(g, side):
    H = g["Hd"]
    if side == 0:
        base = [(H[0] - 30, H[1] - 80), (H[0] + 30, H[1] - 88)]
        tip = (H[0] - 40, H[1] - 250)
        mid = (H[0] + 30, H[1] - 180)
    else:
        base = [(H[0] + 40, H[1] - 80), (H[0] + 95, H[1] - 50)]
        tip = (H[0] + 170, H[1] - 230)
        mid = (H[0] + 150, H[1] - 120)

    def path(c):
        c.move_to(*base[0])
        c.curve_to(mid[0] - 40, mid[1], tip[0] - 10, tip[1] + 40, *tip)
        c.curve_to(tip[0] + 20, tip[1] + 60, mid[0] + 30, mid[1] + 20, *base[1])
        c.close_path()
    return path


def _spikes(g):
    C, P = g["C"], g["P"]
    pts = []
    for i, (u, ln) in enumerate(((0.1, 70), (0.28, 95), (0.46, 85), (0.64, 70), (0.82, 55))):
        bx = lerp(C[0] + 20, C[0] + 235, u)
        by = lerp(C[1] - 248, C[1] + 10, u ** 1.4)
        ang = math.radians(-60 + 70 * u)
        tip = (bx + math.cos(ang) * ln, by + math.sin(ang) * ln)
        pts.append(((bx - 26, by + 6), tip, (bx + 24, by + 14)))

    def path(c):
        for a, b, d in pts:
            c.move_to(*a)
            c.line_to(*b)
            c.line_to(*d)
            c.close_path()
    return path


def _fist(g, key_e="EF", key_h="HF", r=72):
    E, Hh = g[key_e], g[key_h]
    ang = math.atan2(Hh[1] - E[1], Hh[0] - E[0])

    def path(c):
        c.new_sub_path()
        c.arc(Hh[0], Hh[1], r, 0, 2 * math.pi)
        for k in (-0.55, 0.0, 0.55):
            a = ang + k
            bx, by = Hh[0] + math.cos(a) * r * 0.8, Hh[1] + math.sin(a) * r * 0.8
            tx, ty = Hh[0] + math.cos(a) * r * 1.75, Hh[1] + math.sin(a) * r * 1.75
            px, py = -math.sin(a) * 18, math.cos(a) * 18
            c.move_to(bx + px, by + py)
            c.line_to(tx, ty)
            c.line_to(bx - px, by - py)
            c.close_path()
    return path


def draw(ctx, gctx, g, col, glow=0.8, eyes=1.0, eye_col=(1.0, 0.35, 0.6), crack=0.0, crack_col=(1, 0.85, 0.5),
         spread=0.0, alpha=1.0, clip_floor=True, seed=7, crack_top=False):
    """Desenha o boss. crack 0..1 = tamanho da racha no peito; spread 0..1 = rachas por todo o corpo."""
    G = g
    for c in (ctx, gctx):
        c.save()
        if clip_floor:
            c.rectangle(-400, -400, 2000, g["floor"] + 400 + 6)
            c.clip()
        c.translate(g["x"], g["floor"])
        c.scale(g["S"], g["S"])
        c.translate(-g["x"], -g["floor"])
    g = dict(G["L"], floor=G["floor"])
    sh = lambda path, lw=5.0: _shape(ctx, gctx, path, col, glow, lw, alpha)
    # braço de trás e perna de trás (mais escuros: atrás do corpo)
    back = tuple(v * 0.7 for v in col)
    _shape(ctx, gctx, lambda c: capsule(c, g["SB"], g["EB"], 70, 60), back, glow * 0.7, 4, alpha)
    _shape(ctx, gctx, lambda c: capsule(c, g["EB"], g["HB"], 60, 52), back, glow * 0.7, 4, alpha)
    _shape(ctx, gctx, _fist(g, "EB", "HB", 60), back, glow * 0.7, 4, alpha)
    _shape(ctx, gctx, lambda c: capsule(c, g["hipB"], g["kB"], 105, 80), back, glow * 0.7, 4, alpha)
    _shape(ctx, gctx, lambda c: capsule(c, g["kB"], g["fB"], 80, 60), back, glow * 0.7, 4, alpha)
    _shape(ctx, gctx, lambda c: (capsule(c, (g["fB"][0] - 70, g["fB"][1] - 30), (g["fB"][0] + 40, g["fB"][1] - 30), 32, 30)),
           back, glow * 0.7, 4, alpha)
    # perna da frente
    sh(lambda c: capsule(c, g["hipF"], g["kF"], 115, 85))
    sh(lambda c: capsule(c, g["kF"], g["fF"], 85, 62))
    fF = g["fF"]
    sh(lambda c: capsule(c, (fF[0] - 80, fF[1] - 32), (fF[0] + 40, fF[1] - 32), 34, 32))
    # cornos (atrás da cabeça), corpo, espinhos, cabeça
    sh(_horn(g, 1), 4)
    sh(_spikes(g), 4)
    torso = _torso(g)
    sh(torso, 6)
    _details(ctx, gctx, g, col, alpha)
    sh(lambda c: capsule(c, (g["C"][0] - 70, g["C"][1] - 160), g["Hd"], 80, 70))   # pescoço grosso
    sh(lambda c: smooth_closed(c, _head_pts(g)), 5)
    sh(_horn(g, 0), 4)
    _face(ctx, gctx, g, eyes, eye_col, alpha)
    # racha (presa ao tronco)
    if (crack > 0 or spread > 0) and not crack_top:
        _cracks(ctx, gctx, g, crack, spread, crack_col, torso, seed)
    # braço da frente (por cima de tudo)
    sh(lambda c: capsule(c, g["SF"], g["EF"], 80, 68))
    sh(lambda c: capsule(c, g["EF"], g["HF"], 68, 58))
    sh(_fist(g), 5)
    if (crack > 0 or spread > 0) and crack_top:       # racha por cima do braço (boss pequeno: lê-se sempre)
        _cracks(ctx, gctx, g, crack, spread, crack_col, torso, seed)
    for c in (ctx, gctx):
        c.restore()


def _details(ctx, gctx, g, col, alpha):
    """Placas do peito e costelas (linhas finas da cor, sem halo forte)."""
    C, P = g["C"], g["P"]
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(*col, 0.45 * alpha)
    ctx.set_line_width(3)
    ctx.move_to(C[0] - 170, C[1] - 30)
    ctx.curve_to(C[0] - 120, C[1] + 40, C[0] - 40, C[1] + 50, C[0] + 10, C[1] - 10)
    ctx.stroke()
    for i in range(4):
        y = C[1] + 90 + i * 45
        ctx.move_to(C[0] - 120 + i * 6, y)
        ctx.curve_to(C[0] - 60, y + 18, C[0] + 20, y + 14, C[0] + 70 - i * 10, y - 8)
        ctx.stroke()
    ctx.move_to(C[0] + 60, C[1] - 210)
    ctx.curve_to(C[0] + 150, C[1] - 120, C[0] + 170, C[1] + 60, P[0] + 90, P[1] - 30)
    ctx.stroke()


def _face(ctx, gctx, g, eyes, eye_col, alpha):
    H = g["Hd"]
    # boca com dentes
    ctx.set_line_join(cairo.LINE_JOIN_MITER)
    ctx.move_to(H[0] - 112, H[1] + 62)
    for i in range(7):
        ctx.line_to(H[0] - 104 + i * 15, H[1] + (48 if i % 2 == 0 else 74))
    ctx.set_source_rgba(*eye_col, 0.55 * alpha * max(0.3, eyes))
    ctx.set_line_width(3)
    ctx.stroke()
    if eyes <= 0:
        return
    k = eyes
    for ex, ey, s in ((H[0] - 70, H[1] - 6, 1.0), (H[0] - 18, H[1] - 14, 0.8)):
        def eye(c, grow=1.0):
            c.save()
            c.translate(ex, ey)
            c.rotate(0.32)
            c.scale(s * grow, s * grow)
            c.move_to(-26, 0)
            c.curve_to(-10, -14, 14, -12, 26, -4)
            c.curve_to(12, 10, -10, 10, -26, 0)
            c.close_path()
            c.restore()
        rg = cairo.RadialGradient(ex, ey, 0, ex, ey, 90 * s)
        rg.add_color_stop_rgba(0, *eye_col, 0.45 * k * alpha)
        rg.add_color_stop_rgba(1, *eye_col, 0)
        ctx.set_source(rg)
        ctx.arc(ex, ey, 90 * s, 0, 2 * math.pi)
        ctx.fill()
        eye(ctx)
        ctx.set_source_rgba(*eye_col, min(1, k) * alpha)
        ctx.fill()
        eye(ctx, 0.5)
        ctx.set_source_rgba(1, 1, 1, min(1, k) * alpha)
        ctx.fill()
        eye(gctx, 1.6)
        gctx.set_source_rgba(*eye_col, min(1, k) * alpha)
        gctx.fill()


_NET = {}


def _net(seed, n):
    key = (seed, n)
    if key not in _NET:
        r = random.Random(seed)
        rays = []
        for i in range(n):
            a = 2 * math.pi * (i + r.uniform(-0.35, 0.35)) / n
            ln = r.uniform(0.5, 1.0)
            pts, br = [(0.0, 0.0)], []
            for k in range(1, 8):
                a += r.uniform(-0.35, 0.35)
                d = ln * k / 7
                pts.append((math.cos(a) * d, math.sin(a) * d))
                if k in (3, 5) and r.random() < 0.6:
                    b = a + r.choice((-1, 1)) * r.uniform(0.5, 0.9)
                    br.append((k, [(pts[-1][0], pts[-1][1]),
                                   (pts[-1][0] + math.cos(b) * ln * 0.25, pts[-1][1] + math.sin(b) * ln * 0.25)]))
            rays.append((pts, br))
        _NET[key] = rays
    return _NET[key]


def _cracks(ctx, gctx, g, crack, spread, col, torso, seed):
    x, y = g["CR"]
    size = 25 + 230 * crack + 700 * spread
    rays = _net(seed, 9 + int(10 * spread))
    grow = clamp(crack * 1.4 + spread)
    # luz a sair da racha
    rad = 60 + 260 * crack + 900 * spread
    rg = cairo.RadialGradient(x, y, 0, x, y, rad)
    rg.add_color_stop_rgba(0, *col, min(1, 0.25 + 0.5 * crack + spread))
    rg.add_color_stop_rgba(1, *col, 0)
    for c in (ctx, gctx):
        c.save()
        torso(c)
        c.clip()
        c.set_source(rg)
        c.paint()
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        for wd, rgba in (((14, (*col, 0.9)),) if c is gctx else
                         ((9, (0, 0, 0, 0.6)), (4.5 + 3 * spread, (*col, 1)), (1.8 + spread, (1, 1, 1, 1)))):
            c.set_source_rgba(*rgba)
            for pts, br in rays:
                n = max(2, int(len(pts) * grow + 0.999))
                c.set_line_width(wd)
                c.move_to(x, y)
                for q in pts[1:n]:
                    c.line_to(x + q[0] * size, y + q[1] * size)
                c.stroke()
                for k, seg in br:
                    if k < n:
                        c.set_line_width(wd * 0.6)
                        c.move_to(x + seg[0][0] * size, y + seg[0][1] * size)
                        c.line_to(x + seg[1][0] * size, y + seg[1][1] * size)
                        c.stroke()
        c.restore()


def _segments(g):
    """Ossos com raio (para espalhar fragmentos pelo corpo)."""
    return [(g["SF"], g["EF"], 70), (g["EF"], g["HF"], 60), (g["hipF"], g["kF"], 95), (g["kF"], g["fF"], 70),
            (g["hipB"], g["kB"], 90), (g["SB"], g["EB"], 60), ((g["C"][0] - 80, g["C"][1] - 120), g["P"], 210),
            ((g["C"][0] - 100, g["C"][1]), (g["C"][0] + 150, g["C"][1] - 80), 190), (g["Hd"], g["Hd"], 110)]


def fragments(ctx, gctx, g, age, seed, cols, n=170, life=1.7):
    """Explosão: o corpo parte-se em triângulos de luz que voam a partir da racha (age em s)."""
    if not 0 <= age < life:
        return
    g = g["scr"]
    r = random.Random(seed)
    segs = _segments(g)
    wsum = [math.hypot(b[0] - a[0], b[1] - a[1]) + rr * 2 for a, b, rr in segs]
    cx, cy = g["CR"]
    for i in range(n):
        a, b, rr = r.choices(segs, wsum)[0]
        u = r.random()
        ox, oy = r.uniform(-1, 1) * rr * 0.8, r.uniform(-1, 1) * rr * 0.8
        x0, y0 = lerp(a[0], b[0], u) + ox, lerp(a[1], b[1], u) + oy
        dx, dy = x0 - cx, y0 - cy
        d = math.hypot(dx, dy) + 1e-3
        sp = r.uniform(250, 1300) * (0.6 + 0.4 * min(1, 300 / d))
        vx, vy = dx / d * sp + r.uniform(-80, 80), dy / d * sp - r.uniform(100, 380)
        lf = life * r.uniform(0.5, 1.0)
        if age > lf:
            continue
        drag = (1 - math.exp(-2.2 * age)) / 2.2
        px, py = x0 + vx * drag, y0 + vy * drag + 260 * age * age
        s = r.uniform(12, 46) * (1 - 0.5 * age / lf)
        rot = r.uniform(0, 6.28) + r.uniform(-9, 9) * age
        al = (1 - age / lf) ** 1.2
        col = r.choice(cols)
        pts = [(px + math.cos(rot + k * 2.1 + r.uniform(-0.3, 0.3)) * s,
                py + math.sin(rot + k * 2.1 + r.uniform(-0.3, 0.3)) * s) for k in range(3)]
        for c, mode in ((gctx, 0), (ctx, 1)):
            c.move_to(*pts[0])
            c.line_to(*pts[1])
            c.line_to(*pts[2])
            c.close_path()
            if mode == 0:
                c.set_source_rgba(*col, al)
                c.fill()
            else:
                c.set_source_rgba(*[v + (1 - v) * 0.5 for v in col], al)
                c.fill_preserve()
                c.set_source_rgba(1, 1, 1, al)
                c.set_line_width(1.5)
                c.stroke()
