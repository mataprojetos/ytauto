"""Plano de cima (#024 The Herd): câmara quase zenital sobre um chão plano, com os bonecos 3D do `r3d`.

Mundo em metros como no `r3d` (x = direita, y = cima, z = em frente). Peças:
- `TopCam(pos, yaw, pitch, fov)`: câmara definida por rumo e inclinação (pitch = graus para baixo; funciona até
  ~89°, ao contrário da `r3d.Camera`, que degenera a olhar a direito para baixo). Mesma interface (`px`, `scale`,
  `depth`, `project`), mais `rays(w, h)` para lançar raios por píxel e `clip` (recorte no plano próximo).
- `Track`: trajeto de um boneco no chão por chaves (t, x, z) e rumo (t, yaw) → marcha com pés assentes (um pé por
  passo, arco do pé, bacia a balançar, braços em oposição) que se mistura com uma pose de pé quando pára.
  `walk_local(s, stride)` = a mesma marcha numa só pose local (para a manada: resolve-se UMA vez e copia-se).
- `transform(J, yaw, off)`: roda e desloca um esqueleto já resolvido (manada em sincronia = 1 `solve` por frame).
- `draw_crowd_member`: boneco completo ou silhueta barata quando é pequeno no ecrã (LOD).
- `cap(...)`: boné virado para trás. `plane_text(...)`: texto pintado num plano 3D (telhado, cartão).
- `Box`: caixa com faces visíveis sombreadas, contorno e janelas opcionais; `in_front(p)` diz se um ponto está à
  frente de alguma face visível (ordem de desenho bonecos/caixas).
- `rain(...)`: chuva em 3D (riscos que fogem do nadir, como vista de cima) e salpicos no chão.
- `ground_coords(cam, w, h)`: (x, z, distância) do chão para cada píxel a meia resolução, para pintar o chão em
  numpy e para o mapa de luz (`light_map`).
"""
import math

import cairo
import numpy as np

from . import r3d
from .r3d import v
from .rig import capsule


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


# ---------------------------------------------------------------- câmara
class TopCam:
    def __init__(self, pos, yaw, pitch, fov_deg=60.0, W=1080, Hs=1920, roll=0.0):
        self.pos = np.asarray(pos, float)
        p = math.radians(pitch)
        self.f = v(math.sin(yaw) * math.cos(p), -math.sin(p), math.cos(yaw) * math.cos(p))
        r = v(math.cos(yaw), 0, -math.sin(yaw))
        u = np.cross(self.f, r)
        if roll:
            c, s = math.cos(roll), math.sin(roll)
            r, u = r * c + u * s, u * c - r * s
        self.r, self.u = r, u
        self.W, self.H = W, Hs
        self.focal = (Hs / 2) / math.tan(math.radians(fov_deg) / 2)
        self.cx, self.cy = W / 2, Hs / 2

    @classmethod
    def look(cls, pos, target, fov_deg=60.0, roll=0.0):
        d = np.asarray(target, float) - np.asarray(pos, float)
        yaw = math.atan2(d[0], d[2])
        pitch = math.degrees(math.atan2(-d[1], math.hypot(d[0], d[2])))
        return cls(pos, yaw, pitch, fov_deg, roll=roll)

    def depth(self, p):
        return float(np.dot(np.asarray(p, float) - self.pos, self.f))

    def project(self, p):
        d = np.asarray(p, float) - self.pos
        z = max(float(np.dot(d, self.f)), 0.05)
        return (self.cx + self.focal * float(np.dot(d, self.r)) / z,
                self.cy - self.focal * float(np.dot(d, self.u)) / z, z)

    def px(self, p):
        x, y, _ = self.project(p)
        return x, y

    def pxs(self, P):
        """Projeção vetorizada de (N, 3) pontos → (N, 2) px e (N,) profundidade."""
        d = np.asarray(P, float) - self.pos
        z = np.maximum(d @ self.f, 0.05)
        return np.stack([self.cx + self.focal * (d @ self.r) / z, self.cy - self.focal * (d @ self.u) / z], 1), z

    def scale(self, p):
        return self.focal / max(self.depth(p), 0.05)

    def facing(self, p, n):
        return float(np.dot(self.pos - np.asarray(p, float), n)) > 0

    def rays(self, w, h):
        """Direções (h, w, 3) dos raios para uma imagem w×h (mesmo enquadramento que W×H)."""
        k = self.W / w
        xs = (np.arange(w) + 0.5) * k - self.cx
        ys = (np.arange(h) + 0.5) * k - self.cy
        X, Y = np.meshgrid(xs, ys)
        return (self.f[None, None, :] * self.focal + self.r[None, None, :] * X[..., None]
                - self.u[None, None, :] * Y[..., None])

    def clip(self, pts, near=0.15):
        """Recorta um polígono 3D pelo plano próximo; devolve a lista de pontos 2D (pode ficar vazia)."""
        out = []
        n = len(pts)
        ds = [self.depth(p) - near for p in pts]
        for i in range(n):
            a, b = np.asarray(pts[i], float), np.asarray(pts[(i + 1) % n], float)
            da, db = ds[i], ds[(i + 1) % n]
            if da >= 0:
                out.append(a)
            if (da >= 0) != (db >= 0):
                out.append(a + (b - a) * (da / (da - db)))
        return [self.px(p) for p in out]


