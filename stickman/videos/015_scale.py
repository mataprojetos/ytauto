"""Stickman #015 · "YOU VS. THE SCALE" — sequela do #005 crowd (estilo NÉON, mesmo ritmo e letras).

Balança gigante de néon: prato da esquerda "YOUR DREAM" (dourado) com YOU pendurado na borda a puxá-lo para
baixo; prato da direita "EXCUSES" (vermelho-escuro). A inclinação (e o ponteiro do mostrador) é o placar.
Fear, Doubt, Laziness e What Will They Think saltam para o prato das desculpas; Motivation ajuda e desiste.
DAY 120: YOU pendurado lá no alto, a escorregar. DROP 17,00 s: Discipline cai num relâmpago no teu prato;
Obsession a seguir; PUSH batida a batida; DAY 365 o teu prato bate no chão e os inimigos voam do ecrã.
Fecha com "YOUR DREAM." ao centro, dentro da luz dourada.

Sem áudio no ficheiro final. Pré-visualização com Stakillaz a começar aos 3,97 s (drop da música 20,97 -> 17,00).

    python3 stickman/videos/015_scale.py                     # -> out/scale_v1.mp4 + preview + folha
    python3 stickman/videos/015_scale.py --frames 0,17 --dump /tmp/f
"""
import argparse
import math
import os
import random
import subprocess
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import FPS, H, THIN, W, Writer, clamp, draw_text, ensure_font, lerp, pchip, ramp, smooth, text_width  # noqa: E402
from lib.fx import Particles, add_glow_hq, add_grain  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon as N  # noqa: E402
from lib.scale import Balance, draw_rope, rope_hang_pose, spotlight, strain_marks, tug_pose  # noqa: E402
from lib.beats import BeatSync  # noqa: E402

S.set_scale(1.3)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "scale_v5"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
MUSIC_DROP, MUSIC_BPM = 20.97, 129.2
HANDLE = "@ThePsychArena"

DURATION = 30.0
DROP = 17.00
NF = int(DURATION * FPS)
P = 60.0 / MUSIC_BPM


def snap(t):
    return DROP + round((t - DROP) / P) * P


# ---------- layout ----------
FLOOR = 1340
TITLE_Y = 330
BASE_Z = 1.08                    # cena maior (a balança enchia pouco o ecrã)
Z_ANCHOR = (W / 2, 1010)
TEXT_MAX_X = W / 2 + (880 - W / 2) / BASE_Z     # 880 no ecrã depois do zoom
B = Balance(pivot=(W / 2, 780), arm=275, hang=380, pan_hw=125, bowl=46)
TMAX = B.max_tilt(FLOOR)            # ~29°: o prato que desce bate no chão

T_FEAR, T_MOT, T_DOUBT, T_MOTGO = snap(2.9), snap(4.9), snap(6.9), snap(8.9)
T_LAZY, T_WWTT, T_QUIT = snap(10.9), snap(12.8), snap(14.2)
T_OBS, T_PUSH, T_WIN, T_END = snap(21.0), snap(23.9), snap(27.0), snap(28.0)
T_DARK = DROP - 0.45
PHRASE = [("HAVE YOU EVER BEEN", T_END), ("HANGING BY A THREAD?", T_END + 0.6)]
HOP = 0.45                           # duração do salto para o prato
LAND = 0.15                          # aterra LAND s depois do título

GOLD = (1.0, 0.80, 0.30)
EXC = (0.80, 0.10, 0.14)
COL = {"YOU": N.YOU_GREEN, "FEAR": N.WD_STRESS, "MOTIVATION": N.WD_MOT_BLUE, "DOUBT": N.WD_FAILURE,
       "LAZINESS": (0.62, 0.64, 0.72), "WHAT WILL\nTHEY THINK": N.WD_LONELY, "DISCIPLINE": N.WD_GOLD,
       "OBSESSION": N.WD_GOLD_HOT}

STAGES = [(0.0, "YOU VS. YOUR EXCUSES.", 1), (T_FEAR, "FEAR JOINS.", 7), (T_MOT, "MOTIVATION HELPS.", 14),
          (T_DOUBT, "DOUBT JOINS.", 30), (T_MOTGO, "MOTIVATION LETS GO.", 45), (T_LAZY, "LAZINESS JOINS.", 60),
          (T_WWTT, "WHAT WILL THEY THINK JOINS.", 90), (T_QUIT, "ONE STEP FROM QUITTING.", 120),
          (DROP, "THEN DISCIPLINE SHOWS UP.", 150), (T_OBS, "OBSESSION JOINS.", 200), (T_PUSH, "PUSH.", 300),
          (T_WIN, "YOUR EXCUSES LOSE.", 365)]

