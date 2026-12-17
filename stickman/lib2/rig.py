"""Estilo 2 (natural): rig de boneco com proporções humanas.

- Esqueleto: bacia -> cintura -> peito -> base do pescoço -> cabeça; ombros e ancas; membros de 2 ossos com IK.
- Pose = dicionário de números (mistura-se com `blend`): inclinação do tronco, cabeça, mãos relativas ao ombro
  (no referencial do tronco), pés relativos à bacia, ângulo dos pés. `f` = +1 virado à direita, -1 à esquerda.
- Desenho: membros que afinam (cápsulas cónicas), união sem costuras, contorno escuro limpo, degradê de luz de
  cima + realce, membros do lado de lá mais escuros, sombra de contacto.

Coordenadas: mundo em px (y para baixo). Escala 1 ~ 255 px de altura de pé.
"""
import math

import cairo

# comprimentos (px a escala 1)
LEN = dict(neck=12.0, torso=80.0, sh=10.0, ua=46.0, fa=43.0, th=61.0, sn=58.0, foot=25.0,
           head_rx=16.5, head_ry=19.5)
RAD = dict(hip=17.0, waist=14.0, chest=21.0, neck=7.2, ua0=10.0, ua1=7.4, fa0=7.4, fa1=5.6, hand=8.0,
           th0=14.5, th1=9.6, sn0=9.4, sn1=6.0, ft0=5.8, ft1=4.4)

KEYS = ("lean", "head", "hnx", "hny", "hfx", "hfy", "fnx", "fny", "ffx", "ffy", "tn", "tf",
        "px", "py", "rot", "sq", "fist_n", "fist_f")

WHITE = dict(light=(0.97, 0.955, 0.925), dark=(0.60, 0.60, 0.66), line=(0.055, 0.05, 0.075),
             far=0.80, hi=(1.0, 1.0, 1.0), hi_a=0.26)
RED = dict(light=(0.98, 0.50, 0.44), dark=(0.48, 0.09, 0.11), line=(0.07, 0.02, 0.03),
           far=0.78, hi=(1.0, 0.85, 0.80), hi_a=0.24)
PURPLE = dict(light=(0.74, 0.55, 0.97), dark=(0.30, 0.15, 0.48), line=(0.06, 0.03, 0.09),
              far=0.78, hi=(0.93, 0.85, 1.0), hi_a=0.24)


# Estilo chapado (#020, imitação da referência das escadas): cabeça redonda, membros em tubo de espessura quase
# igual, branco liso com contorno preto grosso, membros do lado de lá um pouco mais cinzentos.
FLAT_RAD = dict(hip=14.0, waist=13.5, chest=15.0, neck=7.0, ua0=8.4, ua1=7.9, fa0=7.9, fa1=7.4, hand=7.9,
                th0=10.4, th1=9.8, sn0=9.8, sn1=9.0, ft0=8.4, ft1=7.2)
FLAT = dict(flat=True, rad=FLAT_RAD, head_r=(22.5, 22.5), light=(0.975, 0.975, 0.97), far_col=(0.86, 0.86, 0.87),
            dark=(0.86, 0.86, 0.87), line=(0.03, 0.03, 0.035), far=1.0, hi=(1, 1, 1), hi_a=0.0)


def P(**kw):
    """Pose base (de pé, virado à direita) com alterações."""
    p = dict(lean=0.0, head=0.0, hnx=-4.0, hny=86.0, hfx=4.0, hfy=86.0,
             fnx=6.0, fny=114.0, ffx=-6.0, ffy=114.0, tn=0.0, tf=0.0,
             px=0.0, py=0.0, rot=0.0, sq=1.0, fist_n=0.0, fist_f=0.0)
    p.update(kw)
    return p


def blend(a, b, k):
    if k <= 0:
        return dict(a)
    if k >= 1:
        out = dict(a)
        out.update({key: b[key] for key in KEYS if key in b})
        return out
    out = dict(a)
    for key in KEYS:
        if key in b and key in a:
            out[key] = a[key] + (b[key] - a[key]) * k
        elif key in b:
            out[key] = b[key]
    return out


