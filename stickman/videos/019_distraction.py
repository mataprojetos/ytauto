"""Stickman #019 · "DISCIPLINE vs DISTRACTION" — primeiro vídeo do ESTILO 2 (natural), `lib2/`.

A DISCIPLINE (boneco branco) sobe uma escadaria infinita num palácio escuro. Uns degraus acima, a DISTRACTION
(roxo) sobe de costas e atira-lhe uma tentação nova a cada 2 batidas da X-COOL; a Discipline rebenta/afasta cada
uma sem parar de subir (tropeça na cama e continua). 13,25-14,6 s a Distraction junta tudo numa onda gigante
(pausa da música, quase parado); DROP 14,70 s: a Discipline atravessa a onda e rebenta uma tentação por batida;
~30 s a Distraction salta-lhe em cima e é atirada escadas abaixo; luz dourada; a Distraction reaparece no topo e o
último frame é o frame 0 (loop).

X-COOL a começar no 0 (drop da música 14,69 s). Sem áudio no ficheiro final.

    python3 stickman/videos/019_distraction.py                    # -> out/distraction_v1.mp4 + preview + folha
    python3 stickman/videos/019_distraction.py --frames 1.0,2.3 --dump DIR
"""
import argparse
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from lib.core import FPS, H, W, clamp, ensure_font, lerp, pchip, ramp  # noqa: E402
from lib.fx import add_grain  # noqa: E402
from lib2 import motion as M  # noqa: E402
from lib2 import props as PR  # noqa: E402
from lib2 import rig  # noqa: E402
from lib2 import stage as ST  # noqa: E402
from lib2.stage import RISE, RUN  # noqa: E402

ROOT = os.path.join(HERE, "..")
VER = "distraction_v1"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")
HANDLE = "@ThePsychArena"
BG = os.environ.get("BG", "palace")

BPM = 82.6
PER = 60.0 / BPM
DROP = 14.70
DUR = DROP + 33 * PER          # 38,67 s (fecha numa batida)
NFR = int(round(DUR * FPS))
DUR = NFR / FPS


def beat(k):
    return DROP + k * PER


GIRL1 = dict(rig.WHITE, light=(1.0, 0.86, 0.88), dark=(0.70, 0.50, 0.58), ponytail=True,
             dress=(0.90, 0.28, 0.52), hair=(0.30, 0.18, 0.14))
GIRL2 = dict(rig.WHITE, light=(0.98, 0.88, 0.78), dark=(0.66, 0.52, 0.44), ponytail=True,
             dress=(0.30, 0.65, 0.95), hair=(0.85, 0.65, 0.30))
DIST = dict(rig.RED, eyes=True, eye=(1.0, 0.92, 0.55))

# ---------------------------------------------------------------- velocidade da subida (degraus/s)
BASE_V = 2.45
SPEED_KEYS = [(0.0, BASE_V), (6.55, BASE_V), (6.75, 0.5), (7.25, 0.9), (7.6, BASE_V),
              (10.25, BASE_V), (10.6, 0.55), (11.75, 0.45), (11.95, BASE_V * 1.15), (12.6, BASE_V),
              (13.2, BASE_V), (13.6, 0.35), (14.45, 0.15), (14.62, 1.0), (14.9, BASE_V * 1.25),
              (16.0, BASE_V * 1.1), (29.6, BASE_V * 1.1), (30.4, 0.6), (31.0, 0.5), (31.6, BASE_V),
              (DUR, BASE_V)]
_vf = pchip(SPEED_KEYS)
_tt = np.linspace(0, DUR, 4001)
_vv = np.array([_vf(t) for t in _tt])
_raw = np.concatenate([[0], np.cumsum((_vv[1:] + _vv[:-1]) / 2 * np.diff(_tt))])
S0 = 40.0
S_END = 2 * round(_raw[-1] / 2)
_raw *= S_END / _raw[-1]


def S(t):
    """Degraus subidos pela Discipline (s(DUR) - s(0) é par -> o ciclo da passada fecha no loop)."""
    return S0 + float(np.interp(t % DUR, _tt, _raw))


GAP = 5.0


# ---------------------------------------------------------------- eventos (tentações)
def _ev(kind, k, act, side="n", **kw):
    d = dict(kind=kind, th=beat(k), act=act, side=side)
    d.update(kw)
    return d


EVENTS = [
    _ev("phone", -19, "swat", tr=0.35),
    _ev("tv", -17, "punch", side="n"),
    _ev("burger", -15, "kick"),
    _ev("controller", -13, "upper", side="f"),
    _ev("bed", -11, "trip"),
    _ev("girls", -9, "free"),
    _ev("door", -7, "kick"),
    _ev("ghosts", -5, "burst"),
    _ev("slot", -3, "punch", side="f"),
    _ev("wave", 0, "upper", side="n"),
    # depois do drop: uma por batida
    _ev("drinks", 1, "kick"),
    _ev("cart", 2, "kick"),
    _ev("hearts", 3, "punch", side="n"),
    _ev("likes", 4, "swat"),
    _ev("phone", 5, "punch", side="f"),
    _ev("tv", 6, "kick"),
    _ev("controller", 7, "punch", side="n"),
    _ev("burger", 8, "upper", side="f"),
    _ev("slot", 9, "kick"),
    _ev("hearts", 10, "swat"),
    _ev("ghosts2", 11, "burst"),
    _ev("drinks", 12, "punch", side="n"),
    _ev("cart", 13, "kick"),
    _ev("phone", 14, "swat"),
    _ev("likes", 15, "punch", side="f"),
    _ev("controller", 16, "kick"),
    _ev("tv", 17, "punch", side="n"),
    _ev("burger", 18, "punch", side="f"),
    _ev("jump", 21, "throw"),
]
for i, e in enumerate(EVENTS):
    e["id"] = i
    if "tr" not in e:
        lead = 0.62 if e["th"] < DROP else 0.48
        e["tr"] = e["th"] - lead
    e["throw"] = e["kind"] in ("phone", "tv", "burger", "controller", "slot", "drinks", "hearts", "likes")


