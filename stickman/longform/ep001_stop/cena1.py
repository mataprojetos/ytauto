"""LF001 · cena 1 (0:00–0:20): gancho no plano da capa (4:20) + ecrã apaga-se e o reflexo sorri.

Uso: python3 ep001_stop/cena1.py <pasta_saida>   (gera cena1.mp4 com som; ~3 min com 4 processos)
"""
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from lib import gfx, hero, props, thoughts  # noqa: E402
sys.path.insert(0, HERE)
import pensamentos  # noqa: E402
from lib.props import CLOCK_RED  # noqa: E402

gfx.ensure_fonts()
W, H, FPS, DUR = 1920, 1080, 30, 20.0
T_OFF = 12.0       # ecrã do telemóvel apaga-se
T_CUT = 12.6       # corte para o grande plano do telemóvel
T_SMIRK = 14.6     # o reflexo sorri
FLICKS = [1.0, 2.6, 3.9, 5.4, 7.0, 8.3, 9.6, 11.0]
BLINKS = [2.1, 5.6, 8.9, 11.4]
BUZZ = (10.4, 10.85)
CAL_CROSSED = 16  # dias riscados no calendário (a cena 5 usa 20)


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def keys(t, ks):
    """Interpola chaves (t, *valores) com easing suave."""
    if t <= ks[0][0]:
        return ks[0][1:]
    for a, b in zip(ks, ks[1:]):
        if t <= b[0]:
            u = ease((t - a[0]) / (b[0] - a[0]))
            return tuple(va + (vb - va) * u for va, vb in zip(a[1:], b[1:]))
    return ks[-1][1:]


def scroll_at(t):
    s = 0.0
    for f in FLICKS:
        s += ease((t - f) / 0.35)
    return s


def blink_at(t):
    v = 1.0
    for b in BLINKS:
        d = abs(t - b)
        if d < 0.09:
            v = min(v, d / 0.09)
    return v


def fade_alpha(t, a, b, d=0.4):
    return min(ease((t - a) / d), 1 - ease((t - b) / d))