def arm(a_sh, a_el, l1=LEN["ua"], l2=LEN["fa"]):
    """Mão (relativa ao ombro, referencial do tronco) a partir de ângulos: a_sh desde a vertical para baixo,
    + = para a frente; a_el dobra do cotovelo (+ = antebraço roda para a frente/cima)."""
    ex, ey = l1 * math.sin(a_sh), l1 * math.cos(a_sh)
    a2 = a_sh + a_el
    return ex + l2 * math.sin(a2), ey + l2 * math.cos(a2)


def leg(a_hip, a_knee, l1=LEN["th"], l2=LEN["sn"]):
    """Tornozelo relativo à bacia: a_hip desde a vertical para baixo (+ = para a frente), a_knee dobra (+ = canela
    para trás)."""
    kx, ky = l1 * math.sin(a_hip), l1 * math.cos(a_hip)
    a2 = a_hip - a_knee
    return kx + l2 * math.sin(a2), ky + l2 * math.cos(a2)


# ---------------------------------------------------------------- IK
def ik(a, b, l1, l2, pref):
    """IK de 2 ossos: de a até ao alvo b; devolve (articulação do meio, ponta). pref = direção preferida da
    articulação (para escolher entre as 2 soluções)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    reach = l1 + l2 - 0.01
    if d < 1e-6:
        dx, dy, d = 0.0, 1.0, 1.0
    ux, uy = dx / d, dy / d
    d = max(abs(l1 - l2) + 0.01, min(reach, d))
    tip = (a[0] + ux * d, a[1] + uy * d)
    ca = max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    ang = math.acos(ca)
    base = math.atan2(uy, ux)
    best, bs = None, -1e9
    for sgn in (1, -1):
        e = (a[0] + l1 * math.cos(base + sgn * ang), a[1] + l1 * math.sin(base + sgn * ang))
        mx, my = (a[0] + tip[0]) / 2, (a[1] + tip[1]) / 2
        sc = (e[0] - mx) * pref[0] + (e[1] - my) * pref[1]
        if sc > bs:
            best, bs = e, sc
    return best, tip


# ---------------------------------------------------------------- esqueleto
def solve(p, f=1, scale=1.0):
    """Pose -> pontos no mundo (dict)."""
    s = scale
    rot = p.get("rot", 0.0)
    cr, sr = math.cos(rot), math.sin(rot)
    px, py = p["px"], p["py"]

    def Wd(x, y):
        x, y = x * s * f, y * s
        return (px + cr * x - sr * y, py + sr * x + cr * y)

    lam = p["lean"]
    sq = p.get("sq", 1.0)
    ux, uy = math.sin(lam), -math.cos(lam)        # cima do tronco
    fx, fy = math.cos(lam), math.sin(lam)         # frente do tronco
    dnx, dny = -ux, -uy                            # baixo do tronco
    T = LEN["torso"] * sq

    def tp(a_up, a_fw):
        return (ux * a_up + fx * a_fw, uy * a_up + fy * a_fw)

    pel = (0.0, 0.0)
    waist = tp(T * 0.42, 1.0)
    chest = tp(T * 0.76, 3.5)
    nb = tp(T, 0.5)
    sh = (nb[0] + dnx * LEN["sh"] - fx * 1.5, nb[1] + dny * LEN["sh"] - fy * 1.5)
    shf = (sh[0] - fx * 4.0 - dnx * 2.5, sh[1] - fy * 4.0 - dny * 2.5)
    lh = lam + p["head"]
    hux, huy = math.sin(lh), -math.cos(lh)
    ntop = (nb[0] + hux * LEN["neck"], nb[1] + huy * LEN["neck"])
    hc = (nb[0] + hux * (LEN["neck"] + LEN["head_ry"] * 0.92), nb[1] + huy * (LEN["neck"] + LEN["head_ry"] * 0.92))

    def hand_t(s0, hx, hy):
        return (s0[0] + fx * hx + dnx * hy, s0[1] + fy * hx + dny * hy)

    apref = (-fx * 0.45 + dnx * 0.9, -fy * 0.45 + dny * 0.9)
    en, hn = ik(sh, hand_t(sh, p["hnx"], p["hny"]), LEN["ua"], LEN["fa"], apref)
    ef, hf = ik(shf, hand_t(shf, p["hfx"], p["hfy"]), LEN["ua"], LEN["fa"], apref)
    hipn, hipf = (1.5, -1.0), (-2.5, -2.5)
    kpref = (1.0, -0.15)
    kn, an = ik(hipn, (p["fnx"], p["fny"]), LEN["th"], LEN["sn"], kpref)
    kf, af = ik(hipf, (p["ffx"], p["ffy"]), LEN["th"], LEN["sn"], kpref)

    def foot(a, t):
        c, sn_ = math.cos(t), math.sin(t)
        r = lambda x, y: (a[0] + c * x - sn_ * y, a[1] + sn_ * x + c * y)  # noqa: E731
        return r(-6.0, 3.5), r(LEN["foot"] - 5.0, 5.0)

    heeln, toen = foot(an, p["tn"])
    heelf, toef = foot(af, p["tf"])
    loc = dict(pel=pel, waist=waist, chest=chest, nb=nb, sh=sh, shf=shf, ntop=ntop, hc=hc,
               en=en, hn=hn, ef=ef, hf=hf, hipn=hipn, hipf=hipf, kn=kn, an=an, kf=kf, af=af,
               heeln=heeln, toen=toen, heelf=heelf, toef=toef)
    J = {k: Wd(*v) for k, v in loc.items()}
    J["head_ang"] = (lh * f + rot)
    J["s"] = s
    J["f"] = f
    return J


# ---------------------------------------------------------------- desenho de formas
def capsule(ctx, a, ra, b, rb):
    """Acrescenta ao caminho uma cápsula cónica (sempre com a mesma orientação: união por enrolamento)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    if d < 1e-3 or d <= abs(ra - rb):
        r = max(ra, rb)
        c = a if ra >= rb else b
        ctx.new_sub_path()
        ctx.arc(c[0], c[1], r, 0, 2 * math.pi)
        ctx.close_path()
        return
    a0 = math.atan2(dy, dx)
    phi = math.asin(max(-1.0, min(1.0, (ra - rb) / d)))
    h = math.pi / 2 - phi
    ctx.new_sub_path()
    ctx.arc(a[0], a[1], ra, a0 + h, a0 + 2 * math.pi - h)
    ctx.arc(b[0], b[1], rb, a0 - h, a0 + h)
    ctx.close_path()


