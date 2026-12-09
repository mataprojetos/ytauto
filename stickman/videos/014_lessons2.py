"""#014 lessons2: sequela do #013 — 6 mini-lições novas, mesmo estilo MINIMALISTA (fundo preto, bonecos brancos,
frase fina por cima, pulsação ligeira, loop perfeito).

    python3 stickman/videos/014_lessons2.py            # render completo -> out/lessons2_v1.mp4 + preview com música
    python3 stickman/videos/014_lessons2.py --sheet    # só a folha de controlo

Loop perfeito: o último frame é o frame 0 (volta à cena 1). Música de referência: Stakillaz a começar aos 3,97 s
(drop da música 20,97 s -> 17,00 s do vídeo = o contador "DAY" dispara na lição 4).
"""
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib import fx  # noqa: E402
from lib import mini as M  # noqa: E402
from lib.beats import BeatSync  # noqa: E402
from lib.core import FPS, H, THIN, W, clamp, draw_text, ensure_font, lerp, pchip, ramp, smooth  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "out")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
MUSIC_START = 3.97
DROP = 17.00
BEAT = 60 / 129.2
LEN = 11.5 * BEAT                 # ~5,34 s por lição
S4 = DROP - 2 * BEAT              # a lição 4 começa 2 batidas antes do drop
STARTS = [0.0] + [S4 + (k - 3) * LEN for k in range(1, 7)]   # último = fim da cena 6
OUTRO = 0.45
T = STARTS[-1] + OUTRO
N = int(round(T * FPS))
CX = 500
TY = 400

PHRASES = [
    ["Busy is not productive."],
    ["Everyone wants the view.", "Few want the climb."],
    ["Don't compare your chapter 1", "to their chapter 20."],
    ["Your habits build", "your future self."],
    ["Fall seven times,", "stand up eight."],
    ["Work in silence.", "Let success make the noise."],
]
WARM = (1.0, 0.82, 0.42)

SYNC = None


def sync():
    global SYNC
    if SYNC is None:
        SYNC = BeatSync.from_audio(MUSIC, drop_at=DROP, duration=T + 1, music_drop=DROP + MUSIC_START)
    return SYNC


def pulse(t):
    env = ramp(t, 0.0, 0.4) * (1 - ramp(t, T - 0.8, T - 0.45))
    k = 0.45 if t < DROP else 1.0
    return sync().pulse(t) * k * env


def path_pts(pts, step):
    """Pontos igualmente espaçados ao longo de uma polilinha + direção."""
    out = []
    acc = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        if d < 1e-6:
            continue
        ux, uy = (x1 - x0) / d, (y1 - y0) / d
        s = acc
        while s < d:
            out.append((x0 + ux * s, y0 + uy * s, ux, uy))
            s += step
        acc = s - d
    return out


def along(pts, k):
    """Ponto na fração k (0..1) do comprimento de uma polilinha."""
    segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    L = sum(segs) * clamp(k)
    for (a, b), d in zip(zip(pts, pts[1:]), segs):
        if L <= d:
            e = L / max(d, 1e-6)
            return lerp(a[0], b[0], e), lerp(a[1], b[1], e), (b[0] - a[0]) / d, (b[1] - a[1]) / d
        L -= d
    a, b = pts[-2], pts[-1]
    d = segs[-1]
    return b[0], b[1], (b[0] - a[0]) / d, (b[1] - a[1]) / d


