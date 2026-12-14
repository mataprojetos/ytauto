"""Stickman #018 · "YOU VS. THE WALLS" — série "YOU vs." (#005 crowd, #015 scale, #016 boulder, #017 chains).

Vista de FRENTE: YOU (branco) no centro, de braços abertos, a travar DUAS PAREDES de tijolos néon que deslizam para
dentro. Os inimigos empurram-nas por FORA (Stress e Deadlines à direita, Bills e Expectations à esquerda) e deixam
marcas de mãos néon da sua cor na parede; fissuras a espalhar. O medidor "SPACE LEFT" (no topo, com cota ◀▶
entre as paredes) desce em tempo real desde o frame 0. Loop aberto: uma racha DOURADA na parede esquerda, desde o
DAY 1, com um fio de luz; cresce devagar e é por aí que a parede rebenta no fim.
Os aliados entram por CIMA e prendem-se EM X entre as paredes, por cima do YOU (mãos e pés nas paredes, como numa
chaminé): Motivation ajuda e desfaz-se em luz; DROP 17,00 s: Discipline desce num raio dourado, as paredes param
em seco e o medidor congela (0.31 m) a dourado; Obsession no regresso do baixo depois do mini-break da música
(20,72 s) e o medidor começa a subir; PUSH batida a batida; DAY 365 a parede esquerda rebenta pela racha em tijolos
de luz, os inimigos caem para trás e a câmara recua para um espaço dourado imenso: "ROOM TO GROW." (o espaço entre
as letras cresce), "SPACE LEFT ∞" e corte seco.
Guião de cor: frio até ~8 s; 8–17 s cada vez mais vermelho e dessaturado, vinheta a apertar e batimento cardíaco
(vinheta + ECG discreto) a acelerar; 14–16,8 s quase silêncio visual, batimento a abrandar; drop branco->ouro.
Câmara: push-in lento e contínuo; na crise aperta no YOU com dutch tilt; recua de golpe 0,14 s antes do drop e dá
um murro de zoom no impacto; PUSH avança um pouco por batida; no fim recua para o plano geral dourado.

Calibração (vista de frente, braços de boneco curtos): o X dos aliados só se lê com a fenda entre ~88 e ~125 px,
por isso as paredes param aos 88 px (0.31 m) e o PUSH abre até ~124 px; o medidor (metros da história) e a fenda
(px) são duas curvas com as mesmas chaves de tempo.

Sem música no ficheiro final (só efeitos sonoros mínimos, `lib/sfx.py`); há também versão muda. Pré-visualização
com a Stakillaz a começar aos 3,97 s (drop da música 20,97 -> 17,00 s do vídeo; 129,2 BPM).

    python3 stickman/videos/018_walls.py                       # -> out/walls_v1*.mp4 + folha (4 processos)
    python3 stickman/videos/018_walls.py --frames 0,17 --dump /tmp/f
"""
import argparse
import math
import multiprocessing as mp
import os
import random
import subprocess
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import FPS, H, W, Writer, clamp, draw_text, ensure_font, lerp, pchip, ramp, smooth  # noqa: E402
from lib.fx import Particles, add_glow_hq, add_grain  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon as N  # noqa: E402
from lib import walls as WL  # noqa: E402
from lib.scale import strain_marks  # noqa: E402
from lib.beats import BeatSync  # noqa: E402

S.set_scale(1.35)
K = S.K

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "walls_v1"
OUT_DIR = os.path.join(ROOT, "out")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")    # SEMPRE a do Stakillaz (pedido do dono)
MUSIC_DROP, MUSIC_BPM = 20.97, 129.2
HANDLE = "@ThePsychArena"

DURATION = 30.0
DROP = 17.00
NF = int(DURATION * FPS)
P = 60.0 / MUSIC_BPM


def snap(t):
    return DROP + round((t - DROP) / P) * P


# ---------- layout (mundo) ----------
CX = W / 2
FLOOR = 1420
WALL_W, WALL_TOP = 150, 230
AM = 1.5                                    # braços do YOU (vista de frente, a travar paredes)
ARM_ALLY = 1.45
REACH = 73                                  # anca de quem empurra -> superfície (#005 à escala 1,35)
HAND_Y = FLOOR - 93
SLOT1 = 1200                                # anca do aliado em X logo acima do YOU
SLOT2 = 1005                                # anca da Obsession (por cima da Discipline)
TITLE_Y = 330
TEXT_X0, TEXT_X1 = 60, 880                  # zona do texto NO ECRÃ (fora da coluna dos botões)
METER_Y, DIM_Y = 540, 578
ECG_Y, ECG_X0, ECG_X1 = 1505, 200, 880

T_STRESS, T_MOT, T_BILLS, T_MOTGO = snap(3.0), snap(5.0), snap(6.8), snap(9.0)
T_DEAD, T_EXP, T_QUIT = snap(11.0), snap(12.9), snap(14.2)
T_OBS = snap(20.7)                          # regresso do baixo depois do mini-break da música (20,2–20,7 s)
T_PUSH, T_WIN, T_END = snap(24.0), snap(27.1), snap(28.1)
T_DARK = DROP - 0.45
FALL = 0.14                                 # queda do aliado (raio) antes do impacto
FALL_M = 0.30                               # a Motivation cai mais devagar (sem raio)
N_PUSH = max(1, round((T_WIN - T_PUSH) / P))

WHITE = N.WHITE
GOLD = (1.0, 0.80, 0.34)
GOLD_HOT = N.WD_GOLD_HOT
COL = {"YOU": WHITE, "STRESS": N.WD_STRESS, "BILLS": (0.28, 1.0, 0.48), "DEADLINES": (1.0, 0.52, 0.10),
       "EXPECTATIONS": (1.0, 0.38, 0.74), "MOTIVATION": N.WD_MOT_BLUE, "DISCIPLINE": N.WD_GOLD,
       "OBSESSION": GOLD_HOT}

STAGES = [(0.0, "YOU VS. THE WALLS.", 1), (T_STRESS, "STRESS JOINS.", 7), (T_MOT, "MOTIVATION HELPS.", 14),
          (T_BILLS, "BILLS JOIN.", 30), (T_MOTGO, "MOTIVATION LETS GO.", 45), (T_DEAD, "DEADLINES JOIN.", 60),
          (T_EXP, "EXPECTATIONS JOIN.", 90), (T_QUIT, "ONE STEP FROM QUITTING.", 120),
          (DROP, "THEN DISCIPLINE SHOWS UP.", 150), (T_OBS, "OBSESSION JOINS.", 200), (T_PUSH, "PUSH.", 300),
          (T_WIN, "THE WALLS BREAK.", 365), (T_END, "ROOM TO GROW.", 365)]

# inimigos: (lado, posição na fila, entrada)
ENEMIES = {"STRESS": (1, 0, T_STRESS), "BILLS": (-1, 0, T_BILLS), "DEADLINES": (1, 1, T_DEAD),
           "EXPECTATIONS": (-1, 1, T_EXP)}
ENTRY = 0.55

THOUGHTS = [(T_STRESS + 0.45, "YOU", "breathe..."), (T_MOT + 0.35, "MOTIVATION", "we got this!"),
            (T_BILLS + 0.45, "BILLS", "pay me."), (T_MOTGO + 0.05, "MOTIVATION", "I'm done."),
            (T_DEAD + 0.45, "DEADLINES", "tick tock."), (T_EXP + 0.45, "EXPECTATIONS", "be perfect."),
            (T_QUIT + 0.3, "YOU", "I can't..."), (15.95, "STRESS", "give up."),
            (DROP + 0.35, "DISCIPLINE", "I've got you."), (DROP + 1.05, "STRESS", "what?!"),
            (T_OBS + 0.35, "OBSESSION", "make room."), (T_PUSH + 1.0, "EXPECTATIONS", "no... no!")]
TH_DUR = 1.7
TH_LEN = {"I can't...": 1.55, "give up.": 0.95}      # na crise não se atropelam e nada fica por cima do drop

# ---------- o placar: fenda entre as paredes (px) e medidor (metros da história), mesmas chaves ----------
T_CATCH = 0.45                              # o YOU segura as paredes que vinham depressa
KEYT = [0.0, T_CATCH, 1.25, 2.2, T_STRESS, T_STRESS + 0.5, T_MOT, T_MOT + 0.7, T_BILLS, T_BILLS + 0.5, T_MOTGO,
        T_MOTGO + 0.75, T_DEAD, T_DEAD + 0.5, T_EXP, T_EXP + 0.5, T_QUIT, 15.5, 16.8, DROP, T_OBS, T_OBS + 1.2,
        T_PUSH]
GAPS = [172, 158, 153, 150, 148, 133, 119, 124, 123, 112, 108, 100, 98, 94, 92.5, 90.5, 90, 89, 88.3, 88, 88, 92,
        97]
METS = [2.00, 1.79, 1.69, 1.62, 1.58, 1.24, 1.06, 1.17, 1.15, 0.90, 0.82, 0.64, 0.60, 0.50, 0.47, 0.40, 0.38,
        0.345, 0.315, 0.31, 0.31, 0.42, 0.55]
