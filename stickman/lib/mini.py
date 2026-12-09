"""Estilo MINIMALISTA (#013 lessons): fundo preto puro, bonecos brancos simples (cabeça redonda, traço grosso),
frase curta em letra fina por cima. Poses por ângulos + IK de 2 ossos para mãos a agarrar pontos do mundo.

Ângulos em graus a partir da vertical para baixo; positivo = para a frente (lado para onde o boneco olha, f=±1).
Braços relativos ao tronco; pernas absolutas. Joelho dobra para trás (shin = anca - k); cotovelo para a frente.
"""
import math

import cairo

from .core import THIN, clamp, draw_text, lerp, smooth

LEN = dict(torso=92, head=23, neck=9, ua=50, fa=48, th=60, sh=58)
WHITE = (0.96, 0.96, 0.96)

BASE = dict(torso=0, head=0, ls=12, le=12, rs=-12, re=12, lh=5, lk=2, rh=-5, rk=2)


def pose(**kw):
    p = dict(BASE)
    p.update(kw)
    return p


def blend(a, b, k):
    k = clamp(k)
    out = {}
    for key in set(a) | set(b):
        va, vb = a.get(key, BASE.get(key, 0)), b.get(key, BASE.get(key, 0))
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            out[key] = lerp(va, vb, k)
        else:
            out[key] = vb if k > 0.5 else va
    return out


# ---------- poses ----------
def walk(ph, amp=26):
    s, c = math.sin(ph), math.cos(ph)
    return pose(torso=4, lh=amp * s, rh=-amp * s, lk=8 + 26 * max(0, c), rk=8 + 26 * max(0, -c),
                ls=-amp * 0.8 * s, rs=amp * 0.8 * s, le=22, re=22)


def talk(ph):
    return pose(head=6 * math.sin(ph * 2.0), ls=55 + 28 * math.sin(ph), le=70 + 25 * math.sin(ph * 1.7 + 1),
                rs=-10, re=20, torso=3 + 3 * math.sin(ph))


def arms_up(k=1.0, base=None):
    b = base or pose()
    return blend(b, dict(b, ls=150, le=-8, rs=-150, re=8, head=-12), k)


def crouch(k):
    return pose(torso=28 * k, lh=72 * k + 4, lk=125 * k, rh=60 * k - 4, rk=110 * k, ls=40 * k + 10, le=30, rs=30 * k - 10,
                re=30)


def lying():
    return pose(torso=-92, head=-10, ls=-60, le=20, rs=-120, re=15, lh=86, lk=8, rh=95, rk=20)


# ---------- geometria ----------
def _v(a, f):
    r = math.radians(a)
    return math.sin(r) * f, math.cos(r)


def ik(s, t, a, b, bend=1):
    """Cotovelo/joelho para ligar s a t com ossos a, b."""
    dx, dy = t[0] - s[0], t[1] - s[1]
    d = max(1e-3, math.hypot(dx, dy))
    dc = clamp(d, abs(a - b) + 1, a + b - 0.5)
    ux, uy = dx / d, dy / d
    x = (a * a - b * b + dc * dc) / (2 * dc)
    h = math.sqrt(max(0, a * a - x * x))
    return (s[0] + ux * x - uy * h * bend, s[1] + uy * x + ux * h * bend), (s[0] + ux * dc, s[1] + uy * dc)


