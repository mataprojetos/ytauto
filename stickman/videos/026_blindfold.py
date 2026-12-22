"""#026 BLINDFOLD — "Don't follow the crowd" (estrutura, ritmo e estilo da referência `ref/blindfold/`, desenhado por nós).

Plano a plano: `ref/blindfold/storyboard.md`. Motor: `lib2/r3d` (bonecos 3D), `lib2/blindfold` (vendas),
`lib2/crowd` (multidões em sprites), `lib2/anim` (pistas de poses / câmara / verificação).
Música de cronometragem: `music/x_cool_ultra_slowed.mp3` a começar no 0 (drop 21,595 s = a 1.ª venda arrancada a outro).

    python3 videos/026_blindfold.py --sb              # storyboard (frames do vídeo + referência lado a lado)
    python3 videos/026_blindfold.py --frames 1,20     # frames soltos em out/026_keys/
    python3 videos/026_blindfold.py --strip 13,15[,2] # tira de frames seguidos
    python3 videos/026_blindfold.py --check [a,b]     # saltos das articulações e pés fora do alvo
    python3 videos/026_blindfold.py --test 12,22      # troço com música
    python3 videos/026_blindfold.py                   # vídeo completo (final com efeitos, mudo, pré-visualização)
"""
import argparse
import copy
import math
import os
import sys

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from lib2 import r3d, anim as A, blindfold as BF, crowd as CR, sets as S, topdown as td, dress as D   # noqa: E402
from lib2.r3d import v, norm                                                             # noqa: E402

# bonecos como na referência: cabeça grande, tronco e membros em tubos finos quase iguais
r3d.HEAD_R = 0.150
r3d.R.update(pel=0.050, chest=0.054, neck=0.036, ua=0.043, fa=0.041, th=0.050, sh=0.046, foot=0.044)

W, H = 1080, 1920
OUT = os.path.join(ROOT, "out")
PI = math.pi
FPS = 30
DUR = 60.0
NF = int(round(DUR * FPS))
VER = "026_blindfold_v1"
MUSIC = os.path.join(ROOT, "music", "x_cool_ultra_slowed.mp3")
DROP = 21.595
PER = 60 / 112.35
B0 = DROP - round(DROP / PER) * PER

clamp, ease, ramp, lerpv = A.clamp, A.ease, A.ramp, A.lerpv
WHITE, WHITE_F, GREY, GREY_F = CR.WHITE, CR.WHITE_F, CR.GREY, CR.GREY_F
LINE = (0.03, 0.03, 0.04)
FOG = (0.150, 0.152, 0.185)
LEFT = -PI / 2          # rumo da manada: marcha para -x (para a esquerda do ecrã)


def B(k):
    return B0 + k * PER


def beat_pulse(t, decay=0.14):
    k = math.floor((t - B0) / PER)
    return math.exp(-(t - B(k)) / decay)


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def new_surface(w=W, h=H):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


# ================================================================ ambiente (fábrica escura / campo da multidão)
def horizon_y(cam):
    f = cam.f.copy()
    f[1] = 0.0
    f = norm(f)
    return cam.px(cam.pos + f * 1e4)[1]


def sky(ctx, cam, t, glow=0.0, col_top=(0.06, 0.06, 0.08), col_hor=(0.150, 0.152, 0.185)):
    hy = horizon_y(cam)
    g = cairo.LinearGradient(0, hy - 1300, 0, hy + 40)
    g.add_color_stop_rgb(0, *col_top)
    g.add_color_stop_rgb(1, *col_hor)
    ctx.set_source(g)
    ctx.paint()


_RNG = np.random.default_rng(26)
SKY_BLD = [(_RNG.uniform(-300, 300), _RNG.uniform(60, 160), _RNG.uniform(6, 22), _RNG.uniform(10, 60),
            _RNG.uniform(5, 14)) for _ in range(260)]


def skyline(ctx, cam, a=1.0):
    """Prédios escuros em silhueta muito longe (dentro do nevoeiro), como na referência."""
    blds = []
    for (x, z, w, h, d) in SKY_BLD:
        for zz in (z, -z):
            p = v(x, 0, zz)
            dep = cam.depth(p)
            if dep < 20:
                continue
            blds.append((dep, x, zz, w, h, d))
    blds.sort(key=lambda b: -b[0])
    for dep, x, z, w, h, d in blds:
        k = clamp((dep - 40) / 160)
        col = mix((0.125, 0.125, 0.155), (0.085, 0.085, 0.11), 1 - k)
        # caixa vista pela câmara: só a silhueta (face projetada de um paralelepípedo)
        pts = [v(x - w / 2, 0, z - d / 2), v(x + w / 2, 0, z - d / 2), v(x + w / 2, 0, z + d / 2), v(x - w / 2, 0, z + d / 2)]
        P = [cam.px(p) for p in pts] + [cam.px(p + v(0, h, 0)) for p in pts]
        try:
            from scipy.spatial import ConvexHull
            hull = ConvexHull(np.array(P))
            ctx.move_to(*P[hull.vertices[0]])
            for i in hull.vertices[1:]:
                ctx.line_to(*P[i])
            ctx.close_path()
        except Exception:
            continue
        ctx.set_source_rgba(*col, a)
        ctx.fill()
    # névoa por cima do horizonte
    hy = horizon_y(cam)
    g = cairo.LinearGradient(0, hy - 260, 0, hy + 30)
    g.add_color_stop_rgba(0, *FOG, 0.0)
    g.add_color_stop_rgba(1, *FOG, 0.85 * a)
    ctx.rectangle(0, hy - 260, W, 300)
    ctx.set_source(g)
    ctx.fill()


def floor(ctx, cam, tile=1.0, col=(0.085, 0.087, 0.105), line_a=0.06, reach=60.0, x0=None, z0=None):
    """Chão escuro com juntas de mosaico, a perder-se no nevoeiro."""
    hy = horizon_y(cam)
    g = cairo.LinearGradient(0, hy, 0, H)
    g.add_color_stop_rgb(0, *FOG)
    g.add_color_stop_rgb(0.25, *mix(FOG, col, 0.7))
    g.add_color_stop_rgb(1, *col)
    ctx.rectangle(0, max(0, hy - 2), W, H)
    ctx.set_source(g)
    ctx.fill()
    # juntas: linhas do mosaico perto da câmara (vetorizado; segmentos curtos para a perspetiva)
    cx, cz = cam.pos[0], cam.pos[2]
    n = int(reach / tile)
    i = np.arange(-n, n + 1)
    j = np.arange(-n, n + 1, 2)
    I, Jg = np.meshgrid(i, j, indexing="ij")
    segs = []
    for axis in (0, 1):
        base = math.floor((cx if axis == 0 else cz) / tile) * tile
        oth = (cz if axis == 0 else cx)
        c = base + I * tile
        a_ = math.floor(oth / tile) * tile + Jg * tile
        b_ = a_ + 2 * tile
        if axis == 0:
            PA = np.stack([c, np.zeros_like(c), a_], -1).reshape(-1, 3)
            PB = np.stack([c, np.zeros_like(c), b_], -1).reshape(-1, 3)
        else:
            PA = np.stack([a_, np.zeros_like(c), c], -1).reshape(-1, 3)
            PB = np.stack([b_, np.zeros_like(c), c], -1).reshape(-1, 3)
        pa, da = cam.pxs(PA)
        pb, db = cam.pxs(PB)
        dA = (PA - cam.pos) @ cam.f
        dB = (PB - cam.pos) @ cam.f
        ok = (dA > 0.4) & (dB > 0.4)
        dm = (dA + dB) / 2
        al = line_a * np.clip(1 - (dm - 3) / reach, 0, 1) ** 1.5
        ok &= al > 0.004
        ok &= ~((pa[:, 0] < 0) & (pb[:, 0] < 0)) & ~((pa[:, 0] > W) & (pb[:, 0] > W)) & (np.maximum(pa[:, 1], pb[:, 1]) > hy)
        for k in np.nonzero(ok)[0]:
            segs.append((pa[k], pb[k], al[k]))
    ctx.set_line_width(1.2)
    for q in range(6):
        lo, hi = line_a * q / 6, line_a * (q + 1) / 6
        any_ = False
        for pa, pb, al in segs:
            if lo < al <= hi + 1e-9:
                ctx.move_to(*pa)
                ctx.line_to(*pb)
                any_ = True
        if any_:
            ctx.set_source_rgba(0.55, 0.57, 0.68, (lo + hi) / 2)
            ctx.stroke()


EMB = _RNG.uniform(0, 1, (140, 4))


def embers(ctx, t, a=1.0, drift=(0.0, 0.0)):
    """Brasas vermelhas pequenas a flutuar (ecrã, com deriva da câmara)."""
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    for i, (u, w_, s, ph) in enumerate(EMB):
        x = (u * W * 1.2 + drift[0] * (0.3 + s) + 18 * math.sin(t * 0.7 + ph * 6)) % (W * 1.2) - W * 0.1
        y = (w_ * H - t * (14 + 30 * s) + drift[1] * (0.3 + s)) % H
        r = 1.0 + 2.2 * s
        al = a * (0.25 + 0.45 * (0.5 + 0.5 * math.sin(t * 2.3 + ph * 9)))
        g = cairo.RadialGradient(x, y, 0, x, y, r * 3)
        g.add_color_stop_rgba(0, 1.0, 0.25, 0.22, al)
        g.add_color_stop_rgba(1, 1.0, 0.1, 0.1, 0.0)
        ctx.set_source(g)
        ctx.arc(x, y, r * 3, 0, 2 * PI)
        ctx.fill()
    ctx.restore()


def vignette(ctx, k=0.55):
    g = cairo.RadialGradient(W / 2, H * 0.48, H * 0.25, W / 2, H * 0.48, H * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, k)
    ctx.set_source(g)
    ctx.paint()


def glow3d(ctx, cam, p, r, inten, col=(1.0, 0.12, 0.12)):
    if inten <= 0.01 or cam.depth(p) < 0.2:
        return
    cx, cy = cam.px(p)
    rr = r * cam.scale(p)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, rr)
    g.add_color_stop_rgba(0, *col, 0.55 * inten)
    g.add_color_stop_rgba(0.35, *col, 0.18 * inten)
    g.add_color_stop_rgba(1, *col, 0.0)
    ctx.set_source(g)
    ctx.arc(cx, cy, rr, 0, 2 * PI)
    ctx.fill()
    ctx.restore()


def sphere(ctx, cam, p, r, col, line=LINE, lw=0.012, lit=0.0):
    cx, cy = cam.px(p)
    sr = r * cam.scale(p)
    w = max(0.8, lw * cam.scale(p))
    ctx.arc(cx, cy, sr + w, 0, 2 * PI)
    ctx.set_source_rgb(*line)
    ctx.fill()
    g = cairo.RadialGradient(cx - sr * 0.3, cy - sr * 0.35, sr * 0.1, cx, cy, sr)
    g.add_color_stop_rgb(0, *mix(col, (1, 1, 1), 0.35 + 0.4 * lit))
    g.add_color_stop_rgb(1, *mix(col, (0, 0, 0), 0.35 * (1 - lit)))
    ctx.arc(cx, cy, sr, 0, 2 * PI)
    ctx.set_source(g)
    ctx.fill()


def tube(ctx, cam, a, b, r, col, line=LINE, lw=0.012):
    from lib2.rig import capsule
    pa, pb = cam.px(a), cam.px(b)
    sa, sb = r * cam.scale(a), r * cam.scale(b)
    w = max(0.8, lw * cam.scale((np.asarray(a) + np.asarray(b)) / 2))
    ctx.new_path()
    capsule(ctx, pa, sa + w, pb, sb + w)
    ctx.set_source_rgb(*line)
    ctx.fill()
    capsule(ctx, pa, sa, pb, sb)
    ctx.set_source_rgb(*col)
    ctx.fill()


