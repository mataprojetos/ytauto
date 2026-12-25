"""#028 pipeline: cópia plano a plano da referência (ref/loop028/ref.mp4) com melhorias de design.

Um só plano fixo, loop perfeito de 15,07 s (452 frames): três andares (CEO / MANAGEMENT / EMPLOYEE) ligados por um
cano. O empregado dá à manivela da bomba, as moedas sobem pelo cano de vidro e caem na boca do CEO (muitas) e da
gerência (poucas). O empregado cansa-se e adormece, as moedas param, o CEO estranha, tira UMA moeda do monte e
deixa-a cair; a gerência apanha-a e deixa-a cair; bate na cabeça do empregado, que a come, salta de alegria e
volta à manivela. Último frame = frame 0.

Coordenadas: tudo em px da gravação de referência ("rec", 1170 de largura) e convertido para 1080x1920 por uma
única transformação (S, centro). Assim os tempos e as posições copiam-se diretamente da referência.

Uso:  --sb (folha nós | referência)   --frames t1,t2,...   --strip a,b[,passo]   --check   --test a,b   (sem args = tudo)
"""
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cairo
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib import core, fx  # noqa: E402
from lib.core import W, H, FPS, clamp, lerp, smooth, ramp, pchip  # noqa: E402

core.ensure_font()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "out")
REF = os.path.join(ROOT, "ref", "loop028", "ref.mp4")

NFR = 452
T = NFR / FPS                     # 15,0667 s (período medido na referência)

# rec -> ecrã
S = 0.92
RC = (545.0, 965.0)
SC = (540.0, 905.0)


def to_screen(x, y):
    return SC[0] + (x - RC[0]) * S, SC[1] + (y - RC[1]) * S


# ------------------------------------------------------------------ paleta
OUTLINE = (0.035, 0.035, 0.045)
WHITE = (0.975, 0.97, 0.955)
SHADE = (0.80, 0.80, 0.83)
FAR = (0.70, 0.70, 0.74)
RED = (0.86, 0.10, 0.12)
TIE_DARK = (0.10, 0.10, 0.13)
GOLD = (1.0, 0.78, 0.20)
GOLD_D = (0.78, 0.47, 0.05)
GOLD_L = (1.0, 0.95, 0.62)

FLOORS = {"ceo": 730.0, "mgmt": 1197.0, "emp": 1650.0}


def wrap(t):
    return t % T


# ------------------------------------------------------------------ curvas com loop
class Track:
    """Canais numéricos por chaves (t, valor) com pchip e repetição periódica (para o loop)."""

    def __init__(self, keys):
        ks = sorted(keys)
        ext = [(t - T, v) for t, v in ks] + ks + [(t + T, v) for t, v in ks]
        self.f = pchip(ext)

    def __call__(self, t):
        return self.f(wrap(t))


def poses(keys):
    """keys = [(t, dict)] -> dict de Track por canal (todas as chaves têm os mesmos canais)."""
    names = keys[0][1].keys()
    return {n: Track([(t, d[n]) for t, d in keys]) for n in names}


def sample(tr, t):
    return {n: f(t) for n, f in tr.items()}


# ------------------------------------------------------------------ bomba (fase da manivela)
_OMEGA = Track([(0.0, 1.72), (2.4, 1.68), (3.3, 1.42), (4.2, 1.12), (4.75, 0.75), (5.18, 0.0),
                (13.40, 0.0), (13.62, 1.3), (14.05, 1.85), (14.6, 1.75), (T - 0.001, 1.72)])
_TT = np.linspace(0.0, T, 20001)
_W = np.array([max(0.0, _OMEGA(t)) for t in _TT])
_CUM = np.concatenate([[0.0], np.cumsum((_W[1:] + _W[:-1]) * 0.5 * np.diff(_TT))])
COINS_PER_REV = 7
_N = int(round(_CUM[-1] * COINS_PER_REV / 3.0)) * 3      # nº de moedas por loop (múltiplo de 3)
_CUM *= (_N / COINS_PER_REV) / _CUM[-1]
REVS = _CUM[-1]                                          # inteiro? não precisa: a manivela usa a fase


def crank_revs(t):
    k = math.floor(t / T)
    return float(np.interp(t - k * T, _TT, _CUM)) + k * REVS


def crank_angle(t):
    return 2 * math.pi * crank_revs(t) % (2 * math.pi)


# REVS*7 = _N inteiro -> a fase no fim do loop = fase no início + _N/7 voltas; para o ângulo voltar igual,
# acertamos o número de voltas para inteiro e a moeda para múltiplo de 3: 7*REVS múltiplo de 3 e de 7 -> 21.
_N = int(round(_CUM[-1] * COINS_PER_REV / 21.0)) * 21
_CUM *= (_N / COINS_PER_REV) / _CUM[-1]
REVS = _CUM[-1]

# emissões (moedas) num loop: quando a fase passa k/7 de volta
_EMIT = np.interp(np.arange(_N) / COINS_PER_REV, _CUM, _TT)


# ------------------------------------------------------------------ cano
PIPE_W = 50.0
V = (905.0, 797.0)                 # válvula da gerência
PUMP_C = (570.0, 1520.0)           # roda da bomba
PUMP_R = 88.0
CRANK_R = 60.0


