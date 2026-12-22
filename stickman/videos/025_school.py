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


def split(top_fn, bot_fn, t, line=1.0):
    """Ecrã dividido: cada metade é uma cena 1080×960 com a sua câmara; linha fina no meio.
    line (0..1) = a linha encolhe do centro para fora a apagar-se (fim do ato 1)."""
    surf, ctx = new_surface()
    for i, fn in enumerate((top_fn, bot_fn)):
        s, c = new_surface(W, HALF)
        fn(c, t)
        ctx.set_source_surface(s, 0, i * HALF)
        ctx.paint()
    if line > 0.0:
        lw = W * line
        x0 = (W - lw) / 2
        ctx.rectangle(x0, HALF - 4, lw, 8)
        ctx.set_source_rgba(0.04, 0.04, 0.05, line)
        ctx.fill()
        ctx.rectangle(x0, HALF - 1.5, lw, 3)
        ctx.set_source_rgba(0.97, 0.97, 0.95, line)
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


# ================================================================ PLANO 2 · anfiteatro / quarto à noite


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
            # gotas fixas que caem de forma contínua (y desce com o tempo, volta ao topo) e anéis na rua
            rng = np.random.default_rng(3)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            for i in range(320):
                x0, y0, z0 = rng.uniform(-9, -3.1), rng.uniform(0, 5), rng.uniform(-3, 6)
                y = (y0 - 9.0 * t) % 5.0
                p = v(x0 + 0.05 * (y0 - y) / 5.0, y, z0)
                a, b = cam.px(p), cam.px(p + v(0.05, -0.35, 0))
                c.move_to(*a)
                c.line_to(*b)
            c.set_source_rgba(0.80, 0.86, 0.98, 0.55)
            c.set_line_width(1.8)
            c.stroke()
            for i in range(40):
                p = v(rng.uniform(-8, -3.1), 0.01, rng.uniform(-2, 6))
                ph = (t * 1.7 + rng.random()) % 1.0
                x, y = cam.px(p)
                c.save()
                c.translate(x, y)
                c.scale(1, 0.3)
                c.arc(0, 0, 4 + 18 * ph, 0, 2 * PI)
                c.restore()
                c.set_source_rgba(0.8, 0.85, 0.95, 0.40 * (1 - ph))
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


def office_small(ctx, cam, crane_k=0.4, late=False, crane_yaw=PI):
    S.room(ctx, cam, -2.2, 2.2, -2.5, 2.4, 2.7, (0.90, 0.88, 0.84), (0.42, 0.40, 0.42), ceil=(0.95, 0.94, 0.92))
    S.tiles(ctx, cam, -2.2, 2.2, -2.5, 2.4, step=0.5, a=0.10)

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.50, 0.70, 0.92)), (1, (0.86, 0.92, 0.97))])
        S.poly(c, cam, [v(-90, -12, 10), v(90, -12, 10), v(90, -12, 300), v(-90, -12, 300)], (0.58, 0.60, 0.55), None, 0)
        S.city(c, cam, 110, -120, 120, seed=12, col=(0.68, 0.74, 0.82), hmin=0, hmax=22, base=-12)
        S.city(c, cam, 30, -60, -16, seed=13, col=(0.74, 0.72, 0.70), hmin=-6, hmax=6, base=-12, depth=6)
        S.frame_building(c, cam, -12, 10, 62, 74, floors=6 if not late else 8, done=crane_k, fh=3.4, base=-12)
        S.crane(c, cam, 1.0, 80.0, h=36.0, jib=24.0, yaw=crane_yaw, base=-12)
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


# ================================================================ PLANO 5 · rua de fato / janela grande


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


def hospital_ext(ctx, cam, dusk=False, t=0.0, door=0.0, siren=None):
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
    # duas folhas de vidro que deslizam para os lados (door = 0 fechada .. 1 aberta)
    dc = -0.85
    for sg in (-1, 1):
        a0 = dc + sg * 0.75 * door
        xa, xb = sorted((a0, a0 + sg * 0.75))
        S.poly(ctx, cam, [v(xa, 0, 17.56), v(xb, 0, 17.56), v(xb, 2.4, 17.56), v(xa, 2.4, 17.56)],
               (0.62, 0.78, 0.88) if not dusk else (0.98, 0.88, 0.70), LINE, 1.4, a=0.85)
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
        sr = (0.6, 0.6) if siren is None else siren
        for (xx, col), a in zip(((4.9, (1.0, 0.2, 0.2)), (6.1, (0.3, 0.5, 1.0))), sr):
            x, y = cam.px(v(xx, 2.7, 17.4))
            S.glow(ctx, x, y, 60 + 40 * a, col, a)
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


TBL = (-0.50, 0.50, 1.2, 7.6)      # x0, x1, z0, z1 (1,0 m: o aperto de mão por cima da mesa tem de chegar)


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


# ================================================================ PLANO 10 · vestiário


# ================================================================ PLANO 13 · quarto de hospital


# ================================================================ registo dos planos


# ################################################################################################
# ================================================================ VÍDEO (fase 2): animação
# ################################################################################################
FPS = 30
DUR = 39.36                     # a Stakillaz acaba aos 39,36 s: corte seco no fim da faixa
NF = int(round(DUR * FPS))
VER = "025_school_v2"
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
BPM = 129.2
PER = 60 / BPM
DROP = 20.97
B0 = DROP - round(DROP / PER) * PER


def B(k):
    return B0 + k * PER


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def ramp(t, a, b):
    return ease((t - a) / (b - a))


def lerpv(a, b, k):
    return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * k


POSE_KEYS = ("pel", "yaw", "lean", "roll", "head", "head_yaw", "footL", "footR", "handL", "handR", "knee_tL", "knee_tR")


def norm_pose(p):
    """Pose com TODAS as chaves (joelhos explícitos iguais ao pólo por omissão): misturas sem saltos."""
    q = {k: p[k] for k in p if k in POSE_KEYS}
    for k in ("lean", "roll", "head", "head_yaw"):
        q.setdefault(k, 0.0)
    f, r = r3d.basis(q["yaw"])
    pel = np.asarray(q["pel"], float)
    for side, sg in (("L", -1), ("R", 1)):
        if q.get("knee_t" + side) is None:
            hip = pel + r * (r3d.HIP_W * sg)
            foot = np.asarray(q["foot" + side], float)
            q["knee_t" + side] = (hip + foot) / 2 + (f + r * (0.12 * sg) + v(0, 0.1, 0)) * 0.3
    for k in POSE_KEYS:
        if k not in ("yaw", "lean", "roll", "head", "head_yaw"):
            q[k] = np.asarray(q[k], float)
    return q


def pmix(a, b, k):
    a, b = norm_pose(a), norm_pose(b)
    return {kk: a[kk] + (b[kk] - a[kk]) * k for kk in POSE_KEYS}


class PoseTrack:
    """Poses-chave interpoladas por pchip (todas as articulações contínuas, sem paragens nas chaves)."""

    def __init__(self, keys):
        from scipy.interpolate import PchipInterpolator
        keys = sorted(keys, key=lambda kk: kk[0])
        ps = [norm_pose(p) for _, p in keys]
        self.ts = np.array([kk[0] for kk in keys], float)
        self.fields = [(k, np.size(ps[0][k])) for k in POSE_KEYS]
        M = np.array([np.concatenate([np.atleast_1d(np.asarray(p[k], float)) for k, _ in self.fields]) for p in ps])
        self.P = PchipInterpolator(self.ts, M, axis=0) if len(keys) > 1 else None
        self.c = ps[0]

    def __call__(self, t):
        if self.P is None:
            return dict(self.c)
        x = self.P(min(max(t, self.ts[0]), self.ts[-1]))
        out, i = {}, 0
        for k, n in self.fields:
            out[k] = float(x[i]) if n == 1 else x[i:i + n].copy()
            i += n
        return out


class Curve:
    """Valor (escalar ou vetor) por chaves (t, valor), pchip."""

    def __init__(self, keys):
        from scipy.interpolate import PchipInterpolator
        keys = sorted(keys, key=lambda kk: kk[0])
        self.ts = np.array([kk[0] for kk in keys], float)
        self.vals = np.array([np.atleast_1d(np.asarray(kk[1], float)) for kk in keys])
        self.P = PchipInterpolator(self.ts, self.vals, axis=0) if len(keys) > 1 else None
        self.scalar = np.ndim(keys[0][1]) == 0

    def __call__(self, t):
        x = self.vals[0] if self.P is None else self.P(min(max(t, self.ts[0]), self.ts[-1]))
        return float(x[0]) if self.scalar else np.array(x, float)


class CamTrack:
    """Câmara por chaves (t, posição, alvo, campo)."""

    def __init__(self, keys, Hs=H):
        self.p = Curve([(k[0], k[1]) for k in keys])
        self.g = Curve([(k[0], k[2]) for k in keys])
        self.f = Curve([(k[0], k[3]) for k in keys])
        self.Hs = Hs

    def __call__(self, t, shake=None):
        p, g = self.p(t), self.g(t)
        if shake is not None:
            p = p + shake
        return S.look(p, g, fov=self.f(t), Hs=self.Hs)


class Walk(td.Track):
    """Marcha por um trajeto (chaves de posição e rumo); pára numa pose de pé igual à `stand` do vídeo.
    Bacia a 0,905 m e passada <= 0,66 m: a perna nunca precisa de mais do que mede (os pés não flutuam)."""

    def __init__(self, pos_keys, yaw_keys, stride=0.62, t_start=None, t_stop=None):
        super().__init__(pos_keys, yaw_keys, stride=stride, t0=-1.0, t1=DUR + 1.0)
        # arrancar/parar com os dois pés assentes (s = n + 0,5): passada ajustada ao comprimento do trajeto
        if t_start is not None or t_stop is not None:
            a = self.S(t_start) if t_start is not None else None
            b = self.S(t_stop) if t_stop is not None else None
            if a is not None and b is not None:
                n = max(1, round(b - a))
                self.s = (self.s - a) * (n / (b - a)) + 0.5
            elif a is not None:
                self.s = self.s - a + 0.5
            else:
                self.s = self.s - b + (round(b - 0.5) + 0.5)

    def feet(self, t, lift=0.12):
        s = self.S(t)

        def pos_of_s(m):
            return self.pos(self.t_of_s(m))

        def yaw_of_s(m):
            return self.yaw(self.t_of_s(m))
        fR, _ = td._foot_plant(pos_of_s, yaw_of_s, s, 0, lift)
        fL, _ = td._foot_plant(pos_of_s, yaw_of_s, s, 1, lift)
        return fL, fR

    def pose(self, t, hip=0.905, amp=0.20, lift=0.12, stop_v=0.30, head=0.06, lean=0.04):
        s = self.S(t)
        yaw = self.yaw(t)
        x, z = self.pos(t)
        k = ease(self.speed(t) / stop_v)
        fL, fR = self.feet(t, lift)
        st = stand(x, z, yaw, hip=0.905, lean=0.02, head=head)
        st["footL"], st["footR"] = fL, fR                      # parado: pés onde os passos os deixaram
        st = norm_pose(st)
        if k <= 0.001:
            return st
        pose = dict(yaw=yaw, lean=lean, roll=0.0, head=head, head_yaw=0.0, footL=fL, footR=fR)
        pel = v(x, hip + 0.022 * math.cos(2 * math.pi * s), z)
        pose["pel"] = pel
        td._arms(pose, pel, yaw, s, amp)
        return pmix(st, pose, k)


# ---------------------------------------------------------------- bonecos (com registo para verificar o movimento)
CHECK = None
CUR_T = [0.0]


def blink(name, t):
    off = (sum(map(ord, name)) * 0.37) % 3.1
    return ((t + off) % 3.4) < 0.09


def fig(ctx, cam, name, pose, outfit, eyes="open", look=None, only=None, before=None):
    pose = norm_pose(pose)
    J = D.solve(pose)
    e = eyes
    if e == "open" and blink(name, CUR_T[0]):
        e = "closed"
    D.draw(ctx, cam, J, outfit, eyes_state=e, look=look, only=only, before_hands=before)
    if CHECK is not None and only in (None, "legs"):
        err = max(float(np.linalg.norm(J["ankL"] - pose["footL"])), float(np.linalg.norm(J["ankR"] - pose["footR"])))
        CHECK.setdefault(name, []).append((CUR_T[0], {k: J[k].copy() for k in
                                           ("pel", "head", "handL", "handR", "ankL", "ankR", "kneeL", "kneeR",
                                            "elbL", "elbR")}, err))
    return J


def hang(pose, side, fwd=0.03, out=0.05, down=0.58):
    """Braço caído ao lado do corpo (mão relativa ao ombro da própria pose)."""
    f, r = r3d.basis(pose["yaw"])
    sg = 1 if side == "R" else -1
    return shoulder(pose, side) + v(0, -down, 0) + f * fwd + r * (out * sg)


def swing(q, side, a, b, k, ctrl=0.55):
    """Mão de a para b por um arco à frente do ombro (Bézier relativa ao ombro da pose q): o braço sobe pela frente
    como um braço real e a mão nunca passa rente ao ombro (aí o cotovelo dava um salto)."""
    f, r = r3d.basis(q["yaw"])
    sh = shoulder(q, side)
    A, Bv = np.asarray(a, float) - sh, np.asarray(b, float) - sh
    C = f * ctrl + (A + Bv) * 0.15
    k = clamp(k)
    return sh + A * (1 - k) ** 2 + C * 2 * k * (1 - k) + Bv * k * k


def with_(pose, **kw):
    q = dict(pose)
    q.update(kw)
    return q


def shadow_at(ctx, cam, x, z, r=0.30, a=0.32):
    r3d.shadow(ctx, cam, v(x, 0.0, z), r, a)


# ================================================================ S1 · 0–2,5 s · quartos: as cartas
S1_T = (0.0, 2.5)
S1_CAM = CamTrack([(0.0, v(0.70, 1.30, -2.05), v(-0.10, 1.15, 1.6), 54.0),
                   (2.5, v(0.50, 1.33, -1.70), v(-0.10, 1.18, 1.6), 54.0)], Hs=HALF)
_ex1, _ey1 = cam_axes(S.look(v(0.70, 1.30, -2.05), v(-0.10, 1.15, 1.6), fov=54, Hs=HALF))


def _s1_doc_track():
    x, z, yaw = -0.15, 0.95, PI + 0.12
    f, r = r3d.basis(yaw)
    base = stand(x, z, yaw, lean=0.06, head=0.35)
    feet = (base["footL"], base["footR"])

    def P(dy=0.0, lean=0.06, head=0.35, fwd=0.0, hands=None, feet_y=None, tuck=0.0):
        q = dict(base)
        q["pel"] = base["pel"] + v(0, dy, 0) + f * fwd
        q["lean"], q["head"] = lean, head
        if feet_y is not None:
            q["footL"] = q["pel"] + v(0, -0.60, 0) - r * 0.12 - f * tuck
            q["footR"] = q["pel"] + v(0, -0.60, 0) + r * 0.12 - f * tuck
        else:
            q["footL"], q["footR"] = feet
        hR, hL = hands(q)
        q["handR"], q["handL"] = hR, hL
        return q

    def read(q):
        lc = (shoulder(q, "R") + shoulder(q, "L")) / 2 + f * 0.34 + v(0, -0.36, 0)
        return lc - _ex1 * 0.19 - _ey1 * 0.06, lc + _ex1 * 0.19 - _ey1 * 0.06

    def low(q):
        return (shoulder(q, "R") + v(0, -0.47, 0) + f * 0.06 + r * 0.10,
                shoulder(q, "L") + v(0, -0.47, 0) + f * 0.06 - r * 0.10)

    def fwdup(q):
        return (shoulder(q, "R") + f * 0.36 + v(0, 0.12, 0) + r * 0.05,
                shoulder(q, "L") + f * 0.36 + v(0, 0.12, 0) - r * 0.05)

    def up(q, l_dy=0.47):
        return (shoulder(q, "R") + v(0, 0.50, 0) + r * 0.16 + f * 0.12,
                shoulder(q, "L") + v(0, l_dy, 0) - r * 0.20 + f * 0.06)

    def pump(q):
        return (shoulder(q, "R") + v(0, 0.50, 0) + r * 0.16 + f * 0.12,
                shoulder(q, "L") + v(0, 0.06, 0) - r * 0.12 + f * 0.18)
    keys = [(0.00, P(hands=read)), (0.45, P(head=0.45, hands=read)),
            (0.70, P(dy=-0.14, lean=0.22, head=0.05, fwd=0.03, hands=low)),
            (0.90, P(dy=0.06, lean=0.04, head=-0.05, hands=fwdup)),
            (1.08, P(dy=0.28, lean=-0.05, head=-0.22, feet_y=True, tuck=0.20, hands=up)),
            (1.26, P(dy=0.0, lean=0.02, head=-0.15, hands=up)),
            (1.42, P(dy=-0.10, lean=0.15, head=-0.05, hands=up)),
            (1.75, P(dy=0.0, lean=-0.02, head=-0.25, hands=up)),
            (2.00, P(dy=-0.03, lean=0.04, head=-0.15, hands=pump)),
            (2.25, P(dy=0.0, lean=-0.02, head=-0.25, hands=up)),
            (2.50, P(dy=-0.03, lean=0.04, head=-0.15, hands=pump))]
    return PoseTrack(keys)


