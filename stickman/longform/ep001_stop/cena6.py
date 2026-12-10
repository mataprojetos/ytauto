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
    s, c = gfx.surface(W, H)
    u = (t - T_B) / (T_C - T_B)
    c.set_source(gfx.lin(c, 0, 0, 0, H, [(0, (0.08, 0.09, 0.13)), (1, (0.04, 0.04, 0.06))])); c.paint()
    c.rectangle(0, 820, W, H - 820)
    c.set_source(gfx.lin(c, 0, 820, 0, H, [(0, (0.3, 0.21, 0.15)), (1, (0.18, 0.12, 0.08))])); c.fill()
    gfx.line(c, [(0, 822), (W, 822)], 6, INK)
    # copo (transparente) com a água a subir
    gx, gy, gw, gh = 900, 470, 230, 360
    level = ease((t - (T_B + 0.9)) / 2.6)
    c.save()
    c.move_to(gx, gy); c.line_to(gx + gw, gy); c.line_to(gx + gw - 22, gy + gh); c.line_to(gx + 22, gy + gh); c.close_path()
    c.clip_preserve()
    c.set_source_rgba(0.75, 0.85, 1.0, 0.10); c.fill()
    wl = gy + gh - (gh - 40) * level
    c.rectangle(gx, wl, gw, gh); c.set_source(gfx.lin(c, 0, wl, 0, gy + gh, [(0, (0.55, 0.75, 1.0, 0.55)), (1, (0.35, 0.55, 0.9, 0.7))])); c.fill()
    for k in range(6):  # bolhas
        bx = gx + 40 + (k * 37) % (gw - 80)
        by = wl + 20 + ((t * 120 + k * 50) % max(1, gy + gh - wl - 20))
        if by < gy + gh - 5 and level > 0.05:
            c.arc(bx, by, 4, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.5); c.fill()
    c.restore()
    c.move_to(gx, gy); c.line_to(gx + gw, gy); c.line_to(gx + gw - 22, gy + gh); c.line_to(gx + 22, gy + gh); c.close_path()
    c.set_line_width(6); c.set_source_rgba(0.85, 0.9, 1.0, 0.9); c.stroke()
    gfx.line(c, [(gx + 30, gy + 30), (gx + 44, gy + gh - 40)], 8, (1, 1, 1, 0.25))
    # garrafa a verter (entra pela direita), jacto de água
    tilt = ease((t - (T_B + 0.4)) / 0.5) * (1 - ease((t - (T_C - 0.8)) / 0.5))
    c.save(); c.translate(1330, 300); c.rotate(-1.1 * tilt - 0.2)
    gfx.rrect(c, -55, -60, 110, 300, 30); gfx.fill_stroke(c, (0.6, 0.78, 0.95, 0.85), 6)
    gfx.rrect(c, -22, -110, 44, 60, 8); gfx.fill_stroke(c, (0.25, 0.45, 0.85), 5)
    gfx.rrect(c, -55, 40, 110, 70, 6); c.set_source_rgba(1, 1, 1, 0.5); c.fill()
    c.restore()
    mouth = (1330 + math.sin(-1.1 * tilt - 0.2) * -110 * -1, 300 - math.cos(1.1 * tilt + 0.2) * 110)
    if level < 0.98 and tilt > 0.6:
        wob = [(mouth[0] - k * 18 + 6 * math.sin(t * 30 + k), mouth[1] + k * 26) for k in range(int((wl - mouth[1]) / 26) + 1)]
        if len(wob) > 1:
            gfx.line(c, wob, 16, (0.55, 0.75, 1.0, 0.75))
    # mão a segurar a garrafa (com manga) e mão a segurar o copo (com manga)
    hero.sleeve(c, [(1900, 700), (1650, 520), (1440, 420)], 120)
    hands.hand(c, 1400, 380, -1.9 - 0.8 * tilt, 3.2, "grip", 1)
    hero.sleeve(c, [(300, 1200), (560, 900), (820, 700)], 120)
    hands.hand(c, 880, 660, 1.4, 3.2, "grip", -1)
    c.identity_matrix()
    gfx.composite(c, cena2.light_layer([(300, 200, 900, (0.6, 0.7, 1.0), 0.18)], 26), cairo.OPERATOR_ADD)
    gfx.bloom(s, 0.85, 12, 0.3)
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


