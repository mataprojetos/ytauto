"""#022 ROCK BOTTOM — YOU cai num poço vertical, parte 3 saliências (EXCUSES, COMFORT, TOMORROW), bate no fundo,
vê uma luz quente lá em cima e trepa a parede até à borda. Um só plano: a câmara cai colada ao boneco e sobe com
ele. 20 s, loop (o último frame encaixa no primeiro). Tudo por código (lib2/shaft.py + lib2/r3d.py).

    python3 videos/022_rockbottom.py --keys        # frames-chave (PNG) para rever
    python3 videos/022_rockbottom.py --sheet       # folha de contacto
    python3 videos/022_rockbottom.py               # render completo (4 processos) + som + versões

Música só para a pré-visualização: Stakillaz a começar aos 10,97 s (drop da faixa 20,97 s = 10,0 s do vídeo).
"""
import math
import os
import random
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from lib2 import labels, r3d  # noqa: E402
from lib2 import shaft as S  # noqa: E402
from lib2 import climb as CL  # noqa: E402
from lib2.climb import (climb_pose, ease, smooth, spring_track)  # noqa: E402
CL.configure(0.45)

W, H, FPS, DUR = 1080, 1920, 30, 24.4
NF = int(DUR * FPS)
OUT = os.path.join(ROOT, "out")
TMP = os.environ.get("RB_TMP", "/tmp/rb022")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
MUSIC_START = 7.97

BEAT = 60.0 / 129.2
DROP = 13.0
HOOK = 3.0                                # gancho: tropeça e fica pendurado por uma raiz


def beat(k):
    return DROP + k * BEAT


R = 1.6                                   # raio do poço
ZW = R                                    # parede onde ele cai e trepa (x ~ 0, z = +R)


def zw(x):
    return math.sqrt(max(R * R - x * x, 0.0))


# ---------------------------------------------------------------- tempos
T_FALL0 = beat(-21)                       # 3,02: solta-se de vez (queda livre)
LEDGES = [  # nome, x do centro, y do tampo, agarra, parte (batida), cor dessaturada
    dict(name="EXCUSES", x=0.30, y=-3.10, tg=4.20, tb=beat(-18), col=(0.74, 0.50, 0.46), seed=1, side="R"),
    dict(name="COMFORT", x=-0.30, y=-4.30, tg=5.62, tb=beat(-15), col=(0.56, 0.64, 0.74), seed=2, side="L"),
    dict(name="TOMORROW", x=0.30, y=-5.50, tg=7.02, tb=beat(-12), col=(0.74, 0.68, 0.50), seed=3, side="R"),
]
T_IMPACT = beat(-9)                       # 5,82
T_STAR = beat(-5)                         # 7,68: acende-se a luz quente lá em cima
T_HEAD = (11.15, 12.05)                     # levanta a cabeça
T_CROUCH = (12.45, 12.92)
T_LEAP = (12.92, 13.22)
T_SLIP = (beat(7) - 0.05, beat(8) - 0.05)   # congela exatamente 1 batida: os agarrões continuam na batida        # 13,21 .. 13,71: escorrega
T_MANTLE = 19.35                          # começa a agarrar a borda
T_RESTORE = 999.0  # (sem loop desde a v6: as saliências ficam partidas)                         # saliências repostas fora do quadro (câmara a olhar para cima) p/ o loop
T_PUNCH = (9.45, 9.76, 10.15)              # murro no chão: levanta, bate, volta ao joelho
MINDS = [  # presas da subida: estados de espírito (uma palavra), acendem-se quando ele as agarra
    ("HOPE", 13.45), ("ANGER", 16.75), ("FOCUS", 17.55), ("HUNGER", 18.25), ("FAITH", 18.95)]
FLOOR = -11.9                             # recalculado em setup()


# ---------------------------------------------------------------- poses
def p0():
    """Pendurado na borda (frame 0 = último frame)."""
    pel = r3d.v(0.0, -0.97, ZW - 0.22)
    return dict(pel=pel, yaw=0.0, lean=0.16, roll=0.0, head=-0.30,
                handL=r3d.v(-0.27, 0.005, ZW - 0.015), handR=r3d.v(0.25, 0.045, ZW + 0.07),
                footL=r3d.v(-0.14, -1.80, zw(0.14) - 0.10), footR=r3d.v(0.15, -1.74, zw(0.15) - 0.10),
                knee_tL=None, knee_tR=None)


def fall_pose(t, y, x=0.0, flail=1.0, reach=None):
    """A cair: braços no ar a esbracejar, pernas dobradas, ligeiramente afastado da parede."""
    z = ZW - 0.50
    pel = r3d.v(x, y, z)
    a = 0.9 * flail
    pose = dict(pel=pel, yaw=0.0, lean=-0.12 + 0.05 * math.sin(t * 7), roll=0.06 * math.sin(t * 5.3),
                head=0.25, knee_tL=None, knee_tR=None)
    sh = y + 0.47
    pose["handL"] = r3d.v(x - 0.30 - 0.10 * math.sin(t * 11), sh + 0.40 + 0.12 * a * math.sin(t * 9.1),
                          z + 0.10 + 0.10 * math.cos(t * 8))
    pose["handR"] = r3d.v(x + 0.30 + 0.10 * math.sin(t * 10 + 1), sh + 0.40 + 0.12 * a * math.sin(t * 8.3 + 2),
                          z + 0.10 + 0.10 * math.cos(t * 9 + 1))
    pose["footL"] = r3d.v(x - 0.15, y - 0.72 + 0.06 * math.sin(t * 9), z + 0.16 + 0.10 * math.sin(t * 7))
    pose["footR"] = r3d.v(x + 0.15, y - 0.66 + 0.06 * math.sin(t * 8 + 2), z + 0.20 + 0.10 * math.sin(t * 6 + 1))
    if reach is not None:   # (lado, ponto 3D, peso): a mão vai ao ponto
        side, p, k = reach
        pose["hand" + side] = r3d.lerp(pose["hand" + side], np.asarray(p, float), k)
    return pose


def hang_pose(t, L, swing=0.0):
    """Pendurado numa saliência por uma mão; a outra solta; pés a raspar na parede."""
    xl, yl, side = L["x"], L["y"], L["side"]
    other = "L" if side == "R" else "R"
    sg = 1 if side == "R" else -1
    x = xl * 0.55
    y = yl - 1.02 - 0.05 * swing
    pel = r3d.v(x, y, ZW - 0.36 - 0.06 * swing)
    hold = r3d.v(xl - 0.12 * sg, yl + 0.035, zw(xl) - 0.30)
    pose = dict(pel=pel, yaw=0.0, lean=0.05, roll=-0.10 * sg, head=-0.35, knee_tL=None, knee_tR=None)
    pose["hand" + side] = hold
    pose["hand" + other] = r3d.v(x - 0.40 * sg, y + 0.85 + 0.06 * math.sin(t * 6), ZW - 0.30)
    pose["footL"] = r3d.v(x - 0.15, y - 0.80, zw(x - 0.15) - 0.12)
    pose["footR"] = r3d.v(x + 0.15, y - 0.76, zw(x + 0.15) - 0.13)
    return pose


def land_pose(y_floor, k):
    """Aterragem: agachado com as mãos no chão (k 0..1 = quanto encolheu)."""
    z = ZW - 0.50
    py = y_floor + 0.58 - 0.18 * k
    pose = dict(pel=r3d.v(0.0, py, z), yaw=0.0, lean=0.85, roll=0.05, head=0.5, knee_tL=None, knee_tR=None)
    pose["footL"] = r3d.v(-0.17, y_floor + 0.07, z + 0.12)
    pose["footR"] = r3d.v(0.17, y_floor + 0.07, z + 0.18)
    pose["handL"] = r3d.v(-0.26, y_floor + 0.05, z + 0.62)
    pose["handR"] = r3d.v(0.26, y_floor + 0.05, z + 0.66)
    return pose


def curl_pose(y_floor, head_up=0.0, breath=0.0):
    """Sentado de costas para a parede, virado para o centro, encolhido a abraçar os joelhos;
    head_up 0..1 levanta a cabeça para a luz."""
    z = ZW - 0.32
    py = y_floor + 0.14 + 0.01 * breath
    lean = 0.62 - 0.55 * head_up + 0.02 * breath
    pose = dict(pel=r3d.v(0.0, py, z), yaw=math.pi, lean=lean, roll=0.0, head=0.80 - 1.75 * head_up)
    pose["footL"] = r3d.v(0.14, y_floor + 0.06, z - 0.52)
    pose["footR"] = r3d.v(-0.14, y_floor + 0.06, z - 0.55)
    pose["knee_tL"] = r3d.v(0.12, y_floor + 0.9, z - 0.3)
    pose["knee_tR"] = r3d.v(-0.12, y_floor + 0.9, z - 0.3)
    pose["handL"] = r3d.v(0.07, y_floor + 0.42 - 0.10 * head_up, z - 0.48)
    pose["handR"] = r3d.v(-0.07, y_floor + 0.42 - 0.10 * head_up, z - 0.50)
    return pose


def punch_floor(pose, t, yf):
    """Murro de raiva no chão ao lado (mão direita), antes de a luz se acender."""
    t0, t1, t2 = T_PUNCH
    z = pose["pel"][2]
    knee = pose["handR"]
    up = r3d.v(-0.34, yf + 0.78, z - 0.22)
    hit = r3d.v(-0.40, yf + 0.05, z - 0.30)
    out = dict(pose)
    if t < t1:
        u = (t - t0) / (t1 - t0)
        if u < 0.65:
            out["handR"] = r3d.lerp(knee, up, ease(u / 0.65))
        else:
            out["handR"] = r3d.lerp(up, hit, ((u - 0.65) / 0.35) ** 2)
        out["lean"] = pose["lean"] - 0.15 * math.sin(math.pi * min(1, u / 0.65))
        out["roll"] = 0.12 * ease(u)
    else:
        u = (t - t1) / (t2 - t1)
        k = ease(max(0.0, (u - 0.45) / 0.55))
        out["handR"] = r3d.lerp(hit, knee, k)
        out["lean"] = pose["lean"] + 0.12 * (1 - k)
        out["head"] = pose["head"] + 0.15 * (1 - k)
        out["roll"] = 0.12 * (1 - k)
    return out


def crouch_pose(y_floor, k):
    """De cócoras pronto a saltar (k 0..1)."""
    z = ZW - 0.70
    pose = dict(pel=r3d.v(0.0, y_floor + 0.50, z), yaw=0.0, lean=0.45, roll=0.0, head=-0.55,
                knee_tL=None, knee_tR=None)
    pose["footL"] = r3d.v(-0.17, y_floor + 0.07, z + 0.10)
    pose["footR"] = r3d.v(0.17, y_floor + 0.07, z + 0.14)
    pose["handL"] = r3d.v(-0.30, y_floor + 0.30, z + 0.25 - 0.2 * k)
    pose["handR"] = r3d.v(0.30, y_floor + 0.30, z + 0.25 - 0.2 * k)
    return pose



# ---------------------------------------------------------------- gancho: a mão a escorregar da borda
T_EDGE = 0.95                             # os dedos chegam à aresta e passam por cima
T_CREEP = 1.95                            # até aqui o corpo desce devagarinho; depois acelera
Y_SLIDE0 = -1.05                          # bacia pendurado na borda (frame 0)
Y_SLIDE1 = -1.95                          # bacia quando a queda livre começa (T_FALL0)
HANDR0 = r3d.v(0.22, 0.045, ZW + 0.11)    # mão direita em cima do rebordo (dedos para a floresta)
HANDL0 = r3d.v(-0.26, -0.28, ZW - 0.06)   # mão esquerda já na face da parede, a escorregar


def p_start():
    """Frame 0 (= último): pendurado, a mão direita em cima do rebordo, a esquerda na parede."""
    pel = r3d.v(0.05, Y_SLIDE0, ZW - 0.24)
    return dict(pel=pel, yaw=0.0, lean=0.14, roll=-0.05, head=-0.35, knee_tL=None, knee_tR=None,
                handR=HANDR0, handL=HANDL0,
                footL=r3d.v(-0.14, Y_SLIDE0 - 0.80, zw(0.14) - 0.10), footR=r3d.v(0.15, Y_SLIDE0 - 0.72, zw(0.15) - 0.10))


def slide_y(t):
    """Bacia a deslizar: quase parada enquanto a mão escorrega no rebordo, devagarinho pela parede, depois acelera."""
    if t < T_EDGE:
        return Y_SLIDE0 - 0.05 * ease(t / T_EDGE)
    y1 = Y_SLIDE0 - 0.05
    if t < T_CREEP:
        return y1 - 0.14 * ((t - T_EDGE) / (T_CREEP - T_EDGE)) ** 1.3
    y2 = y1 - 0.14
    T = T_FALL0 - T_CREEP
    v0 = 0.14 * 1.3 / (T_CREEP - T_EDGE)
    u = t - T_CREEP
    c = (y2 - Y_SLIDE1 - v0 * T) / (T * T)
    return y2 - v0 * u - c * u * u