def joints(p, f=1, s=1.0):
    t = p.get("torso", 0)
    tx, ty = math.sin(math.radians(t)) * f, -math.cos(math.radians(t))
    J = {"hip": (0.0, 0.0)}
    sh = (tx * LEN["torso"] * s, ty * LEN["torso"] * s)
    J["sh"] = sh
    ha = t + p.get("head", 0)
    hx, hy = math.sin(math.radians(ha)) * f, -math.cos(math.radians(ha))
    J["head"] = (sh[0] + hx * (LEN["neck"] + LEN["head"]) * s, sh[1] + hy * (LEN["neck"] + LEN["head"]) * s)
    for k in "lr":
        a = p[k + "s"] + t
        ux, uy = _v(a, f)
        el = (sh[0] + ux * LEN["ua"] * s, sh[1] + uy * LEN["ua"] * s)
        fx, fy = _v(a + p[k + "e"], f)
        J[k + "el"] = el
        J[k + "ha"] = (el[0] + fx * LEN["fa"] * s, el[1] + fy * LEN["fa"] * s)
        h = p[k + "h"]
        ux, uy = _v(h, f)
        kn = (ux * LEN["th"] * s, uy * LEN["th"] * s)
        fx, fy = _v(h - p[k + "k"], f)
        J[k + "kn"] = kn
        J[k + "ft"] = (kn[0] + fx * LEN["sh"] * s, kn[1] + fy * LEN["sh"] * s)
    return J


def draw_fig(ctx, x, y, p, f=1, s=1.0, bright=1.0, anchor="low", reach=None, alpha=1.0, glow=0.0):
    """Desenha um boneco. anchor='low': o ponto mais baixo fica em y (pés no chão); 'hip': anca em (x, y).
    reach: {'l'|'r': (x, y)} mãos a agarrar pontos do mundo (IK). Devolve as articulações no mundo."""
    J = joints(p, f, s)
    if anchor == "low":
        low = max(max(v[1] for v in J.values()), J["head"][1] + LEN["head"] * s)
        oy = y - low - 5 * s
    else:
        oy = y
    J = {k: (v[0] + x, v[1] + oy) for k, v in J.items()}
    if reach:
        for k, tgt in reach.items():
            el, ha = ik(J["sh"], tgt, LEN["ua"] * s, LEN["fa"] * s, bend=-f if k == "l" else -f)
            J[k + "el"], J[k + "ha"] = el, ha
    c = tuple(min(1.0, v * bright) for v in WHITE)
    lw = 11 * s
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if glow > 0:   # halo suave atrás
        g = cairo.RadialGradient(J["sh"][0], J["sh"][1], 0, J["sh"][0], J["sh"][1], 230 * s)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.10 * glow * alpha)
        g.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g)
        ctx.arc(J["sh"][0], J["sh"][1], 230 * s, 0, 2 * math.pi)
        ctx.fill()
    ctx.set_line_width(lw)
    for k in "rl":     # perna/braço de trás ligeiramente mais escuro (profundidade subtil)
        cc = tuple(v * (0.82 if k == "r" else 1.0) for v in c)
        ctx.set_source_rgba(*cc, alpha)
        ctx.move_to(*J["hip"])
        ctx.line_to(*J[k + "kn"])
        ctx.line_to(*J[k + "ft"])
        ctx.stroke()
    ctx.set_source_rgba(*c, alpha)
    ctx.move_to(*J["hip"])
    ctx.line_to(*J["sh"])
    ctx.stroke()
    for k in "rl":
        cc = tuple(v * (0.82 if k == "r" else 1.0) for v in c)
        ctx.set_source_rgba(*cc, alpha)
        ctx.move_to(*J["sh"])
        ctx.line_to(*J[k + "el"])
        ctx.line_to(*J[k + "ha"])
        ctx.stroke()
    hx, hy = J["head"]
    r = LEN["head"] * s
    g = cairo.RadialGradient(hx - r * 0.35, hy - r * 0.4, r * 0.1, hx, hy, r * 1.05)
    g.add_color_stop_rgba(0, min(1, c[0] * 1.04), min(1, c[1] * 1.04), min(1, c[2] * 1.04), alpha)
    g.add_color_stop_rgba(1, c[0] * 0.80, c[1] * 0.80, c[2] * 0.80, alpha)
    ctx.set_source(g)
    ctx.arc(hx, hy, r, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()
    return J


# ---------- texto e cenário ----------
def phrase(ctx, lines, cx, y0, alpha=1.0, size=42, lh=58, rise=0.0):
    for i, ln in enumerate(lines):
        draw_text(ctx, ln, cx, y0 + i * lh + rise, size, (0.88, 0.88, 0.88, alpha), spacing=0.6, align="center",
                  font=THIN)


def label(ctx, text, x, y, alpha=1.0, size=32):
    draw_text(ctx, text, x, y, size, (0.72, 0.72, 0.72, alpha), spacing=1.2, align="center", font=THIN)


def ground(ctx, y, x0=60, x1=880, a=0.22):
    g = cairo.LinearGradient(x0, 0, x1, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, 0)
    g.add_color_stop_rgba(0.15, 1, 1, 1, a)
    g.add_color_stop_rgba(0.85, 1, 1, 1, a)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g)
    ctx.rectangle(x0, y, x1 - x0, 2.5)
    ctx.fill()


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def block(ctx, x, y, w, h, alpha=1.0, fill=0.13):
    rrect(ctx, x + 2, y + 2, w - 4, h - 4, 5)
    ctx.set_source_rgba(fill, fill, fill, alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.9, 0.9, 0.9, 0.85 * alpha)
    ctx.set_line_width(3)
    ctx.stroke()


