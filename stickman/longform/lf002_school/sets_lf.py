"""LF002 · cenários novos (ilustração plana 3D, mesmo estilo de `lib2/sets.py`), reutilizáveis noutros capítulos.

- `face` (polígono com sombreado e corte das faces de costas), `gable_house` (casa de 2 pisos com telhado de duas
  águas, porta e alpendre, janelas com portadas na cor da família), `picket_fence` (cerca de madeira com buraco),
  `mailbox`, `street_day` (a rua do Ethan e do Ryan: estrada, passeio, relva, as duas casas e a cerca).
- `school_ext` (escola de tijolo com escadaria e alunos), `bus_interior` (autocarro escolar por dentro),
  `shop_back` (traseiras da mercearia: parede de tijolo, contentor, grades, tabela de basquetebol partida).
- `roof_night` (telhado do prédio do Ryan à noite: parapeito, depósito de água, cidade iluminada) e
  `old_hospital` (o hospital velho ao longe numa colina, janelas acesas e cruz vermelha).
"""
import math

import cairo
import numpy as np

from lf_core import S, r3d, v, LINE, PI, W, H, td

WOOD_FENCE = (0.86, 0.80, 0.68)
GRASS = (0.46, 0.66, 0.36)
ASPHALT = (0.33, 0.34, 0.37)
PAVE = (0.80, 0.78, 0.74)
BRICK = (0.66, 0.36, 0.28)


def face(ctx, cam, pts, col, lw=1.6, amb=0.62, both=False, line=LINE, seamless=False):
    """Polígono plano sombreado pela normal; não desenha se estiver de costas para a câmara (salvo both)."""
    p = [np.asarray(q, float) for q in pts]
    n = np.cross(p[1] - p[0], p[2] - p[0])
    nn = np.linalg.norm(n)
    if nn < 1e-9:
        return
    n = n / nn
    facing = float(np.dot(cam.pos - p[0], n)) > 0
    if not facing:
        if not both:
            return
        n = -n
    c_ = S.shade(col, n, amb)
    S.poly(ctx, cam, p, c_, c_ if seamless else line, 1.0 if seamless else lw)


# ---------------------------------------------------------------- casas e rua
def gable_house(ctx, cam, x0, x1, z0, z1, h=5.6, roof_h=2.2, wall=(0.95, 0.93, 0.86), roof=(0.50, 0.34, 0.30),
                trim=(0.20, 0.36, 0.66), door_u=None, lit=0.0, night=False):
    """Casa vista da rua (fachada em z0, virada para -z). Telhado de duas águas ao longo de x.
    Ordem: água de trás -> paredes -> empenas -> água da frente (a casa tapa o beiral de trás, que com a câmara
    abaixo do telhado aparece por cima da fachada)."""
    zm = (z0 + z1) / 2
    ov = 0.35                                         # beiral à frente e atrás
    ox = 0.10                                         # nas empenas o telhado fica quase rente à parede
    T = 0.16                                          # grossura do telhado (vê-se nas pontas)
    rt = h + roof_h

    def quad(pts, out, col, lw=1.4):
        c = sum(pts) / len(pts)
        if float(np.dot(cam.pos - c, out)) > 0:
            S.poly(ctx, cam, pts, S.shade(col, r3d.norm(out), 0.62), LINE, lw)

    def slab(zs):
        """Uma água do telhado como laje com grossura: zs = z do beiral (z0 - ov ou z1 + ov)."""
        e0, e1 = v(x0 - ox, h - 0.15, zs), v(x1 + ox, h - 0.15, zs)
        r0, r1 = v(x0 - ox, rt, zm), v(x1 + ox, rt, zm)
        dn = v(0, -T, 0)
        slope = r3d.norm(r0 - e0)
        up = r3d.norm(np.cross(slope, v(1, 0, 0)) if zs < zm else np.cross(v(1, 0, 0), slope))
        if up[1] < 0:
            up = -up
        kw = ov / abs(zm - zs)                        # só a parte que sai da parede (o resto fica dentro da casa)
        w0, w1 = e0 + (r0 - e0) * kw, e1 + (r1 - e1) * kw
        quad([e0 + dn, e1 + dn, w1 + dn, w0 + dn], -up, S.mul(roof, 0.75))           # por baixo do beiral
        quad([e0 + dn, e1 + dn, e1, e0], v(0, 0, -1 if zs < zm else 1), S.mul(roof, 0.85))  # testa do beiral
        quad([e0 + dn, e0, r0, r0 + dn], v(-1, 0, 0), S.mul(roof, 0.70))             # pontas das empenas
        quad([e1 + dn, e1, r1, r1 + dn], v(1, 0, 0), S.mul(roof, 0.70))
        quad([e0, e1, r1, r0], up, roof)                                                # telhas
        nf = up
        if float(np.dot(cam.pos - (e0 + r1) / 2, nf)) > 0:
            for k in np.linspace(0.12, 0.88, 6):
                a = e0 + (r0 - e0) * k
                b = e1 + (r1 - e1) * k
                S.seg(ctx, cam, a, b, S.mul(roof, 0.68), 1.0)
    slab(z1 + ov)                                     # água de trás primeiro (atrás das paredes e empenas)
    S.box(ctx, cam, x0, x1, 0, h, z0, z1, wall, lw=1.8)
    face(ctx, cam, [v(x0, h - 0.01, z0), v(x0, h - 0.01, z1), v(x0, rt - 0.12, zm)], wall, seamless=True)
    face(ctx, cam, [v(x1, h - 0.01, z1), v(x1, h - 0.01, z0), v(x1, rt - 0.12, zm)], wall, seamless=True)
    slab(z0 - ov)                                     # água da frente
    S.seg(ctx, cam, v(x0 - ox, rt + 0.01, zm), v(x1 + ox, rt + 0.01, zm), LINE, 2.2)   # cumeeira
    # porta, alpendre e degraus
    du = door_u if door_u is not None else (x0 + x1) / 2
    S.box(ctx, cam, du - 0.9, du + 0.9, 0, 0.18, z0 - 1.2, z0, (0.78, 0.76, 0.72), lw=1.2)
    S.box(ctx, cam, du - 0.75, du + 0.75, 0.18, 0.34, z0 - 0.7, z0, (0.80, 0.78, 0.74), lw=1.2)
    front_door(ctx, cam, z0, du, 0.34, trim, night)    # assente no degrau de cima (antes começava no chão)
    S.box(ctx, cam, du - 1.05, du + 1.05, 2.45, 2.58, z0 - 1.3, z0, S.mul(wall, 0.95), lw=1.2)   # pala
    for sx in (-0.95, 0.95):
        S.box(ctx, cam, du + sx - 0.05, du + sx + 0.05, 0.34, 2.45, z0 - 1.2, z0 - 1.1, (0.96, 0.96, 0.95), lw=1.0)
    # janelas com portadas na cor da família
    glass = (0.62, 0.78, 0.90) if not night else (0.20, 0.24, 0.36)
    lit_glass = (1.0, 0.86, 0.55)
    rng = np.random.default_rng(int(abs(x0) * 7))
    # menos janelas e simétricas à volta da porta (pedido do dono): em cima 3 (uma por cima da porta), em baixo
    # uma de cada lado da porta; tudo centrado na fachada
    ww, gap = 1.1, 2.7
    layout = [((0.9, 2.2), (-gap, gap)), ((3.3, 4.6), (-gap, 0.0, gap))]
    for (y0, y1), offs in layout:
        for off in offs:
            u = du + off - ww / 2
            g = lit_glass if (night and rng.random() < lit) else glass
            S.frame_rect(ctx, cam, ("z", z0), u, u + ww, y0, y1, (0.97, 0.97, 0.96), g, t=0.07)
            S.poly(ctx, cam, S.wall_rect(("z", z0), u + ww / 2 - 0.02, u + ww / 2 + 0.02, y0, y1, 0.012),
                   (0.97, 0.97, 0.96), LINE, 0.8)
            for su in (u - 0.42, u + ww + 0.07):
                S.poly(ctx, cam, S.wall_rect(("z", z0), su, su + 0.35, y0 - 0.05, y1 + 0.05, 0.010), trim, LINE, 1.0)
    return du


def front_door(ctx, cam, z0, du, y0, col, night=False, w=0.96, h=2.10):
    """Porta da rua na fachada z0: aro branco, soleira, 4 almofadas, postigo de vidro em cima, puxador."""
    u0, u1 = du - w / 2, du + w / 2
    pl = ("z", z0)
    S.poly(ctx, cam, S.wall_rect(pl, u0 - 0.08, u1 + 0.08, y0, y0 + h + 0.09, 0.004), (0.96, 0.96, 0.95), LINE, 1.4)
    S.poly(ctx, cam, S.wall_rect(pl, u0, u1, y0, y0 + h, 0.008), col, LINE, 1.4)
    dk = S.mul(col, 0.82)
    m = 0.10
    for (a, b, c, d) in ((u0 + m, du - 0.04, y0 + 0.15, y0 + 0.85), (du + 0.04, u1 - m, y0 + 0.15, y0 + 0.85),
                         (u0 + m, du - 0.04, y0 + 0.97, y0 + 1.45), (du + 0.04, u1 - m, y0 + 0.97, y0 + 1.45)):
        S.poly(ctx, cam, S.wall_rect(pl, a, b, c, d, 0.011), dk, LINE, 0.9)
    glass = (1.0, 0.85, 0.55) if night else (0.80, 0.88, 0.95)
    S.poly(ctx, cam, S.wall_rect(pl, u0 + m, u1 - m, y0 + 1.58, y0 + h - 0.12, 0.011), glass, LINE, 1.0)
    S.box(ctx, cam, u0 - 0.10, u1 + 0.10, y0 - 0.03, y0 + 0.02, z0 - 0.08, z0, (0.70, 0.68, 0.64), lw=1.0)  # soleira
    p = v(u1 - 0.10, y0 + 1.0, z0 - 0.03)
    x, y = cam.px(p)
    rr = 0.03 * cam.scale(p)
    ctx.new_path()
    ctx.arc(x, y, rr + 1, 0, 2 * PI)
    ctx.set_source_rgb(*LINE)
    ctx.fill()
    ctx.arc(x, y, rr, 0, 2 * PI)
    ctx.set_source_rgb(0.88, 0.76, 0.36)
    ctx.fill()


def picket_fence(ctx, cam, x, za, zb, h=1.25, hole=None, col=WOOD_FENCE, step=0.16, side=+1):
    """Cerca de estacas ao longo de z em x. hole = (z0, z1, altura) = estacas partidas/em falta (o buraco)."""
    if hole:                                         # a travessa de baixo está partida no buraco
        S.box(ctx, cam, x - 0.03, x + 0.03, 0.30, 0.38, za, hole[0] - 0.05, S.mul(col, 0.85), lw=1.0)
        S.box(ctx, cam, x - 0.03, x + 0.03, 0.30, 0.38, hole[1] + 0.1, zb, S.mul(col, 0.85), lw=1.0)
    else:
        S.box(ctx, cam, x - 0.03, x + 0.03, 0.30, 0.38, za, zb, S.mul(col, 0.85), lw=1.0)
    S.box(ctx, cam, x - 0.03, x + 0.03, h - 0.38, h - 0.30, za, zb, S.mul(col, 0.85), lw=1.0)
    for z in np.arange(za, zb, step):
        top = h
        bot = 0.0
        if hole and hole[0] <= z <= hole[1]:
            k = (z - hole[0]) / (hole[1] - hole[0])
            bot = hole[2] * (0.90 + 0.10 * math.sin(k * PI * 3.1))     # estaca partida: só o bocado de cima
            if bot > top - 0.25:
                continue
        zz0, zz1 = z, z + step * 0.72
        xs = x + 0.035 * side
        p = [v(xs, bot, zz0), v(xs, bot, zz1), v(xs, top - 0.06, zz1), v(xs, top, (zz0 + zz1) / 2),
             v(xs, top - 0.06, zz0)]
        S.poly(ctx, cam, p, S.shade(col, v(side, 0, 0)) if True else col, LINE, 1.1)
        if bot > 0.02:                                   # ponta lascada em baixo
            S.poly(ctx, cam, [v(xs, bot, zz0), v(xs, bot - 0.06, (zz0 + zz1) / 2 - 0.01), v(xs, bot, zz1)],
                   S.mul(col, 0.8), LINE, 0.9)


def envelope(ctx, cam, c, ex, ey, w=0.24, h=0.15, seal=(0.78, 0.10, 0.12), lw=1.2, back=True):
    """Envelope branco (ex = comprido, ey = para baixo). back=True mostra a aba com o selo de lacre vermelho."""
    c, ex, ey = np.asarray(c, float), r3d.norm(ex), r3d.norm(ey)
    pts = [c - ex * w / 2 - ey * h / 2, c + ex * w / 2 - ey * h / 2, c + ex * w / 2 + ey * h / 2,
           c - ex * w / 2 + ey * h / 2]
    S.poly(ctx, cam, pts, (0.98, 0.98, 0.96), LINE, lw)
    if back:
        S.poly(ctx, cam, [pts[0], pts[1], c + ey * h * 0.08], (0.93, 0.93, 0.90), LINE, lw * 0.8)
        x, y = cam.px(c + ey * h * 0.06)
        rr = max(2.0, 0.020 * cam.scale(c))
        ctx.new_path()
        ctx.arc(x, y, rr + 1, 0, 2 * PI)
        ctx.set_source_rgb(*LINE)
        ctx.fill()
        ctx.arc(x, y, rr, 0, 2 * PI)
        ctx.set_source_rgb(*seal)
        ctx.fill()


def mailbox(ctx, cam, x, z, col=(0.30, 0.32, 0.36), flag=(0.86, 0.12, 0.14), flag_up=0.0, open_=0.0,
            letter=False):
    """Caixa do correio americana num poste, aberta para a rua (-z). open_ 0..1 = tampa da frente a baixar;
    letter = envelope lá dentro (vê-se quando está aberta)."""
    S.box(ctx, cam, x - 0.04, x + 0.04, 0, 1.05, z - 0.04, z + 0.04, (0.55, 0.42, 0.30), lw=1.0)
    S.box(ctx, cam, x - 0.16, x + 0.16, 1.05, 1.30, z - 0.26, z + 0.26, col, lw=1.2)
    if open_ > 0:
        zf = z - 0.262
        S.poly(ctx, cam, [v(x - 0.14, 1.07, zf), v(x + 0.14, 1.07, zf), v(x + 0.14, 1.28, zf), v(x - 0.14, 1.28, zf)],
               (0.08, 0.08, 0.09), LINE, 1.0)
        if letter:
            envelope(ctx, cam, v(x, 1.13, zf + 0.10), v(1, 0, 0), v(0, 0, 1), w=0.22, h=0.16, back=False)
        a = open_ * PI * 0.55
        hinge_y = 1.07
        tip = v(0, math.cos(a), -math.sin(a)) * 0.21
        S.poly(ctx, cam, [v(x - 0.15, hinge_y, zf), v(x + 0.15, hinge_y, zf),
                          v(x + 0.15, hinge_y + tip[1], zf + tip[2]), v(x - 0.15, hinge_y + tip[1], zf + tip[2])],
               S.mul(col, 1.15), LINE, 1.2)
    a = flag_up * PI / 2
    base = v(x + 0.17, 1.12, z + 0.12)
    tip = base + v(0, math.sin(a), -math.cos(a)) * 0.22
    S.seg(ctx, cam, base, tip, LINE, 4)
    S.seg(ctx, cam, base, tip, flag, 2.5)


ETHAN_HOUSE = (-11.0, -2.2, 0.0, 8.0)
RYAN_HOUSE = (2.2, 11.0, 0.0, 8.0)
FENCE_X = 0.0
HOLE = (-2.15, -1.30, 0.92)            # buraco na cerca (z0, z1, altura das estacas partidas)


def _tree_list(seed, zones, n):
    rng = np.random.default_rng(seed)
    out = []
    for (xa, xb, za, zb) in zones:
        for _ in range(n):
            out.append((rng.uniform(xa, xb), rng.uniform(za, zb), rng.uniform(4.5, 7.5), rng.uniform(1.6, 2.4),
                        int(rng.integers(0, 999)), rng.uniform(-0.06, 0.06)))
    return out


# atrás das casas (quintais das traseiras) e ao fundo, dos dois lados da cerca
BACK_TREES = _tree_list(7, [(-24, -2.5, 9.5, 16.0), (2.5, 24, 9.5, 16.0), (-1.8, 1.8, 10.0, 15.0),
                            (-34, -14, 4.0, 14.0), (14, 34, 4.0, 14.0)], 6)
# só nos terrenos dos lados (pedido do dono): ao lado das casas e para trás, nunca à frente das fachadas
SIDE_TREES = _tree_list(9, [(-30, -14.0, 1.0, 9.0), (14.0, 30, 1.0, 9.0)], 6)


def trees(ctx, cam, lst):
    for (x, z, h, r, sd, dc) in sorted(lst, key=lambda q: -cam.depth(v(q[0], 2.0, q[1]))):
        if cam.depth(v(x, 2.0, z)) < 1.0:
            continue
        S.tree(ctx, cam, x, z, h, r, col=(0.34 + dc, 0.56 + dc, 0.32), seed=sd)


E_MAIL = ((-11.0 + -2.2) / 2 - 1.4, -5.6)     # caixas do correio (x, z)
R_MAIL = ((2.2 + 11.0) / 2 + 1.4, -5.6)


def mailboxes(ctx, cam, mail=None, side=None):
    """Caixas do correio; side = +1/-1 só as do lado x>0 / x<0 da cerca (para desenhar a do lado de lá antes da
    cerca e a do lado de cá depois: senão a cerca, mais longe, aparecia por cima da caixa)."""
    mb = mail or {}
    if side in (None, -1):
        mailbox(ctx, cam, *E_MAIL, col=(0.20, 0.36, 0.66), **mb.get("ethan", {}))
    if side in (None, 1):
        mailbox(ctx, cam, *R_MAIL, col=(0.70, 0.18, 0.16), **mb.get("ryan", {}))


