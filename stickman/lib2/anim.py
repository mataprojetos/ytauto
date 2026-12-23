"""Animação reutilizável do Estilo 2 (vinda do #025, usada no #026): poses completas, pistas de poses e câmara,
marcha que pára com os pés assentes, arcos de braço e verificação do movimento (`--check`).

- `norm_pose(p)`: pose com TODAS as chaves (joelhos explícitos) -> misturas sem saltos; `pmix(a, b, k)`.
- `PoseTrack([(t, pose), ...])`: poses-chave por pchip. `Curve([(t, valor), ...])`: escalar/vetor por pchip.
- `CamTrack([(t, pos, alvo, fov), ...])` -> `sets.look`.
- `Walk(pos_keys, yaw_keys, stride, t_start, t_stop)`: marcha (`topdown.Track`) com bacia 0,905 m; arranca e pára com os
  dois pés assentes e a pose parada usa os pés onde os passos os deixaram.
- `stand`, `shoulder`, `hang`, `swing` (mão de A para B por um arco à frente do ombro), `with_`.
- `Checker`: regista articulações por frame e `report(frames, cuts)` lista os maiores saltos e pés fora do alvo.
"""
import math

import numpy as np

from . import r3d, topdown as td, sets as S
from .r3d import v

DUR_MAX = 120.0


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def lerpv(a, b, k):
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * k


def stand(x, z, yaw, hip=0.925, stance=0.0, lean=0.02, head=0.06):
    f, r = r3d.basis(yaw)
    pel = v(x, hip, z)
    nb = pel + v(0, r3d.TORSO, 0)
    pose = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=head, head_yaw=0.0)
    for side, sg in (("R", 1), ("L", -1)):
        ft = pel + r * (0.10 * sg) + f * (stance * 0.5 * sg)
        ft[1] = 0.07
        pose["foot" + side] = ft
        pose["hand" + side] = nb - v(0, 0.58, 0) + r * ((r3d.SH_W + 0.05) * sg) + f * 0.03
    return pose


def shoulder(pose, side):
    f, r = r3d.basis(pose["yaw"])
    lean = pose.get("lean", 0.0)
    roll = pose.get("roll", 0.0)
    tu = r3d.norm(v(0, 1, 0) * math.cos(lean) + f * math.sin(lean) + r * math.sin(roll))
    nb = np.asarray(pose["pel"], float) + tu * r3d.TORSO
    sg = 1 if side == "R" else -1
    return nb - tu * 0.05 + r * (r3d.SH_W * sg)

POSE_KEYS = ("pel", "yaw", "lean", "roll", "head", "head_yaw", "footL", "footR", "handL", "handR", "knee_tL", "knee_tR")


def norm_pose(p):
    """Pose com TODAS as chaves (joelhos explícitos iguais ao pólo por omissão): misturas sem saltos."""
    q = {k: p[k] for k in p if k in POSE_KEYS}
    for k in ("lean", "roll", "head", "head_yaw"):
        q.setdefault(k, 0.0)
    f, r = r3d.basis(q["yaw"])
    pel = np.asarray(q["pel"], float)
    for side, sg in (("L", -1), ("R", 1)):
        if q.get("knee_t" + side) is None:
            hip = pel + r * (r3d.HIP_W * sg)
            foot = np.asarray(q["foot" + side], float)
            q["knee_t" + side] = (hip + foot) / 2 + (f + r * (0.12 * sg) + v(0, 0.1, 0)) * 0.3
    for k in POSE_KEYS:
        if k not in ("yaw", "lean", "roll", "head", "head_yaw"):
            q[k] = np.asarray(q[k], float)
    return q


def pmix(a, b, k):
    a, b = norm_pose(a), norm_pose(b)
    return {kk: a[kk] + (b[kk] - a[kk]) * k for kk in POSE_KEYS}


class PoseTrack:
    """Poses-chave interpoladas por pchip (todas as articulações contínuas, sem paragens nas chaves)."""

    def __init__(self, keys):
        from scipy.interpolate import PchipInterpolator
        keys = sorted(keys, key=lambda kk: kk[0])
        ps = [norm_pose(p) for _, p in keys]
        self.ts = np.array([kk[0] for kk in keys], float)
        self.fields = [(k, np.size(ps[0][k])) for k in POSE_KEYS]
        M = np.array([np.concatenate([np.atleast_1d(np.asarray(p[k], float)) for k, _ in self.fields]) for p in ps])
        self.P = PchipInterpolator(self.ts, M, axis=0) if len(keys) > 1 else None
        self.c = ps[0]

    def __call__(self, t):
        if self.P is None:
            return dict(self.c)
        x = self.P(min(max(t, self.ts[0]), self.ts[-1]))
        out, i = {}, 0
        for k, n in self.fields:
            out[k] = float(x[i]) if n == 1 else x[i:i + n].copy()
            i += n
        return out


