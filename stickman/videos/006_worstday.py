"""Stickman #006 · "YOU VS. YOUR WORST DAY" — estilo NÉON (lib/neon.py), vista de FRENTE.

YOU (néon branco) segura uma barra por cima da cabeça, no centro, com reflexo no chão. Vão sendo encaixados
discos de néon com nomes (Stress, Bills, Failure, Loneliness, Doubt), cada um da sua cor; a barra verga e os
braços tremem cada vez mais. Motivation (azul) ajuda e larga. DAY 120: joelhos a dobrar, barra quase a cair,
quase silêncio visual e zoom lento. DROP (17,0 s): Discipline (dourado) cai do céu num relâmpago e segura a barra;
Obsession (dourado intenso) junta-se; LIFT sobe a barra batida a batida; no DAY 365 a barra é empurrada para cima
e os discos estilhaçam em luz. Fecha com YOU sozinho a brilhar e "STRONGER." (corte seco).
Sem áudio no ficheiro final. Pré-visualização com a faixa do Stakillaz: drop da música no segundo 20,97
-> música a começar aos 3,97 s para o drop cair aos 17,00 s; 129,2 BPM.

    python3 stickman/videos/006_worstday.py                    # -> out/worstday_v1.mp4 + preview + folha
    python3 stickman/videos/006_worstday.py --frames 0,17 --dump /tmp/f
"""
import argparse
import math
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
from lib.beats import BeatSync  # noqa: E402
from lib.ui import GOLD, RED, _neon_thought, draw_tag, fit_title  # noqa: E402

S.set_scale(3.2)
K = S.K

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "worstday_v4"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")    # SEMPRE a do Stakillaz (pedido do dono)
MUSIC_DROP, MUSIC_BPM = 20.97, 129.2
HANDLE = "@ThePsychArena"

DURATION = 30.0
DROP = 17.0
NF = int(DURATION * FPS)
P = 60.0 / MUSIC_BPM


def snap(t):
    return DROP + round((t - DROP) / P) * P


# ---------- layout ----------
FLOOR = 1420
CX = W // 2               # centrado (pedido do dono, v3)
BAR_L = 385
GRIP = 30 * K
PLATE_R = 85
PLATE_D0, PLATE_PITCH = 205, 33
ALLY_DX = 150
TITLE_Y = 470             # títulos mais abaixo (pedido do dono, v3)
TEXT_MAX_X = 905

T_STRESS, T_BILLS, T_MOT, T_FAIL = snap(3.0), snap(5.0), snap(7.0), snap(9.0)
T_MOTGO, T_LONE, T_DOUBT, T_REP = snap(10.5), snap(12.0), snap(13.2), snap(14.3)
T_OBS, T_LIFT, T_WIN, T_END = snap(21.0), snap(24.0), snap(26.8), snap(28.0)
FALL = 0.22

WHITE = (0.97, 0.97, 1.0)
LIGHT = (1.0, 0.84, 0.50)
# cores do canal (#001): Discipline ciano, Obsession roxo, Motivation laranja; discos com cores que não colidem
CYAN, PURPLE, ORANGE = (0.12, 0.80, 1.0), (0.74, 0.34, 1.0), (1.0, 0.64, 0.10)
COL = {"YOU": WHITE, "STRESS": N.WD_STRESS, "BILLS": (0.30, 1.0, 0.40), "FAILURE": (0.36, 0.36, 1.0),
       "LONELINESS": N.WD_LONELY, "DOUBT": N.WD_DOUBT, "MOTIVATION": ORANGE,
       "DISCIPLINE": CYAN, "OBSESSION": PURPLE}

# discos: (instante, nome, lado onde fica o nome, linha do nome)
PLATES = [(T_STRESS, "STRESS", -1, 0), (T_BILLS, "BILLS", 1, 0), (T_FAIL, "FAILURE", -1, 1),
          (T_LONE, "LONELINESS", 1, 1), (T_DOUBT, "DOUBT", -1, 2)]
BEND_W = [20, 24, 30, 32, 36]