def box3d(ctx, cam, x0, x1, y0, y1, z0, z1, col, line=LINE, lw=1.5, fog=0.0):
    """Caixa com as faces viradas para a câmara sombreadas (luz de cima)."""
    faces = [((0, 1, 0), [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], 1.0),
             ((0, 0, -1), [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], 0.62),
             ((0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], 0.62),
             ((-1, 0, 0), [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], 0.78),
             ((1, 0, 0), [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], 0.78),
             ((0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], 0.4)]
    c = v((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    for n, pts, sh in faces:
        n = np.array(n, float)
        P = [v(*p) for p in pts]
        if float(np.dot(cam.pos - P[0], n)) <= 0:
            continue
        if not td.poly(ctx, cam, P):
            continue
        cc = mix(tuple(x * sh for x in col), FOG, fog)
        ctx.set_source_rgb(*cc)
        ctx.fill_preserve()
        ctx.set_source_rgb(*mix(line, FOG, fog * 0.8))
        ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke()
    return c


# ================================================================ bonecos: registo para o --check
CHECK = None
CUR_T = [0.0]


def solve(pose, name=None):
    pose = A.norm_pose(pose)
    J = D.solve(pose)
    if CHECK is not None and name:
        err = max(float(np.linalg.norm(J["ankL"] - pose["footL"])), float(np.linalg.norm(J["ankR"] - pose["footR"])))
        CHECK.setdefault(name, []).append((CUR_T[0], {k: J[k].copy() for k in ("pel", "head", "handL", "handR", "ankL", "ankR",
                                                                     "kneeL", "kneeR", "elbL", "elbR")}, err))
    return J


def person(ctx, cam, J, white=1.0, band=None, t=0.0, fog=0.0, after_head=None):
    body = mix(GREY, WHITE, white)
    far = mix(GREY_F, WHITE_F, white)
    body, far = mix(body, FOG, fog), mix(far, FOG, fog)
    BF.draw_person(ctx, cam, J, body=body, far=far, line=mix(LINE, FOG, fog * 0.8), band=band, t=t,
                   after_head=after_head)


def idle(x, z, yaw, t, ph=0.0, head=0.10):
    p = A.stand(x, z, yaw, hip=0.925, head=head)
    b = 0.006 * math.sin(2 * PI * (t * 0.25 + ph))
    p["pel"] = p["pel"] + v(0, b, 0)
    return p


# ================================================================ PLANO 1 (0 – 6,4 s): a fábrica das vendas
S1_T = (0.0, 6.40)
RANKS = [-3.0, -1.5, 0.0, 1.5, 3.0, 4.5]
STEP_Z = 0.80
NJ = 70
Y_UP = 3.05                    # garra recolhida (fundo da garra)
RAIL_Y = 3.55
T_P = 0.70                     # a garra do protagonista começa a descer
BAND_Y = 0.925 + r3d.TORSO + r3d.NECK + r3d.HEAD_R * 0.95 + r3d.HEAD_R * 1.05 * math.sin(math.radians(4))


def station_t0(k, j):
    """Início da descida da garra da estação (fila k, lugar j): onda do fundo para a frente."""
    if RANKS[k] == 0.0 and j == 0:
        return T_P
    return T_P - 0.55 * j - 0.35 * abs(RANKS[k]) + 0.4


def claw_state(t, t0):
    """(y do fundo da garra, raio do anel, abertura dos dedos 0..1, venda presa 0..1, pontas 0..1)."""
    u = t - t0
    d1, d2, d3 = 2.15, 0.45, 1.05             # descer, apertar, subir
    if u <= 0:
        return Y_UP, 0.25, 0.0, 0.0, 0.0
    if u < d1:
        k = ease(u / d1)
        return Y_UP + (BAND_Y + 0.07 - Y_UP) * k, 0.25, 0.0, 0.0, 0.0
    if u < d1 + d2:
        k = ease((u - d1) / d2)
        return BAND_Y + 0.07, 0.25 + (r3d.HEAD_R * 1.05 - 0.25) * k, 0.0, k, 0.0
    k = (u - d1 - d2) / d3
    tails = ease(min(1.0, k / 0.35))
    return BAND_Y + 0.07 + (Y_UP - BAND_Y - 0.07) * ease(k), r3d.HEAD_R * 1.05, ease(min(1.0, k / 0.25)), 1.0, tails


def draw_claw(ctx, cam, x, z, yb, opening, ring=None, held=False):
    """Braço telescópico (do carril até à garra) + garra de 4 dedos; ring = (raio) do anel preso nos dedos."""
    top = v(x, RAIL_Y - 0.05, z)
    hub = v(x, yb + 0.22, z)
    tube(ctx, cam, top, hub + v(0, 0.30, 0), 0.050, (0.50, 0.52, 0.60))
    tube(ctx, cam, hub + v(0, 0.38, 0), hub, 0.034, (0.70, 0.72, 0.80))
    sphere(ctx, cam, hub, 0.075, (0.62, 0.64, 0.72))
    rr = ring if ring is not None else 0.20
    tips = []
    for i in range(4):
        a = PI / 4 + i * PI / 2
        d = v(math.cos(a), 0, math.sin(a))
        spread = rr + 0.03 + 0.10 * opening
        knuckle = hub + d * (spread * 0.75) + v(0, 0.06, 0)
        tip = v(x, yb, z) + d * (spread + 0.02) + v(0, 0.10 * opening, 0)
        tips.append((cam.depth(tip), hub, knuckle, tip))
    return tips


def draw_fingers(ctx, cam, tips, front, ref):
    dref = cam.depth(ref)
    for d, hub, kn, tip in sorted(tips, key=lambda q: -q[0]):
        if (d < dref) != front:
            continue
        tube(ctx, cam, hub, kn, 0.022, (0.66, 0.68, 0.76))
        tube(ctx, cam, kn, tip, 0.019, (0.74, 0.76, 0.84))


def rail(ctx, cam, x, t, lamps_from=0):
    """Carril por cima de uma fila: viga + lâmpadas vermelhas (uma por estação) a brilhar."""
    a, b = v(x + 0.0, RAIL_Y, -1.2), v(x, RAIL_Y, NJ * STEP_Z)
    tube(ctx, cam, a, b, 0.09, (0.30, 0.31, 0.37))


def s1_cam(t):
    return CAM1(t)


CAM1 = A.CamTrack([
    (0.00, v(0.62, 1.35, -4.60), v(0.02, 1.85, 5.0), 54.0),
    (0.70, v(0.58, 1.30, -4.10), v(0.00, 1.95, 4.0), 53.0),
    (2.70, v(0.60, 1.20, -3.00), v(0.05, 2.15, 2.0), 52.0),
    (3.40, v(0.50, 1.50, -2.40), v(0.00, 1.55, 0.6), 46.0),
    (4.40, v(0.52, 1.50, -2.50), v(0.00, 1.50, 0.6), 47.0),
    (5.30, v(0.65, 2.00, -3.60), v(0.05, 1.45, 3.0), 50.0),
    (6.40, v(0.85, 2.90, -5.60), v(0.10, 1.20, 6.0), 52.0),
])


def s1_hero_pose(t):
    p = idle(0.0, 0.0, LEFT, t, 0.0, head=0.10)
    # sente a venda: mão direita à têmpora e volta (3,9 – 5,0 s)
    k = ramp(t, 3.85, 4.25) * (1 - ramp(t, 4.75, 5.15))
    if k > 0:
        f, r = r3d.basis(LEFT)
        c = p["pel"] + v(0, r3d.TORSO + r3d.NECK + r3d.HEAD_R * 0.95, 0)
        tgt = c - r * 0.17 + f * 0.05 + v(0, 0.02, 0)        # lado esquerdo da cabeça (virado para a câmara)
        rest = A.norm_pose(p)["handL"]
        p["handL"] = A.swing(p, "L", rest, tgt, k, ctrl=0.30)
        p["head"] = 0.10 + 0.12 * k
        p["head_yaw"] = -0.25 * k
    return p


def shot1(t):
    cam = s1_cam(t)
    surf, ctx = new_surface()
    sky(ctx, cam, t)
    skyline(ctx, cam, a=0.6)
    floor(ctx, cam, tile=1.0, reach=40)
    cr = CR.Crowd(cam, fog_col=FOG, fog_near=4.0, fog_far=48.0, fog_max=0.88)
    s_pose = idle(0.0, 0.0, 0.0, t, 0.0, head=0.10)
    s_pose["pel"] = v(0, s_pose["pel"][1], 0)
    J0 = D.solve(A.norm_pose(s_pose))
    offs, active = [], []
    for k, x in enumerate(RANKS):
        for j in range(NJ):
            z = j * STEP_Z
            t0 = station_t0(k, j)
            if t - t0 < 2.15 + 0.45 + 0.05 or (x == 0.0 and j == 0):
                active.append((k, j, x, z, t0))
            else:
                offs.append(v(x, 0, z))
    band = BF.Band(on=0.0, phase=0.0)
    cr.add(J0, LEFT, np.array(offs), band=band)
    extra = []
    # carris por cima (atrás de tudo o que está por baixo, desenhados primeiro)
    for x in RANKS:
        rail(ctx, cam, x, t)
    # lâmpadas vermelhas (estações): brilham quando a garra está em baixo
    lamps = []
    for k, x in enumerate(RANKS):
        for j in range(0, 40):
            z = j * STEP_Z
            t0 = station_t0(k, j)
            u = t - t0
            act = ramp(u, 0.0, 0.3) * (1 - ramp(u, 3.0, 3.6))
            lamps.append((x - 0.22, z, act))
    for (lx, lz, act) in sorted(lamps, key=lambda q: -cam.depth(v(q[0], RAIL_Y, q[1]))):
        p = v(lx, RAIL_Y - 0.02, lz)
        if cam.depth(p) < 0.3:
            continue
        on = 0.35 + 0.65 * act + 0.15 * beat_pulse(t)
        sphere(ctx, cam, p, 0.10, mix((0.35, 0.05, 0.07), (1.0, 0.16, 0.16), on), lit=on)
        glow3d(ctx, cam, p, 0.45 + 0.4 * act, 0.15 + 0.6 * act)
    # garras recolhidas de quem já tem venda (carril)
    for k, x in enumerate(RANKS):
        for j in range(0, 28):
            z = j * STEP_Z
            t0 = station_t0(k, j)
            if any(a[0] == k and a[1] == j for a in active):
                continue
            p = v(x, Y_UP, z)
            if cam.depth(p) < 0.4:
                continue
            fog = cr.fog(cam.depth(p))

            def fn(c, x=x, z=z, fog=fog):
                tips = draw_claw(c, cam, x, z, Y_UP, 1.0)
                draw_fingers(c, cam, tips, False, v(x, Y_UP, z))
                draw_fingers(c, cam, tips, True, v(x, Y_UP, z))
                if fog > 0.02:
                    pass
            extra.append((cam.depth(p) - 0.01, fn))
    # estações ativas: boneco completo + garra + anel
    for (k, x_, z_, t0) in [(a[0], a[2], a[3], a[4]) for a in active]:
        j = int(round(z_ / STEP_Z))
        hero = (x_ == 0.0 and j == 0)
        yb, rr, opening, attached, tails = claw_state(t, t0)
        pose = s1_hero_pose(t) if hero else idle(x_, z_, LEFT, t, 0.1 * j)
        J = solve(pose, "hero" if hero else None)
        dep = cam.depth(J["chest"])
        fog = cr.fog(dep)
        cen = v(x_, yb + 0.0, z_) + v(0, -0.01, 0)
        hc = J["head"]

        def draw_station(c, J=J, x_=x_, z_=z_, yb=yb, rr=rr, opening=opening, attached=attached, tails=tails,
                         hero=hero, fog=fog, cen=cen, hc=hc):
            tips = draw_claw(c, cam, x_, z_, yb, opening, ring=rr)
            draw_fingers(c, cam, tips, False, cen)
            held = attached < 0.999
            if held:
                BF.draw_ring(c, cam, cen, v(0, 1, 0), rr, ref=hc, part="back")
            band = BF.Band(on=0.0, tail_k=tails) if not held else None

            def ah():
                if held:
                    BF.draw_ring(c, cam, cen, v(0, 1, 0), rr, ref=hc, part="front")
            person(c, cam, J, white=1.0 if hero else 0.0, band=band, t=t, fog=fog, after_head=ah)
            draw_fingers(c, cam, tips, True, cen)
        extra.append((dep, draw_station))
    cr.draw(ctx, t, full_px=260, extra=extra)
    embers(ctx, t, 0.6)
    vignette(ctx, 0.5)
    return surf


# ================================================================ a manada (marcha em sincronia, 1 passo por batida)
STRIDE = 0.62
T_MARCH = 6.40                  # começa a marchar no corte para o plano 2
T_HALT = None                   # calculado: pára (dois pés assentes) quando a música cai
GX, GZ = 0.85, 0.85             # espaçamento da grelha
COLS = np.arange(-70, 71)
ROWS = np.arange(0, 70)
HERO_IJ = (0, 0)


def _march_s():
    """s(t) da manada: 1 passo por batida desde T_MARCH (s = 0,5 com os dois pés no chão) até parar."""
    ts = np.arange(0, DUR + 1, 1 / 600)
    s0 = 0.5 + (ts - T_MARCH) / PER
    # travagem: a partir do passo inteiro mais perto de 15,0 s, abranda durante 1 passo até s = n + 0,5
    n = round((15.0 - T_MARCH) / PER)
    th = T_MARCH + n * PER
    s = np.where(ts < T_MARCH, 0.5, s0)
    after = ts >= th
    u = np.clip((ts - th) / (PER * 1.6), 0, 1)
    s = np.where(after, (n + 0.5) + 0.5 * (1 - (1 - u) ** 2), s)
    return ts, s, th


_MT, _MS, T_HALT = _march_s()


def march_s(t):
    return float(np.interp(t, _MT, _MS))


def army_x(t):
    """Deslocamento da manada em x (marcha para -x)."""
    return -STRIDE * (march_s(t) - 0.5)


def army_pose_local(t, hip=0.905):
    """Pose comum a todos (virado para +z na origem; transformar com rumo LEFT)."""
    s = march_s(t)
    stop = ramp(t, T_HALT + PER * 1.2, T_HALT + PER * 1.6)
    wk = td.walk_local(s, stride=STRIDE, hip=hip, amp=0.20, lift=0.12)
    wk["pel"] = wk["pel"] + v(0, 0, 0)
    wk["head"] = 0.10
    if t < T_MARCH:
        return A.norm_pose(A.stand(0, 0, 0.0, hip=0.925, head=0.10))
    if stop <= 0:
        return A.norm_pose(wk)
    st = A.stand(0, 0, 0.0, hip=0.925, head=0.12)
    st["footL"], st["footR"] = wk["footL"], wk["footR"]
    return A.pmix(wk, st, stop)


def grid_offsets(cols=COLS, rows=ROWS, jitter=0.10, seed=3):
    rng = np.random.default_rng(seed)
    I, Jr = np.meshgrid(cols, rows, indexing="ij")
    X = I * GX + rng.uniform(-jitter, jitter, I.shape)
    Z = Jr * GZ + rng.uniform(-jitter, jitter, I.shape)
    return I.ravel(), Jr.ravel(), X.ravel(), Z.ravel()


GI, GJ, GXo, GZo = grid_offsets()
HERO_IDX = int(np.nonzero((GI == HERO_IJ[0]) & (GJ == HERO_IJ[1]))[0][0])
GXo[HERO_IDX], GZo[HERO_IDX] = 0.0, HERO_IJ[1] * GZ


def hero_march_pose(t):
    pl = army_pose_local(t)
    J = D.solve(pl)
    return pl


def world_pose(pl, yaw, off):
    """Pose local (+z, origem) -> mundo (rumo yaw, deslocamento off)."""
    c, s_ = math.cos(yaw), math.sin(yaw)
    Rm = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
    out = dict(pl)
    for k in ("pel", "footL", "footR", "handL", "handR", "knee_tL", "knee_tR"):
        if k in pl and pl[k] is not None:
            out[k] = Rm @ np.asarray(pl[k], float) + np.asarray(off, float)
    out["yaw"] = pl["yaw"] + yaw
    return out


# ================================================================ PLANO 2 (6,4 – 12,6 s): a marcha e o plano geral
S2_T = (6.40, 12.60)
CAM2 = A.CamTrack([           # coordenadas relativas ao herói (que anda com a manada)
    (6.40, v(0.45, 1.70, -2.70), v(-0.30, 1.25, 1.2), 50.0),
    (7.70, v(0.70, 2.30, -4.20), v(-0.30, 1.05, 1.6), 50.0),
    (8.70, v(1.50, 6.50, -11.0), v(-0.80, 0.30, 4.0), 50.0),
    (9.60, v(1.60, 10.0, -15.5), v(-1.20, 0.00, 7.0), 50.0),
    (10.60, v(1.20, 10.6, -16.0), v(-1.40, 0.00, 7.5), 49.0),
    (11.50, v(0.80, 3.20, -5.80), v(-0.40, 0.90, 1.6), 49.0),
    (12.60, v(0.45, 1.75, -2.80), v(-0.30, 1.20, 1.2), 48.0),
])


def army_frame(t):
    xh = army_x(t)
    return v(xh, 0, HERO_IJ[1] * GZ)


def draw_army(ctx, cam, t, extra=(), skip=None, white=None, full_px=230, hero=True, band_wind=0.0, hero_cb=None,
              fog_near=7.0, fog_far=52.0):
    cr = CR.Crowd(cam, fog_col=FOG, fog_near=fog_near, fog_far=fog_far, fog_max=0.97)
    pl = army_pose_local(t)
    J0 = D.solve(pl)
    xa = army_x(t)
    offs = np.stack([GXo + xa, np.zeros_like(GXo), GZo], 1)
    wk = np.zeros(len(offs)) if white is None else white
    band = BF.Band(on=0.0, phase=0.0, wind=band_wind, vel=v(-1.0, 0, 0) * (1 - ramp(t, T_HALT, T_HALT + 0.8)))
    cr.add(J0, LEFT, offs, band=band, white_k=wk)
    ex = list(extra)
    hero_skip = (lambda gi, i: i == HERO_IDX or (skip is not None and skip(gi, i)))
    if hero:
        Jh = td.transform(J0, LEFT, offs[HERO_IDX])
        dep = cam.depth(Jh["chest"])

        def fn(c):
            if hero_cb:
                hero_cb(c, Jh)
            else:
                person(c, cam, Jh, white=1.0, band=band, t=t, fog=cr.fog(dep))
        ex.append((dep, fn))
    cr.draw(ctx, t, full_px=full_px, extra=ex, skip=hero_skip)
    return cr


def shot2(t):
    base = army_frame(t)
    c = CAM2.p(t) + base
    g = CAM2.g(t) + base
    cam = S.look(c, g, fov=CAM2.f(t))
    surf, ctx = new_surface()
    sky(ctx, cam, t)
    skyline(ctx, cam)
    floor(ctx, cam, tile=1.0, reach=50)
    draw_army(ctx, cam, t)
    embers(ctx, t, 0.6, drift=(c[0] * 40, 0))
    vignette(ctx, 0.5)
    return surf


# ================================================================ poses à mão
def P(pel, yaw, fL, fR, hL, hR, lean=0.0, roll=0.0, head=0.0, head_yaw=0.0, kL=None, kR=None):
    p = dict(pel=v(*pel), yaw=yaw, lean=lean, roll=roll, head=head, head_yaw=head_yaw,
             footL=v(*fL), footR=v(*fR), handL=v(*hL), handR=v(*hR))
    if kL is not None:
        p["knee_tL"] = v(*kL)
    if kR is not None:
        p["knee_tR"] = v(*kR)
    return A.norm_pose(p)


def head_c(pose):
    f, r = r3d.basis(pose["yaw"])
    lean = pose.get("lean", 0.0)
    tu = norm(v(0, 1, 0) * math.cos(lean) + f * math.sin(lean))
    return np.asarray(pose["pel"], float) + tu * (r3d.TORSO + r3d.NECK + r3d.HEAD_R * 0.95)


EDGE_Z, TOP_Y = -1.05, 0.40          # degrau (passeio) à frente da manada: z em [-4,5, EDGE_Z], altura TOP_Y
T_BREAK = T_MARCH + 13.0 * PER       # s = 13,5: dois pés no chão; empurrão do de trás
XB = None
XF = None


def _hero_tracks():
    global XB, XF
    XB = army_x(T_BREAK)
    XF = XB - 0.42
    wk = A.Walk([(T_BREAK, XB, 0.0), (T_BREAK + 0.20, XB - 0.06, -0.20), (13.95, XF, -0.78)],
                [(T_BREAK, LEFT), (T_BREAK + 0.25, -PI * 0.78), (13.95, -PI)], stride=0.50, t_start=T_BREAK)
    return wk


HERO_WALK = _hero_tracks()


def hero_walk_pose(t):
    p = HERO_WALK.pose(t, hip=0.905, amp=0.0)
    q = dict(p)
    # braços à frente às apalpadelas (cego), um pouco abertos
    sh_l, sh_r = A.shoulder(q, "L"), A.shoulder(q, "R")
    f, r = r3d.basis(q["yaw"])
    k = ramp(t, T_BREAK + 0.05, T_BREAK + 0.50)
    wob = 0.05 * math.sin(t * 9.0)
    hl = sh_l + f * 0.46 + v(0, -0.12 + wob, 0) - r * 0.08
    hr = sh_r + f * 0.48 + v(0, -0.10 - wob, 0) + r * 0.08
    q["handL"] = A.lerpv(A.hang(q, "L"), hl, k)
    q["handR"] = A.lerpv(A.hang(q, "R"), hr, k)
    q["lean"] = 0.10 + 0.08 * k
    q["head"] = -0.05
    # mistura a partir da pose da manada (empurrão): 0,15 s
    m = ramp(t, T_BREAK, T_BREAK + 0.32)
    if m < 1:
        army = world_pose(army_pose_local(t), LEFT, v(XB if t >= T_BREAK else army_x(t), 0, 0))
        army["pel"] = army["pel"] + v(0, 0, -0.10 * m)
        return A.pmix(army, q, m)
    return A.norm_pose(q)


def _hero_fall_track():
    Y = TOP_Y
    x = XF
    k0 = hero_walk_pose(13.95)
    st_k = (x, Y + 0.05, -1.52)
    keys = [
        (13.95, k0),
        (14.08, P((x, 0.80, -0.98), -PI, (x + 0.09, 0.07, -0.72), (x - 0.09, 0.17, -1.00),
                  (x + 0.22, 0.78, -1.50), (x - 0.22, 0.74, -1.52), lean=0.80, head=-0.25)),
        (14.22, P((x, 0.74, -1.22), -PI, (x + 0.09, 0.14, -0.82), (x - 0.09, Y + 0.10, -1.08),
                  (x + 0.22, Y + 0.05, -1.80), (x - 0.22, Y + 0.05, -1.82), lean=1.15, head=-0.35)),
        (14.40, P((x, Y + 0.45, -1.50), -PI, (x + 0.10, Y + 0.07, -1.10), (x - 0.10, Y + 0.07, -1.12),
                  (x + 0.19, Y + 0.05, -1.98), (x - 0.19, Y + 0.05, -2.00), lean=1.30, head=-0.30,
                  kL=(x + 0.10, Y + 0.05, -1.52), kR=(x - 0.10, Y + 0.05, -1.53))),
        (14.80, P((x, Y + 0.44, -1.50), -PI, (x + 0.10, Y + 0.07, -1.10), (x - 0.10, Y + 0.07, -1.12),
                  (x + 0.19, Y + 0.05, -1.98), (x - 0.19, Y + 0.05, -2.00), lean=1.28, head=-0.10,
                  kL=(x + 0.10, Y + 0.05, -1.52), kR=(x - 0.10, Y + 0.05, -1.53))),
        (15.20, P((x, Y + 0.49, -1.50), -PI, (x + 0.10, Y + 0.07, -1.10), (x - 0.10, Y + 0.07, -1.12),
                  (x + 0.16, Y + 0.38, -1.66), (x - 0.16, Y + 0.38, -1.66), lean=0.06, head=0.12,
                  kL=(x + 0.10, Y + 0.05, -1.55), kR=(x - 0.10, Y + 0.05, -1.55))),
    ]
    return keys


def _kneel_base(t_):
    Y, x = TOP_Y, XF
    return P((x, Y + 0.49, -1.50), -PI, (x + 0.10, Y + 0.07, -1.10), (x - 0.10, Y + 0.07, -1.12),
             (x + 0.16, Y + 0.38, -1.66), (x - 0.16, Y + 0.38, -1.66), lean=0.04, head=0.0,
             kL=(x + 0.10, Y + 0.05, -1.55), kR=(x - 0.10, Y + 0.05, -1.55))


def _hero_rip_keys():
    base = _kneel_base(0)
    hc = head_c(base)
    f, r = r3d.basis(-PI)
    up = v(0, 1, 0)
    R = r3d.HEAD_R
    side = lambda s_, lift, fw=0.03: hc + r * (s_ * (R + 0.035)) + up * lift + f * fw
    keys = []
    keys.append((15.20, A.with_(base, head=0.12)))
    keys.append((15.38, A.with_(base, handL=A.shoulder(base, "L") + f * 0.40 - r * 0.10 - up * 0.05,
                                handR=A.shoulder(base, "R") + f * 0.40 + r * 0.10 - up * 0.05, head=0.08)))
    keys.append((15.55, A.with_(base, handL=side(-1, 0.0), handR=side(1, 0.0), head=0.05)))
    keys.append((15.80, A.with_(base, handL=side(-1, 0.01), handR=side(1, 0.01), head=0.02)))
    keys.append((16.05, A.with_(base, handL=side(-1, 0.10, 0.06), handR=side(1, 0.10, 0.06), head=-0.05)))
    keys.append((16.30, A.with_(base, handL=side(-0.8, 0.27, 0.05), handR=side(0.8, 0.27, 0.05), head=-0.12,
                                lean=0.0)))
    # mão esquerda (lado +x, ecrã à direita) leva a venda para trás e atira-a
    shl = A.shoulder(base, "L")
    keys.append((16.45, A.with_(base, handL=shl - r * 0.42 + up * 0.20 + f * -0.10, handR=side(0.5, 0.05, 0.10),
                                head=-0.05, roll=-0.08)))
    keys.append((16.62, A.with_(base, handL=shl - r * 0.38 + up * 0.30 + f * 0.30,
                                handR=A.shoulder(base, "R") + f * 0.38 + r * 0.12 - up * 0.20, head=0.0, roll=0.05)))
    keys.append((16.90, A.with_(base, handL=A.hang(base, "L", fwd=0.12, down=0.48),
                                handR=A.hang(base, "R", fwd=0.12, down=0.46), head=0.02, roll=0.0)))
    keys.append((17.15, A.with_(base, handL=A.hang(base, "L", fwd=0.14, down=0.47),
                                handR=A.hang(base, "R", fwd=0.14, down=0.46), head=-0.05, head_yaw=0.45)))
    keys.append((17.40, A.with_(base, handL=A.hang(base, "L", fwd=0.14, down=0.47),
                                handR=A.hang(base, "R", fwd=0.14, down=0.46), head=-0.02, head_yaw=-0.40)))
    keys.append((17.60, A.with_(base, handL=A.hang(base, "L", fwd=0.14, down=0.47),
                                handR=A.hang(base, "R", fwd=0.14, down=0.46), head=0.0, head_yaw=-0.75)))
    return keys


HERO_FALL = A.PoseTrack(_hero_fall_track() + _hero_rip_keys()[1:])
T_RIP0, T_RIP1, T_THROW = 15.80, 16.30, 16.60


def hero_band_on(t):
    return ramp(t, T_RIP0, T_RIP1)


HERO_FB = None


def _hero_fb():
    """Venda atirada: parte da mão esquerda no instante do lançamento (para a direita do ecrã e para cima)."""
    p = HERO_FALL(T_THROW)
    J = D.solve(A.norm_pose(p))
    return BF.FreeBand(T_THROW, J["handL"] + v(0, 0.02, 0), v(3.2, 3.0, 0.6), spin=(5.0, 8.0), seed=4, floor=TOP_Y,
                       drag=0.5)


HERO_FB = _hero_fb()


def hero_pose(t):
    """Pose do herói desde que sai da manada até ao fim do plano 5."""
    if t < 13.95:
        return hero_walk_pose(t)
    return HERO_FALL(t)


# ================================================================ PLANOS 3 e 4 (12,6 – 17,6 s): empurrão, queda, arranca a venda
S3_T = (12.60, 15.30)
S4_T = (15.30, 17.60)


def platform(ctx, cam, x0=-60.0, x1=40.0, fog=0.0):
    box3d(ctx, cam, x0, x1, 0.0, TOP_Y, -4.5, EDGE_Z, (0.38, 0.38, 0.45), lw=2.5, fog=fog)
    # aresta de cima ligeiramente iluminada
    a, b = cam.pxs(np.array([[x0, TOP_Y, EDGE_Z], [x1, TOP_Y, EDGE_Z]]))[0]
    ctx.move_to(*a)
    ctx.line_to(*b)
    ctx.set_source_rgba(0.75, 0.77, 0.88, 0.35)
    ctx.set_line_width(3.0)
    ctx.stroke()


def hero_band(t, pose=None):
    if t < T_RIP0:
        vel = v(-1.1, 0, 0) if t < T_BREAK else v(0, 0, 0)
        return BF.Band(on=0.0, vel=vel)
    if t < T_RIP1:
        return BF.Band(on=hero_band_on(t))
    return None


def held_ring(ctx, cam, J, t, hand="handL", part=None):
    """Venda já tirada, presa numa mão (anel pendurado) até ser atirada."""
    if not (T_RIP1 <= t < T_THROW):
        return
    k = ramp(t, T_RIP1, T_RIP1 + 0.15)
    h = J[hand]
    cen = h + v(0, -0.06 - 0.05 * k, 0)
    n_ = norm(v(0.3, 1.0 - 0.6 * k, 0.4 * k))
    BF.draw_ring(ctx, cam, cen, n_, r3d.HEAD_R * (1.12 - 0.15 * k), hw=0.05, ref=h, part=part)


def draw_hero(ctx, cam, t, pose=None, fog=0.0, name="hero", band=None, after=None):
    pose = hero_pose(t) if pose is None else pose
    J = solve(pose, name)
    band = hero_band(t) if band is None else band
    held_ring(ctx, cam, J, t, part="back")

    def ah():
        held_ring(ctx, cam, J, t, part="front")
    person(ctx, cam, J, white=1.0, band=band, t=t, fog=fog, after_head=ah)
    if after:
        after(J)
    return J


CAM3 = A.CamTrack([
    (12.60, v(-6.10, 1.60, -4.40), v(-6.95, 1.05, -0.4), 50.0),
    (13.34, v(-6.60, 1.45, -3.90), v(-8.15, 0.95, -0.7), 50.0),
    (14.00, v(-5.85, 1.10, -2.30), v(-8.45, 0.65, -1.45), 48.0),
    (15.30, v(-5.95, 1.20, -2.20), v(-8.48, 0.85, -1.55), 47.0),
])
CAM4 = A.CamTrack([
    (15.30, v(-6.40, 1.45, -3.60), v(-8.48, 1.15, -1.5), 46.0),
    (16.35, v(-6.65, 1.48, -3.35), v(-8.48, 1.25, -1.5), 44.0),
    (17.60, v(-6.35, 1.50, -3.65), v(-8.45, 1.15, -1.5), 47.0),
])


def scene_platform(t, cam, hero_fn=None, army_skip=None, extra=()):
    surf, ctx = new_surface()
    sky(ctx, cam, t)
    skyline(ctx, cam)
    floor(ctx, cam, tile=1.0, reach=45)
    platform(ctx, cam)
    ex = list(extra)
    if hero_fn is not None:
        p = hero_pose(t)
        dep = cam.depth(np.asarray(p["pel"]) + v(0, 0.5, 0))
        ex.append((dep, lambda c: hero_fn(c)))
    if T_THROW <= t:
        st = HERO_FB.state(t)
        if st is not None:
            ex.append((cam.depth(st[0]), lambda c: BF.draw_free(c, cam, HERO_FB, t)))
    near = lambda gi, i: cam.depth(v(GXo[i] + army_x(t), 1.0, GZo[i])) < 1.3
    sk = near if army_skip is None else (lambda gi, i: near(gi, i) or army_skip(gi, i))
    draw_army(ctx, cam, t, extra=ex, hero=(t < T_BREAK), skip=sk)
    return surf, ctx


def shot3(t):
    cam = CAM3(t)
    hero_fn = None if t < T_BREAK else (lambda c: draw_hero(c, cam, t))
    surf, ctx = scene_platform(t, cam, hero_fn)
    embers(ctx, t, 0.5)
    vignette(ctx, 0.5)
    return surf


def shot4(t):
    cam = CAM4(t)
    surf, ctx = scene_platform(t, cam, lambda c: draw_hero(c, cam, t))
    embers(ctx, t, 0.5)
    vignette(ctx, 0.55)
    return surf


# ================================================================ PLANO 5 (17,6 – 21,6 s): ajuda o primeiro a subir; DROP = arranca-lhe a venda
S5_T = (17.60, 21.595)
X_END = army_x(DUR)


def _pick_g1():
    xs = GXo + X_END
    cand = np.nonzero(GJ == 0)[0]
    i = cand[np.argmin(np.abs(xs[cand] - (XF + 0.55)))]
    return int(i)


G1_IDX = _pick_g1()
G1X0 = float(GXo[G1_IDX] + X_END)
G1Z0 = float(GZo[G1_IDX])
XG = XF + 0.30                      # onde o G1 se ajoelha / sobe
T_FREE1 = DROP


def _g1_walk():
    return A.Walk([(17.75, G1X0, G1Z0), (18.05, G1X0 - 0.05, G1Z0 - 0.15), (18.45, XG, -0.70)],
                  [(17.75, LEFT), (18.10, -PI * 0.80), (18.45, -PI)], stride=0.48, t_start=17.75)


G1_WALK = _g1_walk()


def g1_walk_pose(t):
    p = G1_WALK.pose(t, hip=0.905, amp=0.0)
    q = dict(p)
    f, r = r3d.basis(q["yaw"])
    k = ramp(t, 17.75, 18.0)
    wob = 0.05 * math.sin(t * 8.0 + 1)
    q["handL"] = A.lerpv(A.hang(q, "L"), A.shoulder(q, "L") + f * 0.45 + v(0, -0.12 + wob, 0) - r * 0.06, k)
    q["handR"] = A.lerpv(A.hang(q, "R"), A.shoulder(q, "R") + f * 0.47 + v(0, -0.10 - wob, 0) + r * 0.06, k)
    q["lean"] = 0.10 * k
    q["head"] = 0.0
    if t < 17.75:
        st = world_pose(army_pose_local(t), LEFT, v(G1X0, 0, G1Z0))
        return A.norm_pose(st)
    return A.norm_pose(q)


def _g1_keys():
    x, Y = XG, TOP_Y
    G = (XF + 0.21, 0.66, -1.00)
    keys = [(18.45, g1_walk_pose(18.45)),
            (18.68, P((x, 0.62, -0.78), -PI, (x + 0.10, 0.07, -0.46), (x - 0.10, 0.07, -0.48),
                      (x + 0.20, Y + 0.05, -1.14), (x - 0.20, Y + 0.05, -1.14), lean=0.50, head=0.10,
                      kL=(x + 0.10, 0.05, -0.85), kR=(x - 0.10, 0.05, -0.86))),
            (18.85, P((x, 0.50, -0.80), -PI, (x + 0.10, 0.07, -0.42), (x - 0.10, 0.07, -0.43),
                      (x + 0.20, Y + 0.05, -1.14), (x - 0.20, Y + 0.05, -1.14), lean=0.32, head=0.05,
                      kL=(x + 0.10, 0.05, -0.85), kR=(x - 0.10, 0.05, -0.86))),
            (19.12, P((x, 0.50, -0.80), -PI, (x + 0.10, 0.07, -0.42), (x - 0.10, 0.07, -0.43),
                      (x + 0.12, 0.92, -0.98), (x - 0.20, Y + 0.05, -1.14), lean=0.20, head=-0.25,
                      kL=(x + 0.10, 0.05, -0.85), kR=(x - 0.10, 0.05, -0.86))),
            (19.40, P((x, 0.50, -0.80), -PI, (x + 0.10, 0.07, -0.42), (x - 0.10, 0.07, -0.43),
                      G, (x - 0.20, Y + 0.05, -1.14), lean=0.22, head=-0.20,
                      kL=(x + 0.10, 0.05, -0.85), kR=(x - 0.10, 0.05, -0.86))),
            (19.75, P((x, 0.74, -0.72), -PI, (x + 0.10, 0.07, -0.95), (x - 0.10, 0.07, -0.44),
                      (XF + 0.20, 0.96, -1.08), (x - 0.18, 0.75, -0.95), lean=0.25, head=-0.15,
                      kL=(x + 0.10, 0.55, -1.05), kR=(x - 0.10, 0.05, -0.80))),
            (19.95, P((x, 0.90, -0.76), -PI, (x + 0.10, 0.07, -0.95), (x - 0.10, 0.07, -0.58),
                      (XF + 0.19, 1.18, -1.15), A.hang(dict(pel=v(x, 0.90, -0.76), yaw=-PI), "R"),
                      lean=0.12, head=-0.10)),
            (20.12, P((x, 0.98, -0.86), -PI, (x + 0.10, 0.07, -0.95), (x - 0.10, Y + 0.20, -1.10),
                      (XF + 0.18, 1.28, -1.22), (x - 0.25, 0.95, -0.90), lean=0.30, head=-0.10,
                      kR=(x - 0.10, Y + 0.55, -1.30))),
            (20.30, P((x, 0.97, -0.98), -PI, (x + 0.10, 0.12, -0.97), (x - 0.10, Y + 0.07, -1.25),
                      (XF + 0.17, 1.35, -1.30), (x - 0.25, 1.00, -0.98), lean=0.40, head=-0.05,
                      kR=(x - 0.10, Y + 0.55, -1.42))),
            (20.48, P((x, 1.20, -1.14), -PI, (x + 0.10, Y + 0.25, -1.10), (x - 0.10, Y + 0.07, -1.25),
                      (XF + 0.16, 1.45, -1.36), (x - 0.22, 1.08, -1.10), lean=0.30, head=0.0,
                      kL=(x + 0.10, Y + 0.50, -1.38))),
            (20.66, P((x, Y + 0.925, -1.20), -PI, (x + 0.10, Y + 0.07, -1.18), (x - 0.10, Y + 0.07, -1.25),
                      (XF + 0.16, 1.50, -1.36), (x - 0.20, 1.12, -1.14), lean=0.10, head=0.0)),
            (20.90, P((x, Y + 0.925, -1.20), -PI, (x + 0.10, Y + 0.07, -1.18), (x - 0.10, Y + 0.07, -1.25),
                      (x + 0.22, Y + 0.38, -1.22), (x - 0.22, Y + 0.38, -1.20), lean=0.02, head=0.0)),
            (21.30, P((x, Y + 0.925, -1.20), -PI, (x + 0.10, Y + 0.07, -1.18), (x - 0.10, Y + 0.07, -1.25),
                      (x + 0.22, Y + 0.38, -1.22), (x - 0.22, Y + 0.38, -1.20), lean=0.0, head=-0.08,
                      head_yaw=0.15)),
            (21.60, P((x, Y + 0.925, -1.20), -PI, (x + 0.10, Y + 0.07, -1.18), (x - 0.10, Y + 0.07, -1.25),
                      (x + 0.22, Y + 0.38, -1.22), (x - 0.22, Y + 0.38, -1.20), lean=-0.06, head=-0.22)),
            (21.95, P((x, Y + 0.925, -1.20), -PI, (x + 0.10, Y + 0.07, -1.18), (x - 0.10, Y + 0.07, -1.25),
                      (x + 0.30, Y + 0.55, -1.30), (x - 0.30, Y + 0.55, -1.28), lean=-0.10, head=-0.30)),
            ]
    return keys


G1_TRACK = A.PoseTrack(_g1_keys())


def g1_pose(t):
    if t < 18.45:
        return g1_walk_pose(t)
    return G1_TRACK(t)


def _hero5_keys():
    x, Y = XF, TOP_Y
    G = (XF + 0.21, 0.66, -1.00)
    hang = lambda pel, side: A.hang(dict(pel=v(*pel), yaw=0.0), side)
    st = (x, Y + 0.925, -1.48)
    gh = head_c(G1_TRACK(21.3))
    R = r3d.HEAD_R
    keys = [
        (17.60, P(st, 0.0, (x - 0.10, Y + 0.07, -1.50), (x + 0.10, Y + 0.07, -1.45), hang(st, "L"), hang(st, "R"),
                  head=0.30)),
        (18.30, P(st, 0.0, (x - 0.10, Y + 0.07, -1.50), (x + 0.10, Y + 0.07, -1.45), hang(st, "L"), hang(st, "R"),
                  head=0.55, head_yaw=0.20)),
        (18.52, P((x, Y + 0.72, -1.45), 0.0, (x - 0.10, Y + 0.07, -1.50), (x + 0.11, Y + 0.12, -1.64),
                  hang((x, Y + 0.72, -1.45), "L"), hang((x, Y + 0.72, -1.45), "R"), lean=0.25, head=0.5)),
        (18.75, P((x, Y + 0.49, -1.30), 0.0, (x - 0.11, Y + 0.07, -1.70), (x + 0.11, Y + 0.07, -1.71),
                  (x - 0.18, Y + 0.38, -1.12), (x + 0.18, Y + 0.38, -1.12), lean=0.35, head=0.45,
                  kL=(x - 0.11, Y + 0.05, -1.25), kR=(x + 0.11, Y + 0.05, -1.25))),
        (19.05, P((x, Y + 0.44, -1.40), 0.0, (x - 0.11, Y + 0.07, -1.72), (x + 0.11, Y + 0.07, -1.73),
                  (x - 0.26, Y + 0.04, -1.12), (x + 0.22, 0.70, -0.98), lean=1.00, head=0.35,
                  kL=(x - 0.11, Y + 0.05, -1.25), kR=(x + 0.11, Y + 0.05, -1.25))),
        (19.40, P((x, Y + 0.44, -1.40), 0.0, (x - 0.11, Y + 0.07, -1.72), (x + 0.11, Y + 0.07, -1.73),
                  (x - 0.26, Y + 0.04, -1.12), G, lean=1.02, head=0.40,
                  kL=(x - 0.11, Y + 0.05, -1.25), kR=(x + 0.11, Y + 0.05, -1.25))),
        (19.75, P((x, Y + 0.47, -1.42), 0.0, (x - 0.11, Y + 0.07, -1.72), (x + 0.11, Y + 0.07, -1.73),
                  (x - 0.26, Y + 0.04, -1.14), (XF + 0.20, 0.96, -1.08), lean=0.62, head=0.30,
                  kL=(x - 0.11, Y + 0.05, -1.25), kR=(x + 0.11, Y + 0.05, -1.25))),
        (19.98, P((x, Y + 0.62, -1.55), 0.0, (x - 0.11, Y + 0.07, -1.74), (x + 0.12, Y + 0.07, -1.42),
                  (x - 0.22, Y + 0.30, -1.35), (XF + 0.19, 1.18, -1.15), lean=0.25, head=0.20,
                  kL=(x - 0.11, Y + 0.05, -1.40), kR=(x + 0.13, Y + 0.50, -1.30))),
        (20.30, P((x, Y + 0.88, -1.68), 0.0, (x - 0.10, Y + 0.07, -1.88), (x + 0.12, Y + 0.07, -1.45),
                  (x - 0.22, Y + 0.45, -1.70), (XF + 0.17, 1.35, -1.30), lean=-0.12, head=0.20)),
        (20.66, P((x, Y + 0.915, -1.70), 0.0, (x - 0.10, Y + 0.07, -1.84), (x + 0.11, Y + 0.07, -1.58),
                  hang((x, Y + 0.915, -1.70), "L"), (XF + 0.16, 1.50, -1.36), lean=-0.05, head=0.10)),
        (20.90, P((x, Y + 0.92, -1.66), 0.0, (x - 0.10, Y + 0.07, -1.78), (x + 0.11, Y + 0.07, -1.60),
                  hang((x, Y + 0.92, -1.66), "L"), hang((x, Y + 0.92, -1.66), "R"), lean=0.0, head=0.05)),
        (21.30, P((x, Y + 0.92, -1.62), 0.0, (x - 0.10, Y + 0.07, -1.74), (x + 0.11, Y + 0.07, -1.56),
                  gh + v(-(R + 0.04), 0.00, -0.02), gh + v(R + 0.04, 0.00, -0.02), lean=0.06, head=0.0)),
        (21.48, P((x, Y + 0.92, -1.62), 0.0, (x - 0.10, Y + 0.07, -1.74), (x + 0.11, Y + 0.07, -1.56),
                  gh + v(-(R + 0.02), 0.16, -0.02), gh + v(R + 0.02, 0.16, -0.02), lean=0.02, head=-0.10)),
        (21.62, P((x, Y + 0.92, -1.64), 0.0, (x - 0.10, Y + 0.07, -1.74), (x + 0.11, Y + 0.07, -1.56),
                  gh + v(-0.12, 0.42, -0.10), gh + v(0.12, 0.42, -0.10), lean=-0.04, head=-0.30)),
        (21.85, P((x, Y + 0.92, -1.64), 0.0, (x - 0.10, Y + 0.07, -1.74), (x + 0.11, Y + 0.07, -1.56),
                  gh + v(-0.30, 0.30, -0.25), gh + v(0.30, 0.30, -0.25), lean=-0.06, head=-0.40)),
    ]
    return keys


HERO5 = A.PoseTrack(_hero5_keys())
T_G1_RIP0, T_G1_RIP1 = 21.36, 21.60


def g1_band(t):
    if t < T_G1_RIP0:
        return BF.Band(on=0.0, phase=1.3, vel=v(0, 0, 0))
    if t < T_G1_RIP1:
        return BF.Band(on=ramp(t, T_G1_RIP0, T_G1_RIP1), phase=1.3)
    return None


G1_FB = BF.FreeBand(T_G1_RIP1, head_c(G1_TRACK(T_G1_RIP1)) + v(0, 0.30, -0.05), v(0.4, 5.2, -0.3),
                    spin=(6.0, 9.0), seed=7, floor=TOP_Y, drag=0.8)


def g1_white(t):
    return ramp(t, DROP, DROP + 0.22)


CAM5 = A.CamTrack([
    (17.60, v(-4.75, 1.55, -0.55), v(-8.20, 1.15, -1.20), 50.0),
    (19.40, v(-4.95, 1.40, -0.60), v(-8.20, 1.00, -1.15), 49.0),
    (20.70, v(-4.95, 1.60, -0.65), v(-8.20, 1.35, -1.30), 49.0),
    (21.55, v(-5.45, 1.75, -0.80), v(-8.20, 1.70, -1.40), 44.0),
    (21.60, v(-5.75, 1.70, -0.80), v(-8.20, 1.62, -1.40), 48.0),
])


def scene5(t, cam):
    surf, ctx = new_surface()
    sky(ctx, cam, t)
    skyline(ctx, cam)
    floor(ctx, cam, tile=1.0, reach=45)
    platform(ctx, cam)
    ex = []
    ph = HERO5(t)
    gp = g1_pose(t)

    def dh(c):
        J = solve(ph, "hero")
        person(c, cam, J, white=1.0, t=t)

    def dg(c):
        J = solve(gp, "g1")
        person(c, cam, J, white=g1_white(t), band=g1_band(t), t=t)
    ex.append((cam.depth(np.asarray(ph["pel"]) + v(0, 0.4, 0)), dh))
    ex.append((cam.depth(np.asarray(gp["pel"]) + v(0, 0.4, 0)), dg))
    st = G1_FB.state(t)
    if st is not None:
        ex.append((cam.depth(st[0]), lambda c: BF.draw_free(c, cam, G1_FB, t)))
    st = HERO_FB.state(t)
    if st is not None and st[3] > 0:
        ex.append((cam.depth(st[0]), lambda c: BF.draw_free(c, cam, HERO_FB, t)))
    xa = army_x(t)
    sk = lambda gi, i: i == G1_IDX or cam.depth(v(GXo[i] + xa, 1.0, GZo[i])) < 1.6
    draw_army(ctx, cam, t, extra=ex, hero=False, skip=sk)
    return surf, ctx


def shot5(t):
    cam = CAM5(t)
    surf, ctx = scene5(t, cam)
    embers(ctx, t, 0.5)
    vignette(ctx, 0.5)
    return surf


# ================================================================ REAÇÃO EM CADEIA: cada libertado vai libertar outro
SLOT_X = GXo + X_END                 # posições da manada parada
SLOT_Z = GZo.copy()
STAND_D = 0.42                       # o libertador fica a 0,42 m à frente da vítima (que olha para -x)
T_SIM_END = 44.5


class Agent:
    def __init__(self, name, t_free, x, z, yaw, slot=None):
        self.name, self.t_free, self.slot = name, t_free, slot
        self.segs = []                # (t0, t1, kind, data)
        self.x, self.z, self.yaw = x, z, yaw


def _simulate():
    rng = np.random.default_rng(11)
    claimed = {HERO_IDX, G1_IDX}
    agents = []
    hero = Agent("hero", 0.0, XF - 0.15, -0.55, 0.0)
    w1 = Agent("w1", DROP, XG + 0.35, -0.55, 0.0, slot=G1_IDX)
    hero.ready, w1.ready = 24.15, 24.55
    agents += [hero, w1]
    events = []                       # (t0, liberador, índice da vítima)
    queue = [hero, w1]
    n_front = 0
    while queue:
        queue.sort(key=lambda a_: a_.ready)
        ag = queue.pop(0)
        if ag.ready > T_SIM_END:
            continue
        # vítima: a cinzenta livre mais perto (preferir à frente/ao lado, não muito para dentro)
        d = np.hypot(SLOT_X - ag.x, (SLOT_Z - ag.z) * 1.3)
        d = d + 0.25 * SLOT_Z + rng.uniform(0, 0.3, len(d))
        order = np.argsort(d)
        vi = None
        for i in order[:60]:
            if int(i) not in claimed:
                vi = int(i)
                break
        if vi is None:
            continue
        claimed.add(vi)
        vx, vz = SLOT_X[vi], SLOT_Z[vi]
        sx, sz = vx - STAND_D, vz + rng.uniform(-0.04, 0.04)
        path = [(ag.x, ag.z)]
        if ag.z > -0.3:                              # está dentro da manada: sai para o corredor da frente
            za = ag.z - GZ / 2
            path.append((ag.x - 0.05, za))
        else:
            za = ag.z
        if abs(path[-1][0] - sx) > 0.05:
            path.append((sx, za))
        path.append((sx, sz))
        # comprimento e tempo do caminho
        L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path[:-1], path[1:]))
        dur = max(0.75, L / 1.15)
        t_go = ag.ready
        t_arr = t_go + dur
        t0 = t_arr + 0.45
        tf = t0 + 0.25
        ag.segs.append((t_go, t_arr, "walk", dict(path=path, yaw0=ag.yaw)))
        ag.segs.append((t_arr, tf + 0.60, "rescue", dict(vi=vi, t0=t0, sx=sx, sz=sz)))
        ag.x, ag.z, ag.yaw = sx, sz, PI / 2
        ag.ready = tf + 0.60
        events.append((t0, ag.name, vi))
        nv = Agent("v%d" % vi, tf, vx, vz, LEFT, slot=vi)
        nv.ready = tf + 1.05 + rng.uniform(0, 0.35)
        agents.append(nv)
        queue.append(ag)
        queue.append(nv)
    return agents, events


