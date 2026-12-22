"""#025 SCHOOL vs SELF-TAUGHT — storyboard (FASE 1): um frame-chave por plano com o mesmo motor do vídeo final.

Guião aprovado: `ref/school/roteiro.md`; plano a plano (câmara, enquadramento, movimento): `ref/school/storyboard.md`.
Médico SEMPRE azul (mochila → farda → gravata); empreendedor SEMPRE vermelho (capuz → gravata).
Motor: `lib2/r3d` (esqueleto com IK) + `lib2/dress` (roupa) + `lib2/sets` (cenários 3D em ilustração plana).

    python3 videos/025_school.py --sb            # frames soltos em out/025_sb/ + folha out/025_storyboard.png
    python3 videos/025_school.py --sb --only 1,7 # só alguns planos
"""
import argparse
import math
import os
import sys

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from lib2 import r3d, dress as D, sets as S, topdown as td   # noqa: E402
from lib2.r3d import v                                      # noqa: E402

W, H = 1080, 1920
HALF = H // 2
OUT = os.path.join(ROOT, "out")
LINE = S.LINE
PI = math.pi

# ---------------------------------------------------------------- guarda-roupa (cores fixas)
DOC_TEEN = dict(top=(0.93, 0.93, 0.95), sleeve="short", pants=D.JEANS, shoes=D.SNEAK, backpack=D.BLUE)
DOC_STUDENT = dict(top=D.BLUE, sleeve="long", pants=D.JEANS, shoes=D.SNEAK)
DOC_SCRUBS = dict(top=D.SCRUB, sleeve="short", pants=D.SCRUB, shoes=D.SNEAK)
DOC_GOWN = dict(gown=D.GOWN, pants=D.JEANS, shoes=D.SHOE, gradcap=D.GOWN, tie=D.BLUE, collar=True)
DOC_SUIT = dict(top=(0.26, 0.36, 0.58), sleeve="long", pants=(0.26, 0.36, 0.58), shoes=D.SHOE, tie=D.BLUE,
                collar=True)
DOC_COAT = dict(coat=D.COAT, top=D.SCRUB, pants=D.SCRUB, shoes=D.SNEAK, steth=True, vcol=D.SCRUB)
# médico do hospital: bata por cima da camisa e da MESMA gravata azul da entrevista (pista para o reconhecimento)
DOC_COAT_TIE = dict(coat=D.COAT, pants=(0.26, 0.36, 0.58), shoes=D.SHOE, steth=True, tie=D.BLUE, collar=True,
                    vcol=(0.80, 0.88, 0.98))
ENT_HOOD = dict(top=D.RED, sleeve="long", pants=D.JEANS, shoes=D.SNEAK, hood=D.RED)
ENT_SHIRT = dict(top=(0.95, 0.95, 0.96), sleeve="long", pants=D.KHAKI, shoes=D.SHOE, tie=D.RED, collar=True)
ENT_SUIT = dict(top=D.SUIT, sleeve="long", pants=D.SUIT, shoes=D.SHOE, tie=D.RED, collar=True)
ENT_GOWN = dict(top=(0.80, 0.88, 0.95), sleeve="short", pants=(0.80, 0.88, 0.95), bandage=True)
EXTRA = dict(top=(0.62, 0.63, 0.66), sleeve="long", pants=(0.42, 0.43, 0.47), shoes=D.SHOE)


# ---------------------------------------------------------------- poses
def stand(x, z, yaw, hip=0.925, stance=0.0, lean=0.02, head=0.06):
    p = td.stand(x, z, yaw, hip=hip, stance=stance)
    p["lean"], p["head"] = lean, head
    return p


def walk(x, z, yaw, s, stride=0.68, amp=0.22):
    loc = td.walk_local(s, stride=stride * 0.9, amp=amp, hip=0.93)
    r, u, f = S.rot_y(yaw)
    o = v(x, 0, z)
    out = dict(loc)
    for k in ("pel", "footL", "footR", "handL", "handR"):
        p = loc[k]
        out[k] = o + r * p[0] + u * p[1] + f * p[2]
    out["yaw"] = yaw
    return out


def sit(x, z, yaw, seat=0.46, lean=0.12, head=0.12, knee=0.48, spread=0.13):
    f, r = r3d.basis(yaw)
    pel = v(x, seat + 0.10, z)
    p = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=head)
    for side, sg in (("R", 1), ("L", -1)):
        ft = pel + f * knee + r * (spread * sg)
        ft[1] = 0.07
        p["foot" + side] = ft
        p["knee_t" + side] = pel + f * 0.45 + r * ((spread + 0.02) * sg) + v(0, 0.25, 0)
        p["hand" + side] = pel + f * 0.30 + r * (0.17 * sg) + v(0, 0.10, 0)
    return p


def shoulder(pose, side):
    f, r = r3d.basis(pose["yaw"])
    sg = 1 if side == "R" else -1
    lean = pose.get("lean", 0.0)
    up = r3d.norm(v(0, 1, 0) * math.cos(lean) + f * math.sin(lean))
    return np.asarray(pose["pel"], float) + up * (r3d.TORSO - 0.05) + r * (r3d.SH_W * sg)


def mirror_z(pose, zm):
    """Pose refletida no plano z = zm (para reflexos em vidro)."""
    out = dict(pose)
    for k, val in pose.items():
        if isinstance(val, np.ndarray) and val.shape == (3,):
            out[k] = v(val[0], val[1], 2 * zm - val[2])
    out["yaw"] = PI - pose["yaw"]
    out["head_yaw"] = -pose.get("head_yaw", 0.0)
    # trocar esquerda/direita (o reflexo é espelhado)
    for a, b in (("handL", "handR"), ("footL", "footR"), ("knee_tL", "knee_tR")):
        if a in out or b in out:
            out[a], out[b] = out.get(b), out.get(a)
            if out[a] is None:
                del out[a]
            if out[b] is None:
                del out[b]
    return out


def person(ctx, cam, pose, outfit, hands=None, eyes="open", look=None, before_hands=None):
    J = D.solve(pose)
    D.draw(ctx, cam, J, outfit, hands=hands, eyes_state=eyes, look=look, before_hands=before_hands)
    return J


def contact(ctx, cam, p, r=0.32, a=0.35):
    r3d.shadow(ctx, cam, p, r, a)


# ---------------------------------------------------------------- composição
def new_surface(w=W, h=H):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


def split(top_fn, bot_fn, t):
    """Ecrã dividido: cada metade é uma cena 1080×960 com a sua câmara; linha fina no meio."""
    surf, ctx = new_surface()
    for i, fn in enumerate((top_fn, bot_fn)):
        s, c = new_surface(W, HALF)
        fn(c, t)
        ctx.set_source_surface(s, 0, i * HALF)
        ctx.paint()
    ctx.rectangle(0, HALF - 4, W, 8)
    ctx.set_source_rgb(0.04, 0.04, 0.05)
    ctx.fill()
    ctx.rectangle(0, HALF - 1.5, W, 3)
    ctx.set_source_rgb(0.97, 0.97, 0.95)
    ctx.fill()
    return surf


# ================================================================ PLANO 1 · quartos (cartas)
def bedroom(ctx, cam, who, night=False, lamp=False, under=None):
    """Quarto de adolescente. Mesmo desenho para os dois (paralelo), detalhes na cor de cada um."""
    wall = (0.78, 0.84, 0.90) if who == "doc" else (0.90, 0.84, 0.76)
    floor = (0.70, 0.55, 0.40)
    S.room(ctx, cam, -2.3, 2.3, -3.0, 2.6, 2.6, wall, floor, skirting=(0.95, 0.95, 0.93))
    S.planks(ctx, cam, -2.3, 2.3, -3.0, 2.6, step=0.20, a=0.18)
    # janela na parede do fundo
    def view(c):
        if night:
            S.vgrad(c, cam.W, cam.H, [(0, (0.04, 0.06, 0.16)), (1, (0.12, 0.14, 0.28))])
            S.city(c, cam, 40, -40, 40, seed=7, col=(0.10, 0.12, 0.22), lit=0.35, win=(1.0, 0.85, 0.5),
                   wcol=(0.07, 0.08, 0.15), hmin=6, hmax=26)
            m = v(-4.0, 14.0, 60.0)
            x, y = cam.px(m)
            S.glow(c, x, y, 60, (0.9, 0.9, 1.0), 0.6)
            c.arc(x, y, 14, 0, 2 * PI)
            c.set_source_rgb(0.97, 0.96, 0.90)
            c.fill()
        else:
            S.vgrad(c, cam.W, cam.H, [(0, (0.45, 0.68, 0.92)), (1, (0.80, 0.90, 0.98))])
            S.city(c, cam, 40, -40, 40, seed=7 if who == "doc" else 9, col=(0.66, 0.74, 0.84), hmin=6, hmax=24)
            for (x, z, s) in ((-6, 14, 1.0), (5, 18, 1.2), (12, 16, 0.9)):
                S.tree(c, cam, x, z, 5 * s, 1.8 * s, seed=int(x + 20))
    S.window(ctx, cam, ("z", 2.6), -0.55, 0.95, 1.0, 2.15, view, mullions=(1, 0))
    # cortinas
    for u0, u1 in ((-0.95, -0.62), (1.02, 1.35)):
        S.poly(ctx, cam, S.wall_rect(("z", 2.6), u0, u1, 0.85, 2.3, 0.03),
               D.BLUE if who == "doc" else D.RED, LINE, 1.4)
    # cama encostada à parede da esquerda
    S.bed(ctx, cam, -2.3, -1.35, 0.0, 2.55, blanket=(0.55, 0.70, 0.92) if who == "doc" else (0.92, 0.55, 0.50))
    # posters (sem texto): coração/anatomia para um, foguetão para o outro
    if who == "doc":
        def heart(c, u0, u1, y0, y1):
            p = v((u0 + u1) / 2, (y0 + y1) / 2, 2.59)
            x, y = cam.px(p)
            s = 0.16 * cam.scale(p)
            c.move_to(x, y + s * 0.9)
            c.curve_to(x - s * 1.6, y - s * 0.2, x - s * 0.6, y - s * 1.3, x, y - s * 0.45)
            c.curve_to(x + s * 0.6, y - s * 1.3, x + s * 1.6, y - s * 0.2, x, y + s * 0.9)
            c.set_source_rgb(0.86, 0.22, 0.25)
            c.fill_preserve()
            c.set_source_rgb(*LINE)
            c.set_line_width(1.5)
            c.stroke()
        S.poster(ctx, cam, ("z", 2.6), -2.0, -1.45, 1.35, 2.05, (0.96, 0.95, 0.90), heart)
        S.poster(ctx, cam, ("z", 2.6), 1.55, 2.05, 1.40, 1.95, (0.30, 0.48, 0.78))
    else:
        def rocket(c, u0, u1, y0, y1):
            p = v((u0 + u1) / 2, (y0 + y1) / 2, 2.59)
            x, y = cam.px(p)
            s = 0.17 * cam.scale(p)
            c.move_to(x, y - s * 1.2)
            c.curve_to(x + s * 0.5, y - s * 0.6, x + s * 0.45, y + s * 0.4, x + s * 0.3, y + s * 0.7)
            c.line_to(x - s * 0.3, y + s * 0.7)
            c.curve_to(x - s * 0.45, y + s * 0.4, x - s * 0.5, y - s * 0.6, x, y - s * 1.2)
            c.set_source_rgb(0.96, 0.96, 0.96)
            c.fill_preserve()
            c.set_source_rgb(*LINE)
            c.set_line_width(1.5)
            c.stroke()
            c.move_to(x - s * 0.25, y + s * 0.75)
            c.line_to(x, y + s * 1.3)
            c.line_to(x + s * 0.25, y + s * 0.75)
            c.set_source_rgb(1.0, 0.6, 0.1)
            c.fill()
        S.poster(ctx, cam, ("z", 2.6), -2.0, -1.45, 1.35, 2.05, (0.22, 0.22, 0.30), rocket)
        S.poster(ctx, cam, ("z", 2.6), 1.55, 2.05, 1.40, 1.95, (0.90, 0.30, 0.25))
    # estante por cima da secretária com livros
    S.shelf(ctx, cam, 1.45, 2.3, 1.55, 1.95, 2.3)
    S.books(ctx, cam, 1.75, 1.55, 2.15, n=3, seed=3 if who == "doc" else 5, w=0.20)
    # secretária encostada à parede da direita
    S.chair(ctx, cam, 1.3, 1.6, PI / 2, col=(0.30, 0.32, 0.38))
    if under:
        under(ctx)
    S.desk(ctx, cam, 1.55, 2.3, 0.9, 2.3, col=S.WOOD_L, panel=True, open_side="x0")
    return wall


def cam_axes(cam, tilt=0.0):
    """Eixos de um papel virado para a câmara (direita e 'para baixo' no ecrã), com inclinação opcional."""
    ex, ey = cam.r.copy(), -cam.u.copy()
    if tilt:
        c, s_ = math.cos(tilt), math.sin(tilt)
        ex, ey = ex * c + ey * s_, ey * c - ex * s_
    return ex, ey


P1_CAM = (v(0.70, 1.30, -2.05), v(-0.10, 1.15, 1.6), 54)