def polyline_len(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def along(pts, s):
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= L:
            k = s / L if L else 0
            return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
        s -= L
    return pts[-1]


PATH_CEO = [(640, 1515), (905, 1515), (905, 262), (665, 262), (665, 330)]
PATH_MGMT = [(640, 1515), (905, 1515), (905, 797), (590, 797), (590, 868)]
L_CEO = polyline_len(PATH_CEO)
L_MGMT = polyline_len(PATH_MGMT)
SPEED = 1300.0
GLASS = (300.0, 1468.0)            # troço de vidro (vertical)
TAP_CEO = (665.0, 330.0)
TAP_MGMT = (590.0, 868.0)


def emissions(t, back):
    """Moedas emitidas em [t-back, t] (com o loop anterior): devolve [(tempo, índice)]."""
    out = []
    for k_loop in (-1, 0, 1):
        ts = _EMIT + k_loop * T
        sel = np.where((ts <= t) & (ts >= t - back))[0]
        out += [(float(ts[i]), int(i)) for i in sel]
    return out


def is_mgmt(i):
    return i % 3 == 2


# ------------------------------------------------------------------ bonecos (vista lateral 2D)
def ik(a, b, l1, l2, side, stretch=False):
    """IK de 2 ossos. side = ±1: a articulação do meio fica sempre do mesmo lado do vetor raiz->alvo
    (nunca troca de lado entre frames)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    if d < 1e-6:
        dx, dy, d = 0.0, 1.0, 1.0
    ux, uy = dx / d, dy / d
    pref = (uy * side, -ux * side)
    if stretch and d > (l1 + l2) * 0.97:
        # braço de borracha (cartoon): estica os dois ossos sem saltos (mantém uma dobra mínima)
        k = d / ((l1 + l2) * 0.97)
        l1, l2 = l1 * k, l2 * k
    d = max(abs(l1 - l2) + 0.5, min(l1 + l2 - 0.5, d))
    tip = (a[0] + ux * d, a[1] + uy * d)
    ca = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    ang = math.acos(ca)
    base = math.atan2(uy, ux)
    best, bs = None, -1e9
    for sg in (1, -1):
        e = (a[0] + l1 * math.cos(base + sg * ang), a[1] + l1 * math.sin(base + sg * ang))
        sc = (e[0] - (a[0] + tip[0]) / 2) * pref[0] + (e[1] - (a[1] + tip[1]) / 2) * pref[1]
        if sc > bs:
            best, bs = e, sc
    return best, tip


class Body:
    def __init__(self, head_r, thigh, shin, ua, fa, w, face, kind, gap=1.0, stretch=False):
        self.head_r, self.thigh, self.shin, self.ua, self.fa = head_r, thigh, shin, ua, fa
        self.w, self.face, self.kind, self.gap, self.stretch = w, face, kind, gap, stretch

    def solve(self, p):
        """p: anca (hx,hy), base do pescoço (kx,ky), centro da cabeça (cx,cy: só a direção conta, a distância é
        fixa), boca m (0..1) e md (direção, rad no ecrã), mãos (nx,ny / fx,fy), pés (pnx,pny / pfx,pfy)."""
        f = self.face
        hip = (p["hx"], p["hy"])
        neck = (p["kx"], p["ky"])
        L = max(1.0, math.hypot(neck[0] - hip[0], neck[1] - hip[1]))
        u = ((neck[0] - hip[0]) / L, (neck[1] - hip[1]) / L)
        a = math.atan2(u[0], -u[1])
        front = (f * math.cos(a), f * math.sin(a))
        hd = (p["cx"] - neck[0], p["cy"] - neck[1])
        hl = max(1e-6, math.hypot(*hd))
        gap = self.head_r * self.gap
        head = (neck[0] + hd[0] / hl * gap, neck[1] + hd[1] / hl * gap)
        sh = (neck[0] - u[0] * self.w * 0.9, neck[1] - u[1] * self.w * 0.9)
        apref, kpref = -f, f
        en, hn = ik(sh, (p["nx"], p["ny"]), self.ua, self.fa, apref, self.stretch)
        ef, hf = ik(sh, (p["fx"], p["fy"]), self.ua, self.fa, apref, self.stretch)
        kn, an = ik(hip, (p["pnx"], p["pny"]), self.thigh, self.shin, kpref)
        kf, af = ik(hip, (p["pfx"], p["pfy"]), self.thigh, self.shin, kpref)
        return dict(hip=hip, neck=neck, head=head, sh=sh, en=en, hn=hn, ef=ef, hf=hf, kn=kn, an=an, kf=kf,
                    af=af, u=u, front=front, a=a, L=L, face=f, m=p.get("m", 0.0), md=p.get("md", 0.0),
                    **{k: p[k] for k in ("bx", "by", "brx", "bry", "bang") if k in p})

    def mouth(self, J):
        r = self.head_r * 0.62
        return J["head"][0] + math.cos(J["md"]) * r, J["head"][1] + math.sin(J["md"]) * r


def _limb(ctx, pts, w):
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.set_line_width(w)
    ctx.stroke()


def draw_limbs(ctx, segs, w, col, lw=6.0):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(*OUTLINE)
    for s in segs:
        _limb(ctx, s, w + lw)
    ctx.set_source_rgb(*col)
    for s in segs:
        _limb(ctx, s, w)


def head_path(ctx, c, r, m, md):
    if m < 0.03:
        ctx.arc(c[0], c[1], r, 0, 2 * math.pi)
        return
    half = 0.62 * m
    ctx.move_to(c[0] + math.cos(md) * r * 0.08, c[1] + math.sin(md) * r * 0.08)
    ctx.arc(c[0], c[1], r, md + half, md - half + 2 * math.pi)
    ctx.close_path()


def shade_fill(ctx, c, r, col):
    g = cairo.RadialGradient(c[0] - r * 0.35, c[1] - r * 0.4, r * 0.1, c[0], c[1], r * 1.25)
    g.add_color_stop_rgb(0, *col)
    g.add_color_stop_rgb(0.75, *col)
    g.add_color_stop_rgb(1, *[v * 0.86 for v in col])
    ctx.set_source(g)


def egg(ctx, J, grow=0.0):
    """Tronco do CEO: feijão grande (centro, raios e ângulo vêm da pose)."""
    bc = (J["bx"], J["by"])
    ctx.save()
    ctx.translate(*bc)
    ctx.rotate(J["bang"])
    ctx.scale(J["brx"] + grow, J["bry"] + grow)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    return bc


def draw_body(ctx, B, J, extra=None):
    """Ordem: braço de lá, perna de lá, tronco, perna de cá, cabeça, braço de cá."""
    w = B.w
    lw = 6.0
    draw_limbs(ctx, [[J["sh"], J["ef"], J["hf"]]], w, FAR, lw)
    draw_limbs(ctx, [[J["hip"], J["kf"], J["af"]]], w, FAR, lw)
    hip, neck, front = J["hip"], J["neck"], J["front"]
    if B.kind == "ceo":
        draw_limbs(ctx, [[J["hip"], J["kn"], J["an"]]], w, WHITE, lw)
        ctx.new_path()
        egg(ctx, J, lw / 2 + 0.5)
        ctx.set_source_rgb(*OUTLINE)
        ctx.fill()
        ctx.new_path()
        bc = egg(ctx, J)
        g = cairo.LinearGradient(bc[0] + front[0] * 80, bc[1] + front[1] * 80 - 50,
                                 bc[0] - front[0] * 80, bc[1] - front[1] * 80 + 50)
        g.add_color_stop_rgb(0, *WHITE)
        g.add_color_stop_rgb(0.6, *WHITE)
        g.add_color_stop_rgb(1, *SHADE)
        ctx.set_source(g)
        ctx.fill()
        dx_, dy_ = J["bx"] - J["neck"][0], J["by"] - J["neck"][1]
        dl = math.hypot(dx_, dy_)
        down = (dx_ / dl * 0.8 - 0.35, dy_ / dl)
        dl = math.hypot(*down)
        draw_tie(ctx, J, RED, 14, 100, 10, down=(down[0] / dl, down[1] / dl))
    else:
        tw = w * (1.9 if B.kind == "mgmt" else 1.0)
        draw_limbs(ctx, [[hip, neck]], tw, WHITE, lw)
        if B.kind == "mgmt":
            draw_tie(ctx, J, TIE_DARK, 7, 62, 10)
        draw_limbs(ctx, [[J["hip"], J["kn"], J["an"]]], w, WHITE, lw)
    c, r = J["head"], B.head_r
    ctx.new_path()
    head_path(ctx, c, r + lw / 2, J["m"], J["md"])
    ctx.set_source_rgb(*OUTLINE)
    ctx.fill()
    ctx.new_path()
    head_path(ctx, c, r - lw / 2 + 2.5, J["m"], J["md"])
    shade_fill(ctx, c, r, WHITE)
    ctx.fill()
    if extra:
        extra(ctx)
    draw_limbs(ctx, [[J["sh"], J["en"], J["hn"]]], w, WHITE, lw)


def draw_tie(ctx, J, col, knot, length, bulge, down=None):
    neck, u, front = J["neck"], J["u"], J["front"]
    if down is not None:
        u = (-down[0], -down[1])
        front = (u[1] * J["face"] * -1, -u[0] * J["face"] * -1)
    dn = (-u[0], -u[1])
    base = (neck[0] + front[0] * 10 + dn[0] * 4, neck[1] + front[1] * 10 + dn[1] * 4)

    def P(a, fw):
        o = bulge * math.sin(math.pi * 0.5 * clamp(a / length))
        return (base[0] + dn[0] * a + front[0] * (fw + o), base[1] + dn[1] * a + front[1] * (fw + o))
    for pts in ([P(0, -knot * 0.5), P(0, knot * 0.5), P(knot, knot * 0.35), P(knot, -knot * 0.35)],
                [P(knot, -knot * 0.32), P(length * 0.8, -knot * 0.8), P(length, 0), P(length * 0.8, knot * 0.8),
                 P(knot, knot * 0.32)]):
        ctx.new_path()
        for q in pts:
            ctx.line_to(*q)
        ctx.close_path()
        ctx.set_source_rgb(*col)
        ctx.fill_preserve()
        ctx.set_source_rgb(*OUTLINE)
        ctx.set_line_width(2.0)
        ctx.stroke()


# ------------------------------------------------------------------ personagens e poses (coordenadas medidas na referência)
CEO = Body(head_r=62, thigh=60, shin=62, ua=82, fa=80, w=24, face=-1, kind="ceo", gap=0.95, stretch=True)
MGMT = Body(head_r=42, thigh=112, shin=78, ua=72, fa=70, w=20, face=-1, kind="mgmt", gap=1.08, stretch=True)
EMP = Body(head_r=44, thigh=96, shin=96, ua=90, fa=88, w=21, face=1, kind="emp", gap=1.12)

UP = -math.pi / 2


def P(base=None, **kw):
    d = dict(base or {})
    d.update(kw)
    return d


# CEO: sentado no monte, tronco em feijão inclinado para trás (anca ~ (548, 678))
_CF = dict(pnx=455, pny=716, pfx=492, pfy=716)
C_EAT = P(_CF, bx=573, by=600, brx=118, bry=75, bang=-0.55, hx=478, hy=650, kx=648, ky=488, cx=652, cy=423,
          m=0.85, md=UP + 0.25, nx=565, ny=600, fx=450, fy=550)
C_EAT2 = P(C_EAT, kx=652, ky=484, cx=660, cy=420, m=0.95, fx=452, fy=535)
C_HAND = P(C_EAT, nx=648, ny=452, fx=450, fy=542, m=0.9)
C_THROW = P(_CF, bx=600, by=560, brx=129, bry=77, bang=-0.45, hx=490, hy=640, kx=655, ky=450, cx=657, cy=382,
            m=0.9, md=UP + 0.1, nx=837, ny=430, fx=410, fy=422)
C_THROW2 = P(C_THROW, kx=660, ky=446, cx=664, cy=378, nx=850, ny=412, fx=420, fy=440)
C_MID = P(C_EAT, nx=720, ny=470, fx=470, fy=520)
C_EAT3 = P(C_EAT, cx=660, cy=420, kx=655, ky=482, nx=570, ny=590, fx=520, fy=575)
C_CLOSE = P(C_EAT, m=0.35, nx=570, ny=590, fx=540, fy=600)
C_TALL = P(_CF, bx=594, by=530, brx=104, bry=91, bang=-1.2, hx=520, hy=630, kx=640, ky=442, cx=652, cy=388,
           m=0.0, md=UP, nx=585, ny=548, fx=610, fy=555)
C_TALL_L = P(C_TALL, cx=640, cy=386)
C_TALL_R = P(C_TALL, cx=664, cy=390)
C_LEAN = P(_CF, bx=588, by=552, brx=106, bry=89, bang=-1.35, hx=515, hy=640, kx=562, ky=500, cx=541, cy=458,
           m=0.0, md=UP, nx=500, ny=612, fx=545, fy=620)
C_PICK = P(C_LEAN, nx=456, ny=610)
C_OFFER = P(_CF, bx=596, by=556, brx=106, bry=89, bang=-1.3, hx=518, hy=640, kx=582, ky=502, cx=565, cy=456,
            m=0.0, md=UP, nx=318, ny=520, fx=560, fy=610)
C_SIT = P(_CF, bx=618, by=556, brx=106, bry=92, bang=-1.25, hx=530, hy=640, kx=606, ky=455, cx=590, cy=400,
          m=0.0, md=UP, nx=585, ny=570, fx=610, fy=575)

CEO_KEYS = [
    (0.00, C_EAT), (0.50, C_EAT), (1.05, C_HAND), (1.50, C_HAND), (1.85, C_EAT2), (2.25, C_HAND),
    (2.55, C_THROW), (2.95, C_THROW2), (3.35, C_THROW), (3.58, C_MID), (3.80, C_EAT3), (4.50, C_EAT3), (5.10, C_EAT),
    (5.70, C_EAT2), (6.20, C_EAT), (6.55, C_CLOSE), (6.95, C_TALL), (7.20, C_TALL_L), (7.45, C_TALL_R),
    (7.60, C_TALL), (7.90, C_LEAN), (8.08, C_PICK), (8.20, C_PICK), (8.48, C_OFFER), (8.72, C_OFFER),
    (9.30, C_SIT), (14.45, C_SIT), (14.80, C_EAT3), (14.95, C_EAT),
]
CEO_TR = poses(CEO_KEYS)

# Gerência
_MF = dict(hx=576, hy=1140, pnx=456, pny=1190, pfx=482, pfy=1192)
M_EAT = P(_MF, kx=598, ky=1010, cx=587, cy=964, m=0.8, md=UP - 0.2, nx=718, ny=985, fx=540, fy=1080, lev=1.0)
M_UP = P(_MF, kx=576, ky=1004, cx=573, cy=956, m=0.0, md=UP, nx=520, ny=1110, fx=540, fy=1112, lev=0.0)
M_REACH = P(M_UP, kx=566, ky=1010, cx=536, cy=972, nx=365, ny=1002)
M_HOLD = P(M_UP, kx=564, ky=1010, cx=533, cy=972, nx=358, ny=1000)
M_TEMPT = P(M_HOLD, cx=522, cy=975, m=0.6, md=math.pi + 0.6, nx=385, ny=998)
M_DROP = P(M_UP, kx=536, ky=1016, cx=500, cy=975, nx=274, ny=1080)
M_KEYS = [
    (0.0, M_EAT), (6.00, M_EAT), (6.55, M_UP), (8.30, M_UP), (8.70, M_REACH), (9.02, M_HOLD), (9.35, M_HOLD),
    (9.55, M_TEMPT), (9.80, M_TEMPT), (10.05, M_HOLD), (10.38, M_DROP), (10.58, M_DROP), (11.05, M_UP),
    (13.80, M_UP), (14.25, M_EAT),
]
M_TR = poses(M_KEYS)

LEVER_L = 262.0
LEVER_A0 = math.atan2(188.0, -187.0)


def lever_angle(t):
    return LEVER_A0 + 0.10 * math.sin(2 * math.pi * crank_revs(t) * 0.5) * clamp(_OMEGA(t) / 1.2)


def knob(t):
    a = lever_angle(t)
    return V[0] + math.cos(a) * LEVER_L, V[1] + math.sin(a) * LEVER_L


# Empregado
E_FLOOR = FLOORS["emp"]
EF = E_FLOOR - 9


def crank_handle(t):
    a = crank_angle(t)
    return PUMP_C[0] + math.cos(a) * CRANK_R, PUMP_C[1] + math.sin(a) * CRANK_R


def emp_crank(t):
    hx, hy = crank_handle(t)
    dx = (hx - PUMP_C[0]) / CRANK_R
    dy = (hy - PUMP_C[1]) / CRANK_R
    a = 0.68 + 0.08 * dx
    u = (math.sin(a), -math.cos(a))
    sh = (PUMP_C[0] - 122 + 0.62 * (hx - PUMP_C[0]), PUMP_C[1] - 86 + 0.62 * (hy - PUMP_C[1]))
    neck = (sh[0] + u[0] * EMP.w * 0.9, sh[1] + u[1] * EMP.w * 0.9)
    hip = (neck[0] - u[0] * 128, neck[1] - u[1] * 128)
    hh = a - 0.32
    return dict(hx=hip[0], hy=hip[1], kx=neck[0], ky=neck[1], cx=neck[0] + math.sin(hh) * 50,
                cy=neck[1] - math.cos(hh) * 50, m=0.0, md=0.0, nx=hx, ny=hy, fx=hx - 5, fy=hy + 3,
                pnx=455, pny=EF, pfx=284, pfy=EF)


E_STAND = dict(hx=350, hy=1548, kx=356, ky=1450, cx=354, cy=1400, m=0.0, md=0.0, nx=392, ny=1430, fx=385,
               fy=1440, pnx=450, pny=EF, pfx=272, pfy=EF)
E_SIT = dict(hx=246, hy=1628, kx=312, ky=1510, cx=326, cy=1460, m=0.0, md=0.0, nx=420, ny=1560, fx=410,
             fy=1570, pnx=440, pny=EF, pfx=470, pfy=EF)
E_SLEEP = dict(hx=222, hy=1632, kx=286, ky=1556, cx=318, cy=1526, m=0.0, md=0.0, nx=430, ny=EF, fx=418,
               fy=EF, pnx=418, pny=EF, pfx=478, pfy=EF)
E_SLEEP2 = P(E_SLEEP, kx=288, ky=1560, cx=320, cy=1531)
E_JOLT = P(E_SLEEP, kx=282, ky=1540, cx=306, cy=1494)
E_UPR = dict(hx=244, hy=1632, kx=300, ky=1532, cx=330, cy=1488, m=0.0, md=0.0, nx=398, ny=1560, fx=196,
             fy=EF, pnx=402, pny=EF, pfx=482, pfy=EF)
E_CATCH = P(E_UPR, kx=312, ky=1540, cx=352, cy=1506, nx=470, ny=1545)
E_TOSS = P(E_UPR, kx=300, ky=1532, cx=322, cy=1484, nx=405, ny=1452)
E_EAT = P(E_UPR, kx=296, ky=1532, cx=318, cy=1484, m=0.95, md=UP - 0.15, nx=385, ny=1530)
E_SIT2 = P(E_UPR, kx=304, ky=1534, cx=336, cy=1490, nx=405, ny=1555)
E_KNEEL = dict(hx=330, hy=1555, kx=380, ky=1452, cx=398, cy=1402, m=0.0, md=0.0, nx=290, ny=1350, fx=470,
               fy=1370, pnx=440, pny=EF, pfx=262, pfy=EF - 5)
E_JOY = dict(hx=372, hy=1515, kx=394, ky=1412, cx=400, cy=1370, m=0.0, md=0.0, nx=250, ny=1312, fx=490,
             fy=1340, pnx=442, pny=EF, pfx=262, pfy=EF - 2)
E_JUMP = dict(hx=360, hy=1455, kx=388, ky=1355, cx=400, cy=1310, m=0.0, md=0.0, nx=262, ny=1282, fx=528,
              fy=1252, pnx=430, pny=EF - 4, pfx=222, pfy=EF - 30)
E_RUN = dict(hx=372, hy=1505, kx=420, ky=1408, cx=432, cy=1360, m=0.0, md=0.0, nx=530, ny=1392, fx=470,
             fy=1440, pnx=438, pny=1545, pfx=236, pfy=EF)

# (t, pose ou None = manivela)
E_KEYS = [
    (5.18, None), (5.45, E_STAND), (5.62, E_SIT), (5.95, E_SLEEP), (8.5, E_SLEEP2), (11.12, E_SLEEP2),
    (11.24, E_JOLT), (11.55, E_UPR), (11.95, E_CATCH), (12.12, E_TOSS), (12.30, E_EAT), (12.50, E_SIT2),
    (12.72, E_KNEEL), (12.90, E_JOY), (13.08, E_JUMP), (13.25, E_RUN), (13.42, None),
]
_E_PK = [(tt, p) for tt, p in E_KEYS if p is not None]
_E_FN = {n: pchip([(tt, p[n]) for tt, p in _E_PK]) for n in _E_PK[0][1]}


def emp_pose(t):
    t = wrap(t)
    t0, t1 = E_KEYS[0][0], E_KEYS[-1][0]
    if t <= t0 or t >= t1:
        return emp_crank(t)
    first, last = _E_PK[0][0], _E_PK[-1][0]
    if t < first:
        k = smooth((t - t0) / (first - t0))
        a, b = emp_crank(t), _E_PK[0][1]
        return {n: lerp(a[n], b[n], k) for n in a}
    if t > last:
        k = smooth((t - last) / (t1 - last))
        a, b = _E_PK[-1][1], emp_crank(t)
        return {n: lerp(a[n], b[n], k) for n in a}
    return {n: f(t) for n, f in _E_FN.items()}


def ceo_pose(t):
    p = sample(CEO_TR, t)
    # pernas: saem da parte de baixo do feijão e enterram-se no monte
    p["hx"], p["hy"] = p["bx"] - 28, p["by"] + p["bry"] * 0.72
    p["pnx"], p["pny"] = p["hx"] - 30, 720
    p["pfx"], p["pfy"] = p["hx"] + 8, 720
    return p


def mgmt_pose(t):
    p = sample(M_TR, t)
    k = clamp(p.pop("lev"))
    kx, ky = knob(t)
    p["nx"] = kx if k >= 1 else lerp(p["nx"], kx, k)
    p["ny"] = ky if k >= 1 else lerp(p["ny"], ky, k)
    return p


# ------------------------------------------------------------------ moedas soltas
G = 3000.0


def coin(ctx, x, y, r=10.0, tilt=0.0, spin=0.0, a=1.0):
    """Moeda: elipse dourada com aro, face clara e brilho. spin = fase de rotação (achata)."""
    sx = max(0.25, abs(math.cos(spin)))
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(tilt)
    ctx.scale(sx, 0.78)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.set_source_rgba(*GOLD_D, a)
    ctx.fill()
    g = cairo.RadialGradient(-r * 0.3, -r * 0.35, r * 0.1, 0, 0, r * 0.85)
    g.add_color_stop_rgba(0, *GOLD_L, a)
    g.add_color_stop_rgba(1, *GOLD, a)
    ctx.arc(0, 0, r * 0.78, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill()
    ctx.arc(0, 0, r * 0.5, 0, 2 * math.pi)
    ctx.set_source_rgba(*GOLD_D, 0.45 * a)
    ctx.set_line_width(1.4)
    ctx.stroke()
    ctx.restore()


def h01(i, salt=0):
    x = math.sin(i * 12.9898 + salt * 78.233) * 43758.5453
    return x - math.floor(x)


class Pile:
    def __init__(self, cx, base, hw, ht, n, seed, r=10.5):
        rng = np.random.default_rng(seed)
        self.cx, self.base, self.hw, self.ht = cx, base, hw, ht
        cs = []
        for _ in range(n):
            u = rng.uniform(-1, 1)
            top = base - ht * (1 - abs(u) ** 1.6) ** 0.9
            y = rng.uniform(top, base) if rng.uniform() < 0.55 else top + rng.uniform(0, 10)
            cs.append((cx + u * hw, y, rng.uniform(-0.5, 0.5), rng.uniform(0.85, 1.1)))
        self.coins = sorted(cs, key=lambda c: c[1])
        self.r = r

    def top(self, x):
        u = (x - self.cx) / self.hw
        if abs(u) >= 1:
            return self.base
        return self.base - self.ht * (1 - abs(u) ** 1.6) ** 0.9

    def draw_front(self, ctx, x0, x1, ymin):
        for x, y, tl, sc in self.coins:
            if x0 < x < x1 and y > ymin:
                coin(ctx, x, y, self.r * sc, tl)

    def draw(self, ctx):
        # sombra/brilho por baixo
        ctx.save()
        ctx.translate(self.cx, self.base)
        ctx.scale(self.hw * 1.25, 26)
        g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        g.add_color_stop_rgba(0, 1.0, 0.72, 0.15, 0.35)
        g.add_color_stop_rgba(1, 1.0, 0.72, 0.15, 0)
        ctx.set_source(g)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()
        for x, y, tl, sc in self.coins:
            coin(ctx, x, y, self.r * sc, tl)


PILE_CEO = Pile(568, 718, 198, 66, 380, 7)
PILE_MGMT = Pile(484, 1192, 62, 20, 46, 9, r=9.5)


# ------------------------------------------------------------------ cenário
def tube(ctx, pts, w=PIPE_W, base=0.30, rad=26.0):
    """Cano metálico ao longo de uma polilinha (cotovelos arredondados): traços concêntricos = cilindro."""
    def path():
        ctx.new_path()
        ctx.move_to(*pts[0])
        for i in range(1, len(pts) - 1):
            a, b, c = pts[i - 1], pts[i], pts[i + 1]
            # cotovelo de raio rad
            d1 = (b[0] - a[0], b[1] - a[1])
            d2 = (c[0] - b[0], c[1] - b[1])
            l1, l2 = math.hypot(*d1), math.hypot(*d2)
            r = min(rad, l1 / 2, l2 / 2)
            p1 = (b[0] - d1[0] / l1 * r, b[1] - d1[1] / l1 * r)
            p2 = (b[0] + d2[0] / l2 * r, b[1] + d2[1] / l2 * r)
            ctx.line_to(*p1)
            ctx.curve_to(b[0], b[1], b[0], b[1], *p2)
        ctx.line_to(*pts[-1])
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    prof = [(1.0, 0.05), (0.92, 0.22), (0.78, 0.30), (0.60, 0.38), (0.42, 0.46), (0.26, 0.55), (0.12, 0.66)]
    for k, v in prof:
        path()
        ctx.set_line_width(w * k)
        c = base * v / 0.30
        ctx.set_source_rgb(c * 0.95, c * 0.96, c * 1.05)
        ctx.stroke()


def collar(ctx, x, y, vertical, w=PIPE_W):
    if vertical:
        rect = (x - w / 2 - 5, y - 9, w + 10, 18)
        g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0)
    else:
        rect = (x - 9, y - w / 2 - 5, 18, w + 10)
        g = cairo.LinearGradient(0, y - w / 2, 0, y + w / 2)
    for k, c in ((0, 0.10), (0.35, 0.42), (0.55, 0.55), (1, 0.12)):
        g.add_color_stop_rgb(k, c, c, c * 1.08)
    ctx.rectangle(*rect)
    ctx.set_source(g)
    ctx.fill()


def tap_end(ctx, x, y):
    """Boca da torneira virada para baixo, com lábio e escuro por dentro."""
    w = PIPE_W
    g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0)
    for k, c in ((0, 0.10), (0.35, 0.45), (0.55, 0.58), (1, 0.12)):
        g.add_color_stop_rgb(k, c, c, c * 1.08)
    ctx.rectangle(x - w / 2 - 6, y - 16, w + 12, 16)
    ctx.set_source(g)
    ctx.fill()
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(w / 2 + 6, 6)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgb(0.03, 0.025, 0.02)
    ctx.fill()


def glass(ctx, t, glow):
    x, w = 905.0, PIPE_W - 6
    y0, y1 = GLASS
    g = cairo.LinearGradient(x - w / 2, 0, x + w / 2, 0)
    g.add_color_stop_rgba(0, 0.30, 0.31, 0.36, 0.95)
    g.add_color_stop_rgba(0.12, 0.05, 0.05, 0.07, 0.95)
    g.add_color_stop_rgba(0.5, 0.025, 0.025, 0.035, 0.95)
    g.add_color_stop_rgba(0.85, 0.05, 0.05, 0.07, 0.95)
    g.add_color_stop_rgba(1, 0.22, 0.23, 0.27, 0.95)
    ctx.rectangle(x - w / 2, y0, w, y1 - y0)
    ctx.set_source(g)
    ctx.fill()
    # moedas a subir no vidro
    drops = coins_in_glass(t)
    for (y, i) in drops:
        dx = (h01(i, 3) - 0.5) * 10
        drop(ctx, x + dx, y, 1.0)
        drop(glow, *to_screen_local(x + dx, y), 0.0, glow=True)
    # reflexo do vidro
    ctx.rectangle(x - w / 2 + 6, y0, 4, y1 - y0)
    ctx.set_source_rgba(1, 1, 1, 0.10)
    ctx.fill()
    ctx.rectangle(x + w / 2 - 12, y0, 2, y1 - y0)
    ctx.set_source_rgba(1, 1, 1, 0.06)
    ctx.fill()


def to_screen_local(x, y):
    return x, y


def drop(ctx, x, y, a, glow=False):
    """Moeda a subir depressa: gota alongada (rasto para baixo)."""
    if glow:
        return
    g = cairo.LinearGradient(0, y - 12, 0, y + 30)
    g.add_color_stop_rgba(0, *GOLD_L, 1)
    g.add_color_stop_rgba(0.3, *GOLD, 1)
    g.add_color_stop_rgba(1, *GOLD_D, 0)
    ctx.save()
    ctx.translate(x, y + 8)
    ctx.scale(7.5, 21)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source(g)
    ctx.fill()
    ctx.save()
    ctx.translate(x, y - 4)
    ctx.scale(8, 9)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    gg = cairo.RadialGradient(x - 2, y - 7, 1, x, y - 4, 9)
    gg.add_color_stop_rgb(0, *GOLD_L)
    gg.add_color_stop_rgb(1, *GOLD)
    ctx.set_source(gg)
    ctx.fill()


def coins_in_glass(t):
    out = []
    for te, i in emissions(t, 2.0):
        s = (t - te) * SPEED
        pts = PATH_MGMT if is_mgmt(i) else PATH_CEO
        L = L_MGMT if is_mgmt(i) else L_CEO
        if s > L:
            continue
        x, y = along(pts, s)
        if abs(x - 905) < 1 and GLASS[0] + 8 < y < GLASS[1] - 6:
            out.append((y, i))
    return out


def chair(ctx, x0, x1, top, floor, bx0, bx1, btop, depth=(26, -18)):
    """Cadeirão escuro em 3/4: costas (bloco alto) + assento + braço do lado de cá; arestas com brilho."""
    dx, dy = depth

    def box(xa, xb, ya, yb, cfront, ctop, cside):
        # frente
        ctx.rectangle(xa, ya, xb - xa, yb - ya)
        g = cairo.LinearGradient(0, ya, 0, yb)
        g.add_color_stop_rgb(0, *[c * 1.1 for c in cfront])
        g.add_color_stop_rgb(1, *[c * 0.7 for c in cfront])
        ctx.set_source(g)
        ctx.fill()
        # topo
        ctx.move_to(xa, ya)
        ctx.line_to(xa + dx, ya + dy)
        ctx.line_to(xb + dx, ya + dy)
        ctx.line_to(xb, ya)
        ctx.close_path()
        ctx.set_source_rgb(*ctop)
        ctx.fill()
        # lado
        ctx.move_to(xb, ya)
        ctx.line_to(xb + dx, ya + dy)
        ctx.line_to(xb + dx, yb + dy)
        ctx.line_to(xb, yb)
        ctx.close_path()
        ctx.set_source_rgb(*cside)
        ctx.fill()
        # aresta clara
        ctx.move_to(xa, ya)
        ctx.line_to(xb, ya)
        ctx.line_to(xb + dx, ya + dy)
        ctx.set_source_rgba(1, 1, 1, 0.13)
        ctx.set_line_width(1.6)
        ctx.stroke()

    box(bx0, bx1, btop, floor, (0.20, 0.20, 0.22), (0.30, 0.30, 0.33), (0.12, 0.12, 0.13))
    box(x0, x1, top, floor, (0.25, 0.25, 0.27), (0.36, 0.36, 0.39), (0.14, 0.14, 0.15))
    # costura do estofo
    ctx.move_to(x0 + 8, top + 14)
    ctx.line_to(x1 - 8, top + 14)
    ctx.set_source_rgba(0, 0, 0, 0.35)
    ctx.set_line_width(2)
    ctx.stroke()


def floor_line(ctx, y):
    g = cairo.LinearGradient(180, 0, 1010, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, 0)
    g.add_color_stop_rgba(0.3, 1, 1, 1, 0.16)
    g.add_color_stop_rgba(0.75, 1, 1, 1, 0.16)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.rectangle(180, y, 830, 1.6)
    ctx.set_source(g)
    ctx.fill()


def pump(ctx, t):
    cx, cy = PUMP_C
    a = crank_angle(t)
    # base
    ctx.move_to(cx - 62, E_FLOOR)
    ctx.line_to(cx - 38, cy + 30)
    ctx.line_to(cx + 38, cy + 30)
    ctx.line_to(cx + 62, E_FLOOR)
    ctx.close_path()
    g = cairo.LinearGradient(cx - 60, 0, cx + 60, 0)
    g.add_color_stop_rgb(0, 0.10, 0.10, 0.11)
    g.add_color_stop_rgb(0.4, 0.27, 0.27, 0.29)
    g.add_color_stop_rgb(1, 0.09, 0.09, 0.10)
    ctx.set_source(g)
    ctx.fill()
    ctx.rectangle(cx - 82, E_FLOOR - 10, 164, 10)
    ctx.set_source_rgb(0.18, 0.18, 0.2)
    ctx.fill()
    # roda
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(6):
        b = a + k * math.pi / 3
        ctx.move_to(cx, cy)
        ctx.line_to(cx + math.cos(b) * (PUMP_R - 6), cy + math.sin(b) * (PUMP_R - 6))
    ctx.set_source_rgb(0.30, 0.30, 0.33)
    ctx.set_line_width(7)
    ctx.stroke()
    ctx.arc(cx, cy, PUMP_R, 0, 2 * math.pi)
    ctx.set_line_width(15)
    ctx.set_source_rgb(0.20, 0.20, 0.22)
    ctx.stroke()
    ctx.arc(cx, cy, PUMP_R - 3, math.pi * 1.05, math.pi * 1.6)
    ctx.set_line_width(3)
    ctx.set_source_rgba(1, 1, 1, 0.16)
    ctx.stroke()
    ctx.arc(cx, cy, PUMP_R + 7, 0, 2 * math.pi)
    ctx.set_line_width(1.2)
    ctx.set_source_rgba(0, 0, 0, 0.8)
    ctx.stroke()
    ctx.arc(cx, cy, 15, 0, 2 * math.pi)
    ctx.set_source_rgb(0.36, 0.36, 0.40)
    ctx.fill()
    # braço da manivela + pega
    hx, hy = crank_handle(t)
    ctx.move_to(cx, cy)
    ctx.line_to(hx, hy)
    ctx.set_line_width(12)
    ctx.set_source_rgb(0.55, 0.55, 0.60)
    ctx.stroke()
    ctx.arc(hx, hy, 9, 0, 2 * math.pi)
    ctx.set_source_rgb(0.70, 0.70, 0.75)
    ctx.fill()


def valve(ctx, t):
    a = lever_angle(t)
    kx, ky = knob(t)
    # alavanca
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*V)
    ctx.line_to(kx, ky)
    ctx.set_line_width(9)
    ctx.set_source_rgb(0.05, 0.05, 0.06)
    ctx.stroke()
    ctx.move_to(*V)
    ctx.line_to(kx, ky)
    ctx.set_line_width(6)
    ctx.set_source_rgb(0.40, 0.40, 0.45)
    ctx.stroke()
    g = cairo.RadialGradient(kx - 4, ky - 5, 2, kx, ky, 15)
    g.add_color_stop_rgb(0, 0.6, 0.6, 0.65)
    g.add_color_stop_rgb(1, 0.15, 0.15, 0.17)
    ctx.arc(kx, ky, 14, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill()
    # volante
    rot = (a - LEVER_A0) * 3.0
    cx, cy = V
    ctx.arc(cx, cy, 36, 0, 2 * math.pi)
    ctx.set_source_rgb(0.08, 0.08, 0.09)
    ctx.fill()
    for k in range(6):
        b = rot + k * math.pi / 3
        ctx.move_to(cx, cy)
        ctx.line_to(cx + math.cos(b) * 31, cy + math.sin(b) * 31)
    ctx.set_line_width(4)
    ctx.set_source_rgb(0.55, 0.55, 0.60)
    ctx.stroke()
    ctx.arc(cx, cy, 32, 0, 2 * math.pi)
    ctx.set_line_width(6)
    ctx.set_source_rgb(0.62, 0.62, 0.67)
    ctx.stroke()
    ctx.arc(cx, cy, 6, 0, 2 * math.pi)
    ctx.set_source_rgb(0.75, 0.75, 0.8)
    ctx.fill()


def pipes(ctx, t, glow):
    tube(ctx, [(610, 1515), (905, 1515), (905, 1440)])
    tube(ctx, [(905, 330), (905, 262), (665, 262), (665, 316)])
    tube(ctx, [(905, 797), (590, 797), (590, 853)])
    glass(ctx, t, glow)
    for y in (300, 495, 1165, 1468):
        collar(ctx, 905, y, True)
    collar(ctx, 785, 262, False)
    collar(ctx, 735, 797, False)
    collar(ctx, 760, 1515, False)
    tap_end(ctx, *TAP_CEO)
    tap_end(ctx, *TAP_MGMT)


# ------------------------------------------------------------------ moedas a cair das torneiras e voos
def tap_coins(t, who):
    """Moedas que já saíram da torneira: [(x, y, i, tau)] (tau = tempo de queda)."""
    path_len = L_MGMT if who == "mgmt" else L_CEO
    tap = TAP_MGMT if who == "mgmt" else TAP_CEO
    out = []
    for te, i in emissions(t, 3.0):
        if is_mgmt(i) != (who == "mgmt"):
            continue
        ta = te + path_len / SPEED
        tau = t - ta
        if tau < 0 or tau > 1.2:
            continue
        x = tap[0] + (h01(i, 5) - 0.5) * 8
        y = tap[1] + 420 * tau + 0.5 * G * tau * tau
        out.append((x, y, i, tau))
    return out


def fall_to(y0, y1):
    """Tempo de queda de y0 a y1 (v0 = 420)."""
    d = max(0.0, y1 - y0)
    return (-420 + math.sqrt(420 * 420 + 2 * G * d)) / G


def splash_coins(ctx, t, who, J, B, pile, glow_pts):
    """Moedas da torneira: entram na boca; uma em quatro ressalta na cabeça e cai no monte."""
    mx, my = B.mouth(J)
    tap = TAP_MGMT if who == "mgmt" else TAP_CEO
    for x, y, i, tau in tap_coins(t, who):
        t_hit = fall_to(tap[1], my)
        bounce = (i % 2 == 1)
        if tau < t_hit:
            coin(ctx, x, y, 9.5, h01(i, 2) - 0.5, spin=tau * 18 + i)
            glow_pts.append((x, y, 1.0))
            continue
        if not bounce:
            continue
        # ressalto
        s = tau - t_hit
        vx = (h01(i, 7) - 0.8) * 480
        vy = -(260 + h01(i, 8) * 300)
        bx = x + vx * s
        by = my - 8 + vy * s + 0.5 * G * s * s
        ground = pile.top(bx) - 4 if pile else 1e9
        if by > ground:
            continue
        coin(ctx, bx, by, 9.5, s * 6 + i, spin=s * 14 + i)
        glow_pts.append((bx, by, 1.0))


def _toss_times():
    ts = []
    t = 0.0
    while t < 6.0:
        ts.append(t)
        t += 0.026 if 2.05 <= t <= 3.6 else 0.11
    return ts


TOSS_T = _toss_times()


def ceo_toss(ctx, t, glow_pts):
    """O CEO atira moedas ao ar com a mão de lá (punhados entre 2,0 e 3,6 s)."""
    tw = wrap(t)
    for k, ts in enumerate(TOSS_T):
        s = tw - ts
        if s < 0 or s > 1.4:
            continue
        J = CEO.solve(ceo_pose(ts))
        hx, hy = J["hf"]
        big = 2.05 <= ts <= 3.6
        vx = (h01(k, 11) - 0.65) * (520 if big else 300)
        vy = -((380 + h01(k, 12) * 520) if big else (220 + h01(k, 12) * 260))
        x = hx + vx * s
        y = hy + vy * s + 0.5 * G * s * s
        ground = PILE_CEO.top(x) if abs(x - PILE_CEO.cx) < PILE_CEO.hw else FLOORS["ceo"]
        if y > ground - 3 and s > 0.1:
            continue
        coin(ctx, x, y, 9.0, k + s * 5, spin=s * 16 + k)
        glow_pts.append((x, y, 0.9))


# moeda especial: CEO -> gerência -> empregado -> boca
SPECIAL = [
    # (t, kind, dados)
]
T_PICK, T_RELEASE_C, T_CATCH_M = 8.05, 8.70, 9.02
T_RELEASE_M, T_HIT_E, T_APEX1, T_CATCH_E, T_TOSS_E, T_EAT_E = 10.55, 11.18, 11.55, 11.95, 12.12, 12.32


def special_coin(t):
    """Posição da moeda única (ou None)."""
    t = wrap(t)
    if T_PICK <= t < T_RELEASE_C:
        J = CEO.solve(ceo_pose(t))
        return J["hn"][0] - 4, J["hn"][1] - 6
    if T_RELEASE_C <= t < T_CATCH_M:
        a = CEO.solve(ceo_pose(T_RELEASE_C))["hn"]
        b = MGMT.solve(mgmt_pose(T_CATCH_M))["hn"]
        k = (t - T_RELEASE_C) / (T_CATCH_M - T_RELEASE_C)
        return lerp(a[0] - 4, b[0] - 2, k), lerp(a[1] - 6, b[1] - 12, k * k)
    if T_CATCH_M <= t < T_RELEASE_M:
        J = MGMT.solve(mgmt_pose(t))
        return J["hn"][0] - 2, J["hn"][1] - 12
    E_head = lambda tt: EMP.solve(emp_pose(tt))["head"]  # noqa: E731
    if T_RELEASE_M <= t < T_HIT_E:
        a = MGMT.solve(mgmt_pose(T_RELEASE_M))["hn"]
        hc = E_head(T_HIT_E)
        b = (hc[0], hc[1] - EMP.head_r - 6)
        k = (t - T_RELEASE_M) / (T_HIT_E - T_RELEASE_M)
        return lerp(a[0] - 2, b[0], k), lerp(a[1] - 12, b[1], k * k)
    if T_HIT_E <= t < T_CATCH_E:
        hc = E_head(T_HIT_E)
        a = (hc[0], hc[1] - EMP.head_r - 6)
        b = EMP.solve(emp_pose(T_CATCH_E))["hn"]
        b = (b[0], b[1] - 12)
        k = (t - T_HIT_E) / (T_CATCH_E - T_HIT_E)
        apex = 150.0
        return lerp(a[0], b[0], k), lerp(a[1], b[1], k) - 4 * apex * k * (1 - k)
    if T_CATCH_E <= t < T_TOSS_E:
        J = EMP.solve(emp_pose(t))
        return J["hn"][0], J["hn"][1] - 12
    if T_TOSS_E <= t < T_EAT_E:
        a = EMP.solve(emp_pose(T_TOSS_E))["hn"]
        a = (a[0], a[1] - 12)
        Jm = EMP.solve(emp_pose(T_EAT_E))
        b = EMP.mouth(Jm)
        k = (t - T_TOSS_E) / (T_EAT_E - T_TOSS_E)
        return lerp(a[0], b[0], k), lerp(a[1], b[1], k) - 4 * 70 * k * (1 - k)
    return None


def sparkle(ctx, x, y, k, size=26.0, col=(1.0, 0.92, 0.55)):
    """Estrela de 4 pontas + raios curtos (k = 0..1 vida)."""
    if k <= 0 or k >= 1:
        return
    a = math.sin(math.pi * k)
    s = size * (0.6 + 0.6 * k)
    ctx.save()
    ctx.translate(x, y)
    ctx.move_to(0, -s)
    for i in range(4):
        ang = i * math.pi / 2
        ctx.line_to(math.cos(ang + math.pi / 4) * s * 0.18, math.sin(ang + math.pi / 4) * s * 0.18 - 0)
        ctx.line_to(math.cos(ang + math.pi / 2) * s, math.sin(ang + math.pi / 2) * s)
    ctx.close_path()
    ctx.set_source_rgba(*col, a)
    ctx.fill()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(8):
        ang = i * math.pi / 4 + 0.3
        r0, r1 = s * (0.9 + 0.3 * k), s * (1.3 + 0.5 * k)
        ctx.move_to(math.cos(ang) * r0, math.sin(ang) * r0)
        ctx.line_to(math.cos(ang) * r1, math.sin(ang) * r1)
    ctx.set_line_width(2.4)
    ctx.set_source_rgba(*col, a * 0.8)
    ctx.stroke()
    ctx.restore()


# ------------------------------------------------------------------ textos
def label(ctx, s, x, y, a=1.0, size=34):
    if a <= 0.01:
        return
    core.draw_text(ctx, s, x, y, size, (0.95, 0.95, 0.97, 0.92 * a), spacing=size * 0.32, font=core.THIN)


def zzz(ctx, t, J):
    t = wrap(t)
    if not (5.9 < t < 11.15):
        return
    fade = ramp(t, 5.9, 6.3) * (1 - ramp(t, 10.9, 11.15))
    hx, hy = J["head"]
    for k in range(3):
        ph = ((t - 5.9) / 1.6 + k / 3.0) % 1.0
        x = hx - 30 - ph * 55 + math.sin(ph * 6 + k) * 6
        y = hy - 50 - ph * 120
        a = fade * math.sin(math.pi * ph)
        size = 22 + ph * 18
        core.draw_text(ctx, "z", x, y, size, (0.92, 0.92, 0.96, 0.85 * a), font=core.THIN)


def question(ctx, t, J):
    t = wrap(t)
    if not (6.75 < t < 7.75):
        return
    k = ramp(t, 6.75, 6.95)
    a = k * (1 - ramp(t, 7.5, 7.75))
    hx, hy = J["head"]
    sz = 46 * (0.6 + 0.4 * k + 0.08 * math.sin(min(1, (t - 6.75) / 0.25) * math.pi))
    core.draw_text(ctx, "?", hx + 34, hy - 70, sz, (1, 1, 1, a), align="center", font=core.FONT)


def joy_lines(ctx, t, J):
    t = wrap(t)
    if not (12.78 < t < 13.25):
        return
    k = (t - 12.78) / 0.47
    a = math.sin(math.pi * k)
    hx, hy = J["head"]
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for ang in (-2.4, -1.95, -1.57, -1.19, -0.74):
        r0, r1 = 58 + 14 * k, 78 + 22 * k
        ctx.move_to(hx + math.cos(ang) * r0, hy + math.sin(ang) * r0)
        ctx.line_to(hx + math.cos(ang) * r1, hy + math.sin(ang) * r1)
    ctx.set_line_width(4)
    ctx.set_source_rgba(1, 0.85, 0.35, a)
    ctx.stroke()


# ------------------------------------------------------------------ render
def background(ctx):
    ctx.set_source_rgb(0.012, 0.012, 0.016)
    ctx.paint()
    for (x, y, r, a) in ((560, 600, 520, 0.10), (520, 1080, 420, 0.05), (480, 1540, 420, 0.035)):
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, 1.0, 0.70, 0.25, a)
        g.add_color_stop_rgba(1, 1.0, 0.70, 0.25, 0)
        ctx.set_source(g)
        ctx.paint()


def reflect(surf):
    """Reflexo suave por baixo de cada chão (copiar a faixa de cima virada, a desvanecer)."""
    surf.flush()
    w, h = surf.get_width(), surf.get_height()
    buf = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :w, :3]
    for name, yf in FLOORS.items():
        _, ys = to_screen(0, yf)
        y = int(round(ys))
        band = int(130 * S)
        src = buf[y - band:y].astype(np.float32)[::-1]
        k = np.linspace(0.20, 0.0, band, dtype=np.float32)[:, None, None]
        dst = buf[y + 2:y + 2 + band].astype(np.float32)
        n = min(len(dst), len(src))
        buf[y + 2:y + 2 + n] = np.clip(dst[:n] + src[:n] * k[:n], 0, 255).astype(np.uint8)
    surf.mark_dirty()


def render(t, sb_ref=False):
    t = wrap(t)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    glow_s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    gctx = cairo.Context(glow_s)
    gctx.set_source_rgb(0, 0, 0)
    gctx.paint()
    m = cairo.Matrix(S, 0, 0, S, SC[0] - RC[0] * S, SC[1] - RC[1] * S)
    ctx.set_matrix(m)
    gctx.set_matrix(m)
    background(ctx)
    glow_pts = []

    pipes(ctx, t, gctx)
    for y in FLOORS.values():
        floor_line(ctx, y)

    # --- CEO
    chair(ctx, 677, 792, 588, FLOORS["ceo"], 745, 836, 474)
    PILE_CEO.draw(ctx)
    pc = ceo_pose(t)
    Jc = CEO.solve(pc)
    draw_body(ctx, CEO, Jc)
    PILE_CEO.draw_front(ctx, 400, 620, 690)
    splash_coins(ctx, t, "ceo", Jc, CEO, PILE_CEO, glow_pts)
    ceo_toss(ctx, t, glow_pts)

    # --- gerência
    chair(ctx, 595, 705, 1078, FLOORS["mgmt"], 655, 728, 1000)
    valve(ctx, t)
    PILE_MGMT.draw(ctx)
    pm = mgmt_pose(t)
    Jm = MGMT.solve(pm)
    draw_body(ctx, MGMT, Jm)
    PILE_MGMT.draw_front(ctx, 420, 560, 1180)
    splash_coins(ctx, t, "mgmt", Jm, MGMT, PILE_MGMT, glow_pts)

    # --- empregado
    pump(ctx, t)
    pe = emp_pose(t)
    Je = EMP.solve(pe)
    draw_body(ctx, EMP, Je)

    sc = special_coin(t)
    if sc:
        coin(ctx, sc[0], sc[1], 10.5, 0.2, spin=t * 3)
        glow_pts.append((sc[0], sc[1], 1.6))
    # brilhos da moeda única
    hc = EMP.solve(emp_pose(T_HIT_E))["head"]
    sparkle(ctx, hc[0] + 4, hc[1] - EMP.head_r - 8, (t - T_HIT_E) / 0.35, 30)
    ch = EMP.solve(emp_pose(T_CATCH_E))["hn"]
    sparkle(ctx, ch[0], ch[1] - 10, (t - T_CATCH_E) / 0.3, 22)
    sparkle(ctx, *MGMT.solve(mgmt_pose(T_CATCH_M))["hn"], (t - T_CATCH_M) / 0.3, 18)

    # brilho (camada de glow)
    for x, y, a in glow_pts:
        gctx.arc(x, y, 10, 0, 2 * math.pi)
        gctx.set_source_rgba(1.0, 0.75, 0.2, 0.9 * a)
        gctx.fill()
    for (y, i) in coins_in_glass(t):
        gctx.save()
        gctx.translate(905, y + 6)
        gctx.scale(7, 16)
        gctx.arc(0, 0, 1, 0, 2 * math.pi)
        gctx.restore()
        gctx.set_source_rgba(1.0, 0.72, 0.15, 0.8)
        gctx.fill()
    gctx.save()
    for p in (PILE_CEO, PILE_MGMT):
        gctx.save()
        gctx.translate(p.cx, p.base - p.ht * 0.35)
        gctx.scale(p.hw * 0.9, p.ht * 0.7 + 8)
        gctx.arc(0, 0, 1, 0, 2 * math.pi)
        gctx.restore()
        gctx.set_source_rgba(0.55, 0.36, 0.05, 0.55)
        gctx.fill()
    gctx.restore()

    reflect(surf)
    fx.add_glow_hq(surf, glow_s, tight=2.5, wide=13.0, k_tight=0.55, k_wide=0.45, gain=0.85,
                   seed=int(t * FPS))

    # textos (depois do brilho)
    ctx.set_matrix(m)
    label(ctx, "CEO", 330, 345)
    label(ctx, "MANAGEMENT", 172, 885)
    ea = 1 - ramp(t, 6.3, 6.7) + ramp(t, 13.15, 13.55)
    label(ctx, "EMPLOYEE", 152, 1267, clamp(ea))
    zzz(ctx, t, Je)
    question(ctx, t, Jc)
    joy_lines(ctx, t, Je)
    fx.add_grain(surf, 2.2, seed=int(t * FPS))
    return surf, dict(ceo=Jc, mgmt=Jm, emp=Je)


# ------------------------------------------------------------------ ferramentas
def save_png(surf, path):
    surf.write_to_png(path)


def ref_frame(t):
    """Frame da referência no mesmo tempo, à mesma escala e posição que o nosso (W x H)."""
    sw, sh = int(round(1170 * S)), int(round(2532 * S))
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", REF, "-frames:v", "1",
           "-vf", f"scale={sw}:{sh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    a = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.uint8).reshape(sh, sw, 3)
    out = np.zeros((H, W, 3), np.uint8)
    ox, oy = int(round(SC[0] - RC[0] * S)), int(round(SC[1] - RC[1] * S))
    x0, y0 = max(0, ox), max(0, oy)
    x1, y1 = min(W, ox + sw), min(H, oy + sh)
    out[y0:y1, x0:x1] = a[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    return out


def surf_rgb(surf):
    surf.flush()
    a = np.ndarray((H, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :W, :3]
    return a[:, :, ::-1].copy()


def storyboard(times, path, with_ref=True):
    from PIL import Image, ImageDraw
    tiles = []
    for t in times:
        s, _ = render(t)
        ours = surf_rgb(s)
        row = [ours]
        if with_ref:
            row.append(ref_frame(t))
        img = np.concatenate(row, axis=1)
        im = Image.fromarray(img).resize((img.shape[1] // 4, img.shape[0] // 4))
        ImageDraw.Draw(im).text((6, 4), f"{t:.2f}s", fill=(255, 255, 0))
        tiles.append(im)
    cols = 6 if with_ref else 10
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (tw * cols, th * rows))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sheet.save(path)
    print(path)


def check():
    """Saltos de articulações entre frames e mãos fora da manivela/alavanca."""
    prev = None
    worst = []
    for f in range(NFR + 1):
        t = f / FPS
        Js = dict(ceo=CEO.solve(ceo_pose(t)), mgmt=MGMT.solve(mgmt_pose(t)), emp=EMP.solve(emp_pose(t)))
        pts = {f"{w}.{k}": v for w, J in Js.items() for k, v in J.items()
               if isinstance(v, tuple) and k not in ("u", "front")}
        if prev:
            for k, v in pts.items():
                d = math.hypot(v[0] - prev[k][0], v[1] - prev[k][1])
                worst.append((d, t, k))
        prev = pts
        e = Js["emp"]
        tw = wrap(t)
        if tw < 5.18 or tw > 13.42:
            hx, hy = crank_handle(t)
            err = math.hypot(e["hn"][0] - hx, e["hn"][1] - hy)
            if err > 3:
                worst.append((1000 + err, t, "emp.hand-off-crank"))
        m = Js["mgmt"]
        if tw < 5.9:
            kx, ky = knob(t)
            err = math.hypot(m["hn"][0] - kx, m["hn"][1] - ky)
            if err > 3:
                worst.append((1000 + err, t, "mgmt.hand-off-knob"))
    worst.sort(reverse=True)
    for d, t, k in worst[:25]:
        print(f"{d:8.1f}  t={t:6.2f}  {k}")
    # loop
    a = pts
    J0 = dict(ceo=CEO.solve(ceo_pose(0)), mgmt=MGMT.solve(mgmt_pose(0)), emp=EMP.solve(emp_pose(0)))
    p0 = {f"{w}.{k}": v for w, J in J0.items() for k, v in J.items() if isinstance(v, tuple) and k not in ("u", "front")}
    print("loop max diff:", max(math.hypot(a[k][0] - p0[k][0], a[k][1] - p0[k][1]) for k in a))


def _render_range(args):
    i0, i1, path = args
    w = core.Writer(path, silent_audio=False, crf=18)
    for f in range(i0, i1):
        s, _ = render(f / FPS)
        w.write(s)
    w.close()
    return path


def render_video(path, f0=0, f1=NFR, procs=4):
    os.makedirs(OUT, exist_ok=True)
    n = f1 - f0
    cuts = [f0 + n * k // procs for k in range(procs + 1)]
    parts = [(cuts[k], cuts[k + 1], os.path.join(OUT, f"_028_part{k}.mp4")) for k in range(procs)]
    with Pool(procs) as pool:
        files = pool.map(_render_range, parts)
    lst = os.path.join(OUT, "_028_list.txt")
    with open(lst, "w") as fh:
        for p in files:
            fh.write(f"file '{os.path.abspath(p)}'\n")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", path],
                   check=True)
    for p in files:
        os.remove(p)
    os.remove(lst)
    print(path)


if __name__ == "__main__":
    args = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    if args and args[0] == "--sb":
        times = [0.0, 1.0, 2.7, 4.6, 5.3, 5.8, 7.1, 8.0, 8.5, 9.2, 9.6, 10.5,
                 10.9, 11.2, 11.6, 12.0, 12.33, 12.67, 12.9, 13.2, 13.5, 14.2, 14.8, 15.0]
        if len(args) > 1:
            times = [float(x) for x in args[1].split(",")]
        storyboard(times, os.path.join(OUT, "028_storyboard.png"))
    elif args and args[0] == "--frames":
        for x in args[1].split(","):
            s, _ = render(float(x))
            save_png(s, os.path.join(OUT, f"028_f{float(x):05.2f}.png"))
    elif args and args[0] == "--strip":
        a, b, *st = args[1].split(",")
        st = float(st[0]) if st else 1 / FPS
        ts = list(np.arange(float(a), float(b) + 1e-6, st))
        storyboard(ts, os.path.join(OUT, "028_strip.png"), with_ref=False)
    elif args and args[0] == "--check":
        check()
    elif args and args[0] == "--test":
        a, b = [float(x) for x in args[1].split(",")]
        render_video(os.path.join(OUT, "028_test.mp4"), int(a * FPS), int(b * FPS))
    elif args and args[0] == "--sfx":
        pass
    else:
        render_video(os.path.join(OUT, "028_pipeline.mp4"))


# ------------------------------------------------------------------ som (moedas), sintetizado e sincronizado
SR = 48000


def _clink(f, dur=0.22, bright=1.0, seed=0):
    """Tilintar metálico: parciais inarmónicos com decaimento rápido + ataque de ruído."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k, (r, a, d) in enumerate(((1.0, 1.0, 22), (2.76, 0.55 * bright, 30), (5.40, 0.35 * bright, 42),
                                   (8.93, 0.18 * bright, 60))):
        out += a * np.sin(2 * np.pi * f * r * (1 + rng.uniform(-0.01, 0.01)) * t + rng.uniform(0, 6)) * np.exp(-d * t)
    att = rng.normal(0, 1, n) * np.exp(-t * 900) * 0.5
    return (out + att) / 2.0


