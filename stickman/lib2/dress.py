"""Bonecos 3D do `r3d` com ROUPA (#025 School vs Self-taught).

O corpo continua chapado (cabeça e mãos brancas, contorno preto), mas cada segmento pode ter a cor da roupa:
`Outfit(top=, sleeve="long"|"short"|None, pants=, shoes=, coat=, tie=, hood=, backpack=, steth=, mask=,
gradcap=, gown=, bandage=, collar=)`. Acessórios desenhados em 3D presos ao esqueleto: gravata + gola em V de camisa,
capuz amontoado atrás do pescoço com cordões, mochila (caixa nas costas + alças), bata comprida (aba por cima das
coxas), estetoscópio ao pescoço, máscara cirúrgica (na cara ou descida ao queixo), barrete de formatura, ligadura.
`solve(pose)` = `r3d.solve` + direção da cara (`hf`). `draw(ctx, cam, J, outfit, hands)` desenha tudo por ordem de
profundidade; `eyes` = olhos pequenos (abertos/fechados/arregalados) quando a cara está para a câmara.
"""
import math

import cairo
import numpy as np

from . import r3d
from .hands import draw_hand
from .rig import capsule
from .r3d import v

LINE = (0.02, 0.02, 0.025)
SKIN = (0.975, 0.975, 0.97)
BLUE = (0.16, 0.42, 0.86)          # médico: SEMPRE azul
BLUE_D = (0.10, 0.27, 0.60)
RED = (0.86, 0.12, 0.14)           # empreendedor: SEMPRE vermelho
RED_D = (0.58, 0.07, 0.09)
SUIT = (0.17, 0.18, 0.21)
SUIT_B = (0.20, 0.22, 0.30)        # fato do médico (azul-marinho muito escuro)
JEANS = (0.27, 0.33, 0.46)
KHAKI = (0.62, 0.55, 0.42)
SHOE = (0.12, 0.10, 0.09)
SNEAK = (0.92, 0.92, 0.93)
SCRUB = (0.22, 0.50, 0.86)
COAT = (0.985, 0.985, 0.98)
GOWN = (0.10, 0.10, 0.12)
MASK = (0.62, 0.82, 0.90)


def dk(c, k=0.82):
    return tuple(x * k for x in c)


class Outfit(dict):
    def __getattr__(self, k):
        return self.get(k)


def _elbows(J):
    """Cotovelos com pólo estável: preferência "para baixo, um pouco para fora e para trás", projetada no plano
    perpendicular ao braço. Nunca fica paralela ao braço nas posições comuns (mão à cara, por cima da cabeça,
    em frente), por isso o cotovelo não salta de lado (o pólo do r3d invertia com a mão à frente do ombro)."""
    f, r = J["f"], J["r"]
    tu = J["tu"]
    for side, sg in (("L", -1), ("R", 1)):
        d = r3d.norm(J["hand" + side] - J["sh" + side])
        up = max(0.0, min(1.0, float(np.dot(d, tu)) + 0.2))      # mão acima do ombro -> cotovelo para a frente
        pole = -tu * 0.8 + r * (0.35 * sg) + f * (-0.5 + 0.9 * up)
        J["elb" + side], J["hand" + side] = r3d.ik3(J["sh" + side], J["hand" + side], r3d.L_UA, r3d.L_FA, pole)


def solve(pose):
    J = r3d.solve(pose)
    _elbows(J)
    hf, _ = r3d.basis(pose["yaw"] + pose.get("head_yaw", 0.0))
    hu = r3d.norm(J["head"] - J["ntop"])
    J["hf"] = r3d.norm(hf - hu * float(np.dot(hf, hu)))
    J["hu"] = hu
    return J


def _faces_cam(cam, p, n):
    return float(np.dot(r3d.norm(cam.pos - p), n)) > 0.05


def _poly3(ctx, cam, pts):
    ctx.new_path()
    ctx.move_to(*cam.px(pts[0]))
    for p in pts[1:]:
        ctx.line_to(*cam.px(p))
    ctx.close_path()


def _fill_stroke(ctx, col, w, line=LINE, a=1.0):
    ctx.set_source_rgba(*col, a)
    ctx.fill_preserve()
    ctx.set_source_rgba(*line, a)
    ctx.set_line_width(w)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def far_side(cam, J):
    return "L" if cam.depth(J["hipL"]) > cam.depth(J["hipR"]) else "R"


