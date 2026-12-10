"""LF001 · cena 7 — final (15 s): ata os ténis de madrugada e sai pela porta para a luz.

Planos: A grande plano do ténis, as mãos apertam os atacadores e fazem o laço (0–6) ·
B porta de casa: silhueta de costas, a porta abre, luz dourada, ele avança; "You don't need a fresh start." /
"You need a first step."; a luz enche o ecrã e fade a preto (6–15). Sem loop: final conclusivo.
Uso: python3 ep001_stop/cena7.py <pasta> [still]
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
from lib import gfx, hero, hands  # noqa: E402
from lib.gfx import INK  # noqa: E402
from lib.render import W, H, FPS, ease, ease_out, fade_alpha, render, still  # noqa: E402
import cena2  # noqa: E402

gfx.ensure_fonts()
DUR = 15.0
T_B = 6.0
T_PULL, T_LOOP, T_TIGHT = (0.8, 1.8), (2.0, 3.6), (3.8, 4.6)
T_OPEN = (6.8, 8.2)
T_STEP = 8.4
GOLD = (1.0, 0.78, 0.45)


# ------------------------------------------------------------------------ A: atacadores
EYELETS = [(-95, -150), (-62, -128), (-28, -106), (6, -86), (40, -68)]  # ao longo do peito do pé (coords do ténis)
KNOT = (-112, -168)


def shoe_side(c, x, y, s):
    """Ténis de perfil: calcanhar à esquerda, biqueira à direita, gola alta, peito do pé inclinado com olhais."""
    c.save(); c.translate(x, y); c.scale(s, s)
    # corpo
    gfx.smooth(c, [(-250, 30), (-260, -60), (-230, -150), (-170, -190), (-120, -180), (-80, -140), (0, -96), (110, -60),
                   (220, -30), (275, 5), (270, 40)])
    gfx.fill_stroke(c, gfx.lin(c, 0, -190, 0, 40, [(0, (0.98, 0.98, 0.99)), (1, (0.8, 0.8, 0.84))]), 7)
    # língua a sair da gola
    gfx.smooth(c, [(-170, -186), (-150, -230), (-100, -228), (-86, -178)])
    gfx.fill_stroke(c, (0.93, 0.93, 0.95), 5)
    # biqueira e contraforte
    gfx.smooth(c, [(150, -44), (240, -24), (272, 8), (200, 10)])
    gfx.fill_stroke(c, (0.9, 0.9, 0.92), 4)
    gfx.smooth(c, [(-255, -20), (-245, -120), (-190, -60), (-200, 10)])
    gfx.fill_stroke(c, (0.88, 0.88, 0.9), 4)
    # risca laranja (marca)
    c.move_to(-170, -20); c.curve_to(-60, -40, 40, -40, 150, -8)
    c.set_line_width(14); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgb(*hero.ACCENT); c.stroke()
    # sola
    gfx.rrect(c, -272, 22, 560, 44, 20); gfx.fill_stroke(c, (0.93, 0.93, 0.95), 7)
    gfx.line(c, [(-255, 46), (272, 46)], 8, hero.ACCENT)
    # olhais + atacadores cruzados
    for k, (ex, ey) in enumerate(EYELETS):
        c.arc(ex, ey, 7, 0, 2 * math.pi); gfx.fill_stroke(c, (0.3, 0.3, 0.33), 2.5)
    for k in range(len(EYELETS) - 1):
        (x0, y0), (x1, y1) = EYELETS[k], EYELETS[k + 1]
        gfx.line(c, [(x0 + 4, y0 - 6), (x1 - 4, y1 - 10)], 9, (0.97, 0.97, 0.98))
        gfx.line(c, [(x0 + 4, y0 - 6), (x1 - 4, y1 - 10)], 2, (0.6, 0.6, 0.65, 0.6))
    c.restore()


def shot_a(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.06 * ease(t / T_B)
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    # chão de madeira com luz quente a entrar
    c.set_source(gfx.lin(c, 0, 0, 0, H, [(0, (0.3, 0.2, 0.14)), (1, (0.18, 0.12, 0.08))])); c.paint()
    for k in range(9):
        gfx.line(c, [(0, k * 130 + 40), (W, k * 130 + 60)], 3, (0, 0, 0, 0.25))
    for k in range(5):  # faixas de luz da janela no chão
        c.save(); c.translate(200 + k * 210, 0); c.rotate(0.35)
        c.rectangle(0, -200, 90, 1600); c.set_source_rgba(*GOLD, 0.06); c.fill(); c.restore()
    sx, sy, ss = 900, 720, 1.5
    sh = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); g = cairo.Context(sh)
    g.save(); g.translate(sx, sy + 100); g.scale(1, 0.12); g.arc(0, 0, 440, 0, 2 * math.pi); g.restore()
    g.set_source_rgba(0, 0, 0, 0.55); g.fill()
    gfx.composite(c, gfx.blur_layer(sh, 16))
    # tornozelo (calça) a entrar no ténis
    gfx.line(c, [(sx - 190 * ss, sy - 150 * ss), (sx - 230, -100)], 190, INK)
    gfx.line(c, [(sx - 190 * ss, sy - 150 * ss), (sx - 230, -100)], 176, hero.PANTS)
    shoe_side(c, sx, sy, ss)
    # atacadores: cruzados no peito do pé + as duas pontas nas mãos
    pull = ease((t - T_PULL[0]) / (T_PULL[1] - T_PULL[0]))
    loop = ease((t - T_LOOP[0]) / (T_LOOP[1] - T_LOOP[0]))
    tight = ease((t - T_TIGHT[0]) / (T_TIGHT[1] - T_TIGHT[0]))
    knot = (sx + KNOT[0] * ss, sy + KNOT[1] * ss)
    gfx.line(c, [(sx + EYELETS[0][0] * ss, sy + EYELETS[0][1] * ss), knot], 9, (0.95, 0.95, 0.96))
    lift = 60 + 120 * pull - 60 * tight
    L_hand = (knot[0] - 180 + 60 * loop, knot[1] - lift - 40 * loop)
    R_hand = (knot[0] + 200 - 70 * loop, knot[1] - lift - 20 * loop)
    for hp in (L_hand, R_hand):
        gfx.line(c, [knot, ((knot[0] + hp[0]) / 2, (knot[1] + hp[1]) / 2 + 30 * (1 - pull)), hp], 9, (0.95, 0.95, 0.96))
    if loop > 0.05:  # as duas "orelhas" do laço a crescer
        for sgn in (-1, 1):
            r = 50 * loop * (1 - 0.35 * tight)
            c.save(); c.translate(knot[0] + sgn * r * 0.9, knot[1] - r * 0.4); c.rotate(sgn * 0.5); c.scale(1, 0.55)
            c.arc(0, 0, r, 0, 2 * math.pi); c.restore()
            c.set_line_width(9); c.set_source_rgb(0.95, 0.95, 0.96); c.stroke()
        c.arc(knot[0], knot[1], 10, 0, 2 * math.pi); gfx.fill_stroke(c, (0.95, 0.95, 0.96), 3)
    # mãos (com mangas a descer de cima) a segurar as pontas
    for hp, side, sx_off in ((L_hand, -1, -380), (R_hand, 1, 420)):
        hero.sleeve(c, [(hp[0] + sx_off, -120), (hp[0] + sx_off * 0.45, hp[1] - 220), (hp[0] + side * 10, hp[1] - 60)], 120)
        hands.hand(c, hp[0], hp[1] - 10, side * 0.4 + math.pi, 2.6, "pen", side)
    gfx.composite(c, cena2.light_layer([(1600, 100, 1200, GOLD, 0.28)], 30), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.85, 12, 0.35)
    gfx.grade(s, grain=5, vignette=0.6, seed=int(t * FPS))
    gfx.label(c, "5:02 AM", 120, 110, 28, (1, 1, 1, 0.7 * fade_alpha(t, 0.3, T_B - 0.3, 0.3)), spacing=5)
    return s


# ------------------------------------------------------------------------ B: a porta abre para a luz
def silhouette(c, x, y, s, step):
    """Silhueta de costas (contraluz): cabelo, capuz caído, ombros, braços, pernas."""
    c.save(); c.translate(x, y); c.scale(s, s)
    col = (0.03, 0.025, 0.03)
    swing = math.sin(step * math.pi * 2) * 0.25
    for sx in (-1, 1):  # pernas
        gfx.line(c, [(sx * 45, 300), (sx * 50 + sx * 30 * swing, 560)], 80, col)
    gfx.smooth(c, [(-150, 60), (-120, 0), (120, 0), (150, 60), (130, 320), (-130, 320)])
    c.set_source_rgb(*col); c.fill()
    for sx in (-1, 1):  # braços
        gfx.line(c, [(sx * 130, 40), (sx * 160, 180), (sx * 150 - sx * 20 * swing, 300)], 62, col)
    c.save(); c.translate(0, -40); c.scale(1.2, 0.6); c.arc(0, 0, 90, 0, 2 * math.pi); c.restore()
    c.set_source_rgb(*col); c.fill()  # capuz
    c.arc(0, -120, 102, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()  # cabeça
    pts = []
    for k in range(15):  # cabelo espetado (recorte)
        a = math.pi * (1.0 + k / 14)
        r = 118 if k % 2 else 103
        pts.append((math.cos(a) * r, -120 + math.sin(a) * r))
    gfx.smooth(c, pts + [(100, -110), (-100, -110)])
    c.set_source_rgb(*col); c.fill()
    for sx in (-1, 1):  # orelhas
        c.save(); c.translate(sx * 100, -110); c.scale(0.7, 1.1); c.arc(0, 0, 20, 0, 2 * math.pi); c.restore(); c.fill()
    c.restore()


def shot_b(t):
    s, c = gfx.surface(W, H)
    op = ease((t - T_OPEN[0]) / (T_OPEN[1] - T_OPEN[0]))
    walk = ease((t - T_STEP) / (DUR - T_STEP - 1.0))
    z = 1.0 + 0.12 * ease((t - T_B) / (DUR - T_B))
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    # hall escuro: parede, rodapé, chão
    c.set_source(gfx.lin(c, 0, 0, 0, H, [(0, (0.06, 0.06, 0.08)), (1, (0.1, 0.09, 0.1))])); c.paint()
    c.rectangle(0, 900, W, H - 900); c.set_source(gfx.lin(c, 0, 900, 0, H, [(0, (0.14, 0.1, 0.08)), (1, (0.22, 0.15, 0.1))])); c.fill()
    gfx.line(c, [(0, 900), (W, 900)], 5, INK)
    # vão da porta: luz da rua (céu ao nascer do sol, sol baixo) a aparecer quando a porta abre
    dx, dy, dw, dh = 720, 140, 480, 760
    c.save(); c.rectangle(dx, dy, dw, dh); c.clip()
    c.set_source(gfx.lin(c, 0, dy, 0, dy + dh, [(0, (1.0, 0.72, 0.45)), (0.7, (1.0, 0.88, 0.65)), (1, (0.95, 0.8, 0.6))])); c.paint()
    gfx.glow_spot(c, dx + dw / 2, dy + dh * 0.62, 260, (1, 1, 0.9), 0.95)
    rnd = random.Random(3)
    for k in range(6):  # prédios ao longe em contraluz
        bh = rnd.uniform(80, 200)
        c.rectangle(dx + k * 85, dy + dh * 0.62 - bh * 0.4, 70, bh); c.set_source_rgba(0.85, 0.55, 0.4, 0.35); c.fill()
    # a porta (folha) a rodar para fora: estreita-se até à dobradiça (esquerda)
    leaf_w = dw * (1 - op * 0.88)
    c.rectangle(dx, dy, leaf_w, dh)
    c.set_source(gfx.lin(c, dx, 0, dx + leaf_w, 0, [(0, (0.2, 0.14, 0.1)), (1, (0.3, 0.21, 0.15))])); c.fill()
    if leaf_w > 40:
        gfx.rrect(c, dx + leaf_w - 50, dy + dh / 2 - 8, 30 * (leaf_w / dw) + 6, 16, 6); gfx.fill_stroke(c, (0.8, 0.7, 0.4), 3)
    c.restore()
    c.rectangle(dx - 22, dy - 22, dw + 44, dh + 22); c.set_line_width(26); c.set_source_rgb(0.16, 0.12, 0.1); c.stroke()
    # luz a entrar no chão (trapézio) + raios + pó
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); g = cairo.Context(L)
    g.move_to(dx + dw * (1 - op * 0.88) * 0, dy + dh); g.line_to(dx + dw, dy + dh); g.line_to(dx + dw + 520, H); g.line_to(dx - 520, H); g.close_path()
    g.set_source_rgba(*GOLD, 0.45 * op); g.fill()
    for k in range(7):
        ang = -0.6 + k * 0.2
        g.move_to(dx + dw / 2, dy + dh * 0.55); g.line_to(dx + dw / 2 + math.sin(ang) * 2200, dy + dh * 0.55 + math.cos(ang) * 2200)
        g.line_to(dx + dw / 2 + math.sin(ang + 0.07) * 2200, dy + dh * 0.55 + math.cos(ang + 0.07) * 2200); g.close_path()
        g.set_source_rgba(*GOLD, 0.05 * op); g.fill()
    gfx.composite(c, gfx.blur_layer(L, 16), cairo.OPERATOR_ADD)
    for k in range(40):
        px = dx - 200 + (rnd.uniform(0, dw + 400) + t * 12) % (dw + 400)
        py = dy + (rnd.uniform(0, H - dy) - t * 20) % (H - dy)
        c.arc(px, py, rnd.uniform(1.5, 3), 0, 2 * math.pi); c.set_source_rgba(1, 0.9, 0.7, 0.5 * op); c.fill()
    # silhueta de costas: começa à frente da porta, mão no puxador, e avança para a luz (fica mais pequena)
    sx = 960 + 40 * (1 - walk)
    sy = 560 - 60 * walk
    ss = 1.05 - 0.55 * walk
    silhouette(c, sx, sy, ss, (t - T_STEP) * 0.9 if t > T_STEP else 0)
    c.identity_matrix()
    gfx.bloom(s, 0.75, 22, 0.7)
    gfx.grade(s, grain=5, vignette=0.55, seed=int(t * FPS))
    # a luz enche o ecrã no fim
    wh = ease((t - (DUR - 2.2)) / 1.4)
    if wh > 0:
        c.set_source_rgba(1, 0.92, 0.78, wh * 0.95); c.paint()
    for txt, t0, y in (("You don't need a fresh start.", 9.2, 140), ("You need a first step.", 10.8, 220)):
        a = fade_alpha(t, t0, DUR - 1.6, 0.6)
        if a > 0:
            for o in (4, 2):
                gfx.label(c, txt, W / 2 + o, y + o, 62, (0, 0, 0, 0.45 * a), align="center")
            gfx.label(c, txt, W / 2, y, 62, (1, 1, 1, a), align="center")
    return s


def _frame(t):
    return shot_a(t) if t < T_B else shot_b(t)



def frame(t):
    """Frame da cena + texto da cabeça (pensamentos e voz interior)."""
    return thoughts.draw(_frame(t), t, pensamentos.CENA7)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == "still":
        print(still(frame, [1.5, 3.2, 5.0, 7.4, 11.5, 13.6], os.path.join(out, "cena7_stills.jpg")))
        sys.exit()
    wav = os.path.join(out, "cena7.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "cena7_som.py"), wav], check=True)
    print(render(frame, DUR, os.path.join(out, "cena7.mp4"), wav, fade=(0.0, 0.8)))