def slide_v(t, dt=1e-3):
    return (slide_y(t + dt) - slide_y(t - dt)) / (2 * dt)


def hand_r_slide(t):
    """Mão direita: arrasta-se pelo rebordo até à aresta, os dedos dobram-se por cima da aresta, depois desce pela
    face da parede a arranhar, com o corpo."""
    if t < T_EDGE:
        k = (t / T_EDGE) ** 1.8
        return HANDR0 + r3d.v(0.0, 0.0, -0.10 * k)
    edge = HANDR0 + r3d.v(0.0, 0.0, -0.10)
    if t < T_EDGE + 0.25:
        k = ease((t - T_EDGE) / 0.25)
        return edge + r3d.v(0.0, -0.10 * k, -0.06 * k)
    y = slide_y(t) - slide_y(T_EDGE + 0.25)
    return edge + r3d.v(0.01 * math.sin(t * 11), -0.10 + y, -0.06)


def slide_pose(t):
    """De 0 a T_FALL0: pendurado na borda, a mão a escorregar, o corpo a deslizar encostado à parede."""
    P = p_start()
    y = slide_y(t)
    dy = y - Y_SLIDE0
    out = dict(P)
    out["pel"] = P["pel"] + r3d.v(0.02 * math.sin(t * 3.1), dy, 0.0)
    out["handR"] = hand_r_slide(t)
    sc = 0.5 + 0.5 * math.sin(t * 8.0)               # a mão esquerda arranha e perde apoio
    out["handL"] = HANDL0 + r3d.v(0.02 * math.sin(t * 13), dy - 0.06 * sc * min(1, t), -0.03 * sc)
    kick = math.sin(t * 9.0) * min(1.0, t / 1.2)
    out["footL"] = P["footL"] + r3d.v(0, dy + 0.08 * kick, -0.05 * max(0, kick))
    out["footR"] = P["footR"] + r3d.v(0, dy - 0.08 * kick, -0.05 * max(0, -kick))
    out["head"] = -0.35 + 0.25 * ease((t - T_CREEP) / 0.8)    # olha para baixo quando começa a cair a sério
    out["lean"] = 0.14 + 0.06 * ease((t - T_CREEP) / 0.8)
    return out


# --- mão desenhada (sempre, nas duas mãos): luva de cartoon com um só contorno e traços entre os dedos
def hand_parts(J, side, fwd, curl):
    """Partes 3D da mão (cápsulas) + linhas entre os dedos. fwd = para onde apontam os dedos; curl 0..1 (1 = punho)."""
    w = J["hand" + side]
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


def draw_hand(ctx, cam, J, side, fwd, curl=0.0, lw=0.016, col=None):
    """Luva chapada: contorno preto de toda a mão primeiro, depois o branco por cima (um só contorno exterior),
    e traços finos a separar os dedos. Escala com a perspetiva; muito pequena não se desenha."""
    w = J["hand" + side]
    if cam.depth(w) < 0.15 or 0.05 * cam.scale(w) < 2.5:
        return
    parts, seps = hand_parts(J, side, fwd, curl)
    from lib2.rig import capsule
    ww = lw * cam.scale(J["chest"])
    col = HAND_COL if col is None else col
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    ctx.new_path()
    for a, ra, b, rb in parts:
        capsule(ctx, cam.px(a), ra * cam.scale(a) + ww, cam.px(b), rb * cam.scale(b) + ww)
    ctx.set_source_rgb(0.02, 0.02, 0.025)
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


def hand_spec(t, J, side):
    """(direção dos dedos, curl) consoante o que a mão está a fazer."""
    h, e = J["hand" + side], J["elb" + side]
    fa = r3d.norm(h - e)
    rxz = math.hypot(h[0], h[2])
    # punho no ar no fim
    if side == "R" and t > E_KNEEL + 0.1:
        return fa, min(1.0, (t - E_KNEEL - 0.1) / 0.3)
    # início: a direita no rebordo (arrasta, depois dobra-se na aresta e arranha a parede)
    if t < T_FALL0 + 0.2:
        if side == "R":
            if t < T_EDGE:
                return r3d.v(0.0, -0.10, 1.0), 0.0
            k = min(1.0, (t - T_EDGE) / 0.2)
            return r3d.norm(r3d.v(0.0, -0.10, 1.0) * (1 - k) + r3d.v(0.0, 1.0, 0.35) * k), 0.25 + 0.35 * k
        return r3d.v(0.0, 1.0, 0.30), 0.45
    # em cima do rebordo / no chão cá fora
    if h[1] > -0.06 and rxz > R - 0.06:
        hz = r3d.v(fa[0], 0.0, fa[2])
        fw = r3d.norm(hz) if np.linalg.norm(hz) > 0.2 and h[1] > 0.12 else r3d.v(0.0, -0.10, 1.0)
        return fw, (0.35 if h[1] < 0.12 and rxz < R + 0.5 else 0.15)
    # agarrado à parede (subida, saliências)
    if h[1] < 0 and R - rxz < 0.14:
        out = r3d.v(h[0] / max(rxz, 1e-6), 0.0, h[2] / max(rxz, 1e-6))
        return r3d.norm(r3d.v(0, 1, 0) + out * 0.45), 0.55
    return fa, 0.25


HAND_COL = (0.95, 0.96, 0.97)


def slide_fx(ctx, cam, t, lightc):
    """Marcas dos dedos na pedra (4 riscos que se alongam), migalhas a cair e pó sob os dedos que escorregam."""
    if t > T_FALL0 + 1.0:
        return
    # riscos: do ponto inicial dos dedos até onde estão agora (rebordo e depois face da parede)
    ts = np.linspace(0.0, min(t, T_FALL0 - 0.05), 24)
    if len(ts) >= 2 and t > 0.05:
        for off in (-0.054, -0.018, 0.018, 0.054):
            pts = [hand_r_slide(u) + r3d.v(off, 0.0, 0.0) + r3d.v(0, -0.035, 0.15 if u < T_EDGE else 0.0)
                   for u in ts]
            pts = [p + r3d.v(0, 0.0, 0.0) for p in pts if cam.depth(p) > 0.2]
            if len(pts) < 2:
                continue
            ctx.new_path()
            ctx.move_to(*cam.px(pts[0]))
            for p in pts[1:]:
                ctx.line_to(*cam.px(p))
            ctx.set_line_width(max(1.0, 0.007 * cam.scale(pts[-1])))
            ctx.set_source_rgba(0.03, 0.03, 0.04, 0.75)
            ctx.stroke()
    # migalhas e pó a sair de debaixo dos dedos
    rnd = random.Random(42)
    for i in range(60):
        t0 = rnd.uniform(0.0, T_FALL0)
        age = t - t0
        if age < 0 or age > 1.2:
            continue
        src = hand_r_slide(t0) + r3d.v(rnd.uniform(-0.05, 0.05), -0.01, 0.06 if t0 < T_EDGE else -0.02)
        v0 = r3d.v(rnd.uniform(-0.25, 0.25), rnd.uniform(-0.1, 0.35), rnd.uniform(-0.45, -0.05))
        p = src + v0 * age + r3d.v(0, -4.9 * age * age, 0)
        if cam.depth(p) < 0.15:
            continue
        sx, sy = cam.px(p)
        rr = max(1.3, rnd.uniform(0.004, 0.014) * cam.scale(p))
        al = 0.95 * (1 - age / 1.2)
        ctx.arc(sx, sy, rr, 0, 2 * math.pi)
        ctx.set_source_rgba(0.42, 0.38, 0.34, al)
        ctx.fill_preserve()
        ctx.set_source_rgba(0, 0, 0, 0.6 * al)
        ctx.set_line_width(0.8)
        ctx.stroke()
    for k in range(6):
        tp = 0.15 + k * 0.45
        if tp < T_FALL0:
            puff(ctx, cam, hand_r_slide(tp) + r3d.v(0, 0, 0.03), t - tp, lightc + 0.25, size=0.035, n=6, seed=60 + k)


# ---------------------------------------------------------------- trajetória (simulação determinística)
class Track:
    """Pré-calcula, a 4x a cadência, a posição vertical do boneco e da câmara e a progressão da subida."""

    def __init__(self):
        self.sub = 4
        n = NF * self.sub + 1
        self.ts = np.arange(n) / (FPS * self.sub)
        self._fall()
        self._climb()

    # queda: segmentos de aceleração constante entre agarrões
    def _fall(self):
        y_rim = Y_SLIDE1
        segs = []
        y_from, t_from = y_rim, T_FALL0
        for L in LEDGES:
            y_to = L["y"] - 1.02
            segs.append((t_from, L["tg"], y_from, y_to))
            y_from, t_from = y_to, L["tb"]
        self.y_floor = FLOOR
        segs.append((t_from, T_IMPACT, y_from, FLOOR + 0.58))
        self.segs = segs

    def fall_y(self, t):
        """y da bacia na queda (antes do impacto). Ressalto curto em cada agarrão."""
        if t < T_FALL0:
            return slide_y(t)
        for i, (ta, tb, ya, yb) in enumerate(self.segs):
            if t <= tb:
                if t < ta:   # pendurado (entre agarrar e partir)
                    tg = self.segs[i - 1][1]
                    u = t - tg
                    return ya - 0.16 * math.sin(min(u / 0.16, 1) * math.pi) * math.exp(-u * 3)
                T = tb - ta
                u = (t - ta) / T
                v0 = slide_v(T_FALL0) * T if i == 0 else 0.0   # a queda continua a velocidade do deslize
                return ya + v0 * u + (yb - ya - v0) * u * u
        return FLOOR + 0.58

    def _climb(self):
        # s(t): 1 lance por batida a partir do drop, congelado no escorregão, depois sobe para 2 por batida
        s = np.zeros_like(self.ts)
        acc = 1.0
        dt = 1.0 / (FPS * self.sub)
        for i, t in enumerate(self.ts):
            if t >= DROP:
                if t < T_SLIP[0]:
                    r = 1.0 / BEAT
                elif t < T_SLIP[1]:
                    r = 0.0
                else:
                    r = 1.0 / BEAT          # sempre um lance por batida: cada mão aterra na batida
                acc += r * dt
            s[i] = acc
        self.s = s

    def s_at(self, t):
        return float(np.interp(t, self.ts, self.s))


TR = None
YC0 = 0.0


def setup():
    """Profundidade do poço escolhida para a bacia chegar a ~-2,25 m quando começa a agarrar a borda."""
    global TR, FLOOR, YC0
    TR = Track()
    s_end = TR.s_at(T_MANTLE)
    slip = 0.55
    # bacia da subida: y = FLOOR + 1.05 + STEP*(s-1) - slip  ->  -2.25 em T_MANTLE
    FLOOR = -2.25 - 1.05 - CL.CLIMB_STEP * (s_end - 1.0) + slip
    YC0 = FLOOR + 1.05 - CL.CLIMB_STEP * 1.0
    TR = Track()


def slip_off(t):
    """Deslocamento (m, negativo) do escorregão: meio corpo para baixo."""
    if t < T_SLIP[0]:
        return 0.0
    u = (t - T_SLIP[0]) / (T_SLIP[1] - T_SLIP[0] - 0.08)
    return -0.55 * ease(min(1.0, u) ** 0.8)