def balloon(ctx, x, y, sc, alpha, f=1):
    """Balão de fala sem texto (três pontos)."""
    if alpha <= 0 or sc <= 0:
        return
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(sc, sc)
    ctx.set_line_width(3.5)
    ctx.set_source_rgba(0.92, 0.92, 0.92, alpha)
    ctx.save()
    ctx.scale(1, 0.62)
    ctx.arc(0, 0, 52, 0, 2 * math.pi)
    ctx.restore()
    ctx.stroke()
    ctx.move_to(-16 * f, 29)
    ctx.line_to(-34 * f, 52)
    ctx.line_to(-2 * f, 31)
    ctx.stroke()
    for i in (-1, 0, 1):
        ctx.arc(i * 18, 0, 5, 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()


def light_pool(ctx, cx, gy, r, a=1.0, top=None, warm=(1.0, 0.96, 0.88)):
    """Círculo de luz no chão + coluna suave + cone a partir de cima."""
    if r <= 1 or a <= 0:
        return
    top = gy - 2.6 * r if top is None else top
    # cone
    g = cairo.LinearGradient(0, top, 0, gy)
    g.add_color_stop_rgba(0, *warm, 0.0)
    g.add_color_stop_rgba(1, *warm, 0.10 * a)
    ctx.set_source(g)
    ctx.move_to(cx - r * 0.18, top)
    ctx.line_to(cx + r * 0.18, top)
    ctx.line_to(cx + r, gy)
    ctx.line_to(cx - r, gy)
    ctx.close_path()
    ctx.fill()
    # poça no chão
    ctx.save()
    ctx.translate(cx, gy)
    ctx.scale(1, 0.24)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, r)
    g.add_color_stop_rgba(0, *warm, 0.42 * a)
    g.add_color_stop_rgba(0.7, *warm, 0.20 * a)
    g.add_color_stop_rgba(1, *warm, 0)
    ctx.set_source(g)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def sparkle(ctx, x, y, size, a, rgb=(1, 1, 1)):
    if a <= 0:
        return
    ctx.save()
    ctx.set_source_rgba(*rgb, a)
    ctx.move_to(x, y - size)
    for k in range(4):
        ang = k * math.pi / 2
        ctx.line_to(x + math.cos(ang + math.pi / 4) * size * 0.18, y + math.sin(ang + math.pi / 4) * size * 0.18)
        ctx.line_to(x + math.cos(ang + math.pi / 2) * size, y + math.sin(ang + math.pi / 2) * size)
    ctx.close_path()
    ctx.fill()
    ctx.restore()


