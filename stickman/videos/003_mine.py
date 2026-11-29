"""Stickman #003 · "WHO REACHES THE DIAMONDS?" (Anger vs Obsession vs Discipline vs Motivation).

4 faixas, cada um a cavar um túnel horizontal com picareta; diamantes escondidos na rocha ao fundo
(o espectador vê-os a brilhar, eles não). Estilo próximo da referência (mina): rocha escura quente,
túnel negro com contorno claro, luz quente na frente de escavação, nomes a vermelho.
História: Motivation dispara e desiste A UM GOLPE dos diamantes ("I QUIT."); Anger parte a picareta
e senta-se a gritar; a picareta da Obsession parte; no drop (17,0 s) a Obsession cava com as mãos
e rompe a rocha aos 22 s (luz branca/azulada + diamantes); Discipline chega ~27 s no seu ritmo.
Sem áudio no ficheiro final. Pré-visualização com a faixa do Stakillaz (drop aos 20,97 s -> começa aos 3,97 s).

    python3 stickman/videos/003_mine.py                         # -> out/mine_v1.mp4 + preview + folha
    python3 stickman/videos/003_mine.py --frames 0,17 --dump /tmp/f
"""
import argparse
import math
import os
import random
import subprocess
import sys

import cairo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import FPS, H, W, Writer, clamp, draw_text, ensure_font, lerp, pchip, ramp  # noqa: E402
from lib.fx import Particles, add_glow, np_to_surface, rock_texture, surface_to_np, twinkle  # noqa: E402
from lib import stick as S  # noqa: E402
from lib.beats import BeatSync  # noqa: E402
from lib.ui import GOLD, draw_label, draw_thoughts, make_title  # noqa: E402

S.set_scale(1.2)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "mine_v3"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")    # SEMPRE a do Stakillaz (pedido do dono)
MUSIC_DROP, MUSIC_BPM = 20.97, 129.2     # drop no segundo 20,97 -> começar aos 3,97 s
HANDLE = "@ThePsychArena"

DURATION = 30.0
DROP = 17.0
NF = int(DURATION * FPS)
P = 60.0 / MUSIC_BPM                     # uma batida

# ---------- layout ----------
LANE_TOP = 262
LANE_BOTTOM = int(H * 0.82)
LH = (LANE_BOTTOM - LANE_TOP) / 4
NAMES = ["ANGER", "OBSESSION", "DISCIPLINE", "MOTIVATION"]
COL = {"ANGER": (1.0, 0.16, 0.13), "OBSESSION": (0.74, 0.34, 1.0),
       "DISCIPLINE": (0.12, 0.80, 1.0), "MOTIVATION": (1.0, 0.64, 0.10)}
CEIL, FLOOR = 0.24 * LH, 0.87 * LH
FACE0 = 430.0                            # frente de escavação no início
GEM_X = 882.0                            # onde começa o filão de diamantes
ICE = (0.62, 0.88, 1.0)


def lane_floor(i):
    ph = i * 1.9
    return lambda x: FLOOR + 3 * math.sin(x * 0.05 + ph) + 1.5 * math.sin(x * 0.13 + ph * 2)


def lane_ceil(i):
    ph = i * 2.7
    return lambda x: CEIL + 5 * math.sin(x * 0.03 + ph) + 3 * math.sin(x * 0.11 + ph)


GROUND = {n: lane_floor(i) for i, n in enumerate(NAMES)}
CEILF = {n: lane_ceil(i) for i, n in enumerate(NAMES)}


# ---------- golpes (tempos) e frente de escavação ----------
def beat(k):
    return DROP + k * P


STRIKES = {
    "DISCIPLINE": [beat(k) for k in range(-60, 40) if k % 2 and 0.2 <= beat(k) <= 27.1],   # 2 em 2 batidas, até ~27 s
    "OBSESSION": [beat(k) for k in range(-60, 0) if 0.2 <= beat(k) <= 14.7],             # todas as batidas, até ~14,5 s
}
_t, _mot = 0.15, []
while _t <= 9.9:
    _mot.append(_t)
    _t += P * (1.0 + 1.7 * ramp(_t, 3.5, 9.5))
STRIKES["MOTIVATION"] = _mot
_r, _t, _ang = random.Random(11), 0.35, []
while _t < 12.6:
    _ang.append(_t)
    _t += _r.choice([0.42, 0.55, 0.7, 0.95, 1.2]) if _t > 3 else 0.6
STRIKES["ANGER"] = _ang + [13.35]                                            # golpe final: parte a picareta

DIS_HIT = STRIKES["DISCIPLINE"][-1]      # 26,87 s
OBS_BREAK = STRIKES["OBSESSION"][-1]     # 14,63 s
ANG_BREAK = 13.35
MOT_QUIT = 10.45
OBS_THROUGH = 22.0
MOT_FACE_END = 858.0                     # um golpe antes dos diamantes

FACE_CURVE = {
    "MOTIVATION": pchip([(0, FACE0), (4, 700), (7, 815), (STRIKES["MOTIVATION"][-1], MOT_FACE_END)]),
    "ANGER": pchip([(0, FACE0), (ANG_BREAK, 612)]),
    "OBSESSION": pchip([(0, FACE0), (OBS_BREAK, 690)]),
    "DISCIPLINE": pchip([(0, FACE0), (DIS_HIT, GEM_X)]),
}
OBS_HANDS = pchip([(DROP, 690), (DROP + 1.2, 745), (OBS_THROUGH - 0.05, GEM_X - 6)])
THROUGH = {"OBSESSION": OBS_THROUGH, "DISCIPLINE": DIS_HIT}


