"""Mãos detalhadas da personagem: palma/costas com volume, 4 dedos com 3 falanges que dobram, polegar com 2,
unhas, nós dos dedos e rugas. Poses prontas (open, relaxed, grip, point, fist, pen, thumb_tap).

Coordenadas locais: (0, 0) = centro da mão; dedos para cima (-y) com ang=0. side=+1 mão direita, -1 esquerda.
view="back" (costas da mão para a câmara) ou "palm". A unidade é igual à mão antiga (s=1 ≈ 45 px de largura).
"""
import math

import cairo

from . import gfx
from .gfx import INK

SKIN = (0.93, 0.74, 0.60)
SKIN_LT = (0.98, 0.83, 0.70)
SKIN_SH = (0.66, 0.45, 0.38)
SKIN_DK = (0.45, 0.28, 0.26)
NAIL = (0.97, 0.79, 0.70)       # rosado, perto da cor da pele
FOLD = (0.80, 0.58, 0.48)       # dedos dobrados (sombra suave, não castanho)

# x da base, ângulo base (rad, a partir de cima), falanges, largura
FINGERS = [(-22, -0.10, (20, 14, 11), 18.5),   # indicador (do lado do polegar)
           (-7, -0.02, (23, 15, 12), 19.5),    # médio
           (8, 0.06, (21, 14, 11), 18.5),      # anelar
           (22, 0.15, (16, 11, 9), 16.0)]      # mindinho

POSES = {
    "open": ([0.05, 0.03, 0.05, 0.08], (-1.0, 0.1)),
    "relaxed": ([0.3, 0.35, 0.42, 0.5], (-0.7, 0.25)),
    "grip": ([0.62, 0.62, 0.66, 0.7], (-0.35, 0.35)),
    "point": ([0.0, 0.95, 1.0, 1.0], (-0.25, 0.75)),
    "fist": ([1.0, 1.0, 1.0, 1.0], (0.35, 0.95)),
    "pen": ([0.35, 0.55, 0.9, 0.95], (-0.45, 0.45)),
    "thumb_tap": ([0.55, 0.6, 0.65, 0.7], (-0.15, 0.05)),
}
SCALE = 0.5  # para a mão nova ter o mesmo tamanho da antiga