# ---------------------------------------------------------------- partes com cor
LEG_COUNT = {}
THIN = [1.0]           # grossura do tronco (mudada por `proportions`)
HAND_SCALE = 0.70      # luva proporcional ao corpo (a de 1.0 tinha ~20 cm e o punho era maior que a cara)
HANDS = False          # #025: o dono prefere bonecos SEM mãos (o braço acaba numa ponta redonda)


def _segments(J, o):
    """(lado, a, ra, b, rb, cor, grupo) para todos os tubos do corpo; grupo "leg" ou "arm"."""
    R = r3d.R
    S = []
    top = o.top or SKIN
    for side in ("L", "R"):
        hip, knee, ank, toe = J["hip" + side], J["knee" + side], J["ank" + side], J["toe" + side]
        pants = o.pants or SKIN
        if o.gown:
            m = r3d.lerp(knee, ank, 0.35)
            S.append((side, hip, R["th"] * 1.25, knee, R["th"] * 1.25, o.gown))
            S.append((side, knee, R["sh"] * 1.2, m, R["sh"] * 1.25, o.gown))
            S.append((side, m, R["sh"] * 0.95, ank, R["sh"] * 0.9, pants))
        elif o.coat:
            m = r3d.lerp(hip, knee, 0.72)
            S.append((side, m, R["th"] * 0.98, knee, R["th"] * 0.95, pants))
            S.append((side, hip, R["th"] * 1.02, m, R["th"] * 1.0, o.coat))
            S.append((side, knee, R["sh"], ank, R["sh"] * 0.9, pants))
        else:
            S.append((side, hip, R["th"], knee, R["th"] * 0.95, pants))
            S.append((side, knee, R["sh"], ank, R["sh"] * 0.9, pants))
        S.append((side, ank, R["foot"] * 1.05, toe, R["foot"] * 0.95, o.shoes or SKIN))
        S[:] = [x if len(x) == 7 else x + ("leg",) for x in S]
        sh, elb, hand = J["sh" + side], J["elb" + side], J["hand" + side]
        slv = o.coat or o.gown or (top if o.sleeve in ("long", "short") else SKIN)
        S.append((side, sh, R["ua"] * (1.12 if o.coat or o.gown else 1.0), elb, R["ua"] * 0.98, slv))
        if o.sleeve == "long" or o.coat or o.gown:
            cuff = r3d.lerp(elb, hand, 0.86)
            S.append((side, elb, R["fa"] * 1.06, cuff, R["fa"] * 1.06, slv))
            S.append((side, cuff, R["fa"] * 0.9, hand, R["fa"] * (0.9 if HANDS else 1.12), SKIN))
        else:
            S.append((side, elb, R["fa"], hand, R["fa"] * (1.05 if HANDS else 1.15), SKIN))
        S[:] = [x if len(x) == 7 else x + ("arm",) for x in S]
    return S


def _torso_col(o):
    return o.coat or o.gown or o.top or SKIN