def face_x(name, t):
    if name == "OBSESSION" and t >= DROP:
        x = OBS_HANDS(min(t, OBS_THROUGH))
    else:
        st = STRIKES[name]
        done = [s for s in st if s <= t]
        if not done:
            x = FACE0
        else:
            cur = FACE_CURVE[name](done[-1])
            prev = FACE_CURVE[name](done[-2]) if len(done) > 1 else FACE0
            x = lerp(prev, cur, ramp(t, done[-1], done[-1] + 0.07))
    if name in THROUGH and t >= THROUGH[name]:
        x = max(x, lerp(GEM_X, W + 80, ramp(t, THROUGH[name], THROUGH[name] + 0.35)))
    return x


def swing(t, st):
    """Ângulo dos braços e progresso do golpe; devolve (ângulo, índice do último golpe)."""
    up, hit = S.SWING_UP, S.SWING_HIT
    i = -1
    for j, s in enumerate(st):
        if s <= t:
            i = j
    if i == len(st) - 1:
        return hit, i
    tn = st[i + 1]
    tp = st[i] if i >= 0 else tn - 0.6
    u = (t - tp) / (tn - tp)
    if u < 0.6:
        a = hit + (up - hit) * S.clamp01(u / 0.6) ** 0.7
        a += 6 * math.exp(-u * 30) * math.sin(u * 60)          # pequeno ressalto do impacto
    else:
        a = up + (hit - up) * ((u - 0.6) / 0.4) ** 2.2
    return a, i


def hit_offset(lean_hit):
    """Distância da anca à ponta da picareta no momento do golpe."""
    p, g = S.mine_pose(0, 0, S.SWING_HIT, lean=lean_hit)
    return g["tip"][0]


LEAN = {"ANGER": 30, "OBSESSION": 26, "DISCIPLINE": 20, "MOTIVATION": 22}
OFF = {n: hit_offset(LEAN[n] + 8) for n in NAMES}


def mine_state(name, t, lean_extra=0.0):
    g = GROUND[name]
    a, i = swing(t, STRIKES[name])
    s = S.clamp01((a - S.SWING_UP) / (S.SWING_HIT - S.SWING_UP))
    face = face_x(name, t)
    xh = min(face, GEM_X) - OFF[name] - 1
    bob = 3 * S.K * s
    pose, pg = S.mine_pose(g(xh), xh, a, lean=LEAN[name] + 8 * s + lean_extra, bob=bob)
    return pose, pg, i, face


# ---------- estado de cada personagem ----------
def st_discipline(t, f):
    face = face_x("DISCIPLINE", t)
    g = GROUND["DISCIPLINE"]
    if t < DIS_HIT + 0.35:
        pose, pg, i, _ = mine_state("DISCIPLINE", t)
        pick = dict(g=pg)
    else:
        pose0, pg, i, _ = mine_state("DISCIPLINE", DIS_HIT + 0.35)
        xh = pose0["hip"][0]
        pose = S.blend(pose0, S.stand_pose(g, xh, arms="up", t=t), ramp(t, DIS_HIT + 0.35, DIS_HIT + 0.9))
        pick = dict(g=pg) if t < DIS_HIT + 0.5 else None
    win = ramp(t, DIS_HIT + 0.1, DIS_HIT + 1.0)
    color = tuple(lerp(a, b, win * 0.7) for a, b in zip(COL["DISCIPLINE"], (0.92, 0.97, 1.0)))
    return dict(pose=pose, pick=pick, face=face, glow=0.8 + 0.3 * win, color=color, embers=0.8, hits=i)


def st_motivation(t, f):
    g = GROUND["MOTIVATION"]
    tired = ramp(t, 4.0, 9.5)
    if t < MOT_QUIT + 0.15:
        pose, pg, i, face = mine_state("MOTIVATION", min(t, STRIKES["MOTIVATION"][-1] + 0.25),
                                       lean_extra=10 * tired)
        if t > STRIKES["MOTIVATION"][-1] + 0.25:      # pára, ombros a cair
            pose = S.offset(pose, 0, 1.5 * math.sin(t * 3))
        return dict(pose=pose, pick=dict(g=pg), face=face, glow=0.8, embers=1.1 - 0.7 * tired, hits=i)
    pose0, pg, i, face = mine_state("MOTIVATION", STRIKES["MOTIVATION"][-1] + 0.25, lean_extra=10)
    x0 = pose0["hip"][0]
    tw = t - (MOT_QUIT + 0.75)
    xw = x0 - 175 * max(0.0, tw) - 40 * ramp(t, MOT_QUIT + 0.15, MOT_QUIT + 0.75)
    walk = S.mirror(S.walk_pose(g(xw), xw, max(0.0, tw) * 9.0 + 0.5, slump=1.0), xw)
    pose = S.blend(pose0, walk, ramp(t, MOT_QUIT + 0.15, MOT_QUIT + 0.75))
    return dict(pose=pose, pick=None, face=face, glow=0.7, embers=0.3, hits=i, walking=True)