AGENTS, EVENTS = _simulate()
AG_BY_NAME = {a_.name: a_ for a_ in AGENTS}
VICTIM_T0 = {vi: t0 for t0, nm, vi in EVENTS}


def freed_time(i):
    """Instante em que o membro i da manada fica livre (simulação perto, onda para o resto)."""
    if i == HERO_IDX:
        return 0.0
    if i == G1_IDX:
        return DROP + 0.1
    if i in VICTIM_T0:
        return VICTIM_T0[i] + 0.25
    return WAVE_T(i)


def _wave():
    """Onda branca em diagonal pela multidão (plano de cima): começa onde a cadeia está e alastra."""
    ox, oz = XF, 0.0
    dx, dz = SLOT_X - ox, SLOT_Z - oz
    # diagonal: avança mais depressa ao longo de (-x, +z)
    u = (-dx * 0.75 + dz * 0.66)
    w = np.hypot(dx, dz)
    tt = 40.5 + 0.11 * w + 0.12 * np.maximum(0, -u) * 0.0 + 0.010 * w * w * 0.0
    tt = 41.0 + np.maximum(0, w - 6.0) / 2.9 + 0.05 * np.abs(-dx * 0.66 - dz * 0.75)
    rng = np.random.default_rng(5)
    tt += rng.uniform(-0.6, 0.6, len(tt))
    return tt


