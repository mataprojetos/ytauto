"""Stickman #007 · "WHO GETS OUT?" — estilo NÉON, 4 poços verticais lado a lado.

Parábola do burro no poço (gráficos nossos). Quatro personagens presos no fundo de poços estreitos com paredes de
néon: FEAR (roxo), EGO (azul elétrico), DISCIPLINE (dourado), DRUGS (verde ácido). No topo, bonecos cinzentos sem
cara ("os outros") atiram pedras com frases negativas. Fear deixa-se enterrar (aos ~10 s só se vê a mão); Ego recusa
as pedras, trepa sozinho, exibe-se e cai; Drugs agarra-se a uma "luz fácil" verde e é tapado sem lutar (o néon
apaga-se); Discipline sacode cada pedra e põe-se em cima. Pausa da música (13,5–14,6 s): tensão, câmara a aproximar.
DROP (14,70 s): chuva de pedras, a Discipline sobe ao ritmo (uma pedra a cada meia batida) e as frases formam uma
escada; ~21,9 s sai para a luz (explosão dourada), os cinzentos recuam. 26 s: "WHICH ONE ARE YOU?" e corte seco.

Gancho: frame 0 câmara no topo a olhar para o escuro dos poços, cai a pique (~0,9 s, motion blur + riscos) e ao
parar entra "WHO GETS OUT?" com tremor.

Música: X-COOL (music/x_cool.mp3) a começar no 0,00 s -> drop da música (14,70 s) = drop do vídeo. ~83,35 BPM.

    python3 stickman/videos/007_getsout.py                       # -> out/getsout_v1.mp4 + preview + folha
    python3 stickman/videos/007_getsout.py --frames 0,1,8 --dump /tmp/f
"""
import argparse
import math
import os
import random
import subprocess
import sys

import cairo
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import FPS, H, W, Writer, clamp, draw_text, ensure_font, lerp, ramp, smooth, text_width  # noqa: E402
from lib.fx import Particles, add_glow_hq, add_grain, rock_texture  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon as N  # noqa: E402
from lib.beats import BeatSync  # noqa: E402
from lib.ui import GOLD, fit_title  # noqa: E402

S.set_scale(1.5)
K = S.K

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "getsout_v1"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")
MUSIC_DROP, MUSIC_BPM = 14.698, 83.35      # medido com lib/beats.py (pausa 13,5–14,4 s)
DROP = MUSIC_DROP                           # música a começar no 0 -> drop do vídeo = drop da música
P = 60.0 / MUSIC_BPM
HP = P / 2
HANDLE = "@ThePsychArena"
DURATION = 28.0
NF = int(round(DURATION * FPS))


def beat(k):
    return DROP + k * P


# ---------- layout ----------
TOP, BOT = 620, 1520                 # boca e fundo dos poços
HALF = 85                            # meia largura interior
NAMES = ["FEAR", "EGO", "DISCIPLINE", "DRUGS"]
WC = {"FEAR": 150, "EGO": 360, "DISCIPLINE": 570, "DRUGS": 780}
GX = [40, 255, 465, 675, 890]        # cinzentos em cima das paredes
COL = {"FEAR": (0.70, 0.36, 1.0), "EGO": (0.16, 0.56, 1.0), "DISCIPLINE": (1.0, 0.78, 0.22),
       "DRUGS": (0.62, 1.0, 0.10)}
GRAY = (0.46, 0.47, 0.52)
LIGHT = (1.0, 0.84, 0.45)
SH = {"FEAR": 36, "EGO": 36, "DISCIPLINE": 36, "DRUGS": 26}
PHRASES = ["YOU CAN'T", "TOO WEAK", "NOBODY CARES", "GIVE UP", "LOSER", "NEVER"]
TEXT_MAX_X = 905
GRAY_SC = 0.85

T_TITLE = 0.9
T_PAUSE0, T_PAUSE1 = 13.45, 14.62
T_EXIT = beat(10)                     # 21,9 s: Discipline aterra lá em cima, explosão de luz
T_ASK = 26.0                          # "WHICH ONE ARE YOU?"

# ---------- pedras ----------
DISC_T = [beat(-18.5 + 3 * i) for i in range(6)] + [DROP + i * HP for i in range(19)]
FEAR_T = [beat(-18 + 4 * i) for i in range(4)] + [beat(0.25 + i) for i in range(6)]
FEAR_SHAT = [beat(6.75 + i) for i in range(3)]
EGO_SHAT = [beat(-17 + 3.5 * i) for i in range(5)] + [beat(0.5 + i) for i in range(10) if abs(beat(0.5 + i) - 18.42) > 0.3]
EGO_HIT = 18.42
DRUGS_T = [beat(-13) , beat(-7)] + [beat(0.5)]
DRUGS_SHAT = [beat(1.5 + i) for i in range(9)]


def ease_out(u, p=2.6):
    u = clamp(u)
    return 1 - (1 - u) ** p


class Stone:
    _probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))

    def __init__(self, well, idx, t_land, mode, slot=0, y1=None, x1=None, contact=None):
        r = random.Random(hash((well, idx, round(t_land, 3))) & 0xFFFF)
        wi = NAMES.index(well)
        self.well, self.t_land, self.mode, self.slot = well, t_land, mode, slot
        self.txt = PHRASES[(idx * 5 + wi * 2) % 6]
        self.w = min(158, text_width(self._probe, self.txt, 17, 1.0) + 30)
        self.h = 34
        c = WC[well]
        if mode == "pile":
            sh = SH[well]
            off = (-1) ** slot * (15 if well == "DISCIPLINE" else 9) + r.uniform(-3, 3)
            lim = HALF - self.w / 2 - 2
            self.x1 = c + clamp(off, -lim, lim)
            self.y1 = BOT - sh * (slot + 0.5)
            self.a1 = r.uniform(-0.05, 0.05)
        else:
            self.x1 = c + r.uniform(-30, 30) if x1 is None else x1
            self.y1 = y1
            self.a1 = r.uniform(-0.3, 0.3)
        gi = wi + (idx % 2)
        self.gray = gi
        d = 1 if c > GX[gi] else -1
        self.dir = d
        self.x0, self.y0 = GX[gi] + d * 33, TOP - 125
        fast = t_land >= DROP - 0.01
        self.g, self.v0 = (5600.0, 900.0) if fast else (2600.0, 0.0)
        self.contact = contact                      # (x, y) onde bate antes de escorregar (Discipline antes do drop)
        yc = contact[1] if contact else self.y1
        self.xc = contact[0] if contact else self.x1
        self.tc = t_land - (0.24 if contact else 0.0)
        dist = max(1.0, yc - self.y0)
        self.tau = (-self.v0 + math.sqrt(self.v0 ** 2 + 2 * self.g * dist)) / self.g
        self.t_rel = self.tc - self.tau
        self.spin = r.uniform(-2.2, 2.2)
        self.seed = r.randrange(1 << 20)
        self.geom = [r.uniform(4, 11) for _ in range(8)]

    def pos(self, t):
        """(x, y, ângulo, a cair?) ou None."""
        if t < self.t_rel:
            return None
        if t < self.tc:
            tau = t - self.t_rel
            y = self.y0 + self.v0 * tau + 0.5 * self.g * tau * tau
            u = smooth(tau / (0.55 * self.tau))
            x = lerp(self.x0, self.xc, u) - 26 * self.dir * math.sin(math.pi * u) * 0.0
            ang = self.spin * (tau - self.tau) + self.a1
            return x, y, ang, True
        if t < self.t_land:                       # escorrega do ombro para o lado
            u = (t - self.tc) / (self.t_land - self.tc)
            x = lerp(self.xc, self.x1, smooth(u))
            y = lerp(self.contact[1], self.y1, u * u) - 30 * math.sin(math.pi * u)
            return x, y, lerp(0.5 * self.spin, self.a1, u), True
        if self.mode != "pile":
            return None
        b = t - self.t_land
        dy = -6 * abs(math.sin(b * 22)) * math.exp(-b * 14) if b < 0.4 else 0
        return self.x1, self.y1 + dy, self.a1, False


