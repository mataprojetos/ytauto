"""LF001 · cena 4 "III. THE LOOP" (31 s): um ano de segundas-feiras em 12 cortes, sempre no mesmo enquadramento.

A janela muda de estação (chuva → verão → outono → neve), o quarto desarruma-se, a lista descola e cai,
chegam notificações dos amigos a progredir e o contador MONDAY sobe de 4 até 51.
Uso: python3 ep001_stop/cena4.py <pasta> [still]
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
from lib import gfx, room  # noqa: E402
from lib.render import W, H, FPS, ease, ease_out, fade_alpha, blinks, render, still  # noqa: E402

gfx.ensure_fonts()
DUR = 31.0
TIRED = dict(eye_open=0.5, brow="neutral", mouth="flat", bags=0.8, red=0.4, look=(0, 1))
LAUGH = dict(eye_open=0.8, brow="neutral", mouth="smile", bags=0.7, look=(0, 1))
BLANK = dict(eye_open=0.45, brow="sad", mouth="flat", bags=1.0, red=0.6, look=(0, 1))
# (início, estação, desarrumação, lista, pose, cara, nº da segunda, notificação)
SHOTS = [
    (0.0, "rain", 0.0, 0.0, "edge", TIRED, 4, None),
    (2.5, "rain", 0.08, 0.1, "burrito", BLANK, 7, None),
    (5.0, "rain", 0.15, 0.2, "floor", TIRED, 12, ("J", "Jake", "Day 30 at the gym.", (0.3, 0.6, 1.0))),
    (7.5, "summer", 0.25, 0.3, "edge", LAUGH, 16, None),
    (10.0, "summer", 0.32, 0.4, "burrito", TIRED, 21, ("M", "Mia", "I GOT THE JOB!!", (0.95, 0.4, 0.6))),
    (12.5, "summer", 0.4, 0.5, "floor", LAUGH, 25, None),
    (15.0, "autumn", 0.5, 0.6, "edge", TIRED, 30, ("T", "Tom", "first marathon. done.", (0.3, 0.8, 0.5))),
    (17.5, "autumn", 0.6, 0.7, "burrito", BLANK, 34, None),
    (20.0, "autumn", 0.68, 1.0, "floor", TIRED, 38, ("L", "Leo", "6 AM run. again.", (1.0, 0.6, 0.2))),
    (22.5, "snow", 0.8, 1.0, "edge", BLANK, 43, None),
    (25.0, "snow", 0.9, 1.0, "burrito", TIRED, 47, ("S", "Sara", "book #24 this year.", (0.7, 0.5, 1.0))),
    (27.5, "snow", 1.0, 1.0, "edge", BLANK, 51, None),
]
CUTS = [s[0] for s in SHOTS[1:]]
NOTIF_TIMES = [s[0] + 0.5 for s in SHOTS if s[7]]


def shot_at(t):
    k = 0
    for i, sh in enumerate(SHOTS):
        if t >= sh[0]:
            k = i
    end = SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR
    return k, SHOTS[k], end


def notification(c, t, t0, letter, name, msg, col):
    u = ease_out((t - t0) / 0.35)
    if u <= 0:
        return
    x, y, w, h = 1290, 40 - (1 - u) * 160, 560, 120
    gfx.rrect(c, x, y, w, h, 26)
    c.set_source_rgba(0.12, 0.12, 0.15, 0.92); c.fill_preserve()
    c.set_line_width(2); c.set_source_rgba(1, 1, 1, 0.12); c.stroke()
    c.arc(x + 62, y + 60, 34, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()
    c.select_font_face("Oswald", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(36)
    e = c.text_extents(letter); c.move_to(x + 62 - e.x_advance / 2, y + 73); c.set_source_rgb(1, 1, 1); c.show_text(letter)
    c.select_font_face("Inter Light", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(28)
    c.move_to(x + 116, y + 50); c.set_source_rgb(1, 1, 1); c.show_text(name)
    c.select_font_face("Inter Light"); c.set_font_size(22); c.set_source_rgba(1, 1, 1, 0.5)
    c.move_to(x + w - 70, y + 48); c.show_text("now")
    c.set_font_size(28); c.set_source_rgba(1, 1, 1, 0.92); c.move_to(x + 116, y + 90); c.show_text(msg)


def _frame(t):
    k, (t0, season, mess, ls, pose, mood, monday, notif), t1 = shot_at(t)
    u = (t - t0) / (t1 - t0)
    s, c = gfx.surface(W, H)
    last = k == len(SHOTS) - 1
    z = 1.0 + (0.1 * ease(u) if last else 0.025 * u)
    c.translate(W / 2, H / 2 - 40 * (z - 1) * 8 if last else H / 2); c.scale(z, z); c.translate(-W / 2, -H / 2)
    m = dict(mood)
    m["eye_open"] = mood["eye_open"] * blinks(t, [t0 + 1.1, t0 + 2.3]) + 0.03
    scroll = k * 1.7 + 1.2 * ease((t - t0 - 0.6) / 0.3) + (ease((t - t0 - 1.6) / 0.3) if u < 1 else 0)
    room.draw_room(c, t, season, mess, ls, pose, m, scroll)
    c.identity_matrix()
    gfx.bloom(s, 0.82, 14, 0.4)
    gfx.grade(s, grain=5, vignette=0.55 + (0.15 * ease(u) if last else 0), seed=int(t * FPS))
    # títulos e contador
    a = fade_alpha(t, 0.2, 2.2, 0.3)
    if a > 0:
        gfx.label(c, "III.  THE LOOP", 120, 110, 32, (0.92, 0.92, 0.95, 0.9 * a), spacing=6)
    gfx.label(c, f"MONDAY  {monday}", 120, 156 if a > 0 else 110, 30, (1, 1, 1, 0.8), spacing=5)
    if notif:
        notification(c, t, t0 + 0.5, *notif)
    return s



def frame(t):
    """Frame da cena + texto da cabeça (pensamentos e voz interior)."""
    return thoughts.draw(_frame(t), t, pensamentos.CENA4)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 2 and sys.argv[2] == "still":
        print(still(frame, [1.0, 6.5, 11.0, 16.2, 21.5, 30.5], os.path.join(out, "cena4_stills.jpg")))
        sys.exit()
    wav = os.path.join(out, "cena4.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "cena4_som.py"), wav], check=True)
    print(render(frame, DUR, os.path.join(out, "cena4.mp4"), wav, fade=(0.0, 0.0)))