STAGES = [(0.0, "YOU VS. YOUR |WORST DAY.", 1), (T_STRESS, "|STRESS| JOINS.", 7), (T_BILLS, "|BILLS| JOIN.", 21),
          (T_MOT, "|MOTIVATION| HELPS.", 30), (T_FAIL, "|FAILURE| JOINS.", 45),
          (T_MOTGO, "MOTIVATION |LETS GO.", 60), (T_LONE, "|LONELINESS| JOINS.", 90), (T_DOUBT, "|DOUBT| JOINS.", 100),
          (T_REP, "ONE REP FROM |DROPPING IT.", 120), (DROP, "THEN |DISCIPLINE| SHOWS UP.", 150),
          (T_OBS, "|OBSESSION| JOINS.", 200), (T_LIFT, "|LIFT.", 300), (T_WIN, "YOUR WORST DAY |LOSES.", 365),
          (T_END, "|STRONGER.", 365)]
TITLE_CACHE = {}
# frase final (escolhida pelo dono: 5 + B) — ao centro, por baixo do título, a cena viva por trás
PHRASE = [("YOU DON'T NEED |MOTIVATION.", T_WIN + 0.55, 660, 70), ("YOU NEED A REASON.", T_WIN + 1.15, 762, 70),
          ("FOLLOW IF YOU'RE STILL LIFTING.", T_WIN + 1.6, 850, 40)]


PHRASE_SIZE = {txt: sz for txt, _, _, sz in PHRASE}


def title_surf(title):
    """Título no estilo do canal: Oswald Bold, cinzento claro + palavra-chave a dourado com brilho ('|' marca)."""
    if title not in TITLE_CACHE:
        parts, gold = [], False
        for seg in title.split("|"):
            if seg:
                parts.append((seg, GOLD if gold else (0.80, 0.80, 0.80), gold))
            gold = not gold
        size = 96 if title in ("|LIFT.", "|STRONGER.") else 74
        size = PHRASE_SIZE.get(title, size)
        TITLE_CACHE[title] = fit_title(parts, 880, size)
    return TITLE_CACHE[title]

THOUGHTS = [  # (início, quem, texto)
    (T_STRESS + 0.45, "YOU", "JUST BREATHE..."), (T_BILLS + 0.45, "BILLS", "PAY ME."),
    (T_MOT + 0.45, "MOTIVATION", "WE GOT THIS!"), (T_FAIL + 0.45, "FAILURE", "YOU'LL FAIL AGAIN."),
    (T_MOTGO + 0.05, "MOTIVATION", "I'M OUT."), (T_LONE + 0.45, "LONELINESS", "NO ONE'S COMING."),
    (T_DOUBT + 0.35, "DOUBT", "WHY EVEN TRY?"), (T_REP + 0.45, "YOU", "I CAN'T HOLD..."),
    (DROP + 0.4, "DISCIPLINE", "I'VE GOT YOU."), (T_OBS + 0.4, "OBSESSION", "AGAIN."),
    (T_LIFT + 1.2, "DOUBT", "NO... NO!")]
TH_DUR = 1.6

IMPACTS = [(DROP, CYAN, 1.0, CX - ALLY_DX), (T_OBS, PURPLE, 0.75, CX + ALLY_DX)]

N_LIFT = max(1, round((T_WIN - T_LIFT) / P))

U_KEYS = pchip([(2.8, 1.0), (T_STRESS, 1.0), (T_STRESS + 0.4, 0.86), (T_BILLS, 0.86), (T_BILLS + 0.4, 0.74),
                (T_MOT, 0.72), (T_MOT + 0.5, 0.84), (T_FAIL, 0.84), (T_FAIL + 0.4, 0.68), (T_MOTGO, 0.66),
                (T_MOTGO + 0.5, 0.50), (T_LONE, 0.47), (T_LONE + 0.4, 0.36), (T_DOUBT, 0.34),
                (T_DOUBT + 0.4, 0.24), (T_REP, 0.22), (16.0, 0.12), (16.8, 0.06), (DROP, 0.05),
                (DROP + 0.45, 0.25)])
U_TOP = 0.86             # onde a Obsession deixa a barra quando começa o LIFT
SQ_KEYS = pchip([(0, 0.0), (T_FAIL, 0.0), (T_FAIL + 0.5, 0.15), (T_LONE, 0.28), (T_DOUBT + 0.3, 0.45),
                 (T_REP + 0.3, 0.6), (16.8, 1.0), (DROP, 1.0), (DROP + 0.45, 0.75)])
STRUGGLE_H = [0.55, 1.0, 0.35, 0.85, 0.5, 1.0, 0.7, 0.9, 0.6, 1.0]


def struggle(t):
    """Depois da Discipline: a barra sobe e desce aos esticões (a tentar sobreviver), 0..1 por tentativa."""
    v = (t - DROP - 0.45) / (2 * P)
    if v < 0:
        return 0.0
    k = int(v)
    ph = v - k
    return STRUGGLE_H[k % len(STRUGGLE_H)] * math.sin(math.pi * ph) ** 1.4


