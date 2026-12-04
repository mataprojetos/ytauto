"""Boneco stickman (cinemática simples), poses e pedra redonda sobre um terreno y = ground(x)."""
import math

import cairo

# proporções (px); K escala o boneco inteiro
K = 1.0
HEAD_R = 12
TORSO = 40
THIGH = 26
SHIN = 26
UPPER = 21
FORE = 21


def set_scale(k):
    """Muda o tamanho do boneco (chamar antes de gerar poses)."""
    global K, HEAD_R, TORSO, THIGH, SHIN, UPPER, FORE
    K = k
    HEAD_R, TORSO, THIGH, SHIN, UPPER, FORE = 12 * k, 40 * k, 26 * k, 26 * k, 21 * k, 21 * k


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def v_mul(a, k):
    return (a[0] * k, a[1] * k)


def v_len(a):
    return math.hypot(a[0], a[1])


def dirv(deg):
    """Direção a partir da vertical (0 = para cima, +90 = para a direita), y para baixo."""
    r = math.radians(deg)
    return (math.sin(r), -math.cos(r))


def ik2(a, target, l1, l2, bend=1):
    """Articulação do meio de uma cadeia de 2 ossos (joelho/cotovelo). bend=±1 escolhe o lado."""
    d = v_sub(target, a)
    dist = v_len(d)
    dist = max(1e-3, min(dist, l1 + l2 - 1e-3))
    ux, uy = d[0] / max(1e-6, v_len(d)), d[1] / max(1e-6, v_len(d))
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    hgt = math.sqrt(max(0.0, l1 * l1 - x * x))
    # perpendicular
    px, py = -uy * bend, ux * bend
    end = (a[0] + ux * min(v_len(d), l1 + l2), a[1] + uy * min(v_len(d), l1 + l2))
    joint = (a[0] + ux * x + px * hgt, a[1] + uy * x + py * hgt)
    return joint, end


def slope_at(ground, x, dx=3.0):
    return math.atan2(ground(x - dx) - ground(x + dx), 2 * dx)  # >0 a subir para a direita


def rest_center(ground, x, r):
    """Centro de um círculo de raio r pousado no terreno na abcissa x (exato com amostragem)."""
    best = 1e9
    n = 24
    for i in range(n + 1):
        xi = x - r + 2 * r * i / n
        dy = math.sqrt(max(0.0, r * r - (xi - x) ** 2))
        best = min(best, ground(xi) - dy)
    return (x, best)


# ---------- poses: dicionários de pontos ----------
KEYS = ["head", "neck", "hip", "kneeL", "footL", "kneeR", "footR", "elbL", "handL", "elbR", "handR"]


def blend(p, q, a):
    if a <= 0:
        return p
    if a >= 1:
        return q
    return {k: (p[k][0] + (q[k][0] - p[k][0]) * a, p[k][1] + (q[k][1] - p[k][1]) * a) for k in KEYS}


def offset(p, dx, dy):
    return {k: (v[0] + dx, v[1] + dy) for k, v in p.items()}


def _legs(ground, hip, xh, phase, stride, lift, back=-12):
    out = {}
    for name, ph in (("L", phase), ("R", phase + math.pi)):
        fx = xh + K * (back + stride * math.sin(ph))
        fy = ground(fx) - K * lift * max(0.0, math.cos(ph))
        knee, foot = ik2(hip, (fx, fy), THIGH, SHIN, bend=-1)  # joelho para a frente (+x)
        out["knee" + name], out["foot" + name] = knee, foot
    return out


