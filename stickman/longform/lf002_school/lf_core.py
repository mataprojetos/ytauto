"""LF002 · núcleo comum: formato 16:9 (1920×1080, 30 fps), bonecos com idade, legendas, nome no canto,
registo de articulações para o `--check`, tiras de frames e folha de storyboard.

Cada capítulo (`capNN.py`) define, em tempo LOCAL do capítulo (0 = início do capítulo):
    DUR            duração do capítulo
    VO_AT          instante em que começa a voz (voz/capNN.wav)
    SHOTS          [(t0, t1, fn(t) -> cairo.ImageSurface, "rótulo")]
    KEYS           [(n.º, t, "descrição")] frames-chave do storyboard
"""
import json
import math
import os
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from lib2 import r3d, dress as D, sets as S, topdown as td   # noqa: E402,F401
from lib2.anim import (norm_pose, pmix, PoseTrack, Curve, CamTrack as _CamTrack, Walk, stand,   # noqa: E402,F401
                       shoulder, hang, swing, with_, clamp, ease, ramp, lerpv)
from lib2.r3d import v                                      # noqa: E402

W, H, FPS = 1920, 1080, 30
PI = math.pi
LINE = S.LINE
OUT = os.path.join(HERE, "out")

# ---------------------------------------------------------------- personagens (cores fixas em todas as idades)
ETHAN_C = D.BLUE                 # entra em medicina
RYAN_C = D.RED                   # rejeitado; cria o hospital
NAME_COL = {"ETHAN": (0.36, 0.62, 1.0), "RYAN": (1.0, 0.36, 0.34)}

# guarda-roupa dos 16 anos (cap. 1)
ETHAN_16 = dict(top=ETHAN_C, sleeve="short", pants=D.JEANS, shoes=D.SNEAK)
ETHAN_16_BAG = dict(ETHAN_16, backpack=(0.10, 0.27, 0.60))
RYAN_16 = dict(top=RYAN_C, sleeve="long", pants=(0.22, 0.22, 0.26), shoes=D.SNEAK, hood=RYAN_C)
RYAN_16_BAG = dict(RYAN_16, backpack=(0.20, 0.20, 0.22))
EXTRA_COLS = [(0.62, 0.63, 0.66), (0.55, 0.60, 0.52), (0.70, 0.62, 0.50), (0.50, 0.52, 0.62), (0.74, 0.70, 0.64)]


def extra(i, pants=(0.36, 0.38, 0.44)):
    return dict(top=EXTRA_COLS[i % len(EXTRA_COLS)], sleeve="long" if i % 2 else "short", pants=pants, shoes=D.SHOE)


def look(pos, tgt, fov=40.0, roll=0.0):
    return S.look(pos, tgt, fov=fov, W=W, Hs=H, roll=roll)


def CamTrack(keys):
    return _CamTrack(keys, Hs=H, W=W)


def new_surface(w=W, h=H):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


# ---------------------------------------------------------------- bonecos (idade + registo para o --check)
CHECK = None
CUR_T = [0.0]


def blink(name, t):
    off = (sum(map(ord, name)) * 0.37) % 3.1
    return ((t + off) % 3.4) < 0.09


def solve(pose, age="adult"):
    with D.age(age):
        return D.solve(norm_pose(pose))


def hip(age="adult", h=0.905):
    """Altura da bacia de pé para a idade (pernas mais curtas)."""
    return h * D.AGES[age][0]


def fig(ctx, cam, name, pose, outfit, age="adult", eyes="open", look=None, only=None, before=None):
    pose = norm_pose(pose)
    e = eyes
    if e == "open" and blink(name, CUR_T[0]):
        e = "closed"
    with D.age(age):
        J = D.solve(pose)
        D.draw(ctx, cam, J, outfit, eyes_state=e, look=look, only=only, before_hands=before)
    if CHECK is not None and only in (None, "legs"):
        err = max(float(np.linalg.norm(J["ankL"] - pose["footL"])), float(np.linalg.norm(J["ankR"] - pose["footR"])))
        CHECK.setdefault(name, []).append((CUR_T[0], {k: J[k].copy() for k in
                                           ("pel", "head", "handL", "handR", "ankL", "ankR", "kneeL", "kneeR",
                                            "elbL", "elbR")}, err))
    return J