class Curve:
    """Valor (escalar ou vetor) por chaves (t, valor), pchip."""

    def __init__(self, keys):
        from scipy.interpolate import PchipInterpolator
        keys = sorted(keys, key=lambda kk: kk[0])
        self.ts = np.array([kk[0] for kk in keys], float)
        self.vals = np.array([np.atleast_1d(np.asarray(kk[1], float)) for kk in keys])
        self.P = PchipInterpolator(self.ts, self.vals, axis=0) if len(keys) > 1 else None
        self.scalar = np.ndim(keys[0][1]) == 0

    def __call__(self, t):
        x = self.vals[0] if self.P is None else self.P(min(max(t, self.ts[0]), self.ts[-1]))
        return float(x[0]) if self.scalar else np.array(x, float)


class CamTrack:
    """Câmara por chaves (t, posição, alvo, campo)."""

    def __init__(self, keys, Hs=1920, W=1080):
        self.p = Curve([(k[0], k[1]) for k in keys])
        self.g = Curve([(k[0], k[2]) for k in keys])
        self.f = Curve([(k[0], k[3]) for k in keys])
        self.Hs, self.W = Hs, W

    def __call__(self, t, shake=None):
        p, g = self.p(t), self.g(t)
        if shake is not None:
            p = p + shake
        return S.look(p, g, fov=self.f(t), W=self.W, Hs=self.Hs)


class Walk(td.Track):
    """Marcha por um trajeto (chaves de posição e rumo); pára numa pose de pé igual à `stand` do vídeo.
    Bacia a 0,905 m e passada <= 0,66 m: a perna nunca precisa de mais do que mede (os pés não flutuam)."""

    def __init__(self, pos_keys, yaw_keys, stride=0.62, t_start=None, t_stop=None, t0=-1.0, t1=DUR_MAX, dt=1 / 400):
        super().__init__(pos_keys, yaw_keys, stride=stride, t0=t0, t1=t1, dt=dt)
        # arrancar/parar com os dois pés assentes (s = n + 0,5): passada ajustada ao comprimento do trajeto
        if t_start is not None or t_stop is not None:
            a = self.S(t_start) if t_start is not None else None
            b = self.S(t_stop) if t_stop is not None else None
            if a is not None and b is not None:
                n = max(1, round(b - a))
                self.s = (self.s - a) * (n / (b - a)) + 0.5
            elif a is not None:
                self.s = self.s - a + 0.5
            else:
                self.s = self.s - b + (round(b - 0.5) + 0.5)

    def feet(self, t, lift=0.12):
        s = self.S(t)

        def pos_of_s(m):
            return self.pos(self.t_of_s(m))

        def yaw_of_s(m):
            return self.yaw(self.t_of_s(m))
        fR, _ = td._foot_plant(pos_of_s, yaw_of_s, s, 0, lift)
        fL, _ = td._foot_plant(pos_of_s, yaw_of_s, s, 1, lift)
        return fL, fR

    def pose(self, t, hip=0.905, amp=0.20, lift=0.12, stop_v=0.30, head=0.06, lean=0.04):
        s = self.S(t)
        yaw = self.yaw(t)
        x, z = self.pos(t)
        k = ease(self.speed(t) / stop_v)
        fL, fR = self.feet(t, lift)
        st = stand(x, z, yaw, hip=0.905, lean=0.02, head=head)
        st["footL"], st["footR"] = fL, fR                      # parado: pés onde os passos os deixaram
        st["pel"] = v((fL[0] + fR[0]) / 2, st["pel"][1], (fL[2] + fR[2]) / 2)   # bacia entre os pés (alcance)
        st = norm_pose(st)
        if k <= 0.001:
            return st
        pose = dict(yaw=yaw, lean=lean, roll=0.0, head=head, head_yaw=0.0, footL=fL, footR=fR)
        pel = v(x, hip + 0.022 * math.cos(2 * math.pi * s), z)
        pose["pel"] = pel
        td._arms(pose, pel, yaw, s, amp)
        return pmix(st, pose, k)



def hang(pose, side, fwd=0.03, out=0.05, down=0.58):
    """Braço caído ao lado do corpo (mão relativa ao ombro da própria pose)."""
    f, r = r3d.basis(pose["yaw"])
    sg = 1 if side == "R" else -1
    return shoulder(pose, side) + v(0, -down, 0) + f * fwd + r * (out * sg)


def swing(q, side, a, b, k, ctrl=0.55):
    """Mão de a para b por um arco à frente do ombro (Bézier relativa ao ombro da pose q): o braço sobe pela frente
    como um braço real e a mão nunca passa rente ao ombro (aí o cotovelo dava um salto)."""
    f, r = r3d.basis(q["yaw"])
    sh = shoulder(q, side)
    A, Bv = np.asarray(a, float) - sh, np.asarray(b, float) - sh
    C = f * ctrl + (A + Bv) * 0.15
    k = clamp(k)
    return sh + A * (1 - k) ** 2 + C * 2 * k * (1 - k) + Bv * k * k


def with_(pose, **kw):
    q = dict(pose)
    q.update(kw)
    return q


