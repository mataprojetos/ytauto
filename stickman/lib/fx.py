"""Efeitos: textura de rocha, desfoque (brilho), partículas e cintilações."""
import math
import random

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def np_to_surface(arr):
    """arr HxWx4 uint8 RGBA (pré-multiplicado) -> ImageSurface ARGB32."""
    h, w = arr.shape[:2]
    bgra = np.ascontiguousarray(arr[:, :, [2, 1, 0, 3]])
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    stride = surf.get_stride()
    buf = np.ndarray((h, stride // 4, 4), np.uint8, surf.get_data())
    buf[:, :w] = bgra
    surf.mark_dirty()
    return surf


def surface_to_np(surf):
    surf.flush()
    h, w = surf.get_height(), surf.get_width()
    buf = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())
    return buf[:, :w][:, :, [2, 1, 0, 3]].copy()


def blur_surface(surf, radius):
    """Gaussiano sobre uma superfície ARGB32 (para brilhos)."""
    arr = surface_to_np(surf)
    img = Image.fromarray(arr, "RGBA").filter(ImageFilter.GaussianBlur(radius))
    return np_to_surface(np.asarray(img))


def rock_texture(w, h, seed, base=(22, 16, 15), var=14, warm=(1.0, 0.86, 0.80)):
    """Rocha escura de calhaus suaves, repetível nas duas direções (para fazer scroll)."""
    rnd = random.Random(seed)
    img = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(img)
    for _ in range(int(w * h / 900)):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.uniform(9, 26)
        k = rnd.uniform(-var, var)
        c = tuple(int(max(0, min(255, base[i] + k * warm[i]))) for i in range(3))
        for ox in (-w, 0, w):
            for oy in (-h, 0, h):
                d.ellipse([x + ox - r * 1.25, y + oy - r, x + ox + r * 1.25, y + oy + r], fill=c)
    # desfoque com repetição nas bordas (sem costuras)
    a = np.asarray(img)
    pad = 16
    big = Image.fromarray(np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode="wrap"))
    a = np.asarray(big.filter(ImageFilter.GaussianBlur(3.2)))[pad:-pad, pad:-pad].astype(np.float32)
    rng = np.random.default_rng(seed)
    a += rng.normal(0, 2.2, a.shape[:2])[:, :, None]
    a = np.clip(a, 0, 255).astype(np.uint8)
    rgba = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    return np_to_surface(rgba)