def obs_rise(t):
    return smooth(ramp(t, T_OBS + 0.25, T_LIFT - 0.1))


def lift_prog(t):
    """LIFT: a barra sobe aos solavancos, um em cada batida (0..1)."""
    v = (min(t, T_WIN) - T_LIFT) / P
    k = int(v)
    return min(N_LIFT, k + smooth((v - k) / 0.3)) / N_LIFT


def bar_u(t):
    """Altura da barra: 0 = à altura do queixo, 1 = braços esticados."""
    if t < 2.8:                                   # abertura: repetições fáceis com a barra vazia
        return 0.74 + 0.26 * (0.5 + 0.5 * math.cos(2 * math.pi * t / 1.4))
    if t < DROP + 0.45:
        return U_KEYS(t)
    if t < T_LIFT:                                # sobe e desce a sobreviver; com a Obsession sobe até cima
        u = 0.25 + 0.24 * struggle(t)
        return lerp(u, U_TOP, obs_rise(t)) + 0.015 * math.sin(t * 17) * obs_rise(t)
    if t < T_WIN:
        return lerp(U_TOP, 0.97, lift_prog(t))
    return lerp(0.92, 1.0, ramp(t, T_WIN, T_WIN + 0.12))


def squat(t):
    if t < DROP + 0.45:
        return SQ_KEYS(t)
    if t < T_LIFT:
        return lerp(0.75 - 0.3 * struggle(t), 0.2, obs_rise(t))
    return lerp(0.2, 0.0, lift_prog(t)) if t < T_WIN else 0.0


def spring(a):
    if a < 0:
        return 0.0
    return 1 - math.exp(-6 * a) * math.cos(14 * a)


def crisis(t):
    return ramp(t, T_REP - 0.3, T_REP + 0.5) * (1 - ramp(t, DROP - 0.02, DROP + 0.05))


def mounted(t):
    return sum(1 for t0, *_ in PLATES if t >= t0 + 0.3)


def mot_help(t):
    return ramp(t, T_MOT + 0.3, T_MOT + 0.6) * (1 - ramp(t, T_MOTGO, T_MOTGO + 0.3))


def shake_amp(t):
    """Tremor dos braços/barra (px)."""
    if t < DROP:
        a = (0.3 + 1.0 * mounted(t)) * (1 - 0.45 * mot_help(t)) * (1 + 1.3 * crisis(t))
        return a
    if t < T_LIFT:
        a = 2.5 + 3 * math.exp(-(t - DROP) * 3) + 2.5 * struggle(t) * (1 - obs_rise(t))
        return a + 1.5 * obs_rise(t) * (1 - ramp(t, T_LIFT - 0.4, T_LIFT))
    if t < T_WIN:
        v = (t - T_LIFT) / P
        return 2.0 + 7 * math.exp(-(v - int(v)) * P * 12)
    return max(0.0, 6 * (1 - (t - T_WIN) / 0.6))


def make_bar(t, rnd):
    sq = squat(t)
    neck_y = FLOOR - (50 - 16 * sq) * K - S.TORSO
    y = neck_y - lerp(4, 46, bar_u(t)) * K
    bend = sum(w * spring(t - t0 - 0.3) for w, (t0, *_) in zip(BEND_W, PLATES))
    cr = crisis(t)
    bend += 14 * cr * math.sin(2 * math.pi * 1.3 * t)
    tilt = cr * (0.035 + 0.03 * math.sin(2 * math.pi * 0.7 * t))
    if t >= DROP:
        tilt *= 0
    a = shake_amp(t)
    y += rnd.uniform(-a, a) * 0.5
    if t >= T_WIN:
        bend *= max(0.0, 1 - (t - T_WIN) / 0.15)
    return N.Barbell(CX + rnd.uniform(-a, a) * 0.3, y, BAR_L, GRIP, bend, tilt)


def you_pose(t, bar, rnd):
    a = shake_amp(t)
    jl = (rnd.uniform(-a, a), rnd.uniform(-a, a))
    jr = (rnd.uniform(-a, a), rnd.uniform(-a, a))
    hl, hr = bar.at(-GRIP), bar.at(GRIP)
    hold = N.front_hold_pose(FLOOR, CX, (hl[0] + jl[0], hl[1] + jl[1]), (hr[0] + jr[0], hr[1] + jr[1]), squat(t), 1.35)
    if t < T_WIN + 0.3:
        return hold
    return S.blend(hold, N.front_stand(FLOOR, CX, "up", t), ramp(t, T_WIN + 0.3, T_WIN + 0.75))


