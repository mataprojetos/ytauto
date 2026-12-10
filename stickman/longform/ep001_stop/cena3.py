"""LF001 · cena 3 "II. MONDAY" (25 s): o alarme toca, snooze, scroll na cama, o reflexo fala, mais um X.

Planos: A dorme e o alarme toca (0–4,5) · B telemóvel na mesa de cabeceira, a mão carrega em Snooze (4,5–8) ·
C deitado a fazer scroll, as horas passam 6:01→6:47 (8–14) · D o ecrã apaga e o reflexo fala (14–20) ·
E a lista descolada na parede e um X novo no calendário (20–25).
Uso: python3 ep001_stop/cena3.py <pasta> [still]
"""
import math
import os
import subprocess
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from lib import gfx, hero, props  # noqa: E402
from lib.gfx import INK  # noqa: E402
from lib.render import W, H, FPS, ease, ease_out, fade_alpha, blinks, render, still  # noqa: E402
import cena2  # noqa: E402  (folha da lista, parede, luzes)

gfx.ensure_fonts()
DUR = 25.0
DAWN = (0.45, 0.58, 0.9)
T_B, T_C, T_D, T_E = 4.5, 8.0, 14.0, 20.0
T_RING = 0.8
T_TAP = 6.6
FLICKS = [8.9, 9.8, 10.6, 11.3, 12.0, 12.6, 13.2]
T_OFF = 14.0
T_REFL, T_SMIRK = 15.0, 16.3
T_MARK = (21.2, 22.4)


def scroll_at(t):
    return sum(ease((t - f) / 0.3) for f in FLICKS)


def label_chapter(c, t, a0, a1):
    a = fade_alpha(t, a0, a1, 0.3)
    if a > 0:
        gfx.label(c, "II.  MONDAY", 120, 110, 32, (0.92, 0.92, 0.95, 0.9 * a), spacing=6)
        gfx.label(c, "6:00 AM", 120, 154, 24, (0.92, 0.92, 0.95, 0.55 * a), spacing=5)


def bed_top(c, t, mood, light=None, glow=None, hands=None):
    """Cama vista de cima (como no fim da cena 2), luz fria da madrugada."""
    c.set_source_rgb(0.5, 0.52, 0.6)
    c.paint()
    gfx.rrect(c, 520, 120, 880, 420, 90)
    gfx.fill_stroke(c, gfx.rad(c, 960, 300, 600, [(0, (0.92, 0.93, 0.98)), (1, (0.62, 0.65, 0.75))]), 6)
    breathe = math.sin(2 * math.pi * t / 4.6)
    c.save(); c.translate(960, 400); c.rotate(0.06); c.scale(1.55, 1.55)
    hero.head(c, mood, light_dir=(0.5, -0.4), glow=glow)
    c.restore()
    props.blanket(c, [(-80, 1200), (-80, 600), (500, 560), (960, 600 + 6 * breathe), (1420, 560), (2000, 600), (2000, 1200)],
                  base=(0.2, 0.24, 0.42), folds=[[(600, 700), (760, 660), (900, 720)], [(1100, 760), (1280, 700), (1400, 760)],
                                                 [(300, 900), (500, 860)], [(1500, 950), (1700, 900)]])
    if hands:
        hands(c)


def night_tint(c, k=0.45):
    c.set_source_rgba(0.03, 0.05, 0.12, k)
    c.paint()


# ------------------------------------------------------------------------ A: dorme, o alarme toca
def shot_a(t):
    s, c = gfx.surface(W, H)
    ring = t > T_RING
    shake = 5 * math.sin(t * 40) * ring * ease((t - T_RING) / 0.4)
    mood = dict(eye_open=0.05, brow="angry" if ring else "neutral", mouth="frown" if ring else "flat", bags=0.6, look=(0, 0))
    c.translate(0, 0)
    bed_top(c, t, mood)
    # luz do ecrã do telemóvel a piscar na cara (fora de campo, à direita)
    night_tint(c, 0.5)
    if ring:
        pulse = 0.5 + 0.5 * math.sin((t - T_RING) * 2 * math.pi * 1.2)
        gfx.composite(c, cena2.light_layer([(1650, 380, 700, (0.9, 0.9, 1.0), 0.22 + 0.15 * pulse)], 30), cairo.OPERATOR_ADD)
    gfx.bloom(s, 0.85, 14, 0.35)
    gfx.grade(s, grain=6, vignette=0.65, seed=int(t * FPS))
    if shake:
        tmp, tc = gfx.surface(W, H); tc.set_source_surface(s, shake * 0.3, 0); tc.paint(); s, c = tmp, tc
    label_chapter(c, t, 0.2, 4.0)
    return s


