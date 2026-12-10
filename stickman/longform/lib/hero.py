"""Personagem principal dos vídeos longos ("o miúdo do capuz"): desenho por código, com volume, sombras e expressões.

Tudo em coordenadas locais: cabeça com raio 100 centrada em (0, 0); usar ctx.translate/scale para posicionar.
Pele morena clara, cabelo escuro despenteado, capuz cinzento-carvão com cordões cor de laranja (marca da personagem).
"""
import math

import cairo

from . import gfx
from .gfx import INK

SKIN = (0.93, 0.74, 0.60)
SKIN_SH = (0.62, 0.42, 0.36)
SKIN_DK = (0.45, 0.28, 0.26)
HAIR = (0.10, 0.075, 0.07)
HOOD = (0.25, 0.26, 0.29)
HOOD_SH = (0.12, 0.12, 0.14)
ACCENT = (1.0, 0.55, 0.18)
PANTS = (0.17, 0.18, 0.22)


def head_path(ctx):
    gfx.smooth(ctx, [(0, -104), (70, -88), (100, -30), (96, 30), (72, 80), (30, 104), (-30, 104),
                     (-72, 80), (-96, 30), (-100, -30), (-70, -88)])


def _lit_fill(ctx, base, shade, light_dir, r=160):
    lx, ly = light_dir
    return gfx.rad(ctx, lx * 60, ly * 60, r, [(0, base), (0.55, base), (1, shade)], r0=10)


def ears(ctx, light_dir):
    for sx in (-1, 1):
        ctx.save()
        ctx.translate(sx * 96, 18)
        ctx.scale(1, 1.25)
        ctx.arc(0, 0, 18, 0, 2 * math.pi)
        ctx.restore()
        gfx.fill_stroke(ctx, SKIN_SH if sx * light_dir[0] < 0 else SKIN, 5)
        gfx.line(ctx, [(sx * 96, 10), (sx * 102, 20), (sx * 96, 30)], 3, (*SKIN_DK, 0.8))


def hair_back(ctx):
    pts = []
    for k in range(13):
        a = math.radians(195 + k * 12.5)
        r = 118 if k % 2 else 106
        pts.append((math.cos(a) * r, math.sin(a) * r - 6))
    pts += [(84, -40), (-84, -40)]
    gfx.smooth(ctx, pts)
    gfx.fill_stroke(ctx, gfx.lin(ctx, 0, -120, 0, -30, [(0, (0.17, 0.13, 0.12)), (1, HAIR)]), 5)


def hair_front(ctx):
    """Franja despenteada por cima da testa (com madeixas)."""
    pts = [(-104, -10), (-100, -72), (-62, -106), (0, -116), (64, -104), (102, -70), (106, -14),
           (92, -44), (84, -30), (70, -64), (46, -40), (34, -70), (12, -46), (-6, -76), (-26, -50),
           (-48, -78), (-62, -48), (-80, -70), (-92, -36)]
    gfx.smooth(ctx, pts)
    gfx.fill_stroke(ctx, gfx.lin(ctx, -40, -120, 40, -30, [(0, (0.22, 0.17, 0.15)), (0.6, HAIR), (1, (0.05, 0.04, 0.04))]), 5)
    # brilho do cabelo
    gfx.line(ctx, [(-50, -92), (-20, -100), (14, -100)], 5, (1, 1, 1, 0.12))