# ---------------------------------------------------------------- cena 1: Busy vs Productive
def scene1(ctx, u, pk):
    G = 1380
    M.ground(ctx, G)
    # roda de hamster gigante
    cx, cy, R = 255, 1110, 200
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(0.75, 0.75, 0.75, 0.6)
    ctx.set_line_width(6)
    for dx in (-85, 85):
        ctx.move_to(cx, cy)
        ctx.line_to(cx + dx, G)
    ctx.stroke()
    rot = -u * 7.5
    ctx.set_source_rgba(0.9, 0.9, 0.9, 0.85)
    ctx.set_line_width(5)
    ctx.arc(cx, cy, R, 0, 2 * math.pi)
    ctx.stroke()
    ctx.set_line_width(2)
    ctx.set_source_rgba(0.9, 0.9, 0.9, 0.35)
    ctx.arc(cx, cy, R - 14, 0, 2 * math.pi)
    ctx.stroke()
    for k in range(10):
        a = rot + k * math.pi / 5
        ctx.move_to(cx, cy)
        ctx.line_to(cx + math.cos(a) * (R - 14), cy + math.sin(a) * (R - 14))
        ctx.stroke()
        ctx.set_line_width(4)
        ctx.move_to(cx + math.cos(a) * (R - 14), cy + math.sin(a) * (R - 14))
        ctx.line_to(cx + math.cos(a) * R, cy + math.sin(a) * R)
        ctx.stroke()
        ctx.set_line_width(2)
    ctx.arc(cx, cy, 9, 0, 2 * math.pi)
    ctx.fill()
    # corredor (corre sem sair do sítio)
    s = 0.8
    J = M.draw_fig(ctx, cx + 4, cy + R - 16, M.run(u * 17), f=1, s=s, bright=0.95)
    for k in range(3):     # riscos de esforço atrás
        a = (u * 3 + k / 3) % 1
        y = J["sh"][1] + 10 + k * 40
        ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - a))
        ctx.set_line_width(3)
        ctx.move_to(J["hip"][0] - 60 - 60 * a, y)
        ctx.line_to(J["hip"][0] - 30 - 60 * a, y)
        ctx.stroke()
    for k in range(4):     # gotas de suor
        a = (u * 1.6 + k * 0.27) % 1
        hx, hy = J["head"]
        M.halo(ctx, hx - 20 - 50 * a, hy - 10 - 40 * a + 90 * a * a, 7, 0.6 * (1 - a), (0.7, 0.9, 1.0))
    M.label(ctx, "Busy", cx, cy - R - 40, size=34)
    # Productive: caminha calmamente até à bandeira
    FX = 790
    M.flag(ctx, FX, G, 1.0, ramp(u, 3.75, 4.1) * (1 + 0.15 * pk), wave=u)
    x = lerp(500, FX - 45, smooth(ramp(u, 0.15, 3.75)))
    p = M.walk(u * 6.5, amp=22) if u < 3.75 else M.pose()
    up = ramp(u, 3.8, 4.15)
    if up > 0:
        p = M.arms_up(up)
        M.halo(ctx, x, G - 160, 230, 0.10 * up + 0.04 * pk)
        for k, (dx, dy) in enumerate([(-80, -220), (85, -250), (70, -140)]):
            M.sparkle(ctx, x + dx, G + dy, 15 + 6 * math.sin(u * 7 + k), 0.8 * up)
    D = M.draw_fig(ctx, x, G, p, f=1, s=0.9, bright=1 + 0.05 * pk)
    M.label(ctx, "Productive", min(x, 760), D["head"][1] - 70, size=32)


# ---------------------------------------------------------------- cena 2: a vista e a subida
MOUNT = [(300, 1400), (470, 1060), (540, 1100), (660, 760), (760, 960), (820, 920), (880, 1010), (880, 1400)]
CLIMB = [(330, 1400), (470, 1060), (540, 1100), (660, 760)]