def st_anger(t, f, rnd):
    g = GROUND["ANGER"]
    if t < ANG_BREAK + 0.12:
        pose, pg, i, face = mine_state("ANGER", t)
        if 7.5 < t < 12.6:                             # golpes furiosos: o corpo treme
            pose = S.offset(pose, rnd.uniform(-1, 1), rnd.uniform(-1, 1))
        return dict(pose=pose, pick=dict(g=pg), face=face, glow=0.8, embers=1.4, hits=i)
    pose0, pg, i, face = mine_state("ANGER", ANG_BREAK + 0.12)
    xh = pose0["hip"][0] - 18
    sit = S.sit_pose(g, xh)
    k = ramp(t, ANG_BREAK + 0.3, ANG_BREAK + 0.9)
    shout = ramp(t, ANG_BREAK + 0.6, ANG_BREAK + 0.9)
    if shout > 0:                                       # cabeça para trás a gritar, punhos no ar
        sit = dict(sit)
        sh = math.sin(t * 38) * 2.2
        nk = sit["neck"]
        sit["head"] = S.v_add(nk, S.v_mul(S.dirv(lerp(70, 8, shout)), S.HEAD_R + 3 * S.K))
        for nm, dx in (("L", -10), ("R", 12)):
            sit["elb" + nm] = (nk[0] + dx * S.K, nk[1] - 8 * S.K + sh)
            sit["hand" + nm] = (nk[0] + (dx * 1.3) * S.K, nk[1] - 30 * S.K - sh)
    pose = S.blend(pose0, sit, k)
    if t > ANG_BREAK + 0.9:
        pose = S.offset(pose, rnd.uniform(-1.2, 1.2), rnd.uniform(-1.2, 1.2))
    handle = dict(g=pg, broken=0.4) if t < ANG_BREAK + 0.45 else None
    return dict(pose=pose, pick=handle, face=face, glow=0.85, embers=1.6, hits=i, sitting=True)


def st_obsession(t, f, rnd):
    g = GROUND["OBSESSION"]
    if t < OBS_BREAK + 0.1:
        pose, pg, i, face = mine_state("OBSESSION", t)
        return dict(pose=pose, pick=dict(g=pg), face=face, glow=0.85, embers=1.3, hits=i)
    face = face_x("OBSESSION", t)
    if t < DROP:                                        # fica a olhar para o cabo partido
        pose0, pg, i, _ = mine_state("OBSESSION", OBS_BREAK + 0.1)
        xh = pose0["hip"][0]
        k = ramp(t, OBS_BREAK + 0.1, OBS_BREAK + 0.7)
        a = lerp(S.SWING_HIT, 40, k)
        pose, pg = S.mine_pose(g(xh), xh, a, lean=lerp(LEAN["OBSESSION"] + 8, 18, k))
        tr = 0.6 + 2.2 * ramp(t, 15.4, DROP)
        pose = S.offset(pose, rnd.uniform(-tr, tr), rnd.uniform(-tr, tr))
        return dict(pose=pose, pick=dict(g=pg, broken=0.42), face=face, glow=0.9, embers=1.0 + tr, hits=i,
                    tremble=tr)
    # DROP: cava com as mãos
    ph = (t - DROP) * 4.6
    lean = 32
    reach = math.sin(math.radians(lean)) * S.TORSO + 0.9 * (S.UPPER + S.FORE)
    xh = min(face, GEM_X) - reach
    gy = g(xh)
    chest = gy - 44 * S.K - math.cos(math.radians(lean)) * S.TORSO + 16 * S.K
    pose = S.punch_pose(gy, xh, ph, (face - 1, chest), lean=lean)
    rage = 1.0
    if t >= OBS_THROUGH + 0.3:
        stand = S.stand_pose(g, xh + 12, arms="up", t=t)
        pose = S.blend(S.punch_pose(gy, xh, (OBS_THROUGH + 0.3 - DROP) * 4.6, (face - 1, chest), lean=lean),
                       stand, ramp(t, OBS_THROUGH + 0.3, OBS_THROUGH + 0.9))
        rage = 1 - ramp(t, OBS_THROUGH + 0.3, OBS_THROUGH + 1.2)
    return dict(pose=pose, pick=None, face=face, glow=1.0 + 0.3 * rage, embers=1.5 + 3.5 * rage, hits=-1,
                punching=t < OBS_THROUGH + 0.3, punch_ph=ph, rage=rage)


# ---------- desenho do cenário ----------
def make_lane_bg(i):
    """Rocha escura e quente (estática) para uma faixa."""
    tex = rock_texture(W, int(LH) + 2, 50 + i, base=(30, 21, 19), var=15)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, int(LH) + 2)
    c = cairo.Context(surf)
    c.set_source_surface(tex, 0, 0)
    c.paint()
    lg = cairo.LinearGradient(0, 0, W, 0)                # mais escuro à esquerda
    lg.add_color_stop_rgba(0, 0, 0, 0, 0.55)
    lg.add_color_stop_rgba(0.5, 0, 0, 0, 0.15)
    lg.add_color_stop_rgba(1, 0, 0, 0, 0.30)
    c.set_source(lg)
    c.paint()
    return surf


def face_points(name, face, hits):
    """Contorno recortado da frente de escavação; muda ligeiramente a cada golpe."""
    r = random.Random(NAMES.index(name) * 1000 + hits)
    ce, fl = CEILF[name], GROUND[name]
    y0, y1 = ce(face) + 2, fl(face) + 6
    pts = []
    n = 9
    for k in range(n + 1):
        u = k / n
        y = lerp(y0, y1, u)
        bulge = 14 * math.sin(math.pi * u)               # frente arredondada
        pts.append((face - 18 + bulge + r.uniform(-5, 5), y))
    return pts


