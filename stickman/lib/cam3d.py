"""Câmara 3D simples para cenas em primeira pessoa (FPV) desenhadas com pycairo (#009 jump).

Mundo em metros: x direita, y cima, z em frente. A câmara tem posição, yaw (+ = vira à direita),
pitch (+ = olha para cima) e roll (inclinação do ecrã, aplicada como rotação do contexto).

    cam = Cam(focal=700)
    cam.set((0, 1.7, -0.3), yaw=0.2, pitch=-0.6)
    sx, sy, z, ok = cam.project(np.array([[0, 0, 5], ...]))    # vetorizado (luzes da cidade)
    cam.line(ctx, A, B); cam.poly(ctx, [A, B, C, D])           # com recorte no plano próximo
    with cam.rolled(ctx, gctx): ...                            # aplica o roll ao que se desenha dentro
    x, y, k = cam.billboard(foot, height_m, px_height)         # para desenhar bonecos 2D no mundo
    head_motion(t, ...) / shake(t, amount, seed)               # balanço da cabeça, respiração e tremor
"""
import contextlib
import math

import numpy as np

from .core import H, W


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


class Cam:
    def __init__(self, focal=700.0, cx=W / 2, cy=H / 2, near=0.06):
        self.f, self.cx, self.cy, self.near = focal, cx, cy, near
        self.set((0, 1.7, 0), 0, 0, 0)

    def set(self, pos, yaw=0.0, pitch=0.0, roll=0.0, focal=None):
        self.pos = np.array(pos, float)
        self.yaw, self.pitch, self.roll = yaw, pitch, roll
        if focal:
            self.f = focal
        self.O = rot_y(yaw) @ rot_x(-pitch)          # câmara -> mundo
        self.Mt = self.O                             # mundo -> câmara = O.T (usado como P @ O)
        return self

    # ---- transformações ----
    def to_cam(self, P):
        P = np.asarray(P, float)
        return (P - self.pos) @ self.O                # == (O.T @ (p - pos)) por linha

    def cam_to_screen(self, C):
        z = C[..., 2]
        zz = np.where(z > self.near, z, self.near)
        return self.cx + self.f * C[..., 0] / zz, self.cy - self.f * C[..., 1] / zz, z

    def project(self, P):
        C = self.to_cam(P)
        sx, sy, z = self.cam_to_screen(C)
        return sx, sy, z, z > self.near

    def pt(self, p):
        """Um ponto -> (x, y, z) ou None se estiver atrás da câmara."""
        C = self.to_cam(np.array(p, float)[None])[0]
        if C[2] <= self.near:
            return None
        return self.cx + self.f * C[0] / C[2], self.cy - self.f * C[1] / C[2], C[2]

    def scale_at(self, z):
        return self.f / max(z, self.near)

    # ---- desenho com recorte no plano próximo ----
    def _clip_seg(self, a, b):
        n = self.near
        if a[2] <= n and b[2] <= n:
            return None
        if a[2] < n:
            a = a + (b - a) * ((n - a[2]) / (b[2] - a[2]))
        elif b[2] < n:
            b = b + (a - b) * ((n - b[2]) / (a[2] - b[2]))
        return a, b

    def _scr(self, c):
        return self.cx + self.f * c[0] / c[2], self.cy - self.f * c[1] / c[2]

    def line(self, ctx, A, B, move=True):
        """Segmento 3D (devolve True se ficou algo à vista). Só cria o caminho; o stroke é de quem chama."""
        C = self.to_cam(np.array([A, B], float))
        r = self._clip_seg(C[0], C[1])
        if r is None:
            return False
        a, b = r
        ctx.move_to(*self._scr(a))
        ctx.line_to(*self._scr(b))
        return True

    def polyline(self, ctx, pts, closed=False):
        pts = list(pts)
        if closed:
            pts = pts + [pts[0]]
        C = self.to_cam(np.array(pts, float))
        any_ = False
        for i in range(len(C) - 1):
            r = self._clip_seg(C[i], C[i + 1])
            if r is None:
                continue
            a, b = r
            ctx.move_to(*self._scr(a))
            ctx.line_to(*self._scr(b))
            any_ = True
        return any_

    def poly(self, ctx, pts):
        """Polígono 3D recortado no plano próximo (Sutherland–Hodgman). Só cria o caminho."""
        C = list(self.to_cam(np.array(pts, float)))
        n = self.near
        out = []
        for i in range(len(C)):
            a, b = C[i], C[(i + 1) % len(C)]
            ina, inb = a[2] > n, b[2] > n
            if ina:
                out.append(a)
            if ina != inb:
                out.append(a + (b - a) * ((n - a[2]) / (b[2] - a[2])))
        if len(out) < 3:
            return False
        ctx.move_to(*self._scr(out[0]))
        for c in out[1:]:
            ctx.line_to(*self._scr(c))
        ctx.close_path()
        return True

    def billboard(self, foot, height_m=1.75, px_height=120.0):
        """Âncora (pés) no ecrã e fator de escala para desenhar um boneco 2D com `px_height` px de altura
        como se tivesse `height_m` metros naquele ponto do mundo. None se estiver atrás."""
        p = self.pt(foot)
        if p is None:
            return None
        x, y, z = p
        return x, y, self.f * height_m / z / px_height, z

    def horizon_y(self):
        """y do horizonte no ecrã (sem roll); muito acima/abaixo quando se olha a pique."""
        return self.cy - self.f * math.tan(self.pitch) if abs(self.pitch) < 1.45 else (
            -1e5 if self.pitch > 0 else 1e5)

    @contextlib.contextmanager
    def rolled(self, *ctxs):
        """Aplica o roll da câmara (rotação à volta do centro do ecrã) aos contextos dados."""
        for c in ctxs:
            c.save()
            c.translate(self.cx, self.cy)
            c.rotate(self.roll)
            c.translate(-self.cx, -self.cy)
        try:
            yield
        finally:
            for c in ctxs:
                c.restore()