S1_DOC = _s1_doc_track()
S1_ENT_X, S1_ENT_Z, S1_ENT_YAW = -0.05, 0.95, PI - 0.10


def _s1_ent_track():
    x, z, yaw = S1_ENT_X, S1_ENT_Z, S1_ENT_YAW
    f, r = r3d.basis(yaw)
    base = stand(x, z, yaw, lean=0.10, head=0.45)

    def P(head=0.45, lean=0.10, hands="read", gap=0.19):
        q = dict(base)
        q["head"], q["lean"] = head, lean
        lc = (shoulder(q, "R") + shoulder(q, "L")) / 2 + f * 0.34 + v(0, -0.36, 0)
        if hands == "read":
            q["handR"], q["handL"] = lc - _ex1 * gap - _ey1 * 0.08, lc + _ex1 * gap - _ey1 * 0.08
        else:
            q["handR"], q["handL"] = hang(q, "R"), hang(q, "L")
        return q
    end = stand(x, z, yaw, lean=0.02, head=0.30)
    keys = [(0.00, P()), (0.70, P(head=0.60)), (0.95, P(head=0.55, lean=0.16, gap=0.07)),
            (1.20, P(head=0.55, lean=0.16, gap=0.05)), (1.42, P(head=0.40, lean=0.08, hands="drop")),
            (1.60, end)]
    return PoseTrack(keys)


S1_WALK = Walk([(1.0, S1_ENT_X, S1_ENT_Z), (1.62, S1_ENT_X, S1_ENT_Z), (2.5, 0.68, 1.36), (3.2, 1.22, 1.55)],
               [(1.0, S1_ENT_YAW), (1.62, S1_ENT_YAW), (2.05, 1.12), (3.2, 1.12)], t_start=1.62)


def _s1_ent_full():
    tr = _s1_ent_track()
    w0 = S1_WALK.pose(1.62, head=0.30)
    k4 = tr(1.42)
    mid = pmix(k4, w0, 0.5)
    for side in ("L", "R"):                                  # o pé que muda de sítio levanta-se
        if float(np.linalg.norm(w0["foot" + side] - k4["foot" + side])) > 0.05:
            mid["foot" + side] = mid["foot" + side] + v(0, 0.07, 0)
    keys = [(t_, tr(t_)) for t_ in (0.0, 0.70, 0.95, 1.20, 1.42)] + [(1.52, mid), (1.62, w0)]
    return PoseTrack(keys)


S1_ENT = _s1_ent_full()


def s1_top(ctx, t):
    cam = S1_CAM(t)
    bedroom(ctx, cam, "doc")
    S.laptop(ctx, cam, 1.95, 0.75, 1.6, -PI / 2, scr=(0.80, 0.88, 0.98))
    q = S1_DOC(t)
    h = clamp((q["pel"][1] - 0.925) / 0.30)
    shadow_at(ctx, cam, -0.15, 0.95, 0.30 * (1 - 0.35 * h), 0.32 * (1 - 0.6 * h))
    J = D.solve(norm_pose(q))
    ex, ey = cam_axes(cam, 0.10 * ramp(t, 0.6, 1.0))
    two = 1 - ramp(t, 0.45, 0.72)
    lc_two = (J["handL"] + J["handR"]) / 2 + _ey1 * 0.02
    lc_one = J["handR"] - ey * 0.20 + ex * 0.13
    lc = lc_one + (lc_two - lc_one) * two + r3d.norm(cam.pos - J["handR"]) * 0.03
    fig(ctx, cam, "doc", q, DOC_TEEN, eyes="wide" if 0.9 < t < 2.4 else "open",
        before=lambda c: S.letter(c, cam, lc, ex, ey, "ACCEPTED", (0.10, 0.62, 0.25), w=0.38, h=0.48))
    S.light_mul(ctx, W, HALF, [(560, 260, 700, (0.25, 0.22, 0.15), 1.0)], (0.92, 0.92, 0.95))
    S.vignette(ctx, W, HALF, 0.30)


def crumpled(ctx, cam, c, rad, a=1.0, seed=3):
    """Bola de papel amarrotado (polígono irregular + vincos)."""
    if a <= 0.01:
        return
    x, y = cam.px(c)
    s = rad * cam.scale(c)
    rng = np.random.default_rng(seed)
    pts = [(x + s * (0.85 + 0.25 * rng.random()) * math.cos(u), y + s * (0.85 + 0.25 * rng.random()) * math.sin(u))
           for u in np.linspace(0, 2 * PI, 11)[:-1]]
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    ctx.set_source_rgba(0.97, 0.97, 0.95, a)
    ctx.fill_preserve()
    ctx.set_source_rgba(*LINE, a)
    ctx.set_line_width(max(1.2, s * 0.08))
    ctx.stroke()
    for i in range(4):
        u = rng.uniform(0, 2 * PI)
        ctx.move_to(x + s * 0.1 * math.cos(u), y + s * 0.1 * math.sin(u))
        ctx.line_to(x + s * 0.7 * math.cos(u + 0.5), y + s * 0.7 * math.sin(u + 0.5))
    ctx.set_source_rgba(0.55, 0.55, 0.58, a)
    ctx.set_line_width(max(1.0, s * 0.05))
    ctx.stroke()


def s1_bot(ctx, t):
    cam = S1_CAM(t)
    bedroom(ctx, cam, "ent")
    S.laptop(ctx, cam, 1.95, 0.75, 1.6, -PI / 2, scr=(0.80, 0.88, 0.98))
    q = S1_ENT(t) if t < 1.62 else S1_WALK.pose(t, head=0.30)
    x, z = (S1_ENT_X, S1_ENT_Z) if t < 1.62 else S1_WALK.pos(t)
    shadow_at(ctx, cam, x, z)
    J = D.solve(norm_pose(q))
    ex, ey = cam_axes(cam, -0.05)
    k = ramp(t, 0.92, 1.22)                       # amarrotar
    mid = (J["handL"] + J["handR"]) / 2 + _ey1 * 0.08
    # bola: entre as mãos até 1,30 s, depois cai (g) e salta um pouco no chão à frente dele
    f0, _ = r3d.basis(S1_ENT_YAW)
    ball_r = 0.065
    if t < 1.30:
        bc = mid
    else:
        J13 = D.solve(norm_pose(S1_ENT(1.30)))
        b0 = (J13["handL"] + J13["handR"]) / 2 + _ey1 * 0.08
        tau = t - 1.30
        tl = math.sqrt(2 * (b0[1] - ball_r) / 9.8)
        if tau < tl:
            y = b0[1] - 4.9 * tau * tau
        else:
            u = tau - tl
            y = ball_r + max(0.0, 0.9 * u - 4.9 * u * u)
        bc = v(b0[0], y, b0[2]) + f0 * (0.25 * min(tau, 0.6))
    paper_a = 1 - ramp(t, 1.10, 1.20)
    ball_a = ramp(t, 1.08, 1.16)

    def held(c):
        if paper_a > 0.01:
            sc = 1 - 0.72 * k
            ctx.push_group()
            S.letter(c, cam, mid + r3d.norm(cam.pos - mid) * 0.03, ex, ey, "REJECTED", (0.82, 0.10, 0.12),
                     w=0.38 * sc, h=0.48 * sc * (1 - 0.2 * k))
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(paper_a)
        if t < 1.30:
            crumpled(c, cam, bc + r3d.norm(cam.pos - bc) * 0.04, ball_r, ball_a)
    fig(ctx, cam, "ent", q, ENT_HOOD, before=held)
    if t >= 1.30:
        crumpled(ctx, cam, bc, ball_r, 1.0)
    S.light_mul(ctx, W, HALF, [(560, 260, 700, (0.25, 0.22, 0.15), 1.0)], (0.86, 0.86, 0.90))
    S.vignette(ctx, W, HALF, 0.35)


def shot1(t):
    return split(s1_top, s1_bot, t)


# ================================================================ S2 · 2,5–6 s · anfiteatro / quarto à noite
S2_T = (2.5, 6.0)
S2_TOP_CAM = CamTrack([(2.5, v(2.6, 1.55, 0.3), v(-0.4, 1.75, 6.0), 56.0),
                       (6.0, v(2.25, 1.62, 0.55), v(-0.3, 1.72, 6.0), 54.0)], Hs=HALF)


def bump(t, a, b, c, d):
    return ramp(t, a, b) * (1 - ramp(t, c, d))


def s2_top(ctx, t):
    cam = S2_TOP_CAM(t)
    S.room(ctx, cam, -5.0, 4.6, 0.0, 9.6, 5.2, (0.86, 0.80, 0.72), (0.55, 0.42, 0.32), back=(0.82, 0.76, 0.68))
    for zz in (2.0, 4.6, 7.2):
        S.poly(ctx, cam, S.wall_rect(("x", 4.6), zz, zz + 1.4, 3.0, 4.6, 0.006), (0.80, 0.90, 0.98), LINE, 1.6)
    rng = np.random.default_rng(8)
    rows = [(k, 0.36 * k, 2.0 + 1.0 * k) for k in range(7)]
    for k, y0, z0 in reversed(rows):
        S.box(ctx, cam, -5.0, 4.6, 0, y0 + 0.001, z0 - 0.5, 9.6, (0.55, 0.42, 0.32), top=(0.62, 0.48, 0.36),
              faces=("top", "south"))
        xs = [-3.6, -2.75, -1.9, -1.05, -0.2, 0.65, 1.5, 2.35, 3.2]
        figs = []
        for x in xs:
            me = (k == 1 and abs(x - 0.65) < 1e-6)
            skip = rng.random() < 0.22
            ph1, ph2, lean0, head0, yaw0 = rng.uniform(0, 6.3), rng.uniform(0, 6.3), rng.random(), rng.random(), \
                rng.uniform(-0.3, 0.3)
            if not me and skip:
                continue
            if me:
                head = 0.55 - 0.48 * bump(t, 3.55, 3.85, 4.15, 4.45)
                q = sit(x, z0 + 0.05, PI, seat=0.44, lean=0.44 - 0.12 * bump(t, 3.55, 3.85, 4.15, 4.45), head=head)
            else:
                q = sit(x, z0 + 0.05, PI, seat=0.44, lean=0.12 + 0.1 * lean0 + 0.02 * math.sin(0.8 * t + ph1),
                        head=0.05 + 0.25 * head0 + 0.06 * math.sin(0.9 * t + ph1))
                q["head_yaw"] = yaw0 + 0.10 * math.sin(0.55 * t + ph2)
            for kk in ("pel", "footL", "footR", "knee_tL", "knee_tR"):
                q[kk] = q[kk] + v(0, y0, 0)
            q["handL"] = v(x + 0.14, y0 + 0.80, z0 - 0.42)
            q["handR"] = v(x - 0.14, y0 + 0.80, z0 - 0.42)
            if me:
                w = 1 - bump(t, 3.55, 3.75, 4.25, 4.45)          # pára de escrever quando olha para o quadro
                q["handR"] = v(x - 0.08 + 0.05 * math.sin(0.8 * t) + w * 0.018 * math.sin(11 * t), y0 + 0.81 +
                               w * 0.008 * (1 + math.sin(22 * t)), z0 - 0.50 + w * 0.010 * math.cos(11 * t))
            figs.append((x, q, me))
        for x, q, me in figs:
            if me:
                fig(ctx, cam, "doc", q, DOC_STUDENT)
            else:
                col = S.mix(EXTRA["top"], (0.5, 0.5, 0.55), (x * 7.13 + k * 3.7) % 1.0)
                fig(ctx, cam, f"st{k}_{x}", q, dict(EXTRA, top=col))
        S.box(ctx, cam, -4.6, 4.2, y0 + 0.74, y0 + 0.78, z0 - 0.66, z0 - 0.28, (0.70, 0.52, 0.36), lw=1.4)
        S.box(ctx, cam, -4.6, 4.2, y0, y0 + 0.74, z0 - 0.66, z0 - 0.60, (0.62, 0.45, 0.31), lw=1.4)
        if k == 1:
            x = 0.65
            S.poly(ctx, cam, [v(x - 0.30, y0 + 0.785, z0 - 0.58), v(x + 0.05, y0 + 0.785, z0 - 0.58),
                              v(x + 0.05, y0 + 0.785, z0 - 0.36), v(x - 0.30, y0 + 0.785, z0 - 0.36)],
                   (0.97, 0.97, 0.94), LINE, 1.2)
            nl = 2 + int(clamp((t - 2.5) / 3.5) * 4.0)       # o caderno vai-se enchendo
            for j in range(nl):
                S.seg(ctx, cam, v(x - 0.27, y0 + 0.787, z0 - 0.54 + j * 0.045),
                      v(x, y0 + 0.787, z0 - 0.54 + j * 0.045), (0.3, 0.4, 0.7), 1.2)
    S.light_mul(ctx, W, HALF, [(700, 150, 900, (0.2, 0.18, 0.12), 1.0)], (0.90, 0.90, 0.92))
    S.vignette(ctx, W, HALF, 0.35)


S2_BOT_CAM = CamTrack([(2.5, v(0.05, 1.70, 2.45), v(1.95, 0.95, 1.45), 62.0),
                       (6.0, v(0.30, 1.62, 2.20), v(1.95, 0.95, 1.50), 60.0)], Hs=HALF)
_S2_BASE = sit(1.30, 1.60, PI / 2, seat=0.46, lean=0.30, head=0.15)


def _s2_ent_track():
    def P(head, hyaw, hR, hL, lean=0.30):
        q = with_(_S2_BASE, head=head, head_yaw=hyaw, lean=lean)
        q["handR"], q["handL"] = hR, hL
        return q
    wr, rest = v(1.78, 0.81, 1.22), v(1.70, 0.79, 1.45)
    kR, kL = v(1.80, 0.80, 1.62), v(1.80, 0.80, 1.80)
    return PoseTrack([(2.5, P(0.40, 0.30, wr, rest)), (3.9, P(0.42, 0.30, wr, rest)),
                      (4.35, P(0.12, 0.0, wr, kL, lean=0.26)), (4.75, P(0.10, 0.0, kR, kL, lean=0.26)),
                      (6.0, P(0.12, 0.02, kR, kL, lean=0.28))])


S2_ENT = _s2_ent_track()