def street_day(ctx, cam, t=0.0, sky=None, night=False, mail=None, boxes=True):
    """A rua: estrada (z -15..-8), passeio (-8..-6), relvados (-6..0), as duas casas e a cerca entre elas."""
    if sky is None:
        sky = [(0, (0.46, 0.68, 0.93)), (0.65, (0.78, 0.88, 0.97)), (1, (0.93, 0.95, 0.97))]
    S.vgrad(ctx, cam.W, cam.H, sky)
    # casas do fundo e árvores atrás
    S.city(ctx, cam, 40, -80, 80, seed=12, col=(0.72, 0.78, 0.86), hmin=4, hmax=12, depth=20)
    for i, x in enumerate(np.arange(-34, 36, 7.5)):
        S.tree(ctx, cam, x + (i % 3) * 1.3, 18 + (i % 2) * 4, 6.5, 2.4, col=(0.36, 0.56, 0.34), seed=i + 3)
    # chão
    S.poly(ctx, cam, [v(-60, 0, -40), v(60, 0, -40), v(60, 0, -15), v(-60, 0, -15)], PAVE, LINE, 1.0)
    S.poly(ctx, cam, [v(-60, 0, -15), v(60, 0, -15), v(60, 0, -8), v(-60, 0, -8)], ASPHALT, LINE, 1.0)
    for x in np.arange(-58, 58, 4.0):
        S.poly(ctx, cam, [v(x, 0.004, -11.6), v(x + 2, 0.004, -11.6), v(x + 2, 0.004, -11.4), v(x, 0.004, -11.4)],
               (0.96, 0.94, 0.86), None, 0)
    S.box(ctx, cam, -60, 60, 0, 0.14, -8.15, -8.0, (0.84, 0.84, 0.82), lw=1.0)
    S.poly(ctx, cam, [v(-60, 0.001, -8), v(60, 0.001, -8), v(60, 0.001, -6), v(-60, 0.001, -6)], PAVE, LINE, 1.0)
    S.tiles(ctx, cam, -40, 40, -8, -6, step=1.0, a=0.10)
    S.poly(ctx, cam, [v(-60, 0.002, -6), v(60, 0.002, -6), v(60, 0.002, 40), v(-60, 0.002, 40)], GRASS, LINE, 1.0)
    # caminhos até às portas
    for (x0, x1, z0, z1) in (ETHAN_HOUSE, RYAN_HOUSE):
        du = (x0 + x1) / 2
        S.poly(ctx, cam, [v(du - 0.6, 0.004, -6), v(du + 0.6, 0.004, -6), v(du + 0.6, 0.004, z0 - 1.2),
                          v(du - 0.6, 0.004, z0 - 1.2)], (0.82, 0.80, 0.76), LINE, 1.0)
    # árvores atrás das casas e no meio delas (pedido do dono: encher o espaço vazio à volta das casas)
    hd = min(cam.depth(v((h[0] + h[1]) / 2, 3.0, h[2])) for h in (ETHAN_HOUSE, RYAN_HOUSE))
    far_side = [q for q in SIDE_TREES if cam.depth(v(q[0], 2.0, q[1])) > hd]
    trees(ctx, cam, BACK_TREES + far_side)           # mais longe do que as casas: desenhadas antes delas
    for it in sorted(fence_items(cam, back=True), key=lambda it: -it[0]):     # cercas ao lado/atrás das casas
        it[1](ctx)
    # casas (mais funda primeiro: a da esquerda/direita conforme a câmara)
    houses = [(ETHAN_HOUSE, (0.20, 0.38, 0.70), (0.93, 0.93, 0.88)), (RYAN_HOUSE, (0.70, 0.18, 0.16), (0.95, 0.90, 0.80))]
    houses.sort(key=lambda hh: -cam.depth(v((hh[0][0] + hh[0][1]) / 2, 3, hh[0][2])))
    for (x0, x1, z0, z1), trim, wall in houses:
        gable_house(ctx, cam, x0, x1, z0, z1, trim=trim, wall=wall, night=night, lit=0.5)
    # caixas do correio à beira do passeio
    trees(ctx, cam, [q for q in SIDE_TREES if q not in far_side])
    if boxes:
        mailboxes(ctx, cam, mail)


# ---------------------------------------------------------------- cercas dos dois terrenos (pedido do dono)
FRONT_Z, BACK_Z, LOT_X, GATE_W = -5.2, 10.0, 14.0, 0.9


def fence_lines():
    """(p0, p1, altura, buraco) de cada troço: frente baixa com um portão aberto no caminho de cada casa, lados,
    traseiras e a divisória do meio com o buraco (em metros ao longo do troço)."""
    dE = (ETHAN_HOUSE[0] + ETHAN_HOUSE[1]) / 2
    dR = (RYAN_HOUSE[0] + RYAN_HOUSE[1]) / 2
    out = [(v(a, 0, FRONT_Z), v(b, 0, FRONT_Z), 1.0, None)
           for a, b in ((-LOT_X, dE - GATE_W), (dE + GATE_W, 0.0), (0.0, dR - GATE_W), (dR + GATE_W, LOT_X))]
    out += [(v(-LOT_X, 0, FRONT_Z), v(-LOT_X, 0, BACK_Z), 1.25, None),
            (v(LOT_X, 0, FRONT_Z), v(LOT_X, 0, BACK_Z), 1.25, None),
            (v(-LOT_X, 0, BACK_Z), v(LOT_X, 0, BACK_Z), 1.25, None),
            (v(FENCE_X, 0, FRONT_Z), v(FENCE_X, 0, BACK_Z), 1.25,
             (HOLE[0] - FRONT_Z, HOLE[1] - FRONT_Z, HOLE[2]))]
    return out


def picket_piece(ctx, cam, p0, p1, h, u0, u1, hole=None, col=WOOD_FENCE, step=0.16):
    """Um bocado (u0..u1 metros) de uma cerca de estacas de p0 a p1, virada para a câmara."""
    d = r3d.norm(p1 - p0)
    n = v(d[2], 0, -d[0])
    side = 1 if float(np.dot(cam.pos - p0, n)) > 0 else -1
    nn = n * side
    rail = S.mul(col, 0.85)

    def rail_span(a, b, y):
        if b - a < 0.02:
            return
        c = p0 + d * ((a + b) / 2) + v(0, y, 0)
        S.obox(ctx, cam, c, (d, v(0, 1, 0), n), ((b - a) / 2, 0.04, 0.03), rail, lw=1.0)
    if hole and u1 > hole[0] - 0.05 and u0 < hole[1] + 0.1:     # travessa de baixo partida no buraco
        rail_span(u0, max(u0, hole[0] - 0.05), 0.34)
        rail_span(min(u1, hole[1] + 0.1), u1, 0.34)
    else:
        rail_span(u0, u1, 0.34)
    rail_span(u0, u1, h - 0.34)
    for u in np.arange(math.ceil(u0 / step) * step, u1 - 1e-6, step):
        top, bot = h, 0.0
        if hole and hole[0] <= u <= hole[1]:
            k = (u - hole[0]) / (hole[1] - hole[0])
            bot = hole[2] * (0.90 + 0.10 * math.sin(k * PI * 3.1))
            if bot > top - 0.25:
                continue
        a, b = p0 + d * u + nn * 0.035, p0 + d * min(u + step * 0.72, u1) + nn * 0.035
        m = (a + b) / 2
        pts = [a + v(0, bot, 0), b + v(0, bot, 0), b + v(0, top - 0.06, 0), m + v(0, top, 0), a + v(0, top - 0.06, 0)]
        S.poly(ctx, cam, pts, S.shade(col, nn), LINE, 1.1)
        if bot > 0.02:
            S.poly(ctx, cam, [a + v(0, bot, 0), m + v(0, bot - 0.06, 0), b + v(0, bot, 0)], S.mul(col, 0.8), LINE, 0.9)


FENCE_SPLIT_Z = 0.5          # bocados com o centro atrás disto ficam ao lado/atrás das casas: desenham-se antes delas


def fence_items(cam, piece=1.0, back=False):
    items = []
    for p0, p1, h, hole in fence_lines():
        L_ = float(np.linalg.norm(p1 - p0))
        k = max(1, int(math.ceil(L_ / piece)))
        d = r3d.norm(p1 - p0)
        for i in range(k):
            u0, u1 = L_ * i / k, L_ * (i + 1) / k
            c = p0 + d * ((u0 + u1) / 2) + v(0, 0.6, 0)
            if (c[2] >= FENCE_SPLIT_Z) != back:
                continue
            dep = cam.depth(c)
            if dep < -1.0:
                continue
            items.append((dep, (lambda p0=p0, p1=p1, h=h, u0=u0, u1=u1, hole=hole:
                                lambda ctx: picket_piece(ctx, cam, p0, p1, h, u0, u1, hole))(), ("line", p0, p1)))
    return items


def layer(ctx, cam, extra=(), mail=None, boxes=True):
    """Desenha as cercas (em bocados), as caixas do correio e os itens extra [(profundidade, fn(ctx)[, posição])].
    Ordem: do mais longe para o mais perto, MAS cada pessoa/caixa (com posição) vem depois dos bocados de cerca que
    estão do mesmo lado que a câmara (ficam atrás dela) e antes dos que estão do lado oposto (ficam à frente):
    com a câmara rasante à cerca a profundidade sozinha falhava (a cerca aparecia à frente de quem estava cá)."""
    import heapq
    items = list(fence_items(cam)) + [it if len(it) == 3 else (it[0], it[1], None) for it in extra]
    if boxes:
        mb = mail or {}
        for (x, z), col, key in ((E_MAIL, (0.20, 0.36, 0.66), "ethan"), (R_MAIL, (0.70, 0.18, 0.16), "ryan")):
            items.append((cam.depth(v(x, 1.1, z)),
                          (lambda x=x, z=z, col=col, key=key: lambda c: mailbox(c, cam, x, z, col=col,
                                                                                **mb.get(key, {})))(),
                          ("pt", v(x, 1.1, z))))
    n = len(items)
    succ = [[] for _ in range(n)]
    indeg = [0] * n
    lines = [(i, it[2][1], it[2][2]) for i, it in enumerate(items) if it[2] is not None and it[2][0] == "line"]
    for j, it in enumerate(items):
        if it[2] is None or it[2][0] == "line":
            continue
        pt = np.asarray(it[2][1] if it[2][0] == "pt" else it[2], float)
        for i, p0, p1 in lines:
            d = r3d.norm(p1 - p0)
            nrm = v(d[2], 0, -d[0])
            sp = float(np.dot(pt - p0, nrm))
            sc = float(np.dot(cam.pos - p0, nrm))
            if abs(sp) < 0.05:
                continue
            if sp * sc > 0:                           # mesmo lado da câmara: cerca atrás -> cerca primeiro
                succ[i].append(j)
                indeg[j] += 1
            else:                                     # lado oposto: cerca à frente -> pessoa primeiro
                succ[j].append(i)
                indeg[i] += 1
    heap = [(-items[k][0], k) for k in range(n) if indeg[k] == 0]
    heapq.heapify(heap)
    done = 0
    while heap:
        _, k = heapq.heappop(heap)
        items[k][1](ctx)
        done += 1
        for m in succ[k]:
            indeg[m] -= 1
            if indeg[m] == 0:
                heapq.heappush(heap, (-items[m][0], m))
    if done < n:                                      # ciclo (não devia acontecer): o resto por profundidade
        for k in sorted((k for k in range(n) if indeg[k] > 0), key=lambda k: -items[k][0]):
            items[k][1](ctx)


def fence(ctx, cam):
    layer(ctx, cam, boxes=False)


# ---------------------------------------------------------------- escola
def school_ext(ctx, cam):
    S.vgrad(ctx, cam.W, cam.H, [(0, (0.50, 0.70, 0.93)), (1, (0.86, 0.92, 0.97))])
    S.city(ctx, cam, 60, -90, 90, seed=21, col=(0.74, 0.80, 0.88), hmin=6, hmax=18, depth=20)
    S.poly(ctx, cam, [v(-60, 0, -30), v(60, 0, -30), v(60, 0, 40), v(-60, 0, 40)], GRASS, LINE, 1.0)
    S.poly(ctx, cam, [v(-3.0, 0.003, -30), v(3.0, 0.003, -30), v(3.0, 0.003, 9), v(-3.0, 0.003, 9)], PAVE, LINE, 1.0)
    S.tiles(ctx, cam, -3.0, 3.0, -30, 9, step=1.0, a=0.10)
    x0, x1, z0, z1, h = -22.0, 22.0, 12.0, 26.0, 11.0
    S.box(ctx, cam, x0, x1, 0, h, z0, z1, BRICK, lw=1.8)
    S.box(ctx, cam, x0 - 0.2, x1 + 0.2, h, h + 0.5, z0 - 0.2, z1 + 0.2, (0.88, 0.86, 0.82), lw=1.4)
    # tijolos: linhas horizontais
    for y in np.arange(0.4, h, 0.4):
        S.seg(ctx, cam, v(x0, y, z0 - 0.01), v(x1, y, z0 - 0.01), S.mul(BRICK, 0.82), 0.8)
    # entrada central com colunas e frontão
    S.box(ctx, cam, -5.0, 5.0, 0, h + 1.6, z0 - 1.0, z0, (0.92, 0.90, 0.86), lw=1.6)
    for k in range(4):
        u = -3.6 + k * 2.4
        S.box(ctx, cam, u - 0.28, u + 0.28, 1.2, 7.4, z0 - 2.4, z0 - 1.8, (0.96, 0.95, 0.92), lw=1.2)
    S.box(ctx, cam, -4.6, 4.6, 7.4, 8.2, z0 - 2.6, z0 - 1.0, (0.92, 0.90, 0.86), lw=1.4)
    for i in range(4):
        S.box(ctx, cam, -4.4 - i * 0.0, 4.4, 1.2 - (i + 1) * 0.3, 1.2 - i * 0.3, z0 - 2.4 - i * 0.45 - 0.45,
              z0 - 1.0, (0.86, 0.85, 0.82), lw=1.2)
    S.door(ctx, cam, ("z", z0 - 1.0), -1.4, 1.4, h=2.9, col=(0.46, 0.30, 0.20), window=(0.70, 0.82, 0.92))
    # janelas
    for row in (2.0, 5.6):
        for u in list(np.arange(x0 + 1.5, -6.0, 2.6)) + list(np.arange(6.5, x1 - 1.4, 2.6)):
            S.frame_rect(ctx, cam, ("z", z0), u, u + 1.4, row, row + 2.2, (0.95, 0.94, 0.90), (0.62, 0.76, 0.88),
                         t=0.08)
    # mastro com bandeira azul
    S.box(ctx, cam, -9.06, -8.94, 0, 9.0, -1.06, -0.94, (0.85, 0.86, 0.88), lw=1.0)
    S.poly(ctx, cam, [v(-8.94, 8.9, -1.0), v(-7.2, 8.7, -1.0), v(-7.3, 7.8, -1.0), v(-8.94, 8.0, -1.0)],
           (0.22, 0.42, 0.78), LINE, 1.2)
    for x in (-14, -10, 10, 14):
        S.tree(ctx, cam, x, 6.0, 6.0, 2.0, seed=int(x) + 40)


# ---------------------------------------------------------------- autocarro escolar por dentro
BUS_W = 2.3


def bus_interior(ctx, cam, t, seats_draw, night=False, city=False):
    """Autocarro por dentro (eixo ao longo de +z, câmara à frente a olhar para trás ou de lado).
    seats_draw(ctx, row) desenha os passageiros da fila `row` (para ficarem entre os bancos).
    night = de noite (prédios com janelas acesas e candeeiros a passar lá fora; interior mais escuro)."""
    x0, x1 = -BUS_W / 2, BUS_W / 2
    if night:
        S.vgrad(ctx, cam.W, cam.H, [(0, (0.03, 0.04, 0.10)), (1, (0.10, 0.10, 0.20))])
    else:
        S.vgrad(ctx, cam.W, cam.H, [(0, (0.70, 0.84, 0.96)), (1, (0.92, 0.95, 0.97))])
    off = (t * 9.0) % 12.0
    rng = np.random.default_rng(8)
    for side in (-1, 1):
        xs = side * 6.0
        for k in range(-2, 8):
            z = k * 12.0 - off
            if night or city:
                hh = 6 + (k * 7 + (3 if side > 0 else 0)) % 9
                fx = xs + side * 2.5                          # fachada dos prédios, logo a seguir ao passeio
                bcol = (0.32, 0.32, 0.44) if night else (0.70, 0.72, 0.76)
                S.box(ctx, cam, min(fx, fx + side * 8), max(fx, fx + side * 8), -0.6, hh, z + 1, z + 10.6, bcol, lw=1.2)
                for yy in np.arange(0.6, hh - 1, 2.0):         # montras em baixo, janelas por cima
                    for zz in np.arange(z + 1.5, z + 10.0, 1.6):
                        on = rng.random() < (0.85 if yy < 1 else 0.65)
                        S.poly(ctx, cam, [v(fx - side * 0.02, yy, zz), v(fx - side * 0.02, yy, zz + 1.0),
                                          v(fx - side * 0.02, yy + 1.1, zz + 1.0), v(fx - side * 0.02, yy + 1.1, zz)],
                               (1.0, 0.84, 0.52) if (on and night) else S.mul(bcol, 0.7), LINE, 0.6)
                # passeio e candeeiro com poça de luz
                S.poly(ctx, cam, [v(xs - side * 1.2, -0.55, z), v(xs - side * 1.2, -0.55, z + 12),
                                  v(fx, -0.55, z + 12), v(fx, -0.55, z)], (0.32, 0.32, 0.36) if night else PAVE,
                       None, 0)
                pole_b, pole_t = v(xs - side * 0.9, -0.55, z + 6), v(xs - side * 0.9, 4.0, z + 6)
                S.seg(ctx, cam, pole_b, pole_t, (0.20, 0.20, 0.22), 3)
                if night and cam.depth(pole_t) > 0.5:
                    px, py = cam.px(pole_t)
                    S.glow(ctx, px, py, 2.4 * cam.scale(pole_t), (1.0, 0.78, 0.45), 0.75)
                    gx, gy = cam.px(v(xs - side * 0.9, -0.55, z + 6))
                    S.glow(ctx, gx, gy, 2.0 * cam.scale(pole_b), (1.0, 0.70, 0.40), 0.30, sq=0.4)
            else:
                S.tree(ctx, cam, xs + side * 2.0, z, 5.0, 1.8, seed=k + 2 + (10 if side > 0 else 0))
                S.box(ctx, cam, xs + side * 6, xs + side * 12, 0, 5.0, z + 4, z + 10, (0.86, 0.82, 0.74), lw=1.0)
    S.poly(ctx, cam, [v(-40, -0.6, -20), v(40, -0.6, -20), v(40, -0.6, 60), v(-40, -0.6, 60)],
           (0.16, 0.16, 0.19) if night else GRASS, None, 0)
    yel = (0.98, 0.78, 0.20)
    wall = (0.88, 0.86, 0.80)
    z0, z1, hh = -1.0, 9.0, 2.15
    # paredes com janelas (recortadas): desenha-se a parede em tiras à volta das janelas
    for side, x in ((-1, x0), (1, x1)):
        S.poly(ctx, cam, [v(x, 0, z0), v(x, 0, z1), v(x, 0.95, z1), v(x, 0.95, z0)], wall, LINE, 1.4)
        S.poly(ctx, cam, [v(x, 1.75, z0), v(x, 1.75, z1), v(x, hh, z1), v(x, hh, z0)], wall, LINE, 1.4)
        for z in np.arange(z0, z1, 1.0):
            S.poly(ctx, cam, [v(x, 0.95, z), v(x, 0.95, z + 0.12), v(x, 1.75, z + 0.12), v(x, 1.75, z)], wall,
                   LINE, 1.0)
            S.poly(ctx, cam, [v(x, 1.33, z), v(x, 1.33, z + 1.0), v(x, 1.37, z + 1.0), v(x, 1.37, z)],
                   (0.75, 0.75, 0.74), LINE, 0.7)
    S.poly(ctx, cam, [v(x0, hh, z0), v(x1, hh, z0), v(x1, hh, z1), v(x0, hh, z1)], (0.95, 0.94, 0.90), LINE, 1.4)
    for z in np.arange(z0, z1, 1.0):
        S.seg(ctx, cam, v(x0, hh - 0.01, z), v(x1, hh - 0.01, z), (0.80, 0.80, 0.78), 1.0)
    S.poly(ctx, cam, [v(x0, 0, z0), v(x1, 0, z0), v(x1, 0, z1), v(x0, 0, z1)], (0.36, 0.38, 0.40), LINE, 1.4)
    S.poly(ctx, cam, [v(x1, 0, z1), v(x0, 0, z1), v(x0, hh, z1), v(x1, hh, z1)], yel, LINE, 1.4)
    S.frame_rect(ctx, cam, ("z", z1), -0.7, 0.7, 1.0, 1.75, (0.95, 0.95, 0.94), (0.68, 0.82, 0.94), t=0.06)
    # bancos (verde-escuro), de trás para a frente; passageiros de cada fila entre o banco dela e o da frente
    rows = list(range(8))
    for row in sorted(rows, key=lambda r: -(z0 + 0.6 + r * 1.0)):
        zb = z0 + 0.6 + row * 1.0
        for sx0, sx1 in ((x0 + 0.05, -0.32), (0.32, x1 - 0.05)):
            S.box(ctx, cam, sx0, sx1, 0.42, 1.05, zb + 0.05, zb + 0.17, (0.22, 0.46, 0.34), lw=1.2)   # encosto
            S.box(ctx, cam, sx0, sx1, 0.0, 0.42, zb - 0.45, zb + 0.05, (0.20, 0.22, 0.24), lw=1.0)
            S.box(ctx, cam, sx0, sx1, 0.42, 0.52, zb - 0.45, zb + 0.05, (0.22, 0.46, 0.34), lw=1.2)
        seats_draw(ctx, row)