# ---------- movimento de cabeça ----------
def _noise(t, seed, freqs=(0.37, 0.71, 1.13)):
    """Ruído suave (soma de senos com fases fixas), ~-1..1."""
    v = 0.0
    for i, fr in enumerate(freqs):
        v += math.sin(2 * math.pi * fr * t + seed * 1.7 + i * 2.1) / (i + 1)
    return v / 1.83


def head_motion(t, breath=1.0, rate=0.32, sway=1.0):
    """Respiração + balanço suave: devolve (dy m, dyaw rad, dpitch rad, droll rad).
    breath escala a respiração (3 = ofegante), rate = respirações por segundo."""
    b = math.sin(2 * math.pi * rate * t)
    dy = 0.012 * breath * b
    dp = 0.006 * breath * b + 0.006 * sway * _noise(t, 1)
    dyaw = 0.010 * sway * _noise(t, 2)
    droll = 0.012 * sway * _noise(t, 3)
    return dy, dyaw, dp, droll


def shake(t, amount, seed=0):
    """Tremor rápido (rad) para sustos e impactos; amount ~0.01..0.05."""
    if amount <= 0:
        return 0.0, 0.0, 0.0
    f = (13.0, 17.0, 23.0)
    return tuple(amount * _noise(t, seed + k, (f[k], f[(k + 1) % 3] * 1.3)) for k in range(3))


def step_bob(t, steps, depth=0.05, dur=0.18):
    """Solavanco de cada passo: devolve deslocamento vertical (m, negativo = desce) somando os passos
    em `steps` (lista de tempos) com um pequeno ressalto."""
    v = 0.0
    for s in steps:
        u = t - s
        if 0 <= u < dur * 2:
            v -= depth * math.sin(math.pi * min(1.0, u / dur)) * (1 if u < dur else 0)
            if u >= dur:
                v += depth * 0.25 * math.sin(math.pi * (u - dur) / dur)
    return v
