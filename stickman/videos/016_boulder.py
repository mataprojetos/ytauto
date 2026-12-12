"""Stickman #016 · "YOU VS. THE BOULDER" — série "YOU vs." do #005 crowd e do #015 scale (estilo NÉON, mesmo ritmo).

Encosta de néon a subir para a direita, cume "THE TOP" dourado. Pedra enorme a meio: YOU empurra-a para cima
pelo lado de baixo; do lado de cima os inimigos (Doubt, Tired, Not Today, Fear) empurram-na contra ti, em fila.
A posição da pedra na encosta é o placar. Motivation ajuda e larga; DAY 120 de joelhos a escorregar;
DROP 17,00 s: Discipline cai num relâmpago atrás de ti; Obsession aos ~21 s; PUSH batida a batida;
DAY 365 a pedra passa o cume e rola por cima dos inimigos (voam, cómico); YOU no cume, "THE TOP.", corte seco.

Sem áudio no ficheiro final. Pré-visualização com Stakillaz a começar aos 3,97 s (drop da música 20,97 -> 17,00).

    python3 stickman/videos/016_boulder.py                     # -> out/boulder_v1.mp4 + preview + folha
    python3 stickman/videos/016_boulder.py --frames 0,17 --dump /tmp/f
"""
import argparse
import math
import os
import random
import subprocess
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import FPS, H, W, Writer, clamp, ensure_font, lerp, pchip, ramp, smooth  # noqa: E402
from lib.fx import Particles, add_glow_hq, add_grain  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon as N  # noqa: E402
from lib import boulder as BD  # noqa: E402
from lib.scale import spotlight, strain_marks  # noqa: E402
from lib.beats import BeatSync  # noqa: E402

S.set_scale(1.3)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "boulder_v1"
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
FLOOR = 1480
TITLE_Y = 330
HILL = BD.Hill(x0=724, x1=796, peak_y=960, up=0.6, down=1.0, floor=FLOOR)
G = HILL.ground
SUMMIT = (760, 960)
R = 128                                   # raio da pedra
TEXT_MAX_X = 880

T_DOUBT, T_MOT, T_TIRED, T_MOTGO = snap(2.9), snap(4.9), snap(6.9), snap(8.9)
T_NT, T_FEAR, T_QUIT = snap(10.9), snap(12.8), snap(14.2)
T_OBS, T_PUSH, T_WIN, T_END = snap(21.0), snap(23.9), snap(27.0), snap(28.0)
T_DARK = DROP - 0.45
HOP = 0.45
LAND = 0.15
FALL = 0.14

GOLD = (1.0, 0.80, 0.30)
COL = {"YOU": N.YOU_GREEN, "DOUBT": N.WD_FAILURE, "MOTIVATION": N.WD_MOT_BLUE, "TIRED": (0.62, 0.64, 0.72),
       "NOT TODAY": N.WD_BILLS, "FEAR": N.WD_STRESS, "DISCIPLINE": N.WD_GOLD, "OBSESSION": N.WD_GOLD_HOT}

STAGES = [(0.0, "YOU VS. THE BOULDER.", 1), (T_DOUBT, "DOUBT JOINS.", 7), (T_MOT, "MOTIVATION HELPS.", 14),
          (T_TIRED, "TIRED JOINS.", 30), (T_MOTGO, "MOTIVATION LETS GO.", 45), (T_NT, "NOT TODAY JOINS.", 60),
          (T_FEAR, "FEAR JOINS.", 90), (T_QUIT, "ONE STEP FROM QUITTING.", 120),
          (DROP, "THEN DISCIPLINE SHOWS UP.", 150), (T_OBS, "OBSESSION JOINS.", 200), (T_PUSH, "PUSH.", 300),
          (T_WIN, "THE BOULDER LOSES.", 365), (T_END, "THE TOP.", 365)]

