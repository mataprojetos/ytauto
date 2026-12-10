"""LF001 · cena 5 "IV. 4:20 AM" (22 s): fundo do poço.

Planos: A o plano da capa outra vez, calendário todo riscado (0–6,5) · B grande plano do telemóvel: aviso de bateria 1 %,
o ecrã falha e morre (6,5–10), no vidro preto aparece o reflexo — só ele, cansado, sem sorriso — silêncio, e a frase
"Monday was never the problem." (10–22).
Uso: python3 ep001_stop/cena5.py <pasta> [still]
"""
import math
import os
import subprocess
import sys

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from lib import thoughts  # noqa: E402
import pensamentos  # noqa: E402
from lib import gfx, hero, props  # noqa: E402
from lib.props import CLOCK_RED  # noqa: E402
from lib.render import W, H, FPS, ease, ease_out, fade_alpha, render, still  # noqa: E402
import cena1  # noqa: E402

gfx.ensure_fonts()
cena1.CAL_CROSSED = 20
DUR = 22.0
T_B = 6.5
T_WARN = 6.9
T_DIE = 9.3
T_REFL = 10.6
T_TEXT = 15.0


def shot_a(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.06 * ease(t / T_B)
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2 - 30 * ease(t / T_B))
    cena1.bust_world(c, 1.0 + t * 0.9, s)  # mesmo plano da capa e da cena 1 (tempo interno sem a vibração)
    c.identity_matrix()
    gfx.bloom(s, 0.8, 16, 0.5)
    gfx.grade(s, grain=5, vignette=0.65, seed=int(t * FPS))
    a = fade_alpha(t, 0.4, T_B - 0.3, 0.4)
    gfx.label(c, "IV.  4:20 AM", 120, 110, 32, (0.92, 0.92, 0.95, 0.9 * a), spacing=6)
    return s