def s2_bot(ctx, t):
    cam = S2_BOT_CAM(t)
    q = S2_ENT(t)
    wk = 1 - ramp(t, 3.9, 4.3)            # a escrever
    ty = ramp(t, 4.6, 4.8)                # a escrever no teclado
    q["handR"] = q["handR"] + v(wk * 0.015 * math.sin(10 * t), ty * 0.012 * max(0.0, math.sin(19 * t)),
                                wk * 0.02 * math.cos(10 * t))
    q["handL"] = q["handL"] + v(0, ty * 0.012 * max(0.0, math.sin(17 * t + 1.3)), 0)
    bedroom(ctx, cam, "ent", night=True, under=lambda c: fig(c, cam, "ent", q, ENT_HOOD, only="legs"))
    rng = np.random.default_rng(3)
    cols = [(1.0, 0.88, 0.30), (0.98, 0.55, 0.62), (0.55, 0.85, 0.95), (0.70, 0.92, 0.55)]
    for i in range(16):
        zz = 1.05 + (i % 6) * 0.20 + rng.uniform(-0.03, 0.03)
        yy = 1.05 + (i // 6) * 0.20 + rng.uniform(-0.03, 0.03)
        S.poly(ctx, cam, S.wall_rect(("x", 2.3), zz, zz + 0.14, yy, yy + 0.14, 0.006), cols[i % 4], LINE, 1.0)
        S.seg(ctx, cam, v(2.29, yy + 0.09, zz + 0.02), v(2.29, yy + 0.09, zz + 0.11), (0.3, 0.3, 0.3), 1.2)
        S.seg(ctx, cam, v(2.29, yy + 0.05, zz + 0.02), v(2.29, yy + 0.05, zz + 0.08), (0.3, 0.3, 0.3), 1.2)
    for a, b in (((1.12, 1.12), (1.52, 1.31)), ((1.52, 1.31), (1.90, 1.12)), ((1.32, 1.50), (1.72, 1.52))):
        S.seg(ctx, cam, v(2.288, a[1], a[0]), v(2.288, b[1], b[0]), (0.85, 0.15, 0.15), 1.6)

    def screen(c, ins):
        P = [cam.px(p) for p in ins]
        xs, ys = [p[0] for p in P], [p[1] for p in P]
        cx, cy = sum(xs) / 4, sum(ys) / 4
        rr = (max(ys) - min(ys)) * 0.18
        # barra de progresso do vídeo-tutorial a avançar
        c.rectangle(min(xs) + (max(xs) - min(xs)) * 0.1, max(ys) - rr * 0.6,
                    (max(xs) - min(xs)) * 0.8 * clamp((t - 2.5) / 3.5), rr * 0.18)
        c.set_source_rgb(0.95, 0.25, 0.22)
        c.fill()
        c.move_to(cx - rr * 0.5, cy - rr * 0.8)
        c.line_to(cx + rr * 0.9, cy)
        c.line_to(cx - rr * 0.5, cy + rr * 0.8)
        c.close_path()
        c.fill()
    S.laptop(ctx, cam, 1.95, 0.75, 1.70, -PI / 2, scr=(0.70, 0.86, 1.0), content=screen)
    nb = [v(1.62, 0.76, 1.05), v(1.98, 0.76, 1.05), v(1.98, 0.76, 1.35), v(1.62, 0.76, 1.35)]
    S.poly(ctx, cam, nb, (0.98, 0.97, 0.92), LINE, 1.2)
    for k in range(3 + int(clamp((t - 2.5) / 1.5) * 3)):
        S.seg(ctx, cam, v(1.66, 0.761, 1.09 + k * 0.05), v(1.94, 0.761, 1.09 + k * 0.05), (0.3, 0.35, 0.6), 1.2)
    J = fig(ctx, cam, "ent", q, ENT_HOOD, only="upper")
    # caneta: na mão enquanto escreve, pousada no caderno depois
    tip = J["handR"] + v(0.02, -0.03, -0.02)
    pen = tip * (1 - ramp(t, 4.0, 4.3)) + v(1.80, 0.765, 1.18) * ramp(t, 4.0, 4.3)
    pd = r3d.norm(v(-0.06, 0.12, -0.04)) * (1 - ramp(t, 4.0, 4.3)) + v(0.0, 0.005, 0.12) * ramp(t, 4.0, 4.3)
    S.seg(ctx, cam, pen, pen + pd * 0.13, LINE, 5)
    S.seg(ctx, cam, pen, pen + pd * 0.13, (0.85, 0.15, 0.15), 3)
    lx, ly = cam.px(v(1.95, 0.95, 1.70))
    fl = 1.0 + 0.06 * math.sin(7.3 * t) * math.sin(3.1 * t)
    S.light_mul(ctx, W, HALF, [(lx, ly, 520, (0.75 * fl, 0.80 * fl, 0.95 * fl), 1.0),
                               (lx - 120, ly + 40, 300, (0.3, 0.3, 0.35), 1.0)], (0.20, 0.22, 0.38))
    S.glow(ctx, lx, ly, 260, (0.35, 0.45, 0.70), 0.35)
    S.vignette(ctx, W, HALF, 0.45)


def shot2(t):
    return split(s2_top, s2_bot, t)


# ================================================================ S3 · 6–8 s · laboratório / garagem à chuva
S3_T = (6.0, 8.0)
S3_TOP_CAM = CamTrack([(6.0, v(2.15, 1.52, -0.95), v(0.70, 1.22, 2.20), 50.0),
                       (8.0, v(1.95, 1.50, -0.70), v(0.20, 1.15, 2.10), 50.0)], Hs=HALF)
_S3_BASE = stand(0.42, 1.82, 0.70, lean=0.14, head=0.22)


def _s3_doc_track():
    f, r = r3d.basis(_S3_BASE["yaw"])
    hL = shoulder(_S3_BASE, "L") + f * 0.26 + v(0, -0.36, 0) + r * 0.10

    def P(hR, head=0.22, hyaw=0.05, lean=0.14):
        q = with_(_S3_BASE, head=head, head_yaw=hyaw, lean=lean)
        q["handR"], q["handL"] = hR, hL
        return q
    nbw = hL + f * 0.06 + v(0, 0.07, 0) + r * 0.10
    return PoseTrack([(6.0, P(v(0.80, 1.27, 2.02))), (6.55, P(v(0.80, 1.17, 2.03))),
                      (6.95, P(v(0.72, 1.12, 1.98), head=0.30)),
                      (7.35, P(nbw, head=0.55, hyaw=-0.10)), (8.0, P(nbw + r * 0.02, head=0.58, hyaw=-0.10))])


S3_DOC = _s3_doc_track()


def s3_top(ctx, t):
    cam = S3_TOP_CAM(t)
    lab_room(ctx, cam)
    S.exam_table(ctx, cam, -1.5, -0.75, 0.6, 2.6)
    S.box(ctx, cam, -1.48, -0.77, 0.90, 0.93, 0.62, 2.58, (0.96, 0.97, 0.98), lw=1.0)
    S.skeleton(ctx, cam, v(0.95, 0, 2.25), yaw=PI + 0.35)
    q = S3_DOC(t)
    f, r = r3d.basis(q["yaw"])
    wr = ramp(t, 7.35, 7.45)
    q["handR"] = q["handR"] + v(0, 0.0, 0) + (r * 0.012 * math.sin(12 * t) + v(0, 0.006, 0) * math.cos(12 * t)) * wr
    J = D.solve(norm_pose(q))
    nbc = J["handL"] + f * 0.02 + v(0, 0.04, 0) + r * 0.08
    ex, ey = r3d.norm(r * 0.9 + f * 0.1), r3d.norm(v(0, -0.5, 0) - f * 0.85)

    def notebook(c):
        S.poly(c, cam, [nbc - ex * 0.11 - ey * 0.14, nbc + ex * 0.11 - ey * 0.14, nbc + ex * 0.11 + ey * 0.14,
                        nbc - ex * 0.11 + ey * 0.14], D.BLUE_D, LINE, 1.4)
        if t > 7.0:
            tip = J["handR"] + v(0, -0.02, 0)
            S.seg(c, cam, tip, tip + r3d.norm(v(0, 1, 0) - f * 0.3) * 0.12, LINE, 5)
            S.seg(c, cam, tip, tip + r3d.norm(v(0, 1, 0) - f * 0.3) * 0.12, (0.15, 0.3, 0.75), 3)
    fig(ctx, cam, "doc", q, DOC_STUDENT, before=notebook)
    S.light_mul(ctx, W, HALF, [(520, 120, 700, (0.2, 0.2, 0.2), 1.0)], (0.92, 0.95, 0.96))
    S.vignette(ctx, W, HALF, 0.30)


S3_BOT_CAM = CamTrack([(6.0, v(1.75, 1.40, -1.30), v(-0.9, 0.95, 1.4), 56.0),
                       (8.0, v(1.55, 1.36, -0.95), v(-0.9, 0.92, 1.4), 54.0)], Hs=HALF)


def garage_table(ctx, cam, n=4):
    S.desk(ctx, cam, -2.2, -1.0, 0.2, 0.9, h=0.74, col=(0.85, 0.86, 0.88))
    for k in range(n):
        S.box(ctx, cam, -2.1 + k * 0.28, -1.88 + k * 0.28, 0.74, 0.92, 0.4, 0.62, (0.95, 0.40, 0.30) if k % 2 else
              (0.98, 0.98, 0.96), lw=1.2)


def s3_bot(ctx, t):
    cam = S3_BOT_CAM(t)
    bl = garage(ctx, cam, t=t)
    garage_table(ctx, cam, 4)
    S.box(ctx, cam, -0.35, 0.20, 0, 0.42, 1.0, 1.5, (0.78, 0.62, 0.42))
    rock = math.sin(2 * PI * (t - 6.0) / 1.7)
    q = sit(-0.08, 1.25, -0.9, seat=0.42, lean=0.75 + 0.05 * rock, head=0.85 + 0.04 * rock, knee=0.42)
    f, r = r3d.basis(q["yaw"])
    J0 = D.solve(norm_pose(q))
    hc = J0["head"]
    q["handR"] = hc + r * 0.10 + v(0, -0.02, 0) + f * 0.03
    q["handL"] = hc - r * 0.10 + v(0, -0.02, 0) + f * 0.03
    fig(ctx, cam, "ent", q, ENT_HOOD)
    lx, ly = cam.px(bl)
    S.light_mul(ctx, W, HALF, [(lx, ly + 120, 700, (0.75, 0.62, 0.42), 1.0), (60, 520, 420, (0.45, 0.42, 0.40), 1.0)],
                (0.45, 0.47, 0.60))
    S.glow(ctx, lx, ly, 140, (1.0, 0.8, 0.4), 0.5)
    S.vignette(ctx, W, HALF, 0.45)


def shot3(t):
    return split(s3_top, s3_bot, t)


# ================================================================ S3b · 8–10 s · adormece nos livros / volta a tentar
S3B_T = (8.0, 10.0)
S3B_TOP_CAM = CamTrack([(8.0, v(-0.45, 1.48, -0.05), v(2.0, 0.85, 1.70), 54.0),
                        (10.0, v(-0.15, 1.40, 0.20), v(2.0, 0.85, 1.70), 52.0)], Hs=HALF)


def s3b_top(ctx, t):
    cam = S3B_TOP_CAM(t)
    top = 0.75
    br = math.sin(2 * PI * (t - 8.0) / 3.0)
    q = sit(1.30, 1.60, PI / 2, seat=0.46, lean=0.95 + 0.025 * br, head=0.35 + 0.02 * br)
    q["handR"] = v(1.86, top + 0.06, 1.80)
    q["handL"] = v(1.86, top + 0.06, 1.45)
    bedroom(ctx, cam, "doc", night=True, under=lambda c: fig(c, cam, "doc", q, DOC_STUDENT, only="legs"))
    S.books(ctx, cam, 2.10, top, 2.15, n=6, seed=11, w=0.24, d=0.18)
    S.books(ctx, cam, 2.08, top, 1.05, n=4, seed=12, w=0.24, d=0.18)
    S.poly(ctx, cam, [v(1.62, top + 0.01, 1.40), v(1.98, top + 0.01, 1.40), v(1.98, top + 0.01, 1.85),
                      v(1.62, top + 0.01, 1.85)], (0.98, 0.97, 0.92), LINE, 1.2)
    S.seg(ctx, cam, v(1.62, top + 0.012, 1.625), v(1.98, top + 0.012, 1.625), (0.6, 0.6, 0.6), 1.2)
    lb = v(2.15, top, 1.95)
    S.seg(ctx, cam, lb, lb + v(-0.05, 0.40, -0.1), LINE, 6)
    S.seg(ctx, cam, lb, lb + v(-0.05, 0.40, -0.1), (0.2, 0.35, 0.75), 4)
    S.obox(ctx, cam, lb + v(-0.15, 0.40, -0.2), S.rot_y(-0.6), (0.10, 0.06, 0.08), (0.2, 0.35, 0.75))
    S.obox(ctx, cam, v(1.80, top + 0.06, 1.12), S.rot_y(0), (0.04, 0.06, 0.04), (0.95, 0.95, 0.95))
    J = fig(ctx, cam, "doc", q, DOC_STUDENT, eyes="sleep", only="upper")
    hx, hy = cam.px(J["head"] + v(0, 0.22, -0.05))
    ctx.select_font_face("Inter Display Black")
    for i in range(3):
        ph = ((t - 8.0) * 0.55 + i / 3.0) % 1.0
        ctx.set_font_size(18 + 16 * ph)
        ctx.move_to(hx + 30 * ph + 6 * math.sin(ph * 6), hy - 90 * ph)
        ctx.set_source_rgba(1, 1, 1, 0.85 * math.sin(PI * ph))
        ctx.show_text("z")
    lx, ly = cam.px(lb + v(-0.15, 0.30, -0.2))
    S.light_mul(ctx, W, HALF, [(lx, ly + 60, 560, (0.95, 0.78, 0.45), 1.0)], (0.18, 0.20, 0.34))
    S.glow(ctx, lx, ly + 30, 200, (0.6, 0.45, 0.2), 0.35)
    S.vignette(ctx, W, HALF, 0.45)


S3B_BOT_CAM = CamTrack([(8.0, v(1.70, 1.40, -1.20), v(-0.6, 0.95, 1.3), 56.0),
                        (10.0, v(1.45, 1.38, -0.95), v(-0.9, 0.95, 1.2), 54.0)], Hs=HALF)
S3B_WALK = Walk([(7.4, 1.20, 2.12), (8.0, 0.72, 1.72), (9.30, -0.70, 0.55), (9.8, -0.70, 0.55), (10.5, -0.70, 0.55)],
                [(7.4, -2.27), (8.85, -2.27), (9.35, -PI / 2), (10.5, -PI / 2)], stride=0.60, t_stop=9.30)
S3B_PLACE = v(-1.22, 0.74 + 0.16, 0.55)


def _box_hold(q):
    f, r = r3d.basis(q["yaw"])
    bc = (shoulder(q, "R") + shoulder(q, "L")) / 2 + f * 0.30 + v(0, -0.30, 0)
    return bc, bc + r * 0.205 - v(0, 0.06, 0), bc - r * 0.205 - v(0, 0.06, 0)


def _s3b_after():
    q0 = S3B_WALK.pose(9.30)
    bc, hR, hL = _box_hold(q0)
    k0 = with_(q0, handR=hR, handL=hL)
    f, r = r3d.basis(q0["yaw"])
    pl = S3B_PLACE
    k1 = with_(q0, lean=0.30, head=0.35, handR=pl + r * 0.205 - v(0, 0.06, 0), handL=pl - r * 0.205 - v(0, 0.06, 0))
    k3 = with_(q0, lean=0.06, head=0.25)
    k3["handR"], k3["handL"] = hang(k3, "R"), hang(k3, "L")
    return PoseTrack([(9.30, k0), (9.62, k1), (9.80, k1), (10.15, k3)]), bc


S3B_AFTER, _S3B_BC0 = _s3b_after()


def s3b_bot(ctx, t):
    cam = S3B_BOT_CAM(t)
    bl = garage(ctx, cam, t=t, rain=False)
    garage_table(ctx, cam, 2)
    f, r = r3d.basis(S3B_WALK.yaw(min(t, 9.30)))
    if t < 9.30:
        q = S3B_WALK.pose(t, head=0.12)
        bc, hR, hL = _box_hold(q)
        q["handR"], q["handL"] = hR, hL
        held = True
    else:
        q = S3B_AFTER(t)
        k = ramp(t, 9.30, 9.62)
        bc = _S3B_BC0 + (S3B_PLACE - _S3B_BC0) * k
        held = t < 9.80
    x, z = S3B_WALK.pos(t)
    shadow_at(ctx, cam, x, z)
    ax = (r, v(0, 1, 0), f)
    if not held:
        S.obox(ctx, cam, S3B_PLACE, ax, (0.19, 0.15, 0.16), (0.78, 0.62, 0.42))
    fig(ctx, cam, "ent", q, ENT_HOOD,
        before=(lambda c: S.obox(c, cam, bc, ax, (0.19, 0.15, 0.16), (0.78, 0.62, 0.42))) if held else None)
    lx, ly = cam.px(bl)
    S.light_mul(ctx, W, HALF, [(lx, ly + 120, 760, (0.75, 0.62, 0.42), 1.0), (60, 520, 420, (0.45, 0.42, 0.40), 1.0)],
                (0.52, 0.52, 0.62))
    S.glow(ctx, lx, ly, 160, (1.0, 0.8, 0.4), 0.6)
    S.vignette(ctx, W, HALF, 0.40)


def shot3b(t):
    return split(s3b_top, s3b_bot, t)


# ================================================================ S4 · 10–12 s · corredor / escritório (grua)
S4_T = (10.0, 12.0)
S4_WALK = Walk([(9.0, -0.25, 6.80), (12.6, -0.25, 1.76)], [(9.0, PI), (12.6, PI)], stride=0.62)
STAFF = [Walk([(9.0, -0.85, 14.2), (14.5, -0.85, 9.8)], [(9.0, PI), (14.5, PI)], stride=0.58),
         Walk([(9.0, 0.62, 14.6), (14.5, 0.70, 19.0)], [(9.0, 0.02), (14.5, 0.02)], stride=0.58)]


def s4_top(ctx, t):
    x, z = S4_WALK.pos(t)
    cam = S.look(v(0.35, 1.45, z - 4.2), v(-0.1, 1.20, z + 3.8), fov=54, Hs=HALF)
    corridor(ctx, cam)
    S.gurney(ctx, cam, 0.85, 1.45, 8.0, 10.1)
    for i, w in enumerate(STAFF):
        sx, sz = w.pos(t)
        fig(ctx, cam, f"staff{i}", w.pose(t), dict(EXTRA, top=(0.70, 0.82, 0.80), pants=(0.70, 0.82, 0.80)), eyes=None)
    q = S4_WALK.pose(t, head=0.20)
    f, r = r3d.basis(q["yaw"])
    q["handR"] = shoulder(q, "R") + f * 0.30 + v(0, -0.30, 0) - r * 0.02
    shadow_at(ctx, cam, x, z)
    J = D.solve(norm_pose(q))
    cb = J["handR"] + f * 0.03 + v(0, 0.07, 0) - r * 0.08
    ex, ey = r3d.norm(-r), r3d.norm(v(0, -0.45, 0) + f * 0.9)

    def clip(c):
        S.poly(c, cam, [cb - ex * 0.12 - ey * 0.16, cb + ex * 0.12 - ey * 0.16, cb + ex * 0.12 + ey * 0.16,
                        cb - ex * 0.12 + ey * 0.16], (0.55, 0.40, 0.28), LINE, 1.4)
        S.poly(c, cam, [cb - ex * 0.10 - ey * 0.12, cb + ex * 0.10 - ey * 0.12, cb + ex * 0.10 + ey * 0.14,
                        cb - ex * 0.10 + ey * 0.14], (0.98, 0.98, 0.96), LINE, 1.0)
    fig(ctx, cam, "doc", q, DOC_SCRUBS, before=clip)
    S.light_mul(ctx, W, HALF, [(540, 200, 900, (0.15, 0.15, 0.12), 1.0)], (0.95, 0.97, 0.97))
    S.vignette(ctx, W, HALF, 0.30)


S4_BOT_CAM = CamTrack([(10.0, v(1.50, 1.30, -1.70), v(-0.25, 1.25, 1.6), 56.0),
                       (12.0, v(1.35, 1.32, -1.35), v(-0.25, 1.25, 1.6), 54.0)], Hs=HALF)


def crane_yaw(t):
    return PI - 0.42 * ramp(t, 10.0, 14.0)


def s4_bot(ctx, t):
    cam = S4_BOT_CAM(t)
    office_small(ctx, cam, crane_k=0.35, crane_yaw=crane_yaw(t))
    S.office_chair(ctx, cam, -0.10, 1.95, PI, col=(0.15, 0.15, 0.18), back_h=0.65)
    look = bump(t, 10.95, 11.25, 11.55, 11.85)
    q = sit(-0.10, 1.85, PI, seat=0.48, lean=0.28 - 0.12 * look, head=0.40 - 0.45 * look)
    q["head_yaw"] = 0.55 * look
    pen = v(-0.32 + 0.03 * math.sin(1.3 * t), 0.77, 1.15)
    wr = 1 - look
    pen = pen + v(0.012 * math.sin(12 * t), 0.004 * (1 + math.sin(24 * t)), 0.008 * math.cos(12 * t)) * wr
    q["handR"] = pen + v(0.0, 0.03, 0.05)
    q["handL"] = v(0.10, 0.79, 1.18)
    fig(ctx, cam, "ent", q, ENT_SHIRT, only="legs")
    S.desk(ctx, cam, -0.95, 0.75, 0.75, 1.55, col=S.WOOD_L)
    for k, (px_, pz, ang) in enumerate(((-0.55, 1.05, 0.2), (-0.35, 1.25, -0.1), (0.25, 1.0, 0.05))):
        c = v(px_, 0.755 + 0.001 * k, pz)
        e1, e2 = v(math.cos(ang), 0, -math.sin(ang)), v(math.sin(ang), 0, math.cos(ang))
        S.poly(ctx, cam, [c - e1 * 0.10 - e2 * 0.14, c + e1 * 0.10 - e2 * 0.14, c + e1 * 0.10 + e2 * 0.14,
                          c - e1 * 0.10 + e2 * 0.14], (0.99, 0.99, 0.97), LINE, 1.0)
    S.laptop(ctx, cam, 0.45, 0.75, 1.30, PI + 0.2, scr=(0.85, 0.92, 1.0))
    fig(ctx, cam, "ent", q, ENT_SHIRT, only="upper")
    S.seg(ctx, cam, pen, pen + v(0.04, 0.12, 0.08), LINE, 5)
    S.seg(ctx, cam, pen, pen + v(0.04, 0.12, 0.08), (0.1, 0.1, 0.1), 3)
    S.light_mul(ctx, W, HALF, [(560, 260, 800, (0.15, 0.14, 0.10), 1.0)], (0.94, 0.94, 0.94))
    S.vignette(ctx, W, HALF, 0.30)


def shot4(t):
    return split(s4_top, s4_bot, t)


# ================================================================ S4b · 12–14 s · formatura / o prédio cresce
S4B_T = (12.0, 14.0)
S4B_CAM = CamTrack([(12.0, v(0.6, 1.30, -3.6), v(0.0, 1.85, 6.0), 56.0),
                    (12.5, v(0.6, 1.30, -3.6), v(0.0, 1.90, 6.0), 56.0),
                    (13.3, v(0.5, 1.15, -3.8), v(0.0, 2.75, 6.0), 58.0),
                    (14.0, v(0.45, 1.12, -3.9), v(0.0, 2.55, 6.0), 58.0)], Hs=HALF)
T_THROW = 12.55
GRADS = [(-3.6, 3.2), (-2.4, 3.2), (-1.2, 3.2), (1.2, 3.2), (2.4, 3.2), (3.6, 3.2), (-3.0, 4.6), (-1.8, 4.6),
         (1.8, 4.6), (3.0, 4.6)]


def _grad_track(x, z, yaw, d, jump=0.25):
    f, r = r3d.basis(yaw)
    base = stand(x, z, yaw, lean=0.02, head=0.05)
    feet = (base["footL"], base["footR"])

    def P(dy, lean, head, arms, tuck=None):
        q = dict(base)
        q["pel"] = base["pel"] + v(0, dy, 0)
        q["lean"], q["head"] = lean, head
        if tuck is None:
            q["footL"], q["footR"] = feet
        else:
            q["footL"] = q["pel"] + v(0, -0.60, 0) - r * 0.12 - f * tuck
            q["footR"] = q["pel"] + v(0, -0.60, 0) + r * 0.12 - f * tuck
        if arms == "down":
            q["handR"], q["handL"] = hang(q, "R"), hang(q, "L")
        elif arms == "front":           # a caminho da cabeça: a mão passa pela frente, não pelo ombro
            q["handR"] = shoulder(q, "R") + f * 0.42 + v(0, -0.05, 0)
            q["handL"] = hang(q, "L", fwd=0.06)
        elif arms == "grab":
            q["handR"] = shoulder(q, "R") + v(0, 0.40, 0) + f * 0.06 - r * 0.06
            q["handL"] = hang(q, "L", fwd=0.08)
        else:
            q["handR"] = shoulder(q, "R") + v(0, 0.52, 0) + r * 0.10 + f * 0.08
            q["handL"] = shoulder(q, "L") + v(0, 0.48, 0) - r * 0.16 + f * 0.06
        return q
    T = T_THROW + d
    keys = [(12.0, P(0, 0.02, 0.05, "down")), (T - 0.75, P(0, 0.02, 0.0, "down")),
            (T - 0.30, P(-0.10, 0.12, -0.05, "down")), (T, P(0.05, 0.02, -0.30, "up")),
            (T + 0.22, P(jump, -0.04, -0.35, "up", tuck=0.18)), (T + 0.45, P(0.0, 0.02, -0.30, "up")),
            (T + 0.60, P(-0.07, 0.10, -0.25, "up")), (T + 0.95, P(0.0, -0.02, -0.35, "up")), (14.2, P(0.0, 0.0, -0.3, "up"))]
    tr = PoseTrack(keys)

    def full(t):
        q = tr(t)
        f2, r2 = r3d.basis(q["yaw"])
        upR = shoulder(q, "R") + v(0, 0.52, 0) + r2 * 0.10 + f2 * 0.08
        upL = shoulder(q, "L") + v(0, 0.48, 0) - r2 * 0.16 + f2 * 0.06
        if T - 0.75 <= t <= T:
            q["handR"] = swing(q, "R", hang(q, "R"), upR, ease((t - (T - 0.75)) / 0.75))
        if T - 0.35 <= t <= T:
            q["handL"] = swing(q, "L", hang(q, "L"), upL, ease((t - (T - 0.35)) / 0.35))
        return q
    full.ts = tr.ts
    full.T = T
    return full


_rg = np.random.default_rng(3)
GRAD_TRACKS = [(_grad_track(x, z, PI + _rg.uniform(-0.3, 0.3), _rg.uniform(-0.06, 0.12), jump=0.12 + 0.10 * _rg.random()),
                _rg.uniform(-0.8, 0.8), _rg.uniform(5.6, 6.8), _rg.uniform(-0.5, 0.5), _rg.uniform(4, 9), x, z)
               for x, z in GRADS]
DOC_GRAD_TRACK = _grad_track(0.0, 2.2, PI, 0.0, jump=0.26)


def free_cap(ctx, cam, top, hu, hf, col=D.GOWN, lw=1.6):
    """Barrete de formatura solto (mesma forma que `dress._gradcap`), topo em `top`, eixo `hu`."""
    hu = r3d.norm(hu)
    hf = r3d.norm(hf - hu * float(np.dot(hf, hu)))
    rt = r3d.norm(np.cross(hu, hf))
    R = r3d.HEAD_R
    base = top - hu * (R * 0.57)
    from lib2.rig import capsule
    s = R * 0.88 * cam.scale(top)
    w = 0.016 * cam.scale(top)
    ctx.new_path()
    capsule(ctx, cam.px(base), s + w, cam.px(top), s + w)
    ctx.set_source_rgb(*LINE)
    ctx.fill()
    ctx.new_path()
    capsule(ctx, cam.px(base), s, cam.px(top), s)
    ctx.set_source_rgb(*col)
    ctx.fill()
    a1, a2 = r3d.norm(hf + rt), r3d.norm(hf - rt)
    L = 0.21
    S.poly(ctx, cam, [top + a1 * L, top + a2 * L, top - a1 * L, top - a2 * L], D.dk(col, 1.25), LINE, lw)
    ctx.move_to(*cam.px(top))
    ctx.line_to(*cam.px(top + a2 * L * 0.95))
    ctx.line_to(*cam.px(top + a2 * L * 0.95 - hu * 0.09))
    ctx.set_source_rgb(1.0, 0.78, 0.18)
    ctx.set_line_width(max(1.5, 0.012 * cam.scale(top)))
    ctx.stroke()


def _cap_state(J, t, T, vx, vy, vz, spin):
    """Posição e eixo do barrete: na cabeça -> na mão (agarrar) -> voo balístico a rodar."""
    head_top = J["head"] + J["hu"] * (r3d.HEAD_R * 1.12)
    hand_top = J["handR"] + v(0, 0.10, 0)
    if t < T - 0.30:
        return "head", None, None
    if t < T:
        k = ramp(t, T - 0.30, T)
        return "free", head_top + (hand_top - head_top) * k, J["hu"] * (1 - k) + v(0, 1, 0) * k
    tau = t - T
    p = hand_top + v(vx * tau, vy * tau - 4.9 * tau * tau, vz * tau)
    a = spin * tau
    return "free", p, v(math.sin(a), math.cos(a), 0.3 * math.sin(0.7 * a))


def s4b_top(ctx, t):
    cam = S4B_CAM(t)
    S.vgrad(ctx, W, HALF, [(0, (0.38, 0.62, 0.92)), (0.6, (0.72, 0.85, 0.97)), (1, (0.88, 0.93, 0.98))])
    S.poly(ctx, cam, [v(-40, 0, -6), v(40, 0, -6), v(40, 0, 40), v(-40, 0, 40)], (0.45, 0.68, 0.38), LINE, 1.0)
    S.box(ctx, cam, -9, 9, 0, 0.6, 9.0, 12.0, (0.88, 0.85, 0.78))
    S.box(ctx, cam, -9, 9, 0.6, 7.0, 11.0, 16.0, (0.93, 0.90, 0.84))
    for i in range(8):
        x = -7.4 + i * 2.1
        S.tube(ctx, cam, [v(x, 0.6, 10.2), v(x, 6.4, 10.2)], (0.97, 0.95, 0.90), 0.30)
    S.box(ctx, cam, -9, 9, 6.4, 7.2, 9.6, 11.0, (0.93, 0.90, 0.84))
    S.poly(ctx, cam, [v(-9, 7.2, 9.6), v(9, 7.2, 9.6), v(0, 9.6, 9.6)], (0.95, 0.92, 0.86), LINE, 1.6)
    for x, z in ((-12, 8), (12, 7), (-15, 14), (15, 13)):
        S.tree(ctx, cam, x, z, 6.0, 2.4, seed=int(abs(x)))
    for i in range(14):
        x = -7 + i * 1.0
        sw = 0.08 * math.sin(2.2 * t + i)
        S.poly(ctx, cam, [v(x, 5.8, 9.5), v(x + 0.8, 5.8, 9.5), v(x + 0.4 + sw, 5.2, 9.5)],
               [D.BLUE, (1.0, 0.78, 0.2), (0.95, 0.95, 0.95)][i % 3], LINE, 1.0)
    caps = []
    order = sorted(range(len(GRAD_TRACKS)), key=lambda i: -GRAD_TRACKS[i][6])
    for i in order:
        tr, vx, vy, vz, spin, x, z = GRAD_TRACKS[i]
        q = tr(t)
        J = D.solve(norm_pose(q))
        T = tr.T
        st, p, hu = _cap_state(J, t, T, vx, vy, vz, spin)
        shadow_at(ctx, cam, x, z, 0.28, 0.25)
        fig(ctx, cam, f"grad{i}", q, dict(gown=D.GOWN, pants=(0.3, 0.3, 0.35), shoes=D.SHOE,
                                          gradcap=D.GOWN if st == "head" else None),
            eyes="closed" if t > T_THROW else "open")
        if st == "free":
            caps.append((p, hu, J["hf"]))
    qd = DOC_GRAD_TRACK(t)
    Jd = D.solve(norm_pose(qd))
    st, p, hu = _cap_state(Jd, t, T_THROW, 0.3, 6.4, 0.2, 6.0)
    h = clamp((qd["pel"][1] - 0.925) / 0.26)
    shadow_at(ctx, cam, 0.0, 2.2, 0.30 * (1 - 0.35 * h), 0.30 * (1 - 0.6 * h))
    Jd = fig(ctx, cam, "doc", qd, dict(gown=D.GOWN, pants=D.JEANS, shoes=D.SHOE, tie=D.BLUE, collar=True,
                                       gradcap=D.GOWN if st == "head" else None),
             eyes="wide" if t > T_THROW else "open")
    for sg in (-1, 1):
        a = Jd["nb"] + Jd["r"] * 0.07 * sg + Jd["f"] * 0.10 - Jd["tu"] * 0.02
        b = Jd["pel"] + Jd["r"] * 0.08 * sg + Jd["f"] * 0.13 - Jd["tu"] * 0.05
        S.tube(ctx, cam, [a, b], D.BLUE, 0.035)
    if st == "free":
        caps.append((p, hu, Jd["hf"]))
    for p, hu, hf in sorted(caps, key=lambda c: -cam.depth(c[0])):
        free_cap(ctx, cam, p, hu, hf)
    S.vignette(ctx, W, HALF, 0.25)


S4B_BOT_CAM = CamTrack([(12.0, v(1.30, 1.25, -0.90), v(-0.2, 1.45, 2.4), 56.0),
                        (14.0, v(1.20, 1.28, -0.55), v(-0.1, 1.50, 2.4), 54.0)], Hs=HALF)


def _s4b_ent_track():
    base = stand(1.05, 2.0, -0.20, lean=0.0, head=-0.12)
    f, r = r3d.basis(base["yaw"])
    hold = shoulder(base, "R") + f * 0.25 + v(0, -0.28, 0) - r * 0.05
    J = D.solve(norm_pose(base))
    mouth = J["head"] + J["hf"] * 0.16 + v(0, -0.07, 0)

    def P(h, head=-0.12, hy=0.0):
        q = with_(base, head=head, head_yaw=hy)
        q["handR"] = h
        q["handL"] = hang(q, "L")
        return q
    return PoseTrack([(12.0, P(hold)), (12.55, P(hold, hy=-0.15)), (12.95, P(mouth, head=-0.30, hy=-0.10)),
                      (13.30, P(mouth, head=-0.30, hy=-0.10)), (13.70, P(hold, hy=-0.20)), (14.0, P(hold, hy=-0.22))])


S4B_ENT = _s4b_ent_track()


def s4b_bot(ctx, t):
    cam = S4B_BOT_CAM(t)
    office_small(ctx, cam, crane_k=0.75, late=True, crane_yaw=crane_yaw(t))
    q = S4B_ENT(t)
    f, r = r3d.basis(q["yaw"])
    J = D.solve(norm_pose(q))
    mug = J["handR"] + f * 0.03 + v(0, 0.03, 0)

    def draw_mug(c):
        S.obox(c, cam, mug, S.rot_y(0), (0.045, 0.06, 0.045), (0.95, 0.95, 0.95))
    behind = cam.depth(mug) > cam.depth(J["chest"])          # à frente da cara dele = atrás do corpo para a câmara
    if behind:
        draw_mug(ctx)
    fig(ctx, cam, "ent", q, ENT_SHIRT, before=None if behind else draw_mug)
    S.desk(ctx, cam, -0.95, 0.75, 0.35, 1.15, col=S.WOOD_L, panel=True)
    S.laptop(ctx, cam, 0.40, 0.75, 0.80, PI + 0.2, scr=(0.85, 0.92, 1.0))
    S.light_mul(ctx, W, HALF, [(540, 300, 800, (0.15, 0.14, 0.10), 1.0)], (0.92, 0.92, 0.94))
    S.vignette(ctx, W, HALF, 0.30)


def shot4b(t):
    return split(s4b_top, s4b_bot, t)


# ================================================================ S5 · 14–17 s · de fato na rua / gabinete no alto
S5_T = (14.0, 17.0)
S5_WALK = Walk([(13.0, -0.10, 7.70), (17.6, 0.80, 1.20)], [(13.0, PI - 0.14), (17.6, PI - 0.14)], stride=0.64)
S5_PEDS = [Walk([(13.0, 0.6, 7.0), (17.5, 0.75, 12.6)], [(13.0, 0.03), (17.5, 0.03)], stride=0.6),
           Walk([(13.0, -0.6, 20.0), (17.5, -0.55, 14.8)], [(13.0, PI), (17.5, PI)], stride=0.6)]


def street(ctx, cam):
    S.vgrad(ctx, W, HALF, [(0, (0.55, 0.72, 0.92)), (1, (0.90, 0.92, 0.95))])
    S.poly(ctx, cam, [v(-1.5, 0, -12), v(2.0, 0, -12), v(2.0, 0, 80), v(-1.5, 0, 80)], (0.78, 0.76, 0.72), LINE, 1.2)
    S.tiles(ctx, cam, -1.5, 2.0, -12, 80, step=1.0, a=0.10)
    S.box(ctx, cam, 2.0, 2.2, 0, 0.15, -12, 80, (0.70, 0.70, 0.70), lw=1.0)
    S.poly(ctx, cam, [v(2.2, 0, -12), v(14, 0, -12), v(14, 0, 80), v(2.2, 0, 80)], (0.32, 0.33, 0.36), LINE, 1.2)
    for z in np.arange(-10, 80, 6):
        S.poly(ctx, cam, [v(7.9, 0.005, z), v(8.1, 0.005, z), v(8.1, 0.005, z + 3), v(7.9, 0.005, z + 3)],
               (0.95, 0.95, 0.9), None, 0)
    for (z0, z1, h, col) in ((-12, 8, 18, (0.82, 0.72, 0.62)), (8.5, 20, 26, (0.70, 0.74, 0.80)),
                             (20.5, 34, 14, (0.86, 0.80, 0.70)), (34.5, 60, 30, (0.66, 0.70, 0.76))):
        S.box(ctx, cam, -9, -1.5, 0, h, z0, z1, col, lw=1.4)
        for i in range(int(h / 3.2)):
            for zz in np.arange(z0 + 0.8, z1 - 1.0, 2.2):
                S.poly(ctx, cam, S.wall_rect(("x", -1.5), zz, zz + 1.3, 1.0 + i * 3.2, 2.6 + i * 3.2, -0.01),
                       (0.62, 0.76, 0.88), LINE, 0.8)
    for z in (-2.0, 4.0, 14.0, 24.0):
        S.tree(ctx, cam, 1.6, z, 4.5, 1.4, seed=int(z) + 20)
    S.car(ctx, cam, 5.0, 10.0, col=(0.85, 0.30, 0.25))


def s5_top(ctx, t):
    x, z = S5_WALK.pos(t)
    cam = S.look(v(x + 2.8, 1.25, z - 3.6), v(x - 0.4, 1.55, z + 4.4), fov=54, Hs=HALF)
    street(ctx, cam)
    for i, w in enumerate(S5_PEDS):
        fig(ctx, cam, f"ped{i}", w.pose(t), EXTRA, eyes=None)
    q = S5_WALK.pose(t, head=-0.02)
    f, r = r3d.basis(q["yaw"])
    s = S5_WALK.S(t)
    q["handR"] = hang(q, "R", fwd=0.02 + 0.04 * math.cos(math.pi * (s - 1.5)), out=0.07)
    shadow_at(ctx, cam, x, z)
    J = D.solve(norm_pose(q))
    bc = J["handR"] + v(0, -0.17, 0)
    fig(ctx, cam, "doc", q, DOC_SUIT,
        before=lambda c: S.obox(c, cam, bc, (f, v(0, 1, 0), r), (0.20, 0.14, 0.045), (0.30, 0.20, 0.12)))
    S.vignette(ctx, W, HALF, 0.25)


S5_BOT_CAM = CamTrack([(14.0, v(1.15, 1.50, 1.55), v(-0.55, 1.30, 4.2), 52.0),
                       (17.0, v(0.90, 1.50, 1.95), v(-0.55, 1.32, 4.2), 50.0)], Hs=HALF)


def s5_bot(ctx, t):
    cam = S5_BOT_CAM(t)
    S.room(ctx, cam, -3.5, 3.5, -2.0, 4.2, 3.0, (0.88, 0.86, 0.82), (0.36, 0.30, 0.26), ceil=(0.93, 0.92, 0.90))
    S.planks(ctx, cam, -3.5, 3.5, -2.0, 4.2, step=0.22, a=0.18, col=(0.15, 0.1, 0.08))

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.95, 0.70, 0.45)), (0.7, (0.98, 0.86, 0.70)), (1, (0.95, 0.90, 0.85))])
        S.city(c, cam, 160, -260, 260, seed=22, col=(0.62, 0.58, 0.68), hmin=-40, hmax=20, depth=80, base=-90)
        S.city(c, cam, 50, -120, 120, seed=21, col=(0.48, 0.46, 0.58), hmin=-60, hmax=-12, depth=60, base=-90)
    S.window(ctx, cam, ("z", 4.2), -3.4, 3.4, 0.05, 2.95, view, frame=(0.20, 0.20, 0.22), mullions=(3, 0), t=0.05,
             sill=False)
    q = stand(-0.55, 3.45, -0.35, lean=0.0, head=0.05)
    q["pel"] = q["pel"] + v(0.012 * math.sin(1.1 * t), 0, 0)
    q["head_yaw"] = 0.25 + 0.22 * ramp(t, 15.9, 16.6)
    f, r = r3d.basis(q["yaw"])
    q["handR"] = q["pel"] - f * 0.13 + r * 0.06 + v(0, -0.02, 0)
    q["handL"] = q["pel"] - f * 0.13 - r * 0.06 + v(0, -0.02, 0)
    rq = mirror_z(q, 4.2)
    rs, rc = new_surface(W, HALF)
    D.draw(rc, cam, D.solve(norm_pose(rq)), ENT_SUIT, eyes_state="open")
    ctx.save()
    ctx.new_path()
    td.poly(ctx, cam, S.wall_rect(("z", 4.2), -3.4, 3.4, 0.05, 2.95, 0.01))
    ctx.clip()
    ctx.set_source_surface(rs, 0, 0)
    ctx.paint_with_alpha(0.38)
    ctx.restore()
    fig(ctx, cam, "ent", q, ENT_SUIT)
    S.light_mul(ctx, W, HALF, [(380, 250, 800, (0.25, 0.15, 0.05), 1.0)], (0.84, 0.82, 0.84))
    S.vignette(ctx, W, HALF, 0.30)