def disc_tops():
    return [BOT - SH["DISCIPLINE"] * (k + 1) for k in range(len(DISC_T))]


DTOP = disc_tops()


def build_stones():
    st = []
    tmp = []
    for k, tl in enumerate(DISC_T):           # Discipline: as 6 primeiras batem-lhe no ombro e escorregam
        tmp.append(Stone("DISCIPLINE", k, tl, "pile", slot=k))
    for k, s in enumerate(tmp):
        if s.t_land < DROP:
            prev_x = tmp[k - 1].x1 if k else WC["DISCIPLINE"]
            lvl = DTOP[k - 1] if k else BOT
            s2 = Stone("DISCIPLINE", k, s.t_land, "pile", slot=k, contact=(prev_x + 8, lvl - 190))
            st.append(s2)
        else:
            st.append(s)
    for k, tl in enumerate(FEAR_T):
        st.append(Stone("FEAR", k, tl, "pile", slot=k))
    nf = len(FEAR_T)
    for k, tl in enumerate(FEAR_SHAT):
        st.append(Stone("FEAR", nf + k, tl, "shatter", y1=BOT - SH["FEAR"] * nf - 17))
    for k, tl in enumerate(EGO_SHAT):
        st.append(Stone("EGO", k, tl, "shatter", y1=BOT - 17))
    hx, hy = ego_pose(EGO_HIT)["head"]
    st.append(Stone("EGO", 99, EGO_HIT, "shatter", y1=hy - 24, x1=hx + 4))
    for k, tl in enumerate(DRUGS_T):
        st.append(Stone("DRUGS", k, tl, "pile", slot=k))
    for k, tl in enumerate(DRUGS_SHAT):
        st.append(Stone("DRUGS", 10 + k, tl, "shatter", y1=BOT - SH["DRUGS"] * len(DRUGS_T) - 17))
    return st


def pile_top(well, t):
    times = {"FEAR": FEAR_T, "DISCIPLINE": DISC_T, "DRUGS": DRUGS_T}.get(well, [])
    n = sum(1 for tl in times if tl <= t)
    return BOT - SH[well] * n


def floor_at(x, t):
    for nm in NAMES:
        if abs(x - WC[nm]) < HALF:
            return pile_top(nm, t)
    return TOP


def draw_stone(ctx, gctx, s, x, y, ang, alpha=1.0, falling=False):
    w, h, g = s.w, s.h, s.geom
    pts = [(-w / 2 + g[0], -h / 2), (w / 2 - g[1], -h / 2), (w / 2, -h / 2 + g[2] * 0.7), (w / 2, h / 2 - g[3] * 0.6),
           (w / 2 - g[4], h / 2), (-w / 2 + g[5], h / 2), (-w / 2, h / 2 - g[6] * 0.6), (-w / 2, -h / 2 + g[7] * 0.7)]
    for c in (ctx, gctx):
        c.save()
        c.translate(x, y)
        c.rotate(ang)
    gctx.set_operator(cairo.OPERATOR_DEST_OUT)        # a pedra tapa o brilho de quem está por trás
    gctx.move_to(*pts[0])
    for q in pts[1:]:
        gctx.line_to(*q)
    gctx.close_path()
    gctx.set_source_rgba(0, 0, 0, alpha)
    gctx.fill()
    gctx.set_operator(cairo.OPERATOR_OVER)
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.close_path()
    ctx.set_source_rgba(0.075, 0.075, 0.09, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.66, 0.68, 0.74, 0.95 * alpha)
    ctx.set_line_width(2.4)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
    gctx.move_to(*pts[0])
    for q in pts[1:]:
        gctx.line_to(*q)
    gctx.close_path()
    gctx.set_source_rgba(0.62, 0.64, 0.72, (0.5 if falling else 0.28) * alpha)
    gctx.set_line_width(5)
    gctx.stroke()
    draw_text(ctx, s.txt, 0, 6, 17, (0.86, 0.86, 0.9, alpha), 1.0, "center")
    for c in (ctx, gctx):
        c.restore()


# ---------- poses ----------
def J(a, target, l1, l2, pref):
    """Articulação do meio, do lado preferido (vetor pref)."""
    best = None
    for b in (1, -1):
        j, e = S.ik2(a, target, l1, l2, b)
        mx, my = (a[0] + e[0]) / 2, (a[1] + e[1]) / 2
        sc = (j[0] - mx) * pref[0] + (j[1] - my) * pref[1]
        if best is None or sc > best[0]:
            best = (sc, j, e)
    return best[1], best[2]


def body(hip, neck, head, fl, fr, hl, hr, kpref, epref, epref_r=None):
    p = {"hip": hip, "neck": neck, "head": head}
    p["kneeL"], p["footL"] = J(hip, fl, S.THIGH, S.SHIN, kpref)
    p["kneeR"], p["footR"] = J(hip, fr, S.THIGH, S.SHIN, kpref)
    p["elbL"], p["handL"] = J(neck, hl, S.UPPER, S.FORE, epref)
    p["elbR"], p["handR"] = J(neck, hr, S.UPPER, S.FORE, epref_r or epref)
    return p


def vadd(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k)


def flat(y):
    return lambda _x: y


def scale_pose(p, cx, cy, s):
    return {k: (cx + (v[0] - cx) * s, cy + (v[1] - cy) * s) for k, v in p.items()}


def jitter_pose(p, amp, rnd):
    return {k: (v[0] + rnd.uniform(-amp, amp), v[1] + rnd.uniform(-amp, amp)) for k, v in p.items()}


def climb_pose(xw, s, hip_y, ph):
    """A trepar a parede em xw (s = lado da parede: -1 esquerda), de lado, mãos e pés na parede."""
    bx = xw - s * 24 * K
    hip = (bx, hip_y)
    neck = (bx + s * 6 * K, hip_y - S.TORSO)
    head = (neck[0] + s * 4 * K, neck[1] - S.HEAD_R - 3 * K)
    sp = math.sin(ph)
    hl = (xw - s * 3, neck[1] - 22 * K - 13 * K * sp)
    hr = (xw - s * 3, neck[1] - 22 * K + 13 * K * sp)
    fl = (xw - s * 4, hip_y + 34 * K + 10 * K * sp)
    fr = (xw - s * 4, hip_y + 34 * K - 10 * K * sp)
    return body(hip, neck, head, fl, fr, hl, hr, (-s, -0.6), (-s, 0.5))


