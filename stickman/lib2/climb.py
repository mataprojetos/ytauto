"""Estilo 2 (natural): trepar uma parede vertical com os bonecos 3D do `r3d` (#022 rock bottom).

`climb_pose(s, y0, wall_z)`: s = lances feitos (float). Em cada lance a bacia sobe `CLIMB_STEP` na primeira metade
(puxar) e na segunda metade uma mão vai à presa seguinte (2 lances acima) com o pé do lado oposto (como numa
escada: mão direita + pé esquerdo, depois mão esquerda + pé direito). Mãos sempre ao alcance do ombro, pés na
parede com os joelhos para a frente e um pouco abertos (rã). `slip` (0..1) = escorregão: a mão que ia agarrar
falha e esbraceja, os pés raspam (o deslocamento vertical do corpo inteiro passa-se em y0).

`spring_track(ts, ys, omega)`: seguimento criticamente amortecido (câmara que se atrasa nas quedas e alcança).
"""
import math

import numpy as np

from . import r3d

CLIMB_STEP = 0.32          # m por lance
HAND_OFF = 1.29            # altura da presa acabada de agarrar acima de y0 + STEP*(k-2)... (ver doc)
FOOT_OFF = 0.08
PEL_WALL = 0.30            # distância da bacia à parede


def configure(step=0.32):
    """Tamanho do lance (m). Lances maiores = menos lances para a mesma altura (subida mais calma): as mãos
    passam a ir de ~0,35 m abaixo do ombro (fim do puxão) a 0,55 m acima, e os pés vão mais alto."""
    global CLIMB_STEP, HAND_OFF, FOOT_OFF
    CLIMB_STEP = step
    hi = 0.50 if step <= 0.32 else 0.55
    HAND_OFF = hi + step + 0.47
    FOOT_OFF = 0.08 if step <= 0.32 else step - 0.10


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * u * (u * (u * 6 - 15) + 10)


def _jit(k, sd, a):
    """Pequena variação determinística por presa (as presas não ficam em fila)."""
    return a * math.sin(k * 12.9898 + sd * 78.233) * 0.5 + a * math.sin(k * 4.1 + sd) * 0.5


def pel_y(s, y0):
    k = math.floor(s)
    return y0 + CLIMB_STEP * (k + smooth(min(1.0, (s - k) / 0.5)))


def _limb(s, parity, frac0):
    """(índice do lance k em que o membro se mexeu por último, progresso w 0..1 desse movimento)."""
    k = parity + 2 * math.floor((s - parity) / 2)
    u = s - k
    w = max(0.0, min(1.0, (u - frac0) / (1.0 - frac0)))
    return k, w


def climb_pose(s, y0, wall_z, slip=None):
    py = pel_y(s, y0)
    x = 0.04 * math.sin(math.pi * s)
    pz = wall_z(x) - PEL_WALL
    c = math.cos(math.pi * s)
    pose = dict(pel=r3d.v(x, py, pz), yaw=0.0, lean=0.16, roll=0.05 * c, head=-0.38 - 0.05 * c)
    for side, sg, par in (("R", 1, 0), ("L", -1, 1)):
        k, w = _limb(s, par, 0.5)
        hx = sg * (0.23 + _jit(k, 1 + par, 0.05))
        hx0 = sg * (0.23 + _jit(k - 2, 1 + par, 0.05))
        y_new = y0 + HAND_OFF + CLIMB_STEP * k + _jit(k, 3 + par, 0.04)
        y_old = y0 + HAND_OFF + CLIMB_STEP * (k - 2) + _jit(k - 2, 3 + par, 0.04)
        e = smooth(w)
        hxw = hx0 + (hx - hx0) * e
        hy = y_old + (y_new - y_old) * e + 0.05 * math.sin(math.pi * w)
        hz = wall_z(hxw) - 0.05 - 0.16 * math.sin(math.pi * w)
        if slip is not None and w < 1.0 and w > 0.0:
            # a mão que ia agarrar falha: escorrega pela pedra e esbraceja
            f = min(1.0, slip)
            hy = y_old + (y_new - y_old) * e * (1 - f) + 0.10 * math.sin(slip * 14)
            hz = wall_z(hxw) - 0.08 - 0.30 * math.sin(math.pi * f)
            hxw = hxw + sg * 0.18 * math.sin(math.pi * f)
        pose["hand" + side] = r3d.v(hxw, hy, hz)
        # pé do lado oposto mexe-se com esta mão
        fs = "L" if side == "R" else "R"
        fsg = -sg
        kf, wf = _limb(s, par, 0.40)
        fx = fsg * (0.17 + _jit(kf, 5 + par, 0.03))
        fy_new = y0 + FOOT_OFF + CLIMB_STEP * kf
        fy_old = y0 + FOOT_OFF + CLIMB_STEP * (kf - 2)
        ef = smooth(wf)
        fy = fy_old + (fy_new - fy_old) * ef + 0.06 * math.sin(math.pi * wf)
        fz = wall_z(fx) - 0.10 - 0.18 * math.sin(math.pi * wf)
        if slip is not None:
            fz -= 0.06 * math.sin(math.pi * min(1.0, slip))
        pose["foot" + fs] = r3d.v(fx, fy, fz)
        # joelhos para a frente (parede) e um pouco para fora
        mid = (pose["pel"] + pose["foot" + fs]) / 2
        pose["knee_t" + fs] = mid + r3d.v(fsg * 0.30, 0.10, 0.35)
    if slip is not None:
        pose["head"] = -0.10
        pose["lean"] = 0.05
    return pose


def spring_track(ts, ys, omega=9.0):
    """Seguimento criticamente amortecido de ys(ts) (mesmo comprimento). Começa colado."""
    out = np.empty_like(ys)
    y, vy = float(ys[0]), 0.0
    out[0] = y
    for i in range(1, len(ts)):
        dt = ts[i] - ts[i - 1]
        target = ys[i]
        # integrador semi-implícito: a = w^2 (x* - x) - 2 w v
        a = omega * omega * (target - y) - 2 * omega * vy
        vy += a * dt
        y += vy * dt
        out[i] = y
    return out