# ---------------------------------------------------------------- traseiras da mercearia: tabela partida
def shop_back(ctx, cam, ball=None):
    S.vgrad(ctx, cam.W, cam.H, [(0, (0.98, 0.78, 0.55)), (0.6, (0.96, 0.86, 0.70)), (1, (0.90, 0.88, 0.84))])
    S.city(ctx, cam, 45, -80, 80, seed=33, col=(0.80, 0.70, 0.66), hmin=6, hmax=22, depth=20)
    S.poly(ctx, cam, [v(-40, 0, -20), v(40, 0, -20), v(40, 0, 30), v(-40, 0, 30)], (0.58, 0.58, 0.58), LINE, 1.0)
    S.tiles(ctx, cam, -12, 12, -8, 6, step=1.5, a=0.10)
    # parede das traseiras (tijolo) com porta de serviço, grade e caixote do lixo
    S.box(ctx, cam, -9.0, 9.0, 0, 4.2, 6.0, 9.0, BRICK, lw=1.8)
    for y in np.arange(0.35, 4.2, 0.35):
        S.seg(ctx, cam, v(-9.0, y, 5.99), v(9.0, y, 5.99), S.mul(BRICK, 0.80), 0.8)
    S.door(ctx, cam, ("z", 6.0), -6.4, -5.3, h=2.1, col=(0.36, 0.40, 0.42))
    S.box(ctx, cam, -4.6, -2.6, 0, 1.3, 4.9, 6.0, (0.22, 0.42, 0.32), lw=1.4)                 # contentor
    S.box(ctx, cam, -4.65, -2.55, 1.3, 1.38, 4.85, 6.0, (0.18, 0.34, 0.26), lw=1.2)
    for i, (x, z) in enumerate(((5.6, 5.3), (6.2, 5.4), (5.9, 4.8))):                       # grades de garrafas
        S.box(ctx, cam, x - 0.28, x + 0.28, 0.32 * (i == 2), 0.32 * (i == 2) + 0.32, z - 0.2, z + 0.2,
              (0.86, 0.62, 0.20), lw=1.0)
    # poste e tabela: aro dobrado para baixo, rede rasgada
    px, pz = 1.2, 5.4
    S.box(ctx, cam, px - 0.07, px + 0.07, 0, 3.05, pz - 0.07, pz + 0.07, (0.40, 0.42, 0.46), lw=1.2)
    S.box(ctx, cam, px - 0.06, px + 0.06, 2.95, 3.05, pz - 0.45, pz, (0.40, 0.42, 0.46), lw=1.0)
    bb = [v(px - 0.9, 2.75, pz - 0.48), v(px + 0.9, 2.85, pz - 0.48), v(px + 0.88, 3.85, pz - 0.48),
          v(px - 0.92, 3.75, pz - 0.48)]                       # tabela torta
    S.poly(ctx, cam, bb, (0.95, 0.95, 0.93), LINE, 1.6)
    S.poly(ctx, cam, [v(px - 0.30, 2.98, pz - 0.49), v(px + 0.30, 3.01, pz - 0.49), v(px + 0.29, 3.40, pz - 0.49),
                      v(px - 0.31, 3.37, pz - 0.49)], (0.95, 0.95, 0.93), (0.85, 0.25, 0.20), 2.0)
    for k in range(5):                                         # fissura na tabela
        pass
    S.seg(ctx, cam, v(px + 0.4, 3.80, pz - 0.49), v(px + 0.55, 3.40, pz - 0.49), LINE, 1.4)
    S.seg(ctx, cam, v(px + 0.55, 3.40, pz - 0.49), v(px + 0.48, 3.05, pz - 0.49), LINE, 1.4)
    # aro (elipse inclinada para baixo, a pender)
    c = v(px, 2.92, pz - 0.78)
    pts = []
    for a in np.linspace(0, 2 * PI, 25):
        q = c + v(math.cos(a) * 0.23, 0, math.sin(a) * 0.23)
        dz = q[2] - (pz - 0.55)
        pts.append(q + v(0, dz * 1.1, 0))                     # inclinado: a frente desce
    for i in range(24):
        S.seg(ctx, cam, pts[i], pts[i + 1], LINE, 6)
    for i in range(24):
        S.seg(ctx, cam, pts[i], pts[i + 1], (0.90, 0.38, 0.12), 3.5)
    for i in range(0, 24, 3):                                  # rede rasgada: só alguns fios pendurados
        if i in (6, 9, 15):
            continue
        a = pts[i]
        S.seg(ctx, cam, a, a + v(0.02, -0.30 - 0.1 * (i % 2), 0.0), (0.95, 0.95, 0.95), 1.4)
    if ball is not None:
        x, y = cam.px(ball)
        r = 0.12 * cam.scale(ball)
        ctx.arc(x, y, r + 1.6, 0, 2 * PI)
        ctx.set_source_rgb(*LINE)
        ctx.fill()
        ctx.arc(x, y, r, 0, 2 * PI)
        ctx.set_source_rgb(0.92, 0.48, 0.16)
        ctx.fill()
        ctx.set_source_rgb(*LINE)
        ctx.set_line_width(1.2)
        ctx.move_to(x - r, y)
        ctx.line_to(x + r, y)
        ctx.move_to(x, y - r)
        ctx.line_to(x, y + r)
        ctx.stroke()


# ---------------------------------------------------------------- telhado à noite e o hospital velho
HOSP_FAR = v(-70.0, 6.0, 460.0)        # hospital velho: longe, numa colina, à esquerda do centro


def night_sky(ctx, cam, seed=3):
    S.vgrad(ctx, cam.W, cam.H, [(0, (0.03, 0.04, 0.10)), (0.55, (0.08, 0.10, 0.22)), (0.8, (0.20, 0.17, 0.30)),
                                (1, (0.34, 0.24, 0.30))])
    rng = np.random.default_rng(seed)
    for _ in range(140):
        x, y = rng.uniform(0, cam.W), rng.uniform(0, cam.H * 0.55)
        ctx.arc(x, y, rng.uniform(0.6, 1.6), 0, 2 * PI)
        ctx.set_source_rgba(1, 1, 1, rng.uniform(0.25, 0.8))
        ctx.fill()


def city_ground(ctx, cam, base=-18.0, k=0.0):
    """Chão da cidade vista do alto com ruas, candeeiros e neblina quente no horizonte (k = 0 noite .. 1 dia)."""
    S.poly(ctx, cam, [v(-2500, base, 4), v(2500, base, 4), v(2500, base, 2500), v(-2500, base, 2500)],
           S.mix((0.055, 0.055, 0.085), (0.34, 0.32, 0.36), k), None, 0)
    hx, hy = cam.px(v(0, base, 2500))
    band = 0.22 * cam.H
    g = cairo.LinearGradient(0, hy - band, 0, hy + band * 1.4)
    hz = S.mix((0.40, 0.24, 0.22), (0.98, 0.70, 0.50), k)
    g.add_color_stop_rgba(0.0, *hz, 0.0)
    g.add_color_stop_rgba(0.42, *hz, 0.32)
    g.add_color_stop_rgba(1.0, *hz, 0.0)
    ctx.rectangle(0, hy - band, cam.W, band * 2.4)
    ctx.set_source(g)
    ctx.fill()
    rng = np.random.default_rng(4)
    road = S.mix((0.55, 0.34, 0.18), (0.25, 0.24, 0.27), k)
    for z in np.arange(16, 700, 22):
        S.seg(ctx, cam, v(-700, base + 0.02, z), v(700, base + 0.02, z), road, max(0.6, 2.2 * 40 / z),
              alpha=min(0.55, 12 / z + 0.12))
    for x in np.arange(-690, 700, 30):
        S.seg(ctx, cam, v(x, base + 0.02, 10), v(x, base + 0.02, 700), road, 0.8, alpha=0.18)
    if k < 0.8:
        for z in np.arange(16, 420, 22):
            for x in np.arange(-300, 300, 7):
                if rng.random() < 0.45:
                    continue
                p = v(x + rng.uniform(-1, 1), base + 0.3, z)
                if cam.depth(p) < 1:
                    continue
                px, py = cam.px(p)
                if -20 < px < cam.W + 20 and -20 < py < cam.H + 20:
                    ctx.arc(px, py, max(0.7, 0.30 * cam.scale(p)), 0, 2 * PI)
                    ctx.set_source_rgba(1.0, 0.72, 0.35, 0.80 * (1 - k))
                    ctx.fill()


def city_night(ctx, cam, t=0.0, base=-18.0):
    """Cidade iluminada vista do alto (o telhado está a y = 0; o chão da cidade fica a y = base).
    Ordem: chão escuro -> neblina quente no horizonte -> ruas com candeeiros (no chão, tapados pelos prédios)
    -> prédios do mais longe para o mais perto, todos assentes no mesmo chão."""
    city_ground(ctx, cam, base, 0.0)
    # prédios, todos com a base no chão
    S.city(ctx, cam, 340, -500, 500, seed=71, col=(0.10, 0.11, 0.18), hmin=-10, hmax=30, lit=0.45,
           win=(1.0, 0.82, 0.48), wcol=(0.07, 0.08, 0.13), depth=120, base=base)
    old_hospital(ctx, cam, t)
    S.city(ctx, cam, 120, -260, 260, seed=72, col=(0.09, 0.10, 0.16), hmin=-6, hmax=12, lit=0.5,
           win=(1.0, 0.82, 0.48), wcol=(0.06, 0.07, 0.12), depth=150, base=base)
    S.city(ctx, cam, 70, -140, 140, seed=73, col=(0.08, 0.08, 0.13), hmin=-14, hmax=-5, lit=0.55,
           win=(1.0, 0.84, 0.52), wcol=(0.05, 0.06, 0.10), depth=50, base=base)


def old_hospital(ctx, cam, t=0.0):
    """Hospital velho numa colina ao longe: bloco largo com janelas acesas e cruz vermelha luminosa no telhado."""
    c = HOSP_FAR
    # colina
    pts = [c + v(-160 + k * 8, 0, 30 + 10 * math.sin(k * 0.6)) + v(0, 16 * math.exp(-((k - 20) / 8.0) ** 2) - 30, 0)
           for k in range(41)]
    pts = [pts[0] + v(0, -40, 0)] + pts + [pts[-1] + v(0, -40, 0)]
    S.poly(ctx, cam, pts, (0.06, 0.07, 0.12), None, 0)
    S.box(ctx, cam, c[0] - 24, c[0] + 24, -6, 16, c[2], c[2] + 16, (0.30, 0.30, 0.36), lw=1.0, amb=0.9)
    S.box(ctx, cam, c[0] - 8, c[0] + 8, 16, 24, c[2] + 2, c[2] + 12, (0.32, 0.32, 0.38), lw=1.0, amb=0.9)
    rng = np.random.default_rng(9)
    for i in range(5):
        for j in range(16):
            u = c[0] - 22 + j * 2.8
            y = -3 + i * 3.6
            on = rng.random() < 0.7
            S.poly(ctx, cam, [v(u, y, c[2] - 0.1), v(u + 1.6, y, c[2] - 0.1), v(u + 1.6, y + 1.8, c[2] - 0.1),
                              v(u, y + 1.8, c[2] - 0.1)], (0.95, 0.92, 0.80) if on else (0.12, 0.12, 0.16), None, 0)
    # cruz vermelha luminosa
    cc = v(c[0], 29.0, c[2] + 6)
    x, y = cam.px(cc)
    s = 3.2 * cam.scale(cc)
    S.glow(ctx, x, y, max(30, s * 7), (1.0, 0.18, 0.18), 0.55)
    ctx.set_source_rgb(1.0, 0.22, 0.22)
    ctx.rectangle(x - s * 0.33, y - s, s * 0.66, s * 2)
    ctx.rectangle(x - s, y - s * 0.33, s * 2, s * 0.66)
    ctx.fill()
    for k in range(3):                                 # luzes de presença
        p = cc + v(-20 + k * 20, -12, 0)
        px, py = cam.px(p)
        S.glow(ctx, px, py, 12, (1.0, 0.9, 0.7), 0.5)


ROOF_EDGE_Z = 3.0                      # aresta do parapeito (a cidade fica para +z)


def roof_night(ctx, cam, t=0.0):
    """Telhado do prédio do Ryan: chão de betão, parapeito em z = ROOF_EDGE_Z, depósito de água, antena."""
    night_sky(ctx, cam)
    city_night(ctx, cam, t)
    pz = ROOF_EDGE_Z
    # fachada do prédio a descer (vê-se quando a câmara está de lado)
    S.box(ctx, cam, -9.0, 9.0, -18, 0.0, pz - 0.30, pz, (0.20, 0.20, 0.26), lw=1.2)
    S.poly(ctx, cam, [v(-9, 0, -10), v(9, 0, -10), v(9, 0, pz), v(-9, 0, pz)], (0.30, 0.31, 0.36), LINE, 1.2)
    S.tiles(ctx, cam, -9, 9, -10, pz, step=1.0, a=0.08)


def parapet(ctx, cam):
    pz = ROOF_EDGE_Z
    S.box(ctx, cam, -9.0, 9.0, 0.0, 0.62, pz - 0.30, pz, (0.42, 0.42, 0.46), top=(0.50, 0.50, 0.54), lw=1.4)


def roof_props(ctx, cam):
    """Depósito de água e saída da escada (atrás de quem está sentado no parapeito)."""
    for (x, z) in ((-6.5, -4.0),):
        for a in (-0.7, 0.7):
            S.box(ctx, cam, x + a - 0.05, x + a + 0.05, 0, 2.0, z - 0.05, z + 0.05, (0.25, 0.22, 0.20), lw=1.0)
        S.box(ctx, cam, x - 1.0, x + 1.0, 2.0, 3.6, z - 1.0, z + 1.0, (0.40, 0.30, 0.24), lw=1.4)
    S.box(ctx, cam, 4.0, 7.0, 0, 2.6, -7.5, -5.0, (0.34, 0.34, 0.38), lw=1.4)
    S.door(ctx, cam, ("x", 4.0), -6.8, -5.9, h=2.0, col=(0.30, 0.32, 0.36))