# inclinação (graus; > 0 = contra ti)
TILT = pchip([(0, 0), (T_FEAR + LAND, 0), (T_FEAR + 0.7, 10), (T_MOT + LAND, 10), (T_MOT + 0.75, 1),
              (T_DOUBT + LAND, 1), (T_DOUBT + 0.7, 11), (T_MOTGO + 0.25, 11), (T_MOTGO + 0.8, 18),
              (T_LAZY + LAND, 18), (T_LAZY + 0.6, 25), (T_WWTT + LAND, 25), (T_WWTT + 0.6, 27.6),
              (T_QUIT, 27.8), (16.3, TMAX), (DROP, TMAX), (DROP + 0.35, 25), (T_OBS, 24),
              (T_OBS + 0.45, 15), (T_PUSH, 14)])
PUSH_TO = -12.0
N_PUSH = max(1, round((T_WIN - T_PUSH) / P))
# impulsos (instante, amplitude): o braço oscila depois de cada aterragem
KICKS = [(-0.25, 4.0), (T_FEAR + LAND, 3.0), (T_MOT + LAND, -2.5), (T_DOUBT + LAND, 3.0), (T_MOTGO + 0.25, 2.0),
         (T_LAZY + LAND, 4.0), (T_WWTT + LAND, 2.5), (DROP, -5.0), (T_OBS, -4.0), (T_WIN + 0.18, 4.5)]

ENEMIES = [  # (nome, t_in, deslocamento no prato, pose)
    ("FEAR", T_FEAR, 66, "stand"), ("DOUBT", T_DOUBT, -30, "stand"), ("LAZINESS", T_LAZY, -6, "lie"),
    ("WHAT WILL\nTHEY THINK", T_WWTT, -92, "point")]
FALL = 0.14
ALLY_SLOT = {"MOTIVATION": -40, "DISCIPLINE": -30, "OBSESSION": -88}

THOUGHTS = [
    (0.5, "YOU", "easy."), (T_FEAR + 0.55, "FEAR", "you'll fail..."), (T_MOT + 0.45, "MOTIVATION", "let's go!"),
    (T_DOUBT + 0.55, "DOUBT", "who are you kidding?"), (T_MOTGO + 0.05, "MOTIVATION", "I'm done."),
    (T_LAZY + 0.55, "LAZINESS", "tomorrow..."), (T_WWTT + 0.55, "WHAT WILL\nTHEY THINK", "they'll laugh."),
    (T_QUIT + 0.45, "YOU", "I can't..."), (15.9, "FEAR", "just let go."), (DROP + 0.35, "DISCIPLINE", "hold on."),
    (DROP + 0.8, "FEAR", "what?!"), (T_OBS + 0.4, "OBSESSION", "we don't stop."), (T_PUSH + 0.9, "FEAR", "no... no!")]
TH_DUR = 1.7


def tilt_at(t):
    if t < T_PUSH:
        th = TILT(t)
    elif t < T_WIN:
        v = (t - T_PUSH) / P
        k = int(v)
        step = (PUSH_TO - TILT(T_PUSH)) / N_PUSH
        th = TILT(T_PUSH) + step * min(N_PUSH, k + smooth(min(1, (v - k) / 0.22)))
    else:                                                 # bate no chão de golpe
        u = clamp((t - T_WIN) / 0.18)
        th = lerp(PUSH_TO, -TMAX, u * u)
    th += 1.6 * math.sin(2 * math.pi * 0.55 * t + 0.6) * (1 - ramp(t, 2.0, 3.2))
    for t0, a in KICKS:
        if t >= t0:
            dt = t - t0
            th += a * math.exp(-dt * 3.2) * math.sin(2 * math.pi * 1.4 * dt)
    if T_PUSH <= t < T_WIN:                              # tremor do PUSH
        th += 0.5 * math.sin(t * 61)
    for nm in ("DISCIPLINE", "OBSESSION"):               # cada pancada afunda um pouco o prato do sonho
        if hit_active(t, nm):
            u, _ = hit_phase(t, nm)
            th -= (1.1 if nm == "DISCIPLINE" else 0.7) * math.exp(-u * P * 9)
    return clamp(th, -TMAX, TMAX)


def sway_of(t):
    """Os pratos baloiçam ao contrário da velocidade do braço (pêndulo)."""
    v = (tilt_at(t + 0.02) - tilt_at(t - 0.02)) / 0.04
    return clamp(-1.2 * v, -26, 26)


def pans(t):
    th = tilt_at(t)
    sw = sway_of(t - 0.08)
    return th, sw, B.pan(-1, th, sw), B.pan(1, th, sw)