def push_pose(ground, xh, phase, target, lean=40, stride=15, lift=9, crouch=0.0):
    """A empurrar algo em `target` (ponto de contacto das mãos)."""
    bob = 2.0 * abs(math.sin(phase))
    hip = (xh, ground(xh) - K * (45 - crouch * 8 - bob))
    neck = v_add(hip, v_mul(dirv(lean), TORSO))
    head = v_add(neck, v_mul(dirv(lean - 18), HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    p.update(_legs(ground, hip, xh, phase, stride, lift))
    for name, dy in (("L", -5 * K), ("R", 4 * K)):
        elb, hand = ik2(neck, (target[0], target[1] + dy), UPPER, FORE, bend=1)
        p["elb" + name], p["hand" + name] = elb, hand
    return p


def sit_pose(ground, xh):
    """Sentado, cansado, cabeça em baixo e braços nos joelhos."""
    gy = ground(xh)
    hip = (xh, gy - 7 * K)
    neck = v_add(hip, v_mul(dirv(28), TORSO))
    head = v_add(neck, v_mul(dirv(70), HEAD_R + 3 * K))
    fL = (xh + 44 * K, ground(xh + 44 * K) - 2)
    fR = (xh + 38 * K, ground(xh + 38 * K) - 2)
    kL, fL = ik2(hip, fL, THIGH, SHIN, bend=-1)
    kR, fR = ik2(hip, fR, THIGH, SHIN, bend=-1)
    p = {"hip": hip, "neck": neck, "head": head, "kneeL": kL, "footL": fL, "kneeR": kR, "footR": fR}
    for name, k in (("L", kL), ("R", kR)):
        elb, hand = ik2(neck, (k[0] + 2 * K, k[1] + 4 * K), UPPER, FORE, bend=-1)
        p["elb" + name], p["hand" + name] = elb, hand
    return p


def fallen_pose(ground, xh, flail=0.0):
    """Caído de costas, cabeça para baixo da encosta, pernas e braços no ar."""
    th = slope_at(ground, xh)
    u = (math.cos(th), -math.sin(th))
    n = (-math.sin(th), -math.cos(th))
    hip = v_add((xh, ground(xh)), v_mul(n, 7 * K))
    neck = v_add(v_add(hip, v_mul(u, -TORSO)), v_mul(n, K * (6)))
    head = v_add(v_add(neck, v_mul(u, -(HEAD_R + 3 * K))), v_mul(n, K * (4)))
    w = math.sin(flail)
    kL = v_add(v_add(hip, v_mul(u, K * (14))), v_mul(n, K * (22 + 4 * w)))
    fL = v_add(v_add(hip, v_mul(u, K * (38))), v_mul(n, K * (26 - 6 * w)))
    kR = v_add(v_add(hip, v_mul(u, K * (20))), v_mul(n, K * (14 - 3 * w)))
    fR = v_add(v_add(hip, v_mul(u, K * (44))), v_mul(n, K * (8 + 5 * w)))
    eL = v_add(v_add(neck, v_mul(u, K * (6))), v_mul(n, K * (20 + 5 * w)))
    hL = v_add(v_add(neck, v_mul(u, K * (-8))), v_mul(n, K * (38 + 6 * w)))
    eR = v_add(v_add(neck, v_mul(u, K * (14))), v_mul(n, K * (16 - 4 * w)))
    hR = v_add(v_add(neck, v_mul(u, K * (22))), v_mul(n, K * (33 - 5 * w)))
    return {"hip": hip, "neck": neck, "head": head, "kneeL": kL, "footL": fL, "kneeR": kR,
            "footR": fR, "elbL": eL, "handL": hL, "elbR": eR, "handR": hR}


def stand_pose(ground, xh, arms="down", t=0.0):
    """De pé. arms: 'down', 'up' (vitória) ou 'rest' (uma mão na pedra à frente)."""
    gy = min(ground(xh - 9 * K), ground(xh + 9 * K))
    hip = (xh, gy - 50 * K)
    neck = (xh + K, hip[1] - TORSO)
    head = (xh + 2 * K, neck[1] - HEAD_R - 4 * K)
    kL, fL = ik2(hip, (xh - 9 * K, ground(xh - 9 * K)), THIGH, SHIN, bend=-1)
    kR, fR = ik2(hip, (xh + 9 * K, ground(xh + 9 * K)), THIGH, SHIN, bend=-1)
    p = {"hip": hip, "neck": neck, "head": head, "kneeL": kL, "footL": fL, "kneeR": kR, "footR": fR}
    if arms == "up":
        s = 3 * math.sin(t * 5)
        p["elbL"], p["handL"] = (xh - 14 * K, neck[1] - 16 * K), (xh - 22 * K, neck[1] - 36 * K + s)
        p["elbR"], p["handR"] = (xh + 16 * K, neck[1] - 16 * K), (xh + 24 * K, neck[1] - 36 * K - s)
    elif arms == "rest":
        p["elbL"], p["handL"] = (xh - 6 * K, neck[1] + 20 * K), (xh - 4 * K, neck[1] + 41 * K)
        p["elbR"], p["handR"] = (xh + 16 * K, neck[1] + 14 * K), (xh + 32 * K, neck[1] + 24 * K)
    else:
        p["elbL"], p["handL"] = (xh - 6 * K, neck[1] + 20 * K), (xh - 8 * K, neck[1] + 41 * K)
        p["elbR"], p["handR"] = (xh + 7 * K, neck[1] + 20 * K), (xh + 9 * K, neck[1] + 41 * K)
    return p


# ---------- desenho ----------
def _path(ctx, p):
    ctx.move_to(*p["neck"])
    ctx.line_to(*p["hip"])
    for s in ("L", "R"):
        ctx.move_to(*p["hip"])
        ctx.line_to(*p["knee" + s])
        ctx.line_to(*p["foot" + s])
        ctx.move_to(*p["neck"])
        ctx.line_to(*p["elb" + s])
        ctx.line_to(*p["hand" + s])


def draw_figure(ctx, p, color=(0.96, 0.96, 0.96), width=None, glow=None, alpha=1.0, gctx=None, core=0.55):
    """Boneco néon: traço na cor da personagem com núcleo claro; o halo vai para `gctx`
    (camada de brilho desfocada depois). Sem gctx, usa halos largos semitransparentes."""
    width = width or 3.6 * K
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if glow:
        gr, gg, gb, k = glow
        if gctx is not None:
            gctx.set_line_cap(cairo.LINE_CAP_ROUND)
            gctx.set_line_join(cairo.LINE_JOIN_ROUND)
            gctx.set_source_rgba(gr, gg, gb, min(1.0, k) * alpha)
            gctx.set_line_width(width * 2.6)
            _path(gctx, p)
            gctx.stroke()
            gctx.arc(p["head"][0], p["head"][1], HEAD_R * 1.5, 0, 2 * math.pi)
            gctx.fill()
        else:
            for wdt, a in ((26, 0.05), (16, 0.09), (9, 0.18)):
                ctx.set_source_rgba(gr, gg, gb, a * k * alpha)
                ctx.set_line_width(wdt)
                _path(ctx, p)
                ctx.stroke()
                ctx.arc(p["head"][0], p["head"][1], HEAD_R + wdt / 2, 0, 2 * math.pi)
                ctx.fill()
    ctx.set_source_rgba(*color, alpha)
    ctx.set_line_width(width)
    _path(ctx, p)
    ctx.stroke()
    ctx.arc(p["head"][0], p["head"][1], HEAD_R, 0, 2 * math.pi)
    ctx.fill()
    if core > 0:  # núcleo quase branco, típico do néon
        lite = tuple(c + (1 - c) * core for c in color)
        ctx.set_source_rgba(*lite, alpha)
        ctx.set_line_width(width * 0.42)
        _path(ctx, p)
        ctx.stroke()
        ctx.arc(p["head"][0], p["head"][1], HEAD_R * 0.62, 0, 2 * math.pi)
        ctx.fill()


def limb_point(p, u, v):
    """Ponto aleatório ao longo do corpo (u,v em [0,1)) — para emitir partículas do boneco."""
    segs = [("neck", "hip"), ("hip", "kneeL"), ("kneeL", "footL"), ("hip", "kneeR"), ("kneeR", "footR"),
            ("neck", "elbL"), ("elbL", "handL"), ("neck", "elbR"), ("elbR", "handR"), ("head", "head")]
    a, b = segs[int(u * len(segs)) % len(segs)]
    return (p[a][0] + (p[b][0] - p[a][0]) * v, p[a][1] + (p[b][1] - p[a][1]) * v)


def draw_boulder(ctx, c, r, angle, tint=(0.36, 0.33, 0.32), alpha=1.0, glow=None):
    x, y = c
    if glow:
        gr, gg, gb, k = glow
        rad = cairo.RadialGradient(x, y, r * 0.6, x, y, r * 2.2)
        rad.add_color_stop_rgba(0, gr, gg, gb, 0.35 * k * alpha)
        rad.add_color_stop_rgba(1, gr, gg, gb, 0)
        ctx.set_source(rad)
        ctx.arc(x, y, r * 2.2, 0, 2 * math.pi)
        ctx.fill()
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.1, x, y, r * 1.05)
    tr, tg, tb = tint
    g.add_color_stop_rgba(0, tr * 1.7, tg * 1.7, tb * 1.7, alpha)
    g.add_color_stop_rgba(1, tr * 0.55, tg * 0.55, tb * 0.55, alpha)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()
    # fissuras a rodar
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(angle)
    ctx.set_source_rgba(0.08, 0.07, 0.07, 0.75 * alpha)
    ctx.set_line_width(2)
    ctx.move_to(-r * 0.55, -r * 0.2)
    ctx.line_to(-r * 0.1, -r * 0.05)
    ctx.line_to(r * 0.15, -r * 0.45)
    ctx.move_to(-r * 0.1, -r * 0.05)
    ctx.line_to(r * 0.05, r * 0.5)
    ctx.move_to(r * 0.35, r * 0.1)
    ctx.line_to(r * 0.7, r * 0.25)
    ctx.stroke()
    ctx.restore()
    ctx.set_source_rgba(0.82, 0.80, 0.78, 0.55 * alpha)
    ctx.set_line_width(1.6)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.stroke()


# ---------- flexões (vista de lado, virado para +x) ----------
def pushup_pose(gy, xf, depth, sag=0.0, hand_dx=None):
    """Flexão com os pés em (xf, gy). depth: 0 = braços esticados, 1 = peito em baixo,
    >1 até 1.3 = deitado de barriga no chão (cansado/caído). sag: anca a descer (cansaço)."""
    lb = THIGH + SHIN + TORSO
    hs_top, hs_bot, hs_flat = 62 * K, 22 * K, 7 * K
    flat = clamp01((depth - 1.0) / 0.3)
    d = min(depth, 1.0)
    hs = hs_top + (hs_bot - hs_top) * d
    hs = hs + (hs_flat - hs) * flat
    foot = (xf, gy)
    nx = xf + math.sqrt(max(1.0, lb * lb - hs * hs))
    neck = (nx, gy - hs)
    u = ((neck[0] - xf) / lb, (neck[1] - gy) / lb)
    fl = (THIGH + SHIN) / lb
    hip = (xf + u[0] * lb * fl, gy + u[1] * lb * fl + sag * 14 * K)
    hip = (hip[0], hip[1] + (gy - 6 * K - hip[1]) * flat)
    knee = ((foot[0] + hip[0]) / 2, (foot[1] + hip[1]) / 2 + sag * 4 * K)
    head = (neck[0] + u[0] * (HEAD_R + 4 * K), neck[1] + u[1] * (HEAD_R + 4 * K) - 3 * K)
    head = (head[0] + 2 * K * flat, head[1] + (gy - HEAD_R - head[1]) * flat)
    hx = neck[0] + (hand_dx if hand_dx is not None else 4 * K)
    p = {"hip": hip, "neck": neck, "head": head, "kneeL": knee, "footL": foot,
         "kneeR": (knee[0] + 2 * K, knee[1]), "footR": (xf + 3 * K, gy)}
    for name, dx in (("L", -2 * K), ("R", 3 * K)):
        elb, hand = ik2(neck, (hx + dx + (14 * K) * flat, gy), UPPER, FORE, bend=1)
        p["elb" + name], p["hand" + name] = elb, hand
    return p


def lie_back_pose(gy, xh, t=0.0):
    """Deitado de costas a descansar (joelhos dobrados, mãos atrás da cabeça), a respirar."""
    b = 1.3 * math.sin(t * 2.6)
    hip = (xh, gy - 6 * K)
    neck = (xh + TORSO, gy - 8 * K - b)
    head = (neck[0] + HEAD_R + 3 * K, gy - HEAD_R - 1 * K - b * 0.5)
    kL, kR = (xh - 20 * K, gy - 30 * K), (xh - 16 * K, gy - 27 * K)
    fL, fR = (xh - 40 * K, gy), (xh - 36 * K, gy)
    eL, eR = (neck[0] + 4 * K, gy - 30 * K - b), (neck[0] + 10 * K, gy - 26 * K - b)
    hL = hR = (head[0] + 2 * K, head[1] - 2 * K)
    return {"hip": hip, "neck": neck, "head": head, "kneeL": kL, "footL": fL, "kneeR": kR,
            "footR": fR, "elbL": eL, "handL": hL, "elbR": eR, "handR": hR}


def clamp01(v):
    return 0.0 if v < 0 else 1.0 if v > 1 else v


# ---------- elevações na barra (vista de frente) ----------
def pullup_pose(bar_y, x, d, grip=20, arm=26, swing=0.0, kick=0.0):
    """Pendurado numa barra horizontal em y=bar_y, centrado em x, de frente.
    d: 0 = braços esticados, 1 = queixo acima da barra. arm: comprimento de cada osso do braço
    (um pouco maior que o normal para a subida se ver bem). kick: joelhos a dobrar (esforço)."""
    a = arm * K
    hl, hr = (x - grip * K, bar_y), (x + grip * K, bar_y)
    hang = math.sqrt(max(1.0, (2 * a * 0.985) ** 2 - (grip * K) ** 2))
    top = 6 * K
    ny = bar_y + hang + (top - hang) * clamp01(d)
    neck = (x + swing, ny)
    head = (neck[0], ny - HEAD_R - 4 * K)
    hip = (x + swing * 1.6, ny + TORSO)
    p = {"neck": neck, "head": head, "hip": hip}
    leg = THIGH + SHIN
    for name, s in (("L", -1), ("R", 1)):
        foot = (hip[0] + s * 7 * K + swing * 0.6, hip[1] + leg * (0.97 - 0.18 * kick))
        knee = ((hip[0] + foot[0]) / 2 + s * (3 + 9 * kick) * K, (hip[1] + foot[1]) / 2)
        p["knee" + name], p["foot" + name] = knee, foot
    eL, hL = ik2(neck, hl, a, a, bend=-1)
    eR, hR = ik2(neck, hr, a, a, bend=1)
    p.update({"elbL": eL, "handL": hl, "elbR": eR, "handR": hr})
    return p


def kneel_pose(gy, x, pound=0.0):
    """De joelhos no chão, curvado, cabeça em baixo, punhos no chão (vista de lado, virado para +x).
    pound 0..1 levanta o punho direito (a bater no chão)."""
    knee = (x + 6 * K, gy - 2 * K)
    foot = (x - 24 * K, gy - 1 * K)
    hip = (x - 6 * K, gy - 28 * K)
    neck = (x + 24 * K, gy - 52 * K)
    head = (neck[0] + 13 * K, neck[1] + 8 * K)
    p = {"hip": hip, "neck": neck, "head": head, "kneeL": knee, "footL": foot,
         "kneeR": (knee[0] + 3 * K, knee[1]), "footR": (foot[0] + 3 * K, foot[1])}
    p["elbL"], p["handL"] = (x + 18 * K, gy - 26 * K), (x + 32 * K, gy - 2 * K)
    lift = 22 * K * clamp01(pound)
    p["elbR"], p["handR"] = (x + 22 * K, gy - 28 * K - lift * 0.4), (x + 36 * K, gy - 2 * K - lift)
    return p


# ---------- mina: picareta, socos e andar (vista de lado, virado para +x) ----------
PICK_HANDLE = 46   # comprimento do cabo (x K)
PICK_HEAD = 22     # meia largura da cabeça da picareta (x K)
SWING_UP, SWING_HIT = -25.0, 72.0   # ângulo dos braços: atrás da cabeça / golpe na rocha


def _rot90(u):
    return (-u[1], u[0])


def pick_geom(neck, arm_ang):
    """Mãos, fim do cabo e ponta da picareta para um ângulo dos braços (graus a partir da vertical)."""
    reach = (UPPER + FORE) * 0.86
    s = clamp01((arm_ang - SWING_UP) / (SWING_HIT - SWING_UP))
    hand = v_add(neck, v_mul(dirv(arm_ang), reach))
    hdir = arm_ang - (40 - 28 * s)
    u = dirv(hdir)
    end = v_add(hand, v_mul(u, PICK_HANDLE * K))
    n = _rot90(u)
    tip = v_add(end, v_mul(n, PICK_HEAD * K))
    return dict(hand=hand, u=u, end=end, n=n, tip=tip, hdir=hdir)


def mine_pose(gy, xh, arm_ang, lean=22.0, bob=0.0, spread=1.0):
    """A cavar com picareta. arm_ang: SWING_UP (levantada) .. SWING_HIT (golpe)."""
    hip = (xh, gy - 46 * K + bob)
    neck = v_add(hip, v_mul(dirv(lean), TORSO))
    head = v_add(neck, v_mul(dirv(lean - 12), HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    for name, fx in (("L", xh - 20 * K * spread), ("R", xh + 19 * K * spread)):
        knee, foot = ik2(hip, (fx, gy), THIGH, SHIN, bend=-1)
        p["knee" + name], p["foot" + name] = knee, foot
    g = pick_geom(neck, arm_ang)
    hR = g["hand"]
    hL = v_add(hR, v_mul(g["u"], 9 * K))
    for name, hnd, bend in (("R", hR, 1), ("L", hL, 1)):
        elb, hand = ik2(neck, hnd, UPPER, FORE, bend=bend)
        p["elb" + name], p["hand" + name] = elb, hand
    return p, g


def draw_pickaxe(ctx, g, alpha=1.0, broken=None, col=(0.86, 0.84, 0.80)):
    """Cabo + cabeça em crescente. broken: fração do cabo que sobra (sem cabeça)."""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    hand, u, end, n = g["hand"], g["u"], g["end"], g["n"]
    back = v_sub(hand, v_mul(u, 10 * K))
    if broken is not None:
        end = v_add(hand, v_mul(u, PICK_HANDLE * K * broken))
    ctx.set_source_rgba(0.62, 0.45, 0.30, alpha)
    ctx.set_line_width(3.2 * K)
    ctx.move_to(*back)
    ctx.line_to(*end)
    ctx.stroke()
    if broken is None:
        draw_pick_head(ctx, end, u, n, alpha, col)


def draw_pick_head(ctx, end, u, n, alpha=1.0, col=(0.86, 0.84, 0.80)):
    h = PICK_HEAD * K
    a = v_add(end, v_mul(n, h))
    b = v_sub(end, v_mul(n, h * 0.85))
    c1 = v_add(v_add(end, v_mul(n, h * 0.5)), v_mul(u, 7 * K))
    c2 = v_add(v_sub(end, v_mul(n, h * 0.45)), v_mul(u, 6 * K))
    ctx.move_to(*a)
    ctx.curve_to(*c1, *c2, *b)
    c3 = v_add(end, v_mul(u, 1.5 * K))
    ctx.curve_to(*c3, *c3, *a)
    ctx.set_source_rgba(*col, alpha)
    ctx.fill_preserve()
    ctx.set_line_width(1.6 * K)
    ctx.stroke()


def punch_pose(gy, xh, ph, target, lean=30.0):
    """Socos alternados contra a rocha em `target` (x da parede, y do peito). ph em ciclos."""
    bob = 2.5 * K * math.sin(ph * 2 * math.pi * 2)
    hip = (xh, gy - 44 * K + bob)
    neck = v_add(hip, v_mul(dirv(lean), TORSO))
    head = v_add(neck, v_mul(dirv(lean - 10), HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    for name, fx in (("L", xh - 22 * K), ("R", xh + 20 * K)):
        knee, foot = ik2(hip, (fx, gy), THIGH, SHIN, bend=-1)
        p["knee" + name], p["foot" + name] = knee, foot
    for name, off, dy in (("R", 0.0, -6 * K), ("L", 0.5, 8 * K)):
        e = 0.5 - 0.5 * math.cos(2 * math.pi * (ph + off))   # 1 = braço esticado na rocha
        e = e ** 0.6
        pulled = (neck[0] + 4 * K, neck[1] + 14 * K + dy * 0.5)
        hit = (target[0], target[1] + dy)
        hnd = (lerp_(pulled[0], hit[0], e), lerp_(pulled[1], hit[1], e))
        elb, hand = ik2(neck, hnd, UPPER, FORE, bend=1)
        p["elb" + name], p["hand" + name] = elb, hand
    return p


def walk_pose(gy, xh, ph, slump=0.0):
    """A andar para +x (espelhar com mirror() para ir para a esquerda). slump: cabeça em baixo."""
    flat = lambda x: gy
    bob = 2.0 * K * abs(math.sin(ph))
    hip = (xh, gy - 48 * K + bob)
    neck = v_add(hip, v_mul(dirv(6 + 10 * slump), TORSO))
    head = v_add(neck, v_mul(dirv(20 + 50 * slump), HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    p.update(_legs(flat, hip, xh, ph, 13, 7, back=0))
    for name, s in (("L", 1), ("R", -1)):
        sw = 16 * s * math.sin(ph)
        elb = v_add(neck, v_mul(dirv(180 - sw * 0.6), UPPER))
        hand = v_add(elb, v_mul(dirv(180 - sw * 1.1), FORE))
        p["elb" + name], p["hand" + name] = elb, hand
    return p


def mirror(p, x0):
    return {k: (2 * x0 - v[0], v[1]) for k, v in p.items()}


def lerp_(a, b, t):
    return a + (b - a) * t


# ---------- corrida (vista de lado, virado para +x) ----------
RUN_DUTY = 0.30      # fração do ciclo com o pé no chão
RUN_HIP = 44         # altura da anca (x K)
RUN_STRIDE = 25      # meia passada (x K)


def run_speed(f, stride=RUN_STRIDE, duty=RUN_DUTY):
    """Velocidade do chão (px/s) que faz o pé de apoio ficar parado no chão, para cadência f (ciclos/s)."""
    return 2 * stride * K * f / duty


def _run_leg(gy, xh, c, A, lift, duty):
    c = c % 1.0
    if c < duty:                                   # apoio: o pé recua à velocidade do chão
        return (xh + A - 2 * A * (c / duty), gy)
    s = (c - duty) / (1 - duty)                    # balanço: calcanhar atrás e em cima, joelho à frente
    x = xh - A + 2 * A * (s * s * (3 - 2 * s))
    y = gy - lift * math.sin(math.pi * s ** 0.75)
    return (x, y)


def run_pose(gy, xh, ph, lean=14.0, stride=RUN_STRIDE, lift=24, arm=42, duty=RUN_DUTY, hurt=0.0, bob=2.5):
    """Ciclo de corrida limpo. ph em radianos (2π = um ciclo = 2 passos). hurt 0..1: perna direita
    com passada curta e a anca a afundar quando apoia nela (coxear)."""
    cL = (ph / (2 * math.pi)) % 1.0
    cR = (cL + 0.5) % 1.0
    dip = hurt * 6 * K * max(0.0, math.sin(math.pi * clamp01(cR / duty))) if cR < duty else 0.0
    hip = (xh, gy - RUN_HIP * K + bob * K * math.cos(4 * math.pi * (cL - duty / 2)) + dip)
    neck = v_add(hip, v_mul(dirv(lean + 6 * hurt), TORSO))
    head = v_add(neck, v_mul(dirv(lean - 6), HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    for name, c, k in (("L", cL, 1.0), ("R", cR, 1.0 - 0.6 * hurt)):
        foot = _run_leg(gy, xh + 3 * K, c, stride * K * k, lift * K * k, duty)
        knee, foot = ik2(hip, foot, THIGH, SHIN, bend=-1)
        p["knee" + name], p["foot" + name] = knee, foot
    for name, c in (("L", cL), ("R", cR)):
        a = -arm * math.cos(2 * math.pi * c)       # braço contrário à perna
        elb = v_add(neck, v_mul(dirv(180 - a), UPPER))
        hand = v_add(elb, v_mul(dirv(180 - a - 80), FORE))
        p["elb" + name], p["hand" + name] = elb, hand
    return p


def prone_pose(gy, xh):
    """Estatelado de barriga para baixo, cabeça para +x, braços à frente."""
    hip = (xh, gy - 6 * K)
    neck = (xh + TORSO, gy - 8 * K)
    head = (neck[0] + HEAD_R + 3 * K, gy - HEAD_R - 1 * K)
    return {"hip": hip, "neck": neck, "head": head,
            "kneeL": (xh - 26 * K, gy - 4 * K), "footL": (xh - 50 * K, gy - 12 * K),
            "kneeR": (xh - 25 * K, gy - 3 * K), "footR": (xh - 49 * K, gy - 3 * K),
            "elbL": (neck[0] + 19 * K, gy - 5 * K), "handL": (neck[0] + 39 * K, gy - 3 * K),
            "elbR": (neck[0] + 14 * K, gy - 3 * K), "handR": (neck[0] + 33 * K, gy - 2 * K)}


def supine_pose(gy, xh):
    """Estendido de costas, imóvel (KO de desenho animado), cabeça para +x."""
    hip = (xh, gy - 5 * K)
    neck = (xh + TORSO, gy - 6 * K)
    head = (neck[0] + HEAD_R + 3 * K, gy - HEAD_R - 1 * K)
    return {"hip": hip, "neck": neck, "head": head,
            "kneeL": (xh - 26 * K, gy - 4 * K), "footL": (xh - 51 * K, gy - 4 * K),
            "kneeR": (xh - 24 * K, gy - 10 * K), "footR": (xh - 48 * K, gy - 16 * K),
            "elbL": (neck[0] - 4 * K, gy - 25 * K), "handL": (neck[0] + 10 * K, gy - 40 * K),
            "elbR": (neck[0] - 14 * K, gy - 4 * K), "handR": (neck[0] - 34 * K, gy - 3 * K)}


def knee_hold_pose(gy, xh, t=0.0):
    """Parado, dobrado, as duas mãos no joelho direito (lesão)."""
    b = 1.2 * K * math.sin(t * 9)
    hip = (xh, gy - 40 * K + b)
    neck = v_add(hip, v_mul(dirv(58), TORSO))
    head = v_add(neck, v_mul(dirv(95), HEAD_R + 3 * K))
    kR, fR = ik2(hip, (xh + 20 * K, gy), THIGH, SHIN, bend=-1)
    kL, fL = ik2(hip, (xh - 16 * K, gy), THIGH, SHIN, bend=-1)
    p = {"hip": hip, "neck": neck, "head": head, "kneeL": kL, "footL": fL, "kneeR": kR, "footR": fR}
    for name, dy in (("L", -3 * K), ("R", 3 * K)):
        elb, hand = ik2(neck, (kR[0] + 1 * K, kR[1] + dy), UPPER, FORE, bend=1)
        p["elb" + name], p["hand" + name] = elb, hand
    return p


def draw_x_eyes(ctx, head, size=None, alpha=1.0):
    """Olhos em X (KO de desenho animado) na cabeça."""
    s = size or HEAD_R * 0.32
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgba(0.02, 0.02, 0.03, alpha)
    ctx.set_line_width(max(1.6, HEAD_R * 0.2))
    for dx in (-HEAD_R * 0.46, HEAD_R * 0.46):
        cx, cy = head[0] + dx, head[1] - HEAD_R * 0.12
        ctx.move_to(cx - s, cy - s)
        ctx.line_to(cx + s, cy + s)
        ctx.move_to(cx + s, cy - s)
        ctx.line_to(cx - s, cy + s)
    ctx.stroke()


# ---------- peso morto (vista de lado, virado para +x) ----------
PLATE_R = 18     # raio do disco (x K)


def deadlift_bar(gy, x, u):
    """Centro da barra (ponta vista de lado) para a subida u (0 = disco no chão, 1 = bloqueio em pé)."""
    return (x + 1 * K, lerp_(gy - PLATE_R * K, gy - 49 * K, clamp01(u)))


def deadlift_pose(gy, x, u, grip=True):
    """Peso morto: u=0 em baixo (anca atrás, tronco inclinado), u=1 em pé com a barra nas coxas.
    x = pés/barra. grip=False deixa as mãos a ~ meio caminho (sem barra)."""
    u = clamp01(u)
    e = u * u * (3 - 2 * u)
    hip = (x + lerp_(-22, -1, e) * K, gy - lerp_(31, 50, u) * K)
    ang = lerp_(58, -2, e)
    neck = v_add(hip, v_mul(dirv(ang), TORSO))
    head = v_add(neck, v_mul(dirv(ang * 0.55 + 8), HEAD_R + 4 * K))
    p = {"hip": hip, "neck": neck, "head": head}
    for name, dx in (("L", -3), ("R", 3)):
        knee, foot = ik2(hip, (x + dx * K, gy), THIGH, SHIN, bend=-1)
        p["knee" + name], p["foot" + name] = knee, foot
    bar = deadlift_bar(gy, x, u)
    for name, dx in (("L", -1.5), ("R", 1.5)):
        elb, hand = ik2(neck, (bar[0] + dx * K, bar[1]), UPPER, FORE, bend=1)
        p["elb" + name], p["hand" + name] = elb, hand
    return p


# ---------- #008 dream: poses extra ----------
def hands_on_knees_pose(gy, xh, t=0.0, breath=1.0):
    """Parado, esgotado: dobrado para a frente, uma mão em cada joelho, a arfar (vista de lado, virado para +x)."""
    b = breath * 2.2 * K * math.sin(t * 7)
    hip = (xh, gy - 44 * K)
    neck = v_add(hip, v_mul(dirv(52 + 2 * math.sin(t * 7) * breath), TORSO))
    neck = (neck[0], neck[1] + b)
    head = v_add(neck, v_mul(dirv(80), HEAD_R + 3 * K))
    kL, fL = ik2(hip, (xh + 14 * K, gy), THIGH, SHIN, bend=-1)
    kR, fR = ik2(hip, (xh - 12 * K, gy), THIGH, SHIN, bend=-1)
    p = {"hip": hip, "neck": neck, "head": head, "kneeL": kL, "footL": fL, "kneeR": kR, "footR": fR}
    for name, kn in (("L", kL), ("R", kR)):
        elb, hand = ik2(neck, (kn[0] + 3 * K, kn[1] - 2 * K), UPPER, FORE, bend=1)
        p["elb" + name], p["hand" + name] = elb, hand
    return p


def arms_up(p, t=0.0, spread=1.0):
    """Troca os braços de uma pose pelos braços em V no ar (vitória / exibir-se)."""
    q = dict(p)
    nx, ny = p["neck"]
    s = 3 * math.sin(t * 6)
    q["elbL"], q["handL"] = (nx - 12 * K * spread, ny - 16 * K), (nx - 20 * K * spread, ny - 36 * K + s)
    q["elbR"], q["handR"] = (nx + 14 * K * spread, ny - 16 * K), (nx + 22 * K * spread, ny - 36 * K - s)
    return q


def reach_arm(p, target, side="R", amount=1.0):
    """Estica um braço em direção a target (até onde chegar)."""
    if amount <= 0:
        return p
    q = dict(p)
    n = p["neck"]
    d = v_sub(target, n)
    L = v_len(d)
    lim = (UPPER + FORE) * 0.98
    tgt = target if L <= lim else v_add(n, v_mul(d, lim / L))
    elb, hand = ik2(n, tgt, UPPER, FORE, bend=1)
    q["elb" + side] = lerp_(p["elb" + side][0], elb[0], amount), lerp_(p["elb" + side][1], elb[1], amount)
    q["hand" + side] = lerp_(p["hand" + side][0], hand[0], amount), lerp_(p["hand" + side][1], hand[1], amount)
    return q


def hold_front(p, target):
    """As duas mãos a segurar algo em target (à frente do peito ou por cima da cabeça)."""
    q = reach_arm(p, (target[0] - 6 * K, target[1] + 2 * K), "L")
    return reach_arm(q, (target[0] + 6 * K, target[1] - 2 * K), "R")


def reflect_pose(p, gy):
    """Pose espelhada na vertical em torno do chão (reflexo na estrada molhada)."""
    return {k: (v[0], 2 * gy - v[1]) for k, v in p.items()}
