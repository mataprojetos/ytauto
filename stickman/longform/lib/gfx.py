"""Utilitários gráficos dos vídeos longos: superfícies, gradientes, contornos, luz desfocada (bloom), grão, vinheta, texto."""
import math
import os
import shutil

import cairo
import numpy as np
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")
INK = (0.07, 0.055, 0.05)          # cor do contorno (quase preto quente)
TITLE = "Luckiest Guy"             # letra das capas (OFL)
THIN = "Inter Light"


def ensure_fonts():
    os.makedirs(os.path.expanduser("~/.fonts"), exist_ok=True)
    new = False
    for d in (FONTS, os.path.join(HERE, "..", "..", "lib", "fonts")):
        for f in os.listdir(d):
            if f.endswith((".ttf", ".otf")):
                dst = os.path.expanduser("~/.fonts/" + f)
                if not os.path.exists(dst):
                    shutil.copy(os.path.join(d, f), dst)
                    new = True
    if new:
        os.system("fc-cache -f >/dev/null 2>&1")


def surface(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


def lin(ctx, x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, c in stops:
        g.add_color_stop_rgba(o, *(c if len(c) == 4 else (*c, 1)))
    return g


def rad(ctx, x, y, r, stops, x0=None, y0=None, r0=0):
    g = cairo.RadialGradient(x if x0 is None else x0, y if y0 is None else y0, r0, x, y, r)
    for o, c in stops:
        g.add_color_stop_rgba(o, *(c if len(c) == 4 else (*c, 1)))
    return g


def glow_spot(ctx, x, y, r, rgb, a, w=None, h=None):
    ctx.save()
    ctx.set_source(rad(ctx, x, y, r, [(0, (*rgb, a)), (0.4, (*rgb, a * 0.35)), (1, (*rgb, 0))]))
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def fill_stroke(ctx, src, lw=5, ink=INK):
    ctx.set_source(src) if isinstance(src, cairo.Pattern) else ctx.set_source_rgba(*src)
    ctx.fill_preserve()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(lw)
    ctx.set_source_rgb(*ink)
    ctx.stroke()


def line(ctx, pts, lw, rgba, cap=cairo.LINE_CAP_ROUND):
    ctx.set_line_cap(cap)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(lw)
    ctx.set_source_rgba(*(rgba if len(rgba) == 4 else (*rgba, 1)))
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.stroke()


def smooth(ctx, pts, closed=True):
    """Caminho suave (Catmull-Rom) pelos pontos."""
    n = len(pts)
    P = pts + pts[:3] if closed else [pts[0]] + pts + [pts[-1]]
    ctx.move_to(*P[1] if closed else pts[0])
    rng = range(1, n + 1) if closed else range(1, n)
    for i in rng:
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        ctx.curve_to(*c1, *c2, *p2)
    if closed:
        ctx.close_path()


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def arr(s):
    s.flush()
    return np.ndarray((s.get_height(), s.get_stride() // 4, 4), np.uint8, s.get_data())[:, : s.get_width()]


def blur_layer(layer, sigma):
    a = arr(layer).astype(np.float32)
    for c in range(4):
        a[..., c] = gaussian_filter(a[..., c], sigma)
    out = arr(layer)
    out[...] = np.clip(a, 0, 255).astype(np.uint8)
    layer.mark_dirty()
    return layer


def composite(ctx, layer, op=cairo.OPERATOR_OVER, alpha=1.0):
    ctx.save()
    ctx.set_operator(op)
    ctx.set_source_surface(layer, 0, 0)
    ctx.paint_with_alpha(alpha)
    ctx.restore()


def bloom(surf, threshold=0.75, sigma=18, strength=0.6):
    """Brilho suave à volta das zonas claras (luz de ecrã, candeeiros)."""
    a = arr(surf).astype(np.float32) / 255
    lum = a[..., :3].max(-1)
    m = np.clip((lum - threshold) / (1 - threshold), 0, 1)[..., None]
    b = a[..., :3] * m
    for c in range(3):
        b[..., c] = gaussian_filter(b[..., c], sigma)
    a[..., :3] = 1 - (1 - a[..., :3]) * (1 - b * strength)
    arr(surf)[...] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    surf.mark_dirty()


def grade(surf, grain=5, vignette=0.55, seed=1, lift=(0.0, 0.0, 0.0)):
    a = arr(surf).astype(np.float32)
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    v = 1 - vignette * np.clip((d - 0.45) / 0.9, 0, 1) ** 1.6
    a[..., :3] *= v[..., None]
    for c in range(3):
        a[..., c] += lift[2 - c] * 255  # BGRA
    a[..., :3] += np.random.default_rng(seed).normal(0, grain, (h, w))[..., None]
    arr(surf)[...] = np.clip(a, 0, 255).astype(np.uint8)
    surf.mark_dirty()


def text_path_centered(ctx, s, cx, y, size, font=TITLE):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    e = ctx.text_extents(s)
    ctx.move_to(cx - e.x_advance / 2, y)
    ctx.text_path(s)
    return e


def poster_text(ctx, s, cx, y, size, fill=(1, 1, 1), outline=12, shadow=10, font=TITLE):
    """Texto de capa: branco, contorno grosso escuro e sombra projetada."""
    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    text_path_centered(ctx, s, cx + shadow * 0.6, y + shadow, size, font)
    ctx.set_source_rgba(0, 0, 0, 0.55)
    ctx.set_line_width(outline * 2)
    ctx.stroke_preserve()
    ctx.fill()
    ctx.new_path()
    text_path_centered(ctx, s, cx, y, size, font)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(outline * 2)
    ctx.stroke_preserve()
    ctx.set_source_rgb(*fill)
    ctx.fill()
    ctx.restore()


def label(ctx, s, x, y, size, rgba, font=THIN, italic=False, align="left", spacing=0):
    ctx.select_font_face(font, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    w = sum(ctx.text_extents(c).x_advance for c in s) + spacing * (len(s) - 1)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    ctx.set_source_rgba(*rgba)
    for ch in s:
        ctx.move_to(x, y)
        ctx.show_text(ch)
        x += ctx.text_extents(ch).x_advance + spacing


def save_jpg(surf, path, size=None, q=2):
    tmp = path + ".png"
    surf.write_to_png(tmp)
    sc = f"-vf scale={size[0]}:{size[1]}:flags=lanczos" if size else ""
    os.system(f'ffmpeg -v error -y -i "{tmp}" {sc} -q:v {q} "{path}"')
    os.remove(tmp)