_WAVE = _wave()


def WAVE_T(i):
    return float(_WAVE[i])


print_stats = False


def crowd_idle_local():
    return army_pose_local(DUR)


_IDLE_L = None


def slot_pose(i, t):
    global _IDLE_L
    if _IDLE_L is None:
        _IDLE_L = crowd_idle_local()
    q = world_pose(_IDLE_L, LEFT, v(SLOT_X[i], 0, SLOT_Z[i]))
    return A.norm_pose(q)


_TRK = {}


def _round_path(path, step=0.12):
    """Cantos arredondados (Chaikin) e pontos a cada ~12 cm: a marcha não pára nas esquinas."""
    P = np.array(path, float)
    if len(P) > 2:
        for _ in range(3):
            Q = [P[0]]
            for a, b in zip(P[:-1], P[1:]):
                Q.append(a * 0.75 + b * 0.25)
                Q.append(a * 0.25 + b * 0.75)
            Q.append(P[-1])
            P = np.array(Q)
    seg = np.hypot(*np.diff(P, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    if cum[-1] < 1e-6:
        return [tuple(P[0]), tuple(P[-1] + 1e-3)]
    m = max(2, int(cum[-1] / step) + 1)
    u = np.linspace(0, cum[-1], m)
    return [(float(np.interp(x, cum, P[:, 0])), float(np.interp(x, cum, P[:, 1]))) for x in u]


def _walk_for(ag, k):
    key = (ag.name, k)
    if key in _TRK:
        return _TRK[key]
    t_go, t_arr, _, d = ag.segs[k]
    path = _round_path(d["path"])
    n = len(path)
    ts = np.linspace(t_go, t_arr, n)
    # tempo proporcional ao comprimento dos troços
    lens = [0.0] + [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path[:-1], path[1:])]
    cum = np.cumsum(lens)
    ts = t_go + (t_arr - t_go) * cum / max(cum[-1], 1e-6)
    pos = [(float(tk), px_, pz_) for tk, (px_, pz_) in zip(ts, path)]
    yaws = [(t_go, d["yaw0"])]
    for j in range(0, n - 1, 3):
        a, b = path[j], path[min(n - 1, j + 3)]
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-4:
            continue
        tk = ts[j] + 0.20
        if tk < t_arr - 0.45:
            yaws.append((tk, math.atan2(b[0] - a[0], b[1] - a[1])))
    yaws.append((t_arr, PI / 2))
    yv = np.unwrap([y for _, y in yaws])
    dedup = []
    for (tk, _), y in zip(yaws, yv):
        if dedup and tk <= dedup[-1][0] + 1e-3:
            continue
        dedup.append((tk, float(y)))
    w = A.Walk(pos, dedup, stride=0.55, t_start=t_go, t_stop=t_arr, t0=t_go - 0.6, t1=t_arr + 0.6, dt=1 / 240)
    _TRK[key] = w
    return w


def _rescue_for(ag, k):
    key = (ag.name, k, "r")
    if key in _TRK:
        return _TRK[key]
    t_arr, t_end, _, d = ag.segs[k]
    vi, t0 = d["vi"], d["t0"]
    w = _walk_for(ag, k - 1)
    p0 = A.norm_pose(w.pose(t_arr))
    hv = head_c(slot_pose(vi, t0))
    R = r3d.HEAD_R
    zl, zr = v(0, 0, R + 0.045), v(0, 0, -(R + 0.045))
    up = v(0, 1, 0)
    # pés: o de trás dá um passinho para ficar lado a lado (a próxima marcha começa assim, sem saltos)
    sx, sz = d["sx"], d["sz"]
    tgtL, tgtR = v(sx, 0.07, sz + 0.10), v(sx, 0.07, sz - 0.10)
    if k + 1 < len(ag.segs) and ag.segs[k + 1][2] == "walk":
        tgtL, tgtR = _walk_for(ag, k + 1).feet(ag.segs[k + 1][0])
    dl = float(np.linalg.norm(p0["footL"] - tgtL))
    dr = float(np.linalg.norm(p0["footR"] - tgtR))
    mid = dict(p0)
    if dl >= dr:
        mid["footL"] = (p0["footL"] + tgtL) / 2 + v(0, 0.09, 0)
        mid["footR"] = tgtR * 0.5 + p0["footR"] * 0.5
    else:
        mid["footR"] = (p0["footR"] + tgtR) / 2 + v(0, 0.09, 0)
        mid["footL"] = tgtL * 0.5 + p0["footL"] * 0.5
    pc = dict(p0)
    pc["pel"] = v((tgtL[0] + tgtR[0]) / 2, p0["pel"][1], (tgtL[2] + tgtR[2]) / 2)
    pc["footL"], pc["footR"] = tgtL, tgtR
    for kk in ("knee_tL", "knee_tR"):
        pc.pop(kk, None)
        mid.pop(kk, None)
    mid["pel"] = (p0["pel"] + pc["pel"]) / 2
    mid["handL"] = A.lerpv(p0["handL"], hv + zl, 0.45) + v(0.24, -0.05, 0.04)
    mid["handR"] = A.lerpv(p0["handR"], hv + zr, 0.45) + v(0.24, -0.05, -0.04)
    p0b = A.norm_pose(pc)
    t_mid = t_arr + 0.5 * (t0 - 0.10 - t_arr)
    keys = [(t_arr, p0), (t_mid, A.norm_pose(mid)),
            (t0 - 0.10, A.with_(p0b, handL=hv + zl, handR=hv + zr, lean=0.08, head=0.05)),
            (t0 + 0.10, A.with_(p0b, handL=hv + zl * 0.9 + up * 0.17, handR=hv + zr * 0.9 + up * 0.17, lean=0.04,
                                head=-0.05)),
            (t0 + 0.26, A.with_(p0b, handL=hv + v(-0.08, 0.40, 0.12), handR=hv + v(-0.08, 0.40, -0.12), lean=-0.04,
                                head=-0.25)),
            (t0 + 0.52, A.with_(p0b, handL=A.shoulder(p0b, "L") + v(0.42, -0.12, 0.16),
                                handR=A.shoulder(p0b, "R") + v(0.42, -0.12, -0.16), lean=-0.02, head=-0.08)),
            (t0 + 0.85, A.with_(p0b, handL=A.hang(p0b, "L", fwd=0.08), handR=A.hang(p0b, "R", fwd=0.08), lean=0.0,
                                head=0.0))]
    tr = A.PoseTrack(keys)
    _TRK[key] = tr
    return tr


def _wonder(ag, t):
    """Acabou de ficar livre: levanta a cabeça, olha à volta, abre um pouco as mãos."""
    base = slot_pose(ag.slot, ag.t_free)
    u = t - ag.t_free
    k = ramp(u, 0.0, 0.30)
    q = dict(base)
    q["head"] = base["head"] - 0.35 * k + 0.20 * ramp(u, 0.6, 1.0)
    q["head_yaw"] = 0.45 * math.sin(min(u, 1.4) * 4.0) * k
    f, r = r3d.basis(base["yaw"])
    oh = 0.5 * math.sin(PI * clamp(u / 0.9))
    q["handL"] = A.lerpv(base["handL"], A.shoulder(base, "L") + f * 0.25 + v(0, -0.38, 0) - r * 0.12, oh)
    q["handR"] = A.lerpv(base["handR"], A.shoulder(base, "R") + f * 0.25 + v(0, -0.38, 0) + r * 0.12, oh)
    return A.norm_pose(q)


def agent_pose(ag, t):
    """Pose de um agente (herói, W1 ou libertado) no instante t (depois de livre)."""
    if ag.name == "hero" and t < 24.0:
        return None
    segs = ag.segs
    for k, (a, b, kind, d) in enumerate(segs):
        if t < a:
            # antes deste segmento: parado onde ficou
            if k == 0:
                if ag.slot is not None and ag.name != "w1":
                    p = _wonder(ag, t)
                    if t > a - 0.25:
                        w = _walk_for(ag, 0)
                        p = A.pmix(p, w.pose(a), ramp(t, a - 0.25, a))
                    return p
                return _walk_for(ag, 0).pose(a)
            return _rescue_for(ag, k - 1)(b_prev)
        if t < b:
            if kind == "walk":
                wp = _walk_for(ag, k).pose(t)
                if k > 0 and t < a + 0.35:
                    prev = A.norm_pose(_rescue_for(ag, k - 1)(a))
                    wp = A.norm_pose(wp)
                    prev["yaw"] = wp["yaw"] + ((prev["yaw"] - wp["yaw"] + PI) % (2 * PI) - PI)
                    return A.pmix(prev, wp, ramp(t, a, a + 0.35))
                return wp
            return _rescue_for(ag, k)(t)
        b_prev = b
    if segs:
        k = len(segs) - 1
        return _rescue_for(ag, k)(segs[k][1]) if segs[k][2] == "rescue" else _walk_for(ag, k).pose(segs[k][1])
    if ag.slot is not None:
        return _wonder(ag, t)
    return None


_FB = {}


def event_band(vi):
    if vi in _FB:
        return _FB[vi]
    t0 = VICTIM_T0[vi]
    rng = np.random.default_rng(vi)
    hv = head_c(slot_pose(vi, t0))
    fb = BF.FreeBand(t0 + 0.26, hv + v(-0.05, 0.42, 0), v(rng.uniform(-1.2, 0.6), rng.uniform(3.6, 5.0),
                                                           rng.uniform(-0.9, 0.9)),
                     spin=(rng.uniform(4, 7), rng.uniform(6, 10)), seed=int(vi), floor=0.0, drag=0.7)
    _FB[vi] = fb
    return fb


def victim_state(i, t):
    """Para uma vítima da cadeia: (pose, banda, branco) perto do momento em que é libertada; None se for sprite."""
    if i not in VICTIM_T0:
        return None
    t0 = VICTIM_T0[i]
    if t < t0 - 0.9:
        return None
    tf = t0 + 0.25
    if t < tf:
        p = slot_pose(i, t)
        u = ramp(t, t0 - 0.05, tf)
        return p, BF.Band(on=u, phase=i * 0.7), 0.0
    return None


def draw_chain(ctx, cam, t, extra=(), full_px=200, max_agents_full=400, bands_reach=30.0, fog_near=8.0, fog_far=55.0,
               hide_fn=None, no_hero=False, hide_xz=None, near_cut=1.0):
    """Manada parada + agentes (livres a andar/libertar) + vendas a voar/no chão."""
    cr = CR.Crowd(cam, fog_col=FOG, fog_near=fog_near, fog_far=fog_far, fog_max=0.97)
    pl = crowd_idle_local()
    J0 = D.solve(pl)
    offs = np.stack([SLOT_X, np.zeros_like(SLOT_X), SLOT_Z], 1)
    wk = np.array([clamp((t - freed_time(i)) / 0.25) for i in range(len(SLOT_X))])
    band = BF.Band(on=0.0, phase=0.0)
    cr.add(J0, LEFT, offs, band=band, white_k=wk)
    ex = list(extra)
    indiv = set()
    for ag in AGENTS:
        if ag.name == "hero" and (t < 24.0 or no_hero):
            continue
        if ag.slot is not None and t < ag.t_free:
            continue
        if ag.name != "hero" and ag.name != "w1" and not ag.segs and t > ag.t_free + 1.4:
            continue                                  # libertado que já não anda: fica como sprite branco
        p = agent_pose(ag, t)
        if p is None:
            continue
        if hide_xz is not None and hide_xz(p["pel"][0], p["pel"][2]):
            if ag.slot is not None:
                indiv.add(ag.slot)
            continue
        if ag.slot is not None:
            indiv.add(ag.slot)
        dep = cam.depth(np.asarray(p["pel"]) + v(0, 0.45, 0))
        if dep < near_cut:
            if ag.slot is not None:
                indiv.add(ag.slot)
            continue

        def fn(c, p=p, nm=ag.name, dep=dep):
            J = solve(p, nm)
            person(c, cam, J, white=1.0, t=t, fog=cr.fog(dep))
        ex.append((dep, fn))
    for i, t0 in VICTIM_T0.items():
        st = victim_state(i, t)
        if st is not None:
            indiv.add(i)
            p, bnd, wh = st
            dep = cam.depth(np.asarray(p["pel"]) + v(0, 0.45, 0))
            if dep < 0.3:
                continue

            def fn(c, p=p, bnd=bnd, i=i, dep=dep):
                J = solve(p, "v%d" % i)
                person(c, cam, J, white=wh, band=bnd, t=t, fog=cr.fog(dep))
            ex.append((dep, fn))
        if t >= t0 + 0.26:
            fb = event_band(i)
            stt = fb.state(t)
            if stt is not None:
                d = cam.depth(stt[0])
                if 0.4 < d < bands_reach:
                    ex.append((d, lambda c, fb=fb: BF.draw_free(c, cam, fb, t)))
    hide = indiv | {HERO_IDX, G1_IDX}
    near = lambda i: cam.depth(v(SLOT_X[i], 1.2, SLOT_Z[i])) < near_cut
    if hide_fn is None:
        sk = lambda gi, i: i in hide or near(i)
    else:
        sk = lambda gi, i: i in hide or hide_fn(i) or near(i)
    cr.draw(ctx, t, full_px=full_px, extra=ex, skip=sk)
    return cr


# ================================================================ PLANO 6 (21,6 – 24,6 s): o primeiro libertado vê
S6_T = (21.595, 24.60)


def _w1_keys6():
    x, Y = XG, TOP_Y
    base = G1_TRACK(21.95)
    f, r = r3d.basis(-PI)
    sh_l, sh_r = A.shoulder(base, "L"), A.shoulder(base, "R")
    palms = dict(handL=sh_l + f * 0.30 + v(0, -0.12, 0) - r * 0.02, handR=sh_r + f * 0.30 + v(0, -0.12, 0) + r * 0.02)
    hang = dict(handL=A.hang(base, "L"), handR=A.hang(base, "R"))
    return [(21.95, base),
            (22.40, A.with_(base, lean=0.0, head=-0.25, head_yaw=0.55, **hang)),
            (22.85, A.with_(base, lean=0.02, head=0.40, head_yaw=0.0, **palms)),
            (23.35, A.with_(base, lean=0.02, head=0.30, head_yaw=0.05, **palms)),
            (23.85, A.with_(base, lean=0.0, head=0.10, head_yaw=-0.55, **hang)),
            (24.60, A.with_(base, lean=0.0, head=0.15, head_yaw=-0.70, **hang))]


W1_6 = A.PoseTrack(_w1_keys6())


def _hero_keys6():
    base = HERO5(21.85)
    hang = dict(handL=A.hang(base, "L"), handR=A.hang(base, "R"))
    sh_r = A.shoulder(base, "R")
    gpos = head_c(W1_6(23.3)) + v(0.12, -0.26, 0.10)           # ombro do W1 (lado +x)
    point = sh_r + v(0.38, 0.10, 0.40)
    return [(21.85, base),
            (22.40, A.with_(base, lean=0.0, head=0.0, **hang)),
            (23.00, A.with_(base, lean=0.0, head=0.05, handL=hang["handL"], handR=gpos)),
            (23.45, A.with_(base, lean=0.0, head=0.05, handL=hang["handL"], handR=gpos)),
            (23.95, A.with_(base, lean=0.0, head=0.10, head_yaw=-0.5, handL=hang["handL"], handR=point)),
            (24.60, A.with_(base, lean=0.0, head=0.12, head_yaw=-0.55, handL=hang["handL"], handR=point))]


HERO6 = A.PoseTrack(_hero_keys6())

CAM6 = A.CamTrack([
    (21.595, v(-5.75, 1.70, -0.80), v(-8.20, 1.62, -1.40), 48.0),
    (22.40, v(-6.40, 1.95, -3.70), v(-8.30, 1.68, -1.40), 44.0),
    (23.40, v(-6.55, 1.95, -3.60), v(-8.30, 1.66, -1.40), 42.0),
    (24.60, v(-6.20, 2.30, -3.90), v(-8.30, 1.45, -1.10), 46.0),
])


def shot6(t):
    cam = CAM6(t)
    surf, ctx = new_surface()
    sky(ctx, cam, t)
    skyline(ctx, cam)
    floor(ctx, cam, tile=1.0, reach=45)
    platform(ctx, cam)
    ph = HERO6(t) if t >= 21.85 else HERO5(t)
    wp = W1_6(t) if t >= 21.95 else G1_TRACK(t)
    ex = []
    ex.append((cam.depth(np.asarray(ph["pel"]) + v(0, 0.4, 0)), lambda c: person(c, cam, solve(ph, "hero"), 1.0, t=t)))
    ex.append((cam.depth(np.asarray(wp["pel"]) + v(0, 0.4, 0)),
               lambda c: person(c, cam, solve(wp, "g1"), g1_white(t), band=g1_band(t), t=t)))
    for fb in (G1_FB, HERO_FB):
        st = fb.state(t)
        if st is not None:
            ex.append((cam.depth(st[0]), lambda c, fb=fb: BF.draw_free(c, cam, fb, t)))
    xa = army_x(t)
    sk = lambda gi, i: i == G1_IDX or cam.depth(v(GXo[i] + xa, 1.0, GZo[i])) < 1.6
    draw_army(ctx, cam, t, extra=ex, hero=False, skip=sk)
    embers(ctx, t, 0.6)
    vignette(ctx, 0.5)
    return surf


# ================================================================ PLANOS 7–10 (24,6 – 47,4 s): reação em cadeia
S7_T = (24.60, 30.60)
S8_T = (30.60, 36.40)
S9_T = (36.40, 42.00)
S10_T = (42.00, 47.40)


def _smooth_track(fn, t0, t1, dt=0.1, win=1.2):
    ts = np.arange(t0 - win, t1 + win + dt, dt)
    vals = np.array([fn(tt) for tt in ts])
    k = int(win / dt)
    ker = np.ones(2 * k + 1) / (2 * k + 1)
    sm = np.array([np.convolve(np.pad(vals[:, j], k, mode="edge"), ker, mode="valid") for j in range(vals.shape[1])]).T
    return lambda tt: np.array([np.interp(tt, ts, sm[:, j]) for j in range(sm.shape[1])])


def _hero_xz(tt):
    p = agent_pose(AG_BY_NAME["hero"], max(tt, 24.2))
    return np.array([p["pel"][0], p["pel"][2]])


HERO_XZ = _smooth_track(_hero_xz, 24.6, 47.4)


def _pick_close():
    """Libertação para o grande plano do plano 8: perto dos 33 s, de preferência na linha da frente."""
    best = None
    for t0, nm, vi in EVENTS:
        if not (31.2 < t0 < 35.2):
            continue
        sc = abs(t0 - 33.1) + 3.0 * max(0.0, SLOT_Z[vi] - 0.4) + 0.1 * abs(SLOT_X[vi] - HERO_XZ(33.0)[0])
        if best is None or sc < best[0]:
            best = (sc, t0, vi)
    return best[1], best[2]


CLOSE_T0, CLOSE_VI = _pick_close()


def cam7(t):
    hx, hz = HERO_XZ(t)
    u = ramp(t, 24.6, 30.6)
    pos = v(hx + 0.9 - 0.5 * u, 1.75 + 0.3 * u, -3.9 - 0.6 * u)
    tgt = v(hx + 0.3, 1.05, 0.4)
    return S.look(pos, tgt, fov=50.0)


def cam8(t):
    vx, vz = SLOT_X[CLOSE_VI] - 0.08, SLOT_Z[CLOSE_VI]
    k_in = ramp(t, 30.6, CLOSE_T0 - 0.2)
    k_out = ramp(t, CLOSE_T0 + 1.2, 36.4)
    far = (v(vx + 1.2, 2.2, vz - 4.2), v(vx, 1.3, vz + 0.6), 50.0)
    near = (v(vx + 0.35, 1.80, vz - 2.45), v(vx, 1.55, vz), 46.0)
    end = (v(vx - 0.8, 3.4, vz - 5.6), v(vx - 0.5, 1.0, vz + 1.5), 50.0)
    if t < CLOSE_T0 + 1.2:
        a, b, k = far, near, k_in
    else:
        a, b, k = near, end, k_out
    return S.look(lerpv(a[0], b[0], k), lerpv(a[1], b[1], k), fov=a[2] + (b[2] - a[2]) * k)


def cam9(t):
    x0 = HERO_XZ(36.4)[0] + 2.0
    u = t - 36.4
    pos = v(x0 + 0.75 * u, 1.65, -3.6)
    tgt = v(x0 + 0.75 * u - 0.4, 1.10, 0.8)
    return S.look(pos, tgt, fov=50.0)


def cam10(t):
    x0 = cam9(42.0).pos[0]
    u = ramp(t, 42.0, 47.4)
    u2 = ease(u) ** 1.3
    pos = v(x0 - 2.0 * u2, 2.0 + 13.0 * u2, -4.2 - 12.0 * u2)
    tgt = v(x0 - 1.0 - 3.0 * u2, 0.8 - 0.8 * u2, 1.0 + 9.0 * u2)
    return S.look(pos, tgt, fov=50.0 + 2 * u2)


def chain_shot(t, cam, fog_near=8.0, fog_far=55.0, hide_xz=None, near_cut=1.0):
    surf, ctx = new_surface()
    sky(ctx, cam, t)
    skyline(ctx, cam)
    floor(ctx, cam, tile=1.0, reach=50)
    platform(ctx, cam, fog=0.2)
    draw_chain(ctx, cam, t, fog_near=fog_near, fog_far=fog_far, hide_xz=hide_xz, near_cut=near_cut)
    embers(ctx, t, 0.6, drift=(cam.pos[0] * 30, 0))
    vignette(ctx, 0.5)
    return surf


def shot7(t):
    return chain_shot(t, cam7(t))


def shot8(t):
    vx, vz = SLOT_X[CLOSE_VI], SLOT_Z[CLOSE_VI]
    cam = cam8(t)
    hz = lambda x, z: abs(x - (vx - 0.2)) < 1.1 and z < vz - 0.35
    return chain_shot(t, cam, hide_xz=hz, near_cut=1.5)


def shot9(t):
    return chain_shot(t, cam9(t))


def shot10(t):
    return chain_shot(t, cam10(t), fog_near=10.0, fog_far=60.0)


# ================================================================ PLANO 11 (47,4 – 54,8 s): de cima, a onda branca
S11_T = (47.40, 54.80)


def cam11(t):
    u = ease(ramp(t, 47.4, 54.8))
    a_p, a_g = v(XF + 3.0, 16.0, -8.0), v(XF + 10.0, 0.0, 19.0)
    b_p, b_g = v(XF + 13.0, 50.0, 12.0), v(XF + 14.0, 0.0, 24.0)
    return S.look(lerpv(a_p, b_p, u), lerpv(a_g, b_g, u), fov=52.0)


def shot11(t):
    cam = cam11(t)
    surf, ctx = new_surface()
    sky(ctx, cam, t)
    skyline(ctx, cam)
    floor(ctx, cam, tile=1.0, reach=70, line_a=0.04)
    draw_chain(ctx, cam, t, full_px=260, bands_reach=0.0, fog_near=25.0, fog_far=110.0)
    embers(ctx, t, 0.5)
    vignette(ctx, 0.5)
    return surf


# ================================================================ PLANO 12 (54,8 – 60 s): fecho
S12_T = (54.80, 60.00)
T_TXT2 = 57.25
T_THROW_END = 56.05


def text_line(ctx, txt, y, size, col=(1, 1, 1), alpha=1.0, font="Inter Display Black", spacing=0.0, maxw=800):
    ctx.select_font_face(font)
    ctx.set_font_size(size)
    ext = ctx.text_extents(txt)
    wdt = ext.x_advance + spacing * (len(txt) - 1)
    if wdt > maxw:
        size *= maxw / wdt
        ctx.set_font_size(size)
        ext = ctx.text_extents(txt)
        wdt = ext.x_advance + spacing * (len(txt) - 1)
    x = W / 2 - wdt / 2
    # sombra suave + contorno escuro fino para ler sobre a cena
    ctx.save()
    for dx, dy, a in ((0, 6, 0.35), (0, 3, 0.35)):
        ctx.move_to(x + dx, y + dy)
        ctx.text_path(txt)
        ctx.set_source_rgba(0, 0, 0, a * alpha)
        ctx.fill()
    ctx.move_to(x, y)
    ctx.text_path(txt)
    ctx.set_source_rgba(0.02, 0.02, 0.03, 0.9 * alpha)
    ctx.set_line_width(size * 0.06)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*col, alpha)
    ctx.fill()
    ctx.restore()


