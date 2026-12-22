"""Vendas vermelhas e bonecos com venda (#026 blindfold), com os bonecos 3D do `r3d`.

- `head_frame(J)`: centro, cima e frente da cabeça (a frente vem de `J["hf"]` ou do rumo do tronco).
- `Band`: estado de uma venda num boneco: `on` (0 = nos olhos .. 1 = fora da cabeça, levantada pela frente),
  `tails` (fase do baloiço das pontas), `wind` (vento lateral) e `vel` (velocidade da cabeça: as pontas ficam para trás).
- `draw_person(ctx, cam, J, body, far, line, band=None, t=0, lw=0.016)`: desenha o boneco (como `r3d.draw_figure`)
  com a venda no sítio certo da ordem de profundidade: metade de trás da fita e pontas atrás da cabeça ANTES do corpo,
  metade da frente e nó logo a seguir à cabeça (os braços que estão mais perto da câmara ficam por cima).
- `FreeBand`: venda solta a voar (balística, a rodar, a ondular) que cai e fica deitada no chão;
  `draw_free(ctx, cam, fb, t)`.
- `ribbon(ctx, pts, w, col, line, lw)`: fita grossa com contorno (pontas cortadas em V).
"""
import math

import cairo
import numpy as np

from . import r3d
from .r3d import v, norm

RED = (0.90, 0.11, 0.15)
RED_D = (0.62, 0.05, 0.08)
RED_L = (1.0, 0.36, 0.38)
LINE = (0.03, 0.03, 0.04)


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def head_frame(J):
    c = np.asarray(J["head"], float)
    hu = norm(c - np.asarray(J["ntop"], float))
    hf = J.get("hf")
    if hf is None:
        hf = J["f"]
    hf = norm(hf - hu * float(np.dot(hf, hu)))
    hr = np.cross(hu, hf)
    return c, hu, hf, hr


class Band:
    def __init__(self, on=0.0, wind=0.0, phase=0.0, vel=None, col=RED, alpha=1.0, slack=0.0, tail_k=1.0):
        self.on, self.wind, self.phase, self.tail_k = on, wind, phase, tail_k
        self.vel = np.zeros(3) if vel is None else np.asarray(vel, float)
        self.col, self.alpha, self.slack = col, alpha, slack


def _ring(J, band, n=28):
    """Fita como anel 3D: devolve (pontos de baixo, pontos de cima, centro, normal) do anel."""
    c, hu, hf, hr = head_frame(J)
    R = r3d.HEAD_R * 1.05
    u = max(0.0, min(1.0, band.on))
    lat = math.radians(4.0)
    # a sair: a frente sobe por cima da testa (anel inclina para trás) e depois o anel todo sobe e sai
    tilt = math.radians(70.0) * min(1.0, u / 0.55)
    rise = R * 1.25 * max(0.0, (u - 0.35) / 0.65) ** 1.2
    n_ = norm(hu * math.cos(tilt) - hf * math.sin(tilt))
    a1 = norm(hf - n_ * float(np.dot(hf, n_)))
    a2 = np.cross(n_, a1)
    rr = R * math.cos(lat) * (1.0 + 0.10 * min(1.0, u / 0.4))
    cen = c + hu * (R * math.sin(lat) + rise) + hf * (-0.25 * R * math.sin(tilt) * (1 - u))
    hw = 0.052 * (1.0 + 0.15 * u)
    lo, hi = [], []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        d = a1 * math.cos(a) + a2 * math.sin(a)
        p = cen + d * rr
        lo.append(p - n_ * hw)
        hi.append(p + n_ * hw)
    return lo, hi, cen, n_, a1, rr


def ribbon(ctx, pts, w, col, line=LINE, lw=2.0, alpha=1.0, vcut=True):
    """Fita grossa ao longo de pts (ecrã): contorno + cor, com a ponta final cortada em V."""
    if len(pts) < 2:
        return
    ws = w if hasattr(w, "__len__") else [w] * len(pts)
    left, right = [], []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        hw = ws[i] / 2
        left.append((p[0] + nx * hw, p[1] + ny * hw))
        right.append((p[0] - nx * hw, p[1] - ny * hw))
    end = pts[-1]
    a = pts[-2]
    dx, dy = end[0] - a[0], end[1] - a[1]
    d = math.hypot(dx, dy) or 1.0
    notch = (end[0] - dx / d * ws[-1] * 0.45, end[1] - dy / d * ws[-1] * 0.45)

    def path():
        ctx.move_to(*left[0])
        for p in left[1:]:
            ctx.line_to(*p)
        if vcut:
            ctx.line_to(*notch)
        for p in reversed(right):
            ctx.line_to(*p)
        ctx.close_path()
    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    path()
    ctx.set_source_rgba(*line, alpha)
    ctx.set_line_width(lw * 2)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*col, alpha)
    ctx.fill()
    ctx.restore()