# posição da pedra (x do ponto de apoio na encosta): o placar
BX0 = 470
BX = pchip([(0, BX0), (T_DOUBT + LAND, 528), (T_DOUBT + 0.9, 478), (T_MOT + LAND, 474), (T_MOT + 1.1, 522),
            (T_TIRED + LAND, 520), (T_TIRED + 0.9, 476), (T_MOTGO + 0.2, 474), (T_MOTGO + 1.0, 424),
            (T_NT + LAND, 420), (T_NT + 0.8, 398), (T_FEAR + LAND, 396), (T_FEAR + 0.75, 356),
            (T_QUIT, 352), (DROP - 0.2, 336), (DROP, 334), (DROP + 0.35, 338), (T_OBS, 344),
            (T_OBS + 0.6, 372), (T_PUSH, 384)])
PUSH_TO = 694
N_PUSH = max(1, round((T_WIN - T_PUSH) / P))
SLIPS = [T_QUIT + 0.35, 15.45, 16.35]         # escorregões secos na crise
KICKS = [(T_DOUBT + LAND, -6), (T_MOT + LAND, 5), (T_TIRED + LAND, -6), (T_NT + LAND, -6), (T_FEAR + LAND, -9),
         (DROP, 7), (T_OBS, 6)]

ENEMIES = ["DOUBT", "TIRED", "NOT TODAY", "FEAR"]
T_IN = {"DOUBT": T_DOUBT, "TIRED": T_TIRED, "NOT TODAY": T_NT, "FEAR": T_FEAR}
LEAN = {"DOUBT": 40, "TIRED": 52, "NOT TODAY": 34, "FEAR": 44}

THOUGHTS = [
    (0.45, "YOU", "easy."), (T_DOUBT + 0.55, "DOUBT", "who are you kidding?"), (T_MOT + 0.45, "MOTIVATION", "let's go!"),
    (T_TIRED + 0.55, "TIRED", "just rest..."), (T_MOTGO + 0.05, "MOTIVATION", "I'm done."),
    (T_NT + 0.55, "NOT TODAY", "maybe tomorrow."), (T_FEAR + 0.55, "FEAR", "it'll crush you."),
    (T_QUIT + 0.45, "YOU", "I can't..."), (15.9, "FEAR", "just let go."), (DROP + 0.35, "DISCIPLINE", "get up."),
    (DROP + 0.85, "FEAR", "what?!"), (T_OBS + 0.4, "OBSESSION", "we don't stop."), (T_PUSH + 0.9, "FEAR", "no... no!")]
TH_DUR = 1.7


def bx_at(t):
    if t < T_PUSH:
        x = BX(t)
    elif t < T_WIN:
        v = (t - T_PUSH) / P
        k = int(v)
        step = (PUSH_TO - BX(T_PUSH)) / N_PUSH
        x = BX(T_PUSH) + step * min(N_PUSH, k + smooth(min(1, (v - k) / 0.24)))
        x += 1.5 * math.sin(t * 61)
    else:                                                 # passa o cume e rola pelo outro lado
        u = t - T_WIN
        x = PUSH_TO + 150 * u + 420 * u * u
    for t0 in SLIPS:
        if t0 <= t < DROP:
            pass
    for t0, a in KICKS:
        if t >= t0 and t < T_PUSH:
            dt = t - t0
            x += a * math.exp(-dt * 3.5) * math.sin(2 * math.pi * 1.6 * dt)
    if T_QUIT <= t < DROP:                                # tremor a escorregar
        x += 1.2 * math.sin(t * 47)
    return x


def boulder_state(t):
    bx = bx_at(t)
    c = S.rest_center(G, bx, R)
    if t > T_WIN:                                         # sem tocar no chão: a saltar pelo outro lado
        u = t - T_WIN
        c = (c[0], c[1] - 60 * math.sin(math.pi * clamp(u / 0.5)) * (u < 0.5))
    ang = (bx - BX0) * 1.17 / R
    return bx, c, ang


# ---------- poses ----------
def hop(t, t0, p0, p1, dur=HOP, height=240):
    u = clamp((t - t0) / dur)
    x = lerp(p0[0], p1[0], smooth(u))
    y = lerp(p0[1], p1[1], u) - height * 4 * u * (1 - u)
    return x, y, u