def title(ctx, t):
    """DON'T FOLLOW / THE CROWD.  ->  THINK FOR / YOURSELF.  (centrado em x = 540, y ~ 330–470)"""
    a1 = ramp(t, 55.05, 55.35) * (1 - ramp(t, T_TXT2 - 0.25, T_TXT2))
    a2 = ramp(t, T_TXT2, T_TXT2 + 0.3)
    pop = lambda tt, t0: 1.0 + 0.10 * math.exp(-(tt - t0) / 0.09) * (tt >= t0)
    if a1 > 0.01:
        s_ = pop(t, 55.05)
        text_line(ctx, "DON'T FOLLOW", 370, 74 * s_, alpha=a1)
        text_line(ctx, "THE CROWD.", 480, 128 * s_, alpha=a1)
    if a2 > 0.01:
        s_ = pop(t, T_TXT2)
        text_line(ctx, "THINK FOR", 370, 74 * s_, alpha=a2)
        text_line(ctx, "YOURSELF.", 480, 128 * s_, alpha=a2, col=(1, 1, 1))


def _end_hero():
    """O herói no meio dos libertados: apanha uma venda, atira-a para a frente (para a câmara)."""
    x, z = HERO_XZ(47.4)
    base = A.norm_pose(A.stand(x, z - 0.9, PI, hip=0.925, head=0.0))
    sh_r = A.shoulder(base, "R")
    f, r = r3d.basis(PI)
    up = v(0, 1, 0)
    hang = dict(handL=A.hang(base, "L"), handR=A.hang(base, "R"))
    wind = A.with_(base, lean=-0.10, roll=0.10, head=-0.05, handL=hang["handL"] + f * 0.15,
                   handR=sh_r + r * 0.25 + up * 0.18 - f * 0.30)
    thr = A.with_(base, lean=0.22, roll=-0.08, head=0.0, handL=hang["handL"] - f * 0.10,
                  handR=sh_r + f * 0.55 + up * 0.12 + r * 0.05)
    keys = [(54.80, A.with_(base, **hang)), (55.30, A.with_(base, handL=hang["handL"], handR=sh_r + f * 0.2 + v(0, -0.25, 0))),
            (55.75, wind), (T_THROW_END, thr), (56.50, A.with_(base, lean=0.10, handL=hang["handL"],
                                                                handR=sh_r + f * 0.45 + v(0, -0.15, 0)))]
    return A.PoseTrack(keys), x, z - 0.9