def _tails(J, band, t):
    """Duas pontas a sair do nó atrás da cabeça (pontos 3D)."""
    c, hu, hf, hr = head_frame(J)
    R = r3d.HEAD_R * 1.05
    knot = c - hf * R * 0.98 + hu * R * 0.07
    out = []
    vel = band.vel
    for k, sg in enumerate((-1, 1)):
        pts = [knot + hr * (0.012 * sg)]
        L = (0.27 if k == 0 else 0.22) * band.tail_k
        nseg = 7
        for i in range(1, nseg + 1):
            q = i / nseg
            sway = math.sin(t * 5.2 + band.phase + q * 2.6 + k * 1.3) * (0.025 + 0.05 * q)
            d = (-hf * (0.55 + 0.25 * q) - hu * (0.85 - 0.3 * q) + hr * (0.22 * sg) + hr * band.wind * q
                 - vel * 0.10 * q)
            d = norm(d)
            pts.append(pts[-1] + d * (L / nseg) + hr * sway * 0.25 + hu * sway * 0.15)
        out.append(pts)
    return knot, out


def _band_paths(ctx, cam, J, band, t, front):
    lo, hi, cen, n_, a1, rr = _ring(J, band)
    c = np.asarray(J["head"], float)
    dc = cam.depth(c)
    sc = cam.scale(c)
    col = band.col
    # segmentos (quads) do anel; "front" = mais perto da câmara do que o centro da cabeça
    quads = []
    for i in range(len(lo) - 1):
        mid = (lo[i] + hi[i + 1]) / 2
        dm = cam.depth(mid)
        isfront = dm < dc - 0.002 * 0
        if isfront != front:
            continue
        # sombreado: de frente para a câmara = mais claro
        nrm = norm(mid - cen)
        facing = float(np.dot(nrm, norm(cam.pos - mid)))
        quads.append((dm, i, facing))
    if not quads:
        return
    w = max(1.0, 0.016 * sc)
    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    # contorno de todos e depois o enchimento (fita sem costuras)
    for pass_ in (0, 1):
        for dm, i, facing in sorted(quads, key=lambda q: -q[0]):
            pts = [cam.px(lo[i]), cam.px(lo[i + 1]), cam.px(hi[i + 1]), cam.px(hi[i])]
            ctx.move_to(*pts[0])
            for p in pts[1:]:
                ctx.line_to(*p)
            ctx.close_path()
            if pass_ == 0:
                ctx.set_source_rgba(*LINE, band.alpha)
                ctx.set_line_width(w * 2)
                ctx.stroke()
            else:
                k = max(0.0, facing)
                cc = mix(RED_D, col, 0.55 + 0.45 * k) if front else mix(RED_D, col, 0.25)
                ctx.set_source_rgba(*cc, band.alpha)
                ctx.set_line_width(1.2)
                ctx.fill_preserve()
                ctx.stroke()
    ctx.restore()


def _draw_tails(ctx, cam, J, band, t):
    if band.on > 0.25 or band.tail_k < 0.05:
        return
    knot, tails = _tails(J, band, t)
    sc = cam.scale(knot)
    w = 0.036 * sc
    lw = max(1.0, 0.016 * sc)
    for pts in tails:
        P = [cam.px(p) for p in pts]
        ws = [w * (1.0 - 0.25 * i / (len(P) - 1)) for i in range(len(P))]
        ribbon(ctx, P, ws, mix(RED_D, band.col, 0.75), lw=lw, alpha=band.alpha * (1 - band.on / 0.25))
    # nó
    kx, ky = cam.px(knot)
    ctx.arc(kx, ky, 0.026 * sc + lw, 0, 2 * math.pi)
    ctx.set_source_rgba(*LINE, band.alpha)
    ctx.fill()
    ctx.arc(kx, ky, 0.026 * sc, 0, 2 * math.pi)
    ctx.set_source_rgba(*band.col, band.alpha)
    ctx.fill()


def tails_behind(cam, J, band, t):
    knot, _ = _tails(J, band, t)
    return cam.depth(knot) > cam.depth(J["head"])


# ---------------------------------------------------------------- boneco com venda
def parts_sorted(cam, J):
    items = []
    for prt in r3d.parts(J):
        side, kind = prt[0], prt[1]
        if kind == "cap":
            a, ra, b, rb = prt[2], prt[3], prt[4], prt[5]
            d = (cam.depth(a) + cam.depth(b)) / 2
            items.append((d, side, kind, a, ra, b, rb))
        else:
            items.append((cam.depth(prt[2]) - 0.5, side, kind, prt[2], prt[3]))
    items.sort(key=lambda it: -it[0])
    return items