def halo(ctx, x, y, r, a, rgb=(1, 1, 1)):
    if a <= 0:
        return
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *rgb, a)
    g.add_color_stop_rgba(1, *rgb, 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


def hop(t, t0, dur, a, b, height):
    """Posição (x, y) num salto em arco de a para b; antes de t0 em a, depois em b."""
    k = clamp((t - t0) / dur)
    e = smooth(k)
    return lerp(a[0], b[0], e), lerp(a[1], b[1], e) - height * 4 * k * (1 - k), k


# ---------- extras (#014 lessons2) ----------
def run(ph, amp=42):
    """Corrida: tronco inclinado, cotovelos dobrados, joelho de trás muito dobrado."""
    s, c = math.sin(ph), math.cos(ph)
    return pose(torso=16, head=-10, lh=amp * s + 8, rh=-amp * s + 8, lk=12 + 85 * max(0, c), rk=12 + 85 * max(0, -c),
                ls=-amp * 1.1 * s, rs=amp * 1.1 * s, le=95, re=95)


def fall_fwd():
    """Deitado de barriga para baixo, braços à frente (a amparar)."""
    return pose(torso=86, head=-18, ls=-12, le=12, rs=-28, re=18, lh=-84, lk=12, rh=-78, rk=28)


def trip():
    """A tropeçar: tronco para a frente, braços a esticar."""
    return pose(torso=45, head=-15, ls=60, le=10, rs=35, re=15, lh=-35, lk=40, rh=20, rk=10)


def flag(ctx, x, y, a, lit, wave=0.0):
    """Bandeira num mastro com base em (x, y); lit 0..1 acende-a a dourado."""
    if lit > 0:
        halo(ctx, x + 30, y - 60, 200 * (0.6 + 0.4 * lit), 0.35 * lit, (1.0, 0.85, 0.45))
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(0.9, 0.9, 0.9, a)
    ctx.set_line_width(5)
    ctx.move_to(x, y)
    ctx.line_to(x, y - 150)
    ctx.stroke()
    wv = math.sin(wave * 6) * 4
    ctx.move_to(x, y - 150)
    ctx.curve_to(x + 25, y - 160 + wv, x + 45, y - 135 - wv, x + 70, y - 140)
    ctx.line_to(x + 70, y - 92)
    ctx.curve_to(x + 45, y - 87 - wv, x + 25, y - 112 + wv, x, y - 102)
    ctx.close_path()
    col = (lerp(0.9, 1.0, lit), lerp(0.9, 0.82, lit), lerp(0.9, 0.35, lit))
    ctx.set_source_rgba(*col, a * (0.25 + 0.75 * lit))
    ctx.fill_preserve()
    ctx.set_source_rgba(*col, a)
    ctx.set_line_width(3.5)
    ctx.stroke()


def firework(ctx, x, y, age, rgb, seed=0, n=18, r=110, rise=160):
    """Fogo de artifício: foguete sobe 0,28 s até (x, y) e explode em riscos com gravidade (age em s)."""
    if age < 0:
        return
    tr = 0.28
    if age < tr:
        k = age / tr
        yy = y + rise * (1 - smooth(k))
        ctx.set_source_rgba(*rgb, 0.8)
        ctx.set_line_width(3)
        ctx.move_to(x, yy)
        ctx.line_to(x, yy + 40)
        ctx.stroke()
        return
    a = age - tr
    if a > 1.1:
        return
    fade = 1 - clamp(a / 1.1)
    if a < 0.12:
        halo(ctx, x, y, 90, 0.45 * (1 - a / 0.12), rgb)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        ang = 2 * math.pi * i / n + seed * 0.37
        sp = r * (0.85 + 0.25 * math.sin(i * 2.7 + seed))
        d1 = sp * (1 - math.exp(-a * 5))
        d0 = sp * (1 - math.exp(-max(0, a - 0.09) * 5))
        g1, g0 = 60 * a * a, 60 * max(0, a - 0.09) ** 2
        ctx.set_source_rgba(*rgb, 0.95 * fade)
        ctx.set_line_width(4)
        ctx.move_to(x + math.cos(ang) * d0, y + math.sin(ang) * d0 + g0)
        ctx.line_to(x + math.cos(ang) * d1, y + math.sin(ang) * d1 + g1)
        ctx.stroke()