def soft_blanket(ctx, cam, x0, x1, z0, z1, y0, h=0.16, col=(0.50, 0.62, 0.74), fold=(0.94, 0.95, 0.96), n=10,
                 hump=None):
    """Cobertor mole por cima de quem está deitado ao longo de z (pés em z0, peito em z1): secção em arco que cai
    pelos lados do colchão, dobra do lençol branco no peito. hump(z) -> altura extra (pés, joelhos)."""
    hump = hump or (lambda z: 0.0)
    xs = np.linspace(x0 - 0.03, x1 + 0.03, n + 1)
    zs = np.linspace(z0, z1, 9)

    def y(x, z):
        u = (x - (x0 + x1) / 2) / ((x1 - x0) / 2 + 0.03)
        return y0 + (h + hump(z)) * max(0.0, 1 - u ** 4) ** 0.5

    quads = []
    for i in range(n):
        for j in range(len(zs) - 1):
            a, b = xs[i], xs[i + 1]
            c, d = zs[j], zs[j + 1]
            pts = [v(a, y(a, c), c), v(b, y(b, c), c), v(b, y(b, d), d), v(a, y(a, d), d)]
            quads.append((cam.depth(sum(pts) / 4), pts))
    # lados a cair até ao colchão e frente (pés)
    side_x = x1 + 0.03 if cam.pos[0] > (x0 + x1) / 2 else x0 - 0.03
    S.poly(ctx, cam, [v(side_x, y0 - 0.10, z0), v(side_x, y0 - 0.10, z1), v(side_x, y0 + 0.005, z1),
                      v(side_x, y0 + 0.005, z0)], S.mul(col, 0.78), LINE, 1.4)
    S.poly(ctx, cam, [v(xs[k], y(xs[k], z0), z0) for k in range(n + 1)] +
           [v(x1 + 0.03, y0 - 0.10, z0), v(x0 - 0.03, y0 - 0.10, z0)], S.mul(col, 0.88), LINE, 1.4)
    for d_, pts in sorted(quads, key=lambda q: -q[0]):
        nrm = np.cross(pts[1] - pts[0], pts[3] - pts[0])
        nrm = nrm / (np.linalg.norm(nrm) + 1e-9)
        if nrm[1] < 0:
            nrm = -nrm
        c_ = S.shade(col, nrm, 0.70)
        S.poly(ctx, cam, pts, c_, c_, 1.0)                 # contorno da mesma cor: sem frinchas entre peças
    # contorno de cima e dobra do lençol
    top = [v(x, y(x, z1), z1) for x in xs]
    S.poly(ctx, cam, top + [v(x, y(x, z1) + 0.02, z1 + 0.10) for x in xs[::-1]], fold, LINE, 1.4)
    ctx.new_path()


# ---------------------------------------------------------------- cozinha (cap. 2)
def kitchen(ctx, cam, warm=True, extra=None):
    """Cozinha vista de dentro: bancada com armários na parede do fundo (z = 3), janela por cima do lava-loiça,
    frigorífico à direita, mesa com cadeiras ao meio. warm = manhã luminosa (Ethan); senão fria e mais escura."""
    wall = (0.95, 0.90, 0.78) if warm else (0.74, 0.78, 0.76)
    floor = (0.78, 0.66, 0.52) if warm else (0.56, 0.56, 0.55)
    # parede do lado da câmara (z = -3), com a porta para o corredor: vê-se quando a câmara olha para trás
    S.poly(ctx, cam, [v(-3.0, 0, -3.0), v(-3.0, 2.6, -3.0), v(3.0, 2.6, -3.0), v(3.0, 0, -3.0)], S.mul(wall, 0.94),
           LINE, 1.6)
    dz = -2.99
    S.poly(ctx, cam, [v(0.9, 0, dz), v(0.9, 2.12, dz), v(1.85, 2.12, dz), v(1.85, 0, dz)], (0.96, 0.96, 0.95), LINE, 1.4)
    S.poly(ctx, cam, [v(0.98, 0, dz + 0.005), v(0.98, 2.05, dz + 0.005), v(1.77, 2.05, dz + 0.005),
                      v(1.77, 0, dz + 0.005)], (0.62, 0.48, 0.34) if warm else (0.48, 0.42, 0.36), LINE, 1.4)
    S.room(ctx, cam, -3.0, 3.0, -3.0, 3.0, 2.6, wall, floor, ceil=S.mul(wall, 1.03), skirting=(0.95, 0.95, 0.93))
    S.tiles(ctx, cam, -3.0, 3.0, -3.0, 3.0, step=0.45, a=0.12)
    S.wall_tiles(ctx, cam, ("z", 3.0), -2.6, 1.6, 0.92, 1.45, step=0.15, a=0.10)

    def view(c):
        if warm:
            S.vgrad(c, cam.W, cam.H, [(0, (0.55, 0.75, 0.95)), (1, (0.95, 0.92, 0.82))])
        else:
            S.vgrad(c, cam.W, cam.H, [(0, (0.55, 0.62, 0.70)), (1, (0.78, 0.80, 0.82))])
        for k, x in enumerate((-8, -2, 5)):
            S.tree(c, cam, x, 14 + k * 3, 5.5, 2.0, seed=k + 70)
    S.window(ctx, cam, ("z", 3.0), -1.6, -0.2, 1.50, 2.30, view, mullions=(1, 0))
    cab = (0.36, 0.52, 0.66) if warm else (0.40, 0.44, 0.46)
    S.box(ctx, cam, -2.8, 1.6, 0, 0.88, 2.4, 3.0, cab, lw=1.4)                       # armários de baixo
    S.box(ctx, cam, -2.85, 1.65, 0.88, 0.93, 2.35, 3.0, (0.90, 0.88, 0.84), lw=1.2)   # bancada
    for u in np.arange(-2.7, 1.6, 0.55):
        S.poly(ctx, cam, S.wall_rect(("z", 2.4), u + 0.03, u + 0.5, 0.08, 0.80, 0.004), S.mul(cab, 1.06), LINE, 1.0)
    S.box(ctx, cam, -2.8, -1.8, 1.55, 2.25, 2.65, 3.0, cab, lw=1.3)                  # armários de cima
    S.box(ctx, cam, 0.0, 1.6, 1.55, 2.25, 2.65, 3.0, cab, lw=1.3)
    S.box(ctx, cam, -1.25, -0.55, 0.93, 0.95, 2.45, 2.85, (0.70, 0.72, 0.75), lw=1.0)  # lava-loiça
    S.box(ctx, cam, 1.8, 2.7, 0, 1.95, 2.3, 3.0, (0.92, 0.93, 0.94), lw=1.5)          # frigorífico
    S.seg(ctx, cam, v(1.85, 1.15, 2.29), v(2.65, 1.15, 2.29), LINE, 1.2)
    # mesa e cadeiras
    S.chair(ctx, cam, -0.65, 0.9, PI / 2, col=(0.55, 0.40, 0.28))
    S.chair(ctx, cam, 0.65, 0.9, -PI / 2, col=(0.55, 0.40, 0.28))
    if extra:
        extra(ctx)
    S.desk(ctx, cam, -0.55, 0.55, 0.45, 1.35, h=0.76, col=(0.72, 0.56, 0.40))


# ---------------------------------------------------------------- estação de comboios (cap. 2)
TRAIN_X = (-3.2, -1.6)       # comboio ao longo de z, à esquerda do cais
PLAT = (-1.5, 3.0)           # cais: x de -1.5 a 3.0, altura 0 (os carris ficam mais em baixo)


def station(ctx, cam, train_dz=0.0, train=True, people=None):
    """Cais coberto ao longo de z, comboio à esquerda; à direita, ao fundo do cais, a entrada da estação
    (escada a descer + porta iluminada)."""
    S.vgrad(ctx, cam.W, cam.H, [(0, (0.62, 0.72, 0.84)), (1, (0.88, 0.90, 0.92))])
    S.city(ctx, cam, 90, -150, 150, seed=81, col=(0.70, 0.74, 0.80), hmin=8, hmax=30, depth=30)
    S.poly(ctx, cam, [v(-40, -1.1, -40), v(-1.5, -1.1, -40), v(-1.5, -1.1, 160), v(-40, -1.1, 160)],
           (0.35, 0.33, 0.31), LINE, 1.0)                                      # leito da via
    for xr in (-2.75, -2.05):
        S.box(ctx, cam, xr - 0.04, xr + 0.04, -1.1, -0.98, -40, 160, (0.55, 0.55, 0.58), lw=0.8)
    if train:
        tx0, tx1 = TRAIN_X
        for k in range(5):
            z0 = -30 + k * 21 + train_dz
            S.box(ctx, cam, tx0, tx1, -0.75, 2.85, z0, z0 + 20.2, (0.86, 0.88, 0.90), lw=1.6)
            S.box(ctx, cam, tx0, tx1, 0.30, 0.55, z0, z0 + 20.2, (0.18, 0.42, 0.62), lw=0.0, faces=("east",))
            for wz in np.arange(z0 + 1.0, z0 + 19.5, 1.8):
                S.poly(ctx, cam, S.wall_rect(("x", tx1 + 0.002), wz, wz + 1.3, 1.05, 1.95, -0.004),
                       (0.30, 0.38, 0.48), LINE, 1.0)
            for dz in (3.0, 15.0):
                S.poly(ctx, cam, S.wall_rect(("x", tx1 + 0.002), z0 + dz, z0 + dz + 1.3, -0.05, 2.1, -0.006),
                       (0.70, 0.74, 0.78), LINE, 1.2)
    # cais
    x0, x1 = PLAT
    S.box(ctx, cam, x0, x1, -1.1, 0.0, -40, 160, (0.74, 0.72, 0.68), top=(0.80, 0.78, 0.74), lw=1.2)
    S.poly(ctx, cam, [v(x0 + 0.25, 0.003, -40), v(x0 + 0.40, 0.003, -40), v(x0 + 0.40, 0.003, 160),
                      v(x0 + 0.25, 0.003, 160)], (0.98, 0.84, 0.20), None, 0)
    S.tiles(ctx, cam, x0 + 0.5, x1, -40, 160, step=1.0, a=0.08)
    # parede do fundo do cais (à direita) com a entrada: escada a descer e porta iluminada
    S.box(ctx, cam, x1, x1 + 0.3, 0, 4.2, -40, 160, (0.84, 0.80, 0.72), lw=1.4)
    ez = 26.0
    S.poly(ctx, cam, S.wall_rect(("x", x1), ez - 1.6, ez + 1.6, 0, 2.9, 0.006), (0.98, 0.94, 0.80), LINE, 1.6)
    for i in range(6):
        S.poly(ctx, cam, S.wall_rect(("x", x1), ez - 1.5, ez + 1.5, 0.30 + i * 0.30, 0.34 + i * 0.30, 0.008),
               (0.80, 0.74, 0.62), None, 0)
    S.text3(ctx, cam, "WAY OUT", v(x1 - 0.01, 3.25, ez + 0.95), v(0, 0, -1), v(0, -1, 0), 0.32, (0.15, 0.30, 0.60))
    gx, gy = cam.px(v(x1, 1.4, ez))
    if cam.depth(v(x1, 1.4, ez)) > 0.5:
        S.glow(ctx, gx, gy, 3.5 * cam.scale(v(x1, 1.4, ez)), (1.0, 0.92, 0.70), 0.35)
    # cobertura com pilares
    for zz in np.arange(-30, 150, 8.0):
        S.box(ctx, cam, 1.6, 1.75, 0, 3.6, zz, zz + 0.15, (0.30, 0.34, 0.40), lw=1.0)
    S.box(ctx, cam, -1.6, 3.3, 3.6, 3.75, -40, 160, (0.66, 0.68, 0.72), lw=1.2)
    # bancos
    for zz in (4.0, 12.0, 20.0):
        S.box(ctx, cam, 2.2, 2.6, 0.42, 0.48, zz, zz + 1.6, (0.55, 0.40, 0.28), lw=1.0)
        S.box(ctx, cam, 2.55, 2.62, 0.48, 0.90, zz, zz + 1.6, (0.55, 0.40, 0.28), lw=1.0)


# ================================================================ cap. 3 · cenários
def clock_face(ctx, cam, c, n, up, r, t_hours, col=(0.97, 0.97, 0.95), rim=(0.25, 0.25, 0.28)):
    """Relógio de parede (centro c, normal n): ponteiros pela hora t_hours (0..24, contínuo)."""
    c, n, up = np.asarray(c, float), r3d.norm(n), r3d.norm(up)
    rt = r3d.norm(np.cross(n, up))                 # direita de quem olha para o relógio (antes estava ao espelho)
    pts = [c + (rt * math.cos(a) + up * math.sin(a)) * r for a in np.linspace(0, 2 * PI, 33)[:-1]]
    if float(np.dot(cam.pos - c, n)) <= 0:
        return
    S.poly(ctx, cam, [c + (q - c) * 1.12 for q in pts], rim, LINE, 1.4)
    S.poly(ctx, cam, pts, col, LINE, 1.0)
    for k in range(12):
        a = PI / 2 - k * PI / 6
        d = rt * math.cos(a) + up * math.sin(a)
        S.seg(ctx, cam, c + d * r * 0.80, c + d * r * 0.92, LINE, 1.6)
    for frac, L_, w in ((t_hours % 12 / 12, 0.50, 4.0), ((t_hours * 60) % 60 / 60, 0.78, 2.6)):
        a = PI / 2 - frac * 2 * PI
        S.seg(ctx, cam, c, c + (rt * math.cos(a) + up * math.sin(a)) * r * L_, LINE, w)


def alarm_clock(ctx, cam, x, y, z, ring=0.0, t=0.0):
    """Despertador na mesa de cabeceira, com o mostrador 6:00 e tremor quando toca."""
    sh = 0.006 * ring * math.sin(t * 90)
    c = v(x + sh, y + 0.08, z)
    S.box(ctx, cam, x - 0.09 + sh, x + 0.09 + sh, y, y + 0.16, z - 0.05, z + 0.05, (0.85, 0.20, 0.18), lw=1.2)
    S.poly(ctx, cam, [v(x - 0.07 + sh, y + 0.03, z - 0.052), v(x + 0.07 + sh, y + 0.03, z - 0.052),
                      v(x + 0.07 + sh, y + 0.13, z - 0.052), v(x - 0.07 + sh, y + 0.13, z - 0.052)], (0.08, 0.08, 0.09),
           LINE, 1.0)
    S.text3(ctx, cam, "6:00", v(x + sh, y + 0.105, z - 0.054), v(1, 0, 0), v(0, -1, 0), 0.042,
            (0.35, 1.0, 0.45))
    if ring > 0:
        px, py = cam.px(c + v(0, 0.12, 0))
        s = 0.12 * cam.scale(c)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for k, ang in enumerate((-0.9, -0.45, 0.45, 0.9)):
            ctx.move_to(px + math.sin(ang) * s * 0.9, py - math.cos(ang) * s * 0.6)
            ctx.line_to(px + math.sin(ang) * s * 1.4, py - math.cos(ang) * s * 1.0)
        ctx.set_source_rgba(*LINE, ring)
        ctx.set_line_width(max(2, s * 0.10))
        ctx.stroke()


def dorm(ctx, cam, dawn=0.0, night=False, under=None, extra=None):
    """Quarto da residência do Ethan: cama à esquerda, mesa de cabeceira, secretária com candeeiro, janela."""
    wall, floor = (0.80, 0.85, 0.92), (0.62, 0.50, 0.40)
    S.room(ctx, cam, -2.2, 2.2, -2.5, 2.4, 2.6, wall, floor, skirting=(0.95, 0.95, 0.93))
    S.planks(ctx, cam, -2.2, 2.2, -2.5, 2.4, step=0.18, a=0.15)

    def view(c):
        if night:
            S.vgrad(c, cam.W, cam.H, [(0, (0.03, 0.05, 0.14)), (1, (0.10, 0.12, 0.26))])
            S.city(c, cam, 30, -40, 40, seed=91, col=(0.08, 0.10, 0.18), lit=0.4, win=(1.0, 0.85, 0.5),
                   wcol=(0.06, 0.07, 0.13), hmin=4, hmax=18)
        else:
            S.vgrad(c, cam.W, cam.H, [(0, S.mix((0.10, 0.12, 0.28), (0.55, 0.65, 0.88), dawn)),
                                      (1, S.mix((0.30, 0.22, 0.32), (1.0, 0.78, 0.55), dawn))])
            S.city(c, cam, 30, -40, 40, seed=91, col=S.mix((0.15, 0.15, 0.22), (0.60, 0.62, 0.72), dawn),
                   hmin=4, hmax=18)
    S.window(ctx, cam, ("z", 2.4), -0.6, 0.6, 1.0, 2.1, view, mullions=(1, 0))
    for u0, u1 in ((-0.95, -0.66), (0.66, 0.95)):
        S.poly(ctx, cam, S.wall_rect(("z", 2.4), u0, u1, 0.9, 2.3, 0.03), (0.20, 0.36, 0.66), LINE, 1.3)
    def heart(c, u0, u1, y0, y1):                    # cartaz de anatomia: um coração humano
        anatomical_heart(c, cam, v((u0 + u1) / 2, (y0 + y1) / 2 + 0.02, 2.388), v(1, 0, 0), v(0, -1, 0), 0.30)
    S.poster(ctx, cam, ("z", 2.4), 1.25, 1.95, 1.35, 2.15, (0.96, 0.95, 0.90), heart)  # cartaz de anatomia
    S.shelf(ctx, cam, 1.3, 2.2, 1.55, 1.2, 2.1)
    S.books(ctx, cam, 1.65, 1.55, 1.6, n=4, seed=17, w=0.22)
    S.bed(ctx, cam, -2.2, -1.25, -0.6, 2.35, blanket=(0.45, 0.58, 0.82))
    S.box(ctx, cam, -1.2, -0.75, 0, 0.55, 1.7, 2.3, S.WOOD_L, lw=1.4)                 # mesa de cabeceira
    if under:
        under(ctx)
    S.desk(ctx, cam, 1.35, 2.2, 0.0, 1.2, col=S.WOOD_L)
    if extra:
        extra(ctx)