def scene2(ctx, u, pk):
    G = 1400
    top = ramp(u, 3.95, 4.15)
    sun = smooth(ramp(u, 3.95, 5.0))
    # vista: brilho atrás do cume (fraco antes, nascer do sol no topo)
    M.halo(ctx, 680, 800, 380 + 220 * sun, 0.10 + 0.05 * math.sin(u * 3) + 0.25 * sun, WARM)
    if sun > 0:
        sy = lerp(900, 690, sun)
        for k in range(12):
            ang = -math.pi / 2 + (k - 5.5) * 0.24 + 0.03 * math.sin(u * 2 + k)
            ctx.set_source_rgba(*WARM, 0.12 * sun)
            ctx.move_to(680, sy)
            ctx.line_to(680 + math.cos(ang - 0.05) * 700, sy + math.sin(ang - 0.05) * 700)
            ctx.line_to(680 + math.cos(ang + 0.05) * 700, sy + math.sin(ang + 0.05) * 700)
            ctx.close_path()
            ctx.fill()
        g = cairo.RadialGradient(680, sy, 0, 680, sy, 95)
        g.add_color_stop_rgba(0, 1, 0.95, 0.75, sun)
        g.add_color_stop_rgba(0.8, 1, 0.78, 0.35, sun)
        g.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
        ctx.set_source(g)
        ctx.arc(680, sy, 95, 0, 2 * math.pi)
        ctx.fill()
    # montanha
    ctx.move_to(*MOUNT[0])
    for pt in MOUNT[1:]:
        ctx.line_to(*pt)
    ctx.close_path()
    ctx.set_source_rgb(0.055, 0.055, 0.055)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.9, 0.9, 0.9, 0.55 + 0.3 * sun)
    ctx.set_line_width(3)
    ctx.stroke()
    M.ground(ctx, G, x0=60, x1=880)
    # multidão a olhar para cima
    s = 0.62
    for i, (x, ss) in enumerate([(85, 0.58), (130, 0.64), (178, 0.6), (225, 0.66)]):
        sway = 3 * math.sin(u * 1.5 + i * 1.3)
        M.draw_fig(ctx, x, G, M.pose(head=-28 + sway, ls=8, rs=-8, torso=-4), f=1, s=ss,
                   bright=0.62 + 0.25 * sun)
    # quem sobe
    if u < 0.65:
        x, y = lerp(272, 330, smooth(ramp(u, 0.25, 0.65))), G
        p = M.walk(u * 9) if u > 0.25 else M.pose(head=-28, ls=8, rs=-8, torso=-4)
    else:
        k = ramp(u, 0.65, 3.95)
        x, y, _, _ = along(CLIMB, k)
        p = M.blend(M.walk(u * 10, amp=30), M.pose(torso=28, ls=70, le=20, rs=40, re=30), 0.45) \
            if k < 1 else M.pose()
    if top > 0:
        p = M.arms_up(top)
        for k, (dx, dy) in enumerate([(-80, -200), (80, -230), (95, -110)]):
            M.sparkle(ctx, x + dx, y + dy, 15 + 5 * math.sin(u * 8 + k), 0.8 * top)
    M.draw_fig(ctx, x, y + 4, p, f=1, s=s, bright=1 + 0.06 * pk, glow=top)


# ---------------------------------------------------------------- cena 3: capítulo 1 vs capítulo 20
ROAD_Y = 900
ROWS = [1480, 1380, 1280, 1180, 1080]


def _trail():
    pts = [(60, ROWS[0])]
    x_l, x_r = 130, 830
    for i, y in enumerate(ROWS):
        right = i % 2 == 0
        xe = x_r if right else x_l
        if i == len(ROWS) - 1:
            xe = 520
        pts.append((xe, y))
        if i < len(ROWS) - 1:   # meia-volta
            yn = ROWS[i + 1]
            r = (y - yn) / 2
            for k in range(1, 12):
                a = math.pi * k / 12
                pts.append((xe + (r * math.sin(a)) * (1 if right else -1), y - r + r * math.cos(a)))
    for k in range(1, 11):     # sobe até à estrada e segue até ao da frente
        e = k / 10
        pts.append((lerp(520, 610, smooth(e)) + 40 * math.sin(math.pi * e), lerp(ROWS[-1], ROAD_Y, e)))
    pts.append((650, ROAD_Y))
    return pts