# ---------------------------------------------------------------- pose em t
def pose_at(t):
    if t < T_FALL0:
        return slide_pose(t)
    if t < T_FALL0 + 0.35:              # larga a parede: começa a cair
        k = ease((t - T_FALL0) / 0.35)
        a = slide_pose(T_FALL0)
        y = TR.fall_y(t)
        dy = y - a["pel"][1]
        a = {kk: (vv + r3d.v(0, dy, 0) if kk in ("pel", "handL", "handR", "footL", "footR") else vv) for kk, vv in a.items()}
        out = r3d.blend(a, fall_pose(t, y), k)
        out["pel"] = r3d.v(out["pel"][0], y, out["pel"][2])
        return out
    if t < T_IMPACT:
        y = TR.fall_y(t)
        for i, L in enumerate(LEDGES):
            if t < L["tg"] - 0.30:
                break
            if t < L["tg"]:          # a esticar o braço para a saliência
                k = ease((t - (L["tg"] - 0.30)) / 0.30)
                hp = hang_pose(t, L)
                fp = fall_pose(t, y, x=L["x"] * 0.3 * k)
                fp = r3d.blend(fp, hp, 0.45 * k)
                fp["pel"] = r3d.v(fp["pel"][0], y, fp["pel"][2])
                fp["hand" + L["side"]] = r3d.lerp(fp["hand" + L["side"]], hp["hand" + L["side"]], k)
                return fp
            if t < L["tb"] + 0.10:   # pendurado (até partir)
                hp = hang_pose(t, L, swing=math.exp(-(t - L["tg"]) * 4))
                hp["pel"] = r3d.v(hp["pel"][0], y, hp["pel"][2])
                if t > L["tb"]:      # a mão vai com o pedaço
                    hp["hand" + L["side"]] = hp["hand" + L["side"]] + r3d.v(0, -1.5 * (t - L["tb"]), -0.2 * (t - L["tb"]))
                return hp
            if t < L["tb"] + 0.40:   # solta-se: volta a cair
                k = ease((t - L["tb"] - 0.10) / 0.30)
                hp = hang_pose(t, L)
                fp = fall_pose(t, y)
                out = r3d.blend(hp, fp, k)
                out["pel"] = r3d.v(out["pel"][0], y, out["pel"][2])
                for sd in ("L", "R"):
                    out["foot" + sd] = out["foot" + sd] + r3d.v(0, y - hp["pel"][1], 0) * (1 - k)
                return out
        return fall_pose(t, y)
    yf = FLOOR
    if t < T_IMPACT + 0.55:          # aterra e encolhe
        u = (t - T_IMPACT) / 0.55
        a = land_pose(yf, min(1.0, u * 2.5))
        a["pel"] = a["pel"] + r3d.v(0, -0.22 * math.sin(min(1, u * 3) * math.pi), 0)
        if u > 0.45:
            return r3d.blend(a, curl_pose(yf), ease((u - 0.45) / 0.55))
        return a
    if t < T_CROUCH[0]:
        hu = ease((t - T_HEAD[0]) / (T_HEAD[1] - T_HEAD[0]))
        br = math.sin((t - T_IMPACT) * 2 * math.pi / 2.2) * (1 - 0.6 * hu)
        pose = curl_pose(yf, head_up=hu, breath=br)
        if T_PUNCH[0] <= t < T_PUNCH[2]:
            return punch_floor(pose, t, yf)
        return pose
    if t < T_LEAP[0]:
        k = ease((t - T_CROUCH[0]) / (T_CROUCH[1] - T_CROUCH[0]))
        return r3d.blend(curl_pose(yf, head_up=1.0), crouch_pose(yf, k), k)
    s = TR.s_at(t)
    cp = climb_pose(s, YC0 + slip_off(t), zw, slip=_slip_phase(t))
    if t < T_LEAP[1]:
        k = ease((t - T_LEAP[0]) / (T_LEAP[1] - T_LEAP[0]))
        a = crouch_pose(yf, 1.0)
        out = r3d.blend(a, cp, k)
        out["pel"] = out["pel"] + r3d.v(0, 0.25 * math.sin(k * math.pi), 0)
        return out
    if t < T_MANTLE:
        return cp
    return mantle(t, cp)


def _slip_phase(t):
    if T_SLIP[0] <= t < T_SLIP[1] + 0.12:
        return (t - T_SLIP[0]) / (T_SLIP[1] - T_SLIP[0])
    return None


# --- fim: esforço máximo na borda até sair do poço (momentos nas batidas)
E_GRAB_R = beat(14)          # 19,50 mão direita no rebordo
E_GRAB_L = beat(15)          # 19,97 mão esquerda no rebordo
E_SLIP = beat(16)            # 20,43 a direita escorrega
E_REGRAB = beat(17)          # 20,89 volta a bater no rebordo
E_ELBOW = beat(18)           # 21,36 cotovelo em cima
E_CHEST = beat(19)           # 21,82 peito por cima da borda
E_KNEE = beat(20)            # 22,29 joelho em cima
E_OUT = beat(21)             # 22,75 de gatas cá fora
E_KNEEL = 23.25              # ajoelhado direito, cabeça para a lua
STRAIN = [(E_GRAB_L + 0.05, E_SLIP), (E_REGRAB + 0.1, E_CHEST + 0.1)]


def strain(t):
    """0..1: está a fazer força (tremer, marcas de esforço)."""
    k = 0.0
    for a, b in STRAIN:
        if a <= t <= b:
            k = max(k, min(1.0, (t - a) / 0.15, (b - t) / 0.12 + 0.3))
    return max(0.0, k)


def _lip(x, fwd=0.11):
    return r3d.v(x, 0.045, ZW + fwd)


def _end_keys():
    """Poses-chave do fim (absolutas)."""
    P = p_start()
    hang = dict(P)
    hang["handL"] = _lip(-0.25, 0.10)
    hang["pel"] = r3d.v(0.0, -1.02, ZW - 0.22)
    pull = dict(hang)                     # braços dobrados, queixo quase na borda
    pull["pel"] = r3d.v(0.0, -0.72, ZW - 0.18)
    pull["head"] = -0.55
    pull["footL"] = r3d.v(-0.14, -1.45, zw(0.14) - 0.10)
    pull["footR"] = r3d.v(0.15, -1.35, zw(0.15) - 0.10)
    sag = dict(hang)                      # depois de a direita escorregar: só pela esquerda
    sag["pel"] = r3d.v(-0.06, -1.05, ZW - 0.24)
    sag["handR"] = r3d.v(0.30, -0.35, ZW - 0.08)
    sag["roll"] = 0.12
    sag["head"] = -0.6
    elbow = dict(pull)                    # cotovelo direito em cima do rebordo
    elbow["pel"] = r3d.v(0.0, -0.48, ZW - 0.12)
    elbow["handR"] = _lip(0.16, 0.36)
    elbow["handL"] = _lip(-0.25, 0.14)
    elbow["lean"] = 0.45
    elbow["head"] = -0.2
    elbow["footL"] = r3d.v(-0.14, -1.20, zw(0.14) - 0.10)
    elbow["footR"] = r3d.v(0.15, -1.05, zw(0.15) - 0.10)
    chest = dict(elbow)                   # peito por cima da borda, as duas mãos à frente no chão
    chest["pel"] = r3d.v(0.0, -0.28, ZW + 0.02)
    chest["lean"] = 0.95
    chest["head"] = 0.15
    chest["handR"] = _lip(0.24, 0.42)
    chest["handL"] = _lip(-0.24, 0.40)
    chest["footL"] = r3d.v(-0.14, -1.0, zw(0.14) - 0.10)
    chest["footR"] = r3d.v(0.15, -0.88, zw(0.15) - 0.10)
    knee = dict(chest)                    # joelho esquerdo em cima da borda
    knee["pel"] = r3d.v(0.0, 0.40, ZW + 0.20)
    knee["lean"] = 1.05
    knee["handL"] = _lip(-0.26, 0.80)
    knee["handR"] = _lip(0.26, 0.82)
    knee["footL"] = r3d.v(-0.13, 0.08, ZW + 0.08)
    knee["knee_tL"] = r3d.v(-0.13, 0.08, ZW + 0.55)
    knee["footR"] = r3d.v(0.14, -0.35, ZW - 0.08)
    out = dict(knee)                      # de gatas, todo cá fora
    out["pel"] = r3d.v(0.0, 0.50, ZW + 0.55)
    out["lean"] = 1.2
    out["head"] = 0.4
    out["handL"] = _lip(-0.24, 1.15)
    out["handR"] = _lip(0.24, 1.18)
    out["footL"] = r3d.v(-0.12, 0.10, ZW + 0.05)
    out["footR"] = r3d.v(0.12, 0.10, ZW + 0.08)
    out["knee_tL"] = r3d.v(-0.12, 0.06, ZW + 0.55)
    out["knee_tR"] = r3d.v(0.12, 0.06, ZW + 0.57)
    kneel = dict(out)                     # ajoelhado direito, cabeça levantada para a lua
    kneel["pel"] = r3d.v(0.0, 0.52, ZW + 0.62)
    kneel["lean"] = -0.04
    kneel["head"] = -0.45
    kneel["handL"] = r3d.v(-0.22, 0.28, ZW + 0.66)
    kneel["handR"] = r3d.v(0.22, 0.28, ZW + 0.68)
    kneel["footL"] = r3d.v(-0.12, 0.10, ZW + 0.12)
    kneel["footR"] = r3d.v(0.12, 0.10, ZW + 0.14)
    kneel["knee_tL"] = r3d.v(-0.12, 0.06, ZW + 0.62)
    kneel["knee_tR"] = r3d.v(0.12, 0.06, ZW + 0.64)
    return hang, pull, sag, elbow, chest, knee, out, kneel


def mantle(t, cp_end):
    """Fim com esforço: agarra a borda, puxa a tremer, a direita escorrega, volta a agarrar, cotovelo, peito,
    joelho, sai de gatas e ajoelha-se ao luar."""
    tA = T_MANTLE
    cpA = climb_pose(TR.s_at(tA), YC0 + slip_off(tA), zw)
    hang, pull, sag, elbow, chest, knee, out, kneel = _end_keys()
    m1 = dict(cpA)
    m1["handR"] = HANDR0
    m1["pel"] = cpA["pel"] + r3d.v(0, 0.30, 0.04)

    def reach(a, b, side, k, lift=0.18):
        o = r3d.blend(a, b, k)
        o["hand" + side] = r3d.lerp(a["hand" + side], b["hand" + side], k) \
            + r3d.v(0, lift * math.sin(k * math.pi), -0.12 * math.sin(k * math.pi))
        return o
    if t < E_GRAB_R:
        pose = reach(cpA, m1, "R", ease((t - tA) / (E_GRAB_R - tA)))
    elif t < E_GRAB_L:
        pose = reach(m1, hang, "L", ease((t - E_GRAB_R) / (E_GRAB_L - E_GRAB_R)))
    elif t < E_SLIP:
        pose = r3d.blend(hang, pull, ease((t - E_GRAB_L) / (E_SLIP - E_GRAB_L)) * 0.85)
    elif t < E_REGRAB:
        u = (t - E_SLIP) / (E_REGRAB - E_SLIP)
        if u < 0.35:
            pose = r3d.blend(r3d.blend(hang, pull, 0.85), sag, ease(u / 0.35))
        else:
            pose = reach(sag, hang, "R", ease((u - 0.35) / 0.65), lift=0.30)
    elif t < E_ELBOW:
        pose = reach(hang, elbow, "R", ease((t - E_REGRAB) / (E_ELBOW - E_REGRAB)) ** 1.3, lift=0.10)
    elif t < E_CHEST:
        pose = reach(elbow, chest, "L", ease((t - E_ELBOW) / (E_CHEST - E_ELBOW)), lift=0.12)
    elif t < E_KNEE:
        pose = r3d.blend(chest, knee, ease((t - E_CHEST) / (E_KNEE - E_CHEST)))
    elif t < E_OUT:
        pose = r3d.blend(knee, out, ease((t - E_KNEE) / (E_OUT - E_KNEE)))
    elif t < E_KNEEL:
        pose = r3d.blend(out, kneel, ease((t - E_OUT) / (E_KNEEL - E_OUT)))
    else:
        br = math.sin((t - E_KNEEL) * 2 * math.pi / 1.1)
        pose = dict(kneel)
        pose["pel"] = kneel["pel"] + r3d.v(0, 0.012 * br, 0)
        pose["lean"] = kneel["lean"] + 0.04 * br
        pose["head"] = kneel["head"] - 0.05 * br
        # punho erguido para o céu, devagar
        k = ease((t - E_KNEEL - 0.1) / 0.55)
        pose["handR"] = r3d.lerp(kneel["handR"], r3d.v(0.16, 1.92, ZW + 0.70), k)
        pose["lean"] -= 0.06 * k
        pose["head"] -= 0.25 * k
    # tremer com o esforço
    k = strain(t)
    if k > 0:
        j = 0.012 * k
        pose["pel"] = pose["pel"] + r3d.v(j * math.sin(t * 61), j * math.sin(t * 47 + 1), 0)
        for sd, ph in (("L", 0.0), ("R", 2.0)):
            pose["hand" + sd] = pose["hand" + sd] + r3d.v(0.004 * k * math.sin(t * 73 + ph), 0, 0)
    return pose