def flail_pose(hx, hy, t):
    hip = (hx, hy)
    neck = (hx + 2 * K, hy - S.TORSO)
    head = (neck[0], neck[1] - S.HEAD_R - 3 * K)
    w = math.sin(t * 26)
    hl = (hx - 30 * K, neck[1] - 18 * K + 8 * K * w)
    hr = (hx + 30 * K, neck[1] - 22 * K - 8 * K * w)
    fl = (hx - 20 * K, hy + 42 * K + 6 * K * w)
    fr = (hx + 18 * K, hy + 40 * K - 6 * K * w)
    return body(hip, neck, head, fl, fr, hl, hr, (0, -1), (0, 1))


def crouch_pose(gy, x, k, t):
    """FEAR: agachado, encolhido, mãos a tapar a cabeça (k 0..1 encolhe mais)."""
    hip = (x - 6 * K, gy - (24 - 7 * k) * K)
    neck = vadd(hip, S.dirv(52 + 18 * k), S.TORSO * (1 - 0.1 * k))
    head = vadd(neck, S.dirv(128), S.HEAD_R + 1 * K)
    fl, fr = (x - 10 * K, gy), (x + 6 * K, gy)
    hl = (head[0] - 3 * K, head[1] - S.HEAD_R - 1 * K)
    hr = (head[0] + 6 * K, head[1] - S.HEAD_R * 0.6)
    p = body(hip, neck, head, fl, fr, hl, hr, (1, -1), (0.3, -1))
    tr = 1.3 * K * (1 + k)
    return {kk: (v[0] + tr * math.sin(t * 37 + i), v[1]) for i, (kk, v) in enumerate(p.items())}


def arms_crossed(gy, x):
    p = S.stand_pose(flat(gy), x)
    n = p["neck"]
    p["elbL"], p["handL"] = (n[0] - 13 * K, n[1] + 17 * K), (n[0] + 12 * K, n[1] + 15 * K)
    p["elbR"], p["handR"] = (n[0] + 14 * K, n[1] + 20 * K), (n[0] - 11 * K, n[1] + 19 * K)
    return p


def sit_hold(gy, x, t, slump):
    """DRUGS: sentado, a abraçar a luz verde à frente do peito, hipnotizado (slump 0..1 vai-se abatendo)."""
    sw = 2.5 * K * math.sin(t * 2.1)
    hip = (x, gy - 7 * K)
    neck = vadd(hip, S.dirv(6 + 24 * slump + 1.5 * math.sin(t * 2.1)), S.TORSO)
    head = vadd(neck, S.dirv(30 + 70 * slump), S.HEAD_R + 3 * K)
    orb = (neck[0] + 21 * K + sw * 0.3, neck[1] + 17 * K + 6 * K * slump)
    fl, fr = (x + 40 * K, gy), (x + 33 * K, gy)
    hl, hr = (orb[0] - 5 * K, orb[1] - 4 * K), (orb[0] - 2 * K, orb[1] + 5 * K)
    return body(hip, neck, head, fl, fr, hl, hr, (0.3, -1), (0, 1)), orb


def step_pose(x0, l0, x1, l1, u, face=1):
    """Subir para a pedra seguinte: pé da frente primeiro, depois o de trás; anca sobe a meio."""
    ua, ub = smooth(clamp(u * 1.8)), smooth(clamp(u * 1.8 - 0.8))
    fa = (lerp(x0, x1, ua) + 9 * K, lerp(l0, l1, ua) - 16 * K * math.sin(math.pi * ua))
    fb = (lerp(x0, x1, ub) - 9 * K, lerp(l0, l1, ub) - 14 * K * math.sin(math.pi * ub))
    hy = lerp(l0, l1, smooth(clamp((u - 0.15) / 0.7))) - 49 * K + 4 * K * math.sin(math.pi * u)
    hip = (lerp(x0, x1, smooth(u)) + 3 * K * face * math.sin(math.pi * u), hy)
    neck = vadd(hip, S.dirv(10 * face + 8 * math.sin(math.pi * u)), S.TORSO)
    head = vadd(neck, S.dirv(18 * face), S.HEAD_R + 3 * K)
    sw = math.sin(math.pi * u)
    hl = (neck[0] + face * 16 * K * sw, neck[1] + 38 * K - 6 * K * sw)
    hr = (neck[0] - face * 12 * K * sw, neck[1] + 39 * K)
    return body(hip, neck, head, fb, fa, hl, hr, (face, -0.3), (-face, 0.2))


# ---------- personagens por tempo ----------
EGO_XW, EGO_S = WC["EGO"] - HALF, -1
EGO_STAND_X = WC["EGO"] - 38
H0 = 34 * K                                    # altura da anca a trepar com os pés no fundo


def ego_h(t):
    """Altura da anca acima do fundo enquanto trepa (ou None se não está a trepar) e o modo."""
    if t < 1.0:
        return "stand", 0
    if t < 2.6:
        return "climb", H0 + 230 * smooth((t - 1.0) / 1.6)
    if t < 3.1:
        u = (t - 2.6) / 0.5
        return "slip", H0 + 230 * (1 - u * u)
    if t < 3.45:
        return "land", (t - 3.1) / 0.35
    if t < 5.0:
        return "cross", 0
    if t < 8.0:
        return "climb", H0 + 400 * smooth((t - 5.0) / 3.0)
    if t < 9.6:
        return "flex", H0 + 400
    if t < 10.15:
        u = (t - 9.6) / 0.55
        return "fall", H0 + 400 - (400 - 10) * u * u
    if t < 11.6:
        return "lie", t - 10.15
    if t < 12.3:
        return "getup", (t - 11.6) / 0.7
    if t < 13.4:
        return "climb", H0 + 100 * smooth((t - 12.3) / 1.1)
    if t < DROP:
        return "hang", H0 + 100
    if t < EGO_HIT:
        return "climb", H0 + 100 + (t - DROP) * 64
    if t < EGO_HIT + 0.5:
        u = (t - EGO_HIT) / 0.5
        h1 = H0 + 100 + (EGO_HIT - DROP) * 64
        return "fall", h1 - (h1 - 10) * u * u
    if t < 20.1:
        return "lie", t - EGO_HIT - 0.5
    return "sit", (t - 20.1) / 0.7