TRAIL = path_pts(_trail(), 26)


def foot(ctx, x, y, ux, uy, side, a, rgb):
    px, py = -uy, ux
    fx_, fy_ = x + px * 7 * side, y + py * 7 * side
    ctx.save()
    ctx.translate(fx_, fy_)
    ctx.rotate(math.atan2(uy, ux))
    ctx.scale(1, 0.55)
    ctx.arc(0, 0, 8, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(*rgb, a)
    ctx.fill()


def scene3(ctx, u, pk):
    z = lerp(1.45, 1.0, smooth(ramp(u, 0.9, 2.6)))
    e = smooth(ramp(u, 0.9, 2.6))
    ccx, ccy = lerp(480, W / 2, e), lerp(ROAD_Y + 20, 1000, e)
    ctx.save()
    ctx.translate(W / 2, 1000)
    ctx.scale(z, z)
    ctx.translate(-ccx, -ccy)
    # estrada
    ctx.set_source_rgba(1, 1, 1, 0.22)
    ctx.rectangle(200, ROAD_Y, 680, 2.5)
    ctx.fill()
    # rasto do da frente: acende do início até ele
    rev = ramp(u, 1.0, 3.1)
    n = len(TRAIL)
    for i, (x, y, ux, uy) in enumerate(TRAIL):
        lit = clamp(rev * n - i)
        a = 0.10 + 0.75 * lit
        if lit > 0:
            M.halo(ctx, x, y, 16, 0.18 * lit * (0.8 + 0.2 * math.sin(u * 6 + i * 0.5)), WARM)
        foot(ctx, x, y, ux, uy, 1 if i % 2 else -1, a, WARM if lit > 0 else (1, 1, 1))
    if rev > 0 and rev < 1:     # ponta a brilhar
        x, y, _, _ = TRAIL[min(n - 1, int(rev * n))]
        M.halo(ctx, x, y, 45, 0.5, WARM)
    # o da frente (capítulo 20)
    s = 0.62
    FXp = lerp(650, 720, ramp(u, 3.3, 5.3))
    pf = M.walk(u * 6, amp=18) if 3.3 < u < 5.3 else M.pose(head=-3 * math.sin(u * 2))
    Fj = M.draw_fig(ctx, FXp, ROAD_Y, pf, f=1, s=s, bright=0.95)
    M.label(ctx, "CHAPTER 20", FXp, Fj["head"][1] - 45, size=22)
    # o do início (capítulo 1)
    go = ramp(u, 3.35, 3.7)
    BX = lerp(250, 350, ramp(u, 3.75, 5.3))
    if u < 3.75:
        pb = M.blend(M.pose(torso=8, head=24, ls=-4, le=6, rs=4, re=6, lh=4, rh=-4), M.pose(head=-6), go)
    else:
        pb = M.walk(u * 7, amp=20)
    if u > 3.75:     # as primeiras pegadas dele
        for j in range(int((BX - 250) / 26)):
            foot(ctx, 262 + j * 26, ROAD_Y + 4, 1, 0, 1 if j % 2 else -1, 0.85, WARM)
    Bj = M.draw_fig(ctx, BX, ROAD_Y, pb, f=1, s=s, bright=0.85 + 0.15 * go + 0.05 * pk, glow=go * 0.6)
    if go > 0:   # sorriso
        hx, hy = Bj["head"]
        ctx.set_source_rgba(0, 0, 0, go)
        ctx.set_line_width(2.6)
        ctx.arc(hx + 4, hy + 1, 7.5, 0.25 * math.pi, 0.8 * math.pi)
        ctx.stroke()
    M.label(ctx, "CHAPTER 1", BX, Bj["head"][1] - 45, size=22)
    ctx.restore()


# ---------------------------------------------------------------- cena 4: hábitos e o eu futuro
def day_at(u):
    t_drop = DROP - S4
    if u < t_drop:
        return 1 + u / (t_drop / 2.2)
    k = ramp(u, t_drop, 4.0)
    return min(365.0, 3.2 * math.exp(math.log(365 / 3.2) * k ** 1.4))


def scene4(ctx, u, pk):
    G = 1400
    M.ground(ctx, G)
    day = day_at(u)
    prog = (day - 1) / 364
    # muro de blocos (um por dia, até 4 x 14)
    BW, BH, X0 = 42, 26, 80
    nb = min(56, int(1 + 55 * prog ** 0.55))
    for i in range(nb):
        r, c = divmod(i, 4)
        new = i == nb - 1 and day < 365
        M.block(ctx, X0 + c * BW, G - (r + 1) * BH, BW, BH, fill=0.25 if new else 0.11)
    # construtor
    s = 0.85
    if day < 365:
        ph = (day % 1.0) if day < 6 else (u * 5.0) % 1.0
        bend = math.sin(math.pi * ph)
        p = M.blend(M.pose(head=-4), M.pose(torso=40, ls=70, le=10, rs=55, re=20, lh=30, lk=40, rh=-5, rk=15), bend)
        f = -1
    else:
        p, f = M.pose(head=-6), 1
    M.draw_fig(ctx, 330, G, p, f=f, s=s, bright=0.95)
    # eu futuro: transparente -> sólido, cresce e fica mais forte
    sol = ramp(u, 4.0, 4.35)
    fs = lerp(0.7, 1.28, smooth(prog))
    fa = lerp(0.14, 0.55, prog) + 0.45 * sol
    pf = M.blend(M.pose(ls=18, rs=-18), M.arms_up(1.0), sol)
    if sol > 0:
        M.halo(ctx, 650, G - 200 * fs, 300, 0.12 * sol + 0.05 * pk)
        for k, (dx, dy) in enumerate([(-130, -330), (120, -370), (140, -170), (-110, -150)]):
            M.sparkle(ctx, 650 + dx, G + dy, 16 + 6 * math.sin(u * 8 + k), 0.85 * sol)
    J = M.draw_fig(ctx, 650, G, pf, f=-1, s=fs, alpha=fa, bright=1 + 0.06 * pk, glow=sol)
    if sol < 1:      # contorno tracejado enquanto é "fantasma"
        ctx.set_source_rgba(1, 1, 1, 0.5 * (1 - sol))
        ctx.set_line_width(2)
        ctx.set_dash([6, 7])
        ctx.arc(J["head"][0], J["head"][1], M.LEN["head"] * fs + 9, 0, 2 * math.pi)
        ctx.stroke()
        ctx.set_dash([])
    M.label(ctx, "FUTURE YOU", 650, J["head"][1] - 60 * fs, alpha=0.5 + 0.5 * sol, size=26)
    return f"DAY {int(day)}"


# ---------------------------------------------------------------- cena 5: cai 7, levanta 8
CYC = 1.25 * BEAT
C0 = 0.12
FIGX = 330
STEP = 150


def _fall_state(u):
    """(nº de quedas, fase da queda 0..1 ou None, deslocação do mundo, pose)."""
    i = int((u - C0) // CYC) if u >= C0 else -1
    if 0 <= i < 7:
        ph = (u - C0 - i * CYC) / CYC
        if ph < 0.32:                     # anda até ao obstáculo
            k = ph / 0.32
            return i, STEP * (i + k), M.walk(u * 11, amp=26)
        if ph < 0.48:                     # tropeça e cai
            k = (ph - 0.32) / 0.16
            p = M.blend(M.trip(), M.fall_fwd(), smooth(k)) if k > 0.3 else M.blend(M.walk(u * 11), M.trip(), k / 0.3)
            return i + 1, STEP * (i + 1), p
        if ph < 0.6:
            return i + 1, STEP * (i + 1), M.fall_fwd()
        k = (ph - 0.6) / 0.4              # levanta-se
        p = M.blend(M.fall_fwd(), M.crouch(0.9), smooth(k / 0.5)) if k < 0.5 else \
            M.blend(M.crouch(0.9), M.pose(), smooth((k - 0.5) / 0.5))
        return i + 1, STEP * (i + 1), p
    if u < C0:
        return 0, 0.0, M.walk(u * 11, amp=26)
    t8 = C0 + 7 * CYC
    return 7, STEP * 7 + (u - t8) * 230, M.walk(u * 9, amp=24)


def rock(ctx, x, y, kind):
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if kind == 0:
        ctx.move_to(x - 26, y)
        ctx.line_to(x - 18, y - 24)
        ctx.line_to(x + 4, y - 32)
        ctx.line_to(x + 24, y - 16)
        ctx.line_to(x + 28, y)
    elif kind == 1:
        M.rrect(ctx, x - 22, y - 30, 44, 30, 4)
    else:
        ctx.move_to(x - 30, y)
        ctx.curve_to(x - 26, y - 22, x + 26, y - 22, x + 30, y)
    ctx.close_path()
    ctx.set_source_rgba(0.13, 0.13, 0.13, 1)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.9, 0.9, 0.9, 0.8)
    ctx.set_line_width(3)
    ctx.stroke()


def scene5(ctx, u, pk):
    G = 1340
    falls, scroll, p = _fall_state(u)
    M.ground(ctx, G)
    for j in range(7):        # obstáculos (o pé chega a cada um no fim de cada caminhada)
        x = FIGX + 40 + STEP * (j + 1) - scroll
        if 40 < x < 900:
            rock(ctx, x, G, j % 3)
    for j in range(16):       # marcas no chão a passar
        x = (j * 70 - scroll) % 980 - 50
        ctx.set_source_rgba(1, 1, 1, 0.12)
        ctx.rectangle(x, G + 22, 24, 2)
        ctx.fill()
    t8 = C0 + 7 * CYC
    st = ramp(u, t8, t8 + 0.3)
    s = 0.85
    if st > 0:
        M.halo(ctx, FIGX, G - 140, 240, 0.12 * st + 0.05 * pk)
        for k, (dx, dy) in enumerate([(-80, -210), (85, -240), (100, -120)]):
            M.sparkle(ctx, FIGX + dx, G + dy, 15 + 6 * math.sin(u * 8 + k), 0.8 * st)
    # poeira em cada queda
    if 0 <= u - C0 and falls >= 1 and st == 0:
        ph = ((u - C0) % CYC) / CYC
        if 0.42 < ph < 0.75:
            a = (ph - 0.42) / 0.33
            for d in (-1, 1):
                M.halo(ctx, FIGX + 60 + d * (30 + 70 * a), G - 8, 22 + 20 * a, 0.2 * (1 - a))
    M.draw_fig(ctx, FIGX, G, p, f=1, s=s, bright=0.9 + 0.1 * st + 0.05 * pk, glow=st)
    if st > 0:
        return "STAND UP  8"
    return f"FALL  {falls}" if falls else "FALL  0"


# ---------------------------------------------------------------- cena 6: trabalhar em silêncio
def megaphone(ctx, x, y, ang, a=1.0):
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = -uy, ux
    L = 62
    ctx.move_to(x + px * 8, y + py * 8)
    ctx.line_to(x + ux * L + px * 28, y + uy * L + py * 28)
    ctx.line_to(x + ux * L - px * 28, y + uy * L - py * 28)
    ctx.line_to(x - px * 8, y - py * 8)
    ctx.close_path()
    ctx.set_source_rgba(0.2, 0.2, 0.2, a)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.92, 0.92, 0.92, a)
    ctx.set_line_width(3.5)
    ctx.stroke()
    return x + ux * L, y + uy * L