def poly(ctx, cam, pts):
    q = cam.clip(pts)
    if len(q) < 3:
        return False
    ctx.move_to(*q[0])
    for p in q[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    return True


def ground_coords(cam, w, h, y=0.0):
    """Para cada píxel (meia resolução): x, z do chão (plano y) e a distância ao longo do raio; nan no céu."""
    d = cam.rays(w, h)
    dy = d[..., 1]
    with np.errstate(divide="ignore", invalid="ignore"):
        k = (y - cam.pos[1]) / dy
    k = np.where(dy < -1e-6, k, np.nan)
    gx = cam.pos[0] + d[..., 0] * k
    gz = cam.pos[2] + d[..., 2] * k
    dist = k * np.linalg.norm(d, axis=-1)
    return gx, gz, dist


# ---------------------------------------------------------------- marcha
def _foot_plant(pos_of_s, yaw_of_s, s, q, lift, side_w=r3d.HIP_W + 0.015):
    """Tornozelo do pé q (0 = direito, passos pares) com s passos dados: assente entre n-0,5 e n+0,5, voa até n+2."""
    n = q + 2 * math.floor((s + 0.5 - q) / 2)
    sg = 1 if q == 0 else -1

    def plant(m):
        x, z = pos_of_s(m)
        _, r = r3d.basis(yaw_of_s(m))
        return v(x, 0.07, z) + r * (side_w * sg)
    a = plant(n)
    if s < n + 0.5:
        return a, 0.0
    w = (s - (n + 0.5)) / 1.0
    b = plant(n + 2)
    p = a + (b - a) * ease(w)
    p[1] = 0.07 + lift * math.sin(math.pi * w)
    return p, w


def _arms(pose, pel, yaw, s, amp, run=0.0):
    f, r = r3d.basis(yaw)
    nb = pel + v(0, r3d.TORSO, 0)
    sw = math.cos(math.pi * (s - 1.5))
    for side, sg, ph in (("R", 1, -sw), ("L", -1, sw)):
        a = (amp + 0.14 * run) * ph
        sh = nb - v(0, 0.05, 0) + r * r3d.SH_W * sg
        pose["hand" + side] = sh + f * (0.04 + a + 0.16 * run) + v(0, -(0.52 - 0.22 * run - 0.08 * abs(a)), 0) \
            + r * (0.05 * sg)


def walk_local(s, stride=0.72, hip=0.84, amp=0.22, lift=0.13):
    """Marcha em linha reta para +z com a bacia em (0, ·, 0) — pose única para copiar pela manada."""
    def pos_of_s(m):
        return 0.0, (m - s) * stride
    pose = dict(yaw=0.0, lean=0.06, roll=0.0, head=0.08)
    pose["footR"], _ = _foot_plant(pos_of_s, lambda m: 0.0, s, 0, lift)
    pose["footL"], _ = _foot_plant(pos_of_s, lambda m: 0.0, s, 1, lift)
    bob = 0.025 * math.cos(2 * math.pi * s)
    pel = v(0, hip + bob, 0)
    pose["pel"] = pel
    _arms(pose, pel, 0.0, s, amp)
    return pose


def stand(x, z, yaw, hip=0.86, stance=0.0):
    f, r = r3d.basis(yaw)
    pel = v(x, hip, z)
    nb = pel + v(0, r3d.TORSO, 0)
    pose = dict(pel=pel, yaw=yaw, lean=0.02, roll=0.0, head=0.06)
    for side, sg in (("R", 1), ("L", -1)):
        ft = pel + r * (0.10 * sg) + f * (stance * 0.5 * sg)
        ft[1] = 0.07
        pose["foot" + side] = ft
        pose["hand" + side] = nb - v(0, 0.58, 0) + r * ((r3d.SH_W + 0.05) * sg) + f * 0.03
    return pose


class Track:
    """Trajeto no chão: pos = chaves (t, x, z) interpoladas (pchip), yaw = chaves (t, yaw).
    s(t) = passos dados = ∫ velocidade / passada. Quando pára, a pose mistura-se com uma pose de pé."""

    def __init__(self, pos_keys, yaw_keys, stride=0.70, t0=-1.5, t1=30.0, dt=1 / 400, s0=0.0, s_at=0.0):
        from scipy.interpolate import PchipInterpolator as P
        ts = np.arange(t0, t1 + dt, dt)
        pk = np.array(pos_keys, float)
        self.X = P(pk[:, 0], pk[:, 1], extrapolate=True)
        self.Z = P(pk[:, 0], pk[:, 2], extrapolate=True)
        yk = np.array(yaw_keys, float)
        self.Y = P(yk[:, 0], np.unwrap(yk[:, 1]), extrapolate=True)
        x = np.clip(self.X(np.clip(ts, pk[0, 0], pk[-1, 0])), -1e9, 1e9)
        z = self.Z(np.clip(ts, pk[0, 0], pk[-1, 0]))
        sp = np.hypot(np.gradient(x, dt), np.gradient(z, dt))
        s = np.cumsum(sp / stride) * dt
        s += s0 - np.interp(s_at, ts, s)
        self.ts, self.s, self.sp, self.xs, self.zs = ts, s + ts * 1e-6, sp, x, z
        self.pk0, self.pk1 = pk[0, 0], pk[-1, 0]
        self.yk0, self.yk1 = yk[0, 0], yk[-1, 0]

    def pos(self, t):
        tt = min(max(t, self.pk0), self.pk1)
        return float(self.X(tt)), float(self.Z(tt))

    def yaw(self, t):
        return float(self.Y(min(max(t, self.yk0), self.yk1)))

    def S(self, t):
        return float(np.interp(t, self.ts, self.s))

    def speed(self, t):
        return float(np.interp(t, self.ts, self.sp))

    def t_of_s(self, s):
        return float(np.interp(s, self.s, self.ts))

    def pose(self, t, amp=0.22, hip=0.84, lift=0.14, stop_v=0.35):
        s = self.S(t)
        yaw = self.yaw(t)
        x, z = self.pos(t)
        k = ease(self.speed(t) / stop_v)
        st = stand(x, z, yaw)
        if k <= 0.001:
            return st

        def pos_of_s(m):
            return self.pos(self.t_of_s(m))

        def yaw_of_s(m):
            return self.yaw(self.t_of_s(m))
        pose = dict(yaw=yaw, lean=0.06, roll=0.0, head=0.06)
        pose["footR"], _ = _foot_plant(pos_of_s, yaw_of_s, s, 0, lift)
        pose["footL"], _ = _foot_plant(pos_of_s, yaw_of_s, s, 1, lift)
        bob = 0.025 * math.cos(2 * math.pi * s)
        pel = v(x, hip + bob, z)
        pose["pel"] = pel
        _arms(pose, pel, yaw, s, amp)
        return r3d.blend(st, pose, k)


# ---------------------------------------------------------------- esqueletos
DIR_KEYS = ("f", "r", "tu")


def solve(pose, y_off=0.0):
    J = r3d.solve(pose)
    hf, _ = r3d.basis(pose["yaw"] + pose.get("head_yaw", 0.0))
    J["hf"] = hf
    if y_off:
        for k in list(J):
            if k not in DIR_KEYS and k != "hf":
                J[k] = J[k] + v(0, y_off, 0)
    return J


def transform(J, yaw, off):
    """Roda o esqueleto `yaw` à volta do eixo vertical da origem e desloca-o `off` (3D)."""
    c, s = math.cos(yaw), math.sin(yaw)
    Rm = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    off = np.asarray(off, float)
    out = {}
    for k, p in J.items():
        q = Rm @ p
        out[k] = q if (k in DIR_KEYS or k == "hf") else q + off
    return out


def far_side(cam, J):
    return "L" if cam.depth(J["hipL"]) > cam.depth(J["hipR"]) else "R"


def draw_crowd_member(ctx, cam, J, body, far, line, lod_px=26.0, lw=0.016):
    """Boneco completo, ou silhueta numa só passagem (contorno + cor) quando é pequeno no ecrã."""
    sc = cam.scale(J["chest"])
    if sc * 0.25 > lod_px:
        r3d.draw_figure(ctx, cam, J, white=body, far=far, line=line, lw=lw, far_side=far_side(cam, J))
        return
    w = lw * sc
    P = r3d.parts(J)
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    for pad, col in ((w, line), (0.0, body)):
        ctx.new_path()
        for prt in P:
            if prt[1] == "cap":
                capsule(ctx, cam.px(prt[2]), prt[3] * sc + pad, cam.px(prt[4]), prt[5] * sc + pad)
            else:
                c = cam.px(prt[2])
                ctx.new_sub_path()
                ctx.arc(c[0], c[1], prt[3] * sc + pad, 0, 2 * math.pi)
                ctx.close_path()
        ctx.set_source_rgb(*col)
        ctx.fill()
    ctx.restore()


def cap(ctx, cam, J, col=(0.86, 0.10, 0.12), line=(0.02, 0.02, 0.025), lw=0.016, alpha=1.0):
    """Boné virado para trás: copa por cima da cabeça, pala a sair para trás, botão no topo."""
    hc = J["head"]
    hu = r3d.norm(J["head"] - J["ntop"])
    hf = J.get("hf", J["f"])
    hf = r3d.norm(hf - hu * float(np.dot(hf, hu)))
    R = r3d.HEAD_R
    sc = cam.scale(hc)
    w = lw * cam.scale(J["chest"])
    dark = tuple(c * 0.62 for c in col)
    a = hc - hf * (R * 0.55) + hu * (R * 0.42)
    b = hc - hf * (R * 1.75) + hu * (R * 0.22)
    pa, pb = cam.px(a), cam.px(b)
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    ctx.new_path()
    capsule(ctx, pa, R * 0.36 * sc + w, pb, R * 0.40 * sc + w)
    ctx.set_source_rgba(*line, alpha)
    ctx.fill()
    ctx.new_path()
    capsule(ctx, pa, R * 0.36 * sc, pb, R * 0.40 * sc)
    ctx.set_source_rgba(*dark, alpha)
    ctx.fill()
    c = hc + hu * (R * 0.30) - hf * (R * 0.05)
    pc = cam.px(c)
    rr = R * 0.93 * cam.scale(c)
    ctx.arc(pc[0], pc[1], rr + w, 0, 2 * math.pi)
    ctx.set_source_rgba(*line, alpha)
    ctx.fill()
    g = cairo.RadialGradient(pc[0] - rr * 0.3, pc[1] - rr * 0.35, rr * 0.1, pc[0], pc[1], rr)
    g.add_color_stop_rgba(0, *[min(1, x * 1.18 + 0.06) for x in col], alpha)
    g.add_color_stop_rgba(1, *col, alpha)
    ctx.arc(pc[0], pc[1], rr, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill()
    tp = cam.px(hc + hu * (R * 1.2))
    ctx.arc(tp[0], tp[1], max(1.5, R * 0.16 * sc), 0, 2 * math.pi)
    ctx.set_source_rgba(*dark, alpha)
    ctx.fill()
    ctx.restore()


def plane_text(ctx, cam, text, origin, ex, ey, height_m, rgba, font="Inter Display Black", spacing=0.06,
               stroke=None):
    """Texto pintado num plano 3D: centrado em `origin`, linha de base ao longo de ex, 'para baixo' do texto ey
    (vetores unitários do mundo). Aproximação afim (boa para planos perto do perpendicular à vista).
    Planos quase de lado para a câmara (transformação degenerada) não se desenham: o freetype dava erro e o
    contexto do cairo ficava estragado para o resto do frame."""
    o = np.asarray(origin, float)
    ex, ey = r3d.norm(np.asarray(ex, float)), r3d.norm(np.asarray(ey, float))
    if cam.depth(o) < 0.3:
        return
    # aproximação afim LOCAL (vetores à escala do texto): com vetores de 1 m, texto perto da câmara ficava esticado
    e = max(0.02, min(1.0, height_m * 2.0))
    p0, p1, p2 = cam.px(o), cam.px(o + ex * e), cam.px(o + ey * e)
    p1 = (p0[0] + (p1[0] - p0[0]) / e, p0[1] + (p1[1] - p0[1]) / e)
    p2 = (p0[0] + (p2[0] - p0[0]) / e, p0[1] + (p2[1] - p0[1]) / e)
    size = 100.0
    ctx.save()
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    asc = ctx.font_extents()[0]
    sp = size * spacing
    adv = [ctx.text_extents(ch).x_advance for ch in text]       # medido ANTES da transformação
    k = height_m / (asc * 0.72)
    a, b = (p1[0] - p0[0]) * k, (p1[1] - p0[1]) * k
    c, d = (p2[0] - p0[0]) * k, (p2[1] - p0[1]) * k
    sv = np.linalg.svd(np.array([[a, c], [b, d]]), compute_uv=False)
    if not np.all(np.isfinite(sv)) or sv[1] * size < 0.6 or sv[0] / max(sv[1], 1e-9) > 60 or sv[0] * size > 4000:
        ctx.restore()
        return
    ctx.transform(cairo.Matrix(a, b, c, d, p0[0], p0[1]))
    wsum = sum(w + sp for w in adv) - sp
    x = -wsum / 2
    ctx.new_path()
    for ch, w in zip(text, adv):
        ctx.move_to(x, asc * 0.36)
        ctx.text_path(ch)
        x += w + sp
    if stroke is not None:
        col, wm = stroke
        ctx.set_source_rgba(*col)
        ctx.set_line_width(wm / k)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*rgba)
    ctx.fill()
    ctx.restore()


# ---------------------------------------------------------------- caixas
LIGHT_DIR = r3d.norm(v(-0.45, 1.0, -0.30))


def shade(col, n, amb=0.55):
    k = amb + (1 - amb) * max(0.0, float(np.dot(n, LIGHT_DIR)))
    return tuple(min(1.0, c * k) for c in col)


class Box:
    """Caixa alinhada aos eixos: x0..x1, y0..y1, z0..z1. cols = dict(top=, side=) ou uma cor."""

    FACES = (("top", v(0, 1, 0)), ("bottom", v(0, -1, 0)), ("east", v(1, 0, 0)), ("west", v(-1, 0, 0)),
             ("north", v(0, 0, 1)), ("south", v(0, 0, -1)))

    def __init__(self, x0, x1, y0, y1, z0, z1, col, top=None, line=(0.03, 0.03, 0.035), lw=0.02, deco=None):
        self.b = (x0, x1, y0, y1, z0, z1)
        self.col, self.top = col, top or col
        self.line, self.lw = line, lw
        self.deco = deco            # deco(ctx, cam, box, face_name, pts) depois de pintar a face

    def corners(self, name):
        x0, x1, y0, y1, z0, z1 = self.b
        return {
            "top": [v(x0, y1, z0), v(x1, y1, z0), v(x1, y1, z1), v(x0, y1, z1)],
            "bottom": [v(x0, y0, z0), v(x0, y0, z1), v(x1, y0, z1), v(x1, y0, z0)],
            "east": [v(x1, y0, z0), v(x1, y0, z1), v(x1, y1, z1), v(x1, y1, z0)],
            "west": [v(x0, y0, z1), v(x0, y0, z0), v(x0, y1, z0), v(x0, y1, z1)],
            "north": [v(x1, y0, z1), v(x0, y0, z1), v(x0, y1, z1), v(x1, y1, z1)],
            "south": [v(x0, y0, z0), v(x1, y0, z0), v(x1, y1, z0), v(x0, y1, z0)],
        }[name]

    def center(self):
        x0, x1, y0, y1, z0, z1 = self.b
        return v((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)

    def visible(self, cam):
        out = []
        for name, n in self.FACES:
            pts = self.corners(name)
            if float(np.dot(cam.pos - pts[0], n)) > 1e-6:
                out.append((name, n, pts))
        return out

    def in_front(self, cam, p):
        """p está do lado de fora de alguma face visível (pode tapar a caixa → desenhar depois)."""
        x0, x1, y0, y1, z0, z1 = self.b
        p = np.asarray(p, float)
        for name, n, pts in self.visible(cam):
            if float(np.dot(p - pts[0], n)) > 0:
                return True
        return False

    def bbox(self, cam):
        P, _ = cam.pxs(np.array([c for nm in ("top", "bottom") for c in self.corners(nm)]))
        return P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max()

    def draw(self, ctx, cam, alpha=1.0):
        w = self.lw * cam.scale(self.center())
        for name, n, pts in self.visible(cam):
            ctx.new_path()
            if not poly(ctx, cam, pts):
                continue
            col = shade(self.top if name == "top" else self.col, n)
            ctx.set_source_rgba(*col, alpha)
            ctx.fill_preserve()
            ctx.set_source_rgba(*self.line, alpha)
            ctx.set_line_width(max(1.0, w))
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke()
            if self.deco is not None:
                self.deco(ctx, cam, self, name, pts)


# ---------------------------------------------------------------- chuva
class Rain:
    """Gotas num volume à volta de um centro; cada gota cai a `speed` m/s com um risco de `length` m."""

    def __init__(self, n=520, seed=3, speed=11.0, length=0.55, span=(9.0, 14.0), height=9.0):
        rng = np.random.default_rng(seed)
        self.u = rng.random((n, 3))
        self.n, self.speed, self.length, self.span, self.height = n, speed, length, span, height
        self.splash = rng.random((n // 2, 3))

    def _drops(self, cam, t, center, amount, skip):
        cx, cz = center
        sx, sz = self.span
        m = int(self.n * min(1.0, amount))
        U = self.u[:m]
        X = cx + (U[:, 0] - 0.5) * sx
        Z = cz + (U[:, 2] - 0.5) * sz
        per = self.height / self.speed
        Y = self.height * (1 - ((t / per + U[:, 1]) % 1.0))
        ok = np.ones(m, bool) if skip is None else ~skip(X, Z)
        return X, Y, Z, ok

    def draw(self, ctx, cam, t, center, amount, skip=None, col=(0.78, 0.84, 0.95), alpha=0.30):
        """Riscos das gotas (desenhar por cima de tudo)."""
        if amount <= 0.01:
            return
        X, Y, Z, ok = self._drops(cam, t, center, amount, skip)
        A = np.stack([X, Y + self.length, Z], 1)
        B = np.stack([X, Y, Z], 1)
        PA, DA = cam.pxs(A)
        PB, DB = cam.pxs(B)
        ctx.save()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in np.nonzero(ok & (DA > 0.6) & (DB > 0.6))[0]:
            sc = cam.focal / DB[i]
            ctx.move_to(*PA[i])
            ctx.line_to(*PB[i])
            ctx.set_line_width(max(0.8, 0.010 * sc))
            ctx.set_source_rgba(*col, alpha * amount)
            ctx.stroke()
        ctx.restore()

    def splashes(self, ctx, cam, t, center, amount, skip=None, col=(0.78, 0.84, 0.95), alpha=0.35):
        """Salpicos no chão (desenhar na camada do chão, antes dos objetos, para ficarem tapados por eles)."""
        if amount <= 0.01:
            return
        cx, cz = center
        sx, sz = self.span
        S = self.splash[: int(len(self.splash) * min(1.0, amount))]
        per2 = 0.45
        ctx.save()
        for i, (a, b, c) in enumerate(S):
            ph = (t / per2 + c) % 1.0
            k = int(t / per2 + c)
            rx = (a + 0.37 * k) % 1.0
            rz = (b + 0.61 * k) % 1.0
            x, z = cx + (rx - 0.5) * sx, cz + (rz - 0.5) * sz
            if skip is not None and skip(np.array([x]), np.array([z]))[0]:
                continue
            p = v(x, 0.01, z)
            if cam.depth(p) < 0.6:
                continue
            q = cam.px(p)
            rr = (0.04 + 0.14 * ph) * cam.scale(p)
            ctx.save()
            ctx.translate(*q)
            ctx.scale(1.0, 0.85)
            ctx.arc(0, 0, rr, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_line_width(max(0.8, 0.012 * cam.scale(p)))
            ctx.set_source_rgba(*col, alpha * (1 - ph) * amount)
            ctx.stroke()
        ctx.restore()


# ---------------------------------------------------------------- luz
def light_map(gx, gz, ambient, lights):
    """Mapa de luz (h, w, 3) a partir das coordenadas do chão: ambiente + luzes pontuais (x, z, raio, cor, força)
    com queda suave. Píxeis sem chão (nan) ficam com o ambiente."""
    L = np.empty(gx.shape + (3,), np.float32)
    L[...] = np.asarray(ambient, np.float32)
    ok = np.isfinite(gx)
    X = np.where(ok, gx, 1e6)
    Z = np.where(ok, gz, 1e6)
    for (lx, lz, rad, col, st) in lights:
        if st <= 0.003:
            continue
        d2 = ((X - lx) ** 2 + (Z - lz) ** 2) / (rad * rad)
        k = (np.clip(1 - d2, 0, 1) ** 2) * st
        L += k[..., None] * np.asarray(col, np.float32)
    return L