def p1_top(ctx, t):
    cam = S.look(P1_CAM[0], P1_CAM[1], fov=P1_CAM[2], Hs=HALF)
    bedroom(ctx, cam, "doc")
    S.laptop(ctx, cam, 1.95, 0.75, 1.6, -PI / 2, scr=(0.80, 0.88, 0.98))
    # ele a meio do salto, braços no ar, carta na mão direita virada para a câmara
    x, z = -0.15, 0.95
    contact(ctx, cam, v(x, 0, z), 0.30, 0.30)
    pel = v(x, 0.86 + 0.26, z)
    p = dict(pel=pel, yaw=PI + 0.12, lean=-0.05, roll=0.0, head=-0.22)
    f, r = r3d.basis(p["yaw"])
    for side, sg in (("R", 1), ("L", -1)):
        p["foot" + side] = pel + v(0, -0.58, 0) + r * (0.13 * sg) - f * 0.24
        p["knee_t" + side] = pel + f * 0.5 + r * (0.14 * sg) + v(0, -0.1, 0)
    p["handR"] = shoulder(p, "R") + v(0, 0.47, 0) + r * 0.16 + f * 0.12
    p["handL"] = shoulder(p, "L") + v(0, 0.47, 0) - r * 0.20 + f * 0.06
    J = D.solve(p)
    ex, ey = cam_axes(cam, 0.10)
    lc = J["handR"] - ey * 0.20 + ex * 0.13 + r3d.norm(cam.pos - J["handR"]) * 0.03
    D.draw(ctx, cam, J, DOC_TEEN, hands={"R": (v(0.1, 1, 0), 0.65), "L": (v(0, 1, 0), 1.0)}, eyes_state="wide",
           before_hands=lambda c: S.letter(c, cam, lc, ex, ey, "ACCEPTED", (0.10, 0.62, 0.25), w=0.38, h=0.48))
    S.light_mul(ctx, W, HALF, [(560, 260, 700, (0.25, 0.22, 0.15), 1.0)], (0.92, 0.92, 0.95))
    S.vignette(ctx, W, HALF, 0.30)


def p1_bot(ctx, t):
    cam = S.look(P1_CAM[0], P1_CAM[1], fov=P1_CAM[2], Hs=HALF)
    bedroom(ctx, cam, "ent")
    S.laptop(ctx, cam, 1.95, 0.75, 1.6, -PI / 2, scr=(0.80, 0.88, 0.98))
    x, z = -0.05, 0.95
    contact(ctx, cam, v(x, 0, z), 0.30, 0.35)
    p = stand(x, z, PI - 0.10, lean=0.12, head=0.50)
    f, r = r3d.basis(p["yaw"])
    ex, ey = cam_axes(cam, -0.05)
    lc = (shoulder(p, "R") + shoulder(p, "L")) / 2 + f * 0.34 + v(0, -0.36, 0)
    p["handR"] = lc - ex * 0.185 - ey * 0.08
    p["handL"] = lc + ex * 0.185 - ey * 0.08
    J = D.solve(p)
    D.draw(ctx, cam, J, ENT_HOOD, hands={"R": (v(0, 1, 0) - f * 0.3, 0.55), "L": (v(0, 1, 0) - f * 0.3, 0.55)},
           eyes_state="open",
           before_hands=lambda c: S.letter(c, cam, lc + f * 0.02, ex, ey, "REJECTED", (0.82, 0.10, 0.12),
                                           w=0.38, h=0.48))
    S.light_mul(ctx, W, HALF, [(560, 260, 700, (0.25, 0.22, 0.15), 1.0)], (0.86, 0.86, 0.90))
    S.vignette(ctx, W, HALF, 0.35)


def plan1(t):
    return split(p1_top, p1_bot, t)


# ================================================================ PLANO 2 · anfiteatro / quarto à noite
def chalk_board(ctx, cam, z, x0, x1, y0, y1):
    S.poly(ctx, cam, S.wall_rect(("z", z), x0 - 0.08, x1 + 0.08, y0 - 0.08, y1 + 0.08, -0.004 if False else 0.004),
           (0.55, 0.42, 0.28), LINE, 1.6)
    S.poly(ctx, cam, S.wall_rect(("z", z), x0, x1, y0, y1, 0.008), (0.16, 0.30, 0.24), LINE, 1.4)
    chalk = (0.92, 0.94, 0.90)
    # coração anatómico (contorno) + setas + "fórmulas" em rabiscos (não é texto legível)
    cx, cy = x0 + (x1 - x0) * 0.28, (y0 + y1) / 2 + 0.05
    pts = []
    for a in np.linspace(0, 2 * PI, 60):
        hx = 16 * math.sin(a) ** 3
        hy = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append(v(cx + hx * 0.028, cy + hy * 0.028, z - 0.012))
    ctx.new_path()
    ctx.move_to(*cam.px(pts[0]))
    for q in pts[1:]:
        ctx.line_to(*cam.px(q))
    ctx.set_source_rgb(*chalk)
    ctx.set_line_width(2.4)
    ctx.stroke()
    for (a, b) in ((v(cx + 0.1, cy + 0.42, z - .012), v(cx + 0.05, cy + 0.65, z - .012)),
                   (v(cx - 0.2, cy + 0.38, z - .012), v(cx - 0.32, cy + 0.62, z - .012))):
        S.seg(ctx, cam, a, b, chalk, 2.4)
    rng = np.random.default_rng(4)
    for row in range(5):
        yy = y1 - 0.25 - row * 0.32
        xx = x0 + (x1 - x0) * 0.55
        while xx < x1 - 0.3:
            ww = rng.uniform(0.12, 0.35)
            pts = [v(xx + ww * k / 6, yy + 0.04 * math.sin(k * 2.1 + row), z - 0.012) for k in range(7)]
            ctx.new_path()
            ctx.move_to(*cam.px(pts[0]))
            for q in pts[1:]:
                ctx.line_to(*cam.px(q))
            ctx.set_source_rgb(*chalk)
            ctx.set_line_width(2.0)
            ctx.stroke()
            xx += ww + 0.12


def p2_top(ctx, t):
    # anfiteatro visto de baixo, ao lado do quadro: filas em degrau de alunos virados para a câmara
    cam = S.look(v(2.6, 1.55, 0.3), v(-0.4, 1.75, 6.0), fov=56, Hs=HALF)
    S.room(ctx, cam, -5.0, 4.6, 0.0, 9.6, 5.2, (0.86, 0.80, 0.72), (0.55, 0.42, 0.32), back=(0.82, 0.76, 0.68))
    # janelas altas na parede da direita
    for zz in (2.0, 4.6, 7.2):
        S.poly(ctx, cam, S.wall_rect(("x", 4.6), zz, zz + 1.4, 3.0, 4.6, 0.006), (0.80, 0.90, 0.98), LINE, 1.6)
    # filas: fila k em z = 2.0 + 1.0 k, chão a y = 0.36 k (desenhadas de trás para a frente)
    rng = np.random.default_rng(8)
    rows = []
    for k in range(7):
        y0, z0 = 0.36 * k, 2.0 + 1.0 * k
        rows.append((k, y0, z0))
    for k, y0, z0 in reversed(rows):
        S.box(ctx, cam, -5.0, 4.6, 0, y0 + 0.001, z0 - 0.5, 9.6, (0.55, 0.42, 0.32), top=(0.62, 0.48, 0.36),
              faces=("top", "south"))
        xs = [-3.6, -2.75, -1.9, -1.05, -0.2, 0.65, 1.5, 2.35, 3.2]
        figs = []
        for x in xs:
            me = (k == 1 and abs(x - 0.65) < 1e-6)
            if not me and rng.random() < 0.22:
                continue
            q = sit(x, z0 + 0.05, PI, seat=0.44, lean=0.12 + (0.32 if me else 0.1 * rng.random()),
                    head=0.55 if me else 0.05 + 0.25 * rng.random())
            q["head_yaw"] = 0.0 if me else rng.uniform(-0.3, 0.3)
            for kk in ("pel", "footL", "footR", "knee_tL", "knee_tR"):
                q[kk] = q[kk] + v(0, y0, 0)
            q["handL"] = v(x + 0.14, y0 + 0.80, z0 - 0.42)
            q["handR"] = v(x - 0.14, y0 + 0.80, z0 - 0.42)
            if me:
                q["handR"] = v(x - 0.08, y0 + 0.81, z0 - 0.50)
            figs.append((x, q, me))
        for x, q, me in figs:
            J = D.solve(q)
            if me:
                D.draw(ctx, cam, J, DOC_STUDENT, eyes_state="open", hands={"R": (v(0.2, -0.4, -1), 0.8)})
            else:
                col = S.mix(EXTRA["top"], (0.5, 0.5, 0.55), rng.random())
                D.draw(ctx, cam, J, dict(EXTRA, top=col), eyes_state="open")
        # bancada à frente da fila (tampo + painel virado para a câmara)
        S.box(ctx, cam, -4.6, 4.2, y0 + 0.74, y0 + 0.78, z0 - 0.66, z0 - 0.28, (0.70, 0.52, 0.36), lw=1.4)
        S.box(ctx, cam, -4.6, 4.2, y0, y0 + 0.74, z0 - 0.66, z0 - 0.60, (0.62, 0.45, 0.31), lw=1.4)
        if k == 1:
            x = 0.65
            S.poly(ctx, cam, [v(x - 0.30, y0 + 0.785, z0 - 0.58), v(x + 0.05, y0 + 0.785, z0 - 0.58),
                              v(x + 0.05, y0 + 0.785, z0 - 0.36), v(x - 0.30, y0 + 0.785, z0 - 0.36)],
                   (0.97, 0.97, 0.94), LINE, 1.2)
            for j in range(4):
                S.seg(ctx, cam, v(x - 0.27, y0 + 0.787, z0 - 0.54 + j * 0.045), v(x, y0 + 0.787, z0 - 0.54 + j * 0.045),
                      (0.3, 0.4, 0.7), 1.2)
    # professor de costas em primeiro plano (esquerda), a apontar para o quadro atrás da câmara
    pr = stand(1.0, 0.9, PI + 0.5, lean=0.0)
    pr["handR"] = shoulder(pr, "R") + v(0.05, -0.50, 0.05)
    person(ctx, cam, pr, dict(top=(0.42, 0.40, 0.38), sleeve="long", pants=(0.28, 0.28, 0.31), shoes=D.SHOE),
           eyes=None)
    S.light_mul(ctx, W, HALF, [(700, 150, 900, (0.2, 0.18, 0.12), 1.0)], (0.90, 0.90, 0.92))
    S.vignette(ctx, W, HALF, 0.35)