def near_events(t, a=1.6, b=2.2):
    out = []
    for e in EVENTS:
        for off in (0.0, DUR, -DUR):
            th = e["th"] + off
            if th - a - 1.0 <= t <= th + b:
                ee = dict(e)
                ee["th"], ee["tr"] = th, e["tr"] + off
                out.append(ee)
    return out


# ---------------------------------------------------------------- poses
def disc_base(t):
    return M.climb(S(t))


def _strike(p, t, e):
    th, act, side = e["th"], e["act"], e["side"]
    if act in ("punch", "upper"):
        k_pre = ramp(t, th - 0.26, th - 0.11) * (1 - ramp(t, th - 0.11, th - 0.02))
        k_hit = M.back_out((t - (th - 0.11)) / 0.11) if t >= th - 0.11 else 0.0
        k_hit *= 1 - ramp(t, th + 0.14, th + 0.42)
        p = rig.blend(p, M.windup(side), k_pre)
        p = rig.blend(p, M.punch(side) if act == "punch" else M.uppercut(side), k_hit)
        p["head"] += 0.08 * M.wobble(t - th, 4.0, 6.0)
    elif act == "swat":
        k_pre = ramp(t, th - 0.28, th - 0.10) * (1 - ramp(t, th - 0.10, th))
        k_hit = (M.back_out((t - (th - 0.10)) / 0.12) if t >= th - 0.10 else 0.0) * (1 - ramp(t, th + 0.18, th + 0.5))
        p = rig.blend(p, M.swat_start(), k_pre)
        p = rig.blend(p, M.swat_end(), k_hit)
    elif act == "kick":
        if th - 0.24 <= t <= th + 0.45:
            if t < th:
                k = (t - (th - 0.24)) / 0.24
            elif t < th + 0.1:
                k = 1.0
            else:
                k = 1 - (t - th - 0.1) / 0.35
                k = 0.5 + 0.5 * k if k > 0 else 0.0
                k = max(0.0, k) if t < th + 0.45 else 0.0
            p = M.kick_leg(p, k)
            g = rig.arm(0.5, 1.7)
            p = rig.blend(p, dict(hnx=g[0], hny=g[1], hfx=g[0] - 6, hfy=g[1], fist_n=1, fist_f=1),
                          ramp(t, th - 0.24, th - 0.1) * (1 - ramp(t, th + 0.15, th + 0.45)))
    elif act == "trip":
        k = ramp(t, th - 0.02, th + 0.14) * (1 - ramp(t, th + 0.42, th + 0.85))
        p = rig.blend(p, M.trip_fall(), k)
        p["py"] += 22 * k
    elif act == "free":
        # puxado pelo braço (raparigas) e depois solta-se com um esticão
        tg = th - 0.9
        k = ramp(t, tg, tg + 0.15) * (1 - ramp(t, th - 0.05, th + 0.02))
        a = rig.arm(1.35, 0.1)
        p = rig.blend(p, dict(hnx=a[0] + 6 * math.sin(t * 9), hny=a[1], lean=0.02, head=-0.1), k)
        k2 = ramp(t, th - 0.05, th + 0.05) * (1 - ramp(t, th + 0.3, th + 0.6))
        p = rig.blend(p, M.flex_burst(), k2)
    elif act == "burst":
        tg = th - 1.15
        k = ramp(t, tg, tg + 0.2) * (1 - ramp(t, th - 0.06, th))
        p = rig.blend(p, M.strain(), k)
        p["py"] += 6 * k * abs(math.sin(t * 7))
        k2 = ramp(t, th - 0.06, th + 0.04) * (1 - ramp(t, th + 0.3, th + 0.6))
        p = rig.blend(p, M.flex_burst(), k2)
    elif act == "throw":
        # agarra a Distraction no ar e atira-a por cima do ombro (escadas abaixo)
        k = ramp(t, th - 0.35, th - 0.05) * (1 - ramp(t, th + 0.35, th + 0.75))
        up = rig.arm(2.6, 0.4)
        p = rig.blend(p, dict(hnx=up[0], hny=up[1], hfx=up[0] - 10, hfy=up[1] + 6, lean=0.25, head=-0.4,
                              fist_n=1, fist_f=1), k)
        k2 = ramp(t, th + 0.05, th + 0.3) * (1 - ramp(t, th + 0.45, th + 0.9))
        back = rig.arm(-2.4, 0.3)
        p = rig.blend(p, dict(hnx=back[0], hny=back[1], hfx=back[0], hfy=back[1] + 8, lean=-0.25, head=-0.2), k2)
    return p


def wave_pose(p, t):
    """Antes do drop: quase parado, olha para cima e prepara-se (agacha) para saltar contra a onda."""
    k = ramp(t, 13.2, 13.7) * (1 - ramp(t, DROP + 0.1, DROP + 0.5))
    p = rig.blend(p, M.look_up(), k)
    kc = ramp(t, 14.05, 14.55) * (1 - ramp(t, DROP - 0.06, DROP + 0.02))
    p["py"] += 18 * kc
    p["lean"] += 0.25 * kc
    return p


def disc_pose(t):
    p = disc_base(t)
    p = wave_pose(p, t)
    for e in near_events(t):
        p = _strike(p, t, e)
    return p


def dist_s(t):
    return S(t) + GAP


JUMP = [e for e in EVENTS if e["kind"] == "jump"][0]
T_BACK = DUR - 3.05


def jump_ev(t):
    if JUMP["th"] - 1.3 <= t <= T_BACK + 0.25:
        return JUMP
    return None