def warehouse(ctx, cam, night=True, door_open=0.0):
    """Armazém: estantes altas com caixas, chão de betão com faixas amarelas, luzes industriais."""
    wall, floor = (0.55, 0.57, 0.60), (0.52, 0.52, 0.50)
    S.room(ctx, cam, -6.0, 6.0, -6.0, 12.0, 6.0, wall, floor, ceil=(0.40, 0.42, 0.45))
    S.tiles(ctx, cam, -6, 6, -6, 12, step=2.0, a=0.06)
    for x in (-2.0, 2.0):
        S.poly(ctx, cam, [v(x - 0.06, 0.003, -6), v(x + 0.06, 0.003, -6), v(x + 0.06, 0.003, 12), v(x - 0.06, 0.003, 12)],
               (0.95, 0.80, 0.18), None, 0)
    rng = np.random.default_rng(5)
    for xr in (-5.2, 3.2):
        for zr in (0.0, 4.5):
            x0, x1, z0, z1 = xr, xr + 2.0, zr, zr + 4.0
            posts = [(a, b) for (a, b) in ((x0, z0), (x1 - 0.08, z0), (x0, z1 - 0.08), (x1 - 0.08, z1 - 0.08))]
            posts.sort(key=lambda pb: -cam.depth(v(pb[0], 2.5, pb[1])))
            rc = v((x0 + x1) / 2, 2.5, (z0 + z1) / 2)
            back_posts = [pb for pb in posts if cam.depth(v(pb[0], 2.5, pb[1])) >= cam.depth(rc)]
            front_posts = [pb for pb in posts if pb not in back_posts]
            for (a, b) in back_posts:
                S.box(ctx, cam, a, a + 0.08, 0, 5.0, b, b + 0.08, (0.20, 0.36, 0.62), lw=1.0)
            levels = []
            for y in (0.0, 1.4, 2.8, 4.2):
                boxes = []
                zz = z0 + 0.1
                while zz < z1 - 0.6:
                    w = rng.uniform(0.5, 0.9)
                    hb = rng.uniform(0.45, 1.05)
                    boxes.append((zz, zz + w, hb))
                    zz += w + 0.08
                levels.append((y, boxes))
            # cada prateleira com as suas caixas; acima dos olhos a tábua tapa o fundo das caixas (desenha-se depois),
            # abaixo dos olhos as caixas tapam a tábua; as prateleiras mais longe da altura dos olhos primeiro
            for y, boxes in sorted(levels, key=lambda L_: -abs(L_[0] + 0.04 - cam.pos[1])):
                above = y + 0.08 > cam.pos[1]
                if not above:
                    S.box(ctx, cam, x0, x1, y, y + 0.08, z0, z1, (0.85, 0.45, 0.15), lw=1.0)
                for (za, zb, hb) in sorted(boxes, key=lambda b_: -cam.depth(v((x0 + x1) / 2, y + 0.5, (b_[0] + b_[1]) / 2))):
                    S.box(ctx, cam, x0 + 0.15, x1 - 0.15, y + 0.08, y + 0.08 + hb, za, zb, (0.76, 0.60, 0.40), lw=1.0)
                if above:
                    S.box(ctx, cam, x0, x1, y, y + 0.08, z0, z1, (0.85, 0.45, 0.15), lw=1.0)
            for (a, b) in front_posts:
                S.box(ctx, cam, a, a + 0.08, 0, 5.0, b, b + 0.08, (0.20, 0.36, 0.62), lw=1.0)
    for z in (0.0, 5.0, 10.0):                      # luzes industriais
        for x in (-2.0, 2.0):
            p = v(x, 5.6, z)
            S.box(ctx, cam, x - 0.4, x + 0.4, 5.55, 5.7, z - 0.2, z + 0.2, (0.30, 0.30, 0.33), lw=1.0)
            px, py = cam.px(p + v(0, -0.1, 0))
            if cam.depth(p) > 0.5:
                S.glow(ctx, px, py, 3.0 * cam.scale(p), (1.0, 0.92, 0.75), 0.35)
    # portão de enrolar ao fundo (aberto mostra a madrugada)
    S.poly(ctx, cam, S.wall_rect(("z", 12.0), -1.6, 1.6, 0, 3.2, 0.01), (0.80, 0.62, 0.48) if door_open > 0 else
           (0.40, 0.42, 0.46), LINE, 1.6)
    if door_open < 1:
        S.poly(ctx, cam, S.wall_rect(("z", 12.0), -1.6, 1.6, 3.2 * door_open, 3.2, 0.02), (0.46, 0.48, 0.52),
               LINE, 1.4)
        for y in np.arange(3.2 * door_open + 0.15, 3.2, 0.15):
            S.seg(ctx, cam, v(-1.6, y, 11.97), v(1.6, y, 11.97), S.mul((0.46, 0.48, 0.52), 0.8), 1.0)


def cardboard(ctx, cam, c, yaw, size=(0.25, 0.20, 0.22)):
    r, u, f = S.rot_y(yaw)
    S.obox(ctx, cam, np.asarray(c, float), (r, u, f), size, (0.76, 0.60, 0.40))
    S.seg(ctx, cam, np.asarray(c, float) + u * size[1] - r * size[0], np.asarray(c, float) + u * size[1] + r * size[0],
          (0.88, 0.80, 0.55), 3)


def lecture_hall(ctx, cam, slide=None):
    """Anfiteatro: filas em degrau a subir para trás (+z), quadro/ecrã à frente (z = -1) com o diapositivo."""
    wall, floor = (0.86, 0.84, 0.80), (0.55, 0.42, 0.32)
    S.room(ctx, cam, -7.0, 7.0, -2.0, 12.0, 7.0, wall, floor, ceil=(0.92, 0.91, 0.88))
    # ecrã de projeção
    S.poly(ctx, cam, [v(-2.6, 1.4, -1.98), v(2.6, 1.4, -1.98), v(2.6, 4.4, -1.98), v(-2.6, 4.4, -1.98)][::-1],
           (0.97, 0.97, 0.98), LINE, 1.8)
    if slide:
        slide(ctx)
    for i in range(7):                              # degraus com bancadas
        z0 = 1.0 + i * 1.3
        y = i * 0.40
        S.box(ctx, cam, -6.8, 6.8, 0, y, z0, 12.0, S.mul(floor, 1.0 - 0.02 * i), lw=1.2)
        S.box(ctx, cam, -6.2, 6.2, y, y + 0.70, z0 - 0.05, z0 + 0.03, S.mul(S.WOOD, 0.85), lw=1.0)   # painel da frente
        S.box(ctx, cam, -6.2, 6.2, y + 0.70, y + 0.76, z0 - 0.05, z0 + 0.40, S.WOOD, lw=1.2)        # tampo
        S.box(ctx, cam, -6.2, 6.2, y, y + 0.44, z0 + 0.62, z0 + 0.98, S.mul(S.WOOD, 0.92), lw=1.0)   # banco


def skeleton_slide(ctx, cam, t=0.0):
    """Diapositivo: esqueleto ao centro e o número de ossos (206)."""
    S.skeleton(ctx, cam, v(-1.2, 1.55, -1.95), yaw=0.0, s=0.78)
    S.text3(ctx, cam, "206", v(0.9, 3.45, -1.96), v(-1, 0, 0), v(0, -1, 0), 0.8, (0.20, 0.36, 0.66))  # centrado
    S.text3(ctx, cam, "BONES", v(0.9, 2.55, -1.96), v(-1, 0, 0), v(0, -1, 0), 0.36, (0.30, 0.30, 0.34))


def cafe(ctx, cam):
    """Esplanada no campus ao fim da tarde: relva, árvores, edifício de tijolo, mesa redonda e cadeiras."""
    S.vgrad(ctx, cam.W, cam.H, [(0, (0.98, 0.70, 0.48)), (0.6, (0.98, 0.84, 0.66)), (1, (0.92, 0.90, 0.84))])
    S.poly(ctx, cam, [v(-40, 0, -20), v(40, 0, -20), v(40, 0, 60), v(-40, 0, 60)], GRASS, LINE, 1.0)
    S.poly(ctx, cam, [v(-5, 0.003, -20), v(5, 0.003, -20), v(5, 0.003, 60), v(-5, 0.003, 60)], PAVE, LINE, 1.0)
    S.tiles(ctx, cam, -5, 5, -6, 20, step=1.0, a=0.08)
    S.box(ctx, cam, -16, 16, 0, 9, 14, 22, BRICK, lw=1.6)
    for row in (1.5, 4.5):
        for u in np.arange(-15, 15, 2.4):
            S.frame_rect(ctx, cam, ("z", 14), u, u + 1.3, row, row + 2.0, (0.95, 0.94, 0.90), (0.98, 0.84, 0.56), t=0.07)
    for x in (-9, -6, 7, 10):
        S.tree(ctx, cam, x, 9, 5.5, 2.0, col=(0.48, 0.58, 0.28), seed=x + 100)


def round_table(ctx, cam, x, z, r=0.45, h=0.74, col=(0.92, 0.92, 0.90)):
    S.box(ctx, cam, x - 0.03, x + 0.03, 0, h, z - 0.03, z + 0.03, (0.30, 0.30, 0.32), lw=1.0)
    pts = [v(x + math.cos(a) * r, h, z + math.sin(a) * r) for a in np.linspace(0, 2 * PI, 25)[:-1]]
    S.poly(ctx, cam, [p + v(0, -0.04, 0) for p in pts], S.mul(col, 0.8), LINE, 1.2)
    S.poly(ctx, cam, pts, col, LINE, 1.2)


def cup(ctx, cam, x, y, z, col=(0.98, 0.98, 0.97)):
    S.box(ctx, cam, x - 0.04, x + 0.04, y, y + 0.10, z - 0.04, z + 0.04, col, lw=1.0)


def ryan_room(ctx, cam, under=None, extra=None):
    """Quarto do Ryan à noite: escuro, só a luz do portátil; parede com post-its."""
    wall, floor = (0.46, 0.42, 0.40), (0.40, 0.32, 0.26)
    S.room(ctx, cam, -2.2, 2.2, -2.5, 2.4, 2.6, wall, floor)

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.03, 0.04, 0.10)), (1, (0.08, 0.09, 0.18))])
        S.city(c, cam, 30, -40, 40, seed=93, col=(0.07, 0.08, 0.14), lit=0.35, win=(1.0, 0.85, 0.5),
               wcol=(0.05, 0.06, 0.11), hmin=4, hmax=18)
    S.window(ctx, cam, ("z", 2.4), -1.8, -0.8, 1.1, 2.1, view, mullions=(1, 0))
    rng = np.random.default_rng(3)
    for k in range(9):                              # post-its na parede por cima da secretária
        u, y = 0.3 + rng.uniform(0, 1.4), 1.25 + rng.uniform(0, 0.7)
        S.poly(ctx, cam, S.wall_rect(("z", 2.4), u, u + 0.12, y, y + 0.12, 0.012),
               [(1.0, 0.86, 0.30), (0.98, 0.60, 0.55), (0.62, 0.88, 0.62)][k % 3], LINE, 0.8)
    if under:
        under(ctx)
    S.desk(ctx, cam, 0.2, 1.9, 1.55, 2.35, col=S.WOOD)
    if extra:
        extra(ctx)


def screen_text(cam, lines, upto):
    """Conteúdo do ecrã do portátil: pesquisas escritas letra a letra (upto = n.º de letras visíveis)."""
    def content(ctx, ins):
        p0, p1, p2, p3 = ins                         # cantos do ecrã (base esq., base dir., topo dir., topo esq.)
        ex = (p1 - p0)
        ey = (p0 - p3)
        n = upto
        for i, ln in enumerate(lines):
            if n <= 0:
                break
            txt = ln[:int(n)]
            n -= len(ln)
            hgt = min(float(np.linalg.norm(ey)) * 0.10, float(np.linalg.norm(ex)) * 0.86 / (0.62 * max(len(ln), 1)))
            # o texto do motor é centrado na origem: alinhar à esquerda pela largura estimada do que já foi escrito
            o = p3 + ex * 0.07 + r3d.norm(ex) * (len(txt) * hgt * 0.62 / 2) + ey * (0.18 + 0.20 * i)
            S.text3(ctx, cam, txt, o, r3d.norm(ex), r3d.norm(ey), hgt, (0.15, 0.22, 0.40),
                    font="Inter Display SemiBold", spacing=0.0)
    return content


def waiting_room(ctx, cam):
    """Sala de espera da clínica: paredes verdes pálidas, filas de cadeiras de plástico, balcão, relógio."""
    wall, floor = (0.80, 0.86, 0.80), (0.70, 0.72, 0.70)
    S.room(ctx, cam, -6.0, 6.0, -4.0, 6.0, 3.0, wall, floor, ceil=(0.92, 0.94, 0.92))
    S.tiles(ctx, cam, -6, 6, -4, 6, step=0.6, a=0.10)
    S.poly(ctx, cam, S.wall_rect(("z", 6.0), -6.0, 6.0, 1.0, 1.08, 0.006), (0.36, 0.56, 0.48), LINE, 1.0)
    S.box(ctx, cam, 2.6, 5.8, 0, 1.10, 4.6, 5.6, (0.84, 0.82, 0.78), lw=1.4)         # balcão
    S.door(ctx, cam, ("z", 6.0), -1.0, 0.0, h=2.1, col=(0.70, 0.74, 0.72), window=(0.80, 0.88, 0.92))
    S.text3(ctx, cam, "CLINIC", v(3.3, 2.35, 5.98), v(1, 0, 0), v(0, -1, 0), 0.30, (0.30, 0.48, 0.44))


def plastic_chairs(ctx, cam, x0, z, n, yaw=PI, col=(0.30, 0.52, 0.70), skip=()):
    for i in range(n):
        if i in skip:
            continue
        S.chair(ctx, cam, x0 + i * 0.55, z, yaw, col=col)


def doctor_office(ctx, cam):
    wall, floor = (0.90, 0.93, 0.93), (0.72, 0.74, 0.76)
    S.room(ctx, cam, -2.5, 2.5, -2.5, 2.5, 2.8, wall, floor, ceil=(0.96, 0.97, 0.97))
    S.tiles(ctx, cam, -2.5, 2.5, -2.5, 2.5, step=0.5, a=0.10)
    S.exam_table(ctx, cam, 1.0, 2.4, 1.0, 2.3)
    S.desk(ctx, cam, -1.2, 0.4, 1.3, 2.1, col=(0.92, 0.92, 0.90))


def dawn_city(ctx, cam, k=0.5):
    """A cidade de madrugada, vista de cima (céu de azul-noite a laranja)."""
    S.vgrad(ctx, cam.W, cam.H, [(0, S.mix((0.05, 0.07, 0.18), (0.40, 0.50, 0.78), k)),
                                (0.55, S.mix((0.20, 0.16, 0.30), (0.98, 0.66, 0.46), k)),
                                (1, S.mix((0.25, 0.18, 0.25), (1.0, 0.85, 0.62), k))])
    base = -18.0
    city_ground(ctx, cam, base, k)                    # o mesmo chão da cidade da noite (ruas, candeeiros, neblina)
    for z, sd, hmin, hmax, dep in ((340, 71, -10, 30, 120), (120, 72, -6, 12, 150), (70, 73, -14, -5, 50)):
        S.city(ctx, cam, z, -500 if z > 300 else -260, 500 if z > 300 else 260, seed=sd,
               col=S.mix((0.10, 0.11, 0.18), (0.48, 0.46, 0.52), k), hmin=hmin, hmax=hmax, lit=0.35 * (1 - k),
               win=(1.0, 0.82, 0.48), wcol=S.mix((0.07, 0.08, 0.13), (0.40, 0.40, 0.46), k), depth=dep, base=base)


def desk_lamp(ctx, cam, x, y, z, toward, on=True):
    """Candeeiro de secretária: base redonda, braço com cotovelo e quebra-luz virado para `toward`."""
    base = v(x, y, z)
    for pad, col in ((0.0, (0.22, 0.22, 0.25)),):
        pts = [base + v(math.cos(a) * 0.08, 0.0, math.sin(a) * 0.08) for a in np.linspace(0, 2 * PI, 17)[:-1]]
        S.poly(ctx, cam, [p_ + v(0, 0.025, 0) for p_ in pts], col, LINE, 1.2)
    elbow = base + v(0, 0.30, 0) + r3d.norm(np.asarray(toward) - base) * -0.05
    head = base + v(0, 0.42, 0) + r3d.norm(v(toward[0] - x, 0, toward[2] - z)) * 0.18
    for a, b in ((base + v(0, 0.025, 0), elbow), (elbow, head)):
        S.seg(ctx, cam, a, b, LINE, 5)
        S.seg(ctx, cam, a, b, (0.30, 0.30, 0.34), 3)
    d = r3d.norm(np.asarray(toward) - head)
    side = r3d.norm(np.cross(d, v(0, 1, 0)))
    up2 = np.cross(side, d)
    rim = [head + d * 0.08 + (side * math.cos(a) + up2 * math.sin(a)) * 0.042 for a in np.linspace(0, 2 * PI, 13)[:-1]]
    S.poly(ctx, cam, [head - d * 0.02] + rim[:7], (0.18, 0.36, 0.62), LINE, 1.2)
    S.poly(ctx, cam, rim, (0.98, 0.90, 0.66) if on else (0.5, 0.5, 0.5), LINE, 1.0)
    return head + d * 0.10


