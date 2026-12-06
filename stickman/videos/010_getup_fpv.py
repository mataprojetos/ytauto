"""Stickman #010 · "GET UP." em primeira pessoa (FPV) num ringue de boxe néon.

O espectador É o lutador: está KO no chão a olhar para os holofotes, o árbitro conta ("6…", "7…").
Vira a cabeça: o adversário EXCUSES (enorme, vermelho-escuro) saltita confiante no canto.
A contagem estica (câmara lenta) e inclinam-se sobre ti FEAR ("STAY DOWN."), EGO ("YOU DIDN'T EVEN WANT
THIS."), DRUGS (luz verde: "SOMETHING TO NUMB THE PAIN…"); MOTIVATION grita da bancada e desaparece.
Na pausa da música, quase escuro, a mão dourada da DISCIPLINE: "GET UP." Drop (14,69 s): agarras a mão,
levantas-te, o "9" estilhaça, luvas à frente da cara. Luta ao ritmo (bloqueios, esquivas, socos no tempo
forte), soco final em câmara lenta, EXCUSES desfaz-se em faíscas. Holofote em ti, braços no ar:
"HOW MANY TIMES / WOULD YOU / GET UP?" e corte seco.

Cena 3D (lib/cam3d.py + lib/ring.py). Pulsação às batidas reais da música (lib/beats.py).
Música: X-COOL (music/x_cool.mp3) a começar no 0 -> drop aos 14,69 s (medido: pausa 13,4–14,4 s; 82,6 BPM).

    python3 stickman/videos/010_getup_fpv.py                       # -> out/getup_v1.mp4 + preview + folha
    python3 stickman/videos/010_getup_fpv.py --frames 0,2,7 --dump /tmp/f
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
from lib.core import FONT, FPS, H, THIN, W, Writer, clamp, draw_text, ensure_font, lerp, pchip, ramp, window  # noqa: E402
from lib.fx import add_glow_hq, add_grain  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon  # noqa: E402
from lib import ring as RG  # noqa: E402
from lib import hoodie as HD  # noqa: E402
from lib.ring import label  # noqa: E402
from lib.beats import BeatSync  # noqa: E402
from lib.cam3d import Cam, shake  # noqa: E402

S.set_scale(1.0)
HD.STYLE = "flat"          # bonecos sem néon: cor sólida + contorno escuro (escolha do dono, v2)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "getup_v4"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")
MUSIC_DROP, MUSIC_BPM = 14.69, 82.6
HANDLE = "@ThePsychArena"

DURATION = 30.0
NF = int(DURATION * FPS)
DROP = MUSIC_DROP            # música a começar no 0 -> drop do vídeo = drop da música
P = 60.0 / MUSIC_BPM         # 0,726 s


def B(k):
    return DROP + k * P


EXC = (0.80, 0.07, 0.10)     # EXCUSES vermelho-escuro
FEAR = (0.66, 0.30, 1.0)     # roxo
EGO = (0.20, 0.45, 1.0)      # azul elétrico
DRUGS = (0.62, 1.0, 0.12)    # verde ácido doentio
MOT = (0.30, 0.74, 1.0)      # azul
DISC = (1.0, 0.78, 0.28)     # dourado
GOLD = (1.0, 0.80, 0.34)
WHITE = (0.96, 0.97, 1.0)

SYNC = None
SYNC2 = None
ARENA = None

# ---------- tempos ----------
T_TURN0, T_TURN1 = 1.05, 3.75          # vira a cabeça para o EXCUSES e volta
T_HOOK = 1.25                          # gancho: grande plano lateral da luva do EXCUSES a acertar-te
T_IMPACT = 0.42
T_FEAR, T_EGO, T_DRUGS, T_MOT = 5.45, 7.15, 9.4, 10.85
# contagem do árbitro a começar no 1; o tempo "estica" (intervalos cada vez maiores)
COUNTS = [(1.6, 1), (2.3, 2), (3.3, 3), (4.8, 4), (6.0, 5), (7.6, 6), (8.8, 7), (10.5, 8), (12.3, 9)]
T_DARK = 13.4
T_DISC = 13.55
T_FIGHT_END = B(13)                    # 24,13 começa o soco final
T_KO = B(14)                           # 24,86 impacto final
T_SPOT = B(16)                         # 26,31 holofote em ti
T_L1, T_L2, T_L3 = B(16.5), B(17.5), B(18.5)   # 26,7 · 27,4 · 28,1

# luta: (batida, tipo) — "L"/"R"/"UL" socos teus; "block"; "slipL"/"slipR" esquivas
FIGHT = [(2, "block"), (3, "R"), (4, "slipR"), (5, "L"), (6, "R"), (7, "block"), (8, "slipL"),
         (9, "L"), (10, "R"), (11, "UL"), (12, "R")]
EVENTS = [(B(k), ty) for k, ty in FIGHT]
HITS = [tt for tt, ty in EVENTS if ty in ("L", "R", "UL")] + [T_KO]


# ======================= tempo "esticado" =======================
def amb(t):
    """Tempo do ambiente: abranda na contagem (4–13,4 s) para o tempo parecer esticar."""
    if t < 4:
        return t
    if t < T_DARK:
        return 4 + (t - 4) * 0.35
    return 4 + (T_DARK - 4) * 0.35 + (t - T_DARK)


# ======================= câmara =======================
# Deitado no chão: viras a cabeça para cada voz (uma de cada vez, nunca duas no mesmo plano).
# (tempo, yaw, pitch, roll, focal) — chaves repetidas = plano parado
UP = (0.02, 1.08, 0.05, 760)
SHOTS = [
    (T_HOOK, -0.25, 0.35, -0.45, 760),                                      # cais para trás (vindo do gancho)
    (1.65, *UP), (3.0, *UP),                                                # árbitro: "1", "2"
    (3.35, 0.62, 0.10, 0.40, 760), (4.4, 0.60, 0.12, 0.40, 760),           # EXCUSES no canto ("3")
    (4.7, *UP), (5.2, *UP),                                                 # árbitro: "4"
    (5.5, -1.05, 0.34, -0.30, 760), (6.95, -1.02, 0.36, -0.30, 760),       # FEAR (esquerda) ("5")
    (7.25, 1.0, 0.34, 0.30, 760), (8.45, 0.98, 0.36, 0.30, 760),           # EGO (direita) ("6")
    (8.75, *UP), (9.15, *UP),                                               # árbitro: "7"
    (9.45, -0.32, 0.20, -0.12, 760), (10.65, -0.30, 0.22, -0.12, 760),     # DRUGS (aos pés) ("8")
    (10.95, 0.22, 0.10, 0.06, 900), (11.25, 0.22, 0.12, 0.06, 1500), (11.95, 0.21, 0.13, 0.06, 1520),  # MOTIVATION
    (12.25, *UP), (DROP - 0.05, 0.0, 1.0, 0.04, 760),                       # árbitro: "9" + escuro
    (DROP + 0.42, 0.0, 0.02, 0.0, 760), (T_SPOT, 0.0, 0.0, 0.0, 760), (T_SPOT + 0.9, 0.0, 0.24, 0.0, 760),
    (30, 0.0, 0.26, 0.0, 760)]
YAW = pchip([(k[0], k[1]) for k in SHOTS])
PITCH = pchip([(k[0], k[2]) for k in SHOTS])
ROLL = pchip([(k[0], k[3]) for k in SHOTS])
FOCAL = pchip([(k[0], k[4]) for k in SHOTS])
EYE_Y = pchip([(0, 0.28), (DROP - 0.02, 0.28), (DROP + 0.4, 1.72), (30, 1.72)])
CAM0 = (0.0, 0.28, -0.8)


def slip(t):
    """Esquivas: devolve (roll, yaw, dx, dy)."""
    r = yw = dx = dy = 0.0
    for tt, ty in EVENTS:
        if ty.startswith("slip"):
            s = 1 if ty == "slipR" else -1
            k = ramp(t, tt - 0.2, tt - 0.02) * (1 - ramp(t, tt + 0.12, tt + 0.42))
            r += 0.26 * s * k
            yw += -0.08 * s * k
            dx += 0.28 * s * k
            dy -= 0.16 * k
    return r, yw, dx, dy


def camera(t):
    a = amb(t)
    lying = 1 - ramp(t, DROP, DROP + 0.4)
    wob = (0.035 if t < 4 else 0.016) * lying         # tontura
    yaw = YAW(t) + wob * math.sin(a * 1.7) + 0.008 * math.sin(t * 0.9)
    pitch = PITCH(t) + wob * math.sin(a * 1.3 + 1) * 0.8 + 0.01 * math.sin(t * 2.2)
    roll = ROLL(t) + wob * math.sin(a * 1.1 + 2)
    amt = 0.03 * (1 - ramp(t, T_HOOK, T_HOOK + 1.4)) + 0.03 * window(t, DROP, DROP + 0.45, 0.05)
    for tt, ty in EVENTS:
        if t >= tt:
            amt += (0.035 if ty == "block" else 0.018 if ty in ("L", "R", "UL") else 0) * math.exp(-(t - tt) / 0.12)
    if t >= T_KO:
        amt += 0.05 * math.exp(-(t - T_KO) / 0.25)
    sy, sp, sr = shake(t, amt, 3)
    sr_, syw, sdx, sdy = slip(t)
    yaw += sy + syw
    pitch += sp
    roll += sr + sr_
    z = -0.8 + 0.85 * ramp(t, 15.2, 24.0)
    fight = ramp(t, DROP + 0.4, DROP + 0.9) * (1 - ramp(t, T_SPOT - 0.2, T_SPOT + 0.5))
    ph = 2 * math.pi * (t - DROP) / P
    bob = 0.05 * math.sin(ph) * fight * (1 - 0.7 * ramp(t, T_FIGHT_END, T_KO))
    focal = FOCAL(t)
    x = sdx
    if fight > 0:
        # cabeça a mexer: balanço lateral (weave) e inclinação ao ritmo
        yaw += fight * 0.05 * math.sin(ph / 2)
        roll += fight * 0.05 * math.sin(ph / 2 + 1.0)
        pitch += fight * 0.02 * math.sin(ph)
        # a câmara roda à volta do EXCUSES (paralaxe da plateia e das cordas)
        E = exc_state(t)["foot"]
        D = E[2] - z
        lunge = 0.0
        for tt, ty in EVENTS + [(T_KO, "KO")]:
            if ty in ("L", "R", "UL", "KO"):        # acompanha o teu soco: avança, roda os ombros, zoom
                k = punch_k(t, tt, slow=(ty == "KO"))
                s_ = -1 if ty in ("L", "UL") else 1
                lunge += (0.45 if ty != "KO" else 0.7) * k
                yaw += 0.06 * s_ * k
                roll += -0.08 * s_ * k
                focal += (110 if ty != "KO" else 220) * k
                if ty == "UL":
                    pitch += 0.07 * k
                hit = t - tt
                if 0 <= hit < 0.25 and ty != "KO":
                    focal += 60 * (1 - hit / 0.25)
            elif ty == "block":                      # leva no bloqueio: recua e baixa a cabeça
                k = ramp(t, tt - 0.15, tt) * (1 - ramp(t, tt + 0.1, tt + 0.45))
                lunge -= 0.3 * k
                pitch -= 0.06 * k
                focal -= 50 * k
        orbit = 0.32 * math.sin(2 * math.pi * (t - DROP) / (8 * P)) + 0.12 * math.sin(2 * math.pi * (t - DROP) / (3 * P))
        orbit *= fight
        if t > T_FIGHT_END:                          # soco final: câmara inclina e dá a volta devagar
            ko = ramp(t, T_FIGHT_END, T_KO + 0.4)
            orbit += 0.25 * ko
            roll += 0.16 * ko * (1 - ramp(t, T_KO + 0.8, T_SPOT))
        Dd = max(1.0, D - lunge * fight)
        x = E[0] - Dd * math.sin(orbit) + sdx
        z = E[2] - Dd * math.cos(orbit)
        yaw += orbit
    pos = (x, EYE_Y(t) + bob + sdy, z)
    return dict(pos=pos, yaw=yaw, pitch=pitch, roll=roll, focal=focal, lying=lying)


def looking_up(t):
    """0..1: quanto estás a olhar para o teto (onde está o árbitro inclinado sobre ti)."""
    return clamp((PITCH(t) - 0.75) / 0.3) * clamp(1 - abs(YAW(t)) / 0.35)


# ======================= EXCUSES =======================
EXC_CORNER = (2.0, 0.0, 2.05)


def exc_state(t):
    """Posição (pés), pose local, tilt, alpha, escala vertical e as luvas dele (pontos locais + crescimento)."""
    a = amb(t)
    if t < DROP:
        hop = abs(math.sin(math.pi * a / 0.42))
        gl, gr = (-13, -98 + 4 * hop), (13, -97 + 4 * hop)
        p = neon.front_hold_pose(-10 * hop, 0, gl, gr, 0.15, 1.3, 20)
        return dict(foot=EXC_CORNER, pose=p, tilt=0.05 * math.sin(a * 2.4), alpha=1.0, sy=1.0,
                    gloves=[(gl, 1.0), (gr, 1.0)])
    rec = 0.0
    tilt = 0.0
    for tt in HITS:
        if t >= tt and tt < T_KO:
            u = t - tt
            rec += 0.22 * (1 - math.exp(-u / 0.12))
            tilt += -0.22 * math.exp(-u / 0.18) * (1 if tt in HITS[1::2] else -1)
    ez = 1.75 + rec + 0.25 * ramp(t, 15.2, 24.0)
    bounce = abs(math.sin(math.pi * (t - DROP) / P)) * (1 - ramp(t, T_FIGHT_END - 0.3, T_FIGHT_END))
    gl, gr = [-14, -99], [14, -98]
    gls, grs = 1.0, 1.0
    for tt, ty in EVENTS:          # ataques dele
        if ty == "block":
            k = ramp(t, tt - 0.22, tt - 0.02) * (1 - ramp(t, tt + 0.08, tt + 0.32))
            gr = [lerp(gr[0], 2, k), lerp(gr[1], -92, k)]
            grs *= 1 + 3.2 * k
        elif ty.startswith("slip"):
            s = 1 if ty == "slipR" else -1
            k = ramp(t, tt - 0.24, tt + 0.05) * (1 - ramp(t, tt + 0.1, tt + 0.4))
            if s > 0:
                gl = [lerp(gl[0], -46, k), lerp(gl[1], -96, k)]
                gls *= 1 + 1.6 * k
            else:
                gr = [lerp(gr[0], 46, k), lerp(gr[1], -96, k)]
                grs *= 1 + 1.6 * k
    p = neon.front_hold_pose(-8 * bounce, 0, tuple(gl), tuple(gr), 0.22, 1.3, 22)
    alpha = 1.0
    for tt in HITS[:-1]:      # pisca quando leva
        if 0 <= t - tt < 0.22:
            alpha = 0.35 if int((t - tt) * 30) % 2 == 0 else 1.0
    if t > 20 and (int(t * 30) * 7919) % 23 == 0:
        alpha *= 0.4
    sy, fall = 1.0, 0.0
    if t >= T_KO:
        u = t - T_KO
        fall = ramp(t, T_KO, T_KO + 1.0)
        sy = 1 - 0.55 * fall
        tilt = -0.5 * fall
        ez += 0.5 * fall
        alpha = (1 - ramp(t, T_KO + 0.45, T_KO + 1.3))
        if u > 0.4:
            alpha *= 0.55 + 0.45 * (int(u * 30) % 3 != 0)
    return dict(foot=(0.0, 0.0, ez), pose=p, tilt=tilt, alpha=alpha, sy=sy, fall=fall,
                gloves=[(tuple(gl), gls), (tuple(gr), grs)])


def draw_exc(ctx, gctx, cam, t, pulse, info):
    if t < DROP and not (2.95 < t < 4.7):
        return
    st = exc_state(t)
    bb = cam.billboard(st["foot"], 2.6, 120.0)
    if bb is None or st["alpha"] <= 0.01:
        return
    x, y, k, z = bb
    if not (-500 < x < W + 500):
        return
    tilt, sy = st["tilt"], st["sy"]

    def to_scr(q):
        ca, sa = math.cos(tilt), math.sin(tilt)
        qx, qy = q[0], q[1] * sy
        return x + k * (qx * ca - qy * sa), y + k * (qx * sa + qy * ca)

    info["exc"] = dict(head=to_scr(st["pose"]["head"]), chest=to_scr(st["pose"]["neck"]), k=k,
                       pose=st["pose"], to_scr=to_scr, alpha=st["alpha"])
    a = st["alpha"]
    if t >= DROP:
        HD.reflection(ctx, gctx, x, y, k, st["pose"], EXC, 0.16 * a, tilt, sy)
    HD.billboard(ctx, gctx, x, y, k, st["pose"], EXC, "EXCUSES", a, 0.0, tilt, sy, belt=True)
    # luvas de boxe dele (crescem quando vêm na tua direção)
    for (q, g) in sorted(st["gloves"], key=lambda it: it[1]):
        gx, gy = to_scr(q)
        rr = k * 8.5 * g
        ctx.arc(gx, gy, rr, 0, 2 * math.pi)
        ctx.set_source_rgba(0.62, 0.05, 0.07, a)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.03, 0.02, 0.03, a)
        ctx.set_line_width(max(3, rr * 0.1))
        ctx.stroke()
        ctx.arc(gx - rr * 0.3, gy - rr * 0.35, rr * 0.28, 0, 2 * math.pi)     # brilho do couro
        ctx.set_source_rgba(1, 0.6, 0.6, 0.35 * a)
        ctx.fill()


# ======================= vozes (em 3D, à tua volta) =======================
def around(yaw, d):
    return (CAM0[0] + d * math.sin(yaw), 0.0, CAM0[2] + d * math.cos(yaw))


# nome: (cor, pés no mundo, altura m, aparece, desaparece)
VOICES = {
    "FEAR": (FEAR, around(-1.02, 1.7), 1.95, T_FEAR, 7.1),
    "EGO": (EGO, around(0.98, 1.7), 1.95, T_EGO, 8.6),
    "DRUGS": (DRUGS, around(-0.30, 1.5), 1.9, T_DRUGS, 10.8),
}
MOT_FOOT = (0.95, 0.0, 3.4)


def voice_pose(name, t):
    a = amb(t)
    if name == "FEAR":       # inclina-se e empurra-te para baixo
        push = 6 * math.sin(a * 5)
        return neon.front_hold_pose(0, 0, (-22, -50 + push), (22, -52 + push), 0.25, 1.3, 20)
    if name == "EGO":        # braços cruzados e depois aponta-te o dedo
        if t < 7.9:
            return neon.front_hold_pose(0, 0, (9, -80), (-9, -79), 0.0, 1.3, 18)
        k = ramp(t, 7.9, 8.05)
        return neon.front_hold_pose(0, 0, (lerp(9, -14, k), lerp(-80, -60, k)), (lerp(-9, 30, k), lerp(-79, -64, k)),
                                    0.0, 1.3, 18)
    if name == "DRUGS":      # agachado, estende-te a luz verde
        return neon.front_hold_pose(0, 0, (-18, -40), (20 + 3 * math.sin(a * 3), -58), 0.7, 1.3, 26)
    return None


def draw_voices(ctx, gctx, cam, t, pulse, info):
    for name, (col, foot, hm, t0, t1) in VOICES.items():
        a = ramp(t, t0, t0 + 0.25) * (1 - ramp(t, t1 - 0.2, t1))
        if a <= 0.01:
            continue
        bb = cam.billboard(foot, hm, 120.0)
        if bb is None:
            continue
        x, y, k, z = bb
        p = voice_pose(name, t)
        HD.reflection(ctx, gctx, x, y, k, p, col, 0.14 * a)
        HD.billboard(ctx, gctx, x, y, k, p, col, name, a, 0.0)
        info[name] = dict(head=(x + k * p["head"][0], y + k * p["head"][1]), a=a)
        if name == "DRUGS":            # a luz verde na mão (metáfora: algo para "anestesiar")
            hx, hy = x + k * p["handR"][0], y + k * p["handR"][1] - k * 6
            ga = a * (0.75 + 0.25 * math.sin(amb(t) * 6))
            for rr, aa in ((170, 0.10), (100, 0.22), (50, 0.5)):
                rg = cairo.RadialGradient(hx, hy, 0, hx, hy, rr * (1 + 0.15 * pulse))
                rg.add_color_stop_rgba(0, 0.85, 1.0, 0.5, aa * ga)
                rg.add_color_stop_rgba(1, *DRUGS, 0)
                ctx.set_source(rg)
                ctx.paint()
            gctx.set_source_rgba(*DRUGS, 0.9 * ga)
            gctx.arc(hx, hy, 55, 0, 2 * math.pi)
            gctx.fill()
            ctx.set_source_rgba(0.92, 1.0, 0.75, ga)
            ctx.arc(hx, hy, 22, 0, 2 * math.pi)
            ctx.fill()


def draw_mot(ctx, gctx, cam, t, pulse, info):
    """MOTIVATION (azul) do lado de fora das cordas, aos saltos a gritar; depois desaparece."""
    a = ramp(t, T_MOT, T_MOT + 0.25) * (1 - ramp(t, 11.85, 12.15))
    if 11.65 < t < 12.15:
        a *= 0.45 + 0.55 * (int(t * 30) % 2)
    if a <= 0.01:
        return
    bb = cam.billboard(MOT_FOOT, 1.8, 120)
    if bb is None:
        return
    x, y, k, z = bb
    p = neon.front_stand(-8 * abs(math.sin(t * 9)), 0, "up", t * 3)
    HD.billboard(ctx, gctx, x, y, k, p, MOT, "MOTIVATION", a, 0.0)
    info["MOT"] = dict(head=(x, y + k * p["head"][1]), a=a)


def ref_count(t):
    n = 0
    for tt, k in COUNTS:
        if t >= tt:
            n = k
    return n


def count_time(t):
    tn = -9.0
    for tt, k in COUNTS:
        if t >= tt:
            tn = tt
    return tn


REF = ((1250, 1900), (760, 1180))
LINE = (0.03, 0.03, 0.05)
GLOVE_FILL = (0.90, 0.91, 0.94)     # as tuas luvas: brancas, sem néon
SLEEVE = (0.15, 0.16, 0.20)         # mangas do teu capuz


def draw_ref(ctx, gctx, cam, t, pulse, st):
    """Árbitro de boxe inclinado sobre ti (canto inferior direito), a contar com os dedos.
    Só aparece quando olhas para cima; sai do quadro quando viras a cabeça."""
    if t >= DROP + 0.2:
        return
    dark = 1 - ramp(t, T_DARK - 0.6, T_DARK)
    if dark <= 0.01:
        return
    off_x = -1500 * (YAW(t) - UP[0])
    off_y = 1300 * (UP[1] - PITCH(t)) + 1600 * (1 - st["lying"])
    if off_y > 1400 or abs(off_x) > 1300:
        return
    a = amb(t)
    hip = (REF[0][0] + off_x, REF[0][1] + off_y)
    head = (REF[1][0] + off_x + 8 * math.sin(a * 2), REF[1][1] + off_y)
    xf = RG.lean_xf(hip, head, 8.0)
    n = ref_count(t)
    tn = count_time(t)
    hit = math.exp(-(t - tn) / 0.25)
    # 1–5: uma mão (a do lado de dentro); 6–9: duas mãos lado a lado. Cada braço do seu lado, cotovelo para fora.
    two = n > 5
    hR = (650 + off_x, 960 + off_y + 50 * hit)                    # mão principal (mais perto do centro)
    hL = (470 + off_x, 1030 + off_y + 40 * hit) if two else None
    tR = RG.to_local(xf, (hR[0], hR[1] + 55))
    tL = RG.to_local(xf, (hL[0], hL[1] + 55)) if two else (-16, -18)       # sem contar: braço em baixo
    if tL[0] > tR[0]:
        tL, tR = tR, tL
    pose = RG.lean_pose((tL, tR), arm=2.0)
    L1 = max(21 * 1.3, max(math.dist(pose["neck"], tL), math.dist(pose["neck"], tR)) / 2 * 1.05)
    for s_, tg in (("L", tL), ("R", tR)):
        pose["elb" + s_], pose["hand" + s_] = neon._outer_joint(pose["neck"], tg, L1, L1, 0.0)
    (hx, hy), ang, k = xf
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(ang)
    ctx.scale(k, k)
    HD.referee(ctx, gctx, pose, dark, style="flat")
    ctx.restore()
    if two:
        RG.count_hand(ctx, gctx, hL[0], hL[1], 115, 5, -0.12, dark, LINE, 0.0, HD.REF_SKIN)
    RG.count_hand(ctx, gctx, hR[0], hR[1], 115, n - 5 if two else n, 0.12, dark, LINE, 0.0, HD.REF_SKIN)


def draw_disc(ctx, gctx, t, pulse):
    """DISCIPLINE (dourado) entra no escuro e estende a mão. No drop puxa-te e desaparece."""
    s = ramp(t, T_DISC, T_DISC + 0.55) * (1 - ramp(t, DROP + 0.05, DROP + 0.25))
    if s <= 0.01:
        return None
    up = ramp(t, DROP - 0.05, DROP + 0.3)
    off = (1 - ramp(t, T_DISC, T_DISC + 0.55)) * 500
    head = (790, 420 - off - 1100 * up)
    xf = RG.lean_xf((760, -150), head, 6.6)
    hand = (540, 880 - off * 0.3 - 1100 * up)
    wrist = (hand[0] + 8, hand[1] - 70)
    pose = RG.lean_pose((RG.to_local(xf, wrist), (22, -52)), arm=2.2)
    (hx, hy), ang, k = xf
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(ang)
    ctx.scale(k, k)
    HD.draw(ctx, gctx, pose, DISC, "DISCIPLINE", s, 0.0, rot0=ang)
    ctx.restore()
    # aura dourada suave à volta da mão (é a única luz na escuridão)
    rg = cairo.RadialGradient(hand[0], hand[1], 0, hand[0], hand[1], 420)
    rg.add_color_stop_rgba(0, 1.0, 0.85, 0.45, 0.35 * s * (0.8 + 0.2 * pulse))
    rg.add_color_stop_rgba(1, 1.0, 0.8, 0.3, 0)
    ctx.set_source(rg)
    ctx.paint()
    RG.open_hand(ctx, gctx, hand, 1.9, math.pi / 2, s, 0.0, LINE, tuple(0.06 + 0.62 * c for c in DISC))
    return hand


# ======================= as tuas luvas =======================
GUARD_L, GUARD_R = (250, 1500), (835, 1530)


def punch_k(t, tt, slow=False):
    if slow:
        return ramp(t, tt - 0.72, tt) * (1 - ramp(t, tt + 0.35, tt + 1.2))
    if t < tt - 0.13:
        return 0.0
    if t < tt:
        u = (t - (tt - 0.13)) / 0.13
        return 1 - (1 - u) ** 3
    if t < tt + 0.06:
        return 1.0
    return 1 - ramp(t, tt + 0.06, tt + 0.3)


def draw_gloves(ctx, gctx, t, pulse, info, disc_hand):
    g = 0.6 + 0.5 * pulse
    if t < DROP - 0.35:
        return
    if t < DROP + 0.25:       # a tua luva sobe e agarra a mão dourada
        u = ramp(t, DROP - 0.35, DROP)
        hand = disc_hand or (540, 1010)
        gx, gy = lerp(720, hand[0] + 30, u), lerp(2150, hand[1] + 230, u)
        if t > DROP:
            gy += 900 * ramp(t, DROP, DROP + 0.3)
        cuff = RG.glove(ctx, gctx, gx, gy, 1.15, -0.25, 1, glow=0, col=LINE, fill=GLOVE_FILL)
        RG.forearm(ctx, gctx, (900, 2300), cuff, 170, 110, glow=0, col=LINE, fill=SLEEVE)
        RG.glove(ctx, gctx, gx, gy, 1.15, -0.25, 1, glow=0, col=LINE, fill=GLOVE_FILL)
        return
    up = ramp(t, DROP + 0.2, DROP + 0.5)
    bob = 16 * math.sin(2 * math.pi * (t - DROP) / P) + 14 * pulse
    L = [GUARD_L[0], GUARD_L[1] + bob + (1 - up) * 600, 1.0, 0.18]
    Rr = [GUARD_R[0], GUARD_R[1] + bob * 0.8 + (1 - up) * 650, 1.05, -0.18]
    ex = info.get("exc")
    head = ex["head"] if ex else (540, 700)
    chest = ex["chest"] if ex else (540, 820)
    for tt, ty in EVENTS + [(T_KO, "KO")]:
        if ty == "block":
            k = ramp(t, tt - 0.2, tt - 0.04) * (1 - ramp(t, tt + 0.15, tt + 0.4))
            L[0], L[1], L[2] = lerp(L[0], 450, k), lerp(L[1], 1090, k), lerp(L[2], 1.3, k)
            Rr[0], Rr[1], Rr[2] = lerp(Rr[0], 640, k), lerp(Rr[1], 1100, k), lerp(Rr[2], 1.35, k)
            L[3], Rr[3] = lerp(L[3], 0.05, k), lerp(Rr[3], -0.05, k)
        elif ty in ("L", "R", "UL", "KO"):
            k = punch_k(t, tt, slow=(ty == "KO"))
            if k <= 0:
                continue
            G = L if ty in ("L", "UL") else Rr
            tgt = chest if ty == "UL" else head
            tx, ty_ = tgt[0] + (-20 if G is L else 20), tgt[1] + (40 if ty == "UL" else 10)
            G[0], G[1] = lerp(G[0], tx, k), lerp(G[1], ty_, k)
            G[2] = lerp(G[2], 0.58 if ty != "KO" else 0.62, k)
            G[3] = lerp(G[3], 0.0, k)
    # braços no ar no fim
    arms = ramp(t, T_SPOT + 0.1, T_SPOT + 0.7)
    if arms > 0:
        L[0], L[1], L[2], L[3] = lerp(L[0], 175, arms), lerp(L[1], 470, arms), lerp(L[2], 1.05, arms), lerp(L[3], -0.3, arms)
        Rr[0], Rr[1], Rr[2], Rr[3] = lerp(Rr[0], 905, arms), lerp(Rr[1], 450, arms), lerp(Rr[2], 1.05, arms), lerp(Rr[3], 0.3, arms)
    order = sorted([(L, -1, (-60, 2250)), (Rr, 1, (1140, 2250))], key=lambda it: -it[0][2])
    for G, side, base in order:
        if arms > 0:
            base = (lerp(base[0], -160 if side < 0 else 1240, arms), lerp(base[1], 1700, arms))
        cuff = RG.glove(ctx, gctx, G[0], G[1], G[2], G[3], side, glow=0, col=LINE, fill=GLOVE_FILL)
        w1 = 104 * G[2]
        RG.forearm(ctx, gctx, base, cuff, 190, w1, glow=0, col=LINE, fill=SLEEVE)
        RG.glove(ctx, gctx, G[0], G[1], G[2], G[3], side, glow=0, col=LINE, fill=GLOVE_FILL)


# ======================= alvos dos holofotes =======================
def spot_targets(t, beat_i):
    if t < DROP:
        return [((0.15, -0.8), 1.0), ((0.3, -0.5), 0.8), ((-0.3, -1.0), 0.8)]
    if t >= T_SPOT:
        return [((0.0, -0.05), 1.3)]
    out = []
    for j in range(4):
        ph = j * 1.57 + beat_i * 0.9
        out.append(((1.7 * math.sin(ph), 0.6 + 1.5 * math.cos(ph)), 0.9))
    return out



# ======================= gancho: grande plano lateral do soco =======================
HERO = (0.34, 0.36, 0.44)            # tu: capuz cinzento-escuro, luvas brancas, "YOU" no peito


def render_hook(t, surf, glow, final, tmp, small):
    """0–1,25 s: de lado, em câmara lenta, a luva do EXCUSES acerta-te na cara; a cabeça vai para trás."""
    pulse_raw = SYNC.pulse(t)
    pulse = 0.6 * pulse_raw
    beat_i = max(0, SYNC.beat_index(t))
    # câmara de lado (fundo da arena desfocado), a aproximar devagar e a tremer no impacto
    sh = 0.0 if t < T_IMPACT else 0.05 * math.exp(-(t - T_IMPACT) / 0.18)
    sy_, sp_, sr_ = shake(t, sh, 7)
    cam = Cam(focal=700)
    cam.set((-0.2, 1.55, -2.6), 0.08 + sy_ + 0.05 * t, 0.06 + sp_, -0.06 + sr_ + 0.05 * t, focal=700 + 60 * t)
    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    ctx.set_source_rgb(0.006, 0.006, 0.014)
    ctx.paint()
    gctx.set_operator(cairo.OPERATOR_CLEAR)
    gctx.paint()
    gctx.set_operator(cairo.OPERATOR_OVER)
    A = ARENA
    targets = [((0.0, 0.0), 1.0), ((0.6, 0.3), 0.8)]
    with cam.rolled(ctx, gctx):
        A.haze(ctx, cam, 0.9, pulse)
        A.truss(ctx, gctx, cam, t, 0.9, pulse, beat_i)
        A.ring(ctx, gctx, cam, t, 0.9, pulse, beat_i)
        A.crowd(ctx, gctx, cam, t, 0.9, pulse, beat_i, 0.6, cheer=0.6)
        A.ring(ctx, gctx, cam, t, 0.9, pulse, beat_i)
        A.ropes(ctx, gctx, cam, t, 0.9, pulse, beat_i)
        A.beams(ctx, gctx, cam, targets, 0.9, pulse, beat_i)
    add_glow_hq(surf, glow, gain=0.9, seed=int(t * FPS))
    RG.dizzy(surf, tmp, small, 0.0, 1.0, t)               # profundidade de campo: fundo desfocado
    RG.dizzy(surf, tmp, small, 0.0, 0.8, t)
    ctx = cairo.Context(surf)
    gctx.set_operator(cairo.OPERATOR_CLEAR)
    gctx.paint()
    gctx.set_operator(cairo.OPERATOR_OVER)
    # tempo do soco: aproxima-se em câmara lenta, impacto, congela, a cabeça vai para trás
    u = clamp(t / T_IMPACT)
    approach = u ** 2.2
    after = max(0.0, t - T_IMPACT - 0.1)          # 0,1 s congelado no impacto
    snap = 1 - math.exp(-after / 0.18) if t > T_IMPACT + 0.1 else 0.0
    face = (470, 860)
    # tu (de PERFIL, à esquerda, a olhar para a direita): o soco atira-te a cabeça para trás
    k = 9.5
    nx, ny = face[0] - 11.5 * k - 300 * snap, face[1] + 18.5 * k + 110 * snap   # pescoço (cara em `face`)
    rot = -0.6 * snap + 0.03 * math.sin(t * 3)
    ctx.save()
    ctx.translate(nx, ny)
    ctx.rotate(rot)
    HD.profile(ctx, k, HERO, "YOU", guard=0.25 - 0.5 * snap)
    ctx.restore()
    # luva do EXCUSES (de perfil) a entrar pela direita, com o braço vermelho
    gx = lerp(1180, face[0] + 250, approach) - 260 * snap
    gy = lerp(780, face[1] - 10, approach) + 60 * snap
    grot = 0.08 - 0.3 * snap
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for wd, col in ((250, LINE), (236, tuple(0.06 + 0.62 * c for c in EXC))):
        ctx.set_source_rgba(*col, 1)
        ctx.set_line_width(wd)
        ctx.move_to(gx + 170, gy + 10)
        ctx.line_to(gx + 900, gy + 140)
        ctx.stroke()
    ctx.restore()
    RG.glove_side(ctx, gx, gy, 1.55, EXC, grot)
    # riscos de velocidade horizontais na aproximação
    if t < T_IMPACT:
        r = random.Random(12)
        for _ in range(34):
            yy = r.uniform(300, 1500)
            L = r.uniform(200, 600)
            xx = gx + 200 + r.uniform(0, 500)
            ctx.set_source_rgba(1, 1, 1, 0.25 * u)
            ctx.set_line_width(r.uniform(2, 5))
            ctx.move_to(xx, yy)
            ctx.line_to(xx + L, yy)
            ctx.stroke()
    # impacto: onda de choque, faíscas, suor
    ia = t - T_IMPACT
    cx_, cy_ = face[0] + 70, face[1] - 20
    if ia >= 0:
        for j, (r0, wd) in enumerate(((60, 26), (20, 12))):
            R = r0 + 1400 * (ia ** 0.6)
            a_ = max(0.0, 1 - ia / 0.45)
            ctx.set_source_rgba(1, 1, 1, 0.8 * a_)
            ctx.set_line_width(wd * a_ + 1)
            ctx.arc(cx_, cy_, R * (1 - 0.3 * j), 0, 2 * math.pi)
            ctx.stroke()
        RG.burst(ctx, gctx, cx_, cy_, ia, 31, [(1, 0.95, 0.7), (1, 0.6, 0.2), WHITE], 50, (600, 1600), life=0.7,
                 grav=500, size=(3, 8))
        RG.sweat(ctx, cx_ - 40, cy_, ia, 5, 18, 0.9)
        # raios de impacto (estilo banda desenhada)
        a_ = max(0.0, 1 - ia / 0.25)
        if a_ > 0:
            r = random.Random(3)
            for _ in range(16):
                an = r.uniform(0, 2 * math.pi)
                r0, r1 = r.uniform(90, 140), r.uniform(260, 520)
                ctx.set_source_rgba(1, 0.95, 0.6, 0.9 * a_)
                ctx.set_line_width(r.uniform(5, 12))
                ctx.move_to(cx_ + math.cos(an) * r0, cy_ + math.sin(an) * r0)
                ctx.line_to(cx_ + math.cos(an) * r1, cy_ + math.sin(an) * r1)
                ctx.stroke()
    add_glow_hq(surf, glow, gain=1.0, seed=int(t * FPS) + 1)
    # transição: a visão desfoca e cais (o FPV começa em T_HOOK)
    wh = ramp(t, T_HOOK - 0.35, T_HOOK)
    RG.dizzy(surf, tmp, small, 0.8 * wh, 0.9 * wh, t)
    RG.vignette(cairo.Context(surf), 0.55 + 0.3 * wh)
    # composição + zoom-murro no impacto
    z = 1 + 0.06 * math.exp(-max(0, ia) / 0.15) * (ia >= 0) + 0.012 * pulse_raw + 0.04 * t
    fctx = cairo.Context(final)
    fctx.set_source_rgb(0, 0, 0)
    fctx.paint()
    fctx.save()
    fctx.translate(cx_, cy_)
    fctx.scale(z, z)
    fctx.translate(-cx_, -cy_)
    fctx.set_source_surface(surf, 0, 0)
    fctx.paint()
    fctx.restore()
    fl = 0.55 * math.exp(-ia / 0.08) if ia >= 0 else 0.0
    fl += 0.6 * ramp(t, T_HOOK - 0.15, T_HOOK)
    if fl > 0.005:
        fctx.set_source_rgba(1, 0.97, 0.92, clamp(fl, 0, 0.75))
        fctx.paint()
    draw_text(fctx, HANDLE, 34, 262, 22, (0.9, 0.9, 0.95, 0.6), 1.5)
    add_grain(final, 3.0, seed=int(t * FPS))


# ======================= frame =======================
SHARDS = RG.shards(9, 340, 160, 400, 380)


def big_number(ctx, txt, x, y, size, alpha, col=WHITE, scale=1.0, glow=0.9):
    label(ctx, txt, x, y, size, col, alpha, glow, scale=scale, lite=0.5)


def draw_count(ctx, t, pulse):
    """Número gigante da contagem (fixo no ecrã)."""
    if t >= DROP + 0.9:
        return
    n = ref_count(t)
    if n == 0:
        return
    tn = count_time(t)
    age = t - tn
    pop = 1 + 0.35 * math.exp(-age / 0.12) + 0.06 * pulse
    turn = 1 - looking_up(t) if t < DROP else 0.0
    a = 1 - 0.3 * turn
    dark = 1 - 0.6 * ramp(t, T_DARK - 0.3, T_DARK)
    y = 520 - 140 * turn
    sz = 330 - 140 * turn
    txt = f"{n}" if t < DROP else "9"
    slow = window(t, 4.0, T_DARK, 0.6)
    col = WHITE if n < 9 else (1.0, 0.85, 0.85)
    if t < DROP:
        big_number(ctx, txt, 540, y, sz, a * dark, col, pop * (1 + 0.03 * slow * math.sin(t * 2)))
        if slow > 0:            # contagem em câmara lenta: "eco" do número a crescer devagar
            ea = 0.18 * slow * dark
            big_number(ctx, txt, 540, y + 20, sz, ea, col, pop * (1.12 + 0.08 * math.sin(amb(t) * 3)), 0.4)
    else:
        age = t - DROP

        def draw(c, al):
            big_number(c, "9", 540, 520, 330, al, (1.0, 0.85, 0.85), 1.0)
        RG.shatter_text(ctx, SHARDS, age, draw)


def draw_texts(ctx, t, pulse, info):
    # falas: uma de cada vez, em baixo (por cima das pernas), na cor de quem fala. Nomes estão no peito.
    lines = [
        (5.75, 7.0, FEAR, ["STAY DOWN."]),
        (7.45, 8.5, EGO, ["YOU DIDN'T", "EVEN WANT THIS."]),
        (9.7, 10.7, DRUGS, ["SOMETHING TO", "NUMB THE PAIN…"]),
        (11.15, 11.95, MOT, ["GET UP!!"]),
    ]
    for t0, t1, col, txt in lines:
        a = window(t, t0, t1, 0.18)
        if a <= 0:
            continue
        p = neon.pop(t - t0, 0.3)
        sh = (1 + 0.035 * math.sin(t * 40)) if col is MOT else 1.0
        y0 = 1400 if len(txt) == 1 else 1340
        for j, s_ in enumerate(txt):
            label(ctx, s_, 540, y0 + j * 96, 96 if col is MOT else 84, col, a, 0.9 + 0.4 * pulse, scale=p * sh,
                  lite=0.3)
    # DISCIPLINE: "GET UP."
    a = ramp(t, T_DISC + 0.4, T_DISC + 0.6) * (1 - ramp(t, DROP, DROP + 0.12))
    if a > 0:
        p = neon.pop(t - T_DISC - 0.4, 0.3)
        label(ctx, "GET UP.", 540, 1390, 150, GOLD, a, 1.2 + 0.5 * pulse, scale=p, lite=0.35)


def final_phrase(ctx, t, pulse):
    rows = [(T_L1, "DON'T MAKE", WHITE, 100, 760), (T_L2, "EXCUSES.", (1.0, 0.32, 0.30), 160, 910),
            (T_L3, "YOU'VE GOT THIS!", GOLD, 112, 1075)]
    grow = 1 + 0.05 * ramp(t, T_L1, 30)
    from lib.core import text_width
    for t0, txt, col, sz, y in rows:
        if t < t0:
            continue
        sz = min(sz, sz * 760 / max(1.0, text_width(ctx, txt, sz, sz * 0.03)))   # cabe em ~760 px (fora dos botões)
        p = neon.pop(t - t0, 0.28)
        a = clamp((t - t0) / 0.12)
        label(ctx, txt, 540, y, sz, col, a, 0.9 + 0.5 * pulse, scale=p * grow, lite=0.4 if col is not WHITE else 0.6)


def render_frame(t, surf, glow, final, tmp, small):
    if t < T_HOOK:
        return render_hook(t, surf, glow, final, tmp, small)
    pulse_raw = SYNC.pulse(t)
    post = t >= DROP
    half = 0.45 * SYNC2.pulse(t, 0.09) * SYNC.energy(t) if post else 0.0
    pk = 0.6 if not post else 1.0
    pulse = clamp(max(pulse_raw, half) * pk)
    beat_i = max(0, SYNC.beat_index(t))
    st = camera(t)
    cam = Cam(focal=st["focal"])
    cam.set(st["pos"], st["yaw"], st["pitch"], st["roll"], focal=st["focal"])
    dark = window(t, T_DARK, DROP + 0.05, 0.35)
    light = (0.8 + 0.25 * post) * (1 - 0.8 * dark) * (1 - 0.35 * ramp(t, 9.0, T_DARK))
    targets = spot_targets(t, beat_i)

    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    ctx.set_source_rgb(0.006, 0.006, 0.014)
    ctx.paint()
    gctx.set_operator(cairo.OPERATOR_CLEAR)
    gctx.paint()
    gctx.set_operator(cairo.OPERATOR_OVER)
    info = {}
    A = ARENA
    flash_crowd = 0.0
    if post:
        flash_crowd = 0.5 + 0.5 * ramp(t, T_SPOT, T_SPOT + 0.5)
    with cam.rolled(ctx, gctx):
        A.haze(ctx, cam, light, pulse)
        A.truss(ctx, gctx, cam, t, light, pulse, beat_i)
        A.ring(ctx, gctx, cam, t, light, pulse, beat_i)   # chão da arena + lona (desenha o chão primeiro)
        A.crowd(ctx, gctx, cam, t, light, pulse, beat_i, flash_crowd, cheer=0.3 + 0.7 * post)
        for bx in (-2.9, 2.9):           # tarjas dos adeptos
            RG.banner(ctx, cam, t + bx, light, pulse, bx, 1.9, 3.1, 8.6, 4.6)
        A.balcony(ctx, gctx, cam, light, pulse)
        A.ring(ctx, gctx, cam, t, light, pulse, beat_i)   # lona por cima das filas baixas
        A.pools(ctx, cam, targets, light, pulse)
        draw_mot(ctx, gctx, cam, t, pulse, info)          # fora das cordas: antes delas
        A.ropes(ctx, gctx, cam, t, light, pulse, beat_i)
        A.beams(ctx, gctx, cam, targets, light, pulse, beat_i, strength=1.0 + 0.6 * ramp(t, T_SPOT, T_SPOT + 0.4))
        draw_exc(ctx, gctx, cam, t, pulse, info)
        draw_voices(ctx, gctx, cam, t, pulse, info)
        draw_ref(ctx, gctx, cam, t, pulse, st)
    # faíscas: impactos e o EXCUSES a desfazer-se
    ex = info.get("exc")
    for tt in HITS:
        age = t - tt
        if 0 <= age < 0.6 and ex:
            hx, hy = ex["head"]
            big = tt == T_KO
            RG.burst(ctx, gctx, hx, hy + 20, age * (0.5 if big else 1), int(tt * 100),
                     [(1, 0.9, 0.6), EXC, WHITE], 60 if big else 26, (500, 1300) if big else (300, 900),
                     life=0.6 if not big else 1.2)
    if t >= T_KO + 0.3 and t < T_KO + 2.2:
        st_e = exc_state(T_KO + 0.35)
        bb = cam.billboard(st_e["foot"], 2.6, 120.0)
        if bb:
            x, y, k, z = bb
            r = random.Random(77)
            pts = []
            for a_, b_ in (("neck", "hip"), ("hip", "kneeL"), ("kneeL", "footL"), ("hip", "kneeR"), ("kneeR", "footR"),
                           ("neck", "elbL"), ("elbL", "handL"), ("neck", "elbR"), ("elbR", "handR"), ("head", "head")):
                for _ in range(9):
                    u = r.random()
                    pa, pb = st_e["pose"][a_], st_e["pose"][b_]
                    pts.append((pa[0] + (pb[0] - pa[0]) * u, (pa[1] + (pb[1] - pa[1]) * u) * st_e["sy"]))
            for j, (qx, qy) in enumerate(pts):
                d0 = T_KO + 0.3 + r.random() * 0.6
                age = t - d0
                if age < 0:
                    continue
                RG.burst(ctx, gctx, x + k * qx, y + k * qy, age, 500 + j, [(1, 0.55, 0.2), EXC, (1, 0.9, 0.6)],
                         3, (60, 260), life=1.0, grav=-120, size=(2, 5))
    # holofote em ti no fim
    sp = ramp(t, T_SPOT - 0.05, T_SPOT + 0.4)
    if sp > 0:
        neon.god_rays(ctx, gctx, W / 2, -200, sp * (0.4 + 0.3 * pulse), t, (1.0, 0.95, 0.85), n=16, length=2300, seed=6)
        rg = cairo.RadialGradient(W / 2, -100, 0, W / 2, -100, 1500)
        rg.add_color_stop_rgba(0, 1, 0.97, 0.9, 0.55 * sp)
        rg.add_color_stop_rgba(1, 1, 0.9, 0.7, 0)
        ctx.set_source(rg)
        ctx.paint()
    # riscos de velocidade no levantar e no soco final
    sl = window(t, DROP, DROP + 0.5, 0.06) + 0.7 * window(t, T_KO - 0.5, T_KO + 0.25, 0.1)
    if sl > 0:
        r = random.Random(4)
        for _ in range(50):
            a = r.uniform(0, 2 * math.pi)
            rr = (r.random() + t * r.uniform(1.8, 2.8)) % 1.0
            r0, L = 240 + rr * rr * 1200, r.uniform(80, 260) * (0.5 + rr)
            al = sl * clamp(rr * 3) * (1 - rr) * 0.7
            for c, wd in ((gctx, 6), (ctx, 1.8)):
                c.set_source_rgba(*WHITE, al)
                c.set_line_width(wd)
                c.move_to(W / 2 + math.cos(a) * r0, H / 2 + math.sin(a) * r0)
                c.line_to(W / 2 + math.cos(a) * (r0 + L), H / 2 + math.sin(a) * (r0 + L))
                c.stroke()
    # partículas em cada batida (depois do drop)
    if post and t < T_SPOT + 3:
        for j in (beat_i, beat_i - 1):
            if 0 <= j < len(SYNC.beats):
                RG.burst(ctx, gctx, W / 2, H * 0.45, t - SYNC.beats[j], 2000 + j,
                         [(1.0, 0.25, 0.65), (0.2, 0.85, 1.0), GOLD], 16, (600, 1100), life=0.6, grav=200,
                         alpha=0.6, size=(2, 4))
    # visão em túnel: escurece as bordas durante a contagem; escuro na pausa
    tun = 0.5 + 0.35 * ramp(t, 4.0, T_DARK) - 0.3 * post
    RG.vignette(ctx, tun + 0.1 * pulse * (1 - post), inner=lerp(420, 220, ramp(t, 4, T_DARK)) if not post else 420)
    if dark > 0:
        ctx.set_source_rgba(0, 0, 0, 0.55 * dark)
        ctx.paint()
    disc_hand = draw_disc(ctx, gctx, t, pulse)
    draw_gloves(ctx, gctx, t, pulse, info, disc_hand)
    add_glow_hq(surf, glow, gain=0.95 + (0.3 if not post else 0.7) * pulse, seed=int(t * FPS))
    # visão desfocada/dupla (pancada), a pulsar com a batida
    lying = st["lying"]
    dv = lying * ((0.95 - 0.55 * ramp(t, T_HOOK, 4.6)) + 0.25 * pulse) * (1 - 0.7 * dark)
    bl = lying * (0.5 * (1 - ramp(t, T_HOOK, 4.6)) + 0.18 + 0.2 * pulse) * (1 - 0.6 * dark)
    RG.dizzy(surf, tmp, small, dv, bl, t)
    if t < DROP + 0.5:     # arrasto nas viragens rápidas da cabeça
        d = 1 / FPS
        f = st["focal"]
        RG.smear(surf, tmp, (YAW(t) - YAW(t - d)) * f * 0.9, -(PITCH(t) - PITCH(t - d)) * f * 0.9)

    # composição: zoom-murro na batida
    z = 1 + (0.012 if not post else 0.028) * pulse_raw
    fctx = cairo.Context(final)
    fctx.set_source_rgb(0, 0, 0)
    fctx.paint()
    fctx.save()
    fctx.translate(W / 2, H * 0.48)
    fctx.scale(z, z)
    fctx.translate(-W / 2, -H * 0.48)
    fctx.set_source_surface(surf, 0, 0)
    fctx.paint()
    fctx.restore()
    fl = 0.0
    for tt, a in ([(T_HOOK, 0.5), (DROP, 0.42), (T_KO, 0.45), (T_SPOT, 0.3)] + [(h, 0.12) for h in HITS[:-1]]
                  + [(tt, 0.08) for tt, ty in EVENTS if ty == "block"]):
        if t >= tt:
            fl += a * math.exp(-(t - tt) / 0.1)
    if fl > 0.005:
        fctx.set_source_rgba(1.0, 0.96, 0.9, clamp(fl, 0, 0.6))
        fctx.paint()
    draw_count(fctx, t, pulse)
    draw_texts(fctx, t, pulse, info)
    final_phrase(fctx, t, pulse)
    draw_text(fctx, HANDLE, 34, 262, 22, (0.9, 0.9, 0.95, 0.6), 1.5)
    add_grain(final, 3.0, seed=int(t * FPS))


def _surfaces():
    s = [cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H) for _ in range(4)]
    return s + [cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 8 + 1, H // 8 + 1)]


def render_range(args):
    a, b, path, sheet_frames = args
    ensure_font()
    surf, glow, final, tmp, small = _surfaces()
    writer = Writer(path, silent_audio=False, crf=16) if path else None
    out = {}
    for f in range(a, b):
        t = f / FPS
        render_frame(t, surf, glow, final, tmp, small)
        if writer:
            writer.write(final)
        if f in sheet_frames:
            p = os.path.join(ROOT, "out", f"_{VER}_f{f:03d}.png")
            final.write_to_png(p)
            out[sheet_frames[f]] = p
        if (f - a) % 60 == 0:
            print(f"  frame {f} ({t:.1f}s)", flush=True)
    if writer:
        writer.close()
    return out


def make_sheet(imgs, path):
    from PIL import Image, ImageDraw, ImageFont
    keys = sorted(imgs)
    tw, th = 270, 480
    sheet = Image.new("RGB", (tw * len(keys) + 10 * (len(keys) + 1), th + 60), (20, 20, 20))
    font = ImageFont.truetype(os.path.expanduser("~/.fonts/Oswald-Bold.ttf"), 30)
    d = ImageDraw.Draw(sheet)
    for j, k in enumerate(keys):
        im = Image.open(imgs[k]).convert("RGB").resize((tw, th), Image.LANCZOS)
        x = 10 + j * (tw + 10)
        sheet.paste(im, (x, 50))
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


def setup():
    global SYNC, SYNC2, ARENA
    ensure_font()
    SYNC = BeatSync.from_audio(MUSIC, DROP, duration=DURATION + 1, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
    SYNC2 = BeatSync.grid(MUSIC_BPM * 2, DROP, DURATION + 1)
    ARENA = RG.Arena(3)
    print(f"música: BPM {SYNC.bpm} (deteção librosa {SYNC.info['bpm']}), drop detetado {SYNC.info['drop']} s "
          f"(usado {MUSIC_DROP}) -> começar no segundo {SYNC.offset:.2f}; drop do vídeo aos {DROP:.2f} s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="só estes tempos (s), separados por vírgula")
    ap.add_argument("--dump", help="pasta para os PNG de --frames")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--sheet", default=os.path.join(ROOT, "out", VER + "_frames.png"))
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    args = ap.parse_args()
    setup()

    if args.frames:
        surf, glow, final, tmp, small = _surfaces()
        d = args.dump or os.path.join(ROOT, "out", "_frames")
        os.makedirs(d, exist_ok=True)
        for s in args.frames.split(","):
            f = int(round(float(s) * FPS))
            render_frame(f / FPS, surf, glow, final, tmp, small)
            final.write_to_png(os.path.join(d, f"t{f / FPS:05.2f}.png"))
        print("frames em", d)
        return

    sheet_t = [0, 2, 7, 12, 14, 15, 20, 25, 29]
    sheet_f = {int(round(s * FPS)): s for s in sheet_t}
    n = args.jobs
    bounds = [round(i * NF / n) for i in range(n + 1)]
    tmpd = os.path.join(ROOT, "out", "_seg")
    os.makedirs(tmpd, exist_ok=True)
    jobs = [(bounds[i], bounds[i + 1], os.path.join(tmpd, f"seg{i}.mp4"),
             {f: s for f, s in sheet_f.items() if bounds[i] <= f < bounds[i + 1]}) for i in range(n)]
    with mp.get_context("fork").Pool(n) as pool:
        res = pool.map(render_range, jobs)
    imgs = {}
    for r in res:
        imgs.update(r)
    lst = os.path.join(tmpd, "list.txt")
    with open(lst, "w") as fh:
        for j in jobs:
            fh.write(f"file '{os.path.abspath(j[2])}'\n")
    # final SEM áudio
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-preset", "slow", "-crf", "23", "-tune", "grain", "-pix_fmt", "yuv420p",
                    "-an", "-movflags", "+faststart", args.out], check=True)
    print("vídeo:", args.out)
    prev = args.out.replace(".mp4", "_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-ss", f"{max(0.0, SYNC.offset):.3f}",
                    "-i", MUSIC, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-t", f"{DURATION:.2f}", prev], check=True)
    print("pré-visualização com música:", prev)
    for j in jobs:
        os.remove(j[2])
    os.remove(lst)
    if imgs:
        make_sheet(imgs, args.sheet)


if __name__ == "__main__":
    main()
