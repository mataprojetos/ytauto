"""#014 lessons2 v2: sequela do #013 — 6 mini-lições com trocadilhos e metáforas visuais, estilo MINIMALISTA
(fundo preto, bonecos brancos, frase fina por cima, letras gigantes como blocos físicos, pulsação ligeira, loop perfeito).

    python3 stickman/videos/014_lessons2.py            # render completo -> out/lessons2_v2.mp4 + preview com música
    python3 stickman/videos/014_lessons2.py --sheet    # só a folha de controlo

Ordem (aprovada pelo dono): icebergue · IMPOSSIBLE -> I'M POSSIBLE · escada na parede certa · NOWHERE -> NOW HERE
(rebenta no drop 17,00 s) · ampulheta · CAN'T -> CAN. Loop: volta à ponta do icebergue (último frame = frame 0).
Música de referência: Stakillaz a começar aos 3,97 s.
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
from lib.core import FONT, FPS, H, THIN, W, clamp, draw_text, ensure_font, lerp, pchip, ramp, smooth  # noqa: E402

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
CX = W / 2          # texto centrado no ecrã (regra do dono)
# cada cena foi desenhada à volta de x≈470: desloca-se para o centro do ecrã (W/2 = 540)
DX = [73, 55, 70, 69, 70, 80]
TY = 400

PHRASES = [
    ["They see the success.", "Not the road to get there."],
    ["It's all in how you read it."],
    ["Climb the right wall."],
    ["Stop waiting for somewhere."],
    ["Time won't wait for you."],
    ["Remove one letter.", "Change everything."],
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


# ---------------------------------------------------------------- palavras físicas (letras como blocos)
def _font(ctx, size):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)


def layout(ctx, text, size, cx, spacing=6):
    """Posições x de cada letra de uma palavra centrada em cx. Devolve [(ch, x, adv)], largura."""
    _font(ctx, size)
    advs = [ctx.text_extents(ch).x_advance for ch in text]
    w = sum(advs) + spacing * (len(text) - 1)
    out, x = [], cx - w / 2
    for ch, a in zip(text, advs):
        out.append((ch, x, a))
        x += a + spacing
    return out, w


def fit(ctx, text, width, spacing=6):
    _, w = layout(ctx, text, 100, 0, spacing)
    return 100 * width / w


def cap_h(ctx, size):
    _font(ctx, size)
    return -ctx.text_extents("M").y_bearing


def glyph(ctx, ch, x, base, size, lit=0.0, alpha=1.0, rot=0.0, piv=None, sy=1.0, fill=0.10):
    """Letra como bloco: enchimento escuro + contorno branco; lit acende-a a dourado.
    rot (rad) à volta de piv (absoluto; por omissão o centro da base); sy estica na vertical a partir da base."""
    _font(ctx, size)
    adv = ctx.text_extents(ch).x_advance
    px, py = piv if piv else (x + adv / 2, base)
    ctx.save()
    ctx.translate(px, py)
    ctx.rotate(rot)
    ctx.translate(-px, -py)
    ctx.translate(x, base)
    ctx.scale(1, sy)
    ctx.move_to(0, 0)
    ctx.text_path(ch)
    ctx.restore()
    f = (lerp(fill, WARM[0], lit), lerp(fill, WARM[1] * 0.95, lit), lerp(fill, WARM[2] * 0.8, lit))
    ctx.set_source_rgba(*f, alpha * (1 - 0.1 * lit))
    ctx.fill_preserve()
    ctx.set_source_rgba(lerp(0.92, 1.0, lit), lerp(0.92, 0.95, lit), lerp(0.92, 0.75, lit), alpha)
    ctx.set_line_width(3.5)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def word_glow(ctx, x0, x1, base, ch_, a):
    if a > 0:
        M.halo(ctx, (x0 + x1) / 2, base - ch_ / 2, (x1 - x0) * 0.75, 0.22 * a, WARM)


def climb_pose(ph):
    c = math.sin(ph)
    return M.pose(ls=165 + 10 * c, le=-12, rs=-190 - 10 * c, re=10, lh=30 + 16 * c, lk=65, rh=10 - 16 * c, rk=65)


# ---------------------------------------------------------------- cena 1: o icebergue
SURF = 1100
DCAM = 1050
TIP = [(370, SURF), (440, 960), (480, 900), (515, 935), (560, 1010), (610, SURF)]
BERG = [(610, SURF), (760, 1280), (860, 1650), (850, 2150), (760, 2600), (560, 2860), (330, 2800), (150, 2450),
        (75, 1900), (130, 1450), (250, 1230), (370, SURF)]
_BUB = None


def trophy(ctx, x, y, a=1.0, glow=0.0):
    """Taça com a base em (x, y)."""
    if glow > 0:
        M.halo(ctx, x, y - 50, 120, 0.35 * glow, WARM)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(x - 34, y - 92)
    ctx.line_to(x + 34, y - 92)
    ctx.curve_to(x + 32, y - 50, x + 16, y - 38, x + 5, y - 34)
    ctx.line_to(x + 5, y - 14)
    ctx.line_to(x + 20, y - 6)
    ctx.line_to(x + 20, y)
    ctx.line_to(x - 20, y)
    ctx.line_to(x - 20, y - 6)
    ctx.line_to(x - 5, y - 14)
    ctx.line_to(x - 5, y - 34)
    ctx.curve_to(x - 16, y - 38, x - 32, y - 50, x - 34, y - 92)
    ctx.close_path()
    ctx.set_source_rgba(*WARM, 0.85 * a)
    ctx.fill_preserve()
    ctx.set_source_rgba(1, 0.95, 0.8, a)
    ctx.set_line_width(3)
    ctx.stroke()
    for sgn in (-1, 1):
        ctx.arc(x + sgn * 40, y - 72, 13, 0, 2 * math.pi)
        ctx.stroke()


def ledge(ctx, x0, x1, y):
    ctx.set_source_rgba(0.75, 0.9, 1.0, 0.35)
    ctx.set_line_width(3)
    ctx.move_to(x0, y)
    ctx.line_to(x1, y)
    ctx.stroke()


def _fail_cycle(u, per=1.7):
    ph = (u % per) / per
    if ph < 0.35:
        return M.walk(u * 9, amp=22)
    if ph < 0.47:
        return M.blend(M.trip(), M.fall_fwd(), smooth((ph - 0.35) / 0.12))
    if ph < 0.7:
        return M.fall_fwd()
    if ph < 0.85:
        return M.blend(M.fall_fwd(), M.crouch(0.9), smooth((ph - 0.7) / 0.15))
    return M.blend(M.crouch(0.9), M.pose(), smooth((ph - 0.85) / 0.15))


def scene1(ctx, u, pk):
    global _BUB
    cam = pchip([(0, 0), (0.85, 0), (3.0, DCAM), (5.4, DCAM + 30)])(u)
    ctx.save()
    ctx.translate(0, -cam)
    # água
    g = cairo.LinearGradient(0, SURF, 0, SURF + 1900)
    g.add_color_stop_rgba(0, 0.03, 0.08, 0.14, 1)
    g.add_color_stop_rgba(1, 0.0, 0.015, 0.04, 1)
    ctx.set_source(g)
    ctx.rectangle(-300, SURF, W + 600, 2200)
    ctx.fill()
    # icebergue submerso
    ctx.move_to(*BERG[0])
    for pt in BERG[1:]:
        ctx.line_to(*pt)
    ctx.close_path()
    g = cairo.LinearGradient(0, SURF, 0, 2860)
    g.add_color_stop_rgba(0, 0.13, 0.18, 0.23, 1)
    g.add_color_stop_rgba(1, 0.06, 0.09, 0.13, 1)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.7, 0.88, 1.0, 0.45)
    ctx.set_line_width(3)
    ctx.stroke()
    # ponta
    ctx.move_to(*TIP[0])
    for pt in TIP[1:]:
        ctx.line_to(*pt)
    ctx.close_path()
    ctx.set_source_rgb(0.16, 0.21, 0.26)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.85, 0.95, 1.0, 0.9)
    ctx.stroke()
    # superfície a ondular
    ctx.set_source_rgba(0.8, 0.92, 1.0, 0.55)
    ctx.set_line_width(2.5)
    for i in range(-300, 1381, 12):
        y = SURF + 4 * math.sin(i * 0.03 + u * 3)
        (ctx.move_to if i == -300 else ctx.line_to)(i, y)
    ctx.stroke()
    # bolhas
    if _BUB is None:
        rng = np.random.default_rng(3)
        _BUB = list(zip(rng.uniform(120, 820, 40), rng.uniform(0, 1, 40), rng.uniform(2, 6, 40)))
    for x, ph, r in _BUB:
        y = 2700 - ((u * 0.12 + ph) % 1) * 1550
        ctx.set_source_rgba(0.8, 0.95, 1, 0.25)
        ctx.set_line_width(1.5)
        ctx.arc(x + 6 * math.sin(y * 0.02), y, r, 0, 2 * math.pi)
        ctx.stroke()
    # o vencedor na ponta, de troféu no ar
    s = 0.62
    tx, ty = 480, 900
    p = M.arms_up(1.0)
    J0 = M.joints(p, 1, s)
    low = max(max(v[1] for v in J0.values()), J0["head"][1] + M.LEN["head"] * s)
    hy = ty - low - 5 * s
    top = hy + min(J0["lha"][1], J0["rha"][1]) - 6 + 3 * math.sin(u * 4)
    M.halo(ctx, tx, ty - 160, 220, 0.10 + 0.04 * pk, WARM)
    trophy(ctx, tx, top, glow=0.6 + 0.3 * pk)
    M.draw_fig(ctx, tx, ty, p, f=1, s=s, bright=1 + 0.05 * pk, reach={"l": (tx - 14, top - 4), "r": (tx + 14, top - 4)})
    for k, (dx, dy) in enumerate([(-75, -250), (70, -280), (90, -170)]):
        M.sparkle(ctx, tx + dx, ty + dy, 13 + 5 * math.sin(u * 7 + k), 0.75)
    # por baixo: o percurso
    sb = 0.55
    A = 0.9
    # FAILURES: cai e levanta-se
    ledge(ctx, 170, 470, 1780)
    M.draw_fig(ctx, 300, 1780, _fail_cycle(u), f=1, s=sb, bright=A)
    M.label(ctx, "FAILURES", 320, 1600, size=26)
    # LATE NIGHTS: à secretária com candeeiro
    ledge(ctx, 470, 800, 1990)
    ctx.set_source_rgba(0.85, 0.85, 0.85, 0.8)
    ctx.set_line_width(4)
    ctx.move_to(640, 1915)
    ctx.line_to(770, 1915)
    ctx.move_to(755, 1915)
    ctx.line_to(755, 1990)
    ctx.move_to(560, 1950)   # cadeira
    ctx.line_to(600, 1950)
    ctx.line_to(600, 1990)
    ctx.stroke()
    ctx.move_to(735, 1915)
    ctx.line_to(720, 1860)
    ctx.line_to(700, 1850)
    ctx.stroke()
    M.halo(ctx, 690, 1880, 110, 0.35 + 0.08 * math.sin(u * 5), WARM)
    write = math.sin(u * 14) * 6
    M.draw_fig(ctx, 585, 1948, M.pose(torso=14, head=18, lh=88, lk=88, rh=82, rk=86), f=1, s=sb, anchor="hip",
               bright=A, reach={"l": (668 + write, 1908), "r": (690, 1910)})
    M.label(ctx, "LATE NIGHTS", 650, 1800, size=26)
    # DOUBT: cabeça baixa e pontos de interrogação
    ledge(ctx, 150, 420, 2230)
    DJ = M.draw_fig(ctx, 280, 2230, M.pose(torso=6, head=30, ls=-5, le=8, rs=5, re=8), f=1, s=sb, bright=0.8)
    for k in range(3):
        a = (u * 0.6 + k / 3) % 1
        draw_text(ctx, "?", 250 + k * 34 + 8 * math.sin(u * 3 + k), DJ["head"][1] - 30 - 60 * a, 30,
                  (0.9, 0.9, 0.9, 0.8 * math.sin(math.pi * a)), font=THIN, align="center")
    M.label(ctx, "DOUBT", 290, 1995, size=26)
    # PRACTICE: agachamentos com barra, sem parar
    ledge(ctx, 470, 760, 2440)
    sq = math.sin(u * 2 * math.pi / (2 * BEAT)) ** 2
    pp = M.blend(M.pose(ls=-60, le=-80, rs=-70, re=-80), M.crouch(0.75), sq)
    pp.update(ls=-60, le=-80, rs=-70, re=-80)
    PJ = M.draw_fig(ctx, 610, 2440, pp, f=1, s=sb, bright=A)
    bx, by = PJ["sh"]
    ctx.set_source_rgba(0.9, 0.9, 0.9, 0.9)
    ctx.set_line_width(5)
    ctx.move_to(bx - 70, by)
    ctx.line_to(bx + 70, by)
    ctx.stroke()
    for d in (-1, 1):
        M.rrect(ctx, bx + d * 70 - 8, by - 26, 16, 52, 4)
        ctx.fill()
    M.label(ctx, "PRACTICE", 615, 2265, size=26)
    ctx.restore()
    # antes de a câmara descer, o fundo do mar fica escuro (a revelação é a descida)
    hide = 0.92 * (1 - ramp(u, 0.85, 2.3))
    if hide > 0:
        g = cairo.LinearGradient(0, SURF - cam, 0, SURF - cam + 260)
        g.add_color_stop_rgba(0, 0, 0, 0, hide * 0.4)
        g.add_color_stop_rgba(1, 0, 0, 0, hide)
        ctx.set_source(g)
        ctx.rectangle(-300, SURF - cam + 6, W + 600, H)
        ctx.fill()


# ---------------------------------------------------------------- cena 2: IMPOSSIBLE -> I'M POSSIBLE
def scene2(ctx, u, pk):
    G = 1400
    M.ground(ctx, G)
    size = fit(ctx, "IMPOSSIBLE", 680)
    L, w = layout(ctx, "IMPOSSIBLE", size, 510)
    SY = 2.0
    ch_ = cap_h(ctx, size) * SY
    split = smooth(ramp(u, 2.3, 2.75))
    lit = ramp(u, 2.8, 3.05)
    gap = 26 * split
    push = 1.5 * math.sin(u * 30) * (1 - ramp(u, 1.5, 1.7)) if u < 1.7 else 0
    xs = []
    for i, (ch, x, a) in enumerate(L):
        dx = -gap if i < 2 else gap
        xs.append((ch, x + dx + push, a))
    word_glow(ctx, xs[0][1], xs[-1][1] + xs[-1][2], G, ch_, lit * (1 + 0.2 * pk))
    for ch, x, a in xs:
        glyph(ctx, ch, x, G, size, lit=lit, sy=SY)
    # apóstrofo: aparece a brilhar, desce e encaixa
    ax = (xs[1][1] + xs[1][2] + xs[2][1]) / 2
    if u > 1.8:
        k = smooth(ramp(u, 2.25, 2.75))
        ay = lerp(G - ch_ - 140, G, k) + (6 * math.sin(u * 6) if k == 0 else 0)
        al = ramp(u, 1.8, 2.1)
        M.halo(ctx, ax, ay - ch_ + 20, 60, 0.4 * al * (1 - lit * 0.5), WARM)
        _font(ctx, size)
        aw = ctx.text_extents("'").x_advance
        glyph(ctx, "'", ax - aw / 2, ay, size, lit=max(lit, 0.6 * al), alpha=al, sy=SY)
    if 2.75 < u < 2.95:
        M.halo(ctx, ax, G - ch_ * 0.8, 160, 0.5 * (1 - (u - 2.75) / 0.2), WARM)
    # o boneco: empurra, olha para cima, salta para cima do "I'M"
    s = 0.72
    fx0 = xs[0][1] - 58
    if u < 1.7:
        p = M.pose(torso=32, head=-8, ls=75, le=20, rs=60, re=25, lh=40, lk=35, rh=-25, rk=10)
        x, y = fx0, G
    elif u < 3.2:
        p = M.pose(head=-30 if u < 2.8 else -5, ls=10 if u < 2.3 else 30, rs=-10)
        x, y = fx0 - 10 * ramp(u, 1.7, 2.0), G
    else:
        top = (xs[0][1] + xs[1][1] + xs[1][2]) / 2
        x, y, k = M.hop(u, 3.2, 0.45, (fx0 - 10, G), (top, G - ch_), 90)
        p = M.blend(M.crouch(0.4), M.pose(lh=20, rh=-20, ls=60, rs=-50), math.sin(math.pi * k)) if k < 1 else M.pose()
    up = ramp(u, 3.7, 4.0)
    if up > 0:
        p = M.arms_up(up)
        for k, (dx, dy) in enumerate([(-80, -210), (80, -240), (95, -120)]):
            M.sparkle(ctx, x + dx, y + dy, 14 + 5 * math.sin(u * 8 + k), 0.8 * up)
    M.draw_fig(ctx, x, y, p, f=1, s=s, bright=1 + 0.06 * pk, glow=up)


# ---------------------------------------------------------------- cena 3: a escada na parede certa
WR = (60, 330, 480)       # parede certa: x0, x1, altura
WW = (560, 650, 480)      # parede errada
WX = (650, 880, 760)      # a outra parede, atrás da errada


def ladder(ctx, bx, by, tx, ty, a=1.0):
    dx, dy = tx - bx, ty - by
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    px, py = -uy * 18, ux * 18
    ctx.set_source_rgba(0.85, 0.85, 0.85, a)
    ctx.set_line_width(5)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sg in (-1, 1):
        ctx.move_to(bx + px * sg, by + py * sg)
        ctx.line_to(tx + px * sg, ty + py * sg)
    ctx.stroke()
    ctx.set_line_width(3.5)
    n = int(L // 40)
    for i in range(1, n + 1):
        cx, cy = bx + ux * i * 40, by + uy * i * 40
        ctx.move_to(cx - px, cy - py)
        ctx.line_to(cx + px, cy + py)
    ctx.stroke()


def wall(ctx, x0, x1, h, G, a=1.0):
    M.block(ctx, x0, G - h, x1 - x0, h, fill=0.07, alpha=a)
    for j in range(1, int(h // 44)):
        ctx.set_source_rgba(1, 1, 1, 0.06)
        ctx.rectangle(x0 + 6, G - h + j * 44, x1 - x0 - 12, 1.5)
        ctx.fill()


def scene3(ctx, u, pk):
    G = 1400
    s = 0.7
    sunk = smooth(ramp(u, 4.1, 5.2))
    # nascer do sol atrás da parede certa (escondido até ele chegar ao topo)
    sy = lerp(G - 380, G - 650, sunk)
    M.halo(ctx, 190, sy, 260 + 200 * sunk, 0.08 + 0.3 * sunk, WARM)
    if sunk > 0:
        for k in range(11):
            ang = -math.pi / 2 + (k - 5) * 0.26
            ctx.set_source_rgba(*WARM, 0.12 * sunk)
            ctx.move_to(190, sy)
            ctx.line_to(190 + math.cos(ang - 0.05) * 650, sy + math.sin(ang - 0.05) * 650)
            ctx.line_to(190 + math.cos(ang + 0.05) * 650, sy + math.sin(ang + 0.05) * 650)
            ctx.close_path()
            ctx.fill()
    g = cairo.RadialGradient(190, sy, 0, 190, sy, 90)
    g.add_color_stop_rgba(0, 1, 0.95, 0.75, 1)
    g.add_color_stop_rgba(0.8, 1, 0.78, 0.35, 1)
    g.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
    ctx.set_source(g)
    ctx.arc(190, sy, 90, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgb(0, 0, 0)
    ctx.rectangle(WR[0] - 2, G - WR[2], WR[1] - WR[0] + 4, WR[2] + 2)
    ctx.fill()
    M.ground(ctx, G)
    wall(ctx, WR[0], WR[1], WR[2], G)
    wall(ctx, WX[0], WX[1], WX[2], G)
    wall(ctx, WW[0], WW[1], WW[2], G)
    # escada e boneco
    LW = ((515, G), (565, G - WW[2] + 10))
    LR = ((375, G), (325, G - WR[2] + 10))
    climb_up_w, climb_dn_w = (0.2, 1.2), (1.7, 2.2)
    carry = (2.25, 3.15)
    climb_up_r = (3.4, 4.1)
    hip_off = (M.LEN["th"] + M.LEN["sh"]) * s * 0.75

    def on_ladder(lad, k, f):
        (bx, by), (tx, ty) = lad
        x = lerp(bx, tx, k) - 24 * f
        y = lerp(by, ty, k) - hip_off * (1 - k * 0.2)
        return x, y

    q = ""
    if u < climb_up_w[0]:
        ladder(ctx, *LW[0], *LW[1])
        x, y, p, f, anc = 480, G, M.pose(head=-20), 1, "low"
    elif u < climb_up_w[1]:
        ladder(ctx, *LW[0], *LW[1])
        k = ramp(u, *climb_up_w)
        x, y = on_ladder(LW, k, 1)
        p, f, anc = climb_pose(u * 14), 1, "hip"
    elif u < climb_dn_w[0]:
        ladder(ctx, *LW[0], *LW[1])
        x, y, f, anc = 605, G - WW[2], 1, "low"
        p = M.pose(head=-25 + 5 * math.sin(u * 3), ls=20, le=40, rs=-5, re=50)
        q = "?"
    elif u < climb_dn_w[1]:
        ladder(ctx, *LW[0], *LW[1])
        k = 1 - ramp(u, *climb_dn_w)
        x, y = on_ladder(LW, k, 1)
        p, f, anc = climb_pose(u * 16), 1, "hip"
    elif u < climb_up_r[0]:
        k = smooth(ramp(u, *carry))
        x = lerp(490, 420, k)
        y, f, anc = G, -1, "low"
        p = M.walk(u * 10, amp=22) if carry[0] < u < carry[1] else M.pose()
        if u < carry[1]:
            ladder(ctx, x - 140, G - 205, x + 140, G - 205)
            p = dict(p, ls=150, le=10, rs=-150, re=10)
        else:
            kk = smooth(ramp(u, carry[1], climb_up_r[0]))
            ladder(ctx, lerp(x - 140, LR[0][0], kk), lerp(G - 205, LR[0][1], kk), lerp(x + 140, LR[1][0], kk),
                   lerp(G - 205, LR[1][1], kk))
    else:
        ladder(ctx, *LR[0], *LR[1])
        k = ramp(u, *climb_up_r)
        if k < 1:
            x, y = on_ladder(LR, k, -1)
            p, f, anc = climb_pose(u * 14), -1, "hip"
        else:
            x, y, f, anc = 280, G - WR[2], -1, "low"
            up = ramp(u, 4.15, 4.45)
            p = M.arms_up(up)
            for kk, (dx, dy) in enumerate([(-80, -200), (75, -235), (95, -110)]):
                M.sparkle(ctx, x + dx, y + dy, 14 + 5 * math.sin(u * 8 + kk), 0.8 * up)
    M.draw_fig(ctx, x, y, p, f=f, s=s, anchor=anc, bright=1 + 0.06 * pk, glow=sunk)
    if q:
        draw_text(ctx, "?", 640, G - WW[2] - 210 - 6 * math.sin(u * 4), 60,
                  (0.9, 0.9, 0.9, ramp(u, 1.25, 1.4)), font=THIN, align="center")


# ---------------------------------------------------------------- cena 4: NOWHERE -> NOW HERE (drop)
def scene4(ctx, u, pk):
    G = 1400
    M.ground(ctx, G)
    size = fit(ctx, "NOWHERE", 470, spacing=4)
    t_drop = DROP - S4
    L, w = layout(ctx, "NOWHERE", size, 470, spacing=4)
    SY = 2.0
    ch_ = cap_h(ctx, size) * SY
    burst = ramp(u, t_drop, t_drop + 0.35)
    # mola com ressalto
    sp = 1 - math.exp(-7 * max(0, u - t_drop)) * math.cos(14 * max(0, u - t_drop)) if u > t_drop else 0
    open_ = 125 * sp
    press = (ramp(u, 0, t_drop) ** 2) * 5 * math.sin(u * 40) if u < t_drop else 0
    lit = ramp(u, t_drop, t_drop + 0.25)
    xs = [(ch, x + (-open_ - 40 if i < 3 else open_ + 40) + (press if i < 3 else -press), a)
          for i, (ch, x, a) in enumerate(L)]
    gap_l, gap_r = xs[2][1] + xs[2][2], xs[3][1]
    gx = (gap_l + gap_r) / 2
    if lit > 0:
        M.light_pool(ctx, gx, G, 120 + 60 * sp, a=lit * (1 + 0.2 * pk), top=G - 900, warm=WARM)
        word_glow(ctx, xs[0][1], xs[2][1] + xs[2][2], G, ch_, lit * 0.8)
        word_glow(ctx, xs[3][1], xs[-1][1] + xs[-1][2], G, ch_, lit * 0.8)
    if 0 <= u - t_drop < 0.18:
        M.halo(ctx, gx, G - 150, 500, 0.45 * (1 - (u - t_drop) / 0.18), WARM)
    for ch, x, a in xs:
        glyph(ctx, ch, x, G, size, lit=lit, sy=SY)
    s = 0.72
    if u < t_drop:
        k = ramp(u, 0, t_drop)
        p = M.pose(torso=0, head=8 * math.sin(u * 20) * k, lh=12, rh=-12)
        reach = {"l": (gap_l + 2, G - 150 + 6 * math.sin(u * 33)), "r": (gap_r - 2, G - 140 - 6 * math.sin(u * 31))}
        M.draw_fig(ctx, gx + 2 * math.sin(u * 37) * k, G, p, f=1, s=s, bright=0.95, reach=reach)
        for d in (-1, 1):      # poeira de esforço
            M.halo(ctx, gx + d * 32, G - 150, 18, 0.25 * k * (0.5 + 0.5 * math.sin(u * 25 + d)))
    else:
        up = ramp(u, t_drop + 0.05, t_drop + 0.3)
        p = M.arms_up(up)
        M.draw_fig(ctx, gx, G, p, f=1, s=s, bright=1 + 0.08 * pk, glow=up)
        for k in range(6):
            a = (u * 0.8 + k / 6) % 1
            ang = k * 1.05 + u * 0.4
            M.sparkle(ctx, gx + math.cos(ang) * (120 + 40 * a), G - 200 + math.sin(ang) * 120 - 60 * a, 12,
                      0.8 * up * math.sin(math.pi * a))


# ---------------------------------------------------------------- cena 5: a ampulheta
HX, HTOP, HNECK, HBOT = 470, 600, 1000, 1400
SAND = (0.86, 0.72, 0.45)


def hw(y):
    """Meia-largura do vidro da ampulheta na altura y."""
    if y < HNECK:
        k = (y - HTOP) / (HNECK - HTOP)
    else:
        k = (HBOT - y) / (HBOT - HNECK)
    d = 1 - clamp(k)          # 0 no gargalo, 1 na tampa
    return 18 + 235 * math.sin(d * math.pi / 2) ** 1.3


def bulb_path(ctx, y0, y1):
    ys = np.linspace(y0, y1, 40)
    ctx.move_to(HX - hw(ys[0]), ys[0])
    for y in ys[1:]:
        ctx.line_to(HX - hw(y), y)
    for y in ys[::-1]:
        ctx.line_to(HX + hw(y), y)
    ctx.close_path()


def scene5(ctx, u, pk):
    G = 1440
    M.ground(ctx, G)
    T_BREAK = 3.35
    broke = u >= T_BREAK
    lvl_k = smooth(ramp(u, 0.0, T_BREAK)) * 0.9
    level = lerp(HBOT, HBOT - 120, lvl_k)            # areia em baixo
    top_lvl = lerp(HTOP + 110, HNECK - 20, lvl_k)    # areia em cima a descer
    # areia de cima
    ctx.save()
    bulb_path(ctx, HTOP, HNECK)
    ctx.clip()
    ctx.set_source_rgba(*SAND, 0.85)
    ctx.rectangle(0, top_lvl, W, HNECK - top_lvl)
    ctx.fill()
    ctx.restore()
    if not broke:
        ctx.set_source_rgba(*SAND, 0.9)
        ctx.rectangle(HX - 3, HNECK - 10, 6, level - HNECK + 10)
        ctx.fill()
    # boneco
    s = 0.85
    shake = 3 * math.sin(u * 30) * ramp(u, 2.2, T_BREAK)
    if u < 1.0:
        p, x, y, f = M.pose(head=-30, ls=10, rs=-10), HX, HBOT, 1
    elif u < 2.6:
        p, x, y, f = M.pose(torso=-5, head=-15, lh=10, rh=-10), HX + shake, HBOT, 1
    elif not broke:
        k = ramp(u, 2.6, T_BREAK)
        wind = math.sin(math.pi * clamp((u - 2.6) / 0.35)) if u < 2.95 else 0
        punch = ramp(u, 3.1, T_BREAK)
        p = M.blend(M.pose(torso=-10, ls=-40, le=90, rs=60, re=60), M.pose(torso=20, ls=95, le=0, rs=-30, re=70), punch)
        x, y, f = HX + shake, HBOT, 1
    else:
        x, y, k = M.hop(u, T_BREAK + 0.05, 0.45, (HX, HBOT), (800, G), 90)
        if k < 1:
            p, f = M.blend(M.crouch(0.4), M.pose(lh=40, lk=60, rh=-20, rk=50, ls=70, rs=-60), math.sin(math.pi * k)), 1
        else:
            x = 800 + (u - T_BREAK - 0.5) * 120
            p, f = M.run(u * 15), 1
    reach = None
    if 1.0 <= u < 2.6:
        reach = {"l": (HX + hw(HBOT - 150) - 6, HBOT - 160), "r": (HX + hw(HBOT - 120) - 8, HBOT - 120)}
    M.draw_fig(ctx, x, y, p, f=f, s=s, bright=1 + 0.05 * pk, reach=reach)
    # areia de baixo (por cima das pernas)
    if not broke:
        ctx.save()
        bulb_path(ctx, HNECK, HBOT)
        ctx.clip()
        ctx.set_source_rgba(*SAND, 0.92)
        ctx.move_to(0, HBOT + 5)
        ctx.line_to(0, level + 30)
        ctx.curve_to(HX - 100, level + 10, HX - 30, level - 18, HX, level - 22)
        ctx.curve_to(HX + 30, level - 18, HX + 100, level + 10, W, level + 30)
        ctx.line_to(W, HBOT + 5)
        ctx.close_path()
        ctx.fill()
        ctx.restore()
    else:          # areia espalhada no chão
        k = smooth(ramp(u, T_BREAK, T_BREAK + 0.8))
        wdt = 250 + 170 * k
        hgt = lerp(150, 60, k)
        ctx.set_source_rgba(*SAND, 0.9)
        ctx.move_to(HX - wdt, G)
        ctx.curve_to(HX - wdt * 0.5, G - hgt * 0.4, HX - 60, G - hgt, HX, G - hgt)
        ctx.curve_to(HX + 60, G - hgt, HX + wdt * 0.5, G - hgt * 0.4, HX + wdt, G)
        ctx.close_path()
        ctx.fill()
    # vidro + armação
    ga = 1.0 if not broke else 0.0
    ctx.set_line_width(4)
    ctx.set_source_rgba(0.9, 0.95, 1.0, 0.85)
    bulb_path(ctx, HTOP, HNECK)
    ctx.stroke()
    if ga:
        bulb_path(ctx, HNECK, HBOT)
        ctx.stroke()
        if u > 3.1:    # racha
            k = ramp(u, 3.1, T_BREAK)
            cx_, cy_ = HX + hw(HBOT - 140) - 4, HBOT - 140
            ctx.set_line_width(2.5)
            for j in range(5):
                ang = math.pi + (j - 2) * 0.5
                ctx.move_to(cx_, cy_)
                ctx.line_to(cx_ + math.cos(ang) * 70 * k, cy_ + math.sin(ang) * 70 * k)
            ctx.stroke()
    else:          # estilhaços
        a = u - T_BREAK
        if a < 0.08:
            M.halo(ctx, HX + 150, HBOT - 140, 260, 0.5, (0.9, 0.95, 1.0))
        for j in range(22):
            ang = -math.pi * (0.1 + 0.8 * ((j * 0.618) % 1))
            sp = 380 + 260 * ((j * 0.37) % 1)
            px = HX + 120 * math.cos(j) + math.cos(ang) * sp * a
            py = HBOT - 150 + 60 * math.sin(j * 1.3) + math.sin(ang) * sp * a + 900 * a * a
            if py > G or a > 1.2:
                continue
            r = 9 + 6 * ((j * 0.53) % 1)
            rot = a * 9 + j
            ctx.save()
            ctx.translate(px, py)
            ctx.rotate(rot)
            ctx.move_to(-r, -r * 0.4)
            ctx.line_to(r * 0.8, -r * 0.7)
            ctx.line_to(r * 0.3, r)
            ctx.close_path()
            ctx.restore()
            ctx.set_source_rgba(0.9, 0.95, 1.0, 0.8 * (1 - a / 1.2))
            ctx.stroke()
    for yy in (HTOP - 38, HBOT):
        M.block(ctx, HX - 290, yy, 580, 38, fill=0.12)
    if not broke:
        for sx in (-272, 272):
            ctx.set_source_rgba(0.85, 0.85, 0.85, 0.8)
            ctx.set_line_width(6)
            ctx.move_to(HX + sx, HTOP)
            ctx.line_to(HX + sx, HBOT)
            ctx.stroke()
    secs = max(1, math.ceil(4.6 - u * 1.08)) if not broke else 1
    return f"0:0{secs}"


# ---------------------------------------------------------------- cena 6: CAN'T -> CAN
def scene6(ctx, u, pk):
    G = 1400
    M.ground(ctx, G)
    size = 200
    _font(ctx, size)
    tw = ctx.text_extents("T").x_advance
    aw = ctx.text_extents("'").x_advance
    L, w = layout(ctx, "CAN", size, 400, spacing=5)
    SY = 1.4
    ch_ = cap_h(ctx, size) * SY
    xa = L[-1][1] + L[-1][2] + 4
    xt = xa + aw + 4
    T_KICK = 2.95
    lit = ramp(u, 3.6, 3.85)
    word_glow(ctx, L[0][1], L[-1][1] + L[-1][2], G, ch_, lit * (1 + 0.2 * pk))
    for ch, x, a in L:
        glyph(ctx, ch, x, G, size, lit=lit, sy=SY)
    # T alto e apóstrofo
    k = max(0, u - T_KICK)
    kr = clamp(k / 0.38)
    rot = math.pi / 2 * kr * kr - (0.06 * math.sin(math.pi * clamp((k - 0.38) / 0.18)) if 0.38 < k < 0.56 else 0)
    slide = max(0, k - 0.95) ** 1.5 * 2600
    fall = 0
    if 0.38 < k < 1.1:      # pó quando o T bate no chão
        a = (k - 0.38) / 0.72
        for j in range(5):
            M.halo(ctx, xt + tw + 60 + j * 70 + 40 * a, G - 12 - 18 * a, 30 + 30 * a, 0.22 * (1 - a))
    if slide < 900:
        glyph(ctx, "T", xt + slide, G + fall, size, rot=rot, piv=(xt + tw + slide, G + fall), sy=2.8)
    if k < 1.2:
        glyph(ctx, "'", xa + 260 * k, G - 900 * k + 1400 * k * k, size, rot=k * 12,
              piv=(xa + aw / 2 + 260 * k, G - ch_ * 0.8 - 900 * k + 1400 * k * k), alpha=1 - k / 1.2, sy=SY)
    if u >= T_KICK and k < 0.12:
        M.halo(ctx, xt, G - ch_ * 1.5, 140, 0.5 * (1 - k / 0.12), (1, 1, 1))
    # boneco em cima das letras
    s = 0.62
    top = G - ch_
    wall_x = xt - 30
    p, f, anc = M.pose(), 1, "low"
    if u < 1.0:
        x, y = lerp(L[0][1] + 30, wall_x - 10, smooth(ramp(u, 0.05, 0.95))), top
        p = M.walk(u * 9, amp=22)
    elif u < 1.6:
        x, y = wall_x - 10, top - 40 * math.sin(math.pi * ramp(u, 1.0, 1.6))
        p = climb_pose(u * 16)
        anc = "low"
    elif u < 2.0:
        kk = ramp(u, 1.6, 2.0)
        x, y = lerp(wall_x - 10, wall_x - 110, smooth(kk)), top - 60 * math.sin(math.pi * kk)
        p = M.blend(M.pose(ls=150, rs=-150, lh=30, rh=-20), M.lying(), smooth(kk))
        f = 1
    elif u < 2.5:
        x, y = wall_x - 110, top
        kk = ramp(u, 2.0, 2.5)
        p = M.blend(M.lying(), M.crouch(0.8), smooth(kk / 0.6)) if kk < 0.6 else \
            M.blend(M.crouch(0.8), M.pose(), smooth((kk - 0.6) / 0.4))
    elif u < T_KICK + 0.25:
        x = lerp(wall_x - 110, wall_x - 55, smooth(ramp(u, 2.5, 2.8)))
        y = top
        if u < 2.8:
            p = M.walk(u * 10, amp=22)
        elif u < T_KICK:
            p = M.blend(M.pose(), M.pose(torso=-12, lh=-40, lk=70, rh=8, rk=5, ls=40, rs=-50), ramp(u, 2.8, T_KICK))
        else:
            p = M.blend(M.pose(torso=-18, lh=100, lk=0, rh=0, rk=5, ls=-50, rs=60),
                        M.pose(), ramp(u, T_KICK + 0.12, T_KICK + 0.25))
    else:
        x = lerp(wall_x - 55, wall_x - 30, smooth(ramp(u, T_KICK + 0.3, 3.6)))
        y = top
        up = ramp(u, 3.7, 4.0)
        p = M.arms_up(up)
        for kk, (dx, dy) in enumerate([(-80, -200), (75, -230), (95, -110)]):
            M.sparkle(ctx, x + dx, y + dy, 14 + 5 * math.sin(u * 8 + kk), 0.8 * up)
    if 1.95 < u < 2.25:
        M.halo(ctx, wall_x - 110, top - 10, 60, 0.3 * (1 - (u - 1.95) / 0.3))
    M.draw_fig(ctx, x, y, p, f=f, s=s, anchor=anc, bright=1 + 0.06 * pk, glow=ramp(u, 3.7, 4.0))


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
    # na cena 6, depois de o T sair, o CAN desliza para o centro
    ctx.translate(DX[k] + (60 * smooth(ramp(u, 3.95, 4.5)) if k == 5 else 0), 0)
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
    sheet(os.path.join(OUT, "lessons2_v2_frames.png"))
    if "--sheet" in sys.argv:
        return
    raw = os.path.join(OUT, "lessons2_v2.mp4")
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
    prev = os.path.join(OUT, "lessons2_v2_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-ss", f"{MUSIC_START:.2f}", "-i", MUSIC, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-af", f"afade=t=out:st={T - 0.6:.2f}:d=0.6",
                    "-shortest", prev], check=True)
    print(f"ok: {raw} ({T:.2f} s, {N} frames)")


if __name__ == "__main__":
    main()