# ---------------------------------------------------------------- coração humano (anatómico) desenhado num plano
def _smooth(pts, n=6):
    """Curva fechada suave (Chaikin) a partir de pontos de controlo 2D."""
    P = [np.asarray(p, float) for p in pts]
    for _ in range(n // 2):
        Q = []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            Q += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        P = Q
    return P


HEART_PARTS = [
    # (pontos de controlo em unidades da figura: x para a direita, y para baixo; cor)
    ("vcs", [(-0.42, -0.10), (-0.30, -0.10), (-0.28, -0.70), (-0.40, -0.72)], (0.36, 0.48, 0.80)),   # veia cava sup.
    ("pulm", [(0.02, -0.22), (0.24, -0.30), (0.34, -0.58), (0.52, -0.62), (0.52, -0.50), (0.38, -0.44),
              (0.24, -0.10)], (0.40, 0.56, 0.88)),                                                       # tronco pulmonar
    ("aorta", [(-0.20, -0.18), (-0.18, -0.62), (-0.02, -0.86), (0.26, -0.84), (0.36, -0.70), (0.30, -0.60),
               (0.20, -0.70), (0.02, -0.70), (-0.04, -0.56), (-0.02, -0.18)], (0.86, 0.32, 0.30)),      # arco aórtico
    ("body", [(-0.46, -0.10), (-0.10, -0.30), (0.30, -0.24), (0.50, 0.06), (0.42, 0.46), (0.16, 0.80),
              (0.02, 0.92), (-0.12, 0.74), (-0.40, 0.40), (-0.56, 0.10)], (0.80, 0.30, 0.30)),          # ventrículos
    ("ra", [(-0.56, -0.08), (-0.40, -0.22), (-0.22, -0.12), (-0.28, 0.20), (-0.50, 0.22)], (0.74, 0.28, 0.32)),  # aurícula
]
HEART_LINES = [[(0.00, -0.22), (0.06, 0.20), (0.02, 0.60), (0.02, 0.88)],            # sulco entre ventrículos
               [(-0.30, 0.10), (-0.10, 0.18), (0.18, 0.16), (0.42, 0.06)],            # coronária
               [(0.06, 0.20), (0.22, 0.40), (0.28, 0.58)]]


def anatomical_heart(ctx, cam, c, ex, ey, size, lw=1.2):
    """Coração humano desenhado no plano (c = centro, ex = direita, ey = para baixo da figura, em metros)."""
    c, ex, ey = np.asarray(c, float), r3d.norm(ex), r3d.norm(ey)

    def P(u, w):
        return c + ex * (u * size) + ey * (w * size)
    for name, ctrl, col in HEART_PARTS:
        pts = [P(*p) for p in _smooth(ctrl)]
        S.poly(ctx, cam, pts, col, LINE, lw)
    for line in HEART_LINES:
        pts = [cam.px(P(*p)) for p in line]
        ctx.new_path()
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.set_source_rgba(0.45, 0.12, 0.14, 0.9)
        ctx.set_line_width(max(1.0, lw * 0.9))
        ctx.stroke()


# ================================================================ cap. 4 · banco, terreno na colina, sala de exame
STONE = (0.86, 0.83, 0.76)


def bank_ext(ctx, cam, t=0.0):
    """Fachada de banco clássica: escadaria, 4 colunas, frontão com «CITY BANK», portas de vidro; passeio e rua."""
    S.vgrad(ctx, cam.W, cam.H, [(0, (0.62, 0.74, 0.90)), (0.6, (0.86, 0.88, 0.90)), (1, (0.90, 0.88, 0.84))])
    S.poly(ctx, cam, [v(-60, 0, -12), v(60, 0, -12), v(60, 0, 40), v(-60, 0, 40)], PAVE, None, 0)
    S.poly(ctx, cam, [v(-60, 0.002, -12), v(60, 0.002, -12), v(60, 0.002, -3.2), v(-60, 0.002, -3.2)], ASPHALT,
           LINE, 1.0)
    S.box(ctx, cam, -60, 60, 0, 0.12, -3.2, -3.0, (0.74, 0.72, 0.68), lw=1.0)            # lancil
    S.tiles(ctx, cam, -14, 14, -3.0, 4.6, step=1.0, a=0.10)
    for xx in (-24, 24):                                                                  # prédios vizinhos
        S.box(ctx, cam, xx - 10, xx + 10, 0, 14, 6.0, 16, (0.70, 0.66, 0.62) if xx < 0 else (0.62, 0.64, 0.70),
              lw=1.2)
        for fy in range(4):
            for fx in range(5):
                x0 = xx - 8 + fx * 3.4
                S.poly(ctx, cam, S.wall_rect(("z", 6.0), x0, x0 + 1.6, 1.6 + fy * 3.2, 3.4 + fy * 3.2),
                       (0.48, 0.58, 0.70), LINE, 1.0)
    S.box(ctx, cam, -9, 9, 0, 9.0, 6.0, 14, STONE, lw=1.6)                                 # corpo do banco
    for i, (y0, z0) in enumerate(((0.0, 4.0), (0.25, 4.5), (0.50, 5.0))):                  # escadaria
        S.box(ctx, cam, -6.5 + i * 0.3, 6.5 - i * 0.3, y0, y0 + 0.25, z0, 6.0, (0.90, 0.88, 0.82), lw=1.2)
    S.box(ctx, cam, -1.4, 1.4, 0.75, 3.6, 5.98, 6.02, (0.22, 0.30, 0.40), lw=1.4)          # portas de vidro
    S.seg(ctx, cam, v(0, 0.75, 5.97), v(0, 3.6, 5.97), (0.75, 0.75, 0.72), 3)
    for wx in (-5.5, -3.6, 3.6, 5.5):                                                      # janelas altas
        S.poly(ctx, cam, S.wall_rect(("z", 6.0), wx - 0.55, wx + 0.55, 1.4, 4.6), (0.30, 0.38, 0.48), LINE, 1.2)
    S.box(ctx, cam, -7.2, 7.2, 6.4, 7.0, 4.9, 6.0, (0.92, 0.90, 0.84), lw=1.4)              # entablamento
    S.poly(ctx, cam, [v(-7.2, 7.0, 4.95), v(7.2, 7.0, 4.95), v(0, 8.7, 4.95)], (0.92, 0.90, 0.84), LINE, 1.6)
    S.text3(ctx, cam, "CITY BANK", v(0, 6.70, 4.88), v(1, 0, 0), v(0, -1, 0), 0.40, (0.30, 0.28, 0.24))
    cols = [(-4.6, 5.2), (-2.2, 5.2), (2.2, 5.2), (4.6, 5.2)]
    for cx, cz in sorted(cols, key=lambda c: -cam.depth(v(c[0], 3, c[1]))):               # colunas caneladas
        S.box(ctx, cam, cx - 0.42, cx + 0.42, 0.75, 1.0, cz - 0.42, cz + 0.42, (0.90, 0.88, 0.82), lw=1.2)
        S.box(ctx, cam, cx - 0.32, cx + 0.32, 1.0, 6.2, cz - 0.32, cz + 0.32, (0.95, 0.93, 0.88), lw=1.4)
        for k in (-0.16, 0.0, 0.16):
            S.seg(ctx, cam, v(cx + k, 1.05, cz - 0.325), v(cx + k, 6.15, cz - 0.325), (0.78, 0.76, 0.70), 1.2)
        S.box(ctx, cam, cx - 0.45, cx + 0.45, 6.2, 6.4, cz - 0.45, cz + 0.45, (0.90, 0.88, 0.82), lw=1.2)


def bank_office(ctx, cam, extra=None):
    """Gabinete do gerente: paredes cor de creme, alcatifa, secretária de madeira escura, estante, planta,
    quadro, janela com estores, relógio e placa com o nome na secretária. A secretária vai de x -0.8..0.8,
    z 0.3..1.1 (o gerente atrás, em +z; o Ryan à frente, em -z). extra(ctx) desenha-se antes da secretária."""
    wall, floor = (0.88, 0.84, 0.74), (0.46, 0.40, 0.36)
    S.room(ctx, cam, -3.0, 3.0, -3.0, 3.0, 2.8, wall, floor, ceil=(0.95, 0.94, 0.90))
    S.poly(ctx, cam, S.wall_rect(("z", 3.0), -3.0, 3.0, 0.0, 0.95, 0.004), (0.60, 0.46, 0.32), LINE, 1.0)  # lambril
    S.poly(ctx, cam, S.wall_rect(("x", -3.0), -3.0, 3.0, 0.0, 0.95, 0.004), (0.60, 0.46, 0.32), LINE, 1.0)

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.62, 0.74, 0.90)), (1, (0.86, 0.88, 0.90))])
        S.city(c, cam, 40, -60, 60, seed=81, hmin=8, hmax=30, col=(0.66, 0.70, 0.78), depth=10, base=-12)
    S.window(ctx, cam, ("z", 3.0), 0.9, 2.5, 1.0, 2.3, view, frame=(0.95, 0.94, 0.90), mullions=(0, 0))
    for k in range(9):                                                                     # estores
        y = 2.28 - k * 0.145
        S.poly(ctx, cam, S.wall_rect(("z", 3.0), 0.9, 2.5, y - 0.05, y, 0.03), (0.94, 0.92, 0.86), LINE, 0.8)
    S.poly(ctx, cam, S.wall_rect(("z", 3.0), -1.5, -0.1, 1.35, 2.15, 0.006), (0.36, 0.26, 0.16), LINE, 1.4)  # quadro
    S.poly(ctx, cam, S.wall_rect(("z", 3.0), -1.4, -0.2, 1.45, 2.05, 0.010), (0.56, 0.68, 0.62), LINE, 1.0)
    S.poly(ctx, cam, [v(-1.4, 1.45, 2.988), v(-0.9, 1.85, 2.988), v(-0.65, 1.65, 2.988), v(-0.2, 1.95, 2.988),
                      v(-0.2, 1.45, 2.988)], (0.40, 0.52, 0.46), None, 0)
    wd = (0.42, 0.30, 0.20)                                                                 # estante aberta
    S.box(ctx, cam, -2.95, -1.95, 0, 2.2, 2.94, 2.98, S.mul(wd, 0.8), lw=1.2)
    for xs in (-2.95, -1.99):
        S.box(ctx, cam, xs, xs + 0.04, 0, 2.2, 2.62, 2.98, wd, lw=1.2)
    for k, y in enumerate((0.02, 0.50, 1.00, 1.50, 2.00)):
        S.box(ctx, cam, -2.91, -1.99, y, y + 0.03, 2.62, 2.94, wd, lw=1.0)
        if y < 1.9:
            for j, bx in enumerate((-2.78, -2.48, -2.18)):
                S.books(ctx, cam, bx, y + 0.03, 2.80, n=3 + (j + k) % 3, seed=20 + k * 3 + j, w=0.22, d=0.24)
    S.box(ctx, cam, 2.2, 2.6, 0, 0.42, 2.2, 2.6, (0.70, 0.40, 0.28), lw=1.2)               # vaso + planta
    for a in np.linspace(0, 2 * PI, 9)[:-1]:
        tip = v(2.4 + 0.45 * math.cos(a), 1.15 + 0.15 * math.sin(a * 2), 2.4 + 0.45 * math.sin(a))
        S.seg(ctx, cam, v(2.4, 0.42, 2.4), tip, LINE, 7)
        S.seg(ctx, cam, v(2.4, 0.42, 2.4), tip, (0.30, 0.56, 0.32), 5)
    clock_face(ctx, cam, v(-2.99, 2.25, -1.0), v(1, 0, 0), v(0, 1, 0), 0.20, 15.2)
    if extra:
        extra(ctx)


def manager_desk(ctx, cam):
    S.desk(ctx, cam, -0.8, 0.8, 0.30, 1.00, col=(0.40, 0.26, 0.16), panel=True, open_side="z1")
    S.box(ctx, cam, 0.34, 0.70, 0.75, 0.83, 0.82, 0.88, (0.86, 0.74, 0.40), lw=1.0)         # placa com o nome
    S.text3(ctx, cam, "MANAGER", v(0.52, 0.79, 0.817), v(1, 0, 0), v(0, -1, 0), 0.04, (0.22, 0.18, 0.12))
    S.box(ctx, cam, -0.72, -0.42, 0.75, 0.77, 0.68, 0.92, (0.20, 0.20, 0.22), lw=1.0)       # telefone/base
    S.box(ctx, cam, -0.68, -0.46, 0.77, 0.82, 0.71, 0.89, (0.16, 0.16, 0.18), lw=1.0)


def business_plan(ctx, cam, c, yaw=0.0, open_k=0.0, pages=4, lw=1.2, scale=1.0):
    """Plano de negócio pousado (capa branca com faixa vermelha e «BUSINESS PLAN»). c = centro, yaw roda no
    tampo; open_k 0..pages = páginas viradas (a decimal = página a meio da volta, pela lombada da esquerda)."""
    c = np.asarray(c, float)
    ca, sa = math.cos(yaw), math.sin(yaw)
    ex, ez = v(ca, 0, -sa), v(sa, 0, ca)          # ex = largura (lombada à esquerda), ez = altura da folha (para +z)
    w, h = 0.21 * scale, 0.297 * scale
    spine = c - ex * (w / 2)

    def sheet(ang, k, col, cover=False, text=None):
        lift = 0.003 * k
        u = ex * math.cos(ang) + v(0, 1, 0) * math.sin(ang)
        p0 = spine + v(0, lift, 0) - ez * (h / 2)
        pts = [p0, p0 + u * w, p0 + u * w + ez * h, p0 + ez * h]
        S.poly(ctx, cam, pts, col, LINE, lw)
        if cover and ang < PI / 2:
            S.poly(ctx, cam, [p0 + ez * (h * 0.70), p0 + u * w + ez * (h * 0.70), p0 + u * w + ez * (h * 0.78),
                              p0 + ez * (h * 0.78)], (0.80, 0.16, 0.16), None, 0)
            S.text3(ctx, cam, "BUSINESS", p0 + u * (w / 2) + ez * (h * 0.60) + v(0, 0.001, 0), u, -ez,
                    0.018 * scale, (0.15, 0.15, 0.18))
            S.text3(ctx, cam, "PLAN", p0 + u * (w / 2) + ez * (h * 0.52) + v(0, 0.001, 0), u, -ez,
                    0.018 * scale, (0.15, 0.15, 0.18))
        elif text and ang < PI / 2:
            for j in range(7):
                a = p0 + u * (w * 0.12) + ez * (h * (0.85 - 0.10 * j)) + v(0, 0.001, 0)
                S.seg(ctx, cam, a, a + u * (w * (0.76 - 0.2 * (j % 3 == 2))), (0.62, 0.62, 0.66), 1.0)
        elif ang >= PI / 2:
            for j in range(7):
                a = p0 + u * (w * 0.12) + ez * (h * (0.85 - 0.10 * j)) + v(0, 0.001, 0)
                S.seg(ctx, cam, a, a + u * (w * 0.7), (0.62, 0.62, 0.66), 1.0)
    n_done = int(open_k)
    frac = open_k - n_done
    sheet(0.0, 0, (0.95, 0.95, 0.93), text=True)                    # última página (fundo)
    for k in range(pages - 1, n_done, -1):                           # páginas ainda por virar (de baixo para cima)
        sheet(0.0, pages - k, (0.97, 0.97, 0.95), cover=(k == 0), text=True)
    if n_done < pages and frac > 0:                                  # a página a virar
        sheet(PI * (frac * frac * (3 - 2 * frac)), pages + 1, (0.98, 0.98, 0.96), cover=(n_done == 0), text=True)
    for k in range(n_done):                                          # já viradas (do lado esquerdo)
        sheet(PI - 0.002 * k, pages + 2 + k, (0.97, 0.97, 0.95))


def rusty_sign(ctx, cam, x, z, yaw=0.0, txt="FOR SALE", lean=0.06, fall=0.0):
    """Tabuleta de terreno enferrujada em dois postes de madeira, um pouco torta. fall = ângulo (rad) a tombar
    para trás (roda em torno da base)."""
    r, u, f = S.rot_y(yaw)
    u, f = r3d.norm(u * math.cos(fall) + f * math.sin(fall)), r3d.norm(f * math.cos(fall) - u * math.sin(fall))
    u2 = r3d.norm(u + r * lean)
    for sx in (-0.55, 0.55):
        base = v(x, 0, z) + r * sx
        S.obox(ctx, cam, base + u2 * 0.75, (r, u2, f), (0.04, 0.75, 0.04), (0.42, 0.30, 0.20), lw=1.2)
    c = v(x, 0, z) + u2 * 1.15
    S.obox(ctx, cam, c, (r, u2, f), (0.70, 0.36, 0.02), (0.72, 0.52, 0.30), lw=1.4)
    front = c - f * 0.025
    rng = np.random.default_rng(int(abs(x * 100 + z)) % 999)
    for _ in range(14):                                                   # manchas de ferrugem
        p = front + r * rng.uniform(-0.62, 0.62) + u2 * rng.uniform(-0.30, 0.30) - f * 0.002
        px, py = cam.px(p)
        rr = rng.uniform(0.02, 0.06) * cam.scale(p)
        ctx.arc(px, py, rr, 0, 2 * PI)
        ctx.set_source_rgba(0.50, 0.24, 0.10, 0.55)
        ctx.fill()
    S.text3(ctx, cam, txt, front + u2 * 0.02 - f * 0.003, r, -u2, 0.20, (0.96, 0.92, 0.84),
            stroke=((0.30, 0.16, 0.08, 1.0), 0.01))


def weeds(ctx, cam, x0, x1, z0, z1, n=120, seed=5, col=(0.40, 0.52, 0.26), dark=0.0):
    rng = np.random.default_rng(seed)
    pts = [(rng.uniform(x0, x1), rng.uniform(z0, z1)) for _ in range(n)]
    pts.sort(key=lambda p: -cam.depth(v(p[0], 0, p[1])))
    c = S.mix(col, (0.10, 0.12, 0.16), dark)
    for x, z in pts:
        b = v(x, 0, z)
        if cam.depth(b) < 0.5:
            continue
        hgt = rng.uniform(0.18, 0.55)
        for k in range(4):
            a = rng.uniform(-0.5, 0.5)
            tip = b + v(math.sin(a) * hgt * 0.5, hgt * (0.7 + 0.3 * rng.random()), math.cos(a * 3) * 0.05)
            S.seg(ctx, cam, b, tip, S.mul(c, 0.8 + 0.3 * rng.random()), max(1.0, 1.6 * cam.scale(b) * 0.02))