def ego_pose(t):
    mode, v = ego_h(t)
    if mode == "stand":
        p = S.stand_pose(flat(BOT), EGO_STAND_X)
        p["head"] = vadd(p["head"], (-2 * K, -2 * K))
        return p
    if mode in ("climb", "hang"):
        ph = v * 0.06 if mode == "climb" else 0.0
        return climb_pose(EGO_XW, EGO_S, BOT - v, ph)
    if mode == "slip":
        return climb_pose(EGO_XW, EGO_S, BOT - v, 0.4 + 0.15 * math.sin(t * 40))
    if mode == "land":
        a = climb_pose(EGO_XW, EGO_S, BOT - H0, 0.0)
        return S.blend(a, arms_crossed(BOT, EGO_STAND_X), smooth(v))
    if mode == "cross":
        return arms_crossed(BOT, EGO_STAND_X)
    if mode == "flex":
        p = climb_pose(EGO_XW, EGO_S, BOT - v + 2 * math.sin(t * 7), 0.0)
        n = p["neck"]
        wob = math.sin(t * 9)
        p["elbR"] = (n[0] + 22 * K, n[1] - 4 * K)
        p["handR"] = (n[0] + 20 * K, n[1] - 26 * K + 3 * K * wob)        # bíceps a exibir-se
        return p
    if mode == "fall":
        return flail_pose(EGO_XW + 30 * K, BOT - v, t)
    if mode == "lie":
        fl = 2.0 * math.exp(-v * 3) * math.sin(v * 14)
        return S.fallen_pose(flat(BOT), EGO_STAND_X + 6, fl)
    if mode == "getup":
        return S.blend(S.fallen_pose(flat(BOT), EGO_STAND_X + 6), S.stand_pose(flat(BOT), EGO_STAND_X), smooth(v))
    lie = S.fallen_pose(flat(BOT), EGO_STAND_X + 6)
    return S.blend(lie, S.sit_pose(flat(BOT), EGO_STAND_X - 10), smooth(v))


FEAR_X = WC["FEAR"]


def fear_pose(t):
    if t < 1.2:
        p = S.stand_pose(flat(BOT), FEAR_X)
        n = p["neck"]
        p["elbL"], p["handL"] = (n[0] - 6 * K, n[1] + 16 * K), (n[0] + 4 * K, n[1] + 6 * K)
        p["elbR"], p["handR"] = (n[0] + 8 * K, n[1] + 18 * K), (n[0] + 8 * K, n[1] + 4 * K)
        return p
    k = smooth(ramp(t, 2.0, 9.0))
    c = crouch_pose(BOT, FEAR_X, k, t)
    if t < 1.9:
        p = S.stand_pose(flat(BOT), FEAR_X)
        return S.blend(p, c, smooth((t - 1.2) / 0.7))
    return c


def fear_hand(t):
    """Mão de quem já está enterrado (a sair da pilha): (base, ponta) ou None."""
    if t < 8.3 or t > 16:
        return None
    y = lerp(BOT - 100, BOT - 192, smooth(ramp(t, 8.3, 9.6))) + 10 * smooth(ramp(t, 10.6, 14.6))
    x = FEAR_X + 8 + 3 * math.sin(t * 3.3)
    return (FEAR_X + 4, BOT - 92), (x, y)


DRUGS_X = WC["DRUGS"] - 22
T_ORB0, T_CATCH = 1.4, 2.45


def drugs_pose(t):
    """(pose, posição da luz verde ou None)"""
    slump = smooth(ramp(t, 9.0, 19.0)) * 0.3
    sit, orb = sit_hold(BOT, DRUGS_X, t, slump)
    if t < 2.0:
        p = S.stand_pose(flat(BOT), DRUGS_X + 20)
        return p, None
    reach = S.stand_pose(flat(BOT), DRUGS_X + 20, "up", t)
    if t < T_CATCH:
        return S.blend(S.stand_pose(flat(BOT), DRUGS_X + 20), reach, smooth((t - 2.0) / 0.4)), None
    if t < 3.2:
        u = smooth((t - T_CATCH) / 0.75)
        p = S.blend(reach, sit, u)
        o = ((p["handL"][0] + p["handR"][0]) / 2, (p["handL"][1] + p["handR"][1]) / 2 - 6)
        return p, o
    return sit, orb


def orb_free(t):
    """Luz verde a descer devagar até às mãos."""
    hands = S.stand_pose(flat(BOT), DRUGS_X + 20, "up", T_CATCH)
    tgt = ((hands["handL"][0] + hands["handR"][0]) / 2, (hands["handL"][1] + hands["handR"][1]) / 2 - 10)
    u = smooth((t - T_ORB0) / (T_CATCH - T_ORB0))
    return (lerp(WC["DRUGS"] + 10, tgt[0], u) + 14 * math.sin(t * 5) * (1 - u), lerp(TOP - 40, tgt[1], u))


def disc_state(t):
    """(pose, nível dos pés) da Discipline."""
    c = WC["DISCIPLINE"]
    k = -1
    for i, tl in enumerate(DISC_T):
        if t >= tl + (0.28 if tl < DROP else 0.02):
            k = i
    xs = [c] + [STONES_D[i].x1 for i in range(len(DISC_T))]
    ls = [BOT] + DTOP
    if k < 0:
        x, lvl = c, BOT
        p = S.stand_pose(flat(lvl), x)
    else:
        tl = DISC_T[k]
        s0, dur = (tl + 0.28, 0.5) if tl < DROP else (tl + 0.02, 0.22)
        u = clamp((t - s0) / dur)
        x0, l0, x1, l1 = xs[k], ls[k], xs[k + 1], ls[k + 1]
        if u < 1:
            p = step_pose(x0, l0, x1, l1, u)
        else:
            p = S.stand_pose(flat(l1), x1)
        x, lvl = x1, l1
    # sacudir a pedra que lhe bate no ombro
    for s in STONES_D:
        if s.contact and 0 <= t - s.tc < 0.3:
            a = (t - s.tc) / 0.3
            sh = 3 * K * math.sin(a * 30) * (1 - a)
            p = {kk: (v[0] + (sh if kk in ("neck", "head", "elbL", "elbR", "handL", "handR") else 0),
                      v[1] + (2 * K * (1 - a) if kk in ("neck", "head") else 0)) for kk, v in p.items()}
    # cansada na pausa
    tired = ramp(t, 13.2, 13.7) * (1 - ramp(t, DROP - 0.06, DROP + 0.04))
    if tired > 0:
        q = S.knee_hold_pose(lvl, x, t * 0.7)
        q = {kk: (v[0], v[1] + 1.2 * K * math.sin(t * 6)) for kk, v in q.items()}
        p = S.blend(p, q, tired)
    # saída: salto para fora e aterragem de herói
    if t >= T_EXIT - 0.45:
        lv = DTOP[-1]
        if t < T_EXIT - 0.32:
            q = S.knee_hold_pose(lv, x, 0)
            p = S.blend(p, q, smooth((t - (T_EXIT - 0.45)) / 0.13))
        elif t < T_EXIT:
            u = (t - (T_EXIT - 0.32)) / 0.32
            dy = -150 * math.sin(math.pi * u)
            q = S.stand_pose(flat(lv), x, "up", t)
            p = {kk: (v[0], v[1] + dy) for kk, v in q.items()}
        elif t < T_EXIT + 0.35:
            p = S.kneel_pose(lv, x - 10, 0)
            p = {kk: (v[0], v[1]) for kk, v in p.items()}
        else:
            a = S.kneel_pose(lv, x - 10, 0)
            b = N.front_stand(lv, c, "up", t)
            p = S.blend(a, b, smooth((t - T_EXIT - 0.35) / 0.35))
        lvl = lv
    return p, lvl