def shot5(t):
    return split(s5_top, s5_bot, t, line=1 - ramp(t, 16.62, 16.98))


# ================================================================ S6 · 17–19 s · exterior do hospital (dia)
S6_T = (17.0, 19.0)
S6_WALK = Walk([(16.0, -0.66, 5.6), (19.6, -0.52, 11.4)], [(16.0, 0.03), (19.6, 0.03)], stride=0.62)
S6_CAM = CamTrack([(17.0, v(-3.0, 1.15, -1.2), v(-0.5, 1.7, 10.0), 56.0),
                   (17.35, v(-3.05, 1.18, -1.35), v(-0.45, 1.9, 10.5), 56.5),
                   (18.70, v(-3.4, 1.75, -2.6), v(0.6, 7.6, 20.0), 64.0),
                   (19.0, v(-3.42, 1.78, -2.65), v(0.6, 7.7, 20.0), 64.0)])


def walk_case(t, wk, name, outfit, cam, ctx, head=0.0):
    """Personagem a andar com a pasta na mão direita (o braço balança pouco)."""
    q = wk.pose(t, head=head)
    f, r = r3d.basis(q["yaw"])
    s = wk.S(t)
    q["handR"] = hang(q, "R", fwd=0.02 + 0.04 * math.cos(math.pi * (s - 1.5)), out=0.07)
    J = D.solve(norm_pose(q))
    bc = J["handR"] + v(0, -0.17, 0)
    x, z = wk.pos(t)
    shadow_at(ctx, cam, x, z, 0.32, 0.32)
    return fig(ctx, cam, name, q, outfit,
               before=lambda c: S.obox(c, cam, bc, (f, v(0, 1, 0), r), (0.20, 0.14, 0.045), (0.30, 0.20, 0.12)))


