"""Boneco de capuz PREENCHIDO (#010 v2): corpo cheio escuro com contorno néon na cor da personagem,
capuz com a cara na sombra e dois olhos a brilhar, e o NOME escrito no peito como numa camisola.

Usa as mesmas poses de `lib/stick.py` (dicionário head/neck/hip/knee*/foot*/elb*/hand*, ~120 px de altura)
e desenha-se no sistema de coordenadas local (o chamador faz translate/scale, como em `neon.figure`):

    for c in (ctx, gctx): c.save(); c.translate(x, y); c.scale(k, k)
    hoodie.draw(ctx, gctx, pose, col, name="FEAR")
    for c in (ctx, gctx): c.restore()
"""
import math

import cairo

from .core import FONT
from . import stick as S

LEG_W, ARM_W, OL = 12.5, 10.0, 1.7          # larguras (unidades locais) e contorno
SHOULDER, HIPW = 17.0, 13.5                 # meias-larguras do tronco
HOOD_R = 15.5


def _dark(col, k=0.13):
    return tuple(0.015 + c * k for c in col)


def _lite(col, k=0.55):
    return tuple(c + (1 - c) * k for c in col)


def _limbs(c, p, keys):
    for a, b, d in keys:
        c.move_to(*p[a])
        c.line_to(*p[b])
        c.line_to(*p[d])


def _group(ctx, gctx, p, keys, w, col, fill, alpha, glow):
    for c in (ctx, gctx):
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
    gctx.set_source_rgba(*col, 0.6 * glow * alpha)       # brilho só no contorno (anel)
    gctx.set_line_width(w + 2 * OL + 3)
    _limbs(gctx, p, keys)
    gctx.stroke()
    gctx.save()
    gctx.set_operator(cairo.OPERATOR_DEST_OUT)
    gctx.set_source_rgba(0, 0, 0, 0.9)
    gctx.set_line_width(max(1.0, w - 2 * OL))
    _limbs(gctx, p, keys)
    gctx.stroke()
    gctx.restore()
    ctx.set_source_rgba(0, 0, 0, 0.6 * alpha)            # sombra escura (lê-se sobre luz)
    ctx.set_line_width(w + 2 * OL + 6)
    _limbs(ctx, p, keys)
    ctx.stroke()
    ctx.set_source_rgba(*col, alpha)
    ctx.set_line_width(w + 2 * OL)
    _limbs(ctx, p, keys)
    ctx.stroke()
    ctx.set_source_rgba(*fill, alpha)
    ctx.set_line_width(w)
    _limbs(ctx, p, keys)
    ctx.stroke()


def _torso_path(c, p):
    n, h = p["neck"], p["hip"]
    ux, uy = n[0] - h[0], n[1] - h[1]
    L = math.hypot(ux, uy) + 1e-6
    ux, uy = ux / L, uy / L
    vx, vy = -uy, ux
    top = (n[0] + ux * 4, n[1] + uy * 4)
    bot = (h[0] - ux * 5, h[1] - uy * 5)
    pts = [(top[0] + vx * SHOULDER, top[1] + vy * SHOULDER), (top[0] - vx * SHOULDER, top[1] - vy * SHOULDER),
           (bot[0] - vx * HIPW, bot[1] - vy * HIPW), (bot[0] + vx * HIPW, bot[1] + vy * HIPW)]
    c.move_to(*pts[0])
    for q in pts[1:]:
        c.line_to(*q)
    c.close_path()
    return (ux, uy), (vx, vy), top, bot


def _fit_text(ctx, txt, max_w, max_h):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(10)
    e = ctx.text_extents(txt)
    s = min(max_w / max(e.x_advance, 1e-3), max_h / 10 * 1.0) * 10
    return s


class _Null:
    """Contexto que ignora tudo (estilo sem brilho)."""
    def __getattr__(self, name):
        return lambda *a, **k: None


_NULL = _Null()
STYLE = "neon"