def dist_state(t):
    """Pose da Distraction + escala/alpha + se está visível."""
    s = dist_s(t)
    p = M.climb(s, f=-1, backward=True, lean=-0.06, arm_amp=0.25, sway=0.6)
    # mãos na cintura por omissão (troça), a abanar ao ritmo
    akimbo = dict(hnx=18, hny=40, hfx=12, hfy=42)
    p = rig.blend(p, akimbo, 0.65)
    p["head"] += 0.10 * math.sin(2 * math.pi * t / PER)
    sc, alpha, vis = 1.0, 1.0, True
    for e in near_events(t, 1.2, 0.6):
        if not e["throw"] and e["kind"] not in ("girls", "door", "bed", "ghosts", "ghosts2", "cart", "wave"):
            continue
        tr = e["tr"]
        k_w = ramp(t, tr - 0.30, tr - 0.06) * (1 - ramp(t, tr - 0.06, tr))
        k_r = ramp(t, tr - 0.06, tr + 0.04) * (1 - ramp(t, tr + 0.22, tr + 0.5))
        wu = rig.arm(-2.5, 1.0)
        rl = rig.arm(1.25, 0.15)
        p = rig.blend(p, dict(hnx=wu[0], hny=wu[1], lean=-0.22, head=-0.1), k_w)
        p = rig.blend(p, dict(hnx=rl[0], hny=rl[1], lean=0.32, head=0.15), k_r)
    # onda: braços no ar a juntar tudo
    kw = ramp(t, 13.1, 13.5) * (1 - ramp(t, DROP, DROP + 0.4))
    up = rig.arm(2.9, 0.2)
    up2 = rig.arm(-2.8, -0.2)
    p = rig.blend(p, dict(hnx=up[0], hny=up[1], hfx=up2[0], hfy=up2[1], lean=-0.15, head=-0.25), kw)
    je = jump_ev(t)
    if je is not None:
        th = je["th"]
        t0 = th - 0.75
        if t >= t0 - 0.5:
            # zangada (bate o pé) e depois salta
            kz = ramp(t, t0 - 0.5, t0 - 0.35) * (1 - ramp(t, t0 - 0.1, t0))
            fists = rig.arm(0.2, 2.2)
            p = rig.blend(p, dict(hnx=fists[0], hny=fists[1], hfx=fists[0], hfy=fists[1], fist_n=1, fist_f=1,
                                  lean=0.3), kz)
            p["py"] += 8 * kz * abs(math.sin(t * 20))
        if t >= t0:
            p = dist_jump(t, je, p)
            if p is None:
                vis = False
                p = M.climb(s, f=-1, backward=True)
    # reaparecer no topo (loop)
    t_back = T_BACK
    if je is not None and t > je["th"]:
        if t >= t_back:
            vis = True
            p = M.climb(s, f=-1, backward=True, lean=-0.06, arm_amp=0.25, sway=0.6)
            p = rig.blend(p, akimbo, 0.65)
            sc = M.back_out((t - t_back) / 0.25, 2.2)
            alpha = clamp((t - t_back) / 0.12)
    return p, sc, alpha, vis


def dist_jump(t, e, p_idle):
    """Salto sobre a Discipline (t0 -> th), agarrada e atirada por cima do ombro, rebola escadas abaixo."""
    th = e["th"]
    t0 = th - 0.75
    dp = disc_pose(th)
    Jd = rig.solve(dp, 1)
    grab = ((Jd["hn"][0] + Jd["hf"][0]) / 2, (Jd["hn"][1] + Jd["hf"][1]) / 2)
    if t < th:
        u = (t - t0) / (th - t0)
        a = (p_idle["px"], p_idle["py"])
        b = (grab[0] + 20, grab[1] + 55)
        uu = M.ease_io(u)
        x = lerp(a[0], b[0], uu)
        y = lerp(a[1], b[1], uu) - 170 * math.sin(math.pi * min(1.0, u * 1.1))
        ext = rig.arm(2.2, 0.1)
        p = rig.P(px=x, py=y, lean=0.6 * u, head=0.1, hnx=ext[0], hny=ext[1], hfx=ext[0] - 8, hfy=ext[1] + 6,
                  fnx=-20, fny=95, ffx=-38, ffy=80, tn=0.6, tf=0.6, fist_n=1, fist_f=1)
        p["rot"] = 0.5 * u
        return p
    # por cima do ombro: roda à volta das mãos da Discipline
    t1 = th + 0.42
    if t < t1:
        u = M.ease_io((t - th) / (t1 - th))
        Jn = rig.solve(disc_pose(t), 1)
        c = ((Jn["hn"][0] + Jn["hf"][0]) / 2, (Jn["hn"][1] + Jn["hf"][1]) / 2)
        ang = lerp(0.5, -2.9, u)
        r = 70
        x = c[0] + r * math.sin(ang) * 0.6 - 40 * u
        y = c[1] - r * math.cos(ang) * 0.4 + 60
        p = rig.P(px=x, py=y, lean=0.0, head=0.2, hnx=20, hny=-40, hfx=-20, hfy=-30,
                  fnx=30, fny=90, ffx=-25, ffy=100)
        p["rot"] = lerp(0.5, -3.6, u)
        return p
    # a rebolar escadas abaixo
    dt = t - t1
    if dt > 2.6:
        return None
    Jn = rig.solve(disc_pose(t1), 1)
    x0, y0 = Jn["pel"][0] - 90, Jn["pel"][1] + 40
    x = x0 - 330 * dt - 60 * dt * dt
    gy = ST.ground(x) - 70
    bounce = abs(math.sin(dt * 9.0)) * 60 * math.exp(-0.4 * dt)
    y = min(y0 + 500 * dt * dt, gy) - bounce if dt < 0.35 else gy - bounce
    p = rig.P(px=x, py=y, lean=0.0, head=0.3, hnx=30, hny=-30, hfx=-30, hfy=20,
              fnx=40, fny=60, ffx=-40, ffy=80, tn=0.5, tf=-0.4)
    p["rot"] = -3.6 - 9.5 * dt
    return p