def shot6(t):
    surf, ctx = new_surface()
    cam = S6_CAM(t)
    hospital_ext(ctx, cam)
    walk_case(t, S6_WALK, "doc", DOC_SUIT, cam, ctx)
    S.vignette(ctx, W, H, 0.25)
    return surf


# ================================================================ S7–S9 · sala de reuniões
S7_T = (19.0, 20.55)
S8_T = (20.55, 23.60)
S9_T = (23.60, 24.70)
T_FREEZE = 24.20
CHAIR_Z = 7.95                   # cadeira da cabeceira junto à mesa (antes 8,25: os braços não chegavam à mesa)
PAPER_Z0, PAPER_Z1 = 7.20, 1.30  # o contrato desliza da mão dele até à ponta da mesa, à frente do médico
T_SLIDE0, T_SLIDE1 = 21.62, 22.62


def chair_yaw(t):
    if t < 20.25:
        return 0.0
    if t < 20.60:
        return 0.10 * ramp(t, 20.25, 20.60)
    return 0.10 + (PI - 0.10) * ramp(t, 20.64, DROP)


def ent_pose(t):
    """O dono na cadeira da cabeceira: de costas -> roda até ficar de frente no drop -> inclina-se e empurra o contrato."""
    yaw = chair_yaw(t)
    f, r = r3d.basis(yaw)
    pel_c = v(0.0, 0.0, CHAIR_Z) - f * 0.04
    q = sit(pel_c[0], pel_c[2], yaw, seat=0.48, lean=0.12, head=0.0, knee=0.46)
    if t <= DROP:
        lift = 0.07 * math.sin(PI * ramp(t, 20.60, DROP))
        q["footL"] = q["footL"] + v(0, lift, 0)
        q["footR"] = q["footR"] + v(0, lift, 0)
        return q
    # depois do drop: chaves em mundo (já virado para -z)
    base = sit(pel_c[0], pel_c[2], PI, seat=0.48, lean=0.12, head=0.0, knee=0.46)

    def P(lean, head, hR, hL, hy=0.0):
        p = with_(base, lean=lean, head=head, head_yaw=hy)
        p["handR"], p["handL"] = hR, hL
        return p
    rest = (base["handR"], base["handL"])
    tableR, tableL = v(-0.16, 0.80, 7.40), v(0.20, 0.80, 7.42)
    pushR = v(-0.06, 0.80, PAPER_Z0)
    onR = v(-0.14, 0.80, 7.38)
    keys = [(DROP, P(0.12, 0.0, *rest)), (21.10, P(0.14, 0.12, *rest, hy=0.08)),
            (21.25, P(0.25, 0.12, v(-0.17, 0.88, 7.68), v(0.19, 0.88, 7.68))),      # mãos por cima da borda
            (21.38, P(0.40, 0.10, tableR, tableL)), (21.45, P(0.42, 0.10, v(-0.06, 0.80, 7.38), tableL)),
            (T_SLIDE0, P(0.60, 0.15, pushR, tableL)), (21.90, P(0.50, 0.10, v(-0.08, 0.80, 7.30), tableL)),
            (22.30, P(0.30, 0.0, onR, tableL)), (22.55, P(0.30, -0.02, v(-0.28, 0.90, 7.36), tableL)),
            (22.95, P(0.30, 0.02, v(-0.28, 0.90, 7.34), tableL)), (23.35, P(0.28, 0.05, onR, tableL)),
            (23.6, P(0.28, 0.05, onR, tableL))]
    return PoseTrack(keys)(t)


def paper_z(t):
    if t <= T_SLIDE0:
        if t < 21.45:
            return 7.42
        return 7.42 + (PAPER_Z0 - 7.42) * ramp(t, 21.45, T_SLIDE0)
    if t >= T_SLIDE1:
        return PAPER_Z1
    tau, T = t - T_SLIDE0, T_SLIDE1 - T_SLIDE0
    v0 = 2 * (PAPER_Z0 - PAPER_Z1) / T
    return PAPER_Z0 - (v0 * tau - 0.5 * (v0 / T) * tau * tau)


def contract(ctx, cam, t, signed=0.0, lines=True):
    z = paper_z(t)
    ang = 0.12 * ramp(t, T_SLIDE0, T_SLIDE1)
    c = v(-0.02, 0.776, z)
    e1, e2 = v(math.cos(ang), 0, -math.sin(ang)), v(math.sin(ang), 0, math.cos(ang))
    S.poly(ctx, cam, [c - e1 * 0.15 - e2 * 0.20, c + e1 * 0.15 - e2 * 0.20, c + e1 * 0.15 + e2 * 0.20,
                      c - e1 * 0.15 + e2 * 0.20], (0.99, 0.99, 0.97), LINE, 1.4)
    for k in range(4):
        S.seg(ctx, cam, c - e1 * 0.10 + e2 * (0.12 - k * 0.07) + v(0, 0.002, 0),
              c + e1 * 0.10 + e2 * (0.12 - k * 0.07) + v(0, 0.002, 0), (0.6, 0.6, 0.62), 1.4)
    if signed > 0:
        a = c - e1 * 0.08 - e2 * 0.14 + v(0, 0.003, 0)
        pts = [a + e1 * (0.13 * u * signed) + e2 * (0.012 * math.sin(u * 14)) for u in np.linspace(0, 1, 14)]
        ctx.new_path()
        ctx.move_to(*cam.px(pts[0]))
        for p in pts[1:]:
            ctx.line_to(*cam.px(p))
        ctx.set_source_rgb(0.12, 0.25, 0.70)
        ctx.set_line_width(2.2)
        ctx.stroke()
    # rasto a deslizar
    sp = (paper_z(t - 0.03) - paper_z(t)) / 0.03
    if sp > 1.0:
        a = min(1.0, sp / 6)
        for dx in (-0.12, 0.0, 0.12):
            S.seg(ctx, cam, c + v(dx, 0.01, 0.25), c + v(dx, 0.01, 0.25 + 0.08 * sp), (1, 1, 1), 3, alpha=0.8 * a)
    return c, e1, e2


def pen_on(ctx, cam, p, d):
    S.seg(ctx, cam, p, p + d * 0.13, LINE, 5)
    S.seg(ctx, cam, p, p + d * 0.13, (0.10, 0.10, 0.12), 3)


def head_chair(ctx, cam, t, draw_person):
    """Cadeira da cabeceira + o dono, pela ordem certa: o encosto à frente dele quando está de costas."""
    yaw = chair_yaw(t)
    q = ent_pose(t)
    J = D.solve(norm_pose(q))
    bc = S.office_chair(ctx, cam, 0.0, CHAIR_Z, yaw, col=(0.10, 0.10, 0.12), back_h=1.0, parts=("base", "seat"))
    back_front = cam.depth(bc) < cam.depth(J["chest"])
    if not back_front:
        S.office_chair(ctx, cam, 0.0, CHAIR_Z, yaw, col=(0.10, 0.10, 0.12), back_h=1.0, parts=("back",))
    draw_person(q)
    if back_front:
        S.office_chair(ctx, cam, 0.0, CHAIR_Z, yaw, col=(0.10, 0.10, 0.12), back_h=1.0, parts=("back",))
    return q, J


S7_CAM = CamTrack([(19.0, v(0.42, 1.86, -1.25), v(-0.05, 0.98, 6.5), 54.0),
                   (20.55, v(0.36, 1.80, -0.80), v(-0.02, 1.00, 7.0), 52.0)])


def doc_seated(t):
    """O médico sentado na ponta da mesa: nervoso (perna a tremer, olha à volta), mãos no colo -> assina."""
    q = sit(0.0, 0.65, 0.0, seat=0.48, lean=0.20, head=0.25, knee=0.46)
    jig = 0.022 * max(0.0, math.sin(2 * PI * 4.3 * t)) * (1 - ramp(t, 20.4, 20.6))
    q["footR"] = q["footR"] + v(0, jig, 0)
    hy = Curve([(19.0, -0.15), (19.6, 0.22), (20.1, -0.08), (20.55, 0.0), (DROP, 0.0), (21.3, 0.0)])(t)
    head = Curve([(19.0, 0.25), (20.55, 0.18), (DROP, 0.10), (21.12, -0.20), (21.6, 0.05), (22.4, 0.20),
                  (22.8, 0.45), (23.6, 0.45)])(t)
    lean = Curve([(19.0, 0.20), (DROP, 0.12), (21.12, 0.02), (21.6, 0.10), (22.55, 0.12), (22.85, 0.36),
                  (23.6, 0.34)])(t)
    q["head_yaw"], q["head"], q["lean"] = hy, head, lean
    rub = 0.015 * math.sin(7 * t) * (1 - ramp(t, 20.5, 20.7))
    lapR, lapL = v(0.07 + rub, 0.64, 1.02), v(-0.07 - rub, 0.64, 1.02)
    sign = v(0.06, 0.80, PAPER_Z1 - 0.05)
    k = ramp(t, 22.62, 22.92)
    wr = ramp(t, 22.95, 23.0) * (1 - ramp(t, 23.45, 23.5))
    q["handR"] = lapR + (sign - lapR) * k + v(0.02 * math.sin(14 * t), 0.004 * (1 + math.sin(28 * t)), 0.01 *
                                               math.cos(14 * t)) * wr
    q["handL"] = lapL + (v(-0.18, 0.79, 1.28) - lapL) * ramp(t, 22.70, 23.0)
    return q