def draw(ctx, cam, J, o, hands=None, lw=0.016, line=LINE, alpha=1.0, eyes_state=None, look=None,
         before_hands=None, only=None):
    """Boneco vestido. hands = {"L": (fwd_vec|None, curl), "R": ...}; None = mão solta a apontar ao longo do antebraço.
    before_hands(ctx) = objeto agarrado (carta, pasta…) desenhado por cima do corpo e por baixo das mãos.
    only="legs" desenha só as pernas; only="upper" o resto (para meter uma mesa/cobertor entre as duas passagens);
    only="body" = tronco + cabeça (sem braços nem pernas); only="arms" = só os braços."""
    o = Outfit(o or {})
    sc = cam.scale(J["chest"])
    w = lw * sc
    fs = far_side(cam, J)
    dlr = cam.depth(J["hipL"]) - cam.depth(J["hipR"])
    kfar = {"L": min(1.0, max(0.0, 0.5 + dlr / 0.10)), "R": min(1.0, max(0.0, 0.5 - dlr / 0.10))}
    items = []        # (depth, kind, payload)
    for side, a, ra, b, rb, col, grp in _segments(J, o):
        if (only == "legs" and grp != "leg") or (only in ("upper", "arms") and grp == "leg") or \
                (only == "body" and grp in ("leg", "arm")):
            continue
        d = (cam.depth(a) + cam.depth(b)) / 2
        if side in kfar:
            col = dk(col, 1.0 - 0.14 * kfar[side])
        items.append((d, "cap", (a, ra, b, rb, col)))
    tu = J["tu"]
    pel, nb = J["pel"], J["nb"]
    tcol = _torso_col(o)
    if only in ("legs", "arms"):
        items.sort(key=lambda it: -it[0])
        ctx.save()
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        for d, kind, pl in items:
            a, ra, b, rb, col = pl
            pa, pb = cam.px(a), cam.px(b)
            ctx.new_path()
            capsule(ctx, pa, ra * cam.scale(a) + w, pb, rb * cam.scale(b) + w)
            ctx.set_source_rgba(*line, alpha)
            ctx.fill()
            ctx.new_path()
            capsule(ctx, pa, ra * cam.scale(a), pb, rb * cam.scale(b))
            ctx.set_source_rgba(*col, alpha)
            ctx.fill()
        ctx.restore()
        return
    dT = (cam.depth(pel) + cam.depth(nb)) / 2
    items.append((dT, "torso", tcol))
    front = _faces_cam(cam, J["chest"], J["f"])
    dfront = dT - 0.004
    if o.collar or o.tie or o.vcol:
        items.append((dfront, "fn", lambda: _shirt_v(ctx, cam, J, o, w)))
    if o.tie and front:
        items.append((dfront - 0.001, "fn", lambda: _tie(ctx, cam, J, o.tie, w)))
    if o.hood:
        hc = nb - J["f"] * 0.085 + tu * 0.02
        items.append((cam.depth(hc), "fn", lambda: _hood(ctx, cam, J, o.hood, w)))
        if front:
            items.append((dfront - 0.002, "fn", lambda: _strings(ctx, cam, J, w)))
    if o.backpack:
        items.append((cam.depth(J["chest"] - J["f"] * 0.17), "fn", lambda: _backpack(ctx, cam, J, o.backpack, w)))
        if front:
            items.append((dfront - 0.003, "fn", lambda: _straps(ctx, cam, J, o.backpack, w)))
    if o.steth and front:
        items.append((dfront - 0.004, "fn", lambda: _steth(ctx, cam, J, w, float(o.steth))))
    # cabeça
    hd = cam.depth(J["head"]) - 0.06
    items.append((hd, "head", None))
    if o.bun:
        bc = J["head"] + r3d.norm(J["hu"] * 0.55 - J["hf"] * 0.85) * r3d.HEAD_R * 1.02
        items.append((cam.depth(bc) - 0.06, "fn", lambda: _bun(ctx, cam, bc, o.bun if o.bun is not True else
                                                               (o.hair or (0.2, 0.15, 0.1)), w)))
    if o.satchel:
        items.append((cam.depth(J["pel"] - J["r"] * 0.20), "fn", lambda: _satchel(ctx, cam, J, o.satchel, w)))
    # mãos por trás do tronco (mais longe da câmara do que o peito/bacia) desenham-se antes do corpo
    hands = hands or {}
    back_hands = []
    dch = min(cam.depth(J["chest"]), cam.depth(J["pel"]))
    for side in ("L", "R"):
        if cam.depth(J["hand" + side]) > dch + 0.06:
            back_hands.append(side)
    items.sort(key=lambda it: -it[0])
    for side in (back_hands if HANDS else ()):
        _one_hand(ctx, cam, J, side, hands.get(side), fs)
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    for d, kind, pl in items:
        if kind == "cap":
            a, ra, b, rb, col = pl
            pa, pb = cam.px(a), cam.px(b)
            sa, sb = ra * cam.scale(a), rb * cam.scale(b)
            ctx.new_path()
            capsule(ctx, pa, sa + w, pb, sb + w)
            ctx.set_source_rgba(*line, alpha)
            ctx.fill()
            ctx.new_path()
            capsule(ctx, pa, sa, pb, sb)
            ctx.set_source_rgba(*col, alpha)
            ctx.fill()
        elif kind == "fn":
            pl()
        elif kind == "torso":
            _torso(ctx, cam, J, o, pl, w, line, alpha)
        else:
            _head(ctx, cam, J, o, w, line, alpha, eyes_state, look)
    ctx.restore()
    if before_hands is not None:
        before_hands(ctx)
    # mãos (as da frente)
    for side in (("L", "R") if HANDS else ()):
        if side not in back_hands:
            _one_hand(ctx, cam, J, side, hands.get(side), fs)


def _one_hand(ctx, cam, J, side, spec, fs):
    fwd, curl = (None, 0.25) if spec is None else spec
    if fwd is None:
        fwd = r3d.norm(J["hand" + side] - J["elb" + side])
    col = (0.95, 0.96, 0.97) if side != fs else (0.88, 0.89, 0.90)
    draw_hand(ctx, cam, J, side, fwd, curl, col=col, scale=HAND_SCALE, seps_on=False)