def draw_tunnel(ctx, gctx, name, face, hits, col, pulse, t):
    ce, fl = CEILF[name], GROUND[name]
    fx = min(face, W + 60)
    pts = face_points(name, fx, hits)
    ctx.new_path()
    ctx.move_to(-20, ce(-20))
    for x in range(-20, int(fx - 18), 12):
        ctx.line_to(x, ce(x))
    for p in pts:
        ctx.line_to(*p)
    for x in range(int(fx - 18), -21, -12):
        ctx.line_to(x, fl(x) + 6)
    ctx.close_path()
    path = ctx.copy_path()
    ctx.set_source_rgba(0.012, 0.010, 0.012, 0.97)
    ctx.fill()
    # luz quente na frente de escavação (como a referência)
    my = (CEIL + FLOOR) / 2
    rg = cairo.RadialGradient(fx - 10, my, 10, fx - 10, my, 230)
    rg.add_color_stop_rgba(0, 1.0, 0.62, 0.30, 0.16 + 0.06 * pulse)
    rg.add_color_stop_rgba(1, 1.0, 0.62, 0.30, 0)
    ctx.set_source(rg)
    ctx.rectangle(fx - 260, 0, 520, LH)
    ctx.fill()
    # contorno claro do túnel
    ctx.new_path()
    ctx.append_path(path)
    ctx.set_source_rgba(0.70, 0.66, 0.64, 0.55)
    ctx.set_line_width(2.0)
    ctx.stroke()
    gctx.new_path()
    gctx.append_path(path)
    gctx.set_source_rgba(*col, 0.10 + 0.25 * pulse)
    gctx.set_line_width(5)
    gctx.stroke()
    # chão: linha fina com brilho ao ritmo
    ctx.set_source_rgba(0.82, 0.80, 0.80, 0.35 + 0.3 * pulse)
    ctx.set_line_width(1.6)
    ctx.move_to(-20, fl(-20))
    for x in range(-20, int(fx - 18), 8):
        ctx.line_to(x, fl(x))
    ctx.stroke()


def make_gems(i):
    r = random.Random(300 + i)
    gems = [dict(x=GEM_X + 22, y=0.55 * LH, s=20)]
    for _ in range(6):
        gems.append(dict(x=r.uniform(GEM_X + 45, W - 25), y=r.uniform(0.30 * LH, 0.80 * LH), s=r.uniform(11, 22)))
    for gm in gems:
        gm["a"] = r.uniform(-0.35, 0.35)
        gm["ph"] = r.uniform(0, 6.28)
    return gems


def gem_path(ctx, x, y, s, a):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(a)
    pts = [(-0.55, -0.42), (0.55, -0.42), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0)]
    ctx.move_to(pts[0][0] * s, pts[0][1] * s)
    for px, py in pts[1:]:
        ctx.line_to(px * s, py * s)
    ctx.close_path()
    ctx.restore()


def draw_gem(ctx, gctx, x, y, s, a, alpha, glow):
    gem_path(gctx, x, y, s * 1.25, a)
    gctx.set_source_rgba(*ICE, glow)
    gctx.fill()
    gem_path(ctx, x, y, s, a)
    lg = cairo.LinearGradient(x - s, y - s, x + s, y + s)
    lg.add_color_stop_rgba(0, 0.95, 1.0, 1.0, alpha)
    lg.add_color_stop_rgba(0.5, 0.55, 0.85, 1.0, alpha)
    lg.add_color_stop_rgba(1, 0.30, 0.55, 0.95, alpha)
    ctx.set_source(lg)
    ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, alpha * 0.9)
    ctx.set_line_width(1.4)
    ctx.stroke()
    ctx.save()                                           # facetas
    ctx.translate(x, y)
    ctx.rotate(a)
    ctx.set_source_rgba(1, 1, 1, alpha * 0.55)
    ctx.set_line_width(1.0)
    for px, py in ((-1.0, 0.0), (1.0, 0.0)):
        ctx.move_to(px * s, py * s)
        ctx.line_to(-px * 0.0, 1.0 * s)
    ctx.move_to(-1.0 * s, 0)
    ctx.line_to(1.0 * s, 0)
    ctx.move_to(-0.2 * s, -0.42 * s)
    ctx.line_to(-0.35 * s, 0)
    ctx.move_to(0.2 * s, -0.42 * s)
    ctx.line_to(0.35 * s, 0)
    ctx.stroke()
    ctx.restore()


# objetos soltos (picaretas que caem, cabeças que voam): simulação simples com gravidade
class Loose:
    def __init__(self):
        self.items = []

    def add(self, kind, pos, vel, rot, vr, **kw):
        self.items.append(dict(kind=kind, x=pos[0], y=pos[1], vx=vel[0], vy=vel[1], rot=rot, vr=vr, **kw))

    def step(self, dt, g):
        for o in self.items:
            if o.get("rest"):
                continue
            o["vy"] += 1300 * dt
            o["x"] += o["vx"] * dt
            o["y"] += o["vy"] * dt
            o["rot"] += o["vr"] * dt
            gy = g(o["x"]) - 3
            if o["y"] > gy:
                o["y"] = gy
                o["vy"] *= -0.28
                o["vx"] *= 0.5
                o["vr"] *= 0.4
                if abs(o["vy"]) < 40:
                    o["rest"] = True
                    o["rot"] = round(o["rot"] / math.pi) * math.pi if o["kind"] != "head" else o["rot"]

    def draw(self, ctx):
        for o in self.items:
            ctx.save()
            ctx.translate(o["x"], o["y"])
            ctx.rotate(o["rot"])
            if o["kind"] in ("pick", "handle"):
                ln = S.PICK_HANDLE * S.K * (1.0 if o["kind"] == "pick" else o.get("frac", 0.45))
                ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.set_source_rgba(0.62, 0.45, 0.30, 1)
                ctx.set_line_width(3.2 * S.K)
                ctx.move_to(-ln / 2, 0)
                ctx.line_to(ln / 2, 0)
                ctx.stroke()
                if o["kind"] == "pick":
                    S.draw_pick_head(ctx, (ln / 2, 0), (1, 0), (0, 1))
            else:
                S.draw_pick_head(ctx, (0, 0), (1, 0), (0, 1))
            ctx.restore()