# ---------------------------------------------------------------- objetos
SHARD_COLS = dict(
    phone=[(0.1, 0.1, 0.12), (0.45, 0.62, 0.95), (1, 1, 1)],
    tv=[(0.15, 0.15, 0.18), (0.85, 0.9, 1.0), (0.85, 0.35, 0.25), (1, 1, 1)],
    burger=[(0.92, 0.62, 0.30), (0.45, 0.80, 0.30), (1.0, 0.80, 0.2), (0.45, 0.24, 0.14), (1.0, 0.82, 0.3)],
    controller=[(0.25, 0.27, 0.34), (0.95, 0.3, 0.3), (0.3, 0.6, 1.0), (0.3, 0.85, 0.45)],
    slot=[(0.85, 0.15, 0.22), (1.0, 0.85, 0.4), (1.0, 0.80, 0.25), (0.98, 0.96, 0.9)],
    drinks=[(0.20, 0.55, 0.25), (0.70, 0.40, 0.10), (0.85, 0.88, 0.92), (0.55, 0.36, 0.22)],
    hearts=[(0.96, 0.25, 0.40), (1.0, 0.6, 0.7), (1, 1, 1)],
    likes=[(0.96, 0.25, 0.40), (1, 1, 1)],
    door=[(0.55, 0.36, 0.22), (0.42, 0.28, 0.18), (0.30, 0.18, 0.10)],
    cart=[(0.82, 0.84, 0.9), (0.95, 0.15, 0.2), (0.35, 0.65, 0.95)],
)
TARGET = dict(punch=(78, -78), upper=(62, -118), swat=(58, -92), kick=(96, -18))


def dist_hand(t):
    p, sc, al, vis = dist_state(t)
    J = rig.solve(p, -1)
    return J["hn"]


BIG = dict(tv=92, slot=60, drinks=48, burger=50, controller=58, phone=14)


def target_pt(e):
    b = disc_base(e["th"])
    dx, dy = TARGET.get(e["act"], (80, -70))
    dx += BIG.get(e["kind"], 0)
    return b["px"] + dx, b["py"] + dy


def draw_prop(ctx, kind, t, a=1.0, **kw):
    if kind == "phone":
        PR.phone(ctx, t, kw.get("vib", 1.0), a)
    elif kind == "tv":
        PR.tv(ctx, t, kw.get("count", 5), a, kw.get("crack", 0.0))
    elif kind == "burger":
        ctx.save(); ctx.translate(-28, 0); ctx.scale(0.8, 0.8); PR.burger(ctx, a, kw.get("sep", 0.0)); ctx.restore()
        ctx.save(); ctx.translate(46, 10); ctx.scale(0.75, 0.75); ctx.rotate(0.2); PR.fries(ctx, a); ctx.restore()
    elif kind == "controller":
        PR.controller(ctx, t, a)
    elif kind == "slot":
        ctx.save(); ctx.scale(0.72, 0.72); PR.slot(ctx, t, a, kw.get("spin", 0.0)); ctx.restore()
    elif kind == "drinks":
        ctx.save(); ctx.scale(0.75, 0.75); PR.drinks(ctx, t, a, kw.get("tip", 0.0)); ctx.restore()
    elif kind == "hearts":
        PR.heart(ctx, 1.0, a)
    elif kind == "likes":
        PR.like_bubble(ctx, kw.get("label", "+1.2K"), a)
    elif kind == "cart":
        ctx.save(); ctx.scale(0.8, 0.8); PR.cart(ctx, t, a, kw.get("wheel", 0.0)); ctx.restore()


def _shards(e, n=22, **kw):
    return PR.Shards(1000 + e["id"] * 7, n, SHARD_COLS.get(e["kind"], [(1, 1, 1)]), **kw)


def draw_thrown(ctx, t, e, front):
    """Objeto atirado da mão da Distraction até à Discipline; rebenta/voa no impacto."""
    tr, th = e["tr"], e["th"]
    kind = e["kind"]
    if t < tr - 0.32 or t > th + 1.6:
        return
    tgt = target_pt(e)
    if kind in ("hearts", "likes"):
        _draw_swarm(ctx, t, e, tgt, front)
        return
    if t < tr:
        if front:
            return
        # na mão (aparece com um "pop" roxo)
        hx, hy = dist_hand(t)
        k = M.back_out((t - (tr - 0.32)) / 0.18)
        if t - (tr - 0.32) < 0.3:
            PR.smoke_puff(ctx, hx, hy, t - (tr - 0.32), size=0.5, dur=0.3, seed=e["id"])
        ctx.save()
        PR.place(ctx, hx, hy - 10, 0.55 * k, -0.3)
        draw_prop(ctx, kind, t)
        ctx.restore()
        return
    if t < th:
        if not front:
            return
        st = dist_hand(tr)
        u = (t - tr) / (th - tr)
        x = lerp(st[0], tgt[0], u)
        y = lerp(st[1], tgt[1], u) - 110 * 4 * u * (1 - u)
        sc = lerp(0.55, 0.95, M.ease_out(u))
        rot = -0.3 + (2 * math.pi if kind in ("phone", "controller") else 0.6) * u
        ctx.save()
        PR.place(ctx, x, y, sc, rot)
        draw_prop(ctx, kind, t, vib=1.0, count=5 - int(u * 2))
        ctx.restore()
        return
    if not front:
        return
    dt = t - th
    PR.impact(ctx, tgt[0], tgt[1], dt, 1.0, seed=e["id"])
    if kind == "phone" and e["act"] == "swat":
        # afastado com as costas da mão: voa a rodar para trás
        x = tgt[0] - 600 * dt
        y = tgt[1] - 520 * dt + 900 * dt * dt
        ctx.save()
        PR.place(ctx, x, y, 0.95, 8 * dt)
        draw_prop(ctx, kind, t, vib=0.0)
        ctx.restore()
        return
    if kind == "burger":
        _shards(e, 26, size=(6, 14)).draw(ctx, tgt[0], tgt[1], dt)
        if dt < 0.5:
            ctx.save()
            PR.place(ctx, tgt[0] + 80 * dt, tgt[1] - 200 * dt + 600 * dt * dt, 0.95, 1.5 * dt)
            draw_prop(ctx, kind, t, a=1 - dt / 0.5, sep=1 + 4 * dt)
            ctx.restore()
        return
    if kind == "tv" and dt < 0.08:
        ctx.save()
        PR.place(ctx, tgt[0] + 10, tgt[1], 0.95, 0.1)
        draw_prop(ctx, kind, t, count=3, crack=1.0)
        ctx.restore()
    if kind == "slot":
        _coins(ctx, tgt[0], tgt[1], dt, e["id"], n=16)
    _shards(e, 30 if kind in ("tv", "slot", "drinks") else 22).draw(ctx, tgt[0], tgt[1], dt)