def p2_bot(ctx, t):
    cam = S.look(v(0.05, 1.70, 2.45), v(1.95, 0.95, 1.45), fov=62, Hs=HALF)
    q = sit(1.30, 1.60, PI / 2, seat=0.46, lean=0.30, head=0.15)
    q["handR"] = v(1.78, 0.81, 1.22)
    q["handL"] = v(1.72, 0.79, 1.92)
    J = D.solve(q)
    bedroom(ctx, cam, "ent", night=True, under=lambda c: D.draw(c, cam, J, ENT_HOOD, only="legs"))
    # post-its na parede por cima da secretária
    rng = np.random.default_rng(3)
    cols = [(1.0, 0.88, 0.30), (0.98, 0.55, 0.62), (0.55, 0.85, 0.95), (0.70, 0.92, 0.55)]
    for i in range(16):
        zz = 1.05 + (i % 6) * 0.20 + rng.uniform(-0.03, 0.03)
        yy = 1.05 + (i // 6) * 0.20 + rng.uniform(-0.03, 0.03)
        S.poly(ctx, cam, S.wall_rect(("x", 2.3), zz, zz + 0.14, yy, yy + 0.14, 0.006), cols[i % 4], LINE, 1.0)
        S.seg(ctx, cam, v(2.29, yy + 0.09, zz + 0.02), v(2.29, yy + 0.09, zz + 0.11), (0.3, 0.3, 0.3), 1.2)
        S.seg(ctx, cam, v(2.29, yy + 0.05, zz + 0.02), v(2.29, yy + 0.05, zz + 0.08), (0.3, 0.3, 0.3), 1.2)
    # fios a ligar post-its (plano)
    for a, b in (((1.12, 1.12), (1.52, 1.31)), ((1.52, 1.31), (1.90, 1.12)), ((1.32, 1.50), (1.72, 1.52))):
        S.seg(ctx, cam, v(2.288, a[1], a[0]), v(2.288, b[1], b[0]), (0.85, 0.15, 0.15), 1.6)

    def screen(c, ins):
        P = [cam.px(q) for q in ins]
        xs, ys = [q[0] for q in P], [q[1] for q in P]
        cx, cy = sum(xs) / 4, sum(ys) / 4
        rr = (max(ys) - min(ys)) * 0.18
        c.move_to(cx - rr * 0.5, cy - rr * 0.8)
        c.line_to(cx + rr * 0.9, cy)
        c.line_to(cx - rr * 0.5, cy + rr * 0.8)
        c.close_path()
        c.set_source_rgb(0.95, 0.25, 0.22)
        c.fill()
    S.laptop(ctx, cam, 1.95, 0.75, 1.70, -PI / 2, scr=(0.70, 0.86, 1.0), content=screen)
    # caderno aberto cheio de setas/esquemas
    nb = [v(1.62, 0.76, 1.05), v(1.98, 0.76, 1.05), v(1.98, 0.76, 1.35), v(1.62, 0.76, 1.35)]
    S.poly(ctx, cam, nb, (0.98, 0.97, 0.92), LINE, 1.2)
    for k in range(5):
        S.seg(ctx, cam, v(1.66, 0.761, 1.09 + k * 0.05), v(1.94, 0.761, 1.09 + k * 0.05), (0.3, 0.35, 0.6), 1.2)
    D.draw(ctx, cam, J, ENT_HOOD, only="upper", hands={"R": (v(1, -0.4, 0.1), 0.8), "L": (v(1, -0.4, -0.3), 0.3)})
    pen = v(1.80, 0.77, 1.20)
    S.seg(ctx, cam, pen, pen + v(-0.06, 0.12, -0.04), LINE, 5)
    S.seg(ctx, cam, pen, pen + v(-0.06, 0.12, -0.04), (0.85, 0.15, 0.15), 3)
    lx, ly = cam.px(v(1.95, 0.95, 1.70))
    S.light_mul(ctx, W, HALF, [(lx, ly, 520, (0.75, 0.80, 0.95), 1.0), (lx - 120, ly + 40, 300, (0.3, 0.3, 0.35), 1.0)],
                (0.20, 0.22, 0.38))
    S.glow(ctx, lx, ly, 260, (0.35, 0.45, 0.70), 0.35)
    S.vignette(ctx, W, HALF, 0.45)


def plan2(t):
    return split(p2_top, p2_bot, t)


# ================================================================ PLANO 3 · laboratório de anatomia / garagem
def lab_room(ctx, cam):
    S.room(ctx, cam, -3.0, 3.0, -3.0, 3.5, 3.0, (0.86, 0.93, 0.93), (0.70, 0.74, 0.76), ceil=(0.93, 0.95, 0.95))
    S.tiles(ctx, cam, -3.0, 3.0, -3.0, 3.5, step=0.5, a=0.16)
    S.wall_tiles(ctx, cam, ("z", 3.5), -3.0, 3.0, 0.0, 1.5, step=0.25, a=0.10)
    S.wall_tiles(ctx, cam, ("x", -3.0), -3.0, 3.5, 0.0, 1.5, step=0.25, a=0.10)
    S.poly(ctx, cam, S.wall_rect(("z", 3.5), -3.0, 3.0, 1.48, 1.54, 0.006), (0.30, 0.62, 0.62), LINE, 1.0)
    # negatoscópio com radiografias
    S.poly(ctx, cam, S.wall_rect(("z", 3.5), 0.6, 2.2, 1.65, 2.45, 0.006), (0.25, 0.27, 0.30), LINE, 1.6)
    for u in (0.68, 1.43):
        S.poly(ctx, cam, S.wall_rect(("z", 3.5), u, u + 0.70, 1.72, 2.38, 0.010), (0.82, 0.90, 0.98), LINE, 1.0)
        c = v(u + 0.35, 2.05, 3.48)
        for k in range(5):
            yy = 2.22 - k * 0.07
            S.seg(ctx, cam, v(u + 0.18, yy, 3.48), v(u + 0.52, yy - 0.02, 3.48), (0.35, 0.45, 0.55), 2.0)
        S.seg(ctx, cam, v(u + 0.35, 2.30, 3.48), v(u + 0.35, 1.80, 3.48), (0.35, 0.45, 0.55), 3.0)
    # armário com frascos
    S.box(ctx, cam, -2.95, -2.35, 0, 2.1, 1.0, 3.2, (0.90, 0.92, 0.93))
    for k in range(3):
        yy = 0.9 + k * 0.42
        S.poly(ctx, cam, [v(-2.349, yy, 1.1), v(-2.349, yy, 3.1), v(-2.349, yy + 0.36, 3.1), v(-2.349, yy + 0.36, 1.1)],
               (0.75, 0.88, 0.92), LINE, 1.0)
        for j in range(5):
            zz = 1.25 + j * 0.38
            S.box(ctx, cam, -2.62, -2.48, yy + 0.01, yy + 0.20, zz, zz + 0.12,
                  [(0.95, 0.75, 0.3), (0.5, 0.8, 0.6), (0.85, 0.5, 0.5)][(j + k) % 3], lw=1.0)
    # candeeiro cirúrgico no teto
    c = v(0.0, 2.55, 1.5)
    S.seg(ctx, cam, v(0.0, 3.0, 1.5), c, LINE, 5)
    S.obox(ctx, cam, c, S.rot_y(0), (0.32, 0.06, 0.32), (0.92, 0.93, 0.95))


def p3_top(ctx, t):
    cam = S.look(v(2.1, 1.50, -0.9), v(0.2, 1.15, 2.1), fov=52, Hs=HALF)
    lab_room(ctx, cam)
    S.exam_table(ctx, cam, -1.5, -0.75, 0.6, 2.6)
    S.box(ctx, cam, -1.48, -0.77, 0.90, 0.93, 0.62, 2.58, (0.96, 0.97, 0.98), lw=1.0)
    S.skeleton(ctx, cam, v(0.95, 0, 2.25), yaw=PI + 0.35)
    # ele a estudar o esqueleto: caderno azul na mão esquerda, a direita a tocar nas costelas
    q = stand(0.42, 1.82, 0.70, lean=0.14, head=0.22)
    q["head_yaw"] = 0.05
    f, r = r3d.basis(q["yaw"])
    q["handR"] = v(0.80, 1.27, 2.02)
    q["handL"] = shoulder(q, "L") + f * 0.26 + v(0, -0.36, 0) + r * 0.10
    J = D.solve(q)
    nbc = J["handL"] + f * 0.02 + v(0, 0.04, 0) + r * 0.08
    ex, ey = r3d.norm(r * 0.9 + f * 0.1), r3d.norm(v(0, -0.5, 0) - f * 0.85)
    D.draw(ctx, cam, J, DOC_STUDENT, eyes_state="open", hands={"R": (r3d.norm(v(0.35, -0.2, 1)), 0.35),
                                                               "L": (r, 0.55)},
           before_hands=lambda c: S.poly(c, cam, [nbc - ex * 0.11 - ey * 0.14, nbc + ex * 0.11 - ey * 0.14,
                                                  nbc + ex * 0.11 + ey * 0.14, nbc - ex * 0.11 + ey * 0.14],
                                         D.BLUE_D, LINE, 1.4))
    S.light_mul(ctx, W, HALF, [(520, 120, 700, (0.2, 0.2, 0.2), 1.0)], (0.92, 0.95, 0.96))
    S.vignette(ctx, W, HALF, 0.30)


def p3b_top(ctx, t):
    # a adormecer em cima dos livros (quarto dele à noite, candeeiro de secretária)
    cam = S.look(v(-0.35, 1.45, 0.05), v(2.0, 0.85, 1.70), fov=54, Hs=HALF)
    top = 0.75
    q = sit(1.30, 1.60, PI / 2, seat=0.46, lean=0.95, head=0.35)
    q["handR"] = v(1.86, top + 0.06, 1.80)
    q["handL"] = v(1.86, top + 0.06, 1.45)
    J = D.solve(q)
    bedroom(ctx, cam, "doc", night=True, under=lambda c: D.draw(c, cam, J, DOC_STUDENT, only="legs"))
    S.books(ctx, cam, 2.10, top, 2.15, n=6, seed=11, w=0.24, d=0.18)
    S.books(ctx, cam, 2.08, top, 1.05, n=4, seed=12, w=0.24, d=0.18)
    # livro aberto debaixo da cabeça
    S.poly(ctx, cam, [v(1.62, top + 0.01, 1.40), v(1.98, top + 0.01, 1.40), v(1.98, top + 0.01, 1.85),
                      v(1.62, top + 0.01, 1.85)], (0.98, 0.97, 0.92), LINE, 1.2)
    S.seg(ctx, cam, v(1.62, top + 0.012, 1.625), v(1.98, top + 0.012, 1.625), (0.6, 0.6, 0.6), 1.2)
    # candeeiro
    lb = v(2.15, top, 1.95)
    S.seg(ctx, cam, lb, lb + v(-0.05, 0.40, -0.1), LINE, 6)
    S.seg(ctx, cam, lb, lb + v(-0.05, 0.40, -0.1), (0.2, 0.35, 0.75), 4)
    S.obox(ctx, cam, lb + v(-0.15, 0.40, -0.2), S.rot_y(-0.6), (0.10, 0.06, 0.08), (0.2, 0.35, 0.75))
    # caneca
    S.obox(ctx, cam, v(1.80, top + 0.06, 1.12), S.rot_y(0), (0.04, 0.06, 0.04), (0.95, 0.95, 0.95))
    D.draw(ctx, cam, J, DOC_STUDENT, eyes_state="sleep", only="upper",
           hands={"R": (v(-0.2, 0, -1), 0.3), "L": (v(-0.2, 0, 1), 0.3)})
    # Zz
    hx, hy = cam.px(J["head"] + v(0, 0.28, -0.05))
    ctx.select_font_face("Inter Display Black")
    for i, (dx, dy, sz) in enumerate(((0, 0, 30), (26, -34, 24), (46, -62, 18))):
        ctx.set_font_size(sz)
        ctx.move_to(hx + dx, hy + dy)
        ctx.set_source_rgba(1, 1, 1, 0.85)
        ctx.show_text("z")
    lx, ly = cam.px(lb + v(-0.15, 0.30, -0.2))
    S.light_mul(ctx, W, HALF, [(lx, ly + 60, 560, (0.95, 0.78, 0.45), 1.0)], (0.18, 0.20, 0.34))
    S.glow(ctx, lx, ly + 30, 200, (0.6, 0.45, 0.2), 0.35)
    S.vignette(ctx, W, HALF, 0.45)


def garage(ctx, cam, night=True, rain=True, t=0.0):
    S.room(ctx, cam, -3.0, 3.0, -2.5, 4.0, 2.8, (0.62, 0.62, 0.64), (0.50, 0.50, 0.52), ceil=(0.55, 0.55, 0.57))
    S.tiles(ctx, cam, -3.0, 3.0, -2.5, 4.0, step=1.3, a=0.12)
    # portão de garagem aberto (parede da esquerda): vê-se a rua à noite com chuva
    def street(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.10, 0.12, 0.22)), (1, (0.22, 0.24, 0.34))])
        S.poly(c, cam, [v(-3.0, 0, -8), v(-30, 0, -8), v(-30, 0, 14), v(-3.0, 0, 14)], (0.20, 0.21, 0.26), None, 0)
        S.poly(c, cam, [v(-3.0, 0.005, -8), v(-4.6, 0.005, -8), v(-4.6, 0.005, 14), v(-3.0, 0.005, 14)],
               (0.30, 0.30, 0.34), None, 0)
        # casas do outro lado da rua
        for z0, z1, h, col in ((-6, -0.5, 5.5, (0.30, 0.28, 0.34)), (0.5, 6.0, 6.5, (0.26, 0.28, 0.36)),
                               (7.0, 13, 5.0, (0.32, 0.30, 0.36))):
            S.box(c, cam, -18, -11, 0, h, z0, z1, col, lw=1.0)
            for j in range(2):
                zz = z0 + 1.0 + j * (z1 - z0 - 2.0) / 1.5
                S.poly(c, cam, S.wall_rect(("x", -10.99), zz, zz + 1.2, 2.0, 3.2),
                       (1.0, 0.80, 0.45) if (j + int(z0)) % 2 == 0 else (0.15, 0.15, 0.2), LINE, 1.0)
        lp = v(-5.5, 4.2, 0.8)
        S.seg(c, cam, v(-5.5, 0, 0.8), lp, LINE, 6)
        S.seg(c, cam, v(-5.5, 0, 0.8), lp, (0.35, 0.36, 0.40), 4)
        x, y = cam.px(lp)
        S.glow(c, x, y, 220, (1.0, 0.8, 0.5), 0.75)
        gx, gy = cam.px(v(-5.5, 0, 0.8))
        S.glow(c, gx, gy, 260, (1.0, 0.75, 0.45), 0.35, sq=0.35)
        if rain:
            rng = np.random.default_rng(int(t * 30) + 3)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            for i in range(320):
                p = v(rng.uniform(-9, -3.1), rng.uniform(0, 5), rng.uniform(-3, 6))
                a, b = cam.px(p), cam.px(p + v(0.05, -0.35, 0))
                c.move_to(*a)
                c.line_to(*b)
            c.set_source_rgba(0.80, 0.86, 0.98, 0.55)
            c.set_line_width(1.8)
            c.stroke()
            for i in range(40):
                p = v(rng.uniform(-8, -3.1), 0.01, rng.uniform(-2, 6))
                x, y = cam.px(p)
                c.save()
                c.translate(x, y)
                c.scale(1, 0.3)
                c.arc(0, 0, 6 + 10 * rng.random(), 0, 2 * PI)
                c.restore()
                c.set_source_rgba(0.8, 0.85, 0.95, 0.35)
                c.set_line_width(1.2)
                c.stroke()
    pts = S.wall_rect(("x", -3.0), -1.2, 2.2, 0.0, 2.3, 0.004)
    ctx.save()
    ctx.new_path()
    td.poly(ctx, cam, pts)
    ctx.clip()
    street(ctx)
    ctx.restore()
    S.poly(ctx, cam, S.wall_rect(("x", -3.0), -1.2, 2.2, 2.05, 2.3, 0.006), (0.45, 0.46, 0.50), LINE, 1.4)
    for k in range(4):
        S.seg(ctx, cam, v(-2.99, 2.10 + k * 0.05, -1.2), v(-2.99, 2.10 + k * 0.05, 2.2), (0.3, 0.3, 0.33), 1.0)
    S.poly(ctx, cam, pts, (1, 1, 1), LINE, 1.6, a=0.0)
    # prateleiras com caixas
    S.box(ctx, cam, 2.35, 2.95, 0, 2.2, 1.0, 3.8, (0.42, 0.42, 0.46))
    for k in range(3):
        yy = 0.15 + k * 0.70
        S.box(ctx, cam, 2.30, 2.36, yy, yy + 0.04, 1.0, 3.8, (0.6, 0.6, 0.64), lw=1.0)
    rng = np.random.default_rng(6)
    for k in range(3):
        yy = 0.19 + k * 0.70
        zz = 1.1
        while zz < 3.5:
            dz = rng.uniform(0.35, 0.6)
            S.box(ctx, cam, 2.45, 2.90, yy, yy + rng.uniform(0.3, 0.5), zz, zz + dz, (0.76, 0.60, 0.40), lw=1.2)
            zz += dz + 0.05
    # pilha de caixas de cartão no fundo
    for (x0, y0, z0, s_) in ((-0.6, 0, 3.2, 0.55), (0.0, 0, 3.25, 0.5), (-0.35, 0.55, 3.25, 0.5),
                             (0.6, 0, 3.3, 0.5), (1.2, 0, 3.2, 0.6)):
        S.box(ctx, cam, x0, x0 + s_, y0, y0 + s_, z0, z0 + s_ * 0.9, (0.78, 0.62, 0.42))
        S.seg(ctx, cam, v(x0 + s_ / 2, y0 + s_ + 0.002, z0), v(x0 + s_ / 2, y0 + s_ + 0.002, z0 + s_ * 0.9),
              (0.6, 0.5, 0.35), 3)
    # lâmpada nua
    bl = v(0.3, 2.35, 1.5)
    S.seg(ctx, cam, v(0.3, 2.8, 1.5), bl, LINE, 2)
    x, y = cam.px(bl)
    ctx.arc(x, y, 0.06 * cam.scale(bl), 0, 2 * PI)
    ctx.set_source_rgb(1.0, 0.92, 0.6)
    ctx.fill()
    return bl