def eye(ctx, cx, cy, open_=1.0, look=(0, 0), brow="neutral", side=1, red=0.0, bags=0.0, tear=False):
    rx, ry = 24, 21
    if open_ < 0.12:  # olho fechado: só a linha da pálpebra (curva para baixo) + pestanas
        if bags > 0:
            ctx.save(); ctx.translate(cx, cy + 14); ctx.scale(1, 0.5)
            ctx.arc(0, 0, rx + 6, math.radians(20), math.radians(160)); ctx.restore()
            ctx.set_line_width(4); ctx.set_source_rgba(0.45, 0.22, 0.35, 0.4 * bags); ctx.stroke()
        squeeze = 6 if brow == "angry" else 0
        gfx.line(ctx, [(cx - rx, cy - squeeze * 0.5), (cx - rx * 0.4, cy + 7 - squeeze), (cx + rx * 0.4, cy + 7 - squeeze),
                       (cx + rx, cy - squeeze * 0.5)], 6, INK)
        gfx.line(ctx, [(cx + side * rx * 0.95, cy - squeeze * 0.5), (cx + side * (rx + 7), cy - 5 - squeeze * 0.5)], 4, INK)
        return
    # olheiras
    if bags > 0:
        for k, a in ((0, 0.55), (1, 0.3)):
            ctx.save()
            ctx.translate(cx, cy + 8 + k * 9)
            ctx.scale(1, 0.55)
            ctx.arc(0, 0, rx + 6 + k * 4, math.radians(20), math.radians(160))
            ctx.restore()
            ctx.set_line_width(5 - k)
            ctx.set_source_rgba(0.45, 0.22, 0.35, a * bags)
            ctx.stroke()
    # esclera
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(1, ry / rx)
    ctx.arc(0, 0, rx, 0, 2 * math.pi)
    ctx.restore()
    sclera = (1, 1 - 0.18 * red, 1 - 0.22 * red)
    ctx.save()
    ctx.clip_preserve()
    gfx.fill_stroke(ctx, sclera, 0)
    # íris + pupila + reflexo
    ix, iy = cx + look[0] * 9, cy + look[1] * 6 + 2
    ctx.arc(ix, iy, 12.5, 0, 2 * math.pi)
    ctx.set_source(gfx.rad(ctx, ix, iy, 13, [(0, (0.42, 0.26, 0.16)), (1, (0.18, 0.1, 0.07))]))
    ctx.fill()
    ctx.arc(ix, iy, 6.5, 0, 2 * math.pi)
    ctx.set_source_rgb(0.03, 0.02, 0.02)
    ctx.fill()
    ctx.arc(ix - 4, iy - 4, 3.2, 0, 2 * math.pi)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    if red > 0:  # veias
        for a in (0.3, 2.8, 3.5):
            gfx.line(ctx, [(cx + math.cos(a) * rx, cy + math.sin(a) * ry * 0.8),
                           (cx + math.cos(a) * rx * 0.6, cy + math.sin(a + 0.2) * ry * 0.5)], 1.5, (0.85, 0.2, 0.25, red))
    # pálpebra superior (pesada quando cansado)
    lid = cy - ry + (2 * ry) * (1 - open_) * 0.95
    tilt = {"sad": -side * 6, "angry": side * 7, "neutral": 0}[brow]
    ctx.move_to(cx - rx - 4, cy - ry - 30)
    ctx.line_to(cx + rx + 4, cy - ry - 30)
    ctx.line_to(cx + rx + 4, lid - tilt)
    ctx.curve_to(cx + rx * 0.4, lid - tilt + 4, cx - rx * 0.4, lid + tilt + 4, cx - rx - 4, lid + tilt)
    ctx.close_path()
    ctx.set_source_rgb(*SKIN_SH)
    ctx.fill()
    ctx.restore()
    # contorno do olho e linha da pálpebra
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(1, ry / rx)
    ctx.arc(0, 0, rx, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_line_width(4)
    ctx.set_source_rgb(*INK)
    ctx.stroke()
    gfx.line(ctx, [(cx - rx - 2, lid + tilt + 1), (cx, lid + 4), (cx + rx + 2, lid - tilt + 1)], 6, INK)
    if tear:
        ctx.move_to(cx + side * 8, cy + ry + 2)
        ctx.curve_to(cx + side * 2, cy + ry + 18, cx + side * 14, cy + ry + 26, cx + side * 8, cy + ry + 2)
        ctx.set_source_rgba(0.6, 0.85, 1, 0.9)
        ctx.fill()


def brows(ctx, kind, y=-38):
    for sx in (-1, 1):
        if kind == "sad":
            pts = [(sx * 16, y - 10), (sx * 38, y - 4), (sx * 58, y + 4)]
        elif kind == "angry":
            pts = [(sx * 14, y + 8), (sx * 36, y - 2), (sx * 60, y - 10)]
        else:
            pts = [(sx * 16, y - 2), (sx * 38, y - 6), (sx * 60, y - 2)]
        gfx.line(ctx, pts, 11, (0.12, 0.08, 0.07))


def mouth(ctx, kind, y=58):
    if kind == "frown":
        gfx.line(ctx, [(-24, y + 6), (-8, y - 2), (8, y - 2), (24, y + 6)], 6, INK)
    elif kind == "flat":
        gfx.line(ctx, [(-18, y + 2), (0, y), (18, y + 3)], 6, INK)
    elif kind == "open":
        ctx.save()
        ctx.translate(-4, y + 4)
        ctx.scale(1, 0.75)
        ctx.arc(0, 0, 14, 0, 2 * math.pi)
        ctx.restore()
        gfx.fill_stroke(ctx, (0.35, 0.12, 0.12), 5)
    elif kind in ("smirk", "smile"):
        k = 1.0 if kind == "smile" else 0.6
        pts = [(-26, y - 4 * k), (-10, y + 8 * k), (10, y + 9 * k), (28, y - 10 * k)]
        if kind == "smirk":
            pts = [(-22, y + 2), (-6, y + 7), (12, y + 5), (28, y - 9)]
        gfx.line(ctx, pts, 6, INK)
        gfx.line(ctx, [(28, y - 9 * k), (32, y - 13 * k)], 5, INK)
    elif kind == "grit":
        gfx.rrect(ctx, -30, y - 10, 60, 24, 10)
        gfx.fill_stroke(ctx, (0.97, 0.95, 0.9), 5)
        gfx.line(ctx, [(-30, y + 2), (30, y + 2)], 3, INK)
        for x in (-15, 0, 15):
            gfx.line(ctx, [(x, y - 10), (x, y + 14)], 2.5, INK)


def sweat(ctx, x, y, s=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    ctx.move_to(0, -16)
    ctx.curve_to(10, 0, 10, 12, 0, 12)
    ctx.curve_to(-10, 12, -10, 0, 0, -16)
    gfx.fill_stroke(ctx, (0.75, 0.92, 1), 3)
    ctx.arc(-3, 4, 2.5, 0, 2 * math.pi)
    ctx.set_source_rgb(1, 1, 1)
    ctx.fill()
    ctx.restore()


def head(ctx, mood=None, light_dir=(-0.4, -0.5), glow=None):
    """Cabeça completa. mood: eye_open, brow, mouth, look, bags, red, sweat [(x,y)], tear.
    glow: (rgb, (x, y), r, força) luz colorida sobre a cara (ex.: telemóvel por baixo)."""
    m = dict(eye_open=1.0, brow="neutral", mouth="flat", look=(0, 0), bags=0.0, red=0.0, sweat=(), tear=False)
    m.update(mood or {})
    hair_back(ctx)
    ears(ctx, light_dir)
    head_path(ctx)
    gfx.fill_stroke(ctx, _lit_fill(ctx, SKIN, SKIN_SH, light_dir), 0)
    ctx.save()
    head_path(ctx)
    ctx.clip()
    if glow:
        rgb, (gx, gy), r, k = glow
        ctx.set_operator(cairo.OPERATOR_ADD)
        ctx.set_source(gfx.rad(ctx, gx, gy, r, [(0, (*rgb, k)), (1, (*rgb, 0))]))
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)
    # bochechas e sombra do lado escuro
    for sx in (-1, 1):
        gfx.glow_spot(ctx, sx * 62, 40, 30, (0.95, 0.45, 0.4), 0.18)
    ctx.restore()
    head_path(ctx)
    ctx.set_line_width(6)
    ctx.set_source_rgb(*INK)
    ctx.stroke()
    for sx in (-1, 1):
        eye(ctx, sx * 38, 6, m["eye_open"], m["look"], m["brow"], sx, m["red"], m["bags"], m["tear"] and sx > 0)
    # nariz pequeno com sombra e brilho
    gfx.smooth(ctx, [(-6, 26), (2, 22), (10, 30), (6, 40), (-6, 40)], True)
    ctx.set_source_rgba(*SKIN_SH, 0.55)
    ctx.fill()
    gfx.line(ctx, [(4, 40), (-6, 41)], 4, (*SKIN_DK, 0.9))
    mouth(ctx, m["mouth"])
    # sombra do cabelo na testa
    ctx.save()
    head_path(ctx)
    ctx.clip()
    ctx.set_source(gfx.lin(ctx, 0, -70, 0, -30, [(0, (0.2, 0.08, 0.08, 0.45)), (1, (0.2, 0.08, 0.08, 0))]))
    ctx.paint()
    ctx.restore()
    hair_front(ctx)
    brows(ctx, m["brow"], y=-30)
    for (x, y) in m["sweat"]:
        sweat(ctx, x, y)


def hand(ctx, x, y, ang=0.0, s=1.0, fist=False, fingers_up=True, pose=None, side=1, view="back", **kw):
    """Mão detalhada (lib/hands.py). Compatível com as chamadas antigas: fist=True → punho, senão relaxada."""
    from . import hands
    hands.hand(ctx, x, y, ang, s, pose or ("fist" if fist else "relaxed"), side, view, **kw)


def phone(ctx, x, y, w=52, h=96, ang=0.0, screen=(0.55, 0.8, 1.0)):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    gfx.rrect(ctx, -w / 2, -h / 2, w, h, 9)
    gfx.fill_stroke(ctx, (0.08, 0.08, 0.1), 4)
    gfx.rrect(ctx, -w / 2 + 5, -h / 2 + 6, w - 10, h - 12, 5)
    ctx.set_source(gfx.lin(ctx, 0, -h / 2, 0, h / 2, [(0, (*screen, 1)), (1, (screen[0] * 0.6, screen[1] * 0.7, screen[2], 1))]))
    ctx.fill()
    for k in range(4):  # "vídeos" no ecrã
        gfx.rrect(ctx, -w / 2 + 9, -h / 2 + 12 + k * 20, w - 18, 14, 3)
        ctx.set_source_rgba(1, 1, 1, 0.35)
        ctx.fill()
    ctx.restore()


def hoodie_torso(ctx, w=250, h=230, hunch=0.0):
    """Tronco com capuz caído atrás do pescoço; origem = centro da base do pescoço."""
    # capuz por trás
    gfx.smooth(ctx, [(-95, 10), (-80, -30), (0, -48), (80, -30), (95, 10), (0, 40)])
    gfx.fill_stroke(ctx, HOOD_SH, 5)
    # corpo
    sh = w / 2
    pts = [(-sh * 0.55, 0), (-sh, 30 + hunch * 20), (-sh * 1.05, h), (sh * 1.05, h), (sh, 30 + hunch * 20), (sh * 0.55, 0)]
    gfx.smooth(ctx, pts)
    gfx.fill_stroke(ctx, gfx.lin(ctx, -sh, 0, sh, h, [(0, (0.33, 0.34, 0.38)), (0.5, HOOD), (1, HOOD_SH)]), 6)
    # gola do capuz à frente + cordões cor de laranja
    gfx.smooth(ctx, [(-70, 6), (0, 34), (70, 6), (0, 54)])
    gfx.fill_stroke(ctx, (0.2, 0.21, 0.24), 5)
    for sx in (-1, 1):
        gfx.line(ctx, [(sx * 22, 34), (sx * 26, 80), (sx * 22, 112)], 6, ACCENT)
        ctx.arc(sx * 22, 116, 6, 0, 2 * math.pi)
        gfx.fill_stroke(ctx, (0.9, 0.9, 0.9), 3)
    # bolso canguru
    gfx.smooth(ctx, [(-70, h - 70), (70, h - 70), (86, h - 10), (-86, h - 10)])
    ctx.set_line_width(4)
    ctx.set_source_rgba(*INK, 0.6)
    ctx.stroke()


def sleeve(ctx, pts, lw=46):
    """Manga grossa por uma linha de pontos (ombro -> pulso), com contorno."""
    gfx.line(ctx, pts, lw + 10, INK)
    gfx.line(ctx, pts, lw, HOOD)
    gfx.line(ctx, [(p[0] + 6, p[1] - 6) for p in pts], lw * 0.35, (1, 1, 1, 0.07))
    # punho
    x, y = pts[-1]
    ctx.arc(x, y, lw * 0.52, 0, 2 * math.pi)
    gfx.fill_stroke(ctx, HOOD_SH, 5)


def lying_body_top(ctx, cx=960, head_y=400, s=1.55):
    """Deitado visto de cima: capuz amarrotado debaixo da cabeça, pescoço e ombros da camisola
    (desenhar ANTES da cabeça e do edredão). Liga a cabeça ao corpo."""
    ctx.save(); ctx.translate(cx, head_y + 100); ctx.scale(1, 0.62); ctx.arc(0, 0, 200, 0, 2 * math.pi); ctx.restore()
    gfx.fill_stroke(ctx, HOOD_SH, 6)
    gfx.smooth(ctx, [(cx - 170, head_y + 200), (cx, head_y + 175), (cx + 170, head_y + 200), (cx + 215, head_y + 360),
                     (cx + 210, head_y + 750), (cx - 210, head_y + 750), (cx - 215, head_y + 360)])
    gfx.fill_stroke(ctx, gfx.lin(ctx, cx - 210, 0, cx + 210, 0, [(0, (0.3, 0.31, 0.35)), (0.5, HOOD), (1, HOOD_SH)]), 6)
    # pescoço (pele) entre o queixo e a gola
    gfx.rrect(ctx, cx - 38, head_y + 120, 76, 80, 30)
    gfx.fill_stroke(ctx, gfx.lin(ctx, 0, head_y + 120, 0, head_y + 200, [(0, SKIN_SH), (1, SKIN)]), 5)
    # gola do capuz
    gfx.smooth(ctx, [(cx - 90, head_y + 185), (cx, head_y + 215), (cx + 90, head_y + 185), (cx, head_y + 240)])
    gfx.fill_stroke(ctx, (0.2, 0.21, 0.24), 5)
    for sx in (-1, 1):
        gfx.line(ctx, [(cx + sx * 30, head_y + 215), (cx + sx * 34, head_y + 300)], 7, ACCENT)


def phone_hands_back(ctx, cx, cy, w, h, ang=0.0, s=3.1):
    """Pega de telemóvel vista por quem o segura: mangas + mãos POR TRÁS do telemóvel (desenhar antes dele).
    Depois do telemóvel, chamar phone_thumbs() para os polegares na borda do ecrã."""
    from . import hands
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(ang)
    for side in (-1, 1):
        hx, hy = side * (w / 2 + 8), h * 0.33
        wx, wy = side * (w / 2 + 55), h * 0.43
        sleeve(ctx, [(side * (w / 2 + 480), h * 1.05), (side * (w / 2 + 220), h * 0.7), (wx, wy)], 36 * s)
        hands.hand(ctx, hx, hy, side * -0.95, s * 1.15, "grip", side)
    ctx.restore()


def phone_thumbs(ctx, cx, cy, w, h, ang=0.0, s=3.1):
    """Polegares pousados na borda do ecrã (desenhar depois do telemóvel)."""
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(ang)
    for side in (-1, 1):
        p0 = (side * (w / 2 + 20), h * 0.30)
        p1 = (side * (w / 2 - 7 * s), h * 0.235)
        gfx.line(ctx, [p0, p1], 17 * s + 7, INK)
        gfx.line(ctx, [p0, p1], 17 * s, SKIN)
        gfx.line(ctx, [(p0[0], p0[1] - 2 * s), (p1[0], p1[1] - 2 * s)], 3 * s, (1, 1, 1, 0.18))
        a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])  # unha
        ctx.save(); ctx.translate(p1[0] - math.cos(a) * 3 * s, p1[1] - math.sin(a) * 3 * s); ctx.rotate(a + math.pi / 2)
        ctx.scale(1, 1.2); ctx.arc(0, 0, 4.2 * s, 0, 2 * math.pi); ctx.restore()
        ctx.set_source_rgb(0.97, 0.79, 0.70); ctx.fill_preserve()
        ctx.set_line_width(1.2); ctx.set_source_rgba(*SKIN_DK, 0.35); ctx.stroke()
    ctx.restore()


