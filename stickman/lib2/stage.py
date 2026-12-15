"""Estilo 2 (natural): cenário "palácio da mente" com escadaria infinita em perspetiva 3/4.

Mundo em px. A escadaria sobe para a direita: degrau n ocupa x em [n*RUN, (n+1)*RUN), cobertor a y = -n*RISE.
A profundidade (largura da escada) vai para cima-esquerda no ecrã (vetor D por px de profundidade), por isso
vê-se o cobertor (de cima), o espelho (face da frente do degrau, virada à esquerda) e a face lateral (perto).
Os bonecos andam a meio da largura: desenhá-los com `ctx.translate(*CHAR_OFF)` e usar `ground(x)`.

Peças: textura de mármore escuro com veios (`marble_tile`), parede do palácio com colunas, cortinas pesadas e
apliques (`wall_tile`, para parallax), luz quente do topo com raios (`top_light`), pó na luz (`dust`),
vinheta (`vignette`) e câmara (`Cam`).
"""
import math
import random

import cairo
import numpy as np

RUN, RISE = 52.0, 42.0
D = (-0.56, -0.40)          # deslocamento no ecrã por px de profundidade
WD = 330.0                  # largura da escada
ZC = 150.0                  # profundidade onde andam os bonecos
CHAR_OFF = (ZC * D[0], ZC * D[1])
SLAB = 190.0                # espessura da laje por baixo dos narizes

STONE = dict(tread=(0.20, 0.19, 0.21), riser=(0.105, 0.10, 0.115), side=(0.075, 0.07, 0.085),
             vein=(0.62, 0.56, 0.48), nose=(1.0, 0.82, 0.55))


TOP = None                  # último degrau (a seguir é um patamar plano); None = escadaria infinita


def lv(n):
    """Nível (em degraus) do cobertor n: igual a n até ao TOP, depois fica plano (patamar)."""
    return n if TOP is None else min(n, TOP)


def ground(x):
    """y do cobertor por baixo do x (referencial dos bonecos)."""
    return -lv(math.floor(x / RUN)) * RISE


def tread_center(n):
    return ((n + 0.5) * RUN, -lv(n) * RISE)


# ---------------------------------------------------------------- texturas (pré-calculadas)
def _periodic_noise(n, seed, terms=26, maxf=5):
    rng = np.random.default_rng(seed)
    u = np.linspace(0, 1, n, endpoint=False)
    U, V = np.meshgrid(u, u)
    out = np.zeros((n, n))
    for _ in range(terms):
        fx, fy = rng.integers(-maxf, maxf + 1, 2)
        if fx == 0 and fy == 0:
            continue
        amp = 1.0 / math.hypot(fx, fy)
        out += amp * np.sin(2 * np.pi * (fx * U + fy * V) + rng.uniform(0, 2 * np.pi))
    return out / np.abs(out).max(), U, V