def p3_bot(ctx, t):
    cam = S.look(v(1.7, 1.40, -1.2), v(-0.9, 0.95, 1.4), fov=56, Hs=HALF)
    bl = garage(ctx, cam, t=t)
    # mesa dobrável com produto à porta: ninguém veio. Ele sentado numa caixa, cabeça nas mãos
    S.desk(ctx, cam, -2.2, -1.0, 0.2, 0.9, h=0.74, col=(0.85, 0.86, 0.88))
    for k in range(4):
        S.box(ctx, cam, -2.1 + k * 0.28, -1.88 + k * 0.28, 0.74, 0.92, 0.4, 0.62, (0.95, 0.40, 0.30) if k % 2 else
              (0.98, 0.98, 0.96), lw=1.2)
    S.box(ctx, cam, -0.35, 0.20, 0, 0.42, 1.0, 1.5, (0.78, 0.62, 0.42))
    q = sit(-0.08, 1.25, -0.9, seat=0.42, lean=0.75, head=0.85, knee=0.42)
    f, r = r3d.basis(q["yaw"])
    J0 = D.solve(q)
    hc = J0["head"]
    q["handR"] = hc + r * 0.10 + v(0, -0.02, 0) + f * 0.03
    q["handL"] = hc - r * 0.10 + v(0, -0.02, 0) + f * 0.03
    J = D.solve(q)
    D.draw(ctx, cam, J, ENT_HOOD, hands={"R": (v(0, 1, 0), 0.35), "L": (v(0, 1, 0), 0.35)})
    lx, ly = cam.px(bl)
    S.light_mul(ctx, W, HALF, [(lx, ly + 120, 700, (0.75, 0.62, 0.42), 1.0), (60, 520, 420, (0.45, 0.42, 0.40), 1.0)],
                (0.45, 0.47, 0.60))
    S.glow(ctx, lx, ly, 140, (1.0, 0.8, 0.4), 0.5)
    S.vignette(ctx, W, HALF, 0.45)


def p3b_bot(ctx, t):
    cam = S.look(v(1.7, 1.40, -1.2), v(-0.9, 0.95, 1.4), fov=56, Hs=HALF)
    bl = garage(ctx, cam, t=t, rain=False)
    S.desk(ctx, cam, -2.2, -1.0, 0.2, 0.9, h=0.74, col=(0.85, 0.86, 0.88))
    for k in range(4):
        S.box(ctx, cam, -2.1 + k * 0.28, -1.88 + k * 0.28, 0.74, 0.92, 0.4, 0.62, (0.95, 0.40, 0.30) if k % 2 else
              (0.98, 0.98, 0.96), lw=1.2)
    # volta a tentar: levanta uma caixa nova com as duas mãos (passo em frente)
    q = walk(-0.1, 1.1, -PI / 2 - 0.25, 0.30, stride=0.55, amp=0.0)
    f, r = r3d.basis(q["yaw"])
    q["lean"] = -0.04
    bc = shoulder(q, "R") * 0.5 + shoulder(q, "L") * 0.5 + f * 0.30 + v(0, -0.30, 0)
    q["handR"] = bc + r * 0.205 - v(0, 0.06, 0)
    q["handL"] = bc - r * 0.205 - v(0, 0.06, 0)
    q["lean"] = 0.10
    J = D.solve(q)
    D.draw(ctx, cam, J, ENT_HOOD, eyes_state="open",
           hands={"R": (r3d.norm(-r + f * 0.4), 0.45), "L": (r3d.norm(r + f * 0.4), 0.45)},
           before_hands=lambda c: S.obox(c, cam, bc, (r, v(0, 1, 0), f), (0.19, 0.15, 0.16), (0.78, 0.62, 0.42)))
    lx, ly = cam.px(bl)
    S.light_mul(ctx, W, HALF, [(lx, ly + 120, 760, (0.75, 0.62, 0.42), 1.0), (60, 520, 420, (0.45, 0.42, 0.40), 1.0)],
                (0.52, 0.52, 0.62))
    S.glow(ctx, lx, ly, 160, (1.0, 0.8, 0.4), 0.6)
    S.vignette(ctx, W, HALF, 0.40)


def plan3(t):
    return split(p3_top, p3_bot, t)


def plan3b(t):
    return split(p3b_top, p3b_bot, t)


# ================================================================ PLANO 4 · corredor do hospital / formatura / escritório com grua
def corridor(ctx, cam):
    L = 22.0
    S.room(ctx, cam, -1.6, 1.6, -2.0, L, 2.8, (0.84, 0.90, 0.86), (0.78, 0.80, 0.80), ceil=(0.94, 0.95, 0.95),
           back=(0.80, 0.86, 0.84))
    S.tiles(ctx, cam, -1.6, 1.6, -2.0, L, step=0.8, a=0.12)
    # faixa de proteção + corrimão nas paredes
    for x in (-1.6, 1.6):
        S.poly(ctx, cam, S.wall_rect(("x", x), -2.0, L, 0.0, 1.0, 0.004), (0.55, 0.75, 0.72), LINE, 1.0)
        sg = 1 if x < 0 else -1
        S.box(ctx, cam, x if sg > 0 else x - 0.05, x + 0.05 if sg > 0 else x, 0.95, 1.0, -2.0, L,
              (0.85, 0.86, 0.88), lw=1.0)
    # portas dos quartos
    for z in (1.5, 5.5, 9.5, 13.5, 17.5):
        for x in (-1.6, 1.6):
            S.door(ctx, cam, ("x", x), z, z + 1.1, col=(0.62, 0.78, 0.86), window=(0.85, 0.93, 0.98))
    # luzes no teto
    for z in np.arange(0.0, L, 2.4):
        S.poly(ctx, cam, [v(-0.45, 2.795, z), v(0.45, 2.795, z), v(0.45, 2.795, z + 0.9), v(-0.45, 2.795, z + 0.9)],
               (1.0, 1.0, 0.97), LINE, 1.0)
    # placas suspensas (só setas e cruz, sem texto)
    for z in (7.0, 15.0):
        S.box(ctx, cam, -0.7, 0.7, 2.25, 2.55, z, z + 0.05, (0.20, 0.50, 0.75), lw=1.2)
        S.text3(ctx, cam, "+", v(-0.4, 2.40, z - 0.01), v(1, 0, 0), v(0, -1, 0), 0.22, (1, 1, 1))
        S.text3(ctx, cam, "→", v(0.35, 2.40, z - 0.01), v(1, 0, 0), v(0, -1, 0), 0.20, (1, 1, 1))


def p4_top(ctx, t):
    cam = S.look(v(0.35, 1.45, -1.6), v(-0.1, 1.20, 8.0), fov=54, Hs=HALF)
    corridor(ctx, cam)
    S.gurney(ctx, cam, 0.85, 1.45, 8.0, 10.1)
    # pessoal ao fundo (cinzento)
    for (x, z, yaw, s0) in ((-0.8, 12.5, PI, 0.2), (0.6, 16.0, 0.1, 0.7)):
        person(ctx, cam, walk(x, z, yaw, s0), dict(EXTRA, top=(0.70, 0.82, 0.80), pants=(0.70, 0.82, 0.80)), eyes=None)
    # ELE de farda azul a caminhar para a câmara com uma prancheta
    q = walk(-0.25, 2.6, PI, 0.15, stride=0.72)
    f, r = r3d.basis(q["yaw"])
    q["handR"] = shoulder(q, "R") + f * 0.30 + v(0, -0.30, 0) - r * 0.02
    q["head"] = 0.20
    J = D.solve(q)
    cb = J["handR"] + f * 0.03 + v(0, 0.07, 0) - r * 0.08
    ex, ey = r3d.norm(-r), r3d.norm(v(0, -0.45, 0) + f * 0.9)
    D.draw(ctx, cam, J, DOC_SCRUBS, eyes_state="open", hands={"R": (-r, 0.6)},
           before_hands=lambda c: (S.poly(c, cam, [cb - ex * 0.12 - ey * 0.16, cb + ex * 0.12 - ey * 0.16,
                                                   cb + ex * 0.12 + ey * 0.16, cb - ex * 0.12 + ey * 0.16],
                                          (0.55, 0.40, 0.28), LINE, 1.4),
                                   S.poly(c, cam, [cb - ex * 0.10 - ey * 0.12, cb + ex * 0.10 - ey * 0.12,
                                                   cb + ex * 0.10 + ey * 0.14, cb - ex * 0.10 + ey * 0.14],
                                          (0.98, 0.98, 0.96), LINE, 1.0)))
    D.eyes  # noqa
    S.light_mul(ctx, W, HALF, [(540, 200, 900, (0.15, 0.15, 0.12), 1.0)], (0.95, 0.97, 0.97))
    S.vignette(ctx, W, HALF, 0.30)


def p4b_top(ctx, t):
    # formatura ao ar livre: fachada da faculdade, colegas de beca, chapéus no ar
    cam = S.look(v(0.6, 1.30, -3.6), v(0.0, 1.9, 6.0), fov=56, Hs=HALF)
    S.vgrad(ctx, W, HALF, [(0, (0.38, 0.62, 0.92)), (0.6, (0.72, 0.85, 0.97)), (1, (0.88, 0.93, 0.98))])
    S.poly(ctx, cam, [v(-40, 0, -6), v(40, 0, -6), v(40, 0, 40), v(-40, 0, 40)], (0.45, 0.68, 0.38), LINE, 1.0)
    # edifício clássico (colunas, frontão, escadaria)
    S.box(ctx, cam, -9, 9, 0, 0.6, 9.0, 12.0, (0.88, 0.85, 0.78))
    S.box(ctx, cam, -9, 9, 0.6, 7.0, 11.0, 16.0, (0.93, 0.90, 0.84))
    for i in range(8):
        x = -7.4 + i * 2.1
        S.tube(ctx, cam, [v(x, 0.6, 10.2), v(x, 6.4, 10.2)], (0.97, 0.95, 0.90), 0.30)
    S.box(ctx, cam, -9, 9, 6.4, 7.2, 9.6, 11.0, (0.93, 0.90, 0.84))
    S.poly(ctx, cam, [v(-9, 7.2, 9.6), v(9, 7.2, 9.6), v(0, 9.6, 9.6)], (0.95, 0.92, 0.86), LINE, 1.6)
    for x, z in ((-12, 8), (12, 7), (-15, 14), (15, 13)):
        S.tree(ctx, cam, x, z, 6.0, 2.4, seed=int(abs(x)))
    # bandeirolas
    for i in range(14):
        x = -7 + i * 1.0
        S.poly(ctx, cam, [v(x, 5.8, 9.5), v(x + 0.8, 5.8, 9.5), v(x + 0.4, 5.2, 9.5)],
               [D.BLUE, (1.0, 0.78, 0.2), (0.95, 0.95, 0.95)][i % 3], LINE, 1.0)
    # colegas de beca a atirar os chapéus
    rng = np.random.default_rng(3)
    crowd = []
    for i, x in enumerate((-3.6, -2.4, -1.2, 1.2, 2.4, 3.6, -3.0, -1.8, 1.8, 3.0)):
        z = 3.2 if i < 6 else 4.6
        crowd.append((z, x))
    for z, x in sorted(crowd, reverse=True):
        q = stand(x, z, PI + rng.uniform(-0.3, 0.3), lean=-0.05, head=-0.3)
        f, r = r3d.basis(q["yaw"])
        q["handR"] = shoulder(q, "R") + v(0, 0.48, 0) + r * 0.12
        q["handL"] = shoulder(q, "L") + v(0, 0.48, 0) - r * 0.12
        person(ctx, cam, q, dict(gown=D.GOWN, pants=(0.3, 0.3, 0.35), shoes=D.SHOE), eyes="closed")
    # ELE ao centro, a saltar, com estola azul
    x, z = 0.0, 2.2
    pel = v(x, 0.92 + 0.22, z)
    q = dict(pel=pel, yaw=PI, lean=-0.06, roll=0.0, head=-0.30)
    f, r = r3d.basis(q["yaw"])
    for side, sg in (("R", 1), ("L", -1)):
        q["foot" + side] = pel + v(0, -0.62, 0) + r * (0.12 * sg) - f * 0.22
        q["knee_t" + side] = pel + f * 0.5 + r * (0.14 * sg)
    q["handR"] = shoulder(q, "R") + v(0, 0.50, 0) + r * 0.10
    q["handL"] = shoulder(q, "L") + v(0, 0.46, 0) - r * 0.20
    contact(ctx, cam, v(x, 0, z), 0.3, 0.3)
    J = D.solve(q)
    D.draw(ctx, cam, J, dict(gown=D.GOWN, pants=D.JEANS, shoes=D.SHOE, tie=D.BLUE, collar=True), eyes_state="closed",
           hands={"R": (v(0, 1, 0), 1.0), "L": (v(0, 1, 0), 0.1)})
    # estola azul por cima da beca
    for sg in (-1, 1):
        a = J["nb"] + J["r"] * 0.07 * sg + J["f"] * 0.09 - J["tu"] * 0.02
        b = J["pel"] + J["r"] * 0.08 * sg + J["f"] * 0.13 - J["tu"] * 0.05
        S.tube(ctx, cam, [a, b], D.BLUE, 0.035)
    # chapéus no ar (o dele a subir da mão esquerda)
    for i in range(9):
        p = v(rng.uniform(-4, 4), rng.uniform(3.0, 4.6), rng.uniform(2.5, 5))
        if i == 0:
            p = J["handL"] + v(-0.15, 0.55, 0)
        ang = rng.uniform(0, PI)
        a1 = v(math.cos(ang), 0.25, math.sin(ang)) * 0.22
        a2 = v(-math.sin(ang), -0.1, math.cos(ang)) * 0.22
        S.poly(ctx, cam, [p + a1, p + a2, p - a1, p - a2], (0.12, 0.12, 0.14), LINE, 1.4)
        S.seg(ctx, cam, p, p + a2 * 0.9 - v(0, 0.08, 0), (1.0, 0.78, 0.18), 2)
    S.vignette(ctx, W, HALF, 0.25)