# ------------------------------------------------------------------------ B: Snooze
def alarm_ring_ui(c, t, x, y, w, h):
    gfx.rrect(c, x, y, w, h, 26)
    c.set_source(gfx.lin(c, 0, y, 0, y + h, [(0, (0.12, 0.14, 0.22)), (1, (0.05, 0.05, 0.09))]))
    c.fill()
    snoozed = t > T_TAP + 0.1
    c.select_font_face("Inter Light"); c.set_font_size(30); c.set_source_rgba(1, 1, 1, 0.7)
    e = c.text_extents("Alarm"); c.move_to(x + w / 2 - e.x_advance / 2, y + 110); c.show_text("Alarm")
    c.set_font_size(150); c.set_source_rgb(1, 1, 1)
    e = c.text_extents("6:00"); c.move_to(x + w / 2 - e.x_advance / 2, y + 280); c.show_text("6:00")
    if not snoozed:
        press = 1 - 0.08 * fade_alpha(t, T_TAP - 0.08, T_TAP + 0.05, 0.05)
        c.save(); c.translate(x + w / 2, y + h - 300); c.scale(press, press)
        gfx.rrect(c, -150, -55, 300, 110, 55); c.set_source_rgb(1.0, 0.6, 0.2); c.fill()
        c.set_font_size(42); c.set_source_rgb(1, 1, 1); e = c.text_extents("Snooze")
        c.move_to(-e.x_advance / 2, 15); c.show_text("Snooze"); c.restore()
        gfx.rrect(c, x + w / 2 - 110, y + h - 190, 220, 80, 40); c.set_source_rgba(1, 1, 1, 0.15); c.fill()
        c.set_font_size(32); c.set_source_rgba(1, 1, 1, 0.8); e = c.text_extents("Stop")
        c.move_to(x + w / 2 - e.x_advance / 2, y + h - 138); c.show_text("Stop")
    else:
        c.set_font_size(30); c.set_source_rgba(1, 1, 1, 0.7)
        e = c.text_extents("Snoozed until 6:09"); c.move_to(x + w / 2 - e.x_advance / 2, y + h - 250)
        c.show_text("Snoozed until 6:09")


def shot_b(t):
    s, c = gfx.surface(W, H)
    c.set_source(gfx.lin(c, 0, 0, 0, H, [(0, (0.16, 0.12, 0.1)), (1, (0.08, 0.06, 0.05))]))
    c.paint()  # tampo da mesa de cabeceira
    for k in range(6):
        gfx.line(c, [(0, 120 + k * 180), (W, 140 + k * 180)], 2, (0, 0, 0, 0.25))
    ringing = t < T_TAP + 0.1
    jx = 6 * math.sin(t * 70) if ringing else 0
    jy = 4 * math.cos(t * 83) if ringing else 0
    # caneca e carregador (adereços)
    c.arc(420, 300, 110, 0, 2 * math.pi); gfx.fill_stroke(c, (0.85, 0.84, 0.8), 6)
    c.arc(420, 300, 82, 0, 2 * math.pi); c.set_source_rgb(0.2, 0.12, 0.07); c.fill()
    gfx.line(c, [(1400, 1100), (1250, 900), (1120, 860)], 10, (0.9, 0.9, 0.9))
    c.save(); c.translate(960 + jx, 520 + jy); c.rotate(-0.08)
    gfx.rrect(c, -250, -470, 500, 940, 74); gfx.fill_stroke(c, (0.08, 0.08, 0.1), 8)
    dim = 1 - 0.75 * ease((t - (T_TAP + 0.8)) / 0.6)
    c.push_group()
    alarm_ring_ui(c, t, -225, -440, 450, 880)
    c.pop_group_to_source(); c.paint_with_alpha(dim)
    c.restore()
    # a mão sai do edredão (esquerda) e carrega em Snooze
    k = fade_alpha(t, 5.4, T_TAP + 0.6, 0.6)
    if k > 0:
        hx, hy = 905 + (1 - k) * -900, 762 + (1 - k) * 160
        hero.sleeve(c, [(hx - 900, hy + 300), (hx - 400, hy + 160), (hx - 70, hy + 60)], 150)
        hero.hand(c, hx, hy, 0.5, 2.8)
    if ringing:
        gfx.composite(c, cena2.light_layer([(960 + jx, 520, 650, (0.85, 0.85, 1.0), 0.28)], 28), cairo.OPERATOR_ADD)
    night_tint(c, 0.25)
    gfx.bloom(s, 0.85, 14, 0.35)
    gfx.grade(s, grain=6, vignette=0.65, seed=int(t * FPS))
    return s