def _coins(ctx, x, y, dt, seed, n=14, up=1.0):
    rnd = random.Random(seed * 3 + 1)
    for i in range(n):
        vx = rnd.uniform(-380, 380)
        vy = rnd.uniform(-720, -300) * up
        life = rnd.uniform(0.9, 1.4)
        if dt > life:
            continue
        px = x + vx * dt
        py = y + vy * dt + 0.5 * 1600 * dt * dt
        PR.coin(ctx, px, py, 9, dt * 14 + i, a=1 - max(0, (dt - life * 0.7) / (life * 0.3)))


def _draw_swarm(ctx, t, e, tgt, front):
    """Corações / balões de 'like' em enxame, rebentam um a um quando chegam."""
    tr, th = e["tr"], e["th"]
    rnd = random.Random(e["id"])
    n = 6 if e["kind"] == "hearts" else 3
    for i in range(n):
        off = (i - 1) * 0.07
        t_hit = th + off
        st = dist_hand(tr)
        ox, oy = rnd.uniform(-40, 40), rnd.uniform(-50, 50)
        if t < tr:
            continue
        if not front:
            continue
        if t < t_hit:
            u = clamp((t - tr) / (t_hit - tr))
            x = lerp(st[0] + ox * 0.3, tgt[0] + ox, u)
            y = lerp(st[1], tgt[1] + oy, u) - 90 * 4 * u * (1 - u) + 12 * math.sin(t * 9 + i)
            ctx.save()
            PR.place(ctx, x, y, lerp(0.5, 1.0, u), 0.25 * math.sin(t * 6 + i))
            if e["kind"] == "hearts":
                draw_prop(ctx, "hearts", t)
            else:
                draw_prop(ctx, "likes", t, label=["+1.2K", "+99", "+5K"][i % 3])
            ctx.restore()
        else:
            dt = t - t_hit
            x, y = tgt[0] + ox, tgt[1] + oy
            if dt < 0.12:
                ctx.save()
                PR.place(ctx, x, y, 1.0 + 2.5 * dt, 0)
                draw_prop(ctx, e["kind"], t, a=1 - dt / 0.12)
                ctx.restore()
            PR.Shards(e["id"] * 31 + i, 8, SHARD_COLS["hearts"], size=(4, 9), speed=(200, 420),
                      spread=(-math.pi, math.pi), grav=900, life=0.6).draw(ctx, x, y, dt)


def draw_ground_obj(ctx, t, e, front):
    """Objetos que chegam pelo chão: cama (escorrega), porta (nasce do degrau), carrinho (rola)."""
    kind, th = e["kind"], e["th"]
    b = disc_base(th)
    if kind == "bed":
        # escorrega escadas abaixo desde a Distraction, passa-lhe por baixo dos pés (tropeça) e continua
        if t < th - 1.3 or t > th + 1.3 or front:
            return
        x_hit = b["px"] + 70
        x = x_hit - 520 * (t - th)
        gy = ST.ground(x + 100)
        hop = abs(math.sin((t - th) * 16)) * 10
        ctx.save()
        PR.place(ctx, x, gy - 38 - hop, 0.72, -math.atan2(RISE, RUN) * 0.55)
        PR.bed(ctx, t, 1.0)
        ctx.restore()
        return
    if kind == "cart":
        if t < th - 1.0 or t > th + 1.4 or not front:
            return
        x_hit = b["px"] + 105
        if t < th:
            x = x_hit + 600 * (th - t)
            gy = ST.ground(x) - 40 - abs(math.sin(t * 15)) * 12
            rot = -0.6
            ctx.save()
            PR.place(ctx, x, gy, 1.0, rot)
            draw_prop(ctx, "cart", t, wheel=t * 20)
            ctx.restore()
        else:
            dt = t - th
            x = x_hit + 250 * dt
            y = ST.ground(x_hit) - 40 - 700 * dt + 1300 * dt * dt
            PR.impact(ctx, x_hit - 10, ST.ground(x_hit) - 40, dt, 1.0, seed=e["id"])
            ctx.save()
            PR.place(ctx, x, y, 1.0, -0.6 + 7 * dt)
            draw_prop(ctx, "cart", t, wheel=t * 20, a=clamp(1.3 - dt))
            ctx.restore()
            _shards(e, 14).draw(ctx, x_hit, ST.ground(x_hit) - 50, dt)
        return
    if kind == "door":
        if t < th - 1.0 or t > th + 1.5:
            return
        n = math.floor(b["px"] / RUN) + 1
        x = (n + 0.6) * RUN
        gy = -n * RISE
        if t < th + 0.05:
            if front:
                return
            grow = M.back_out((t - (th - 1.0)) / 0.25)
            open_k = ramp(t, th - 0.72, th - 0.45) * (1 - ramp(t, th - 0.06, th))
            ctx.save()
            ctx.translate(x, gy)
            ctx.scale(1.0, max(0.01, grow))
            PR.door(ctx, t, open_k, 1.0)
            ctx.restore()
        else:
            if not front:
                return
            dt = t - th
            PR.impact(ctx, x - 40, gy - 90, dt, 1.2, seed=e["id"])
            PR.Shards(e["id"] * 5, 34, SHARD_COLS["door"], size=(10, 26), speed=(250, 700),
                      spread=(-2.2, 0.2), life=1.4).draw(ctx, x, gy - 100, dt)
        return