G_KEYS = pchip(list(zip(KEYT, GAPS)))
M_KEYS = pchip(list(zip(KEYT, METS)))
G_PUSH_END, M_PUSH_END = 124.0, 1.60
JOLTS = [(T_STRESS, 1), (T_BILLS, -1), (T_DEAD, 1), (T_EXP, -1)]      # (instante, lado que empurra)

# batimentos (visual + som): de 2 em 2 batidas, depois a cada batida, depois a abrandar e a parar antes do drop
HB = [8.176, 9.105, 10.034, T_DEAD, T_DEAD + P, T_DEAD + 2 * P, T_DEAD + 3 * P, T_EXP, T_EXP + P, T_EXP + 2 * P,
      T_QUIT, 14.86, 15.63, 16.45]
HB_AMP = [0.55, 0.6, 0.65, 0.8, 0.85, 0.9, 0.95, 1.0, 1.0, 1.0, 0.95, 0.8, 0.62, 0.42]
BEATS_ECG = WL.heartbeats(HB, HB_AMP) + [(DROP, 2.3)]

CRACK_U, CRACK_Y = 0.47 * WALL_W, FLOOR - 330
GOLD_G = pchip([(0.0, 0.10), (8.0, 0.17), (16.8, 0.28), (DROP, 0.34), (T_OBS, 0.40), (T_PUSH, 0.52)])

LEFT = WL.Wall(-1, WALL_W, WALL_TOP, FLOOR, seed=3)
RIGHT = WL.Wall(1, WALL_W, WALL_TOP, FLOOR, seed=4)
GCRACK = WL.GoldCrack(CRACK_U, CRACK_Y, seed=21, wmax=WALL_W)
# fissuras de pressão: nascem junto às mãos de cada inimigo (aresta exterior) e crescem para dentro
PCRACKS = {"STRESS": [WL.CrackTree(WALL_W - 6, HAND_Y - 20, math.pi + 0.35, 120, 31),
                      WL.CrackTree(WALL_W - 6, HAND_Y + 25, math.pi - 0.2, 90, 32)],
           "BILLS": [WL.CrackTree(WALL_W - 6, HAND_Y - 30, math.pi - 0.4, 115, 33),
                     WL.CrackTree(WALL_W - 6, HAND_Y + 18, math.pi + 0.25, 85, 34)],
           "DEADLINES": [WL.CrackTree(WALL_W - 6, HAND_Y - 130, math.pi + 0.5, 130, 35)],
           "EXPECTATIONS": [WL.CrackTree(WALL_W - 6, HAND_Y - 150, math.pi - 0.45, 125, 36)]}
# marcas de mãos: (u, y, atraso) na face da parede de cada inimigo (o 2.º da fila marca mais acima)
PRINTS = {0: [(WALL_W - 28, HAND_Y - 14, 0.0), (WALL_W - 34, HAND_Y + 24, 0.0), (WALL_W - 52, HAND_Y - 62, 3 * P),
              (WALL_W - 44, HAND_Y + 64, 6 * P)],
          1: [(WALL_W - 60, HAND_Y - 110, 0.0), (WALL_W - 38, HAND_Y - 150, 0.0), (WALL_W - 78, HAND_Y - 196, 3 * P)]}


def push_frac(t):
    v = (min(t, T_WIN) - T_PUSH) / P
    k = int(v)
    return min(N_PUSH, k + smooth((v - k) / 0.22)) / N_PUSH


def meter_value(t):
    if t < T_PUSH:
        return M_KEYS(t)
    return lerp(M_KEYS(T_PUSH), M_PUSH_END, push_frac(t))


def gap_base(t):
    if t < T_PUSH:
        return G_KEYS(t)
    return lerp(G_KEYS(T_PUSH), G_PUSH_END, push_frac(t))


def gap_at(t):
    t = min(t, T_WIN - 1e-3)
    g = gap_base(t)
    for t0, s in JOLTS:                                   # murro para dentro e ressalto
        d = t - t0
        if 0 <= d < 1.2:
            g -= 7.0 * math.exp(-d * 6) * math.sin(2 * math.pi * 2.2 * d)
    for t0, a in ((T_MOT, 4.0), (DROP, 4.5), (T_OBS, 4.0)):          # ajuda: empurrão para fora
        d = t - t0
        if 0 <= d < 0.8:
            g += a * math.exp(-d * 9) * math.sin(2 * math.pi * 3.0 * d)
    if T_PUSH <= t:                                       # PUSH: um coice para fora em cada batida
        d = (t - T_PUSH) % P
        g += 8.0 * math.exp(-d * 8)
    return g


def center_at(t):
    """O centro do espaço desvia-se um pouco para longe de quem acabou de empurrar e volta ao meio."""
    c = CX
    for t0, s in JOLTS:
        if t >= t0:
            d = t - t0
            c -= s * 6.0 * (smooth(d / 0.3) - smooth((d - 0.3) / 1.4))
    return c


def gold_growth(t):
    if t < T_PUSH:
        return GOLD_G(t)
    return lerp(GOLD_G(T_PUSH), 1.0, push_frac(t))


def walls_at(t):
    t = min(t, T_WIN - 1e-3)
    g, c = gap_at(t), center_at(t)
    return c - g / 2, c + g / 2


# ---------- tempo de cor ----------
def red_k(t):
    return ramp(t, 8.0, T_QUIT) * (1 - ramp(t, DROP - 0.02, DROP))


def quiet_k(t):
    return ramp(t, T_QUIT, T_QUIT + 0.6) * (1 - ramp(t, DROP - 0.02, DROP))


def warm_k(t):
    return ramp(t, DROP, DROP + 0.25)


def end_k(t):
    return ramp(t, T_WIN + 0.05, T_WIN + 0.9)


def hb_pulse(t):
    v = 0.0
    for b, a in zip(HB, HB_AMP):
        d = t - b
        if 0 <= d < 0.6:
            v = max(v, a * (math.exp(-d * 9) + 0.55 * math.exp(-max(0.0, d - 0.15) * 11) * (d > 0.15)))
    return v


def wall_col(t):
    cold, red, warm = (0.56, 0.68, 0.98), (0.80, 0.36, 0.40), (0.66, 0.60, 0.56)
    c = tuple(lerp(a, b, red_k(t)) for a, b in zip(cold, red))
    return tuple(lerp(a, b, warm_k(t)) for a, b in zip(c, warm))


def slit_col(t):
    cold, red = (0.70, 0.82, 1.0), (1.0, 0.36, 0.32)
    c = tuple(lerp(a, b, red_k(t)) for a, b in zip(cold, red))
    return tuple(lerp(a, b, warm_k(t)) for a, b in zip(c, GOLD))


# ---------- câmara ----------
def camera(t):
    """(zoom, foco no mundo, ponto do ecrã onde fica o foco, rotação)."""
    z = lerp(1.04, 1.13, smooth(clamp(t / 13.4)))
    f = [CX, 1160.0]
    a = [CX, 1150.0]
    rot = 0.0
    if t < DROP - FALL:
        c = 1 - (1 - clamp((t - 13.4) / 3.3)) ** 2.2 if t > 13.4 else 0.0     # aperta depressa no início da crise
        z = lerp(z, 1.85, c)
        f = [CX, lerp(1160, 1300, c)]
        a = [CX, lerp(1150, 1030, c)]
        rot = math.radians(-3.6) * smooth(ramp(t, T_QUIT, 16.6)) + math.radians(0.45) * math.sin(t * 0.9) * c
    elif t < T_WIN:
        k1 = smooth(ramp(t, T_OBS - 0.2, T_OBS + 0.8))
        z = lerp(1.21, 1.13, k1)
        f = [CX, lerp(1195, 1110, k1)]
        a = [CX, lerp(1150, 1110, k1)]
        if t >= T_PUSH:
            z *= 1 + 0.011 * N_PUSH * push_frac(t)
    else:
        u = smooth(ramp(t, T_WIN + 0.15, T_WIN + 1.35))
        zp = 1.13 * (1 + 0.011 * N_PUSH)
        z = lerp(zp, 1.0, u) * (1 + 0.012 * smooth(ramp(t, T_WIN + 1.35, DURATION)))
        f = [CX, lerp(1110, 1150, u)]
        a = [CX, lerp(1110, 1150, u)]
    f[0] = clamp(f[0], a[0] / z, W - (W - a[0]) / z)
    f[1] = clamp(f[1], a[1] / z, H - (H - a[1]) / z)
    return z, f, a, rot


IMPACTS = [(DROP, N.WD_GOLD, 1.0, SLOT1, "DISCIPLINE"), (T_OBS, GOLD_HOT, 0.75, SLOT2, "OBSESSION")]