def _tick(seed=0, dur=0.05):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    x = np.diff(np.concatenate([[0], x]))          # agudo
    return x * np.exp(-t * 160) * 0.35


def _thud(f=150, dur=0.18):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * (f * t - 60 * t * t)) * np.exp(-t * 28)


def _gulp(dur=0.16):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 260 + 380 * np.exp(-t * 25)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / dur) * 0.8


def _land_time(x0, y0, vx, vy, ground_fn, t0, tmax=1.5):
    for k in range(1, int(tmax * 600)):
        s = k / 600
        x = x0 + vx * s
        y = y0 + vy * s + 0.5 * G * s * s
        if s > 0.1 and y > ground_fn(x) - 3:
            return t0 + s, x
    return None, None


def sound_events():
    """[(tempo, tipo, volume, pan, semente)] dentro de um loop (os eventos do loop anterior entram também)."""
    ev = []
    pan_x = lambda x: clamp((x - 545) / 500, -0.8, 0.8)  # noqa: E731
    # moedas emitidas: tique abafado no cano + chegada à boca + ressaltos para o monte
    for k_loop in (-1, 0):
        for i, te0 in enumerate(_EMIT):
            te = te0 + k_loop * T
            who = "mgmt" if is_mgmt(i) else "ceo"
            B, pose, tap, pile = ((MGMT, mgmt_pose, TAP_MGMT, PILE_MGMT) if who == "mgmt"
                                  else (CEO, ceo_pose, TAP_CEO, PILE_CEO))
            ev.append((te + 0.05, "tick", 0.05, 0.6, i))
            ta = te + (L_MGMT if who == "mgmt" else L_CEO) / SPEED
            J = B.solve(pose(ta + 0.1))
            mx, my = B.mouth(J)
            th = ta + fall_to(tap[1], my)
            vol = 0.10 if who == "ceo" else 0.07
            if i % 2 == 1:   # ressalta e cai no monte
                ev.append((th, "clink", vol * 0.8, pan_x(mx), i))
                vx = (h01(i, 7) - 0.8) * 480
                vy = -(260 + h01(i, 8) * 300)
                tl, xl = _land_time(tap[0], my - 8, vx, vy, lambda x: pile.top(x), th)
                if tl:
                    ev.append((tl, "pile", vol * 0.9, pan_x(xl), i + 7))
            else:            # entra na boca
                ev.append((th, "mouth", vol, pan_x(mx), i))
    # punhados do CEO
    for k, ts in enumerate(TOSS_T):
        J = CEO.solve(ceo_pose(ts))
        hx, hy = J["hf"]
        big = 2.05 <= ts <= 3.6
        vx = (h01(k, 11) - 0.65) * (520 if big else 300)
        vy = -((380 + h01(k, 12) * 520) if big else (220 + h01(k, 12) * 260))
        g = lambda x: PILE_CEO.top(x) if abs(x - PILE_CEO.cx) < PILE_CEO.hw else FLOORS["ceo"]  # noqa: E731
        tl, xl = _land_time(hx, hy, vx, vy, g, ts)
        if tl:
            ev.append((tl, "pile", 0.07 if big else 0.05, pan_x(xl), 300 + k))
    # moeda única (mais presente)
    ev += [(T_PICK + 0.03, "pile", 0.16, -0.1, 901), (T_CATCH_M, "clink_hi", 0.30, -0.3, 902),
           (T_HIT_E, "bonk", 0.42, -0.35, 903), (T_CATCH_E, "clink_hi", 0.30, -0.25, 904),
           (T_EAT_E - 0.02, "gulp", 0.35, -0.35, 905)]
    return ev


