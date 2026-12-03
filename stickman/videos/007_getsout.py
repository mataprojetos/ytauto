"""Stickman #007 · "WHO GETS OUT?" — estilo NÉON abstrato, 4 tubos/poços verticais lado a lado (centrados).

Parábola do burro no poço (gráficos nossos). FEAR (roxo), EGO (azul elétrico), DISCIPLINE (dourado) e DRUGS (verde
ácido) presos no fundo de poços de vidro; em cima, cinzentos sem cara A FILMAR com telemóveis atiram pedras com
frases negativas. A ação dura até ao fim (v2, pedido do dono: não revelar o vencedor cedo):
  0–2,3 s  gancho: câmara colada à pedra "YOU'RE A JUNKIE" a cair no poço do DRUGS -> zoom out -> zoom out (os 4)
  1–13,4 s Fear encolhe-se e é enterrada (só a mão); Ego trepa sozinho, exibe-se e cai; Drugs agarra a "luz fácil";
           Discipline sacode cada pedra e sobe devagar
  13,5–14,6 pausa da música: tensão, câmara a aproximar
  14,70 DROP: chuva de pedras, a Discipline sobe a meia batida
  18,7 pedra GIGANTE "YOU'LL NEVER MAKE IT" esmaga-a (de joelhos, "NOT TODAY.") -> 20,1 parte-a ao meio e usa as metades
  ~23 Ego chega quase à boca primeiro, exibe-se para os telemóveis e cai até ao fundo (~24,5)
  22,3 "WHAT IF YOU FAIL?" enterra a mão da Fear; a luz do Drugs pisca e apaga-se (~26)
  27,66 Discipline sai para a luz (explosão dourada), cinzentos recuam -> 27,96 "WHICH ONE ARE YOU?" -> corte 28,9 s

Música: X-COOL (music/x_cool.mp3) a começar no 0,00 s -> drop da música (14,70 s) = drop do vídeo. ~83,35 BPM.

    python3 stickman/videos/007_getsout.py                       # -> out/getsout_v2.mp4 + preview + folha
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
from lib.core import FPS, H, W, Writer, clamp, draw_text, ensure_font, lerp, ramp, smooth, text_width, THIN  # noqa
from lib.fx import Particles, add_glow_hq, add_grain, twinkle  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon as N  # noqa: E402
from lib.beats import BeatSync  # noqa: E402
from lib.ui import GOLD, _neon_thought, fit_title  # noqa: E402

S.set_scale(1.5)
K = S.K

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "getsout_v5"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")
MUSIC_DROP, MUSIC_BPM = 14.698, 83.35      # medido com lib/beats.py (pausa 13,5–14,4 s)
DROP = MUSIC_DROP                           # música a começar no 0 -> drop do vídeo = drop da música
P = 60.0 / MUSIC_BPM
HP = P / 2
HANDLE = "@ThePsychArena"


def beat(k):
    return DROP + k * P


T_EXIT = beat(19)                     # 28,38 s: só no último segundo a Discipline sai (explosão de luz)
T_ASK = T_EXIT + 0.2                  # "WHICH ONE ARE YOU?"
DURATION = 29.3
NF = int(round(DURATION * FPS))

# ---------- layout (CENTRADO em x = 540) ----------
TOP, BOT = 620, 1520                 # boca e fundo dos poços
HALF = 80                            # meia largura interior
NAMES = ["FEAR", "EGO", "DISCIPLINE", "DRUGS"]
WC = {"FEAR": 255, "EGO": 445, "DISCIPLINE": 635, "DRUGS": 825}
GX = [120, 350, 540, 730, 960]       # cinzentos da frente (em cima das paredes)
BX = [40, 245, 450, 630, 835, 1040]  # fila de trás (mais pequenos e escuros)
COL = {"FEAR": (0.70, 0.36, 1.0), "EGO": (0.16, 0.56, 1.0), "DISCIPLINE": (1.0, 0.78, 0.22),
       "DRUGS": (0.62, 1.0, 0.10)}
GRAY = (0.50, 0.51, 0.56)
LIGHT = (1.0, 0.84, 0.45)
GRID = (0.85, 0.22, 0.95)            # grelha néon magenta
SH = {"FEAR": 36, "EGO": 36, "DISCIPLINE": 45, "DRUGS": 26}
PHRASES = ["YOU CAN'T", "TOO WEAK", "NOBODY CARES", "GIVE UP", "LOSER", "NEVER"]
TEXT_MAX_X = 905
GRAY_SC = 0.85
HORIZON = 330

T_TITLE = 0.9                        # a pedra do gancho bate no fundo
T_PAUSE0 = 13.45
T_GIANT, T_CRACK = beat(5.5), beat(7.5)      # 18,66 a pedra gigante cai-lhe em cima; 20,10 parte-a
T_FEAR_END = beat(11.5)                      # 22,98 "WHAT IF YOU FAIL?" enterra a mão
EGO_TOP0, EGO_SHOW, EGO_FALL = 26.5, 27.0, 27.75     # o Ego quase sai e cai até ao fundo

# ---------- pedras ----------
# Discipline: APANHA cada pedra no ar (DISC_CATCH), baixa-se e pousa-a à frente dos pés (DISC_T = pousada), sobe
DISC_CATCH = ([beat(-18.5 + 3 * i) for i in range(6)] + [beat(i) for i in range(5)] +
              [None, None] + [beat(8.5 + 1.5 * i) for i in range(7)])


def carry_dur(tc):
    return 0.55 if tc < DROP else 0.24


def ant_dur(tc):
    return 0.35 if tc < DROP else 0.16


DISC_T = [tc + carry_dur(tc) if tc is not None else None for tc in DISC_CATCH]
DISC_T[11], DISC_T[12] = T_CRACK + 0.28, T_CRACK + 0.5
FEAR_T = [beat(-18 + 4 * i) for i in range(4)] + [T_FEAR_END]
FEAR_SHAT = [beat(0.25 + 1.5 * i) for i in range(5)]
EGO_SHAT = [beat(-17 + 3.5 * i) for i in range(5)] + [beat(0.75 + 2 * i) for i in range(4)]
DRUGS_T = [T_TITLE, beat(-7)]
DRUGS_SHAT = [beat(1.5 + 1.5 * i) for i in range(7)]


def ease_out(u, p=2.6):
    u = clamp(u)
    return 1 - (1 - u) ** p


_PROBE = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))


class Stone:
    def __init__(self, well, idx, t_land, mode, slot=0, y1=None, x1=None, contact=None, txt=None, h=34,
                 gv=None, release=None, carry=0.0):
        r = random.Random(hash((well, idx, round(t_land, 3))) & 0xFFFF)
        wi = NAMES.index(well)
        self.well, self.t_land, self.mode, self.slot = well, t_land, mode, slot
        self.lines = (txt or PHRASES[(idx * 5 + wi * 2) % 6]).split("|")
        self.h = 42 if well == "DISCIPLINE" and h == 34 else h
        tw = max(text_width(_PROBE, ln, 17, 1.0) for ln in self.lines)
        self.w = min(152, tw + 30)
        self.size = min(17.0, 17.0 * (self.w - 26) / tw)
        c = WC[well]
        if mode == "pile":
            sh = SH[well]
            off = (-1) ** slot * (14 if well == "DISCIPLINE" else 8) + r.uniform(-3, 3)
            lim = HALF - self.w / 2 - 2
            self.x1 = c + clamp(off, -lim, lim)
            self.y1 = BOT - sh * (slot + 0.5)
            self.a1 = r.uniform(-0.05, 0.05)
        else:
            self.x1 = c + r.uniform(-28, 28) if x1 is None else x1
            self.y1 = y1
            self.a1 = r.uniform(-0.3, 0.3)
        gi = wi + (idx % 2)
        self.gray = gi
        d = 1 if c > GX[gi] else -1
        self.dir = d
        self.x0, self.y0 = GX[gi] + d * 33, TOP - 125
        fast = t_land >= DROP - 0.01
        self.g, self.v0 = gv or ((5600.0, 900.0) if fast else (2600.0, 0.0))
        self.contact = contact
        yc = contact[1] if contact else self.y1
        self.xc = contact[0] if contact else self.x1
        self.tc = t_land - (carry if contact else 0.0)
        dist = max(1.0, yc - self.y0)
        self.tau = (-self.v0 + math.sqrt(self.v0 ** 2 + 2 * self.g * dist)) / self.g
        self.t_rel = self.tc - self.tau if release is None else release
        self.spin = r.uniform(-2.2, 2.2)
        self.geom = [r.uniform(4, 11) for _ in range(8)]
        self.from_pt = None                          # metades da pedra gigante: (x, y, t_start)
        self.hook = False

    def pos(self, t):
        """(x, y, ângulo, a cair?) ou None."""
        if self.from_pt is not None:
            fx, fy, ts = self.from_pt
            if t < ts:
                return None
            if t < self.t_land:
                u = (t - ts) / (self.t_land - ts)
                x = lerp(fx, self.x1, smooth(u))
                y = lerp(fy, self.y1, u * u) - 70 * math.sin(math.pi * u)
                return x, y, lerp(self.spin, self.a1, u), True
        elif t < self.t_rel:
            return None
        elif t < self.tc:
            tau = t - self.t_rel
            y = self.y0 + self.v0 * tau + 0.5 * self.g * tau * tau
            u = smooth(tau / (0.55 * self.tau))
            x = lerp(self.x0, self.xc, u)
            ang = self.spin * (tau - self.tau) * (0.25 if self.hook else 1) + self.a1
            return x, y, ang, True
        elif t < self.t_land:                       # nas mãos dela: baixa-a e pousa-a à frente dos pés
            u = (t - self.tc) / (self.t_land - self.tc)
            x = lerp(self.xc, self.x1, smooth(u)) + 18 * math.sin(math.pi * u) * (1 if self.x1 >= self.xc else -1)
            y = lerp(self.contact[1], self.y1, smooth(u))
            return x, y, lerp(0.0, self.a1, u), True
        if self.mode != "pile":
            return None
        b = t - self.t_land
        dy = -6 * abs(math.sin(b * 22)) * math.exp(-b * 14) if b < 0.4 else 0
        return self.x1, self.y1 + dy, self.a1, False


DTOP = [BOT - SH["DISCIPLINE"] * (k + 1) for k in range(len(DISC_T))]
N_BURST_END = 10                    # última pedra antes da gigante (slot)


def build_stones():
    st = []
    xs = {}
    for k, tl in enumerate(DISC_T):
        s = Stone("DISCIPLINE", k, tl, "pile", slot=k)
        xs[k] = s.x1
        if DISC_CATCH[k] is not None:                # apanhada no ar por cima da cabeça
            prev_x = xs[k - 1] if k else WC["DISCIPLINE"]
            lvl = DTOP[k - 1] if k else BOT
            s = Stone("DISCIPLINE", k, tl, "pile", slot=k, contact=(prev_x + 4, lvl - 232),
                      carry=carry_dur(DISC_CATCH[k]))
        else:                                        # metades da pedra gigante
            s = Stone("DISCIPLINE", k, tl, "pile", slot=k, txt="YOU'LL NEVER" if k == 11 else "MAKE IT")
            s.from_pt = (WC["DISCIPLINE"] + (-40 if k == 11 else 40), giant_hold_y(T_CRACK), T_CRACK + 0.04)
        st.append(s)
    for k, tl in enumerate(FEAR_T):
        txt = "WHAT IF YOU FAIL?" if k == len(FEAR_T) - 1 else None
        st.append(Stone("FEAR", k, tl, "pile", slot=k, txt=txt))
    for k, tl in enumerate(FEAR_SHAT):
        st.append(Stone("FEAR", 10 + k, tl, "shatter", y1=BOT - SH["FEAR"] * 4 - 17))
    for k, tl in enumerate(EGO_SHAT):
        st.append(Stone("EGO", k, tl, "shatter", y1=BOT - 17))
    for k, tl in enumerate(DRUGS_T):
        if k == 0:                                   # pedra do gancho: já a cair no frame 0
            s = Stone("DRUGS", 0, tl, "pile", slot=0, txt="YOU'RE A JUNKIE", gv=(1000.0, 420.0))
            s.hook = True
        else:
            s = Stone("DRUGS", k, tl, "pile", slot=k)
        st.append(s)
    for k, tl in enumerate(DRUGS_SHAT):
        st.append(Stone("DRUGS", 10 + k, tl, "shatter", y1=BOT - SH["DRUGS"] * 2 - 17))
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


def stone_path(s, w, h):
    g = s.geom
    return [(-w / 2 + g[0], -h / 2), (w / 2 - g[1], -h / 2), (w / 2, -h / 2 + g[2] * 0.7), (w / 2, h / 2 - g[3] * 0.6),
            (w / 2 - g[4], h / 2), (-w / 2 + g[5], h / 2), (-w / 2, h / 2 - g[6] * 0.6), (-w / 2, -h / 2 + g[7] * 0.7)]


def draw_stone(ctx, gctx, s, x, y, ang, alpha=1.0, falling=False, w=None, h=None, crack=0.0):
    w, h = w or s.w, h or s.h
    pts = stone_path(s, w, h)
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
    ctx.set_source_rgba(0.68, 0.70, 0.78, 0.95 * alpha)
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
    n = len(s.lines)
    sz = s.size
    for j, ln in enumerate(s.lines):
        yy = 6 * sz / 17 + (j - (n - 1) / 2) * sz * 1.15
        draw_text(ctx, ln, 0, yy, sz, (0.88, 0.88, 0.92, alpha), 1.0, "center")
    if crack > 0:                                    # racha no meio (pedra gigante)
        for c, wd, rgba in ((gctx, 8, (*LIGHT, crack)), (ctx, 3, (1, 0.95, 0.8, crack))):
            c.set_source_rgba(*rgba)
            c.set_line_width(wd)
            c.move_to(-2, -h / 2)
            for dx, dy in ((6, -h / 4), (-5, 0), (5, h / 5), (-1, h / 2)):
                c.line_to(dx, dy)
            c.stroke()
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


def _hold(v):
    """Agarra-larga: fica parado meio ciclo e muda de presa no outro meio. -> (posição em ciclos, a mover 0..1)"""
    n = math.floor(v)
    f = v - n
    m = clamp((f - 0.5) * 2)
    return n + smooth(m), (math.sin(math.pi * m) if 0 < m < 1 else 0.0)


def climb2(xw, s, base_y, h, t, effort=0.0):
    """Trepar a sério: mãos e pés agarram presas fixas e mudam alternados (mão esquerda + pé direito, depois
    mão direita + pé esquerdo); o membro que muda afasta-se da parede; o corpo balança e a cabeça olha para cima.
    base_y = y onde h = 0; h = altura da anca acima de base_y."""
    D = 30 * K
    v = h / D
    qa, ma = _hold(v)
    qb, mb = _hold(v + 0.5)
    qb -= 0.5
    sway = math.sin(2 * math.pi * v)
    tr = effort * 1.6 * K * math.sin(t * 43)
    hip_y = base_y - h
    bx = xw - s * (24 + 5 * abs(sway)) * K + tr
    hip = (bx, hip_y)
    neck = (bx + s * (7 + 3 * sway) * K, hip_y - S.TORSO)
    head = (neck[0] + s * 2 * K + tr, neck[1] - S.HEAD_R - 3 * K + 1.5 * K * effort * math.sin(t * 9))
    off_h = S.TORSO + 30 * K
    hl = (xw - s * (3 + 16 * K * ma), base_y - off_h - D * qa)
    hr = (xw - s * (3 + 16 * K * mb), base_y - off_h - D * qb)
    fr = (xw - s * (4 + 14 * K * ma), base_y + 30 * K - D * 0.5 - D * qa)
    fl = (xw - s * (4 + 14 * K * mb), base_y + 30 * K - D * 0.5 - D * qb)
    return body(hip, neck, head, fl, fr, hl, hr, (-s, -0.7), (-s, 0.6))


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
    """Agachado, encolhido, mãos a tapar a cabeça (k 0..1 encolhe mais)."""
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
EGO_STAND_X = WC["EGO"] - 34
H0 = 34 * K                                    # altura da anca a trepar com os pés no fundo
EGO_H_DROP = H0 + 100
EGO_H_TOP = H0 + 770


def ego_h(t):
    """Modo e valor (altura da anca acima do fundo, ou progresso)."""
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
        return "hang", EGO_H_DROP
    if t < EGO_TOP0:
        u = (t - DROP) / (EGO_TOP0 - DROP)
        h = lerp(EGO_H_DROP, EGO_H_TOP, u ** 1.1)
        h -= 70 * smooth(ramp(t, 21.0, 21.35)) * (1 - smooth(ramp(t, 21.35, 22.6)))   # escorrega a meio
        return ("slip2" if 21.0 <= t < 21.35 else "climb"), h
    if t < EGO_SHOW:
        return "show", EGO_H_TOP
    if t < EGO_FALL:
        u = (t - EGO_SHOW) / (EGO_FALL - EGO_SHOW)
        return "fall", EGO_H_TOP - (EGO_H_TOP - 10) * u * u
    return "lie", t - EGO_FALL


def ego_pose(t):
    mode, v = ego_h(t)
    if mode == "stand":
        p = S.stand_pose(flat(BOT), EGO_STAND_X)
        p["head"] = vadd(p["head"], (-2 * K, -2 * K))
        return p
    if mode == "slip2":
        p = climb2(EGO_XW, EGO_S, BOT, ego_h(21.0)[1], t)
        dy = ego_h(21.0)[1] - v
        return {kk: (x_, y_ + dy) for kk, (x_, y_) in p.items()}
    if mode in ("climb", "hang"):
        return climb2(EGO_XW, EGO_S, BOT, v, t, 0.6 if mode == "hang" else 0.0)
    if mode == "slip":
        p = climb2(EGO_XW, EGO_S, BOT, 230 + H0 - 4, t)
        dy = (H0 + 230) - v
        return {kk: (x_, y_ + dy) for kk, (x_, y_) in p.items()}
    if mode == "land":
        a = climb2(EGO_XW, EGO_S, BOT, H0, t)
        return S.blend(a, arms_crossed(BOT, EGO_STAND_X), smooth(v))
    if mode == "cross":
        return arms_crossed(BOT, EGO_STAND_X)
    if mode in ("flex", "show"):
        p = climb2(EGO_XW, EGO_S, BOT, v - 2 * math.sin(t * 7), t)
        n = p["neck"]
        wob = math.sin(t * 9)
        p["elbR"] = (n[0] + 22 * K, n[1] - 4 * K)
        p["handR"] = (n[0] + 20 * K, n[1] - 26 * K + 3 * K * wob)        # bíceps a exibir-se
        if mode == "show" and t > EGO_SHOW - 0.45:                       # larga a parede para acenar
            u = smooth((t - (EGO_SHOW - 0.45)) / 0.3)
            p["elbL"] = (lerp(p["elbL"][0], n[0] + 18 * K, u), lerp(p["elbL"][1], n[1] - 10 * K, u))
            p["handL"] = (lerp(p["handL"][0], n[0] + 30 * K, u), lerp(p["handL"][1], n[1] - 30 * K + 6 * K * wob, u))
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
        return S.blend(S.stand_pose(flat(BOT), FEAR_X), c, smooth((t - 1.2) / 0.7))
    return c


def fear_hand(t):
    """Mão de quem já está enterrado (a sair da pilha): (base, ponta) ou None."""
    if t < 8.3 or t > T_FEAR_END + 0.35:
        return None
    y = lerp(BOT - 100, BOT - 192, smooth(ramp(t, 8.3, 9.6))) + 10 * smooth(ramp(t, 10.6, 14.6))
    y -= 26 * smooth(ramp(t, 16.0, 19.0)) * (1 - 0.6 * smooth(ramp(t, 20.0, 22.0)))    # ainda tenta
    y += 70 * smooth(ramp(t, T_FEAR_END - 0.02, T_FEAR_END + 0.3))                 # enterrada de vez
    x = FEAR_X + 8 + 3 * math.sin(t * 3.3) + 5 * math.sin(t * 13) * ramp(t, 16, 17) * (1 - ramp(t, 21, 22))
    return (FEAR_X + 4, BOT - 92), (x, y)


DRUGS_X = WC["DRUGS"] - 22
T_ORB0, T_CATCH = 1.55, 2.6


D_UP0, D_CLIMB0, D_TOP, D_SLIDE, D_SIT = 15.4, 16.0, 20.4, 21.3, 21.9
DPILE = BOT - SH["DRUGS"] * 2
D_XW = WC["DRUGS"] + HALF
ORB_REST = (DRUGS_X + 34, DPILE - 14)
D_STARS = 20.75


def drugs_h(t):
    if t < D_CLIMB0:
        return H0
    if t < D_TOP:
        u = (t - D_CLIMB0) / (D_TOP - D_CLIMB0)
        return H0 + 210 * u ** 0.85 - 16 * max(0.0, math.sin(u * math.pi * 5)) ** 6    # escorrega um pouco
    hmax = H0 + 210
    if t < D_SLIDE:
        return hmax
    return hmax - (hmax - H0) * smooth((t - D_SLIDE) / (D_SIT - D_SLIDE)) ** 1.3


def drugs_pose(t):
    """(pose, posição da luz verde ou None)"""
    slump = smooth(ramp(t, 9.0, 15.0)) * 0.32
    sit, orb = sit_hold(BOT, DRUGS_X, t, slump)
    stand = S.stand_pose(flat(BOT), DRUGS_X + 20)
    if t < 2.15:
        fl = ramp(t, T_TITLE - 0.05, T_TITLE + 0.08) * (1 - ramp(t, 1.3, 1.7))   # encolhe-se com a pedra
        if fl > 0:
            return S.blend(stand, crouch_pose(BOT, DRUGS_X + 20, 0.0, t), 0.55 * fl), None
        return stand, None
    reach = S.stand_pose(flat(BOT), DRUGS_X + 20, "up", t)
    if t < T_CATCH:
        return S.blend(stand, reach, smooth((t - 2.15) / 0.4)), None
    if t < 3.35:
        p = S.blend(reach, sit, smooth((t - T_CATCH) / 0.75))
        o = ((p["handL"][0] + p["handR"][0]) / 2, (p["handL"][1] + p["handR"][1]) / 2 - 6)
        return p, o
    if t < D_UP0:
        return sit, orb
    up = S.stand_pose(flat(DPILE), DRUGS_X + 30)
    up = {kk: (v[0] + 1.2 * K * math.sin(t * 37), v[1]) for kk, v in up.items()}
    if t < D_CLIMB0:                                 # levanta-se a custo e larga a luz
        return S.blend(sit, up, smooth((t - D_UP0) / 0.6)), ORB_REST
    h = drugs_h(t)
    eff = 1.0 if t < D_TOP else 0.4
    cl = climb2(D_XW, 1, DPILE, h, t, eff)
    if t >= D_TOP:                                   # tonto: cabeça a rodar
        cl["head"] = (cl["head"][0] + 4 * K * math.sin(t * 5), cl["head"][1] + 3 * K * math.cos(t * 5))
    if t >= D_SLIDE:                                 # escorrega pela parede
        hold = climb2(D_XW, 1, DPILE, H0 + 210, t, 0.4)
        dy = (H0 + 210) - h
        cl = {kk: (x_, y_ + dy) for kk, (x_, y_) in hold.items()}
    if t < D_CLIMB0 + 0.5:
        return S.blend(up, cl, smooth((t - D_CLIMB0) / 0.5)), ORB_REST
    if t < D_SIT:
        return cl, ORB_REST
    sit2, orb2 = sit_hold(DPILE, DRUGS_X, t, 0.62)
    sit2 = {kk: (v[0] + 3 * K * math.sin(t * 2.4) * (kk == "head"), v[1]) for kk, v in sit2.items()}
    u = smooth((t - D_SIT) / 0.6)
    if u < 1:
        o = (lerp(ORB_REST[0], orb2[0], u), lerp(ORB_REST[1], orb2[1], u))
        return S.blend(cl, sit2, u), o
    return sit2, orb2


def draw_stars(ctx, gctx, head, t, a):
    """Estrelas tontas à volta da cabeça."""
    hx, hy = head
    for i in range(5):
        ang = t * 4.2 + i * 2 * math.pi / 5
        x = hx + 36 * math.cos(ang)
        y = hy - S.HEAD_R - 8 + 11 * math.sin(ang)
        front = math.sin(ang) > 0
        r = 9 if front else 6.5
        al = a * (1.0 if front else 0.55)
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(t * 3 + i)
        for k in range(10):
            rr = r if k % 2 == 0 else r * 0.42
            th = k * math.pi / 5 - math.pi / 2
            (ctx.move_to if k == 0 else ctx.line_to)(rr * math.cos(th), rr * math.sin(th))
        ctx.close_path()
        ctx.set_source_rgba(1, 0.93, 0.35, al)
        ctx.fill()
        ctx.restore()
        gctx.arc(x, y, r * 1.6, 0, 2 * math.pi)
        gctx.set_source_rgba(1, 0.85, 0.2, 0.7 * al)
        gctx.fill()


def orb_free(t):
    """Luz verde a descer devagar até às mãos."""
    hands = S.stand_pose(flat(BOT), DRUGS_X + 20, "up", T_CATCH)
    tgt = ((hands["handL"][0] + hands["handR"][0]) / 2, (hands["handL"][1] + hands["handR"][1]) / 2 - 10)
    u = smooth((t - T_ORB0) / (T_CATCH - T_ORB0))
    return (lerp(WC["DRUGS"] + 10, tgt[0], u) + 14 * math.sin(t * 5) * (1 - u), lerp(TOP - 40, tgt[1], u))


def orb_bright(t):
    if t < 21.0:
        return 1.0
    if t >= 26.0:
        return 0.0
    fl = 0.5 + 0.5 * math.sin(t * 31) * math.sin(t * 7.3)          # a falhar, como uma lâmpada
    return (1 - ramp(t, 21.0, 26.0)) * (0.35 + 0.65 * (fl > 0.25))


def squash(t):
    """0 = de pé a segurar, 1 = esmagada de joelhos."""
    if t < T_GIANT:
        return 0.0
    if t < T_CRACK - 0.2:
        return 0.9 * smooth((t - T_GIANT) / 0.35) + 0.08 * math.sin(t * 23) * ramp(t, T_GIANT + 0.4, T_GIANT + 0.6)
    return 0.98 * (1 - smooth((t - (T_CRACK - 0.2)) / 0.22))


def giant_hold_y(t):
    """Altura do centro da pedra gigante enquanto a Discipline a segura (desce até ela ficar de joelhos)."""
    return DTOP[N_BURST_END] - 205 + 60 * squash(t)


def catch_pose(lvl, x, hp, face):
    """De pé, braços esticados por cima da cabeça a agarrar a pedra (hp = centro da pedra)."""
    hip = (x, lvl - 49 * K)
    neck = vadd(hip, S.dirv(-4 * face), S.TORSO)
    head = vadd(neck, S.dirv(-14 * face), S.HEAD_R + 3 * K)
    fl, fr = (x - 9 * K, lvl), (x + 9 * K, lvl)
    hl, hr = (hp[0] - 15, hp[1] + 14), (hp[0] + 15, hp[1] + 14)
    return body(hip, neck, head, fl, fr, hl, hr, (face, -0.3), (0, 0.4))


def carry_pose(lvl, x, sp, u, face):
    """A baixar-se com a pedra nas mãos até a pousar à frente dos pés (u 0..1)."""
    b = smooth(u)
    hip = (x - face * 5 * K * b, lvl - (49 - 20 * b) * K)
    neck = vadd(hip, S.dirv(face * (-4 + 62 * b)), S.TORSO)
    head = vadd(neck, S.dirv(face * (-14 + 100 * b)), S.HEAD_R + 3 * K)
    fl, fr = (x - 9 * K, lvl), (x + 9 * K, lvl)
    hl, hr = (sp[0] - 15, sp[1] - 4), (sp[0] + 15, sp[1] - 4)
    return body(hip, neck, head, fl, fr, hl, hr, (face, -0.4), (-face * 0.3, 0.5))


def disc_state(t):
    """(pose, nível dos pés) da Discipline: apanha cada pedra no ar, pousa-a à frente dos pés e sobe."""
    c = WC["DISCIPLINE"]
    k = -1
    for i, tl in enumerate(DISC_T):
        if t >= tl + 0.02:
            k = i
    xs = [c] + [STONES_D[i].x1 for i in range(len(DISC_T))]
    ls = [BOT] + DTOP
    if k < 0:
        x, lvl = c, BOT
        p = S.stand_pose(flat(lvl), x)
    else:
        tl = DISC_T[k]
        dur = 0.45 if tl < DROP else 0.22
        u = clamp((t - tl - 0.02) / dur)
        x0, l0, x1, l1 = xs[k], ls[k], xs[k + 1], ls[k + 1]
        face = 1 if x1 >= x0 else -1
        p = step_pose(x0, l0, x1, l1, u, face) if u < 1 else S.stand_pose(flat(l1), x1)
        x, lvl = x1, l1
    j = k + 1                                         # a pedra seguinte: antecipar, apanhar, pousar
    if j < len(DISC_T) and DISC_CATCH[j] is not None:
        sj = STONES_D[j]
        face = 1 if sj.x1 >= x else -1
        tc, ta = sj.tc, ant_dur(DISC_CATCH[j])
        if tc - ta <= t < tc:
            q = catch_pose(lvl, x, sj.contact, face)
            p = S.blend(p, q, smooth((t - (tc - ta)) / ta))
        elif tc <= t < sj.t_land:
            sp = sj.pos(t)
            u = (t - tc) / (sj.t_land - tc)
            q = carry_pose(lvl, x, sp, u, face)
            if u < 0.15:                              # o peso da pedra a cair-lhe nas mãos
                q = {kk: (v[0], v[1] + 3 * K * math.sin(u / 0.15 * math.pi)) for kk, v in q.items()}
            p = q
    tired = ramp(t, 13.2, 13.7) * (1 - ramp(t, DROP - 0.3, DROP - 0.16))     # cansada na pausa
    if tired > 0:
        q = S.knee_hold_pose(lvl, x, t * 0.7)
        q = {kk: (v[0], v[1] + 1.2 * K * math.sin(t * 6)) for kk, v in q.items()}
        p = S.blend(p, q, tired)
    hold = ramp(t, T_GIANT - 0.12, T_GIANT) * (1 - ramp(t, T_CRACK + 0.05, T_CRACK + 0.25))
    if hold > 0:                                     # a segurar a pedra gigante (de frente)
        gy = giant_hold_y(t)
        sq = squash(t)
        tr = 2.5 * K * sq * math.sin(t * 41)
        q = N.front_hold_pose(lvl, x, (x - 30 * K + tr, gy + 34), (x + 30 * K - tr, gy + 34), sq, 1.2, 26)
        if sq > 0.6:                                  # joelhos no chão
            dk = (sq - 0.6) / 0.4 * 18 * K
            q = {kk: (v[0], v[1] + (dk if kk in ("hip", "neck", "head", "elbL", "elbR") else 0)) for kk, v in q.items()}
        p = S.blend(p, q, hold)
    if t >= T_EXIT - 0.65:                           # saída: salto para fora e aterragem de herói
        lv = DTOP[-1]
        if t < T_EXIT - 0.46:
            p = S.blend(p, S.knee_hold_pose(lv, x, 0), smooth((t - (T_EXIT - 0.65)) / 0.19))
        elif t < T_EXIT:
            u = (t - (T_EXIT - 0.46)) / 0.46
            dy = -170 * math.sin(math.pi * u)
            p = {kk: (v[0], v[1] + dy) for kk, v in S.stand_pose(flat(lv), x, "up", t).items()}
        elif t < T_EXIT + 0.3:
            p = S.kneel_pose(lv, x - 10, 0)
        else:
            p = S.blend(S.kneel_pose(lv, x - 10, 0), N.front_stand(lv, c, "up", t), smooth((t - T_EXIT - 0.3) / 0.3))
        lvl = lv
    return p, lvl


def gray_pose(gx, base, t, rels, sc, idx):
    """Cinzento sem cara a filmar com o telemóvel (mão esquerda) e a atirar (mão direita). Devolve (pose, telemóvel)."""
    p = S.stand_pose(flat(base), gx)
    n = p["neck"]
    best, last = None, None
    for r, d in rels:
        if -0.36 <= t - r <= 0.32 and (best is None or abs(t - r) < abs(t - best[0])):
            best = (r, d)
        if r <= t:
            last = d
    df = (best[1] if best else last) or (1 if gx < 540 else -1)
    lean = 0.0
    if best is not None:
        r, d = best
        u = t - r
        back = (gx - d * 16 * K, n[1] - 30 * K)
        fwd = (gx + d * 26 * K, n[1] - 8 * K)
        down = (gx + d * 18 * K, n[1] + 24 * K)
        rest = p["handR"]
        if u < 0:
            w = smooth((u + 0.36) / 0.36)
            hand = (lerp(rest[0], back[0], w), lerp(rest[1], back[1], w))
            lean = -d * 4 * K * w
        elif u < 0.06:
            w = u / 0.06
            hand = (lerp(back[0], fwd[0], w), lerp(back[1], fwd[1], w))
            lean = d * 7 * K * w
        else:
            w = smooth((u - 0.06) / 0.26)
            hand = (lerp(fwd[0], down[0], w), lerp(fwd[1], down[1], w))
            lean = d * 7 * K * (1 - w)
        nk = (n[0] + lean, n[1])
        p["neck"], p["head"] = nk, (p["head"][0] + lean * 1.2, p["head"][1])
        p["elbR"], p["handR"] = J(nk, hand, S.UPPER, S.FORE, (-d, 0.6))
    else:                                            # riem-se: abanam o corpo e apontam
        laugh = 1.5 * K * math.sin(t * 17 + idx)
        p["head"] = (p["head"][0], p["head"][1] + laugh)
        p["elbR"], p["handR"] = J(p["neck"], (gx + df * 30 * K, n[1] + 6 * K + laugh), S.UPPER, S.FORE, (0, 1))
    nk = p["neck"]
    ph = (nk[0] + df * 16 * K, nk[1] - 12 * K + 1.2 * K * math.sin(t * 3 + idx))
    p["elbL"], p["handL"] = J(nk, ph, S.UPPER, S.FORE, (0, 1))
    rec = ramp(t, T_EXIT, T_EXIT + 0.35)
    if rec > 0:
        away = 1 if gx > WC["DISCIPLINE"] else -1
        q = S.stand_pose(flat(base), gx + away * 14)
        qn = (q["neck"][0] + away * 9 * K, q["neck"][1] + 3 * K)
        q["neck"], q["head"] = qn, (qn[0] + away * 3 * K, qn[1] - S.HEAD_R - 3 * K)
        q["elbL"], q["handL"] = J(qn, (qn[0] - away * 10 * K, qn[1] - 22 * K), S.UPPER, S.FORE, (away, 0.3))
        q["elbR"], q["handR"] = J(qn, (qn[0] - away * 16 * K, qn[1] - 12 * K), S.UPPER, S.FORE, (away, 0.6))
        p = S.blend(p, q, rec)
    p = scale_pose(p, gx, base, sc)
    return p, (p["handL"], df)


def draw_phone(ctx, gctx, hand, df, sc, t, alpha, idx, flash=0.0):
    """Telemóvel na mão, ecrã a brilhar virado para os poços, REC vermelho a piscar."""
    x, y = hand
    w, h = 13 * sc, 22 * sc
    for c in (ctx, gctx):
        c.save()
        c.translate(x + df * 3 * sc, y - h * 0.35)
        c.rotate(df * 0.12)
    ctx.rectangle(-w / 2 - 1.5, -h / 2 - 1.5, w + 3, h + 3)
    ctx.set_source_rgba(0.05, 0.05, 0.07, alpha)
    ctx.fill()
    ctx.rectangle(-w / 2, -h / 2, w, h)
    ctx.set_source_rgba(0.75, 0.88, 1.0, 0.95 * alpha)
    ctx.fill()
    gctx.rectangle(-w / 2 - 2, -h / 2 - 2, w + 4, h + 4)
    gctx.set_source_rgba(0.55, 0.75, 1.0, 0.9 * alpha)
    gctx.fill()
    if (t * 1.6 + idx * 0.37) % 1 < 0.6:
        ctx.arc(-w / 2 + 3.2 * sc, -h / 2 - 5 * sc, 2.6 * sc, 0, 2 * math.pi)
        ctx.set_source_rgba(1, 0.15, 0.18, alpha)
        ctx.fill()
        gctx.arc(-w / 2 + 3.2 * sc, -h / 2 - 5 * sc, 5 * sc, 0, 2 * math.pi)
        gctx.set_source_rgba(1, 0.1, 0.1, 0.8 * alpha)
        gctx.fill()
    for c in (ctx, gctx):
        c.restore()
    if flash > 0:
        twinkle(ctx, x + df * 3 * sc, y - h * 0.35, 12 * flash * sc, (1, 1, 1, 0.9 * flash))
        gctx.arc(x, y - h * 0.35, 22 * flash * sc, 0, 2 * math.pi)
        gctx.set_source_rgba(1, 1, 1, 0.8 * flash)
        gctx.fill()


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


def tube_path(c, nm, inset=0.0):
    """Contorno do tubo de vidro (boca aberta em cima, fundo arredondado)."""
    x0, x1 = WC[nm] - HALF + inset, WC[nm] + HALF - inset
    r = 30
    c.move_to(x0, TOP)
    c.line_to(x0, BOT - r)
    c.arc_negative(x0 + r, BOT - r, r, math.pi, math.pi / 2)
    c.line_to(x1 - r, BOT)
    c.arc_negative(x1 - r, BOT - r, r, math.pi / 2, 0)
    c.line_to(x1, TOP)


def static_bg():
    """Fundo abstrato: preto-violeta, grelha fina em baixo, céu com degradê; interior dos tubos."""
    bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(bg)
    c.set_source_rgb(0.010, 0.008, 0.022)
    c.paint()
    lg = cairo.LinearGradient(0, 0, 0, HORIZON)       # céu: escuro em cima, violeta junto ao horizonte
    lg.add_color_stop_rgba(0, 0, 0, 0, 0)
    lg.add_color_stop_rgba(1, 0.30, 0.08, 0.40, 0.35)
    c.set_source(lg)
    c.rectangle(0, 0, W, HORIZON)
    c.fill()
    lg = cairo.LinearGradient(0, HORIZON, 0, TOP)     # chão em perspetiva (por trás dos cinzentos)
    lg.add_color_stop_rgba(0, 0.22, 0.05, 0.30, 0.45)
    lg.add_color_stop_rgba(1, 0.02, 0.01, 0.05, 1)
    c.set_source(lg)
    c.rectangle(0, HORIZON, W, TOP - HORIZON)
    c.fill()
    lg = cairo.LinearGradient(0, TOP, 0, H)           # "terra" abstrata
    lg.add_color_stop_rgb(0, 0.028, 0.016, 0.050)
    lg.add_color_stop_rgb(1, 0.006, 0.004, 0.012)
    c.set_source(lg)
    c.rectangle(0, TOP, W, H - TOP)
    c.fill()
    c.set_line_width(1)                               # grelha fina
    step = 54
    for i in range(0, W // step + 2):
        x = 540 + (i - W // step // 2 - 1) * step
        c.move_to(x, TOP)
        c.line_to(x, H)
    for j in range(0, (H - TOP) // step + 1):
        y = TOP + j * step
        c.move_to(0, y)
        c.line_to(W, y)
    c.set_source_rgba(0.45, 0.30, 0.95, 0.07)
    c.stroke()
    for nm in NAMES:                                   # interior dos tubos: vidro escuro
        tube_path(c, nm)
        c.close_path()
        c.set_source_rgb(0.002, 0.002, 0.006)
        c.fill()
        x0 = WC[nm] - HALF
        lg = cairo.LinearGradient(x0, 0, x0 + 2 * HALF, 0)
        for u, a in ((0.0, 0.0), (0.06, 0.08), (0.14, 0.02), (0.86, 0.0), (0.94, 0.05), (1, 0)):
            lg.add_color_stop_rgba(u, 0.8, 0.85, 1.0, a)
        tube_path(c, nm)
        c.close_path()
        c.set_source(lg)
        c.fill()
    return bg


def draw_sky(ctx, gctx, t, warm):
    """Grelha em perspetiva a correr para nós (por trás dos cinzentos) + linha do horizonte."""
    vx = 540
    scroll = (t * 0.55) % 1
    col = tuple(lerp(a, b, warm) for a, b in zip(GRID, LIGHT))
    for k in range(14):
        u = (k + scroll) / 14
        y = HORIZON + (TOP - HORIZON) * u ** 2.1
        a = 0.06 + 0.32 * u
        for c, wd, al in ((gctx, 4, a * 0.6), (ctx, 1.4, a)):
            c.set_source_rgba(*col, al)
            c.set_line_width(wd)
            c.move_to(0, y)
            c.line_to(W, y)
            c.stroke()
    for i in range(-14, 15):
        for c, wd, al in ((gctx, 4, 0.12), (ctx, 1.2, 0.22)):
            c.set_source_rgba(*col, al)
            c.set_line_width(wd)
            c.move_to(vx + i * 10, HORIZON)
            c.line_to(vx + i * 150, TOP)
            c.stroke()
    for c, wd, al in ((gctx, 10, 0.7), (ctx, 2.0, 0.85)):
        lg = cairo.LinearGradient(0, 0, W, 0)
        lg.add_color_stop_rgba(0, 0.3, 0.85, 1.0, 0)
        lg.add_color_stop_rgba(0.5, 0.3, 0.85, 1.0, al)
        lg.add_color_stop_rgba(1, 0.3, 0.85, 1.0, 0)
        c.set_source(lg)
        c.set_line_width(wd)
        c.move_to(0, HORIZON)
        c.line_to(W, HORIZON)
        c.stroke()


MOTES = [(random.Random(i).uniform(0, W), random.Random(i + 99).uniform(0, H), random.Random(i + 7).uniform(8, 26),
          random.Random(i + 3).uniform(0.8, 2.2), random.Random(i + 5).uniform(0, 6.28)) for i in range(70)]


def draw_motes(ctx, gctx, t, k):
    """Partículas em suspensão a subir devagar."""
    for x0, y0, sp, r, ph in MOTES:
        y = (y0 - t * sp) % H
        x = x0 + 12 * math.sin(t * 0.6 + ph)
        a = (0.25 + 0.25 * math.sin(t * 2 + ph)) * k
        ctx.set_source_rgba(0.75, 0.65, 1.0, a)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()
        gctx.set_source_rgba(0.6, 0.4, 1.0, a * 0.6)
        gctx.arc(x, y, r * 2.5, 0, 2 * math.pi)
        gctx.fill()


def draw_tubes(ctx, gctx, t, levels):
    """Paredes de vidro néon na cor de cada personagem (intensidade = vida da personagem), bolhas, boca do tubo."""
    lg = cairo.LinearGradient(0, 0, W, 0)
    for u, a in ((0, 0.1), (0.5, 0.5), (1, 0.1)):
        lg.add_color_stop_rgba(u, 0.75, 0.6, 1.0, a)
    for c, wd in ((ctx, 2), (gctx, 5)):
        c.set_source(lg)
        c.set_line_width(wd)
        c.move_to(0, TOP)
        c.line_to(W, TOP)
        c.stroke()
    for nm in NAMES:
        col, a = COL[nm], levels[nm]
        rg = cairo.RadialGradient(WC[nm], BOT, 0, WC[nm], BOT, 420)   # luz da personagem no fundo
        rg.add_color_stop_rgba(0, *col, 0.12 * a)
        rg.add_color_stop_rgba(1, *col, 0)
        ctx.save()
        tube_path(ctx, nm)
        ctx.close_path()
        ctx.clip()
        ctx.set_source(rg)
        ctx.paint()
        r = random.Random(NAMES.index(nm))
        for i in range(7):                            # bolhas a subir
            bx = WC[nm] + r.uniform(-HALF + 10, HALF - 10)
            sp = r.uniform(40, 90)
            by = BOT - ((t * sp + r.uniform(0, 900)) % (BOT - TOP))
            br = r.uniform(2.5, 5.5)
            ctx.set_source_rgba(*col, 0.35 * a)
            ctx.set_line_width(1.4)
            ctx.arc(bx + 4 * math.sin(t * 2 + i), by, br, 0, 2 * math.pi)
            ctx.stroke()
        ctx.restore()
        for c, wd, al in ((gctx, 8, 0.6 * a), (ctx, 2.6, 0.35 + 0.6 * a), (ctx, 0.9, 0.3 + 0.5 * a)):
            vg = cairo.LinearGradient(0, TOP, 0, BOT)
            cc = col if wd > 1 else tuple(v + (1 - v) * 0.6 for v in col)
            vg.add_color_stop_rgba(0, *cc, al * 0.6)
            vg.add_color_stop_rgba(1, *cc, al)
            c.set_source(vg)
            c.set_line_width(wd)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            tube_path(c, nm)
            c.stroke()
        for c, wd, al in ((gctx, 6, 0.6 * a), (ctx, 2.2, 0.4 + 0.6 * a)):     # boca do tubo (elipse)
            c.save()
            c.translate(WC[nm], TOP)
            c.scale(1, 0.12)
            c.arc(0, 0, HALF, 0, 2 * math.pi)
            c.restore()
            c.set_source_rgba(*col, al)
            c.set_line_width(wd)
            c.stroke()


THOUGHTS = [  # (início, duração, quem, texto)
    (2.2, 1.9, "FEAR", "they're right…"), (5.6, 1.8, "FEAR", "stay down…"), (16.6, 2.2, "FEAR", "help…"),
    (1.9, 1.9, "DISCIPLINE", "ONE MORE STEP."), (6.3, 1.7, "DISCIPLINE", "ONE MORE STEP."),
    (10.6, 1.8, "DISCIPLINE", "ONE MORE STEP."), (13.6, 1.0, "DISCIPLINE", "one… more…"),
    (DROP + 0.35, 2.0, "DISCIPLINE", "ONE MORE STEP."), (T_GIANT + 0.55, 1.4, "DISCIPLINE", "NOT TODAY."),
    (24.4, 1.5, "DISCIPLINE", "ONE MORE STEP."),
    (4.15, 1.8, "EGO", "I DON'T NEED|ANYONE"), (8.1, 1.5, "EGO", "LOOK AT ME"), (EGO_TOP0 + 0.05, 0.95, "EGO", "LOOK AT ME!"),
    (21.4, 1.4, "EGO", "WHATEVER."),
    (4.1, 2.0, "DRUGS", "just one more…"), (8.5, 1.9, "DRUGS", "just one more…"), (17.0, 1.8, "DRUGS", "come on…"), (D_STARS - 0.2, 2.6, "DRUGS", "so… dizzy…"),
]

LOLS = []
_r = random.Random(77)
_t = 2.5
while _t < T_EXIT - 0.5:
    LOLS.append((_t, _r.randrange(5), _r.choice(["LOL", "HAHA", "lmao", "LOSER", "LOL"])))
    _t += _r.uniform(1.0, 2.0)
LOLS += [(EGO_TOP0 + 0.2, 1, "LOL"), (EGO_TOP0 + 0.5, 2, "OMG"), (EGO_FALL + 0.05, 1, "HAHAHA"), (EGO_FALL + 0.2, 0, "LMAO")]


def thought_anchor(p):
    hx, hy = p["head"]
    return hx, hy - S.HEAD_R - 26


def window(t, t0, t1, fade=0.18):
    return min(ramp(t, t0, t0 + fade), 1 - ramp(t, t1 - fade, t1))


def camera(t):
    """(zoom, foco x, foco y): o foco fica no centro do ecrã."""
    if t < T_TITLE:                                   # colada à pedra do gancho
        x, y, _, _ = HOOK.pos(max(t, HOOK.t_rel))
        return 3.0, x, y + 40
    z, fx, fy = 1.0, W / 2, H / 2
    if t < 2.4:
        u1 = smooth(ramp(t, T_TITLE + 0.08, 1.4))     # zoom out 1: o poço do DRUGS inteiro em baixo
        z1, fx1, fy1 = lerp(3.0, 1.75, u1), lerp(HOOK.x1, WC["DRUGS"] - 60, u1), lerp(HOOK.y1 + 40, BOT - 290, u1)
        u2 = smooth(ramp(t, 1.65, 2.35))              # zoom out 2: os quatro
        z, fx, fy = lerp(z1, 1.0, u2), lerp(fx1, W / 2, u2), lerp(fy1, H / 2, u2)
    c = smooth(ramp(t, T_PAUSE0, DROP - 0.2)) * (1 - smooth(ramp(t, DROP - 0.16, DROP - 0.03)))
    if c > 0:
        z, fx, fy = lerp(z, 1.28, c), lerp(fx, 540, c), lerp(fy, 1180, c)
    g = smooth(ramp(t, T_GIANT, T_GIANT + 0.9)) * (1 - smooth(ramp(t, T_CRACK - 0.05, T_CRACK + 0.12)))
    if g > 0:                                         # a pedra gigante: aproxima-se da Discipline
        z, fx, fy = lerp(z, 1.35, g), lerp(fx, WC["DISCIPLINE"] - 40, g), lerp(fy, DTOP[N_BURST_END] - 60, g)
    d = smooth(ramp(t, D_TOP + 0.05, D_TOP + 0.55)) * (1 - smooth(ramp(t, 22.25, 22.8)))
    if d > 0:                                         # zoom no Drugs tonto
        hx, hy = drugs_pose(t)[0]["head"]
        z, fx, fy = lerp(z, 1.75, d), lerp(fx, hx - 30, d), lerp(fy, hy + 60, d)
    r = smooth(ramp(t, 25.3, 26.2)) * (1 - smooth(ramp(t, EGO_SHOW + 0.08, EGO_SHOW + 0.4)))
    if r > 0:                                         # corrida final: close só no Ego e na Discipline
        z, fx, fy = lerp(z, 1.9, r), lerp(fx, 515, r), lerp(fy, 650, r)
    f2 = smooth(ramp(t, EGO_FALL + 0.05, EGO_FALL + 0.4)) * (1 - smooth(ramp(t, T_EXIT + 0.05, T_EXIT + 0.5)))
    if f2 > 0:                                        # depois da queda do Ego: close na Discipline a sair
        z, fx, fy = lerp(z, 1.6, f2), lerp(fx, WC["DISCIPLINE"], f2), lerp(fy, 600, f2)
    e = smooth(ramp(t, T_EXIT + 0.1, DURATION))
    if e > 0:
        z, fx, fy = lerp(z, 1.1, e), lerp(fx, 540, e), lerp(fy, 900, e)
    hw, hh = W / (2 * z), H / (2 * z)                 # nunca mostrar fora do mundo
    return z, clamp(fx, hw, W - hw), clamp(fy, hh, H - hh)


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
    sheet_t = [0, 0.5, 1, 8, 13.8, 14.7, 22, 27.2, (NF - 1) / FPS]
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
        if s.from_pt is None:
            rels[s.gray].append((s.t_rel, s.dir))
    rels[GIANT.gray].append((GIANT.t_rel, GIANT.dir))

    bg = static_bg()
    title_a = fit_title([("WHO GETS ", (0.86, 0.86, 0.88), False), ("OUT?", GOLD, True)], 880, 92)
    title_b = fit_title([("WHICH ONE ARE ", (0.86, 0.86, 0.88), False), ("YOU?", GOLD, True)], 880, 86)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    scratch = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H))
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

        fear_v = 1 - 0.75 * ramp(t, 6.0, T_FEAR_END + 0.5)
        drugs_v = 1 - 0.85 * ramp(t, 3.0, 26.2)
        disc_v = 0.85 + 0.35 * ramp(t, DROP, DROP + 0.3) + 0.4 * endk
        levels = {"FEAR": fear_v, "EGO": 0.9 - 0.4 * ramp(t, EGO_FALL, EGO_FALL + 1.5),
                  "DISCIPLINE": min(1.0, disc_v), "DRUGS": drugs_v}
        levels = {k: v * (1 - 0.35 * quiet) for k, v in levels.items()}

        draw_sky(ctx, gctx, t, endk)
        draw_motes(ctx, gctx, t, 1 - 0.5 * quiet)
        if endk > 0:                                  # luz da saída (por trás de tudo)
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
            N.god_rays(ctx, gctx, lx, ly, endk * 1.2, t, LIGHT, n=22, length=1500)
        draw_tubes(ctx, gctx, t, levels)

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
        if T_ORB0 <= t < T_CATCH:
            orb = orb_free(t)
        ob = orb_bright(t)
        if orb is not None:
            draw_orb(ctx, gctx, orb[0], orb[1], t, ob)
        if t >= D_STARS:
            draw_stars(ctx, gctx, dp["head"], t, min(1.0, (t - D_STARS) / 0.25))
        disc, dlvl = disc_state(t)
        dglow = (1.0 + 0.6 * pulse * ramp(t, DROP, DROP + 0.1)) * levels["DISCIPLINE"]
        draw_char(ctx, gctx, disc, LIGHT if endk > 0.5 else COL["DISCIPLINE"], dglow + 0.5 * endk)

        # --- pedras: pousadas primeiro (de baixo para cima), depois as que caem
        falling = []
        for s in stones:
            ps = s.pos(t)
            if s.mode == "pile" and ps and not ps[3]:
                draw_stone(ctx, gctx, s, ps[0], ps[1], ps[2])
            elif ps and not (s.hook and t < T_TITLE):
                falling.append((s, ps))
            if tp < s.t_land <= t:                    # impacto
                if s.mode == "pile":
                    n_ = 40 if s.hook else 16
                    parts.emit(s.x1, s.y1 + s.h / 2, n_, vx=(-140, 140), vy=(-140, -20), life=(0.4, 0.9),
                               size=(1.5, 3.5), color=(0.6, 0.55, 0.7), g=200)
                else:
                    frags.emit(s.x1, s.y1, 14, vx=(-260, 260), vy=(-340, -60), life=(0.6, 1.1), size=(4, 9),
                               color=(0.52, 0.5, 0.6), g=1500, kind="rock")
                    parts.emit(s.x1, s.y1, 18, vx=(-160, 160), vy=(-160, 0), life=(0.4, 0.8), size=(1.5, 3.5),
                               color=(0.6, 0.58, 0.7), g=150)
            if s.contact and tp < s.tc <= t:
                parts.emit(s.contact[0], s.contact[1] + 14, 14, vx=(-140, 140), vy=(-110, 10), life=(0.3, 0.7),
                           size=(1.5, 3), color=(0.62, 0.6, 0.6), g=300)
        # pedra gigante: cai, fica nas mãos dela, racha e parte-se
        gp = GIANT.pos(t) if t < T_GIANT else None
        if gp:
            falling.append((GIANT, gp))
        if T_GIANT <= t < T_CRACK + 0.04:
            cx_ = disc["handL"][0] * 0.5 + disc["handR"][0] * 0.5
            crack = ramp(t, T_CRACK - 0.25, T_CRACK)
            jig = 2 * math.sin(t * 40) * squash(t)
            draw_stone(ctx, gctx, GIANT, cx_ + jig, giant_hold_y(t), 0.02 * math.sin(t * 9), crack=crack)
        if tp < T_GIANT <= t:
            parts.emit(WC["DISCIPLINE"], giant_hold_y(t), 40, vx=(-220, 220), vy=(-160, 40), life=(0.4, 0.9),
                       size=(1.5, 3.5), color=(0.65, 0.62, 0.7), g=300)
        if tp < T_CRACK <= t:
            parts.emit(WC["DISCIPLINE"], giant_hold_y(t), 70, vx=(-500, 500), vy=(-500, 100), life=(0.4, 1.0),
                       size=(1.2, 3), color=LIGHT, g=600, kind="spark")
        for s, ps in falling:
            if ps[3] and t >= DROP and (not s.contact or t < s.tc):     # rasto das pedras rápidas
                for c, wd, al in ((gctx, 10, 0.25), (ctx, 3, 0.18)):
                    lg = cairo.LinearGradient(0, ps[1] - 140, 0, ps[1])
                    lg.add_color_stop_rgba(0, 0.75, 0.7, 0.9, 0)
                    lg.add_color_stop_rgba(1, 0.75, 0.7, 0.9, al)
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
        if mode in ("slip", "slip2") or (mode == "fall" and t < 10.15):
            hy = ep["handL"][1]
            parts.emit(EGO_XW + 2, hy, 3, vx=(10, 140), vy=(-160, 40), life=(0.2, 0.45), size=(1, 2.2),
                       color=COL["EGO"], g=600, kind="spark")
        if orb is not None and ob > 0.1 and rnd.random() < 0.5 * ob:
            parts.emit(orb[0], orb[1], 1, vx=(-30, 30), vy=(-50, -10), life=(0.6, 1.2), size=(1.2, 2.4),
                       color=COL["DRUGS"], g=-20, kind="ember")
        if tp < EGO_FALL <= t:
            parts.emit(EGO_STAND_X, BOT - 10, 40, vx=(-200, 200), vy=(-220, -20), life=(0.4, 0.9),
                       size=(1.5, 3.5), color=COL["EGO"], g=500, kind="spark")
        if abs(t - T_EXIT) < dt / 2:
            parts.emit(WC["DISCIPLINE"], TOP - 20, 120, vx=(-700, 700), vy=(-800, 100), life=(0.6, 1.6),
                       size=(1.5, 3.5), color=LIGHT, g=500, kind="spark")
        if t > T_EXIT and rnd.random() < 0.9:
            parts.emit(rnd.uniform(400, 860), TOP - rnd.uniform(0, 40), 1, vx=(-40, 40), vy=(-120, -40),
                       life=(0.8, 1.6), size=(1.4, 3), color=LIGHT, g=-20, kind="ember")
        ps_dt = dt * (1 - 0.6 * quiet)
        parts.step(ps_dt)
        frags.step(ps_dt, ground=lambda x: floor_at(x, t))
        parts.draw(ctx, gctx)
        frags.draw(ctx, gctx)

        # --- os outros: fila de trás (pequena, escura) e da frente, a filmar com telemóveis
        gray_a = 1 - 0.6 * ramp(t, T_EXIT, T_EXIT + 0.6)
        show = window(t, EGO_TOP0, EGO_FALL + 0.4, 0.05)
        for j, bx in enumerate(BX):
            gp_, (ph_, df_) = gray_pose(bx, TOP - 46, t, [], 0.55, j + 10)
            S.draw_figure(ctx, gp_, color=(0.30, 0.30, 0.36), glow=None, alpha=0.8 * gray_a, width=3.0 * K * 0.55,
                          core=0.1)
            fl_ = show * max(0.0, math.sin(t * 9 + j * 1.7)) ** 8
            draw_phone(ctx, gctx, ph_, df_, 0.55 * 1.5, t, 0.8 * gray_a, j + 10, fl_)
        for i, gx in enumerate(GX):
            gp_, (ph_, df_) = gray_pose(gx, TOP, t, rels[i], GRAY_SC, i)
            S.draw_figure(ctx, gp_, color=GRAY, glow=(*GRAY, 0.25), gctx=gctx, alpha=gray_a,
                          width=3.0 * K * GRAY_SC, core=0.15)
            fl_ = show * max(0.0, math.sin(t * 7 + i * 2.3)) ** 8
            draw_phone(ctx, gctx, ph_, df_, GRAY_SC * 1.5, t, gray_a, i, fl_)
        for t0, gi, txt in LOLS:                      # "LOL" a subir
            age = t - t0
            if 0 <= age < 1.1:
                a = min(1, age / 0.1) * (1 - ramp(age, 0.6, 1.1)) * gray_a
                draw_text(ctx, txt, GX[gi], TOP - 160 - 50 * age, 20, (0.85, 0.85, 0.92, a), 2, "center", font=THIN)
        if T_EXIT <= t < T_EXIT + 1.0:
            N.shockwave(ctx, gctx, WC["DISCIPLINE"], TOP, (t - T_EXIT) / 1.0, LIGHT, 0.9)

        # --- nomes por cima dos poços
        for nm in NAMES:
            a = 1.0 if nm == "DISCIPLINE" else 1 - 0.5 * ramp(t, T_EXIT, T_EXIT + 0.8)
            _neon_thought(ctx, gctx, nm, WC[nm], TOP - 16, 0.0, 1.0, 25, COL[nm], a, 0.0, trnd, False)

        # --- pensamentos
        for t0, dur, who, txt in THOUGHTS:
            age = t - t0
            if not 0 <= age < dur:
                continue
            p = {"FEAR": fp, "EGO": ep, "DRUGS": dp, "DISCIPLINE": disc}[who]
            if who == "FEAR" and fh:
                x, y = fh[1][0], fh[1][1] - 30
            else:
                x, y = thought_anchor(p)
            if who == "DISCIPLINE" and T_GIANT <= t < T_CRACK:
                y = giant_hold_y(t) - 52
            a = min(1, age / 0.15) * (1 - ramp(age, dur - 0.3, dur))
            lines_t = txt.split("|")
            lines_t = [ln.upper() for ln in lines_t]
            size = 36 if (who == "DISCIPLINE" and t >= DROP) or txt.endswith("!") else 31
            if txt.startswith("one…"):
                a *= 0.6
            sc = N.pop(age, 0.3)
            wmax = max(text_width(ctx, ln, size, 2.4) for ln in lines_t)
            x = clamp(x, 30 + wmax / 2, TEXT_MAX_X - wmax / 2)
            y = min(y, BOT - 60) - (len(lines_t) - 1) * size
            for j, ln in enumerate(lines_t):
                _neon_thought(ctx, gctx, ln, x, y + j * size * 1.1, 0.0, sc, size, COL[who], a,
                              0.5 * pulse, trnd, who == "FEAR")

        add_glow_hq(surf, glow, gain=(1.05 + 0.4 * pulse) * (1 - 0.3 * quiet), seed=f)

        # --- câmara
        z, fx_, fy_ = camera(t)
        _, _, fy2 = camera(t + dt)
        vel = abs(fy2 - fy_) * z if t + dt < T_TITLE else 0.0
        shake, punch, flash = 0.0, 0.0, None
        for t0, s_amp, p_amp, fl in ((T_TITLE, 16, 0.0, (1, 1, 1, 0.12)), (DROP, 16, 0.07, (1, 1, 1, 0.16)),
                                     (T_GIANT, 22, 0.05, None), (T_CRACK, 18, 0.08, (*LIGHT, 0.25)),
                                     (EGO_FALL, 10, 0.02, None), (T_EXIT, 20, 0.09, (*LIGHT, 0.45))):
            if t >= t0:
                e = math.exp(-(t - t0) * 9)
                shake = max(shake, s_amp * e)
                punch = max(punch, p_amp * math.exp(-(t - t0) * 6))
                if fl and t - t0 < 0.6:
                    flash = (fl[:3], fl[3] * math.exp(-(t - t0) * 7))
        if DROP <= t < T_EXIT and not (T_GIANT <= t < T_CRACK):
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
        if vel > 4:                                   # motion blur vertical + riscos de velocidade
            vblur(final, min(150, vel * 0.9))
            k = clamp(vel / 80)
            for x, ph, ln, wd in lines:
                y = ((ph - t * 3.2) % 1) * (H + ln) - ln
                lg = cairo.LinearGradient(0, y, 0, y + ln)
                lg.add_color_stop_rgba(0, 1, 1, 1, 0)
                lg.add_color_stop_rgba(0.5, 0.9, 0.92, 1, 0.2 * k)
                lg.add_color_stop_rgba(1, 1, 1, 1, 0)
                fctx.set_source(lg)
                fctx.rectangle(x, y, wd, ln)
                fctx.fill()
        if t < T_TITLE:                               # a pedra do gancho, nítida e grande, por cima do blur
            hx, hy, ha, _ = HOOK.pos(max(t, HOOK.t_rel))
            sxp, syp = W / 2 + (hx - fx_) * z + sx, H / 2 + (hy - fy_) * z + sy
            rg = cairo.RadialGradient(sxp, syp, 0, sxp, syp, 420)
            rg.add_color_stop_rgba(0, 0.85, 0.3, 1.0, 0.22)
            rg.add_color_stop_rgba(1, 0.85, 0.3, 1.0, 0)
            fctx.set_source(rg)
            fctx.paint()
            fctx.save()
            fctx.translate(sxp, syp)
            fctx.scale(z, z)
            draw_stone(fctx, scratch, HOOK, 0, 0, ha, falling=True)
            fctx.restore()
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
            pth = os.path.join(os.path.dirname(args.sheet), f"_sheet_{f:03d}.png")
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


STONES_D = [Stone("DISCIPLINE", k, tl, "pile", slot=k) for k, tl in enumerate(DISC_T)]   # posições provisórias
STONES = build_stones()
STONES_D = [s for s in STONES if s.well == "DISCIPLINE"]
HOOK = [s for s in STONES if s.hook][0]
HOOK.t_rel = -0.12                    # já a cair no frame 0
HOOK.tau = HOOK.tc - HOOK.t_rel
HOOK.g = 2 * (HOOK.y1 - HOOK.y0 - HOOK.v0 * HOOK.tau) / HOOK.tau ** 2
GIANT = Stone("DISCIPLINE", 77, T_GIANT, "shatter", txt="YOU'LL NEVER|MAKE IT", h=64,
              y1=DTOP[N_BURST_END] - 205, x1=WC["DISCIPLINE"])
GIANT.w = 2 * HALF - 6
GIANT.size = 19.0


if __name__ == "__main__":
    main()