def shake(t, rnd, beat_k):
    k = 0.0
    if t < DROP - 0.5:                                    # roncar das paredes a arrastar
        v = abs(gap_at(t) - gap_at(max(0.0, t - 1 / FPS))) * FPS
        k = 0.5 + min(3.0, 0.09 * v)
    if T_CATCH <= t < T_CATCH + 0.3:
        k = max(k, 5 * (1 - (t - T_CATCH) / 0.3))
    for t0, s in JOLTS:
        if t0 <= t < t0 + 0.3:
            k = max(k, 6 * (1 - (t - t0) / 0.3))
    if T_QUIT <= t < DROP - FALL:
        k = max(k, 1.2 * quiet_k(t))
    for t0, _, s, _, _ in IMPACTS:
        if t0 <= t < t0 + 0.45:
            k = max(k, 14 * s * (1 - (t - t0) / 0.45))
    if T_PUSH <= t < T_WIN:
        v = (t - T_PUSH) / P
        k = max(k, 1.5 + 6 * math.exp(-(v - int(v)) * P * 14))
    if T_WIN <= t < T_WIN + 0.6:
        k = max(k, 16 * (1 - (t - T_WIN) / 0.6))
    k = max(k, beat_k)
    return (rnd.uniform(-k, k), rnd.uniform(-k, k)) if k else (0.0, 0.0)


# ---------- poses ----------
SQ = pchip([(0.0, 0.12), (T_CATCH, 0.34), (1.2, 0.24), (2.6, 0.14), (T_STRESS + 0.4, 0.26), (T_MOT + 0.6, 0.12), (T_BILLS, 0.14),
            (T_BILLS + 0.4, 0.24), (T_MOTGO + 0.6, 0.32), (T_DEAD + 0.5, 0.38), (T_EXP + 0.5, 0.45),
            (T_QUIT + 0.6, 0.62), (16.8, 0.72), (DROP, 0.72), (DROP + 0.4, 0.74), (DROP + 1.4, 0.22),
            (T_PUSH, 0.2)])


def you_pose(t, l_in, r_in, prnd):
    c = (l_in + r_in) / 2
    if t < T_PUSH:
        sq = SQ(t)
    elif t < T_WIN:
        v = (t - T_PUSH) / P
        sq = 0.16 + 0.22 * math.exp(-(v - int(v)) * 5)
    else:
        sq = 0.16
    drop_head = ramp(t, T_QUIT + 0.3, 16.2) * (1 - ramp(t, DROP + 0.45, DROP + 1.0))
    g = r_in - l_in
    stance = clamp((g - 18) / 4.2, 9, 16)
    amp = 0.6 + 1.6 * red_k(t) + 1.6 * quiet_k(t)
    if t >= DROP:
        amp = 1.2 + 1.5 * math.exp(-(t - DROP) * 2)
    if T_PUSH <= t < T_WIN:
        v = (t - T_PUSH) / P
        amp = 1.4 + 3 * math.exp(-(v - int(v)) * 6)
    hip_y = FLOOR - (50 - 20 * sq) * K
    hand_y = hip_y - S.TORSO * (1 - 0.08 * sq) - 1 + 18 * ramp(t, T_EXP, T_QUIT + 0.6) * (1 - ramp(t, DROP + 0.4, DROP + 1.4))
    jl = (prnd.uniform(-amp, amp) * 0.3, prnd.uniform(-amp, amp))
    jr = (prnd.uniform(-amp, amp) * 0.3, prnd.uniform(-amp, amp))
    hl = (l_in + 1.5 + jl[0], hand_y + jl[1])
    hr = (r_in - 1.5 + jr[0], hand_y + jr[1])
    p = WL.front_brace_pose(FLOOR, c + prnd.uniform(-amp, amp) * 0.35, hl, hr, sq, AM, stance, drop_head)
    if t < T_WIN:
        return p, amp
    u = smooth(ramp(t, T_WIN + 0.02, T_WIN + 0.4))
    breath = 0.5 + 0.5 * math.sin((t - T_WIN) * 2.6)
    op = WL.open_arms_pose(FLOOR, CX, t, 1.32, breath * ramp(t, T_WIN + 0.8, T_WIN + 1.4), 57)
    return S.blend(p, op, u), 0.0


def ally_pose(t, name, l_in, r_in):
    """Devolve (pose, alfa) ou (None, 0). Em X entre as paredes, por cima do YOU."""
    c = (l_in + r_in) / 2
    hg = (r_in - l_in) / 2 - 1.0
    if name == "MOTIVATION":
        if t < T_MOT - FALL_M or t > T_MOTGO + 0.85:
            return None, 0
        if t < T_MOT:
            u = clamp((t - (T_MOT - FALL_M)) / FALL_M)
            return WL.xbrace_pose(c, SLOT1 - 1300 * (1 - u) ** 2, hg, ARM_ALLY, 0.96, 0.05), 1.0
        if t < T_MOTGO:
            bounce = 8 * math.exp(-(t - T_MOT) * 9) * math.cos((t - T_MOT) * 30)
            return WL.xbrace_pose(c, SLOT1 + bounce, hg, ARM_ALLY, 0.96, 1.0), 1.0
        d = t - T_MOTGO                                   # larga: escorrega e desfaz-se em luz azul
        sp = lerp(1.0, 0.35, smooth(d / 0.25))
        y = SLOT1 + 120 * max(0.0, d - 0.12) ** 2
        return WL.xbrace_pose(c, y, hg, ARM_ALLY, 0.96, sp), 1 - ramp(d, 0.25, 0.8)
    t_hit, slot = (DROP, SLOT1) if name == "DISCIPLINE" else (T_OBS, SLOT2)
    if t < t_hit - FALL:
        return None, 0
    if t < t_hit:
        u = clamp((t - (t_hit - FALL)) / FALL)
        return WL.xbrace_pose(c, slot - 1500 * (1 - u) ** 2, hg, ARM_ALLY, 0.96, 0.0), 1.0
    reach = 0.96
    if T_PUSH <= t < T_WIN:                               # flete e estica em cada batida (é assim que empurram)
        v = (t - T_PUSH) / P + (0.0 if name == "DISCIPLINE" else 0.5)
        reach = 0.90 + 0.07 * math.exp(-(v - math.floor(v)) * 6)
    age = t - t_hit
    if t < T_WIN:
        bounce = 9 * math.exp(-age * 10) * math.cos(age * 32)
        return WL.xbrace_pose(c, slot + bounce, hg, ARM_ALLY, reach, 1.0), 1.0
    # as paredes rebentam: largam e caem de pé no chão, ao lado do YOU, de braços no ar
    side = -1 if name == "DISCIPLINE" else 1
    l0, r0 = walls_at(T_WIN)
    x_brace = (l0 + r0) / 2
    hg0 = (r0 - l0) / 2 - 1.0
    start = WL.xbrace_pose(x_brace, slot, hg0, ARM_ALLY, 0.96, 1.0)
    d = t - T_WIN - (0.0 if name == "DISCIPLINE" else 0.05)
    if d < 0:
        return start, 1.0
    stand_hip = FLOOR - 50 * K
    t_fall = math.sqrt(2 * (stand_hip - slot) / 2600.0)
    x_land = CX + side * 150
    if d < t_fall:
        u = d / t_fall
        y = slot + 0.5 * 2600 * d * d
        x = lerp(x_brace, x_land, smooth(u))
        return WL.xbrace_pose(x, y, hg0, ARM_ALLY, 0.96, lerp(1.0, 0.25, smooth(u * 1.5))), 1.0
    land = d - t_fall
    crouch = S.offset(N.front_stand(FLOOR, x_land, "down"), 0, 14 * K * math.exp(-land * 7))
    up = N.front_stand(FLOOR, x_land, "up", t + side)
    calm = N.front_stand(FLOOR, x_land, "down")
    p = S.blend(crouch, up, smooth(ramp(land, 0.12, 0.45)))
    return S.blend(p, calm, smooth(ramp(t, T_END + 0.1, T_END + 0.6))), 1.0


def enemy_push(t, name, l_in, r_in, front):
    """Pose a empurrar (sem queda). Empurram a face EXTERIOR da parede; o 2.º empurra as costas do 1.º."""
    side, slot, t_in = ENEMIES[name]
    flat = lambda x: FLOOR                                # noqa: E731
    l_out, r_out = l_in - WALL_W, r_in + WALL_W
    if slot == 0:
        tx, ty = (r_out if side > 0 else l_out), HAND_Y
    else:
        tx, ty = front["hip"][0] + side * 10, lerp(front["hip"][1], front["neck"][1], 0.55)
    slot_x = tx + side * REACH
    u = clamp((t - (t_in - ENTRY)) / ENTRY)
    x = lerp(slot_x + side * 520, slot_x, 1 - (1 - u) ** 3)
    run = 1 - u
    lean = 44 + 4 * ramp(t, T_EXP, T_QUIT + 0.5) + 6 * warm_k(t)
    if T_PUSH <= t < T_WIN:                               # cada batida do PUSH empurra-os um passo atrás
        d = (t - T_PUSH) % P
        lean -= 9 * math.exp(-d * 8)
    spd = 0.8 + 1.4 * run + 0.9 * warm_k(t)
    ph = 2 * math.pi * spd * min(t, T_WIN) + 2 * slot + (1.3 if side < 0 else 0)
    stride = 8 + 10 * run + 5 * warm_k(t)
    if side > 0:
        return N.push_left(flat, x, ph, (x - REACH, ty), lean=lean, stride=stride, lift=5 + 8 * run)
    return S.push_pose(flat, x, ph, (x + REACH, ty), lean=lean, stride=stride, lift=5 + 8 * run)