def shot7(t):
    surf, ctx = new_surface()
    cam = S7_CAM(t)
    boardroom(ctx, cam)
    head_chair(ctx, cam, t, lambda q: fig(ctx, cam, "ent", q, ENT_SUIT))
    side_chairs(ctx, cam)
    table_long(ctx, cam)
    contract(ctx, cam, t)
    S.box(ctx, cam, 0.10, 0.50, 0.77, 0.86, 1.55, 1.85, (0.30, 0.20, 0.12), lw=1.4)
    S.office_chair(ctx, cam, 0.0, 0.55, 0.0, col=(0.14, 0.14, 0.16), back_h=0.62, parts=("base", "seat"))
    fig(ctx, cam, "doc", doc_seated(t), DOC_SUIT)
    S.office_chair(ctx, cam, 0.0, 0.55, 0.0, col=(0.14, 0.14, 0.16), back_h=0.62, parts=("back",))
    S.light_mul(ctx, W, H, [(900, 900, 1100, (0.15, 0.14, 0.10), 1.0)], (0.90, 0.90, 0.92))
    S.vignette(ctx, W, H, 0.35)
    return surf


S8_CAM = CamTrack([(20.55, v(0.52, 1.72, -1.32), v(-0.02, 1.05, 8.0), 34.0),
                   (DROP, v(0.52, 1.72, -1.32), v(-0.02, 1.08, 8.0), 31.0),
                   (21.25, v(0.51, 1.72, -1.31), v(-0.02, 1.12, 8.0), 23.0),    # aperta na cara dele
                   (21.5, v(0.51, 1.72, -1.31), v(-0.02, 1.10, 8.0), 24.0),
                   (21.85, v(0.50, 1.72, -1.30), v(-0.02, 1.02, 7.5), 34.0),
                   (22.45, v(0.80, 1.95, -0.95), v(-0.05, 0.86, 3.2), 44.0),     # sobe e passa para a direita:
                   (22.95, v(1.05, 2.05, -0.40), v(-0.05, 0.80, 1.9), 50.0),     # vê-se o braço dele a assinar
                   (23.6, v(1.08, 2.06, -0.32), v(-0.05, 0.80, 1.8), 50.0)])


def shot8(t):
    surf, ctx = new_surface()
    cam = S8_CAM(t)
    boardroom(ctx, cam)
    q = ent_pose(t)
    hands_up = min(q["handR"][1], q["handL"][1]) > 0.785 and t > DROP

    def draw_ent(qq):
        if t < 21.0:
            fig(ctx, cam, "ent", qq, ENT_SUIT)
        else:
            fig(ctx, cam, "ent", qq, ENT_SUIT, only="legs")
            fig(ctx, cam, "ent", qq, ENT_SUIT, only="body")
            if not hands_up:
                fig(ctx, cam, "ent", qq, ENT_SUIT, only="arms")
    head_chair(ctx, cam, t, draw_ent)
    side_chairs(ctx, cam, skip=((-1.05, 2.2), (1.05, 2.2)))
    table_long(ctx, cam)
    c, e1, e2 = contract(ctx, cam, t, signed=ramp(t, 22.98, 23.45))
    if t > 21.0 and hands_up:
        fig(ctx, cam, "ent", q, ENT_SUIT, only="arms")
    dq = doc_seated(t)
    Jd = D.solve(norm_pose(dq))
    # caneta: em cima do contrato (desliza com ele) -> na mão dele a assinar
    k = ramp(t, 22.82, 22.92)
    pen_rest = c + e1 * 0.17 + e2 * 0.02 + v(0, 0.006, 0)
    pen_hand = Jd["handR"] + v(0.01, -0.035, 0.02)
    pen_on(ctx, cam, pen_rest + (pen_hand - pen_rest) * k, r3d.norm(e2 * (1 - k) + v(0.2, 1.0, -0.5) * k))
    S.office_chair(ctx, cam, 0.0, 0.55, 0.0, col=(0.14, 0.14, 0.16), back_h=0.62, parts=("base", "seat"))
    fig(ctx, cam, "doc", dq, DOC_SUIT)
    S.office_chair(ctx, cam, 0.0, 0.55, 0.0, col=(0.14, 0.14, 0.16), back_h=0.62, parts=("back",))
    S.light_mul(ctx, W, H, [(540, 700, 900, (0.18, 0.16, 0.10), 1.0)], (0.88, 0.88, 0.90))
    S.vignette(ctx, W, H, 0.40)
    return surf


HS9 = v(0.0, 1.15, 2.05)


def _s9_track(x, yaw):
    base = stand(x, 2.05, yaw, lean=0.05, head=0.05)
    # encostados à borda da mesa (1,0 m de largura) e inclinados: o aperto fica ao alcance dos dois
    f, r = r3d.basis(yaw)
    k0 = with_(base)
    k0["handR"], k0["handL"] = hang(k0, "R"), hang(k0, "L")
    k1 = with_(base, lean=0.28)
    k1["handR"] = shoulder(k1, "R") + f * 0.30 + v(0, -0.25, 0)
    k1["handL"] = hang(k1, "L", fwd=0.05)
    k2 = with_(base, lean=0.50, head=-0.05)
    k2["handR"] = HS9 - f * 0.012
    k2["handL"] = hang(k2, "L", fwd=0.05)
    return PoseTrack([(23.6, k0), (23.9, k1), (T_FREEZE, k2)])


S9_TRACKS = [(_s9_track(-0.66, PI / 2), DOC_SUIT, "doc"), (_s9_track(0.66, -PI / 2), ENT_SUIT, "ent")]
S9_CAM = CamTrack([(23.6, v(0.0, 1.38, -1.05), v(0.0, 1.16, 4.0), 50.0),
                   (T_FREEZE, v(0.0, 1.38, -1.25), v(0.0, 1.16, 4.0), 50.0)])


def shot9(t, frozen_ok=True, cam=None, bob=None, tint=True):
    te = min(t, T_FREEZE) if frozen_ok else t
    surf, ctx = new_surface()
    cam = cam or S9_CAM(te)
    boardroom(ctx, cam)
    side_chairs(ctx, cam, skip=((-1.05, 2.2), (1.05, 2.2)))
    S.office_chair(ctx, cam, 0.0, CHAIR_Z, PI, col=(0.10, 0.10, 0.12), back_h=1.0)
    qs = [(tr(te), o, n) for tr, o, n in S9_TRACKS]
    if bob is not None:
        for q, o, n in qs:
            q["handR"] = q["handR"] + bob
    for q, o, n in qs:
        fig(ctx, cam, n, q, o, only="legs")
    table_long(ctx, cam)
    c = v(-0.02, 0.776, PAPER_Z1)
    S.poly(ctx, cam, [c + v(-0.15, 0, -0.2), c + v(0.15, 0, -0.2), c + v(0.15, 0, 0.2), c + v(-0.15, 0, 0.2)],
           (0.99, 0.99, 0.97), LINE, 1.2)
    S.seg(ctx, cam, c + v(-0.08, 0.002, -0.14), c + v(0.05, 0.002, -0.14), (0.12, 0.25, 0.7), 2)
    for q, o, n in qs:
        fig(ctx, cam, n, q, o, only="upper")
    S.light_mul(ctx, W, H, [(540, 800, 1000, (0.15, 0.14, 0.10), 1.0)], (0.90, 0.90, 0.92))
    S.vignette(ctx, W, H, 0.35)
    if tint and frozen_ok and t >= T_FREEZE:
        # imagem congelada: flash branco curto e cor um pouco lavada (como uma fotografia)
        fl = math.exp(-(t - T_FREEZE) / 0.07)
        ctx.set_source_rgba(1, 1, 1, 0.12 + 0.55 * fl)
        ctx.paint()
    return surf


# ================================================================ S10 · 24,7–28 s · vestiário
S10_T = (24.70, 28.00)
LOCK_HINGE = v(-0.01, 0.0, 2.745)
LOCK_W = 0.38


def locker_door_angle(t):
    return 1.9 * (1 - ramp(t, 26.30, 26.62))


def locker_handle(t):
    a = locker_door_angle(t)
    return LOCK_HINGE + v(math.cos(a), 0, -math.sin(a)) * (LOCK_W - 0.05) + v(0, 1.15, 0)


def _s10_track():
    x, z = 0.25, 2.22

    def P(yaw, t_lean=0.02, head=-0.10, hR=None, hL=None, lift=None):
        q = stand(x, z, yaw, lean=t_lean, head=head)
        if lift is not None:
            side, h = lift
            q["foot" + side] = q["foot" + side] + v(0, h, 0)
        f, r = r3d.basis(yaw)
        q["handR"] = hR(q, f, r) if hR else hang(q, "R")
        q["handL"] = hL(q, f, r) if hL else hang(q, "L")
        return q

    def lapR(q, f, r):              # cada mão na lapela do seu lado, cotovelos para fora
        return shoulder(q, "R") * 0.62 + shoulder(q, "L") * 0.38 + f * 0.15 + v(0, -0.12, 0)

    def lapR2(q, f, r):
        return shoulder(q, "R") * 0.62 + shoulder(q, "L") * 0.38 + f * 0.16 + v(0, -0.30, 0)

    def lapL(q, f, r):
        return shoulder(q, "L") * 0.62 + shoulder(q, "R") * 0.38 + f * 0.15 + v(0, -0.12, 0)

    def lapL2(q, f, r):
        return shoulder(q, "L") * 0.62 + shoulder(q, "R") * 0.38 + f * 0.16 + v(0, -0.30, 0)

    def reach(q, f, r):
        return v(0.22, 1.55, 2.92)

    def steth_hold(q, f, r):
        return shoulder(q, "R") + f * 0.25 + v(0, -0.28, 0)

    def neckR(q, f, r):
        return shoulder(q, "R") + f * 0.20 + v(0, 0.02, 0) - r * 0.06

    def neckL(q, f, r):
        return shoulder(q, "L") + f * 0.20 + v(0, 0.02, 0) + r * 0.06

    def door(tk):
        return lambda q, f, r: locker_handle(tk)
    Y0, Y1, Y2 = PI - 0.30, -0.25, PI - 0.15

    def front(q, f, r):
        return shoulder(q, "R") + f * 0.32 + v(0, -0.12, 0)
    keys = [(24.70, P(Y0, hR=lapR, hL=lapL)), (25.00, P(Y0, hR=lapR2, hL=lapL2, head=0.05)),
            (25.25, P(Y0, hR=lapR, hL=lapL, head=-0.05)), (25.45, P(Y0, hR=lapR2, hL=lapL2, head=0.10)),
            (25.80, P((Y0 + Y1) / 2, head=0.0, hR=front, lift=("L", 0.06))), (26.05, P(Y1, head=0.05, hR=reach)),
            (26.18, P(Y1, head=0.05, hR=reach, t_lean=0.06)),
            (26.30, P(Y1, head=0.10, hR=lambda q, f, r: (reach(q, f, r) + steth_hold(q, f, r)) / 2, hL=door(26.30),
                      t_lean=0.20)),
            (26.62, P(Y1, head=0.05, hR=steth_hold, hL=door(26.62), t_lean=0.20)),
            (26.92, P((Y1 + Y2) / 2 + 0.0, head=0.0, hR=steth_hold, lift=("R", 0.06))),
            (27.15, P(Y2, head=-0.08, hR=neckR, hL=neckL)), (27.40, P(Y2, head=-0.10))]
    return PoseTrack(keys), (x, z, Y2)


S10_DOC, (S10_X, S10_Z, S10_Y2) = _s10_track()
S10_WALK = Walk([(26.0, S10_X, S10_Z), (27.55, S10_X, S10_Z), (28.6, 0.0, 1.05)],
                [(26.0, S10_Y2), (27.55, S10_Y2), (28.6, PI + 0.22)], stride=0.62, t_start=27.55)


def _s10_full():
    keys = [(t_, S10_DOC(t_)) for t_ in S10_DOC.ts if t_ < 27.39]
    w0 = with_(S10_WALK.pose(27.55, head=-0.10))
    k4 = S10_DOC(27.40)
    mid = pmix(k4, w0, 0.5)
    for side in ("L", "R"):
        if float(np.linalg.norm(w0["foot" + side] - k4["foot" + side])) > 0.05:
            mid["foot" + side] = mid["foot" + side] + v(0, 0.07, 0)
    return PoseTrack(keys + [(27.40, k4), (27.48, mid), (27.55, w0)])


S10_FULL = _s10_full()


def shot10(t):
    surf, ctx = new_surface()
    zc = -1.55 + 0.25 * ramp(t, 24.7, 27.5) - 0.75 * ramp(t, 27.5, 28.2)
    cam = S.look(v(0.40, 1.42, zc), v(-0.05, 1.10, 2.6), fov=50)
    S.room(ctx, cam, -2.6, 2.6, -3.0, 3.2, 2.8, (0.86, 0.90, 0.92), (0.62, 0.66, 0.70), ceil=(0.94, 0.95, 0.96))
    S.tiles(ctx, cam, -2.6, 2.6, -3.0, 3.2, step=0.4, a=0.10)
    S.wall_tiles(ctx, cam, ("z", 3.2), -2.6, 2.6, 0, 2.8, step=0.3, a=0.06)
    S.lockers(ctx, cam, ("z", 3.2), -2.55, 12, open_i=6)
    S.seg(ctx, cam, v(0.0, 1.75, 2.95), v(0.36, 1.75, 2.95), (0.8, 0.8, 0.8), 3)
    S.poly(ctx, cam, [v(0.05, 1.70, 2.94), v(0.33, 1.70, 2.94), v(0.30, 1.05, 2.94), v(0.08, 1.05, 2.94)],
           (0.26, 0.36, 0.58), LINE, 1.2)
    if t < 26.20:     # estetoscópio pendurado no cacifo até ele o tirar
        S.seg(ctx, cam, v(0.22, 1.58, 2.90), v(0.22, 1.40, 2.90), (0.30, 0.32, 0.36), 4)
    # porta do cacifo (dobradiça à esquerda)
    a = locker_door_angle(t)
    d = v(math.cos(a), 0, -math.sin(a))
    p0, p1 = LOCK_HINGE + v(0, 0.14, 0), LOCK_HINGE + d * LOCK_W + v(0, 0.14, 0)
    door_pts = [p0, p1, p1 + v(0, 1.82, 0), p0 + v(0, 1.82, 0)]
    S.lockers(ctx, cam, ("x", -2.6), -2.0, 10, col=(0.42, 0.55, 0.68))

    def bench(c):
        S.bench(c, cam, -2.2, -0.75, 1.25, 1.6)
        S.box(c, cam, -1.45, -0.95, 0.45, 0.70, 1.28, 1.55, D.BLUE, lw=1.4)       # saco azul em cima do banco
    if t < 27.55:
        q = S10_FULL(t)
    else:
        q = S10_WALK.pose(t, head=-0.10)
    x, z = (S10_X, S10_Z) if t < 27.55 else S10_WALK.pos(t)
    door_in_front = cam.depth((p0 + p1) / 2 + v(0, 0.9, 0)) < cam.depth(v(x, 1.2, z))
    bench_in_front = cam.depth(v(-1.45, 0.4, 1.42)) < cam.depth(v(x, 0.4, z))
    if not bench_in_front:
        bench(ctx)
    if not door_in_front:
        S.poly(ctx, cam, door_pts, (0.42, 0.55, 0.68), LINE, 1.4)
    shadow_at(ctx, cam, x, z)
    st = ramp(t, 27.00, 27.15)
    outfit = dict(DOC_COAT_TIE, steth=st if st > 0 else False)
    J = D.solve(norm_pose(q))

    def held(c):
        if 26.18 < t < 27.15:           # estetoscópio na mão
            hp = J["handR"] + v(0, -0.05, 0)
            x2, y2 = cam.px(hp)
            sc = cam.scale(hp)
            c.save()
            c.translate(x2, y2)
            c.scale(1, 0.6)
            c.arc(0, 0, 0.06 * sc, 0, 2 * PI)
            c.restore()
            c.set_source_rgba(0.30, 0.32, 0.36, 1 - st)
            c.set_line_width(max(2, 0.012 * sc))
            c.stroke()
    J = fig(ctx, cam, "doc", q, outfit, before=held)
    if r3d.norm(cam.pos - J["chest"]).dot(J["f"]) > 0.2:
        bp = J["chest"] + J["f"] * 0.12 + J["r"] * 0.06 - J["tu"] * 0.06
        S.obox(ctx, cam, bp, (J["r"], J["tu"], J["f"]), (0.035, 0.05, 0.004), D.BLUE)
    if door_in_front:
        S.poly(ctx, cam, door_pts, (0.42, 0.55, 0.68), LINE, 1.4)
    if bench_in_front:
        bench(ctx)
    S.light_mul(ctx, W, H, [(540, 400, 1100, (0.12, 0.12, 0.12), 1.0)], (0.92, 0.94, 0.95))
    S.vignette(ctx, W, H, 0.30)
    return surf


# ================================================================ S11 · 28–33,9 s · sai ao telemóvel, faróis
S11_T = (28.00, 33.95)
T_CUT_B = 30.90
T_WHITE = 33.95
S11_WALK = Walk([(27.6, -0.85, 18.6), (28.25, -0.85, 17.55), (30.9, 0.20, 13.30), (33.0, 0.36, 9.95),
                 (33.4, 0.40, 9.45), (33.95, 0.41, 9.25)],
                [(27.6, PI), (28.6, PI), (29.6, PI - 0.25), (33.95, PI - 0.03)], stride=0.62)


def car_x(t):
    return -2.6 - 9.0 * (T_WHITE - t)       # frente do carro (x), a 9 m/s pela faixa de cá