def _torso_shapes(cam, J, o):
    """Peças do tronco (cápsulas em ecrã + polígonos): ombros, peito, cintura, ancas, aba da bata."""
    f, r, tu = J["f"], J["r"], J["tu"]
    pel, nb = J["pel"], J["nb"]
    k = THIN[0]
    caps = [
        (J["shL"] + r * 0.01, 0.060 * k, J["shR"] - r * 0.01, 0.060 * k),         # linha dos ombros
        (nb - tu * 0.07, 0.112 * k, pel + tu * 0.24, 0.094 * k),                  # peito -> cintura
        (pel + tu * 0.24, 0.092 * k, pel + tu * 0.02, 0.098 * k),                  # cintura -> bacia
        (J["hipL"], 0.070 * k, J["hipR"], 0.070 * k),                              # ancas
    ]
    polys = []
    if o.coat or o.gown:
        ln = 0.36 if o.coat else 0.50
        a0, a1 = pel - r * 0.17 + tu * 0.04, pel + r * 0.17 + tu * 0.04
        b0, b1 = pel - r * 0.21 - tu * ln, pel + r * 0.21 - tu * ln
        # um pouco para a frente acompanhando as coxas
        k = (J["kneeL"] + J["kneeR"]) / 2 - pel
        k = k - tu * float(np.dot(k, tu))
        fwd = r3d.norm(k) * min(0.18, float(np.linalg.norm(k)) * 0.45) if np.linalg.norm(k) > 1e-3 else f * 0
        polys.append([a0, a1, b1 + fwd, b0 + fwd])
    return caps, polys


def _torso(ctx, cam, J, o, col, w, line, alpha):
    caps, polys = _torso_shapes(cam, J, o)
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    # pescoço primeiro: o tronco tapa-lhe a base (de costas e de cima já não aparece por cima das costas)
    a, b = J["nb"] - J["tu"] * 0.04, J["ntop"]
    for pad, c in ((w, line), (0.0, SKIN)):
        ctx.new_path()
        capsule(ctx, cam.px(a), 0.042 * cam.scale(a) + pad, cam.px(b), 0.040 * cam.scale(b) + pad)
        ctx.set_source_rgba(*c, alpha)
        ctx.fill()
    for pad, c in ((w, line), (0.0, col)):
        ctx.new_path()
        for a, ra, b, rb in caps:
            capsule(ctx, cam.px(a), ra * cam.scale(a) + pad, cam.px(b), rb * cam.scale(b) + pad)
        ctx.set_source_rgba(*c, alpha)
        ctx.fill()
        for P in polys:
            ctx.new_path()
            pts = [cam.px(p) for p in P]
            ctx.move_to(*pts[0])
            for q in pts[1:]:
                ctx.line_to(*q)
            ctx.close_path()
            if pad:
                ctx.set_line_width(2 * pad)
                ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                ctx.set_source_rgba(*line, alpha)
                ctx.stroke_preserve()
            ctx.set_source_rgba(*c, alpha)
            ctx.fill()
    ctx.restore()


def _head(ctx, cam, J, o, w, line, alpha, eyes_state, look):
    c = cam.px(J["head"])
    r = r3d.HEAD_R * cam.scale(J["head"])
    ctx.new_path()
    ctx.arc(c[0], c[1], r + w, 0, 2 * math.pi)
    ctx.set_source_rgba(*line, alpha)
    ctx.fill()
    ctx.arc(c[0], c[1], r, 0, 2 * math.pi)
    ctx.set_source_rgba(*SKIN, alpha)
    ctx.fill()
    if o.hair:
        _hair(ctx, cam, J, o.hair, w, c, r)
    if eyes_state:
        eyes(ctx, cam, J, eyes_state, look)
    if o.bandage:
        _band(ctx, cam, J, w)
    if o.mask:
        _mask(ctx, cam, J, o.mask, w)
    if o.gradcap:
        _gradcap(ctx, cam, J, o.gradcap, w)
    if o.cap:
        _cap(ctx, cam, J, o.cap, w)


# ---------------------------------------------------------------- acessórios
def _shirt_v(ctx, cam, J, o, w):
    if not _faces_cam(cam, J["chest"], J["f"]):
        return
    f, r, tu, nb = J["f"], J["r"], J["tu"], J["nb"]
    R = 0.118
    a = nb - tu * 0.035 + f * R * 0.70 - r * 0.07
    b = nb - tu * 0.035 + f * R * 0.70 + r * 0.07
    c = nb - tu * 0.22 + f * R * 1.0
    _poly3(ctx, cam, [a, b, c])
    _fill_stroke(ctx, o.vcol or (0.97, 0.97, 0.96), max(1, w * 0.6))