def stand_at(x, y, arms="down", t=0.0):
    return S.stand_pose(lambda _x: y, x, arms, t)


def you_pose(t, c, bx, pulse):
    """Devolve (pose, mãos na pedra, esforço 0..1)."""
    K = S.K
    ph = (bx - BX0) / (14 * K)
    if t >= T_WIN + 0.08:                                 # salta para o cume e levanta os braços
        start = push_at(T_WIN, "YOU")
        t0 = T_WIN + 0.12
        x, y, u = hop(t, t0, (start["hip"][0], G(start["hip"][0])), SUMMIT, 0.5, 200)
        if u < 1:
            return S.blend(start, stand_at(x, y, "up", t), smooth(clamp((t - t0) / 0.15))), None, 0.0
        return stand_at(SUMMIT[0], SUMMIT[1], "up", t), None, 0.0
    crisis = ramp(t, T_QUIT - 0.1, T_QUIT + 0.35) * (1 - smooth(ramp(t, DROP + 0.1, DROP + 0.6)))
    effort = 0.45 + 0.25 * pulse
    crouch = 0.25 + 0.35 * pulse
    if t >= T_PUSH:
        v = (t - T_PUSH) / P
        heave = math.exp(-(v - int(v)) * 4.5)
        crouch = 0.2 + 0.6 * heave
        effort = 0.7 + 0.3 * heave
    lean = 42 + 8 * ramp(t, T_FEAR, T_QUIT)
    p, tgt = BD.on_boulder(lambda q: BD.push_right(G, q, ph, lean, crouch), c, R, -1)
    if crisis > 0:
        slide = 0.0
        for t0 in SLIPS:
            slide += smooth(clamp((t - t0) / 0.12)) * 0.4
        kp, ktgt = BD.on_boulder(lambda q: BD.kneel_push_slope(G, HILL.angle, q, min(1, slide)), c, R, -1)
        p = S.blend(p, kp, crisis)
        tgt = (lerp(tgt[0], ktgt[0], crisis), lerp(tgt[1], ktgt[1], crisis))
        effort = max(effort, 0.9 * crisis)
    tr = (1.0 + 2.0 * effort) if t < T_WIN else 0
    return S.offset(p, tr * math.sin(t * 57), 0.5 * tr * math.sin(t * 43)), tgt, effort


_cache = {}


def push_at(t, name):
    return _cache.get((round(t * FPS), name)) or _cache.get(("last", name))


def ally_pose(t, name, front, pulse, bx):
    """Aliados em fila atrás de ti, a empurrar as costas do da frente. Devolve (pose, alfa)."""
    K = S.K
    ph = (bx - BX0) / (14 * K) + {"MOTIVATION": 1.3, "DISCIPLINE": 2.1, "OBSESSION": 0.4}[name]
    tgt = BD.back_point(front, 1)
    crouch = 0.3 + 0.3 * pulse
    if t >= T_PUSH:
        v = (t - T_PUSH) / P + (0.5 if name == "OBSESSION" else 0)
        crouch = 0.2 + 0.6 * math.exp(-(v - int(v)) * 4.5)
    push = BD.push_right(G, tgt, ph, 44, crouch)
    if name == "MOTIVATION":
        land = T_MOT + LAND
        if t < land - HOP:
            return None, 0
        if t < land:
            x, y, u = hop(t, land - HOP, (-80, G(-80)), (push["hip"][0], G(push["hip"][0])))
            return stand_at(x, y, "up", t), 1
        if t < T_MOTGO:
            _ally_last["MOTIVATION"] = push
            return S.blend(stand_at(push["hip"][0], G(push["hip"][0]), "down"), push, smooth(clamp((t - land) / 0.25))), 1
        k = t - T_MOTGO                                    # larga, vira-se e vai-se embora encosta abaixo
        x0 = _ally_last.get("MOTIVATION", push)["hip"][0]
        xw = x0 - 95 * max(0.0, k - 0.3)
        wp = S.mirror(S.walk_pose(G(xw), xw, 2 * math.pi * 1.3 * k, 0.8), xw)
        q = S.blend(push, wp, smooth(clamp(k / 0.35)))
        return q, 1 - ramp(k, 1.2, 2.0)
    t_hit = DROP if name == "DISCIPLINE" else T_OBS
    if t < t_hit - FALL:
        return None, 0
    if t >= T_WIN + 0.08:                                  # sobem atrás de ti até perto do cume
        start = _ally_last.get(name, push)
        dest = SUMMIT[0] - (112 if name == "DISCIPLINE" else 205)
        t0 = T_WIN + (0.22 if name == "DISCIPLINE" else 0.32)
        x, y, u = hop(t, t0, (start["hip"][0], G(start["hip"][0])), (dest, G(dest)), 0.5, 180)
        if t < t0:
            return start, 1
        if u < 1:
            return stand_at(x, y, "up", t), 1
        return S.stand_pose(G, dest, "up", t + dest), 1
    _ally_last[name] = push
    if t < t_hit:
        u = clamp((t - (t_hit - FALL)) / FALL)
        return S.offset(push, 0, -1500 * (1 - u) ** 2), 1
    age = t - t_hit
    if age < 0.3:                                          # aterra agachado
        land = S.offset(push, 0, 10 * K * (1 - age / 0.3))
        return land, 1
    return push, 1