def walk_pose(wk, t, age="adult", **kw):
    """Pose da `Walk` para a idade: bacia descida na proporção das pernas (os pés ficam onde pisam)."""
    q = wk.pose(t, **kw)
    s = D.AGES[age][0]
    if s != 1.0:
        q = dict(q)
        p = np.array(q["pel"], float)
        drop = p[1] * (1 - s) + r3d.TORSO * (1 - s)
        p[1] *= s
        q["pel"] = p
        for k in ("handL", "handR"):                       # mãos descem com os ombros
            hnd = np.array(q[k], float)
            q[k] = hnd - v(0, drop, 0)
    return q


def shadow_at(ctx, cam, x, z, r=0.30, a=0.30):
    r3d.shadow(ctx, cam, v(x, 0.0, z), r, a)


def sit(x, z, yaw, seat=0.46, lean=0.12, head=0.12, knee=0.48, spread=0.13, foot_y=0.07):
    """Sentado numa superfície à altura `seat` (pés em foot_y; num parapeito, pés pendurados)."""
    f, r = r3d.basis(yaw)
    pel = v(x, seat + 0.10, z)
    p = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=head)
    for side, sg in (("R", 1), ("L", -1)):
        ft = pel + f * knee + r * (spread * sg)
        ft[1] = foot_y
        p["foot" + side] = ft
        p["knee_t" + side] = pel + f * 0.45 + r * ((spread + 0.02) * sg) + v(0, 0.25, 0)
        p["hand" + side] = pel + f * 0.30 + r * (0.17 * sg) + v(0, 0.10, 0)
    return p


# ---------------------------------------------------------------- texto no ecrã
def _text_path(ctx, txt, size, font="Inter Display", weight=cairo.FONT_WEIGHT_BOLD):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    return ctx.text_extents(txt)