def ally_hold(t, bar, side, sq_extra=0.0, rnd=None):
    x = CX + side * ALLY_DX
    a = shake_amp(t) * 0.6
    j = (lambda: rnd.uniform(-a, a)) if rnd else (lambda: 0.0)
    h1, h2 = bar.at(side * (ALLY_DX - 30)), bar.at(side * (ALLY_DX + 30))
    hl, hr = (h1, h2) if side > 0 else (h2, h1)
    return N.front_hold_pose(FLOOR, x, (hl[0] + j(), hl[1] + j()), (hr[0] + j(), hr[1] + j()),
                             clamp(squat(t) + sq_extra), 1.15, 24)


def motivation(t, bar, rnd):
    """Entra pela esquerda, levanta as mãos para a barra; no T_MOTGO larga e vai-se embora."""
    if t < T_MOT:
        return None, 0
    u = clamp((t - T_MOT) / 0.5)
    xs = lerp(-160, CX - ALLY_DX, 1 - (1 - u) ** 3)
    stand = N.front_stand(FLOOR - 6 * abs(math.sin(t * 14)) * (1 - u), xs, "down")
    hold = ally_hold(t, bar, -1, rnd=rnd)
    p = S.blend(stand, hold, ramp(t, T_MOT + 0.3, T_MOT + 0.6))
    alpha = 1.0
    if t >= T_MOTGO:
        k = t - T_MOTGO
        p = S.blend(hold, N.front_stand(FLOOR, CX - ALLY_DX, "down"), ramp(k, 0, 0.3))
        if k > 0.35:
            w = k - 0.35
            p = S.offset(N.front_stand(FLOOR - 6 * abs(math.sin(w * 14)), CX - ALLY_DX, "down"), -260 * w, 0)
        alpha = 1 - ramp(k, 0.8, 1.6)
    return p, alpha


def gold_ally(t, bar, side, t_hit, rnd):
    """Cai do céu a pique (com rasto) e parte o chão de vidro ao aterrar; agarra logo a barra."""
    if t < t_hit - FALL:
        return None
    if t < t_hit:
        u = clamp((t - (t_hit - FALL)) / FALL)
        return S.offset(ally_hold(t, bar, side), 0, -1600 * (1 - u) ** 2)
    return ally_hold(t, bar, side, 0.5 * math.exp(-(t - t_hit) * 6), rnd)


def plate_states(t, bar):
    """[(nome, x, y, ângulo, alfa, índice)] de todos os discos visíveis (dos dois lados)."""
    out = []
    for i, (t0, name, _, _) in enumerate(PLATES):
        if t < t0:
            continue
        d = PLATE_D0 + PLATE_PITCH * i
        u = clamp((t - t0) / 0.32)
        slide = 650 * (1 - u) ** 3
        for s in (-1, 1):
            dd = s * (d + slide)
            px, py = bar.at(s * min(d + slide, BAR_L))
            px = CX + dd if abs(dd) > BAR_L else px
            ang = bar.slope(s * min(d, BAR_L)) if slide < 1 else 0.0
            alpha = 1.0
            if t >= T_WIN:                         # a barra é empurrada: os discos voam e estilhaçam
                k = t - T_WIN
                px += s * (900 * k + 120 * i * k)
                py += -700 * k + 1600 * k * k
                ang += s * k * (8 + i)
                alpha = 1 - ramp(k, 0.2, 0.3)
            out.append((name, px, py, ang, alpha, i, s))
    return out


def draw_name(ctx, gctx, name, x, y, col, alpha):
    if alpha <= 0:
        return
    w = len(name) * 22 * 0.55 + 14
    draw_tag(ctx, name, clamp(x, 40 + w / 2, TEXT_MAX_X - w / 2), y, alpha, 22)