_ally_last = {}


def enemy_chain(t, c, bx, pulse):
    """Inimigos em fila do lado de cima: cada um empurra as costas do da frente. Devolve [(nome, pose, alfa)]."""
    K = S.K
    out = []
    front = None
    for i, name in enumerate(ENEMIES):
        t_in = T_IN[name]
        land = t_in + LAND
        if t < land - HOP:
            break
        ph = -(bx - BX0) / (14 * K) + 1.7 * i
        crouch = 0.2 + 0.25 * pulse
        lean = LEAN[name]
        if T_PUSH <= t < T_WIN:                              # recuam a escorregar, em pânico
            lean -= 10
        if t >= T_WIN:
            tgt = _enemy_last[name][1]
            p = BD.push_left(G, tgt, ph, lean, crouch)
        elif front is None:
            p, tgt = BD.on_boulder(lambda q: BD.push_left(G, q, ph, lean, crouch), c, R, 1)
        else:
            tgt = BD.back_point(front, -1)
            p = BD.push_left(G, tgt, ph, lean, crouch)
        if name == "TIRED":                                  # cabeça caída
            p["head"] = (p["head"][0] - 2 * K, p["head"][1] + 7 * K)
        if t < T_WIN:
            _enemy_last[name] = (p, tgt)
        if t < land:
            sx = W + 90
            x, y, u = hop(t, land - HOP, (sx, G(sx)), (p["hip"][0], G(p["hip"][0])))
            out.append((name, stand_at(x, y, "up", t * 3), 1.0))
            front = p
            continue
        age = t - land
        if age < 0.25:
            p = S.blend(stand_at(p["hip"][0], G(p["hip"][0]), "up", t), p, smooth(age / 0.25))
        if t >= T_WIN:                                       # a pedra passa-lhes por cima: voam
            base = _enemy_last[name][0]
            k = t - (T_WIN + 0.18 + 0.07 * i)
            if k > 0:
                vx = (240, 380, 520, 660)[i]
                q = S.offset(base, vx * k, -1900 * k + 1500 * k * k)
                hip = q["hip"]
                p = BD.rot_pose(q, hip, (7 + 2 * i) * k * (1 if i % 2 else -1))
            else:
                p = base
        out.append((name, p, 1.0))
        front = p if t < T_WIN else _enemy_last[name][0]
    return out


_enemy_last = {}