def name_tag(ctx, name, a=1.0, side="L"):
    """Nome da personagem num canto superior (planos com uma só personagem)."""
    if a <= 0:
        return
    col = NAME_COL[name]
    ctx.save()
    ctx.select_font_face("Inter Display Black", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    size = 40
    ctx.set_font_size(size)
    sp = 6
    widths = [ctx.text_extents(ch).x_advance for ch in name]
    tw = sum(widths) + sp * (len(name) - 1)
    x0 = 72 if side == "L" else W - 72 - tw
    y0 = 92
    # barra fina da cor da personagem por baixo
    ctx.rectangle(x0, y0 + 14, min(tw, 70), 5)
    ctx.set_source_rgba(*col, a)
    ctx.fill()
    x = x0
    for ch, wch in zip(name, widths):
        ctx.move_to(x, y0)
        ctx.text_path(ch)
        x += wch + sp
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(7)
    ctx.set_source_rgba(0.02, 0.02, 0.03, 0.55 * a)
    ctx.stroke_preserve()
    ctx.set_source_rgba(*col, a)
    ctx.fill()
    ctx.restore()


def wrap(ctx, txt, maxw):
    words, lines, cur = txt.split(), [], ""
    for wd in words:
        t2 = (cur + " " + wd).strip()
        if cur and ctx.text_extents(t2).x_advance > maxw:
            lines.append(cur)
            cur = wd
        else:
            cur = t2
    lines.append(cur)
    return lines


def subtitle(ctx, txt, a=1.0):
    """Legenda em inglês, em baixo ao centro: Inter Display SemiBold branca, contorno escuro suave."""
    if a <= 0 or not txt:
        return
    ctx.save()
    ctx.select_font_face("Inter Display SemiBold", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    size = 46
    ctx.set_font_size(size)
    lines = wrap(ctx, txt, 1380)
    lh = size * 1.22
    y = H - 82 - lh * (len(lines) - 1)
    for ln in lines:
        e = ctx.text_extents(ln)
        x = (W - e.x_advance) / 2
        ctx.new_path()
        ctx.move_to(x, y)
        ctx.text_path(ln)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for lw, al in ((12, 0.22), (7, 0.75)):
            ctx.set_line_width(lw)
            ctx.set_source_rgba(0.02, 0.02, 0.03, al * a)
            ctx.stroke_preserve()
        ctx.new_path()
        # palavra a palavra: os nomes na cor da personagem (Ethan azul, Ryan vermelho), o resto branco
        xw = x
        for i, word in enumerate(ln.split(" ")):
            piece = word if i == 0 else " " + word
            core = "".join(ch for ch in word if ch.isalpha() or ch == "'").split("'")[0].upper()
            col = NAME_COL.get(core, (0.98, 0.98, 0.96))
            ctx.move_to(xw, y)
            ctx.text_path(piece)
            ctx.set_source_rgba(*col, a)
            ctx.fill()
            xw += ctx.text_extents(piece).x_advance
        y += lh
    ctx.restore()


def card(ctx, txt, a=1.0, size=64, spacing=14, y=None):
    """Cartão de texto centrado (ex.: 12 YEARS EARLIER) em letras finas espaçadas."""
    ctx.save()
    ctx.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    widths = [ctx.text_extents(ch).x_advance for ch in txt]
    tw = sum(widths) + spacing * (len(txt) - 1)
    x = (W - tw) / 2
    y = H / 2 + size * 0.35 if y is None else y
    for ch, wch in zip(txt, widths):
        ctx.move_to(x, y)
        ctx.text_path(ch)
        x += wch + spacing
    ctx.set_source_rgba(0.95, 0.95, 0.93, a)
    ctx.fill()
    ctx.restore()


# ---------------------------------------------------------------- voz e legendas
def load_vo(cap):
    p = os.path.join(HERE, "voz", f"cap{cap:02d}.json")
    if not os.path.exists(p):
        return dict(dur=0.0, lines=[])
    return json.load(open(p))


def subs_at(vo, t_vo):
    for ln in vo["lines"]:
        for s in ln["subs"]:
            if s["t0"] - 0.05 <= t_vo < s["t1"] + 0.25:
                return s["text"]
    return None


# ---------------------------------------------------------------- tiras e folha
def strip(render, t0, t1, path, step=1, cols=8, tw=300):
    from PIL import Image, ImageDraw
    fr = list(range(int(round(t0 * FPS)), int(round(t1 * FPS)) + 1, step))
    th = int(tw * H / W)
    rows = math.ceil(len(fr) / cols)
    Sh = Image.new("RGB", (cols * (tw + 4) + 4, rows * (th + 18) + 4), (18, 18, 18))
    d = ImageDraw.Draw(Sh)
    for i, f in enumerate(fr):
        a = np.ndarray((H, W, 4), np.uint8, render(f / FPS).get_data())[..., [2, 1, 0]].copy()
        im = Image.fromarray(a).resize((tw, th), Image.LANCZOS)
        x, y = 4 + (i % cols) * (tw + 4), 4 + (i // cols) * (th + 18)
        Sh.paste(im, (x, y + 16))
        d.text((x, y + 2), f"{f / FPS:.2f}", fill=(230, 230, 230))
    Sh.save(path)
    print("tira:", path)


def fmt_t(t):
    return f"{int(t) // 60}:{t % 60:05.2f}"


def sheet(frames, title="", cols=3):
    """frames = [(n.º, tempo global, rótulo, surface)] -> folha numerada com o tempo."""
    n = len(frames)
    rows = math.ceil(n / cols)
    tw, th = 620, 349
    pad, head, top = 18, 58, 70
    sw, sh = cols * (tw + pad) + pad, top + rows * (th + head + pad) + pad
    surf, ctx = new_surface(sw, sh)
    ctx.set_source_rgb(0.08, 0.08, 0.09)
    ctx.paint()
    ctx.select_font_face("Inter Display Black")
    ctx.set_font_size(30)
    ctx.set_source_rgb(0.95, 0.95, 0.95)
    ctx.move_to(pad, 46)
    ctx.show_text(title)
    for i, (num, t, label, s) in enumerate(frames):
        cx, cy = pad + (i % cols) * (tw + pad), top + (i // cols) * (th + head + pad)
        ctx.save()
        ctx.translate(cx, cy + head)
        ctx.scale(tw / W, th / H)
        ctx.set_source_surface(s, 0, 0)
        ctx.paint()
        ctx.restore()
        ctx.select_font_face("Inter Display Black")
        ctx.set_font_size(24)
        ctx.set_source_rgb(1, 0.85, 0.3)
        ctx.move_to(cx, cy + 24)
        ctx.show_text(num)
        ctx.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(17)
        ctx.set_source_rgb(0.75, 0.85, 1.0)
        ctx.move_to(cx + 58, cy + 22)
        ctx.show_text(fmt_t(t))
        ctx.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(15)
        ctx.set_source_rgb(0.9, 0.9, 0.9)
        lines = wrap(ctx, label, tw - 60)
        lines = wrap(ctx, label, tw - 150)
        for li, txt in enumerate(lines[:2]):
            ctx.move_to(cx + 150, cy + 22 + 20 * li)
            ctx.show_text(txt)
    return surf


# ---------------------------------------------------------------- sentado numa cadeira (sem atravessar a cadeira)
def chair_parts(ctx, cam, x, z, yaw, col=(0.35, 0.36, 0.40), seat=0.46, part="base", lw=1.4):
    """Cadeira em (x, z) virada para yaw (qualquer ângulo): part="base" = pernas + assento, "back" = encosto."""
    r, u, f = S.rot_y(yaw)
    if part == "base":
        legs = []
        for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            p = v(x, 0, z) + r * (0.19 * sx) + f * (0.19 * sz)
            legs.append((cam.depth(p), p))
        for _, p in sorted(legs, key=lambda it: -it[0]):
            S.obox(ctx, cam, p + v(0, (seat - 0.04) / 2, 0), (r, u, f), (0.018, (seat - 0.04) / 2, 0.018),
                   S.mul(col, 0.8), lw=lw)
        S.obox(ctx, cam, v(x, seat - 0.02, z), (r, u, f), (0.22, 0.025, 0.22), col, lw=lw)
    else:
        bc = v(x, seat + 0.25, z) - f * 0.20
        for sx in (-1, 1):                                       # montantes do encosto
            S.obox(ctx, cam, v(x, seat + 0.12, z) - f * 0.20 + r * (0.19 * sx), (r, u, f), (0.018, 0.14, 0.018),
                   S.mul(col, 0.8), lw=lw)
        S.obox(ctx, cam, bc, (r, u, f), (0.21, 0.16, 0.02), col, lw=lw)


def seated_person(ctx, cam, name, x, z, yaw, outfit, age="adult", chair_col=(0.35, 0.36, 0.40), seat=0.46,
                  eyes="open", look=None, pose_fn=None, chair=True, **kw):
    """Pessoa sentada numa cadeira: a bacia em cima do assento (um pouco à frente do centro), as costas junto ao
    encosto; o encosto desenha-se antes da pessoa se estiver atrás dela (vista da câmara) e depois se estiver à
    frente. pose_fn(q) altera a pose (mãos, cabeça). Devolve as articulações."""
    f, _ = r3d.basis(yaw)
    q = sit(x + f[0] * 0.04, z + f[2] * 0.04, yaw, seat=seat, **kw)
    if pose_fn:
        q = pose_fn(q) or q
    back_c = v(x, seat + 0.25, z) - f * 0.20
    # o encosto só tapa a pessoa se a câmara estiver ATRÁS da cadeira (teste pelo plano do encosto; comparar
    # profundidades falhava com a câmara de lado, quando encosto e bacia ficam à mesma distância)
    back_in_front = float(np.dot(cam.pos - back_c, f)) < 0
    if chair:
        chair_parts(ctx, cam, x, z, yaw, chair_col, seat, "base")
        if not back_in_front:
            chair_parts(ctx, cam, x, z, yaw, chair_col, seat, "back")
    J = fig(ctx, cam, name, q, outfit, age, eyes=eyes, look=look)
    if chair and back_in_front:
        chair_parts(ctx, cam, x, z, yaw, chair_col, seat, "back")
    return J
