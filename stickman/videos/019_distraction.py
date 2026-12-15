"""Stickman #019 · "DISCIPLINE vs DISTRACTION" — primeiro vídeo do ESTILO 2 (natural), `lib2/`.

Roteiro aprovado pelo dono (out/019_distraction_roteiro.md), 34,31 s, X-COOL a começar no 0 (82,6 BPM, drop 14,70 s).
A DISCIPLINE (branco) sobe uma escadaria infinita num palácio; a DISTRACTION (vermelha) uns degraus acima apresenta-lhe
uma tentação numa batida e a Discipline desfaz-se dela na batida seguinte, sempre com um golpe diferente, sem parar de
subir. Pausa 13,4-14,6: a Distraction junta tudo numa onda; DROP: salto com gancho através da onda; depois uma por
batida; 29,95 a Distraction salta-lhe em cima, 31,41 projeção por cima do ombro, 32,13 rebola escada abaixo, luz
dourada; 33,95 reaparece no topo de telemóvel no ar = frame 0 (loop).

    python3 stickman/videos/019_distraction.py                    # -> out/distraction_v1.mp4 + preview + folha
    python3 stickman/videos/019_distraction.py --frames 1.0,2.3 --dump DIR
    python3 stickman/videos/019_distraction.py --sheet            # só a folha de controlo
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
VER = "distraction_v3"
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")
HANDLE = "@ThePsychArena"
BG = os.environ.get("BG", "palace")

BPM = 82.6
PER = 60.0 / BPM
DROP = 14.70


def beat(k):
    return DROP + k * PER


NFR = int(round(beat(27) * FPS))      # 34,31 s (acaba na batida forte)
DUR = NFR / FPS

GIRL1 = dict(rig.WHITE, light=(1.0, 0.86, 0.88), dark=(0.70, 0.50, 0.58), ponytail=True,
             dress=(0.90, 0.28, 0.52), hair=(0.30, 0.18, 0.14))
GIRL2 = dict(rig.WHITE, light=(0.98, 0.88, 0.78), dark=(0.66, 0.52, 0.44), ponytail=True,
             dress=(0.30, 0.65, 0.95), hair=(0.85, 0.65, 0.30))
DIST = dict(rig.RED, eyes=True, eye=(1.0, 0.92, 0.55))
A_ = rig.arm
B = beat

# ---------------------------------------------------------------- velocidade da subida (degraus/s)
BASE_V = 2.5
TEMPT_V = 0.55
SPEED_KEYS = [(0.0, 1.6), (0.7, TEMPT_V), (2.7, TEMPT_V), (3.15, 1.3), (3.5, BASE_V), (4.2, BASE_V), (4.55, TEMPT_V),
              (6.45, TEMPT_V), (6.85, BASE_V), (7.6, BASE_V), (8.15, 0.3), (9.35, 0.3), (9.75, BASE_V),
              (10.5, 1.5), (10.9, 0.15), (11.75, 0.15), (12.05, 2.4), (13.25, 2.2), (13.6, 0.15), (14.45, 0.05),
              (14.62, 0.8), (14.95, 2.6), (15.9, 1.2), (16.25, 0.3), (18.2, 0.3), (18.55, 2.2), (19.5, 1.4),
              (20.0, 2.4), (20.9, TEMPT_V), (22.45, TEMPT_V), (22.85, BASE_V), (23.7, TEMPT_V), (26.05, TEMPT_V),
              (26.5, 2.4), (27.6, 2.1), (28.1, 0.5), (28.7, 0.25), (29.3, 0.6), (29.8, 2.4), (31.6, 2.1),
              (32.15, 0.9), (32.75, 0.0), (DUR, 0.0)]
_vf = pchip(SPEED_KEYS)
_tt = np.linspace(0, DUR, 4001)
_vv = np.array([_vf(t) for t in _tt])
_raw = np.concatenate([[0], np.cumsum((_vv[1:] + _vv[:-1]) / 2 * np.diff(_tt))])
S0 = 40.0
S_END = _raw[-1]
GAP = 5.0


def S(t):
    """Degraus subidos pela Discipline."""
    return S0 + float(np.interp(clamp(t, 0, DUR), _tt, _raw))


# topo da escadaria: o último degrau chega aos ~31,4 s; depois um patamar com o foco de luz dourado
ST.TOP = int(math.floor(S(beat(23)) + 0.6))
S_STOP = S(DUR)
T_TOP = beat(24)                       # entra no foco de luz (32,13 s, batida forte)


# ---------------------------------------------------------------- roteiro (eventos)
ORB = 0.32                              # a bola de energia da Distraction demora isto a chegar

# kind = objeto/tentação; tp = batida em que a Distraction o apresenta; th = batida do golpe; act = habilidade;
# dact = gesto da Distraction; mode = como chega (throw/slide/land/roll/summon/swarm/ghost).
def ev(kind, tp, th, act, dact="throw", mode="throw", **kw):
    d = dict(kind=kind, tp=tp, th=th, act=act, dact=dact, mode=mode)
    d.update(kw)
    return d


EVENTS = [
    ev("phone", B(-20), B(-16), "swat", carry=0.17, mode="hover", out="knock", cap="SOCIAL MEDIA"),
    ev("tv", B(-15), B(-11), "punch", side="n", carry=0.5 * PER, mode="hover", out="shatter", cap="BINGE WATCHING"),
    ev("bed", B(-10), B(-7), "kick", mode="bedfix", carry=0.5 * PER, cap="SLEEPING IN"),
    ev("ghosts", B(-5), B(-4), "burst", dact="snap", mode="summon"),
    ev("wave", 13.30, B(0), "jumpupper", dact="gather", mode="wave", cap="EVERYTHING AT ONCE"),
    ev("door", B(1), B(7), "sidekick", mode="summon", carry=0.5 * PER, cap="PARTIES"),
    ev("girls", B(2) - ORB, B(5), "free", dact="none", mode="summon"),
    ev("slot", B(8), B(11), "hammer", mode="land", carry=0.5 * PER, out="coins", cap="GAMBLING"),
    ev("hearts", B(12), B(16), "clap", mode="swarm", carry=0.5 * PER, cap="VALIDATION"),
    ev("jump", B(18), B(19), "judo", dact="jump", mode="jump", t_slam=B(20)),
]
for i, e in enumerate(EVENTS):
    e["id"] = i
    e.setdefault("side", "n")
    e.setdefault("carry", 0.34)
    e.setdefault("out", "")
    e.setdefault("con", e["tp"] + ORB)
    e.setdefault("coff", e["th"])

def hover_pt(e, t):
    """Telemóvel / ecrã a pairar à frente da Discipline (acompanham-na enquanto sobe)."""
    b = M.climb(S(t))
    off = dict(phone=(105, -125), tv=(160, -100)).get(e["kind"], (120, -110))
    return b["px"] + off[0], b["py"] + off[1] + 6 * math.sin(t * 5)


THROWN = ("phone", "tv", "burger", "controller", "slot", "hearts1")


def near_events(t, a=2.3, b=2.4):
    """Eventos à volta de t (com cópias a ±DUR para o loop)."""
    out = []
    for e in EVENTS:
        for off in (0.0, DUR, -DUR):
            t0 = min(e["tp"], e["th"]) + off - e.get("carry", 0.34) - 0.4
            t1 = max(e["th"], e.get("t_slam", 0.0)) + off
            if t0 - a <= t <= t1 + b:
                ee = dict(e)
                for k in ("tp", "th", "t1", "t2", "t_slam"):
                    if k in e:
                        ee[k] = e[k] + off
                if "hits" in e:
                    ee["hits"] = [h + off for h in e["hits"]]
                out.append(ee)
    return out


# ---------------------------------------------------------------- poses da Discipline
def strike(p, t, th, pre, hit, a_pre=0.24, a_hit=0.10, hold=0.10, rel=0.30):
    """Antecipação -> golpe (com overshoot) -> segura -> volta ao ciclo."""
    if t < th - a_pre or t > th + hold + rel:
        return p
    k_pre = ramp(t, th - a_pre, th - a_hit) * (1 - ramp(t, th - a_hit, th - a_hit * 0.3))
    k_hit = M.back_out((t - (th - a_hit)) / a_hit, 1.4) if t >= th - a_hit else 0.0
    k_hit = min(k_hit, 1.15) * (1 - ramp(t, th + hold, th + hold + rel))
    if pre:
        p = rig.blend(p, pre, k_pre)
    p = rig.blend(p, hit, clamp(k_hit, 0, 1.15))
    return p


GUARD = A_(0.35, 1.9)
P_ELBOW = dict(lean=0.45, head=-0.25, hnx=A_(1.75, 2.75)[0], hny=A_(1.75, 2.75)[1], hfx=GUARD[0], hfy=GUARD[1],
               fist_n=1, fist_f=1)
P_ELBOW_PRE = dict(lean=0.05, hnx=A_(-0.6, 2.4)[0], hny=A_(-0.6, 2.4)[1], fist_n=1)
P_HEAD = dict(lean=0.78, head=0.30, hnx=A_(-0.7, 0.4)[0], hny=A_(-0.7, 0.4)[1], hfx=A_(-0.6, 0.5)[0],
              hfy=A_(-0.6, 0.5)[1])
P_HEAD_PRE = dict(lean=-0.12, head=-0.35)
P_HAMMER_PRE = dict(lean=-0.05, head=-0.3, hnx=A_(2.95, 0.5)[0], hny=A_(2.95, 0.5)[1], hfx=A_(2.85, 0.6)[0],
                    hfy=A_(2.85, 0.6)[1], fist_n=1, fist_f=1)
P_HAMMER = dict(lean=0.62, head=-0.1, hnx=A_(1.05, 0.15)[0], hny=A_(1.05, 0.15)[1], hfx=A_(1.0, 0.2)[0],
                hfy=A_(1.0, 0.2)[1], fist_n=1, fist_f=1)
P_BACKFIST_PRE = dict(lean=0.1, head=-0.1, hnx=A_(0.7, 2.6)[0] - 12, hny=A_(0.7, 2.6)[1], fist_n=1)
P_BACKFIST = dict(lean=0.18, head=-0.15, hnx=A_(1.75, -0.15)[0], hny=A_(1.75, -0.15)[1], fist_n=1)
P_SHOULDER = dict(lean=0.85, head=-0.30, hnx=A_(0.2, 2.2)[0], hny=A_(0.2, 2.2)[1], hfx=A_(0.1, 2.3)[0],
                  hfy=A_(0.1, 2.3)[1], fist_n=1, fist_f=1)
P_CLAP_PRE = dict(lean=0.1, hnx=A_(2.5, 0.1)[0], hny=A_(2.5, 0.1)[1], hfx=A_(0.5, 0.1)[0], hfy=A_(0.5, 0.1)[1])
P_CLAP = dict(lean=0.32, head=-0.2, hnx=A_(1.55, 0.05)[0], hny=A_(1.55, 0.05)[1] - 4, hfx=A_(1.5, 0.05)[0],
              hfy=A_(1.5, 0.05)[1] + 6)
P_CATCH = dict(lean=0.15, head=-0.45, hnx=A_(2.15, 0.12)[0], hny=A_(2.15, 0.12)[1])
P_CRUSH = dict(lean=0.25, head=-0.15, hnx=A_(1.35, 1.55)[0], hny=A_(1.35, 1.55)[1], fist_n=1)
P_LOOKUP = dict(head=-0.6, lean=-0.05)
P_READY = dict(lean=0.0, head=-0.75, hnx=A_(2.8, 0.25)[0], hny=A_(2.8, 0.25)[1], hfx=A_(2.7, 0.35)[0],
               hfy=A_(2.7, 0.35)[1])
P_JUDO = dict(lean=0.55, head=0.1, hnx=A_(-2.5, 0.3)[0], hny=A_(-2.5, 0.3)[1], hfx=A_(-2.4, 0.4)[0],
              hfy=A_(-2.4, 0.4)[1], fist_n=1, fist_f=1)


def knee_leg(p, k):
    out = dict(p)
    tgt = rig.leg(1.95, 2.45)
    out["fnx"] = lerp(p["fnx"], tgt[0], k)
    out["fny"] = lerp(p["fny"], tgt[1], k)
    out["tn"] = lerp(p["tn"], 0.7, k)
    return out


def act_pose(p, t, e):
    th, act, side = e["th"], e["act"], e["side"]
    if act == "punch":
        p = strike(p, t, th, M.windup(side), M.punch(side))
    elif act == "upper":
        p = strike(p, t, th, M.windup(side), M.uppercut(side))
    elif act == "swat":
        p = strike(p, t, th, M.swat_start(), M.swat_end(), a_pre=0.28, a_hit=0.11, rel=0.35)
    elif act in ("kick", "sidekick", "spinkick"):
        high = dict(kick=0.0, sidekick=0.25, spinkick=0.55)[act]
        if th - 0.26 <= t <= th + 0.5:
            if t < th:
                k = (t - (th - 0.26)) / 0.26
            elif t < th + 0.1:
                k = 1.0
            else:
                k = max(0.0, 1 - (t - th - 0.1) / 0.38)
            p = M.kick_leg(p, k, high)
            p = rig.blend(p, dict(hnx=GUARD[0], hny=GUARD[1], hfx=GUARD[0] - 6, hfy=GUARD[1], fist_n=1, fist_f=1),
                          ramp(t, th - 0.26, th - 0.1) * (1 - ramp(t, th + 0.15, th + 0.45)))
            if act == "sidekick":
                p["lean"] -= 0.25 * ramp(t, th - 0.15, th) * (1 - ramp(t, th + 0.1, th + 0.4))
            if act == "spinkick":
                # giro: o tronco enrola para trás antes de soltar
                p["lean"] -= 0.4 * ramp(t, th - 0.26, th - 0.12) * (1 - ramp(t, th - 0.12, th))
                p["head"] -= 0.3 * ramp(t, th - 0.2, th) * (1 - ramp(t, th + 0.1, th + 0.4))
    elif act == "catch":
        p = strike(p, t, th, None, P_CATCH, a_pre=0.2, a_hit=0.14, hold=0.06, rel=0.12)
        k = ramp(t, th + 0.06, th + 0.18) * (1 - ramp(t, th + 0.45, th + 0.7))
        p = rig.blend(p, P_CRUSH, k)
        if k > 0:
            p["hny"] += 3 * math.sin(t * 70) * k
            p["fist_n"] = k
    elif act == "trip":
        k = ramp(t, th - 0.02, th + 0.14) * (1 - ramp(t, th + 0.40, th + 0.62))
        p = rig.blend(p, M.trip_fall(), k)
        p["py"] += 20 * k
        # salto por cima da cama (mãos na cama) na batida seguinte
        t2 = e.get("t2", -99.0)
        kv = ramp(t, t2 - 0.25, t2 - 0.05) * (1 - ramp(t, t2 + 0.25, t2 + 0.45))
        hands = A_(1.0, 0.1)
        p = rig.blend(p, dict(hnx=hands[0], hny=hands[1], hfx=hands[0] - 6, hfy=hands[1] + 4, lean=0.55, head=-0.3), kv)
        hop = math.sin(math.pi * clamp((t - (t2 - 0.12)) / 0.42)) if t2 - 0.12 < t < t2 + 0.30 else 0.0
        p["py"] -= 46 * hop
        if hop > 0:
            for key in ("fny", "ffy"):
                p[key] -= 34 * hop
    elif act == "free":
        tg = e["tp"] + ORB + 0.1
        k = ramp(t, tg, tg + 0.2) * (1 - ramp(t, th - 0.08, th))
        a = A_(1.45, 0.05)
        p = rig.blend(p, dict(hnx=a[0] + 5 * math.sin(t * 11), hny=a[1], lean=0.0, head=0.05), k)
        p["lean"] -= 0.12 * k
        # gira e solta o braço: puxa-o para cima e para trás
        p = strike(p, t, th, None, dict(hnx=A_(-2.6, 0.6)[0], hny=A_(-2.6, 0.6)[1], lean=0.3, head=-0.1, fist_n=1),
                   a_hit=0.1, hold=0.08, rel=0.3)
    elif act == "burst":
        tg = e["tp"]
        k = ramp(t, tg, tg + 0.15) * (1 - ramp(t, th - 0.06, th))
        p = rig.blend(p, M.strain(), k)
        p["py"] += 6 * k * abs(math.sin(t * 9))
        p = strike(p, t, th, None, M.flex_burst(), a_hit=0.07, hold=0.15, rel=0.35)
    elif act == "jumpupper":
        k = ramp(t, 13.45, 13.9) * (1 - ramp(t, th - 0.2, th))
        p = rig.blend(p, P_LOOKUP, k)
        kc = ramp(t, 14.0, th - 0.12) * (1 - ramp(t, th - 0.12, th - 0.02))
        p["py"] += 22 * kc
        p["lean"] += 0.3 * kc
        p = strike(p, t, th, None, M.uppercut("n"), a_hit=0.1, hold=0.2, rel=0.35)
        hop = math.sin(math.pi * clamp((t - (th - 0.08)) / 0.62))
        p["py"] -= 95 * hop
        p["fny"] -= 40 * hop
        p["ffy"] -= 20 * hop
    elif act == "stopkick":
        t1 = e["t1"]
        k = ramp(t, t1 - 0.2, t1) * (1 - ramp(t, th - 0.3, th - 0.18))
        foot = rig.leg(0.55, 0.15)
        if k > 0:
            p = dict(p)
            p["fnx"], p["fny"] = lerp(p["fnx"], foot[0], k), lerp(p["fny"], foot[1], k)
            p["tn"] = lerp(p["tn"], -0.25, k)
            p["lean"] = lerp(p["lean"], -0.05, k)
            p = rig.blend(p, dict(hnx=GUARD[0], hny=GUARD[1], hfx=GUARD[0], hfy=GUARD[1], fist_n=1, fist_f=1), k * 0.8)
        e2 = dict(e, act="kick")
        p = act_pose(p, t, e2)
    elif act == "jabs":
        sides = ["n", "f", "n"]
        for i, h in enumerate(e["hits"][:3]):
            if h - 0.16 <= t <= h + 0.22:
                kk = ramp(t, h - 0.10, h - 0.01) * (1 - ramp(t, h + 0.05, h + 0.2))
                p = rig.blend(p, M.punch(sides[i]), kk)
        p = strike(p, t, e["hits"][3], P_CLAP_PRE, P_CLAP, a_pre=0.3, a_hit=0.08, hold=0.12, rel=0.3)
    elif act == "clap":
        p = strike(p, t, th, P_CLAP_PRE, P_CLAP, a_pre=0.3, a_hit=0.08, hold=0.15, rel=0.35)
    elif act == "elbow":
        p = strike(p, t, th, P_ELBOW_PRE, P_ELBOW, a_pre=0.24, a_hit=0.09)
    elif act == "headbutt":
        p = strike(p, t, th, P_HEAD_PRE, P_HEAD, a_pre=0.26, a_hit=0.1)
    elif act == "knee":
        if th - 0.25 <= t <= th + 0.4:
            k = ramp(t, th - 0.2, th - 0.01) * (1 - ramp(t, th + 0.12, th + 0.38))
            p = knee_leg(p, k)
            hands = A_(1.1, 0.35)
            p = rig.blend(p, dict(hnx=hands[0], hny=hands[1], hfx=hands[0] - 5, hfy=hands[1] + 4, lean=0.35,
                                  fist_n=1, fist_f=1), k)
    elif act == "hammer":
        p = strike(p, t, th, P_HAMMER_PRE, P_HAMMER, a_pre=0.3, a_hit=0.09, hold=0.12)
        p["py"] += 14 * ramp(t, th - 0.05, th) * (1 - ramp(t, th + 0.1, th + 0.4))
    elif act == "backfist":
        p = strike(p, t, th, P_BACKFIST_PRE, P_BACKFIST, a_pre=0.26, a_hit=0.09)
    elif act == "walk":
        p["head"] += 0.0
    elif act == "shoulder":
        p = strike(p, t, th, None, P_SHOULDER, a_hit=0.16, hold=0.1, rel=0.3)
        p["px"] += 18 * ramp(t, th - 0.15, th) * (1 - ramp(t, th + 0.1, th + 0.4))
    elif act == "judo":
        t0 = e["tp"]
        k = ramp(t, t0 + 0.3, t0 + 0.7) * (1 - ramp(t, th - 0.08, th + 0.05))
        p = rig.blend(p, P_READY, k)
        k2 = ramp(t, th - 0.05, th + 0.25) * (1 - ramp(t, th + 0.55, th + 0.95))
        p = rig.blend(p, P_JUDO, k2)
        p["py"] += 16 * k2
    return p


def stand_pose(p):
    """De pé no patamar, direito, a olhar para a luz."""
    gy = ST.ground(p["px"])
    return dict(p, py=gy - 9 - 112, lean=-0.04, head=-0.42, fnx=9, fny=112, ffx=-9, ffy=112, tn=0.0, tf=0.0,
                hnx=A_(0.12, 0.25)[0], hny=A_(0.12, 0.25)[1], hfx=A_(-0.05, 0.3)[0], hfy=A_(-0.05, 0.3)[1],
                fist_n=0.6, fist_f=0.6)


TEMPT = dict(
    phone=dict(lean=0.12, head=0.28, hnx=A_(1.2, 0.4)[0], hny=A_(1.2, 0.4)[1], hfx=A_(0.1, 0.4)[0], hfy=A_(0.1, 0.4)[1]),
    tv=dict(lean=0.30, head=0.12, hnx=A_(0.05, 0.15)[0], hny=A_(0.05, 0.15)[1], hfx=A_(-0.05, 0.2)[0],
            hfy=A_(-0.05, 0.2)[1]),
    bed=dict(lean=-0.12, head=-0.5, hnx=A_(2.85, 0.5)[0], hny=A_(2.85, 0.5)[1], hfx=A_(2.75, 0.6)[0],
             hfy=A_(2.75, 0.6)[1]),
    slot=dict(lean=0.22, head=0.18, hnx=A_(1.75, 0.2)[0], hny=A_(1.75, 0.2)[1]),
    hearts=dict(lean=0.0, head=-0.3, hnx=A_(0.8, 1.3)[0], hny=A_(0.8, 1.3)[1], hfx=A_(0.6, 1.4)[0],
                hfy=A_(0.6, 1.4)[1]),
)


def tempt_pose(p, t, e):
    """Tentado: abranda, olha, quase cede (mão a ir, bocejo...), abana a cabeça e só depois reage."""
    d = TEMPT.get(e["kind"])
    if d is None:
        return p
    ta, th = e["tp"] + ORB, e["th"]
    k = ramp(t, ta + 0.2, ta + 0.6) * (1 - ramp(t, th - 0.55, th - 0.3))
    if k <= 0:
        return p
    p = rig.blend(p, d, k)
    if e["kind"] == "phone":
        p["hnx"] += 6 * math.sin(t * 9) * k
    if e["kind"] == "bed":
        p["py"] += 10 * k
    if e["kind"] == "hearts":
        p["head"] += 0.3 * math.sin(t * 3.2) * k
    w = ramp(t, th - 0.66, th - 0.56) * (1 - ramp(t, th - 0.34, th - 0.26))
    p["head"] += 0.22 * math.sin(2 * math.pi * 5.0 * t) * w
    return p


def disc_pose(t):
    p = M.climb(S(t))
    for e in near_events(t, 0.8, 1.2):
        p = tempt_pose(p, t, e)
    for e in near_events(t, 0.8, 1.2):
        p = act_pose(p, t, e)
    k = ramp(t, 32.35, 33.0)
    if k > 0:
        p = rig.blend(p, stand_pose(p), k)
        p["py"] += 2.0 * math.sin((t - 33.0) * 2.2) * k
    return p


# ---------------------------------------------------------------- Distraction
AKIMBO = dict(hnx=18, hny=40, hfx=12, hfy=42)
JUMP = [e for e in EVENTS if e["kind"] == "jump"][0]
T_GONE = JUMP["t_slam"] + 1.25          # sai do ecrã a rebolar
T_BACK = 1e9                            # v2: não reaparece (o vídeo acaba no topo)


def dist_idle(t):
    p = M.climb(S(t) + GAP, f=-1, backward=True, lean=-0.06, arm_amp=0.25, sway=0.6)
    p = rig.blend(p, AKIMBO, 0.65)
    p["head"] += 0.10 * math.sin(2 * math.pi * (t - DROP) / PER)
    return p


def dist_gesture(p, t, e):
    tp, d = e["tp"], e["dact"]
    if d == "throw":
        car = e["carry"]
        k_w = ramp(t, tp - car, tp - car + 0.18) * (1 - ramp(t, tp - 0.05, tp))
        k_r = ramp(t, tp - 0.05, tp + 0.05) * (1 - ramp(t, tp + 0.22, tp + 0.5))
        wu = A_(-2.5, 1.0)
        rl = A_(1.25, 0.15)
        p = rig.blend(p, dict(hnx=wu[0], hny=wu[1], lean=-0.22, head=-0.1), k_w)
        p = rig.blend(p, dict(hnx=rl[0], hny=rl[1], lean=0.32, head=0.15), k_r)
    elif d == "push":
        k = ramp(t, tp - 0.2, tp) * (1 - ramp(t, tp + 0.2, tp + 0.5))
        a = A_(1.2, 0.1)
        p = rig.blend(p, dict(hnx=a[0], hny=a[1], hfx=a[0] - 6, hfy=a[1] + 4, lean=0.45, head=0.1), k)
    elif d in ("snap", "snap2"):
        k = ramp(t, tp - 0.18, tp - 0.02) * (1 - ramp(t, tp + 0.25, tp + 0.55))
        a = A_(2.6, 0.9) if d == "snap" else A_(1.7, 0.3)
        p = rig.blend(p, dict(hnx=a[0], hny=a[1], lean=-0.1, head=-0.1, fist_n=0.6), k)
    elif d == "toss":
        k_w = ramp(t, tp - 0.35, tp - 0.1) * (1 - ramp(t, tp - 0.08, tp))
        k_r = ramp(t, tp - 0.08, tp + 0.04) * (1 - ramp(t, tp + 0.25, tp + 0.5))
        up = A_(2.9, 0.6)
        fw = A_(1.4, 0.1)
        p = rig.blend(p, dict(hnx=up[0], hny=up[1], hfx=up[0] - 8, hfy=up[1], lean=-0.2), k_w)
        p = rig.blend(p, dict(hnx=fw[0], hny=fw[1], hfx=fw[0] - 8, hfy=fw[1] + 4, lean=0.35), k_r)
    elif d == "blow":
        k_w = ramp(t, tp - 0.3, tp - 0.1) * (1 - ramp(t, tp - 0.06, tp))
        k_r = ramp(t, tp - 0.06, tp + 0.06) * (1 - ramp(t, tp + 0.3, tp + 0.6))
        m = A_(0.5, 2.8)
        fw = A_(1.6, -0.1)
        p = rig.blend(p, dict(hnx=m[0] + 6, hny=m[1] - 8, head=-0.05), k_w)
        p = rig.blend(p, dict(hnx=fw[0], hny=fw[1], hfx=A_(1.3, 0.0)[0], hfy=A_(1.3, 0.0)[1], lean=0.2), k_r)
    elif d == "gather":
        kw = ramp(t, tp - 0.1, tp + 0.35) * (1 - ramp(t, e["th"], e["th"] + 0.4))
        up = A_(2.9, 0.2)
        up2 = A_(-2.8, -0.2)
        p = rig.blend(p, dict(hnx=up[0], hny=up[1], hfx=up2[0], hfy=up2[1], lean=-0.15, head=-0.25), kw)
    return p


def dist_state(t):
    """(pose, escala, alpha, visível)."""
    tl = t % DUR
    p = dist_idle(t)
    for e in near_events(t, 0.8, 0.8):
        p = dist_gesture(p, t, e)
    # baixa-se quando o carrinho lhe passa por cima
    carts = [e for e in EVENTS if e["kind"] == "cart"]
    kd = 0.0
    if carts:
        cart = carts[0]
        kd = ramp(tl, cart["th"] + 0.05, cart["th"] + 0.2) * (1 - ramp(tl, cart["th"] + 0.5, cart["th"] + 0.75))
    if kd > 0:
        cov = A_(2.7, 1.6)
        p = rig.blend(p, dict(hnx=cov[0], hny=cov[1], hfx=cov[0] - 6, hfy=cov[1], lean=0.65, head=0.4), kd)
        p["py"] += 38 * kd
        for key in ("fny", "ffy"):
            p[key] -= 38 * kd
    # sem munições: bate o pé
    t_st = beat(17)
    ks = ramp(tl, t_st - 0.2, t_st - 0.05) * (1 - ramp(tl, t_st + 0.4, t_st + 0.6))
    if ks > 0:
        fists = A_(0.2, 2.2)
        p = rig.blend(p, dict(hnx=fists[0], hny=fists[1], hfx=fists[0], hfy=fists[1], fist_n=1, fist_f=1,
                              lean=0.3, head=0.2), ks)
        p["py"] += 10 * ks * abs(math.sin((tl - t_st) * math.pi / PER * 2))
    sc, al, vis = 1.0, 1.0, True
    if JUMP["tp"] - 0.3 <= tl < T_BACK:
        p = dist_jump(tl, p)
        if p is None:
            vis = False
            p = dist_idle(t)
    if T_BACK <= tl:
        sc = max(0.05, M.back_out((tl - T_BACK) / 0.25, 2.2))
        al = clamp((tl - T_BACK) / 0.10)
    return p, sc, al, vis


def dist_jump(t, p_idle):
    e = JUMP
    t0, th, ts = e["tp"], e["th"], e["t_slam"]
    if t < t0:
        k = ramp(t, t0 - 0.3, t0)
        p = dict(p_idle)
        p["py"] += 22 * k
        p["lean"] += 0.3 * k
        a = A_(-1.2, 0.4)
        return rig.blend(p, dict(hnx=a[0], hny=a[1], hfx=a[0], hfy=a[1]), k)
    Jd = rig.solve(disc_pose(th), 1)
    grab = ((Jd["hn"][0] + Jd["hf"][0]) / 2, (Jd["hn"][1] + Jd["hf"][1]) / 2)
    if t < th:
        u = (t - t0) / (th - t0)
        a = (p_idle["px"], p_idle["py"] + 22)
        b = (grab[0] + 12, grab[1] - 30)
        x = lerp(a[0], b[0], M.ease_io(u))
        y = lerp(a[1], b[1], u) - 330 * math.sin(math.pi * u)
        ext = A_(2.3, 0.1)
        dive = ramp(u, 0.45, 0.9)
        p = rig.P(px=x, py=y, lean=lerp(-0.2, 0.9, dive), head=0.15, hnx=ext[0], hny=ext[1], hfx=ext[0] - 8,
                  hfy=ext[1] + 6, fnx=lerp(10, -40, dive), fny=lerp(80, 90, dive), ffx=lerp(-20, -60, dive),
                  ffy=lerp(70, 75, dive), tn=0.6, tf=0.6, fist_n=0, fist_f=0)
        p["rot"] = lerp(0.0, 0.9, dive)
        return p
    if t < ts:
        # por cima do ombro, a rodar à volta das mãos da Discipline, até bater no degrau atrás dele
        u = M.ease_in((t - th) / (ts - th)) * 0.6 + 0.4 * ((t - th) / (ts - th))
        Jn = rig.solve(disc_pose(t), 1)
        c = Jn["nb"]
        ang = lerp(-0.3, -3.3, u)
        r = 95
        x = c[0] + r * math.sin(ang) + 30
        y = c[1] - r * math.cos(ang) - 20 + 90 * u * u
        p = rig.P(px=x, py=y, lean=0.0, head=0.3, hnx=30, hny=-30, hfx=-25, hfy=-10, fnx=25, fny=95, ffx=-20,
                  ffy=105)
        p["rot"] = lerp(0.9, -2.6, u)
        return p
    dt = t - ts
    if dt > 1.4:
        return None
    Jn = rig.solve(disc_pose(ts), 1)
    x0 = Jn["pel"][0] - 150
    x = x0 - 300 * dt - 160 * dt * dt
    gy = ST.ground(x) - 48
    bounce = abs(math.sin(dt * math.pi / (PER / 1.0))) * 70 * math.exp(-0.5 * dt)
    p = rig.P(px=x, py=gy - bounce, lean=0.0, head=0.3, hnx=30, hny=-30, hfx=-30, hfy=20,
              fnx=40, fny=60, ffx=-40, ffy=80, tn=0.5, tf=-0.4)
    p["rot"] = -2.6 - 8.6 * dt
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
    door=[(0.55, 0.36, 0.22), (0.42, 0.28, 0.18), (0.30, 0.18, 0.10)],
    cart=[(0.82, 0.84, 0.9), (0.95, 0.15, 0.2), (0.35, 0.65, 0.95)],
)
HALF = dict(phone=24, tv=78, burger=50, controller=58, slot=46, hearts1=22, drinks=55)


def contact(act, side, J):
    """Ponto do corpo que acerta no objeto (no instante do golpe)."""
    if act in ("punch", "upper", "jumpupper"):
        return J["hn"] if side == "n" else J["hf"]
    if act in ("swat", "catch", "backfist"):
        return J["hn"]
    if act in ("kick", "sidekick", "spinkick", "stopkick"):
        return J["toen"]
    if act == "knee":
        return J["kn"]
    if act == "elbow":
        return J["en"]
    if act == "headbutt":
        hc = J["hc"]
        return (hc[0] + 14, hc[1])
    if act in ("hammer", "clap"):
        return ((J["hn"][0] + J["hf"][0]) / 2, (J["hn"][1] + J["hf"][1]) / 2)
    return J["chest"]


def hit_point(e):
    """Centro do objeto no instante do golpe: encostado ao membro que bate."""
    J = rig.solve(disc_pose(e["th"]), 1)
    cx, cy = contact(e["act"], e["side"], J)
    hw = HALF.get(e["kind"], 30)
    if e["act"] in ("upper", "jumpupper"):
        return cx + hw * 0.3, cy - 30
    if e["act"] == "hammer":
        return cx + 10, cy + 34
    if e["act"] == "catch":
        return cx, cy
    return cx + hw * 0.85, cy


def spawn_pt(e):
    """Onde a bola de energia rebenta e a tentação aparece (no referencial dos bonecos)."""
    kind, th, tp = e["kind"], e["th"], e["tp"]
    if kind in THROWN and e["mode"] in ("throw", "hover"):
        tg = hit_point(e)
        return tg[0] + 75, tg[1] - 35
    if kind == "bed":
        x = M.climb(S(th))["px"] + 95
        return x, ST.ground(x + 40) - 36
    if kind == "cart":
        x = rig.solve(disc_pose(e["t1"]), 1)["toen"][0] + 62 + 170
        return x, ST.ground(x) - 45
    if kind == "slot":
        tg = hit_point(e)
        n = math.floor(tg[0] / RUN)
        return (n + 0.5) * RUN + 10, -ST.lv(n) * RISE - 62
    if kind == "door":
        toe = rig.solve(disc_pose(th), 1)["toen"]
        n = math.floor((toe[0] + 40) / RUN)
        return (n + 0.5) * RUN + 30, -ST.lv(n) * RISE - 105
    if kind == "girls":
        p = M.climb(S(tp + ORB) + 2.0, f=-1, backward=True)
        return p["px"], p["py"] - 20
    if kind == "hearts":
        c = swarm_center(e["tp"] + ORB)
        return c[0] + 120, c[1] - 30
    if kind == "drinks":
        x = M.climb(S(th))["px"] + 120
        n = math.floor(x / RUN)
        return (n + 0.5) * RUN, -ST.lv(n) * RISE - 60
    return None


LBL_UP = dict(phone=78, tv=92, burger=78, controller=62, bed=125, cart=95, slot=118, door=135, girls=150,
              hearts=120, drinks=130)
ORB_KINDS = ("phone", "tv", "bed", "slot", "door", "hearts")
LABELS = []


def energy_orb(ctx, x, y, r, a=1.0):
    PR.glow(ctx, x, y, r * 3.2, (1.0, 0.30, 0.25), 0.45 * a)
    PR.glow(ctx, x, y, r * 1.4, (1.0, 0.65, 0.55), 0.9 * a)
    ctx.set_source_rgba(1.0, 0.95, 0.9, a)
    ctx.arc(x, y, r * 0.45, 0, 2 * math.pi)
    ctx.fill()


def draw_orbs(ctx, t):
    """A Distraction carrega a mão (energia vermelha) e lança uma bola que rebenta onde a tentação aparece."""
    for e in near_events(t, 0.5, 0.5):
        if e["kind"] not in ORB_KINDS or (e["kind"] in THROWN and e["mode"] not in ("throw", "hover") and e["kind"] != "slot"):
            continue
        tp = e["tp"]
        car = e["carry"]
        if tp - car <= t < tp:
            hx, hy = dist_hand(t)
            k = clamp((t - (tp - car)) / max(0.1, car))
            energy_orb(ctx, hx, hy, 8 + 10 * k + 2 * math.sin(t * 30), 0.6 + 0.4 * k)
        elif tp <= t < tp + ORB:
            st = dist_hand(tp)
            sp = spawn_pt(e)
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_ADD)
            for j in range(7):
                u = clamp((t - tp - j * 0.025) / ORB)
                x = lerp(st[0], sp[0], u)
                y = lerp(st[1], sp[1], u) - 70 * 4 * u * (1 - u)
                energy_orb(ctx, x, y, 16 * (1 - j / 8), (1 - j / 7) * (0.9 if j else 1.0))
            ctx.restore()


def collect_labels(t):
    """Etiqueta de cada tentação (como os nomes das personagens): aparece com ela, sai no golpe."""
    for e in EVENTS:
        cap = e.get("cap")
        if not cap or e["kind"] == "wave":
            continue
        on, off = e["con"], e["coff"]
        if t < on or t > off + 0.25:
            continue
        if e["mode"] == "hover":
            sp = hover_pt(e, t)
        elif e["kind"] == "hearts":
            c = swarm_center(min(t, off))
            sp = (c[0], c[1] - 40)
        else:
            sp = spawn_pt(e)
        if sp is None:
            continue
        a = clamp((t - on) / 0.12) * (1 - clamp((t - off) / 0.25))
        LABELS.append((cap, sp[0], sp[1] - LBL_UP.get(e["kind"], 80), a))


def dist_hand(t):
    p, sc, al, vis = dist_state(t)
    return rig.solve(p, -1, sc)["hn"]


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
    elif kind in ("hearts", "hearts1"):
        PR.heart(ctx, 1.0, a)
    elif kind == "likes":
        PR.like_bubble(ctx, kw.get("label", "+1.2K"), a)
    elif kind == "cart":
        ctx.save(); ctx.scale(0.8, 0.8); PR.cart(ctx, t, a, kw.get("wheel", 0.0)); ctx.restore()


def shards_of(e, n=24, **kw):
    cols = SHARD_COLS.get(e["kind"].rstrip("1"), SHARD_COLS.get(e["kind"], [(1, 1, 1)]))
    return PR.Shards(1000 + e["id"] * 7, n, cols, **kw)


def coins(ctx, x, y, dt, seed, n=14, up=1.0, spread=380):
    rnd = random.Random(seed * 3 + 1)
    for i in range(n):
        vx = rnd.uniform(-spread, spread)
        vy = rnd.uniform(-760, -300) * up
        life = rnd.uniform(0.9, 1.4)
        if dt < 0 or dt > life:
            continue
        PR.coin(ctx, x + vx * dt, y + vy * dt + 800 * dt * dt, 9, dt * 14 + i,
                a=1 - max(0, (dt - life * 0.7) / (life * 0.3)))


def draw_thrown(ctx, t, e, layer):
    """Atirado da mão da Distraction (tp) até ao golpe (th); depois o resultado do golpe."""
    tp, th, kind = e["tp"], e["th"], e["kind"]
    car = e["carry"]
    ta = tp + ORB
    if t < ta or t > th + 1.6:
        return
    tgt = hit_point(e)
    if layer != "front":
        return
    if t < th:
        sp = spawn_pt(e)
        hv = hover_pt(e, t)
        k_in = M.ease_io(clamp((t - ta) / 0.35))
        k_go = M.ease_in(clamp((t - (th - 0.22)) / 0.22))
        x = lerp(lerp(sp[0], hv[0], k_in), tgt[0], k_go)
        y = lerp(lerp(sp[1], hv[1], k_in), tgt[1], k_go)
        sc = 0.95 * M.back_out(clamp((t - ta) / 0.22), 2.0)
        count = max(1, 5 - int((t - ta) / PER))
        ctx.save()
        PR.place(ctx, x, y, max(0.02, sc), 0.10 * math.sin(t * 4) * (1 - k_go))
        draw_prop(ctx, kind, t, vib=1.0, count=count)
        ctx.restore()
        if kind == "phone":
            nb = int((t - ta) / PER)
            for j in range(max(0, nb - 1), nb + 1):
                dj = t - (ta + j * PER)
                if 0 <= dj < 1.1:
                    ctx.save()
                    PR.place(ctx, x + 40 + 20 * (j % 2), y - 70 - 90 * dj, max(0.02, 0.55 * M.back_out(min(1, dj / 0.2))), 0)
                    PR.like_bubble(ctx, ["+12", "+48", "+99", "+3K", "+9K"][j % 5], a=1 - dj / 1.1)
                    ctx.restore()
        if t < ta + 0.35:
            PR.smoke_puff(ctx, sp[0], sp[1], t - ta, col=(0.95, 0.35, 0.30), size=0.9, dur=0.35, seed=e["id"])
        return
    dt = t - th
    out = e["out"]
    if out != "crush":
        PR.impact(ctx, tgt[0] - HALF.get(kind, 30) * 0.6, tgt[1], dt, 1.0, seed=e["id"])
    if out == "knock":
        x = tgt[0] - 380 * dt
        y = tgt[1] - 700 * dt + 1100 * dt * dt
        ctx.save()
        PR.place(ctx, x, y, 0.95, -0.3 - 9 * dt)
        draw_prop(ctx, kind, t, vib=0.0)
        ctx.restore()
    elif out == "layers":
        shards_of(e, 26, size=(6, 14)).draw(ctx, tgt[0], tgt[1], dt)
        if dt < 0.55:
            ctx.save()
            PR.place(ctx, tgt[0] + 120 * dt, tgt[1] - 260 * dt + 700 * dt * dt, 0.95, 1.6 * dt)
            draw_prop(ctx, kind, t, a=1 - dt / 0.55, sep=1 + 5 * dt)
            ctx.restore()
    elif out == "crush":
        # fica na mão, é esmagado e cai em pedaços
        J = rig.solve(disc_pose(t), 1)
        hx, hy = J["hn"]
        if dt < 0.42:
            sq = 1 - 0.55 * ramp(dt, 0.08, 0.35)
            ctx.save()
            PR.place(ctx, hx + 14, hy - 8, 0.9, 0.2)
            ctx.scale(sq, 1.0 / max(0.6, sq) * 0.8)
            draw_prop(ctx, kind, t)
            ctx.restore()
        if dt > 0.12:
            PR.impact(ctx, hx + 10, hy - 6, dt - 0.12, 0.7, seed=e["id"] + 50)
        shards_of(e, 18, speed=(120, 360), spread=(-2.8, 0.0), life=1.0).draw(ctx, hx + 10, hy, dt - 0.35)
    elif out == "launch":
        x = tgt[0] + 60 * dt
        y = tgt[1] - 1100 * dt + 900 * dt * dt
        ctx.save()
        PR.place(ctx, x, y, 1.0, 5 * dt)
        draw_prop(ctx, kind, t, a=clamp(1.4 - dt), spin=1.0)
        ctx.restore()
        coins(ctx, tgt[0], tgt[1], dt, e["id"], n=22)
    elif out == "coins":
        coins(ctx, tgt[0], tgt[1], dt, e["id"], n=26, spread=520)
        shards_of(e, 30).draw(ctx, tgt[0], tgt[1], dt)
    elif out == "pop":
        if dt < 0.12:
            ctx.save()
            PR.place(ctx, tgt[0], tgt[1], 1.0 + 3 * dt, 0)
            draw_prop(ctx, kind, t, a=1 - dt / 0.12)
            ctx.restore()
        PR.Shards(e["id"] * 31, 14, SHARD_COLS["hearts"], size=(4, 10), speed=(220, 520),
                  spread=(-math.pi, math.pi), grav=900, life=0.7).draw(ctx, tgt[0], tgt[1], dt)
    else:  # shatter
        if kind == "tv" and dt < 0.08:
            ctx.save()
            PR.place(ctx, tgt[0], tgt[1], 0.95, 0.1)
            draw_prop(ctx, kind, t, count=4, crack=1.0)
            ctx.restore()
        shards_of(e, 30 if kind in ("tv", "slot") else 22).draw(ctx, tgt[0], tgt[1], dt)


def swarm_center(t):
    b = M.climb(S(t))
    return b["px"] + 40, b["py"] - 115


def draw_swarm(ctx, t, e, layer):
    """Corações e contadores de 'likes' a rodar à volta dele (a crescer); rebentam todos nas palmas."""
    if layer != "front":
        return
    ta, th = e["tp"] + ORB, e["th"]
    if t < ta or t > th + 1.0:
        return
    sp = spawn_pt(e)
    n = 8
    if t < th:
        c = swarm_center(t)
        g = M.ease_out(clamp((t - ta) / 0.5))
        for i in range(n):
            ang = 2 * math.pi * i / n + (t - ta) * 1.6
            x = lerp(sp[0], c[0] + 150 * g * math.cos(ang), g)
            y = lerp(sp[1], c[1] + 95 * g * math.sin(ang), g) + 8 * math.sin(t * 6 + i)
            ctx.save()
            PR.place(ctx, x, y, 0.55 + 0.45 * g, 0.2 * math.sin(t * 4 + i))
            if i % 3 == 1:
                draw_prop(ctx, "likes", t, label="+%dK" % int(1 + (t - ta) * 4 + i))
            else:
                draw_prop(ctx, "hearts", t)
            ctx.restore()
        if t < ta + 0.4:
            PR.smoke_puff(ctx, sp[0], sp[1], t - ta, col=(0.95, 0.35, 0.3), size=1.0, dur=0.4, seed=8)
        return
    dt = t - th
    c = swarm_center(th)
    PR.impact(ctx, c[0], c[1], dt, 2.0, seed=7)
    for i in range(n):
        ang = 2 * math.pi * i / n + (th - ta) * 1.6
        x, y = c[0] + 150 * math.cos(ang), c[1] + 95 * math.sin(ang)
        if dt < 0.1:
            ctx.save()
            PR.place(ctx, x, y, 1.0 + 3 * dt, 0)
            draw_prop(ctx, "likes" if i % 3 == 1 else "hearts", t, a=1 - dt / 0.1, label="+99K")
            ctx.restore()
        PR.Shards(e["id"] * 31 + i, 10, SHARD_COLS["hearts"], size=(4, 10), speed=(200, 520),
                  spread=(-math.pi, math.pi), grav=900, life=0.7).draw(ctx, x, y, dt)


def draw_ground(ctx, t, e, layer):
    kind, th, tp = e["kind"], e["th"], e["tp"]
    if kind == "bed":
        ta = tp + ORB
        if t < ta or t > th + 1.3:
            return
        bx, by = spawn_pt(e)
        tilt = -math.atan2(RISE, RUN) * 0.5
        if t < th:
            if layer != "back":
                return
            g = M.back_out(clamp((t - ta) / 0.25), 2.0)
            ctx.save()
            PR.place(ctx, bx, by + 6, max(0.02, 0.68 * g), tilt)
            PR.bed(ctx, t, 1.0)
            ctx.restore()
            if t < ta + 0.4:
                PR.smoke_puff(ctx, bx, by - 20, t - ta, col=(0.95, 0.35, 0.3), size=1.1, dur=0.4, seed=3)
        else:
            if layer != "front":
                return
            dt = t - th
            PR.impact(ctx, bx - 70, by - 10, dt, 1.3, seed=e["id"])
            if dt < 1.0:
                ctx.save()
                PR.place(ctx, bx + 420 * dt, by - 700 * dt + 700 * dt * dt, 0.68, tilt - 6 * dt)
                PR.bed(ctx, t, clamp(1.3 - dt * 1.3), sign=False)
                ctx.restore()
            PR.Shards(e["id"] * 13, 26, [(1, 1, 1), (0.92, 0.92, 0.96), (0.4, 0.55, 0.95)], size=(5, 12),
                      speed=(150, 500), spread=(-2.9, -0.2), grav=500, life=1.4, spin=4).draw(ctx, bx - 30, by - 30, dt)
    elif kind == "slot":
        # cai no degrau à frente e cospe moedas até ao gancho
        ta = tp + ORB
        t_land = ta + 0.15
        if t < ta or t > th + 1.6:
            return
        land = spawn_pt(e)
        if layer != "front":
            return
        if t < t_land:
            u = (t - ta) / (t_land - ta)
            ctx.save(); PR.place(ctx, land[0], land[1] - 90 * (1 - u * u), M.back_out(u), 0); draw_prop(ctx, "slot", t)
            ctx.restore()
            PR.smoke_puff(ctx, land[0], land[1], t - ta, col=(0.95, 0.35, 0.30), size=1.0, dur=0.35, seed=e["id"])
        elif t < th:
            sq = 1 + 0.12 * M.wobble(t - t_land, 5, 7)
            ctx.save(); PR.place(ctx, land[0], land[1] + 66 * (1 - sq) * 0, 1.0, 0)
            ctx.scale(1 / sq, sq)
            draw_prop(ctx, "slot", t, spin=1.0)
            ctx.restore()
            coins(ctx, land[0], land[1] + 20, (t - t_land) % 0.55, int((t - t_land) / 0.55) + 40, n=4, up=0.6)
        else:
            dt = t - th
            PR.impact(ctx, land[0], land[1] - 30, dt, 1.4, seed=e["id"])
            if dt < 0.1:
                ctx.save(); PR.place(ctx, land[0], land[1] + 20 * dt / 0.1, 1.0, 0); ctx.scale(1.15, 0.7)
                draw_prop(ctx, "slot", t); ctx.restore()
            coins(ctx, land[0], land[1] - 20, dt, e["id"], n=30, spread=560)
            shards_of(e, 34, size=(8, 20)).draw(ctx, land[0], land[1] - 20, dt)
    elif kind == "drinks":
        # cai dos destroços da onda (aterra na batida 1) e espera no degrau até ao pontapé giratório
        t_land = tp + PER
        if t < tp or t > th + 1.6:
            return
        x_hit = M.climb(S(th))["px"] + 120
        n = math.floor(x_hit / RUN)
        land = ((n + 0.5) * RUN, -n * RISE - 60)
        if t < th:
            if layer != "back":
                return
            u = clamp((t - tp) / (t_land - tp))
            y = land[1] - 700 * (1 - u) ** 2
            sq = 1 + 0.15 * M.wobble(t - t_land, 4, 6)
            ctx.save()
            PR.place(ctx, land[0], y, 1.0, 0.4 * (1 - u))
            ctx.scale(1 / sq, sq)
            draw_prop(ctx, "drinks", t, tip=0.25 * M.wobble(t - t_land, 3, 3))
            ctx.restore()
        else:
            if layer != "front":
                return
            dt = t - th
            PR.impact(ctx, land[0] - 50, land[1] - 10, dt, 1.3, seed=e["id"])
            if dt < 0.9:
                ctx.save()
                PR.place(ctx, land[0] + 300 * dt, land[1] - 600 * dt + 900 * dt * dt, 1.0, 7 * dt)
                draw_prop(ctx, "drinks", t, a=clamp(1.2 - dt * 1.3), tip=1.0)
                ctx.restore()
            PR.Shards(e["id"] * 11, 36, SHARD_COLS["drinks"], size=(5, 14), speed=(300, 800),
                      spread=(-2.6, -0.2), life=1.2).draw(ctx, land[0], land[1] - 60, dt)
    elif kind == "cart":
        t1 = e["t1"]
        ta = tp + ORB
        if t < ta or t > th + 1.4:
            return
        foot_x = lambda tt: rig.solve(disc_pose(tt), 1)["toen"][0]  # noqa: E731
        if t < t1:
            if layer != "back":
                return
            x_stop = foot_x(t1) + 62
            st_x = x_stop + 170
            u = clamp((t - ta) / (t1 - ta))
            if t < ta + 0.4:
                PR.smoke_puff(ctx, st_x, ST.ground(st_x) - 50, t - ta, col=(0.95, 0.35, 0.3), size=1.0, dur=0.4,
                              seed=4)
            x = lerp(st_x, x_stop, M.ease_in(u) * 0.5 + u * 0.5)
            gy = ST.ground(x) - 36 - abs(math.sin(t * 16)) * 10 * (1 - u)
            ctx.save(); PR.place(ctx, x, gy, 1.0, -0.15); draw_prop(ctx, "cart", t, wheel=t * 25); ctx.restore()
        elif t < th:
            if layer != "back":
                return
            x = foot_x(min(t, th - 0.3)) + 62
            gy = ST.ground(x) - 36
            j = 3 * math.sin(t * 40) * (1 - ramp(t, t1 + 0.2, t1 + 0.4))
            ctx.save(); PR.place(ctx, x + j, gy, 1.0, -0.15); draw_prop(ctx, "cart", t, wheel=0); ctx.restore()
        else:
            if layer != "front":
                return
            dt = t - th
            x0 = foot_x(th - 0.3) + 62
            y0 = ST.ground(x0) - 36
            PR.impact(ctx, x0 - 50, y0, dt, 1.0, seed=e["id"])
            pd = dist_idle(th + 0.35)
            # voa escada acima por cima da cabeça da Distraction
            x = x0 + 720 * dt
            y = y0 - 1000 * dt + 520 * dt * dt
            ctx.save(); PR.place(ctx, x, y, 1.0, -0.15 - 5 * dt); draw_prop(ctx, "cart", t, wheel=t * 40)
            ctx.restore()
            shards_of(e, 10).draw(ctx, x0, y0 - 20, dt)
    elif kind == "door":
        # porta da festa: nasce num degrau à frente, abre com luzes; pontapé lateral fecha-a e rebenta-a
        ta = tp + ORB
        if t < ta or t > th + 1.5:
            return
        toe = rig.solve(disc_pose(th), 1)["toen"]
        n = math.floor((toe[0] + 40) / RUN)
        x = (n + 0.5) * RUN + 30
        gy = -n * RISE
        if t < th:
            if layer != "back":
                return
            grow = M.back_out(clamp((t - ta) / 0.25))
            open_k = ramp(t, ta + 0.15, ta + 0.4) * (1 - ramp(t, th - 0.08, th))
            ctx.save()
            ctx.translate(x, gy)
            ctx.scale(1.0, max(0.01, grow))
            PR.door(ctx, t, open_k, 1.0)
            ctx.restore()
        else:
            if layer != "front":
                return
            dt = t - th
            if dt < 0.07:
                ctx.save(); ctx.translate(x + 30 * dt / 0.07, gy); PR.door(ctx, t, 0.0, 1.0); ctx.restore()
            PR.impact(ctx, x - 50, gy - 100, dt, 1.3, seed=e["id"])
            PR.Shards(e["id"] * 5, 34, SHARD_COLS["door"], size=(10, 26), speed=(250, 750),
                      spread=(-2.2, 0.2), life=1.4).draw(ctx, x, gy - 100, dt)


def draw_girls(ctx, t, e):
    th = e["th"]
    tp = e["tp"] + ORB
    if t < tp or t > th + 0.55:
        return
    J = rig.solve(disc_pose(t), 1)
    hand = J["hn"]
    first_hand = hand
    for i, (style, dn) in enumerate(((GIRL1, 1.5), (GIRL2, 2.6))):
        s = S(t) + dn
        p = M.climb(s, f=-1, backward=True, lean=-0.05, arm_amp=0.2)
        a_in = clamp((t - tp) / 0.12)
        if t < tp + 0.35:
            PR.smoke_puff(ctx, p["px"], p["py"] - 40, t - tp, col=(0.9, 0.45, 0.55), size=0.8, dur=0.4, seed=i + 7)
        kpull = ramp(t, tp + 0.1, tp + 0.3) * (1 - ramp(t, th - 0.02, th + 0.05))
        p["lean"] = lerp(p["lean"], -0.45, kpull)
        p["head"] += 0.15 * math.sin(t * 8 + i) * kpull
        Jg = rig.solve(p, -1)
        tgt = hand if i == 0 else first_hand
        if kpull > 0:
            sh = Jg["sh"]
            lam = p["lean"]
            dx, dy = (tgt[0] - sh[0]) * -1, tgt[1] - sh[1]
            c, sn = math.cos(-lam), math.sin(-lam)
            lx, ly = c * dx - sn * dy, sn * dx + c * dy
            p = rig.blend(p, dict(hnx=lx, hny=ly), kpull)
            p = rig.blend(p, dict(hfx=10, hfy=60), kpull)
        Jg = rig.solve(p, -1)
        if i == 0:
            first_hand = Jg["hf"]
        if t < th:
            rig.contact_shadow(ctx, Jg, ST.ground, a_in)
            rig.draw(ctx, p, style, f=-1, J=Jg, alpha=a_in)
        else:
            dt = t - th
            if dt < 0.12:
                pp = dict(p)
                pp["rot"] = -6 * dt
                rig.draw(ctx, pp, style, f=-1, alpha=1 - dt / 0.12)
            PR.smoke_puff(ctx, p["px"], p["py"] - 50, dt, col=(0.9, 0.45, 0.55), size=1.0, dur=0.5, seed=i + 3)


TAGS = []


def draw_ghosts(ctx, t, e):
    """FEAR + DOUBT agarram-lhe os braços (antes do drop) e são desfeitos pela onda de choque."""
    tp, th = e["tp"], e["th"]
    t_in = tp - PER
    if t < t_in or t > th + 0.8:
        return
    J = rig.solve(disc_pose(t), 1)
    sh, nb = J["sh"], J["nb"]
    for name, col, side in (("FEAR", (0.30, 0.36, 0.55), -1), ("DOUBT", (0.42, 0.34, 0.50), 1)):
        hold = (sh[0] - 105, sh[1] - 20) if side < 0 else (sh[0] + 110, sh[1] - 80)
        if t < tp:
            u = M.ease_out((t - t_in) / (tp - t_in))
            start = (hold[0] - 60, hold[1] + 160) if side < 0 else (hold[0] + 40, hold[1] + 170)
            x, y = lerp(start[0], hold[0], u), lerp(start[1], hold[1], u)
            reach, a = u * 0.5, clamp((t - t_in) / 0.15)
        elif t < th:
            x, y = hold[0] + 4 * math.sin(t * 13), hold[1]
            reach, a = 0.5, 1.0
        else:
            dt = t - th
            x, y = hold[0] + side * 600 * dt, hold[1] - 250 * dt
            reach, a = 0.0, max(0.0, 1 - dt / 0.3)
            PR.smoke_puff(ctx, hold[0] + side * 50, hold[1], dt, col=(0.45, 0.48, 0.62), size=1.1, dur=0.7,
                          seed=side + 5)
        if a <= 0:
            continue
        ctx.save()
        ctx.translate(x, y)
        PR.ghost(ctx, name, t, a, f=-side, reach=reach, col=col)
        ctx.restore()
        TAGS.append((name, x, y - 112, a))
    if t >= th:
        PR.impact(ctx, nb[0], nb[1] + 30, t - th, 1.5, seed=e["id"])


def draw_ghost1(ctx, t, e):
    """FEAR (atravessado a andar) ou DOUBT (ombro), lançados pela Distraction."""
    tp, th = e["tp"], e["th"]
    if t < tp - 0.1 or t > th + 0.8:
        return
    name = e["kind"].upper()
    col = (0.30, 0.36, 0.55) if name == "FEAR" else (0.42, 0.34, 0.50)
    J = rig.solve(disc_pose(th), 1)
    tgt = (J["chest"][0] + (5 if name == "FEAR" else 70), J["chest"][1] - 25)
    st = dist_hand(tp)
    if t < th:
        u = clamp((t - tp) / (th - tp))
        x = lerp(st[0], tgt[0], M.ease_in(u) * 0.6 + 0.4 * u)
        y = lerp(st[1] - 40, tgt[1], u) - 60 * math.sin(math.pi * u)
        a = clamp((t - tp) / 0.12)
        reach = 0.8 * u
        if t < tp + 0.3:
            PR.smoke_puff(ctx, st[0], st[1], t - tp, col=(0.45, 0.48, 0.62), size=0.6, dur=0.3, seed=e["id"])
    else:
        dt = t - th
        if name == "FEAR":
            # ele passa através: o fantasma desfaz-se em fumo à volta dele
            x, y = tgt[0] - 40 * dt, tgt[1]
            a = max(0.0, 0.85 - dt / 0.25)
            PR.smoke_puff(ctx, tgt[0], tgt[1], dt, col=(0.45, 0.48, 0.62), size=1.2, dur=0.7, seed=e["id"])
        else:
            x, y = tgt[0] + 700 * dt, tgt[1] - 300 * dt
            a = max(0.0, 1 - dt / 0.35)
            PR.impact(ctx, tgt[0] - 40, tgt[1], dt, 1.2, seed=e["id"])
            PR.smoke_puff(ctx, tgt[0] + 40, tgt[1], dt, col=(0.5, 0.42, 0.6), size=1.0, dur=0.6, seed=e["id"])
        reach = 0.0
    if a <= 0:
        return
    ctx.save()
    ctx.translate(x, y)
    PR.ghost(ctx, name, t, a, f=-1, reach=reach, col=col)
    ctx.restore()
    TAGS.append((name, x, y - 112, a))


WAVE_KINDS = ["phone", "tv", "burger", "controller", "slot", "drinks", "cart", "hearts", "likes", "hearts"]


def draw_wave(ctx, t, layer):
    """13,3-14,7 s: onda vermelho-escura gigante por cima da Distraction com tudo lá dentro; no drop rebenta."""
    e = [x for x in EVENTS if x["kind"] == "wave"][0]
    t0, t1 = e["tp"], e["th"]
    if t < t0 or t > t1 + 1.6:
        return
    pd = dist_idle(min(t, t1))
    cx, cy = pd["px"] - 30, pd["py"] - 250
    if t < t1:
        if layer != "back":
            return
        g = M.ease_out((t - t0) / 0.8)
        k_hang = ramp(t, 13.9, t1)
        R = 270 * g
        TAGS.append(("EVERYTHING AT ONCE", cx - 110 * k_hang, cy + 50 * k_hang - R * 0.8 - 20, min(1.0, g * 2)))
        ctx.save()
        ctx.translate(cx - 110 * k_hang, cy + 50 * k_hang)
        rot = t * 1.4
        for layer_i in range(3):
            rr = R * (1 - layer_i * 0.22)
            ctx.save()
            ctx.rotate(rot * (1 + 0.3 * layer_i))
            ctx.move_to(rr, 0)
            for i in range(1, 49):
                ang = 2 * math.pi * i / 48
                wob = 1 + 0.08 * math.sin(ang * 5 + t * 6 + layer_i)
                ctx.line_to(rr * wob * math.cos(ang), rr * wob * 0.8 * math.sin(ang))
            ctx.close_path()
            gg = cairo.RadialGradient(0, 0, rr * 0.2, 0, 0, rr)
            gg.add_color_stop_rgba(0, 0.35, 0.06, 0.08, 0.25)
            gg.add_color_stop_rgba(1, 0.80, 0.25, 0.22, 0.55 - layer_i * 0.12)
            ctx.set_source(gg)
            ctx.fill_preserve()
            ctx.set_source_rgba(0.10, 0.02, 0.03, 0.6)
            ctx.set_line_width(3)
            ctx.stroke()
            ctx.restore()
        for i, kd in enumerate(WAVE_KINDS):
            ang = 2 * math.pi * i / len(WAVE_KINDS) + t * 2.0
            rr = R * (0.35 + 0.35 * ((i * 37) % 10) / 10)
            ctx.save()
            PR.place(ctx, rr * math.cos(ang), rr * 0.8 * math.sin(ang), 0.55 * g, ang * 0.5)
            draw_prop(ctx, kd, t, vib=1.0)
            ctx.restore()
        ctx.restore()
        return
    if layer != "front":
        return
    dt = t - t1
    J = rig.solve(disc_pose(t1), 1)
    hx, hy = J["hn"]
    PR.impact(ctx, hx, hy - 20, dt, 2.4, seed=99)
    rnd = random.Random(5)
    for i, kd in enumerate(WAVE_KINDS):
        if kd == "drinks":
            continue
        ang = rnd.uniform(-math.pi, 0.3)
        v = rnd.uniform(700, 1200)
        x = hx + v * math.cos(ang) * dt
        y = hy + v * math.sin(ang) * dt + 900 * dt * dt
        if dt < 1.0:
            ctx.save()
            PR.place(ctx, x, y, 0.6, ang + 6 * dt)
            draw_prop(ctx, kd, t, a=clamp(1.2 - dt * 1.2))
            ctx.restore()
    PR.Shards(77, 60, [(0.80, 0.25, 0.22), (0.45, 0.08, 0.10), (1.0, 0.6, 0.5)], size=(10, 26),
              speed=(500, 1300), spread=(-math.pi, 0.4), life=1.3).draw(ctx, hx, hy, dt)


def smear(ctx, t, joint, dur=0.10, width=14, a=0.35):
    """Rasto de movimento de uma articulação da Discipline (golpes rápidos)."""
    pts = []
    for i in range(7):
        tt = t - dur * i / 6
        pts.append(rig.solve(disc_pose(tt), 1)[joint])
    d = sum(math.hypot(pts[i][0] - pts[i + 1][0], pts[i][1] - pts[i + 1][1]) for i in range(6))
    if d < 45:
        return
    for i in range(6):
        k = 1 - i / 6
        ctx.move_to(*pts[i])
        ctx.line_to(*pts[i + 1])
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(width * k)
        ctx.set_source_rgba(1, 0.97, 0.9, a * k)
        ctx.stroke()


SMEAR = dict(punch=("hn",), upper=("hn", "hf"), swat=("hn",), kick=("toen",), sidekick=("toen",),
             spinkick=("toen",), stopkick=("toen",), elbow=("en",), knee=("kn",), hammer=("hn",),
             backfist=("hn",), jumpupper=("hn",), jabs=("hn", "hf"), headbutt=("hc",), judo=("hn",))


# ---------------------------------------------------------------- câmara, luz, ritmo
def pulse(t):
    k = (t - DROP) / PER
    ph = k - math.floor(k)
    return math.exp(-ph * PER / 0.14)


STRONG = [B(-16), B(-11), B(-7), B(-4), B(0), B(5), B(7), B(11), B(16), B(20), B(24)]


def cam_at(t):
    s = S(t)
    lx = (s + 0.55) * RUN + ST.CHAR_OFF[0]
    ly = -(s + 0.1) * RISE + ST.CHAR_OFF[1]
    tl = t % DUR
    z = 1.62
    z += 0.10 * ramp(tl, 13.3, 14.5) * (1 - ramp(tl, DROP - 0.12, DROP + 0.02))      # aproxima na pausa
    zj = ramp(tl, JUMP["tp"] - 0.1, JUMP["tp"] + 0.4) * (1 - ramp(tl, JUMP["th"] + 0.1, JUMP["t_slam"] + 0.4))
    z -= 0.32 * zj                                                                 # recua para o salto
    z += 0.022 * pulse(t) * (1 if DROP <= tl else 0.35)
    sx = sy = 0.0
    for b in STRONG:
        for off in (0, DUR, -DUR):
            dt = t - (b + off)
            if 0 <= dt < 0.6:
                amp = 11 if abs(b - DROP) < 0.01 or abs(b - JUMP["t_slam"]) < 0.01 else 5
                if abs(b - T_TOP) < 0.01:
                    amp = 3
                sx += amp * M.wobble(dt, 9, 9)
                sy += amp * 0.7 * M.wobble(dt + 0.05, 8, 9)
    ke = ramp(tl, 30.2, 32.6)
    z -= 0.16 * ke
    roll = 0.006 * math.sin(2 * math.pi * t / DUR * 3) * (1 - ke)
    up = 120 * zj + 120 * ke
    return ST.Cam(lx + 112 + 60 * zj + sx / z, ly - 95 - up + sy / z, z, roll, 540, 1170)


def light_at(t):
    tl = t % DUR
    base = 0.85
    win = 0.4 * ramp(tl, JUMP["t_slam"] - 0.05, JUMP["t_slam"] + 0.6) + 0.6 * ramp(tl, T_TOP - 0.1, T_TOP + 0.3)
    dark = 0.35 * ramp(tl, B(-5) - 0.05, B(-5) + 0.1) * (1 - ramp(tl, B(-4) - 0.02, B(-4) + 0.1))
    return base + 1.0 * win - dark + (0.10 if tl < DROP else 0.22) * pulse(t)


# ---------------------------------------------------------------- topo: foco de luz dourado
def spotlight(ctx, t, front=False):
    """Foco de luz dourado à espera no patamar do topo (acende de vez quando ele entra, 32,13 s)."""
    px = M.climb(S_STOP)["px"]
    gy = ST.ground(px)
    k = 0.30 + 0.70 * ramp(t, T_TOP - 0.08, T_TOP + 0.25)
    flash = math.exp(-max(0.0, t - T_TOP) / 0.25) if t >= T_TOP else 0.0
    col = (1.0, 0.80, 0.42)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_SCREEN if front else cairo.OPERATOR_ADD)
    a = (0.16 if front else 0.42) * k + (0.0 if front else 0.25 * flash)
    top_y = gy - 1500
    g = cairo.LinearGradient(0, top_y, 0, gy)
    g.add_color_stop_rgba(0, *col, a * 0.15)
    g.add_color_stop_rgba(0.7, *col, a * 0.6)
    g.add_color_stop_rgba(1, *col, a)
    ctx.set_source(g)
    ctx.move_to(px - 70, top_y)
    ctx.line_to(px + 70, top_y)
    ctx.line_to(px + 150, gy)
    ctx.line_to(px - 150, gy)
    ctx.close_path()
    ctx.fill()
    if not front:
        ctx.save()
        ctx.translate(px, gy + 2)
        ctx.scale(170, 34)
        rg = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        rg.add_color_stop_rgba(0, *col, 0.75 * k + 0.3 * flash)
        rg.add_color_stop_rgba(1, *col, 0.0)
        ctx.set_source(rg)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()
    ctx.restore()


# ---------------------------------------------------------------- legendas
def captions(ctx, t):
    """Legenda grande de cada tentação: entra com a tentação, é riscada no golpe e sai."""
    for e in EVENTS:
        cap = e.get("cap")
        if not cap:
            continue
        on, off = e["con"], e["coff"]
        if t < on or t > off + 0.45:
            continue
        k_in = M.back_out(clamp((t - on) / 0.22), 1.8)
        strike = clamp((t - off) / 0.12)
        fade = 1 - clamp((t - off - 0.12) / 0.3)
        sc = max(0.05, k_in)
        size = 66
        y = 430 + 14 * (1 - fade)
        ctx.save()
        ctx.translate(540, y)
        ctx.scale(sc, sc)
        ctx.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)
        sp = 4.0
        w = sum(ctx.text_extents(ch).x_advance + sp for ch in cap) - sp
        xx = -w / 2
        ctx.new_path()
        for ch in cap:
            ctx.move_to(xx, 0)
            ctx.text_path(ch)
            xx += ctx.text_extents(ch).x_advance + sp
        ctx.set_source_rgba(0.03, 0.02, 0.03, 0.9 * fade)
        ctx.set_line_width(10)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
        ctx.set_source_rgba(1.0, 0.97, 0.92, fade)
        ctx.fill()
        # etiqueta pequena por cima: de onde vem
        ctx.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(24)
        lab = "DISTRACTION THROWS"
        lw = sum(ctx.text_extents(ch).x_advance + 5 for ch in lab) - 5
        xx = -lw / 2
        for ch in lab:
            ctx.move_to(xx, -size - 8)
            ctx.text_path(ch)
            xx += ctx.text_extents(ch).x_advance + 5
        ctx.set_source_rgba(0.03, 0.02, 0.03, 0.8 * fade)
        ctx.set_line_width(5)
        ctx.stroke_preserve()
        ctx.set_source_rgba(1.0, 0.55, 0.50, 0.95 * fade)
        ctx.fill()
        if strike > 0:
            ctx.move_to(-w / 2 - 14, -size * 0.36)
            ctx.line_to(-w / 2 - 14 + (w + 28) * strike, -size * 0.36 - 6 * strike)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_line_width(13)
            ctx.set_source_rgba(0.03, 0.02, 0.03, 0.9 * fade)
            ctx.stroke_preserve()
            ctx.set_line_width(8)
            ctx.set_source_rgba(0.92, 0.22, 0.20, fade)
            ctx.stroke()
        ctx.restore()


# ---------------------------------------------------------------- texto
def tag(ctx, s, x, y, rgb=(0.96, 0.95, 0.92), a=1.0, size=27):
    if a <= 0.01:
        return
    x = clamp(x, 120, 840)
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
    return _CACHE


def render(t, surf=None, fi=0):
    A = assets()
    if surf is None:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    cam = cam_at(t)
    L = light_at(t)
    s = S(t)
    k = (s - S0) / S_END
    ST.draw_wall(ctx, A["wall"], -k * 3 * 520, k * 2 * 620, dark=0.55)
    ST.depth_fog(ctx, W, H, 0.0, 0.6)
    LX, LY = 1180, -300
    ST.top_light(ctx, LX, LY, 0.55 * L, t, rays=False, r=900)
    # mundo
    ctx.save()
    cam.apply(ctx)
    A["stairs"].draw(ctx, cam, light=0.8 + 0.4 * (L - 0.85))
    ctx.translate(*ST.CHAR_OFF)
    evs = near_events(t)
    TAGS.clear()

    def layer_objs(layer):
        for e in evs:
            if e["kind"] in THROWN and e["mode"] in ("throw", "hover"):
                draw_thrown(ctx, t, e, layer)
            elif e["kind"] in ("bed", "slot", "drinks", "cart", "door"):
                draw_ground(ctx, t, e, layer)
            elif e["kind"] == "hearts":
                draw_swarm(ctx, t, e, layer)

    spotlight(ctx, t)
    layer_objs("back")
    draw_wave(ctx, t, "back")
    pd, sc, al, vis = dist_state(t)
    Jd = None
    tl = t % DUR
    if vis:
        Jd = rig.solve(pd, -1, sc)
        if T_BACK <= tl < T_BACK + 0.3:
            PR.smoke_puff(ctx, pd["px"], pd["py"] - 60, tl - T_BACK, col=(0.9, 0.35, 0.3), size=1.2, dur=0.3, seed=42)
        rig.contact_shadow(ctx, Jd, ST.ground, al)
        rig.draw(ctx, pd, DIST, f=-1, J=Jd, alpha=al)
    pdisc = disc_pose(t)
    J = rig.solve(pdisc, 1)
    for e in evs:
        if e["kind"] == "girls":
            draw_girls(ctx, t, e)
    rig.contact_shadow(ctx, J, ST.ground)
    # rastos dos golpes
    for e in near_events(t, 0.3, 0.3):
        for j in SMEAR.get(e["act"], ()):
            if -0.2 < t - e["th"] < 0.08 or ("hits" in e and any(-0.15 < t - h < 0.06 for h in e["hits"])):
                smear(ctx, t, j)
    rig.draw(ctx, pdisc, rig.WHITE, J=J)
    for e in evs:
        if e["kind"] == "ghosts":
            draw_ghosts(ctx, t, e)
        elif e["kind"] in ("fear", "doubt"):
            draw_ghost1(ctx, t, e)
    layer_objs("front")
    draw_orbs(ctx, t)
    draw_wave(ctx, t, "front")
    spotlight(ctx, t, front=True)
    ctx.restore()
    # luz por cima (só no canto de cima)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_SCREEN)
    g = cairo.RadialGradient(LX, LY, 0, LX, LY, 900 + 500 * (L - 0.85))
    g.add_color_stop_rgba(0, 1.0, 0.82, 0.55, 0.22 * min(2.0, L))
    g.add_color_stop_rgba(0.6, 1.0, 0.75, 0.45, 0.03 * L)
    g.add_color_stop_rgba(1, 1.0, 0.7, 0.4, 0.0)
    ctx.set_source(g)
    ctx.paint()
    ctx.restore()
    # etiquetas
    ox, oy = ST.CHAR_OFF

    def scr(pt):
        return cam.to_screen(pt[0] + ox, pt[1] + oy)

    hx, hy = scr(rig.head_top(J))
    tag(ctx, "DISCIPLINE", hx, hy - 26)
    if Jd is not None:
        dx, dy = scr(rig.head_top(Jd))
        in_air = JUMP["tp"] <= tl < T_BACK
        if not in_air:
            tag(ctx, "DISTRACTION", dx, dy - 26, rgb=(1.0, 0.62, 0.56), a=al)
    LABELS.clear()
    collect_labels(t)
    for name, gx, gy, ga in LABELS:
        sx, sy = scr((gx, gy))
        tag(ctx, name, sx, sy, rgb=(1.0, 0.80, 0.74), a=ga, size=28)
    for name, gx, gy, ga in TAGS:
        sx, sy = scr((gx, gy))
        tag(ctx, name, sx, sy, rgb=(0.80, 0.84, 0.96), a=ga, size=25)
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
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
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


def sheet(path, times, cols=6):
    from PIL import Image, ImageDraw, ImageFont
    tw, th_ = 270, 480
    rows = (len(times) + cols - 1) // cols
    im = Image.new("RGB", (cols * tw, rows * (th_ + 34)), (0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(os.path.join(ROOT, "lib", "fonts", "Oswald-Bold.ttf"), 24)
    for i, t in enumerate(times):
        s = render(t, fi=int(t * FPS))
        s.flush()
        a = np.ndarray((H, s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :W, [2, 1, 0]]
        fr = Image.fromarray(a.copy()).resize((tw, th_))
        dd = ImageDraw.Draw(fr)
        dd.line([(tw // 2, 0), (tw // 2, th_)], fill=(0, 255, 255), width=1)
        x, y = (i % cols) * tw, (i // cols) * (th_ + 34)
        im.paste(fr, (x, y + 34))
        d.text((x + 8, y + 2), f"{t:.2f}s", font=f, fill=(255, 255, 255))
    im.save(path, quality=88)


SHEET_T_OLD = [0.0, 0.85, 2.30, 3.78, 5.30, 5.60, 6.75, 7.40, 8.60, 9.60, 10.34, 11.40, 11.85, 13.0, 13.24, 14.2,
           14.75, 15.0, 16.85, 18.6, 19.8, 20.2, 21.25, 22.69, 23.42, 24.14, 24.87, 25.60, 26.33, 27.05, 27.80,
           28.50, 29.25, 30.6, 31.45, 32.0, 32.4, 33.0, 33.98, 34.25]


SHEET_T = [0.3, 0.6, 1.5, 2.6, 3.08, 3.6, 4.3, 5.3, 6.3, 6.71, 7.9, 8.6, 9.4, 9.62, 10.6, 11.3, 11.79, 13.8,
           14.75, 15.9, 16.6, 17.6, 18.33, 19.5, 19.78, 20.9, 21.6, 22.69, 23.9, 24.8, 25.9, 26.32, 27.1, 28.2,
           28.5, 29.23, 30.4, 31.4, 32.13, 32.8, 33.6, 34.25]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="")
    ap.add_argument("--dump", default="")
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--ver", default=VER)
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()
    ensure_font()
    if a.frames:
        os.makedirs(a.dump, exist_ok=True)
        for ts in a.frames.split(","):
            t = float(ts)
            render(t, fi=int(t * FPS)).write_to_png(os.path.join(a.dump, f"f_{t:06.2f}.png"))
        return
    sheet_path = os.path.join(ROOT, "out", a.ver + "_folha.jpg")
    if a.sheet:
        sheet(sheet_path, SHEET_T)
        print(sheet_path)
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
    sheet(sheet_path, SHEET_T)
    print(out, prev, sheet_path, f"{DUR:.2f}s", f"S_END={S_END}")


if __name__ == "__main__":
    main()
