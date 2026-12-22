"""Mãos de luva de cartoon para os bonecos 3D do `r3d` (vindas do #022 v7, agora partilhadas).

`hand_parts(J, side, fwd, curl)` = cápsulas 3D da mão (palma, 4 dedos, polegar; curl 1 = punho com nós dos dedos)
e traços finos entre os dedos. `draw_hand(ctx, cam, J, side, fwd, curl, col=...)` desenha com UM só contorno (preto
de todas as partes primeiro, depois o branco por cima). Também aceita uma posição de pulso explícita (`wrist=`).
Mão por trás do tronco desenha-se antes do boneco, à frente depois.
"""
import cairo
import numpy as np

from . import r3d
from .rig import capsule

HAND_COL = (0.95, 0.96, 0.97)
def hand_parts(J, side, fwd, curl, wrist=None):
    """Partes 3D da mão (cápsulas) + linhas entre os dedos. fwd = para onde apontam os dedos; curl 0..1 (1 = punho)."""
    w = J["hand" + side] if wrist is None else np.asarray(wrist, float)
    f = r3d.norm(np.asarray(fwd, float))
    up = r3d.v(0, 1, 0)
    rgt = r3d.norm(np.cross(up, f)) if abs(f[1]) < 0.9 else r3d.norm(np.cross(r3d.v(0, 0, 1), f))
    dn = r3d.norm(np.cross(f, rgt))                 # costas da mão para cima, palma para baixo
    sg = 1 if side == "R" else -1
    c = min(1.0, max(0.0, curl))
    if c >= 0.85:                                    # punho fechado: bola + nós dos dedos + polegar por cima
        ctr = w + f * 0.065
        parts = [(w, 0.046, ctr, 0.078)]
        seps = []
        for i, off in enumerate((-0.036, -0.012, 0.012, 0.036)):
            k = ctr + f * 0.055 + rgt * off * 1.25 + dn * 0.015
            parts.append((k - f * 0.012, 0.025, k + dn * 0.022, 0.024))
            if i < 3:
                m = ctr + f * 0.052 + rgt * (off + 0.012) + dn * 0.006
                seps.append((m - dn * 0.012, m + dn * 0.020))
        tb = w + f * 0.040 - rgt * 0.065 * sg
        parts.append((tb, 0.026, ctr + f * 0.035 + rgt * 0.012 * sg - dn * 0.040, 0.022))
        return parts, seps
    palm = w + f * 0.045
    parts = [(w, 0.040, palm, 0.050), (palm - rgt * 0.022, 0.044, palm + rgt * 0.022, 0.044)]
    seps = []
    offs = (-0.042, -0.014, 0.014, 0.042)
    lens = (0.088, 0.102, 0.096, 0.076)
    for i, (off, ln) in enumerate(zip(offs, lens)):
        base = palm + f * 0.035 + rgt * off * (1 - 0.25 * c)
        spread = rgt * off * 0.9 * (1 - c)
        mid = base + f * ln * 0.55 * (1 - 0.45 * c) + dn * ln * 0.55 * c + spread * 0.5
        tip = mid + f * ln * 0.45 * (1 - 1.1 * c) + dn * ln * 0.50 * c + spread * 0.5
        parts.append((base, 0.0175, mid, 0.0165))
        parts.append((mid, 0.0165, tip, 0.014))
        if i < 3:
            nb = palm + f * 0.035 + rgt * (off + 0.014) * (1 - 0.25 * c)
            seps.append((nb - f * 0.012, nb + f * 0.012 * (1 - c) + dn * 0.012 * c))
    tb = w + f * 0.030 - rgt * 0.050 * sg
    tm = tb + f * 0.030 - rgt * 0.022 * sg + dn * 0.012
    tt = tm + f * 0.026 * (1 - 0.6 * c) + rgt * 0.010 * sg * c + dn * 0.02 * c
    parts.append((tb, 0.020, tm, 0.018))
    parts.append((tm, 0.018, tt, 0.015))
    return parts, seps


def draw_hand(ctx, cam, J, side, fwd, curl=0.0, lw=0.016, col=None, wrist=None, line=(0.02, 0.02, 0.025),
              scale=1.0, seps_on=True):
    """Luva chapada: contorno preto de toda a mão primeiro, depois o branco por cima (um só contorno exterior),
    e traços finos a separar os dedos. Escala com a perspetiva; muito pequena não se desenha."""
    w = J["hand" + side] if wrist is None else np.asarray(wrist, float)
    if cam.depth(w) < 0.15 or 0.05 * cam.scale(w) < 2.5:
        return
    parts, seps = hand_parts(J, side, fwd, curl, wrist)
    if scale != 1.0:
        parts = [(w + (a - w) * scale, ra * scale, w + (b - w) * scale, rb * scale) for a, ra, b, rb in parts]
        seps = [(w + (a - w) * scale, w + (b - w) * scale) for a, b in seps]
    if not seps_on:
        seps = []
    ww = lw * cam.scale(J["chest"])
    col = HAND_COL if col is None else col
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    ctx.new_path()
    for a, ra, b, rb in parts:
        capsule(ctx, cam.px(a), ra * cam.scale(a) + ww, cam.px(b), rb * cam.scale(b) + ww)
    ctx.set_source_rgb(*line)
    ctx.fill()
    ctx.new_path()
    for a, ra, b, rb in parts:
        capsule(ctx, cam.px(a), ra * cam.scale(a), cam.px(b), rb * cam.scale(b))
    g_a, g_b = cam.px(parts[0][0]), cam.px(parts[-1][2])
    gr = cairo.LinearGradient(g_a[0], g_a[1], g_b[0], g_b[1])
    gr.add_color_stop_rgb(0, *col)
    gr.add_color_stop_rgb(1, *(np.array(col) * 0.93))
    ctx.set_source(gr)
    ctx.fill()
    sc = cam.scale(w)
    if 0.05 * sc > 9:
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for a, b in seps:
            ctx.move_to(*cam.px(a))
            ctx.line_to(*cam.px(b))
        ctx.set_line_width(max(1.0, ww * 0.55))
        ctx.set_source_rgba(0.02, 0.02, 0.025, 0.85)
        ctx.stroke()
    ctx.restore()