def camera(t):
    f, a, z = [W / 2, FLOOR - 300], [W / 2, FLOOR - 300], 1.0
    c = smooth(ramp(t, T_REP, DROP - 0.25)) * (1 - smooth(ramp(t, DROP - 0.17, DROP - 0.04)))
    if c > 0:
        f = [lerp(f[0], CX, c), lerp(f[1], FLOOR - 330, c)]
        a = [lerp(a[0], W / 2, c), lerp(a[1], H * 0.52, c)]
        z *= 1 + 0.45 * c
    if T_LIFT <= t < T_WIN + 0.3:
        pw = 1 - smooth(ramp(t, T_WIN, T_WIN + 0.3))
        z *= 1 + 0.12 * lift_prog(t) * pw
        f = [lerp(f[0], CX, pw), lerp(f[1], FLOOR - 380, pw)]
        a = [lerp(a[0], W / 2, pw), lerp(a[1], H * 0.5, pw)]
    cam = smooth(ramp(t, T_WIN + 0.3, DURATION))
    f = [lerp(f[0], CX, cam), lerp(f[1], FLOOR - 300, cam)]
    a = [lerp(a[0], W / 2, cam), lerp(a[1], H * 0.56, cam)]
    return z * (1 + 0.14 * cam), f, a, cam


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
    sheet_f = {int(round(s * FPS)): s for s in [0, 9, 15, 17, 24, 27, 29.5]}
    sheet_imgs = {}

    if args.music and not only:
        sync = BeatSync.from_audio(args.music, DROP, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
        print(f"música: BPM {sync.bpm}, drop medido {sync.info.get('drop')} (usado {MUSIC_DROP}) "
              f"-> começar no segundo {sync.offset:.2f}")
    else:
        sync = BeatSync.grid(MUSIC_BPM, DROP)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(final)
    writer = None if only else Writer(args.out, crf=16)
    dt = 1 / FPS
    rnd, srnd, trnd, lrnd = random.Random(7), random.Random(8), random.Random(9), random.Random(10)
    parts, burst = Particles(11), Particles(12)

    for f in range(NF if not only else max(only) + 1):
        t = f / FPS
        ctx, gctx = cairo.Context(surf), cairo.Context(glow)
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)

        pulse = sync.pulse(t)
        quiet = crisis(t)
        pulse *= 1 - 0.85 * quiet
        gold = ramp(t, DROP, DROP + 0.4)
        endk = ramp(t, T_WIN, T_WIN + 0.4)

        bar = make_bar(t, srnd)
        you = you_pose(t, bar, srnd)
        allies = []
        mp, ma = motivation(t, bar, srnd)
        if mp is not None and ma > 0:
            allies.append(("MOTIVATION", mp, ma, 0.9))
        ally_a = 1 - ramp(t, T_WIN + 0.35, T_WIN + 1.0)
        for name, side, t_hit in (("DISCIPLINE", -1, DROP), ("OBSESSION", 1, T_OBS)):
            p = gold_ally(t, bar, side, t_hit, srnd)
            if p is not None and ally_a > 0:
                if t >= T_WIN + 0.3:
                    p = S.blend(p, N.front_stand(FLOOR, CX + side * ALLY_DX, "up", t + side),
                                ramp(t, T_WIN + 0.3, T_WIN + 0.7))
                allies.append((name, p, ally_a, 1.2 + 0.6 * pulse))
        plates = plate_states(t, bar)

        # --- partículas
        you_glow = 0.7 + 0.35 * gold + 0.5 * endk - 0.3 * quiet
        for name, p, a, g in [("YOU", you, 1.0, you_glow)] + allies:
            rate = 0.15 if name == "YOU" else 0.25
            if name in ("DISCIPLINE", "OBSESSION"):
                rate = 2.2
            elif name == "YOU" and t >= DROP:
                rate = 0.8 + 2.0 * endk
            n = int(rate) + (1 if rnd.random() < rate % 1 else 0)
            for _ in range(n):
                x, y = S.limb_point(p, rnd.random(), rnd.random())
                parts.emit(x, y, 1, vx=(-30, 30), vy=(-70, -15), life=(0.5, 1.1), size=(1.4, 3.0),
                           color=COL[name] if name != "YOU" or t < T_WIN else LIGHT, g=-25, kind="ember")
        for t0, name, _, _ in PLATES:                 # encaixe do disco: faíscas na cor dele
            if abs(t - (t0 + 0.32)) < dt / 2:
                i = [q[1] for q in PLATES].index(name)
                for s in (-1, 1):
                    x, y = bar.at(s * (PLATE_D0 + PLATE_PITCH * i))
                    burst.emit(x, y, 40, vx=(-260, 260), vy=(-320, 60), life=(0.3, 0.7), size=(1.2, 2.6),
                               color=COL[name], g=700, kind="spark")
        if T_REP <= t < DROP and rnd.random() < 0.35:   # suor na crise
            hx, hy = you["head"]
            parts.emit(hx + rnd.uniform(-30, 30), hy, 1, vx=(-60, 60), vy=(-80, 0), life=(0.5, 0.8),
                       size=(2.5, 4), color=(0.75, 0.85, 1.0), g=900, kind="sweat")
        if T_LIFT <= t < T_WIN:                       # faíscas da barra em cada solavanco
            v = (t - T_LIFT) / P
            if v - int(v) < dt / P:
                for s in (-1, 1):
                    x, y = bar.at(s * GRIP)
                    burst.emit(x, y, 30, vx=(-300, 300), vy=(-420, 40), life=(0.3, 0.7), size=(1.3, 2.8),
                               color=LIGHT, g=650, kind="spark")
        for t0, col, s, lx in IMPACTS:
            if abs(t - t0) < dt / 2:
                burst.emit(lx, FLOOR - 10, int(160 * s), vx=(-700, 700), vy=(-650, -40), life=(0.4, 1.2),
                           size=(1.6, 3.6), color=col, g=650, kind="spark")
                burst.emit(lx, FLOOR - 2, int(70 * s), vx=(-650, 650), vy=(-520, -80), life=(0.6, 1.1),
                           size=(4, 9), color=(0.85, 0.95, 1.0), g=1500, kind="rock")   # estilhaços de vidro
        if abs(t - (T_WIN + 0.25)) < dt / 2:          # discos estilhaçam em luz
            for name, x, y, ang, a, i, s in plates_prev:
                burst.emit(x, y, 70, vx=(-600, 600), vy=(-600, 400), life=(0.5, 1.3), size=(1.6, 3.6),
                           color=COL[name], g=300, kind="spark")
                burst.emit(x, y, 25, vx=(-300, 300), vy=(-300, 200), life=(0.6, 1.2), size=(2, 4),
                           color=(1, 1, 1), g=100, kind="ember")
        if abs(t - (T_WIN + 0.3)) < dt / 2:           # a barra desfaz-se em luz dourada
            for k in range(40):
                x, y = bar.at(-BAR_L + 2 * BAR_L * k / 39)
                burst.emit(x, y, 4, vx=(-250, 250), vy=(-400, 100), life=(0.6, 1.4), size=(1.6, 3.4),
                           color=LIGHT, g=150, kind="ember")
        if T_WIN + 0.35 <= t < T_WIN + 1.0:           # aliados desfazem-se em pó dourado
            for name, p, a, g in allies:
                if name != "MOTIVATION":
                    for _ in range(4):
                        x, y = S.limb_point(p, rnd.random(), rnd.random())
                        parts.emit(x, y, 1, vx=(-60, 60), vy=(-160, -40), life=(0.6, 1.2), size=(1.6, 3.2),
                                   color=COL[name], g=-40, kind="ember")
        parts.step(dt)
        burst.step(dt, ground=lambda x: FLOOR)

        # --- cena
        lift_bg = 0.03 * gold + 0.08 * endk
        N.background(ctx, FLOOR, LIGHT, lift_bg - 0.02 * quiet)
        N.floor(ctx, gctx, FLOOR, 1.0 - 0.4 * quiet)
        rays = 0.18 * gold * (1 - endk) + 0.35 * endk
        for t0, _, s_, _ in IMPACTS:
            if t >= t0:
                rays += 1.2 * s_ * math.exp(-(t - t0) * 2.2)
        if t >= T_WIN:
            rays += 1.4 * math.exp(-(t - T_WIN) * 1.6)
        if T_LIFT <= t < T_WIN:
            rays += 0.12 + 0.15 * pulse
        N.god_rays(ctx, gctx, CX, you["head"][1] - 60, rays, t, LIGHT)

        for t0, col, s, lx in IMPACTS:                # queda a pique + onda de choque + riscos
            if t0 - FALL <= t < t0 + 0.12:
                u = clamp((t - (t0 - FALL)) / FALL)
                yb = FLOOR - 120 - 1600 * (1 - u) ** 2
                N.fall_streak(ctx, gctx, lx, yb - 900, yb, col, 1 - ramp(t, t0, t0 + 0.12))
            if t >= t0:
                N.shockwave(ctx, gctx, lx, FLOOR, (t - t0) / 0.6, col, s * 0.6)
                N.speed_lines(ctx, gctx, lx, FLOOR - 200, (t - t0) / 0.4, col, int(t0 * 100))
        if t >= T_WIN:
            N.shockwave(ctx, gctx, CX, FLOOR, (t - T_WIN) / 0.9, LIGHT, 1.2)
            N.speed_lines(ctx, gctx, CX, bar.y, (t - T_WIN) / 0.5, (1, 0.95, 0.8), 2700, 34)

        for name, p, a, g in allies:                  # aliados atrás (néon do canal: traço fino + cabeça a brilhar)
            S.draw_figure(ctx, p, color=COL[name], glow=(*COL[name], g), gctx=gctx, alpha=a)
        you_col = WHITE if t < T_WIN else tuple(lerp(c, l, 0.35 * endk) for c, l in zip(WHITE, LIGHT))
        S.draw_figure(ctx, you, color=you_col, glow=(*you_col, you_glow), gctx=gctx)
        bar_a = 1.0 if t < T_WIN + 0.3 else 0.0
        if bar_a > 0:
            bar.draw_bar(ctx, gctx, (0.92, 0.92, 0.96) if t < DROP else (1.0, 0.95, 0.82), bar_a)
        for name, x, y, ang, a, i, s in sorted(plates, key=lambda q: q[5]):
            N.plate(ctx, gctx, x, y, PLATE_R, ang, COL[name], a, 0.9 + 0.5 * pulse)
        plates_prev = plates
        parts.draw(ctx, gctx)
        burst.draw(ctx, gctx)

        N.reflect(surf, FLOOR)
        N.reflect(glow, FLOOR, alpha=0.2)
        for t0, col, s, lx in IMPACTS:                # chão de vidro a estalar (por cima do reflexo)
            N.glass_cracks(ctx, gctx, lx, FLOOR + 3, t - t0, tuple(0.6 + 0.4 * c for c in col), int(t0 * 10),
                           560, s)

        # --- texto no mundo (sem reflexo)
        name_a = 1 - ramp(t, T_WIN, T_WIN + 0.2)
        heads = {"YOU": you["head"]}
        for name, p, a, g in allies:
            if a > 0.05:
                hx, hy = p["head"]
                draw_name(ctx, gctx, name, hx, min(hy - S.HEAD_R - 26, bar.y - 30), COL[name], a * name_a)
                heads[name] = p["head"]
        if name_a > 0:
            draw_name(ctx, gctx, "YOU", CX, min(bar.y, you["head"][1] - S.HEAD_R) - 26, WHITE, 0.9 * name_a)
        for name, x, y, ang, a, i, s in plates:
            _, _, side, row = PLATES[i]
            if s == side and a > 0:
                ny = min(y, bar.at(s * PLATE_D0)[1]) - PLATE_R - 30 - 34 * row
                draw_name(ctx, gctx, name, x, ny, COL[name], a * name_a)
                heads[name] = (x, ny + 40)
        for t0, who, txt in THOUGHTS:
            age = t - t0
            if not 0 <= age <= TH_DUR or who not in heads:
                continue
            hx, hy = heads[who]
            big = who in ("YOU", "DISCIPLINE")
            size = 52 if big else 42
            if who == "YOU":
                y = bar.y - 165
            elif who in ("DISCIPLINE", "OBSESSION", "MOTIVATION"):
                y = bar.y - 150
            else:
                y = hy - 110
            wtxt = len(txt) * size * 0.5
            x = clamp(hx, 50 + wtxt / 2, TEXT_MAX_X - wtxt / 2)
            a = min(1, age / 0.15) * (1 - ramp(age, TH_DUR - 0.35, TH_DUR))
            yy = y - 10 * smooth(age / TH_DUR)
            sc = N.pop(age)
            gctx.save()                               # néon extra por trás das frases (pedido do dono, v3)
            gctx.translate(x, yy)
            gctx.scale(sc, sc)
            hcol, hn = ((0.45, 0.70, 1.0), 1) if who == "YOU" else (COL[who], 2)   # branco: halo azulado
            for k in range(hn):
                draw_text(gctx, txt, 0, 0, size, (*hcol, a * (0.7 if who == "YOU" else 1)), 2.6, "center")
            gctx.restore()
            _neon_thought(ctx, gctx, txt, x, yy, 0.0, sc, size, COL[who] if who != "YOU" else (0.92, 0.96, 1.0), a,
                          pulse * (0.5 if who == "YOU" else 1), rnd, who == "YOU" and t >= T_REP and t < DROP)

        add_glow_hq(surf, glow, gain=(1.1 + 0.5 * pulse) * (1 - 0.3 * quiet), seed=f)

        # --- composição: câmara + murro de zoom + clarões
        fl, punch = 0.0, 0.0
        for t0, col, s, _ in IMPACTS:
            if t >= t0:
                fl = max(fl, 0.22 * s * math.exp(-(t - t0) * 13))
                punch = max(punch, 0.08 * s * math.exp(-(t - t0) * 6))
        if t >= T_WIN:
            fl = max(fl, 0.55 * math.exp(-(t - T_WIN) * 7))
            punch = max(punch, 0.07 * math.exp(-(t - T_WIN) * 5))
        if T_LIFT <= t < T_WIN:
            v = (t - T_LIFT) / P
            punch = max(punch, 0.012 * math.exp(-(v - int(v)) * P * 10))
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        z, (fxw, fyw), (axs, ays), cam = camera(t)
        z *= 1 + 0.008 * pulse + punch
        fctx.save()
        fctx.translate(axs, ays)
        fctx.scale(z, z)
        fctx.translate(-fxw, -fyw)
        fctx.set_source_surface(surf, 0, 0)
        fctx.paint()
        fctx.restore()
        if quiet > 0:                                 # crise: vinheta a fechar
            vg = cairo.RadialGradient(W / 2, H * 0.52, 300, W / 2, H * 0.52, 1100)
            vg.add_color_stop_rgba(0, 0, 0, 0, 0)
            vg.add_color_stop_rgba(1, 0, 0, 0, 0.75 * quiet)
            fctx.set_source(vg)
            fctx.paint()
        if fl > 0:
            fctx.set_operator(cairo.OPERATOR_ADD)
            fctx.set_source_rgba(1, 0.85, 0.6, fl)
            fctx.paint()
            fctx.set_operator(cairo.OPERATOR_OVER)

        k = max(i for i, s in enumerate(STAGES) if s[0] <= t)
        t0, title, day = STAGES[k]
        age = t - t0
        prev_day = STAGES[k - 1][2] if k else 1
        shown_day = int(round(lerp(prev_day, day, smooth(age / 0.4))))
        ta = 1.0 if k == 0 else min(1, 0.35 + age / 0.12)
        ty = TITLE_Y + (0 if k == 0 else 14 * (1 - smooth(age / 0.25)))
        sc = 1 + 0.025 * pulse
        if title == "|LIFT.":
            sc *= 1 + 0.12 * math.exp(-((t - T_LIFT) / P % 1) * P * 10)
        elif title == "|STRONGER.":
            sc *= N.pop(age, 0.35)
        ts = title_surf(title)
        fctx.save()
        fctx.translate(W / 2, ty - 30)
        fctx.scale(sc, sc)
        fctx.translate(-W / 2, -205 + 30)
        fctx.set_source_surface(ts, 0, 0)
        fctx.paint_with_alpha(ta * (1 - 0.35 * quiet))
        fctx.restore()
        draw_tag(fctx, f"DAY {shown_day}", W / 2, ty + 52, 0.95, 24)
        draw_text(fctx, HANDLE, 36, 236, 22, (0.85, 0.85, 0.9, 0.5), 1.5)
        if t >= PHRASE[0][1] - 0.2:                   # faixa escura suave atrás da frase (lê-se sobre os raios)
            band = cairo.LinearGradient(0, 560, 0, 900)
            k = 0.55 * ramp(t, PHRASE[0][1] - 0.2, PHRASE[0][1] + 0.1)
            for u, a_ in ((0, 0), (0.25, k), (0.8, k), (1, 0)):
                band.add_color_stop_rgba(u, 0, 0, 0, a_)
            fctx.set_source(band)
            fctx.rectangle(0, 560, W, 340)
            fctx.fill()
        for txt, t_l, y_l, _ in PHRASE:
            if t >= t_l:
                age = t - t_l
                ps = title_surf(txt)
                sc = N.pop(age, 0.3) * (1 + 0.015 * pulse)
                fctx.save()
                fctx.translate(W / 2, y_l - 25)
                fctx.scale(sc, sc)
                fctx.translate(-W / 2, -205 + 25)
                fctx.set_source_surface(ps, 0, 0)
                fctx.paint_with_alpha(min(1, age / 0.15))
                fctx.restore()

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
            print(f"{t:5.1f}s  {title}  u={bar_u(t):.2f} bend={bar.bend:.0f}", flush=True)

    if writer:
        writer.close()
        tmp = args.out.replace(".mp4", "_tmp.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-c:v", "libx264", "-preset", "slow",
                        "-crf", "21", "-tune", "grain", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags",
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
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


if __name__ == "__main__":
    main()
