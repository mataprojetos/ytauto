"""Estilo 2 (natural): movimento. Ciclo de subida de escadas (transferência de peso, balanço dos braços,
inclinação do tronco, cabeça com atraso), poses de ação e utilitários de easing / mola.

`climb(s)` -> pose no referencial dos bonecos (ver stage.ground) para s = degraus subidos (float).
Cada pé pisa um degrau sim, um degrau não (perto = pares, longe = ímpares); o pé fica no degrau de
s=n-0.7 até n+0.5 e voa até n+2 com arco por cima do nariz do degrau seguinte.
"""
import math

from . import rig
from . import stage as _st
from .stage import RISE, RUN

HIP_H = 104.0
ANKLE_UP = 9.0


def ease_io(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = max(0.0, min(1.0, t))
    return t ** 3


def back_out(t, k=1.7):
    """Easing com 'overshoot' (passa um pouco e volta)."""
    t = max(0.0, min(1.0, t)) - 1
    return 1 + t * t * ((k + 1) * t + k)


def spring(t, freq=3.2, damp=5.0):
    """Resposta de mola a um degrau em t=0 (0 -> 1 com oscilação amortecida)."""
    if t <= 0:
        return 0.0
    return 1 - math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def wobble(t, freq=3.0, damp=4.0):
    """Abanão amortecido (0 em t=0, oscila e assenta em 0)."""
    if t <= 0:
        return 0.0
    return math.exp(-damp * t) * math.sin(2 * math.pi * freq * t)


def env(t, t0, a, h, r):
    """Envelope 0..1: sobe em [t0-a, t0], fica h, desce em r (para ações à volta de um impacto em t0)."""
    if t < t0 - a or t > t0 + h + r:
        return 0.0
    if t < t0:
        return ease_io((t - (t0 - a)) / a)
    if t < t0 + h:
        return 1.0
    return 1 - ease_io((t - t0 - h) / r)


def _foot(s, q, f, hold=0.0, stride=1, lift=34.0):
    """Tornozelo (mundo, ref. dos bonecos) e ângulo do pé para a paridade q (0 perto / 1 longe).
    stride=2: corrida a dois degraus de cada vez (cada pé avança 4 degraus por ciclo)."""
    k = stride
    n = q * k + 2 * k * math.floor((s - q * k + 0.7 * k) / (2 * k))
    ax_off = 14.0 if f > 0 else RUN - 14.0
    xa, ya = n * RUN + ax_off, -_st.lv(n) * RISE - ANKLE_UP
    if s < n + 0.5 * k:
        # apoio; no fim levanta o calcanhar (roda à volta da ponta)
        kk = ease_in(max(0.0, (s - (n + 0.15 * k)) / (0.35 * k)))
        tang = 0.55 * kk
        return (xa - 3 * kk * f, ya - 14 * kk), tang, n, 0.0
    w = (s - (n + 0.5 * k)) / (0.8 * k)
    xb, yb = (n + 2 * k) * RUN + ax_off, -_st.lv(n + 2 * k) * RISE - ANKLE_UP
    wx = ease_io(w)
    wy = 1 - (1 - w) ** 2.2
    x = xa + (xb - xa) * wx
    y = ya - 14 * (1 - w) + (yb - ya + 14) * wy - lift * k ** 0.6 * math.sin(math.pi * w)
    tang = 0.55 * (1 - ease_out(w * 2.5)) - 0.25 * math.sin(math.pi * min(1.0, w * 1.25))
    return (x, y), tang, n, w


def _level(v):
    """Altura contínua da subida (mínimo suave com o patamar do topo)."""
    if _st.TOP is None:
        return v
    k = 3.0
    d = (v - _st.TOP) * k
    return _st.TOP - (math.log1p(math.exp(-d)) if d > -30 else -d) / k


def climb(s, f=1, lean=0.20, arm_amp=0.62, sway=1.0, backward=False, stride=1):
    """Pose de subida para s degraus. f=-1 + backward=True = a subir de costas (virado para baixo).
    stride=2 = a correr dois degraus de cada vez (ciclo de 4 degraus, bacia a saltar mais, braços a bombear)."""
    k = stride
    px = (s + 0.55) * RUN + (10.0 if f > 0 else -10.0 + 0.0)
    if backward:
        px = (s + 0.55) * RUN - 4.0
    bob = 4.0 if k == 1 else 9.0
    py = -_level(s + 0.1) * RISE - HIP_H - bob * math.cos(2 * math.pi * (s + 0.1 * k) / k) * sway
    if backward:
        py -= 12.0
    (xn, yn), tn, _, wn = _foot(s, 0, f, stride=k)
    (xf, yf), tf, _, wf = _foot(s, 1, f, stride=k)
    th = math.pi * (s + 0.7 * k) / k
    c = math.cos(th)
    a_n = 0.12 - arm_amp * c
    a_f = 0.12 + arm_amp * c
    bend = 0.45 if k == 1 else 1.15
    hn = rig.arm(a_n, bend + 0.35 * max(0.0, -c) * arm_amp * 2)
    hf = rig.arm(a_f, bend + 0.35 * max(0.0, c) * arm_amp * 2)
    lam = lean + 0.035 * math.sin(2 * math.pi * (s + 0.1 * k) / k) * sway
    head = -0.6 * lean + 0.05 + 0.04 * math.sin(2 * math.pi * s / k - 1.1) * sway
    return rig.P(lean=lam, head=head, px=px, py=py,
                 hnx=hn[0], hny=hn[1], hfx=hf[0], hfy=hf[1],
                 fnx=(xn - px) * f, fny=yn - py, ffx=(xf - px) * f, ffy=yf - py,
                 tn=tn, tf=tf)


# ---------------------------------------------------------------- poses de ação (só o tronco e braços,
# relativas; misturam-se por cima do ciclo de subida com `rig.blend`)
def punch(side="n", k=1.0):
    """Soco direto: braço esticado em frente à altura do peito, o outro em guarda; tronco para a frente."""
    ext = rig.arm(1.45, 0.05)
    guard = rig.arm(0.35, 1.9)
    d = dict(lean=0.42, head=-0.30, fist_n=1.0, fist_f=1.0)
    if side == "n":
        d.update(hnx=ext[0], hny=ext[1], hfx=guard[0], hfy=guard[1])
    else:
        d.update(hfx=ext[0], hfy=ext[1], hnx=guard[0], hny=guard[1])
    return d


def windup(side="n"):
    back = rig.arm(-0.55, 1.6)
    guard = rig.arm(0.45, 1.7)
    d = dict(lean=0.10, head=-0.05, fist_n=1.0, fist_f=1.0)
    if side == "n":
        d.update(hnx=back[0], hny=back[1], hfx=guard[0], hfy=guard[1])
    else:
        d.update(hfx=back[0], hfy=back[1], hnx=guard[0], hny=guard[1])
    return d


def uppercut(side="n"):
    up = rig.arm(2.5, 0.35)
    guard = rig.arm(0.35, 1.9)
    d = dict(lean=0.05, head=-0.35, fist_n=1.0, fist_f=1.0)
    if side == "n":
        d.update(hnx=up[0], hny=up[1], hfx=guard[0], hfy=guard[1])
    else:
        d.update(hfx=up[0], hfy=up[1], hnx=guard[0], hny=guard[1])
    return d


def swat_start():
    """Mão de costas cruzada à frente do peito (antes de afastar)."""
    a = rig.arm(0.9, 2.1)
    return dict(lean=0.18, hnx=a[0] - 10, hny=a[1], head=-0.1)


def swat_end():
    """Mão aberta lançada para fora e para cima (afastar com as costas da mão)."""
    a = rig.arm(2.3, -0.2)
    return dict(lean=0.12, hnx=a[0], hny=a[1], head=0.05)


def push_hand():
    a = rig.arm(1.55, 0.0)
    return dict(lean=0.35, hnx=a[0], hny=a[1], head=-0.2)


def flex_burst():
    """Braços a abrir de golpe para os lados/cima (soltar-se de quem o agarra)."""
    a = rig.arm(2.4, -0.5)
    b = rig.arm(-2.0, 0.4)
    return dict(lean=-0.05, head=-0.25, hnx=a[0], hny=a[1], hfx=b[0], hfy=b[1], fist_n=1.0, fist_f=1.0)


def strain():
    """A fazer força contra quem o agarra: tronco muito inclinado, braços a puxar."""
    a = rig.arm(0.6, 1.4)
    b = rig.arm(-0.3, 1.2)
    return dict(lean=0.62, head=-0.55, hnx=a[0], hny=a[1], hfx=b[0], hfy=b[1], fist_n=1.0, fist_f=1.0)


def trip_fall():
    """Tropeção: tronco a cair para a frente, braços esticados para apanhar o degrau."""
    a = rig.arm(1.15, 0.15)
    b = rig.arm(1.0, 0.25)
    return dict(lean=1.05, head=-0.65, hnx=a[0], hny=a[1], hfx=b[0], hfy=b[1])


def look_up():
    return dict(head=-0.55, lean=-0.02)


def kick_leg(pose, k, high=0.0):
    """Pontapé frontal com a perna de perto: mistura o pé para a frente à altura da anca."""
    tgt = rig.leg(1.55 + 0.25 * high, 0.05)
    chamber = rig.leg(1.2, 1.9)
    out = dict(pose)
    if k <= 0:
        return out
    if k < 0.5:
        kk = ease_io(k / 0.5)
        x, y = chamber
        bx, by = pose["fnx"], pose["fny"]
        out["fnx"], out["fny"] = bx + (x - bx) * kk, by + (y - by) * kk
        out["tn"] = pose["tn"] * (1 - kk) - 0.2 * kk
    else:
        kk = ease_out((k - 0.5) / 0.5)
        x0, y0 = chamber
        out["fnx"], out["fny"] = x0 + (tgt[0] - x0) * kk, y0 + (tgt[1] - y0) * kk
        out["tn"] = -0.2 - 0.6 * kk
    out["lean"] = pose["lean"] * (1 - min(1, k * 1.5)) - 0.22 * min(1, k * 1.5)
    return out
