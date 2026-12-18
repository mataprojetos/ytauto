"""Estilo 2 (natural), cena 3D a sério para a referência das escadas (#020 v3).

Mundo em metros: x = largura (direita), y = altura (cima), z = sentido da subida (para dentro).
`Camera` em perspetiva (posição, alvo, campo de visão). Degraus = colunas maciças até ao chão
(degrau n: z em [n*D, (n+1)*D], cobertor a y = (n+1)*H). Bonecos 3D (`Figure`): esqueleto com IK de 2 ossos
em 3D (joelhos dobram SEMPRE para a frente, cotovelos para trás), desenhados como tubos projetados (cápsulas)
com contorno preto e branco liso, ordenados por profundidade; membros do lado de lá ligeiramente cinzentos.
Movimento: `walk(s, ...)` sobe s degraus (um pé por degrau, pés assentes no meio do cobertor, arco por cima do
nariz, bacia a subir, braços em oposição). Poses livres com `pose(...)`.
"""
import math
import random

import cairo
import numpy as np

H, D = 0.32, 0.40            # espelho e cobertor (m): degraus robustos como na referência


# ---------------------------------------------------------------- vetores
def v(x, y, z):
    return np.array((x, y, z), float)


def norm(a):
    n = float(np.linalg.norm(a))
    return a / n if n > 1e-9 else a


def lerp(a, b, k):
    return a + (b - a) * k


# ---------------------------------------------------------------- câmara
class Camera:
    def __init__(self, pos, target, fov_deg=34.0, W=1080, Hs=1920, shift=(0.0, 0.0)):
        self.pos = np.asarray(pos, float)
        self.f = norm(np.asarray(target, float) - self.pos)
        self.r = norm(np.cross(v(0, 1, 0), self.f))
        self.u = np.cross(self.f, self.r)
        self.W, self.H = W, Hs
        self.focal = (Hs / 2) / math.tan(math.radians(fov_deg) / 2)
        self.cx, self.cy = W / 2 + shift[0], Hs / 2 + shift[1]

    def depth(self, p):
        return float(np.dot(np.asarray(p, float) - self.pos, self.f))

    def project(self, p):
        d = np.asarray(p, float) - self.pos
        z = float(np.dot(d, self.f))
        z = max(z, 0.05)
        return (self.cx + self.focal * float(np.dot(d, self.r)) / z,
                self.cy - self.focal * float(np.dot(d, self.u)) / z, z)

    def px(self, p):
        x, y, _ = self.project(p)
        return x, y

    def scale(self, p):
        return self.focal / max(self.depth(p), 0.05)

    def facing(self, p, n):
        return float(np.dot(self.pos - np.asarray(p, float), n)) > 0


def quad(ctx, cam, pts):
    ctx.move_to(*cam.px(pts[0]))
    for p in pts[1:]:
        ctx.line_to(*cam.px(p))
    ctx.close_path()


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def _bright(c, b):
    if b <= 0:
        return c
    return tuple(min(1.0, x + (1.0 - x) * 0.5 * b + 0.08 * b) for x in c)


# ---------------------------------------------------------------- escadaria que acende
DARK = dict(tread=(0.20, 0.20, 0.215), riser=(0.13, 0.13, 0.145), side=(0.085, 0.085, 0.095),
            edge=(0.36, 0.36, 0.39), num=(0.45, 0.45, 0.48))
LIT = dict(tread=(1.0, 0.92, 0.76), riser=(0.90, 0.78, 0.58), side=(0.42, 0.33, 0.22),
           edge=(1.0, 0.96, 0.86), num=(0.45, 0.33, 0.20))