def office_small(ctx, cam, crane_k=0.4, late=False):
    S.room(ctx, cam, -2.2, 2.2, -2.5, 2.4, 2.7, (0.90, 0.88, 0.84), (0.42, 0.40, 0.42), ceil=(0.95, 0.94, 0.92))
    S.tiles(ctx, cam, -2.2, 2.2, -2.5, 2.4, step=0.5, a=0.10)

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.50, 0.70, 0.92)), (1, (0.86, 0.92, 0.97))])
        S.poly(c, cam, [v(-90, -12, 10), v(90, -12, 10), v(90, -12, 300), v(-90, -12, 300)], (0.58, 0.60, 0.55), None, 0)
        S.city(c, cam, 110, -120, 120, seed=12, col=(0.68, 0.74, 0.82), hmin=0, hmax=22, base=-12)
        S.city(c, cam, 30, -60, -16, seed=13, col=(0.74, 0.72, 0.70), hmin=-6, hmax=6, base=-12, depth=6)
        S.frame_building(c, cam, -12, 10, 62, 74, floors=6 if not late else 8, done=crane_k, fh=3.4, base=-12)
        S.crane(c, cam, 1.0, 80.0, h=36.0, jib=24.0, yaw=PI, base=-12)
    S.window(ctx, cam, ("z", 2.4), -1.5, 1.5, 0.8, 2.45, view, mullions=(2, 0))
    # estante com dossiês, planta, quadro de cortiça
    S.box(ctx, cam, -2.2, -1.85, 0, 1.9, 0.3, 1.9, (0.70, 0.55, 0.40))
    for k in range(4):
        S.box(ctx, cam, -1.86, -1.84, 0.25 + k * 0.42, 0.27 + k * 0.42, 0.3, 1.9, (0.6, 0.48, 0.35), lw=1.0)
        for j in range(5):
            zz = 0.40 + j * 0.28
            S.box(ctx, cam, -2.1, -1.88, 0.27 + k * 0.42, 0.60 + k * 0.42, zz, zz + 0.08,
                  [(0.85, 0.15, 0.15), (0.25, 0.25, 0.3), (0.9, 0.9, 0.9)][(j + k) % 3], lw=1.0)
    S.poly(ctx, cam, S.wall_rect(("x", 2.2), -0.6, 0.9, 1.2, 2.0, 0.006), (0.78, 0.62, 0.42), LINE, 1.4)
    for j in range(5):
        S.poly(ctx, cam, S.wall_rect(("x", 2.2), -0.5 + j * 0.27, -0.32 + j * 0.27, 1.45 + 0.15 * (j % 2),
                                     1.70 + 0.15 * (j % 2), 0.010), (0.98, 0.98, 0.96), LINE, 1.0)
    pot = v(1.85, 0, 2.0)
    S.box(ctx, cam, 1.7, 2.0, 0, 0.35, 1.85, 2.15, (0.85, 0.45, 0.30))
    for a in np.linspace(0, 2 * PI, 9):
        S.tube(ctx, cam, [pot + v(0, 0.35, 0), pot + v(0.25 * math.cos(a), 0.9, 0.25 * math.sin(a))],
               (0.30, 0.62, 0.35), 0.05)


def p4_bot(ctx, t, late=False):
    cam = S.look(v(1.45, 1.30, -1.55), v(-0.25, 1.25, 1.6), fov=56, Hs=HALF)
    office_small(ctx, cam, crane_k=0.35 if not late else 0.7, late=late)
    S.office_chair(ctx, cam, -0.10, 1.95, PI, col=(0.15, 0.15, 0.18), back_h=0.65)
    q = sit(-0.10, 1.85, PI, seat=0.48, lean=0.28, head=0.40)
    f, r = r3d.basis(q["yaw"])
    pen = v(-0.32, 0.77, 1.15)
    q["handR"] = pen + v(0.0, 0.03, 0.05)
    q["handL"] = v(0.10, 0.79, 1.18)
    J = D.solve(q)
    D.draw(ctx, cam, J, ENT_SHIRT, only="legs")
    S.desk(ctx, cam, -0.95, 0.75, 0.75, 1.55, col=S.WOOD_L)
    # papéis, caneta, portátil
    for k, (x, z, ang) in enumerate(((-0.55, 1.05, 0.2), (-0.35, 1.25, -0.1), (0.25, 1.0, 0.05))):
        c = v(x, 0.755 + 0.001 * k, z)
        ex, ez = v(math.cos(ang), 0, -math.sin(ang)), v(math.sin(ang), 0, math.cos(ang))
        S.poly(ctx, cam, [c - ex * 0.10 - ez * 0.14, c + ex * 0.10 - ez * 0.14, c + ex * 0.10 + ez * 0.14,
                          c - ex * 0.10 + ez * 0.14], (0.99, 0.99, 0.97), LINE, 1.0)
    S.laptop(ctx, cam, 0.45, 0.75, 1.30, PI + 0.2, scr=(0.85, 0.92, 1.0))
    D.draw(ctx, cam, J, ENT_SHIRT, eyes_state="open", only="upper", hands={"R": (v(0, -0.6, -1), 0.8), "L": (v(-0.2, -0.3, -1), 0.2)})
    S.seg(ctx, cam, pen, pen + v(0.04, 0.12, 0.08), LINE, 5)
    S.seg(ctx, cam, pen, pen + v(0.04, 0.12, 0.08), (0.1, 0.1, 0.1), 3)
    S.light_mul(ctx, W, HALF, [(560, 260, 800, (0.15, 0.14, 0.10), 1.0)], (0.94, 0.94, 0.94))
    S.vignette(ctx, W, HALF, 0.30)


def p4b_bot(ctx, t):
    # mais tarde: ele de pé à janela, café na mão, a olhar para a grua (o prédio subiu)
    cam = S.look(v(1.3, 1.25, -0.9), v(-0.2, 1.45, 2.4), fov=56, Hs=HALF)
    office_small(ctx, cam, crane_k=0.75, late=True)
    q = stand(1.05, 2.0, -0.20, lean=0.0, head=-0.12)
    f, r = r3d.basis(q["yaw"])
    q["handR"] = shoulder(q, "R") + f * 0.25 + v(0, -0.28, 0) - r * 0.05
    J = D.solve(q)
    mug = J["handR"] + f * 0.03 + v(0, 0.03, 0)
    D.draw(ctx, cam, J, ENT_SHIRT, eyes_state="open", hands={"R": (-r, 0.7)},
           before_hands=lambda c: S.obox(c, cam, mug, S.rot_y(0), (0.045, 0.06, 0.045), (0.95, 0.95, 0.95)))
    S.desk(ctx, cam, -0.95, 0.75, 0.35, 1.15, col=S.WOOD_L, panel=True)
    S.laptop(ctx, cam, 0.40, 0.75, 0.80, PI + 0.2, scr=(0.85, 0.92, 1.0))
    S.light_mul(ctx, W, HALF, [(540, 300, 800, (0.15, 0.14, 0.10), 1.0)], (0.92, 0.92, 0.94))
    S.vignette(ctx, W, HALF, 0.30)


def plan4(t):
    return split(p4_top, p4_bot, t)


def plan4b(t):
    return split(p4b_top, p4b_bot, t)


# ================================================================ PLANO 5 · rua de fato / janela grande
def p5_top(ctx, t):
    cam = S.look(v(3.2, 1.25, -2.0), v(0.0, 1.55, 6.0), fov=54, Hs=HALF)
    S.vgrad(ctx, W, HALF, [(0, (0.55, 0.72, 0.92)), (1, (0.90, 0.92, 0.95))])
    # passeio (x -1.5..2), estrada à direita, prédios à esquerda
    S.poly(ctx, cam, [v(-1.5, 0, -6), v(2.0, 0, -6), v(2.0, 0, 80), v(-1.5, 0, 80)], (0.78, 0.76, 0.72), LINE, 1.2)
    S.tiles(ctx, cam, -1.5, 2.0, -6, 80, step=1.0, a=0.10)
    S.box(ctx, cam, 2.0, 2.2, 0, 0.15, -6, 80, (0.70, 0.70, 0.70), lw=1.0)
    S.poly(ctx, cam, [v(2.2, 0, -6), v(14, 0, -6), v(14, 0, 80), v(2.2, 0, 80)], (0.32, 0.33, 0.36), LINE, 1.2)
    for z in np.arange(-4, 80, 6):
        S.poly(ctx, cam, [v(7.9, 0.005, z), v(8.1, 0.005, z), v(8.1, 0.005, z + 3), v(7.9, 0.005, z + 3)],
               (0.95, 0.95, 0.9), None, 0)
    for (z0, z1, h, col) in ((-6, 8, 18, (0.82, 0.72, 0.62)), (8.5, 20, 26, (0.70, 0.74, 0.80)),
                             (20.5, 34, 14, (0.86, 0.80, 0.70)), (34.5, 60, 30, (0.66, 0.70, 0.76))):
        S.box(ctx, cam, -9, -1.5, 0, h, z0, z1, col, lw=1.4)
        for i in range(int(h / 3.2)):
            for zz in np.arange(z0 + 0.8, z1 - 1.0, 2.2):
                S.poly(ctx, cam, S.wall_rect(("x", -1.5), zz, zz + 1.3, 1.0 + i * 3.2, 2.6 + i * 3.2, -0.01),
                       (0.62, 0.76, 0.88), LINE, 0.8)
    for z in (4.0, 14.0, 24.0):
        S.tree(ctx, cam, 1.6, z, 4.5, 1.4, seed=int(z))
    for (x, z, s0) in ((0.6, 9.0, 0.3), (-0.6, 16, 0.6)):
        person(ctx, cam, walk(x, z, PI, s0), EXTRA, eyes=None)
    S.car(ctx, cam, 5.0, 10.0, col=(0.85, 0.30, 0.25))
    # ELE de fato e gravata azul, pasta na mão, a caminhar para a câmara
    q = walk(0.4, 1.6, PI - 0.15, 0.6, stride=0.74)
    f, r = r3d.basis(q["yaw"])
    q["handR"] = shoulder(q, "R") + v(0, -0.56, 0) + r * 0.06 + f * 0.02
    q["head"] = -0.05
    J = D.solve(q)
    bc = J["handR"] + v(0, -0.17, 0)
    D.draw(ctx, cam, J, DOC_SUIT, eyes_state="open", hands={"R": (v(0, -1, 0) - f * 0.2, 0.8)},
           before_hands=lambda c: S.obox(c, cam, bc, (f, v(0, 1, 0), r), (0.20, 0.14, 0.045), (0.30, 0.20, 0.12)))
    S.vignette(ctx, W, HALF, 0.25)


def p5_bot(ctx, t):
    # gabinete no alto de uma torre, janela de chão ao teto; ele de costas (3/4) a olhar a cidade, gravata vermelha
    cam = S.look(v(1.15, 1.50, 1.55), v(-0.55, 1.30, 4.2), fov=52, Hs=HALF)
    S.room(ctx, cam, -3.5, 3.5, -2.0, 4.2, 3.0, (0.88, 0.86, 0.82), (0.36, 0.30, 0.26), ceil=(0.93, 0.92, 0.90))
    S.planks(ctx, cam, -3.5, 3.5, -2.0, 4.2, step=0.22, a=0.18, col=(0.15, 0.1, 0.08))

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.95, 0.70, 0.45)), (0.7, (0.98, 0.86, 0.70)), (1, (0.95, 0.90, 0.85))])
        S.city(c, cam, 160, -260, 260, seed=22, col=(0.62, 0.58, 0.68), hmin=-40, hmax=20, depth=80, base=-90)
        S.city(c, cam, 50, -120, 120, seed=21, col=(0.48, 0.46, 0.58), hmin=-60, hmax=-12, depth=60, base=-90)
    S.window(ctx, cam, ("z", 4.2), -3.4, 3.4, 0.05, 2.95, view, frame=(0.20, 0.20, 0.22), mullions=(3, 0), t=0.05,
             sill=False)
    q = stand(-0.55, 3.45, -0.35, lean=0.0, head=0.05)
    q["head_yaw"] = 0.25
    f, r = r3d.basis(q["yaw"])
    q["handR"] = q["pel"] - f * 0.13 + r * 0.06 + v(0, -0.02, 0)
    q["handL"] = q["pel"] - f * 0.13 - r * 0.06 + v(0, -0.02, 0)
    # reflexo dele no vidro (vê-se a cara e a gravata vermelha)
    rq = mirror_z(q, 4.2)
    rs, rc = new_surface(W, HALF)
    rJ = D.solve(rq)
    rf, rr = r3d.basis(rq["yaw"])
    D.draw(rc, cam, rJ, ENT_SUIT, eyes_state="open", hands={"R": (-rr, 0.6), "L": (rr, 0.6)})
    ctx.save()
    ctx.new_path()
    td.poly(ctx, cam, S.wall_rect(("z", 4.2), -3.4, 3.4, 0.05, 2.95, 0.01))
    ctx.clip()
    ctx.set_source_surface(rs, 0, 0)
    ctx.paint_with_alpha(0.38)
    ctx.restore()
    J = D.solve(q)
    D.draw(ctx, cam, J, ENT_SUIT, eyes_state="open", hands={"R": (-r, 0.6), "L": (r, 0.6)})
    S.light_mul(ctx, W, HALF, [(380, 250, 800, (0.25, 0.15, 0.05), 1.0)], (0.84, 0.82, 0.84))
    S.vignette(ctx, W, HALF, 0.30)