def siren(t):
    k = math.floor((t - B0) / PER)
    a = math.exp(-(t - B(k)) / 0.22)
    return (0.25 + 0.75 * a, 0.25) if k % 2 == 0 else (0.25, 0.25 + 0.75 * a)


def ent_phone_pose(t):
    q = S11_WALK.pose(t, head=0.10)
    f, r = r3d.basis(q["yaw"])
    J0 = D.solve(norm_pose(q))
    ear = J0["head"] + r * 0.16 + v(0, -0.10, 0) + f * 0.07
    front = shoulder(q, "R") + f * 0.28 + v(0, -0.22, 0) - r * 0.10
    k = ramp(t, 30.30, 30.75)
    q["handR"] = ear + (front - ear) * k + f * (0.16 * math.sin(PI * k))      # arco pela frente
    q["head"] = 0.10 + 0.32 * k - 0.30 * ramp(t, 33.30, 33.55)
    q["head_yaw"] = 0.95 * ramp(t, 33.30, 33.55)
    sh = ramp(t, 33.50, 33.80)
    q["handL"] = q["handL"] + (shoulder(q, "L") + f * 0.25 + v(0, 0.22, 0) - r * 0.15 - q["handL"]) * sh
    return q, k


def shot11(t):
    surf, ctx = new_surface()
    if t < T_CUT_B:
        cam = S.look(lerpv(v(-3.4, 1.70, -2.6), v(-3.1, 1.62, -1.6), ramp(t, 28.0, T_CUT_B)),
                     lerpv(v(0.4, 6.2, 20.0), v(0.3, 4.2, 18.0), ramp(t, 28.0, T_CUT_B)), fov=62)
    else:
        cam = S.look(lerpv(v(-1.5, 1.10, 4.6), v(-1.35, 1.05, 5.2), ramp(t, T_CUT_B, T_WHITE)), v(0.3, 2.9, 16.0),
                     fov=66)
    hospital_ext(ctx, cam, dusk=True, t=t, door=ramp(t, 27.95, 28.35) * (1 - ramp(t, 29.0, 29.4)), siren=siren(t))
    # carro que vem pela faixa de cá (só se vê a partir de ~33 s)
    cx = car_x(t)
    if cx > -40:
        S.car(ctx, cam, cx - 4.3, 7.6, col=(0.20, 0.22, 0.26), facing=+1)
    q, k = ent_phone_pose(t)
    f, r = r3d.basis(q["yaw"])
    x, z = S11_WALK.pos(t)
    shadow_at(ctx, cam, x, z, 0.32, 0.32)
    J = D.solve(norm_pose(q))
    pu = r3d.norm(v(0, 1, 0) * (1 - k) + (v(0, 0.75, 0) + f * 0.65) * k)
    side = r3d.norm(f * (1 - k) + r * k)
    pn = r3d.norm(np.cross(side, pu))
    ph = J["handR"] + v(0, 0.04, 0) * k + f * 0.02 * k
    fig(ctx, cam, "ent", q, ENT_SUIT, look=r3d.norm(v(0, -1, 0) + f * 0.5) if k > 0.5 else None,
        before=lambda c: S.obox(c, cam, ph, (side, pu, pn), (0.040, 0.075, 0.006), (0.08, 0.08, 0.10)))
    if k > 0.3:
        sx, sy = cam.px(ph)
        S.glow(ctx, sx, sy, 40, (0.6, 0.8, 1.0), 0.45 * k)
    S.light_mul(ctx, W, H, [(160, 1500, 900, (0.35, 0.30, 0.20), 1.0)], (0.80, 0.66, 0.74))
    # faróis: o carro vem pela esquerda (fora do quadro); a luz entra pela borda, a sombra dele estica-se para a direita
    # na estrada e a imagem fica branca até ao corte para negro (não se vê o embate)
    li = ramp(t, 32.95, 33.60)
    if li > 0:
        fx, fy = cam.px(v(x, 0.0, z))
        sh = 0.45 * li
        ctx.save()
        ctx.translate(fx, fy)
        g = cairo.LinearGradient(0, 0, 420 + 300 * li, 0)
        g.add_color_stop_rgba(0, 0, 0, 0, sh)
        g.add_color_stop_rgba(1, 0, 0, 0, 0)
        ctx.scale(1, 0.12)
        ctx.rectangle(0, -60, 420 + 300 * li, 120)
        ctx.set_source(g)
        ctx.fill()
        ctx.restore()
        for zz in (7.95, 9.05):
            hx, hy = cam.px(v(cx, 0.65, zz)) if cam.depth(v(cx, 0.65, zz)) > 0.3 else (-400.0, fy)
            hx = max(hx, -140.0)
            hy = min(max(hy, fy - 260), fy + 120)
            S.glow(ctx, hx, hy, 420 + 700 * li, (1.0, 0.96, 0.85), 0.75 * li)
            S.glow(ctx, hx, hy, 120 + 160 * li, (1.0, 1.0, 1.0), li)
        g = cairo.LinearGradient(0, 0, W, 0)
        g.add_color_stop_rgba(0, 1, 0.98, 0.92, 0.55 * li)
        g.add_color_stop_rgba(0.75, 1, 0.98, 0.92, 0.0)
        ctx.set_source(g)
        ctx.paint()
        # o lado esquerdo dele iluminado
        bx, by = cam.px(v(x, 1.1, z))
        S.glow(ctx, bx - 30, by, 160, (1.0, 0.95, 0.85), 0.35 * li, sq=1.8)
    S.vignette(ctx, W, H, 0.30)
    wo = ramp(t, 33.50, 33.92) ** 1.5
    if wo > 0:
        ctx.set_source_rgba(1, 1, 0.98, wo)
        ctx.paint()
    return surf


# ================================================================ S12 · 33,95–35 s · negro + monitor
S12_T = (33.95, 35.00)
ECG_T0, ECG_PER = 34.36, 0.80          # primeiro bip e intervalo (75 bpm)


def shot12(t):
    surf, ctx = new_surface()
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    a = ramp(t, 34.10, 34.30)
    if a > 0:
        x0, w = 300, 480
        sweep = clamp((t - 34.10) / 1.6)
        ctx.save()
        ctx.rectangle(x0 - 4, 0, w * sweep + 4, H)
        ctx.clip()
        ctx.new_path()
        # o pico R passa no instante do bip
        S.ecg_path(ctx, x0, 960, w, 70, phase=(0.45 - (ECG_T0 - 34.10) / 1.6 * 2) % 1.0, beats=2)
        ctx.set_source_rgba(0.25, 1.0, 0.45, 0.85 * a)
        ctx.set_line_width(4)
        ctx.stroke()
        ctx.restore()
        S.glow(ctx, x0 + w * sweep, 960, 60, (0.2, 1.0, 0.4), 0.6 * a)
    return surf


# ================================================================ S13 · 35–39,36 s · quarto de hospital
S13_T = (35.00, 37.15)
S13B_T = (37.15, DUR + 0.1)      # aperto no hospital -> funde com o da sala de reuniões e acaba lá
T_MASK0, T_MASK1 = 36.25, 36.60
T_WIDE = 36.62
T_SHAKE = 37.70
HS13 = v(-0.56, 1.18, 2.15)
DISS = (38.00, 38.35)            # fusão hospital -> sala de reuniões (as mãos no mesmo ponto do ecrã)


def shake_bob(t):
    """Abanar do aperto de mão (igual nas duas cenas, para a fusão não saltar)."""
    return v(0, 0.025 * math.sin(2 * PI * 2.2 * (t - T_SHAKE)) * bump(t, T_SHAKE, T_SHAKE + 0.1, 38.95, 39.25), 0)


def patient_pose(t, top):
    reach = ramp(t, 37.20, T_SHAKE)
    q = dict(pel=v(0.0, top + 0.10, 2.55), yaw=PI - 0.35 * reach, lean=-0.62 + 0.20 * reach, roll=0.0,
             head=0.35 - 0.10 * ramp(t, 35.6, 36.0) - 0.08 * ramp(t, T_WIDE, T_WIDE + 0.15) + 0.10 * reach)
    q["head_yaw"] = -0.30 * ramp(t, 35.85, 36.25) + 0.10 * reach
    for side, sg in (("R", 1), ("L", -1)):
        q["foot" + side] = v(0.11 * sg * -1, top + 0.06, 1.72)      # pernas esticadas debaixo do cobertor
        q["knee_t" + side] = v(0.11 * sg * -1, top + 0.40, 2.1)
    rest = v(-0.22, top + 0.34, 2.20)
    bobv = shake_bob(t)
    q["handR"] = rest + (HS13 + v(0.012, 0, 0) - rest) * reach + bobv
    q["handL"] = v(0.10, top + 0.30, 2.10)
    return q


def doctor13_pose(t):
    q = stand(-1.00, 2.75, PI / 2 + 0.35, lean=0.08, head=0.12)
    f, r = r3d.basis(q["yaw"])
    q["lean"] = 0.08 + 0.12 * ramp(t, 37.25, T_SHAKE)
    q["handL"] = shoulder(q, "L") + v(0, -0.55, 0) + f * 0.05
    J = D.solve(norm_pose(q))
    chin = J["head"] + J["hf"] * 0.10 + v(0, -0.08, 0) + r * 0.06
    low = J["head"] + J["hf"] * 0.08 + v(0, -0.24, 0) + r * 0.13
    side = hang(q, "R")
    k1 = ramp(t, 36.0, T_MASK0)
    k2 = ramp(t, T_MASK0, T_MASK1)
    k3 = ramp(t, 36.80, 37.10)
    hr = swing(q, "R", side, chin, k1, ctrl=0.40)
    hr = hr + (low - hr) * k2
    if k3 > 0:
        hr = swing(q, "R", low, side, k3, ctrl=0.35)
    reach = ramp(t, 37.25, T_SHAKE)
    bobv = shake_bob(t)
    q["handR"] = hr + (HS13 - v(0.012, 0, 0) - hr) * reach + bobv
    return q, k2


def hosp_room_anim(cam, t):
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
    S.monitor(ctx, cam, v(0.85, 1.60, 3.10), 0.75, phase=(0.45 - (t - ECG_T0) / ECG_PER * 1.0 / 3 * 3) % 1.0)
    bag_bottom = S.iv_stand(ctx, cam, 0.90, 2.35)
    S.hosp_bed(ctx, cam, -0.48, 0.48, 1.0, 3.35, parts=("frame",))
    top, (hz, ytop, ztop) = S.hosp_bed(ctx, cam, -0.48, 0.48, 1.0, 3.35, raise_head=0.95, parts=("mattress",))
    S.box(ctx, cam, -0.30, 0.30, ytop - 0.12, ytop + 0.02, ztop - 0.25, ztop + 0.05, (0.99, 0.99, 0.99), lw=1.2)
    q = patient_pose(t, top)
    q2, mk = doctor13_pose(t)
    J = D.solve(norm_pose(q))
    J2 = D.solve(norm_pose(q2))
    eyes = "closed" if t < 35.58 else ("wide" if t > T_WIDE and t < 37.35 else "open")
    look_ent = r3d.norm(r3d.norm(J2["head"] - J["head"]) + r3d.norm(cam.pos - J["head"]) * 0.8)
    fig(ctx, cam, "ent", q, ENT_GOWN, eyes=eyes, look=look_ent if t > 35.9 else None)
    S.box(ctx, cam, -0.47, 0.47, top - 0.02, top + 0.26, 1.02, 2.62, (0.62, 0.78, 0.90), lw=1.6)
    tip = J["elbL"] * 0.3 + J["handL"] * 0.7
    ctx.move_to(*cam.px(bag_bottom))
    ctx.curve_to(*cam.px(bag_bottom + v(-0.1, -0.6, 0)), *cam.px(tip + v(0.3, 0.1, 0)), *cam.px(tip))
    ctx.set_source_rgba(0.85, 0.92, 0.98, 0.9)
    ctx.set_line_width(2.5)
    ctx.stroke()
    fig(ctx, cam, "ent", q, ENT_GOWN, only="arms")
    fig(ctx, cam, "doc", q2, dict(DOC_COAT_TIE, mask=mk), look=r3d.norm(J["head"] - J2["head"]))
    if T_WIDE < t < 37.3:
        a = ramp(t, T_WIDE, T_WIDE + 0.08) * (1 - ramp(t, 37.0, 37.2))
        s = 0.7 + 0.3 * ramp(t, T_WIDE, T_WIDE + 0.12)
        hc = J["head"] + v(0, r3d.HEAD_R * 1.3, 0)
        x, y = cam.px(hc)
        sc = cam.scale(hc) * 0.1 * s
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ang in (-0.5, 0.0, 0.5):
            ctx.move_to(x + math.sin(ang) * sc * 0.6, y - math.cos(ang) * sc * 0.6)
            ctx.line_to(x + math.sin(ang) * sc * 1.3, y - math.cos(ang) * sc * 1.3)
        ctx.set_source_rgba(*LINE, a)
        ctx.set_line_width(max(2.5, sc * 0.12))
        ctx.stroke()
    sx, sy = cam.px(v(1.6, 1.6, 3.4))
    S.light_mul(ctx, W, H, [(sx, sy, 1200, (0.20, 0.16, 0.06), 1.0)], (0.88, 0.89, 0.90))
    S.glow(ctx, sx, sy, 500, (1.0, 0.85, 0.55), 0.20)
    S.vignette(ctx, W, H, 0.30)
    return surf


S13_CAM = CamTrack([(35.0, v(-0.15, 1.55, -1.95), v(-0.40, 1.22, 2.6), 46.0),
                    (37.15, v(-0.20, 1.50, -1.50), v(-0.42, 1.24, 2.6), 46.0)])
S13B_CAM = CamTrack([(37.15, v(-0.45, 1.32, -0.85), v(-0.48, 1.20, 2.4), 44.0),
                     (DISS[1], v(-0.45, 1.31, -0.62), v(-0.48, 1.20, 2.4), 44.0)])


def _matched_board_cam(push=0.0):
    """Câmara da sala de reuniões com as mãos do aperto (HS9) no MESMO ponto do ecrã e do mesmo tamanho que as do
    hospital (HS13) no início da fusão; push (0..1) aproxima na direção das mãos. Devolve (posição, alvo, campo)."""
    ch = S13B_CAM(DISS[0])
    px, py = ch.px(HS13)
    depth = ch.focal / ch.scale(HS13)
    fwd = r3d.norm(v(0.0, 1.16, 4.0) - v(0.0, 1.38, -1.25))        # a mesma direção do plano 9
    rgt = r3d.norm(np.cross(v(0, 1, 0), fwd))
    up = np.cross(fwd, rgt)
    d = depth * (1 - 0.14 * push)
    pos = HS9 - fwd * d
    pos = pos - rgt * ((px - W / 2) * d / ch.focal) + up * ((py - H / 2) * d / ch.focal)
    return pos, pos + fwd * 5.0, 44.0


_BOARD_A = _matched_board_cam(0.0)
_BOARD_B = (v(0.0, 2.10, -1.85), v(0.0, 1.30, 4.0), 50.0)       # mais alto: o logótipo fica por cima dos dois


def board_end_cam(t):
    """Depois da fusão a câmara recua devagar até ver os dois inteiros com o logótipo entre eles (o final respira)."""
    k = ramp(t, DISS[1] - 0.05, DUR - 0.10)
    pa, ga, fa = _BOARD_A
    pb, gb, fb = _BOARD_B
    return S.look(lerpv(pa, pb, k), lerpv(ga, gb, k), fov=fa + (fb - fa) * k)


def shot13(t):
    return hosp_room_anim(S13_CAM(t), t)


def shot13b(t):
    """Aperto de mão no hospital -> funde (0,35 s) com o aperto da sala de reuniões e o vídeo acaba lá."""
    if t < DISS[0]:
        return hosp_room_anim(S13B_CAM(t), t)
    board = shot9(T_FREEZE, cam=board_end_cam(t), bob=shake_bob(t), tint=False)
    if t >= DISS[1]:
        return board
    hosp = hosp_room_anim(S13B_CAM(t), t)
    k = ramp(t, DISS[0], DISS[1])
    ctx = cairo.Context(hosp)
    ctx.set_source_surface(board, 0, 0)
    ctx.paint_with_alpha(k)
    g = 0.30 * math.sin(PI * k)                      # brilho suave a meio da fusão (memória)
    if g > 0:
        ctx.set_source_rgba(1, 0.98, 0.94, g)
        ctx.paint()
    return hosp


# ================================================================ montagem
SHOTS = [(S1_T, shot1), (S2_T, shot2), (S3_T, shot3), (S3B_T, shot3b), (S4_T, shot4), (S4B_T, shot4b),
         (S5_T, shot5), (S6_T, shot6), (S7_T, shot7), (S8_T, shot8), (S9_T, shot9), (S10_T, shot10),
         (S11_T, shot11), (S12_T, shot12), (S13_T, shot13), (S13B_T, shot13b)]
CUTS = [a for (a, b), _ in SHOTS] + [T_CUT_B, DISS[0], DISS[1]]


def shot_at(t):
    for (a, b), fn in SHOTS:
        if a <= t < b:
            return (a, b), fn
    return SHOTS[-1]