def _tie(ctx, cam, J, col, w):
    f, r, tu, nb, pel = J["f"], J["r"], J["tu"], J["nb"], J["pel"]
    R = 0.118
    k0 = nb - tu * 0.055 + f * (R * 0.85)
    k1 = nb - tu * 0.095 + f * (R * 0.95)
    tip = pel + tu * 0.17 + f * (r3d.R["pel"] * 1.15)
    m = r3d.lerp(k1, tip, 0.8)
    knot = [k0 - r * 0.020, k0 + r * 0.020, k1 + r * 0.014, k1 - r * 0.014]
    blade = [k1 - r * 0.014, k1 + r * 0.014, m + r * 0.032, tip, m - r * 0.032]
    _poly3(ctx, cam, blade)
    _fill_stroke(ctx, col, max(1, w * 0.6))
    _poly3(ctx, cam, knot)
    _fill_stroke(ctx, dk(col, 0.8), max(1, w * 0.6))


def _hood(ctx, cam, J, col, w):
    f, r, tu, nb = J["f"], J["r"], J["tu"], J["nb"]
    a = nb - f * 0.075 - r * 0.07 + tu * 0.0
    b = nb - f * 0.075 + r * 0.07 + tu * 0.0
    pa, pb = cam.px(a), cam.px(b)
    sa = 0.065 * cam.scale(a)
    sb = 0.065 * cam.scale(b)
    ctx.new_path()
    capsule(ctx, pa, sa + w, pb, sb + w)
    ctx.set_source_rgb(*LINE)
    ctx.fill()
    ctx.new_path()
    capsule(ctx, pa, sa, pb, sb)
    ctx.set_source_rgb(*dk(col, 0.86))
    ctx.fill()


def _strings(ctx, cam, J, w):
    f, r, tu, nb = J["f"], J["r"], J["tu"], J["nb"]
    R = 0.118
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sg in (-1, 1):
        a = nb - tu * 0.05 + f * R * 0.8 + r * 0.03 * sg
        b = a - tu * 0.13 + f * 0.012
        ctx.move_to(*cam.px(a))
        ctx.line_to(*cam.px(b))
    ctx.set_source_rgb(0.97, 0.95, 0.93)
    ctx.set_line_width(max(1.5, w * 0.9))
    ctx.stroke()