def gray_pose(i, t, rels):
    gx = GX[i]
    p = S.stand_pose(flat(TOP), gx)
    n = p["neck"]
    rest_l, rest_r = p["handL"], p["handR"]
    best = None
    for r, d in rels:
        if -0.36 <= t - r <= 0.32 and (best is None or abs(t - r) < abs(t - best[0])):
            best = (r, d)
    lean = 0.0
    if best is not None:
        r, d = best
        u = t - r
        back = (gx - d * 16 * K, n[1] - 30 * K)
        fwd = (gx + d * 26 * K, n[1] - 8 * K)
        down = (gx + d * 18 * K, n[1] + 24 * K)
        if u < 0:
            w = smooth((u + 0.36) / 0.36)
            hand = (lerp(rest_r[0], back[0], w), lerp(rest_r[1], back[1], w))
            lean = -d * 4 * K * w
        elif u < 0.06:
            w = u / 0.06
            hand = (lerp(back[0], fwd[0], w), lerp(back[1], fwd[1], w))
            lean = d * 6 * K * w
        else:
            w = smooth((u - 0.06) / 0.26)
            hand = (lerp(fwd[0], down[0], w), lerp(fwd[1], down[1], w))
            lean = d * 6 * K * (1 - w)
        nk = (n[0] + lean, n[1])
        p["neck"], p["head"] = nk, (p["head"][0] + lean * 1.2, p["head"][1])
        p["elbR"], p["handR"] = J(nk, hand, S.UPPER, S.FORE, (-d, 0.6))
        p["elbL"], p["handL"] = J(nk, (gx - d * 8 * K, n[1] + 36 * K), S.UPPER, S.FORE, (0, 1))
    rec = ramp(t, T_EXIT, T_EXIT + 0.35)
    if rec > 0:
        away = 1 if gx > WC["DISCIPLINE"] else -1
        q = S.stand_pose(flat(TOP), gx + away * 14)
        qn = (q["neck"][0] + away * 9 * K, q["neck"][1] + 3 * K)
        q["neck"], q["head"] = qn, (qn[0] + away * 3 * K, qn[1] - S.HEAD_R - 3 * K)
        q["elbL"], q["handL"] = J(qn, (qn[0] - away * 10 * K, qn[1] - 22 * K), S.UPPER, S.FORE, (away, 0.3))
        q["elbR"], q["handR"] = J(qn, (qn[0] - away * 16 * K, qn[1] - 12 * K), S.UPPER, S.FORE, (away, 0.6))
        p = S.blend(p, q, rec)
    return scale_pose(p, gx, TOP, GRAY_SC)


# ---------- desenho ----------
def draw_char(ctx, gctx, p, col, glow=1.0, alpha=1.0):
    S.draw_figure(ctx, p, color=col, glow=(*col, glow), gctx=gctx, alpha=alpha, width=3.4 * K)


def draw_orb(ctx, gctx, x, y, t, b):
    if b <= 0:
        return
    g = COL["DRUGS"]
    for c, r, a in ((gctx, 34, 0.9), (ctx, 26, 0.35)):
        rg = cairo.RadialGradient(x, y, 0, x, y, r * (1 + 0.12 * math.sin(t * 6)))
        rg.add_color_stop_rgba(0, 0.9, 1.0, 0.7, a * b)
        rg.add_color_stop_rgba(0.4, *g, a * 0.8 * b)
        rg.add_color_stop_rgba(1, *g, 0)
        c.set_source(rg)
        c.arc(x, y, r * 1.2, 0, 2 * math.pi)
        c.fill()
    ctx.set_source_rgba(0.92, 1.0, 0.8, b)
    ctx.arc(x, y, 6.5, 0, 2 * math.pi)
    ctx.fill()
    for k in range(3):                            # anéis hipnóticos
        u = ((t * 0.9 + k / 3) % 1)
        ctx.set_source_rgba(*g, 0.55 * (1 - u) * b)
        ctx.set_line_width(2)
        ctx.arc(x, y, 14 + 60 * u, 0, 2 * math.pi)
        ctx.stroke()


def draw_arm(ctx, gctx, base, tip, col, glow, t):
    w = 3.4 * K
    for c, wd, rgba in ((gctx, w * 2.6, (*col, glow)), (ctx, w, (*col, 1)),
                        (ctx, w * 0.42, tuple(v + (1 - v) * 0.55 for v in col) + (1,))):
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(*rgba)
        c.set_line_width(wd)
        c.move_to(*base)
        c.line_to(*tip)
        c.stroke()
        for k in (-1, 0, 1):                       # dedos abertos, a tremer
            a = -math.pi / 2 + k * 0.45 + 0.08 * math.sin(t * 9 + k)
            c.set_line_width(wd * 0.55)
            c.move_to(*tip)
            c.line_to(tip[0] + 11 * math.cos(a), tip[1] + 11 * math.sin(a))
            c.stroke()


def static_bg():
    bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(bg)
    c.set_source_rgb(*N.INK)
    c.paint()
    rock = rock_texture(540, 650, 5, base=(13, 12, 14), var=7, warm=(1.0, 0.95, 1.0))
    c.save()
    c.rectangle(0, TOP, W, H - TOP)
    c.clip()
    pat = cairo.SurfacePattern(rock)
    pat.set_extend(cairo.EXTEND_REPEAT)
    pat.set_filter(cairo.FILTER_GOOD)
    m = cairo.Matrix()
    m.scale(0.5, 0.5)
    pat.set_matrix(m)
    c.set_source(pat)
    c.paint_with_alpha(0.9)
    lg = cairo.LinearGradient(0, TOP, 0, H)          # escurece em profundidade
    lg.add_color_stop_rgba(0, 0, 0, 0, 0.0)
    lg.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    c.set_source(lg)
    c.paint()
    c.restore()
    for nm in NAMES:                                 # interior dos poços: preto mais fundo
        x0 = WC[nm] - HALF
        lg = cairo.LinearGradient(0, TOP, 0, BOT)
        lg.add_color_stop_rgb(0, 0.0, 0.0, 0.0)
        lg.add_color_stop_rgb(1, 0.016, 0.016, 0.022)
        c.set_source(lg)
        c.rectangle(x0, TOP, 2 * HALF, BOT - TOP)
        c.fill()
    lg = cairo.LinearGradient(0, 0, 0, TOP)          # céu: preto com um véu frio muito leve junto ao chão
    lg.add_color_stop_rgba(0, 0, 0, 0, 0)
    lg.add_color_stop_rgba(1, 0.35, 0.38, 0.5, 0.06)
    c.set_source(lg)
    c.rectangle(0, 0, W, TOP)
    c.fill()
    return bg


def draw_wells(ctx, gctx, t, levels):
    """Paredes de néon na cor de cada personagem (intensidade = vida da personagem)."""
    lg = cairo.LinearGradient(0, 0, W, 0)
    for u, a in ((0, 0.1), (0.5, 0.45), (1, 0.1)):
        lg.add_color_stop_rgba(u, 0.75, 0.78, 0.88, a)
    for c, wd in ((ctx, 2), (gctx, 5)):
        c.set_source(lg)
        c.set_line_width(wd)
        c.move_to(0, TOP)
        c.line_to(W, TOP)
        c.stroke()
    for nm in NAMES:
        col, a = COL[nm], levels[nm]
        x0, x1 = WC[nm] - HALF, WC[nm] + HALF
        rg = cairo.RadialGradient(WC[nm], BOT, 0, WC[nm], BOT, 420)   # luz da personagem no fundo
        rg.add_color_stop_rgba(0, *col, 0.10 * a)
        rg.add_color_stop_rgba(1, *col, 0)
        ctx.save()
        ctx.rectangle(x0, TOP, 2 * HALF, BOT - TOP)
        ctx.clip()
        ctx.set_source(rg)
        ctx.paint()
        ctx.restore()
        for c, wd, al in ((gctx, 7, 0.55 * a), (ctx, 2.6, 0.35 + 0.55 * a)):
            vg = cairo.LinearGradient(0, TOP, 0, BOT)
            vg.add_color_stop_rgba(0, *col, al * 0.55)
            vg.add_color_stop_rgba(1, *col, al)
            c.set_source(vg)
            c.set_line_width(wd)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.move_to(x0, TOP)
            c.line_to(x0, BOT)
            c.line_to(x1, BOT)
            c.line_to(x1, TOP)
            c.stroke()