class Flight:
    """Escadaria limpa (só degraus) em colunas maciças até ao chão; acende por degrau."""

    def __init__(self, x0, x1, top, end, numbers=True):
        self.x0, self.x1, self.top, self.end, self.numbers = x0, x1, top, end, numbers

    def ytop(self, n):
        return (min(n, self.top) + 1) * H

    def draw(self, ctx, cam, lit=lambda n: 0.0, boost=lambda n: 0.0, nmin=0):
        x0, x1 = self.x0, self.x1
        zc = cam.pos[2]
        for n in range(self.end, nmin - 1, -1):
            za, zb = n * D, (n + 1) * D
            if zb < zc + 0.4:
                continue
            k, b = lit(n), boost(n)
            yt = self.ytop(n)
            yb = self.ytop(n - 1) if n > 0 else 0.0
            # face lateral direita (coluna até ao chão)
            if cam.facing(v(x1, yt, za), v(1, 0, 0)):
                quad(ctx, cam, [v(x1, 0, za), v(x1, 0, zb), v(x1, yt, zb), v(x1, yt, za)])
                ctx.set_source_rgb(*DARK["side"])
                ctx.fill()
                if k > 0.01:
                    hh = min(yt, H * 3.0)
                    pts = [v(x1, yt, za), v(x1, yt, zb), v(x1, yt - hh, zb), v(x1, yt - hh, za)]
                    quad(ctx, cam, pts)
                    a, c = cam.px(pts[0]), cam.px(pts[3])
                    g = cairo.LinearGradient(a[0], a[1], c[0], c[1])
                    col = _bright(LIT["side"], b)
                    g.add_color_stop_rgba(0, *col, 0.95 * k)
                    g.add_color_stop_rgba(0.35, *col, 0.4 * k)
                    g.add_color_stop_rgba(1, *col, 0.0)
                    ctx.set_source(g)
                    ctx.fill()
                # juntas dos blocos
                ctx.move_to(*cam.px(v(x1, 0, za)))
                ctx.line_to(*cam.px(v(x1, yt, za)))
                ctx.set_line_width(max(0.6, 0.012 * cam.scale(v(x1, yt, za))))
                ctx.set_source_rgba(0, 0, 0, 0.55)
                ctx.stroke()
                for j in range(1, int(yt / H) + 1):
                    yy = yt - j * H
                    if yy <= 0.01:
                        break
                    ctx.move_to(*cam.px(v(x1, yy, za)))
                    ctx.line_to(*cam.px(v(x1, yy, zb)))
                ctx.set_line_width(max(0.5, 0.008 * cam.scale(v(x1, yt, za))))
                ctx.set_source_rgba(0, 0, 0, 0.35)
                ctx.stroke()
            # cobertor
            if cam.pos[1] > yt:
                quad(ctx, cam, [v(x0, yt, za), v(x1, yt, za), v(x1, yt, zb), v(x0, yt, zb)])
                a, c = cam.px(v(x0, yt, za)), cam.px(v(x0, yt, zb))
                g = cairo.LinearGradient(a[0], a[1], c[0], c[1])
                g.add_color_stop_rgb(0, *_bright(_mix(DARK["tread"], LIT["tread"], k), b))
                g.add_color_stop_rgb(1, *_bright(_mix(DARK["tread"], LIT["tread"], k * 0.82), b))
                ctx.set_source(g)
                ctx.fill()
            # espelho (frente)
            if n <= self.top:
                quad(ctx, cam, [v(x0, yb, za), v(x1, yb, za), v(x1, yt, za), v(x0, yt, za)])
                a, c = cam.px(v(x0, yt, za)), cam.px(v(x0, yb, za))
                g = cairo.LinearGradient(a[0], a[1], c[0], c[1])
                g.add_color_stop_rgb(0, *_bright(_mix(DARK["riser"], LIT["riser"], k), b))
                g.add_color_stop_rgb(1, *_bright(_mix(DARK["riser"], LIT["riser"], k * 0.7), b))
                ctx.set_source(g)
                ctx.fill()
                if self.numbers and n >= 0:
                    self._number(ctx, cam, n + 1, x1 - 0.12, (yb + yt) / 2, za, k)
            # aresta do nariz
            ctx.move_to(*cam.px(v(x0, yt, za)))
            ctx.line_to(*cam.px(v(x1, yt, za)))
            ctx.line_to(*cam.px(v(x1, yt, zb)))
            ctx.set_line_width(max(0.6, 0.010 * cam.scale(v(x1, yt, za))))
            ctx.set_source_rgba(*_mix(DARK["edge"], LIT["edge"], k), 0.35 + 0.5 * k)
            ctx.stroke()

    def _number(self, ctx, cam, num, x, y, z, k):
        sx, sy = cam.px(v(x, y, z))
        sz = 0.075 * cam.scale(v(x, y, z))
        if sz < 5:
            return
        ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(sz)
        s = str(num)
        e = ctx.text_extents(s)
        ctx.move_to(sx - e.width / 2, sy + e.height / 2)
        ctx.set_source_rgba(*_mix(DARK["num"], LIT["num"], k), 0.75)
        ctx.show_text(s)