def circle(ctx, c, r):
    ctx.new_sub_path()
    ctx.arc(c[0], c[1], r, 0, 2 * math.pi)
    ctx.close_path()


def ellipse(ctx, c, rx, ry, ang=0.0):
    ctx.save()
    ctx.translate(*c)
    ctx.rotate(ang)
    ctx.scale(max(rx, 1e-3), max(ry, 1e-3))
    ctx.new_sub_path()
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.close_path()
    ctx.restore()


def _groups(J, p, style):
    """Lista de grupos (por ordem de profundidade) -> lista de formas (tipo, args, raio_base)."""
    s = J["s"]
    R = {k: v * s for k, v in style.get("rad", RAD).items()}
    fist_n = p.get("fist_n", 0.0)
    fist_f = p.get("fist_f", 0.0)

    def arm_parts(shp, e, h, fist):
        hr = R["hand"] * (1.0 + 0.22 * fist)
        return [("cap", shp, R["ua0"], e, R["ua1"]), ("cap", e, R["fa0"], h, R["fa1"]), ("cir", h, hr)]

    def leg_parts(hip, k, a, heel, toe):
        return [("cap", hip, R["th0"], k, R["th1"]), ("cap", k, R["sn0"], a, R["sn1"]),
                ("cap", heel, R["ft0"], toe, R["ft1"]), ("cir", a, R["sn1"] * 1.05)]

    torso = [("cap", J["pel"], R["hip"], J["waist"], R["waist"]),
             ("cap", J["waist"], R["waist"], J["chest"], R["chest"]),
             ("cap", J["chest"], R["chest"], J["nb"], R["neck"] * 1.25)]
    head = [("cap", J["nb"], R["neck"], J["ntop"], R["neck"] * 0.95),
            ("ell", J["hc"], style.get("head_r", (LEN["head_rx"], LEN["head_ry"]))[0] * s,
             style.get("head_r", (LEN["head_rx"], LEN["head_ry"]))[1] * s, J["head_ang"])]
    g = [("far", arm_parts(J["shf"], J["ef"], J["hf"], fist_f)),
         ("far", leg_parts(J["hipf"], J["kf"], J["af"], J["heelf"], J["toef"])),
         ("body", torso)]
    if style.get("dress"):
        g.append(("dress", None))
    g += [("body", head),
          ("near", leg_parts(J["hipn"], J["kn"], J["an"], J["heeln"], J["toen"]))]
    if style.get("dress"):
        g.append(("dress2", None))
    g.append(("near", arm_parts(J["sh"], J["en"], J["hn"], fist_n)))
    return g