THOUGHTS = [  # (início, duração, quem, texto)
    (2.2, 2.6, "FEAR", "they're right…"), (5.6, 2.0, "FEAR", "stay down…"),
    (2.0, 2.0, "DISCIPLINE", "ONE MORE STEP."), (6.3, 1.8, "DISCIPLINE", "ONE MORE STEP."),
    (10.6, 1.8, "DISCIPLINE", "ONE MORE STEP."), (13.6, 1.0, "DISCIPLINE", "one… more…"),
    (DROP + 0.35, 2.4, "DISCIPLINE", "ONE MORE STEP."),
    (3.55, 2.3, "EGO", "I DON'T NEED|ANYONE"), (8.1, 1.5, "EGO", "LOOK AT ME"), (20.4, 2.6, "EGO", "I'm fine."),
    (3.0, 2.6, "DRUGS", "just one more…"), (8.8, 2.4, "DRUGS", "just one more…"),
]


def thought_anchor(who, p):
    hx, hy = p["head"]
    return hx, hy - S.HEAD_R - 26


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="só estes tempos (s), separados por vírgula")
    ap.add_argument("--dump", help="pasta para gravar cada frame renderizado em PNG")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--sheet", default=os.path.join(ROOT, "out", VER + "_frames.png"))
    ap.add_argument("--music", default=MUSIC if os.path.exists(MUSIC) else None)
    args = ap.parse_args()
    ensure_font()

    only = {int(round(float(s) * FPS)) for s in args.frames.split(",")} if args.frames else None
    sheet_t = [0, 0.5, 1, 8, 13.8, 14.7, 22, (NF - 1) / FPS]
    sheet_f = {int(round(s * FPS)): s for s in sheet_t}
    sheet_imgs = {}

    if args.music and not only:
        sync = BeatSync.from_audio(args.music, DROP, duration=DURATION + 1, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
        print(f"música: BPM {sync.bpm}, drop medido {sync.info.get('drop')} (usado {MUSIC_DROP}) "
              f"-> começar no segundo {sync.offset:.2f}")
    else:
        sync = BeatSync.grid(MUSIC_BPM * 2, DROP, DURATION + 1)

    stones = STONES
    rels = {i: [] for i in range(len(GX))}
    for s in stones:
        rels[s.gray].append((s.t_rel, s.dir))

    bg = static_bg()
    title_a = fit_title([("WHO GETS ", (0.82, 0.82, 0.84), False), ("OUT?", GOLD, True)], 880, 92)
    title_b = fit_title([("WHICH ONE ARE ", (0.82, 0.82, 0.84), False), ("YOU?", GOLD, True)], 880, 86)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(final)
    writer = None if only else Writer(args.out, silent_audio=False, crf=16)
    dt = 1 / FPS
    rnd, srnd, trnd, lrnd = random.Random(7), random.Random(8), random.Random(9), random.Random(10)
    parts, frags = Particles(11), Particles(12)
    lines = [(lrnd.uniform(0, W), lrnd.uniform(0, 1), lrnd.uniform(160, 520), lrnd.uniform(1, 3)) for _ in range(46)]

    last = max(only) + 1 if only else NF
    for f in range(last):
        t = f / FPS
        tp = t - dt
        ctx, gctx = cairo.Context(surf), cairo.Context(glow)
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)
        ctx.set_source_surface(bg, 0, 0)
        ctx.paint()

        pulse = sync.pulse(t) if t >= DROP else 0.6 * sync.pulse(t)
        quiet = ramp(t, T_PAUSE0, T_PAUSE0 + 0.25) * (1 - ramp(t, DROP - 0.03, DROP))
        pulse *= 1 - 0.9 * quiet
        endk = ramp(t, T_EXIT, T_EXIT + 0.5)

        fear_v = 1 - 0.75 * ramp(t, 6.0, 15.2)
        drugs_v = 1 - 0.85 * ramp(t, 3.0, 19.0)
        disc_v = 0.85 + 0.35 * ramp(t, DROP, DROP + 0.3) + 0.4 * endk
        levels = {"FEAR": fear_v, "EGO": 0.85 - 0.35 * ramp(t, EGO_HIT, EGO_HIT + 2),
                  "DISCIPLINE": min(1.0, disc_v), "DRUGS": drugs_v}
        levels = {k: v * (1 - 0.35 * quiet) for k, v in levels.items()}

        # luz da saída (por trás de tudo)
        if endk > 0:
            lx, ly = WC["DISCIPLINE"], TOP
            rg = cairo.RadialGradient(lx, ly, 0, lx, ly, 1100)
            rg.add_color_stop_rgba(0, *LIGHT, 0.55 * endk)
            rg.add_color_stop_rgba(0.35, *LIGHT, 0.16 * endk)
            rg.add_color_stop_rgba(1, *LIGHT, 0)
            ctx.save()
            ctx.rectangle(0, 0, W, TOP)
            ctx.clip()
            ctx.set_source(rg)
            ctx.paint()
            ctx.restore()
            N.god_rays(ctx, gctx, lx, ly, endk * (1.4 if t < T_EXIT + 0.6 else 1.0), t, LIGHT, n=22, length=1500)
        draw_wells(ctx, gctx, t, levels)

        # --- personagens (antes das pedras: as pedras tapam-nos)
        fp = fear_pose(t)
        fa = 1 - ramp(t, 9.8, 10.4)
        if fa > 0:
            draw_char(ctx, gctx, fp, COL["FEAR"], 0.9 * levels["FEAR"] * fa, (0.6 + 0.4 * levels["FEAR"]) * fa)
        fh = fear_hand(t)
        if fh:
            draw_arm(ctx, gctx, fh[0], fh[1], COL["FEAR"], 0.8 * levels["FEAR"], t)
        ep = ego_pose(t)
        draw_char(ctx, gctx, ep, COL["EGO"], 0.95 * levels["EGO"])
        dp, orb = drugs_pose(t)
        dcol = tuple(lerp(g, 0.42, 1 - drugs_v) for g in COL["DRUGS"])
        draw_char(ctx, gctx, dp, dcol, 0.95 * drugs_v, 0.8 + 0.2 * drugs_v)
        orb_b = 1 - ramp(t, 13.0, 18.0)
        if T_ORB0 <= t < T_CATCH:
            orb = orb_free(t)
        if orb is not None:
            draw_orb(ctx, gctx, orb[0], orb[1], t, orb_b)
        disc, dlvl = disc_state(t)
        dglow = (1.0 + 0.6 * pulse * ramp(t, DROP, DROP + 0.1)) * levels["DISCIPLINE"]
        draw_char(ctx, gctx, disc, LIGHT if endk > 0.5 else COL["DISCIPLINE"], dglow + 0.5 * endk)

        # --- pedras: pousadas primeiro (de baixo para cima), depois as que caem
        falling = []
        for s in stones:
            ps = s.pos(t)
            if s.mode == "pile" and ps and not ps[3]:
                draw_stone(ctx, gctx, s, ps[0], ps[1], ps[2])
            elif ps:
                falling.append((s, ps))
            if tp < s.t_land <= t:                    # impacto
                if s.mode == "pile":
                    parts.emit(s.x1, s.y1 + s.h / 2, 16, vx=(-120, 120), vy=(-120, -20), life=(0.4, 0.9),
                               size=(1.5, 3.5), color=(0.55, 0.55, 0.6), g=200)
                else:
                    frags.emit(s.x1, s.y1, 14, vx=(-260, 260), vy=(-340, -60), life=(0.6, 1.1), size=(4, 9),
                               color=(0.5, 0.5, 0.56), g=1500, kind="rock")
                    parts.emit(s.x1, s.y1, 18, vx=(-160, 160), vy=(-160, 0), life=(0.4, 0.8), size=(1.5, 3.5),
                               color=(0.6, 0.6, 0.66), g=150)
            if s.contact and tp < s.tc <= t:
                parts.emit(s.contact[0], s.contact[1] + 14, 14, vx=(-140, 140), vy=(-110, 10), life=(0.3, 0.7),
                           size=(1.5, 3), color=(0.62, 0.6, 0.6), g=300)
        for s, ps in falling:
            if ps[3] and t >= DROP:                  # rasto das pedras rápidas
                for c, wd, al in ((gctx, 10, 0.25), (ctx, 3, 0.18)):
                    lg = cairo.LinearGradient(0, ps[1] - 140, 0, ps[1])
                    lg.add_color_stop_rgba(0, 0.7, 0.72, 0.8, 0)
                    lg.add_color_stop_rgba(1, 0.7, 0.72, 0.8, al)
                    c.set_source(lg)
                    c.rectangle(ps[0] - wd / 2, ps[1] - 140, wd, 140)
                    c.fill()
            draw_stone(ctx, gctx, s, ps[0], ps[1], ps[2], falling=True)

        # --- partículas
        if t >= 1.0 and rnd.random() < (0.6 + 2.6 * ramp(t, DROP, DROP + 0.2)) * (1 - 0.8 * quiet):
            x, y = S.limb_point(disc, rnd.random(), rnd.random())
            parts.emit(x, y, 1, vx=(-25, 25), vy=(-80, -20), life=(0.5, 1.1), size=(1.4, 3.0),
                       color=LIGHT if endk > 0 else COL["DISCIPLINE"], g=-30, kind="ember")
        mode, _ = ego_h(t)
        if mode == "slip" or (mode == "fall" and t < 10.15):
            hx, hy = ep["handL"]
            parts.emit(EGO_XW + 2, hy, 3, vx=(10, 140), vy=(-160, 40), life=(0.2, 0.45), size=(1, 2.2),
                       color=COL["EGO"], g=600, kind="spark")
        if orb is not None and orb_b > 0.1 and rnd.random() < 0.5 * orb_b:
            parts.emit(orb[0], orb[1], 1, vx=(-30, 30), vy=(-50, -10), life=(0.6, 1.2), size=(1.2, 2.4),
                       color=COL["DRUGS"], g=-20, kind="ember")
        if abs(t - T_EXIT) < dt / 2:
            parts.emit(WC["DISCIPLINE"], TOP - 20, 120, vx=(-700, 700), vy=(-800, 100), life=(0.6, 1.6),
                       size=(1.5, 3.5), color=LIGHT, g=500, kind="spark")
        if t > T_EXIT and rnd.random() < 0.9:
            parts.emit(rnd.uniform(380, 760), TOP - rnd.uniform(0, 40), 1, vx=(-40, 40), vy=(-120, -40),
                       life=(0.8, 1.6), size=(1.4, 3), color=LIGHT, g=-20, kind="ember")
        ps_dt = dt * (1 - 0.6 * quiet)
        parts.step(ps_dt)
        frags.step(ps_dt, ground=lambda x: floor_at(x, t))
        parts.draw(ctx, gctx)
        frags.draw(ctx, gctx)

        # --- os outros (cinzentos sem cara)
        gray_a = 1 - 0.6 * ramp(t, T_EXIT, T_EXIT + 0.6)
        for i in range(len(GX)):
            gp = gray_pose(i, t, rels[i])
            S.draw_figure(ctx, gp, color=GRAY, glow=(*GRAY, 0.25), gctx=gctx, alpha=gray_a, width=3.0 * K * GRAY_SC,
                          core=0.15)
        if T_EXIT <= t < T_EXIT + 1.0:
            N.shockwave(ctx, gctx, WC["DISCIPLINE"], TOP, (t - T_EXIT) / 1.0, LIGHT, 0.9)

        # --- nomes por cima dos poços
        for nm in NAMES:
            a = 1.0 if nm == "DISCIPLINE" else 1 - 0.5 * ramp(t, T_EXIT, T_EXIT + 0.8)
            N.name_tag(ctx, gctx, nm, WC[nm], TOP - 14, COL[nm], a, 22)

        # --- pensamentos
        for t0, dur, who, txt in THOUGHTS:
            age = t - t0
            if not 0 <= age < dur:
                continue
            p = {"FEAR": fp, "EGO": ep, "DRUGS": dp, "DISCIPLINE": disc}[who]
            x, y = thought_anchor(who, p)
            a = min(1, age / 0.15) * (1 - ramp(age, dur - 0.3, dur))
            lines_t = txt.split("|")
            size = 26 if who != "DISCIPLINE" or t < DROP else 30
            if txt.startswith("one…"):
                a *= 0.6
            sc = N.pop(age, 0.3)
            wmax = max(text_width(ctx, ln, size, 1.2, N.THIN, True) for ln in lines_t)
            x = clamp(x, 30 + wmax / 2, TEXT_MAX_X - wmax / 2)
            y = min(y, BOT - 60) - (len(lines_t) - 1) * size
            for j, ln in enumerate(lines_t):
                N.thought(ctx, gctx, ln, x, y + j * size * 1.1, COL[who], a, size, sc,
                          shake=1.2 if who == "FEAR" else 0.0, rnd=trnd)

        add_glow_hq(surf, glow, gain=(1.05 + 0.4 * pulse) * (1 - 0.3 * quiet), seed=f)

        # --- câmara
        z, fx_, fy_ = camera(t)
        z2, _, fy2 = camera(t + dt)
        vel = abs(fy2 - fy_) * z               # px de ecrã por frame (aprox.)
        shake, punch, flash = 0.0, 0.0, None
        for t0, s_amp, p_amp, fl in ((T_TITLE, 10, 0.03, None), (DROP, 16, 0.07, (1, 1, 1, 0.16)),
                                     (T_EXIT, 20, 0.09, (*LIGHT, 0.6))):
            if t >= t0:
                e = math.exp(-(t - t0) * 9)
                shake = max(shake, s_amp * e)
                punch = max(punch, p_amp * math.exp(-(t - t0) * 6))
                if fl and t - t0 < 0.6:
                    flash = (fl[:3], fl[3] * math.exp(-(t - t0) * 7))
        if DROP <= t < T_EXIT:                        # solavanco a cada pedra da Discipline
            v = (t - DROP) / HP
            punch = max(punch, 0.010 * math.exp(-(v - int(v)) * HP * 12))
        sx, sy = srnd.uniform(-shake, shake), srnd.uniform(-shake, shake)
        z *= 1 + punch
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        fctx.save()
        fctx.translate(W / 2 + sx, H / 2 + sy)
        fctx.scale(z, z)
        fctx.translate(-fx_, -fy_)
        fctx.set_source_surface(surf, 0, 0)
        fctx.get_source().set_filter(cairo.FILTER_GOOD)
        fctx.paint()
        fctx.restore()
        if vel > 4:                                  # motion blur vertical + riscos de velocidade
            vblur(final, min(150, vel * 0.9))
            k = clamp(vel / 80)
            for x, ph, ln, wd in lines:
                y = ((ph - t * 3.2) % 1) * (H + ln) - ln
                lg = cairo.LinearGradient(0, y, 0, y + ln)
                lg.add_color_stop_rgba(0, 1, 1, 1, 0)
                lg.add_color_stop_rgba(0.5, 0.9, 0.92, 1, 0.22 * k)
                lg.add_color_stop_rgba(1, 1, 1, 1, 0)
                fctx.set_source(lg)
                fctx.rectangle(x, y, wd, ln)
                fctx.fill()
        if quiet > 0:
            vg = cairo.RadialGradient(W / 2, H * 0.55, 280, W / 2, H * 0.55, 1150)
            vg.add_color_stop_rgba(0, 0, 0, 0, 0)
            vg.add_color_stop_rgba(1, 0, 0, 0, 0.7 * quiet)
            fctx.set_source(vg)
            fctx.paint()
        if flash:
            fctx.set_operator(cairo.OPERATOR_ADD)
            fctx.set_source_rgba(*flash[0], flash[1])
            fctx.paint()
            fctx.set_operator(cairo.OPERATOR_OVER)

        # --- título (fixo no ecrã)
        if t >= T_TITLE:
            ask = t >= T_ASK
            age = t - (T_ASK if ask else T_TITLE)
            ts = title_b if ask else title_a
            sc = N.pop(age, 0.32 if not ask else 0.28) * (1 + 0.02 * pulse)
            te = math.exp(-age * 10) * (14 if not ask else 8)
            ox, oy = trnd.uniform(-te, te), trnd.uniform(-te, te)
            fctx.save()
            fctx.translate(W / 2 + ox, 300 - 30 + oy)
            fctx.scale(sc, sc)
            fctx.translate(-W / 2, -205 + 30)
            fctx.set_source_surface(ts, 0, 0)
            fctx.paint_with_alpha(min(1, age / 0.08) * (1 - 0.35 * quiet))
            fctx.restore()
        draw_text(fctx, HANDLE, 36, 78, 22, (0.85, 0.85, 0.9, 0.5), 1.5)

        add_grain(final, 2.6, f)
        if writer:
            writer.write(final)
        if args.dump and (only is None or f in only):
            os.makedirs(args.dump, exist_ok=True)
            final.write_to_png(os.path.join(args.dump, f"t{t:05.2f}.png"))
        if f in sheet_f and not only:
            pth = os.path.join(os.path.dirname(args.sheet), f"_f{f:03d}.png")
            final.write_to_png(pth)
            sheet_imgs[sheet_f[f]] = pth
        if f % 90 == 0:
            print(f"{t:5.1f}s  disc_lvl={dlvl:.0f} ego={ego_h(t)[0]}", flush=True)

    if writer:
        writer.close()
        tmp = args.out.replace(".mp4", "_tmp.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-c:v", "libx264", "-preset", "slow",
                        "-crf", "21", "-tune", "grain", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", tmp],
                       check=True)
        os.replace(tmp, args.out)
        if args.music:
            prev = args.out.replace(".mp4", "_preview_musica.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-ss", "0", "-i", args.music,
                            "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", prev], check=True)
            print("pré-visualização com música:", prev)
    if sheet_imgs:
        make_sheet(sheet_imgs, args.sheet)