# ---------------------------------------------------------------- escada rolante
def _sp(x, k):
    x *= k
    return (x + math.log1p(math.exp(-x)) if x > 0 else math.log1p(math.exp(x))) / k


class Escalator:
    HR = 0.95                 # altura do corrimão acima dos narizes
    ZA = -2.4                 # (degraus) início da placa de entrada
    PAD = 2.6                 # (degraus) patamar depois do topo

    def __init__(self, x0, x1, top, k=2.4):
        self.x0, self.x1, self.top, self.k = x0, x1, top, k

    def level(self, q):
        return -1.0 + _sp(q + 1, self.k) - _sp(q - self.top, self.k)

    def y(self, q):
        return (self.level(q) + 1) * H

    def nose_y(self, z):
        return self.y(z / D)

    def _line(self, x, h, za, zb, step=0.12):
        pts = []
        z = za
        while z <= zb + 1e-6:
            pts.append(v(x, self.nose_y(z) + h, z))
            z += step
        return pts

    def _panel(self, ctx, cam, x, alpha):
        za, zb = self.ZA * D, (self.top + self.PAD) * D
        za = max(za, cam.pos[2] + 0.5)
        top = self._line(x, self.HR, za, zb)
        base = self._line(x, 0.0, za, zb)
        ctx.move_to(*cam.px(base[0]))
        for p in base[1:]:
            ctx.line_to(*cam.px(p))
        for p in reversed(top):
            ctx.line_to(*cam.px(p))
        ctx.close_path()
        ctx.set_source_rgba(0.035, 0.04, 0.055, alpha)
        ctx.fill()
        # rodapé dourado
        ctx.move_to(*cam.px(base[0]))
        for p in base[1:]:
            ctx.line_to(*cam.px(p))
        ctx.set_line_width(2.2)
        ctx.set_source_rgba(0.98, 0.76, 0.28, 0.85)
        ctx.stroke()
        # corrimão (tubo preto com fio de luz) + curvas nas pontas
        self._handrail(ctx, cam, x, top)

    def _handrail(self, ctx, cam, x, top):
        a, b = top[0], top[-1]
        pts = []
        for i in range(9):                         # curva de entrada (desce até ao chão à frente)
            ang = math.pi * (0.5 + 0.5 * i / 8)
            pts.append(v(x, a[1] - 0.32 + 0.32 * math.sin(ang), a[2] + 0.32 * math.cos(ang)))
        pts += top
        for i in range(9):
            ang = math.pi * (0.5 - 0.5 * i / 8)
            pts.append(v(x, b[1] - 0.32 + 0.32 * math.sin(ang), b[2] + 0.32 * math.cos(ang)))
        pts = [p for p in pts if cam.depth(p) > 0.3]
        if len(pts) < 2:
            return
        ctx.move_to(*cam.px(pts[0]))
        for p in pts[1:]:
            ctx.line_to(*cam.px(p))
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(max(3.0, 0.07 * cam.scale(top[len(top) // 3])))
        ctx.set_source_rgb(0.012, 0.012, 0.016)
        ctx.stroke_preserve()
        ctx.set_line_width(1.6)
        ctx.set_source_rgba(0.85, 0.85, 0.9, 0.35)
        ctx.stroke()

    def draw_back(self, ctx, cam, off=0.0, plate=1.0):
        x0, x1 = self.x0, self.x1
        zc = cam.pos[2]
        # placas metálicas (entrada e topo)
        for (za, zb, yy) in ((self.ZA * D, 0.0, 0.0), ((self.top + 0.5) * D, (self.top + self.PAD) * D,
                                                       (self.top + 1) * H)):
            za = max(za, zc + 0.5)
            if zb <= za:
                continue
            quad(ctx, cam, [v(x0, yy, za), v(x1, yy, za), v(x1, yy, zb), v(x0, yy, zb)])
            ctx.set_source_rgb(0.15, 0.155, 0.17)
            ctx.fill()
        self._panel(ctx, cam, x0, 0.95)
        fo = off - math.floor(off)
        qmax = self.top + 0.6
        for kk in range(int(math.ceil(qmax)) + 1, int(math.floor(self.ZA)) - 2, -1):
            q = kk + fo - 1
            if q < self.ZA + 0.3 or q > qmax:
                continue
            za, zb = q * D, (q + 1) * D
            if zb < zc + 0.4:
                continue
            yt, yp = self.y(q), self.y(q - 1)
            if cam.pos[1] > yt:
                quad(ctx, cam, [v(x0, yt, za), v(x1, yt, za), v(x1, yt, zb), v(x0, yt, zb)])
                ctx.set_source_rgb(0.20, 0.205, 0.225)
                ctx.fill()
                for i in range(1, 12):
                    x = x0 + (x1 - x0) * i / 12
                    ctx.move_to(*cam.px(v(x, yt, za + 0.02)))
                    ctx.line_to(*cam.px(v(x, yt, zb - 0.01)))
                ctx.set_line_width(max(0.5, 0.006 * cam.scale(v(x0, yt, za))))
                ctx.set_source_rgba(0.05, 0.05, 0.06, 0.8)
                ctx.stroke()
            if yt - yp > 0.004:
                quad(ctx, cam, [v(x0, yp, za), v(x1, yp, za), v(x1, yt, za), v(x0, yt, za)])
                ctx.set_source_rgb(0.085, 0.085, 0.095)
                ctx.fill()
            # rebordos amarelos (nariz e laterais)
            ctx.move_to(*cam.px(v(x0 + 0.04, yt, za + 0.01)))
            ctx.line_to(*cam.px(v(x1 - 0.04, yt, za + 0.01)))
            for x in (x0 + 0.05, x1 - 0.05):
                ctx.move_to(*cam.px(v(x, yt, za + 0.01)))
                ctx.line_to(*cam.px(v(x, yt, zb - 0.03)))
            ctx.set_line_width(max(1.0, 0.016 * cam.scale(v(x0, yt, za))))
            ctx.set_source_rgba(1.0, 0.80, 0.22, 0.9)
            ctx.stroke()
        # placa de entrada iluminada (verde) + luz no poste
        if plate > 0 and cam.depth(v(x0, 0, self.ZA * D)) > 0.5:
            za, zb = (self.ZA + 0.2) * D, -0.15 * D
            quad(ctx, cam, [v(x0 + 0.08, 0.002, za), v(x1 - 0.08, 0.002, za), v(x1 - 0.08, 0.002, zb),
                            v(x0 + 0.08, 0.002, zb)])
            ctx.set_source_rgba(0.55, 1.0, 0.75, 0.45 * plate)
            ctx.fill()
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_ADD)
            for (p, r, a) in ((v((x0 + x1) / 2, 0, (za + zb) / 2), 0.9, 0.35), (v(x0 + 0.05, 0.25, self.ZA * D), 0.35, 0.8)):
                cx, cy = cam.px(p)
                rr = r * cam.scale(p)
                g = cairo.RadialGradient(cx, cy, 0, cx, cy, rr)
                g.add_color_stop_rgba(0, 0.35, 1.0, 0.6, a * plate)
                g.add_color_stop_rgba(1, 0.35, 1.0, 0.6, 0.0)
                ctx.set_source(g)
                ctx.arc(cx, cy, rr, 0, 2 * math.pi)
                ctx.fill()
            ctx.restore()

    def draw_front(self, ctx, cam):
        x1 = self.x1
        za, zb = max(self.ZA * D, cam.pos[2] + 0.5), (self.top + self.PAD) * D
        base = self._line(x1, 0.0, za, zb)
        low = [v(p[0], max(0.0, p[1] - 0.55), p[2]) for p in base]
        ctx.move_to(*cam.px(base[0]))
        for p in base[1:]:
            ctx.line_to(*cam.px(p))
        for p in reversed(low):
            ctx.line_to(*cam.px(p))
        ctx.close_path()
        ctx.set_source_rgb(0.045, 0.045, 0.055)
        ctx.fill()
        self._panel(ctx, cam, x1, 0.25)

    def rail_point(self, z):
        return v(self.x1, self.nose_y(z) + self.HR, z)


# ---------------------------------------------------------------- chão e luz
def floor(ctx, cam, zfar=40.0, col=(0.06, 0.06, 0.072)):
    zn = cam.pos[2] + 0.6
    pts = [v(-30, 0, zn), v(30, 0, zn), v(30, 0, zfar), v(-30, 0, zfar)]
    quad(ctx, cam, pts)
    a, b = cam.px(v(0, 0, zfar)), cam.px(v(0, 0, 6.0))
    g = cairo.LinearGradient(0, a[1], 0, b[1])
    g.add_color_stop_rgba(0, *col, 0.0)
    g.add_color_stop_rgba(1, *col, 1.0)
    ctx.set_source(g)
    ctx.fill()
    ctx.set_line_width(1.0)
    ctx.set_source_rgba(1, 1, 1, 0.022)
    zfar = min(zfar, 9.0)
    for i in range(-30, 31):
        ctx.move_to(*cam.px(v(i * 1.2, 0, zn)))
        ctx.line_to(*cam.px(v(i * 1.2, 0, zfar)))
    z = math.ceil(zn / 1.2) * 1.2
    while z < zfar:
        ctx.move_to(*cam.px(v(-30, 0, z)))
        ctx.line_to(*cam.px(v(30, 0, z)))
        z += 1.2
    ctx.stroke()


def glow(ctx, cam, p, r, inten, col=(1.0, 0.80, 0.52), flat=0.45):
    if inten <= 0.01:
        return
    cx, cy = cam.px(p)
    rr = r * cam.scale(p)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    ctx.translate(cx, cy)
    ctx.scale(1.0, flat)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, rr)
    g.add_color_stop_rgba(0, *col, 0.30 * inten)
    g.add_color_stop_rgba(0.45, *col, 0.10 * inten)
    g.add_color_stop_rgba(1, *col, 0.0)
    ctx.set_source(g)
    ctx.arc(0, 0, rr, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def beam(ctx, cam, p, inten, t=0.0, col=(1.0, 0.84, 0.50), w_bot=0.75, w_top=0.35, height=9.0, seed=5):
    """Feixe de luz a cair de cima sobre o ponto p (cone vertical em 3D projetado, modo ADD)."""
    if inten <= 0.01:
        return
    top = p + v(0.5, height, 0.6)
    bx, by = cam.px(p)
    tx, ty = cam.px(top)
    wb = w_bot * cam.scale(p)
    wt = w_top * cam.scale(top)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    for (kw, a) in ((1.8, 0.10), (1.0, 0.22), (0.45, 0.22)):
        g = cairo.LinearGradient(bx - wb * kw, 0, bx + wb * kw, 0)
        g.add_color_stop_rgba(0, *col, 0.0)
        g.add_color_stop_rgba(0.5, *col, a * inten)
        g.add_color_stop_rgba(1, *col, 0.0)
        ctx.move_to(tx - wt * kw, ty)
        ctx.line_to(tx + wt * kw, ty)
        ctx.line_to(bx + wb * kw, by)
        ctx.line_to(bx - wb * kw, by)
        ctx.close_path()
        ctx.set_source(g)
        ctx.fill()
    rnd = random.Random(seed)
    for i in range(60):
        k = (rnd.random() + t * rnd.uniform(0.02, 0.06)) % 1.0
        cx, cy = tx + (bx - tx) * k, ty + (by - ty) * k
        ww = (wt + (wb - wt) * k) * 0.8
        ctx.set_source_rgba(1.0, 0.9, 0.65, 0.5 * inten * rnd.uniform(0.3, 1.0))
        ctx.arc(cx + ww * (rnd.random() * 2 - 1) + 6 * math.sin(t * 1.3 + i), cy, rnd.uniform(1.2, 3.0), 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()


# ---------------------------------------------------------------- boneco 3D
L_TH, L_SH = 0.44, 0.44          # coxa, canela
L_UA, L_FA = 0.29, 0.28          # braço, antebraço
HIP_W, SH_W = 0.085, 0.150
TORSO, NECK, HEAD_R = 0.52, 0.05, 0.120
R = dict(pel=0.088, chest=0.098, neck=0.040, ua=0.043, fa=0.040, th=0.054, sh=0.050, foot=0.045)


def ik3(a, c, l1, l2, pole):
    """Articulação do meio entre a e c (2 ossos) do lado de `pole`."""
    d = c - a
    dist = float(np.linalg.norm(d))
    dist = max(abs(l1 - l2) + 1e-3, min(l1 + l2 - 1e-4, dist))
    dn = norm(d)
    c2 = a + dn * dist
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(0.0, l1 * l1 - x * x))
    pp = pole - dn * float(np.dot(pole, dn))
    pp = norm(pp) if np.linalg.norm(pp) > 1e-6 else norm(np.cross(dn, v(1, 0, 0)))
    return a + dn * x + pp * h, c2


def basis(yaw):
    f = v(math.sin(yaw), 0, math.cos(yaw))
    r = v(math.cos(yaw), 0, -math.sin(yaw))
    return f, r


def solve(pose):
    """pose: pel (3D), yaw, lean (para a frente), roll, footL/footR (tornozelos 3D), handL/handR (3D),
    head (inclinação da cabeça, + = para baixo), head_yaw. Devolve as articulações."""
    yaw = pose["yaw"]
    f, r = basis(yaw)
    lean, roll = pose.get("lean", 0.0), pose.get("roll", 0.0)
    up = v(0, 1, 0)
    tu = norm(up * math.cos(lean) + f * math.sin(lean) + r * math.sin(roll))
    pel = np.asarray(pose["pel"], float)
    J = dict(pel=pel)
    J["hipL"], J["hipR"] = pel - r * HIP_W, pel + r * HIP_W
    chest = pel + tu * TORSO * 0.62
    nb = pel + tu * TORSO
    J["chest"], J["nb"] = chest, nb
    J["shL"], J["shR"] = nb - tu * 0.05 - r * SH_W, nb - tu * 0.05 + r * SH_W
    hy = yaw + pose.get("head_yaw", 0.0)
    hf, hr = basis(hy)
    hp = pose.get("head", 0.0)
    hu = norm(tu * math.cos(hp) + hf * math.sin(hp))
    J["ntop"] = nb + hu * NECK
    J["head"] = nb + hu * (NECK + HEAD_R * 0.95)
    for side, sg in (("L", -1), ("R", 1)):
        foot = np.asarray(pose["foot" + side], float)
        kpole = f + r * (0.12 * sg) + up * 0.1
        if pose.get("knee_t" + side) is not None:
            kpole = np.asarray(pose["knee_t" + side], float) - (J["hip" + side] + foot) / 2
        J["knee" + side], J["ank" + side] = ik3(J["hip" + side], foot, L_TH, L_SH, kpole)
        fd = pose.get("fdir" + side)
        fd = f if fd is None else np.asarray(fd, float)
        J["toe" + side] = J["ank" + side] + norm(fd) * 0.13 + v(0, -0.02, 0)
        hand = np.asarray(pose["hand" + side], float)
        epole = -f * 1.0 + r * (0.45 * sg) - up * 0.3
        J["elb" + side], J["hand" + side] = ik3(J["sh" + side], hand, L_UA, L_FA, epole)
    J["f"], J["r"], J["tu"] = f, r, tu
    return J


def hand_rel(J0, side, fwd, down, out, pose):
    """Mão relativa ao ombro no referencial do corpo (frente, baixo, para fora)."""
    f, r = basis(pose["yaw"])
    sg = -1 if side == "L" else 1
    nb = np.asarray(pose["pel"], float) + v(0, TORSO, 0)
    sh = nb - v(0, 0.05, 0) + r * (SH_W * sg)
    return sh + f * fwd + v(0, -down, 0) + r * (out * sg)


def parts(J):
    P = []
    for side in ("L", "R"):
        P.append((side, "cap", J["hip" + side], R["th"], J["knee" + side], R["th"] * 0.95))
        P.append((side, "cap", J["knee" + side], R["sh"], J["ank" + side], R["sh"] * 0.9))
        P.append((side, "cap", J["ank" + side], R["foot"], J["toe" + side], R["foot"] * 0.85))
        P.append((side, "cap", J["sh" + side], R["ua"], J["elb" + side], R["ua"] * 0.95))
        P.append((side, "cap", J["elb" + side], R["fa"], J["hand" + side], R["fa"] * 1.05))
    P.append(("C", "cap", J["pel"], R["pel"], J["nb"] - J["tu"] * 0.03, R["chest"]))
    P.append(("H", "sph", J["head"], HEAD_R))
    return P


def _capsule2d(ctx, a, ra, b, rb):
    from .rig import capsule
    capsule(ctx, a, ra, b, rb)


def draw_figure(ctx, cam, J, alpha=1.0, white=(0.975, 0.975, 0.97), far=(0.90, 0.90, 0.91),
                line=(0.02, 0.02, 0.025), lw=0.016, far_side=None):
    """Desenha o boneco: partes ordenadas da mais funda para a mais perto, contorno + branco liso."""
    dc = cam.depth(J["chest"])
    items = []
    for prt in parts(J):
        side, kind = prt[0], prt[1]
        if kind == "cap":
            a, ra, b, rb = prt[2], prt[3], prt[4], prt[5]
            d = (cam.depth(a) + cam.depth(b)) / 2
            # o tronco desenha-se "por cima" dos membros que estão atrás dele e por baixo dos da frente
            items.append((d, side, kind, a, ra, b, rb))
        else:
            items.append((cam.depth(prt[2]) - 0.5, side, kind, prt[2], prt[3]))
    items.sort(key=lambda it: -it[0])
    sc = cam.scale(J["chest"])
    w = lw * sc
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    for it in items:
        d, side = it[0], it[1]
        col = far if side == far_side else white
        ctx.new_path()
        if it[2] == "cap":
            a, ra, b, rb = it[3], it[4], it[5], it[6]
            pa, pb = cam.px(a), cam.px(b)
            sa, sb = ra * cam.scale(a), rb * cam.scale(b)
            _capsule2d(ctx, pa, sa + w, pb, sb + w)
            ctx.set_source_rgba(*line, alpha)
            ctx.fill()
            _capsule2d(ctx, pa, sa, pb, sb)
        else:
            c, r = it[3], it[4]
            pc = cam.px(c)
            sr = r * cam.scale(c)
            ctx.arc(pc[0], pc[1], sr + w, 0, 2 * math.pi)
            ctx.set_source_rgba(*line, alpha)
            ctx.fill()
            ctx.arc(pc[0], pc[1], sr, 0, 2 * math.pi)
        ctx.set_source_rgba(*col, alpha)
        ctx.fill()
    ctx.restore()


def shadow(ctx, cam, p, r=0.22, a=0.5):
    cx, cy = cam.px(p)
    rr = r * cam.scale(p)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(1.0, 0.35)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, rr)
    g.add_color_stop_rgba(0, 0, 0, 0, a)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g)
    ctx.arc(0, 0, rr, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def head_top(J):
    return J["head"] + v(0, HEAD_R, 0)


# ---------------------------------------------------------------- movimento
def tread_y(n, top):
    if n < 0:
        return 0.0
    return (min(n, top) + 1) * H


def _ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _foot(s, q, x, top, lift=0.16, ground=None, stride=1):
    """Tornozelo do pé q (0 = direito, degraus pares; 1 = esquerdo, ímpares) para s degraus subidos.
    stride=2: dois degraus de cada vez (cada pé avança 4 degraus por passada; o direito pousa em 0, 4, 8…)."""
    gy = ground or (lambda n: tread_y(n, top))
    u = s / stride
    m = q + 2 * math.floor((u - q + 0.7) / 2)
    n = m * stride
    za = (n + 0.42) * D
    ya = gy(n) + 0.07
    if u < m + 0.5:
        return v(x, ya, za), 0.0
    w = (u - (m + 0.5)) / 0.8
    zb = (n + 2 * stride + 0.42) * D
    yb = gy(n + 2 * stride) + 0.07
    wz = _ease(w)
    wy = 1 - (1 - w) ** 2.2
    y = ya + (yb - ya) * wy + lift * math.sin(math.pi * w)
    return v(x, y, za + (zb - za) * wz), w


def level_c(s, top):
    """Altura contínua da bacia (m) ao longo de s (chão antes de 0, patamar depois de top)."""
    def f(u):
        if u < -1:
            return 0.0
        if u > top:
            return (top + 1) * H
        return (u + 1) * H
    sm = 0.35
    return (f(s - sm) + 2 * f(s) + f(s + sm)) / 4


def walk(s, x, top, lean=0.12, arm=0.22, hip=0.78, bob=0.025, run=0.0, ground=None, stride=1):
    """Pose de subir escadas (s degraus), na largura x, virado para +z. run (0..1) = a correr.
    stride=2 = dois degraus de cada vez (passada larga, braços a bombar: o ritmo dos braços segue as passadas)."""
    yaw = 0.0
    xs = (x - HIP_W, x + HIP_W)
    lift = (0.16 + 0.10 * run) * (1.0 if stride == 1 else 1.5)
    fR, wR = _foot(s, 0, xs[1], top, lift=lift, ground=ground, stride=stride)
    fL, wL = _foot(s, 1, xs[0], top, lift=lift, ground=ground, stride=stride)
    s_ph = s / stride
    hip_h = hip - 0.06 * run
    py = level_c(s + 0.1, top) + hip_h + bob * (1 + 2 * run) * math.cos(2 * math.pi * (s_ph + 0.1))
    if ground is not None:
        py = (ground(math.floor(s)) * 0.5 + ground(math.floor(s + 1)) * 0.5) + hip_h
    pz = (s + 0.62) * D
    pel = v(x, py, pz)
    ph = math.pi * (s_ph + 0.7)
    c = math.cos(ph)
    pose = dict(pel=pel, yaw=yaw, lean=lean + 0.25 * run + 0.03 * math.sin(2 * math.pi * s_ph),
                roll=0.03 * c, footR=fR, footL=fL, head=-0.15 - 0.2 * run)
    f, r = basis(yaw)
    nb = pel + v(0, TORSO, 0)
    for side, sg, ph_s in (("R", 1, -c), ("L", -1, c)):
        sw = arm * (1 + 0.6 * run) * ph_s
        bend = 0.10 + 0.20 * run
        sh = nb - v(0, 0.05, 0) + r * SH_W * sg
        hand = sh + f * (0.06 + sw + bend) + v(0, -(0.50 - 0.22 * run - 0.1 * abs(sw)), 0) + r * (0.07 * sg)
        pose["hand" + side] = hand
    return pose


def blend(a, b, k):
    if k <= 0:
        return dict(a)
    if k >= 1:
        return dict(b)
    out = dict(a)
    for key in b:
        if key in a and not isinstance(a[key], str):
            av, bv = a[key], b[key]
            if av is None or bv is None:
                out[key] = bv if k > 0.5 else av
            else:
                out[key] = lerp(np.asarray(av, float), np.asarray(bv, float), k) if not np.isscalar(av) \
                    else av + (bv - av) * k
        else:
            out[key] = b[key]
    return out


def crawl(s, x, top, ground=None):
    """De gatas escada acima (s = degraus): joelhos dobrados apoiados no degrau, canelas deitadas para trás,
    tronco inclinado ao longo da escada, mãos ~2 degraus à frente; mão de um lado avança com o joelho do outro."""
    gy = ground or (lambda n: tread_y(n, top))
    lean = 0.95
    pz = (s + 0.35) * D
    py = level_c(s, top) + 0.47 + 0.02 * math.sin(2 * math.pi * s)
    pel = v(x, py, pz)
    pose = dict(pel=pel, yaw=0.0, lean=lean, roll=0.04 * math.sin(math.pi * s), head=-0.65)
    for side, sg, q in (("L", -1, 0), ("R", 1, 1)):
        h, _ = _foot(s + 1.6, q, x + 0.16 * sg, top, lift=0.10, ground=ground)
        pose["hand" + side] = h + v(0, -0.03, 0)
        k, w = _foot(s - 0.2, 1 - q, x + 0.09 * sg, top, lift=0.06, ground=ground)
        # tornozelo atrás do joelho (canela deitada no degrau): o joelho fica no ponto k
        pose["foot" + side] = k + v(0, 0.05, -0.40)
        pose["knee_t" + side] = k
        pose["fdir" + side] = v(0, -0.2, -1)
    return pose


def blood(ctx, cam, p, r=0.035, a=1.0, col=(0.72, 0.02, 0.04)):
    """Mancha de sangue (cartoon) no ponto 3D p."""
    if a <= 0.01:
        return
    cx, cy = cam.px(p)
    rr = r * cam.scale(p)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(1.0, 0.8)
    ctx.arc(0, 0, rr, 0, 2 * math.pi)
    ctx.set_source_rgba(*col, a)
    ctx.fill()
    ctx.arc(-rr * 0.3, -rr * 0.3, rr * 0.35, 0, 2 * math.pi)
    ctx.set_source_rgba(1, 0.5, 0.5, 0.35 * a)
    ctx.fill()
    ctx.restore()