def head_profile(ctx, mood=None, light=(0.0, -1.0)):
    """Cabeça de perfil (virada para a direita, +x), raio ~100, centro (0,0). mood: eye_open, brow, mouth, sweat, look."""
    m = dict(eye_open=0.9, brow="neutral", mouth="flat", sweat=(), red=0.0)
    m.update(mood or {})
    # cabelo de trás (por trás da cabeça)
    gfx.smooth(ctx, [(-112, 10), (-110, -60), (-70, -108), (0, -118), (60, -104), (40, -70), (-30, -40), (-80, 20)])
    gfx.fill_stroke(ctx, (0.1, 0.075, 0.07), 5)
    # cabeça: crânio redondo + queixo para a frente
    def path():
        gfx.smooth(ctx, [(0, -104), (70, -84), (100, -30), (104, 18), (96, 52), (70, 88), (20, 104), (-40, 98), (-88, 60), (-100, 0), (-80, -70)])
    path()
    ctx.set_source(gfx.rad(ctx, 30, -40, 170, [(0, SKIN), (0.6, SKIN), (1, SKIN_SH)], r0=10)); ctx.fill()
    path(); ctx.set_line_width(6); ctx.set_source_rgb(*INK); ctx.stroke()
    # nariz (saliência na frente) e boca
    gfx.smooth(ctx, [(96, 6), (118, 26), (112, 38), (98, 40)], closed=False)
    ctx.set_source_rgb(*SKIN); ctx.fill_preserve(); ctx.set_line_width(5); ctx.set_source_rgb(*INK); ctx.stroke()
    if m["mouth"] == "grit":
        gfx.rrect(ctx, 70, 54, 30, 18, 6); gfx.fill_stroke(ctx, (0.97, 0.95, 0.9), 4)
        gfx.line(ctx, [(70, 63), (100, 63)], 2.5, INK)
        gfx.line(ctx, [(85, 54), (85, 72)], 2.5, INK)
    elif m["mouth"] == "smile":
        gfx.line(ctx, [(70, 60), (86, 66), (100, 58)], 5, INK)
    else:
        gfx.line(ctx, [(72, 64), (98, 62)], 5, INK)
    # orelha
    ctx.save(); ctx.translate(-20, 10); ctx.scale(0.8, 1.1); ctx.arc(0, 0, 20, 0, 2 * math.pi); ctx.restore()
    gfx.fill_stroke(ctx, SKIN_SH, 5)
    gfx.line(ctx, [(-22, 0), (-14, 10), (-22, 20)], 3, (*SKIN_DK, 0.8))
    # olho (amêndoa de perfil) + pálpebra + sobrancelha
    ex, ey = 62, -6
    op = max(0.08, m["eye_open"])
    ctx.save(); ctx.translate(ex, ey); ctx.scale(0.75, op)
    ctx.arc(0, 0, 18, 0, 2 * math.pi); ctx.restore()
    gfx.fill_stroke(ctx, (1, 1 - 0.2 * m["red"], 1 - 0.25 * m["red"]), 4)
    if op > 0.25:
        ctx.arc(ex + 6, ey + 1, 8 * min(1, op + 0.2), 0, 2 * math.pi); ctx.set_source_rgb(0.25, 0.14, 0.09); ctx.fill()
        ctx.arc(ex + 7, ey + 1, 4 * min(1, op + 0.2), 0, 2 * math.pi); ctx.set_source_rgb(0.03, 0.02, 0.02); ctx.fill()
        ctx.arc(ex + 4, ey - 3, 2, 0, 2 * math.pi); ctx.set_source_rgb(1, 1, 1); ctx.fill()
    gfx.line(ctx, [(ex - 14, ey - 18 * op + 2), (ex + 14, ey - 18 * op)], 5, INK)
    bt = {"angry": ((40, -40), (84, -26)), "sad": ((40, -30), (84, -40)), "neutral": ((40, -38), (84, -36))}[m["brow"]]
    gfx.line(ctx, list(bt), 10, (0.12, 0.08, 0.07))
    # franja e topo do cabelo (por cima)
    gfx.smooth(ctx, [(-80, -70), (-30, -112), (40, -112), (92, -70), (78, -48), (66, -68), (52, -46), (34, -72), (14, -50),
                     (-4, -76), (-30, -60), (-60, -40)])
    gfx.fill_stroke(ctx, gfx.lin(ctx, -40, -120, 40, -40, [(0, (0.22, 0.17, 0.15)), (0.6, (0.1, 0.075, 0.07)), (1, (0.05, 0.04, 0.04))]), 5)
    gfx.line(ctx, [(-40, -96), (0, -104), (30, -100)], 5, (1, 1, 1, 0.12))
    for (sx, sy) in m["sweat"]:
        sweat(ctx, sx, sy)