def _surf_from_rgb(rgb, alpha=None):
    h, w = rgb.shape[:2]
    a = np.full((h, w), 255, np.uint8) if alpha is None else alpha
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    buf = np.ndarray((h, s.get_stride() // 4, 4), np.uint8, s.get_data())
    af = a.astype(np.float32) / 255.0
    buf[:, :w, 0] = (rgb[:, :, 2] * af).astype(np.uint8)
    buf[:, :w, 1] = (rgb[:, :, 1] * af).astype(np.uint8)
    buf[:, :w, 2] = (rgb[:, :, 0] * af).astype(np.uint8)
    buf[:, :w, 3] = a
    s.mark_dirty()
    return s


def marble_tile(n=512, seed=3, base=(0.20, 0.19, 0.21), vein=(0.62, 0.56, 0.48)):
    """Mármore escuro com veios finos (repetível)."""
    n1, U, V = _periodic_noise(n, seed)
    n2, _, _ = _periodic_noise(n, seed + 7, maxf=9)
    val = np.sin(2 * np.pi * (2 * U + V) + 3.2 * n1 + 1.2 * n2)
    v1 = np.exp(-(val ** 2) / 0.0035)
    val2 = np.sin(2 * np.pi * (U - 3 * V) + 4.0 * n2)
    v2 = np.exp(-(val2 ** 2) / 0.0015) * 0.45
    mott = 0.5 + 0.5 * n2
    lum = 0.85 + 0.3 * mott
    b = np.array(base)[None, None, :] * lum[:, :, None]
    vv = np.clip(v1 + v2, 0, 1)[:, :, None] * 0.55
    rgb = b * (1 - vv) + np.array(vein)[None, None, :] * vv
    rng = np.random.default_rng(seed)
    rgb += rng.normal(0, 0.008, rgb.shape[:2])[:, :, None]
    return _surf_from_rgb(np.clip(rgb * 255, 0, 255).astype(np.uint8))


def wall_tile(w=520, h=620, seed=5):
    """Uma 'baía' da parede do palácio: coluna à esquerda, cortina pesada, aplique de luz, cornija em cima.
    Repetível nas duas direções. Escura (fica ao fundo, desfocada)."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    # parede
    g = cairo.LinearGradient(0, 0, 0, h)
    g.add_color_stop_rgb(0, 0.085, 0.075, 0.085)
    g.add_color_stop_rgb(1, 0.06, 0.055, 0.065)
    c.set_source(g)
    c.paint()
    # painel almofadado atrás da cortina
    c.set_source_rgba(1, 0.9, 0.7, 0.05)
    c.set_line_width(2)
    c.rectangle(110, 110, w - 160, h - 200)
    c.stroke()
    # cortina: dobras verticais (veludo ameixa)
    cx0, cx1 = 92, w - 40
    top, bot = 70, h - 20
    nfold = 9
    for i in range(nfold):
        x0 = cx0 + (cx1 - cx0) * i / nfold
        x1 = cx0 + (cx1 - cx0) * (i + 1) / nfold
        gg = cairo.LinearGradient(x0, 0, x1, 0)
        gg.add_color_stop_rgb(0.0, 0.06, 0.03, 0.05)
        gg.add_color_stop_rgb(0.45, 0.19, 0.075, 0.12)
        gg.add_color_stop_rgb(1.0, 0.05, 0.025, 0.04)
        c.set_source(gg)
        sway = 6 * math.sin(i * 1.7)
        c.move_to(x0, top)
        c.line_to(x1, top)
        c.curve_to(x1, top + 200, x1 + sway, bot - 150, x1 + sway * 0.6, bot)
        c.line_to(x0 + sway * 0.6, bot)
        c.curve_to(x0 + sway, bot - 150, x0, top + 200, x0, top)
        c.fill()
    # sanefa (drapeado) com franja dourada
    c.move_to(cx0 - 10, top - 10)
    for i in range(5):
        xa = cx0 + (cx1 - cx0) * i / 5
        xb = cx0 + (cx1 - cx0) * (i + 1) / 5
        c.curve_to(xa + 20, top + 55, xb - 20, top + 55, xb, top - 5)
    c.line_to(cx1 + 10, top - 30)
    c.line_to(cx0 - 10, top - 30)
    c.close_path()
    c.set_source_rgb(0.24, 0.07, 0.12)
    c.fill_preserve()
    c.set_source_rgba(0.85, 0.65, 0.35, 0.35)
    c.set_line_width(2)
    c.stroke()
    # coluna (com caneluras) no x=0 (metade de cada lado para repetir)
    for ox in (0, w):
        colw = 86
        x0 = ox - colw / 2
        gg = cairo.LinearGradient(x0, 0, x0 + colw, 0)
        gg.add_color_stop_rgb(0.0, 0.07, 0.065, 0.075)
        gg.add_color_stop_rgb(0.35, 0.23, 0.215, 0.22)
        gg.add_color_stop_rgb(0.65, 0.15, 0.14, 0.15)
        gg.add_color_stop_rgb(1.0, 0.05, 0.045, 0.055)
        c.set_source(gg)
        c.rectangle(x0, 0, colw, h)
        c.fill()
        c.set_source_rgba(0, 0, 0, 0.35)
        c.set_line_width(2)
        for k in range(1, 6):
            xx = x0 + colw * k / 6
            c.move_to(xx, 0)
            c.line_to(xx, h)
        c.stroke()
        # capitel dourado
        for (yy, hh) in ((40, 26), (h - 50, 20)):
            gg = cairo.LinearGradient(0, yy, 0, yy + hh)
            gg.add_color_stop_rgb(0, 0.55, 0.42, 0.22)
            gg.add_color_stop_rgb(1, 0.22, 0.15, 0.07)
            c.set_source(gg)
            c.rectangle(x0 - 12, yy, colw + 24, hh)
            c.fill()
    # cornija
    gg = cairo.LinearGradient(0, 0, 0, 36)
    gg.add_color_stop_rgb(0, 0.16, 0.14, 0.13)
    gg.add_color_stop_rgb(1, 0.05, 0.045, 0.05)
    c.set_source(gg)
    c.rectangle(0, 0, w, 36)
    c.fill()
    c.set_source_rgba(0.85, 0.66, 0.38, 0.25)
    c.rectangle(0, 34, w, 2)
    c.fill()
    # aplique de parede (na coluna) com halo quente
    for ox in (0, w):
        for oy in (0, h):
            sx, sy = ox, (h * 0.42 + oy) % (h + 1)
            rg = cairo.RadialGradient(sx, sy, 0, sx, sy, 120)
            rg.add_color_stop_rgba(0, 1.0, 0.78, 0.45, 0.20)
            rg.add_color_stop_rgba(1, 1.0, 0.70, 0.40, 0.0)
            c.set_source(rg)
            c.arc(sx, sy, 120, 0, 2 * math.pi)
            c.fill()
            c.set_source_rgb(0.95, 0.78, 0.50)
            c.arc(sx, sy, 6, 0, 2 * math.pi)
            c.fill()
            c.set_source_rgb(0.45, 0.33, 0.18)
            c.rectangle(sx - 9, sy + 6, 18, 10)
            c.fill()
    # desfocar (fica longe)
    from lib.fx import blur_surface
    return blur_surface(s, 2.2)


# ---------------------------------------------------------------- câmara
class Cam:
    """Mundo -> ecrã: ecrã = R(roll) * (p - (cx,cy)) * zoom + (ax, ay)."""

    def __init__(self, cx, cy, zoom=1.0, roll=0.0, ax=540.0, ay=1080.0):
        self.cx, self.cy, self.zoom, self.roll, self.ax, self.ay = cx, cy, zoom, roll, ax, ay

    def apply(self, ctx):
        ctx.translate(self.ax, self.ay)
        ctx.rotate(self.roll)
        ctx.scale(self.zoom, self.zoom)
        ctx.translate(-self.cx, -self.cy)

    def to_screen(self, x, y):
        dx, dy = (x - self.cx) * self.zoom, (y - self.cy) * self.zoom
        c, s = math.cos(self.roll), math.sin(self.roll)
        return self.ax + c * dx - s * dy, self.ay + s * dx + c * dy

    def to_world(self, sx, sy):
        dx, dy = sx - self.ax, sy - self.ay
        c, s = math.cos(-self.roll), math.sin(-self.roll)
        rx, ry = c * dx - s * dy, s * dx + c * dy
        return self.cx + rx / self.zoom, self.cy + ry / self.zoom


# ---------------------------------------------------------------- escadaria
class Stairs:
    def __init__(self, seed=3):
        self.marble = marble_tile(seed=seed)
        self.marble_dark = marble_tile(seed=seed + 11, base=(0.12, 0.115, 0.13), vein=(0.42, 0.38, 0.34))

    def _pat(self, surf, ox, oy, ex, ey, scale=1.0):
        """Padrão mapeado num plano com eixos ex, ey (vetores no mundo) e origem (ox, oy)."""
        pat = cairo.SurfacePattern(surf)
        pat.set_extend(cairo.EXTEND_REPEAT)
        pat.set_filter(cairo.FILTER_GOOD)
        m = cairo.Matrix(ex[0] * scale, ex[1] * scale, ey[0] * scale, ey[1] * scale, ox, oy)
        m.invert()
        pat.set_matrix(m)
        return pat

    def draw(self, ctx, cam, light=1.0, glow_pt=None, rail=True):
        """Desenha os degraus visíveis (antes dos bonecos)."""
        x0, y0 = cam.to_world(-200, 2200)
        x1, y1 = cam.to_world(1300, -300)
        # degraus cujo perfil pode aparecer (contando com a profundidade e a laje)
        nmin = int(math.floor(min(x0 / RUN, -y0 / RISE))) - 8
        nmax = int(math.ceil(max(x1 / RUN, -y1 / RISE))) + 10
        DX, DY = D[0] * WD, D[1] * WD
        tread_pat = self._pat(self.marble, 0, 0, (1, 0), (D[0], D[1]), 0.9)
        riser_pat = self._pat(self.marble_dark, 0, 0, (0, -1), (D[0], D[1]), 0.9)
        side_pat = self._pat(self.marble_dark, 0, 0, (1, 0), (0, 1), 1.3)
        # 1) espelhos e cobertores
        for n in range(nmin, nmax):
            xa, xb = n * RUN, (n + 1) * RUN
            yt, yb = -lv(n) * RISE, -lv(n - 1) * RISE
            # espelho (face do degrau virada à esquerda)
            ctx.move_to(xa, yb)
            ctx.line_to(xa, yt)
            ctx.line_to(xa + DX, yt + DY)
            ctx.line_to(xa + DX, yb + DY)
            ctx.close_path()
            ctx.set_source(riser_pat)
            ctx.fill_preserve()
            ctx.set_source_rgba(0, 0, 0, 0.35)
            ctx.fill()
            # cobertor
            ctx.move_to(xa, yt)
            ctx.line_to(xb, yt)
            ctx.line_to(xb + DX, yt + DY)
            ctx.line_to(xa + DX, yt + DY)
            ctx.close_path()
            ctx.set_source(tread_pat)
            ctx.fill_preserve()
            # sombra suave no fundo do cobertor (encosto ao espelho seguinte) e ao longe
            g = cairo.LinearGradient(xa, yt, xb, yt)
            g.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
            g.add_color_stop_rgba(0.75, 0, 0, 0, 0.10)
            g.add_color_stop_rgba(1.0, 0, 0, 0, 0.42)
            ctx.set_source(g)
            ctx.fill_preserve()
            g = cairo.LinearGradient(xa, yt, xa + DX, yt + DY)
            g.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
            g.add_color_stop_rgba(1.0, 0, 0, 0, 0.45)
            ctx.set_source(g)
            ctx.fill()
            # nariz do degrau: fio de luz quente
            ctx.move_to(xa, yt)
            ctx.line_to(xa + DX, yt + DY)
            ctx.set_line_width(1.6)
            ctx.set_source_rgba(*STONE["nose"], 0.22 * light)
            ctx.stroke()
            ctx.move_to(xa, yt + 0.5)
            ctx.line_to(xb, yt + 0.5)
            ctx.set_line_width(2.2)
            ctx.set_source_rgba(*STONE["nose"], 0.30 * light)
            ctx.stroke()
        # 2) corrimão ao fundo (lado de lá): balaústres e corrimão dourado
        if rail:
            self._rail(ctx, nmin, nmax, light)
        # 3) face lateral (laje) por cima de tudo o que é escada
        ctx.move_to(nmin * RUN, -lv(nmin) * RISE + RISE)
        for n in range(nmin, nmax):
            ctx.line_to(n * RUN, -lv(n - 1) * RISE)
            ctx.line_to(n * RUN, -lv(n) * RISE)
        xe = nmax * RUN
        ye = -lv(nmax - 1) * RISE
        ctx.line_to(xe, ye)
        ctx.line_to(xe, ye + SLAB + RISE)
        ctx.line_to(nmin * RUN, -lv(nmin) * RISE + RISE + SLAB + RISE)
        ctx.close_path()
        ctx.set_source(side_pat)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.0, 0.0, 0.0, 0.42)
        ctx.fill()
        # friso dourado ao longo da laje
        ctx.move_to(nmin * RUN, -lv(nmin) * RISE + SLAB * 0.86 + RISE)
        ctx.line_to(xe, ye + SLAB * 0.86)
        ctx.set_line_width(3)
        ctx.set_source_rgba(0.80, 0.60, 0.32, 0.30 * light)
        ctx.stroke()
        ctx.move_to(nmin * RUN, -lv(nmin) * RISE + SLAB + RISE + RISE)
        ctx.line_to(xe, ye + SLAB + RISE)
        ctx.set_line_width(2)
        ctx.set_source_rgba(0.80, 0.60, 0.32, 0.18 * light)
        ctx.stroke()
        # arestas da frente dos degraus (contorno subtil do perfil)
        ctx.move_to(nmin * RUN, -lv(nmin - 1) * RISE)
        for n in range(nmin, nmax):
            ctx.line_to(n * RUN, -lv(n - 1) * RISE)
            ctx.line_to(n * RUN, -lv(n) * RISE)
        ctx.set_line_width(1.5)
        ctx.set_source_rgba(1.0, 0.85, 0.6, 0.16 * light)
        ctx.stroke()

    def _rail(self, ctx, nmin, nmax, light):
        DX, DY = D[0] * WD, D[1] * WD
        hgt = 118.0
        for n in range(nmin, nmax):
            for k in (0.25, 0.75):
                bx = (n + k) * RUN + DX * 0.97
                by = -lv(n) * RISE + DY * 0.97
                g = cairo.LinearGradient(bx - 6, 0, bx + 6, 0)
                g.add_color_stop_rgb(0, 0.06, 0.055, 0.06)
                g.add_color_stop_rgb(0.4, 0.26, 0.23, 0.22)
                g.add_color_stop_rgb(1, 0.06, 0.05, 0.06)
                ctx.set_source(g)
                # balaústre torneado
                ctx.move_to(bx - 4, by)
                ctx.curve_to(bx - 9, by - 30, bx - 3, by - 60, bx - 3.5, by - hgt + k * RISE * 0.0)
                ctx.line_to(bx + 3.5, by - hgt)
                ctx.curve_to(bx + 3, by - 60, bx + 9, by - 30, bx + 4, by)
                ctx.close_path()
                ctx.fill()
        # corrimão
        xa, ya = nmin * RUN + DX * 0.97, -lv(nmin) * RISE + DY * 0.97 - hgt
        xb, yb = nmax * RUN + DX * 0.97, -nmax * RISE + DY * 0.97 - hgt
        ctx.move_to(xa, ya)
        ctx.line_to(xb, yb)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(11)
        ctx.set_source_rgb(0.10, 0.08, 0.06)
        ctx.stroke_preserve()
        ctx.set_line_width(6)
        ctx.set_source_rgba(0.80, 0.60, 0.30, 0.55 * light)
        ctx.stroke()


# ---------------------------------------------------------------- fundo, luz e atmosfera
def draw_wall(ctx, tile, offx, offy, dark=0.0):
    pat = cairo.SurfacePattern(tile)
    pat.set_extend(cairo.EXTEND_REPEAT)
    pat.set_filter(cairo.FILTER_GOOD)
    m = cairo.Matrix()
    m.translate(offx, offy)
    pat.set_matrix(m)
    ctx.set_source(pat)
    ctx.paint()
    if dark > 0:
        ctx.set_source_rgba(0.02, 0.018, 0.025, dark)
        ctx.paint()


def depth_fog(ctx, W, H, a_top=0.0, a_bot=0.55):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgba(0, 0.03, 0.025, 0.035, a_top)
    g.add_color_stop_rgba(1, 0.01, 0.01, 0.015, a_bot)
    ctx.set_source(g)
    ctx.paint()


def top_light(ctx, x, y, inten, t=0.0, rays=True, r=1150, col=(1.0, 0.80, 0.50)):
    """Luz quente vinda do topo das escadas (modo ADD): halo + raios a abrir para baixo-esquerda."""
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0.0, *col, 0.55 * inten)
    g.add_color_stop_rgba(0.18, *col, 0.26 * inten)
    g.add_color_stop_rgba(0.5, *col, 0.08 * inten)
    g.add_color_stop_rgba(1.0, *col, 0.0)
    ctx.set_source(g)
    ctx.paint()
    if rays:
        rnd = random.Random(7)
        for i in range(9):
            a0 = math.radians(rnd.uniform(108, 205)) + 0.025 * math.sin(t * 0.6 + i)
            wdt = math.radians(rnd.uniform(1.5, 4.5))
            L = rnd.uniform(1300, 2300)
            k = rnd.uniform(0.35, 1.0) * (0.75 + 0.25 * math.sin(t * 0.9 + i * 2.1))
            gg = cairo.RadialGradient(x, y, 0, x, y, L)
            gg.add_color_stop_rgba(0, *col, 0.16 * inten * k)
            gg.add_color_stop_rgba(1, *col, 0.0)
            ctx.set_source(gg)
            ctx.move_to(x, y)
            ctx.line_to(x + L * math.cos(a0 - wdt), y + L * math.sin(a0 - wdt))
            ctx.line_to(x + L * math.cos(a0 + wdt), y + L * math.sin(a0 + wdt))
            ctx.close_path()
            ctx.fill()
    ctx.restore()


def dust(ctx, t, period, W, H, lx, ly, inten, n=70, seed=11):
    """Partículas de pó a flutuar na luz (periódicas em `period` para o loop)."""
    rnd = random.Random(seed)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    for i in range(n):
        x0, y0 = rnd.uniform(0, W), rnd.uniform(0, H)
        k1, k2 = rnd.randint(1, 3), rnd.randint(1, 3)
        ph = rnd.uniform(0, 2 * math.pi)
        x = (x0 + 60 * math.sin(2 * math.pi * k1 * t / period + ph) - 300 * ((t / period * k2 + ph) % 1.0)) % W
        y = (y0 + 40 * math.cos(2 * math.pi * k2 * t / period + ph) + 220 * ((t / period * k1 + ph) % 1.0)) % H
        d = math.hypot(x - lx, y - ly)
        a = inten * max(0.0, 1 - d / 1500) * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2 + ph)))
        if a < 0.02:
            continue
        r = rnd.uniform(1.0, 2.6)
        ctx.set_source_rgba(1.0, 0.85, 0.6, 0.5 * a)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()


def vignette(ctx, W, H, a=0.6):
    g = cairo.RadialGradient(W / 2, H * 0.48, H * 0.25, W / 2, H * 0.48, H * 0.78)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, a)
    ctx.set_source(g)
    ctx.paint()


# ---------------------------------------------------------------- fundos alternativos (todos repetíveis)
def library_tile(w=520, h=600, seed=8):
    """Biblioteca infinita (palácio da mente): estantes de madeira escura com livros e uma lamparina."""
    rnd = random.Random(seed)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    c.set_source_rgb(0.07, 0.05, 0.04)
    c.paint()
    shelf_h = h / 4
    cols = [(0.35, 0.10, 0.10), (0.12, 0.22, 0.30), (0.20, 0.28, 0.15), (0.40, 0.30, 0.14),
            (0.25, 0.12, 0.25), (0.45, 0.38, 0.28), (0.15, 0.15, 0.18)]
    for r in range(4):
        y1 = (r + 1) * shelf_h - 12
        x = 6
        while x < w - 6:
            bw = rnd.uniform(12, 26)
            bh = rnd.uniform(shelf_h * 0.55, shelf_h * 0.85)
            col = rnd.choice(cols)
            k = rnd.uniform(0.6, 1.0)
            lean = rnd.random() < 0.06
            c.save()
            c.translate(x, y1)
            if lean:
                c.rotate(-0.18)
            g = cairo.LinearGradient(0, 0, bw, 0)
            g.add_color_stop_rgb(0, *(v * k * 0.6 for v in col))
            g.add_color_stop_rgb(0.4, *(v * k for v in col))
            g.add_color_stop_rgb(1, *(v * k * 0.5 for v in col))
            c.set_source(g)
            c.rectangle(0, -bh, bw - 1.5, bh)
            c.fill()
            c.set_source_rgba(0.85, 0.66, 0.35, 0.35)
            c.rectangle(2, -bh + 8, bw - 5, 2)
            c.rectangle(2, -14, bw - 5, 2)
            c.fill()
            c.restore()
            x += bw + (rnd.uniform(10, 30) if rnd.random() < 0.05 else 0)
        g = cairo.LinearGradient(0, y1, 0, y1 + 14)
        g.add_color_stop_rgb(0, 0.30, 0.19, 0.11)
        g.add_color_stop_rgb(1, 0.10, 0.06, 0.04)
        c.set_source(g)
        c.rectangle(0, y1, w, 14)
        c.fill()
    for ox in (0, w):
        g = cairo.LinearGradient(ox - 16, 0, ox + 16, 0)
        g.add_color_stop_rgb(0, 0.08, 0.05, 0.03)
        g.add_color_stop_rgb(0.5, 0.28, 0.18, 0.10)
        g.add_color_stop_rgb(1, 0.08, 0.05, 0.03)
        c.set_source(g)
        c.rectangle(ox - 16, 0, 32, h)
        c.fill()
    from lib.fx import blur_surface
    return blur_surface(s, 2.0)


def void_tile(w=600, h=640, seed=9):
    """Vazio infinito: escuridão azul-acinzentada com escadarias distantes a flutuar (silhuetas)."""
    rnd = random.Random(seed)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    c.set_source_rgb(0.045, 0.05, 0.065)
    c.paint()
    for _ in range(5):
        x0, y0 = rnd.uniform(0, w), rnd.uniform(0, h)
        sc = rnd.uniform(0.25, 0.55)
        n = rnd.randint(6, 12)
        dirn = rnd.choice((-1, 1))
        a = 0.10 + 0.12 * sc
        for ox in (-w, 0, w):
            for oy in (-h, 0, h):
                c.move_to(x0 + ox, y0 + oy)
                x, y = x0 + ox, y0 + oy
                for i in range(n):
                    y -= RISE * sc
                    c.line_to(x, y)
                    x += RUN * sc * dirn
                    c.line_to(x, y)
                c.line_to(x, y + 70 * sc)
                c.line_to(x0 + ox, y0 + oy + 70 * sc)
                c.close_path()
                c.set_source_rgba(0.40, 0.44, 0.55, a)
                c.fill()
    for _ in range(60):
        c.set_source_rgba(0.8, 0.85, 1.0, rnd.uniform(0.05, 0.25))
        c.arc(rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(0.6, 1.6), 0, 2 * math.pi)
        c.fill()
    from lib.fx import blur_surface
    return blur_surface(s, 1.5)


def cloud_tile(w=700, h=700, seed=12):
    """Nuvens suaves (transparentes) para o céu do entardecer."""
    rnd = random.Random(seed)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(s)
    for _ in range(7):
        cx, cy = rnd.uniform(0, w), rnd.uniform(0, h)
        for _ in range(9):
            x = cx + rnd.uniform(-130, 130)
            y = cy + rnd.uniform(-25, 25)
            r = rnd.uniform(40, 85)
            for ox in (-w, 0, w):
                for oy in (-h, 0, h):
                    g = cairo.RadialGradient(x + ox, y + oy, 0, x + ox, y + oy, r)
                    g.add_color_stop_rgba(0, 1.0, 0.80, 0.70, 0.22)
                    g.add_color_stop_rgba(0.6, 0.85, 0.55, 0.55, 0.12)
                    g.add_color_stop_rgba(1, 0.5, 0.3, 0.4, 0.0)
                    c.set_source(g)
                    c.arc(x + ox, y + oy, r, 0, 2 * math.pi)
                    c.fill()
    return s


def sky_back(ctx, W, H):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0.0, 0.10, 0.08, 0.20)
    g.add_color_stop_rgb(0.45, 0.32, 0.16, 0.28)
    g.add_color_stop_rgb(0.80, 0.62, 0.30, 0.25)
    g.add_color_stop_rgb(1.0, 0.75, 0.42, 0.25)
    ctx.set_source(g)
    ctx.paint()


# ---------------------------------------------------------------- variantes da escadaria
def wood_tile(n=512, seed=21, base=(0.20, 0.11, 0.06)):
    """Madeira escura (nogueira) com veio ao longo de x (repetível)."""
    n1, U, V = _periodic_noise(n, seed, maxf=4)
    ring = np.sin(2 * np.pi * (14 * V + 1.8 * n1))
    lum = 0.80 + 0.16 * ring + 0.10 * n1
    rgb = np.array(base)[None, None, :] * lum[:, :, None]
    rng = np.random.default_rng(seed)
    rgb *= (1 + rng.normal(0, 0.03, (n, 1)))[:, :, None]
    return _surf_from_rgb(np.clip(rgb * 255, 0, 255).astype(np.uint8))


class StairsV(Stairs):
    """Variantes: "carpet" (passadeira azul-noite com varões dourados), "floating" (degraus soltos a
    flutuar), "cream" (mármore claro com friso dourado), "cream_carpet" (mármore claro + passadeira), "wood" (nogueira com luz por baixo de cada degrau)."""

    def __init__(self, kind, seed=3):
        super().__init__(seed)
        self.kind = kind
        if kind in ("cream", "cream_carpet"):
            self.marble = marble_tile(seed=seed, base=(0.58, 0.53, 0.47), vein=(0.36, 0.30, 0.24))
            self.marble_dark = marble_tile(seed=seed + 11, base=(0.40, 0.36, 0.32), vein=(0.26, 0.21, 0.17))
        elif kind == "wood":
            self.marble = wood_tile()
            self.marble_dark = wood_tile(seed=33, base=(0.11, 0.06, 0.035))
        elif kind == "floating":
            self.marble = marble_tile(seed=seed, base=(0.22, 0.21, 0.24), vein=(0.70, 0.62, 0.50))

    def draw(self, ctx, cam, light=1.0, glow_pt=None, rail=False):
        if self.kind == "floating":
            return self._draw_floating(ctx, cam, light)
        super().draw(ctx, cam, light, glow_pt, rail=False)
        x0, y0 = cam.to_world(-200, 2200)
        x1, y1 = cam.to_world(1300, -300)
        nmin = int(math.floor(min(x0 / RUN, -y0 / RISE))) - 8
        nmax = int(math.ceil(max(x1 / RUN, -y1 / RISE))) + 10
        DX, DY = D[0], D[1]
        if self.kind in ("carpet", "cream_carpet"):
            z0, z1 = WD * 0.16, WD * 0.84
            for n in range(nmin, nmax):
                xa, xb = n * RUN, (n + 1) * RUN
                yt, yb = -lv(n) * RISE, -lv(n - 1) * RISE
                # espelho
                ctx.move_to(xa + z0 * DX, yb + z0 * DY)
                ctx.line_to(xa + z0 * DX, yt + z0 * DY)
                ctx.line_to(xa + z1 * DX, yt + z1 * DY)
                ctx.line_to(xa + z1 * DX, yb + z1 * DY)
                ctx.close_path()
                ctx.set_source_rgb(0.07, 0.09, 0.22)
                ctx.fill()
                # cobertor
                ctx.move_to(xa + z0 * DX, yt + z0 * DY)
                ctx.line_to(xb + z0 * DX, yt + z0 * DY)
                ctx.line_to(xb + z1 * DX, yt + z1 * DY)
                ctx.line_to(xa + z1 * DX, yt + z1 * DY)
                ctx.close_path()
                g = cairo.LinearGradient(xa, yt, xb, yt)
                g.add_color_stop_rgb(0, 0.11, 0.14, 0.31)
                g.add_color_stop_rgb(1, 0.07, 0.09, 0.22)
                ctx.set_source(g)
                ctx.fill()
                # bordas douradas da passadeira
                for zz in (z0 + 7, z1 - 7):
                    ctx.move_to(xa + zz * DX, yb + zz * DY)
                    ctx.line_to(xa + zz * DX, yt + zz * DY)
                    ctx.line_to(xb + zz * DX, yt + zz * DY)
                ctx.set_line_width(2.5)
                ctx.set_source_rgba(0.85, 0.65, 0.32, 0.55 * light)
                ctx.stroke()
                # varão dourado no encosto
                ctx.move_to(xb + (z0 - 6) * DX, yt + (z0 - 6) * DY - 3)
                ctx.line_to(xb + (z1 + 6) * DX, yt + (z1 + 6) * DY - 3)
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.set_line_width(5)
                ctx.set_source_rgba(0.95, 0.74, 0.38, 0.85 * light)
                ctx.stroke()
        elif self.kind == "cream":
            for n in range(nmin, nmax):
                xa = n * RUN
                yt = -lv(n) * RISE
                ctx.move_to(xa, yt + 3)
                ctx.line_to(xa + WD * DX, yt + 3 + WD * DY)
                ctx.set_line_width(3)
                ctx.set_source_rgba(0.95, 0.75, 0.40, 0.55 * light)
                ctx.stroke()
        elif self.kind == "wood":
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_ADD)
            for n in range(nmin, nmax):
                xa = n * RUN
                yt, yb = -lv(n) * RISE, -lv(n - 1) * RISE
                # tira de luz quente por baixo do nariz (no topo do espelho)
                ctx.move_to(xa, yt + 4)
                ctx.line_to(xa + WD * DX, yt + 4 + WD * DY)
                ctx.set_line_width(3)
                ctx.set_source_rgba(1.0, 0.72, 0.38, 0.65 * light)
                ctx.stroke()
                g = cairo.LinearGradient(xa, yt, xa, yb)
                g.add_color_stop_rgba(0, 1.0, 0.65, 0.30, 0.28 * light)
                g.add_color_stop_rgba(1, 1.0, 0.65, 0.30, 0.0)
                ctx.move_to(xa, yb)
                ctx.line_to(xa, yt)
                ctx.line_to(xa + WD * DX, yt + WD * DY)
                ctx.line_to(xa + WD * DX, yb + WD * DY)
                ctx.close_path()
                ctx.set_source(g)
                ctx.fill()
            ctx.restore()

    def _draw_floating(self, ctx, cam, light):
        x0, y0 = cam.to_world(-200, 2200)
        x1, y1 = cam.to_world(1300, -300)
        nmin = int(math.floor(min(x0 / RUN, -y0 / RISE))) - 8
        nmax = int(math.ceil(max(x1 / RUN, -y1 / RISE))) + 10
        DX, DY = D[0] * WD, D[1] * WD
        BH = 26.0
        gap = 6.0
        tread_pat = self._pat(self.marble, 0, 0, (1, 0), (D[0], D[1]), 0.9)
        side_pat = self._pat(self.marble_dark, 0, 0, (1, 0), (0, 1), 1.3)
        for n in range(nmax, nmin - 1, -1):
            xa, xb = n * RUN - gap * 0.5, (n + 1) * RUN - gap
            yt = -lv(n) * RISE
            # brilho quente por baixo do bloco (a flutuar)
            ctx.save()
            ctx.translate(xa + RUN * 0.5 + DX * 0.5, yt + BH + 40 + DY * 0.5)
            ctx.scale(150, 26)
            g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
            g.add_color_stop_rgba(0, 1.0, 0.70, 0.40, 0.10 * light)
            g.add_color_stop_rgba(1, 1.0, 0.70, 0.40, 0.0)
            ctx.set_source(g)
            ctx.arc(0, 0, 1, 0, 2 * math.pi)
            ctx.fill()
            ctx.restore()
            # face esquerda
            ctx.move_to(xa, yt)
            ctx.line_to(xa + DX, yt + DY)
            ctx.line_to(xa + DX, yt + DY + BH)
            ctx.line_to(xa, yt + BH)
            ctx.close_path()
            ctx.set_source(side_pat)
            ctx.fill_preserve()
            ctx.set_source_rgba(0, 0, 0, 0.55)
            ctx.fill()
            # topo
            ctx.move_to(xa, yt)
            ctx.line_to(xb, yt)
            ctx.line_to(xb + DX, yt + DY)
            ctx.line_to(xa + DX, yt + DY)
            ctx.close_path()
            ctx.set_source(tread_pat)
            ctx.fill_preserve()
            g = cairo.LinearGradient(xa, yt, xa + DX, yt + DY)
            g.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
            g.add_color_stop_rgba(1.0, 0, 0, 0, 0.45)
            ctx.set_source(g)
            ctx.fill()
            # frente (perto)
            ctx.rectangle(xa, yt, xb - xa, BH)
            ctx.set_source(side_pat)
            ctx.fill_preserve()
            ctx.set_source_rgba(0, 0, 0, 0.30)
            ctx.fill()
            # arestas de luz
            ctx.move_to(xa + DX, yt + DY)
            ctx.line_to(xa, yt)
            ctx.line_to(xb, yt)
            ctx.set_line_width(2)
            ctx.set_source_rgba(1.0, 0.82, 0.55, 0.35 * light)
            ctx.stroke()