# ---------- câmara ----------
def camera(t, you_mid):
    f, a, z = [W / 2, 1000], [W / 2, 1000], 1.0
    c = smooth(ramp(t, T_FEAR + 0.3, DROP - 0.25)) * (1 - smooth(ramp(t, DROP - FALL - 0.07, DROP - FALL + 0.03)))
    if c > 0:
        f = [lerp(f[0], you_mid[0] + 140, c), lerp(f[1], you_mid[1] - 40, c)]
        a = [W / 2, lerp(a[1], H * 0.56, c)]
        z *= 1 + 0.45 * c
    if T_PUSH <= t < T_WIN + 0.4:
        v = (min(t, T_WIN) - T_PUSH) / P
        k = int(v)
        pw = 1 - smooth(ramp(t, T_WIN, T_WIN + 0.4))
        z *= 1 + 0.025 * min(N_PUSH, k + smooth(min(1, (v - k) / 0.15))) * pw
    cam = smooth(ramp(t, T_WIN + 0.35, T_END + 0.5))      # vai para o cume
    f = [lerp(f[0], SUMMIT[0] - 90, cam), lerp(f[1], SUMMIT[1] + 10, cam)]
    a = [lerp(a[0], W / 2, cam), lerp(a[1], 1000, cam)]
    z *= 1 + 0.3 * cam
    f[0] = clamp(f[0], a[0] / z, W - (W - a[0]) / z)
    f[1] = clamp(f[1], a[1] / z, H - (H - a[1]) / z)
    return z, f, a, cam


IMPACTS = [(DROP, N.WD_GOLD, 1.0), (T_OBS, N.WD_GOLD_HOT, 0.75)]


def shake(t, rnd, beat_k):
    k = 0.0
    if T_PUSH <= t < T_WIN:
        v = (t - T_PUSH) / P
        k = 1.0 + 7 * math.exp(-(v - int(v)) * P * 14)
    if T_WIN + 0.15 <= t < T_WIN + 0.75:
        k = 14 * (1 - (t - T_WIN - 0.15) / 0.6)
    for t0, _, s in IMPACTS:
        if t0 <= t < t0 + 0.45:
            k = max(k, 16 * s * (1 - (t - t0) / 0.45))
    k = max(k, beat_k)
    return (rnd.uniform(-k, k), rnd.uniform(-k, k)) if k else (0.0, 0.0)


