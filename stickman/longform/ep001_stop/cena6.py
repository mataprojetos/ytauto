"""LF001 · cena 6 "V. TUESDAY, 4:21 AM" (30 s): a viragem.

Planos: A na cama, telemóvel morto, o olhar muda ("Not Monday. Not tomorrow.") (0–4,5) · B copo de água a encher (4,5–9) ·
C flexões vistas de frente, ao nível do chão (9–17) · D abre os estores, a luz da madrugada na cara (17–22) ·
E cola a lista outra vez, vira a folha do calendário (TUESDAY), círculo verde no 1.º dia, "DAY 1", "Now." (22–30).
Uso: python3 ep001_stop/cena6.py <pasta> [still]
"""
import math
import os
import random
import subprocess
import sys

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from lib import thoughts  # noqa: E402
import pensamentos  # noqa: E402
from lib import gfx, hero, hands, props  # noqa: E402
from lib.gfx import INK  # noqa: E402
from lib.props import CLOCK_RED  # noqa: E402
from lib.render import W, H, FPS, ease, ease_out, fade_alpha, blinks, render, still  # noqa: E402
import cena2  # noqa: E402

gfx.ensure_fonts()
DUR = 30.0
T_B, T_C, T_D, T_E = 4.5, 9.0, 17.0, 22.0
DAWN = (1.0, 0.62, 0.38)
REPS = [9.6 + k * 0.72 for k in range(10)]          # 10 flexões (as últimas mais lentas)
REPS = [r + max(0, k - 6) * 0.12 * (k - 6) for k, r in enumerate(REPS)]
T_BLINDS = (18.0, 19.6)
T_LIST, T_FLIP, T_CIRCLE = (22.2, 22.9), (23.7, 24.6), (25.2, 26.4)
T_DAY1, T_NOW = 26.6, 27.3


def label(c, t):
    a = fade_alpha(t, 0.3, T_B - 0.3, 0.3)
    if a > 0:
        gfx.label(c, "V.  TUESDAY", 120, 110, 32, (0.95, 0.93, 0.9, 0.9 * a), spacing=6)
        gfx.label(c, "4:21 AM", 120, 154, 24, (0.95, 0.93, 0.9, 0.55 * a), spacing=5)


# ------------------------------------------------------------------------ A: o olhar muda
def shot_a(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.1 * ease(t / T_B)
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2 - 40 * ease(t / T_B))
    c.set_source(gfx.lin(c, 0, 0, 0, H, [(0, (0.05, 0.06, 0.09)), (1, (0.02, 0.02, 0.03))])); c.paint()
    gfx.rrect(c, 420, 520, 1080, 420, 40)
    gfx.fill_stroke(c, gfx.lin(c, 0, 520, 0, 940, [(0, (0.14, 0.11, 0.1)), (1, (0.05, 0.04, 0.04))]), 6)
    props.calendar(c, 250, 470, 1.05, crossed=20)
    gfx.rrect(c, 1450, 880, 380, 260, 14); gfx.fill_stroke(c, (0.12, 0.09, 0.08), 6)
    props.digital_clock(c, 1640, 800, 1.35, "4", "21", 1.0 if t % 1 < 0.5 else 0.0)
    c.save(); c.translate(960, 1040); c.scale(2.0, 2.0); hero.hoodie_torso(c, w=300, h=260, hunch=0.3 * (1 - ease((t - 1.2) / 1.0)) + 0.1); c.restore()
    props.blanket(c, [(260, 1100), (420, 940), (700, 900), (980, 960), (1300, 900), (1560, 980), (1700, 1100)],
                  folds=[[(520, 1000), (640, 960), (760, 1010)], [(1120, 990), (1250, 950), (1380, 1000)]])
    # olhar: de baixo (telemóvel morto) para a frente, decidido
    k = ease((t - 1.2) / 0.8)
    mood = dict(eye_open=(0.5 + 0.4 * k) * blinks(t, [0.8, 3.6]) + 0.03, brow="sad" if k < 0.5 else "angry",
                mouth="frown" if k < 0.5 else "flat", bags=0.9, red=0.5, look=(0.0, 1 - 1.0 * k))
    c.save(); c.translate(960, 640 - 30 * k); c.scale(2.35, 2.35)
    hero.head(c, mood, light_dir=(0.6, -0.2), glow=(CLOCK_RED, (150, 20), 200, 0.18))
    c.restore()
    # o telemóvel morto, pousado no edredão com o ecrã para baixo
    c.save(); c.translate(1080, 985); c.rotate(-0.5); c.scale(1, 0.55)
    gfx.rrect(c, -70, -120, 140, 240, 22); gfx.fill_stroke(c, (0.16, 0.17, 0.2), 6)
    gfx.rrect(c, -55, -105, 44, 60, 12); gfx.fill_stroke(c, (0.08, 0.08, 0.1), 4)
    c.restore()
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); g = cairo.Context(L); g.set_matrix(c.get_matrix())
    gfx.glow_spot(g, 1640, 800, 360, CLOCK_RED, 0.5)
    gfx.composite(c, gfx.blur_layer(L, 18), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.8, 16, 0.45)
    gfx.grade(s, grain=5, vignette=0.65, seed=int(t * FPS))
    label(c, t)
    for txt, t0, y in (("Not Monday.", 2.2, 470), ("Not tomorrow.", 3.1, 550)):
        a = fade_alpha(t, t0, T_B + 1, 0.4)
        if a > 0:
            gfx.label(c, txt, 1300, y, 60, (1, 1, 1, a))
    return s