def punch(t):
    """Zoom-murro ao ritmo: quase nada antes do drop, forte no drop, médio depois; nada no congelado nem no negro."""
    if t < 0.2 or (17.0 <= t < DROP) or (T_FREEZE <= t < S10_T[0]) or (32.9 <= t < 35.55) or \
            (DISS[0] <= t < DISS[1]):
        return 1.0
    k = math.floor((t - B0) / PER)
    tb = B(k)
    if abs(tb - DROP) < 0.02:
        amp = 0.040
    elif abs(tb - S10_T[0]) < 0.06:
        amp = 0.022
    elif t > DROP:
        amp = 0.011
    else:
        amp = 0.004
    return 1.0 + amp * math.exp(-(t - tb) / 0.12)


def render_frame(t):
    CUR_T[0] = t
    _, fn = shot_at(t)
    surf = fn(t)
    z = punch(t)
    if DROP <= t < DROP + 0.12:            # flash curto no drop
        ctx = cairo.Context(surf)
        ctx.set_source_rgba(1, 1, 1, 0.45 * math.exp(-(t - DROP) / 0.04))
        ctx.paint()
    if z > 1.0005:
        out, c = new_surface()
        c.translate(W / 2, H / 2)
        c.scale(z, z)
        c.translate(-W / 2, -H / 2)
        c.set_source_surface(surf, 0, 0)
        c.paint()
        return out
    return surf


# ---------------------------------------------------------------- som (efeitos mínimos, volumes baixos)
def make_sfx(path):
    from lib import sfx
    SR = sfx.SR
    mix = sfx.Mix(DUR + 0.3)
    rng = np.random.default_rng(25)
    n = int((DUR + 0.3) * SR)
    tt = np.arange(n) / SR

    def noise(dur):
        return rng.standard_normal(int(round(dur * SR))).astype(np.float32)

    def env(m, a, d):
        m = int(round(m)) if not isinstance(m, int) else m
        x = np.arange(m) / SR
        return (np.minimum(1, x / max(a, 1e-4)) * np.exp(-x / d)).astype(np.float32)
    # papel (as duas cartas) e amarrotar
    rustle = sfx._band(noise(0.35), 1500, 7000, 2) * env(int(0.35 * SR), 0.02, 0.10)
    mix.add(rustle, 0.03, gain_db=-24)
    cr = np.zeros(int(0.35 * SR), np.float32)
    for i in rng.integers(0, len(cr) - 800, 26):
        L = int(rng.uniform(0.004, 0.015) * SR)
        cr[i:i + L] += rng.standard_normal(L).astype(np.float32) * np.exp(-np.arange(L) / (L / 3)) * \
            rng.uniform(0.3, 1)
    mix.add(sfx._band(cr, 800, 6000, 2), 0.93, gain_db=-20, pan=0.2)
    # chuva na garagem (só a metade de baixo do plano 3)
    rain = sfx._band(rng.standard_normal(n).astype(np.float32), 1500, 9000, 2) * 0.7 + \
        sfx._band(rng.standard_normal(n).astype(np.float32), 300, 1400, 2) * 0.35
    mix.add(rain * np.interp(tt, [5.98, 6.05, 7.95, 8.02], [0, 1, 1, 0]).astype(np.float32), 0.0, gain_db=-25)
    mix.add(sfx.thud(0.3, 140, seed=4), 9.62, gain_db=-24)                 # caixa pousada na mesa
    wh = sfx._band(noise(0.6), 500, 4000, 2) * np.sin(np.linspace(0, np.pi, int(0.6 * SR))).astype(np.float32)
    mix.add(wh, T_THROW - 0.05, gain_db=-24)                                # barretes atirados
    # cidade baixinha no exterior (enche o quase-silêncio da música)
    city = sfx._band(rng.standard_normal(n).astype(np.float32), 60, 500, 2)
    mix.add(city * np.interp(tt, [16.98, 17.1, 18.9, 19.02, 27.98, 28.1, 33.9, 33.95],
                             [0, 1, 1, 0, 0, 1, 1, 0]).astype(np.float32), 0.0, gain_db=-30)
    # cadeira: rangido + rodar -> impacto no drop
    sq = np.sin(2 * np.pi * np.cumsum(np.linspace(520, 380, int(0.3 * SR))) / SR).astype(np.float32)
    mix.add(sq * env(len(sq), 0.03, 0.12) * 0.6, 20.27, gain_db=-28)
    sw = sfx._band(noise(0.4), 300, 3000, 2) * np.linspace(0, 1, int(0.4 * SR)).astype(np.float32) ** 2
    mix.add(sw, DROP - 0.40, gain_db=-22)
    mix.add(sfx.boom(1.8, seed=2), DROP, gain_db=-11)
    # contrato a deslizar pela mesa
    m = int((T_SLIDE1 - T_SLIDE0) * SR)
    slide = sfx._band(rng.standard_normal(m).astype(np.float32), 1200, 6000, 2) * np.linspace(1, 0, m).astype(np.float32) ** 1.5
    mix.add(slide, T_SLIDE0, gain_db=-20)
    # caneta a assinar
    m = int(0.45 * SR)
    scr = sfx._band(rng.standard_normal(m).astype(np.float32), 2500, 8000, 2) * \
        (0.6 + 0.4 * np.sin(2 * np.pi * 7 * np.arange(m) / SR)).astype(np.float32)
    mix.add(scr, 23.0, gain_db=-28)
    # congelado: clique de câmara + pancada grave curta
    click = sfx._band(noise(0.05), 2000, 9000, 2) * env(int(0.05 * SR), 0.0005, 0.008)
    mix.add(click, T_FREEZE, gain_db=-16)
    mix.add(sfx.thud(0.4, 70, seed=9), T_FREEZE, gain_db=-18)
    # porta do cacifo a fechar
    clank = sfx.thud(0.3, 180, seed=7) + 0.4 * sfx._band(noise(0.3), 2000, 6000, 2) * env(int(0.3 * SR), 0.001, 0.03)
    mix.add(clank, 26.60, gain_db=-22)
    # porta automática do hospital
    mix.add(sfx._band(noise(0.5), 200, 2500, 2) * np.sin(np.linspace(0, np.pi, int(0.5 * SR))).astype(np.float32),
            27.98, gain_db=-28)
    # carro: motor a crescer, buzina, travagem -> silêncio no corte para negro
    m = int(1.0 * SR)
    eng = sfx._band(rng.standard_normal(m).astype(np.float32), 60, 700, 2) * np.linspace(0, 1, m).astype(np.float32) ** 2
    mix.add(eng, T_WHITE - 1.0, gain_db=-14)
    hm = int(0.42 * SR)
    th = np.arange(hm) / SR
    horn = (np.sign(np.sin(2 * np.pi * 415 * th)) + np.sign(np.sin(2 * np.pi * 349 * th))).astype(np.float32) * 0.5
    horn = sfx._band(horn, 200, 3000, 2) * env(hm, 0.01, 1.0)
    mix.add(horn, 33.42, gain_db=-17)
    m = int((T_WHITE - 33.58) * SR)
    sc = sfx._band(rng.standard_normal(m).astype(np.float32), 1800, 5000, 2) * np.linspace(0.3, 1, m).astype(np.float32)
    mix.add(sc, 33.58, gain_db=-18)
    buf = mix.buf
    i = int(T_WHITE * SR)
    buf[i:i + int(1.0 * SR)] *= 0.0                                           # silêncio no negro (só o bip)
    buf[i - int(0.006 * SR):i] *= np.linspace(1, 0, int(0.006 * SR))[:, None]
    # bip do monitor cardíaco (75 bpm) até ao fim
    bm = int(0.11 * SR)
    tb = np.arange(bm) / SR
    beep = (np.sin(2 * np.pi * 980 * tb) * np.minimum(1, tb / 0.004) * np.minimum(1, (0.11 - tb) / 0.01)).astype(np.float32)
    tk, k = ECG_T0, 0
    while tk < DISS[0]:
        mix.add(beep, tk, gain_db=-20 if k == 0 else -26)
        tk += ECG_PER
        k += 1
    mix.add(sfx._band(noise(0.6), 300, 4000, 2) * np.sin(np.linspace(0, np.pi, int(0.6 * SR))).astype(np.float32),
            DISS[0] - 0.1, gain_db=-27)
    sfx.write_wav(path, mix.render(peak_db=-3.0))


# ---------------------------------------------------------------- render / verificação
def render_range(args):
    import subprocess
    a, b, path = args
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "16", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(bytes(render_frame(f / FPS).get_data()))
    p.stdin.close()
    p.wait()
    return path


def check_range(args):
    """Corre os frames sem codificar e devolve as articulações de cada personagem (para medir saltos)."""
    global CHECK
    a, b = args
    CHECK = {}
    out = []
    for f in range(a, b):
        CHECK = {}
        render_frame(f / FPS)
        out.append((f, {k: [(j, e) for _, j, e in vals] for k, vals in CHECK.items()}))
    return out


def run_check(procs, a=0, b=None):
    from multiprocessing import Pool
    b = NF if b is None else b
    bounds = np.linspace(a, b, procs + 1).astype(int)
    with Pool(procs) as pool:
        parts = pool.map(check_range, [(int(bounds[i]), int(bounds[i + 1])) for i in range(procs)])
    frames = [x for p in parts for x in p]
    cut_frames = {int(math.ceil(c * FPS - 1e-6)) for c in CUTS}
    worst = []
    feet = []
    for (f0, d0), (f1, d1) in zip(frames[:-1], frames[1:]):
        if f1 in cut_frames:
            continue
        for name in d1:
            if name not in d0 or len(d0[name]) != len(d1[name]):
                continue
            for (j0, _), (j1, e1) in zip(d0[name], d1[name]):
                for k in j1:
                    dd = float(np.linalg.norm(j1[k] - j0[k]))
                    worst.append((dd, f1 / FPS, name, k))
                if e1 > 0.03:
                    feet.append((e1, f1 / FPS, name))
    worst.sort(reverse=True)
    print("maiores deslocamentos de uma articulação entre 2 frames (m), um por instante:")
    seen = set()
    shown = 0
    for dd, t, name, k in worst:
        key = (round(t, 2), name)
        if key in seen:
            continue
        seen.add(key)
        print(f"  {dd:.3f}  t={t:6.2f}  {name:8s} {k}")
        shown += 1
        if shown >= 30:
            break
    feet.sort(reverse=True)
    print("pés que não chegam ao alvo (erro do IK > 3 cm):", len(feet))
    for e, t, name in feet[:10]:
        print(f"  {e:.3f}  t={t:6.2f}  {name}")


def strip(t0, t1, path, step=1, cols=10, tw=216):
    from PIL import Image, ImageDraw
    fr = list(range(int(round(t0 * FPS)), int(round(t1 * FPS)) + 1, step))
    th = int(tw * H / W)
    rows = math.ceil(len(fr) / cols)
    Sh = Image.new("RGB", (cols * (tw + 4) + 4, rows * (th + 18) + 4), (18, 18, 18))
    d = ImageDraw.Draw(Sh)
    for i, f in enumerate(fr):
        a = np.ndarray((H, W, 4), np.uint8, render_frame(f / FPS).get_data())[..., [2, 1, 0]].copy()
        im = Image.fromarray(a).resize((tw, th), Image.LANCZOS)
        x, y = 4 + (i % cols) * (tw + 4), 4 + (i // cols) * (th + 18)
        Sh.paste(im, (x, y + 16))
        d.text((x, y + 2), f"{f / FPS:.2f}", fill=(230, 230, 230))
    Sh.save(path)
    print("tira:", path)



# ================================================================ storyboard (frames do próprio vídeo) e main
PLANS = [("1", 1.05, "0–2,5 s · quartos: as cartas"), ("2", 4.6, "2,5–6 s · anfiteatro / quarto à noite"),
         ("3", 6.6, "6–8 s · lab. de anatomia / garagem à chuva"), ("3b", 9.45, "8–10 s · adormece / volta a tentar"),
         ("4", 11.0, "10–12 s · corredor / assina (grua)"), ("4b", 12.8, "12–14 s · formatura / o prédio sobe"),
         ("5", 15.5, "14–17 s · de fato na rua / de costas à janela"), ("6", 18.6, "17–19 s · EXTERIOR DO HOSPITAL"),
         ("7", 20.0, "19–20,6 s · sala de reuniões: cadeira de costas"), ("8", 21.05, "20,97 s DROP · a cadeira roda"),
         ("8b", 22.2, "21,6–23,6 s · o contrato desliza, ele assina"), ("9", 24.4, "24,2–24,7 s · aperto congelado"),
         ("10", 26.8, "24,7–28 s · vestiário: bata e estetoscópio"), ("11", 29.2, "28–30,9 s · sai ao telemóvel"),
         ("11b", 33.3, "30,9–33,95 s · passadeira, faróis"), ("12", 34.4, "33,95–35 s · negro + bip"),
         ("13", 36.8, "35–37,15 s · tira a máscara: é ele"), ("13b", 37.85, "37,15–38 s · o aperto de mão no hospital"),
         ("14", 38.9, "38–39,36 s · funde com o aperto da sala de reuniões e acaba lá")]


def sheet(frames, cols=6):
    n = len(frames)
    rows = math.ceil(n / cols)
    tw, th = 300, 533
    pad, head = 14, 44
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
        ctx.set_font_size(20)
        ctx.set_source_rgb(1, 0.85, 0.3)
        ctx.move_to(cx, cy + 20)
        ctx.show_text(num)
        ctx.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(13)
        ctx.set_source_rgb(0.9, 0.9, 0.9)
        words, lines, cur = label.split(" "), [], ""
        for wd in words:
            if len(cur) + len(wd) + 1 > 38 and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        for li, txt in enumerate(lines[:2]):
            ctx.move_to(cx + 38, cy + 18 + 17 * li)
            ctx.show_text(txt)
    return surf


def encode_all(procs, a=0, b=None, tag=None):
    import subprocess
    from multiprocessing import Pool
    b = NF if b is None else b
    tag = tag or VER
    tmpd = os.path.join(OUT, "_025_tmp")
    os.makedirs(tmpd, exist_ok=True)
    bounds = np.linspace(a, b, procs + 1).astype(int)
    jobs = [(int(bounds[k]), int(bounds[k + 1]), os.path.join(tmpd, f"{tag}_seg{k}.mp4")) for k in range(procs)]
    with Pool(procs) as pool:
        segs = pool.map(render_range, jobs)
    lst = os.path.join(tmpd, f"{tag}_list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{s_}'\n" for s_ in segs)
    mute = os.path.join(OUT, f"{tag}_mudo.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264",
                    "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mute], check=True)
    wav = os.path.join(tmpd, "sfx.wav")
    make_sfx(wav)
    t0, t1 = a / FPS, b / FPS
    final = os.path.join(OUT, f"{tag}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mute, "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}",
                    "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", final], check=True)
    prev = os.path.join(OUT, f"{tag}_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mute, "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}",
                    "-i", MUSIC, "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", wav, "-filter_complex",
                    "[1:a]volume=1.0[m];[2:a]volume=0.55[s];[m][s]amix=inputs=2:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", prev], check=True)
    print("final:", final, "\nmudo:", mute, "\npré-visualização:", prev)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sb", action="store_true", help="storyboard: frames-chave do vídeo + folha")
    ap.add_argument("--frames", default="", help="frames soltos, ex.: 1.0,20.97")
    ap.add_argument("--strip", default="", help="tira de frames seguidos, ex.: 20.5,21.5[,passo]")
    ap.add_argument("--check", default=None, nargs="?", const="all", help="medir saltos (all ou a,b em segundos)")
    ap.add_argument("--test", default="", help="render de um troço, ex.: 19,24.7")
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.sb:
        d = os.path.join(OUT, "025_sb")
        os.makedirs(d, exist_ok=True)
        for f_ in os.listdir(d):
            os.remove(os.path.join(d, f_))
        frames = []
        for num, t, label in PLANS:
            s_ = render_frame(t)
            s_.write_to_png(os.path.join(d, f"{num.zfill(2) if num.isdigit() else num.zfill(3)}.png"))
            frames.append((num, t, label, s_))
        sheet(frames).write_to_png(os.path.join(OUT, "025_storyboard.png"))
        print("storyboard:", os.path.join(OUT, "025_storyboard.png"))
        return
    if a.frames:
        d = os.path.join(OUT, "025_keys")
        os.makedirs(d, exist_ok=True)
        for t in [float(x) for x in a.frames.split(",")]:
            render_frame(t).write_to_png(os.path.join(d, f"t{t:05.2f}.png"))
        return
    if a.strip:
        v_ = [float(x) for x in a.strip.split(",")]
        step = int(v_[2]) if len(v_) > 2 else 1
        strip(v_[0], v_[1], os.path.join(OUT, "025_keys", f"strip_{v_[0]:.2f}_{v_[1]:.2f}.png"), step=step)
        return
    if a.check:
        if a.check == "all":
            run_check(a.procs)
        else:
            t0, t1 = [float(x) for x in a.check.split(",")]
            run_check(a.procs, int(t0 * FPS), int(t1 * FPS))
        return
    if a.test:
        t0, t1 = [float(x) for x in a.test.split(",")]
        encode_all(a.procs, int(round(t0 * FPS)), int(round(t1 * FPS)), tag="025_school_teste")
        return
    encode_all(a.procs)


if __name__ == "__main__":
    main()