def _path(ctx, parts, grow=0.0, shrink=1.0, dy=0.0, dx=0.0):
    for sh in parts:
        if sh[0] == "cap":
            _, a, ra, b, rb = sh
            capsule(ctx, (a[0] + dx * ra, a[1] + dy * ra), ra * shrink + grow,
                    (b[0] + dx * rb, b[1] + dy * rb), rb * shrink + grow)
        elif sh[0] == "cir":
            _, c, r = sh
            circle(ctx, (c[0] + dx * r, c[1] + dy * r), r * shrink + grow)
        elif sh[0] == "ell":
            _, c, rx, ry, ang = sh
            ellipse(ctx, (c[0] + dx * rx, c[1] + dy * ry), rx * shrink + grow, ry * shrink + grow, ang)


def _mul(c, k):
    return (c[0] * k, c[1] * k, c[2] * k)


def _dress(ctx, J, style, part, alpha, grad_y):
    """Vestido: saia em trapézio da cintura ao joelho (atrás e à frente das pernas)."""
    s = J["s"]
    w, pel = J["waist"], J["pel"]
    kn, kf = J["kn"], J["kf"]
    lowx = (kn[0] + kf[0]) / 2
    lowy = max(kn[1], kf[1]) + 6 * s
    spread = abs(kn[0] - kf[0]) / 2 + 26 * s
    col = style["dress"]
    ctx.new_path()
    ctx.move_to(w[0] - 13 * s, w[1])
    ctx.line_to(w[0] + 13 * s, w[1])
    ctx.curve_to(pel[0] + 20 * s, pel[1] + 10 * s, lowx + spread, lowy - 20 * s, lowx + spread, lowy)
    ctx.curve_to(lowx + spread * 0.3, lowy + 6 * s, lowx - spread * 0.3, lowy + 6 * s, lowx - spread, lowy)
    ctx.curve_to(lowx - spread, lowy - 20 * s, pel[0] - 20 * s, pel[1] + 10 * s, w[0] - 13 * s, w[1])
    ctx.close_path()
    ctx.set_line_width(5.0 * s)
    ctx.set_source_rgba(*style["line"], alpha)
    ctx.stroke_preserve()
    g = cairo.LinearGradient(0, w[1], 0, lowy)
    k = 1.0 if part == "dress2" else 0.85
    g.add_color_stop_rgba(0, *_mul(col, 1.05 * k), alpha)
    g.add_color_stop_rgba(1, *_mul(col, 0.62 * k), alpha)
    ctx.set_source(g)
    ctx.fill()


def _ponytail(ctx, J, style, alpha):
    s = J["s"]
    hc = J["hc"]
    ang = J["head_ang"]
    f = J["f"]
    sway = style.get("sway", 0.0)
    ca, sa = math.cos(ang), math.sin(ang)

    def R(x, y):
        x *= f
        return (hc[0] + (ca * x - sa * y) * s, hc[1] + (sa * x + ca * y) * s)

    pts = [R(-12, -12), R(-30 - sway * 0.3, -4), R(-36 - sway, 20), R(-26 - sway * 1.2, 40)]
    ctx.new_path()
    a, b, c, d = pts
    ctx.move_to(*a)
    ctx.curve_to(*b, *c, *d)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(17 * s)
    ctx.set_source_rgba(*style["line"], alpha)
    ctx.stroke_preserve()
    ctx.set_line_width(11 * s)
    ctx.set_source_rgba(*style.get("hair", (0.35, 0.22, 0.18)), alpha)
    ctx.stroke()
    # laço
    circle(ctx, R(-14, -10), 5.5 * s)
    ctx.set_source_rgba(*style.get("dress", (0.9, 0.3, 0.5)), alpha)
    ctx.fill()


