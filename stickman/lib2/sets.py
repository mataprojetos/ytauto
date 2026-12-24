"""Cenários de interior/exterior em 3D para o estilo natural (#025 School vs Self-taught).

Ilustração plana com perspetiva real: tudo em metros (x direita, y cima, z para dentro), câmara `look(pos, alvo)`
(= `topdown.TopCam`, com recorte no plano próximo), polígonos com contorno fino, caixas sombreadas por face.
Peças: `room` (chão/paredes/teto com textura de tábuas, mosaico, betão ou alcatifa), `window` (vista 3D recortada
pelo vidro: céu em degradê + cidade/grua/lua por trás da parede), `door`, mobiliário (`desk`, `chair`,
`office_chair`, `bed`, `hosp_bed`, `laptop`, `books`, `shelf`, `lockers`, `bench`), hospital (`iv_stand`,
`monitor`, `gurney`, `skeleton`, `exam_table`), exterior (`building`, `tree`, `car`, `ambulance`, `crane`),
`letter` (carta com carimbo), luz (`light_mul` = multiplica por um mapa de luz radial, `glow` aditivo, `vignette`).
"""
import math

import cairo
import numpy as np

from . import r3d, topdown as td
from .r3d import v

LINE = (0.05, 0.05, 0.06)
LDIR = r3d.norm(v(-0.35, 1.0, -0.55))


def look(pos, tgt, fov=40.0, W=1080, Hs=1920, roll=0.0):
    pos, tgt = np.asarray(pos, float), np.asarray(tgt, float)
    d = tgt - pos
    yaw = math.atan2(d[0], d[2])
    pitch = math.degrees(math.atan2(-d[1], math.hypot(d[0], d[2])))
    return td.TopCam(pos, yaw, pitch, fov, W, Hs, roll=math.radians(roll))


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def mul(c, k):
    return tuple(min(1.0, x * k) for x in c)


def shade(col, n, amb=0.62):
    k = amb + (1 - amb) * max(0.0, float(np.dot(n, LDIR)))
    return mul(col, k)


def poly(ctx, cam, pts, col, line=LINE, lw=1.6, a=1.0):
    ctx.new_path()
    if not td.poly(ctx, cam, pts):
        return False
    ctx.set_source_rgba(*col, a)
    if line is None or lw <= 0:
        ctx.fill()
        return True
    ctx.fill_preserve()
    ctx.set_source_rgba(*line, a)
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
    return True


def seg(ctx, cam, a, b, col, lw, cap=cairo.LINE_CAP_ROUND, alpha=1.0):
    q = cam.clip([a, b, b])
    if len(q) < 2:
        return
    ctx.new_path()
    ctx.move_to(*cam.px(a))
    ctx.line_to(*cam.px(b))
    ctx.set_source_rgba(*col, alpha)
    ctx.set_line_width(lw)
    ctx.set_line_cap(cap)
    ctx.stroke()


def tube(ctx, cam, pts, col, r, line=LINE, lw_px=1.6):
    """Tubo 3D (raio r em m) por vários pontos: contorno + cor."""
    from .rig import capsule
    for pad, c in ((lw_px, line), (0, col)):
        ctx.new_path()
        for a, b in zip(pts[:-1], pts[1:]):
            if cam.depth(a) < 0.1 or cam.depth(b) < 0.1:
                continue
            capsule(ctx, cam.px(a), r * cam.scale(a) + pad, cam.px(b), r * cam.scale(b) + pad)
        ctx.set_source_rgb(*c)
        ctx.fill()


def box(ctx, cam, x0, x1, y0, y1, z0, z1, col, top=None, line=LINE, lw=1.6, faces=None, a=1.0, amb=0.62):
    b = td.Box(x0, x1, y0, y1, z0, z1, col, top=top)
    out = []
    for name, n, pts in b.visible(cam):
        if faces and name not in faces:
            continue
        c = shade(top if (name == "top" and top) else col, n, amb)
        poly(ctx, cam, pts, c, line, lw, a)
        out.append((name, pts))
    return out


