"""Capa do #009 jump (por código, zero créditos): vista em primeira pessoa a pique da beira do telhado,
pés na beira, beco de 60 m lá em baixo, "DON'T LOOK DOWN" vermelho em alarme e a porta dourada ao fundo.

    python3 stickman/videos/009_jump_thumb.py          # -> out/009_thumb.jpg
"""
import importlib.util
import math
import os

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("jump", os.path.join(HERE, "009_jump_fpv.py"))
J = importlib.util.module_from_spec(spec)
spec.loader.exec_module(J)
from lib.core import H, W, ensure_font  # noqa: E402
from lib.beats import BeatSync  # noqa: E402

OUT = os.path.join(J.ROOT, "out", "009_thumb.jpg")


def cam_thumb(t):
    return dict(pos=(0.0, 1.62, 0.45), yaw=math.radians(-4), pitch=math.radians(-74), roll=math.radians(-7),
                focal=600, bz=0.03, gy=0.0, eye=1.65, sf=0.0)


def _outline(c, fill_top=0.06):
    c.set_source_rgba(0.04, 0.04, 0.06, 1)
    c.fill_preserve()
    for wd, rgba in ((14, (1, 1, 1, 0.18)), (4, (1, 1, 1, 0.95))):
        c.set_source_rgba(*rgba)
        c.set_line_width(wd)
        c.stroke_preserve()
    c.new_path()


def _limb(c, pts, widths):
    """Membro como faixa com espessura (manga), contorno branco fino."""
    left, right = [], []
    for i, (p, w) in enumerate(zip(pts, widths)):
        q = pts[min(i + 1, len(pts) - 1)] if i < len(pts) - 1 else p
        o = pts[i - 1] if i > 0 else p
        dx, dy = q[0] - o[0], q[1] - o[1]
        n = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / n * w / 2, dx / n * w / 2
        left.append((p[0] + nx, p[1] + ny))
        right.append((p[0] - nx, p[1] - ny))
    c.move_to(*left[0])
    for q in left[1:]:
        c.line_to(*q)
    for q in reversed(right):
        c.line_to(*q)
    c.close_path()
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    _outline(c)


def _hand(c, p, side):
    """Mão aberta com dedos afastados (a tentar equilibrar-se)."""
    x, y = p
    for k in range(5):
        a = -math.pi / 2 + side * (-0.9 + 0.38 * k)
        ln = 70 if k else 52
        bx, by = x + 34 * math.cos(a), y - 18 + 34 * math.sin(a)
        _limb(c, [(bx, by), (bx + ln * math.cos(a), by + ln * math.sin(a))], [26, 21])
    c.arc(x, y - 16, 48, 0, 2 * math.pi)
    _outline(c)