# ------------------------------------------------------------------------ C: scroll na cama, o tempo passa
def shot_c(t):
    s, c = gfx.surface(W, H)
    scr = scroll_at(t)
    light = props.feed_color(scr)
    on = 1 - ease((t - T_OFF) / 0.12)

    def hands(c):
        px, py = 1240, 520
        hero.sleeve(c, [(1150, 650), (1300, 690), (px + 70, py + 120)], 80)
        hero.sleeve(c, [(1050, 640), (1110, 700), (px - 70, py + 130)], 80)
        props.phone(c, px, py, 150, 270, 0.35, on, scr)
        flick = max([math.sin(math.pi * min(1, max(0, (t - f) / 0.3))) for f in FLICKS] + [0])
        hero.hand(c, px + 85, py + 95 - 12 * flick, -0.9, 2.0)
        hero.hand(c, px - 70, py + 110, 1.0, 2.0)

    mood = dict(eye_open=0.45 * blinks(t, [9.4, 12.3]) + 0.03, brow="neutral", mouth="flat", bags=0.9, red=0.5, look=(0.8, 0.5))
    bed_top(c, t, mood, glow=(light, (120, 60), 220, 0.35 * on), hands=hands)
    night_tint(c, 0.45)
    gfx.composite(c, cena2.light_layer([(1240, 520, 520, light, 0.4 * on)], 26), cairo.OPERATOR_ADD)
    gfx.bloom(s, 0.82, 14, 0.4)
    gfx.grade(s, grain=6, vignette=0.65, seed=int(t * FPS))
    # relógio do canto: o tempo a fugir
    u = ease((t - 8.4) / (13.6 - 8.4))
    mins = int(1 + 46 * u)
    gfx.label(c, f"6:{mins:02d} AM", 120, 154, 30, (1, 1, 1, 0.75), spacing=4)
    return s


# ------------------------------------------------------------------------ D: o reflexo
def reflection(t):
    def draw(c):
        a = 0.42 * ease((t - T_REFL) / 1.0)
        if a <= 0:
            return
        smirk = t >= T_SMIRK
        c.save()
        c.push_group()
        c.translate(0, -40)
        c.scale(-1.45, 1.45)
        hero.head(c, dict(eye_open=0.75 if smirk else 0.5, brow="angry" if smirk else "sad",
                          mouth="smirk" if smirk else "flat", bags=1.0, red=0.3),
                  light_dir=(-0.6, -0.4), glow=(DAWN, (-110, -10), 160, 0.3))
        if smirk:
            for sx in (-1, 1):
                c.arc(sx * 38 - 3, 4, 4, 0, 2 * math.pi)
                c.set_source_rgba(1, 0.45, 0.2, 0.9)
                c.fill()
        c.pop_group_to_source()
        c.paint_with_alpha(a)
        c.restore()
        c.set_source_rgba(0.02, 0.03, 0.06, 0.25)
        c.paint()
    return draw