def obox(ctx, cam, c, ax, ex, col, line=LINE, lw=1.6, amb=0.62):
    """Caixa orientada (centro, 3 eixos unitários, meias-medidas)."""
    c = np.asarray(c, float)
    for i in range(3):
        for sg in (-1, 1):
            n = ax[i] * sg
            fc = c + n * ex[i]
            j, k = (i + 1) % 3, (i + 2) % 3
            pts = [fc + ax[j] * ex[j] * a + ax[k] * ex[k] * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if float(np.dot(cam.pos - fc, n)) > 0:
                poly(ctx, cam, pts, shade(col, n, amb), line, lw)


def rot_y(yaw):
    f = v(math.sin(yaw), 0, math.cos(yaw))
    r = v(math.cos(yaw), 0, -math.sin(yaw))
    return r, v(0, 1, 0), f


def text3(ctx, cam, txt, o, ex, ey, h, col, font="Inter Display Black", spacing=0.04, stroke=None):
    td.plane_text(ctx, cam, txt, o, ex, ey, h, (*col, 1.0) if len(col) == 3 else col, font=font,
                  spacing=spacing, stroke=stroke)


# ---------------------------------------------------------------- luz (depois de desenhar a cena)
def light_mul(ctx, W, H, lights, amb):
    """Multiplica a imagem por um mapa de luz: ambiente + manchas radiais (x, y, raio px, cor, força, achatamento)."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(*amb)
    c.paint()
    c.set_operator(cairo.OPERATOR_ADD)
    for lt in lights:
        x, y, r, col, st = lt[:5]
        sq = lt[5] if len(lt) > 5 else 1.0
        c.save()
        c.translate(x, y)
        c.scale(1, sq)
        g = cairo.RadialGradient(0, 0, 0, 0, 0, r)
        for k in np.linspace(0, 1, 9):
            g.add_color_stop_rgba(k, *col, st * math.exp(-3.2 * k * k) * (1 - k))
        c.set_source(g)
        c.arc(0, 0, r, 0, 2 * math.pi)
        c.fill()
        c.restore()
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_MULTIPLY)
    ctx.set_source_surface(s, 0, 0)
    ctx.paint()
    ctx.restore()


def glow(ctx, x, y, r, col, a, sq=1.0):
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.translate(x, y)
    ctx.scale(1, sq)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, r)
    for k in np.linspace(0, 1, 9):
        g.add_color_stop_rgba(k, *col, a * math.exp(-3.5 * k * k) * (1 - k))
    ctx.set_source(g)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def vignette(ctx, W, H, a=0.45, col=(0, 0, 0)):
    g = cairo.RadialGradient(W / 2, H / 2, min(W, H) * 0.35, W / 2, H / 2, math.hypot(W, H) * 0.62)
    g.add_color_stop_rgba(0, *col, 0)
    g.add_color_stop_rgba(1, *col, a)
    ctx.set_source(g)
    ctx.paint()


def vgrad(ctx, W, H, stops):
    g = cairo.LinearGradient(0, 0, 0, H)
    for k, c in stops:
        g.add_color_stop_rgb(k, *c)
    ctx.set_source(g)
    ctx.paint()


# ---------------------------------------------------------------- texturas de chão/parede
def planks(ctx, cam, x0, x1, z0, z1, y=0.0, step=0.16, col=(0, 0, 0), a=0.16, lw=1.0, along="z", seed=1):
    rng = np.random.default_rng(seed)
    if along == "z":
        x = x0 + step
        while x < x1:
            seg(ctx, cam, v(x, y, z0), v(x, y, z1), col, lw, alpha=a)
            zz = z0 + rng.random() * 1.2
            while zz < z1:
                seg(ctx, cam, v(x, y, zz), v(x + step, y, zz), col, lw, alpha=a * 0.8)
                zz += 1.0 + rng.random() * 0.8
            x += step
    else:
        z = z0 + step
        while z < z1:
            seg(ctx, cam, v(x0, y, z), v(x1, y, z), col, lw, alpha=a)
            z += step


def tiles(ctx, cam, x0, x1, z0, z1, y=0.0, step=0.5, col=(0, 0, 0), a=0.14, lw=1.0):
    x = x0 + step
    while x < x1 - 1e-6:
        seg(ctx, cam, v(x, y, z0), v(x, y, z1), col, lw, alpha=a)
        x += step
    z = z0 + step
    while z < z1 - 1e-6:
        seg(ctx, cam, v(x0, y, z), v(x1, y, z), col, lw, alpha=a)
        z += step


def wall_tiles(ctx, cam, plane, u0, u1, y0, y1, step=0.25, col=(0, 0, 0), a=0.12, lw=1.0):
    """Mosaico numa parede: plane = ("z", z) ou ("x", x)."""
    ax, c = plane
    def P(u, y):
        return v(c, y, u) if ax == "x" else v(u, y, c)
    u = u0 + step
    while u < u1 - 1e-6:
        seg(ctx, cam, P(u, y0), P(u, y1), col, lw, alpha=a)
        u += step
    y = y0 + step
    while y < y1 - 1e-6:
        seg(ctx, cam, P(u0, y), P(u1, y), col, lw, alpha=a)
        y += step


# ---------------------------------------------------------------- sala
def room(ctx, cam, x0, x1, z0, z1, h, wall, floor, ceil=None, side=None, back=None, lw=1.6, skirting=None):
    """Caixa de sala vista de dentro (a parede z0 = do lado da câmara não se desenha)."""
    side = side or mul(wall, 0.86)
    back = back or wall
    ceil = ceil or mul(wall, 1.06)
    poly(ctx, cam, [v(x0, h, z0), v(x1, h, z0), v(x1, h, z1), v(x0, h, z1)], ceil, LINE, lw)
    poly(ctx, cam, [v(x0, 0, z1), v(x1, 0, z1), v(x1, h, z1), v(x0, h, z1)], back, LINE, lw)
    poly(ctx, cam, [v(x0, 0, z0), v(x0, 0, z1), v(x0, h, z1), v(x0, h, z0)], side, LINE, lw)
    poly(ctx, cam, [v(x1, 0, z1), v(x1, 0, z0), v(x1, h, z0), v(x1, h, z1)], mul(side, 0.95), LINE, lw)
    poly(ctx, cam, [v(x0, 0, z0), v(x1, 0, z0), v(x1, 0, z1), v(x0, 0, z1)], floor, LINE, lw)
    if skirting:
        sk = 0.09
        poly(ctx, cam, [v(x0, 0, z1 - 0.005), v(x1, 0, z1 - 0.005), v(x1, sk, z1 - 0.005), v(x0, sk, z1 - 0.005)],
             skirting, LINE, 1.0)
        poly(ctx, cam, [v(x0 + 0.005, 0, z0), v(x0 + 0.005, 0, z1), v(x0 + 0.005, sk, z1), v(x0 + 0.005, sk, z0)],
             mul(skirting, 0.9), LINE, 1.0)
        poly(ctx, cam, [v(x1 - 0.005, 0, z1), v(x1 - 0.005, 0, z0), v(x1 - 0.005, sk, z0), v(x1 - 0.005, sk, z1)],
             mul(skirting, 0.85), LINE, 1.0)


def wall_rect(plane, u0, u1, y0, y1, eps=0.004):
    ax, c = plane
    if ax == "z":
        z = c - eps
        return [v(u0, y0, z), v(u1, y0, z), v(u1, y1, z), v(u0, y1, z)]
    x = c + eps if c < 0 else c - eps
    return [v(x, y0, u0), v(x, y0, u1), v(x, y1, u1), v(x, y1, u0)]


def frame_rect(ctx, cam, plane, u0, u1, y0, y1, col, inner, t=0.06, lw=1.6, inset=0.004):
    poly(ctx, cam, wall_rect(plane, u0 - t, u1 + t, y0 - t, y1 + t, inset), col, LINE, lw)
    poly(ctx, cam, wall_rect(plane, u0, u1, y0, y1, inset * 2), inner, LINE, lw)


def window(ctx, cam, plane, u0, u1, y0, y1, view, frame=(0.95, 0.95, 0.94), mullions=(1, 1), lw=1.6, t=0.06,
           sill=True):
    """Janela: moldura + vista (view(ctx) desenha o exterior; fica recortada pelo vidro) + caixilhos."""
    poly(ctx, cam, wall_rect(plane, u0 - t, u1 + t, y0 - t, y1 + t), frame, LINE, lw)
    ctx.save()
    ctx.new_path()
    td.poly(ctx, cam, wall_rect(plane, u0, u1, y0, y1, 0.008))
    ctx.clip()
    view(ctx)
    ctx.restore()
    poly(ctx, cam, wall_rect(plane, u0, u1, y0, y1, 0.008), (1, 1, 1), LINE, lw, a=0.0)
    ax, c = plane
    nu, ny = mullions
    for i in range(1, nu + 1):
        u = u0 + (u1 - u0) * i / (nu + 1)
        poly(ctx, cam, wall_rect(plane, u - t * 0.35, u + t * 0.35, y0, y1, 0.010), frame, LINE, lw * 0.8)
    for i in range(1, ny + 1):
        y = y0 + (y1 - y0) * i / (ny + 1)
        poly(ctx, cam, wall_rect(plane, u0, u1, y - t * 0.35, y + t * 0.35, 0.010), frame, LINE, lw * 0.8)
    if sill and ax == "z":
        box(ctx, cam, u0 - t * 1.6, u1 + t * 1.6, y0 - t - 0.04, y0 - t, c - 0.14, c, frame, lw=lw)


def sky(ctx, W, H, stops):
    vgrad(ctx, W, H, stops)


def city(ctx, cam, z, x0, x1, seed=4, hmin=8, hmax=40, col=(0.55, 0.62, 0.72), lit=0.0, win=(1.0, 0.86, 0.55),
         wcol=None, depth=14.0, base=-2.0):
    """Linha de prédios simples (caixas com janelas) a partir de z, para vistas pela janela/fundo."""
    rng = np.random.default_rng(seed)
    x = x0
    blds = []
    while x < x1:
        w = rng.uniform(5, 12)
        h = rng.uniform(hmin, hmax)
        zz = z + rng.uniform(0, depth)
        blds.append((x, x + w, h, zz))
        x += w + rng.uniform(0.5, 3)
    blds.sort(key=lambda b: -b[3])
    for (a, b, h, zz) in blds:
        c = mix(col, (1, 1, 1), rng.uniform(-0.12, 0.15))
        box(ctx, cam, a, b, base, h, zz, zz + 10, c, lw=1.0, amb=0.75)
        # janelas na fachada da frente
        wc = wcol or mul(c, 0.75)
        rows = int((h - base) / 3.2)
        cols = max(2, int((b - a) / 2.2))
        for i in range(rows):
            for j in range(cols):
                u = a + (b - a) * (j + 0.3) / cols
                y = base + 1.5 + i * 3.2
                on = rng.random() < lit
                cc = win if on else wc
                poly(ctx, cam, [v(u, y, zz - 0.02), v(u + (b - a) / cols * 0.45, y, zz - 0.02),
                                v(u + (b - a) / cols * 0.45, y + 1.5, zz - 0.02), v(u, y + 1.5, zz - 0.02)],
                     cc, None, 0)


# ---------------------------------------------------------------- mobiliário
WOOD = (0.62, 0.44, 0.28)
WOOD_L = (0.78, 0.60, 0.40)
STEEL = (0.72, 0.75, 0.79)


def desk(ctx, cam, x0, x1, z0, z1, h=0.75, col=WOOD, top=None, legs=(0.04,), lw=1.6, panel=False, open_side="z0"):
    """panel=True: painéis laterais + painel de fundo; open_side = lado onde se senta ("z0" ou "x0"), sem painel."""
    t = 0.04
    lg = legs[0]
    if panel and open_side == "x0":
        box(ctx, cam, x0 + 0.03, x1 - 0.03, 0, h - t, z0, z0 + 0.03, mul(col, 0.9), lw=lw)
        box(ctx, cam, x0 + 0.03, x1 - 0.03, 0, h - t, z1 - 0.03, z1, mul(col, 0.9), lw=lw)
        box(ctx, cam, x1 - 0.06, x1 - 0.03, 0.30, h - t, z0 + 0.03, z1 - 0.03, mul(col, 0.8), lw=lw)
    elif panel:
        box(ctx, cam, x0, x0 + 0.03, 0, h - t, z0 + 0.03, z1 - 0.03, mul(col, 0.9), lw=lw)
        box(ctx, cam, x1 - 0.03, x1, 0, h - t, z0 + 0.03, z1 - 0.03, mul(col, 0.9), lw=lw)
        if open_side == "z1":                     # senta-se do lado z1: o painel de fundo fica do lado z0
            box(ctx, cam, x0 + 0.03, x1 - 0.03, 0.30, h - t, z0 + 0.03, z0 + 0.06, mul(col, 0.8), lw=lw)
        else:
            box(ctx, cam, x0 + 0.03, x1 - 0.03, 0.30, h - t, z1 - 0.06, z1 - 0.03, mul(col, 0.8), lw=lw)
    else:
        legs_xz = [(x0 + 0.03, z0 + 0.03), (x1 - 0.03 - lg, z0 + 0.03), (x0 + 0.03, z1 - 0.03 - lg),
                   (x1 - 0.03 - lg, z1 - 0.03 - lg)]
        legs_xz.sort(key=lambda p: -cam.depth(v(p[0], 0.3, p[1])))
        for (a, b) in legs_xz:
            box(ctx, cam, a, a + lg, 0, h - t, b, b + lg, mul(col, 0.85), lw=lw)
    box(ctx, cam, x0, x1, h - t, h, z0, z1, col, top=top or mul(col, 1.08), lw=lw)


def chair(ctx, cam, x, z, yaw, col=(0.35, 0.36, 0.40), seat=0.46, lw=1.6, back=True):
    """Cadeira simples virada para yaw (0 = +z). Só yaw múltiplo de 90°."""
    r, u, f = rot_y(yaw)
    c = v(x, seat - 0.02, z)
    parts = []
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        p = v(x, 0, z) + r * (0.19 * sx) + f * (0.19 * sz)
        parts.append((cam.depth(p), "leg", p))
    parts.append((cam.depth(c), "seat", c))
    if back:
        bc = v(x, seat + 0.25, z) - f * 0.20
        parts.append((cam.depth(bc), "back", bc))
    parts.sort(key=lambda p: -p[0])
    for d, kind, p in parts:
        if kind == "leg":
            obox(ctx, cam, p + v(0, (seat - 0.04) / 2, 0), (r, u, f), (0.018, (seat - 0.04) / 2, 0.018),
                 mul(col, 0.8), lw=lw)
        elif kind == "seat":
            obox(ctx, cam, p, (r, u, f), (0.22, 0.025, 0.22), col, lw=lw)
        else:
            obox(ctx, cam, p, (r, u, f), (0.21, 0.21, 0.02), col, lw=lw)


def office_chair(ctx, cam, x, z, yaw, col=(0.10, 0.10, 0.12), lw=1.6, back_h=0.80, parts=("base", "seat", "back")):
    """Cadeira de escritório (5 raios, coluna, assento, encosto). parts escolhe o que desenhar (o encosto pode ir
    depois de quem está sentado quando fica entre ele e a câmara)."""
    r, u, f = rot_y(yaw)
    base = v(x, 0.05, z)
    if "base" in parts:
        items = []
        for i in range(5):
            a = i / 5 * 2 * math.pi + 0.3   # a base não roda com o assento
            d = v(math.cos(a), 0, math.sin(a))
            items.append((cam.depth(base + d * 0.25), "spoke", d))
        items.sort(key=lambda p: -p[0])
        for _, _, d in items:
            seg(ctx, cam, base, base + d * 0.28, LINE, 0.05 * cam.scale(base) + 2)
            seg(ctx, cam, base, base + d * 0.28, (0.2, 0.2, 0.22), 0.05 * cam.scale(base))
        seg(ctx, cam, base, v(x, 0.42, z), LINE, 0.06 * cam.scale(base) + 2)
        seg(ctx, cam, base, v(x, 0.42, z), (0.45, 0.46, 0.5), 0.06 * cam.scale(base))
    seat = v(x, 0.47, z)
    bc = v(x, 0.47 + 0.06 + back_h / 2, z) - f * 0.24
    order = [("seat", seat), ("back", bc)]
    order.sort(key=lambda p: -cam.depth(p[1]))
    for kind, p in order:
        if kind not in parts:
            continue
        if kind == "seat":
            obox(ctx, cam, p, (r, u, f), (0.26, 0.05, 0.25), col, lw=lw)
        else:
            obox(ctx, cam, p, (r, u, f), (0.27, back_h / 2, 0.05), col, lw=lw)
    return bc


def laptop(ctx, cam, x, y, z, yaw, scr=(0.85, 0.92, 1.0), body=(0.68, 0.70, 0.74), ang=1.85, lw=1.4,
           content=None):
    """Portátil em cima de uma mesa (base em y), virado para quem está do lado -f (o ecrã fica do lado +f)."""
    r, u, f = rot_y(yaw)
    o = v(x, y, z)
    W, D = 0.34, 0.24
    obox(ctx, cam, o + v(0, 0.01, 0), (r, u, f), (W / 2, 0.01, D / 2), body, lw=lw)
    hinge = o + f * (D / 2) + v(0, 0.02, 0)
    up = u * math.sin(ang) - f * math.cos(ang) * -1
    up = r3d.norm(u * math.sin(ang) + f * math.cos(ang))
    lid = [hinge - r * W / 2, hinge + r * W / 2, hinge + r * W / 2 + up * D, hinge - r * W / 2 + up * D]
    n = r3d.norm(np.cross(r, up))
    front = float(np.dot(cam.pos - hinge, -n)) > 0 if False else float(np.dot(cam.pos - hinge, n)) < 0
    poly(ctx, cam, lid, body, LINE, lw)
    if front:
        ins = [hinge - r * (W / 2 - 0.015) + up * 0.015, hinge + r * (W / 2 - 0.015) + up * 0.015,
               hinge + r * (W / 2 - 0.015) + up * (D - 0.015), hinge - r * (W / 2 - 0.015) + up * (D - 0.015)]
        poly(ctx, cam, ins, scr, LINE, lw * 0.6)
        if content:
            content(ctx, ins)
    return lid


def books(ctx, cam, x, y, z, n=4, seed=2, w=0.22, d=0.16, lw=1.2, cols=None):
    rng = np.random.default_rng(seed)
    cols = cols or [(0.80, 0.25, 0.22), (0.20, 0.45, 0.70), (0.95, 0.75, 0.25), (0.30, 0.60, 0.40),
                    (0.55, 0.35, 0.65), (0.92, 0.92, 0.88)]
    yy = y
    for i in range(n):
        th = rng.uniform(0.03, 0.06)
        dx, dz = rng.uniform(-0.03, 0.03), rng.uniform(-0.02, 0.02)
        c = cols[int(rng.integers(len(cols)))]
        box(ctx, cam, x - w / 2 + dx, x + w / 2 + dx, yy, yy + th, z - d / 2 + dz, z + d / 2 + dz, c,
            top=(0.96, 0.95, 0.90) if False else None, lw=lw)
        yy += th
    return yy


def bed(ctx, cam, x0, x1, z0, z1, blanket=(0.45, 0.55, 0.75), frame=WOOD, lw=1.6, pillow_at="z1"):
    box(ctx, cam, x0 - 0.02, x1 + 0.02, 0, 0.95, z1, z1 + 0.05, frame, lw=lw)
    box(ctx, cam, x0, x1, 0, 0.32, z0, z1, frame, lw=lw)
    box(ctx, cam, x0 + 0.03, x1 - 0.03, 0.32, 0.50, z0 + 0.03, z1 - 0.03, (0.95, 0.95, 0.93), lw=lw)
    if pillow_at == "z1":
        box(ctx, cam, x0 + 0.10, x1 - 0.10, 0.50, 0.62, z1 - 0.50, z1 - 0.12, (0.98, 0.98, 0.97), lw=lw)
        box(ctx, cam, x0 + 0.01, x1 - 0.01, 0.30, 0.54, z0 + 0.01, z1 - 0.62, blanket, lw=lw)


def shelf(ctx, cam, x0, x1, y0, z0, z1, col=WOOD_L, lw=1.4):
    box(ctx, cam, x0, x1, y0 - 0.025, y0, z0, z1, col, lw=lw)


def poster(ctx, cam, plane, u0, u1, y0, y1, bg, draw_fn=None, lw=1.4):
    poly(ctx, cam, wall_rect(plane, u0, u1, y0, y1, 0.006), bg, LINE, lw)
    if draw_fn:
        draw_fn(ctx, u0, u1, y0, y1)


def door(ctx, cam, plane, u0, u1, h=2.05, col=(0.75, 0.62, 0.45), frame=(0.92, 0.92, 0.9), knob_u=None, lw=1.6,
         window=None):
    poly(ctx, cam, wall_rect(plane, u0 - 0.07, u1 + 0.07, 0, h + 0.07, 0.004), frame, LINE, lw)
    poly(ctx, cam, wall_rect(plane, u0, u1, 0, h, 0.008), col, LINE, lw)
    if window:
        poly(ctx, cam, wall_rect(plane, u0 + (u1 - u0) * 0.3, u1 - (u1 - u0) * 0.3, 1.25, 1.75, 0.010), window,
             LINE, lw * 0.8)
    ku = knob_u if knob_u is not None else u1 - 0.08
    ax, c = plane
    p = v(ku, 1.0, c - 0.03) if ax == "z" else v(c + (0.03 if c < 0 else -0.03), 1.0, ku)
    x, y = cam.px(p)
    rr = 0.03 * cam.scale(p)
    ctx.arc(x, y, rr + 1, 0, 2 * math.pi)
    ctx.set_source_rgb(*LINE)
    ctx.fill()
    ctx.arc(x, y, rr, 0, 2 * math.pi)
    ctx.set_source_rgb(0.85, 0.75, 0.40)
    ctx.fill()


def lockers(ctx, cam, plane, u0, n, w=0.42, h=1.85, col=(0.42, 0.55, 0.68), lw=1.4, open_i=None, d=0.45):
    ax, c = plane
    for i in range(n):
        a, b = u0 + i * w, u0 + (i + 1) * w
        if ax == "z":
            box(ctx, cam, a, b, 0.12, 0.12 + h, c - d, c, col, lw=lw)
            fz = c - d - 0.004
            if i == open_i:
                poly(ctx, cam, [v(a + 0.02, 0.14, fz), v(b - 0.02, 0.14, fz), v(b - 0.02, h + 0.10, fz),
                                v(a + 0.02, h + 0.10, fz)], (0.10, 0.11, 0.13), LINE, lw)
                continue
            for k in range(3):
                y = 0.12 + h - 0.18 - k * 0.05
                seg(ctx, cam, v(a + 0.12, y, fz), v(b - 0.12, y, fz), mul(col, 0.6), 1.6)
            seg(ctx, cam, v(b - 0.07, 1.05, fz), v(b - 0.07, 1.25, fz), (0.85, 0.85, 0.88), 3.0)
        else:
            sg = 1 if c < 0 else -1
            box(ctx, cam, c if sg > 0 else c - d, c + d if sg > 0 else c, 0.12, 0.12 + h, a, b, col, lw=lw)
            fx = c + (d + 0.004) * sg
            for k in range(3):
                y = 0.12 + h - 0.18 - k * 0.05
                seg(ctx, cam, v(fx, y, a + 0.12), v(fx, y, b - 0.12), mul(col, 0.6), 1.6)
            seg(ctx, cam, v(fx, 1.05, b - 0.07), v(fx, 1.25, b - 0.07), (0.85, 0.85, 0.88), 3.0)


def bench(ctx, cam, x0, x1, z0, z1, h=0.45, col=WOOD_L, lw=1.4):
    box(ctx, cam, x0 + 0.05, x0 + 0.10, 0, h - 0.05, z0 + 0.03, z1 - 0.03, (0.4, 0.4, 0.44), lw=lw)
    box(ctx, cam, x1 - 0.10, x1 - 0.05, 0, h - 0.05, z0 + 0.03, z1 - 0.03, (0.4, 0.4, 0.44), lw=lw)
    box(ctx, cam, x0, x1, h - 0.05, h, z0, z1, col, lw=lw)


# ---------------------------------------------------------------- hospital
def iv_stand(ctx, cam, x, z, lw=1.4, bag=(0.80, 0.92, 0.98)):
    base = v(x, 0.05, z)
    for i in range(4):
        a = i / 4 * 2 * math.pi + 0.4
        seg(ctx, cam, base, base + v(math.cos(a), 0, math.sin(a)) * 0.25, LINE, 5)
        seg(ctx, cam, base, base + v(math.cos(a), 0, math.sin(a)) * 0.25, STEEL, 3)
    top = v(x, 1.95, z)
    seg(ctx, cam, base, top, LINE, 0.025 * cam.scale(top) + 2)
    seg(ctx, cam, base, top, STEEL, 0.025 * cam.scale(top))
    seg(ctx, cam, top + v(-0.12, 0, 0), top + v(0.12, 0, 0), LINE, 4)
    seg(ctx, cam, top + v(-0.12, 0, 0), top + v(0.12, 0, 0), STEEL, 2.5)
    bc = top + v(0.10, -0.20, 0)
    r, u, f = rot_y(0)
    obox(ctx, cam, bc, (r, u, f), (0.07, 0.13, 0.025), bag, lw=lw)
    return bc + v(0, -0.13, 0)


def ecg_path(ctx, x0, y0, w, h, phase=0.0, beats=3):
    ctx.move_to(x0, y0)
    n = 120
    for i in range(n + 1):
        u = i / n
        ph = (u * beats + phase) % 1.0
        y = 0.0
        if 0.30 < ph < 0.34:
            y = -0.15
        elif 0.40 < ph < 0.43:
            y = 0.25
        elif 0.43 < ph < 0.47:
            y = -1.0
        elif 0.47 < ph < 0.51:
            y = 0.45
        elif 0.62 < ph < 0.72:
            y = -0.22 * math.sin((ph - 0.62) / 0.10 * math.pi)
        ctx.line_to(x0 + u * w, y0 + y * h)


def monitor(ctx, cam, c, yaw, lw=1.4, phase=0.0):
    r, u, f = rot_y(yaw)
    c = np.asarray(c, float)
    obox(ctx, cam, c, (r, u, f), (0.22, 0.17, 0.06), (0.30, 0.31, 0.34), lw=lw)
    fc = c - f * 0.062
    scr = [fc - r * 0.19 - u * 0.14, fc + r * 0.19 - u * 0.14, fc + r * 0.19 + u * 0.14, fc - r * 0.19 + u * 0.14]
    if float(np.dot(cam.pos - fc, -f)) <= 0:
        return
    poly(ctx, cam, scr, (0.03, 0.06, 0.06), LINE, lw)
    P = [cam.px(p) for p in scr]
    x0, y0 = P[3]
    x1, y1 = P[2]
    yb = P[0][1]
    ctx.save()
    ctx.new_path()
    for i, p in enumerate(P):
        (ctx.move_to if i == 0 else ctx.line_to)(*p)
    ctx.close_path()
    ctx.clip()
    w = x1 - x0
    hh = yb - y0
    ctx.new_path()
    ecg_path(ctx, x0 + w * 0.04, y0 + hh * 0.45, w * 0.92, hh * 0.25, phase)
    ctx.set_source_rgb(0.25, 1.0, 0.45)
    ctx.set_line_width(max(1.5, hh * 0.035))
    ctx.stroke()
    ctx.select_font_face("Inter Display Black")
    ctx.set_font_size(hh * 0.16)
    ctx.move_to(x0 + w * 0.70, y0 + hh * 0.88)
    ctx.show_text("72")
    ctx.restore()


def skeleton(ctx, cam, base, yaw=0.0, col=(0.96, 0.93, 0.84), lw=1.6, s=0.95):
    """Esqueleto de anatomia num suporte (ossos finos + crânio + costelas + bacia)."""
    r, u, f = rot_y(yaw)
    b = np.asarray(base, float)
    def P(x, y, z=0.0):
        return b + r * (x * s) + u * (y * s) + f * (z * s)
    stand_top = P(0, 1.70, -0.10)
    seg(ctx, cam, P(0, 0.02, -0.10), stand_top, LINE, 5)
    seg(ctx, cam, P(0, 0.02, -0.10), stand_top, STEEL, 3)
    for a in (0.3, 2.4, 4.5):
        seg(ctx, cam, P(0, 0.02, -0.10), P(0.25 * math.cos(a), 0.02, -0.10 + 0.25 * math.sin(a)), LINE, 5)
        seg(ctx, cam, P(0, 0.02, -0.10), P(0.25 * math.cos(a), 0.02, -0.10 + 0.25 * math.sin(a)), STEEL, 3)
    bones = []
    spine = [P(0, 0.98), P(0, 1.15, 0.01), P(0, 1.32, 0.0), P(0, 1.47, -0.01)]
    bones += [(spine, 0.016)]
    for sx in (-1, 1):
        bones.append(([P(0.17 * sx, 1.44), P(0.21 * sx, 1.18, 0.02), P(0.22 * sx, 0.95, 0.06)], 0.014))
        bones.append(([P(0.08 * sx, 0.93), P(0.10 * sx, 0.52, 0.02), P(0.10 * sx, 0.10, 0.0)], 0.017))
        bones.append(([P(0.10 * sx, 0.10, 0.0), P(0.10 * sx, 0.05, 0.10)], 0.016))
        bones.append(([P(0.0, 1.46), P(0.17 * sx, 1.44)], 0.011))
    for p, rr in bones:
        tube(ctx, cam, p, col, rr * s)
    # costelas
    for i in range(5):
        y = 1.40 - i * 0.065
        w = 0.13 - abs(i - 1.5) * 0.012
        pts = [P(w * math.sin(a), y - 0.03 * math.cos(a), 0.07 * math.cos(a)) for a in np.linspace(-2.2, 2.2, 11)]
        ctx.new_path()
        ctx.move_to(*cam.px(pts[0]))
        for p in pts[1:]:
            ctx.line_to(*cam.px(p))
        ctx.set_source_rgb(*LINE)
        ctx.set_line_width(0.022 * cam.scale(pts[5]) + 2)
        ctx.stroke_preserve()
        ctx.set_source_rgb(*col)
        ctx.set_line_width(0.022 * cam.scale(pts[5]))
        ctx.stroke()
    # bacia
    obox(ctx, cam, P(0, 0.95, 0.0), (r, u, f), (0.13 * s, 0.06 * s, 0.05 * s), col, lw=lw)
    # crânio
    hc = P(0, 1.60, 0.01)
    x, y = cam.px(hc)
    rr = 0.10 * s * cam.scale(hc)
    ctx.arc(x, y, rr + 1.6, 0, 2 * math.pi)
    ctx.set_source_rgb(*LINE)
    ctx.fill()
    ctx.arc(x, y, rr, 0, 2 * math.pi)
    ctx.set_source_rgb(*col)
    ctx.fill()
    if float(np.dot(cam.pos - hc, f)) > 0:
        for sx in (-1, 1):
            e = P(0.035 * sx, 1.61, 0.09)
            ex, ey = cam.px(e)
            ctx.arc(ex, ey, rr * 0.24, 0, 2 * math.pi)
            ctx.set_source_rgb(0.15, 0.13, 0.12)
            ctx.fill()
        m = P(0, 1.535, 0.09)
        mx, my = cam.px(m)
        ctx.rectangle(mx - rr * 0.35, my - rr * 0.08, rr * 0.7, rr * 0.16)
        ctx.set_source_rgb(0.2, 0.18, 0.16)
        ctx.fill()


def exam_table(ctx, cam, x0, x1, z0, z1, h=0.85, pad=(0.30, 0.62, 0.62), lw=1.6):
    for (a, b) in ((x0 + 0.06, z0 + 0.06), (x1 - 0.10, z0 + 0.06), (x0 + 0.06, z1 - 0.10), (x1 - 0.10, z1 - 0.10)):
        box(ctx, cam, a, a + 0.04, 0, h - 0.10, b, b + 0.04, STEEL, lw=lw)
    box(ctx, cam, x0, x1, h - 0.12, h - 0.06, z0, z1, STEEL, lw=lw)
    box(ctx, cam, x0 + 0.01, x1 - 0.01, h - 0.06, h + 0.04, z0 + 0.01, z1 - 0.01, pad, lw=lw)
    box(ctx, cam, x0 + 0.06, x1 - 0.06, h + 0.04, h + 0.045, z0 + 0.05, z1 - 0.05, (0.96, 0.97, 0.98), lw=0.8)


def hosp_bed(ctx, cam, x0, x1, z0, z1, raise_head=0.5, blanket=(0.62, 0.78, 0.90), lw=1.6, rails=True,
             parts=("frame",)):
    """Cama de hospital: cabeceira em z1 (fundo), pés em z0. Devolve a altura do colchão."""
    h = 0.62
    if "frame" in parts:
        for (a, b) in ((x0 + 0.04, z0 + 0.05), (x1 - 0.09, z0 + 0.05), (x0 + 0.04, z1 - 0.10), (x1 - 0.09, z1 - 0.10)):
            box(ctx, cam, a, a + 0.05, 0.08, h - 0.10, b, b + 0.05, STEEL, lw=lw)
        for (a, b) in ((x0 + 0.06, z0 + 0.07), (x1 - 0.07, z0 + 0.07), (x0 + 0.06, z1 - 0.08), (x1 - 0.07, z1 - 0.08)):
            p = v(a, 0.05, b)
            x, y = cam.px(p)
            rr = 0.045 * cam.scale(p)
            ctx.arc(x, y, rr + 1.4, 0, 2 * math.pi)
            ctx.set_source_rgb(*LINE)
            ctx.fill()
            ctx.arc(x, y, rr, 0, 2 * math.pi)
            ctx.set_source_rgb(0.25, 0.25, 0.28)
            ctx.fill()
        box(ctx, cam, x0, x1, h - 0.12, h - 0.04, z0, z1, (0.86, 0.88, 0.90), lw=lw)
        box(ctx, cam, x0 - 0.02, x1 + 0.02, 0.15, 1.05, z1, z1 + 0.05, (0.80, 0.84, 0.88), lw=lw)
        box(ctx, cam, x0 - 0.02, x1 + 0.02, 0.15, 0.85, z0 - 0.05, z0, (0.80, 0.84, 0.88), lw=lw)
    if "mattress" in parts:
        box(ctx, cam, x0 + 0.02, x1 - 0.02, h - 0.04, h + 0.10, z0 + 0.02, z1 - 0.70, (0.96, 0.97, 0.98), lw=lw)
        # encosto levantado
        hz = z1 - 0.70
        ang = raise_head
        top = h + 0.10 + math.sin(ang) * 0.68
        ztop = hz + math.cos(ang) * 0.68
        poly(ctx, cam, [v(x0 + 0.02, h + 0.10, hz), v(x1 - 0.02, h + 0.10, hz), v(x1 - 0.02, top, ztop),
                        v(x0 + 0.02, top, ztop)], (0.95, 0.96, 0.97), LINE, lw)
        return h + 0.10, (hz, top, ztop)
    return h


def gurney(ctx, cam, x0, x1, z0, z1, lw=1.4):
    for (a, b) in ((x0 + 0.05, z0 + 0.05), (x1 - 0.08, z0 + 0.05), (x0 + 0.05, z1 - 0.08), (x1 - 0.08, z1 - 0.08)):
        box(ctx, cam, a, a + 0.03, 0.06, 0.78, b, b + 0.03, STEEL, lw=lw)
    box(ctx, cam, x0, x1, 0.78, 0.84, z0, z1, STEEL, lw=lw)
    box(ctx, cam, x0 + 0.02, x1 - 0.02, 0.84, 0.92, z0 + 0.02, z1 - 0.02, (0.94, 0.96, 0.97), lw=lw)
    box(ctx, cam, x0 + 0.08, x1 - 0.08, 0.92, 0.99, z1 - 0.40, z1 - 0.10, (0.99, 0.99, 0.99), lw=lw)


# ---------------------------------------------------------------- exterior
def tree(ctx, cam, x, z, h=5.0, r=1.6, col=(0.32, 0.58, 0.32), trunk=(0.42, 0.30, 0.20), lw=1.6, seed=0):
    rng = np.random.default_rng(seed)
    b = v(x, 0, z)
    t = v(x, h * 0.55, z)
    seg(ctx, cam, b, t, LINE, 0.16 * cam.scale(t) + 2)
    seg(ctx, cam, b, t, trunk, 0.16 * cam.scale(t))
    blobs = [(v(x + rng.uniform(-0.6, 0.6) * r, h * 0.62 + rng.uniform(0, 0.5) * r, z + rng.uniform(-0.3, 0.3) * r),
              r * rng.uniform(0.55, 0.8)) for _ in range(6)]
    blobs.sort(key=lambda bb: -cam.depth(bb[0]))
    for pad, c in ((lw, LINE), (0, None)):
        for i, (p, rr) in enumerate(blobs):
            x2, y2 = cam.px(p)
            s = rr * cam.scale(p)
            ctx.arc(x2, y2, s + pad, 0, 2 * math.pi)
            if c is not None:
                ctx.set_source_rgb(*c)
            else:
                k = 0.88 + 0.22 * (y2 < cam.px(v(x, h, z))[1])
                ctx.set_source_rgb(*mul(col, 0.85 + 0.05 * i))
            ctx.fill()


def wheel(ctx, cam, p, r, lw=1.6):
    x, y = cam.px(p)
    s = r * cam.scale(p)
    ctx.arc(x, y, s + lw, 0, 2 * math.pi)
    ctx.set_source_rgb(*LINE)
    ctx.fill()
    ctx.arc(x, y, s, 0, 2 * math.pi)
    ctx.set_source_rgb(0.12, 0.12, 0.13)
    ctx.fill()
    ctx.arc(x, y, s * 0.5, 0, 2 * math.pi)
    ctx.set_source_rgb(0.65, 0.66, 0.70)
    ctx.fill()


def ambulance(ctx, cam, x0, z0, lw=1.6, side="x+"):
    """Ambulância alinhada com x (frente para +x), de x0 a x0+5.4, largura z0..z0+2.1."""
    x1, z1 = x0 + 5.4, z0 + 2.1
    for (a, b) in ((x0 + 1.0, z0), (x1 - 1.0, z0)):
        wheel(ctx, cam, v(a, 0.38, b - 0.02), 0.38, lw)
    box(ctx, cam, x0, x0 + 3.6, 0.35, 2.6, z0, z1, (0.97, 0.97, 0.96), lw=lw)
    box(ctx, cam, x0 + 3.6, x1, 0.35, 1.9, z0 + 0.05, z1 - 0.05, (0.97, 0.97, 0.96), lw=lw)
    poly(ctx, cam, [v(x0 + 3.9, 1.20, z0 + 0.04), v(x1 - 0.25, 1.20, z0 + 0.04), v(x1 - 0.35, 1.75, z0 + 0.04),
                    v(x0 + 3.9, 1.75, z0 + 0.04)], (0.45, 0.62, 0.78), LINE, lw)
    poly(ctx, cam, [v(x0, 0.95, z0 - 0.005), v(x1, 0.95, z0 + 0.045), v(x1, 1.12, z0 + 0.045), v(x0, 1.12, z0 - 0.005)],
         (0.86, 0.10, 0.12), None, 0)
    c = v(x0 + 1.8, 1.9, z0 - 0.01)
    for a, b in ((v(-0.12, -0.38, 0), v(0.12, 0.38, 0)), (v(-0.38, -0.12, 0), v(0.38, 0.12, 0))):
        p0, p1 = c + a, c + b
        poly(ctx, cam, [v(p0[0], p0[1], c[2]), v(p1[0], p0[1], c[2]), v(p1[0], p1[1], c[2]), v(p0[0], p1[1], c[2])],
             (0.86, 0.10, 0.12), LINE, 1.2)
    box(ctx, cam, x0 + 0.4, x0 + 1.4, 2.6, 2.75, z0 + 0.3, z1 - 0.3, (0.90, 0.15, 0.15), lw=lw)
    box(ctx, cam, x0 + 1.6, x0 + 2.6, 2.6, 2.75, z0 + 0.3, z1 - 0.3, (0.25, 0.45, 0.95), lw=lw)
    for (a, b) in ((x0 + 1.0, z1), (x1 - 1.0, z1)):
        pass


def car(ctx, cam, x0, z0, col=(0.30, 0.34, 0.42), lw=1.6, facing=+1, lights=0.0):
    """Carro ao longo de x (frente para +x se facing=+1). Comprimento 4.3, largura 1.8."""
    x1, z1 = x0 + 4.3, z0 + 1.8
    wheel(ctx, cam, v(x0 + 0.85, 0.33, z0 - 0.01), 0.33, lw)
    wheel(ctx, cam, v(x1 - 0.85, 0.33, z0 - 0.01), 0.33, lw)
    box(ctx, cam, x0, x1, 0.30, 0.95, z0, z1, col, lw=lw)
    cx0, cx1 = (x0 + 1.0, x1 - 1.4) if facing > 0 else (x0 + 1.4, x1 - 1.0)
    poly(ctx, cam, [v(cx0 - 0.3, 0.95, z0 + 0.1), v(cx1 + 0.4, 0.95, z0 + 0.1), v(cx1, 1.45, z0 + 0.2),
                    v(cx0, 1.45, z0 + 0.2)], mul(col, 0.9), LINE, lw)
    poly(ctx, cam, [v(cx0 - 0.1, 1.0, z0 + 0.12), v(cx1 + 0.25, 1.0, z0 + 0.12), v(cx1 - 0.02, 1.40, z0 + 0.19),
                    v(cx0 + 0.05, 1.40, z0 + 0.19)], (0.62, 0.74, 0.86), LINE, 1.0)


def crane(ctx, cam, x, z, h=34.0, jib=26.0, col=(0.98, 0.78, 0.10), lw=1.2, yaw=0.0, base=0.0):
    """Grua-torre em treliça (linhas) com lança e contra-lança."""
    w = 1.2
    pts = [v(x - w / 2, base, z - w / 2), v(x + w / 2, base, z - w / 2), v(x + w / 2, base, z + w / 2),
           v(x - w / 2, base, z + w / 2)]
    h = h
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for c, lww in ((LINE, lw + 2.2), (col, lw)):
        for p in pts:
            seg(ctx, cam, p, p + v(0, h, 0), c, lww + 0.6)
        y = 0.0
        while y < h:
            for i in range(2):
                a, b = pts[i], pts[(i + 1) % 4]
                seg(ctx, cam, a + v(0, y, 0), b + v(0, y + 2.0, 0), c, lww)
                seg(ctx, cam, b + v(0, y, 0), a + v(0, y + 2.0, 0), c, lww)
            y += 2.0
        top = v(x, base + h, z)
        r, u, f = rot_y(yaw)
        a0, a1 = top - r * 8.0, top + r * jib
        for dz in (-0.5, 0.5):
            seg(ctx, cam, a0 + f * dz, a1 + f * dz, c, lww + 0.6)
            seg(ctx, cam, a0 + f * dz + v(0, 1.2, 0), a1 + f * dz + v(0, 0.4, 0), c, lww)
        k = -8.0
        while k < jib:
            seg(ctx, cam, top + r * k, top + r * (k + 1.5) + v(0, 1.0, 0), c, lww)
            k += 1.5
        seg(ctx, cam, top + v(0, 5, 0), a1 + v(0, 0.4, 0), c, lww * 0.8)
        seg(ctx, cam, top + v(0, 5, 0), a0 + v(0, 1.2, 0), c, lww * 0.8)
        seg(ctx, cam, top, top + v(0, 5, 0), c, lww + 0.6)
    box(ctx, cam, x - 1.2, x + 1.2, base + h - 2.6, base + h - 0.2, z - 1.0, z + 1.0, (0.92, 0.92, 0.9), lw=1.0)
    hook = top + r * (jib * 0.6)
    seg(ctx, cam, hook, hook - v(0, h * 0.40, 0), (0.15, 0.15, 0.15), 1.2)
    box(ctx, cam, hook[0] - 1.4, hook[0] + 1.4, base + h * 0.60 - 0.6, base + h * 0.60, hook[2] - 0.3, hook[2] + 0.3,
        (0.55, 0.40, 0.30), lw=1.0)


def frame_building(ctx, cam, x0, x1, z0, z1, floors, fh=3.4, done=0.6, col=(0.70, 0.70, 0.72), lw=1.2, base=0.0):
    """Prédio em construção: lajes e pilares em esqueleto; `done` = fração com fachada."""
    nd = int(floors * done)
    for i in range(floors + 1):
        y = base + i * fh
        box(ctx, cam, x0, x1, y, y + 0.35, z0, z1, col, lw=lw, amb=0.8)
        if i < floors:
            for xx in np.linspace(x0 + 0.3, x1 - 0.6, 6):
                box(ctx, cam, xx, xx + 0.4, y + 0.35, y + fh, z0, z0 + 0.4, mul(col, 0.9), lw=lw * 0.8, amb=0.8)
        if i < nd:
            box(ctx, cam, x0, x1, y + 0.35, y + fh, z0 + 0.02, z1, (0.62, 0.78, 0.88), lw=lw, amb=0.85)


def letter(ctx, cam, c, ex, ey, word, stamp, w=0.30, h=0.40, crumple=0.0, lw=1.4):
    """Carta A4 (ex = direita do papel, ey = para baixo, centro c) com cabeçalho, linhas e carimbo `word`."""
    c, ex, ey = np.asarray(c, float), r3d.norm(ex), r3d.norm(ey)
    pts = [c - ex * w / 2 - ey * h / 2, c + ex * w / 2 - ey * h / 2, c + ex * w / 2 + ey * h / 2, c - ex * w / 2 + ey * h / 2]
    poly(ctx, cam, pts, (0.99, 0.99, 0.97), LINE, lw)
    # cabeçalho (brasão da faculdade: escudo + cruz)
    s0 = c - ey * h * 0.36 - ex * w * 0.30
    sh = [s0 - ex * 0.025 - ey * 0.025, s0 + ex * 0.025 - ey * 0.025, s0 + ex * 0.025 + ey * 0.012, s0 + ey * 0.035,
          s0 - ex * 0.025 + ey * 0.012]
    poly(ctx, cam, sh, (0.20, 0.30, 0.55), LINE, 1.0)
    for k in range(2):
        a = c - ey * h * (0.38 - k * 0.05) - ex * w * 0.18
        seg(ctx, cam, a, a + ex * w * (0.48 - 0.15 * k), (0.55, 0.55, 0.58), max(1.2, 0.010 * cam.scale(c)))
    for k in range(4):
        a = c - ey * h * (0.20 - k * 0.07) - ex * w * 0.38
        seg(ctx, cam, a, a + ex * w * (0.76 - 0.2 * (k == 3)), (0.70, 0.70, 0.72), max(1.0, 0.007 * cam.scale(c)))
    if not word:                       # carta ainda por ler (sem carimbo)
        return
    # carimbo (ao meio do papel, para a mão que segura o canto não o tapar)
    sc = c + ey * h * 0.10
    bw, bh = w * 0.90, h * 0.22
    bx = [sc - ex * bw / 2 - ey * bh / 2, sc + ex * bw / 2 - ey * bh / 2, sc + ex * bw / 2 + ey * bh / 2,
          sc - ex * bw / 2 + ey * bh / 2]
    ctx.save()
    ctx.new_path()
    td.poly(ctx, cam, bx)
    ctx.set_source_rgba(*stamp, 1)
    ctx.set_line_width(max(2.0, 0.012 * cam.scale(c)))
    ctx.stroke()
    ctx.restore()
    text3(ctx, cam, word, sc, ex, ey, min(bh * 0.55, bw / (1.18 * len(word))), stamp, spacing=0.03)