def hill_land(ctx, cam, k=1.0, car_x=None, extra=(), sign=True, sign_fall=0.0, weeds_on=True, mud_on=True,
              morning=False):
    """O terreno vazio na colina por cima da cidade (k = 1 fim de tarde .. 0 noite): erva, lama, ervas daninhas,
    tabuleta FOR SALE em (1.2, 6.0), estrada de terra à esquerda, a cidade lá em baixo (z > 30) que acende ao
    escurecer. extra = [(profundidade, fn)] ordenados com a tabuleta e o carro."""
    if morning:                                       # manhã limpa (céu azul)
        S.vgrad(ctx, cam.W, cam.H, [(0, (0.42, 0.62, 0.92)), (0.55, (0.70, 0.82, 0.96)), (1, (0.88, 0.92, 0.96))])
    else:
        S.vgrad(ctx, cam.W, cam.H, [(0, S.mix((0.03, 0.04, 0.10), (0.36, 0.40, 0.70), k)),
                                    (0.45, S.mix((0.08, 0.08, 0.18), (0.94, 0.56, 0.42), k)),
                                    (0.7, S.mix((0.14, 0.10, 0.18), (1.0, 0.78, 0.50), k)),
                                    (1, S.mix((0.10, 0.08, 0.12), (0.80, 0.60, 0.44), k))])
    if k < 0.6:                                                          # estrelas
        rng = np.random.default_rng(9)
        for _ in range(140):
            ctx.arc(rng.uniform(0, cam.W), rng.uniform(0, cam.H * 0.45), rng.uniform(0.6, 1.6), 0, 2 * PI)
            ctx.set_source_rgba(1, 1, 1, (0.6 - k) * rng.uniform(0.4, 1.0))
            ctx.fill()
    base = -40.0
    city_ground(ctx, cam, base, k)
    for z, sd, hmin, hmax, dep in ((420, 91, -24, 10, 140), (200, 92, -30, -8, 120), (90, 93, -36, -22, 50)):
        S.city(ctx, cam, z, -600 if z > 300 else -300, 600 if z > 300 else 300, seed=sd,
               col=S.mix((0.08, 0.09, 0.16), (0.50, 0.46, 0.52), k), hmin=hmin, hmax=hmax, lit=0.15 + 0.6 * (1 - k),
               win=(1.0, 0.84, 0.50), wcol=S.mix((0.06, 0.07, 0.12), (0.42, 0.40, 0.46), k), depth=dep, base=base)
    grass = S.mix((0.10, 0.13, 0.12), (0.50, 0.58, 0.32), k)
    # o topo da colina (plano) e a encosta a cair para a cidade a partir de z = 14
    S.poly(ctx, cam, [v(-80, 0, -20), v(80, 0, -20), v(80, 0, 14), v(-80, 0, 14)], grass, None, 0)
    S.poly(ctx, cam, [v(-80, 0, 14), v(80, 0, 14), v(80, -26, 40), v(-80, -26, 40)], S.mul(grass, 0.82), None, 0)
    S.seg(ctx, cam, v(-80, 0, 14), v(80, 0, 14), S.mul(grass, 0.6), 1.5)
    road = S.mix((0.14, 0.12, 0.12), (0.60, 0.50, 0.38), k)
    S.poly(ctx, cam, [v(-80, 0.003, -3.6), v(80, 0.003, -3.6), v(80, 0.003, -1.0), v(-80, 0.003, -1.0)], road,
           None, 0)
    mud = S.mix((0.08, 0.07, 0.07), (0.42, 0.32, 0.22), k)
    rng = np.random.default_rng(31)
    for mx, mz, mr in (((-2.0, 4.0, 1.6), (3.5, 8.0, 2.2), (-5.5, 9.5, 1.8), (1.0, 2.0, 1.0), (6.5, 3.5, 1.3))
                       if mud_on else ()):
        pts = [v(mx + mr * math.cos(a) * rng.uniform(0.7, 1.1), 0.004, mz + mr * 0.6 * math.sin(a) *
                 rng.uniform(0.7, 1.1)) for a in np.linspace(0, 2 * PI, 13)[:-1]]
        S.poly(ctx, cam, pts, mud, None, 0)
    if weeds_on:
        weeds(ctx, cam, -14, 14, -0.8, 13.5, n=260, seed=7, dark=1 - k)
    items = list(extra)
    if sign:
        items.append((cam.depth(v(1.2, 1.0, 6.0)), lambda: rusty_sign(ctx, cam, 1.2, 6.0, yaw=0.15, fall=sign_fall)))
    if car_x is not None:
        items.append((cam.depth(v(car_x + 2.1, 0.8, -3.2)),
                      lambda: S.car(ctx, cam, car_x, -3.2, col=(0.52, 0.12, 0.14), facing=+1, lights=0.0)))
    for _, fn in sorted(items, key=lambda it: -it[0]):
        fn()


def classroom(ctx, cam):
    """Sala de aula da faculdade: quadro verde com «ANATOMY II · RESULTS», janelas à direita, chão de madeira."""
    wall, floor = (0.90, 0.88, 0.82), (0.66, 0.54, 0.40)
    S.room(ctx, cam, -5.0, 5.0, -3.0, 7.0, 3.0, wall, floor, ceil=(0.95, 0.95, 0.93))
    S.planks(ctx, cam, -5, 5, -3, 7, step=0.20, a=0.12)
    S.poly(ctx, cam, S.wall_rect(("z", -3.0), -2.6, 2.6, 0.95, 2.35, 0.006), (0.70, 0.60, 0.48), LINE, 1.4)
    S.poly(ctx, cam, S.wall_rect(("z", -3.0), -2.5, 2.5, 1.02, 2.28, 0.010), (0.20, 0.34, 0.28), LINE, 1.2)
    S.text3(ctx, cam, "ANATOMY II", v(-0.9, 1.95, -2.985), v(-1, 0, 0), v(0, -1, 0), 0.18, (0.92, 0.94, 0.90),
            font="Inter Display")
    S.text3(ctx, cam, "FINAL EXAM - RESULTS", v(-0.9, 1.55, -2.985), v(-1, 0, 0), v(0, -1, 0), 0.12,
            (0.92, 0.94, 0.90), font="Inter Display")

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.66, 0.78, 0.92)), (1, (0.88, 0.90, 0.90))])
    for z0 in (-1.6, 1.4, 4.4):
        S.window(ctx, cam, ("x", 5.0), z0, z0 + 1.8, 1.0, 2.4, view, mullions=(1, 0))
    S.desk(ctx, cam, -1.0, 1.0, -2.3, -1.6, col=(0.56, 0.42, 0.28))                      # mesa do professor


def exam_paper(ctx, cam, c, ex, ey, flip=1.0, grade="38", w=0.21, h=0.297, lw=1.2, mark="FAIL",
               ink=(0.86, 0.14, 0.12)):
    """Folha de exame no plano (c centro, ex largura, ey 'para baixo' da folha). flip 0 = virada para baixo
    (verso em branco) .. 1 = de frente (nota vermelha circulada e «FAIL»). A volta é em torno do eixo ey."""
    c, ex, ey = np.asarray(c, float), r3d.norm(ex), r3d.norm(ey)
    nrm = r3d.norm(np.cross(ex, ey))
    ang = PI * (1 - flip)
    ex2 = ex * math.cos(ang) + nrm * math.sin(ang)          # a folha levanta-se ao virar
    pts = [c - ex2 * (w / 2) - ey * (h / 2), c + ex2 * (w / 2) - ey * (h / 2), c + ex2 * (w / 2) + ey * (h / 2),
           c - ex2 * (w / 2) + ey * (h / 2)]
    front = math.cos(ang) > 0
    S.poly(ctx, cam, pts, (0.98, 0.98, 0.96) if front else (0.92, 0.92, 0.90), LINE, lw)
    if not front:
        return
    lift = nrm * 0.0015
    S.text3(ctx, cam, "ANATOMY II - FINAL EXAM", c - ey * (h * 0.40) + lift, ex2, ey, h * 0.035,
            (0.20, 0.20, 0.24), font="Inter Display")
    for j in range(8):
        a = c - ex2 * (w * 0.40) - ey * (h * (0.25 - 0.075 * j)) + lift
        S.seg(ctx, cam, a, a + ex2 * (w * (0.55 - 0.15 * (j % 3 == 1))), (0.62, 0.62, 0.66), 1.0)
        m = a + ex2 * (w * 0.68)
        if mark == "FAIL":                                                 # cruzes
            S.seg(ctx, cam, m - ex2 * 0.006 - ey * 0.006, m + ex2 * 0.006 + ey * 0.006, ink, 1.6)
            S.seg(ctx, cam, m - ex2 * 0.006 + ey * 0.006, m + ex2 * 0.006 - ey * 0.006, ink, 1.6)
        else:                                                              # certos
            S.seg(ctx, cam, m - ex2 * 0.007, m + ey * 0.006, ink, 1.6)
            S.seg(ctx, cam, m + ey * 0.006, m + ex2 * 0.009 - ey * 0.009, ink, 1.6)
    g = c + ex2 * (w * 0.24) - ey * (h * 0.20) + lift                     # nota a vermelho, circulada
    S.text3(ctx, cam, grade, g, ex2, ey, h * 0.13, ink, font="Inter Display Black")
    ring = [g + ex2 * (math.cos(a) * w * 0.17) + ey * (math.sin(a) * h * 0.09)
            for a in np.linspace(0, 2 * PI * 1.08, 30)]
    pp = [cam.px(p) for p in ring]
    ctx.new_path()
    ctx.move_to(*pp[0])
    for q in pp[1:]:
        ctx.line_to(*q)
    ctx.set_source_rgb(*ink)
    ctx.set_line_width(max(1.5, min(4.0, 0.004 * cam.scale(g))))
    ctx.stroke()
    S.text3(ctx, cam, mark, c + ex2 * (w * 0.24) - ey * (h * 0.04) + lift, ex2, ey, h * 0.06,
            ink, font="Inter Display Black")



# ================================================================ cap. 5 · a clínica na colina cresce; graduação; ecrãs
CLINIC_WALL = (0.95, 0.95, 0.93)
TRIM = (0.30, 0.46, 0.56)


def red_cross(ctx, cam, c, ex, ey, s_, glow=0.0):
    c = np.asarray(c, float)
    for a, b in ((ex * s_, ey * (s_ / 3)), (ex * (s_ / 3), ey * s_)):
        S.poly(ctx, cam, [c - a - b, c + a - b, c + a + b, c - a + b], (0.86, 0.14, 0.14), None, 0)
    if glow > 0:
        px, py = cam.px(c)
        S.glow(ctx, px, py, 2.5 * s_ * cam.scale(c), (1.0, 0.3, 0.3), 0.5 * glow)


def _windows(ctx, cam, x0, x1, y0, y1, z, n, lit=0.0, col=(0.62, 0.78, 0.88), face_z=True):
    for i in range(n):
        u0 = x0 + (x1 - x0) * (i + 0.2) / n
        u1 = x0 + (x1 - x0) * (i + 0.8) / n
        wc = S.mix(col, (1.0, 0.86, 0.56), lit * (0.6 + 0.4 * ((i * 7) % 3 > 0)))
        if face_z:
            S.poly(ctx, cam, S.wall_rect(("z", z), u0, u1, y0, y1, -0.01), wc, LINE, 1.0)
        else:
            S.poly(ctx, cam, S.wall_rect(("x", z), u0, u1, y0, y1, 0.01), wc, LINE, 1.0)


def hill_clinic(ctx, cam, g=0.0, night=0.0, name=None, door_open=0.0):
    """A clínica do Ryan no terreno da colina (frente em z = 5, para -z; x -3..3). g = crescimento 0..1:
    0 = 1 piso novo · 0,15–0,3 2.º piso · 0,3–0,45 ala nova (x 3..8) · 0,45–0,85 grua + torre atrás a subir ·
    0,85–1 torre acabada (a grua sai). Sem nome nem letreiro: só a cruz vermelha. night acende as janelas."""
    def ramp_(a, b):
        return min(1.0, max(0.0, (g - a) / (b - a)))
    lit = night
    items = []
    # torre atrás (z 9..13.5)
    tk = ramp_(0.45, 0.85)
    if tk > 0:
        floors = 12
        built = max(1, int(round(floors * tk)))

        def tower():
            if g < 0.85:
                S.frame_building(ctx, cam, -3.0, 5.0, 9.2, 13.4, built, fh=3.2, done=max(0.0, (tk - 0.15) / 0.85),
                                 col=(0.76, 0.76, 0.78))
            else:
                h = floors * 3.2
                S.box(ctx, cam, -3.0, 5.0, 0, h, 9.2, 13.4, (0.86, 0.90, 0.94), lw=1.4)
                for fl in range(floors):
                    _windows(ctx, cam, -3.0, 5.0, fl * 3.2 + 0.8, fl * 3.2 + 2.6, 9.2, 6, lit=lit)
                    _windows(ctx, cam, 9.2, 13.4, fl * 3.2 + 0.8, fl * 3.2 + 2.6, -3.0, 3, lit=lit, face_z=False)
                if name:                                   # o nome no topo da torre numa faixa própria (cap. 6+)
                    S.poly(ctx, cam, S.wall_rect(("z", 9.2), -2.9, 4.9, h - 4.9, h - 2.7, -0.06), (0.16, 0.26, 0.40),
                           LINE, 1.2)
                    S.text3(ctx, cam, name, v(1.0, h - 3.8, 9.12), v(1, 0, 0), v(0, -1, 0), 0.95, (0.97, 0.97, 0.95))
                    red_cross(ctx, cam, v(1.0, h - 1.2, 9.12), v(1, 0, 0), v(0, 1, 0), 0.8, glow=0.4 + 0.6 * night)
                else:
                    red_cross(ctx, cam, v(1.0, h - 1.6, 9.15), v(1, 0, 0), v(0, 1, 0), 0.9, glow=0.4 + 0.6 * night)
        items.append((cam.depth(v(1.0, 6, 11.3)), tower))
    ck = ramp_(0.45, 0.55) * (1 - ramp_(0.85, 0.92))
    if ck > 0:
        items.append((cam.depth(v(8.5, 10, 12.0)), lambda: S.crane(ctx, cam, 8.5, 12.0, h=8 + 34 * ramp_(0.45, 0.85),
                                                                   jib=18.0, yaw=-0.6)))
    # ala nova (x 3..8), dois pisos, a crescer para +x
    wk = ramp_(0.30, 0.45)
    if wk > 0:
        xw = 3.0 + 5.0 * wk

        def wing():
            S.box(ctx, cam, 3.0, xw, 0, 6.2, 5.6, 9.0, CLINIC_WALL, lw=1.4)
            S.box(ctx, cam, 3.0, xw, 6.2, 6.4, 5.5, 9.1, TRIM, lw=1.2)
            for fl in range(2):
                _windows(ctx, cam, 3.0, xw, fl * 3.1 + 1.0, fl * 3.1 + 2.4, 5.6, max(1, int(4 * wk)), lit=lit)
        items.append((cam.depth(v(5.5, 3, 7.3)), wing))

    def main():
        f2 = ramp_(0.15, 0.30)
        top = 3.2 + 3.1 * f2
        S.box(ctx, cam, -3.0, 3.0, 0, top, 5.0, 9.0, CLINIC_WALL, lw=1.6)
        S.box(ctx, cam, -3.1, 3.1, top, top + 0.22, 4.9, 9.1, TRIM, lw=1.2)                      # platibanda
        S.box(ctx, cam, -3.0, 3.0, 0, 0.35, 4.98, 9.0, (0.80, 0.80, 0.80), lw=1.0)
        S.poly(ctx, cam, S.wall_rect(("z", 5.0), -0.75, 0.75, 0.0, 2.3, -0.008), (0.30, 0.34, 0.40), LINE, 1.0)
        dx = 0.72 * door_open                                                                     # porta automática
        for sg in (-1, 1):
            a0, a1 = sorted((sg * (0.0 + dx), sg * (0.75 + dx)))
            a0, a1 = max(-1.45, a0), min(1.45, a1)
            S.poly(ctx, cam, S.wall_rect(("z", 5.0), a0, a1, 0.0, 2.3, -0.014), (0.52, 0.68, 0.78), LINE, 1.4)
        S.box(ctx, cam, -1.2, 1.2, 2.45, 2.6, 4.4, 5.0, TRIM, lw=1.2)                           # pala
        if name:
            S.text3(ctx, cam, name, v(0, 2.52, 4.395), v(1, 0, 0), v(0, -1, 0), 0.11, (0.96, 0.96, 0.94))
            red_cross(ctx, cam, v(0, 2.95, 4.97), v(1, 0, 0), v(0, 1, 0), 0.22, glow=night)
        else:
            red_cross(ctx, cam, v(0, 2.95, 4.97), v(1, 0, 0), v(0, 1, 0), 0.22, glow=night)
        for x0 in (-2.6, 1.3):
            S.poly(ctx, cam, S.wall_rect(("z", 5.0), x0, x0 + 1.3, 1.0, 2.2, -0.01),
                   S.mix((0.62, 0.78, 0.88), (1.0, 0.86, 0.56), lit), LINE, 1.2)
        if f2 > 0.6:
            _windows(ctx, cam, -3.0, 3.0, 4.2, 5.5, 5.0, 3, lit=lit)
        S.box(ctx, cam, -1.4, 1.4, 0, 0.12, 3.9, 5.0, (0.86, 0.86, 0.84), lw=1.0)              # entrada
    items.append((cam.depth(v(0, 2, 7.0)), main))
    for _, fn in sorted(items, key=lambda it: -it[0]):
        fn()


def clinic_site(ctx, cam, k=1.0, g=0.0, night=0.0, extra=(), name=None, door_open=0.0, morning=False):
    """O terreno da colina já sem lama nem ervas: relva, caminho, parque com 3 lugares e a clínica."""
    pave = S.mix((0.20, 0.20, 0.24), (0.78, 0.78, 0.76), k)

    def ground_bits():
        S.poly(ctx, cam, [v(-1.4, 0.004, -1.0), v(1.4, 0.004, -1.0), v(1.4, 0.004, 3.9), v(-1.4, 0.004, 3.9)],
               pave, LINE, 1.0)
        S.poly(ctx, cam, [v(-8.0, 0.004, 0.0), v(-2.2, 0.004, 0.0), v(-2.2, 0.004, 3.6), v(-8.0, 0.004, 3.6)],
               S.mix((0.14, 0.14, 0.16), (0.42, 0.42, 0.44), k), LINE, 1.0)
        for xx in (-7.4, -5.6, -3.8):
            S.seg(ctx, cam, v(xx, 0.006, 0.4), v(xx, 0.006, 3.2), (0.92, 0.92, 0.90), 2)
    hill_land(ctx, cam, k=k, extra=[(1e9, ground_bits), (cam.depth(v(0, 2, 7)) - 0.01,
                                                         lambda: hill_clinic(ctx, cam, g, night, name,
                                                                             door_open))] + list(extra),
              sign=False, weeds_on=False, mud_on=False, morning=morning)


def new_waiting_room(ctx, cam, minutes=0.0, hour=10.0):
    """Sala de espera da clínica nova: branca, chão verde-água, poucas cadeiras novas, planta, relógio grande."""
    wall, floor = (0.95, 0.96, 0.95), (0.70, 0.84, 0.80)
    S.room(ctx, cam, -3.0, 3.0, -2.0, 3.0, 2.8, wall, floor, ceil=(0.98, 0.98, 0.97))
    S.tiles(ctx, cam, -3, 3, -2, 3, step=0.6, a=0.08)
    S.poly(ctx, cam, S.wall_rect(("z", 3.0), -3.0, 3.0, 0.9, 0.98, 0.004), TRIM, LINE, 1.0)
    clock_face(ctx, cam, v(0.0, 2.05, 2.985), v(0, 0, -1), v(0, 1, 0), 0.34, hour + minutes / 60.0)
    red_cross(ctx, cam, v(-1.9, 2.0, 2.985), v(-1, 0, 0), v(0, 1, 0), 0.14)
    S.door(ctx, cam, ("z", 3.0), 1.4, 2.4, h=2.1, col=(0.86, 0.90, 0.92), window=(0.80, 0.88, 0.92))
    S.box(ctx, cam, -2.9, -2.5, 0, 0.40, 2.5, 2.9, (0.90, 0.90, 0.88), lw=1.2)              # vaso + planta
    for a in np.linspace(0, 2 * PI, 9)[:-1]:
        tip = v(-2.7 + 0.40 * math.cos(a), 1.1 + 0.15 * math.sin(a * 2), 2.7 + 0.40 * math.sin(a))
        S.seg(ctx, cam, v(-2.7, 0.40, 2.7), tip, LINE, 7)
        S.seg(ctx, cam, v(-2.7, 0.40, 2.7), tip, (0.30, 0.62, 0.34), 5)