def enemy_pose(t, name, l_in, r_in, front):
    """(pose, alfa). No DAY 365 a parede cede/rebenta: caem de costas (cómico) e ficam no chão."""
    side, slot, t_in = ENEMIES[name]
    if t < t_in - ENTRY:
        return None, 0
    p = enemy_push(t, name, l_in, r_in, front)
    if t < T_WIN:
        return p, 1.0
    d = t - T_WIN - 0.04 * slot - (0.1 if side > 0 else 0.0)  # a parede da direita rebenta um pouco depois
    if d < 0:
        return p, 1.0
    x = p["hip"][0]
    xs = x + side * (95 + 55 * slot) * (1 - math.exp(-d * 5.5))
    fu = ramp(d, 0.06, 0.42)
    fb = N.fall_back_right(FLOOR, xs, fu, flail=d * 16)
    if side < 0:
        fb = S.mirror(fb, xs)
    return S.blend(p, fb, smooth(clamp(d * 3.0))), 1.0 - 0.25 * ramp(d, 1.0, 2.0)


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
        d.line([(x + tw // 2, 50), (x + tw // 2, 50 + th)], fill=(255, 0, 255), width=1)   # linha x = 540
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
    sheet.save(path)
    print("folha:", path)


# ---------- simulação + desenho ----------
class Film:
    def __init__(self, sync):
        self.sync = sync
        self.rnd = random.Random(7)                       # só para emitir partículas (igual em todos os processos)
        self.parts, self.burst, self.dust = Particles(11), Particles(12), Particles(13)
        self.last_beat = -99
        self.prev_gap = None
        self.shards = None
        self.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.preroll(2.0)

    def preroll(self, secs):
        """O pó já está a cair e as paredes já raspam o chão no frame 0."""
        l_in, r_in = walls_at(0.0)
        vel = (gap_at(1 / FPS) - gap_at(0.0)) * FPS
        for _ in range(int(secs * FPS)):
            self.emit_ambient(l_in, r_in, vel)
            self.parts.step(1 / FPS)
            self.burst.step(1 / FPS)
            self.dust.step(1 / FPS)

    def emit_ambient(self, l_in, r_in, vel, t=0.0):
        rnd, dust, burst = self.rnd, self.dust, self.burst
        trickle = 1.5 + 4.0 * min(1.0, abs(vel) / 40.0)
        n = int(trickle) + (1 if rnd.random() < trickle % 1 else 0)
        for _ in range(n):                                # pó a cair do topo pela fenda e junto às paredes
            x = rnd.uniform(l_in - 30, r_in + 30)
            dust.emit(x, rnd.uniform(WALL_TOP, WALL_TOP + 500), 1, vx=(-8, 8), vy=(40, 140), life=(1.4, 2.6),
                      size=(1.0, 2.6), color=(0.86, 0.88, 0.96), g=60, kind="dust")
        if t < T_WIN and abs(vel) > 2:                     # o raspar das paredes no chão (faíscas + pó)
            k = min(1.0, abs(vel) / 60)
            for side, xx in ((-1, l_in), (1, r_in)):
                if rnd.random() < 0.25 + 0.6 * k:
                    u = rnd.uniform(0, WALL_W)
                    burst.emit(xx + side * u, FLOOR - 2, 1, vx=(side * 40, side * 260), vy=(-200, -40),
                               life=(0.2, 0.5), size=(1.0, 2.2), color=(1.0, 0.82, 0.55), g=700, kind="spark")
                if rnd.random() < 0.35 + 0.5 * k:
                    dust.emit(xx + side * rnd.uniform(0, 30), FLOOR - 4, 1, vx=(-side * 70, side * 50),
                              vy=(-60, -10), life=(0.5, 1.1), size=(1.4, 3.2), color=(0.72, 0.74, 0.8), g=40,
                              kind="dust")

    # --- estado (corre em todos os frames, também nos que não se desenham)
    def step(self, f):
        t = f / FPS
        dt = 1 / FPS
        rnd = self.rnd
        prnd = random.Random(f * 7919 + 1)                # tremores (por frame: igual em qualquer processo)
        sync = self.sync
        fr = {"t": t, "f": f}
        pulse = sync.pulse(t)
        q = quiet_k(t)
        pulse *= 1 - 0.85 * q
        post = t >= DROP
        bi = sync.beat_index(t)
        new_beat = bi != self.last_beat
        self.last_beat = bi
        bt = t - sync.beats[bi] if bi >= 0 else 9
        down = post and bi % 2 == 0
        fr.update(pulse=pulse, quiet=q, post=post, bi=bi, new_beat=new_beat, bt=bt, down=down)
        l_in, r_in = walls_at(t)
        g = r_in - l_in
        if self.prev_gap is None:
            vel = (gap_at(dt) - gap_at(0.0)) / dt
        else:
            vel = (g - self.prev_gap) / dt
        self.prev_gap = g
        fr.update(l_in=l_in, r_in=r_in, gap=g, vel=vel)

        you, amp = you_pose(t, l_in, r_in, prnd)
        fr["you"] = you
        figs = [("YOU", you, 1.0, 0.78 + 0.2 * warm_k(t) - 0.3 * q)]
        allies = {}
        for name in ("MOTIVATION", "DISCIPLINE", "OBSESSION"):
            p, a = ally_pose(t, name, l_in, r_in)
            if p is not None and a > 0.01:
                allies[name] = (p, a)
                figs.append((name, p, a, 0.85 if name == "MOTIVATION" else 0.75 + 0.3 * pulse))
        enemies = {}
        front = {}
        for name in ("STRESS", "BILLS", "DEADLINES", "EXPECTATIONS"):
            side, slot, t_in = ENEMIES[name]
            p, a = enemy_pose(t, name, l_in, r_in, front.get(side))
            if slot == 0 and t >= t_in - ENTRY:
                front[side] = enemy_push(t, name, l_in, r_in, None)       # referência sem queda para o 2.º
            if p is not None:
                enemies[name] = (p, a)
                figs.append((name, p, a, 0.8))
        fr.update(allies=allies, enemies=enemies, figs=figs, amp=amp)

        # --- partículas
        parts, burst, dust = self.parts, self.burst, self.dust
        for name, p, a, gl in figs:
            if a <= 0.2:
                continue
            rate = 1.0 if name in ("DISCIPLINE", "OBSESSION") else (0.7 if name == "YOU" and post else 0.18)
            if name == "MOTIVATION":
                rate = 0.5
            n = int(rate) + (1 if rnd.random() < rate % 1 else 0)
            for _ in range(n):
                x, y = S.limb_point(p, rnd.random(), rnd.random())
                parts.emit(x, y, 1, vx=(-30, 30), vy=(-70, -15), life=(0.5, 1.1), size=(1.3, 2.8),
                           color=COL[name], g=-25, kind="ember")
        if "MOTIVATION" in allies and t >= T_MOTGO + 0.2:            # desfaz-se em faíscas azuis a subir
            p = allies["MOTIVATION"][0]
            for _ in range(5):
                x, y = S.limb_point(p, rnd.random(), rnd.random())
                parts.emit(x, y, 1, vx=(-50, 50), vy=(-160, -50), life=(0.5, 1.0), size=(1.4, 3.0),
                           color=COL["MOTIVATION"], g=-60, kind="ember")
        self.emit_ambient(l_in, r_in, vel if t < T_WIN else 0.0, t)
        if abs(t - T_CATCH) < dt / 2:                     # o YOU segura: pó nos pés das paredes
            for xx in (l_in, r_in):
                dust.emit(xx, FLOOR - 8, 24, vx=(-170, 170), vy=(-130, -10), life=(0.5, 1.1), size=(1.5, 3.6),
                          color=(0.75, 0.78, 0.86), g=120, kind="dust")
        if T_PUSH <= t < T_WIN and new_beat:                # PUSH: lascas de tijolo soltam-se das faces
            for xx, sg in ((l_in, -1), (r_in, 1)):
                for _ in range(5):
                    burst.emit(xx, rnd.uniform(FLOOR - 560, FLOOR - 80), 1, vx=(-sg * 40, sg * 160),
                               vy=(-160, 20), life=(0.7, 1.2), size=(3.0, 6.5), color=(0.70, 0.66, 0.62), g=1300,
                               kind="rock")
        for t0, s in JOLTS + [(T_MOTGO + 0.1, 0)]:          # solavanco: migalhas das arestas e pó
            if abs(t - t0) < dt / 2:
                for xx in (l_in, r_in):
                    for _ in range(14):
                        y = rnd.uniform(FLOOR - 520, FLOOR - 60)
                        burst.emit(xx, y, 1, vx=(-40, 40), vy=(-30, 40), life=(0.6, 1.2), size=(2, 4.5),
                                   color=(0.55, 0.58, 0.66), g=900, kind="rock")
                    dust.emit(xx, FLOOR - 10, 26, vx=(-160, 160), vy=(-120, -10), life=(0.5, 1.1),
                              size=(1.5, 3.5), color=(0.75, 0.76, 0.82), g=120, kind="dust")
                for _ in range(30):
                    dust.emit(rnd.uniform(l_in, r_in), rnd.uniform(WALL_TOP, FLOOR - 400), 1, vx=(-10, 10),
                              vy=(80, 220), life=(1.0, 1.8), size=(0.9, 2.2), color=(0.8, 0.82, 0.9), g=150,
                              kind="dust")
        if T_QUIT <= t < DROP and rnd.random() < 0.06 + 0.3 * q:        # suor na crise
            hx, hy = you["head"]
            parts.emit(hx, hy - 4, 1, vx=(-120, 120), vy=(-140, -40), life=(0.35, 0.6), size=(1.5, 2.4),
                       color=(0.85, 0.9, 1.0), g=700, kind="sweat")
        for t0, col, s, slot, name in IMPACTS:            # impacto: faíscas nos 4 pontos de contacto
            if abs(t - t0) < dt / 2:
                p = allies[name][0]
                for key in ("handL", "handR", "footL", "footR"):
                    hx, hy = p[key]
                    sg = -1 if key.endswith("L") else 1
                    burst.emit(hx, hy, int(34 * s), vx=(-sg * 80, sg * 520), vy=(-420, 260), life=(0.3, 0.9),
                               size=(1.3, 3.2), color=col, g=650, kind="spark")
                    burst.emit(hx, hy, int(14 * s), vx=(-sg * 60, sg * 300), vy=(-300, 200), life=(0.2, 0.5),
                               size=(1.2, 2.4), color=(1, 1, 1), g=500, kind="spark")
                for xx in (l_in, r_in):
                    for _ in range(int(40 * s)):
                        dust.emit(xx, rnd.uniform(FLOOR - 700, FLOOR - 20), 1, vx=(-60, 60), vy=(-40, 90),
                                  life=(0.6, 1.4), size=(1.2, 3.0), color=(1.0, 0.86, 0.6), g=160, kind="dust")
        if post and new_beat and t < T_WIN and bi % 2 == 0:   # faíscas nas mãos do YOU em cada batida forte
            for key in ("handL", "handR"):
                hx, hy = you[key]
                burst.emit(hx, hy, 6, vx=(-150, 150), vy=(-200, -20), life=(0.2, 0.5), size=(1.1, 2.2),
                           color=GOLD, g=500, kind="spark")
        if T_PUSH <= t < T_WIN and new_beat:               # PUSH: cada batida empurra tudo para fora
            for name, (p, a) in allies.items():
                for key in ("handL", "handR", "footL", "footR"):
                    hx, hy = p[key]
                    burst.emit(hx, hy, 10, vx=(-260, 260), vy=(-300, 120), life=(0.25, 0.6), size=(1.2, 2.6),
                               color=COL[name], g=600, kind="spark")
            for xx in (l_in, r_in):
                dust.emit(xx, FLOOR - 8, 20, vx=(-200, 200), vy=(-140, -10), life=(0.4, 0.9), size=(1.4, 3.2),
                          color=(0.95, 0.85, 0.7), g=150, kind="dust")
            for name, (p, a) in enemies.items():
                fx_, fy_ = p["footL"]
                side = ENEMIES[name][0]
                dust.emit(fx_, FLOOR - 2, 8, vx=(side * 40, side * 220), vy=(-90, -10), life=(0.3, 0.7),
                          size=(1.2, 2.8), color=(0.8, 0.78, 0.75), g=200, kind="dust")
        gg = gold_growth(t)
        if t < T_WIN and rnd.random() < 0.15 + 0.8 * gg ** 2:       # a racha dourada solta faúlhas
            for (x, y) in GCRACK.points(LEFT, l_in, gg, 1, seed=f):
                parts.emit(x, y, 1, vx=(-40, 30), vy=(-60, 10), life=(0.4, 0.9), size=(1.0, 2.2), color=GOLD,
                           g=-10, kind="ember")
        if abs(t - T_WIN) < dt / 2:                        # REBENTA
            ox, oy = LEFT.x(l_in, CRACK_U), CRACK_Y
            for _ in range(4):
                burst.emit(ox, oy, 70, vx=(-900, 700), vy=(-900, 400), life=(0.6, 1.6), size=(1.6, 3.8),
                           color=GOLD, g=380, kind="spark")
            burst.emit(ox, oy, 90, vx=(-500, 400), vy=(-500, 200), life=(0.8, 1.6), size=(2, 4.5),
                       color=(1, 0.95, 0.8), g=80, kind="ember")
        if abs(t - (T_WIN + 0.1)) < dt / 2:
            rx = RIGHT.x(r_in, WALL_W / 2)
            burst.emit(rx, FLOOR - 300, 120, vx=(-400, 900), vy=(-800, 300), life=(0.6, 1.4), size=(1.5, 3.4),
                       color=GOLD, g=420, kind="spark")
        if t >= T_WIN and rnd.random() < 0.9:              # o espaço aberto: faúlhas douradas a subir
            parts.emit(rnd.uniform(60, W - 60), FLOOR - rnd.uniform(0, 600), 1, vx=(-25, 25), vy=(-110, -30),
                       life=(0.8, 1.6), size=(1.2, 3.0), color=GOLD, g=-15, kind="ember")
        parts.step(dt)
        burst.step(dt)
        dust.step(dt)
        if t >= T_WIN and self.shards is None:
            l0, r0 = walls_at(T_WIN)
            self.shards = (LEFT.shards(l0, (LEFT.x(l0, CRACK_U), CRACK_Y), 41, 1.0, 120),
                           RIGHT.shards(r0, (RIGHT.x(r0, WALL_W * 0.4), FLOOR - 260), 42, 0.8, 60))
        fr["gold_g"] = gg
        return fr

    # --- desenho de um frame
    def draw(self, fr):
        t, f = fr["t"], fr["f"]
        surf, glow, final = self.surf, self.glow, self.final
        ctx, gctx = cairo.Context(surf), cairo.Context(glow)
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)
        drnd = random.Random(f * 104729 + 5)              # aleatório só de desenho (por frame)
        pulse, q, post, down, bt = fr["pulse"], fr["quiet"], fr["post"], fr["down"], fr["bt"]
        l_in, r_in = fr["l_in"], fr["r_in"]
        you = fr["you"]
        dark = 1.0 if T_DARK <= t < DROP else 0.0
        rk, wk, ek = red_k(t), warm_k(t), end_k(t)
        win = t - T_WIN
        beat_shake = 3.0 * math.exp(-bt * 14) if down and t < T_WIN else 0.0
        dx, dy = shake(t, random.Random(f * 31 + 9), beat_shake)
        hbp = hb_pulse(t)
        # câmara deste frame (já aqui: o texto do mundo fica sempre dentro da zona segura do ecrã)
        z, (fxw, fyw), (axs, ays), rot = camera(t)
        punch = 0.0
        for t0, col, s, slot, name in IMPACTS:
            if t >= t0:
                punch = max(punch, 0.085 * s * math.exp(-(t - t0) * 6))
        if win >= 0:
            punch = max(punch, 0.06 * math.exp(-win * 5))
        z *= 1 + (0.018 if post else 0.007) * pulse + punch + 0.004 * hbp * (t < DROP)
        self.cam = (z, (fxw, fyw), (axs, ays), rot)
        self.wx0 = fxw + (TEXT_X0 - axs) / z
        self.wx1 = fxw + (TEXT_X1 - axs) / z
        self.wy0 = fyw + (640 - ays) / z                  # nada de texto do mundo por cima do medidor

        # --- fundo + mundo dourado do fim
        N.background(ctx, FLOOR, (1, 0.85, 0.6) if post else (0.8, 0.85, 1.0), 0.01 + 0.03 * wk)
        WL.golden_world(ctx, gctx, ek, t, FLOOR - 110, FLOOR, CX, 1.0)
        N.floor(ctx, gctx, FLOOR, (1.0 + 0.4 * pulse * post) * (1 - 0.6 * dark))
        for cc in (ctx, gctx):
            cc.save()
            cc.translate(dx, dy)
        light = (1.0 - 0.45 * q - 0.6 * dark - 0.22 * wk + 0.15 * pulse * post) * (1 - ek)
        # ar da fenda: neblina fria que vem de cima, mais forte em baixo (chão) e a sumir no alto
        if t < T_WIN + 0.6:
            sc = slit_col(t)
            sa = (0.055 - 0.02 * rk - 0.02 * q + 0.03 * wk + 0.03 * pulse * post) * (1 - dark) * (1 - ek)
            lg = cairo.LinearGradient(0, WALL_TOP, 0, FLOOR)
            lg.add_color_stop_rgba(0, *sc, 0.0)
            lg.add_color_stop_rgba(0.45, *sc, max(0.0, sa * 0.6))
            lg.add_color_stop_rgba(1, *sc, max(0.0, sa * 1.3))
            ctx.rectangle(l_in, WALL_TOP, r_in - l_in, FLOOR - WALL_TOP)
            ctx.set_source(lg)
            ctx.fill()
            cxs = (l_in + r_in) / 2
            rg = cairo.RadialGradient(cxs, FLOOR, 0, cxs, FLOOR, 160)
            rg.add_color_stop_rgba(0, *sc, max(0.0, sa * 2.2))
            rg.add_color_stop_rgba(1, *sc, 0)
            ctx.save()
            ctx.translate(cxs, FLOOR)
            ctx.scale(1, 0.35)
            ctx.translate(-cxs, -FLOOR)
            ctx.set_source(rg)
            ctx.arc(cxs, FLOOR, 160, 0, 2 * math.pi)
            ctx.fill()
            ctx.restore()
        # --- paredes
        wc = wall_col(t)
        gg = fr["gold_g"]
        if t < T_WIN:
            LEFT.draw(ctx, gctx, l_in, wc, t, light, 1.0 - 0.5 * dark, 1.0)
            RIGHT.draw(ctx, gctx, r_in, wc, t, light, 1.0 - 0.5 * dark, 1.0)
            for name, (s_, slot, t_in) in ENEMIES.items():
                if t < t_in:
                    continue
                wall, inner = (RIGHT, r_in) if s_ > 0 else (LEFT, l_in)
                age = t - t_in
                grow = clamp(0.25 + 0.5 * smooth(age / 2.5) + 0.25 * ramp(t, T_QUIT, DROP))
                ca = (0.75 - 0.35 * ramp(t, T_PUSH, T_WIN)) * (1 - 0.5 * dark)
                for cr in PCRACKS[name]:
                    cr.draw(ctx, gctx, wall, inner, grow, wc, ca)
            self.draw_prints(ctx, gctx, t, l_in, r_in, pulse, dark)
            GCRACK.draw(ctx, gctx, LEFT, l_in, gg, t, GOLD, 1.0 + 0.6 * wk + 0.8 * ramp(t, T_PUSH, T_WIN),
                        1.0 - 0.35 * dark)
            if t >= T_PUSH:                               # a luz começa a romper pela racha
                ox, oy = LEFT.x(l_in, CRACK_U), CRACK_Y
                N.god_rays(ctx, gctx, ox, oy, 0.22 * ramp(t, T_PUSH, T_WIN) * (1 + 0.5 * pulse), t, GOLD, 14,
                           900, seed=9)
        else:
            sh_l, sh_r = self.shards
            WL.draw_shards(ctx, gctx, sh_l, win, wc, GOLD)
            WL.draw_shards(ctx, gctx, sh_r, win - 0.1, wc, GOLD)
            ox, oy = LEFT.x(l_in, CRACK_U), CRACK_Y
            k = math.exp(-win * 1.6)
            N.god_rays(ctx, gctx, ox, oy, 1.2 * k, t, GOLD, 18, 1500, seed=9)
            rg = cairo.RadialGradient(ox, oy, 0, ox, oy, 200 + 900 * smooth(win / 0.6))
            rg.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.7 * k)
            rg.add_color_stop_rgba(1, 1, 0.8, 0.4, 0)
            ctx.set_source(rg)
            ctx.paint()
        # --- impactos: raio pela fenda, anéis nas paredes, onda no chão
        for t0, col, s, slot, name in IMPACTS:
            if t0 - FALL <= t < t0 + 0.2:
                a = 1.0 if t < t0 + 0.05 else (1 - (t - t0 - 0.05) / 0.15)
                yb = slot - 1500 * (1 - clamp((t - (t0 - FALL)) / FALL)) ** 2
                N.fall_streak(ctx, gctx, (l_in + r_in) / 2, yb - 1000, yb, col, 0.8 * a, width=26)
                self.bolt(ctx, gctx, (l_in + r_in) / 2, -40, slot - 40, r_in - l_in, col, 0.4 * a,
                          random.Random(f * 3 + int(t0)))
            if t >= t0 and name in fr["allies"]:
                age = t - t0
                p = fr["allies"][name][0]
                for k_, key in enumerate(("handL", "handR", "footL", "footR")):
                    xx = l_in if key.endswith("L") else r_in
                    self.ring(ctx, gctx, xx, p[key][1], age - 0.03 * (k_ // 2), col, s)
                ctx.new_path()
                gctx.new_path()
                N.shockwave(ctx, gctx, (l_in + r_in) / 2, FLOOR, age / 0.7, col, s * 0.5)
                if t0 == DROP:
                    N.speed_lines(ctx, gctx, (l_in + r_in) / 2, slot, age / 0.3, col, int(t0 * 100), n=10)
        if win >= 0:
            ctx.new_path()
            gctx.new_path()
            N.shockwave(ctx, gctx, LEFT.x(l_in, CRACK_U), FLOOR, win / 0.9, GOLD, 1.2)
            N.speed_lines(ctx, gctx, LEFT.x(l_in, CRACK_U), CRACK_Y, win / 0.45, (1, 0.92, 0.7), 2718, 24)
        # --- figuras (os aliados fazem força: brilho nos pontos onde as mãos e os pés tocam as paredes)
        for name, p, a, gl in fr["figs"]:
            if name in ENEMIES:
                N.figure(ctx, gctx, p, COL[name], gl, a, head="ring")
        you_col = WHITE if t < T_WIN else tuple(lerp(c, l_, 0.3 * ek) for c, l_ in zip(WHITE, (1, 0.9, 0.7)))
        N.figure(ctx, gctx, you, you_col, fr["figs"][0][3], 1.0, head="ring")
        for name, (p, a) in fr["allies"].items():
            gl = 0.85 if name == "MOTIVATION" else 0.75 + 0.3 * pulse
            N.figure(ctx, gctx, p, COL[name], gl, a, head="ring")
            if t < T_WIN and (name != "MOTIVATION" or t < T_MOTGO):
                for key in ("handL", "handR", "footL", "footR"):
                    self.pad(gctx, p[key], COL[name], a * (0.55 + 0.45 * pulse))
        if t < T_WIN:
            for key in ("handL", "handR"):
                self.pad(gctx, you[key], (0.85, 0.9, 1.0) if t < DROP else GOLD, 0.35 + 0.3 * pulse)
        if T_QUIT <= t < DROP + 0.6:
            ka = 0.85 * ramp(t, T_QUIT, T_QUIT + 0.5) * (1 - ramp(t, DROP + 0.2, DROP + 0.6))
            strain_marks(ctx, gctx, you["head"], S.HEAD_R, WHITE, t, ka, side=1)
            strain_marks(ctx, gctx, you["head"], S.HEAD_R, WHITE, t + 0.4, ka, side=-1)
        self.parts.draw(ctx, gctx)
        self.burst.draw(ctx, gctx)
        self.dust.draw(ctx, None)
        for cc in (ctx, gctx):
            cc.restore()
        N.reflect(surf, FLOOR)
        N.reflect(glow, FLOOR, alpha=0.2)

        # --- texto no mundo (sem reflexo)
        self.draw_names(ctx, gctx, fr)
        self.draw_thoughts(ctx, gctx, fr, drnd)
        add_glow_hq(surf, glow, gain=(0.8 + (0.25 + 0.2 * post) * pulse) * (1 - 0.3 * q), seed=f)

        # --- câmara
        fctx = cairo.Context(final)
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        fctx.save()
        fctx.translate(axs, ays)
        fctx.rotate(rot)
        fctx.scale(z, z)
        fctx.translate(-fxw, -fyw)
        fctx.set_source_surface(surf, 0, 0)
        fctx.paint()
        fctx.restore()

        # --- guião de cor
        sat = 1.0 - 0.32 * rk - 0.18 * q + 0.12 * wk + 0.05 * ek
        bright = 1.0 - 0.22 * q
        gain = (lerp(0.96, 1.10, rk), lerp(1.0, 0.90, rk), lerp(1.06, 0.88, rk))
        gain = tuple(lerp(gv, wv, wk) * bright for gv, wv in zip(gain, (1.06, 1.0, 0.90)))
        WL.grade(final, sat, gain)
        vk = 0.22 + 0.33 * rk + 0.25 * q + 0.10 * hbp * (rk > 0) + 0.25 * dark
        vk = vk * (1 - 0.6 * wk) + 0.12 * wk * (1 - ek)
        WL.vignette(fctx, min(0.95, vk), W / 2, H * 0.55, 330 - 120 * q - 40 * hbp, 1150 - 150 * q)
        if rk > 0:
            WL.vignette(fctx, 0.28 * rk * (0.75 + 0.6 * hbp), W / 2, H * 0.55, 420, 1250, (0.45, 0.0, 0.02))
        fl, flc = 0.0, (1, 0.85, 0.55)
        for t0, col, s, slot, name in IMPACTS:
            if t >= t0:
                fl = max(fl, 0.08 * s * math.exp(-(t - t0) * 10))
        if DROP <= t < DROP + 0.034:                      # 1 frame branco -> ouro (curto e moderado)
            fl, flc = 0.12, (1, 1, 1)
        if win >= 0:
            fl = max(fl, 0.16 * math.exp(-win * 6))
        if down and T_PUSH <= t < T_WIN:
            fl = max(fl, 0.03 * math.exp(-bt * 16))
        if fl > 0:
            fctx.set_operator(cairo.OPERATOR_ADD)
            fctx.set_source_rgba(*flc, fl)
            fctx.paint()
            fctx.set_operator(cairo.OPERATOR_OVER)

        # --- HUD (fixo no ecrã)
        self.draw_hud(fctx, fr, hbp, dx)
        add_grain(final, 2.6, f)
        return final

    def pad(self, gctx, pt, col, a):
        """Pequeno brilho onde uma mão/um pé faz força contra a parede."""
        if a <= 0.01:
            return
        x, y = pt
        rg = cairo.RadialGradient(x, y, 0, x, y, 16)
        rg.add_color_stop_rgba(0, *col, min(1.0, a))
        rg.add_color_stop_rgba(1, *col, 0)
        gctx.set_source(rg)
        gctx.arc(x, y, 16, 0, 2 * math.pi)
        gctx.fill()

    def bolt(self, ctx, gctx, x, y0, y1, width, col, alpha, r):
        """Raio estreito pela fenda (não sai das paredes)."""
        if alpha <= 0:
            return
        amp = max(4.0, width / 2 - 8)
        pts = [(x, y0)]
        n = 16
        for i in range(1, n + 1):
            pts.append((x + r.uniform(-amp, amp) * (1 - 0.6 * i / n), y0 + (y1 - y0) * i / n))
        for c, wd, rgba in ((gctx, 10, (*col, alpha)), (ctx, 3, (*col, alpha)), (ctx, 1.2, (1, 1, 1, alpha))):
            c.new_path()
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.set_source_rgba(*rgba)
            c.set_line_width(wd)
            WL._poly(c, pts)
            c.stroke()

    def ring(self, ctx, gctx, x, y, age, col, s):
        """Anel de impacto na face da parede (onde as mãos/pés batem)."""
        if not 0 <= age < 0.5:
            return
        u = age / 0.5
        R = 10 + 70 * s * u ** 0.6
        a = (1 - u) ** 1.6
        for c, wd, al in ((gctx, 8 * (1 - u) + 2, a), (ctx, 2.0 * (1 - u) + 0.8, a)):
            c.new_path()
            c.save()
            c.translate(x, y)
            c.scale(0.5, 1.0)
            c.arc(0, 0, R, 0, 2 * math.pi)
            c.restore()
            c.set_source_rgba(*col, al)
            c.set_line_width(wd)
            c.stroke()

    def draw_prints(self, ctx, gctx, t, l_in, r_in, pulse, dark):
        """Marcas de mãos néon de cada inimigo na face da parede onde empurra (aparecem com um clarão)."""
        for name, (side, slot, t_in) in ENEMIES.items():
            if t < t_in:
                continue
            wall, inner = (RIGHT, r_in) if side > 0 else (LEFT, l_in)
            r = random.Random(sum(map(ord, name)))
            for k, (u, y, delay) in enumerate(PRINTS[slot]):
                tb = t_in + delay
                tilt = r.uniform(-0.3, 0.3)
                if t < tb or tb >= DROP:
                    continue
                age = t - tb
                fl = 1.0 + 1.3 * math.exp(-age * 6)
                a = (0.5 + 0.2 * pulse) * fl
                a *= 1 - 0.5 * ramp(t, DROP, DROP + 1.5) * (0.6 + 0.4 * flick(t, k, name))
                a *= 1 - 0.6 * ramp(t, T_PUSH, T_WIN)
                a *= 1 - 0.6 * dark
                ang = (-math.pi / 2 if side > 0 else math.pi / 2) + tilt
                WL.hand_print(ctx, gctx, wall.x(inner, u), y, 30, ang, COL[name], min(1.0, a), 0.9,
                              mirror=(1 if k % 2 else -1))

    def clamp_x(self, x, half):
        return clamp(x, self.wx0 + half, self.wx1 - half)

    def draw_names(self, ctx, gctx, fr):
        t = fr["t"]
        allies, enemies = fr["allies"], fr["enemies"]
        you = fr["you"]
        above = any(n in allies for n in ("MOTIVATION", "DISCIPLINE"))
        na = 1 - ramp(t, T_WIN, T_WIN + 0.25)
        hush = 1 - 0.85 * ramp(t, T_QUIT + 0.4, T_QUIT + 1.0) * (1 - ramp(t, DROP + 0.3, DROP + 0.8))

        def tag(name, x, y, col, a):
            half = len(name) * 19 * 0.42 + 6
            N.name_tag(ctx, gctx, name, self.clamp_x(x, half), max(y, self.wy0), col, a, 19)

        if na > 0:
            if above:
                tag("YOU", you["hip"][0], FLOOR + 34, WHITE, 0.85 * na * hush)
            else:
                tag("YOU", you["hip"][0], you["head"][1] - S.HEAD_R - 16, WHITE, 0.9 * na * hush)
        for name, (p, a) in allies.items():
            t_hit = {"MOTIVATION": T_MOT, "DISCIPLINE": DROP, "OBSESSION": T_OBS}[name]
            land = ramp(t, t_hit + 0.05, t_hit + 0.25)
            tag(name, p["hip"][0], p["head"][1] - S.HEAD_R - 14, COL[name], a * na * land)
        for name, (p, a) in enemies.items():
            side, slot, t_in = ENEMIES[name]
            ea = a * (1 - ramp(t, T_WIN + 0.3, T_WIN + 0.7)) * hush
            tag(name, p["head"][0], p["head"][1] - S.HEAD_R - 16 - 26 * slot, COL[name], ea)

    def draw_thoughts(self, ctx, gctx, fr, drnd):
        t = fr["t"]
        who_pose = {"YOU": (fr["you"], 1.0)}
        who_pose.update(fr["allies"])
        who_pose.update(fr["enemies"])
        for t0, who, txt in THOUGHTS:
            age = t - t0
            dur = TH_LEN.get(txt, TH_DUR)
            if not 0 <= age <= dur or who not in who_pose:
                continue
            p, al = who_pose[who]
            col = COL[who]
            hx, hy = p["head"]
            big = who in ("YOU", "DISCIPLINE", "OBSESSION")
            size = 44 if big else 34
            if who == "YOU":
                y = hy - 120
            elif who in ("DISCIPLINE", "OBSESSION", "MOTIVATION"):
                y = hy - 95
            else:
                y = hy - 110 - 26 * ENEMIES[who][1]
            y = max(y, self.wy0 + 20)
            wtxt = len(txt) * size * 0.42
            x = self.clamp_x(hx, wtxt / 2)
            a = min(1, age / 0.15) * (1 - ramp(age, dur - 0.3, dur)) * al
            N.thought(ctx, gctx, txt, x, y - 10 * smooth(age / dur), col, a, size, N.pop(age),
                      shake=1.6 if who == "YOU" and t > T_QUIT else 0, rnd=drnd)

    def draw_hud(self, fctx, fr, hbp, shake_x):
        t = fr["t"]
        pulse = fr["pulse"]
        q = fr["quiet"]
        # título + contador
        k = max(i for i, s in enumerate(STAGES) if s[0] <= t)
        t0, title, day = STAGES[k]
        age = t - t0
        prev_day = STAGES[k - 1][2] if k else 1
        shown_day = int(round(lerp(prev_day, day, smooth(age / 0.4))))
        ta = 1.0 if k == 0 else min(1, 0.35 + age / 0.12)
        ty = TITLE_Y + (0 if k == 0 else 14 * (1 - smooth(age / 0.25)))
        size = 44
        col = WHITE
        spacing = None
        if title == "PUSH.":
            size = 64 * (1 + 0.12 * math.exp(-((t - T_PUSH) / P % 1) * P * 10))
        elif title == "ROOM TO GROW.":
            size = 62
            col = (1.0, 0.86, 0.5)
            spacing = 62 * (0.30 + 0.16 * smooth(ramp(t, T_END, DURATION)))     # o espaço entre as letras cresce
        elif title == "THE WALLS BREAK.":
            size = 50
        N.neon_title(fctx, None, title, ty, size, col, ta * (1 - 0.3 * q), pulse, spacing=spacing, max_w=820)
        N.day_counter(fctx, f"DAY {shown_day}", TITLE_Y + 50 + (14 if size > 50 else 0), 1.0)
        draw_text(fctx, HANDLE, 60, 236, 22, (0.85, 0.85, 0.9, 0.5), 1.5)

        # medidor SPACE LEFT + cota entre as paredes (projetada da câmara)
        m = meter_value(t)
        if t < DROP:
            red = clamp((1.25 - m) / 0.7)
            mcol = tuple(lerp(a, b, red) for a, b in zip((0.95, 0.97, 1.0), (1.0, 0.30, 0.28)))
            mcol = tuple(min(1, c * (1 + 0.25 * hbp * red)) for c in mcol)
        else:
            mcol = GOLD
        malpha = 1.0 - 0.35 * q * (1 - hbp)
        if T_DARK <= t < DROP:
            malpha = 0.75
        txt = f"{m:.2f}"
        msize = 92
        if DROP <= t < T_OBS:                             # congelado: salta e assenta
            msize *= 1 + 0.16 * math.exp(-(t - DROP) * 7)
        if t >= T_WIN:
            spin = ramp(t, T_WIN, T_WIN + 0.3)
            if spin < 1:
                txt = f"{m + 40 * spin ** 2:.2f}"
            else:
                txt = "∞"
                msize = 104 * N.pop(t - T_WIN - 0.3, 0.3)
        unit = None if txt == "∞" else "m"
        WL.meter(fctx, W / 2, METER_Y, txt, mcol, malpha, msize, unit=unit, glow=1.0 + 0.6 * (t >= DROP))
        if t < T_WIN + 0.3:
            z, fw, aw, rot = self.cam
            xl, xr = self.project_x(fr["l_in"] + shake_x, fr["r_in"] + shake_x, DIM_Y, z, fw, aw, rot)
            da = 0.9 * (1 - ramp(t, T_WIN, T_WIN + 0.25))
            WL.dimension(fctx, xl, xr, DIM_Y, mcol, da)
        # ECG discreto (8 s -> drop): acelera, abranda, pára; no drop dispara a dourado e apaga-se
        ea = ramp(t, 7.7, 8.5) * (1 - ramp(t, DROP + 0.25, DROP + 0.9))
        if ea > 0:
            ecol = (1.0, 0.28, 0.30) if t < DROP else GOLD
            WL.draw_ecg(fctx, ECG_X0, ECG_X1, ECG_Y, t, BEATS_ECG, 300.0, ecol, 0.55 * ea, 40.0)

    def project_x(self, l_in, r_in, sy, z, fw, aw, rot):
        """x no ecrã das faces interiores (linhas verticais do mundo) à altura sy do ecrã:
        ecrã = a + R(rot)·z·(mundo - f) -> sx = ax + ((xw - fx)·z - sin·(sy - ay)) / cos."""
        c, s = math.cos(rot), math.sin(rot)
        return tuple(aw[0] + ((xw - fw[0]) * z - s * (sy - aw[1])) / c for xw in (l_in, r_in))


def flick(t, k, name):
    """Tremeluzir das marcas de mãos depois do drop (determinístico)."""
    return 0.5 + 0.5 * math.sin(t * (17 + 3 * k) + len(name))


# ---------- render ----------
def make_sync(music):
    if music and os.path.exists(music):
        return BeatSync.from_audio(music, DROP, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
    return BeatSync.grid(MUSIC_BPM, DROP)


def render_range(args, start, end, seg_path, sheet_times, frames_only=None):
    ensure_font()
    film = Film(make_sync(args.music))
    writer = Writer(seg_path, silent_audio=False, crf=16) if seg_path else None
    sheet_f = {int(round(s * FPS)): s for s in sheet_times}
    saved = {}
    last = end if frames_only is None else max(frames_only) + 1
    for f in range(last):
        fr = film.step(f)
        if f < start or (frames_only is not None and f not in frames_only):
            continue
        img = film.draw(fr)
        if writer:
            writer.write(img)
        if args.dump and (frames_only is None or f in frames_only):
            os.makedirs(args.dump, exist_ok=True)
            img.write_to_png(os.path.join(args.dump, f"t{f / FPS:05.2f}.png"))
        if f in sheet_f:
            pth = os.path.join(OUT_DIR, f"_f{f:03d}.png")
            img.write_to_png(pth)
            saved[sheet_f[f]] = pth
        if f % 90 == 0:
            print(f"{f / FPS:5.1f}s  fenda {fr['gap']:6.1f}px  {meter_value(f / FPS):.2f} m", flush=True)
    if writer:
        writer.close()
    return saved


def _worker(a):
    args, s, e, seg, sheet_times = a
    return render_range(args, s, e, seg, sheet_times)


SHEET_TIMES = [0, 3, 7, 11, 13, 15, 17, 21, 24, 27, 29.5]


def build_sfx():
    """Linha de tempo dos efeitos sonoros (volumes baixos: o dono junta a música na app)."""
    from lib import sfx
    mix = sfx.Mix(DURATION)
    ts = [i / FPS for i in range(NF)]
    level = []                                            # raspar: segue a velocidade com que as paredes andam
    for t in ts:
        v = abs(gap_at(t) - gap_at(max(0.0, t - 1 / FPS))) * FPS if t < T_WIN else 0.0
        bed = 0.16 * (t < DROP) * (1 - 0.7 * quiet_k(t))
        level.append(min(1.0, bed + v / 45.0))
    mix.add(sfx.scrape(DURATION, ts, level, seed=1), 0.0, gain_db=-19)
    for t0, s in JOLTS:
        mix.add(sfx.thud(0.9, 70, seed=int(t0 * 10)), t0, gain_db=-21, pan=0.35 * s)
    mix.add(sfx.thud(0.9, 60, seed=5), T_MOTGO + 0.1, gain_db=-24)
    mix.add(sfx.thud(0.8, 65, seed=4), T_CATCH, gain_db=-21)
    for b, a in zip(HB, HB_AMP):
        mix.add(sfx.heartbeat(), b, gain_db=-17 + 6 * math.log10(max(0.2, a)))
    mix.add(sfx.boom(2.2, seed=7), DROP, gain_db=-10)
    mix.add(sfx.boom(1.6, seed=8, pitch=1.25), T_OBS, gain_db=-15)
    for i in range(N_PUSH):
        mix.add(sfx.thud(0.5, 95, seed=20 + i), T_PUSH + i * P, gain_db=-21)
    mix.add(sfx.shatter(2.4, seed=9), T_WIN, gain_db=-11, pan=-0.3)
    mix.add(sfx.shatter(1.6, seed=10, bright=0.7), T_WIN + 0.1, gain_db=-17, pan=0.35)
    mix.add(sfx.boom(2.0, seed=11, pitch=0.8), T_WIN, gain_db=-14)
    return mix.render(peak_db=-3.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="só estes tempos (s), separados por vírgula")
    ap.add_argument("--dump", help="pasta para gravar cada frame renderizado em PNG")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--music", default=MUSIC if os.path.exists(MUSIC) else None)
    ap.add_argument("--sfx-only", action="store_true", help="refaz só o som a partir do _mudo.mp4")
    args = ap.parse_args()
    ensure_font()
    if args.frames:
        only = {int(round(float(s) * FPS)) for s in args.frames.split(",")}
        render_range(args, 0, NF, None, [], frames_only=only)
        return
    sync = make_sync(args.music)
    print(f"música: BPM {sync.bpm}, drop {MUSIC_DROP} -> começar no segundo {sync.offset:.2f}")
    mudo = os.path.join(OUT_DIR, VER + "_mudo.mp4")
    if not args.sfx_only:
        n = max(1, args.workers)
        bounds = [round(NF * i / n) for i in range(n + 1)]
        segs = [os.path.join(OUT_DIR, f"_seg{i}.mp4") for i in range(n)]
        jobs = [(args, bounds[i], bounds[i + 1], segs[i], SHEET_TIMES) for i in range(n)]
        with mp.get_context("fork").Pool(n) as pool:
            results = pool.map(_worker, jobs)
        sheet_imgs = {}
        for r in results:
            sheet_imgs.update(r)
        lst = os.path.join(OUT_DIR, "_segs.txt")
        with open(lst, "w") as fh:
            for s in segs:
                fh.write(f"file '{os.path.abspath(s)}'\n")
        raw = os.path.join(OUT_DIR, "_raw.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c",
                        "copy", raw], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-c:v", "libx264", "-preset", "slow",
                        "-crf", "21", "-tune", "grain", "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart",
                        mudo], check=True)
        for s in segs + [lst, raw]:
            os.remove(s)
        if sheet_imgs:
            make_sheet(sheet_imgs, os.path.join(OUT_DIR, VER + "_frames.png"))
            for p in sheet_imgs.values():
                os.remove(p)
    # som: efeitos mínimos (ficheiro final) + pré-visualização com a música (a começar aos 3,97 s)
    from lib import sfx
    wav = os.path.join(OUT_DIR, "_sfx.wav")
    sfx.write_wav(wav, build_sfx())
    final = os.path.join(OUT_DIR, VER + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mudo, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final],
                   check=True)
    if args.music and sync.offset is not None:
        prev = os.path.join(OUT_DIR, VER + "_preview_musica.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mudo, "-ss", f"{max(0.0, sync.offset):.3f}",
                        "-i", args.music, "-i", wav, "-filter_complex",
                        "[1:a]volume=0.9[m];[m][2:a]amix=inputs=2:duration=first:normalize=0[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                        "-movflags", "+faststart", prev], check=True)
        print("pré-visualização com música:", prev)
    os.remove(wav)


if __name__ == "__main__":
    main()