def _obox(ctx, cam, c, ax, ex, col, w):
    """Caixa orientada: centro c, eixos ax (3 vetores unitários), meias-medidas ex."""
    faces = []
    for i in range(3):
        for sg in (-1, 1):
            n = ax[i] * sg
            fc = c + n * ex[i]
            j, k = (i + 1) % 3, (i + 2) % 3
            pts = [fc + ax[j] * ex[j] * a + ax[k] * ex[k] * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            if float(np.dot(cam.pos - fc, n)) > 0:
                faces.append((n, pts))
    for n, pts in faces:
        lk = 0.72 + 0.28 * max(0.0, float(np.dot(n, r3d.norm(v(-0.3, 1, -0.4)))))
        _poly3(ctx, cam, pts)
        _fill_stroke(ctx, tuple(min(1, x * lk) for x in col), w)


def _backpack(ctx, cam, J, col, w):
    f, r, tu = J["f"], J["r"], J["tu"]
    c = J["chest"] - f * 0.165 - tu * 0.02
    _obox(ctx, cam, c, (r, tu, f), (0.135, 0.19, 0.065), col, w)
    # bolso da frente (do lado de fora, nas costas)
    pc = c - f * 0.07 - tu * 0.08
    if float(np.dot(cam.pos - pc, -f)) > 0:
        _poly3(ctx, cam, [pc - r * 0.09 - tu * 0.06, pc + r * 0.09 - tu * 0.06, pc + r * 0.09 + tu * 0.05,
                          pc - r * 0.09 + tu * 0.05])
        _fill_stroke(ctx, dk(col, 0.85), max(1, w * 0.7))


def _straps(ctx, cam, J, col, w):
    f, r, tu, nb = J["f"], J["r"], J["tu"], J["nb"]
    R = 0.118
    for sg in (-1, 1):
        a = nb - tu * 0.03 + r * 0.10 * sg + f * 0.03
        b = J["chest"] - tu * 0.10 + r * 0.085 * sg + f * R * 0.85
        pa, pb = cam.px(a), cam.px(b)
        s = 0.018 * cam.scale(a)
        ctx.new_path()
        capsule(ctx, pa, s + w * 0.6, pb, s + w * 0.6)
        ctx.set_source_rgb(*LINE)
        ctx.fill()
        ctx.new_path()
        capsule(ctx, pa, s, pb, s)
        ctx.set_source_rgb(*dk(col, 0.9))
        ctx.fill()


def _steth(ctx, cam, J, w, a=1.0):
    f, r, tu, nb = J["f"], J["r"], J["tu"], J["nb"]
    R = 0.118
    pts = []
    for k in np.linspace(-1, 1, 15):
        ang = k * math.pi * 0.5
        p = nb - tu * 0.03 + r * (0.085 * math.sin(ang)) + f * (R * 0.55 * math.cos(ang) - 0.02)
        pts.append(p)
    left = [pts[0] - tu * 0.05 * i + f * 0.01 * i for i in range(1, 5)]
    right = [pts[-1] - tu * 0.04 * i + f * 0.01 * i for i in range(1, 4)]
    path = list(reversed(left)) + pts + right
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if a <= 0.01:
        return
    for col, lw in ((LINE, 0.022), ((0.30, 0.32, 0.36), 0.012)):
        ctx.new_path()
        ctx.move_to(*cam.px(path[0]))
        for p in path[1:]:
            ctx.line_to(*cam.px(p))
        ctx.set_source_rgba(*col, a)
        ctx.set_line_width(lw * cam.scale(nb))
        ctx.stroke()
    disc = path[0]
    c = cam.px(disc)
    rr = 0.026 * cam.scale(disc)
    ctx.arc(c[0], c[1], rr + w * 0.6, 0, 2 * math.pi)
    ctx.set_source_rgba(*LINE, a)
    ctx.fill()
    ctx.arc(c[0], c[1], rr, 0, 2 * math.pi)
    ctx.set_source_rgba(0.78, 0.80, 0.84, a)
    ctx.fill()


def _head_pt(J, fw, up, side):
    hf, hu = J["hf"], J["hu"]
    rt = r3d.norm(np.cross(hu, hf))
    d = r3d.norm(hf * fw + hu * up + rt * side)
    return J["head"] + d * r3d.HEAD_R * 1.01, d


def _mask(ctx, cam, J, mode, w):
    k = 0.0 if mode == "face" else (1.0 if mode == "neck" else float(mode))
    u0, u1 = -0.05 + (-0.62 + 0.05) * k, -0.62 + (-0.95 + 0.62) * k
    s0, s1 = 0.78 + (0.70 - 0.78) * k, 0.62 + (0.45 - 0.62) * k
    rows = [(u0, s) for s in np.linspace(-s0, s0, 9)] + [(u1, s) for s in np.linspace(s1, -s1, 9)]
    P, ok = [], 0
    for up, side in rows:
        fw = math.sqrt(max(0.0, 1 - up * up - side * side * 0.6))
        p, d = _head_pt(J, fw, up, side * 0.9)
        P.append(p)
        ok += _faces_cam(cam, p, d)
    if ok < 6:
        return
    _poly3(ctx, cam, P)
    _fill_stroke(ctx, MASK, max(1, w * 0.7))


def _band(ctx, cam, J, w):
    P1, P2 = [], []
    for s in np.linspace(-1, 1, 13):
        ang = s * math.pi * 0.62
        for up, L in ((0.42, P1), (0.18, P2)):
            p, d = _head_pt(J, math.cos(ang) * math.sqrt(1 - up * up), up, math.sin(ang) * math.sqrt(1 - up * up))
            if _faces_cam(cam, p, d):
                L.append(p)
    if len(P1) < 3 or len(P2) < 3:
        return
    _poly3(ctx, cam, P1 + P2[::-1])
    _fill_stroke(ctx, (0.93, 0.92, 0.88), max(1, w * 0.6))


def _gradcap(ctx, cam, J, col, w):
    hu, hf = J["hu"], J["hf"]
    rt = r3d.norm(np.cross(hu, hf))
    top = J["head"] + hu * (r3d.HEAD_R * 1.12)
    base = J["head"] + hu * (r3d.HEAD_R * 0.55)
    pa, pb = cam.px(base), cam.px(top)
    s = r3d.HEAD_R * 0.88 * cam.scale(top)
    ctx.new_path()
    capsule(ctx, pa, s + w, pb, s + w)
    ctx.set_source_rgb(*LINE)
    ctx.fill()
    ctx.new_path()
    capsule(ctx, pa, s, pb, s)
    ctx.set_source_rgb(*col)
    ctx.fill()
    a1, a2 = r3d.norm(hf + rt), r3d.norm(hf - rt)
    L = 0.21
    board = [top + a1 * L, top + a2 * L, top - a1 * L, top - a2 * L]
    _poly3(ctx, cam, board)
    _fill_stroke(ctx, dk(col, 1.25) if max(col) < 0.3 else col, max(1, w * 0.8))
    tas = top + rt * 0.0
    end = top + a2 * L * 0.95 - hu * 0.09
    ctx.move_to(*cam.px(tas))
    ctx.line_to(*cam.px(top + a2 * L * 0.95))
    ctx.line_to(*cam.px(end))
    ctx.set_source_rgb(1.0, 0.78, 0.18)
    ctx.set_line_width(max(1.5, 0.012 * cam.scale(top)))
    ctx.stroke()


def _sphere_cap(ctx, cam, J, col, elev, w, R=None):
    """Pinta a parte da cabeça acima de uma linha de elevação elev(a) (a = azimute à volta do eixo da cabeça, 0 = cara):
    quadrículas na esfera viradas para a câmara (funciona de qualquer ângulo), depois o contorno visível da linha."""
    hf, hu = J["hf"], J["hu"]
    rt = r3d.norm(np.cross(hu, hf))
    R = R or r3d.HEAD_R * 1.01
    c0 = J["head"]
    A = np.linspace(0, 2 * math.pi, 37)
    rows = 6

    def pt(a, k):
        e0 = elev(a)
        e = e0 + (1.0 - e0) * k
        ce = math.sqrt(max(0.0, 1 - e * e))
        d = hf * (math.cos(a) * ce) + rt * (math.sin(a) * ce) + hu * e
        return c0 + d * R, d
    ctx.save()
    for i in range(len(A) - 1):
        for j in range(rows):
            p00, d00 = pt(A[i], j / rows)
            p10, _ = pt(A[i + 1], j / rows)
            p11, _ = pt(A[i + 1], (j + 1) / rows)
            p01, _ = pt(A[i], (j + 1) / rows)
            mid = (p00 + p11) / 2
            if float(np.dot(cam.pos - mid, mid - c0)) <= 0:
                continue
            _poly3(ctx, cam, [p00, p10, p11, p01])
            ctx.set_source_rgb(*col)
            ctx.fill_preserve()
            ctx.set_line_width(1.0)
            ctx.stroke()
    ctx.set_source_rgb(*LINE)
    ctx.set_line_width(max(1, w * 0.7))
    for i in range(len(A) - 1):
        a, b = pt(A[i], 0)[0], pt(A[i + 1], 0)[0]
        mid = (a + b) / 2
        if float(np.dot(cam.pos - mid, mid - c0)) > 0:
            ctx.move_to(*cam.px(a))
            ctx.line_to(*cam.px(b))
    ctx.stroke()
    ctx.restore()


def _hair(ctx, cam, J, col, w, c, r):
    """Cabelo: calote no alto e atrás da cabeça (linha do cabelo alta à frente, baixa atrás)."""
    _sphere_cap(ctx, cam, J, col, lambda a: 0.48 + 0.24 * math.cos(a), w)     # testa alta, lados bem acima dos olhos


def _bun(ctx, cam, bc, col, w):
    x, y = cam.px(bc)
    rr = r3d.HEAD_R * 0.45 * cam.scale(bc)
    ctx.new_path()
    ctx.arc(x, y, rr + w, 0, 2 * math.pi)
    ctx.set_source_rgb(*LINE)
    ctx.fill()
    ctx.arc(x, y, rr, 0, 2 * math.pi)
    ctx.set_source_rgb(*col)
    ctx.fill()


def _cap(ctx, cam, J, col, w):
    """Boné de farda (carteiro): calote da cabeça acima de uma faixa horizontal (como o cabelo) + pala à frente."""
    hu, hf = J["hu"], J["hf"]
    rt = r3d.norm(np.cross(hu, hf))
    R = r3d.HEAD_R
    c = cam.px(J["head"])
    r = R * cam.scale(J["head"])
    vis = [J["head"] + hu * R * 0.36 + hf * R * 0.92 + rt * R * 0.72 * k for k in np.linspace(-1, 1, 7)]
    vis += [J["head"] + hu * R * 0.26 + hf * R * (1.50 - 0.35 * k * k) + rt * R * 0.62 * k
            for k in np.linspace(1, -1, 7)]
    vis_front = float(np.dot(cam.pos - J["head"], hf)) > 0
    if not vis_front:
        _poly3(ctx, cam, vis)
        _fill_stroke(ctx, dk(col, 0.7), max(1, w * 0.7))
    _sphere_cap(ctx, cam, J, col, lambda a: 0.30, w, R=R * 1.04)
    if vis_front:
        _poly3(ctx, cam, vis)
        _fill_stroke(ctx, dk(col, 0.7), max(1, w * 0.7))


def _satchel(ctx, cam, J, col, w):
    """Mala a tiracolo: alça do ombro direito à anca esquerda, mala na anca esquerda."""
    f, r, tu = J["f"], J["r"], J["tu"]
    c = J["pel"] - r * 0.20 + tu * 0.06 + f * 0.02
    a = J["shR"] + f * 0.07 + tu * 0.02
    b = c + tu * 0.10 + f * 0.04
    for pad, cc in ((w * 0.6, LINE), (0, dk(col, 0.85))):
        ctx.new_path()
        capsule(ctx, cam.px(a), 0.014 * cam.scale(a) + pad, cam.px(b), 0.014 * cam.scale(b) + pad)
        ctx.set_source_rgb(*cc)
        ctx.fill()
    _obox(ctx, cam, c - r * 0.04, (r, tu, f), (0.05, 0.13, 0.17), col, w)


def eyes(ctx, cam, J, state="open", look=None, col=(0.03, 0.03, 0.035)):
    """Olhos pequenos: "open" (ovais), "wide" (maiores, surpresa), "closed" (traço), "sleep" (arco para baixo)."""
    hc = J["head"]
    hu = J["hu"]
    fw = J["hf"] if look is None else r3d.norm(np.asarray(look, float))
    fw = r3d.norm(fw - hu * float(np.dot(fw, hu)))
    rt = r3d.norm(np.cross(hu, fw))
    R = r3d.HEAD_R
    for sg in (-1, 1):
        d = r3d.norm(fw * 0.82 + rt * 0.36 * sg + hu * 0.12)
        p = hc + d * R
        if not cam.facing(p, d):
            continue
        k = float(np.dot(r3d.norm(cam.pos - p), d))
        x, y = cam.px(p)
        s = cam.scale(p) * R
        ctx.save()
        ctx.translate(x, y)
        if state in ("closed", "sleep"):
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(-0.11 * s * max(0.3, k), 0)
            if state == "sleep":
                ctx.curve_to(-0.05 * s, 0.06 * s, 0.05 * s, 0.06 * s, 0.11 * s * max(0.3, k), 0)
            else:
                ctx.line_to(0.11 * s * max(0.3, k), 0)
            ctx.set_source_rgba(*col, min(1, k * 3))
            ctx.set_line_width(max(1.5, 0.045 * s))
            ctx.stroke()
        else:
            big = 1.35 if state == "wide" else 1.0
            ctx.scale(max(0.25, k) * 0.11 * s * big, 0.17 * s * big)
            ctx.arc(0, 0, 1, 0, 2 * math.pi)
            ctx.set_source_rgba(*col, min(1, k * 3))
            ctx.fill()
        ctx.restore()


# ---------------------------------------------------------------- idades (LF002: 16 e 18 anos)
AGES = {"adult": (1.0, 1.0), "18": (0.96, 0.91), "16": (0.92, 0.85), "10": (0.66, 0.72)}   # (altura dos ossos, grossura)
_BONES = ("L_TH", "L_SH", "L_UA", "L_FA", "HIP_W", "SH_W", "TORSO", "NECK")


class proportions:
    """Contexto para um boneco mais novo: ossos x s (a cabeça fica do mesmo tamanho, proporcionalmente maior) e
    membros/tronco x thin. Use à volta de `solve` E de `draw`. A bacia de pé deve descer na mesma proporção
    (ex.: `stand(..., hip=0.905 * s)`); sentado, a bacia fica à altura do assento."""

    def __init__(self, s=1.0, thin=1.0):
        self.s, self.thin = s, thin

    def __enter__(self):
        self.saved = dict(r3d.R)
        self.bones = {k: getattr(r3d, k) for k in _BONES}
        for k, val in self.bones.items():
            setattr(r3d, k, val * self.s)
        for k in r3d.R:
            r3d.R[k] = self.saved[k] * self.thin
        THIN[0] = self.thin
        return self

    def __exit__(self, *a):
        r3d.R.update(self.saved)
        for k, val in self.bones.items():
            setattr(r3d, k, val)
        THIN[0] = 1.0


def age(name):
    return proportions(*AGES[name])