def main():
    ensure_font()
    J.SYNC = BeatSync.grid(J.MUSIC_BPM, J.DROP)
    J.camera = cam_thumb
    J.draw_overlays = lambda *a, **k: None
    J.wind = lambda *a, **k: None
    J.draw_hands = lambda *a, **k: None      # braços desenhados abaixo, no estilo das pernas
    surf, glow, final = (cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H) for _ in range(3))
    J.render_frame(0.30, surf, glow, final)
    c = cairo.Context(final)
    # vinheta vermelha de perigo
    rg = cairo.RadialGradient(W / 2, H * 0.55, 420, W / 2, H * 0.55, 1250)
    rg.add_color_stop_rgba(0, 0.6, 0, 0, 0)
    rg.add_color_stop_rgba(1, 0.55, 0.0, 0.02, 0.6)
    c.set_source(rg)
    c.paint()
    # medidor de profundidade: seta tracejada da beira até à estrada, "60 m" lá em baixo na estrada
    st = cam_thumb(0)
    cam = J.Cam(st["focal"]).set(st["pos"], st["yaw"], st["pitch"], st["roll"], st["focal"])

    def scr(p):
        x, y, _ = cam.pt(p)
        dx, dy = x - cam.cx, y - cam.cy
        cr, sr = math.cos(st["roll"]), math.sin(st["roll"])
        return cam.cx + dx * cr - dy * sr, cam.cy + dx * sr + dy * cr

    # tronco (barriga/peito vistos de cima) a ligar as calças ao fundo do ecrã: o corpo não fica cortado
    hl, hr = scr((-0.14 * 0.7 - 0.09, 1.65 - 0.78, 0.03 - 0.06)), scr((0.14 * 0.7 + 0.09, 1.65 - 0.78, 0.03 - 0.06))
    body = [hl, hr, (hr[0] + 260, H + 30), (hl[0] - 260, H + 30)]
    c.move_to(*body[0])
    c.curve_to(hl[0] + 40, hl[1] - 30, hr[0] - 40, hr[1] - 30, *hr)
    c.curve_to(hr[0] + 120, hr[1] + 90, hr[0] + 230, H - 120, *body[2])
    c.line_to(*body[3])
    c.curve_to(hl[0] - 230, H - 120, hl[0] - 120, hl[1] + 90, *hl)
    c.close_path()
    lg = cairo.LinearGradient(0, hl[1], 0, H)
    lg.add_color_stop_rgb(0, 0.05, 0.05, 0.07)
    lg.add_color_stop_rgb(1, 0.015, 0.015, 0.02)
    c.set_source(lg)
    c.fill_preserve()
    for wd, rgba in ((14, (1, 1, 1, 0.18)), (4, (1, 1, 1, 0.95))):
        c.set_source_rgba(*rgba)
        c.set_line_width(wd)
        c.stroke_preserve()
    c.new_path()
    # braços abertos (equilíbrio): mangas escuras com contorno branco fino, como as calças, e mãos abertas
    for side in (-1, 1):
        sh = (W / 2 + side * 470, H + 40)
        el = (W / 2 + side * 500, 1640)
        wr = (W / 2 + side * 410, 1470)
        _limb(c, [sh, el, wr], [120, 96, 72])
        _hand(c, wr, side)
    c.set_source_rgba(1, 1, 1, 0.5)                      # fecho do casaco
    c.set_line_width(2.5)
    mx = (hl[0] + hr[0]) / 2
    c.move_to(mx, (hl[1] + hr[1]) / 2 - 10)
    c.line_to(mx, H)
    c.stroke()
    x1, y1 = scr((0.0, J.STREET_Y, 4.0))           # estrada no fundo do beco
    x0, y0 = x1, 830
    ang = math.atan2(y1 - y0, x1 - x0)
    for wd, rgba in ((16, (0, 0, 0, 0.7)), (6, (1, 1, 1, 0.95))):
        c.set_source_rgba(*rgba)
        c.set_line_width(wd)
        c.set_dash([26, 16])
        c.move_to(x0, y0)
        c.line_to(x1 - 30 * math.cos(ang), y1 - 30 * math.sin(ang))
        c.stroke()
        c.set_dash([])
        for s_ in (-1, 1):
            c.move_to(x1, y1)
            c.line_to(x1 - 55 * math.cos(ang + s_ * 0.5), y1 - 55 * math.sin(ang + s_ * 0.5))
        c.stroke()
    print("seta:", (round(x0), round(y0)), "->", (round(x1), round(y1)))
    J.label(c, "60 m", x1 + 10, y1 + 95, 86, J.WHITE, 1.0, 0.8)
    # texto principal: 3 palavras enormes, vermelho com contorno, inclinado como alarme
    J.warning(c, W / 2, 330, 120, J.RED, 1.0, -0.08)
    J.label(c, "DON'T", W / 2, 560, 190, J.RED, 1.0, 1.0, rot=-0.06, lite=0.1)
    J.label(c, "LOOK DOWN", W / 2, 740, 170, J.RED, 1.0, 1.0, rot=0.04, lite=0.1)
    final.flush()
    from PIL import Image
    im = Image.frombuffer("RGBA", (W, H), bytes(final.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
    im.save(OUT, quality=90)
    print("capa:", OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