def draw_slot_land(ctx, t, e, front):
    """A slot machine aterra no degrau à frente a cuspir moedas antes do soco (antes do drop)."""
    pass


def draw_girls(ctx, t, e):
    th = e["th"]
    tg = th - 1.25
    if t < tg or t > th + 0.5:
        return
    b = disc_base(t)
    J = rig.solve(disc_pose(t), 1)
    hand = J["hn"]
    for i, (style, dn) in enumerate(((GIRL1, 1.6), (GIRL2, 2.9))):
        s = S(t) + dn + 0.0
        p = M.climb(s, f=-1, backward=True, lean=-0.05, arm_amp=0.2)
        a_in = clamp((t - tg) / 0.15)
        if t < tg + 0.3:
            PR.smoke_puff(ctx, p["px"], p["py"] - 40, t - tg, size=0.8, dur=0.45, seed=i + 7)
        kpull = ramp(t, th - 0.95, th - 0.8) * (1 - ramp(t, th - 0.02, th + 0.05))
        p["lean"] = lerp(p["lean"], -0.45, kpull)
        # mão perto agarra a mão dele (a 2.ª agarra o braço da 1.ª: cadeia)
        Jg = rig.solve(p, -1)
        tgt = hand if i == 0 else first_hand
        if kpull > 0:
            sh = Jg["sh"]
            lam = p["lean"]
            dx, dy = (tgt[0] - sh[0]) * -1, tgt[1] - sh[1]
            c, sn = math.cos(-lam), math.sin(-lam)
            lx, ly = c * dx - sn * dy, sn * dx + c * dy
            # referencial do tronco: x = frente, y = baixo
            p = rig.blend(p, dict(hnx=lx, hny=ly), kpull)
            p = rig.blend(p, dict(hfx=10, hfy=60), kpull)
        Jg = rig.solve(p, -1)
        if i == 0:
            first_hand = Jg["hf"]
        alpha = a_in
        if t > th:
            alpha = 0.0
        if alpha > 0:
            rig.contact_shadow(ctx, Jg, ST.ground, alpha)
            rig.draw(ctx, p, style, f=-1, J=Jg, alpha=alpha)
        if t >= th:
            PR.smoke_puff(ctx, p["px"], p["py"] - 50, t - th, col=(0.6, 0.4, 0.85), size=1.0, dur=0.5, seed=i + 3)


def draw_ghosts(ctx, t, e):
    th = e["th"]
    quick = e["kind"] == "ghosts2"
    tg = th - (0.45 if quick else 1.15)
    t_in = tg - 0.55
    if t < t_in or t > th + 0.8:
        return
    J = rig.solve(disc_pose(t), 1)
    sh, nb = J["sh"], J["nb"]
    for name, col, side in (("FEAR", (0.30, 0.36, 0.55), -1), ("DOUBT", (0.42, 0.34, 0.50), 1)):
        if t < tg:
            u = M.ease_out((t - t_in) / (tg - t_in))
            start = (sh[0] - 330, sh[1] - 120) if side < 0 else (sh[0] + 300, sh[1] - 260)
            end = (sh[0] - 120, sh[1] - 30) if side < 0 else (sh[0] + 115, sh[1] - 95)
            x, y = lerp(start[0], end[0], u), lerp(start[1], end[1], u)
            reach = u * 0.6
            a = clamp((t - t_in) / 0.2)
        elif t < th:
            x, y = (sh[0] - 120, sh[1] - 30) if side < 0 else (sh[0] + 115, sh[1] - 95)
            x += 4 * math.sin(t * 13)
            reach = 0.6
            a = 1.0
        else:
            dt = t - th
            base = (sh[0] - 120, sh[1] - 30) if side < 0 else (sh[0] + 115, sh[1] - 95)
            x = base[0] + side * 520 * dt
            y = base[1] - 260 * dt
            reach = 0.0
            a = max(0.0, 1 - dt / 0.35)
            PR.smoke_puff(ctx, base[0] + side * 60, base[1], dt, col=(0.45, 0.48, 0.62), size=1.1, dur=0.7, seed=side + 5)
        if a <= 0:
            continue
        ctx.save()
        ctx.translate(x, y)
        PR.ghost(ctx, name, t, a, f=-side, reach=reach, col=col)
        ctx.restore()
        GHOST_TAGS.append((name, x, y - 115, a))
    if t >= th:
        PR.impact(ctx, nb[0], nb[1] + 30, t - th, 1.4, seed=e["id"])


GHOST_TAGS = []