def battery_ui(c, t, x, y, w, h):
    """Ecrã com o feed escurecido e o aviso de bateria fraca; depois falha e apaga."""
    c.save()
    gfx.rrect(c, x, y, w, h, 40)
    c.clip()
    die = t >= T_DIE
    if not die:
        c.set_source_rgb(0.1, 0.11, 0.15); c.paint()
        for k in range(3):  # feed por trás, escurecido
            gfx.rrect(c, x + 25, y + 30 + k * 260, w - 50, 230, 20)
            c.set_source_rgb(*[v * 0.45 for v in props.FEED[(k + 3) % len(props.FEED)]]); c.fill()
        u = ease_out((t - T_WARN) / 0.25)
        if u > 0:
            c.set_source_rgba(0, 0, 0, 0.45 * u); c.paint()
            mw, mh = w - 60, 300
            mx, my = x + 30, y + h / 2 - mh / 2 + (1 - u) * 40
            gfx.rrect(c, mx, my, mw, mh, 26); c.set_source_rgba(0.2, 0.2, 0.24, 0.97 * u); c.fill()
            # ícone de bateria vazia (vermelho)
            bx, by = mx + mw / 2 - 45, my + 40
            gfx.rrect(c, bx, by, 90, 44, 9); c.set_line_width(5); c.set_source_rgba(1, 1, 1, u); c.stroke()
            gfx.rrect(c, bx + 92, by + 14, 8, 16, 3); c.set_source_rgba(1, 1, 1, u); c.fill()
            blink = 0.5 + 0.5 * math.sin((t - T_WARN) * 9)
            gfx.rrect(c, bx + 7, by + 7, 10, 30, 3); c.set_source_rgba(1, 0.25, 0.2, u * (0.4 + 0.6 * blink)); c.fill()
            c.select_font_face("Inter Light", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(32)
            for txt, yy, sz, al in (("Low Battery", 140, 32, 1.0), ("1% of battery remaining", 185, 24, 0.7)):
                c.set_font_size(sz); e = c.text_extents(txt)
                c.move_to(mx + mw / 2 - e.x_advance / 2, my + yy); c.set_source_rgba(1, 1, 1, u * al); c.show_text(txt)
            gfx.line(c, [(mx, my + 225), (mx + mw, my + 225)], 2, (1, 1, 1, 0.15 * u))
            c.select_font_face("Inter Light"); c.set_font_size(26)
            e = c.text_extents("Close"); c.move_to(mx + mw / 2 - e.x_advance / 2, my + 272)
            c.set_source_rgba(0.45, 0.7, 1.0, u); c.show_text("Close")
        # falha antes de apagar (piscadelas)
        if T_DIE - 0.45 < t < T_DIE:
            if int((t - (T_DIE - 0.45)) * 30) % 3 == 0:
                c.set_source_rgba(0, 0, 0, 0.85); c.paint()
    else:
        c.set_source_rgb(0.015, 0.015, 0.02); c.paint()
        if t < T_DIE + 0.7:  # ícone de bateria vazia a piscar no preto
            if int((t - T_DIE) * 4) % 2 == 0:
                bx, by = x + w / 2 - 60, y + h / 2 - 30
                gfx.rrect(c, bx, by, 120, 60, 12); c.set_line_width(5); c.set_source_rgb(0.85, 0.2, 0.15); c.stroke()
                gfx.rrect(c, bx + 122, by + 20, 10, 20, 3); c.set_source_rgb(0.85, 0.2, 0.15); c.fill()
    c.restore()


def reflection(t):
    def draw(c):
        a = 0.4 * ease((t - T_REFL) / 2.0)
        if a <= 0:
            return
        c.save()
        c.push_group()
        c.translate(0, -40)
        c.scale(-1.45, 1.45)
        # só ele: cansado, triste, sem o sorriso da voz interior
        tear = t > T_TEXT + 1.5
        hero.head(c, dict(eye_open=0.55, brow="sad", mouth="frown", bags=1.0, red=0.7, tear=tear, look=(0, 0)),
                  light_dir=(-0.8, -0.2), glow=(CLOCK_RED, (-110, -10), 160, 0.3))
        c.pop_group_to_source()
        c.paint_with_alpha(a)
        c.restore()
        c.set_source_rgba(0.02, 0.03, 0.06, 0.25)
        c.paint()
    return draw


def shot_b(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.14 * ease((t - T_B) / (DUR - T_B))
    c.translate(W / 2, H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    c.set_source(gfx.rad(c, 1500, 300, 1500, [(0, (0.14, 0.05, 0.05)), (0.5, (0.05, 0.04, 0.06)), (1, (0.02, 0.02, 0.03))]))
    c.paint()
    props.blanket(c, [(-100, 1200), (-60, 760), (500, 700), (1000, 780), (1500, 690), (2050, 760), (2050, 1200)],
                  base=(0.12, 0.14, 0.24), folds=[[(300, 880), (500, 840), (700, 900)], [(1300, 860), (1500, 820)]])
    gfx.composite(c, gfx.blur_layer(s, 6))
    py = 560 + 6 * math.sin(2 * math.pi * t / 4.2)
    hero.phone_hands_back(c, 960, py, 430, 800, -0.04, 3.1)
    c.save(); c.translate(960, py); c.rotate(-0.04)
    gfx.rrect(c, -215, -400, 430, 800, 69); gfx.fill_stroke(c, (0.08, 0.08, 0.1), 8)
    if t < T_DIE + 0.7:
        battery_ui(c, t, -195, -380, 390, 760)
    else:
        c.save(); gfx.rrect(c, -195, -380, 390, 760, 40); c.clip()
        c.set_source_rgb(0.015, 0.015, 0.02); c.paint()
        reflection(t)(c)
        c.set_source(gfx.lin(c, -195, -380, 195, 380, [(0, (1, 1, 1, 0.10)), (0.35, (1, 1, 1, 0.0)), (1, (1, 1, 1, 0.03))]))
        c.paint(); c.restore()
    gfx.rrect(c, -215, -400, 430, 800, 69)
    c.set_line_width(5); c.set_source(gfx.lin(c, -215, 0, 215, 0, [(0, (*CLOCK_RED, 0.0)), (1, (*CLOCK_RED, 0.7))])); c.stroke()
    c.restore()
    hero.phone_thumbs(c, 960, py, 430, 800, -0.04, 3.1)
    on = 1 - ease((t - T_DIE) / 0.1)
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(L)
    gfx.glow_spot(g, 1900, 250, 900, CLOCK_RED, 0.35)
    if on > 0:
        gfx.glow_spot(g, 960, py, 700, (0.6, 0.65, 0.85), 0.25 * on)
    gfx.composite(c, gfx.blur_layer(L, 20), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.82, 14, 0.4)
    gfx.grade(s, grain=6, vignette=0.75, seed=int(t * FPS))
    a = fade_alpha(t, T_TEXT, DUR + 1, 0.8)
    if a > 0:
        gfx.label(c, "Monday was never", 1290, 500, 60, (1, 1, 1, a))
        gfx.label(c, "the problem.", 1290, 580, 60, (1, 1, 1, a))
    return s


def _frame(t):
    return shot_a(t) if t < T_B else shot_b(t)



def frame(t):
    """Frame da cena + texto da cabeça (pensamentos e voz interior)."""
    return thoughts.draw(_frame(t), t, pensamentos.CENA5)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == "still":
        print(still(frame, [3.0, 7.8, 9.6, 12.5, 17.0, 21.0], os.path.join(out, "cena5_stills.jpg")))
        sys.exit()
    wav = os.path.join(out, "cena5.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "cena5_som.py"), wav], check=True)
    print(render(frame, DUR, os.path.join(out, "cena5.mp4"), wav, fade=(0.0, 1.0)))