def shot_c(t):
    s, c = gfx.surface(W, H)
    c.set_source(gfx.lin(c, 0, 0, 0, H, [(0, (0.07, 0.08, 0.11)), (1, (0.1, 0.1, 0.13))])); c.paint()
    # chão em perspetiva (câmara à frente, um pouco acima): o corpo foge para trás até ao horizonte
    hy = 250
    c.rectangle(0, hy, W, H - hy)
    c.set_source(gfx.lin(c, 0, hy, 0, H, [(0, (0.1, 0.07, 0.06)), (1, (0.28, 0.18, 0.13))])); c.fill()
    for k in range(-14, 15):
        gfx.line(c, [(960 + k * 30, hy), (960 + k * 260, H + 50)], 3, (0, 0, 0, 0.3))
    for y in (330, 450, 640, 900):
        gfx.line(c, [(0, y), (W, y)], 2, (0, 0, 0, 0.18))
    gfx.line(c, [(0, hy), (W, hy)], 4, (0.05, 0.05, 0.06))
    d = pushup_depth(t)
    k_rep = sum(1 for r in REPS if t >= r)
    tired = max(0, k_rep - 6) / 4
    shake = (3 + 4 * tired) * math.sin(t * 60) * (k_rep >= 7) * (d > 0.2)
    cx = 960 + shake
    head_y = 560 + 150 * d
    sh_y = head_y + 150
    hip_y = 330 + 40 * d
    # sombra do corpo no chão
    sh = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); g = cairo.Context(sh)
    g.move_to(cx - 260, 960); g.line_to(cx + 260, 960); g.line_to(cx + 60, hy + 40); g.line_to(cx - 60, hy + 40); g.close_path()
    g.set_source_rgba(0, 0, 0, 0.45 - 0.15 * d); g.fill()
    gfx.composite(c, gfx.blur_layer(sh, 20))
    # pernas (calças) até aos ténis, lá atrás
    for sx in (-1, 1):
        gfx.line(c, [(cx + sx * 55, hip_y + 30), (cx + sx * 34, hy + 22)], 44, INK)
        gfx.line(c, [(cx + sx * 55, hip_y + 30), (cx + sx * 34, hy + 22)], 36, hero.PANTS)
        c.save(); c.translate(cx + sx * 32, hy + 16); c.scale(1, 0.6); c.arc(0, 0, 20, 0, 2 * math.pi); c.restore()
        gfx.fill_stroke(c, (0.62, 0.62, 0.66), 3)
    # costas (camisola) dos ombros até à anca, com o capuz caído
    gfx.smooth(c, [(cx - 185, sh_y - 40), (cx + 185, sh_y - 40), (cx + 100, hip_y + 40), (cx - 100, hip_y + 40)])
    gfx.fill_stroke(c, gfx.lin(c, 0, hip_y, 0, sh_y, [(0, hero.HOOD_SH), (1, hero.HOOD)]), 6)
    c.save(); c.translate(cx, sh_y - 110); c.scale(1, 0.55); c.arc(0, 0, 100, 0, 2 * math.pi); c.restore()
    gfx.fill_stroke(c, hero.HOOD_SH, 5)
    gfx.smooth(c, [(cx - 110, hip_y + 40), (cx + 110, hip_y + 40), (cx + 100, hip_y + 75), (cx - 100, hip_y + 75)])
    gfx.fill_stroke(c, hero.PANTS, 5)  # cós das calças
    # braços: ombros → cotovelos (abrem quando desce) → mãos no chão
    for sx in (-1, 1):
        S = (cx + sx * 150, sh_y)
        T = (960 + sx * 260, 900)
        M = ((S[0] + T[0]) / 2, (S[1] + T[1]) / 2)
        E = (M[0] + sx * 110 * d, M[1] - 30 * d)
        hero.sleeve(c, [S, E, (T[0] - sx * 6, T[1] - 30)], 84)
        hands.hand(c, T[0], T[1] + 6, sx * 0.25 + math.pi, 2.6, "open", -sx, view="back")
    # cabeça com cara de esforço; suor nas últimas
    sweat = [(86, -46)] + ([(-80, -20)] if k_rep >= 5 else []) + ([(70, 30)] if k_rep >= 8 else [])
    mood = dict(eye_open=0.85 - 0.6 * d * (k_rep >= 7), brow="angry", mouth="grit" if d > 0.3 or k_rep >= 7 else "flat",
                bags=0.6, look=(0, 0), sweat=sweat)
    c.save(); c.translate(cx, head_y); c.scale(1.5, 1.5)
    hero.head(c, mood, light_dir=(0.0, -0.8))
    c.restore()
    gfx.composite(c, cena2.light_layer([(960, 300, 900, (0.55, 0.65, 0.95), 0.12)], 26), cairo.OPERATOR_ADD)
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
    if ci > 0:
        c.new_path(); c.arc(-96, -60, 22, -math.pi / 2, -math.pi / 2 + 2 * math.pi * ci)
        c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgb(0.1, 0.65, 0.3); c.stroke()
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
            a = -math.pi / 2 + 2 * math.pi * ci
            tx, ty = 620 - 96 * 1.6 + math.cos(a) * 22 * 1.6, 500 - 60 * 1.6 + math.sin(a) * 22 * 1.6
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


def frame(t):
    if t < T_B:
        return shot_a(t)
    if t < T_C:
        return shot_b(t)
    if t < T_D:
        return shot_c(t)
    if t < T_E:
        return shot_d(t)
    return shot_e(t)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == "still":
        print(still(frame, [3.5, 6.8, 9.95, 16.3, 18.8, 21.0, 24.1, 28.5], os.path.join(out, "cena6_stills.jpg")))
        sys.exit()
    wav = os.path.join(out, "cena6.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "cena6_som.py"), wav], check=True)
    print(render(frame, DUR, os.path.join(out, "cena6.mp4"), wav, fade=(0.0, 0.0)))