END_HERO, EX, EZ = _end_hero()


def cam12(t):
    u = ease(ramp(t, 54.8, 56.3))
    pos = lerpv(v(EX - 0.9, 1.20, EZ - 3.1), v(EX - 0.55, 1.30, EZ - 2.5), u)
    tgt = v(EX - 0.05, 1.45, EZ + 0.5)
    return S.look(pos, tgt, fov=50.0)


def end_band_pos(t, cam):
    """Venda atirada pela mão direita direto à câmara."""
    J = D.solve(END_HERO(T_THROW_END))
    p0 = J["handR"]
    tgt = cam12(T_THROW_END).pos + v(0.05, 0.05, 0)
    u = clamp((t - T_THROW_END) / 0.42)
    return p0 + (tgt - p0) * (u ** 1.3), u


def shot12(t):
    if t >= T_TXT2 - 0.55:
        return end_card(t)
    cam = cam12(t)
    surf, ctx = new_surface()
    sky(ctx, cam, t)
    skyline(ctx, cam)
    floor(ctx, cam, tile=1.0, reach=50)
    ph = END_HERO(t)
    dep = cam.depth(np.asarray(ph["pel"]) + v(0, 0.45, 0))
    ex = []

    def dh(c):
        J = solve(ph, "hero_end")
        person(c, cam, J, 1.0, t=t)
        if t < T_THROW_END:
            h = J["handR"]
            BF.draw_ring(c, cam, h + v(0, -0.08, 0), v(0.3, 1.0, 0.2), r3d.HEAD_R * 0.95)
    ex.append((dep, dh))
    if t >= T_THROW_END:
        p, u = end_band_pos(t, cam)
        fb = BF.FreeBand(T_THROW_END, p, v(0, 0, 0), seed=99, g=0.0)
        fb._pos = lambda uu, p=p: p
        ex.append((cam.depth(p), lambda c: BF.draw_free(c, cam, fb, t, scale=1.6)))
    # todos livres: a manada branca à volta
    sk = lambda i: abs(SLOT_X[i] - EX) < 1.3 and EZ - 3.5 < SLOT_Z[i] < EZ + 0.5
    hxz = lambda x, z: abs(x - EX) < 1.3 and EZ - 3.5 < z < EZ + 0.5
    draw_chain(ctx, cam, max(t, 54.8), extra=ex, fog_near=6.0, fog_far=45.0, hide_fn=sk, no_hero=True, hide_xz=hxz)
    embers(ctx, t, 0.6)
    vignette(ctx, 0.55)
    # a venda a chegar à câmara tapa o ecrã de vermelho -> corte para o cartão final
    k = ramp(t, T_THROW_END + 0.28, T_TXT2 - 0.55)
    if k > 0:
        ctx.set_source_rgba(0.55, 0.04, 0.07, k)
        ctx.paint()
    title(ctx, t)
    return surf