def draw_wave(ctx, t, front):
    """13,2-14,7 s: onda roxa gigante por cima da Distraction com tudo lá dentro; no drop rebenta."""
    t0, t1 = 13.15, DROP
    if t < t0 or t > t1 + 1.6:
        return
    pd, _, _, _ = dist_state(min(t, t1))
    cx, cy = pd["px"] - 40, pd["py"] - 230
    if t < t1:
        if front:
            return
        g = M.ease_out((t - t0) / 0.9)
        k_hang = ramp(t, 14.0, t1)
        R = 260 * g
        ctx.save()
        ctx.translate(cx - 90 * k_hang, cy + 40 * k_hang)
        rot = t * 1.6
        for layer in range(3):
            rr = R * (1 - layer * 0.22)
            ctx.save()
            ctx.rotate(rot * (1 + 0.3 * layer))
            ctx.move_to(rr, 0)
            for i in range(1, 49):
                ang = 2 * math.pi * i / 48
                wob = 1 + 0.08 * math.sin(ang * 5 + t * 6 + layer)
                ctx.line_to(rr * wob * math.cos(ang), rr * wob * 0.8 * math.sin(ang))
            ctx.close_path()
            gg = cairo.RadialGradient(0, 0, rr * 0.2, 0, 0, rr)
            gg.add_color_stop_rgba(0, 0.30, 0.12, 0.45, 0.25)
            gg.add_color_stop_rgba(1, 0.55, 0.30, 0.85, 0.55 - layer * 0.12)
            ctx.set_source(gg)
            ctx.fill_preserve()
            ctx.set_source_rgba(0.08, 0.03, 0.12, 0.6)
            ctx.set_line_width(3)
            ctx.stroke()
            ctx.restore()
        kinds = ["phone", "tv", "burger", "controller", "slot", "drinks", "cart", "hearts", "likes", "hearts"]
        for i, kd in enumerate(kinds):
            ang = 2 * math.pi * i / len(kinds) + t * 2.2
            rr = R * (0.35 + 0.35 * ((i * 37) % 10) / 10)
            ctx.save()
            PR.place(ctx, rr * math.cos(ang), rr * 0.8 * math.sin(ang), 0.55 * g, ang * 0.5)
            draw_prop(ctx, kd, t, vib=1.0)
            ctx.restore()
        ctx.restore()
        return
    if not front:
        return
    dt = t - t1
    J = rig.solve(disc_pose(t1), 1)
    hx, hy = J["hn"]
    PR.impact(ctx, hx, hy, dt, 2.4, seed=99)
    kinds = ["phone", "tv", "burger", "controller", "slot", "drinks", "cart", "hearts", "likes", "hearts"]
    rnd = random.Random(5)
    for i, kd in enumerate(kinds):
        ang = rnd.uniform(-math.pi, 0.3)
        v = rnd.uniform(700, 1200)
        x = hx + v * math.cos(ang) * dt
        y = hy + v * math.sin(ang) * dt + 900 * dt * dt
        if dt < 1.0:
            ctx.save()
            PR.place(ctx, x, y, 0.6, ang + 6 * dt)
            draw_prop(ctx, kd, t, a=clamp(1.2 - dt * 1.2))
            ctx.restore()
    PR.Shards(77, 60, [(0.55, 0.30, 0.85), (0.35, 0.15, 0.55), (0.8, 0.6, 1.0)], size=(10, 26),
              speed=(500, 1300), spread=(-math.pi, 0.4), life=1.3).draw(ctx, hx, hy, dt)


# ---------------------------------------------------------------- câmara, luz, ritmo
def cam_at(t):
    s = S(t)
    lx = (s + 0.55) * RUN + ST.CHAR_OFF[0]
    ly = -(s + 0.1) * RISE + ST.CHAR_OFF[1]
    z = 1.62
    # onda: aproxima devagar; drop: recua de golpe
    z += 0.10 * ramp(t, 13.2, 14.55) * (1 - ramp(t, DROP - 0.12, DROP + 0.02))
    z += 0.025 * pulse(t) * (1 if t > DROP else 0.4)
    sx = sy = 0.0
    for e in near_events(t, 0.1, 0.6):
        dt = t - e["th"]
        if 0 <= dt < 0.6:
            amp = 10 if e["kind"] in ("wave", "jump") else 4.5
            sx += amp * M.wobble(dt, 9, 9)
            sy += amp * 0.7 * M.wobble(dt + 0.05, 8, 9)
    roll = 0.006 * math.sin(2 * math.pi * t / DUR * 3)
    return ST.Cam(lx + 140 + sx / z, ly - 95 + sy / z, z, roll, 540, 1170)


def pulse(t):
    k = (t - DROP) / PER
    ph = k - math.floor(k)
    return math.exp(-ph * PER / 0.14)


def light_at(t):
    base = 0.85
    win = ramp(t, 30.9, 32.6) * (1 - ramp(t, DUR - 2.6, DUR - 0.6))
    return base + 0.9 * win + (0.10 if t < DROP else 0.22) * pulse(t)


# ---------------------------------------------------------------- texto
def tag(ctx, s, x, y, rgb=(0.96, 0.95, 0.92), a=1.0, size=27):
    x = clamp(x, 120, 820)
    ctx.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    sp = 3.0
    w = sum(ctx.text_extents(ch).x_advance + sp for ch in s) - sp
    xx = x - w / 2
    ctx.new_path()
    for ch in s:
        ctx.move_to(xx, y)
        ctx.text_path(ch)
        xx += ctx.text_extents(ch).x_advance + sp
    ctx.set_source_rgba(0.02, 0.02, 0.03, 0.85 * a)
    ctx.set_line_width(5)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*rgb, a)
    ctx.fill()


# ---------------------------------------------------------------- frame
_CACHE = {}


def assets():
    if not _CACHE:
        sk = os.environ.get("STAIRS", "cream_carpet")
        _CACHE["stairs"] = ST.Stairs() if sk == "marble" else ST.StairsV(sk)
        _CACHE["wall"] = ST.wall_tile()
        _CACHE["library"] = ST.library_tile()
        _CACHE["void"] = ST.void_tile()
        _CACHE["clouds"] = ST.cloud_tile()
    return _CACHE