def draw_name(ctx, gctx, name, p, col, alpha, row=0):
    hx, hy = p["head"]
    if hx > TEXT_MAX_X + 20 or hx < 30:
        alpha *= 0
    y = hy - S.HEAD_R - 16 - 28 * row
    if row < 0:                                           # aliados: nome por baixo dos pés (não choca com o YOU)
        hx = p["hip"][0]
        y = max(p["footL"][1], p["footR"][1]) + 34
    half = len(name) * 19 * 0.42 + 6
    N.name_tag(ctx, gctx, name, clamp(hx, 60 + half, TEXT_MAX_X - half), y, col, alpha, 19)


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
    prev_bx = bx_at(0)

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
        dark = 0.0
        if T_DARK <= t < DROP:
            dark = 1.0
        win = t - T_WIN - 0.18
        hot = 0.5 * math.exp(-win * 2.2) + 0.08 if win >= 0 else 0.0

        bx, c, ang = boulder_state(t)
        vb = (bx - prev_bx) / dt
        prev_bx = bx

        N.background(ctx, FLOOR, (1, 0.85, 0.6), 0.02 + 0.05 * hot)
        N.floor(ctx, gctx, FLOOR, 1.0 + 0.4 * pulse * post)

        # --- luzes de teatro (alternam à batida depois do drop)
        base = 0.035 * (1 - 0.8 * quiet)
        la = ra = base
        if post and t < T_WIN:
            la = base + 0.06 * (pulse if bi % 2 == 0 else 0.2 * pulse)
            ra = base + 0.04 * (pulse if bi % 2 == 1 else 0.2 * pulse)
        if dark:
            la, ra = 0.0, 0.012
        spotlight(ctx, c[0] - 220, c[0] - 170, G(c[0] - 170), 150, GOLD, la)
        spotlight(ctx, min(c[0] + 300, 900), min(c[0] + 260, 980), G(min(c[0] + 260, 980)), 160, N.WD_STRESS,
                  0.5 * ra * (1 - ramp(t, T_WIN, T_WIN + 0.5)))

        # --- poses
        you, you_tgt, effort = you_pose(t, c, bx, pulse)
        _cache[(f, "YOU")] = you
        if t < T_WIN:
            _cache[("last", "YOU")] = you
        figs = [("YOU", you, 1.0, 0.8 + 0.15 * ramp(t, DROP, DROP + 0.5) - 0.3 * quiet)]
        front = you
        for name in ("MOTIVATION", "DISCIPLINE", "OBSESSION"):
            if name == "MOTIVATION":
                p, a = ally_pose(t, name, you, pulse, bx)
            else:
                p, a = ally_pose(t, name, front, pulse, bx)
            if p is not None and a > 0:
                g = 0.8 if name == "MOTIVATION" else 0.75 + 0.3 * pulse
                figs.append((name, p, a, g))
                if name != "MOTIVATION":
                    front = p
                    land_x.setdefault(DROP if name == "DISCIPLINE" else T_OBS, (p["hip"][0], G(p["hip"][0])))
        for name, p, a in enemy_chain(t, c, bx, pulse):
            figs.append((name, p, a, 0.85))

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
        if abs(vb) > 25 and t < T_WIN:                        # poeira debaixo da pedra e dos pés quando ela anda
            n = 1 + int(abs(vb) / 120)
            gx = bx
            parts.emit(gx, G(gx) - 2, n, vx=(-80, 80), vy=(-90, -20), life=(0.4, 0.9), size=(1.5, 3.2),
                       color=(0.7, 0.7, 0.75), g=200, kind="dust")
            for name, p, a, g in figs:
                if name in ("YOU", "DOUBT", "TIRED", "NOT TODAY", "FEAR") and rnd.random() < 0.5:
                    fx_, fy_ = p["footL"]
                    parts.emit(fx_, fy_, 1, vx=(-60, 60), vy=(-80, -10), life=(0.3, 0.7), size=(1.4, 2.8),
                               color=(0.7, 0.7, 0.75), g=250, kind="dust")
        if post and new_beat and t < T_WIN and you_tgt is not None:     # faíscas em cada batida no contacto
            parts.emit(you_tgt[0], you_tgt[1], 14, vx=(-260, 120), vy=(-260, -40), life=(0.3, 0.7), size=(1.2, 2.6),
                       color=GOLD, g=500, kind="spark")
        if T_PUSH <= t < T_WIN and new_beat:
            burst.emit(c[0], c[1], 24, vx=(-420, 420), vy=(-380, 120), life=(0.3, 0.7), size=(1.3, 2.8),
                       color=(1, 0.85, 0.5), g=600, kind="spark")
        if you_tgt is not None and rnd.random() < 0.06 + 0.3 * effort:   # suor
            hx, hy = you["head"]
            parts.emit(hx, hy - 4, 1, vx=(-120, 40), vy=(-160, -60), life=(0.35, 0.6), size=(1.6, 2.6),
                       color=(0.75, 1.0, 0.85), g=700, kind="sweat")
        for t0 in SLIPS:                                       # escorregão: gravilha a saltar dos joelhos
            if abs(t - t0) < dt / 2:
                kx, ky = you["footL"]
                parts.emit(kx, ky, 18, vx=(-200, 40), vy=(-200, -40), life=(0.3, 0.7), size=(1.4, 3.0),
                           color=(0.8, 0.8, 0.85), g=700, kind="dust")
        for t0, col, s in IMPACTS:
            if abs(t - t0) < dt / 2 and t0 in land_x:
                lx, ly = land_x[t0]
                burst.emit(lx, ly - 6, int(50 * s), vx=(-600, 600), vy=(-650, -40), life=(0.4, 1.2),
                           size=(1.6, 3.6), color=col, g=650, kind="spark")
                burst.emit(lx, ly - 2, int(60 * s), vx=(-500, 500), vy=(-120, -10), life=(0.5, 1.0),
                           size=(2, 4), color=(1, 1, 1), g=200, kind="ember")
        if abs(win) < dt / 2:
            for _ in range(3):
                burst.emit(SUMMIT[0], SUMMIT[1] - 40, 60, vx=(-800, 800), vy=(-1000, -100), life=(0.6, 1.6),
                           size=(1.6, 3.8), color=GOLD, g=420, kind="spark")
        parts.step(dt)
        burst.step(dt)

        # --- cena
        for cc in (ctx, gctx):
            cc.save()
            cc.translate(dx, dy)
        rays = 0.0
        for t0, _, s_ in IMPACTS:
            if t >= t0 and t0 in land_x:
                rays += 0.18 * s_ * math.exp(-(t - t0) * 3.0)
        if rays > 0:
            lx, ly = land_x[DROP]
            N.god_rays(ctx, gctx, lx, ly, rays, t, col=(1.0, 0.82, 0.45), seed=3)
        if win >= 0:                                           # explosão de luz dourada no cume
            N.god_rays(ctx, gctx, SUMMIT[0], SUMMIT[1] - 30, 0.08 + 0.55 * math.exp(-win * 2.0), t, seed=5)
            Rr = 300 + 420 * smooth(ramp(t, T_WIN + 0.18, T_END + 0.4))
            rg = cairo.RadialGradient(SUMMIT[0], SUMMIT[1] - 60, 0, SUMMIT[0], SUMMIT[1] - 60, Rr)
            rg.add_color_stop_rgba(0, 1, 0.9, 0.65, min(0.42, 0.2 + 0.3 * hot))
            rg.add_color_stop_rgba(0.45, 1, 0.75, 0.35, 0.14 * min(1, hot + 0.3))
            rg.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
            ctx.set_source(rg)
            ctx.paint()
        HILL.draw(ctx, gctx, (0.78, 0.84, 1.0), pulse * (0.5 + 0.5 * post), 1 - 0.5 * quiet)
        BD.summit_flag(ctx, gctx, SUMMIT[0] + 6, SUMMIT[1], t, GOLD, pulse + 0.6 * hot,
                       (1.0 - 0.75 * dark - 0.35 * quiet) * (1 - ramp(t, T_WIN + 0.2, T_WIN + 0.5)))
        for t0, col, s in IMPACTS:
            if t0 not in land_x:
                continue
            lx, ly = land_x[t0]
            if t0 - FALL <= t < t0 + 0.2:
                a = 1.0 if t < t0 + 0.06 else (1 - (t - t0 - 0.06) / 0.14) * (0.6 + 0.4 * lrnd.random())
                N.lightning(ctx, gctx, lx, -20, ly - 30, col, 0.38 * a, lrnd, width=2.5 * s + 1.5)
            for cc in (ctx, gctx):
                cc.new_path()
                cc.save()
                cc.translate(lx, ly)
                cc.rotate(-HILL.angle)
                cc.translate(-lx, -ly)
            N.shockwave(ctx, gctx, lx, ly, (t - t0) / 0.6, col, s * 0.4)
            N.shockwave(ctx, gctx, lx, ly, (t - t0 - 0.12) / 0.6, (1, 1, 1), s * 0.25)
            for cc in (ctx, gctx):
                cc.restore()
            N.speed_lines(ctx, gctx, lx, ly - 100, (t - t0) / 0.3, col, int(t0 * 100), n=12)
        if win >= 0:
            ctx.new_path()
            gctx.new_path()
            N.shockwave(ctx, gctx, SUMMIT[0], SUMMIT[1], win / 0.8, GOLD, 0.9)
            N.speed_lines(ctx, gctx, SUMMIT[0], SUMMIT[1] - 60, win / 0.35, GOLD, 77, n=14)
        # figuras atrás da pedra? não: a pedra fica por trás das mãos
        BD.draw_boulder(ctx, gctx, c, R, ang, BD.STONE, pulse * (0.5 + 0.5 * post), 1.0, 0.0)
        for name, p, a, g in reversed(figs):
            if a > 0:
                N.figure(ctx, gctx, p, COL[name], g, a, head="ring")
        if you_tgt is not None and effort > 0.45:
            strain_marks(ctx, gctx, you["head"], S.HEAD_R, N.YOU_GREEN, t, min(1, (effort - 0.45) * 2.5), side=-1)
        parts.draw(ctx, gctx)
        burst.draw(ctx, gctx)
        for cc in (ctx, gctx):
            cc.restore()

        N.reflect(surf, FLOOR)
        N.reflect(glow, FLOOR, alpha=0.2)

        # --- texto do mundo
        rows = {"DOUBT": 0, "TIRED": 0, "NOT TODAY": 1, "FEAR": 2, "MOTIVATION": -1, "DISCIPLINE": -1, "OBSESSION": -1}
        name_a = 1 - ramp(t, T_WIN + 0.05, T_WIN + 0.3)
        for name, p, a, g in figs:
            if a > 0.05:
                na = a * (name_a if name != "YOU" else 1 - ramp(t, T_END - 0.2, T_END + 0.2))
                if name in ENEMIES:
                    na *= 1 - ramp(t, T_PUSH + 0.4, T_PUSH + 0.8)
                elif name != "YOU":
                    na *= 1 - ramp(t, T_WIN, T_WIN + 0.2)
                draw_name(ctx, gctx, name, p, COL[name], na, rows.get(name, 0))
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
            off = {"TIRED": 150, "FEAR": 150, "DISCIPLINE": 150, "OBSESSION": 120, "MOTIVATION": 150}.get(who, 115)
            y = min(hy - off, c[1] - R - 50) if who in ("YOU", "DISCIPLINE") else hy - off
            wtxt = len(txt) * size * 0.42
            x = clamp(hx, 60 + wtxt / 2, TEXT_MAX_X - wtxt / 2)
            a = min(1, age / 0.15) * (1 - ramp(age, TH_DUR - 0.35, TH_DUR)) * fig[2]
            N.thought(ctx, gctx, txt, x, y - 10 * smooth(age / TH_DUR), col, a, size, N.pop(age),
                      shake=1.6 if big or (who == "FEAR" and t > DROP) else 0, rnd=rnd)

        add_glow_hq(surf, glow, gain=0.75 + (0.25 + 0.2 * post) * pulse, seed=f)

        # --- composição final
        fl, punch = 0.0, 0.0
        for t0, col, s in IMPACTS:
            if t >= t0:
                fl = max(fl, 0.05 * s * math.exp(-(t - t0) * 14))
                punch = max(punch, 0.08 * s * math.exp(-(t - t0) * 6))
        if win >= 0:
            fl = max(fl, 0.1 * math.exp(-win * 10))
            punch = max(punch, 0.07 * math.exp(-win * 5))
        if down and t < T_WIN:
            fl = max(fl, 0.03 * math.exp(-bt * 16))
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        you_mid = (you["hip"][0], (you["neck"][1] + you["hip"][1]) / 2)
        z, (fxw, fyw), (axs, ays), cam = camera(t, you_mid)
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
        ta = 1.0 if k == 0 else min(1, 0.35 + age / 0.12)
        ty = TITLE_Y + (0 if k == 0 else 14 * (1 - smooth(age / 0.25)))
        size = 64 if title in ("PUSH.", "THE TOP.") else 44
        if title == "PUSH.":
            size *= 1 + 0.12 * math.exp(-((t - T_PUSH) / P % 1) * P * 10)
        col = GOLD if title == "THE TOP." else N.WHITE
        N.neon_title(fctx, None, title, ty, size, col, ta, pulse, max_w=800)
        N.day_counter(fctx, f"DAY {shown_day}", TITLE_Y + 50 + (14 if size > 50 else 0), 1.0)
        from lib.core import draw_text
        draw_text(fctx, HANDLE, 60, 236, 22, (0.85, 0.85, 0.9, 0.5), 1.5)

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
            print(f"{t:5.1f}s  bx {bx:6.1f}  {title}", flush=True)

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