def shot_d(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.1 * ease((t - T_D) / (T_E - T_D))
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    # visto por ele, deitado: o teto escuro atrás do telemóvel
    c.set_source(gfx.rad(c, 400, 200, 1600, [(0, (0.16, 0.2, 0.32)), (1, (0.03, 0.035, 0.06))]))
    c.paint()
    for k in range(5):  # luz da janela no teto (estores)
        c.save(); c.translate(300 + k * 70, 0); c.rotate(0.35)
        c.rectangle(0, -200, 26, 1500); c.set_source_rgba(0.6, 0.7, 1.0, 0.04); c.fill(); c.restore()
    py = 560 + 6 * math.sin(2 * math.pi * t / 4.6)
    hero.sleeve(c, [(380, 1300), (560, 1110), (700, 990)], 170)
    hero.sleeve(c, [(1540, 1300), (1360, 1110), (1220, 990)], 170)
    props.phone(c, 960, py, 430, 800, 0.03, 0.0, 0, reflection=reflection(t))
    c.save(); c.translate(960, py); c.rotate(0.03)
    gfx.rrect(c, -215, -400, 430, 800, 69)
    c.set_line_width(5); c.set_source(gfx.lin(c, -215, 0, 215, 0, [(0, (*DAWN, 0.7)), (1, (*DAWN, 0.0))])); c.stroke()
    c.restore()
    hero.hand(c, 745, py + 330, 1.35, 3.1)
    hero.hand(c, 1175, py + 320, -1.4, 3.1)
    c.identity_matrix()
    gfx.bloom(s, 0.85, 14, 0.3)
    gfx.grade(s, grain=6, vignette=0.7, seed=int(t * FPS))
    for txt, t0, y in (("you're tired.", 16.9, 470), ("start fresh next week.", 18.0, 550)):
        a = fade_alpha(t, t0, T_E + 1, 0.5)
        if a > 0:
            gfx.label(c, txt, 1330, y, 54, (1.0, 0.6, 0.28, a), italic=True)
    return s


# ------------------------------------------------------------------------ E: a lista descola, mais um X
def shot_e(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.05 * ease((t - T_E) / (DUR - T_E))
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    cena2.night_wall(c)
    # a mão risca o 17.º dia
    mk = (t - T_MARK[0]) / (T_MARK[1] - T_MARK[0])
    props.calendar(c, 620, 500, 1.6, crossed=16)
    cx, cy = 620 + (-96 + 1 * 48) * 1.6, 500 + (-60 + 3 * 50) * 1.6  # célula 17 (linha 4, coluna 2)
    tip = None
    if mk > 0:
        for k, (a, b) in enumerate((((-13, -13), (13, 13)), ((13, -13), (-13, 13)))):
            p = min(1, max(0, mk * 2 - k))
            if p > 0:
                x0, y0 = cx + a[0] * 1.6, cy + a[1] * 1.6
                x1, y1 = x0 + (b[0] - a[0]) * 1.6 * p, y0 + (b[1] - a[1]) * 1.6 * p
                gfx.line(c, [(x0, y0), (x1, y1)], 11, (0.92, 0.1, 0.08))
                if p < 1:
                    tip = (x1, y1)
    hm = fade_alpha(t, T_MARK[0] - 0.5, T_MARK[1] + 0.3, 0.3)
    if hm > 0:
        tx, ty = tip if tip else (cx + 20, cy + 20)
        ty += (1 - hm) * 600
        hero.sleeve(c, [(tx + 420, ty + 700), (tx + 260, ty + 380), (tx + 120, ty + 200)], 120)
        gfx.line(c, [(tx, ty), (tx + 90, ty + 150)], 26, INK)
        gfx.line(c, [(tx + 2, ty + 4), (tx + 88, ty + 146)], 18, (0.85, 0.15, 0.12))
        hero.hand(c, tx + 80, ty + 140, -0.55, 2.4, fist=True)
    # a lista meio descolada: a fita da esquerda caiu, a folha pende da direita
    c.save(); c.translate(1500, 300); c.rotate(0.42)
    c.translate(-1500, -300)
    c.save(); c.translate(1330, 560); c.scale(0.62, 0.62); c.translate(-300, -410); cena2.paper(c, [1] * 5); c.restore()
    c.restore()
    c.save(); c.translate(1500, 290); c.rotate(0.5); c.rectangle(-60, -18, 120, 36); c.set_source_rgba(0.95, 0.93, 0.8, 0.55); c.fill(); c.restore()
    gfx.composite(c, cena2.light_layer([(1700, 150, 1200, DAWN, 0.18)], 30), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.86, 12, 0.3)
    gfx.grade(s, grain=6, vignette=0.6, seed=int(t * FPS))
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
        print(still(frame, [0.4, 2.5, 5.5, 7.4, 10.0, 13.5, 18.5, 22.0], os.path.join(out, "cena3_stills.jpg")))
        sys.exit()
    wav = os.path.join(out, "cena3.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "cena3_som.py"), wav], check=True)
    print(render(frame, DUR, os.path.join(out, "cena3.mp4"), wav, fade=(0.0, 0.0)))