def plan5(t):
    return split(p5_top, p5_bot, t)


# ================================================================ PLANOS 6 e 11 · exterior do hospital
HOSP = "MERIDIAN HOSPITAL"


def logo(ctx, cam, c, ex, ey, size, col=(0.85, 0.12, 0.15), bg=(1, 1, 1)):
    """Logótipo do hospital: círculo com cruz e um batimento cardíaco."""
    c = np.asarray(c, float)
    ring = [c + (ex * math.cos(a) + ey * math.sin(a)) * size for a in np.linspace(0, 2 * PI, 40)]
    S.poly(ctx, cam, ring, bg, LINE, 1.6)
    ring2 = [c + (ex * math.cos(a) + ey * math.sin(a)) * size * 0.86 for a in np.linspace(0, 2 * PI, 40)]
    ctx.new_path()
    td.poly(ctx, cam, ring2)
    ctx.set_source_rgb(*col)
    ctx.set_line_width(max(1.5, 0.08 * size * cam.scale(c)))
    ctx.stroke()
    a, b = 0.18, 0.55
    cross = [(-a, -b), (a, -b), (a, -a), (b, -a), (b, a), (a, a), (a, b), (-a, b), (-a, a), (-b, a), (-b, -a), (-a, -a)]
    S.poly(ctx, cam, [c + ex * x * size + ey * y * size for x, y in cross], col, LINE, 1.2)


def hospital_ext(ctx, cam, dusk=False, t=0.0):
    # céu
    if dusk:
        S.vgrad(ctx, cam.W, cam.H, [(0, (0.20, 0.18, 0.38)), (0.45, (0.62, 0.38, 0.45)), (0.75, (0.98, 0.62, 0.38)),
                                    (1, (1.0, 0.78, 0.55))])
    else:
        S.vgrad(ctx, cam.W, cam.H, [(0, (0.36, 0.62, 0.92)), (0.7, (0.70, 0.84, 0.97)), (1, (0.86, 0.92, 0.98))])
    S.city(ctx, cam, 60, -120, 120, seed=31, col=(0.70, 0.74, 0.82) if not dusk else (0.38, 0.34, 0.46),
           hmin=10, hmax=40, lit=0.0 if not dusk else 0.4, depth=40)
    # chão: passeio de cá (z 2..7), estrada (7..15), praça (15..20)
    S.poly(ctx, cam, [v(-80, 0, -10), v(80, 0, -10), v(80, 0, 7), v(-80, 0, 7)], (0.74, 0.72, 0.68), LINE, 1.0)
    S.poly(ctx, cam, [v(-80, 0, 7), v(80, 0, 7), v(80, 0, 15), v(-80, 0, 15)], (0.30, 0.31, 0.34) if not dusk else
           (0.24, 0.24, 0.28), LINE, 1.0)
    S.poly(ctx, cam, [v(-80, 0, 15), v(80, 0, 15), v(80, 0, 60), v(-80, 0, 60)], (0.80, 0.78, 0.74), LINE, 1.0)
    S.tiles(ctx, cam, -30, 30, 15, 20, step=1.2, a=0.10)
    S.tiles(ctx, cam, -30, 30, -4, 7, step=1.2, a=0.10)
    for z in (7.0, 15.0):
        S.box(ctx, cam, -80, 80, 0, 0.14, z - 0.15, z, (0.82, 0.82, 0.80), lw=1.0)
    # traço do meio da estrada
    for x in np.arange(-60, 60, 4):
        if -3 < x < 3:
            continue
        S.poly(ctx, cam, [v(x, 0.004, 10.9), v(x + 2, 0.004, 10.9), v(x + 2, 0.004, 11.1), v(x, 0.004, 11.1)],
               (0.95, 0.85, 0.30), None, 0)
    # passadeira (riscas paralelas à estrada)
    z = 7.4
    while z < 14.7:
        S.poly(ctx, cam, [v(-2.0, 0.006, z), v(2.0, 0.006, z), v(2.0, 0.006, z + 0.5), v(-2.0, 0.006, z + 0.5)],
               (0.97, 0.97, 0.95), LINE, 0.8)
        z += 1.0
    # edifício principal
    wall = (0.93, 0.94, 0.95)
    S.box(ctx, cam, -16, 12, 0, 22, 20, 40, wall, lw=1.8)
    lit_rng = np.random.default_rng(5)
    for i in range(6):
        y = 5.6 + i * 2.7
        if y > 20.5:
            break
        for x in np.arange(-15.2, 11.5, 1.9):
            if -3.4 < x < 1.6 and y < 9:
                continue
            on = dusk and lit_rng.random() < 0.6
            S.poly(ctx, cam, S.wall_rect(("z", 20.0), x, x + 1.3, y, y + 1.6, 0.02),
                   (1.0, 0.86, 0.55) if on else ((0.55, 0.72, 0.86) if not dusk else (0.30, 0.34, 0.48)), LINE, 1.0)
    # faixa de cor
    S.poly(ctx, cam, S.wall_rect(("z", 20.0), -16, 12, 4.6, 5.0, 0.015), (0.20, 0.45, 0.72), LINE, 1.0)
    # entrada principal: átrio de vidro + pala com o nome
    S.box(ctx, cam, -3.4, 1.6, 0, 4.2, 17.6, 20, (0.55, 0.74, 0.86) if not dusk else (1.0, 0.86, 0.6), lw=1.6)
    for x in np.arange(-3.4, 1.7, 1.0):
        S.seg(ctx, cam, v(x, 0, 17.59), v(x, 4.2, 17.59), (0.85, 0.88, 0.9), 2)
    S.poly(ctx, cam, [v(-1.6, 0, 17.58), v(-0.1, 0, 17.58), v(-0.1, 2.4, 17.58), v(-1.6, 2.4, 17.58)],
           (0.30, 0.42, 0.52) if not dusk else (1.0, 0.92, 0.72), LINE, 1.4)
    S.box(ctx, cam, -4.4, 2.6, 4.2, 4.5, 16.2, 20, (0.92, 0.92, 0.93), lw=1.6)
    S.box(ctx, cam, -4.4, 2.6, 4.5, 5.4, 16.2, 16.5, (0.20, 0.45, 0.72), lw=1.6)
    S.text3(ctx, cam, HOSP, v(-0.9, 4.95, 16.18), v(1, 0, 0), v(0, -1, 0), 0.46, (1, 1, 1), spacing=0.05)
    # logótipo grande no topo da fachada + cruz vermelha luminosa no telhado
    logo(ctx, cam, v(-0.9, 17.8, 19.95), v(1, 0, 0), v(0, -1, 0), 1.9)
    S.box(ctx, cam, -13.5, -9.5, 22, 26, 24, 24.4, (0.97, 0.97, 0.97), lw=1.6)
    cx, cy = -11.5, 24.0
    for (w_, h_) in ((0.6, 1.8), (1.8, 0.6)):
        S.poly(ctx, cam, [v(cx - w_, cy - h_, 23.98), v(cx + w_, cy - h_, 23.98), v(cx + w_, cy + h_, 23.98),
                          v(cx - w_, cy + h_, 23.98)], (0.90, 0.10, 0.12), None, 0)
    if dusk:
        x, y = cam.px(v(cx, cy, 23.9))
        S.glow(ctx, x, y, 0.06 * cam.scale(v(cx, cy, 23.9)) * 40, (1.0, 0.2, 0.2), 0.5)
    # urgências: pala com faixa vermelha à direita + ambulância
    S.box(ctx, cam, 3.0, 10.5, 0, 4.0, 19.0, 20.0, (0.80, 0.84, 0.88), lw=1.4)
    S.poly(ctx, cam, S.wall_rect(("z", 19.0), 4.0, 7.2, 0.0, 2.6, 0.01), (0.55, 0.70, 0.82) if not dusk else
           (1.0, 0.9, 0.7), LINE, 1.4)
    for x in (3.3, 10.2):
        S.box(ctx, cam, x, x + 0.25, 0, 3.6, 15.6, 15.85, (0.85, 0.85, 0.86), lw=1.2)
    S.box(ctx, cam, 3.0, 10.6, 3.6, 3.9, 15.4, 19.2, (0.92, 0.92, 0.93), lw=1.4)
    S.box(ctx, cam, 3.0, 10.6, 3.9, 4.4, 15.4, 15.6, (0.88, 0.12, 0.14), lw=1.4)
    for k in range(3):
        xx = 4.6 + k * 2.3
        S.poly(ctx, cam, [v(xx - 0.12, 4.0, 15.38), v(xx + 0.12, 4.0, 15.38), v(xx + 0.12, 4.3, 15.38),
                          v(xx - 0.12, 4.3, 15.38)], (1, 1, 1), None, 0)
        S.poly(ctx, cam, [v(xx - 0.28, 4.09, 15.38), v(xx + 0.28, 4.09, 15.38), v(xx + 0.28, 4.21, 15.38),
                          v(xx - 0.28, 4.21, 15.38)], (1, 1, 1), None, 0)
    S.ambulance(ctx, cam, 4.0, 16.4)
    if dusk:
        for xx, col in ((4.9, (1.0, 0.2, 0.2)), (6.1, (0.3, 0.5, 1.0))):
            x, y = cam.px(v(xx, 2.7, 17.4))
            S.glow(ctx, x, y, 60, col, 0.6)
    # árvores e candeeiros na praça
    for x in (-12.0, -7.0, 13.5):
        S.tree(ctx, cam, x, 17.0, 5.0, 1.6, seed=int(abs(x)) + 3,
               col=(0.32, 0.58, 0.32) if not dusk else (0.22, 0.30, 0.26))
    for x in (-5.0, 3.0):
        lp = v(x, 4.5, 15.6)
        S.seg(ctx, cam, v(x, 0, 15.6), lp, LINE, 5)
        S.seg(ctx, cam, v(x, 0, 15.6), lp, (0.4, 0.42, 0.45), 3)
        S.seg(ctx, cam, lp, lp + v(0, 0, -0.6), LINE, 4)
        if dusk:
            x2, y2 = cam.px(lp + v(0, -0.1, -0.6))
            S.glow(ctx, x2, y2, 70, (1.0, 0.82, 0.5), 0.8)
    # carros estacionados à esquerda (lado de lá)
    S.car(ctx, cam, -14.0, 12.8, col=(0.75, 0.75, 0.78))
    S.car(ctx, cam, -9.2, 12.8, col=(0.30, 0.40, 0.62))


def plan6(t):
    surf, ctx = new_surface()
    cam = S.look(v(-3.4, 1.6, -2.6), v(0.6, 7.6, 20.0), fov=64)
    hospital_ext(ctx, cam)
    # ELE (fato azul-marinho, gravata azul, pasta) na passadeira, de costas, a ir para a entrada
    q = walk(-0.6, 11.4, 0.03, 0.8, stride=0.72)
    f, r = r3d.basis(q["yaw"])
    q["handR"] = shoulder(q, "R") + v(0, -0.56, 0) + r * 0.06
    contact(ctx, cam, v(-0.6, 0, 11.4), 0.35, 0.35)
    J = D.solve(q)
    bc = J["handR"] + v(0, -0.17, 0)
    D.draw(ctx, cam, J, DOC_SUIT, hands={"R": (v(0, -1, 0), 0.8)},
           before_hands=lambda c: S.obox(c, cam, bc, (f, v(0, 1, 0), r), (0.20, 0.14, 0.045), (0.30, 0.20, 0.12)))
    S.vignette(ctx, W, H, 0.25)
    return surf