EYE_PTS = None


def _eye_targets(n=420):
    """Pontos do símbolo final: olho aberto (contorno em amêndoa + íris), centro do ecrã."""
    rng = np.random.default_rng(3)
    pts = []
    cx, cy, w, h = W / 2, 1010, 300, 150
    for i in range(int(n * 0.62)):
        a = rng.uniform(0, 2 * PI)
        x = cx + w * math.cos(a)
        y = cy - h * math.sin(a) * abs(math.sin(a)) ** 0.15
        pts.append((x + rng.normal(0, 3), y + rng.normal(0, 3)))
    for i in range(n - len(pts)):
        a = rng.uniform(0, 2 * PI)
        rr = 92 * math.sqrt(rng.uniform(0.55, 1.0))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return np.array(pts)


EYE_T = _eye_targets()
EYE_SRC = np.random.default_rng(8).normal(0, 1, (len(EYE_T), 2))


def end_card(t):
    """Fundo escuro com a cidade; a venda vermelha atravessa o ecrã, desfaz-se em fios e partículas
    que se juntam num olho aberto (pensar por ti = ver)."""
    surf, ctx = new_surface()
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.07, 0.07, 0.09)
    g.add_color_stop_rgb(0.65, 0.12, 0.12, 0.15)
    g.add_color_stop_rgb(1, 0.09, 0.09, 0.11)
    ctx.set_source(g)
    ctx.paint()
    cam = S.look(v(0, 1.6, -30), v(0, 8, 60), fov=50)
    skyline(ctx, cam, a=0.7)
    embers(ctx, t, 0.7)
    k_in = ramp(t, T_TXT2 - 0.55, T_TXT2 - 0.25)
    # venda (2D) a atravessar e a desfazer-se
    u = clamp((t - (T_TXT2 - 0.45)) / 0.9)
    bx = W * (-0.15 + 0.65 * ease(u))
    by = 1010 - 120 * math.sin(PI * u)
    dis = ramp(t, T_TXT2 + 0.15, T_TXT2 + 0.55)
    if dis < 1:
        ctx.save()
        ctx.translate(bx, by)
        ctx.rotate(-0.25 + 0.5 * u)
        ctx.scale(1, 0.45 + 0.2 * math.sin(t * 8))
        ctx.arc(0, 0, 150, 0, 2 * PI)
        ctx.set_line_width(64)
        ctx.set_source_rgba(0.03, 0.03, 0.04, 1 - dis)
        ctx.stroke_preserve()
        ctx.set_line_width(52)
        ctx.set_source_rgba(*BF.RED, 1 - dis)
        ctx.stroke()
        ctx.restore()
    # partículas: saem da venda e juntam-se no olho
    pk = ramp(t, T_TXT2 + 0.15, T_TXT2 + 1.6)
    if t > T_TXT2 + 0.1:
        ctx.save()
        for i, (tx, ty) in enumerate(EYE_T):
            a = 2 * PI * i / len(EYE_T)
            sx = bx + 150 * math.cos(a) + EYE_SRC[i, 0] * 40
            sy = by + 70 * math.sin(a) + EYE_SRC[i, 1] * 40
            d = ease(clamp(pk * 1.25 - (i % 7) * 0.035))
            x = sx + (tx - sx) * d + 40 * math.sin(i + t * 3) * (1 - d)
            y = sy + (ty - sy) * d + 40 * math.cos(i * 1.3 + t * 3) * (1 - d)
            r = 6.5 - 2.0 * d
            ctx.arc(x, y, r, 0, 2 * PI)
            ctx.set_source_rgba(*mix(BF.RED, (1, 1, 1), 0.15 + 0.6 * d), 0.95)
            ctx.fill()
        ctx.restore()
    # olho desenhado por cima quando as partículas assentam (traço limpo)
    ek = ramp(t, T_TXT2 + 1.35, T_TXT2 + 1.75)
    if ek > 0:
        cx, cy, w_, h_ = W / 2, 1010, 300, 150
        ctx.save()
        ctx.move_to(cx - w_, cy)
        ctx.curve_to(cx - w_ * 0.45, cy - h_ * 1.35, cx + w_ * 0.45, cy - h_ * 1.35, cx + w_, cy)
        ctx.curve_to(cx + w_ * 0.45, cy + h_ * 1.35, cx - w_ * 0.45, cy + h_ * 1.35, cx - w_, cy)
        ctx.close_path()
        ctx.set_line_width(24)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_source_rgba(1, 1, 1, ek)
        ctx.stroke()
        ctx.arc(cx, cy, 92, 0, 2 * PI)
        ctx.set_source_rgba(*BF.RED, ek)
        ctx.fill()
        ctx.arc(cx, cy, 40, 0, 2 * PI)
        ctx.set_source_rgba(0.05, 0.05, 0.06, ek)
        ctx.fill()
        ctx.arc(cx - 28, cy - 30, 16, 0, 2 * PI)
        ctx.set_source_rgba(1, 1, 1, 0.9 * ek)
        ctx.fill()
        ctx.restore()
    if k_in < 1:
        ctx.set_source_rgba(0.55, 0.04, 0.07, 1 - k_in)
        ctx.paint()
    title(ctx, t)
    return surf