def draw(ctx, p, style=WHITE, f=1, scale=1.0, alpha=1.0, J=None, line_w=3.0):
    """Desenha o boneco. Devolve o esqueleto J (para etiquetas, contactos, etc.)."""
    if J is None:
        J = solve(p, f, scale)
    s = J["s"]
    ys = [J[k][1] for k in ("hc", "an", "af", "hn", "hf", "toen", "toef")]
    top, bot = min(ys) - 25 * s, max(ys) + 8 * s
    lw = line_w * s
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    if style.get("ponytail"):
        _ponytail(ctx, J, style, alpha)
    for kind, parts in _groups(J, p, style):
        if kind in ("dress", "dress2"):
            _dress(ctx, J, style, kind, alpha, (top, bot))
            continue
        k = style["far"] if kind == "far" else 1.0
        # contorno = união expandida
        ctx.new_path()
        _path(ctx, parts, grow=lw)
        ctx.set_source_rgba(*style["line"], alpha)
        ctx.fill()
        if style.get("flat"):
            # boneco chapado (referência das escadas): branco liso, sem degradê nem realce
            ctx.new_path()
            _path(ctx, parts)
            ctx.set_source_rgba(*(style["far_col"] if kind == "far" else style["light"]), alpha)
            ctx.fill()
            continue
        # enchimento com luz de cima
        ctx.new_path()
        _path(ctx, parts)
        g = cairo.LinearGradient(0, top, 0, bot)
        g.add_color_stop_rgba(0.0, *_mul(style["light"], k), alpha)
        g.add_color_stop_rgba(0.55, *_mul(tuple((a + b) / 2 for a, b in zip(style["light"], style["dark"])), k), alpha)
        g.add_color_stop_rgba(1.0, *_mul(style["dark"], k), alpha)
        ctx.set_source(g)
        ctx.fill()
        # realce (luz de cima): formas encolhidas e puxadas para cima
        ctx.new_path()
        _path(ctx, parts, shrink=0.42, dy=-0.38, dx=-0.10)
        ctx.set_source_rgba(*style["hi"], style["hi_a"] * alpha * (0.6 if kind == "far" else 1.0))
        ctx.fill()
    if style.get("eyes"):
        _eyes(ctx, J, style, alpha)
    ctx.restore()
    return J


def _eyes(ctx, J, style, alpha):
    s = J["s"]
    hc = J["hc"]
    ang = J["head_ang"]
    f = J["f"]
    ca, sa = math.cos(ang), math.sin(ang)
    for ex in (5.0, 12.5):
        x, y = ex * f, -3.0
        c = (hc[0] + (ca * x - sa * y) * s, hc[1] + (sa * x + ca * y) * s)
        ellipse(ctx, c, 2.6 * s, 1.6 * s, ang - 0.35 * f)
        ctx.set_source_rgba(*style.get("eye", (1.0, 0.95, 0.6)), alpha)
        ctx.fill()


def contact_shadow(ctx, J, ground, alpha=1.0, depth=(0.0, 0.0)):
    """Sombras ovais no degrau por baixo de cada pé (e uma suave por baixo da bacia).
    ground(x) -> y do chão nesse x (mesmo referencial do boneco)."""
    s = J["s"]
    pts = [(J["an"], 1.0), (J["af"], 0.8), (J["pel"], 0.55)]
    for (x, y), w in pts:
        gy = ground(x)
        h = gy - y
        if h < -10:
            continue
        k = max(0.0, 1.0 - max(0.0, h - 8) / (110 if w < 0.6 else 70)) * w
        if k <= 0.01:
            continue
        rx = (30 if w < 0.6 else 20) * s * (1 + 0.4 * (1 - k))
        ry = 6.5 * s
        ctx.save()
        ctx.translate(x + 4 * s, gy + 1)
        ctx.scale(rx, ry)
        g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        g.add_color_stop_rgba(0, 0, 0, 0, 0.55 * k * alpha)
        g.add_color_stop_rgba(1, 0, 0, 0, 0)
        ctx.set_source(g)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()


def head_top(J):
    s = J["s"]
    hc = J["hc"]
    return hc[0], hc[1] - LEN["head_ry"] * s