def plan11(t):
    surf, ctx = new_surface()
    cam = S.look(v(-1.5, 1.10, 4.6), v(0.3, 2.9, 16.0), fov=66)
    hospital_ext(ctx, cam, dusk=True, t=t)
    # carro a entrar pela esquerda (faixa de cá): cone de luz dos faróis na estrada
    S.car(ctx, cam, -6.7, 7.6, col=(0.20, 0.22, 0.26), facing=+1)
    for zz in (7.95, 9.05):
        a = cam.px(v(-2.4, 0.65, zz))
        b1, b2 = cam.px(v(1.5, 0.0, zz - 1.4)), cam.px(v(1.5, 0.0, zz + 1.4))
        g = cairo.LinearGradient(a[0], a[1], (b1[0] + b2[0]) / 2, (b1[1] + b2[1]) / 2)
        g.add_color_stop_rgba(0, 1, 0.97, 0.85, 0.55)
        g.add_color_stop_rgba(1, 1, 0.97, 0.85, 0.0)
        ctx.move_to(*a)
        ctx.line_to(*b1)
        ctx.line_to(*b2)
        ctx.close_path()
        ctx.set_source(g)
        ctx.fill()
    # O DONO sai a falar ao telemóvel e atravessa sem olhar (de cabeça baixa, virado para o ecrã do telemóvel)
    q = walk(0.35, 9.4, PI - 0.15, 0.25, stride=0.68)
    f, r = r3d.basis(q["yaw"])
    q["head"] = 0.45
    q["handL"] = shoulder(q, "L") + f * 0.30 + v(0, -0.18, 0) + r * 0.10
    J = D.solve(q)
    contact(ctx, cam, v(0.35, 0, 9.4), 0.35, 0.35)
    ph = J["handL"] + f * 0.02 + v(0, 0.06, 0) + r * 0.02
    pu = r3d.norm(v(0, 0.75, 0) + f * 0.65)
    pn = r3d.norm(np.cross(r, pu))
    D.draw(ctx, cam, J, ENT_SUIT, eyes_state="open", look=r3d.norm(v(0, -1, 0) + f * 0.5),
           hands={"L": (r3d.norm(r + pu * 0.3), 0.55)},
           before_hands=lambda c: S.obox(c, cam, ph, (r, pu, pn), (0.040, 0.075, 0.006), (0.08, 0.08, 0.10)))
    sx, sy = cam.px(ph + pu * 0.02 - pn * 0.01)
    S.glow(ctx, sx, sy, 50, (0.6, 0.8, 1.0), 0.5)
    S.light_mul(ctx, W, H, [(160, 1500, 900, (0.35, 0.30, 0.20), 1.0)], (0.80, 0.66, 0.74))
    # faróis: dois clarões à esquerda, a imagem a começar a ficar branca
    for zz in (7.95, 9.05):
        x, y = cam.px(v(-2.4, 0.65, zz))
        S.glow(ctx, x, y, 520, (1.0, 0.96, 0.85), 0.85)
        S.glow(ctx, x, y, 140, (1.0, 1.0, 1.0), 1.0)
    g = cairo.LinearGradient(0, 0, W, 0)
    g.add_color_stop_rgba(0, 1, 0.98, 0.92, 0.30)
    g.add_color_stop_rgba(0.6, 1, 0.98, 0.92, 0.0)
    ctx.set_source(g)
    ctx.paint()
    S.vignette(ctx, W, H, 0.30)
    return surf


def plan12(t):
    surf, ctx = new_surface()
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    ctx.new_path()
    S.ecg_path(ctx, 300, 960, 480, 70, phase=0.1, beats=1)
    ctx.set_source_rgba(0.25, 1.0, 0.45, 0.85)
    ctx.set_line_width(4)
    ctx.stroke()
    S.glow(ctx, 540, 960, 200, (0.1, 0.5, 0.2), 0.25)
    return surf


# ================================================================ PLANOS 7–9 · sala de reuniões
def boardroom(ctx, cam):
    S.room(ctx, cam, -2.4, 2.4, -2.0, 9.0, 3.0, (0.90, 0.88, 0.85), (0.30, 0.32, 0.36), ceil=(0.95, 0.95, 0.94),
           back=(0.30, 0.34, 0.42))
    S.tiles(ctx, cam, -2.4, 2.4, -2.0, 9.0, step=0.6, a=0.08, col=(1, 1, 1))
    for z in np.arange(-1.0, 9.0, 2.0):
        S.poly(ctx, cam, [v(-0.5, 2.995, z), v(0.5, 2.995, z), v(0.5, 2.995, z + 0.5), v(-0.5, 2.995, z + 0.5)],
               (1, 1, 0.97), LINE, 1.0)

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.45, 0.66, 0.92)), (1, (0.85, 0.92, 0.98))])
        S.city(c, cam, 20, -10, 200, seed=41, col=(0.62, 0.68, 0.78), hmin=-40, hmax=10, base=-70, depth=40) \
            if False else None
        # cidade vista de cima (estamos no último andar): prédios ao longo de x para a direita
        rng = np.random.default_rng(41)
        for k in range(60):
            x = 7 + rng.uniform(0, 90)
            z = -40 + rng.uniform(0, 120)
            w_ = rng.uniform(5, 12)
            h_ = rng.uniform(-50, -5)
            blds.append((x, z, w_, h_))
        blds.sort(key=lambda b: -math.hypot(b[0] - cam.pos[0], b[1] - cam.pos[2]))
        for x, z, w_, h_ in blds:
            S.box(c, cam, x, x + w_, -70, h_, z, z + w_, S.mix((0.62, 0.68, 0.78), (1, 1, 1), rng.uniform(-0.1, 0.2)),
                  lw=1.0, amb=0.75)
    blds = []
    S.window(ctx, cam, ("x", 2.4), -1.9, 8.9, 0.05, 2.95, view, frame=(0.22, 0.22, 0.24), mullions=(5, 0), t=0.05,
             sill=False)
    # logótipo + nome na parede do fundo (painel escuro)
    logo(ctx, cam, v(-1.3, 1.75, 8.98), v(1, 0, 0), v(0, -1, 0), 0.42)
    S.text3(ctx, cam, "MERIDIAN", v(0.55, 1.86, 8.98), v(1, 0, 0), v(0, -1, 0), 0.30, (1, 1, 1), spacing=0.06)
    S.text3(ctx, cam, "HOSPITAL", v(0.55, 1.52, 8.98), v(1, 0, 0), v(0, -1, 0), 0.16, (0.75, 0.80, 0.88), spacing=0.25)
    # planta no canto
    pot = v(-2.0, 0, 8.5)
    S.box(ctx, cam, -2.2, -1.8, 0, 0.45, 8.3, 8.7, (0.25, 0.25, 0.27))
    for a in np.linspace(0, 2 * PI, 9):
        S.tube(ctx, cam, [pot + v(0, 0.45, 0), pot + v(0.3 * math.cos(a), 1.3, 0.3 * math.sin(a))], (0.30, 0.6, 0.35),
               0.06)


TBL = (-0.62, 0.62, 1.2, 7.6)      # x0, x1, z0, z1


def table_long(ctx, cam):
    x0, x1, z0, z1 = TBL
    for (a, b) in ((x0 + 0.2, z0 + 0.6), (x1 - 0.3, z0 + 0.6), (x0 + 0.2, z1 - 0.7), (x1 - 0.3, z1 - 0.7)):
        S.box(ctx, cam, a, a + 0.10, 0, 0.71, b, b + 0.10, (0.20, 0.20, 0.22), lw=1.4)
    S.box(ctx, cam, x0, x1, 0.71, 0.77, z0, z1, (0.40, 0.26, 0.18), top=(0.52, 0.34, 0.22), lw=1.6)


def side_chairs(ctx, cam, skip=()):
    for z in (2.2, 3.4, 4.6, 5.8, 7.0):
        for x, yaw in ((-1.05, PI / 2), (1.05, -PI / 2)):
            if (x, z) in skip:
                continue
            S.office_chair(ctx, cam, x, z, yaw, col=(0.14, 0.14, 0.16), back_h=0.62)


def p7(t):
    surf, ctx = new_surface()
    cam = S.look(v(0.42, 1.86, -1.25), v(-0.05, 0.98, 6.5), fov=54)
    boardroom(ctx, cam)
    # cadeira da cabeceira de costas voltadas para ele (alguém sentado: vê-se só o encosto alto)
    S.office_chair(ctx, cam, 0.0, 8.25, 0.0, col=(0.10, 0.10, 0.12), back_h=1.0)
    side_chairs(ctx, cam)
    table_long(ctx, cam)
    # ELE sentado na ponta, nervoso, pasta em cima da mesa, mãos juntas
    S.box(ctx, cam, 0.10, 0.50, 0.77, 0.86, 1.55, 1.85, (0.30, 0.20, 0.12), lw=1.4)
    q = sit(0.0, 0.65, 0.0, seat=0.48, lean=0.20, head=0.25, knee=0.46)
    q["head_yaw"] = -0.15
    f, r = r3d.basis(q["yaw"])
    q["handR"] = v(0.07, 0.64, 1.02)
    q["handL"] = v(-0.07, 0.64, 1.02)
    J = D.solve(q)
    S.office_chair(ctx, cam, 0.0, 0.55, 0.0, col=(0.14, 0.14, 0.16), back_h=0.62)
    D.draw(ctx, cam, J, DOC_SUIT, eyes_state="open", hands={"R": (v(-1, 0, 0.3), 0.7), "L": (v(1, 0, 0.3), 0.7)})
    S.light_mul(ctx, W, H, [(900, 900, 1100, (0.15, 0.14, 0.10), 1.0)], (0.90, 0.90, 0.92))
    S.vignette(ctx, W, H, 0.35)
    return surf


def p8(t):
    surf, ctx = new_surface()
    cam = S.look(v(0.50, 1.72, -1.30), v(-0.02, 1.05, 8.0), fov=34)
    boardroom(ctx, cam)
    # O DONO na cadeira virada: de gravata vermelha, inclinado para a frente, acabou de empurrar o contrato
    S.office_chair(ctx, cam, 0.0, 8.25, PI, col=(0.10, 0.10, 0.12), back_h=1.0)
    q = sit(0.0, 8.15, PI, seat=0.48, lean=0.30, head=0.0, knee=0.46)
    f, r = r3d.basis(q["yaw"])
    q["handR"] = v(-0.18, 0.80, 7.10)
    q["handL"] = v(0.25, 0.79, 7.35)
    J = D.solve(q)
    D.draw(ctx, cam, J, ENT_SUIT, eyes_state="open", only="legs")
    side_chairs(ctx, cam, skip=((-1.05, 2.2), (1.05, 2.2)))
    table_long(ctx, cam)
    D.draw(ctx, cam, J, ENT_SUIT, eyes_state="open", only="upper", hands={"R": (v(0, -0.2, -1), 0.1),
                                                                          "L": (v(0, -0.3, -1), 0.4)})
    # contrato a deslizar pela mesa (rasto de movimento)
    c = v(0.0, 0.775, 3.6)
    S.poly(ctx, cam, [c + v(-0.15, 0, -0.20), c + v(0.15, 0, -0.20), c + v(0.15, 0, 0.20), c + v(-0.15, 0, 0.20)],
           (0.99, 0.99, 0.97), LINE, 1.4)
    for k in range(4):
        S.seg(ctx, cam, c + v(-0.10, 0.002, -0.12 + k * 0.07), c + v(0.10, 0.002, -0.12 + k * 0.07), (0.6, 0.6, 0.62), 1.4)
    for dx in (-0.12, 0.0, 0.12):
        S.seg(ctx, cam, c + v(dx, 0.01, 0.30), c + v(dx, 0.01, 0.95), (1, 1, 1), 3, alpha=0.8)
    # ELE de costas em primeiro plano (ombro e cabeça), na cadeira da ponta
    q2 = sit(0.0, 0.65, 0.0, seat=0.48, lean=0.05, head=-0.05, knee=0.46)
    q2["handR"] = v(0.10, 0.62, 1.05)
    q2["handL"] = v(-0.10, 0.62, 1.05)
    J2 = D.solve(q2)
    D.draw(ctx, cam, J2, DOC_SUIT, hands={"R": (v(0, -0.2, 1), 0.5), "L": (v(0, -0.2, 1), 0.5)})
    S.light_mul(ctx, W, H, [(540, 700, 900, (0.18, 0.16, 0.10), 1.0)], (0.88, 0.88, 0.90))
    S.vignette(ctx, W, H, 0.40)
    return surf


def p9(t):
    surf, ctx = new_surface()
    cam = S.look(v(0.0, 1.45, -3.3), v(0.0, 1.10, 4.0), fov=46)
    boardroom(ctx, cam)
    side_chairs(ctx, cam, skip=((-1.05, 2.2), (1.05, 2.2)))
    S.office_chair(ctx, cam, 0.0, 8.25, PI, col=(0.10, 0.10, 0.12), back_h=1.0)
    hs = v(0.0, 1.06, 2.05)       # aperto de mão por cima da mesa
    figs = []
    for x, yaw, outfit in ((-0.92, PI / 2, DOC_SUIT), (0.92, -PI / 2, ENT_SUIT)):
        q = stand(x, 2.05, yaw, lean=0.22, head=0.05)
        f, r = r3d.basis(yaw)
        q["handR"] = hs - f * 0.012
        q["handL"] = shoulder(q, "L") + v(0, -0.55, 0) + f * 0.05
        figs.append((q, outfit, f, r))
    for q, outfit, f, r in figs:
        J = D.solve(q)
        D.draw(ctx, cam, J, outfit, only="legs")
    table_long(ctx, cam)
    # papel assinado em cima da mesa
    c = v(-0.15, 0.775, 1.75)
    S.poly(ctx, cam, [c + v(-0.15, 0, -0.2), c + v(0.15, 0, -0.2), c + v(0.15, 0, 0.2), c + v(-0.15, 0, 0.2)],
           (0.99, 0.99, 0.97), LINE, 1.2)
    S.seg(ctx, cam, c + v(-0.08, 0.002, 0.12), c + v(0.06, 0.002, 0.10), (0.15, 0.25, 0.7), 2)
    for q, outfit, f, r in figs:
        J = D.solve(q)
        D.draw(ctx, cam, J, outfit, eyes_state="open", only="upper", hands={"R": (f, 0.85)})
    # moldura de "congelado" (flash branco a sair)
    ctx.set_source_rgba(1, 1, 1, 0.10)
    ctx.paint()
    S.light_mul(ctx, W, H, [(540, 800, 1000, (0.15, 0.14, 0.10), 1.0)], (0.90, 0.90, 0.92))
    S.vignette(ctx, W, H, 0.35)
    return surf