def add_glow(surf, glow, scale=3, radius=5, gain=1.6):
    """Soma (modo 'add') uma versão desfocada de `glow` em `surf`: brilho néon barato."""
    w, h = surf.get_width(), surf.get_height()
    g = Image.fromarray(surface_to_np(glow), "RGBA")
    small = g.resize((w // scale, h // scale), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius))
    big = np.asarray(small.resize((w, h), Image.BILINEAR)).astype(np.float32)
    rgb = big[:, :, :3] * gain
    surf.flush()
    buf = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())
    view = buf[:, :w, :3]
    out = view.astype(np.float32) + rgb[:, :, ::-1]
    view[:] = np.clip(out, 0, 255).astype(np.uint8)
    surf.mark_dirty()


class Particles:
    """Pó, pedrinhas e faíscas com gravidade. Estado avançado frame a frame."""

    def __init__(self, seed):
        self.rnd = random.Random(seed)
        self.items = []

    def emit(self, x, y, n, vx=(-60, 20), vy=(-90, -20), life=(0.4, 0.9),
             size=(1.2, 3.0), color=(0.75, 0.72, 0.70), g=420, kind="dust"):
        r = self.rnd
        for _ in range(n):
            self.items.append(dict(x=x + r.uniform(-4, 4), y=y + r.uniform(-3, 3),
                                   vx=r.uniform(*vx), vy=r.uniform(*vy),
                                   life=r.uniform(*life), age=0.0, size=r.uniform(*size),
                                   color=color, g=g, kind=kind, rot=r.uniform(0, 6.28)))

    def step(self, dt, ground=None):
        keep = []
        for p in self.items:
            p["age"] += dt
            if p["age"] >= p["life"]:
                continue
            p["vy"] += p["g"] * dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            if ground is not None and p["kind"] == "rock":
                gy = ground(p["x"])
                if p["y"] > gy - p["size"]:
                    p["y"] = gy - p["size"]
                    p["vy"] *= -0.3
                    p["vx"] *= 0.6
            keep.append(p)
        self.items = keep

    def draw(self, ctx, gctx=None):
        for p in self.items:
            a = 1 - p["age"] / p["life"]
            cr, cg, cb = p["color"]
            if p["kind"] == "ember":
                s = p["size"] * (0.6 + 0.4 * a)
                ctx.set_source_rgba(min(1, cr * 0.5 + 0.5), min(1, cg * 0.5 + 0.5), min(1, cb * 0.5 + 0.5), a)
                ctx.arc(p["x"], p["y"], s, 0, 2 * math.pi)
                ctx.fill()
                if gctx is not None:
                    gctx.set_source_rgba(cr, cg, cb, a * 0.6)
                    gctx.arc(p["x"], p["y"], s * 1.6, 0, 2 * math.pi)
                    gctx.fill()
                continue
            if p["kind"] == "sweat":  # gota de suor (lágrima alongada na direção do movimento)
                ang = math.atan2(p["vy"], p["vx"])
                s = p["size"]
                ctx.save()
                ctx.translate(p["x"], p["y"])
                ctx.rotate(ang)
                ctx.move_to(-s * 2.4, 0)
                ctx.curve_to(-s, -s, s, -s, s, 0)
                ctx.curve_to(s, s, -s, s, -s * 2.4, 0)
                ctx.set_source_rgba(min(1, cr + 0.3), min(1, cg + 0.3), min(1, cb + 0.3), a * 0.9)
                ctx.fill()
                ctx.restore()
                if gctx is not None:
                    gctx.set_source_rgba(cr, cg, cb, a * 0.5)
                    gctx.arc(p["x"], p["y"], s * 1.8, 0, 2 * math.pi)
                    gctx.fill()
                continue
            if p["kind"] == "spark":
                if gctx is not None:
                    gctx.set_source_rgba(cr, cg, cb, a)
                    gctx.set_line_width(p["size"] * 2.5)
                    gctx.move_to(p["x"], p["y"])
                    gctx.line_to(p["x"] - p["vx"] * 0.025, p["y"] - p["vy"] * 0.025)
                    gctx.stroke()
                ctx.set_source_rgba(cr, cg, cb, a)
                ctx.set_line_width(p["size"])
                ctx.move_to(p["x"], p["y"])
                ctx.line_to(p["x"] - p["vx"] * 0.025, p["y"] - p["vy"] * 0.025)
                ctx.stroke()
            elif p["kind"] == "rock":
                ctx.save()
                ctx.translate(p["x"], p["y"])
                ctx.rotate(p["rot"] + p["age"] * 6)
                s = p["size"]
                ctx.move_to(-s, s * 0.6)
                ctx.line_to(0, -s)
                ctx.line_to(s, s * 0.5)
                ctx.close_path()
                ctx.set_source_rgba(cr, cg, cb, min(1, a * 1.6))
                ctx.fill()
                ctx.restore()
            else:
                ctx.set_source_rgba(cr, cg, cb, a * 0.55)
                ctx.arc(p["x"], p["y"], p["size"], 0, 2 * math.pi)
                ctx.fill()


def twinkle(ctx, x, y, size, rgba):
    """Estrela de 4 pontas com núcleo brilhante."""
    r, g, b, a = rgba
    rad = cairo.RadialGradient(x, y, 0, x, y, size * 2.2)
    rad.add_color_stop_rgba(0, r, g, b, a * 0.55)
    rad.add_color_stop_rgba(1, r, g, b, 0)
    ctx.set_source(rad)
    ctx.arc(x, y, size * 2.2, 0, 2 * math.pi)
    ctx.fill()
    ctx.move_to(x, y - size)
    ctx.curve_to(x + size * 0.12, y - size * 0.12, x + size * 0.12, y - size * 0.12, x + size, y)
    ctx.curve_to(x + size * 0.12, y + size * 0.12, x + size * 0.12, y + size * 0.12, x, y + size)
    ctx.curve_to(x - size * 0.12, y + size * 0.12, x - size * 0.12, y + size * 0.12, x - size, y)
    ctx.curve_to(x - size * 0.12, y - size * 0.12, x - size * 0.12, y - size * 0.12, x, y - size)
    ctx.set_source_rgba(min(1, r + 0.2), min(1, g + 0.2), min(1, b + 0.2), a)
    ctx.fill()


# ---------- brilho de alta qualidade (sem bandas) ----------
_GRAIN = {}


def _up2(a):
    """Aumenta 2x (bilinear simples, rápido) uma imagem HxWxC float32."""
    h, w, c = a.shape
    v = np.empty((h * 2, w, c), np.float32)
    v[0::2] = a
    v[1:-1:2] = (a[:-1] + a[1:]) * 0.5
    v[-1] = a[-1]
    out = np.empty((h * 2, w * 2, c), np.float32)
    out[:, 0::2] = v
    out[:, 1:-1:2] = (v[:, :-1] + v[:, 1:]) * 0.5
    out[:, -1] = v[:, -1]
    return out


def add_glow_hq(surf, glow, tight=2.2, wide=11.0, k_tight=0.9, k_wide=0.55, gain=1.0, seed=0):
    """Bloom néon em vírgula flutuante: halo apertado (nítido, a 1/2) + halo largo (suave, a 1/4),
    somados com dithering. Evita as manchas/bandas do add_glow de 8 bits nas zonas grandes de luz."""
    from scipy.ndimage import gaussian_filter
    w, h = surf.get_width(), surf.get_height()
    glow.flush()
    gb = np.ndarray((h, glow.get_stride() // 4, 4), np.uint8, glow.get_data())[:, :w, :3]
    g16 = gb[0::2, 0::2].astype(np.uint16) + gb[1::2, 0::2] + gb[0::2, 1::2] + gb[1::2, 1::2]
    half = g16.astype(np.float32) * 0.25
    quarter = (half[0::2, 0::2] + half[1::2, 0::2] + half[0::2, 1::2] + half[1::2, 1::2]) * 0.25
    t = gaussian_filter(half, sigma=(tight, tight, 0), truncate=3.0) * k_tight
    wd = gaussian_filter(quarter, sigma=(wide / 2, wide / 2, 0), truncate=3.0) * k_wide
    big = _up2(t + _up2(wd)) * gain
    key = ("d", w, h)
    if key not in _GRAIN:
        rng = np.random.default_rng(99)
        _GRAIN[key] = [rng.uniform(-0.5, 0.5, (h, w, 1)).astype(np.float32) for _ in range(4)]
    big += _GRAIN[key][seed % 4]
    surf.flush()
    buf = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())
    view = buf[:, :w, :3]
    np.add(big, view, out=big)
    view[:] = np.clip(big, 0, 255).astype(np.uint8)
    surf.mark_dirty()


def add_grain(surf, amount=3.0, seed=0):
    """Grão fino monocromático (parte as bandas dos degradês escuros e da compressão)."""
    w, h = surf.get_width(), surf.get_height()
    key = (w, h, amount)
    if key not in _GRAIN:
        rng = np.random.default_rng(1234)
        _GRAIN[key] = [rng.normal(0, amount, (h, w, 1)).astype(np.int16) for _ in range(6)]
    g = _GRAIN[key][seed % 6]
    surf.flush()
    buf = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())
    view = buf[:, :w, :3]
    view[:] = np.clip(view.astype(np.int16) + g, 0, 255).astype(np.uint8)
    surf.mark_dirty()