def render(t, surf=None, fi=0):
    A = assets()
    if surf is None:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    cam = cam_at(t)
    L = light_at(t)
    s = S(t)
    # fundo (parallax periódico no loop)
    k = (s - S0) / S_END
    bg = BG
    if bg == "palace":
        ST.draw_wall(ctx, A["wall"], -k * 3 * 520, k * 2 * 620, dark=0.55)
    elif bg == "library":
        ST.draw_wall(ctx, A["library"], -k * 3 * 520, k * 2 * 600, dark=0.45)
    elif bg == "void":
        ST.draw_wall(ctx, A["void"], -k * 2 * 600, k * 1 * 640, dark=0.0)
    elif bg == "sky":
        ST.sky_back(ctx, W, H)
        ST.draw_wall(ctx, A["clouds"], -k * 2 * 700, k * 1 * 700, dark=0.0)
    ST.depth_fog(ctx, W, H, 0.0, 0.6 if bg != "sky" else 0.3)
    LX, LY = 1180, -300
    ST.top_light(ctx, LX, LY, 0.55 * L, t, rays=False, r=900)
    # mundo
    ctx.save()
    cam.apply(ctx)
    A["stairs"].draw(ctx, cam, light=0.8 + 0.4 * (L - 0.85), rail=False)
    ctx.translate(*ST.CHAR_OFF)
    evs = near_events(t)
    GHOST_TAGS.clear()
    for e in evs:
        if e["kind"] in ("bed", "door", "cart"):
            draw_ground_obj(ctx, t, e, False)
    draw_wave(ctx, t, False)
    # Distraction
    pd, sc, al, vis = dist_state(t)
    Jd = None
    if vis:
        Jd = rig.solve(pd, -1, sc)
        if t > DUR - 3.05 and t < DUR - 2.4:
            PR.smoke_puff(ctx, pd["px"], pd["py"] - 60, t - (DUR - 3.05), size=1.2, dur=0.6, seed=42)
        rig.contact_shadow(ctx, Jd, ST.ground, al)
        rig.draw(ctx, pd, DIST, f=-1, J=Jd, alpha=al)
    for e in evs:
        if e["throw"]:
            draw_thrown(ctx, t, e, False)
    # Discipline
    pdisc = disc_pose(t)
    J = rig.solve(pdisc, 1)
    rig.contact_shadow(ctx, J, ST.ground)
    for e in evs:
        if e["kind"] == "girls":
            pass
    rig.draw(ctx, pdisc, rig.WHITE, J=J)
    for e in evs:
        if e["kind"] == "girls":
            draw_girls(ctx, t, e)
        if e["kind"] in ("ghosts", "ghosts2"):
            draw_ghosts(ctx, t, e)
    for e in evs:
        if e["throw"]:
            draw_thrown(ctx, t, e, True)
        if e["kind"] in ("bed", "door", "cart"):
            draw_ground_obj(ctx, t, e, True)
    draw_wave(ctx, t, True)
    ctx.restore()
    # luz por cima de tudo (suave)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_SCREEN)
    g = cairo.RadialGradient(LX, LY, 0, LX, LY, 900)
    g.add_color_stop_rgba(0, 1.0, 0.82, 0.55, 0.22 * min(1.6, L))
    g.add_color_stop_rgba(0.6, 1.0, 0.75, 0.45, 0.03 * L)
    g.add_color_stop_rgba(1, 1.0, 0.7, 0.4, 0.0)
    ctx.set_source(g)
    ctx.paint()
    ctx.restore()
    ST.dust(ctx, t, DUR, W, H, LX, LY, 0.6 + 0.4 * L)
    # etiquetas
    ox, oy = ST.CHAR_OFF

    def scr(pt):
        return cam.to_screen(pt[0] + ox, pt[1] + oy)

    hx, hy = scr(rig.head_top(J))
    tag(ctx, "DISCIPLINE", hx, hy - 26)
    if Jd is not None:
        dx, dy = scr(rig.head_top(Jd))
        if -50 < dy < H and t < 30.4 or t > DUR - 2.9:
            tag(ctx, "DISTRACTION", dx, dy - 26, rgb=(1.0, 0.62, 0.56), a=al)
    for name, gx, gy, ga in GHOST_TAGS:
        sx, sy = scr((gx, gy))
        tag(ctx, name, sx, sy, rgb=(0.78, 0.82, 0.95), a=ga, size=25)
    # marca
    ctx.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(26)
    ctx.move_to(64, 262)
    ctx.set_source_rgba(1, 1, 1, 0.42)
    ctx.show_text(HANDLE)
    ST.vignette(ctx, W, H, 0.55)
    add_grain(surf, 2.6, fi)
    return surf


# ---------------------------------------------------------------- saída
def _render_range(args):
    i0, i1, path = args
    ensure_font()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for i in range(i0, i1):
        render(i / FPS, surf, i)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    p.wait()
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="")
    ap.add_argument("--dump", default="")
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--ver", default=VER)
    a = ap.parse_args()
    ensure_font()
    if a.frames:
        os.makedirs(a.dump, exist_ok=True)
        for ts in a.frames.split(","):
            t = float(ts)
            render(t, fi=int(t * FPS)).write_to_png(os.path.join(a.dump, f"f_{t:06.2f}.png"))
        return
    out = os.path.join(ROOT, "out", a.ver + ".mp4")
    tmp = os.path.join(ROOT, "out", "_parts")
    os.makedirs(tmp, exist_ok=True)
    n = a.procs
    cuts = [round(NFR * k / n) for k in range(n + 1)]
    jobs = [(cuts[k], cuts[k + 1], os.path.join(tmp, f"{a.ver}_{k}.mp4")) for k in range(n)]
    with Pool(n) as pool:
        parts = pool.map(_render_range, jobs)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        for pth in parts:
            f.write(f"file '{os.path.abspath(pth)}'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", "-movflags", "+faststart", out], check=True)
    prev = os.path.join(ROOT, "out", a.ver + "_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-i", MUSIC, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", prev], check=True)
    print(out, prev, f"{DUR:.2f}s", f"S_END={S_END}")


if __name__ == "__main__":
    main()