def draw(ctx, gctx, p, col, name=None, alpha=1.0, glow=0.9, stripes=False, gloves=None, eyes=True,
         name_col=None, style=None, rot0=0.0, belt=False):
    """Desenha o boneco de capuz. gloves = cor das luvas de boxe (None = punhos simples).
    style: "neon" (contorno néon com brilho), "soft" (néon reduzido) ou "flat" (sem néon: corpo de cor sólida
    com contorno escuro)."""
    if alpha <= 0.01:
        return
    style = style or STYLE
    fill = _dark(col)
    if style == "flat":
        fill = tuple(0.06 + 0.62 * c for c in col)
        name_col = name_col or (1, 1, 1)
        line = (0.03, 0.03, 0.05)
        gctx = _NULL
        glow = 0.0
        col_line = line
    elif style == "soft":
        fill = tuple(0.03 + 0.30 * c for c in col)
        glow *= 0.25
        col_line = tuple(0.15 + 0.7 * c for c in col)
    else:
        col_line = col
    col_eye = col
    col = col_line
    # pernas, tronco, braços, capuz (de trás para a frente)
    _group(ctx, gctx, p, [("hip", "kneeL", "footL"), ("hip", "kneeR", "footR")], LEG_W, col, fill, alpha, glow)
    for c in (ctx, gctx):
        c.set_line_join(cairo.LINE_JOIN_ROUND)
    (ux, uy), (vx, vy), top, bot = _torso_path(gctx, p)
    gctx.set_source_rgba(*col, 0.6 * glow * alpha)
    gctx.set_line_width(2 * OL + 3)
    gctx.stroke()
    _torso_path(ctx, p)
    ctx.set_source_rgba(0, 0, 0, 0.6 * alpha)
    ctx.set_line_width(2 * OL + 6)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*fill, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*col, alpha)
    ctx.set_line_width(2 * OL)
    ctx.stroke()
    ang = math.atan2(uy, ux) + math.pi / 2          # rotação do texto (base perpendicular ao tronco)
    while ang > math.pi:
        ang -= 2 * math.pi
    while ang < -math.pi:
        ang += 2 * math.pi
    wa = ang + rot0                                 # ângulo no ecrã (rot0 = rotação já aplicada pelo chamador)
    while wa > math.pi:
        wa -= 2 * math.pi
    while wa < -math.pi:
        wa += 2 * math.pi
    if abs(wa) > math.pi / 2:                       # nunca de pernas para o ar
        ang += math.pi
    if stripes:                                     # camisola de árbitro
        ctx.save()
        _torso_path(ctx, p)
        ctx.clip()
        ctx.set_source_rgba(0.9, 0.9, 0.95, 0.85 * alpha)
        for i in range(-3, 4):
            cx, cy = (top[0] + bot[0]) / 2 + vx * i * 6.5, (top[1] + bot[1]) / 2 + vy * i * 6.5
            ctx.move_to(cx + ux * 40, cy + uy * 40)
            ctx.line_to(cx - ux * 40, cy - uy * 40)
        ctx.set_line_width(2.6)
        ctx.stroke()
        ctx.restore()
    else:                                           # bolso canguru
        mx, my = bot[0] + ux * 9, bot[1] + uy * 9
        ctx.set_source_rgba(*col, 0.45 * alpha)
        ctx.set_line_width(0.9)
        ctx.move_to(mx + vx * 8 + ux * 6, my + vy * 8 + uy * 6)
        ctx.line_to(mx + vx * 10, my + vy * 10)
        ctx.line_to(mx - vx * 10, my - vy * 10)
        ctx.line_to(mx - vx * 8 + ux * 6, my - vy * 8 + uy * 6)
        ctx.stroke()
    if belt and name:                               # cinto dos calções com o nome (lê-se mesmo com braços à frente)
        bx, by = bot[0] + ux * 4, bot[1] + uy * 4
        ctx.save()
        ctx.translate(bx, by)
        ctx.rotate(math.atan2(uy, ux) + math.pi / 2)
        ctx.rectangle(-HIPW - 1, -4.2, 2 * HIPW + 2, 8.4)
        ctx.set_source_rgba(0.04, 0.04, 0.05, alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(0.95, 0.8, 0.3, alpha)
        ctx.set_line_width(0.8)
        ctx.stroke()
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        bs = min(_fit_text(ctx, name, 2 * HIPW - 3, 6.5), 6.5)
        ctx.set_font_size(bs)
        e = ctx.text_extents(name)
        ctx.move_to(-e.x_advance / 2, bs * 0.36)
        ctx.text_path(name)
        ctx.set_source_rgba(1.0, 0.85, 0.35, alpha)
        ctx.fill()
        ctx.restore()
    q = dict(p)
    q["shL"] = (top[0] - vx * SHOULDER * 0.62 - ux * 4, top[1] - vy * SHOULDER * 0.62 - uy * 4)
    q["shR"] = (top[0] + vx * SHOULDER * 0.62 - ux * 4, top[1] + vy * SHOULDER * 0.62 - uy * 4)
    if q["handL"][0] > q["handR"][0] and vx > 0:      # pose espelhada: troca os ombros
        q["shL"], q["shR"] = q["shR"], q["shL"]
    _group(ctx, gctx, q, [("shL", "elbL", "handL"), ("shR", "elbR", "handR")], ARM_W, col, fill, alpha, glow)
    # mãos
    for s_ in ("L", "R"):
        hx, hy = p["hand" + s_]
        r = 7.5 if gloves else 4.6
        gc = gloves or col
        if style == "flat" and gloves:
            gc = gloves
        gctx.set_source_rgba(*gc, 0.6 * glow * alpha)
        gctx.set_line_width(2 * OL + 3)
        gctx.arc(hx, hy, r, 0, 2 * math.pi)
        gctx.stroke()
        ctx.arc(hx, hy, r, 0, 2 * math.pi)
        ctx.set_source_rgba(*((gc if style == "flat" else _dark(gc, 0.45)) if gloves else fill), alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(*gc, alpha)
        ctx.set_line_width(OL)
        ctx.stroke()
    # nome no peito (depois dos braços só se os braços não o taparem: escreve-se antes dos braços cruzados)
    if name:
        cx = bot[0] + (top[0] - bot[0]) * 0.62
        cy = bot[1] + (top[1] - bot[1]) * 0.62
        maxw = (SHOULDER + HIPW) * 0.92
        sz = min(_fit_text(ctx, name, maxw, 11), 11)
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(ang)
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(sz)
        e = ctx.text_extents(name)
        ctx.move_to(-e.x_advance / 2, sz * 0.36)
        ctx.text_path(name)
        nc = name_col or _lite(col, 0.45)
        ctx.set_source_rgba(0, 0, 0, 0.9 * alpha)
        ctx.set_line_width(max(0.9, sz * 0.16))
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
        ctx.set_source_rgba(*nc, alpha)
        ctx.fill()
        ctx.restore()
        gctx.save()
        gctx.translate(cx, cy)
        gctx.rotate(ang)
        gctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        gctx.set_font_size(sz)
        gctx.move_to(-e.x_advance / 2, sz * 0.36)
        gctx.text_path(name)
        gctx.set_source_rgba(*col, 0.5 * glow * alpha)
        gctx.fill()
        gctx.restore()
    # capuz
    hx, hy = p["head"]
    hang = ang
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(hang)
    gctx.save()
    gctx.translate(hx, hy)
    gctx.rotate(hang)
    gctx.set_source_rgba(*col, 0.6 * glow * alpha)
    gctx.set_line_width(2 * OL + 3)

    def hood(c):
        c.move_to(-HOOD_R * 0.95, HOOD_R * 0.75)
        c.curve_to(-HOOD_R * 1.15, -HOOD_R * 0.2, -HOOD_R * 0.75, -HOOD_R * 1.15, 0, -HOOD_R * 1.18)
        c.curve_to(HOOD_R * 0.75, -HOOD_R * 1.15, HOOD_R * 1.15, -HOOD_R * 0.2, HOOD_R * 0.95, HOOD_R * 0.75)
        c.curve_to(HOOD_R * 0.5, HOOD_R * 1.05, -HOOD_R * 0.5, HOOD_R * 1.05, -HOOD_R * 0.95, HOOD_R * 0.75)
        c.close_path()
    hood(gctx)
    gctx.stroke()
    hood(ctx)
    ctx.set_source_rgba(0, 0, 0, 0.6 * alpha)
    ctx.set_line_width(2 * OL + 6)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*fill, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*col, alpha)
    ctx.set_line_width(2 * OL)
    ctx.stroke()
    # abertura da cara (sombra) e olhos
    ctx.save()
    ctx.translate(0, 2.5)
    ctx.scale(1.0, 1.08)
    ctx.arc(0, 0, 9.6, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0.0, 0.0, 0.0, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*col, 0.6 * alpha)
    ctx.set_line_width(0.9)
    ctx.stroke()
    if eyes:
        ec = _lite(col_eye, 0.6) if style != "flat" else (0.95, 0.95, 1.0)
        for sx in (-3.7, 3.7):
            gctx.set_source_rgba(*ec, glow * alpha)
            gctx.arc(sx, 2.0, 3.6, 0, 2 * math.pi)
            gctx.fill()
            ctx.save()
            ctx.translate(sx, 2.0)
            ctx.scale(1.0, 0.62)
            ctx.arc(0, 0, 2.1, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgba(*ec, alpha)
            ctx.fill()
    # cordões do capuz
    ctx.set_source_rgba(*col, 0.7 * alpha)
    ctx.set_line_width(0.9)
    for sx in (-4.5, 4.5):
        ctx.move_to(sx, 12.5)
        ctx.line_to(sx * 1.1, 20)
    ctx.stroke()
    ctx.restore()
    gctx.restore()


def billboard(ctx, gctx, x, y, k, p, col, name=None, alpha=1.0, glow=0.9, tilt=0.0, sy=1.0, **kw):
    """Desenha com os pés em (x, y) no ecrã, escala k, rotação tilt e esmagamento vertical sy."""
    for c in (ctx, gctx):
        c.save()
        c.translate(x, y)
        c.rotate(tilt)
        c.scale(k, k * sy)
    draw(ctx, gctx, p, col, name, alpha, glow, **kw)
    for c in (ctx, gctx):
        c.restore()


def reflection(ctx, gctx, x, y, k, p, col, alpha=0.22, tilt=0.0, sy=1.0, **kw):
    """Reflexo no chão (espelhado nos pés), esbatido."""
    ctx.push_group()
    dummy = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)
    g2 = cairo.Context(dummy)
    for c in (ctx,):
        c.save()
        c.translate(x, y)
        c.rotate(-tilt)
        c.scale(k, -k * sy * 0.8)
    draw(ctx, g2, p, col, None, 1.0, 0.0, **kw)
    ctx.restore()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


REF_SHIRT = (0.86, 0.90, 0.96)
REF_SKIN = (0.80, 0.64, 0.52)


def referee(ctx, gctx, p, alpha=1.0, glow=0.5, style=None):
    """Árbitro de boxe: camisa clara de manga curta, laço preto, calças e sapatos pretos, cabeça descoberta
    (cabelo curto), sem capuz. Mesmas poses dos bonecos."""
    if alpha <= 0.01:
        return
    style = style or STYLE
    line = (0.03, 0.03, 0.05) if style == "flat" else (0.85, 0.88, 0.95)
    g = _NULL if style == "flat" else gctx
    gl = 0.0 if style == "flat" else glow * (0.25 if style == "soft" else 1.0)
    pants, shirt, skin = (0.07, 0.07, 0.09), REF_SHIRT, REF_SKIN

    def grp(keys, w, fillc):
        for c in (ctx,):
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
        if gl > 0:
            g.set_source_rgba(*line, 0.5 * gl * alpha)
            g.set_line_width(w + 2 * OL + 3)
            _limbs(g, p2, keys)
            g.stroke()
        ctx.set_source_rgba(*line, alpha)
        ctx.set_line_width(w + 2 * OL)
        _limbs(ctx, p2, keys)
        ctx.stroke()
        ctx.set_source_rgba(*fillc, alpha)
        ctx.set_line_width(w)
        _limbs(ctx, p2, keys)
        ctx.stroke()
    p2 = dict(p)
    grp([("hip", "kneeL", "footL"), ("hip", "kneeR", "footR")], LEG_W * 0.9, pants)
    for s_ in ("L", "R"):                       # sapatos
        fx, fy = p["foot" + s_]
        ctx.save()
        ctx.translate(fx + (-2 if s_ == "L" else 2), fy)
        ctx.scale(1.6, 0.8)
        ctx.arc(0, 0, 5, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(0.02, 0.02, 0.03, alpha)
        ctx.fill()
    (ux, uy), (vx, vy), top, bot = _torso_path(ctx, p)
    ctx.set_source_rgba(*shirt, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*line, alpha)
    ctx.set_line_width(2 * OL)
    ctx.stroke()
    # cinto preto, botões, colarinho e laço
    ctx.set_source_rgba(0.03, 0.03, 0.04, alpha)
    ctx.set_line_width(3.2)
    ctx.move_to(bot[0] + vx * HIPW, bot[1] + vy * HIPW)
    ctx.line_to(bot[0] - vx * HIPW, bot[1] - vy * HIPW)
    ctx.stroke()
    for k in range(3):
        bx, by = bot[0] + ux * (9 + 8 * k), bot[1] + uy * (9 + 8 * k)
        ctx.arc(bx, by, 0.9, 0, 2 * math.pi)
        ctx.fill()
    nx, ny = top[0] - ux * 3, top[1] - uy * 3
    for sgn in (-1, 1):                         # laço
        ctx.move_to(nx, ny)
        ctx.line_to(nx + vx * 6 * sgn + ux * 2.6, ny + vy * 6 * sgn + uy * 2.6)
        ctx.line_to(nx + vx * 6 * sgn - ux * 2.6, ny + vy * 6 * sgn - uy * 2.6)
        ctx.close_path()
    ctx.fill()
    # braços: manga curta clara até ao cotovelo, antebraço de pele
    p2["shL"] = (top[0] - vx * SHOULDER * 0.62 - ux * 4, top[1] - vy * SHOULDER * 0.62 - uy * 4)
    p2["shR"] = (top[0] + vx * SHOULDER * 0.62 - ux * 4, top[1] + vy * SHOULDER * 0.62 - uy * 4)
    for s_ in ("L", "R"):
        p2["mid" + s_] = p2["elb" + s_]
    grp([("shL", "elbL", "elbL"), ("shR", "elbR", "elbR")], ARM_W * 1.15, shirt)
    grp([("elbL", "elbL", "handL"), ("elbR", "elbR", "handR")], ARM_W * 0.75, skin)
    for s_ in ("L", "R"):
        hx, hy = p["hand" + s_]
        ctx.arc(hx, hy, 4.2, 0, 2 * math.pi)
        ctx.set_source_rgba(*skin, alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(*line, alpha)
        ctx.set_line_width(OL)
        ctx.stroke()
    # cabeça descoberta com cabelo curto
    hx, hy = p["head"]
    ang = math.atan2(uy, ux) + math.pi / 2
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(ang)
    ctx.arc(0, 0, 12.5, 0, 2 * math.pi)
    ctx.set_source_rgba(*skin, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(*line, alpha)
    ctx.set_line_width(2 * OL)
    ctx.stroke()
    ctx.arc(0, 0, 12.5, math.pi * 1.08, math.pi * 1.92)
    ctx.close_path()
    ctx.set_source_rgba(0.08, 0.06, 0.05, alpha)
    ctx.fill()
    ctx.restore()


def profile(ctx, k, col, name=None, alpha=1.0, glove=(0.92, 0.92, 0.95), facing=1, guard=1.0, line=(0.03, 0.03, 0.05)):
    """Boneco de capuz DE PERFIL (sem néon), a olhar para `facing` (+1 direita). Origem = pescoço, escala k.
    Tronco e capuz de lado (um olho só), braço da frente em guarda com a luva perto do queixo."""
    fill = tuple(0.06 + 0.62 * c for c in col)
    back = tuple(0.04 + 0.42 * c for c in col)
    ctx.save()
    ctx.scale(k * facing, k)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)

    def outline(fc, w=2 * OL):
        ctx.set_source_rgba(*fc, alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(*line, alpha)
        ctx.set_line_width(w)
        ctx.stroke()

    def limb(pts, w, fc):
        for wd, c in ((w + 2 * OL, line), (w, fc)):
            ctx.set_source_rgba(*c, alpha)
            ctx.set_line_width(wd)
            ctx.move_to(*pts[0])
            for q in pts[1:]:
                ctx.line_to(*q)
            ctx.stroke()
    # braço de trás (mais escuro)
    limb([(4, 6), (20, 26), (24, 4 - 18 * guard)], ARM_W, back)
    ctx.arc(24, 4 - 18 * guard, 8.2, 0, 2 * math.pi)
    outline(tuple(0.7 * c for c in glove))
    # tronco de lado (ligeiramente inclinado para a frente)
    ctx.move_to(-11, -2)
    ctx.curve_to(-14, 20, -13, 40, -11, 60)
    ctx.line_to(11, 60)
    ctx.curve_to(13, 40, 15, 18, 12, -2)
    ctx.close_path()
    outline(fill)
    if name:
        ctx.save()
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        sz = min(_fit_text(ctx, name, 20, 10), 10)
        ctx.set_font_size(sz)
        e = ctx.text_extents(name)
        if facing < 0:
            ctx.scale(-1, 1)
        ctx.move_to(-e.x_advance / 2, 44 + sz * 0.36)
        ctx.text_path(name)
        ctx.set_source_rgba(0, 0, 0, 0.9 * alpha)
        ctx.set_line_width(sz * 0.16)
        ctx.stroke_preserve()
        ctx.set_source_rgba(1, 1, 1, alpha)
        ctx.fill()
        ctx.restore()
    # capuz de perfil: cabeça redonda, capuz a cair para trás, abertura da cara virada para a frente
    ctx.save()
    ctx.translate(2, -20)
    ctx.move_to(-15, 14)
    ctx.curve_to(-22, -2, -16, -22, 0, -19)
    ctx.curve_to(14, -18, 18, -6, 17, 4)
    ctx.curve_to(16, 13, 10, 18, 2, 18)
    ctx.curve_to(-6, 22, -12, 22, -15, 14)
    ctx.close_path()
    outline(fill)
    ctx.save()                                   # abertura da cara (sombra)
    ctx.translate(9.5, 1.5)
    ctx.scale(0.62, 1.0)
    ctx.arc(0, 0, 9.5, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0, 0, 0, alpha)
    ctx.fill()
    ctx.save()                                   # um olho
    ctx.translate(12.2, 0.5)
    ctx.scale(0.55, 0.75)
    ctx.arc(0, 0, 2.3, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0.95, 0.95, 1.0, alpha)
    ctx.fill()
    ctx.move_to(-8, -14)                         # costura do capuz
    ctx.curve_to(-2, -6, 0, 6, -2, 16)
    ctx.set_source_rgba(*line, 0.45 * alpha)
    ctx.set_line_width(0.9)
    ctx.stroke()
    ctx.restore()
    # braço da frente em guarda: ombro -> cotovelo em baixo -> luva junto ao queixo
    limb([(-2, 6), (14, 30), (22, 6 - 22 * guard)], ARM_W, fill)
    ctx.arc(22, 6 - 22 * guard, 8.5, 0, 2 * math.pi)
    outline(glove)
    ctx.restore()