def build_audio(path):
    n = int(round(T * SR))
    L = np.zeros(n)
    R = np.zeros(n)
    for t0, kind, vol, pan, seed in sound_events():
        rng = np.random.default_rng(seed)
        if kind == "tick":
            x = _tick(seed)
        elif kind == "mouth":
            x = _clink(rng.uniform(1900, 2600), 0.14, 0.5, seed)
            x[:len(x)] *= np.linspace(1, 0.6, len(x))
        elif kind == "clink":
            x = _clink(rng.uniform(2600, 3600), 0.22, 1.0, seed)
        elif kind == "pile":
            x = _clink(rng.uniform(2300, 3400), 0.18, 0.8, seed)
            y = _clink(rng.uniform(2500, 3800), 0.14, 0.7, seed + 1) * 0.5
            d = int(rng.uniform(0.03, 0.07) * SR)
            x = np.concatenate([x, np.zeros(d)])
            x[d:d + len(y)] += y[:len(x) - d]
        elif kind == "clink_hi":
            x = _clink(3200, 0.45, 1.0, seed)
        elif kind == "bonk":
            x = _thud(180, 0.2) * 0.9
            c = _clink(2900, 0.4, 1.0, seed) * 0.8
            x = np.concatenate([x, np.zeros(len(c) - len(x))]) + c
        elif kind == "gulp":
            x = _gulp()
        else:
            continue
        i0 = int(round(wrap(t0) * SR))
        idx = (np.arange(len(x)) + i0) % n                  # cauda dá a volta (loop sem costura)
        gl, gr = vol * math.sqrt((1 - pan) / 2), vol * math.sqrt((1 + pan) / 2)
        np.add.at(L, idx, x * gl)
        np.add.at(R, idx, x * gr)
    # pequena sala (ecos curtos), também em anel
    for d, a in ((0.031, 0.22), (0.047, 0.16), (0.073, 0.10), (0.11, 0.06)):
        k = int(d * SR)
        L, R = L + np.roll(R, k) * a, R + np.roll(L, k) * a
    peak = max(np.abs(L).max(), np.abs(R).max())
    st = np.stack([L, R], 1) * (0.7 / peak)
    st = np.tanh(st * 2.2) / math.tanh(2.2 * 0.7) * 0.85 * 0.7   # compressão suave: tilintares mais presentes
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    print(path)


if __name__ == "__main__" and sys.argv[1:2] == ["--sfx"]:
    wav = os.path.join(OUT, "028_sfx.wav")
    build_audio(wav)
    src = os.path.join(OUT, "028_pipeline.mp4")
    dst = os.path.join(OUT, "028_pipeline_som.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", dst], check=True)
    print(dst)