# ---------- poses ----------
def rot_pose(p, c, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return {k: (c[0] + (x - c[0]) * ca - (y - c[1]) * sa, c[1] + (x - c[0]) * sa + (y - c[1]) * ca)
            for k, (x, y) in p.items()}


def hop_pose(t, t0, p0, p1, height=260):
    """Salto em arco de p0 (chão) para p1 (prato). Devolve pose e se já aterrou."""
    u = clamp((t - t0) / HOP)
    x = lerp(p0[0], p1[0], smooth(u))
    y = lerp(p0[1], p1[1], u) - height * 4 * u * (1 - u)
    if u < 1:
        return S.offset(N.front_stand(0, x, "up", t), 0, y), False
    return None, True


def landing(gy, x, age, arms="down", t=0.0):
    sq = 1 - smooth(clamp(age / 0.3))
    if sq <= 0:
        return N.front_stand(gy, x, arms, t)
    K = S.K
    return N.front_hold_pose(gy, x, (x - 26 * K, gy - 58 * K), (x + 26 * K, gy - 58 * K), sq, 1.2, 22)


def enemy_pose(t, i, name, t_in, dx, kind, rcx, rim, pulse):
    land = t_in + LAND
    t0 = land - HOP
    if t < t0:
        return None
    x1 = rcx + dx
    p, landed = hop_pose(t, t0, (W + 90, FLOOR), (x1, rim))
    if not landed:
        return p
    if t >= T_WIN:                                       # catapultados para fora do ecrã
        k = t - T_WIN - 0.1
        base = landing(rim, x1, 9, "up", t)
        if k <= 0:
            return base
        vx = (-260, 180, 380, 520)[i]
        x = x1 + vx * k
        y = rim - 2300 * k + 1400 * k * k
        hip = base["hip"]
        q = S.offset(base, x - x1, y - rim)
        return rot_pose(q, (hip[0] + x - x1, hip[1] + y - rim), (5 + 3 * i) * k * (1 if i % 2 else -1))
    age = t - land
    if kind == "lie":
        q = S.lie_back_pose(rim, x1 - 30, t)
        if age < 0.35:
            q = S.blend(landing(rim, x1, age), q, smooth(age / 0.35))
        return q
    panic = ramp(t, T_PUSH + 0.6, T_PUSH + 1.2)
    q = landing(rim, x1, age, "up" if panic > 0.5 else "down", t * 3)
    if kind == "point" and age > 0.3 and panic < 0.5:   # aponta para ti e ri-se
        K = S.K
        n = q["neck"]
        q["elbL"], q["handL"] = (n[0] - 18 * K, n[1] + 2 * K), (n[0] - 38 * K, n[1] - 6 * K)
    bob = -3 * pulse
    return S.offset(q, 0, bob)


ROPE = 76                        # corda presa à borda de dentro do prato do sonho (px)


def rope_anchor(lcx, lrim):
    return (lcx + B.hw - 8, lrim + 3)


def you_pose(t, lcx, lrim, pulse):
    """YOU a puxar o prato do sonho por uma corda: de lado, pés cravados e corpo deitado para trás (força);
    quando o prato sobe demais, a corda levanta-o do chão e fica pendurado na ponta a espernear e a escorregar.
    Devolve (pose, mãos na corda ou None, esforço 0..1)."""
    K = S.K
    R = rope_anchor(lcx, lrim)
    fx = R[0] + 40
    if t >= T_WIN + 0.08:                                # larga a corda e levanta os braços
        x = fx + 18
        u = ramp(t, T_WIN + 0.08, T_WIN + 0.45)
        return S.blend(N.front_stand(FLOOR, x, "down"), N.front_stand(FLOOR, x, "up", t), u), None, 0.0
    crisis = ramp(t, T_QUIT, T_QUIT + 0.5) * (1 - ramp(t, DROP, DROP + 0.6))
    heave = 0.0
    if T_PUSH <= t < T_WIN:                              # um puxão em cada batida
        v = (t - T_PUSH) / P
        heave = math.exp(-(v - int(v)) * 4.5)
    elif t >= DROP:
        heave = 0.25 + 0.25 * pulse
    else:
        heave = 0.15 + 0.2 * pulse
    tr0 = 1.2 + 2.5 * (0.4 + 0.6 * heave * (t >= T_PUSH))
    tremble = (tr0 * math.sin(t * 57), tr0 * 0.6 * math.sin(t * 43 + 1))
    # quanta corda faria falta para ficar de pé (> 0: a corda puxa-o para cima)
    st, (ha, hb) = tug_pose(S, fx, FLOOR, R, 42, heave, tremble)
    need = math.hypot(ha[0] - R[0], ha[1] - R[1]) - ROPE
    toes = clamp(need / 45)
    if toes > 0:
        st, (ha, hb) = tug_pose(S, fx, FLOOR, R, 42 * (1 - 0.75 * toes), heave * (1 - toes), tremble, toes)
    hang = smooth(ramp(need, 35, 75))
    effort = clamp(0.4 + 0.6 * max(hang, toes) + 0.5 * heave * (t >= T_PUSH))
    stand = st
    hm = ha
    g = ROPE - 4
    if hang <= 0:
        return stand, (hb, ha), effort
    # pendurado: corda na vertical (a baloiçar) e mãos a deslizar para a ponta
    sw = 0.10 * math.sin(t * 2.3) + crisis * (0.08 * math.sin(t * 5.1) + 0.03 * math.sin(t * 17))
    slip = 0.0
    for t0 in (T_QUIT + 0.35, 15.45, 16.35):              # escorregões secos
        slip += 9 * smooth(clamp((t - t0) / 0.12))
    slip *= 1 - smooth(ramp(t, DROP + 0.3, T_OBS))       # depois do drop sobe outra vez pela corda
    gh = min(ROPE - 3, ROPE - 30 + slip)
    dirr = (math.sin(sw), math.cos(sw))
    h1 = (R[0] + dirr[0] * (gh - 9 * K), R[1] + dirr[1] * (gh - 9 * K))
    h2 = (R[0] + dirr[0] * gh, R[1] + dirr[1] * gh)
    if 15.0 < t < 16.1:                                  # uma mão escorrega e volta a agarrar
        k = math.sin(math.pi * (t - 15.0) / 1.1)
        h1 = (h1[0] + 34 * k, h1[1] + 44 * k)
    pull = (0.35 + 0.35 * math.sin(t * 3.1)) * (1 - crisis) + crisis * 0.12
    hp = rope_hang_pose(S, h1, h2, sw, t, pull, 0.6 + 0.6 * crisis)
    hp = S.offset(hp, tremble[0] * 0.5, 0)
    hands = (h1, h2) if not (15.0 < t < 16.1) else (h2, h2)
    return S.blend(stand, hp, hang), (hands[0], hands[1]) if hang > 0.5 else (hb, ha), effort


def ally_pose(t, name, lcx, lrim, pulse):
    slot = lcx + ALLY_SLOT[name]
    K = S.K
    if name == "MOTIVATION":
        land = T_MOT + LAND
        if t < land - HOP:
            return None, 0
        p, landed = hop_pose(t, land - HOP, (-90, FLOOR), (slot, lrim))
        if not landed:
            return p, 1
        if t < T_MOTGO:
            q = landing(lrim, slot, t - land, "up" if t - land < 1.4 else "down", t * 2)
            return S.offset(q, 0, -3 * pulse), 1
        k = t - T_MOTGO                                   # salta fora e vai-se embora
        if k < 0.5:
            u = k / 0.5
            x = slot - 140 * u
            y = lerp(lrim, FLOOR, u) - 120 * 4 * u * (1 - u)
            return S.offset(N.front_stand(0, x, "down"), 0, y), 1
        w = k - 0.5
        xw = slot - 140 - 120 * w
        return S.mirror(S.walk_pose(FLOOR, xw, 2 * math.pi * 1.4 * w, 0.6), xw), 1 - ramp(k, 1.0, 1.8)
    t_hit = DROP if name == "DISCIPLINE" else T_OBS
    if t < t_hit - FALL:
        return None, 0
    if t < t_hit:
        u = clamp((t - (t_hit - FALL)) / FALL)
        return S.offset(N.front_stand(lrim, slot, "up", t), 0, -1500 * (1 - u) ** 2), 1
    if t >= T_WIN + 0.15:
        return N.front_stand(lrim, slot, "up", t + slot), 1
    age = t - t_hit
    kneel = S.kneel_pose(lrim, slot - 10, 0.0)
    u, k = hit_phase(t, name)
    if name == "DISCIPLINE":                              # calca o prato em cada batida (no PUSH salta a pés juntos)
        act = N.stomp_pose(lrim, slot, u, 1 if k % 2 else -1, jump=smooth(ramp(t, T_PUSH - 0.2, T_PUSH + 0.2)))
    else:                                                 # de joelhos a martelar o prato com os punhos (contratempo)
        act = N.pound_pose(lrim, slot, u)
    return S.blend(kneel, act, ramp(age, 0.3, 0.7)), 1


HIT_OFF = {"DISCIPLINE": 0.0, "OBSESSION": 0.5}        # Obsession bate entre as batidas da Discipline
HIT_FROM = {"DISCIPLINE": DROP + 0.7, "OBSESSION": T_OBS + 0.7}


def hit_phase(t, name):
    """Fase 0..1 desde a última pancada (0 = impacto) e o número da pancada."""
    v = (t - DROP) / P + HIT_OFF[name]
    return v - math.floor(v), int(math.floor(v))


def hit_active(t, name):
    return HIT_FROM[name] <= t < T_WIN


# ---------- câmara ----------
def camera(t, you_mid, lpan):
    f, a, z = list(Z_ANCHOR), [W / 2, 960], BASE_Z
    c = smooth(ramp(t, T_WWTT + 0.3, DROP - 0.25)) * (1 - smooth(ramp(t, DROP - FALL - 0.07, DROP - FALL + 0.03)))
    if c > 0:
        f = [lerp(f[0], you_mid[0], c), lerp(f[1], you_mid[1] - 40, c)]
        a = [lerp(a[0], W / 2, c), lerp(a[1], H * 0.56, c)]
        z *= 1 + 0.45 * c
    if T_PUSH <= t < T_WIN + 0.4:
        v = (min(t, T_WIN) - T_PUSH) / P
        k = int(v)
        pw = 1 - smooth(ramp(t, T_WIN, T_WIN + 0.4))
        z *= 1 + 0.03 * min(N_PUSH, k + smooth(min(1, (v - k) / 0.15))) * pw
    cam = 0.0 * smooth(ramp(t, T_WIN + 0.3, T_END + 0.6))    # v3: fica no plano geral (frase em cima)
    f = [lerp(f[0], lpan[0], cam), lerp(f[1], lpan[1] - 120, cam)]
    a = [lerp(a[0], W / 2, cam), lerp(a[1], H / 2, cam)]
    z = z * (1 + 0.16 * cam)
    f[0] = clamp(f[0], a[0] / z, W - (W - a[0]) / z)    # nunca mostrar fora do cenário (faixas pretas)
    return z, f, a, cam


IMPACTS = [(DROP, N.WD_GOLD, 1.0), (T_OBS, N.WD_GOLD_HOT, 0.75)]


def shake(t, rnd, beat_k):
    k = 0.0
    if T_PUSH <= t < T_WIN:
        v = (t - T_PUSH) / P
        k = 1.0 + 7 * math.exp(-(v - int(v)) * P * 14)
    if T_WIN <= t < T_WIN + 0.6:
        k = 16 * (1 - (t - T_WIN) / 0.6)
    for t0, _, s in IMPACTS:
        if t0 <= t < t0 + 0.45:
            k = max(k, 16 * s * (1 - (t - t0) / 0.45))
    k = max(k, beat_k)
    return (rnd.uniform(-k, k), rnd.uniform(-k, k)) if k else (0.0, 0.0)


def draw_name(ctx, gctx, name, p, col, alpha, row=0, dy=0):
    hx, hy = p["head"]
    y = hy - S.HEAD_R - 16 - 30 * row + dy
    lines = name.split("\n")
    half = max(len(ln) for ln in lines) * 19 * 0.42 + 6
    for k, ln in enumerate(lines):
        N.name_tag(ctx, gctx, ln, clamp(hx, W - TEXT_MAX_X + half, TEXT_MAX_X - half), y - 22 * (len(lines) - 1 - k), col, alpha, 19)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames")
    ap.add_argument("--dump")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--sheet", default=os.path.join(ROOT, "out", VER + "_frames.png"))
    ap.add_argument("--music", default=MUSIC if os.path.exists(MUSIC) else None)
    args = ap.parse_args()
    ensure_font()

    only = {int(round(float(s) * FPS)) for s in args.frames.split(",")} if args.frames else None
    sheet_f = {int(round(s * FPS)): s for s in [0, 5, 9, 13, 15, 17, 21, 27, 29.5]}
    sheet_imgs = {}

    if args.music:
        sync = BeatSync.from_audio(args.music, DROP, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
        print(f"música: BPM {sync.bpm}, drop {MUSIC_DROP} -> começar no segundo {sync.offset:.2f}")
    else:
        sync = BeatSync.grid(MUSIC_BPM, DROP)


    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(final)
    writer = None if only else Writer(args.out, crf=16)
    dt = 1 / FPS
    rnd, srnd, lrnd = random.Random(7), random.Random(8), random.Random(10)
    parts, burst = Particles(11), Particles(12)
    land_x = {}
    last_beat = -99
    hits = []

    for f in range(NF if not only else max(only) + 1):
        t = f / FPS
        ctx, gctx = cairo.Context(surf), cairo.Context(glow)
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)

        pulse = sync.pulse(t)
        quiet = ramp(t, T_QUIT, T_QUIT + 0.4) * (1 - ramp(t, DROP - 0.03, DROP))
        pulse *= 1 - 0.85 * quiet
        post = t >= DROP
        bi = sync.beat_index(t)
        new_beat = bi != last_beat
        last_beat = bi
        bt = t - sync.beats[bi] if bi >= 0 else 9
        down = post and bi % 2 == 0
        beat_shake = 3.0 * math.exp(-bt * 14) if down and t < T_WIN else 0.0
        dx, dy = shake(t, srnd, beat_shake)
        dream_light = 1.0
        if T_QUIT + 1.0 < t < T_DARK and rnd.random() < 0.2:
            dream_light = 0.3
        if T_DARK <= t < DROP:
            dream_light = 0.08
        hot = 0.0
        if t >= T_WIN + 0.18:
            hot = 0.5 * math.exp(-(t - T_WIN - 0.18) * 2.2) + 0.08

        th, sw, (lcx, lrim), (rcx, rrim) = pans(t)

        N.background(ctx, FLOOR, (1, 0.85, 0.6), 0.02 + 0.05 * hot)
        N.floor(ctx, gctx, FLOOR, 1.0 + 0.4 * pulse * post)

        # --- luzes de teatro (alternam à batida depois do drop)
        base = 0.035 * (1 - 0.8 * quiet)
        la = ra = base
        if post and t < T_WIN:
            la = base + 0.06 * (pulse if bi % 2 == 0 else 0.2 * pulse)
            ra = base + 0.04 * (pulse if bi % 2 == 1 else 0.2 * pulse)
        if T_DARK <= t < DROP:
            la, ra = 0.0, 0.015
        spotlight(ctx, lcx - 60, lcx, lrim, 150, GOLD, la + 0.05 * hot)
        spotlight(ctx, rcx + 60, rcx, rrim, 150, EXC, ra * (1 - ramp(t, T_WIN, T_WIN + 0.5)))

        # --- poses
        you, you_hands, effort = you_pose(t, lcx, lrim, pulse)
        figs = []
        for name in ("MOTIVATION", "DISCIPLINE", "OBSESSION"):
            p, a = ally_pose(t, name, lcx, lrim, pulse)
            if p is not None and a > 0:
                g = 0.8 if name == "MOTIVATION" else 0.75 + 0.3 * pulse
                figs.append((name, p, a, g))
                if name != "MOTIVATION":
                    land_x.setdefault(DROP if name == "DISCIPLINE" else T_OBS, (p["hip"][0], lrim))
        for i, (name, t_in, off, kind) in enumerate(ENEMIES):
            p = enemy_pose(t, i, name, t_in, off, kind, rcx, rrim, pulse)
            if p is not None:
                figs.append((name, p, 1.0, 0.85))
        you_glow = 0.8 + 0.15 * ramp(t, DROP, DROP + 0.5) - 0.3 * quiet
        figs = [("YOU", you, 1.0, you_glow)] + figs

        # --- partículas
        for name, p, a, g in figs:
            if a <= 0.2:
                continue
            rate = 1.1 if name in ("DISCIPLINE", "OBSESSION") else (0.9 if name == "YOU" and post else 0.25)
            n = int(rate) + (1 if rnd.random() < rate % 1 else 0)
            for _ in range(n):
                x, y = S.limb_point(p, rnd.random(), rnd.random())
                parts.emit(x, y, 1, vx=(-30, 30), vy=(-70, -15), life=(0.5, 1.1), size=(1.4, 3.0),
                           color=COL[name], g=-25, kind="ember")
        if post and new_beat and t < T_WIN + 1.5:          # faíscas em cada batida
            parts.emit(lcx, lrim, 14, vx=(-260, 260), vy=(-260, -40), life=(0.3, 0.7), size=(1.2, 2.6),
                       color=GOLD, g=500, kind="spark")
        if T_PUSH <= t < T_WIN and new_beat:
            burst.emit(B.px, B.py, 24, vx=(-420, 420), vy=(-380, 120), life=(0.3, 0.7), size=(1.3, 2.8),
                       color=(1, 0.85, 0.5), g=600, kind="spark")
        if you_hands is not None and rnd.random() < 0.08 + 0.35 * effort:   # suor a saltar da cabeça
            hx, hy = you["head"]
            parts.emit(hx, hy - 4, 1, vx=(-40, 120), vy=(-160, -60), life=(0.35, 0.6), size=(1.6, 2.6),
                       color=(0.75, 1.0, 0.85), g=700, kind="sweat")
        if T_QUIT <= t < DROP and rnd.random() < 0.25:     # faíscas das mãos a escorregar na corda
            hx, hy = you["handR"]
            parts.emit(hx, hy, 1, vx=(-30, 30), vy=(20, 80), life=(0.3, 0.6), size=(1, 2),
                       color=GOLD, g=500, kind="spark")
        for t0, col, s in IMPACTS:
            if abs(t - t0) < dt / 2 and t0 in land_x:
                lx, ly = land_x[t0]
                burst.emit(lx, ly - 6, int(50 * s), vx=(-600, 600), vy=(-650, -40), life=(0.4, 1.2),
                           size=(1.6, 3.6), color=col, g=650, kind="spark")
                burst.emit(lx, ly - 2, int(60 * s), vx=(-500, 500), vy=(-120, -10), life=(0.5, 1.0),
                           size=(2, 4), color=(1, 1, 1), g=200, kind="ember")
        if abs(t - (T_WIN + 0.18)) < dt / 2:
            for _ in range(3):
                burst.emit(lcx, FLOOR - 40, 60, vx=(-800, 800), vy=(-1000, -100), life=(0.6, 1.6),
                           size=(1.6, 3.8), color=GOLD, g=420, kind="spark")
        for nm, col in (("DISCIPLINE", N.WD_GOLD), ("OBSESSION", N.WD_GOLD_HOT)):
            if hit_active(t, nm) and hit_phase(t, nm)[1] != hit_phase(t - dt, nm)[1]:
                fp = next((fg[1] for fg in figs if fg[0] == nm), None)
                if fp is not None:
                    hx = fp["footL"][0] if nm == "DISCIPLINE" else fp["hip"][0]
                    hx = (fp["footL"][0] + fp["footR"][0]) / 2 if nm == "OBSESSION" else hx
                    burst.emit(hx, lrim - 4, 26, vx=(-320, 320), vy=(-340, -60), life=(0.25, 0.6),
                               size=(1.3, 2.8), color=col, g=700, kind="spark")
                    hits.append((t, hx - lcx, col))
        parts.step(dt)
        burst.step(dt)

        # --- cena
        for c in (ctx, gctx):
            c.save()
            c.translate(dx, dy)
        rays = 0.0
        for t0, _, s_ in IMPACTS:
            if t >= t0:
                rays += 0.18 * s_ * math.exp(-(t - t0) * 3.0)
        if t >= T_WIN + 0.18:
            rays += 0.06 + 0.5 * math.exp(-(t - T_WIN - 0.18) * 2.2)
        if rays > 0:
            N.god_rays(ctx, gctx, lcx, lrim, rays, t, col=(1.0, 0.82, 0.45), seed=3)
        if hot > 0:                                         # luz dourada do sonho (a frase escreve-se nela)
            R = 380 + 520 * smooth(ramp(t, T_WIN + 0.18, T_END + 0.4))
            rg = cairo.RadialGradient(lcx, lrim - 90, 0, lcx, lrim - 90, R)
            rg.add_color_stop_rgba(0, 1, 0.9, 0.65, min(0.5, 0.25 + 0.3 * hot))
            rg.add_color_stop_rgba(0.45, 1, 0.75, 0.35, 0.18 * min(1, hot + 0.3))
            rg.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
            ctx.set_source(rg)
            ctx.paint()
        B.draw_post(ctx, gctx, FLOOR, th, pulse, GOLD, EXC, 1 - 0.7 * quiet)
        B.draw_beam(ctx, gctx, th, pulse, (sw, sw))
        B.draw_pan(ctx, gctx, lcx, lrim, GOLD, "YOUR DREAM", light=dream_light, pulse=pulse, hot=hot)
        B.draw_pan(ctx, gctx, rcx, rrim, EXC, "EXCUSES", (1.0, 0.32, 0.30), light=1 - 0.3 * quiet, pulse=pulse)
        for t0, col, s in IMPACTS:
            if t0 not in land_x:
                continue
            lx, ly = land_x[t0]
            if t0 - FALL <= t < t0 + 0.2:
                a = 1.0 if t < t0 + 0.06 else (1 - (t - t0 - 0.06) / 0.14) * (0.6 + 0.4 * lrnd.random())
                N.lightning(ctx, gctx, lx, -20, ly - 30, col, 0.38 * a, lrnd, width=2.5 * s + 1.5)   # v5: relâmpago discreto
            N.shockwave(ctx, gctx, lx, ly, (t - t0) / 0.6, col, s * 0.4)
            N.shockwave(ctx, gctx, lx, ly, (t - t0 - 0.12) / 0.6, (1, 1, 1), s * 0.25)
            N.speed_lines(ctx, gctx, lx, ly - 100, (t - t0) / 0.3, col, int(t0 * 100), n=12)
        if t >= T_WIN + 0.18:
            N.shockwave(ctx, gctx, lcx, FLOOR, (t - T_WIN - 0.18) / 0.8, GOLD, 1.1)
            N.glass_cracks(ctx, gctx, lcx, FLOOR, t - T_WIN - 0.18, GOLD, seed=4, size=420)
        if T_DARK <= t < DROP:                             # na escuridão antes do drop
            pass
        for th_, ox, col in hits:                           # anel de impacto no prato em cada pancada
            if t - th_ < 0.35:
                N.shockwave(ctx, gctx, lcx + ox, lrim, (t - th_) / 0.35, col, 0.13)
        R = rope_anchor(lcx, lrim)
        rh = None if you_hands is None else you_hands[1]
        draw_rope(ctx, gctx, R, rh, ROPE, FLOOR, GOLD, sway=12 * math.sin(t * 2.7), alpha=0.6 + 0.4 * dream_light)
        for name, p, a, g in reversed(figs):
            if a > 0:
                N.figure(ctx, gctx, p, COL[name], g, a, head="ring")
        if you_hands is not None and effort > 0.45:
            strain_marks(ctx, gctx, you["head"], S.HEAD_R, N.YOU_GREEN, t, min(1, (effort - 0.45) * 2.5), side=1)
        parts.draw(ctx, gctx)
        burst.draw(ctx, gctx)
        for c in (ctx, gctx):
            c.restore()

        N.reflect(surf, FLOOR)
        N.reflect(glow, FLOOR, alpha=0.2)

        # --- texto do mundo (sem reflexo)
        rows = {"DOUBT": 2, "FEAR": 0, "WHAT WILL\nTHEY THINK": 0, "DISCIPLINE": 0, "OBSESSION": 0, "MOTIVATION": 0}
        txt_a = 1 - ramp(t, T_END - 0.3, T_END + 0.1)
        name_a = 1 - ramp(t, T_WIN + 0.1, T_WIN + 0.4)
        for name, p, a, g in figs:
            if a > 0.05:
                dyn = 0
                if name == "YOU":                          # o nome do YOU por baixo dos pés (as mãos estão no prato)
                    lowest = max(p["footL"][1], p["footR"][1])
                    dyn = min(lowest + 40, FLOOR + 44) - (p["head"][1] - S.HEAD_R - 16)
                draw_name(ctx, gctx, name, p, COL[name], a * name_a, rows.get(name, 0), dyn)
        for t0, who, txt in THOUGHTS:
            age = t - t0
            if not 0 <= age <= TH_DUR:
                continue
            fig = next((fg for fg in figs if fg[0] == who), None)
            if fig is None:
                continue
            p, col = fig[1], COL[who]
            hx, hy = p["head"]
            big = who in ("YOU", "DISCIPLINE")
            size = 44 if big else 34
            off = {"DOUBT": 160, "WHAT WILL\nTHEY THINK": 150, "LAZINESS": 250, "DISCIPLINE": 120,
                   "OBSESSION": 150}.get(who, 120)
            y = hy - off
            if who == "YOU":
                y = min(hy - 120, lrim - 150) if t > T_QUIT else hy - 120
            wtxt = len(txt) * size * 0.42
            x = clamp(hx, W - TEXT_MAX_X + wtxt / 2, TEXT_MAX_X - wtxt / 2)
            a = min(1, age / 0.15) * (1 - ramp(age, TH_DUR - 0.35, TH_DUR)) * fig[2]
            N.thought(ctx, gctx, txt, x, y - 10 * smooth(age / TH_DUR), col, a, size, N.pop(age),
                      shake=1.6 if big or (who == "FEAR" and t > DROP) else 0, rnd=rnd)

        add_glow_hq(surf, glow, gain=0.75 + (0.25 + 0.2 * post) * pulse, seed=f)   # v4: brilho contido (estourava)

        # --- composição final
        fl, punch = 0.0, 0.0
        for t0, col, s in IMPACTS:
            if t >= t0:
                fl = max(fl, 0.05 * s * math.exp(-(t - t0) * 14))
                punch = max(punch, 0.08 * s * math.exp(-(t - t0) * 6))
        if t >= T_WIN + 0.18:
            fl = max(fl, 0.1 * math.exp(-(t - T_WIN - 0.18) * 10))
            punch = max(punch, 0.07 * math.exp(-(t - T_WIN - 0.18) * 5))
        if down and t < T_WIN:
            fl = max(fl, 0.03 * math.exp(-bt * 16))
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        you_mid = (you["hip"][0], (you["neck"][1] + you["hip"][1]) / 2)
        z, (fxw, fyw), (axs, ays), cam = camera(t, you_mid, (lcx, lrim))
        z *= 1 + (0.02 if post else 0.008) * pulse + punch
        fctx.save()
        fctx.translate(axs, ays)
        fctx.scale(z, z)
        fctx.translate(-fxw, -fyw)
        fctx.set_source_surface(surf, 0, 0)
        fctx.paint()
        fctx.restore()
        if fl > 0:
            fctx.set_operator(cairo.OPERATOR_ADD)
            fctx.set_source_rgba(1, 0.82, 0.5, fl)
            fctx.paint()
            fctx.set_operator(cairo.OPERATOR_OVER)

        k = max(i for i, s in enumerate(STAGES) if s[0] <= t)
        t0, title, day = STAGES[k]
        age = t - t0
        prev_day = STAGES[k - 1][2] if k else 1
        shown_day = int(round(lerp(prev_day, day, smooth(age / 0.4))))
        ta = (1.0 if k == 0 else min(1, 0.35 + age / 0.12)) * txt_a
        ty = TITLE_Y + (0 if k == 0 else 14 * (1 - smooth(age / 0.25)))
        size = 64 if title == "PUSH." else 44
        if title == "PUSH.":
            size *= 1 + 0.12 * math.exp(-((t - T_PUSH) / P % 1) * P * 10)
        N.neon_title(fctx, None, title, ty, size, N.WHITE, ta, pulse, max_w=800)
        N.day_counter(fctx, f"DAY {shown_day}", TITLE_Y + 50, txt_a)
        draw_text(fctx, HANDLE, 60, 236, 22, (0.85, 0.85, 0.9, 0.5 * (1 - 0.6 * cam)), 1.5)
        for j, (line, t_l) in enumerate(PHRASE):           # frase final simples: letra fina branca, linhas a somar
            if t < t_l:
                continue
            age = t - t_l
            sz, sp = 54, 7
            w_ = text_width(fctx, line, sz, sp, THIN)
            if w_ > 780:
                sz, sp = sz * 780 / w_, sp * 780 / w_
            y = 410 + 80 * j + 10 * (1 - smooth(clamp(age / 0.3)))
            draw_text(fctx, line, W / 2 + sp / 2, y, sz, (1, 1, 1, min(1, age / 0.25)), sp, "center", font=THIN)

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
            print(f"{t:5.1f}s  tilt {th:6.1f}°  {title}", flush=True)

    if writer:
        writer.close()
        tmp = args.out.replace(".mp4", "_tmp.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-c:v", "libx264", "-preset", "slow",
                        "-crf", "21", "-tune", "grain", "-pix_fmt", "yuv420p", "-an", "-movflags",
                        "+faststart", tmp], check=True)
        os.replace(tmp, args.out)
        if args.music and sync.offset is not None:
            prev = args.out.replace(".mp4", "_preview_musica.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-ss", f"{max(0.0, sync.offset):.3f}",
                            "-i", args.music, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-shortest", prev], check=True)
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
        d.line([(x + tw // 2, 50), (x + tw // 2, 50 + th)], fill=(255, 0, 255), width=1)   # linha x = 540
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


if __name__ == "__main__":
    main()