FW = [(3.75, 560, 690, (1.0, 0.82, 0.4)), (4.05, 790, 640, (1.0, 0.45, 0.6)), (4.35, 680, 560, (0.5, 0.9, 1.0)),
      (4.7, 560, 600, (1.0, 1.0, 1.0)), (4.95, 800, 720, (1.0, 0.82, 0.4))]


def scene6(ctx, u, pk):
    G = 1440
    M.ground(ctx, G)
    # torre (o construtor fica por cima e põe um bloco por baixo de cada vez)
    TX, TW, BH, NB = 600, 96, 52, 9
    tb = [0.35 + i * 0.36 for i in range(NB)]
    done = ramp(u, tb[-1] + 0.35, tb[-1] + 0.6)
    lit = ramp(u, 3.6, 3.85)
    h = 0.0
    p = M.pose(head=4)
    for i, t0 in enumerate(tb):
        if u < t0:
            break
        k = clamp((u - t0) / 0.3)
        h = (i + smooth(k)) * BH
        if k < 1:
            p = M.blend(M.crouch(0.5), M.pose(lh=20, rh=-20, ls=30, rs=-30), math.sin(math.pi * k))
    nfull = int(h // BH + 1e-6)
    for i in range(nfull + 1):
        top = G - min(h, (i + 1) * BH)
        bot = G - i * BH
        if bot - top < 1:
            continue
        M.block(ctx, TX, top, TW, bot - top, fill=lerp(0.11, 0.0, lit))
        if lit > 0:
            M.rrect(ctx, TX + 6, top + 6, TW - 12, bot - top - 12, 4)
            ctx.set_source_rgba(*WARM, 0.55 * lit * (0.85 + 0.15 * math.sin(u * 9 + i)))
            ctx.fill()
    if lit > 0:
        M.halo(ctx, TX + TW / 2, G - h / 2, 380, 0.16 * lit + 0.05 * pk, WARM)
    M.draw_fig(ctx, TX + TW / 2, G - h, p, f=-1, s=0.75, bright=1 + 0.06 * pk * lit)
    for t0, x, y, rgb in FW:
        M.firework(ctx, x, y, u - t0, rgb, seed=int(x))
    # o do megafone: muito barulho, nada construído
    calm = ramp(u, 3.65, 4.1)
    s = 0.85
    base = M.blend(M.pose(torso=-6 + 4 * math.sin(u * 13), ls=70 + 6 * math.sin(u * 13), le=8, rs=-25, re=40,
                          lh=8, rh=-8), M.pose(head=-30, ls=10, le=10, rs=-10), calm)
    J = M.draw_fig(ctx, 190, G, base, f=1, s=s * lerp(1.0, 0.9, calm), bright=lerp(0.95, 0.7, calm))
    ang = lerp(-0.35, 1.3, calm)
    mx, my = megaphone(ctx, J["lha"][0], J["lha"][1], ang)
    for k in range(12):
        a = (u - k * 0.31) / 1.1
        if 0 <= a <= 1 and u - k * 0.31 < 3.4 and calm < 1:
            r = 30 + 300 * a
            ctx.set_source_rgba(0.92, 0.92, 0.92, 0.75 * (1 - a) * (1 - calm))
            ctx.set_line_width(5 - 2 * a)
            ctx.arc(mx, my, r, -0.35 - 0.6, -0.35 + 0.6)
            ctx.stroke()
SCENES = [scene1, scene2, scene3, scene4, scene5, scene6]


# ---------------------------------------------------------------- composição
def render(t, seed=0):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    pk = pulse(t)
    if t >= STARTS[-1]:          # regresso à cena 1 (frame final = frame 0)
        k, u = 0, 0.0
        fade = ramp(t, STARTS[-1] + 0.02, STARTS[-1] + 0.25)
        text_a, rise = 1.0, 0.0
    else:
        k = max(i for i in range(6) if STARTS[i] <= t)
        u = t - STARTS[k]
        Lk = STARTS[k + 1] - STARTS[k]
        fin = 1.0 if k == 0 else ramp(u, 0.0, 0.14)
        fade = min(fin, 1 - ramp(u, Lk - 0.14, Lk))
        if k == 0:
            text_a, rise = 1.0, 0.0
        else:
            text_a, rise = ramp(u, 0.05, 0.45), 14 * (1 - smooth(clamp((u - 0.05) / 0.45)))
    z = 1 + (0.006 if t < DROP else 0.012) * pk
    ctx.save()
    ctx.translate(W / 2, 1000)
    ctx.scale(z, z)
    ctx.translate(-W / 2, -1000)
    cnt = SCENES[k](ctx, u, pk)
    ctx.restore()
    M.phrase(ctx, PHRASES[k], CX, TY, alpha=text_a, rise=rise)
    if cnt:
        M.label(ctx, cnt, CX, TY + 58 * len(PHRASES[k]) + 52, alpha=text_a * 0.9, size=28)
    draw_text(ctx, "@ThePsychArena", 70, 300, 24, (1, 1, 1, 0.32), spacing=1.0, font=THIN)
    # brilho subtil
    g = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    gc = cairo.Context(g)
    gc.set_source_surface(surf)
    gc.paint()
    fx.add_glow_hq(surf, g, tight=2.0, wide=10.0, k_tight=0.30, k_wide=0.28, gain=1.0 + 0.5 * pk, seed=seed)
    if fade < 1:
        ctx.set_source_rgba(0, 0, 0, 1 - fade)
        ctx.paint()
    return surf


def frame_bytes(i):
    if i == N - 1:
        i = 0      # loop perfeito
    surf = render(i / FPS, seed=i % 4 if i else 0)
    surf.flush()
    return bytes(surf.get_data())


def sheet(path):
    times = [0.0] + [STARTS[k] + (STARTS[k + 1] - STARTS[k]) * 0.82 for k in range(6)] + [(N - 1) / FPS]
    names = ["primeiro"] + [f"lição {k + 1}" for k in range(6)] + ["último"]
    tw, th = 270, 480
    sh = cairo.ImageSurface(cairo.FORMAT_ARGB32, tw * 4, (th + 40) * 2)
    c = cairo.Context(sh)
    c.set_source_rgb(0.15, 0.15, 0.15)
    c.paint()
    for n, (t, nm) in enumerate(zip(times, names)):
        i = int(round(t * FPS))
        i = min(i, N - 1)
        surf = cairo.ImageSurface.create_for_data(bytearray(frame_bytes(i)), cairo.FORMAT_ARGB32, W, H)
        x, y = (n % 4) * tw, (n // 4) * (th + 40)
        c.save()
        c.translate(x, y + 40)
        c.scale(tw / W, th / H)
        c.set_source_surface(surf)
        c.paint()
        c.restore()
        draw_text(c, f"{nm}  {i / FPS:.2f}s", x + 8, y + 28, 20, (1, 1, 1, 1), font=THIN)
    sh.write_to_png(path)


def main():
    ensure_font()
    os.makedirs(OUT, exist_ok=True)
    sync()
    sheet(os.path.join(OUT, "lessons2_v1_frames.png"))
    if "--sheet" in sys.argv:
        return
    raw = os.path.join(OUT, "lessons2_v1.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
           "-c:a", "aac", "-b:a", "64k", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", raw]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for n, b in enumerate(pool.imap(frame_bytes, range(N), chunksize=8)):
            p.stdin.write(b)
            if n % 150 == 0:
                print(f"{n}/{N}", flush=True)
    p.stdin.close()
    p.wait()
    prev = os.path.join(OUT, "lessons2_v1_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-ss", f"{MUSIC_START:.2f}", "-i", MUSIC, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-af", f"afade=t=out:st={T - 0.6:.2f}:d=0.6",
                    "-shortest", prev], check=True)
    print(f"ok: {raw} ({T:.2f} s, {N} frames)")


if __name__ == "__main__":
    main()