# ---------------------------------------------------------------------------- plano 1: a capa viva
def bust_world(c, t, s):
    on = 1 - ease((t - T_OFF) / 0.12)
    scr = scroll_at(t)
    light = props.feed_color(scr)
    breathe = math.sin(2 * math.pi * t / 4.2)
    c.set_source(gfx.lin(c, 0, 0, 0, H, [(0, (0.05, 0.06, 0.09)), (1, (0.02, 0.02, 0.03))]))
    c.paint()
    gfx.rrect(c, 420, 520, 1080, 420, 40)
    gfx.fill_stroke(c, gfx.lin(c, 0, 520, 0, 940, [(0, (0.14, 0.11, 0.1)), (1, (0.05, 0.04, 0.04))]), 6)
    for k in range(6):
        gfx.line(c, [(500 + k * 180, 560), (500 + k * 180, 920)], 4, (0, 0, 0, 0.35))
    props.calendar(c, 250, 470, 1.05, crossed=CAL_CROSSED)
    gfx.rrect(c, 1450, 880, 380, 260, 14)
    gfx.fill_stroke(c, (0.12, 0.09, 0.08), 6)
    colon = 1.0 if (t % 1.0) < 0.5 else 0.0
    props.digital_clock(c, 1640, 800, 1.35, "4", "20", colon)
    # luzes (despertador + ecrã), desfocadas
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(L)
    g.set_matrix(c.get_matrix())
    gfx.glow_spot(g, 1640, 800, 360, CLOCK_RED, 0.55)
    gfx.glow_spot(g, 250, 470, 300, CLOCK_RED, 0.07)
    if on > 0:
        pulse = 1 + 0.25 * max(0, math.sin(math.pi * (t - BUZZ[0]) / (BUZZ[1] - BUZZ[0]))) * (BUZZ[0] < t < BUZZ[1])
        gfx.glow_spot(g, 1010, 930, 540, light, 0.55 * on * pulse)
    gfx.composite(c, gfx.blur_layer(L, 18), cairo.OPERATOR_ADD)
    # tronco a respirar
    c.save()
    c.translate(960, 1040)
    c.scale(2.0, 2.0 * (1 + 0.008 * breathe))
    hero.hoodie_torso(c, w=300, h=260, hunch=0.6)
    c.restore()
    props.blanket(c, [(260, 1100), (420, 940), (700, 900), (980, 960), (1300, 900), (1560, 980), (1700, 1100)],
                  folds=[[(520, 1000), (640, 960), (760, 1010)], [(1120, 990), (1250, 950), (1380, 1000)]])
    # cabeça (balanço da respiração, piscar, olhar a seguir o scroll)
    look_x = 0.2 + 0.15 * math.sin(scr * 2.1)
    c.save()
    c.translate(960, 640 - 4 * breathe)
    c.rotate(0.015 * math.sin(2 * math.pi * t / 6.3))
    c.scale(2.35, 2.35)
    glow = (light, (20, 170), 210, 0.32 * on) if on > 0 else None
    hero.head(c, dict(eye_open=0.48 * blink_at(t) + 0.02, brow="sad", mouth="frown", bags=1.0, red=0.7,
                      look=(look_x, 1), sweat=[(86, -46)]), light_dir=(0.2, 0.8), glow=glow)
    c.restore()
    # mãos + telemóvel (polegar sobe em cada scroll; vibra na notificação)
    jx = jy = 0.0
    if BUZZ[0] < t < BUZZ[1]:
        jx, jy = 4 * math.sin(t * 190), 3 * math.cos(t * 230)
    flick = max([math.sin(math.pi * min(1, max(0, (t - f) / 0.35))) for f in FLICKS] + [0])
    hero.sleeve(c, [(640, 1120), (800, 1010), (930, 960)], 90)
    hero.sleeve(c, [(1290, 1120), (1140, 1010), (1090, 965)], 90)
    props.phone(c, 1010 + jx, 930 + jy, 120, 210, -0.12, on, scr)
    hero.hand(c, 925 + jx, 975 + jy, 1.25, 2.1)
    hero.hand(c, 1100 + jx, 950 + jy - 10 * flick, -1.45, 2.1)
    # pó a flutuar na luz do ecrã
    rnd = np.random.default_rng(3)
    for k in range(26):
        px = 760 + (rnd.uniform(0, 520) + t * rnd.uniform(4, 14)) % 520
        py = 700 + (rnd.uniform(0, 380) - t * rnd.uniform(3, 10)) % 380
        c.arc(px, py, rnd.uniform(1.2, 2.6), 0, 2 * math.pi)
        c.set_source_rgba(*light, 0.35 * on)
        c.fill()


def frame_bust(t):
    s, c = gfx.surface(W, H)
    cx, cy, z = keys(t, [(0, 960, 600, 1.2), (0.6, 960, 540, 1.0), (6.0, 960, 600, 1.12), (7.0, 960, 600, 1.12),
                         (9.4, 330, 470, 1.55), (10.5, 330, 470, 1.55), (11.4, 960, 640, 1.2), (T_CUT, 960, 650, 1.24)])
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    c.translate(-cx, -cy)
    bust_world(c, t, s)
    c.identity_matrix()
    gfx.bloom(s, 0.8, 16, 0.5)
    gfx.grade(s, grain=5, vignette=0.6, seed=int(t * FPS))
    a = fade_alpha(t, 7.6, 10.0)
    if a > 0:
        gfx.label(c, "He made the same promise", W / 2, 900, 54, (1, 1, 1, a), align="center")
        gfx.label(c, "51 times.", W / 2, 975, 62, (1, 1, 1, a), align="center", spacing=2)
    return s


# ---------------------------------------------------------------------------- plano 2: o reflexo
def reflection_drawer(t):
    def draw(c):
        a = 0.42 * ease((t - 13.2) / 1.2)
        if a <= 0:
            return
        smirk = t >= T_SMIRK
        c.save()
        c.push_group()
        c.translate(0, -40)
        c.scale(-1.45, 1.45)  # espelhado
        hero.head(c, dict(eye_open=0.75 if smirk else 0.5, brow="angry" if smirk else "sad",
                          mouth="smirk" if smirk else "flat", bags=1.0, red=0.3, look=(0, 0)),
                  light_dir=(-0.8, -0.2), glow=(CLOCK_RED, (-110, -10), 160, 0.35))
        if smirk:  # brilho vermelho nos olhos
            for sx in (-1, 1):
                c.arc(sx * 38 - 3, 4, 4, 0, 2 * math.pi)
                c.set_source_rgba(1, 0.3, 0.2, 0.9)
                c.fill()
        c.pop_group_to_source()
        c.paint_with_alpha(a)
        c.restore()
        c.set_source_rgba(0.02, 0.03, 0.06, 0.25)
        c.paint()
    return draw