# ------------------------------------------------------------------------ B: copo de água
def shot_b(t):
    """Cozinha de madrugada: segura o copo debaixo da torneira; a água cai, o nível sobe, ondula, e ele tira o copo."""
    s, c = gfx.surface(W, H)
    u = (t - T_B) / (T_C - T_B)
    z = 1.0 + 0.05 * ease(u)
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    # parede de azulejos (metro), luz fria da janela
    c.set_source_rgb(0.12, 0.13, 0.16); c.paint()
    for row in range(0, 720, 64):
        off = 0 if (row // 64) % 2 == 0 else 64
        for col in range(-128, W, 128):
            gfx.rrect(c, col + off + 3, row + 3, 122, 58, 8)
            c.set_source(gfx.lin(c, 0, row, 0, row + 64, [(0, (0.62, 0.65, 0.7)), (1, (0.5, 0.53, 0.58))])); c.fill()
    c.rectangle(0, 0, W, 720); c.set_source_rgba(0.05, 0.07, 0.14, 0.55); c.fill()  # cozinha às escuras
    # janela à esquerda (céu antes do nascer do sol)
    wx, wy, ww, wh = 120, 90, 420, 470
    c.rectangle(wx, wy, ww, wh)
    c.set_source(gfx.lin(c, 0, wy, 0, wy + wh, [(0, (0.08, 0.1, 0.22)), (1, (0.3, 0.25, 0.35))])); c.fill()
    rnd = random.Random(9)
    for k in range(6):
        bx, bh = wx + k * 70, rnd.uniform(90, 200)
        c.rectangle(bx, wy + wh - bh, 60, bh); c.set_source_rgba(0.04, 0.05, 0.1, 0.9); c.fill()
        for j in range(5):
            if rnd.random() < 0.4:
                c.rectangle(bx + 10 + (j % 2) * 26, wy + wh - bh + 15 + (j // 2) * 30, 8, 12); c.set_source_rgba(1, 0.8, 0.5, 0.8); c.fill()
    c.rectangle(wx, wy, ww, wh); c.set_line_width(18); c.set_source_rgb(0.85, 0.85, 0.82); c.stroke()
    gfx.line(c, [(wx + ww / 2, wy), (wx + ww / 2, wy + wh)], 12, (0.85, 0.85, 0.82))
    # bancada (tampo claro) e armários
    c.rectangle(0, 720, W, 50); gfx.fill_stroke(c, gfx.lin(c, 0, 720, 0, 770, [(0, (0.78, 0.76, 0.72)), (1, (0.6, 0.58, 0.55))]), 5)
    c.rectangle(0, 770, W, H - 770); c.set_source_rgb(0.2, 0.22, 0.26); c.fill()
    for x in range(40, W, 360):
        gfx.rrect(c, x, 800, 330, 320, 10); gfx.fill_stroke(c, (0.24, 0.26, 0.31), 4)
        gfx.rrect(c, x + 290, 840, 14, 90, 6); gfx.fill_stroke(c, (0.7, 0.72, 0.75), 3)
    # lava-loiça encastrado
    gfx.rrect(c, 760, 722, 520, 22, 8); c.set_source_rgb(0.08, 0.08, 0.1); c.fill()
    # torneira cromada (pescoço de cisne)
    bx = 1180
    gfx.rrect(c, bx - 24, 640, 48, 84, 10); gfx.fill_stroke(c, gfx.lin(c, bx - 24, 0, bx + 24, 0, [(0, (0.55, 0.58, 0.62)), (0.4, (0.95, 0.96, 0.98)), (1, (0.45, 0.48, 0.52))]), 5)
    c.new_path(); c.move_to(bx, 650); c.curve_to(bx, 300, 980, 260, 980, 400)
    c.set_line_width(46); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgb(*INK); c.stroke_preserve()
    c.set_line_width(36); c.set_source(gfx.lin(c, 980, 0, bx, 0, [(0, (0.55, 0.58, 0.62)), (0.5, (0.95, 0.96, 0.98)), (1, (0.5, 0.53, 0.57))])); c.stroke()
    gfx.line(c, [(bx + 8, 620), (bx + 12, 420)], 6, (1, 1, 1, 0.5))
    gfx.rrect(c, bx + 24, 620, 90, 22, 10); gfx.fill_stroke(c, (0.85, 0.86, 0.88), 4)  # alavanca
    tip = (980, 418)
    # copo na mão (entra pela esquerda, fica debaixo da torneira, sai a subir)
    slide = 1 - ease((t - T_B) / 0.6)
    lift = ease((t - (T_C - 0.8)) / 0.6)
    gx, gy = 980 - 520 * slide - 260 * lift, 600 - 160 * lift
    gw, gh = 170, 250
    flow_on = (T_B + 0.85) < t < (T_C - 0.95)
    level = ease((t - (T_B + 0.9)) / 2.7)
    top_y = gy - gh / 2
    wl = gy + gh / 2 - (gh - 50) * level
    # jacto de água
    if flow_on and slide < 0.05:
        pts = [(tip[0] + 2 * math.sin(t * 40 + k), tip[1] + k * (wl - tip[1]) / 8) for k in range(9)]
        gfx.line(c, pts, 18, (0.75, 0.88, 1.0, 0.55))
        gfx.line(c, [(p[0] - 4, p[1]) for p in pts], 5, (1, 1, 1, 0.6))
    # vidro do copo (atrás da mão)
    def glass_path():
        c.move_to(gx - gw / 2, top_y); c.line_to(gx + gw / 2, top_y); c.line_to(gx + gw / 2 - 18, gy + gh / 2)
        c.line_to(gx - gw / 2 + 18, gy + gh / 2); c.close_path()
    c.save(); glass_path(); c.clip()
    c.set_source_rgba(0.8, 0.9, 1.0, 0.12); c.paint()
    if level > 0.01:
        rip = 4 * math.sin(t * 18) * flow_on
        c.move_to(gx - gw, wl + rip); c.curve_to(gx - 20, wl - rip, gx + 20, wl + rip, gx + gw, wl - rip)
        c.line_to(gx + gw, gy + gh); c.line_to(gx - gw, gy + gh); c.close_path()
        c.set_source(gfx.lin(c, 0, wl, 0, gy + gh / 2, [(0, (0.6, 0.8, 1.0, 0.55)), (1, (0.35, 0.55, 0.9, 0.7))])); c.fill()
        c.save(); c.translate(gx, wl); c.scale(1, 0.16); c.arc(0, 0, gw / 2 - 6, 0, 2 * math.pi); c.restore()
        c.set_source_rgba(0.85, 0.95, 1.0, 0.55); c.fill()
        for k in range(8):  # bolhas a subir
            bx2 = gx - 50 + (k * 29) % 100
            by2 = gy + gh / 2 - ((t * 140 + k * 37) % max(1, gy + gh / 2 - wl))
            c.arc(bx2, by2, 3.5, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.55 * flow_on); c.fill()
    c.restore()
    glass_path(); c.set_line_width(5); c.set_source_rgba(0.9, 0.95, 1.0, 0.95); c.stroke()
    gfx.line(c, [(gx - gw / 2 + 22, top_y + 20), (gx - gw / 2 + 34, gy + gh / 2 - 30)], 9, (1, 1, 1, 0.3))
    c.save(); c.translate(gx, top_y); c.scale(1, 0.14); c.arc(0, 0, gw / 2, 0, 2 * math.pi); c.restore()
    c.set_line_width(4); c.set_source_rgba(0.9, 0.95, 1.0, 0.8); c.stroke()
    # salpicos no ponto de impacto
    if flow_on and slide < 0.05:
        for k in range(5):
            ang = -math.pi / 2 + (k - 2) * 0.5 + 0.2 * math.sin(t * 20 + k)
            r = 14 + 10 * ((t * 7 + k) % 1)
            c.arc(tip[0] + math.cos(ang) * r, wl - 6 + math.sin(ang) * r * 0.6, 3, 0, 2 * math.pi)
            c.set_source_rgba(0.9, 0.97, 1.0, 0.8); c.fill()
    # braço e mão a segurar o copo (dedos à volta do vidro, do lado da câmara)
    wrist = (gx - gw / 2 - 30, gy + 50)
    hero.sleeve(c, [(wrist[0] - 420, H + 120), (wrist[0] - 210, gy + 330), wrist], 120)
    hands.hand(c, gx - gw / 2 + 34, gy + 30, math.pi / 2 - 0.05, 3.2, "grip", 1)
    # luz fria da janela e brilho no cromado
    gfx.composite(c, cena2.light_layer([(330, 330, 900, (0.5, 0.6, 1.0), 0.2), (1000, 380, 260, (0.8, 0.9, 1.0), 0.15)], 26), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.85, 12, 0.35)
    gfx.grade(s, grain=5, vignette=0.6, seed=int(t * FPS))
    return s


# ------------------------------------------------------------------------ C: flexões vistas de frente
def pushup_depth(t):
    """0 = braços esticados, 1 = em baixo. Cada flexão: desce e sobe."""
    d = 0.0
    for k, r in enumerate(REPS):
        dur = 0.6 + max(0, k - 6) * 0.15
        if r <= t < r + dur:
            x = (t - r) / dur
            d = math.sin(math.pi * x)
    return d


def _ik(S, T, l1, l2, bend):
    dx, dy = T[0] - S[0], T[1] - S[1]
    d = max(abs(l1 - l2) + 1, min(math.hypot(dx, dy), l1 + l2 - 0.5))
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    th = math.atan2(dy, dx) + bend * a
    return (S[0] + math.cos(th) * l1, S[1] + math.sin(th) * l1)


def shot_c(t):
    """Flexões de lado (perfil, virado para a direita): apoio nos pés, mãos fixas por baixo dos ombros,
    cotovelos a dobrar para trás; câmara baixa a deslizar devagar, sombra no chão e luz de recorte."""
    s, c = gfx.surface(W, H)
    u = (t - T_C) / (T_D - T_C)
    z = 1.32 + 0.06 * u
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-1000 + 50 * u, -700)
    F = 860  # chão
    # parede, rodapé e chão de tábuas em perspetiva (câmara baixa)
    c.set_source(gfx.lin(c, 0, 0, 0, F, [(0, (0.07, 0.08, 0.12)), (1, (0.12, 0.13, 0.18))])); c.rectangle(-200, 0, W + 400, F); c.fill()
    for x in range(-200, W + 200, 46):
        c.rectangle(x, 0, 18, F - 40); c.set_source_rgba(1, 1, 1, 0.016); c.fill()
    c.rectangle(-200, F - 40, W + 400, 40); gfx.fill_stroke(c, (0.08, 0.08, 0.1), 4)
    c.rectangle(-200, F, W + 400, H); c.set_source(gfx.lin(c, 0, F, 0, H + 300, [(0, (0.16, 0.11, 0.08)), (1, (0.3, 0.2, 0.14))])); c.fill()
    for k in range(-10, 30):
        gfx.line(c, [(k * 120, F), (k * 120 + (k * 120 - 960) * 1.2, H + 400)], 3, (0, 0, 0, 0.3))
    gfx.line(c, [(-200, F), (W + 200, F)], 4, INK)
    # cama ao fundo à esquerda (contexto do quarto)
    gfx.rrect(c, -160, 560, 420, 300, 20); gfx.fill_stroke(c, (0.14, 0.1, 0.08), 6)
    gfx.rrect(c, -160, 600, 440, 110, 20); gfx.fill_stroke(c, (0.55, 0.56, 0.62), 5)
    # cinemática
    d = pushup_depth(t)
    k_rep = sum(1 for r in REPS if t >= r)
    tired = max(0, k_rep - 6) / 4
    shake = (2 + 3 * tired) * math.sin(t * 55) * (k_rep >= 7) * (d > 0.2)
    toe = (520, F - 10)
    L = 780.0
    hs_top, hs_bot = 255.0, 125.0
    a_top = math.asin(hs_top / L)
    hand = (toe[0] + L * math.cos(a_top) + 10, F - 6)
    hs = hs_top - (hs_top - hs_bot) * d
    a = math.asin(hs / L)
    dirx, diry = math.cos(a), -math.sin(a)
    S = (toe[0] + L * dirx, toe[1] + L * diry + shake)
    hip = (toe[0] + L * 0.48 * dirx, toe[1] + L * 0.48 * diry + 6 * d)
    perp = (-diry, dirx)  # para baixo do corpo
    # sombra no chão (desfocada)
    sh = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); g = cairo.Context(sh); g.set_matrix(c.get_matrix())
    g.save(); g.translate((toe[0] + hand[0]) / 2, F + 4); g.scale(1, 0.08); g.arc(0, 0, (hand[0] - toe[0]) / 2 + 60, 0, 2 * math.pi); g.restore()
    g.set_source_rgba(0, 0, 0, 0.55 + 0.2 * d); g.fill()
    gfx.composite(c, gfx.blur_layer(sh, 14))

    def arm(dark):
        off = 22 if dark else 0
        Sx = (S[0] - off * 0.4, S[1] - off * 0.3)
        Hh = (hand[0] - off, hand[1])
        E = _ik(Sx, (Hh[0], Hh[1] - 26), 125, 120, 1)  # cotovelo para trás (para os pés)
        col = hero.HOOD_SH if dark else hero.HOOD
        gfx.line(c, [Sx, E, (Hh[0], Hh[1] - 26)], 64, INK)
        gfx.line(c, [Sx, E, (Hh[0], Hh[1] - 26)], 54, col)
        hands.hand(c, Hh[0] + 18, Hh[1] - 10, math.pi / 2, 1.9, "open", 1, view="back")

    arm(True)  # braço do lado de lá (mais escuro)
    # pernas (calças) e ténis
    gfx.line(c, [hip, toe], 82, INK)
    gfx.line(c, [hip, toe], 72, hero.PANTS)
    c.save(); c.translate(toe[0] - 18, toe[1] - 6); c.rotate(-a - 0.9)
    gfx.rrect(c, -30, -26, 92, 52, 22); gfx.fill_stroke(c, (0.88, 0.88, 0.9), 5)
    gfx.line(c, [(-30, 18), (62, 18)], 7, hero.ACCENT)
    c.restore()
    # tronco (camisola) com capuz caído nas costas
    tor = [(S[0] + perp[0] * 10, S[1] + perp[1] * 10), (hip[0], hip[1])]
    gfx.line(c, tor, 150, INK)
    gfx.line(c, tor, 138, hero.HOOD)
    gfx.line(c, [(p[0] - perp[0] * 40, p[1] - perp[1] * 40) for p in tor], 40, (1, 1, 1, 0.06))  # luz nas costas
    hx, hy = S[0] - dirx * 70 - perp[0] * 60, S[1] - diry * 70 - perp[1] * 60
    c.save(); c.translate(S[0] - dirx * 20 - perp[0] * 62, S[1] - diry * 20 - perp[1] * 62); c.rotate(-a); c.scale(1.1, 0.42)
    c.arc(0, 0, 48, 0, 2 * math.pi); c.restore()
    gfx.fill_stroke(c, hero.HOOD_SH, 5)  # capuz caído junto ao pescoço
    gfx.line(c, [(S[0] + perp[0] * 40, S[1] + perp[1] * 40), (S[0] + perp[0] * 40 - dirx * 40, S[1] + perp[1] * 40 - diry * 40 + 40)], 6, hero.ACCENT)
    # cabeça de perfil (alinhada com o corpo, a olhar ligeiramente em frente)
    head_c = (S[0] + dirx * 92 - perp[0] * 22, S[1] + diry * 92 - perp[1] * 22)
    sweat = [(20, -80)] + ([(-40, -60)] if k_rep >= 5 else []) + ([(60, -95)] if k_rep >= 8 else [])
    mood = dict(eye_open=0.9 - 0.55 * d * (k_rep >= 7), brow="angry", mouth="grit" if (d > 0.3 or k_rep >= 7) else "flat", sweat=sweat)
    c.save(); c.translate(*head_c); c.rotate(-a * 0.6 + 0.12); c.scale(0.8, 0.8)
    hero.head_profile(c, mood)
    c.restore()
    arm(False)  # braço do lado da câmara
    # luz: janela fria de cima à esquerda + recorte nas costas
    gfx.composite(c, cena2.light_layer([(300, 0, 1300, (0.55, 0.65, 1.0), 0.16), (S[0] - 150, S[1] - 160, 420, (0.6, 0.7, 1.0), 0.14)], 26),
                  cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.85, 12, 0.3)
    gfx.grade(s, grain=5, vignette=0.6, seed=int(t * FPS))
    if k_rep > 0:
        gfx.label(c, f"{min(k_rep, 10)}", 1760, 150, 64, (1, 1, 1, 0.75), align="center")
    return s


# ------------------------------------------------------------------------ D: abre os estores
def shot_d(t):
    s, c = gfx.surface(W, H)
    u = ease((t - T_BLINDS[0]) / (T_BLINDS[1] - T_BLINDS[0]))
    z = 1.0 + 0.06 * ease((t - T_D) / (T_E - T_D))
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    # parede exterior (tijolo escuro) vista de fora; janela grande ao centro
    c.set_source_rgb(0.16, 0.12, 0.12); c.paint()
    rnd = random.Random(4)
    for row in range(0, H, 56):
        off = 0 if (row // 56) % 2 == 0 else 60
        for col in range(-120, W, 120):
            gfx.rrect(c, col + off, row, 112, 50, 4)
            v = rnd.uniform(0.85, 1.1)
            c.set_source_rgb(0.24 * v, 0.15 * v, 0.13 * v); c.fill()
    wx, wy, ww, wh = 560, 170, 800, 700
    c.rectangle(wx, wy, ww, wh); c.set_source_rgb(0.03, 0.03, 0.05); c.fill()
    # dentro: ele em pé, de frente, a luz da madrugada a bater-lhe na cara à medida que os estores sobem
    c.save(); c.rectangle(wx, wy, ww, wh); c.clip()
    c.save(); c.translate(770, 820); c.scale(1.6, 1.6); hero.hoodie_torso(c, w=300, h=260, hunch=0.0); c.restore()
    c.save(); c.translate(770, 520); c.scale(1.7, 1.7)
    hero.head(c, dict(eye_open=(0.55 + 0.35 * u) * blinks(t, [19.9]) + 0.03, brow="neutral" if u > 0.6 else "angry",
                      mouth="flat" if u < 0.8 else "smirk", bags=0.6, look=(0, 0)),
              light_dir=(0.0, -0.3), glow=(DAWN, (0, -40), 260, 0.45 * u))
    c.restore()
    # mão a puxar o cordão dos estores
    cord_y = 300 + 380 * u
    gfx.line(c, [(1250, wy), (1250, cord_y)], 4, (0.85, 0.85, 0.8))
    hero.sleeve(c, [(960, 1000), (1150, 820), (1250, cord_y + 70)], 90)
    hands.hand(c, 1250, cord_y + 30, 0.0, 2.4, "fist", 1)
    # estores: as lâminas sobem e juntam-se em cima
    top = wy + (wh - 20) * (1 - u)
    n = 22
    for k in range(n):
        y = wy + (top - wy) * k / n if u < 1 else wy
        yy = wy + k * (wh / n) * (1 - u) + k * 6 * u
        if yy < wy + wh:
            gfx.rrect(c, wx - 6, yy, ww + 12, wh / n - 6 if u < 0.95 else 6, 4)
            gfx.fill_stroke(c, (0.72, 0.74, 0.78), 2)
    c.restore()
    # caixilho e reflexo do céu no vidro
    c.rectangle(wx, wy, ww, wh); c.set_line_width(26); c.set_source_rgb(0.9, 0.88, 0.84); c.stroke()
    gfx.line(c, [(wx + ww / 2, wy), (wx + ww / 2, wy + wh)], 16, (0.9, 0.88, 0.84))
    c.save(); c.rectangle(wx, wy, ww, wh); c.clip()
    c.set_source(gfx.lin(c, wx, wy, wx + ww, wy + wh, [(0, (1, 0.7, 0.5, 0.0)), (0.5, (1, 0.75, 0.55, 0.12 * u)), (1, (1, 0.7, 0.5, 0.0))])); c.paint()
    c.restore()
    c.rectangle(wx - 30, wy + wh + 10, ww + 60, 30); gfx.fill_stroke(c, (0.8, 0.78, 0.74), 4)  # parapeito
    # luz quente da madrugada a varrer a fachada
    gfx.composite(c, cena2.light_layer([(300, 0, 1300, DAWN, 0.18 + 0.25 * u), (960, 520, 500, DAWN, 0.25 * u)], 30), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.8, 16, 0.45)
    gfx.grade(s, grain=5, vignette=0.55, seed=int(t * FPS))
    return s


# ------------------------------------------------------------------------ E: lista, calendário, DAY 1, Now.
def calendar_flip(c, t, x, y, s):
    fl = ease((t - T_FLIP[0]) / (T_FLIP[1] - T_FLIP[0]))
    # página nova por baixo: TUESDAY, em branco, com o círculo verde a ser desenhado
    c.save(); c.translate(x, y); c.scale(s, s)
    gfx.rrect(c, -120, -150, 240, 290, 10); gfx.fill_stroke(c, (0.86, 0.85, 0.8), 6)
    gfx.rrect(c, -120, -150, 240, 56, 10); gfx.fill_stroke(c, (0.15, 0.55, 0.3), 6)
    c.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(30)
    e = c.text_extents("TUESDAY"); c.set_source_rgb(1, 1, 1); c.move_to(-e.x_advance / 2, -110); c.show_text("TUESDAY")
    for r in range(4):
        for k in range(5):
            gfx.rrect(c, -96 + k * 48 - 18, -60 + r * 50 - 18, 36, 36, 4); c.set_source_rgba(0, 0, 0, 0.1); c.fill()
    ci = ease((t - T_CIRCLE[0]) / (T_CIRCLE[1] - T_CIRCLE[0]))
    if ci > 0:  # visto verde (✓) desenhado à mão
        p0, p1, p2 = (-110, -62), (-100, -48), (-78, -78)
        L1 = math.hypot(p1[0] - p0[0], p1[1] - p0[1]); L2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        k1 = min(1, ci * (L1 + L2) / L1)
        pts = [p0, (p0[0] + (p1[0] - p0[0]) * k1, p0[1] + (p1[1] - p0[1]) * k1)]
        if ci * (L1 + L2) > L1:
            k2 = (ci * (L1 + L2) - L1) / L2
            pts.append((p1[0] + (p2[0] - p1[0]) * k2, p1[1] + (p2[1] - p1[1]) * k2))
        gfx.line(c, pts, 8, (0.1, 0.65, 0.3))
    for kk in (-60, 0, 60):
        gfx.line(c, [(kk, -170), (kk, -135)], 8, (0.3, 0.3, 0.32))
    c.restore()
    # página velha (toda riscada) a virar para cima
    if fl < 1:
        c.save(); c.translate(x, y - 150 * s); c.scale(1, 1 - 2 * fl if fl < 0.5 else -(2 * fl - 1)); c.translate(-x, -(y - 150 * s))
        if fl < 0.5:
            props.calendar(c, x, y, s, crossed=20)
        else:
            c.save(); c.translate(x, y); c.scale(s, s); gfx.rrect(c, -120, -150, 240, 290, 10)
            gfx.fill_stroke(c, (0.75, 0.74, 0.7), 6); c.restore()
        c.restore()
    return ci


def shot_e(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.05 * ease((t - T_E) / (DUR - T_E))
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    cena2.night_wall(c)
    ci = calendar_flip(c, t, 620, 500, 1.6)
    # a lista volta para a parede (direita)
    k = ease_out((t - T_LIST[0]) / (T_LIST[1] - T_LIST[0]))
    if t >= T_LIST[0] - 0.3:
        off = (1 - k) * 700
        cena2.draw_paper_on(c, 1330, 520 + off, 0.62, 0.035 + 0.4 * (1 - k), [1] * 5)
        if t > T_LIST[1] + 0.2:
            for (tx, ty, ang) in ((1160, 270, -0.6), (1505, 285, 0.5)):
                c.save(); c.translate(tx, ty); c.rotate(ang); c.rectangle(-60, -18, 120, 36)
                c.set_source_rgba(0.95, 0.93, 0.8, 0.55); c.fill(); c.restore()
    # mão: cola a lista → vira a folha → desenha o círculo (sempre ligada ao braço)
    if t < T_LIST[1] + 0.4:
        hk = fade_alpha(t, T_LIST[0] - 0.3, T_LIST[1] + 0.3, 0.2)
        hx, hy = 1350, 560 + (1 - hk) * 600
        hero.sleeve(c, [(hx + 120, hy + 600), (hx + 60, hy + 260), (hx, hy + 80)], 110)
        hands.hand(c, hx, hy + 30, 0.1, 2.6, "open", 1)
    elif t < T_FLIP[1] + 0.3:
        fl = ease((t - T_FLIP[0]) / (T_FLIP[1] - T_FLIP[0]))
        hx, hy = 660 + 40 * fl, 720 - 520 * fl
        hk = fade_alpha(t, T_FLIP[0] - 0.4, T_FLIP[1] + 0.3, 0.3)
        hy += (1 - hk) * 500
        hero.sleeve(c, [(hx + 300, hy + 700), (hx + 180, hy + 380), (hx + 40, hy + 120)], 110)
        hands.hand(c, hx, hy + 60, -0.3, 2.6, "relaxed", 1)
    else:
        hk = fade_alpha(t, T_CIRCLE[0] - 0.4, T_CIRCLE[1] + 0.4, 0.3)
        if hk > 0:
            if ci < 0.35:
                q = ci / 0.35; px_, py_ = -110 + 10 * q, -62 + 14 * q
            else:
                q = (ci - 0.35) / 0.65; px_, py_ = -100 + 22 * q, -48 - 30 * q
            tx, ty = 620 + px_ * 1.6, 500 + py_ * 1.6
            ty += (1 - hk) * 600
            hero.sleeve(c, [(tx + 420, ty + 700), (tx + 260, ty + 380), (tx + 120, ty + 200)], 120)
            gfx.line(c, [(tx, ty), (tx + 90, ty + 150)], 26, INK)
            gfx.line(c, [(tx + 2, ty + 4), (tx + 88, ty + 146)], 18, (0.15, 0.6, 0.3))
            hands.hand(c, tx + 80, ty + 140, -0.55, 2.4, "pen", 1)
    gfx.composite(c, cena2.light_layer([(1800, 100, 1300, DAWN, 0.3)], 30), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.86, 12, 0.3)
    gfx.grade(s, grain=5, vignette=0.55, seed=int(t * FPS))
    # contador: MONDAY 51 riscado → DAY 1
    if t < T_DAY1:
        gfx.label(c, "MONDAY  51", 120, 110, 30, (1, 1, 1, 0.8), spacing=5)
        st = ease((t - (T_FLIP[1])) / 0.4)
        if st > 0:
            gfx.line(c, [(112, 100), (112 + 250 * st, 100)], 4, (0.92, 0.2, 0.15))
    else:
        a = ease((t - T_DAY1) / 0.4)
        gfx.label(c, "DAY  1", 120, 110, 34, (0.6, 1.0, 0.7, a), spacing=6)
    a = fade_alpha(t, T_NOW, DUR + 1, 0.5)
    if a > 0:
        c.select_font_face("Inter Light"); c.set_font_size(120)
        e = c.text_extents("Now.")
        gfx.label(c, "Now.", W / 2, 1000, 110, (1, 1, 1, a), align="center")
    return s


def _frame(t):
    if t < T_B:
        return shot_a(t)
    if t < T_C:
        return shot_b(t)
    if t < T_D:
        return shot_c(t)
    if t < T_E:
        return shot_d(t)
    return shot_e(t)



def frame(t):
    """Frame da cena + texto da cabeça (pensamentos e voz interior)."""
    return thoughts.draw(_frame(t), t, pensamentos.CENA6)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == "still":
        print(still(frame, [3.5, 6.8, 9.95, 16.3, 18.8, 21.0, 24.1, 28.5], os.path.join(out, "cena6_stills.jpg")))
        sys.exit()
    wav = os.path.join(out, "cena6.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "cena6_som.py"), wav], check=True)
    print(render(frame, DUR, os.path.join(out, "cena6.mp4"), wav, fade=(0.0, 0.0)))