def draw_person(ctx, cam, J, body=(0.975, 0.975, 0.97), far=(0.86, 0.86, 0.88), line=LINE, band=None, t=0.0,
                lw=0.016, far_side=None, alpha=1.0, before=None, after_head=None):
    from .rig import capsule
    items = parts_sorted(cam, J)
    if far_side is None:
        far_side = "L" if cam.depth(J["hipL"]) > cam.depth(J["hipR"]) else "R"
    sc = cam.scale(J["chest"])
    w = lw * sc
    if before:
        before()
    tb = band is not None and tails_behind(cam, J, band, t)
    if band is not None:
        if tb:
            _draw_tails(ctx, cam, J, band, t)
        _band_paths(ctx, cam, J, band, t, front=False)
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    for it in items:
        side = it[1]
        col = far if side == far_side else body
        ctx.new_path()
        if it[2] == "cap":
            a, ra, b, rb = it[3], it[4], it[5], it[6]
            pa, pb = cam.px(a), cam.px(b)
            sa, sb = ra * cam.scale(a), rb * cam.scale(b)
            capsule(ctx, pa, sa + w, pb, sb + w)
            ctx.set_source_rgba(*line, alpha)
            ctx.fill()
            capsule(ctx, pa, sa, pb, sb)
            ctx.set_source_rgba(*col, alpha)
            ctx.fill()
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
            # realce suave na cabeça (como na referência: esfera com luz de cima)
            g = cairo.RadialGradient(pc[0] - sr * 0.35, pc[1] - sr * 0.45, sr * 0.05, pc[0], pc[1], sr)
            g.add_color_stop_rgba(0, 1, 1, 1, 0.22 * alpha)
            g.add_color_stop_rgba(0.6, 1, 1, 1, 0.0)
            g.add_color_stop_rgba(1, 0, 0, 0, 0.12 * alpha)
            ctx.arc(pc[0], pc[1], sr, 0, 2 * math.pi)
            ctx.set_source(g)
            ctx.fill()
            ctx.restore()
            if band is not None:
                _band_paths(ctx, cam, J, band, t, front=True)
                if not tb:
                    _draw_tails(ctx, cam, J, band, t)
            if after_head:
                after_head()
            ctx.save()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    ctx.restore()


# ---------------------------------------------------------------- venda solta
class FreeBand:
    """Venda arrancada: parte de p0 (3D) com velocidade v0 no instante t0, roda, cai e fica deitada no chão."""

    def __init__(self, t0, p0, v0, spin=(4.0, 7.0), seed=0, floor=0.0, g=9.8, drag=0.6, col=RED):
        self.t0, self.p0, self.v0 = t0, np.asarray(p0, float), np.asarray(v0, float)
        self.spin, self.seed, self.floor, self.g, self.drag, self.col = spin, seed, floor, g, drag, col
        rng = np.random.default_rng(seed)
        self.ph = rng.uniform(0, 6.28, 4)
        # instante em que toca no chão (procura numérica)
        self.t_land = None
        for i in range(1, 600):
            tt = i / 100
            if self._pos(tt)[1] <= floor + 0.02 and tt > 0.05:
                self.t_land = tt
                break

    def _pos(self, u):
        k = self.drag
        e = (1 - math.exp(-k * u)) / k
        p = self.p0 + self.v0 * e
        p = p + v(0, -self.g * (u / k - e / k), 0)
        return p

    def state(self, t):
        u = t - self.t0
        if u < 0:
            return None
        land = self.t_land if self.t_land is not None else 99.0
        uu = min(u, land)
        p = self._pos(uu)
        if u >= land:
            p = p.copy()
            p[1] = self.floor + 0.012
        a1 = self.ph[0] + self.spin[0] * uu
        a2 = self.ph[1] + self.spin[1] * uu
        n_ = norm(v(math.sin(a1) * math.cos(a2), math.cos(a1), math.sin(a1) * math.sin(a2)))
        flat = min(1.0, max(0.0, (u - land) / 0.18)) if u >= land else 0.0
        if flat > 0:
            n_ = norm(n_ * (1 - flat) + v(0, 1, 0) * flat + v(0, 1e-3, 0))
        return p, n_, u, flat