# ================================================================ PLANO 10 · vestiário
def p10(t):
    surf, ctx = new_surface()
    cam = S.look(v(0.45, 1.40, -2.45), v(-0.2, 1.02, 2.6), fov=50)
    S.room(ctx, cam, -2.6, 2.6, -3.0, 3.2, 2.8, (0.86, 0.90, 0.92), (0.62, 0.66, 0.70), ceil=(0.94, 0.95, 0.96))
    S.tiles(ctx, cam, -2.6, 2.6, -3.0, 3.2, step=0.4, a=0.10)
    S.wall_tiles(ctx, cam, ("z", 3.2), -2.6, 2.6, 0, 2.8, step=0.3, a=0.06)
    S.lockers(ctx, cam, ("z", 3.2), -2.55, 12, open_i=6)
    # cacifo aberto: cabide com a camisa dele lá dentro (fato) e saco
    S.seg(ctx, cam, v(0.0, 1.75, 2.95), v(0.36, 1.75, 2.95), (0.8, 0.8, 0.8), 3)
    S.poly(ctx, cam, [v(0.05, 1.70, 2.94), v(0.33, 1.70, 2.94), v(0.30, 1.05, 2.94), v(0.08, 1.05, 2.94)],
           D.SUIT_B, LINE, 1.2)
    S.lockers(ctx, cam, ("x", -2.6), -2.0, 10, col=(0.42, 0.55, 0.68))
    S.bench(ctx, cam, -1.6, 1.6, 1.25, 1.6)
    S.box(ctx, cam, 0.8, 1.3, 0.45, 0.70, 1.28, 1.55, D.BLUE, lw=1.4)   # saco azul em cima do banco
    # ELE de farda azul a vestir a bata branca: estetoscópio ao pescoço, mãos a puxar a gola
    q = stand(-0.25, 0.75, PI - 0.15, lean=0.02, head=-0.10)
    f, r = r3d.basis(q["yaw"])
    q["handR"] = shoulder(q, "R") + f * 0.13 + v(0, -0.26, 0) - r * 0.02
    q["handL"] = shoulder(q, "L") + f * 0.13 + v(0, -0.26, 0) + r * 0.02
    J = D.solve(q)
    D.draw(ctx, cam, J, DOC_COAT_TIE, eyes_state="open", look=r3d.norm(v(0, -0.5, 0) + J["f"]),
           hands={"R": (v(0, 1, 0), 0.8), "L": (v(0, 1, 0), 0.8)})
    # crachá azul ao peito
    bp = J["chest"] + J["f"] * 0.11 + J["r"] * 0.06 - J["tu"] * 0.06
    S.obox(ctx, cam, bp, (J["r"], J["tu"], J["f"]), (0.035, 0.05, 0.004), D.BLUE)
    S.light_mul(ctx, W, H, [(540, 400, 1100, (0.12, 0.12, 0.12), 1.0)], (0.92, 0.94, 0.95))
    S.vignette(ctx, W, H, 0.30)
    return surf


# ================================================================ PLANO 13 · quarto de hospital
def hosp_room(cam, reveal, doc_first=False):
    """Quarto de hospital. reveal=True: o médico tira a máscara e o dono arregala os olhos (ainda sem aperto);
    reveal=False: o aperto de mão, enquadrado como o do plano 9."""
    surf, ctx = new_surface()
    S.room(ctx, cam, -2.6, 2.6, -2.5, 3.5, 2.8, (0.90, 0.93, 0.90), (0.70, 0.74, 0.74), ceil=(0.96, 0.97, 0.96))
    S.tiles(ctx, cam, -2.6, 2.6, -2.5, 3.5, step=0.6, a=0.10)

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.98, 0.86, 0.62)), (0.6, (1.0, 0.93, 0.78)), (1, (0.92, 0.94, 0.95))])
        S.city(c, cam, 40, -40, 60, seed=51, col=(0.80, 0.76, 0.74), hmin=4, hmax=20, base=-15)
        sx, sy = cam.px(v(14, 10, 60))
        S.glow(c, sx, sy, 260, (1.0, 0.85, 0.5), 0.9)
    S.window(ctx, cam, ("z", 3.5), 0.75, 2.35, 0.95, 2.35, view, mullions=(1, 0))
    S.poly(ctx, cam, S.wall_rect(("z", 3.5), 0.45, 0.72, 0.8, 2.5, 0.03), (0.62, 0.80, 0.82), LINE, 1.2)
    S.box(ctx, cam, -1.0, 0.7, 1.35, 1.55, 3.4, 3.5, (0.86, 0.88, 0.90), lw=1.2)
    S.seg(ctx, cam, v(0.85, 1.45, 3.45), v(0.85, 1.45, 3.15), LINE, 5)
    S.monitor(ctx, cam, v(0.85, 1.60, 3.10), 0.75, phase=0.3)
    bag_bottom = S.iv_stand(ctx, cam, 0.90, 2.35)
    top = 0.72
    HS = v(-0.56, 1.18, 2.15)
    # O MÉDICO: bata branca por cima da camisa e da gravata AZUL da entrevista
    q2 = stand(-1.00, 2.75, PI / 2 + 0.35, lean=0.08, head=0.12)
    f2, r2 = r3d.basis(q2["yaw"])
    q2["handL"] = shoulder(q2, "L") + v(0, -0.55, 0) + f2 * 0.05
    J2 = D.solve(q2)
    if reveal:
        # a mão direita acabou de puxar a máscara para o queixo
        q2["handR"] = J2["head"] + J2["hf"] * 0.08 + v(0, -0.24, 0) + r2 * 0.13
    else:
        q2["handR"] = HS - v(0.012, 0, 0)
    J2 = D.solve(q2)
    if doc_first:
        D.draw(ctx, cam, J2, dict(DOC_COAT_TIE, mask="neck"), eyes_state="open",
               look=r3d.norm(v(0.0, 1.30, 2.85) - J2["head"]), hands={"R": (v(0, 1, 0), 0.6)})
    S.hosp_bed(ctx, cam, -0.48, 0.48, 1.0, 3.35, parts=("frame",))
    top, (hz, ytop, ztop) = S.hosp_bed(ctx, cam, -0.48, 0.48, 1.0, 3.35, raise_head=0.95, parts=("mattress",))
    S.box(ctx, cam, -0.30, 0.30, ytop - 0.12, ytop + 0.02, ztop - 0.25, ztop + 0.05, (0.99, 0.99, 0.99), lw=1.2)
    # O DONO meio sentado (encostado ao encosto levantado), bata, ligadura, soro no braço esquerdo
    q = dict(pel=v(0.0, top + 0.10, 2.55), yaw=PI - (0.0 if reveal else 0.35), lean=-0.62 + (0.0 if reveal else 0.2),
             roll=0.0, head=0.30 if reveal else 0.40)
    q["head_yaw"] = -0.30 if reveal else -0.20
    for side, sg in (("R", 1), ("L", -1)):
        q["foot" + side] = v(0.11 * sg * -1, top + 0.06, 1.35)
        q["knee_t" + side] = v(0.11 * sg * -1, top + 0.35, 1.9)
    q["handR"] = v(-0.22, top + 0.34, 2.20) if reveal else HS + v(0.012, 0, 0)
    q["handL"] = v(0.10, top + 0.30, 2.10)
    J = D.solve(q)
    look_ent = r3d.norm(r3d.norm(v(-1.0, 1.55, 2.75) - J["head"]) + r3d.norm(cam.pos - J["head"]) * 0.8)
    D.draw(ctx, cam, J, ENT_GOWN, eyes_state="wide" if reveal else "open", look=look_ent)
    S.box(ctx, cam, -0.47, 0.47, top - 0.02, top + 0.26, 1.02, 2.62, (0.62, 0.78, 0.90), lw=1.6)
    tip = J["elbL"] * 0.3 + J["handL"] * 0.7
    ctx.move_to(*cam.px(bag_bottom))
    ctx.curve_to(*cam.px(bag_bottom + v(-0.1, -0.6, 0)), *cam.px(tip + v(0.3, 0.1, 0)), *cam.px(tip))
    ctx.set_source_rgba(0.85, 0.92, 0.98, 0.9)
    ctx.set_line_width(2.5)
    ctx.stroke()
    look_doc = r3d.norm(J2["head"] - J["head"])
    D.draw(ctx, cam, J, ENT_GOWN, only="arms",
           hands={"R": ((v(0, -0.3, -1), 0.3) if reveal else (v(-1, 0.1, 0), 0.85)), "L": (v(0, -0.3, -1), 0.2)})

    if not doc_first:
        D.draw(ctx, cam, J2, dict(DOC_COAT_TIE, mask="neck"), eyes_state="open",
               look=r3d.norm(J["head"] - J2["head"]), hands={"R": ((v(0, 1, 0), 0.6) if reveal else (f2, 0.85))})
    if reveal:
        # sinal de surpresa por cima da cabeça do dono (3 traços)
        hc = J["head"] + v(0, r3d.HEAD_R * 1.3, 0)
        x, y = cam.px(hc)
        sc = cam.scale(hc) * 0.1
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ang in (-0.5, 0.0, 0.5):
            ctx.move_to(x + math.sin(ang) * sc * 0.6, y - math.cos(ang) * sc * 0.6)
            ctx.line_to(x + math.sin(ang) * sc * 1.3, y - math.cos(ang) * sc * 1.3)
        ctx.set_source_rgb(*LINE)
        ctx.set_line_width(max(2.5, sc * 0.12))
        ctx.stroke()
    sx, sy = cam.px(v(1.6, 1.6, 3.4))
    S.light_mul(ctx, W, H, [(sx, sy, 1200, (0.20, 0.16, 0.06), 1.0)], (0.88, 0.89, 0.90))
    S.glow(ctx, sx, sy, 500, (1.0, 0.85, 0.55), 0.20)
    S.vignette(ctx, W, H, 0.30)
    return surf


def p13(t):
    return hosp_room(S.look(v(-0.15, 1.55, -1.9), v(-0.40, 1.20, 2.6), fov=46), reveal=True)


def p13b(t):
    # o mesmo aperto do plano 9: dois de perfil, mãos ao centro do quadro, à mesma altura
    return hosp_room(S.look(v(-0.45, 1.32, -0.85), v(-0.48, 1.20, 2.4), fov=44), reveal=False)


# ================================================================ registo dos planos
PLANS = [
    (1, 1.2, "0–2,5 s · quartos: as cartas", plan1),
    (2, 4.2, "2,5–6 s · anfiteatro / quarto à noite", plan2),
    (3, 7.6, "6–10 s · lab. de anatomia / garagem à chuva", plan3),
    ("3b", 9.3, "6–10 s · adormece nos livros / volta a tentar", plan3b),
    (4, 11.0, "10–14 s · estágio no corredor / assina papéis (grua)", plan4),
    ("4b", 13.0, "10–14 s · formatura / o prédio da grua cresce", plan4b),
    (5, 15.5, "14–17 s · de fato a caminhar / de costas à janela", plan5),
    (6, 18.0, "17–19 s · EXTERIOR DO HOSPITAL: ele entra", plan6),
    (7, 20.0, "19–21 s · sala de reuniões: cadeira de costas", p7),
    (8, 22.0, "20,97 s DROP · a cadeira roda: é ele", p8),
    (9, 24.45, "24,2–24,7 s · aperto de mão congelado", p9),
    (10, 26.5, "24,7–28 s · vestiário: veste a bata", p10),
    (11, 32.8, "28–33,9 s · passadeira, telemóvel, faróis", plan11),
    (12, 34.4, "33,9–35 s · negro + bip do monitor", plan12),
    (13, 36.6, "35–37,4 s · hospital: tira a máscara, é ele", p13),
    ("13b", 38.6, "37,4–39,4 s · o mesmo aperto de mão do plano 9", p13b),
]


def sheet(frames):
    n = len(frames)
    cols = 5
    rows = math.ceil(n / cols)
    tw, th = 360, 640
    pad, head = 16, 46
    sw, sh = cols * (tw + pad) + pad, rows * (th + head + pad) + pad
    surf, ctx = new_surface(sw, sh)
    ctx.set_source_rgb(0.08, 0.08, 0.09)
    ctx.paint()
    for i, (num, t, label, s) in enumerate(frames):
        cx, cy = pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + head + pad)
        ctx.save()
        ctx.translate(cx, cy + head)
        ctx.scale(tw / W, th / H)
        ctx.set_source_surface(s, 0, 0)
        ctx.paint()
        ctx.restore()
        ctx.select_font_face("Inter Display Black")
        ctx.set_font_size(22)
        ctx.set_source_rgb(1, 0.85, 0.3)
        ctx.move_to(cx, cy + 22)
        ctx.show_text(f"{num}")
        ctx.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(15)
        ctx.set_source_rgb(0.9, 0.9, 0.9)
        words, lines, cur = label.split(" "), [], ""
        for wd in words:
            if len(cur) + len(wd) + 1 > 42 and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        for li, txt in enumerate(lines[:2]):
            ctx.move_to(cx + 44, cy + 21 + 19 * li)
            ctx.show_text(txt)
    return surf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sb", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    only = {x.strip() for x in a.only.split(",") if x.strip()}
    os.makedirs(os.path.join(OUT, "025_sb"), exist_ok=True)
    frames = []
    for num, t, label, fn in PLANS:
        key = str(num)
        if only and key not in only:
            continue
        s = fn(t)
        s.write_to_png(os.path.join(OUT, "025_sb", f"{key.zfill(2) if key.isdigit() else key}.png"))
        frames.append((num, t, label, s))
        print("plano", num, "ok")
    if not only:
        sheet(frames).write_to_png(os.path.join(OUT, "025_storyboard.png"))


if __name__ == "__main__":
    main()
