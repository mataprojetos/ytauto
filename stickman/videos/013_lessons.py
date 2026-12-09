"""#013 lessons: 6 mini-lições de vida, estilo MINIMALISTA (fundo preto, bonecos brancos, frase fina por cima).

    python3 stickman/videos/013_lessons.py            # render completo -> out/lessons_v1.mp4 + preview com música
    python3 stickman/videos/013_lessons.py --sheet    # só a folha de controlo

Loop perfeito: o último frame é o frame 0 (volta à cena 1). Música de referência: X-COOL a começar no 0
(drop 14,69 s = chegada ao topo na lição 3).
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
MUSIC = os.path.join(ROOT, "music", "x_cool.mp3")
DROP = 14.69
BEAT = 60 / 82.6
# cenas em meias-batidas a partir do drop (a lição 3 chega ao topo no drop)
S3 = DROP - 5 * BEAT
LEN = 7.5 * BEAT
STARTS = [0.0, S3 - LEN, S3, S3 + LEN, S3 + 2 * LEN, S3 + 3 * LEN, S3 + 4 * LEN]   # último = fim da cena 6
OUTRO = 0.45
T = STARTS[-1] + OUTRO
N = int(round(T * FPS))
CX = 500            # centro do texto (longe da coluna de botões)
TY = 400            # 1.ª linha da frase

PHRASES = [
    ["Be a doer, not a talker."],
    ["Comfort zone feels safe.", "Growth lives outside."],
    ["Big leaps fail.", "Small steps win."],
    ["Your circle decides", "your height."],
    ["Most quit right", "before the reward."],
    ["Distractions are everywhere.", "Focus is a choice."],
]

SYNC = None


def sync():
    global SYNC
    if SYNC is None:
        SYNC = BeatSync.from_audio(MUSIC, drop_at=DROP, duration=T + 1, music_drop=DROP)
    return SYNC


def pulse(t):
    env = ramp(t, 0.0, 0.4) * (1 - ramp(t, T - 0.8, T - 0.45))
    k = 0.45 if t < DROP else 1.0
    return sync().pulse(t) * k * env


# ---------------------------------------------------------------- cena 1: Talker vs Doer
def scene1(ctx, u, pk):
    G = 1330
    M.ground(ctx, G)
    # Talker
    st = lerp(1.0, 0.76, ramp(u, 1.2, 4.9))
    for k in range(14):
        b = -0.9 + 0.55 * k
        a = u - b
        if 0 <= a <= 1.7:
            pass
    tj = M.draw_fig(ctx, 220, G, M.talk(u * 9), f=1, s=st, bright=0.92)
    for k in range(14):
        b = -0.9 + 0.55 * k
        a = u - b
        if 0 <= a <= 1.7:
            hx, hy = tj["head"]
            sc = (0.45 + 0.55 * smooth(a / 0.25)) * st * (0.85 + 0.1 * (k % 3))
            al = (1 - ramp(a, 1.2, 1.7)) * 0.85
            wob = 10 * math.sin(k * 2.3 + a * 3)
            M.balloon(ctx, hx + 62 * st + wob, hy - 40 * st - 190 * a, sc * 0.8, al, f=1)
    M.label(ctx, "Talker", tj["head"][0] - 55, tj["head"][1] - 70 * st - 10, size=32)

    # Doer: constrói colunas de blocos e sobe
    BW, BH, X0 = 68, 52, 470
    n = 5
    times = [0.35 + i * 0.82 for i in range(n)]
    for i in range(n):
        g = ramp(u, times[i], times[i] + 0.3)
        if g <= 0:
            continue
        x = X0 + i * BW
        hcol = (i + 1) * BH * g
        for j in range(i + 1):
            y1 = G - (j + 1) * BH
            if G - hcol <= y1 + BH:
                top = max(y1, G - hcol)
                M.block(ctx, x, top, BW, y1 + BH - top)
    # posição do Doer
    pos = (420, G)
    p = M.pose()
    for i in range(n):
        t0 = times[i]
        a = pos
        b = (X0 + i * BW + BW / 2, G - (i + 1) * BH)
        if u < t0:
            break
        if u < t0 + 0.38:      # a construir: inclina-se e estende os braços
            k = math.sin(math.pi * clamp((u - t0) / 0.38))
            p = M.blend(M.pose(), M.pose(torso=30, ls=70, le=10, rs=60, re=15, lh=25, lk=30, rh=-5, rk=10), k)
            break
        x, y, k = M.hop(u, t0 + 0.38, 0.36, a, b, 46)
        pos = (x, y)
        if k < 1:
            p = M.blend(M.crouch(0.35), M.pose(ls=60, rs=-40, lh=40, lk=70, rh=10, rk=60), math.sin(math.pi * k))
            break
        pos = b
    up = ramp(u, times[-1] + 0.85, times[-1] + 1.15)
    if up > 0:
        p = M.arms_up(up)
        M.halo(ctx, pos[0], pos[1] - 150, 230, 0.10 * up + 0.04 * pk)
    dj = M.draw_fig(ctx, pos[0], pos[1], p, f=1, s=1.0, bright=1.0 + 0.05 * pk)
    if up > 0:
        for k, (dx, dy) in enumerate([(-90, -220), (95, -260), (60, -150)]):
            M.sparkle(ctx, pos[0] + dx, pos[1] + dy, 16 + 6 * math.sin(u * 7 + k), 0.8 * up)
    M.label(ctx, "Doer", dj["head"][0], dj["head"][1] - 80, size=32)


# ---------------------------------------------------------------- cena 2: zona de conforto
def scene2(ctx, u, pk):
    G = 1300
    small = (270, 125)
    big_r = 340 * smooth(clamp((u - 3.05) / 1.1))
    big = (640, big_r)
    M.light_pool(ctx, small[0], G, small[1], a=0.9 + 0.1 * pk, top=G - 520)
    if big_r > 1:
        M.light_pool(ctx, big[0], G, big_r, a=1.0 + 0.15 * pk, top=G - 760)

    def lit(x):
        a = clamp(1.1 - abs(x - small[0]) / small[1])
        b = clamp(1.1 - abs(x - big[0]) / max(1, big_r)) if big_r > 1 else 0
        return 0.32 + 0.68 * max(a, b)

    # A fica no círculo pequeno, braços cruzados
    ax = 235
    M.draw_fig(ctx, ax, G, M.pose(ls=55, le=120, rs=40, re=125, head=4 * math.sin(u * 2)), f=1, bright=lit(ax))
    # B sai para o escuro, hesita, avança
    bx = pchip([(0, 300), (0.5, 300), (2.0, 540), (2.25, 540), (2.6, 520), (3.0, 530), (3.5, 600), (5.5, 600)])(u)
    f = -1 if 2.3 < u < 2.85 else 1
    if 0.5 < u < 2.0 or 3.0 < u < 3.5:
        p = M.walk(u * 9.5)
    elif 2.0 <= u <= 3.0:
        p = M.pose(head=-10 if f == 1 else 8, ls=20, le=40, rs=-5, re=50, torso=-3)
    else:
        p = M.pose()
    up = ramp(u, 4.0, 4.4)
    if up > 0:
        p = M.arms_up(up)
    M.draw_fig(ctx, bx, G, p, f=f, bright=lit(bx) + 0.04 * pk, glow=up)


# ---------------------------------------------------------------- cena 3: saltos vs passos
def scene3(ctx, u, pk):
    G = 1330
    s = 0.85
    M.ground(ctx, G)
    # muro da esquerda
    wx, wtop = 330, G - 400
    M.block(ctx, wx, wtop, 72, 400, fill=0.09)
    for j in range(1, 8):
        ctx.set_source_rgba(1, 1, 1, 0.08)
        ctx.rectangle(wx + 6, wtop + j * 50, 60, 1.5)
        ctx.fill()
    # A: salta de uma vez e cai
    stand = (150, G)
    if u < 0.55:
        A = M.draw_fig(ctx, 150, G, M.crouch(0.55 * smooth(u / 0.55)), f=1, s=s)
    elif u < 1.15:
        x, y, k = M.hop(u, 0.55, 0.6, stand, (292, G - 250), 140)
        M.draw_fig(ctx, x, y, M.blend(M.pose(ls=150, rs=-150, lh=10, lk=40, rh=-20, rk=50),
                                      M.pose(ls=170, le=-5, rs=-165, re=5, lh=-10, lk=20, rh=-25, rk=30), k),
                   f=1, s=s)
    elif u < 1.85:
        k = (u - 1.15) / 0.7
        e = k * k
        x = lerp(285, 215, smooth(k))
        y = lerp(G - 250, G, e)
        p = M.blend(M.pose(ls=170, rs=-165, lh=-10, lk=20, rh=-25, rk=30), M.lying(), smooth(k))
        jit = 6 * math.sin(u * 80) * (1 - ramp(u, 1.15, 1.3))
        M.draw_fig(ctx, x + jit, y, p, f=1, s=s)
        if u < 1.35:
            M.halo(ctx, wx, G - 300, 70, 0.25 * (1 - ramp(u, 1.15, 1.35)))
    else:
        k = u - 1.85
        M.draw_fig(ctx, 215, G, M.lying(), f=1, s=s, bright=0.85)
        if k < 0.6:     # poeira
            for d in (-1, 1):
                M.halo(ctx, 215 + d * (40 + 90 * k), G - 10, 30 + 30 * k, 0.18 * (1 - k / 0.6))
        for q in range(3):   # estrelinhas de tontura
            ang = u * 5 + q * 2.1
            M.sparkle(ctx, 140 + math.cos(ang) * 28, G - 50 + math.sin(ang) * 8, 9, 0.55)
    # B: pequenos degraus até ao topo
    SW, SH, X0 = 35, 50, 500
    for j in range(7):
        M.block(ctx, X0 + j * SW, G - (j + 1) * SH, SW, (j + 1) * SH, fill=0.09)
    M.block(ctx, X0 + 7 * SW, wtop, 105, 400, fill=0.09)
    spots = [(470, G)] + [(X0 + j * SW + SW / 2, G - (j + 1) * SH) for j in range(7)] + [(X0 + 7 * SW + 50, wtop)]
    per = 0.44
    t_land = DROP - S3
    t_first = t_land - 7 * per - 0.3
    pos, p = spots[0], M.pose()
    for j in range(1, 9):
        t0 = t_first + (j - 1) * per
        if u < t0:
            break
        x, y, k = M.hop(u, t0, 0.3, spots[j - 1], spots[j], 26)
        pos = (x, y)
        if k < 1:
            p = M.blend(M.pose(), M.pose(ls=40, rs=-30, lh=40, lk=60, rh=-5, rk=40, torso=8), math.sin(math.pi * k))
            break
    up = ramp(u, t_land, t_land + 0.25)
    if up > 0:
        p = M.arms_up(up)
        M.halo(ctx, pos[0], pos[1] - 120, 260, 0.14 * up + 0.06 * pk)
        for k, (dx, dy) in enumerate([(-80, -200), (75, -235), (95, -120), (-60, -90)]):
            M.sparkle(ctx, pos[0] + dx, pos[1] + dy, 15 + 6 * math.sin(u * 8 + k), 0.85 * up)
    M.draw_fig(ctx, pos[0], pos[1], p, f=1, s=s, bright=1 + 0.06 * pk)


# ---------------------------------------------------------------- cena 4: o teu círculo
def scene4(ctx, u, pk):
    G = 1340
    s = 0.8
    M.ground(ctx, G)
    # esquerda: sobe uma corda, puxado pelas pernas
    rx = 260
    ctx.set_source_rgba(0.7, 0.7, 0.7, 0.55)
    ctx.set_line_width(3)
    ctx.move_to(rx + 14, 620)
    ctx.line_to(rx + 14, G)
    ctx.stroke()
    hgt = pchip([(0, 20), (1.3, 135), (1.75, 30), (2.9, 145), (3.35, 15), (5.5, 15)])(u)
    legs = (M.LEN["th"] + M.LEN["sh"]) * s
    hipy = G - legs - hgt
    cl = math.sin(u * 10)
    pa = M.pose(ls=165 + 8 * cl, le=-15, rs=-190 + 8 * cl, re=10, lh=25 + 12 * cl, lk=50, rh=5 - 12 * cl, rk=45)
    A = M.draw_fig(ctx, rx - 10, hipy, pa, f=1, s=s, anchor="hip", bright=0.95)
    for side, px, f in ((0, 165, 1), (1, 370, -1)):
        foot = A["lft"] if side == 0 else A["rft"]
        lean = -14 - 6 * math.sin(u * 6 + side)
        pp = M.pose(torso=lean, lh=18, lk=25, rh=-22, rk=10)
        M.draw_fig(ctx, px, G, pp, f=f, s=s, bright=0.6, reach={"l": foot, "r": (foot[0], foot[1] + 6)})
    # direita: levantado em ombros
    X1, X2, BX = 605, 735, 670
    ck = 1 - ramp(u, 0.0, 0.5) * (1 - ramp(u, 1.4, 2.4))     # 1 = de pé
    ck = 1 - ck   # 1 = agachados
    lift = ramp(u, 2.4, 3.3)
    base_pose = M.blend(M.pose(), M.pose(torso=22, lh=60, lk=105, rh=45, rk=90), ck)
    # ombros dos de baixo (para pousar o B)
    J1 = M.joints(base_pose, 1, s)
    low = max(max(v[1] for v in J1.values()), J1["head"][1] + M.LEN["head"] * s)
    sh_y = G - low - 5 * s + J1["sh"][1]
    hand_y = sh_y - (M.LEN["ua"] + M.LEN["fa"]) * s * 0.95
    top_y = lerp(sh_y, hand_y, lift)
    on = ramp(u, 0.75, 1.3)
    if u < 0.75:
        by, bp = G, M.pose()
    elif u < 1.3:
        x, by, k = M.hop(u, 0.75, 0.55, (BX, G), (BX, sh_y), 70)
        bp = M.blend(M.crouch(0.4), M.pose(lh=22, rh=-22), k)
    else:
        by, bp = top_y, M.pose(lh=20, lk=4, rh=-20, rk=4)
    upk = ramp(u, 3.3, 3.7)
    if upk > 0:
        bp = M.arms_up(upk, bp)
        M.halo(ctx, BX, by - 160, 260, 0.13 * upk + 0.05 * pk)
        for k, (dx, dy) in enumerate([(-90, -230), (85, -260), (100, -130)]):
            M.sparkle(ctx, BX + dx, by + dy, 15 + 6 * math.sin(u * 8 + k), 0.85 * upk)
    BJ = M.joints(bp, 1, s)
    blow = max(BJ["lft"][1], BJ["rft"][1])
    feet = [(BX + BJ["lft"][0], by - blow + BJ["lft"][1] - 4), (BX + BJ["rft"][0], by - blow + BJ["rft"][1] - 4)]
    for px, f, ft in ((X1, 1, feet[1]), (X2, -1, feet[0])):
        reach = None
        if u >= 1.3 and lift > 0:
            reach = {"l": (lerp(px + 25 * f, ft[0], lift), lerp(sh_y + 20, ft[1] + 6, lift)),
                     "r": (lerp(px + 15 * f, ft[0] - 6 * f, lift), lerp(sh_y + 25, ft[1] + 8, lift))}
        M.draw_fig(ctx, px, G, base_pose, f=f, s=s, bright=0.75, reach=reach)
    M.draw_fig(ctx, BX, by, bp, f=1, s=s, bright=1 + 0.06 * pk, glow=upk)


# ---------------------------------------------------------------- cena 5: quase no diamante
_SPECK = None


def diamond(ctx, x, y, r, a, glow=0.0):
    if glow > 0:
        M.halo(ctx, x, y, 90 + 140 * glow, 0.35 * glow, (0.75, 0.95, 1.0))
        for k in range(8):
            ang = k * math.pi / 4 + glow * 0.4
            ctx.set_source_rgba(0.8, 0.97, 1, 0.35 * glow)
            ctx.set_line_width(3)
            ctx.move_to(x + math.cos(ang) * r * 1.4, y + math.sin(ang) * r * 1.4)
            ctx.line_to(x + math.cos(ang) * r * (1.6 + 1.6 * glow), y + math.sin(ang) * r * (1.6 + 1.6 * glow))
            ctx.stroke()
    pts = [(x - r, y - r * 0.25), (x - r * 0.55, y - r * 0.75), (x + r * 0.55, y - r * 0.75), (x + r, y - r * 0.25),
           (x, y + r)]
    ctx.move_to(*pts[0])
    for pt in pts[1:]:
        ctx.line_to(*pt)
    ctx.close_path()
    ctx.set_source_rgba(0.55, 0.85, 0.95, 0.35 * a + 0.4 * glow)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.85, 0.98, 1.0, a)
    ctx.set_line_width(3)
    ctx.stroke()
    ctx.move_to(x - r, y - r * 0.25)
    ctx.line_to(x + r, y - r * 0.25)
    ctx.move_to(x - r * 0.55, y - r * 0.75)
    ctx.line_to(x - r * 0.2, y - r * 0.25)
    ctx.line_to(x, y + r)
    ctx.line_to(x + r * 0.2, y - r * 0.25)
    ctx.line_to(x + r * 0.55, y - r * 0.75)
    ctx.set_line_width(1.5)
    ctx.stroke()


def pick(ctx, hx, hy, ang, a=1.0):
    """Picareta segura em (hx, hy); ang = direção do cabo (rad)."""
    ex, ey = hx + math.cos(ang) * 70, hy + math.sin(ang) * 70
    ctx.set_source_rgba(0.75, 0.75, 0.75, a)
    ctx.set_line_width(5)
    ctx.move_to(hx - math.cos(ang) * 10, hy - math.sin(ang) * 10)
    ctx.line_to(ex, ey)
    ctx.stroke()
    px, py = -math.sin(ang), math.cos(ang)
    ctx.set_line_width(6)
    ctx.move_to(ex - px * 30 - math.cos(ang) * 8, ey - py * 30 - math.sin(ang) * 8)
    ctx.curve_to(ex - px * 10, ey - py * 10, ex + px * 10, ey + py * 10, ex + px * 30 - math.cos(ang) * 8,
                 ey + py * 30 - math.sin(ang) * 8)
    ctx.stroke()


def scene5(ctx, u, pk):
    global _SPECK
    SY, BOT = 760, 1500
    s = 0.72
    # terra
    g = cairo.LinearGradient(0, SY, 0, BOT)
    g.add_color_stop_rgba(0, 0.11, 0.11, 0.11, 1)
    g.add_color_stop_rgba(1, 0.05, 0.05, 0.05, 1)
    ctx.set_source(g)
    ctx.rectangle(60, SY, 820, BOT - SY)
    ctx.fill()
    if _SPECK is None:
        rng = np.random.default_rng(5)
        _SPECK = list(zip(rng.uniform(70, 870, 260), rng.uniform(SY + 10, BOT - 10, 260), rng.uniform(1, 3, 260)))
    ctx.set_source_rgba(1, 1, 1, 0.07)
    for x, y, r in _SPECK:
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()
    M.ground(ctx, SY, a=0.4)
    DY = 1345
    tunnels = []
    for cx, stop in ((290, 2.3), (650, 3.45)):
        tgt = 1302 if cx == 290 else 1318
        d = pchip([(0, 880), (stop, tgt)])(min(u, stop))
        tunnels.append((cx, d))
        ctx.set_source_rgb(0, 0, 0)
        ctx.rectangle(cx - 58, SY - 1, 116, d - SY + 1)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.18)
        ctx.set_line_width(2)
        ctx.move_to(cx - 58, SY)
        ctx.line_to(cx - 58, d)
        ctx.line_to(cx + 58, d)
        ctx.line_to(cx + 58, SY)
        ctx.stroke()
    shine = ramp(u, 3.45, 3.8)
    diamond(ctx, 290, DY, 34, 0.5 + 0.12 * math.sin(u * 5))
    diamond(ctx, 650, DY, 34, 0.75 + 0.25 * shine, glow=shine * (1 + 0.15 * pk))
    # escavadores
    for idx, (cx, d) in enumerate(tunnels):
        quit_ = idx == 0
        sw = (u * 2 / BEAT) % 1.0     # 2 golpes por batida
        swing = math.sin(math.pi * sw) ** 2
        if quit_ and u > 2.3:
            k = u - 2.3
            if k < 0.35:      # pousa a picareta
                p, f, y, x = M.pose(torso=20, ls=40, rs=20), 1, d, cx
            elif k < 1.4:     # sobe pelo túnel
                c = math.sin(k * 14)
                p = M.pose(ls=165 + 10 * c, le=-10, rs=-190 - 10 * c, re=10, lh=30 + 15 * c, lk=60, rh=10 - 15 * c,
                           rk=60)
                f, x = -1, cx
                y = lerp(d, SY, smooth((k - 0.35) / 1.05))
            else:             # vai-se embora
                kk = (k - 1.4) / 1.0
                p, f, x, y = M.walk(u * 10), -1, lerp(cx, 70, kk), SY
            al = 1 - ramp(k, 2.0, 2.4)
            pick(ctx, cx + 20, d - 6, -0.15, 0.6)
            if al > 0:
                M.draw_fig(ctx, x, y, p, f=f, s=s, bright=0.85, alpha=al)
            continue
        if not quit_ and u > 3.45:
            up = ramp(u, 3.45, 3.8)
            J = M.draw_fig(ctx, cx - 20, d, M.arms_up(up, M.pose(torso=10)), f=1, s=s, bright=1 + 0.06 * pk,
                           glow=up)
            pick(ctx, cx + 30, d - 6, -0.2, 0.6)
            continue
        ang = lerp(-2.4, 0.9, 1 - swing)
        p = M.pose(torso=lerp(5, 35, 1 - swing), ls=lerp(170, 60, 1 - swing), le=10, rs=lerp(-170, 50, 1 - swing),
                   re=15, lh=20, lk=25, rh=-10, rk=10)
        J = M.draw_fig(ctx, cx - 20, d, p, f=1, s=s, bright=0.95)
        pick(ctx, J["lha"][0], J["lha"][1], ang)
        if swing < 0.08:
            M.halo(ctx, cx + 20, d - 5, 28, 0.25)


# ---------------------------------------------------------------- cena 6: lanterna e foco
ICONS = [("phone", 180, 640), ("bell", 420, 600), ("tv", 760, 640), ("burger", 300, 880), ("game", 790, 960),
         ("chat", 520, 1050), ("heart", 170, 1120), ("play", 790, 1230)]
FLAG = (600, 830)


def icon(ctx, kind, x, y, a, sz=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(sz, sz)
    ctx.set_line_width(4)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(0.92, 0.92, 0.92, a)
    if kind == "phone":
        M.rrect(ctx, -26, -46, 52, 92, 10)
        ctx.stroke()
        ctx.arc(0, 36, 4, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(1, 0.3, 0.3, a)
        ctx.arc(24, -44, 11, 0, 2 * math.pi)
        ctx.fill()
    elif kind == "bell":
        ctx.move_to(-30, 22)
        ctx.curve_to(-22, 10, -26, -30, 0, -32)
        ctx.curve_to(26, -30, 22, 10, 30, 22)
        ctx.close_path()
        ctx.stroke()
        ctx.arc(0, 30, 7, 0, math.pi)
        ctx.stroke()
        ctx.set_source_rgba(1, 0.3, 0.3, a)
        ctx.arc(24, -28, 10, 0, 2 * math.pi)
        ctx.fill()
    elif kind == "tv":
        M.rrect(ctx, -48, -32, 96, 64, 8)
        ctx.stroke()
        ctx.move_to(-18, -52)
        ctx.line_to(0, -34)
        ctx.line_to(18, -52)
        ctx.move_to(-24, 44)
        ctx.line_to(24, 44)
        ctx.stroke()
    elif kind == "burger":
        ctx.arc(0, -4, 40, math.pi, 2 * math.pi)
        ctx.close_path()
        ctx.stroke()
        ctx.move_to(-42, 8)
        for i in range(8):
            ctx.line_to(-42 + (i + 0.5) * 10.5, 14 if i % 2 == 0 else 4)
        ctx.stroke()
        M.rrect(ctx, -40, 20, 80, 16, 7)
        ctx.stroke()
    elif kind == "game":
        M.rrect(ctx, -46, -24, 92, 48, 22)
        ctx.stroke()
        ctx.move_to(-28, 0)
        ctx.line_to(-12, 0)
        ctx.move_to(-20, -8)
        ctx.line_to(-20, 8)
        ctx.stroke()
        ctx.arc(18, -4, 4, 0, 2 * math.pi)
        ctx.fill()
        ctx.arc(28, 6, 4, 0, 2 * math.pi)
        ctx.fill()
    elif kind == "chat":
        M.rrect(ctx, -44, -30, 88, 56, 16)
        ctx.stroke()
        ctx.move_to(-20, 26)
        ctx.line_to(-30, 42)
        ctx.line_to(-6, 26)
        ctx.stroke()
        for i in (-1, 0, 1):
            ctx.arc(i * 18, -2, 4.5, 0, 2 * math.pi)
            ctx.fill()
    elif kind == "heart":
        ctx.move_to(0, 32)
        ctx.curve_to(-50, 0, -30, -40, 0, -16)
        ctx.curve_to(30, -40, 50, 0, 0, 32)
        ctx.close_path()
        ctx.stroke()
    elif kind == "play":
        M.rrect(ctx, -44, -30, 88, 60, 14)
        ctx.stroke()
        ctx.move_to(-10, -14)
        ctx.line_to(16, 0)
        ctx.line_to(-10, 14)
        ctx.close_path()
        ctx.fill()
    ctx.restore()


def flag(ctx, x, y, a, lit):
    if lit > 0:
        M.halo(ctx, x + 30, y - 60, 200 * (0.6 + 0.4 * lit), 0.35 * lit, (1.0, 0.85, 0.45))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(0.9, 0.9, 0.9, a)
    ctx.set_line_width(5)
    ctx.move_to(x, y + 40)
    ctx.line_to(x, y - 110)
    ctx.stroke()
    wv = math.sin(lit * 6) * 4
    ctx.move_to(x, y - 110)
    ctx.curve_to(x + 30, y - 120 + wv, x + 50, y - 95 - wv, x + 80, y - 100)
    ctx.line_to(x + 80, y - 50)
    ctx.curve_to(x + 50, y - 45 - wv, x + 30, y - 70 + wv, x, y - 60)
    ctx.close_path()
    col = (lerp(0.9, 1.0, lit), lerp(0.9, 0.82, lit), lerp(0.9, 0.35, lit))
    ctx.set_source_rgba(*col, a * (0.25 + 0.75 * lit))
    ctx.fill_preserve()
    ctx.set_source_rgba(*col, a)
    ctx.set_line_width(3.5)
    ctx.stroke()
    ctx.set_source_rgba(0.9, 0.9, 0.9, a * 0.6)
    ctx.save()
    ctx.translate(x, y + 42)
    ctx.scale(1, 0.25)
    ctx.arc(0, 0, 40, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_line_width(2)
    ctx.stroke()


def scene6(ctx, u, pk):
    G = 1440
    s = 0.85
    M.ground(ctx, G, a=0.15)
    fx_, fy_ = 215, G
    # ângulo da lanterna ao longo do tempo: varre os ícones e fixa-se na bandeira
    J0 = M.joints(M.pose(ls=110, le=0), 1, s)
    lowp = max(max(v[1] for v in J0.values()), J0["head"][1] + M.LEN["head"] * s)
    shx, shy = fx_ + J0["sh"][0], G - lowp - 5 * s + J0["sh"][1]

    def ang_to(px, py):
        return math.atan2(py - shy, px - shx)

    order = [ICONS[6], ICONS[3], ICONS[0], ICONS[1], ICONS[2], ICONS[4], ICONS[7], ICONS[5]]
    keys = [(0.0, ang_to(*order[0][1:]))]
    for i, ic in enumerate(order[1:]):
        keys.append((0.35 * (i + 1), ang_to(*ic[1:])))
    keys.append((keys[-1][0] + 0.45, ang_to(FLAG[0] + 30, FLAG[1] - 70)))
    t_fix = keys[-1][0]
    th = pchip(keys)(u)
    lit = ramp(u, t_fix, t_fix + 0.4)
    # feixe
    L = 1250
    half = math.radians(9)
    ctx.save()
    g = cairo.RadialGradient(shx, shy, 30, shx, shy, L)
    g.add_color_stop_rgba(0, 1, 0.97, 0.9, 0.30)
    g.add_color_stop_rgba(1, 1, 0.97, 0.9, 0.0)
    ctx.set_source(g)
    hx, hy = shx + math.cos(th) * 95 * s, shy + math.sin(th) * 95 * s
    ctx.move_to(hx, hy)
    ctx.line_to(hx + math.cos(th - half) * L, hy + math.sin(th - half) * L)
    ctx.line_to(hx + math.cos(th + half) * L, hy + math.sin(th + half) * L)
    ctx.close_path()
    ctx.fill()
    ctx.restore()
    # ícones a flutuar
    fade_others = ramp(u, t_fix + 0.2, t_fix + 1.0)
    for i, (kind, x, y) in enumerate(ICONS):
        x += 12 * math.sin(u * 1.3 + i * 1.7)
        y += 16 * math.sin(u * 1.7 + i * 2.3)
        d = math.atan2(y - hy, x - hx) - th
        d = (d + math.pi) % (2 * math.pi) - math.pi
        inb = math.exp(-(d / math.radians(8)) ** 2)
        a = (0.32 + 0.66 * inb) * (1 - 0.75 * fade_others)
        icon(ctx, kind, x, y, a, sz=1.0 + 0.08 * inb)
    d = math.atan2(FLAG[1] - 70 - hy, FLAG[0] + 30 - hx) - th
    inb = math.exp(-(d / math.radians(8)) ** 2)
    flag(ctx, FLAG[0], FLAG[1], 0.25 + 0.75 * max(inb, lit), lit * (1 + 0.15 * pk))
    if lit > 0:
        for k, (dx, dy) in enumerate([(-50, -170), (130, -150), (110, -20)]):
            M.sparkle(ctx, FLAG[0] + dx, FLAG[1] + dy, 14 + 5 * math.sin(u * 8 + k), 0.8 * lit)
    # boneco com a lanterna (braço a apontar)
    tgt = (shx + math.cos(th) * 92 * s, shy + math.sin(th) * 92 * s)
    J = M.draw_fig(ctx, fx_, G, M.pose(rs=-10), f=1, s=s, bright=0.9, reach={"l": tgt})
    ctx.set_source_rgba(0.85, 0.85, 0.85, 1)
    ctx.set_line_width(14)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*J["lha"])
    ctx.line_to(J["lha"][0] + math.cos(th) * 26, J["lha"][1] + math.sin(th) * 26)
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
    SCENES[k](ctx, u, pk)
    ctx.restore()
    M.phrase(ctx, PHRASES[k], CX, TY, alpha=text_a, rise=rise)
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
    sheet(os.path.join(OUT, "lessons_v1_frames.png"))
    if "--sheet" in sys.argv:
        return
    raw = os.path.join(OUT, "lessons_v1.mp4")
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
    prev = os.path.join(OUT, "lessons_v1_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-i", MUSIC, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-af", f"afade=t=out:st={T - 0.6:.2f}:d=0.6",
                    "-shortest", prev], check=True)
    print(f"ok: {raw} ({T:.2f} s, {N} frames)")


if __name__ == "__main__":
    main()