THOUGHTS = {
    "ANGER": [(4.6, "THIS IS POINTLESS.", "r"), (9.4, "STUPID ROCK!", "r"), (ANG_BREAK + 0.45, "I'M DONE!", "R")],
    "OBSESSION": [(5.4, "JUST ONE MORE."), (10.2, "JUST ONE MORE."), (DROP + 0.05, "I DON'T STOP.", "R")],
    "DISCIPLINE": [(4.2, "KEEP DIGGING."), (12.6, "SWING. BREATHE."), (19.6, "KEEP DIGGING.")],
    "MOTIVATION": [(0.3, "I'LL FIND IT."), (6.6, "WHERE IS IT?"), (MOT_QUIT, "I QUIT.")],
}


# ---------- render ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="só estes tempos (s), separados por vírgula")
    ap.add_argument("--dump", help="pasta para gravar cada frame renderizado em PNG")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--sheet", default=os.path.join(ROOT, "out", VER + "_frames.png"))
    ap.add_argument("--music", default=MUSIC if os.path.exists(MUSIC) else None)
    args = ap.parse_args()
    ensure_font()

    only = {int(round(float(s) * FPS)) for s in args.frames.split(",")} if args.frames else None
    sheet_f = {int(round(s * FPS)): s for s in [0, 11, 17, 22, 29.5]}
    sheet_imgs = {}

    if args.music:
        sync = BeatSync.from_audio(args.music, DROP, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
        print(f"música: BPM {sync.bpm}, drop no segundo {MUSIC_DROP} -> começar no segundo {sync.offset:.2f}")
    else:
        sync = BeatSync.grid(MUSIC_BPM, DROP)

    title1 = make_title([("WHO REACHES THE ", (0.80, 0.80, 0.80), False), ("DIAMONDS?", GOLD, True)], LANE_TOP)
    title2 = make_title([("WHICH ONE ARE ", (0.80, 0.80, 0.80), False), ("YOU?", GOLD, True)], LANE_TOP)
    bgs = [make_lane_bg(i) for i in range(4)]
    gems = [make_gems(i) for i in range(4)]

    rnd = random.Random(7)
    trnd = random.Random(8)
    parts = [Particles(100 + i) for i in range(4)]
    loose = [Loose() for _ in range(4)]
    heads = {n: [] for n in NAMES}
    last_hits = {n: -1 for n in NAMES}
    sr = random.Random(42)
    sparkles = [dict(x=sr.uniform(-420, 420), y=sr.uniform(0.1, 0.95), s=sr.uniform(4, 11),
                     ph=sr.uniform(0, 6.28), v=sr.uniform(8, 25), gem=sr.random() < 0.45) for _ in range(46)]

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(final)
    writer = None if only else Writer(args.out)
    dt = 1 / FPS
    prev_punch = 0.0

    for f in range(NF):
        t = f / FPS
        states = [st_anger(t, f, rnd), st_obsession(t, f, rnd), st_discipline(t, f), st_motivation(t, f)]
        for n, st in zip(NAMES, states):
            heads[n].append(st["pose"]["head"])
        pulse = sync.pulse(t)
        quiet = ramp(t, 13.0, 13.6) * (1 - ramp(t, DROP - 0.05, DROP))
        pulse *= (1 - 0.8 * quiet)

        # --- partículas e objetos (avançam sempre)
        for i, s in enumerate(states):
            Pt, name, g = parts[i], NAMES[i], GROUND[NAMES[i]]
            col = COL[name]
            ne = s["embers"]
            n = int(ne) + (1 if rnd.random() < ne - int(ne) else 0)
            for _ in range(n):
                px, py = S.limb_point(s["pose"], rnd.random(), rnd.random())
                Pt.emit(px, py, 1, vx=(-50, 25), vy=(-70, -10), life=(0.45, 1.0), size=(1.2, 2.4),
                        color=col, g=-30, kind="ember")
            if s["hits"] > last_hits[name] and s.get("pick") and s["pick"].get("broken") is None:
                tip = s["pick"]["g"]["tip"]
                big = 1.6 if name == "ANGER" else 1.0
                Pt.emit(tip[0], tip[1], int(7 * big), vx=(-260 * big, -30), vy=(-260, 40), size=(2, 4.6),
                        color=(0.55, 0.45, 0.40), kind="rock", life=(1.2, 2.6), g=900)
                Pt.emit(tip[0], tip[1], 6, vx=(-120, 30), vy=(-90, 20), size=(1.2, 3.0), life=(0.4, 0.9))
                if rnd.random() < (0.9 if name == "ANGER" else 0.45):
                    Pt.emit(tip[0], tip[1], 8, vx=(-220, 60), vy=(-220, 60), life=(0.15, 0.4), size=(1.2, 2.2),
                            color=(1.0, 0.78, 0.45), g=300, kind="spark")
            last_hits[name] = max(last_hits[name], s["hits"])
            if name == "OBSESSION" and s.get("punching"):
                ph = s["punch_ph"]
                for hand in ("handL", "handR"):           # mãos em brasa
                    hx, hy = s["pose"][hand]
                    Pt.emit(hx, hy, 2, vx=(-70, 40), vy=(-90, -10), life=(0.3, 0.8), size=(1.5, 3.0),
                            color=(1.0, 0.55, 0.12), g=-40, kind="ember")
                if math.floor(ph * 2) != math.floor(prev_punch * 2):   # cada soco na rocha
                    fx = s["face"]
                    y = s["pose"]["handR"][1]
                    Pt.emit(fx - 6, y, 10, vx=(-420, -60), vy=(-360, 60), size=(2.2, 5.5),
                            color=(0.58, 0.47, 0.42), kind="rock", life=(1.0, 2.2), g=1000)
                    Pt.emit(fx - 6, y, 8, vx=(-260, 60), vy=(-260, 120), life=(0.15, 0.45), size=(1.4, 2.6),
                            color=(1.0, 0.55, 0.18), g=400, kind="spark")
                    Pt.emit(fx - 6, y, 5, vx=(-160, 20), vy=(-120, 40), size=(1.5, 3.4), life=(0.4, 1.0))
                prev_punch = ph
            # eventos
            if name == "ANGER" and abs(t - ANG_BREAK) < dt / 2:
                pg = s["pick"]["g"]
                loose[i].add("head", pg["end"], (-260, -520), math.atan2(pg["u"][1], pg["u"][0]), -14)
                Pt.emit(pg["end"][0], pg["end"][1], 30, vx=(-300, 200), vy=(-320, 80), life=(0.2, 0.6),
                        size=(1.4, 2.8), color=(1, 0.6, 0.3), g=400, kind="spark")
            if name == "ANGER" and abs(t - (ANG_BREAK + 0.45)) < dt / 2:
                h = states[i]["pose"]["handR"]
                loose[i].add("handle", h, (-150, -200), 0.4, -8, frac=0.4)
            if name == "OBSESSION" and abs(t - OBS_BREAK) < dt / 2:
                pg = s["pick"]["g"]
                loose[i].add("head", pg["end"], (60, -380), math.atan2(pg["u"][1], pg["u"][0]), 11)
                Pt.emit(pg["end"][0], pg["end"][1], 30, vx=(-200, 200), vy=(-300, 80), life=(0.2, 0.6),
                        size=(1.4, 2.8), color=(0.85, 0.6, 1.0), g=400, kind="spark")
            if name == "OBSESSION" and abs(t - DROP) < dt / 2:
                h = s["pose"]["handR"]
                loose[i].add("handle", (h[0] - 20, h[1]), (-240, -260), 0.3, -10, frac=0.42)
                Pt.emit(s["face"] - 10, (CEIL + FLOOR) / 2, 80, vx=(-500, 120), vy=(-420, 200), life=(0.3, 0.9),
                        size=(1.6, 3.4), color=(1, 0.55, 0.2), g=500, kind="spark")
            if name == "MOTIVATION" and abs(t - (MOT_QUIT + 0.15)) < dt / 2:
                pg = st_motivation(MOT_QUIT, f)["pick"]["g"]
                mid = S.v_add(pg["hand"], S.v_mul(pg["u"], S.PICK_HANDLE * S.K * 0.5))
                loose[i].add("pick", mid, (20, -60), math.atan2(pg["u"][1], pg["u"][0]), 3)
            if name in THROUGH and abs(t - THROUGH[name]) < dt / 2:   # a rocha rebenta
                for k in range(90):
                    x = GEM_X + rnd.uniform(-10, 190)
                    y = rnd.uniform(CEIL, FLOOR)
                    Pt.emit(x, y, 1, vx=(-120, 520), vy=(-420, 80), size=(3, 9), life=(1.0, 2.2),
                            color=(0.62, 0.55, 0.52), kind="rock", g=900)
                Pt.emit(GEM_X, (CEIL + FLOOR) / 2, 90, vx=(-420, 520), vy=(-420, 300), life=(0.4, 1.2),
                        size=(1.6, 3.4), color=ICE, g=120, kind="spark")
            if s.get("walking") and rnd.random() < 0.3:
                fx = s["pose"]["footL"]
                Pt.emit(fx[0], fx[1] - 2, 1, vx=(10, 60), vy=(-40, -10), size=(1.2, 2.4))
            Pt.step(dt, g)
            loose[i].step(dt, g)

        if only is not None and f not in only:
            continue

        # --- fundo e título
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        gctx.set_operator(cairo.OPERATOR_CLEAR)
        gctx.paint()
        gctx.set_operator(cairo.OPERATOR_OVER)
        sw = ramp(t, 28.1, 28.3)
        if sw < 1:
            ctx.set_source_surface(title1, 0, 0)
            ctx.paint_with_alpha(1 - sw)
        if sw > 0:
            pop = 1 + 0.06 * (1 - ramp(t, 28.2, 28.55))
            ctx.save()
            ctx.translate(W / 2, 180)
            ctx.scale(pop, pop)
            ctx.translate(-W / 2, -180)
            ctx.set_source_surface(title2, 0, 0)
            ctx.paint_with_alpha(sw)
            ctx.restore()
        draw_text(ctx, HANDLE, 30, 247, 20, (0.88, 0.88, 0.9, 0.55), 1.5)

        for i, s in enumerate(states):
            name = NAMES[i]
            g = GROUND[name]
            top = LANE_TOP + i * LH
            for c in (ctx, gctx):
                c.save()
                c.translate(0, top)
                c.rectangle(0, 0, W, LH)
                c.clip()
            lp = pulse if (t < DROP or name == "OBSESSION") else 0.0   # pulsação desta faixa
            shake = (0.0, 0.0)
            k = 0.0
            if name == "OBSESSION" and DROP <= t < OBS_THROUGH + 0.6:
                k = 2.0 + 7 * pulse
            if 15.0 <= t < DROP:
                k = max(k, 0.8 + 1.2 * ramp(t, 15.0, DROP))            # tremor leve antes do drop
            if name in THROUGH and THROUGH[name] <= t < THROUGH[name] + 0.5:
                k = max(k, 10 * (1 - ramp(t, THROUGH[name], THROUGH[name] + 0.5)))
            if k:
                shake = (trnd.uniform(-k, k), trnd.uniform(-k * 0.7, k * 0.7))
            lz = 1 + (0.03 if t < DROP else 0.09) * lp    # todas até ao drop; depois só a Obsession
            for c in (ctx, gctx):
                c.save()
                c.translate(*shake)
                if lz != 1.0:
                    c.translate(W * 0.55, LH * 0.55)
                    c.scale(lz, lz)
                    c.translate(-W * 0.55, -LH * 0.55)

            ctx.set_source_surface(bgs[i], 0, 0)
            ctx.paint()
            col = COL[name]
            # diamantes escondidos (o espectador vê-os, eles não)
            th = THROUGH.get(name)
            lit = ramp(t, th, th + 0.4) if th else 0.0
            irony = 0.0
            if name == "MOTIVATION":
                irony = ramp(t, 9.8, 10.6) * (1 - 0.5 * ramp(t, 14, 16))   # brilham mais quando ela desiste
            for j, gm in enumerate(gems[i]):
                tw = 0.5 + 0.5 * math.sin(t * 2.4 + gm["ph"])
                a = 0.42 + 0.22 * tw + 0.35 * irony + 0.6 * lit
                gl = 0.20 + 0.25 * tw + 0.25 * lp + 0.4 * irony + 0.8 * lit
                fy = -4 * lit * math.sin(t * 2 + gm["ph"])
                draw_gem(ctx, gctx, gm["x"], gm["y"] + fy, gm["s"] * (1 + 0.15 * lit), gm["a"], min(1, a), min(1, gl))
                if math.sin(t * 1.7 + gm["ph"] * 3) > 0.93 - 0.3 * irony:
                    twinkle(ctx, gm["x"] + gm["s"] * 0.4, gm["y"] - gm["s"] * 0.3, gm["s"] * 0.7,
                            (0.85, 0.95, 1.0, 0.9))
            draw_tunnel(ctx, gctx, name, s["face"], max(0, s["hits"]), col, lp, t)
            if lit > 0:                                           # diamantes à vista por cima do túnel aberto
                for gm in gems[i]:
                    if s["face"] - 18 > gm["x"] - gm["s"]:
                        fy = -4 * math.sin(t * 2 + gm["ph"])
                        draw_gem(ctx, gctx, gm["x"], gm["y"] + fy, gm["s"] * 1.15, gm["a"], 1.0, 1.0)

            # Obsession em fúria: halo vermelho/dourado
            if name == "OBSESSION" and t >= DROP and s.get("rage", 0) > 0:
                hx, hy = s["pose"]["neck"]
                a = (0.22 + 0.16 * pulse) * s["rage"]
                rg = cairo.RadialGradient(hx, hy, 10, hx, hy, 260)
                rg.add_color_stop_rgba(0, 1.0, 0.35, 0.08, a)
                rg.add_color_stop_rgba(1, 1.0, 0.35, 0.08, 0)
                ctx.set_source(rg)
                ctx.paint()

            loose[i].draw(ctx)
            parts[i].draw(ctx, gctx)
            if s["pick"] is not None:
                S.draw_pickaxe(ctx, s["pick"]["g"], broken=s["pick"].get("broken"))
            color = s.get("color", col)
            S.draw_figure(ctx, s["pose"], color=color, glow=(*col, s["glow"]), gctx=gctx)
            if name == "OBSESSION" and t >= DROP and s.get("rage", 0) > 0:   # braços em brasa
                r_ = s["rage"]
                for c, wdt, rgba in ((gctx, 11 * S.K, (1.0, 0.45, 0.08, 0.95 * r_)),
                                     (ctx, 4.2 * S.K, (1.0, 0.62, 0.22, r_)),
                                     (ctx, 1.8 * S.K, (1.0, 0.92, 0.65, r_))):
                    c.set_line_cap(cairo.LINE_CAP_ROUND)
                    c.set_source_rgba(*rgba)
                    c.set_line_width(wdt)
                    for sd in ("L", "R"):
                        c.move_to(*s["pose"]["neck"])
                        c.line_to(*s["pose"]["elb" + sd])
                        c.line_to(*s["pose"]["hand" + sd])
                    c.stroke()

            # luz branca/azulada ao romper a rocha
            if th and t >= th:
                Lt = ramp(t, th, th + 1.3)
                big = 1.0 if name == "OBSESSION" else 0.75
                cx, cy = GEM_X + 120, (CEIL + FLOOR) / 2
                R_ = (140 + 700 * Lt) * big
                rad = cairo.RadialGradient(cx, cy, 0, cx, cy, R_)
                rad.add_color_stop_rgba(0, 0.95, 0.98, 1.0, 0.8 * Lt)
                rad.add_color_stop_rgba(0.12, 0.72, 0.88, 1.0, 0.55 * Lt)
                rad.add_color_stop_rgba(0.5, 0.35, 0.55, 0.95, 0.20 * Lt)
                rad.add_color_stop_rgba(1, 0.2, 0.3, 0.7, 0)
                ctx.set_source(rad)
                ctx.paint()
                for sp in sparkles:
                    x = cx + sp["x"] + 10 * math.sin(t * 0.8 + sp["ph"])
                    y = ((sp["y"] * LH - sp["v"] * (t - th)) % (LH * 1.05))
                    tw = 0.5 + 0.5 * math.sin(t * 4 + sp["ph"] * 3)
                    vis = clamp((R_ - math.hypot(x - cx, y - cy)) / 150)
                    if vis > 0:
                        if sp["gem"]:
                            draw_gem(ctx, gctx, x, y, sp["s"] * 0.9, sp["ph"] * 0.1 - 0.3, (0.6 + 0.4 * tw) * vis,
                                     0.6 * vis)
                        else:
                            twinkle(ctx, x, y, sp["s"] * (0.6 + 0.5 * tw), (0.75, 0.88, 1.0, (0.35 + 0.65 * tw) * vis))
                wc = tuple(lerp(a, 1.0, 0.55) for a in col)
                S.draw_figure(ctx, s["pose"], color=wc, glow=(*col, 1.0 * Lt), gctx=gctx, alpha=Lt, width=4.4 * S.K)

            draw_thoughts(ctx, gctx, THOUGHTS[name], t, f, heads[name], g, trnd, FPS, col=col, pulse=lp)
            for c in (ctx, gctx):
                c.restore()

            # flashes
            fl = 0.0
            if name == "OBSESSION" and t >= DROP:
                fl = math.exp(-(t - DROP) / 0.12) * 0.7
            if th and t >= th:
                fl = max(fl, math.exp(-(t - th) / 0.16) * (0.85 if name == "OBSESSION" else 0.6))
            if fl > 0.01:
                ctx.set_source_rgba(0.95, 0.97, 1.0, fl)
                ctx.paint()

            dim = 0.0
            if name in ("DISCIPLINE", "MOTIVATION") and 13.0 <= t < DROP:
                dim = 0.45 * ramp(t, 13.4, 14.2)
            if name in ("ANGER", "MOTIVATION"):
                dim = max(dim, 0.45 * ramp(t, OBS_THROUGH + 0.2, OBS_THROUGH + 1.0))
            if name == "DISCIPLINE" and t > OBS_THROUGH:
                dim = max(dim, 0.25 * ramp(t, OBS_THROUGH + 0.2, OBS_THROUGH + 1.0) * (1 - ramp(t, DIS_HIT - 0.4, DIS_HIT)))
            if name == "OBSESSION" and t > DIS_HIT:
                dim = max(dim, 0.0)
            if dim > 0:
                ctx.set_source_rgba(0, 0, 0, dim)
                ctx.paint()
                gctx.set_operator(cairo.OPERATOR_DEST_OUT)
                gctx.set_source_rgba(0, 0, 0, dim)
                gctx.paint()
                gctx.set_operator(cairo.OPERATOR_OVER)

            if lp > 0:                                    # halo da cor a bater em cada batida
                a = (0.09 if t < DROP else 0.24) * lp
                for c, al in ((ctx, a), (gctx, a * 2.2)):
                    lg = cairo.LinearGradient(0, 0, 0, LH)
                    lg.add_color_stop_rgba(0, *col, al)
                    lg.add_color_stop_rgba(0.25, *col, 0)
                    lg.add_color_stop_rgba(0.75, *col, 0)
                    lg.add_color_stop_rgba(1, *col, al)
                    c.set_source(lg)
                    c.paint()
            draw_label(ctx, name)
            for c in (ctx, gctx):
                c.restore()

        add_glow(surf, glow, scale=2, radius=5, gain=1.1 + (0.7 if t < DROP else 0.3) * pulse)

        for i in range(5):                                       # divisórias vermelhas
            y = LANE_TOP + i * LH
            obs = i in (1, 2)
            if t >= DROP and obs:                         # depois do drop: só as bordas da Obsession, fortes
                oc, k = COL["OBSESSION"], 0.35 + 0.65 * pulse
                ctx.set_source_rgba(lerp(0.42, oc[0], k), lerp(0.07, oc[1], k), lerp(0.07, oc[2], k), 0.95)
                ctx.set_line_width(2 + 3.5 * pulse)
            elif t < DROP:                                # até ao drop: todas a pulsar, mais suave
                ctx.set_source_rgba(min(1, 0.42 + 0.35 * pulse), 0.07 + 0.04 * pulse, 0.07, 0.95)
                ctx.set_line_width(2 + 1.5 * pulse)
            else:
                ctx.set_source_rgba(0.42, 0.07, 0.07, 0.95)
                ctx.set_line_width(2)
            ctx.move_to(0, y)
            ctx.line_to(W, y)
            ctx.stroke()

        z = 1 + (0.006 if t < DROP else 0.0) * pulse    # depois do drop a pulsação é só da Obsession
        fctx.set_source_rgb(0, 0, 0)
        fctx.paint()
        fctx.save()
        fctx.translate(W / 2, H * 0.45)
        fctx.scale(z, z)
        fctx.translate(-W / 2, -H * 0.45)
        fctx.set_source_surface(surf, 0, 0)
        fctx.paint()
        fctx.restore()

        if writer:
            writer.write(final)
        if args.dump:
            os.makedirs(args.dump, exist_ok=True)
            final.write_to_png(os.path.join(args.dump, f"t{t:05.2f}.png"))
        if f in sheet_f and not only:
            p = os.path.join(os.path.dirname(args.sheet), f"_f{f:03d}.png")
            final.write_to_png(p)
            sheet_imgs[sheet_f[f]] = p
        if f % 90 == 0:
            print(f"{t:5.1f}s", flush=True)

    if writer:
        writer.close()
        if args.music and sync.offset is not None:
            prev = args.out.replace(".mp4", "_preview_musica.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-ss", f"{sync.offset:.3f}",
                            "-i", args.music, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                            "-b:a", "192k", "-shortest", prev], check=True)
            print("pré-visualização com música:", prev)
    if sheet_imgs:
        make_sheet(sheet_imgs, args.sheet)


def make_sheet(imgs, path):
    from PIL import Image, ImageDraw, ImageFont
    keys = sorted(imgs)
    tw, th = 360, 640
    sheet = Image.new("RGB", (tw * len(keys) + 10 * (len(keys) + 1), th + 60), (20, 20, 20))
    font = ImageFont.truetype(os.path.expanduser("~/.fonts/Oswald-Bold.ttf"), 30)
    d = ImageDraw.Draw(sheet)
    for j, k in enumerate(keys):
        im = Image.open(imgs[k]).convert("RGB").resize((tw, th), Image.LANCZOS)
        x = 10 + j * (tw + 10)
        sheet.paste(im, (x, 50))
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


if __name__ == "__main__":
    main()