def draw_free(ctx, cam, fb, t, alpha=1.0, scale=1.0):
    st = fb.state(t)
    if st is None:
        return
    p, n_, u, flat = st
    a1 = norm(np.cross(n_, v(0.3, 0.1, 1.0)))
    a2 = np.cross(n_, a1)
    R = r3d.HEAD_R * 1.08 * scale
    lo, hi = [], []
    N = 26
    hw = 0.05 * scale * (1 - 0.5 * flat)
    for i in range(N + 1):
        a = 2 * math.pi * i / N
        wob = 1.0 + 0.16 * math.sin(3 * a + fb.ph[2] + u * 6.0) * (1 - flat) + 0.10 * math.sin(2 * a + fb.ph[3])
        d = a1 * math.cos(a) + a2 * math.sin(a)
        q = p + d * R * wob + n_ * 0.03 * math.sin(2 * a + u * 9.0) * (1 - flat)
        lo.append(q - n_ * hw)
        hi.append(q + n_ * hw)
    sc = cam.scale(p)
    w = max(1.0, 0.016 * sc)
    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    segs = sorted(range(N), key=lambda i: -cam.depth((lo[i] + hi[i + 1]) / 2))
    for pass_ in (0, 1):
        for i in segs:
            pts = [cam.px(lo[i]), cam.px(lo[i + 1]), cam.px(hi[i + 1]), cam.px(hi[i])]
            ctx.move_to(*pts[0])
            for q in pts[1:]:
                ctx.line_to(*q)
            ctx.close_path()
            if pass_ == 0:
                ctx.set_source_rgba(*LINE, alpha)
                ctx.set_line_width(w * 2)
                ctx.stroke()
            else:
                mid = (lo[i] + hi[i + 1]) / 2
                facing = abs(float(np.dot(norm(mid - p), norm(cam.pos - mid))))
                ctx.set_source_rgba(*mix(RED_D, fb.col, 0.5 + 0.5 * facing), alpha)
                ctx.set_line_width(1.2)
                ctx.fill_preserve()
                ctx.stroke()
    # pontas soltas
    knot = lo[N // 2] * 0.5 + hi[N // 2] * 0.5
    for k, sg in enumerate((-1, 1)):
        pts = [knot]
        for j in range(1, 6):
            q = j / 5
            d = norm(-a1 * 0.6 + a2 * 0.5 * sg + n_ * 0.5 * math.sin(u * 8 + k + q * 3) * (1 - flat)
                     + v(0, -0.6, 0) * (1 - flat))
            if flat > 0:
                d = norm(d * (1 - flat) + norm(-a1 + a2 * 0.6 * sg) * flat)
            pts.append(pts[-1] + d * 0.05 * scale)
        ribbon(ctx, [cam.px(q) for q in pts], 0.045 * sc * scale, mix(RED_D, fb.col, 0.75), lw=w, alpha=alpha)
    ctx.restore()


def draw_ring(ctx, cam, cen, n_, rr, hw=0.05, col=RED, alpha=1.0, part=None, ref=None, N=28):
    """Anel de fita (venda aberta, presa nas garras): part = None (tudo), "back" ou "front" em relação ao ponto ref."""
    n_ = norm(np.asarray(n_, float))
    a1 = norm(np.cross(n_, v(0.31, 0.17, 0.93)))
    a2 = np.cross(n_, a1)
    lo, hi = [], []
    for i in range(N + 1):
        a = 2 * math.pi * i / N
        d = a1 * math.cos(a) + a2 * math.sin(a)
        q = cen + d * rr
        lo.append(q - n_ * hw)
        hi.append(q + n_ * hw)
    dref = cam.depth(ref) if ref is not None else None
    segs = []
    for i in range(N):
        mid = (lo[i] + hi[i + 1]) / 2
        dm = cam.depth(mid)
        if part is not None and dref is not None:
            if (part == "front") != (dm < dref):
                continue
        segs.append((dm, i, mid))
    if not segs:
        return
    sc = cam.scale(cen)
    w = max(1.0, 0.016 * sc)
    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for pass_ in (0, 1):
        for dm, i, mid in sorted(segs, key=lambda q: -q[0]):
            pts = [cam.px(lo[i]), cam.px(lo[i + 1]), cam.px(hi[i + 1]), cam.px(hi[i])]
            ctx.move_to(*pts[0])
            for q in pts[1:]:
                ctx.line_to(*q)
            ctx.close_path()
            if pass_ == 0:
                ctx.set_source_rgba(*LINE, alpha)
                ctx.set_line_width(w * 2)
                ctx.stroke()
            else:
                facing = float(np.dot(norm(mid - cen), norm(cam.pos - mid)))
                ctx.set_source_rgba(*mix(RED_D, col, 0.35 + 0.65 * max(0.0, facing)), alpha)
                ctx.set_line_width(1.2)
                ctx.fill_preserve()
                ctx.stroke()
    ctx.restore()