def grad_stage(ctx, cam):
    """Relvado da cerimónia: palco com toldo e grinalda azul, céu limpo, edifício da universidade ao fundo."""
    S.vgrad(ctx, cam.W, cam.H, [(0, (0.50, 0.70, 0.95)), (0.7, (0.82, 0.90, 0.98)), (1, (0.90, 0.94, 0.96))])
    S.poly(ctx, cam, [v(-80, 0, -30), v(80, 0, -30), v(80, 0, 80), v(-80, 0, 80)], GRASS, None, 0)
    S.box(ctx, cam, -22, 22, 0, 9, 34, 44, BRICK, lw=1.4)
    for fl in range(2):
        _windows(ctx, cam, -21, 21, 1.5 + fl * 3.6, 3.6 + fl * 3.6, 34, 14)
    S.box(ctx, cam, -6, 6, 0, 1.0, 18, 22, (0.92, 0.90, 0.86), lw=1.4)                       # palco
    S.box(ctx, cam, -6.2, 6.2, 4.4, 4.7, 17.6, 22.2, (0.20, 0.36, 0.70), lw=1.2)               # toldo
    for xx in (-6.0, 6.0):
        S.box(ctx, cam, xx - 0.1, xx + 0.1, 1.0, 4.4, 17.8, 18.0, (0.92, 0.92, 0.90), lw=1.0)
    S.box(ctx, cam, -0.5, 0.5, 1.0, 2.2, 18.4, 18.9, (0.42, 0.30, 0.20), lw=1.2)               # púlpito


def flying_cap(ctx, cam, p, ang, s_=0.30):
    """Barrete a voar: quadrado preto a rodar com borla dourada."""
    p = np.asarray(p, float)
    a1 = v(math.cos(ang), math.sin(ang * 0.7) * 0.5, math.sin(ang))
    a1 = r3d.norm(a1)
    a2 = r3d.norm(np.cross(a1, v(0.2, 1, 0.1)))
    pts = [p + (a1 * sx + a2 * sz) * (s_ / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    S.poly(ctx, cam, pts, (0.10, 0.10, 0.12), LINE, 1.2)
    S.seg(ctx, cam, p, p + v(0.05, -0.16, 0.02), (0.95, 0.78, 0.25), 2.5)


def ui_panel(draw2d, uw=1600.0, uh=1000.0):
    """Conteúdo de ecrã desenhado em 2D (uw x uh unidades) mapeado nos cantos do ecrã do portátil."""
    def content(ctx, ins):
        cam = content.cam
        p0, p1, p2, p3 = [cam.px(q) for q in ins]   # base esq., base dir., topo dir., topo esq.
        ex = ((p2[0] - p3[0]) / uw, (p2[1] - p3[1]) / uw)
        ey = ((p0[0] - p3[0]) / uh, (p0[1] - p3[1]) / uh)
        det = ex[0] * ey[1] - ex[1] * ey[0]
        if abs(det) < 1e-6:
            return
        ctx.save()
        ctx.new_path()
        ctx.move_to(*p0)
        for q in (p1, p2, p3):
            ctx.line_to(*q)
        ctx.close_path()
        ctx.clip()
        ctx.transform(cairo.Matrix(ex[0], ex[1], ey[0], ey[1], p3[0], p3[1]))
        draw2d(ctx, uw, uh)
        ctx.restore()
    return content


def ui_text(ctx, txt, x, y, size, col=(0.15, 0.18, 0.25), weight=cairo.FONT_WEIGHT_NORMAL, font="Inter Display"):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    ctx.move_to(x, y)
    ctx.set_source_rgb(*col)
    ctx.show_text(txt)
    return ctx.text_extents(txt).x_advance


def ui_rrect(ctx, x, y, w, h, r, col, a=1.0):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -PI / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, PI / 2)
    ctx.arc(x + r, y + h - r, r, PI / 2, PI)
    ctx.arc(x + r, y + r, r, PI, 3 * PI / 2)
    ctx.close_path()
    ctx.set_source_rgba(*col, a)
    ctx.fill()



# ================================================================ cap. 6 · corredor dos Recursos Humanos e sala de reuniões
def corridor_hr(ctx, cam, door_ang=0.0):
    """Corredor do último piso (ao longo de +z, x -1.2..1.2); ao fundo, à direita (x = 1.2, z 5.0..6.0), a porta
    «HUMAN RESOURCES» (abre para dentro com door_ang)."""
    wall, floor = (0.92, 0.92, 0.90), (0.56, 0.58, 0.62)
    S.room(ctx, cam, -1.2, 1.2, -2.0, 8.0, 2.8, wall, floor, ceil=(0.97, 0.97, 0.96))
    S.tiles(ctx, cam, -1.2, 1.2, -2.0, 8.0, step=0.6, a=0.08)
    for zz in (0.0, 2.5, 5.0, 7.5):                                                   # luzes no teto
        S.poly(ctx, cam, [v(-0.3, 2.79, zz - 0.4), v(0.3, 2.79, zz - 0.4), v(0.3, 2.79, zz + 0.4),
                          v(-0.3, 2.79, zz + 0.4)], (1.0, 1.0, 0.96), LINE, 1.0)
    S.poly(ctx, cam, S.wall_rect(("x", -1.2), -2.0, 8.0, 0.95, 1.0, -0.004), TRIM, LINE, 0.8)
    S.poly(ctx, cam, S.wall_rect(("x", 1.2), -2.0, 8.0, 0.95, 1.0, 0.004), TRIM, LINE, 0.8)
    # vão da porta (escuro lá dentro) e a porta a abrir para dentro (dobradiça em z = 6.0)
    S.poly(ctx, cam, S.wall_rect(("x", 1.2), 5.0, 6.0, 0.0, 2.1, 0.006), (0.30, 0.34, 0.40), LINE, 1.2)
    hz = 6.0
    a = door_ang
    p0, p1 = v(1.2, 0, hz), v(1.2 + 1.0 * math.sin(a), 0, hz - 1.0 * math.cos(a))
    # a porta abre para DENTRO da sala: só se vê através do vão (recorte pelo vão; a parede tapa o resto)
    ctx.save()
    ctx.new_path()
    td.poly(ctx, cam, S.wall_rect(("x", 1.2), 5.0, 6.0, 0.0, 2.1, 0.006))
    ctx.clip()
    S.poly(ctx, cam, [p0, p1, p1 + v(0, 2.08, 0), p0 + v(0, 2.08, 0)], (0.70, 0.56, 0.40), LINE, 1.4)
    ctx.restore()
    S.poly(ctx, cam, S.wall_rect(("x", 1.2), 5.15, 5.85, 2.20, 2.42, 0.008), (0.24, 0.30, 0.40), LINE, 1.0)
    S.box(ctx, cam, -0.05, 1.20, 2.22, 2.50, 4.92, 4.96, (0.24, 0.30, 0.40), lw=1.2)            # placa saliente
    S.text3(ctx, cam, "HUMAN RESOURCES", v(0.575, 2.36, 4.915), v(1, 0, 0), v(0, -1, 0), 0.068,
            (0.96, 0.96, 0.94))


MEET_Z0, MEET_Z1 = 0.0, 5.0     # mesa comprida ao longo de z (x -0.7..0.7); janela inteira em z = 6.4


def meeting_room(ctx, cam, extra=(), k=1.0):
    """Sala de reuniões do último piso: mesa comprida, cadeiras de escritório, janela inteira com a cidade."""
    wall, floor = (0.90, 0.90, 0.88), (0.36, 0.34, 0.36)
    S.room(ctx, cam, -3.0, 3.0, -2.0, 6.4, 2.9, wall, floor, ceil=(0.96, 0.96, 0.95))

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.46, 0.64, 0.90)), (0.55, (0.72, 0.82, 0.94)), (1, (0.84, 0.88, 0.93))])
        city_view(c, cam, base=-38.0, seed=7)
    corners = [v(x, y, 6.4) for x in (-3.0, 3.0) for y in (0.15, 2.85)]
    if min(cam.depth(p_) for p_ in corners) > 0.1:      # janela atrás da câmara: não desenhar (o recorte rebentava)
        S.window(ctx, cam, ("z", 6.4), -3.0, 3.0, 0.15, 2.85, view, frame=(0.30, 0.32, 0.36), mullions=(3, 0),
                 t=0.05, sill=False)
    S.poly(ctx, cam, S.wall_rect(("x", -3.0), -2.0, 6.4, 0.0, 0.12, 0.004), (0.25, 0.25, 0.28), LINE, 1.0)
    S.poly(ctx, cam, S.wall_rect(("x", -3.0), 0.5, 2.5, 1.0, 2.1, 0.006), (0.40, 0.32, 0.24), LINE, 1.2)   # quadro
    S.poly(ctx, cam, S.wall_rect(("x", -3.0), 0.6, 2.4, 1.1, 2.0, 0.010), (0.72, 0.62, 0.48), LINE, 1.0)
    items = list(extra)

    def table():
        S.desk(ctx, cam, -0.7, 0.7, MEET_Z0, MEET_Z1, col=(0.34, 0.24, 0.18), legs=(0.06,))
    items.append((cam.depth(v(0, 0.76, (MEET_Z0 + MEET_Z1) / 2)), table))
    for _, fn in sorted(items, key=lambda it: -it[0]):
        fn()


# ================================================================ cidade vista do alto, realista (janelas da sala de reuniões)
def _haze(col, d, hz=(0.80, 0.84, 0.90), d0=220.0, d1=1400.0):
    k = min(1.0, max(0.0, (d - d0) / (d1 - d0))) ** 0.8
    return S.mix(col, hz, 0.85 * k)


_CITY_CACHE = {}


def _city_blocks(seed):
    """Quarteirões (40 x 40 m, ruas de 14 m) com 1–4 prédios cada: alturas variadas (muitos baixos, poucas torres),
    cores de fachada variadas, alguns parques. Gerado uma vez por semente."""
    if seed in _CITY_CACHE:
        return _CITY_CACHE[seed]
    rng = np.random.default_rng(seed)
    pal = [(0.78, 0.76, 0.72), (0.70, 0.72, 0.76), (0.62, 0.70, 0.80), (0.84, 0.80, 0.70), (0.56, 0.60, 0.66),
           (0.74, 0.66, 0.58), (0.50, 0.62, 0.74), (0.88, 0.88, 0.86)]
    blds, parks = [], []
    step = 54.0
    for bz in np.arange(70.0, 1100.0, step):
        for bx in np.arange(-700.0, 700.0, step):
            if rng.random() < 0.07:
                parks.append((bx, bz))
                continue
            n = int(rng.integers(1, 5))
            cells = [(0, 0), (1, 0), (0, 1), (1, 1)][:n] if n < 4 else [(0, 0), (1, 0), (0, 1), (1, 1)]
            for cx, cz in cells:
                w = 40.0 / (2 if n > 1 else 1) - rng.uniform(1.5, 4.0)
                d = 40.0 / (2 if n > 2 else 1) - rng.uniform(1.5, 4.0)
                x0 = bx + cx * 20.0 * (n > 1) + rng.uniform(0, 1.5)
                z0 = bz + cz * 20.0 * (n > 2) + rng.uniform(0, 1.5)
                h = float(np.clip(rng.lognormal(3.0, 0.55), 8.0, 150.0))
                if bz < 260:                                               # perto: mais baixos do que o nosso piso
                    h = min(h, rng.uniform(10.0, 32.0))
                elif rng.random() < 0.06:
                    h = rng.uniform(110.0, 190.0)                          # torres raras, ao longe
                col = pal[int(rng.integers(len(pal)))]
                col = tuple(min(1.0, c * rng.uniform(0.92, 1.06)) for c in col)
                setback = h > 60 and rng.random() < 0.6
                blds.append((x0, x0 + w, z0, z0 + d, h, col, setback, int(rng.integers(0, 3))))
    _CITY_CACHE[seed] = (blds, parks)
    return blds, parks


def city_view(ctx, cam, base=-38.0, seed=7):
    """Cidade densa vista de um último piso: chão com ruas e parques, centenas de prédios com volume (sombreado por
    face, janelas em grelha nos próximos, andares recuados, equipamentos no telhado), neblina com a distância e
    silhueta longínqua no horizonte. O céu é desenhado por quem chama."""
    hz = (0.80, 0.84, 0.90)
    # silhueta no horizonte (muito longe, já quase da cor da neblina)
    rng = np.random.default_rng(seed + 1)
    x = -3000.0
    while x < 3000.0:
        w = rng.uniform(20, 70)
        h = rng.uniform(15, 90)
        S.poly(ctx, cam, [v(x, base, 2400), v(x + w, base, 2400), v(x + w, base + h, 2400), v(x, base + h, 2400)],
               S.mix((0.66, 0.70, 0.78), hz, 0.55), None, 0)
        x += w + rng.uniform(0, 15)
    # chão: cinza-cidade com ruas mais escuras e parques
    S.poly(ctx, cam, [v(-3000, base, 20), v(3000, base, 20), v(3000, base, 2500), v(-3000, base, 2500)],
           _haze((0.52, 0.52, 0.54), 300), None, 0)
    blds, parks = _city_blocks(seed)
    for bx, bz in parks:
        d = cam.depth(v(bx + 20, base, bz + 20))
        if d > 0:
            S.poly(ctx, cam, [v(bx, base + 0.1, bz), v(bx + 40, base + 0.1, bz), v(bx + 40, base + 0.1, bz + 40),
                              v(bx, base + 0.1, bz + 40)], _haze((0.40, 0.56, 0.34), d), None, 0)
    items = [(cam.depth(v((b[0] + b[1]) / 2, base + b[4] / 2, (b[2] + b[3]) / 2)), b) for b in blds]
    items = [it for it in items if it[0] > 1.0]
    items.sort(key=lambda it: -it[0])
    sun = r3d.norm(v(-0.5, 0.8, -0.35))
    for d, (x0, x1, z0, z1, h, col, setback, roof) in items:
        px, py = cam.px(v((x0 + x1) / 2, base + h, (z0 + z1) / 2))
        if px < -400 or px > cam.W + 400:
            continue
        tiers = [(x0, x1, z0, z1, 0.0, h * (0.62 if setback else 1.0))]
        if setback:
            ix, iz = (x1 - x0) * 0.18, (z1 - z0) * 0.18
            tiers.append((x0 + ix, x1 - ix, z0 + iz, z1 - iz, h * 0.62, h))
        for (a0, a1, c0, c1, y0, y1) in tiers:
            fcol = _haze(col, d, hz)
            lw = 0.9 if d < 250 else 0.5
            S.box(ctx, cam, a0, a1, base + y0, base + y1, c0, c1, fcol, lw=lw, line=S.mix(LINE, hz, min(0.8, d / 900)))
            if d < 420:                                             # janelas em grelha nas faces viradas para nós
                glass = _haze(S.mix(col, (0.30, 0.40, 0.52), 0.55), d, hz)
                fl = 3.4 if d < 200 else 6.8
                yy = y0 + 1.2
                cols_n = max(2, int((a1 - a0) / (4.0 if d < 200 else 8.0)))
                while yy + 1.6 < y1:
                    if cam.pos[2] < c0:                             # face z0 (para a câmara)
                        for i in range(cols_n):
                            u0 = a0 + (a1 - a0) * (i + 0.18) / cols_n
                            u1 = a0 + (a1 - a0) * (i + 0.82) / cols_n
                            S.poly(ctx, cam, [v(u0, base + yy, c0 - 0.05), v(u1, base + yy, c0 - 0.05),
                                              v(u1, base + yy + fl * 0.5, c0 - 0.05), v(u0, base + yy + fl * 0.5, c0 - 0.05)],
                                   glass, None, 0)
                    side_x = a0 if cam.pos[0] < a0 else (a1 if cam.pos[0] > a1 else None)
                    if side_x is not None:                          # face lateral visível
                        rows_n = max(2, int((c1 - c0) / (4.0 if d < 200 else 8.0)))
                        sx = side_x - 0.05 if side_x == a0 else side_x + 0.05
                        for i in range(rows_n):
                            u0 = c0 + (c1 - c0) * (i + 0.18) / rows_n
                            u1 = c0 + (c1 - c0) * (i + 0.82) / rows_n
                            S.poly(ctx, cam, [v(sx, base + yy, u0), v(sx, base + yy, u1),
                                              v(sx, base + yy + fl * 0.5, u1), v(sx, base + yy + fl * 0.5, u0)],
                                   S.mul(glass, 0.85), None, 0)
                    yy += fl
        if d < 500 and roof:                                        # equipamentos no telhado
            tx0, tx1, tz0, tz1, _, ty = tiers[-1]
            cx, cz = (tx0 + tx1) / 2, (tz0 + tz1) / 2
            s_ = min(tx1 - tx0, tz1 - tz0) * 0.22
            S.box(ctx, cam, cx - s_, cx + s_, base + ty, base + ty + 2.5, cz - s_, cz + s_,
                  _haze((0.60, 0.60, 0.62), d), lw=0.6)
            if roof == 2 and ty > 90:                               # antena com luz
                S.seg(ctx, cam, v(cx, base + ty + 2.5, cz), v(cx, base + ty + 14, cz), _haze((0.3, 0.3, 0.32), d), 1.2)
    # neblina rasante sobre a cidade
    hx, hy = cam.px(v(0, base, 2000))
    g = cairo.LinearGradient(0, hy - 0.18 * cam.H, 0, hy + 0.10 * cam.H)
    g.add_color_stop_rgba(0.0, *hz, 0.0)
    g.add_color_stop_rgba(0.6, *hz, 0.35)
    g.add_color_stop_rgba(1.0, *hz, 0.0)
    ctx.rectangle(0, hy - 0.18 * cam.H, cam.W, 0.28 * cam.H)
    ctx.set_source(g)
    ctx.fill()