# ================================================================ montagem
SHOTS = [(S1_T, shot1), (S2_T, shot2), (S3_T, shot3), (S4_T, shot4), (S5_T, shot5), (S6_T, shot6),
         (S7_T, shot7), (S8_T, shot8), (S9_T, shot9), (S10_T, shot10), (S11_T, shot11), (S12_T, shot12)]
CUTS = [a for (a, b), _ in SHOTS] + [T_TXT2 - 0.55]


def shot_at(t):
    for (a, b), fn in SHOTS:
        if a <= t < b:
            return (a, b), fn
    return SHOTS[-1]


def punch(t):
    """Zoom-murro ao ritmo: leve antes do drop, forte no drop, médio depois; nada no quase-silêncio (15,6–21,5)."""
    if 15.6 <= t < DROP - 0.02 or t >= T_TXT2 - 0.55:
        return 1.0
    k = math.floor((t - B0) / PER + 1e-6)
    tb = B(k)
    if abs(tb - DROP) < 0.02:
        amp = 0.035
    elif t > DROP:
        amp = 0.010
    else:
        amp = 0.004
    return 1.0 + amp * math.exp(-(t - tb) / 0.12)


def render_frame(t):
    CUR_T[0] = t
    _, fn = shot_at(t)
    surf = fn(t)
    if DROP <= t < DROP + 0.15:
        ctx = cairo.Context(surf)
        ctx.set_source_rgba(1, 1, 1, 0.42 * math.exp(-(t - DROP) / 0.05))
        ctx.paint()
    z = punch(t)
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
    rng = np.random.default_rng(26)
    n = int((DUR + 0.3) * SR)
    tt = np.arange(n) / SR

    def noise(d):
        return rng.standard_normal(int(round(d * SR))).astype(np.float32)

    def env(m, a, d):
        x = np.arange(m) / SR
        return (np.minimum(1, x / max(a, 1e-4)) * np.exp(-x / d)).astype(np.float32)

    def swish(d=0.45):
        m = int(d * SR)
        return sfx._band(noise(d), 500, 4500, 2) * np.sin(np.linspace(0, PI, m)).astype(np.float32) ** 2
    # 1) fábrica: zumbido grave contínuo (só no plano 1) + servo da garra + estalido ao apertar a venda
    hum = sfx._band(rng.standard_normal(n).astype(np.float32), 45, 160, 2)
    mix.add(hum * np.interp(tt, [0, 0.2, 6.2, 6.4], [0, 1, 1, 0]).astype(np.float32), 0.0, gain_db=-24)
    m = int(2.15 * SR)
    servo = np.sin(2 * PI * np.cumsum(np.linspace(240, 170, m)) / SR).astype(np.float32) * 0.5
    servo = sfx._band(servo + 0.3 * rng.standard_normal(m).astype(np.float32), 150, 1800, 2)
    servo *= np.minimum(1, np.minimum(np.arange(m) / (0.1 * SR), (m - np.arange(m)) / (0.2 * SR))).astype(np.float32)
    mix.add(servo, T_P, gain_db=-28)
    click = sfx._band(noise(0.06), 1500, 7000, 2) * env(int(0.06 * SR), 0.0005, 0.012)
    mix.add(click, T_P + 2.15 + 0.45, gain_db=-18)
    # 2) marcha: UM som contínuo de passos (não um por passo) que pára com a manada
    steps = np.zeros(n, np.float32)
    k = 0
    while True:
        tb = T_MARCH + k * PER
        if tb > T_HALT + PER:
            break
        i = int(tb * SR)
        L = int(0.12 * SR)
        if i + L < n:
            steps[i:i + L] += rng.standard_normal(L).astype(np.float32) * np.exp(-np.arange(L) / (0.025 * SR))
        k += 1
    steps = sfx._band(steps, 80, 900, 2)
    mix.add(steps, 0.0, gain_db=-21)
    # 3) empurrão, queda, venda arrancada e atirada
    mix.add(sfx.thud(0.3, 120, seed=3), T_BREAK, gain_db=-24)
    mix.add(sfx.thud(0.5, 90, seed=4), 14.20, gain_db=-16)
    rip = sfx._band(noise(0.30), 1200, 7000, 2) * np.linspace(0.2, 1, int(0.30 * SR)).astype(np.float32)
    mix.add(rip, T_RIP0 + 0.05, gain_db=-24)
    mix.add(swish(0.45), T_THROW - 0.1, gain_db=-20, pan=0.4)
    # 4) DROP: impacto + a primeira venda a voar
    mix.add(sfx.boom(1.8, seed=2), DROP, gain_db=-12)
    mix.add(swish(0.5), DROP - 0.05, gain_db=-22)
    # 5) cadeia: só algumas vendas arrancadas com som (não todas: nada de repetir em série)
    for t0 in (CLOSE_T0,):
        mix.add(rip, t0 - 0.05, gain_db=-22)
        mix.add(swish(0.4), t0 + 0.2, gain_db=-24)
    # 6) plano de cima: sopro suave que cresce com a onda
    air = sfx._band(rng.standard_normal(n).astype(np.float32), 300, 2500, 2)
    mix.add(air * np.interp(tt, [47.4, 49.0, 54.3, 54.8], [0, 0.6, 1, 0]).astype(np.float32), 0.0, gain_db=-30)
    # 7) fecho: venda atirada à câmara, partículas e olho
    mix.add(swish(0.5), T_THROW_END - 0.1, gain_db=-17)
    shim = np.zeros(int(1.6 * SR), np.float32)
    ts_ = np.arange(len(shim)) / SR
    for f0 in (880, 1320, 1760):
        shim += np.sin(2 * PI * f0 * ts_).astype(np.float32) * 0.25
    shim *= np.minimum(1, ts_ / 0.4).astype(np.float32) * np.exp(-np.maximum(0, ts_ - 0.6) / 0.5).astype(np.float32)
    mix.add(shim, T_TXT2 + 0.2, gain_db=-30)
    m = int(2.2 * SR)
    ts_ = np.arange(m) / SR
    chord = sum(np.sin(2 * PI * f * ts_) for f in (220.0, 277.2, 329.6)).astype(np.float32) / 3
    chord *= (np.minimum(1, ts_ / 0.05) * np.exp(-ts_ / 1.2)).astype(np.float32)
    mix.add(chord, T_TXT2 + 1.4, gain_db=-24)
    sfx.write_wav(path, mix.render(peak_db=-3.0))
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



def encode_all(procs, a=0, b=None, tag=None):
    import subprocess
    from multiprocessing import Pool
    b = NF if b is None else b
    tag = tag or VER
    tmpd = os.path.join(OUT, "_026_tmp")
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





# ================================================================ storyboard (frames do vídeo ao lado da referência) e main
PLANS = [("1", 1.80, 1.8, "0–6,4 · fábrica: a garra desce com a venda"),
         ("1b", 3.70, 3.8, "venda posta no herói (grande plano)"),
         ("2", 6.90, 6.8, "6,4 · marcha em sincronia, 1 passo por batida"),
         ("2b", 9.90, 9.2, "plano muito geral: o herói minúsculo"),
         ("3", 13.65, 12.8, "12,6 · empurrão: perde o passo, às apalpadelas"),
         ("3b", 14.35, 13.8, "tropeça no degrau e cai"),
         ("4", 16.10, 14.8, "15,3 · arranca a venda (música quase parada)"),
         ("4b", 16.75, 15.2, "atira-a fora: passa a ver"),
         ("5", 19.40, 19.2, "17,6 · ajuda um cinzento a subir o degrau"),
         ("5b", 21.62, 24.8, "21,6 DROP · tira-lhe a venda: fica branco"),
         ("6", 23.10, 25.8, "o 1.º libertado olha para as mãos"),
         ("7", 25.45, 27.2, "24,6 · a cadeia começa"),
         ("8", 33.00, 33.8, "30,6 · grande plano: mais uma venda fora"),
         ("9", 39.00, 38.8, "36,4 · fila de brancos a libertar"),
         ("10", 46.60, 47.8, "42 · a grua sobe: muitos brancos"),
         ("11", 51.20, 51.2, "47,4 · de cima: a onda branca"),
         ("12", 55.90, 55.8, "54,8 · DON'T FOLLOW THE CROWD."),
         ("12b", 59.30, 59.0, "57,25 · THINK FOR YOURSELF. (olho, nosso)")]


def ref_frame(t):
    import subprocess
    from PIL import Image
    import io
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i",
                          os.path.join(ROOT, "ref", "blindfold", "referencia.mp4"), "-frames:v", "1", "-f", "image2pipe",
                          "-vcodec", "png", "-"], capture_output=True).stdout
    return Image.open(io.BytesIO(raw)).convert("RGB")


def storyboard(path):
    from PIL import Image, ImageDraw, ImageFont
    tw, th = 300, 533
    cols = 3
    rows = math.ceil(len(PLANS) / cols)
    pad, head = 14, 40
    Wd = cols * (2 * tw + pad * 2) + pad
    Hd = rows * (th + head + pad) + pad
    sheet_ = Image.new("RGB", (Wd, Hd), (20, 20, 24))
    d = ImageDraw.Draw(sheet_)
    try:
        fb = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf", 18)
        fr = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf", 13)
    except Exception:
        fb = fr = None
    sb = os.path.join(OUT, "026_sb")
    os.makedirs(sb, exist_ok=True)
    for k, (num, t, tr, label) in enumerate(PLANS):
        s_ = render_frame(t)
        s_.write_to_png(os.path.join(sb, f"{num}.png"))
        a = np.ndarray((H, W, 4), np.uint8, s_.get_data())[..., [2, 1, 0]].copy()
        im = Image.fromarray(a).resize((tw, th), Image.LANCZOS)
        rf = ref_frame(tr)
        rf = rf.resize((int(rf.width * th / rf.height), th), Image.LANCZOS)
        x = pad + (k % cols) * (2 * tw + pad * 2)
        y = pad + (k // cols) * (th + head + pad)
        sheet_.paste(im, (x, y + head))
        sheet_.paste(rf.crop((0, 0, min(tw, rf.width), th)), (x + tw + 6, y + head))
        d.text((x, y + 2), f"{num}  {t:.2f}s (nós) | ref {tr:.1f}s", fill=(255, 210, 80), font=fb)
        d.text((x, y + 22), label, fill=(225, 225, 225), font=fr)
    sheet_.save(path)
    print("storyboard:", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sb", action="store_true")
    ap.add_argument("--frames", default="")
    ap.add_argument("--strip", default="")
    ap.add_argument("--check", default=None, nargs="?", const="all")
    ap.add_argument("--test", default="")
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if a.sb:
        storyboard(os.path.join(OUT, "026_storyboard.png"))
        return
    if a.frames:
        d = os.path.join(OUT, "026_keys")
        os.makedirs(d, exist_ok=True)
        for t in [float(x) for x in a.frames.split(",")]:
            render_frame(t).write_to_png(os.path.join(d, f"t{t:05.2f}.png"))
        return
    if a.strip:
        v_ = [float(x) for x in a.strip.split(",")]
        step = int(v_[2]) if len(v_) > 2 else 1
        os.makedirs(os.path.join(OUT, "026_keys"), exist_ok=True)
        strip(v_[0], v_[1], os.path.join(OUT, "026_keys", f"strip_{v_[0]:.2f}_{v_[1]:.2f}.png"), step=step)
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
        encode_all(a.procs, int(round(t0 * FPS)), int(round(t1 * FPS)), tag="026_blindfold_teste")
        return
    encode_all(a.procs)


if __name__ == "__main__":
    main()