def frame_phone(t):
    s, c = gfx.surface(W, H)
    z = 1.0 + 0.12 * ease((t - T_CUT) / (DUR - T_CUT))
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    c.translate(-W / 2, -H / 2)
    c.set_source(gfx.rad(c, 1500, 300, 1500, [(0, (0.14, 0.05, 0.05)), (0.5, (0.05, 0.04, 0.06)), (1, (0.02, 0.02, 0.03))]))
    c.paint()
    props.blanket(c, [(-100, 1200), (-60, 760), (500, 700), (1000, 780), (1500, 690), (2050, 760), (2050, 1200)],
                  base=(0.12, 0.14, 0.24), folds=[[(300, 880), (500, 840), (700, 900)], [(1300, 860), (1500, 820)]])
    gfx.composite(c, gfx.blur_layer(s, 6))
    breathe = math.sin(2 * math.pi * t / 4.2)
    py = 560 + 6 * breathe
    hero.phone_hands_back(c, 960, py, 430, 800, -0.04, 3.1)
    props.phone(c, 960, py, 430, 800, -0.04, 0.0, 0, reflection=reflection_drawer(t))
    # aresta do telemóvel apanhada pela luz vermelha do despertador
    c.save(); c.translate(960, py); c.rotate(-0.04)
    gfx.rrect(c, -215, -400, 430, 800, 69)
    c.set_line_width(5); c.set_source(gfx.lin(c, -215, 0, 215, 0, [(0, (*CLOCK_RED, 0.0)), (1, (*CLOCK_RED, 0.75))])); c.stroke()
    c.restore()
    hero.phone_thumbs(c, 960, py, 430, 800, -0.04, 3.1)
    L = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    g = cairo.Context(L)
    gfx.glow_spot(g, 1900, 250, 900, CLOCK_RED, 0.35)
    gfx.composite(c, gfx.blur_layer(L, 20), cairo.OPERATOR_ADD)
    c.identity_matrix()
    gfx.bloom(s, 0.8, 14, 0.4)
    gfx.grade(s, grain=6, vignette=0.7, seed=int(t * FPS))
    for txt, t0, y in (("it's fine.", 15.6, 470), ("monday.", 16.8, 550)):
        a = fade_alpha(t, t0, DUR + 1, 0.5)
        if a > 0:
            gfx.label(c, txt, 1330, y, 58, (1.0, 0.6, 0.28, a), italic=True)
    return s


def render_frame(i):
    t = i / FPS
    s = frame_bust(t) if t < T_CUT else frame_phone(t)
    thoughts.draw(s, t, pensamentos.CENA1)
    c = cairo.Context(s)
    blk = max(1 - t / 0.5, ease((t - (DUR - 0.5)) / 0.5))
    if blk > 0:
        c.set_source_rgba(0, 0, 0, blk)
        c.paint()
    return bytes(gfx.arr(s).copy().tobytes())


def render_segment(args):
    k, i0, i1, out = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(render_frame(i))
    p.stdin.close()
    p.wait()
    return out


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    n = int(DUR * FPS)
    procs = 4
    cuts = [round(n * k / procs) for k in range(procs + 1)]
    segs = [(k, cuts[k], cuts[k + 1], os.path.join(out, f"_seg{k}.mp4")) for k in range(procs)]
    with Pool(procs) as pool:
        files = pool.map(render_segment, segs)
    lst = os.path.join(out, "_segs.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    subprocess.run([sys.executable, os.path.join(HERE, "cena1_som.py"), os.path.join(out, "cena1.wav")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", os.path.join(out, "cena1.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", os.path.join(out, "cena1.mp4")], check=True)
    for f in files + [lst]:
        os.remove(f)
    print("ok", os.path.join(out, "cena1.mp4"))