def camera(t):
    """(zoom, foco x, foco y): o foco fica no centro do ecrã."""
    if t < T_TITLE:                                   # mergulho: rápido desde o frame 0, trava ao chegar ao fundo
        e = ease_out(t / T_TITLE, 2.6)
        return lerp(1.9, 1.35, e), lerp(465, 470, e), lerp(640, 1300, e)
    z, fx, fy = 1.0, W / 2, H / 2
    if t < 2.6:
        u = smooth(ramp(t, 1.45, 2.5))
        z, fx, fy = lerp(1.35, 1.0, u), lerp(470, W / 2, u), lerp(1300, H / 2, u)
    c = smooth(ramp(t, T_PAUSE0, DROP - 0.2)) * (1 - smooth(ramp(t, DROP - 0.16, DROP - 0.03)))
    if c > 0:
        z, fx, fy = lerp(z, 1.3, c), lerp(fx, 500, c), lerp(fy, 1180, c)
    e = smooth(ramp(t, T_EXIT + 0.2, DURATION))
    if e > 0:
        z, fx, fy = lerp(z, 1.12, e), lerp(fx, 535, e), lerp(fy, 880, e)
    return z, fx, fy


def vblur(surf, L):
    L = int(L) | 1
    if L < 3:
        return
    surf.flush()
    buf = np.ndarray((H, surf.get_stride() // 4, 4), np.uint8, surf.get_data())
    view = buf[:, :W, :3]
    c = np.cumsum(view.astype(np.float32), axis=0)
    c = np.concatenate([np.zeros((1, W, 3), np.float32), c])
    half = L // 2
    r = np.arange(H)
    i0, i1 = np.clip(r - half, 0, H), np.clip(r + half + 1, 0, H)
    view[:] = ((c[i1] - c[i0]) / (i1 - i0)[:, None, None]).astype(np.uint8)
    surf.mark_dirty()


def make_sheet(imgs, path):
    from PIL import Image, ImageDraw, ImageFont
    keys = sorted(imgs)
    tw, th = 300, 533
    sheet = Image.new("RGB", (tw * len(keys) + 10 * (len(keys) + 1), th + 60), (20, 20, 20))
    font = ImageFont.truetype(os.path.expanduser("~/.fonts/Oswald-Bold.ttf"), 30)
    d = ImageDraw.Draw(sheet)
    for j, k in enumerate(keys):
        im = Image.open(imgs[k]).convert("RGB").resize((tw, th), Image.LANCZOS)
        x = 10 + j * (tw + 10)
        sheet.paste(im, (x, 50))
        d.text((x + 4, 8), f"{k:.1f} s".replace(".", ","), fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


STONES_D = [Stone("DISCIPLINE", k, tl, "pile", slot=k) for k, tl in enumerate(DISC_T)]   # posições (sem contacto)
STONES = build_stones()
STONES_D = [s for s in STONES if s.well == "DISCIPLINE"]


if __name__ == "__main__":
    main()