def _seg(ctx, p0, p1, w0, w1, col, lw):
    """Segmento cónico (falange) com pontas redondas."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1e-3
    nx, ny = -dy / L, dx / L
    a = math.atan2(dy, dx)
    ctx.new_path()
    ctx.move_to(p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2)
    ctx.line_to(p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2)
    ctx.arc(p1[0], p1[1], w1 / 2, a + math.pi / 2, a - math.pi / 2)
    ctx.line_to(p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2)
    ctx.arc(p0[0], p0[1], w0 / 2, a - math.pi / 2, a + math.pi / 2)
    ctx.close_path()
    gfx.fill_stroke(ctx, col, lw)


def _finger_chain(base, ang0, lens, w, curl, view):
    """Pontos projetados de um dedo. Dobrar = rodar para dentro do ecrã → encurta (cos) e pode voltar para trás."""
    pts = [base]
    ws = [w]
    cum = 0.0
    dirs = []
    bends = (0.95, 1.35, 0.95)
    x, y = base
    for k, L in enumerate(lens):
        cum += curl * bends[k]
        proj = L * math.cos(cum)
        x += math.sin(ang0) * proj
        y += -math.cos(ang0) * proj
        pts.append((x, y))
        ws.append(w * (0.95 ** (k + 1)))
        dirs.append(math.cos(cum))
    return pts, ws, dirs


def hand(ctx, x, y, ang=0.0, s=1.0, pose="open", side=1, view="back", curls=None, thumb=None, light=(0.0, -1.0)):
    c0, th = POSES.get(pose, POSES["open"])
    curls = curls or c0
    th_ang, th_curl = thumb or th
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    ctx.scale(s * SCALE * side, s * SCALE)
    ctx.translate(0, 34)  # origem no centro da mão
    lw = 3.6 / (s * SCALE) * min(1.6, max(0.8, s))
    chains = []
    for (bx, a0, lens, w), cu in zip(FINGERS, curls):
        pts, ws, dirs = _finger_chain((bx, -52), a0, lens, w, cu, view)
        chains.append((pts, ws, dirs, cu))
    back = view == "back"

    def finger_segments(front):
        segs = []
        for pts, ws, dirs, cu in chains:
            for k in range(3):
                vis = dirs[k] >= 0
                show = (vis if front else not vis) if back else front
                if show:
                    segs.append((pts[k], pts[k + 1], ws[k], ws[k + 1], dirs[k]))
        return segs

    def stroke_segs(segs):
        # contorno de todos os segmentos primeiro, depois o enchimento: dedos contínuos, sem anéis nas juntas
        for p0, p1, w0, w1, d in segs:
            gfx.line(ctx, [p0, p1], (w0 + w1) / 2 + 2 * lw, INK)
        for p0, p1, w0, w1, d in segs:
            gfx.line(ctx, [p0, p1], (w0 + w1) / 2, SKIN)
        for p0, p1, w0, w1, d in segs:  # dobra: só uma linha fina na junta, sem manchas
            if d <= 0.35:
                a = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) + math.pi / 2
                r = (w0 + w1) * 0.22
                gfx.line(ctx, [(p0[0] - math.cos(a) * r, p0[1] - math.sin(a) * r), (p0[0] + math.cos(a) * r, p0[1] + math.sin(a) * r)],
                         lw * 0.45, (*SKIN_DK, 0.4))
        for p0, p1, w0, w1, d in segs:  # brilho lateral
            if d > 0.35:
                a = math.atan2(p1[1] - p0[1], p1[0] - p0[0]) + math.pi / 2
                o = (w0 + w1) * 0.18
                gfx.line(ctx, [(p0[0] + math.cos(a) * o, p0[1] + math.sin(a) * o), (p1[0] + math.cos(a) * o, p1[1] + math.sin(a) * o)],
                         (w0 + w1) * 0.12, (1, 1, 1, 0.18))

    def draw_fingers(front):
        stroke_segs(finger_segments(front))
        if not front:
            return
        for pts, ws, dirs, cu in chains:
            if back and dirs[2] > 0.55:  # unha
                tx, ty = pts[3]
                px, py = pts[2]
                a = math.atan2(ty - py, tx - px)
                ctx.save(); ctx.translate(tx - math.cos(a) * 4, ty - math.sin(a) * 4); ctx.rotate(a + math.pi / 2)
                ctx.scale(1, 1.25); ctx.arc(0, 0, ws[3] * 0.26, 0, 2 * math.pi); ctx.restore()
                ctx.set_source_rgb(*NAIL); ctx.fill_preserve()
                ctx.set_line_width(lw * 0.35); ctx.set_source_rgba(*SKIN_DK, 0.35); ctx.stroke()
                ctx.arc(tx - math.cos(a) * 5 - 1.5, ty - math.sin(a) * 5 - 1.5, ws[3] * 0.08, 0, 2 * math.pi)
                ctx.set_source_rgba(1, 1, 1, 0.5); ctx.fill()
            for k in (1, 2):  # rugas nas articulações
                if dirs[k - 1] > 0.5:
                    (ax, ay), (bx2, by2) = pts[k], pts[k - 1]
                    a = math.atan2(ay - by2, ax - bx2) + math.pi / 2
                    r = ws[k] * 0.26
                    gfx.line(ctx, [(ax - math.cos(a) * r, ay - math.sin(a) * r), (ax + math.cos(a) * r, ay + math.sin(a) * r)],
                             lw * 0.4, (*SKIN_DK, 0.3))

    def draw_thumb():
        base = (-27, -14)
        L1, L2 = 18, 15
        a1 = th_ang
        p1 = (base[0] + math.sin(a1) * L1, base[1] - math.cos(a1) * L1)
        a2 = a1 + th_curl * 1.1
        k2 = 1 - 0.35 * th_curl
        p2 = (p1[0] + math.sin(a2) * L2 * k2, p1[1] - math.cos(a2) * L2 * k2)
        stroke_segs([(base, p1, 23, 20, 1), (p1, p2, 20, 18, 1)])
        if back and th_curl < 0.7:
            a = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
            ctx.save(); ctx.translate(p2[0] - math.cos(a) * 4, p2[1] - math.sin(a) * 4); ctx.rotate(a + math.pi / 2)
            ctx.scale(1, 1.25); ctx.arc(0, 0, 4.2, 0, 2 * math.pi); ctx.restore()
            ctx.set_source_rgb(*NAIL); ctx.fill_preserve()
            ctx.set_line_width(lw * 0.35); ctx.set_source_rgba(*SKIN_DK, 0.35); ctx.stroke()

    thumb_front = (th_ang > -0.1) == back  # polegar cruzado à frente (punho) só na vista das costas
    if back:
        draw_fingers(front=False)
    if not thumb_front:
        draw_thumb()
    # costas / palma da mão
    gfx.smooth(ctx, [(-19, 2), (-30, -18), (-33, -42), (-24, -56), (0, -59), (23, -56), (32, -44), (29, -18), (20, 2)])
    lx, ly = light
    pal = gfx.rad(ctx, lx * 20, -35 + ly * 20, 60, [(0, SKIN_LT), (0.6, SKIN), (1, SKIN_SH)], r0=4)
    gfx.fill_stroke(ctx, pal, lw)
    if back:
        for (bx, a0, lens, w), cu in zip(FINGERS, curls):  # covinhas dos nós (só com a mão fechada)
            if cu > 0.5:
                ctx.arc(bx, -52, w * 0.35, math.pi * 1.15, math.pi * 1.85)
                ctx.set_line_width(lw * 0.5); ctx.set_source_rgba(*SKIN_DK, 0.35); ctx.stroke()
    else:
        gfx.line(ctx, [(-22, -28), (0, -35), (22, -38)], lw * 0.5, (*SKIN_DK, 0.35))  # linhas da palma
        gfx.line(ctx, [(-18, -12), (-8, -24)], lw * 0.5, (*SKIN_DK, 0.3))
    draw_fingers(front=True)
    if thumb_front:
        draw_thumb()
    # pulso
    gfx.line(ctx, [(-18, 6), (0, 9), (18, 6)], lw * 0.5, (*SKIN_DK, 0.4))
    ctx.restore()