def effort_marks(ctx, cam, t, J):
    """Marcas de esforço (3 traços curtos à volta da cabeça) e gotas de suor quando faz força."""
    k = strain(t)
    if k <= 0.02:
        return
    hc = J["head"]
    if cam.depth(hc) < 0.3:
        return
    cx, cy = cam.px(hc)
    r = r3d.HEAD_R * cam.scale(hc)
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, ang in enumerate((-2.4, -1.57, -0.75)):
        wob = 0.10 * math.sin(t * 30 + i)
        a = ang + wob
        r0, r1 = r * 1.35, r * (1.75 + 0.1 * math.sin(t * 25 + i))
        ctx.move_to(cx + math.cos(a) * r0, cy + math.sin(a) * r0)
        ctx.line_to(cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        ctx.set_line_width(max(2.0, r * 0.14))
        ctx.set_source_rgba(1, 1, 1, 0.9 * k)
        ctx.stroke()
    # gota de suor
    u = (t * 1.7) % 1.0
    sx, sy = cx + r * 1.1, cy - r * 0.2 + u * r * 1.2
    ctx.move_to(sx, sy - r * 0.22)
    ctx.curve_to(sx + r * 0.16, sy, sx + r * 0.12, sy + r * 0.16, sx, sy + r * 0.16)
    ctx.curve_to(sx - r * 0.12, sy + r * 0.16, sx - r * 0.16, sy, sx, sy - r * 0.22)
    ctx.set_source_rgba(0.75, 0.88, 1.0, 0.85 * k * (1 - u))
    ctx.fill()
    ctx.restore()


def end_crumbs(ctx, cam, t, lightc):
    """Migalhas quando a mão direita escorrega do rebordo e quando o cotovelo/joelho batem na borda."""
    rnd = random.Random(88)
    for (t0, n, src) in ((E_SLIP, 26, HANDR0), (E_REGRAB, 10, HANDR0), (E_ELBOW, 10, _lip(0.16, 0.05)),
                         (E_KNEE, 12, _lip(-0.13, 0.03))):
        for i in range(n):
            ts = t0 + rnd.uniform(0, 0.25)
            age = t - ts
            if age < 0 or age > 1.1:
                continue
            p = src + r3d.v(rnd.uniform(-0.08, 0.08), 0, rnd.uniform(-0.12, -0.02)) \
                + r3d.v(rnd.uniform(-0.2, 0.2), rnd.uniform(-0.1, 0.3), rnd.uniform(-0.4, -0.05)) * age \
                + r3d.v(0, -4.9 * age * age, 0)
            if cam.depth(p) < 0.15:
                continue
            sx, sy = cam.px(p)
            rr = max(1.3, rnd.uniform(0.005, 0.016) * cam.scale(p))
            al = 0.95 * (1 - age / 1.1)
            ctx.arc(sx, sy, rr, 0, 2 * math.pi)
            ctx.set_source_rgba(0.42, 0.38, 0.34, al)
            ctx.fill_preserve()
            ctx.set_source_rgba(0, 0, 0, 0.6 * al)
            ctx.set_line_width(0.8)
            ctx.stroke()
        puff(ctx, cam, src + r3d.v(0, 0, -0.02), t - t0, lightc + 0.25, size=0.05, n=7, seed=int(t0 * 10))


# ---------------------------------------------------------------- câmara
CAM0 = (r3d.v(0.40, 0.80, ZW - 0.60), r3d.v(0.21, -0.02, ZW + 0.03))   # frame 0 / último: a mão na borda, vista de cima
FOV0 = 50.0


def cam_fall(t, yc):
    """Por cima e atrás (do lado do centro), a olhar para baixo: vê-se o fundo do poço a fugir."""
    sway = 0.05 * math.sin(t * 2.1) + 0.03 * math.sin(t * 3.7)
    pos = r3d.v(sway, yc + 2.05, -0.55)
    tgt = r3d.v(0.0, yc - 0.95, ZW - 0.30)
    return pos, tgt


CAM_BOT = r3d.v(0.25, None, -R + 0.42)


def cam_bottom(t):
    """No fundo: alto, junto à parede oposta, a olhar para ele (para baixo) ou para a luz (para cima)."""
    pos = r3d.v(0.22 + 0.04 * math.sin(t * 1.3), FLOOR + 2.55 + 0.05 * math.sin(t * 2 * math.pi / 2.4), -R + 0.42)
    down = r3d.v(0.0, FLOOR + 0.45, ZW - 0.50)
    up = r3d.v(0.0, 4.0, 0.1)
    return pos, down, up


def climb_cam_off(t):
    """Altura da câmara em relação à bacia na subida (mais perto no fim, para a passagem pela borda)."""
    return -1.85 + 0.75 * ease((t - 18.0) / 1.3)


def cam_low(t, yc):
    """Do lado oposto do poço, mais abaixo, a olhar para cima: ele contra a parede e a boca lá em cima."""
    sway = 0.07 * math.sin(t * 1.7) + 0.03 * math.sin(t * 2.9)
    y = max(FLOOR + 1.0, yc + climb_cam_off(t))
    pos = r3d.v(sway - 0.22, y, -0.45 - 0.75 * (1 - ease((t - 13.0) / 2.2)))
    tgt = r3d.v(0.04, yc + 1.55, ZW - 0.30)
    return pos, tgt


def _ang(pos, tgt):
    d = tgt - pos
    return math.atan2(d[0], d[2]), math.atan2(d[1], math.hypot(d[0], d[2]))


def _mixcam(pa, aa, pb, ab, k):
    pos = r3d.lerp(pa, pb, k)
    return pos, aa[0] + (ab[0] - aa[0]) * k, aa[1] + (ab[1] - aa[1]) * k


# tempos da câmara no fundo
TC_BOT = (T_IMPACT + 0.05, 10.05)      # da câmara de queda para a posição alta do fundo (a respirar)
TC_UP = (10.05, 10.62)                  # panorâmica para cima: a luz acende-se já no quadro
TC_DOWN = (11.15, 11.85)                # volta a ele: levanta a cabeça para a luz
TC_LOW = (12.20, 13.25)                # desce para a câmara da subida


def camera_at(t):
    """Um só plano: frame 0 do outro lado da boca -> queda colada (de cima) -> fundo (respira, olha para a luz,
    volta a ele) -> subida vista do lado oposto (de baixo) -> passa por cima da borda e fecha no frame 0."""
    yc = TR.cam_y(t)
    roll = 0.0
    fov = FOV
    if t < T_FALL0:
        pos, yaw, pitch, fov, roll = cam_hook(t)
    elif t < T_IMPACT + 0.05:
        pf, tf = cam_fall(t, yc)
        if t < T_FALL0 + 0.9:          # do último zoom (mão na raiz) para a câmara de queda
            k = ease((t - T_FALL0) / 0.9)
            p_, y_, pi_, f_, r_ = cam_hook(T_FALL0)
            yb, pb_ = _ang(pf, tf)
            pos = r3d.lerp(p_, pf, k)
            yaw, pitch = y_ + (yb - y_) * k, pi_ + (pb_ - pi_) * k
            fov = f_ + (FOV - f_) * k
        else:
            pos, (yaw, pitch) = pf, _ang(pf, tf)
        roll = 0.025 * math.sin(t * 1.9)
    elif t < TC_LOW[0]:
        pb, down, up = cam_bottom(t)
        a_down, a_up = _ang(pb, down), _ang(pb, up)
        if t < TC_BOT[1]:
            pf, tf = cam_fall(t, yc)
            k = ease((t - TC_BOT[0]) / (TC_BOT[1] - TC_BOT[0]))
            pos, yaw, pitch = _mixcam(pf, _ang(pf, tf), pb, a_down, k)
        elif t < TC_UP[1]:
            k = ease((t - TC_UP[0]) / (TC_UP[1] - TC_UP[0]))
            pos, yaw, pitch = _mixcam(pb, a_down, pb, a_up, k)
        elif t < TC_DOWN[0]:
            pos, (yaw, pitch) = pb, a_up
        else:
            k = ease((t - TC_DOWN[0]) / (TC_DOWN[1] - TC_DOWN[0]))
            pos, yaw, pitch = _mixcam(pb, a_up, pb, a_down, k)
    elif t < T_MANTLE - 0.10:
        pl, tl = cam_low(t, yc)
        if t < TC_LOW[1]:
            pb, down, up = cam_bottom(t)
            k = ease((t - TC_LOW[0]) / (TC_LOW[1] - TC_LOW[0]))
            pos, yaw, pitch = _mixcam(pb, _ang(pb, down), pl, _ang(pl, tl), k)
        else:
            pos, (yaw, pitch) = pl, _ang(pl, tl)
        roll = 0.02 * math.sin(t * 1.3)
    else:
        # fim: de lado à altura da borda para se ver o esforço; quando ele sai, sobe e fica a vê-lo ajoelhado
        pl, tl = cam_low(t, yc)
        SRp, SRt = r3d.v(-0.25, -0.10, -1.15), r3d.v(0.02, -0.35, ZW - 0.05)
        SIDEp, SIDEt = r3d.v(3.30, 1.05, ZW + 0.25), r3d.v(0.0, 0.62, ZW + 0.55)
        if t < 20.05:
            k = ease((t - (T_MANTLE - 0.10)) / (20.05 - (T_MANTLE - 0.10)))
            pos, yaw, pitch = _mixcam(pl, _ang(pl, tl), SRp, _ang(SRp, SRt), k)
            fov = FOV + (60.0 - FOV) * k
            roll = 0.02 * math.sin(t * 1.3) * (1 - k)
        elif t < E_KNEE:
            k = ease((t - 20.05) / (E_KNEE - 20.05))
            p1 = SRp + r3d.v(0.05, 0.25, 0.35) * k
            t1 = SRt + r3d.v(0, 0.35 * k, 0.10 * k)
            pos, (yaw, pitch) = p1, _ang(p1, t1)
            fov = 60.0 - 8.0 * k
        elif t < E_KNEEL:
            k = ease((t - E_KNEE) / (E_KNEEL - E_KNEE))
            p1 = SRp + r3d.v(0.05, 0.25, 0.35)
            t1 = SRt + r3d.v(0, 0.35, 0.10)
            pos, yaw, pitch = _mixcam(p1, _ang(p1, t1), SIDEp, _ang(SIDEp, SIDEt), k)
            fov = 52.0 + (50.0 - 52.0) * k
        else:
            k = ease((t - E_KNEEL) / (DUR - E_KNEEL))
            pos = SIDEp + r3d.v(-0.45, -0.08, 0.05) * k
            yaw, pitch = _ang(pos, SIDEt + r3d.v(0, 0.05 * k, 0))
            fov = 50.0 - 4.0 * k
    for f in [T_FALL0, E_SLIP, E_REGRAB, E_ELBOW]:   # solavancos secos
        u = t - f
        if 0 <= u < 0.22:
            e = 0.025 * (1 - u / 0.22) ** 2
            pos = pos + r3d.v(e * math.sin(u * 90), e * math.sin(u * 70 + 1), 0)
    return S.Cam(pos, yaw, pitch, roll, fov_deg=fov)


# zooms do gancho: (t, posição, alvo, fov); transição em murro (rápida) e deriva lenta dentro de cada plano
def cam_hook(t):
    """Gancho: grande plano da mão no rebordo (aproxima devagar e acompanha a mão), depois abre e desce com ele
    até à câmara da queda."""
    hk = hand_r_slide(min(t, T_EDGE + 0.2))
    tr = 0.5 * ease(t / (T_EDGE + 0.2))
    tgt = r3d.lerp(CAM0[1], hk + r3d.v(0, -0.02, -0.03), tr)
    pos = CAM0[0] + r3d.v(-0.03, -0.10, -0.06) * ease(t / (T_EDGE + 0.2))
    fov = FOV0 - 6.0 * ease(t / (T_EDGE + 0.2))
    if t > T_EDGE + 0.2:
        k = ease((t - (T_EDGE + 0.2)) / 1.0)
        pf, tf = cam_fall(t, TR.cam_y(t))
        ya, pa = _ang(pos, tgt)
        yb, pb = _ang(pf, tf)
        pos2 = r3d.lerp(pos, pf, k)
        return pos2, ya + (yb - ya) * k, pa + (pb - pa) * k, fov + (FOV - fov) * k, 0.02 * math.sin(t * 1.9) * k
    yaw, pitch = _ang(pos, tgt)
    return pos, yaw, pitch, fov, 0.0


FOV = 76.0


def _cam_y_track():
    """y de referência da câmara: segue a bacia com mola (atrasa-se nas quedas e alcança nas paragens)."""
    ys = np.array([pose_at(t)["pel"][1] for t in TR.ts])
    TR.raw_y = ys
    # no escorregão a câmara não acompanha logo: vê-se ele a descer meio corpo no quadro
    ys = ys - np.array([slip_off(t) * (1 - ease((t - T_SLIP[1] - 0.15) / 0.9)) for t in TR.ts])
    TR.cam_ys = spring_track(TR.ts, ys, omega=9.0)


def cam_y(t):
    return float(np.interp(t, TR.ts, TR.cam_ys))


# ---------------------------------------------------------------- luz
def light_params(t):
    """(warm, reach, cold, star, gold) à noite: `warm`/`reach` = luar nas paredes (alcance a partir da borda),
    `star` = disco da lua visível (sai de trás de uma nuvem em T_STAR), `gold` = quanto o céu já está aberto ao
    luar (1 no gancho e no fim = loop; 0 da queda até ao drop)."""
    k0 = ease((t - T_FALL0) / 1.3) if t >= T_FALL0 else 0.0
    if t < T_STAR:
        reach = 7.0 + (1.0 - 7.0) * k0
    else:
        k = ease((t - T_STAR) / 1.2)
        reach = 1.0 + 2.2 * k
        if t > DROP:
            reach = 3.2 + 3.8 * ease((t - DROP) / 7.0)
    if t < DROP:
        gold = 1.0 - k0
        if t >= T_STAR:
            gold = max(gold, 0.35 * ease((t - T_STAR) / 0.8))
    else:
        gold = 0.35 + 0.65 * ease((t - DROP) / 7.0)
    warm = 1.0 + 0.4 * gold
    cold = 1.0
    if t < T_FALL0 + 0.6:
        star = 1.0 - ease((t - T_FALL0) / 0.6) if t >= T_FALL0 else 1.0
    elif t < T_STAR:
        star = 0.0
    else:
        star = ease((t - T_STAR) / 0.45)
    return warm, reach, cold, star, gold


# ---------------------------------------------------------------- saliências com nome
class Ledge:
    """Laje de pedra a sair da parede; nome pintado no tampo. Parte-se em 3 pedaços em `tb`."""
    WID, DEP, THK = 1.05, 0.42, 0.20

    def __init__(self, L):
        self.L = L
        self.ang = math.acos(L["x"] / R)
        n, tng, up = SH.wall_frame(self.ang)
        self.N, self.T, self.U = n, tng, up
        self.O = SH.wall_point(self.ang, L["y"])
        rnd = random.Random(L["seed"])
        w, d = self.WID, self.DEP
        m = 14
        front = []
        for i in range(m + 1):
            a = i / m
            tt = w / 2 - w * a
            nn = d * (1 - abs(2 * tt / w) ** 3.2) ** 0.5 + rnd.uniform(-0.03, 0.03)
            front.append((tt, max(0.05, nn)))
        self.top = [(-w / 2, -0.05)] + [(w / 2, -0.05)] + front[1:-1]
        cuts = [-0.20 + rnd.uniform(-0.05, 0.05), 0.22 + rnd.uniform(-0.05, 0.05)]
        self.cuts = cuts
        # pedaços: fatias em t (o mais junto à parede fica como toco)
        self.chunks = []
        edges = [-w / 2 - 0.01] + cuts + [w / 2 + 0.01]
        for j in range(3):
            lo, hi = edges[j], edges[j + 1]
            poly = self._clip(lo, hi)
            spin = r3d.norm(r3d.v(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
            vel = self.N * rnd.uniform(0.35, 0.7) + self.T * (0.9 * (j - 1) + rnd.uniform(-0.25, 0.25))
            self.chunks.append(dict(poly=poly, spin=spin, w=rnd.uniform(2.5, 5.5) * (1 if j % 2 else -1),
                                    vel=vel + r3d.v(0, rnd.uniform(-1.6, -0.6), 0), lo=lo, hi=hi))
        self.pebbles = []
        for i in range(16):
            self.pebbles.append(dict(t=rnd.uniform(-w / 2, w / 2), n=rnd.uniform(0.05, d),
                                     v=self.N * rnd.uniform(0.2, 1.2) + self.T * rnd.uniform(-1, 1)
                                     + r3d.v(0, rnd.uniform(-1.5, 0.8), 0),
                                     r=rnd.uniform(0.018, 0.045), sd=rnd.random() * 9))

    def _clip(self, lo, hi):
        """Fatia do contorno do tampo entre t=lo e t=hi (polígono convexo-ish em (t, n))."""
        pts = []
        poly = self.top
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            ina, inb = lo <= a[0] <= hi, lo <= b[0] <= hi
            if ina:
                pts.append(a)
            for c in (lo, hi):
                if (a[0] - c) * (b[0] - c) < 0:
                    k = (c - a[0]) / (b[0] - a[0])
                    pts.append((c, a[1] + (b[1] - a[1]) * k))
        # ordenar por ângulo à volta do centro
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        pts.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
        return pts

    def P(self, tt, nn, hh=0.0):
        return self.O + self.T * tt + self.N * nn + self.U * hh

    # -- desenho
    def draw(self, ctx, cam, t, lightc):
        L = self.L
        tb = L["tb"]
        if t >= T_RESTORE:      # loop: inteiras outra vez (nesta altura nenhuma está no quadro)
            self._slab(ctx, cam, self.top, lambda p: p, lightc, text=True)
            return
        if t < tb:
            crack = 0.0 if t < L["tg"] + 0.05 else min(1.0, (t - L["tg"] - 0.05) / (tb - L["tg"] - 0.05))
            self._slab(ctx, cam, self.top, lambda p: p, lightc, text=True, crack=crack)
            return
        # partiu-se toda: na parede fica só a cicatriz (a textura)

    def chunk_xf(self, c, t):
        """Transformação rígida do pedaço c no instante t (depois de partir)."""
        tau = t - self.L["tb"]
        cen = self.P((c["lo"] + c["hi"]) / 2, self.DEP * 0.45, -self.THK / 2)
        g = 9.0
        off = c["vel"] * tau + r3d.v(0, -0.5 * g * tau * tau, 0)
        p = cen + off
        # chão: pára
        if p[1] < FLOOR + 0.12:
            # instante do contacto
            a, b, cc = -0.5 * g, c["vel"][1], cen[1] - (FLOOR + 0.12)
            disc = b * b - 4 * a * cc
            t_hit = (-b - math.sqrt(max(disc, 0))) / (2 * a)
            off = c["vel"] * t_hit + r3d.v(0, -0.5 * g * t_hit * t_hit, 0)
            off = r3d.v(off[0], FLOOR + 0.12 - cen[1], off[2])
            tau = t_hit
        # manter dentro do poço
        q = cen + off
        rr = math.hypot(q[0], q[2])
        if rr > R - 0.35:
            f = (R - 0.35) / rr
            off = r3d.v(q[0] * f - cen[0], off[1], q[2] * f - cen[2])
        ang = c["w"] * tau
        return cen, off, c["spin"], ang

    def draw_chunks(self, ctx, cam, t, lightc):
        if t < self.L["tb"] or t >= T_RESTORE:
            return
        lightc = lightc + 0.22             # pedaços legíveis mesmo no escuro do fundo
        items = []
        for c in self.chunks:
            cen, off, ax, ang = self.chunk_xf(c, t)
            Rm = _rot(ax, ang)

            def X(p, cen=cen, off=off, Rm=Rm):
                return cen + off + Rm @ (p - cen)
            items.append((cam.depth(cen + off), c, X))
        items.sort(key=lambda it: -it[0])
        for _, c, X in items:
            self._slab(ctx, cam, c["poly"], X, lightc, text=True, clip_poly=c["poly"], thick=0.13)
        # pedrinhas
        tau = t - self.L["tb"]
        for pb in self.pebbles:
            p0_ = self.P(pb["t"], pb["n"], -0.05)
            p = p0_ + pb["v"] * tau + r3d.v(0, -0.5 * 9.0 * tau * tau, 0)
            if p[1] < FLOOR + pb["r"]:
                p = r3d.v(p[0], FLOOR + pb["r"], p[2])
            if cam.depth(p) < 0.2:
                continue
            sx, sy = cam.px(p)
            rr = max(1.2, pb["r"] * cam.scale(p))
            ctx.save()
            ctx.translate(sx, sy)
            ctx.rotate(pb["sd"] + tau * 6)
            ctx.scale(1.0, 0.75)
            ctx.arc(0, 0, rr, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgb(*(np.clip(lightc * 0.30, 0, 1)))
            ctx.fill_preserve()
            ctx.set_source_rgba(0, 0, 0, 0.6)
            ctx.set_line_width(1.0)
            ctx.stroke()

    def _slab(self, ctx, cam, poly, X, lightc, text=False, crack=0.0, thick=None, clip_poly=None):
        thick = self.THK if thick is None else thick
        topw = [X(self.P(a, b, 0.0)) for a, b in poly]
        # o fundo encolhe para a parede (cunha)
        botw = [X(self.P(a * 0.92, -0.05 + (b + 0.05) * 0.35, -thick)) for a, b in poly]
        if min(cam.depth(p) for p in topw + botw) < 0.12:
            return
        n = len(poly)
        faces = []
        cen = sum(topw) / n
        for i in range(n):
            j = (i + 1) % n
            quad = [topw[i], topw[j], botw[j], botw[i]]
            fc = sum(quad) / 4
            nrm = np.cross(quad[1] - quad[0], quad[3] - quad[0])
            if np.dot(nrm, fc - cen) < 0:
                nrm = -nrm
            if cam.facing(fc, nrm):
                faces.append((cam.depth(fc), quad, nrm))
        faces.sort(key=lambda f: -f[0])
        base = np.array((0.36, 0.34, 0.32))
        for _, quad, nrm in faces:
            nn = r3d.norm(nrm)
            k = 0.55 + 0.35 * max(0.0, nn[1]) + 0.10 * abs(nn[0])
            self._poly(ctx, cam, quad, np.clip(base * k * lightc, 0, 1))
        # tampo
        topn = r3d.norm(X(self.O + self.U) - X(self.O))       # normal do tampo (roda com o pedaço)
        if cam.facing(cen, topn):
            k = 0.75 + 0.45 * max(0.0, topn[1])
            col = np.clip(base * k * lightc, 0, 1)
            self._poly(ctx, cam, topw, col, grad=True)
            if text:
                self._text(ctx, cam, X, topw, lightc)
            if crack > 0:
                self._crack(ctx, cam, X, crack)
        else:
            bot = [X(self.P(a * 0.92, -0.05 + (b + 0.05) * 0.35, -thick)) for a, b in poly]
            self._poly(ctx, cam, bot, np.clip(base * 0.25 * lightc, 0, 1))

    def _poly(self, ctx, cam, pts, col, grad=False):
        ctx.new_path()
        ctx.move_to(*cam.px(pts[0]))
        for p in pts[1:]:
            ctx.line_to(*cam.px(p))
        ctx.close_path()
        if grad:
            a, b = cam.px(pts[0]), cam.px(pts[len(pts) // 2])
            g = cairo.LinearGradient(a[0], a[1], b[0], b[1])
            g.add_color_stop_rgb(0, *(col * 0.82))
            g.add_color_stop_rgb(1, *np.clip(col * 1.12, 0, 1))
            ctx.set_source(g)
        else:
            ctx.set_source_rgb(*col)
        ctx.fill_preserve()
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(max(1.0, 0.010 * cam.scale(pts[0])))
        ctx.set_source_rgba(0.02, 0.02, 0.025, 0.85)
        ctx.stroke()

    def _text(self, ctx, cam, X, topw, lightc):
        """Nome pintado no tampo: base ao longo da parede, letras de pé para quem olha de cima/de trás."""
        L = self.L
        C = X(self.P(0.0, self.DEP * 0.45, 0.002))
        Tx = X(self.P(0.1, self.DEP * 0.45, 0.002)) - C
        Ny = X(self.P(0.0, self.DEP * 0.45 + 0.1, 0.002)) - C
        if min(cam.depth(C), cam.depth(C + Tx * 5), cam.depth(C - Tx * 5)) < 0.3:
            return
        p0_ = np.array(cam.px(C))
        px_ = np.array(cam.px(C + Tx)) - p0_
        py_ = np.array(cam.px(C + Ny)) - p0_
        det = px_[0] * py_[1] - px_[1] * py_[0]
        if abs(det) < 4.0 or max(abs(px_).max(), abs(py_).max()) > 2000:
            return                       # pedaço de perfil ou colado à câmara: a transformação degenera
        ctx.save()
        # recorte pelo tampo projetado
        ctx.new_path()
        ctx.move_to(*cam.px(topw[0]))
        for p in topw[1:]:
            ctx.line_to(*cam.px(p))
        ctx.close_path()
        ctx.clip()
        # local (1 unidade = 0,1 m): x ao longo de T, y para fora da parede (para quem olha, é "para baixo")
        ctx.transform(cairo.Matrix(px_[0], px_[1], py_[0], py_[1], p0_[0], p0_[1]))
        fo = cairo.FontOptions()
        fo.set_hint_style(cairo.HINT_STYLE_NONE)
        fo.set_hint_metrics(cairo.HINT_METRICS_OFF)
        ctx.set_font_options(fo)
        size = 1.55
        sp = size * 0.14
        s = L["name"]
        ctx.select_font_face(labels.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)
        wid = sum(ctx.text_extents(ch).x_advance + sp for ch in s) - sp
        maxw = (self.WID - 0.16) * 10
        if wid > maxw:
            k = maxw / wid
            ctx.scale(k, k)
        xx = -wid / 2
        ctx.new_path()
        for ch in s:
            ctx.move_to(xx, size * 0.36)
            ctx.text_path(ch)
            xx += ctx.text_extents(ch).x_advance + sp
        bright = 0.72 + 0.28 * float(np.clip(lightc.mean(), 0, 1))
        col = np.clip(np.array(L["col"]) * bright, 0, 1)
        ctx.set_source_rgba(0.05, 0.03, 0.02, 0.70)
        ctx.set_line_width(0.16)
        ctx.stroke_preserve()
        ctx.set_source_rgba(*col, 0.95)
        ctx.fill()
        ctx.restore()

    def _crack(self, ctx, cam, X, k):
        rnd = random.Random(self.L["seed"] * 7)
        for c in self.cuts:
            pts = []
            m = 7
            for i in range(m + 1):
                a = i / m
                if a > k:
                    break
                pts.append(X(self.P(c + rnd.uniform(-0.03, 0.03), self.DEP * (1 - a) + 0.02, 0.003)))
            if len(pts) < 2:
                continue
            ctx.new_path()
            ctx.move_to(*cam.px(pts[0]))
            for p in pts[1:]:
                ctx.line_to(*cam.px(p))
            ctx.set_line_width(max(1.5, 0.014 * cam.scale(pts[0])))
            ctx.set_source_rgba(0.02, 0.02, 0.02, 0.95)
            ctx.stroke()


def _rot(ax, ang):
    ax = r3d.norm(np.asarray(ax, float))
    x, y, z = ax
    c, s = math.cos(ang), math.sin(ang)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


# ---------------------------------------------------------------- pó, luz, efeitos
def dust_impact(ctx, cam, t, lightc):
    """Nuvem de pó no fundo depois do impacto (anel que se espalha e assenta)."""
    u = t - T_IMPACT
    if u < 0 or u > 3.2:
        return
    rnd = random.Random(7)
    cen = r3d.v(0.0, FLOOR, ZW - 0.6)
    ctx.save()
    for i in range(46):
        a = rnd.uniform(0, 2 * math.pi)
        sp = rnd.uniform(0.8, 2.6)
        d = sp * (1 - math.exp(-u * 2.2)) / 2.2 * 2.2
        p = cen + r3d.v(math.cos(a) * d, 0.05 + rnd.uniform(0.0, 0.5) * (1 - math.exp(-u * 3)), math.sin(a) * d * 0.8)
        q = math.hypot(p[0], p[2])
        if q > R - 0.1:
            p = r3d.v(p[0] * (R - 0.1) / q, p[1], p[2] * (R - 0.1) / q)
        if cam.depth(p) < 0.3:
            continue
        sx, sy = cam.px(p)
        rr = (0.18 + 0.35 * u) * rnd.uniform(0.6, 1.3) * cam.scale(p)
        al = 0.22 * math.exp(-u * 1.1) * min(1.0, u * 8)
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, rr)
        c = np.clip(lightc * 0.6 + 0.30, 0, 1)
        al *= 1.6
        g.add_color_stop_rgba(0, *c, al)
        g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g)
        ctx.arc(sx, sy, rr, 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()


def puff(ctx, cam, p, u, lightc, size=0.10, n=6, seed=0):
    """Pó pequeno na mão a agarrar a pedra (u = segundos desde o contacto)."""
    if u < 0 or u > 0.6:
        return
    rnd = random.Random(seed)
    for i in range(n):
        d = r3d.v(rnd.uniform(-1, 1), rnd.uniform(-0.6, 0.2), rnd.uniform(-1, -0.2))
        q = p + d * (0.05 + 0.25 * u)
        if cam.depth(q) < 0.2:
            continue
        sx, sy = cam.px(q)
        rr = (size + 0.12 * u) * cam.scale(q) * rnd.uniform(0.6, 1.2)
        al = 0.35 * (1 - u / 0.6) ** 1.5
        g = cairo.RadialGradient(sx, sy, 0, sx, sy, rr)
        c = np.clip(lightc * 0.55 + 0.15, 0, 1)
        g.add_color_stop_rgba(0, *c, al)
        g.add_color_stop_rgba(1, *c, 0)
        ctx.set_source(g)
        ctx.arc(sx, sy, rr, 0, 2 * math.pi)
        ctx.fill()


def motes(ctx, cam, t, inten, warm):
    """Partículas de pó a flutuar na luz (dão profundidade e volume ao poço)."""
    if inten < 0.02:
        return
    rnd = random.Random(11)
    yc = cam.pos[1]
    for i in range(140):
        a = rnd.uniform(0, 2 * math.pi)
        r = R * math.sqrt(rnd.random()) * 0.92
        span = 7.0
        y = yc - span / 2 + ((rnd.random() * span - t * rnd.uniform(0.05, 0.25)) % span)
        p = r3d.v(r * math.cos(a) + 0.05 * math.sin(t + i), y, r * math.sin(a))
        dd = cam.depth(p)
        if dd < 0.3 or dd > 9:
            continue
        sx, sy = cam.px(p)
        if not (-20 < sx < W + 20 and -20 < sy < H + 20):
            continue
        lc = SH.light(p[1], warm=warm[0], reach=warm[1])
        b = float(np.clip(lc.mean(), 0, 1.5))
        al = inten * 0.5 * b * rnd.uniform(0.3, 1.0) * min(1.0, (9 - dd) / 3)
        if al < 0.02:
            continue
        rr = max(0.9, 0.008 * cam.scale(p))
        ctx.set_source_rgba(*np.clip(lc / max(lc.max(), 1e-3), 0, 1), al)
        ctx.arc(sx, sy, rr, 0, 2 * math.pi)
        ctx.fill()


def draw_star(ctx, cam, t, star, pulse=0.0):
    """A lua, alta por cima da boca: disco pálido com manchas e halo; sai de trás de uma nuvem escura."""
    p = r3d.v(0.15, 9.0, 0.25)
    if cam.depth(p) < 0.5:
        return
    sx, sy = cam.px(p)
    rr = 0.55 * cam.scale(p)
    if not (-rr * 8 < sx < W + rr * 8 and -rr * 8 < sy < H + rr * 8):
        return
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    for (k, a) in ((7.0, 0.10), (3.2, 0.20), (1.6, 0.35)):
        g = cairo.RadialGradient(sx, sy, rr * 0.8, sx, sy, rr * k)
        g.add_color_stop_rgba(0, 0.75, 0.82, 1.0, a * (0.4 + 0.6 * star) * (1 + 0.1 * pulse))
        g.add_color_stop_rgba(1, 0.75, 0.82, 1.0, 0)
        ctx.set_source(g)
        ctx.arc(sx, sy, rr * k, 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()
    ctx.arc(sx, sy, rr, 0, 2 * math.pi)
    g = cairo.RadialGradient(sx - rr * 0.3, sy - rr * 0.3, rr * 0.1, sx, sy, rr)
    g.add_color_stop_rgb(0, 0.97, 0.97, 1.0)
    g.add_color_stop_rgb(1, 0.78, 0.82, 0.92)
    ctx.set_source(g)
    ctx.fill()
    rnd = random.Random(4)
    for _ in range(6):
        a_, d_ = rnd.uniform(0, 6.3), rnd.uniform(0, 0.6)
        ctx.arc(sx + math.cos(a_) * d_ * rr, sy + math.sin(a_) * d_ * rr, rr * rnd.uniform(0.10, 0.22), 0, 2 * math.pi)
        ctx.set_source_rgba(0.55, 0.60, 0.72, 0.35)
        ctx.fill()
    # nuvem escura que tapa a lua e desliza para o lado quando ela "acende"
    cover = 1.0 - star
    if cover > 0.01:
        off = (1 - cover) * rr * 4.0
        ctx.save()
        ctx.translate(sx + off, sy)
        ctx.scale(2.6, 1.0)
        g = cairo.RadialGradient(0, 0, rr * 0.4, 0, 0, rr * 1.6)
        g.add_color_stop_rgba(0, 0.03, 0.035, 0.05, 0.97)
        g.add_color_stop_rgba(1, 0.03, 0.035, 0.05, 0.0)
        ctx.set_source(g)
        ctx.arc(0, 0, rr * 1.6, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()


def slip_pebbles(ctx, cam, t, lightc):
    """Pedrinhas e pó a soltarem-se dos pés no escorregão (caem para a câmara, que está por baixo)."""
    u0 = t - T_SLIP[0]
    if u0 < 0 or u0 > 1.4:
        return
    rnd = random.Random(31)
    for i in range(22):
        ts = T_SLIP[0] + rnd.uniform(0.0, 0.45)
        u = t - ts
        if u < 0 or u > 1.0:
            continue
        side = "L" if i % 2 else "R"
        p0_ = pose_at(ts)["foot" + side] + r3d.v(rnd.uniform(-0.08, 0.08), -0.03, rnd.uniform(-0.04, 0.02))
        v0 = r3d.v(rnd.uniform(-0.4, 0.4), rnd.uniform(-0.5, 0.3), rnd.uniform(-0.6, -0.1))
        p = p0_ + v0 * u + r3d.v(0, -4.9 * u * u, 0)
        if cam.depth(p) < 0.2:
            continue
        sx, sy = cam.px(p)
        rr = max(1.5, rnd.uniform(0.012, 0.03) * cam.scale(p))
        ctx.arc(sx, sy, rr, 0, 2 * math.pi)
        ctx.set_source_rgba(*np.clip(lightc * 0.35, 0, 1), 0.95)
        ctx.fill_preserve()
        ctx.set_source_rgba(0, 0, 0, 0.7)
        ctx.set_line_width(1.2)
        ctx.stroke()
    for side in ("L", "R"):
        puff(ctx, cam, pose_at(T_SLIP[0] + 0.1)["foot" + side], u0 - 0.1, lightc, size=0.12, n=7, seed=5 if side == "L" else 6)


def vignette(ctx, a=0.55):
    g = cairo.RadialGradient(W / 2, H * 0.48, H * 0.30, W / 2, H * 0.48, H * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, a)
    ctx.set_source(g)
    ctx.paint()


# ---------------------------------------------------------------- frame
SH = None
PROPS = None
LEDGE_OBJS = []
SYNC = None


def init_world():
    global SH, LEDGE_OBJS, SYNC
    setup()
    SH = S.Shaft(R=R, depth=-FLOOR, seed=22)
    LEDGE_OBJS = [Ledge(L) for L in LEDGES]
    global PROPS
    S.set_night(True)
    PROPS = S.Forest(R, seed=7)
    TR.cam_y = cam_y
    _cam_y_track()
    from lib.beats import BeatSync
    SYNC = BeatSync.grid(129.2, DROP, DUR + 1)


def fig_color(y, warm, reach, star_k, cold=1.0):
    lc = SH.light(y, warm=warm, reach=reach, cold=cold)
    lum = np.clip(lc / 1.5, 0, 1)
    col = 0.50 + 0.60 * lum
    col = col * np.array((0.97, 0.985, 1.0))
    return np.clip(col, 0, 0.975), lc


def hand_contacts(t):
    """Instantes (t) em que uma mão agarra na subida (para o pó e o som)."""
    out = []
    if t < DROP - 1:
        return out
    return out


def render_frame(t, fi=0, light=None):
    cam = camera_at(t)
    warm, reach, cold, star, gold = light_params(t)
    pul = SYNC.pulse(t) * (1 - ease((t - 19.6) / 0.5)) if t >= DROP else 0.0
    warm_eff = warm * (1.0 + 0.10 * pul)
    # desfoque de movimento das paredes: velocidade vertical da câmara
    c1, c2 = camera_at(max(0.0, t - 1 / 60)), camera_at(min(DUR, t + 1 / 60))
    vy = abs(c2.pos[1] - c1.pos[1]) * 30.0
    vblur = min(0.34 if t < 19.0 else 0.12, vy * 0.045) * (1 - ease((t - 20.0) / 0.4))
    img = SH.render(cam, w=W // 2, h=H // 2, vblur=vblur, warm=warm_eff, reach=reach, cold=cold, gold=gold,
                    soft=max(1 - ease((t - 1.0) / 0.6), ease((t - 19.7) / 0.5)))
    surf = S.surface_from(img, W, H)
    ctx = cairo.Context(surf)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    draw_star(ctx, cam, t, star, pul)
    PROPS.draw(ctx, cam, t, gold)
    motes(ctx, cam, t, 0.55 if t > T_IMPACT else 0.3, (warm_eff, reach))
    # saliências (por profundidade) e pedaços
    for lo in sorted(LEDGE_OBJS, key=lambda o: -cam.depth(o.O)):
        lc = SH.light(lo.L["y"], warm=warm_eff, reach=reach, cold=cold)
        lo.draw(ctx, cam, t, lc)
    pool = 0.0 if t < T_STAR else ease((t - T_STAR - 0.25) / 0.9) * (1 - ease((t - 13.6) / 1.5))
    pose = pose_at(t)
    J = r3d.solve(pose)
    draw_minds(ctx, cam, t, SH.light(J["chest"][1], warm=warm_eff, reach=reach, cold=cold), pul)
    slide_fx(ctx, cam, t, SH.light(0.0, warm=warm_eff, reach=reach, cold=cold))
    fc, flc = fig_color(J["chest"][1], warm_eff, reach, star, cold)
    if pool > 0.01:
        fc = np.clip(fc + pool * np.array((0.10, 0.15, 0.30)), 0, 0.975)
    dust_impact(ctx, cam, t, SH.light(FLOOR, warm=warm_eff, reach=reach, cold=cold))
    if pool > 0.01:      # a luz quente lá de cima chega até ele
        r3d.glow(ctx, cam, r3d.v(0.0, FLOOR + 0.02, ZW - 0.55), 1.1, 1.3 * pool, col=(0.55, 0.66, 0.98), flat=0.45)
    # pedaços que estão por trás do boneco primeiro
    dfig = cam.depth(J["chest"])
    for lo in LEDGE_OBJS:
        lc = SH.light(lo.L["y"], warm=warm_eff, reach=reach, cold=cold)
        lo.draw_chunks(ctx, cam, t, lc) if lo.L["tb"] <= t < T_RESTORE and _chunks_behind(lo, cam, t, dfig) else None
    far_side = "L" if cam.depth(J["hipL"]) > cam.depth(J["hipR"]) else "R"
    global HAND_COL
    dch = cam.depth(J["chest"])
    hands = []
    for sd in ("L", "R"):
        fw, cu = hand_spec(t, J, sd)
        col = tuple(fc * 0.88) if sd == far_side else tuple(fc)
        hands.append((cam.depth(J["hand" + sd]) > dch + 0.08, sd, fw, cu, col))
    for behind, sd, fw, cu, col in hands:          # mãos por trás do tronco: antes do boneco
        if behind:
            draw_hand(ctx, cam, J, sd, fw, cu, col=col)
    r3d.draw_figure(ctx, cam, J, white=tuple(fc), far=tuple(fc * 0.88), lw=0.020, far_side=far_side)
    for behind, sd, fw, cu, col in hands:
        if not behind:
            draw_hand(ctx, cam, J, sd, fw, cu, col=col)
    for lo in LEDGE_OBJS:
        if lo.L["tb"] <= t < T_RESTORE and not _chunks_behind(lo, cam, t, dfig):
            lc = SH.light(lo.L["y"], warm=warm_eff, reach=reach, cold=cold)
            lo.draw_chunks(ctx, cam, t, lc)
    # pó das mãos na subida
    for (tc, side) in GRABS:
        if 0 <= t - tc < 0.6:
            pz = pose_at(tc)["hand" + side]
            puff(ctx, cam, pz, t - tc, flc, seed=int(tc * 100))
    slip_pebbles(ctx, cam, t, flc)
    if t > T_MANTLE:
        end_crumbs(ctx, cam, t, flc)
        effort_marks(ctx, cam, t, J)
    if 0 <= t - T_PUNCH[1] < 0.6:
        puff(ctx, cam, r3d.v(-0.40, FLOOR + 0.05, ZW - 0.62), t - T_PUNCH[1], flc + 0.3, size=0.14, n=9, seed=12)
    vignette(ctx, 0.50 if t < DROP else 0.42)
    # nome
    # (sem nome por cima do boneco: pedido do dono, v7)
    return surf


def _chunks_behind(lo, cam, t, dfig):
    cen, off, _, _ = lo.chunk_xf(lo.chunks[1], t)
    return cam.depth(cen + off) > dfig


GRABS = []


def compute_grabs():
    """Contactos das mãos na subida: quando o progresso do movimento de uma mão chega ao fim."""
    from lib2.climb import _limb
    out = []
    prev = {}
    for t in np.arange(DROP, T_MANTLE, 1 / 120):
        s = TR.s_at(t)
        for side, par in (("R", 0), ("L", 1)):
            k, w = _limb(s, par, 0.5)
            key = (side, k)
            if w >= 1.0 and key not in prev and k >= 1:
                prev[key] = t
                out.append((float(t), side))
    for (tt, sd) in ((T_MANTLE + 0.30, "R"), (19.95, "L")):
        out.append((tt, sd))
    return out



# ---------------------------------------------------------------- presas da subida (estados de espírito)
MIND_HOLDS = []


MIND_WORDS_PRE = ["HOPE", "BELIEF", "COURAGE", "PRIDE", "FOCUS", "DRIVE", "CALM"]
MIND_WORDS_POST = ["ANGER", "HUNGER", "FIRE", "WILL", "FAITH", "RESOLVE", "STRENGTH"]


def _minds():
    """Cada agarrão da subida (na batida) cai numa pedra com um estado de espírito; ANGER é o agarrão forte
    logo a seguir ao escorregão (regresso do baixo)."""
    global MIND_HOLDS
    MIND_HOLDS = []
    grabs = sorted(g for g in GRABS if DROP + 0.2 < g[0] < T_MANTLE)
    pre = [g for g in grabs if g[0] < T_SLIP[0]]
    post = [g for g in grabs if g[0] >= T_SLIP[1] - 0.02]
    words = MIND_WORDS_PRE[:len(pre)]
    for (tc, side), name in list(zip(pre, words)) + list(zip(post, MIND_WORDS_POST)):
        hand = pose_at(tc)["hand" + side]
        sg = 1 if side == "R" else -1
        wy = float(hand[1] + 0.02)
        same = sorted(m["wy"] for m in MIND_HOLDS if m["side"] == side)
        if any(abs(wy - e) < 0.44 for e in same):     # depois do escorregão: não pisar as palavras de baixo
            below = [e for e in same if e <= wy + 0.44]
            above = [e for e in same if e > wy + 0.44]
            lo = max(below) if below else wy - 1.0
            wy = (lo + min(above)) / 2 if above else lo + 0.46
            wy = max(wy, lo + 0.44)
        MIND_HOLDS.append(dict(name=name, t=tc, side=side, hand=hand, sg=sg,
                               wx=float(np.clip(hand[0] + sg * 0.40, -0.75, 0.62)), wy=wy))
    print("presas:", [(m["name"], round(m["t"], 2)) for m in MIND_HOLDS], file=sys.stderr)


def _wall_text(ctx, cam, s, wx, wy, size, stretch, fill, stroke=None, lw=0.0, scale=1.0):
    """Texto pintado na parede (plano tangente em x = wx), centrado em (wx, wy). Unidade local = 0,1 m."""
    ang = math.acos(max(-1.0, min(1.0, wx / R)))
    n, tng, up = SH.wall_frame(ang)
    C = SH.wall_point(ang, wy, inset=0.012)
    if cam.depth(C) < 0.3:
        return
    if min(cam.depth(C + tng * 0.4), cam.depth(C - tng * 0.4)) < 0.3:
        return
    p0_ = np.array(cam.px(C))
    px_ = np.array(cam.px(C + tng * 0.1)) - p0_
    py_ = np.array(cam.px(C - up * 0.1 * stretch)) - p0_
    det = px_[0] * py_[1] - px_[1] * py_[0]
    if abs(det) < 4.0 or max(abs(px_).max(), abs(py_).max()) > 2000 or not (-3000 < p0_[0] < 4000 and -3000 < p0_[1] < 5000):
        return                           # quase de perfil ou fora do ecrã: a transformação degenera
    ctx.save()
    ctx.transform(cairo.Matrix(px_[0], px_[1], py_[0], py_[1], p0_[0], p0_[1]))
    ctx.scale(scale, scale)
    fo = cairo.FontOptions()
    fo.set_hint_style(cairo.HINT_STYLE_NONE)
    fo.set_hint_metrics(cairo.HINT_METRICS_OFF)
    ctx.set_font_options(fo)
    ctx.select_font_face(labels.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    sp = size * 0.16
    wid = sum(ctx.text_extents(ch).x_advance + sp for ch in s) - sp
    xx = -wid / 2
    ctx.new_path()
    for ch in s:
        ctx.move_to(xx, size * 0.36)
        ctx.text_path(ch)
        xx += ctx.text_extents(ch).x_advance + sp
    if stroke is not None:
        ctx.set_source_rgba(*stroke)
        ctx.set_line_width(lw)
        ctx.stroke_preserve()
    ctx.set_source_rgba(*fill)
    ctx.fill()
    ctx.restore()


def draw_minds(ctx, cam, t, lightc, pul):
    """Presas (calhau saliente) e o nome pintado ao lado: escuro/gravado antes, dourado aceso depois."""
    if t < DROP - 0.5 or t >= T_RESTORE:
        return
    for m in MIND_HOLDS:
        u = t - m["t"]
        h = m["hand"]
        if cam.depth(h) < 0.3:
            continue
        lit = 0.0 if u < 0 else min(1.0, u / 0.12)
        # presa: calhau a sair da parede por baixo da mão
        kp = r3d.v(h[0], h[1] - 0.03, zw(h[0]) - 0.06)
        sx, sy = cam.px(kp)
        rr = 0.085 * cam.scale(kp)
        ctx.save()
        ctx.translate(sx, sy)
        ctx.scale(1.25, 0.8)
        g = cairo.RadialGradient(-rr * 0.2, -rr * 0.3, rr * 0.1, 0, 0, rr)
        base = np.clip(lightc * 0.45 + 0.08, 0, 1)
        g.add_color_stop_rgb(0, *np.clip(base * 1.5, 0, 1))
        g.add_color_stop_rgb(1, *(base * 0.6))
        ctx.arc(0, 0, rr, 0, 2 * math.pi)
        ctx.set_source(g)
        ctx.fill_preserve()
        ctx.set_line_width(max(1.0, rr * 0.12))
        ctx.set_source_rgba(*((1.0, 0.75, 0.35) if lit > 0 else (0.02, 0.02, 0.02)), 0.9)
        ctx.stroke()
        ctx.restore()
        # nome
        if lit <= 0:
            a = float(np.clip(0.15 + 0.10 * lightc.mean(), 0, 0.28))
            _wall_text(ctx, cam, m["name"], m["wx"], m["wy"], 1.35, 1.7, (0.07, 0.06, 0.06, a),
                       stroke=(0.55, 0.50, 0.45, 0.25 * a), lw=0.06)
            continue
        pop = 1.0 + 0.22 * math.sin(math.pi * min(1.0, u / 0.28)) * (1 if u < 0.28 else 0)
        glow_k = (1.0 + 1.2 * math.exp(-u / 0.25)) * (1 + 0.15 * pul)
        ang = math.acos(max(-1.0, min(1.0, m["wx"] / R)))
        C = SH.wall_point(ang, m["wy"], inset=0.02)
        cx, cy = cam.px(C)
        gr = 0.55 * cam.scale(C) * glow_k
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        gg = cairo.RadialGradient(cx, cy, 0, cx, cy, gr)
        gg.add_color_stop_rgba(0, 1.0, 0.70, 0.30, 0.30 * lit)
        gg.add_color_stop_rgba(1, 1.0, 0.60, 0.20, 0.0)
        ctx.set_source(gg)
        ctx.arc(cx, cy, gr, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()
        _wall_text(ctx, cam, m["name"], m["wx"], m["wy"], 1.35, 1.7, (1.0, 0.80, 0.40, lit),
                   stroke=(0.25, 0.10, 0.02, 0.85 * lit), lw=0.16, scale=pop)


def rim_crumbs(ctx, cam, t):
    """Migalhas a soltarem-se da mão que escorrega na borda (19,55 s -> 0,6 s, contínuo através do loop)."""
    tau = (t - 19.55) % DUR
    if tau > 1.6:
        return
    src = p0()["handL"] + r3d.v(0.0, -0.01, 0.0)
    rnd = random.Random(55)
    for i in range(26):
        ts = rnd.uniform(0.0, 1.05)
        age = tau - ts
        if age < 0 or age > 1.1:
            continue
        p = src + r3d.v(rnd.uniform(-0.07, 0.07), 0, rnd.uniform(-0.05, 0.0)) \
            + r3d.v(rnd.uniform(-0.15, 0.15), rnd.uniform(-0.3, 0.1), rnd.uniform(-0.35, -0.05)) * age \
            + r3d.v(0, -4.9 * age * age, 0)
        if cam.depth(p) < 0.2:
            continue
        sx, sy = cam.px(p)
        rr = max(1.4, rnd.uniform(0.010, 0.026) * cam.scale(p))
        ctx.arc(sx, sy, rr, 0, 2 * math.pi)
        ctx.set_source_rgba(0.55, 0.42, 0.30, 0.95 * (1 - age / 1.1))
        ctx.fill_preserve()
        ctx.set_source_rgba(0, 0, 0, 0.6 * (1 - age / 1.1))
        ctx.set_line_width(1.0)
        ctx.stroke()
    if tau < 0.9:
        puff(ctx, cam, src, tau * 0.6, np.array((1.4, 1.1, 0.8)), size=0.05, n=5, seed=8)


# ---------------------------------------------------------------- render
def _render_range(args):
    i0, i1 = args
    init_world()
    global GRABS
    GRABS = compute_grabs()
    _minds()
    os.makedirs(TMP, exist_ok=True)
    for i in range(i0, i1):
        surf = render_frame(i / FPS, i)
        surf.write_to_png(os.path.join(TMP, f"f{i:04d}.png"))
    return i1 - i0


def keys(times, path):
    init_world()
    global GRABS
    GRABS = compute_grabs()
    _minds()
    from PIL import Image
    ims = []
    for t in times:
        s = render_frame(t)
        p = os.path.join(TMP, f"key_{t:05.2f}.png")
        os.makedirs(TMP, exist_ok=True)
        s.write_to_png(p)
        ims.append(Image.open(p).convert("RGB"))
    w = 360
    h = 640
    cols = min(len(ims), 6)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 30)), (30, 30, 30))
    from PIL import ImageDraw
    d = ImageDraw.Draw(sheet)
    for k, (t, im) in enumerate(zip(times, ims)):
        x, y = (k % cols) * w, (k // cols) * (h + 30)
        sheet.paste(im.resize((w, h)), (x, y + 30))
        d.text((x + 8, y + 8), f"{t:.2f}s", fill=(255, 255, 255))
        # linha do centro e zona de baixo
        d.line([(x + w // 2, y + 30), (x + w // 2, y + 30 + h)], fill=(255, 0, 0))
        d.line([(x, y + 30 + int(h * 0.82)), (x + w, y + 30 + int(h * 0.82))], fill=(255, 255, 0))
    sheet.save(path)
    return path


# ---------------------------------------------------------------- som
def build_sfx(path):
    from lib import sfx
    SR = sfx.SR
    mix = sfx.Mix(DUR)
    rng = np.random.default_rng(22)
    n = int(DUR * SR)
    tt = np.arange(n) / SR
    # vento contínuo na queda (um só som): nível segue a velocidade da queda
    ts = np.linspace(0, DUR, 801)
    vel = np.array([abs(TR.fall_y(min(t + 0.01, T_IMPACT)) - TR.fall_y(min(t, T_IMPACT))) / 0.01 if t < T_IMPACT else 0
                    for t in ts])
    lvl = np.clip(vel / 6.0, 0, 1) ** 0.8
    noise = rng.standard_normal(n).astype(np.float32)
    w1 = sfx._band(noise, 180, 1400, 2)
    w2 = sfx._band(rng.standard_normal(n).astype(np.float32), 900, 4200, 2) * 0.35
    env = np.interp(tt, ts, lvl).astype(np.float32)
    env = sfx._band(env, 0, 8, 1)
    lfo = 0.8 + 0.2 * np.sin(2 * np.pi * 0.7 * tt)
    wind = (w1 + w2) * np.clip(env, 0, 1) * lfo
    wind /= np.abs(wind).max() + 1e-6
    mix.add(wind.astype(np.float32), 0.0, gain_db=-17)
    # estalos das saliências a partir (crack seco + migalhas)
    for L in LEDGES:
        c = crack_sfx(seed=L["seed"])
        mix.add(c, L["tb"] - 0.02, gain_db=-12, pan=0.25 if L["side"] == "R" else -0.25)
        g = sfx.thud(0.25, 140, seed=L["seed"] + 30)
        mix.add(g * 0.6, L["tg"], gain_db=-22)
    # impacto surdo no fundo
    b = sfx.boom(1.6, seed=5, pitch=0.85)
    mix.add(b, T_IMPACT, gain_db=-11)
    mix.add(sfx.thud(0.7, 60, seed=9), T_IMPACT, gain_db=-14)
    # luz quente: um tom suave e baixo (quase nada)
    n2 = int(2.5 * SR)
    t2 = np.arange(n2) / SR
    tone = (np.sin(2 * np.pi * 220 * t2) + 0.5 * np.sin(2 * np.pi * 330 * t2) + 0.3 * np.sin(2 * np.pi * 440 * t2))
    tone *= np.clip(t2 / 0.4, 0, 1) * np.exp(-t2 / 1.1)
    mix.add(tone.astype(np.float32) / 1.8, T_STAR, gain_db=-30)
    # mãos na rocha na subida
    for (tc, side) in GRABS:
        mix.add(grab_sfx(seed=int(tc * 1000)), tc - 0.01, gain_db=-24, pan=0.2 if side == "R" else -0.2)
    # murro no chão
    mix.add(sfx.thud(0.4, 75, seed=21), T_PUNCH[1], gain_db=-17)
    # presas que se acendem: um "acender" quente e muito baixo
    for m in MIND_HOLDS:
        n3 = int(0.7 * SR)
        t3 = np.arange(n3) / SR
        tone = (np.sin(2 * np.pi * 330 * t3) + 0.4 * np.sin(2 * np.pi * 495 * t3)) * np.clip(t3 / 0.01, 0, 1) * np.exp(-t3 / 0.22)
        mix.add(tone.astype(np.float32) / 1.4, m["t"], gain_db=-31)
    # --- gancho e noite lá fora ---
    def outside(tt_):
        """1 cá fora (gancho e fim), 0 dentro do poço; igual em 0 e em DUR (loop)."""
        return np.clip(1 - (tt_ - 1.5) / 1.0, 0, 1) * (tt_ < 10) + np.clip((tt_ - 19.4) / 1.0, 0, 1) * (tt_ >= 10)
    amb_env = outside(tt).astype(np.float32)
    # vento nas árvores: ruído grave/médio lento
    tw = sfx._band(rng.standard_normal(n).astype(np.float32), 120, 900, 2)
    tw *= (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * tt + 1.0)).astype(np.float32)
    tw /= np.abs(tw).max() + 1e-6
    mix.add(tw * amb_env, 0.0, gain_db=-30)
    # grilos: trinados curtos e agudos
    cr = np.zeros(n, np.float32)
    for k in range(int(DUR * 2.6)):
        t0 = k / 2.6 + rng.uniform(0, 0.15)
        for j in range(3):
            i0 = int((t0 + j * 0.045) * SR)
            L = int(0.03 * SR)
            if i0 + L >= n:
                continue
            tc_ = np.arange(L) / SR
            cr[i0:i0 + L] += (np.sin(2 * np.pi * 4300 * tc_) * np.sin(np.pi * tc_ / 0.03)).astype(np.float32)
    mix.add(cr * amb_env * 0.5, 0.0, gain_db=-38, pan=0.3)
    # dedos a escorregar na pedra: raspar contínuo que cresce com a velocidade; coração acelerado
    sc_ts = [0.0, 0.3, T_EDGE, T_EDGE + 0.3, T_CREEP, T_FALL0 - 0.1, T_FALL0 + 0.05]
    sc_lv = [0.25, 0.45, 0.6, 0.35, 0.5, 1.0, 0.0]
    mix.add(sfx.scrape(T_FALL0 + 0.1, sc_ts, sc_lv, seed=12), 0.0, gain_db=-20)
    # fim: mãos no rebordo, escorregão, cotovelo, joelho, sair para o chão
    for te_, g_ in ((E_GRAB_R, -15), (E_GRAB_L, -16), (E_REGRAB, -12)):
        mix.add(grab_sfx(seed=int(te_ * 100)), te_ - 0.01, gain_db=g_)
    mix.add(sfx.scrape(0.5, [0, 0.08, 0.35, 0.5], [0, 1, 0.5, 0], seed=21), E_SLIP, gain_db=-17)
    mix.add(crack_sfx(seed=92) * 0.6, E_SLIP, gain_db=-21)
    n4 = int(2.0 * SR)
    t4 = np.arange(n4) / SR
    sw = (np.sin(2 * np.pi * 110 * t4) + 0.5 * np.sin(2 * np.pi * 165 * t4) + 0.25 * np.sin(2 * np.pi * 220 * t4))
    sw *= np.clip(t4 / 0.5, 0, 1) * np.exp(-t4 / 1.4)
    mix.add(sw.astype(np.float32) / 1.75, E_KNEEL + 0.1, gain_db=-24)      # punho no ar: um acorde grave e suave
    for te_ in (E_ELBOW, E_KNEE, E_OUT):
        mix.add(sfx.thud(0.35, 95, seed=int(te_ * 10)), te_, gain_db=-18)
    for tb_ in np.arange(0.05, T_FALL0, 0.43):
        mix.add(sfx.heartbeat(), float(tb_), gain_db=-21)
    mix.add(crack_sfx(seed=91) * 0.7, T_EDGE, gain_db=-20)
    # salto para a parede e escorregão (raspar curto)
    mix.add(sfx.thud(0.3, 110, seed=3), T_LEAP[1] - 0.02, gain_db=-21)
    sc = sfx.scrape(0.6, [0, 0.1, 0.45, 0.6], [0, 1, 0.6, 0], seed=4)
    mix.add(sc, T_SLIP[0], gain_db=-18)
    mix.add(grab_sfx(seed=77) * 1.0, T_SLIP[1] - 0.03, gain_db=-16)
    sfx.write_wav(path, mix.render(peak_db=-3.0))


def crack_sfx(seed=0):
    from lib import sfx
    SR = sfx.SR
    rng = np.random.default_rng(seed)
    n = int(0.9 * SR)
    out = np.zeros(n, np.float32)
    # estalo principal + 2 pequenos
    for (t0, a) in ((0.0, 1.0), (0.025, 0.5), (0.06, 0.35)):
        L = int(0.03 * SR)
        i = int(t0 * SR)
        g = rng.standard_normal(L).astype(np.float32) * np.exp(-np.arange(L) / (L / 6))
        out[i:i + L] += sfx._band(g, 1200, 7000, 2) * a
    rub = sfx._band(rng.standard_normal(n).astype(np.float32), 200, 1800, 2) * sfx._env(n, 0.002, 0.12)
    out += 0.5 * rub
    low = sfx._sweep(n, 160, 70, 6) * sfx._env(n, 0.001, 0.06)
    out += 0.6 * low
    # migalhas a cair
    for _ in range(18):
        i = int(rng.uniform(0.08, 0.8) * SR)
        L = int(rng.uniform(0.004, 0.012) * SR)
        if i + L >= n:
            continue
        g = rng.standard_normal(L).astype(np.float32) * np.exp(-np.arange(L) / (L / 4))
        out[i:i + L] += sfx._band(g, 1500, 6000, 2) * rng.uniform(0.05, 0.2)
    return out / (np.abs(out).max() + 1e-6)


def grab_sfx(seed=0):
    """Mão a agarrar a pedra: palmada curta e abafada + grão."""
    from lib import sfx
    SR = sfx.SR
    rng = np.random.default_rng(seed)
    n = int(0.12 * SR)
    g = rng.standard_normal(n).astype(np.float32)
    slap = sfx._band(g, 300, 2500, 2) * sfx._env(n, 0.0008, 0.018)
    low = sfx._sweep(n, 180, 110, 6) * sfx._env(n, 0.001, 0.025)
    grit = sfx._band(g, 2500, 7000, 2) * sfx._env(n, 0.002, 0.04) * 0.25
    out = slap + 0.6 * low + grit
    return out / (np.abs(out).max() + 1e-6)


def encode(name, audio=None, music=False):
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, name)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(TMP, "f%04d.png")]
    if music:
        cmd += ["-ss", f"{MUSIC_START:.3f}", "-i", MUSIC]
        if audio:
            cmd += ["-i", audio, "-filter_complex",
                    f"[1:a]volume=0.9,atrim=0:{DUR},afade=t=out:st={DUR - 0.1}:d=0.1[m];[2:a]volume=0.8[s];"
                    "[m][s]amix=inputs=2:normalize=0[a]", "-map", "0:v", "-map", "[a]"]
        else:
            cmd += ["-map", "0:v", "-map", "1:a", "-af", f"atrim=0:{DUR},afade=t=out:st={DUR - 0.1}:d=0.1"]
    elif audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if audio or music:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [out]
    subprocess.run(cmd, check=True)
    return out


def main():
    args = sys.argv[1:]
    if "--keys" in args:
        ts = [float(a) for a in args[args.index("--keys") + 1:]] or [0.0, 1.45, 3.3, 6.3, 7.8, 8.9, 10.4, 12.0, 13.5, 15.5, 18.5, 19.97]
        print(keys(ts, os.path.join(TMP, "keys.png")))
        return
    procs = 4
    chunks = [(k * NF // procs, (k + 1) * NF // procs) for k in range(procs)]
    with Pool(procs) as p:
        p.map(_render_range, chunks)
    init_world()
    global GRABS
    GRABS = compute_grabs()
    _minds()
    wav = os.path.join(TMP, "sfx.wav")
    build_sfx(wav)
    v = os.environ.get("RB_VER", "v1")
    print(encode(f"022_rockbottom_{v}.mp4", audio=wav))
    print(encode(f"022_rockbottom_{v}_mudo.mp4"))
    print(encode(f"022_rockbottom_{v}_preview_musica.mp4", audio=wav, music=True))


if __name__ == "__main__":
    main()
