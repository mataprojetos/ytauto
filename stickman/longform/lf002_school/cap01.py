"""LF002 · cap. 1 · Same street (0:13–1:03). Ethan e Ryan aos 16 anos.

Tempo local do capítulo (0 = corte do cartão 12 YEARS EARLIER); a voz começa em VO_AT.
1.1  rua de manhã: as duas casas (portadas azuis = Ethan, vermelhas = Ryan), a cerca; o Ethan sai de casa
1.2  o buraco na cerca: o Ethan passa de gatas, o Ryan puxa-o para cima, correm pelo quintal
1.3  escola: os dois a subir o caminho lado a lado, de mochila
1.4  autocarro: sentados no mesmo banco
1.5  traseiras da mercearia: tabela partida, o Ryan lança, a bola bate no aro torto, o Ethan ri-se
1.6  noite, telhado do prédio do Ryan: sentados no parapeito, a cidade toda iluminada
1.7  por cima dos ombros: ao longe, as luzes do hospital velho (cruz vermelha)
1.8  "One day, we'll be doctors…": o Ryan aponta para o hospital
1.9  ETHAN ri-se ("You'd faint…")
1.10 RYAN: "Then you'll have to catch me." e estende a mão
1.11 o aperto de mão contra a cidade (imagem-chave) e a câmara recua; fade
"""
from lf_core import *   # noqa: F401,F403
import sets_lf as L

DUR = 50.0
VO_AT = 0.8
AGE = "16"
HIP = hip(AGE)


def tag(ctx, name, t, t0, t1, side="L"):
    name_tag(ctx, name, ramp(t, t0, t0 + 0.25) * (1 - ramp(t, t1 - 0.2, t1)), side)


def day_grade(ctx, warm=0.10, vig=0.28):
    if warm:
        ctx.set_source_rgba(1.0, 0.85, 0.6, warm * 0.35)
        ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)
    S.vignette(ctx, W, H, vig)


# ---------------------------------------------------------------- poses próprias
def crouch(x, z, yaw, low=0.0, lean=0.45, head=-0.15):
    f, r = r3d.basis(yaw)
    pel = v(x, 0.47 - 0.08 * low, z)
    q = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=head, head_yaw=0.0)
    for side, sg in (("R", 1), ("L", -1)):
        q["foot" + side] = v(*(pel + f * 0.10 + r * (0.16 * sg))[:1], 0.07, *(pel + f * 0.10 + r * (0.16 * sg))[2:])
        q["knee_t" + side] = pel + f * 0.55 + r * (0.18 * sg) + v(0, 0.15, 0)
        q["hand" + side] = pel + f * 0.38 + r * (0.16 * sg) + v(0, 0.12, 0)
    return q


def crawl(x, z, yaw, s, head=-0.65):
    """De gatas (mãos e joelhos), a avançar em +f; s = fase dos passos (mão e joelho opostos juntos)."""
    f, r = r3d.basis(yaw)
    pel = v(x, 0.47, z)
    q = dict(pel=pel, yaw=yaw, lean=1.18, roll=0.0, head=head, head_yaw=0.0)
    for side, sg, ph in (("R", 1, 0.0), ("L", -1, 0.5)):
        u = math.sin(2 * PI * (s + ph))
        lift = max(0.0, math.cos(2 * PI * (s + ph))) * 0.05
        q["hand" + side] = pel + f * (0.50 + 0.10 * u) + r * (0.16 * sg) + v(0, -0.45 + lift, 0)
        kn = pel + f * (0.02 - 0.10 * u) + r * (0.11 * sg)
        kn[1] = 0.07 + lift
        q["knee_t" + side] = kn
        ft = pel - f * 0.36 + r * (0.12 * sg) - f * 0.10 * u
        ft[1] = 0.10 + lift
        q["foot" + side] = ft
    return q


def seated_edge(x, z, yaw=0.0, lean=0.10, head=0.10, head_yaw=0.0, seat=0.62):
    """Sentado no parapeito, pernas penduradas para fora (+z), mãos apoiadas no parapeito ao lado das ancas."""
    f, r = r3d.basis(yaw)
    pel = v(x, seat + 0.10, z)
    q = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=head, head_yaw=head_yaw)
    for side, sg in (("R", 1), ("L", -1)):
        ft = pel + f * 0.38 + r * (0.12 * sg)
        ft[1] = 0.30
        q["foot" + side] = ft
        q["knee_t" + side] = pel + f * 0.45 + r * (0.13 * sg) + v(0, 0.1, 0)
        hnd = pel + r * (0.24 * sg) - f * 0.04
        hnd[1] = seat + 0.02
        q["hand" + side] = hnd
    return q


# ================================================================ 1.1 · a rua (0–5.2): ETHAN à porta, RYAN à cerca, geral
E_DOOR = ((L.ETHAN_HOUSE[0] + L.ETHAN_HOUSE[1]) / 2, L.ETHAN_HOUSE[2] - 0.6)
# já a andar no frame 0, logo à saída dos degraus do alpendre (os degraus acabam em z = -1.2)
WALK11 = Walk([(-0.6, E_DOOR[0], -1.30), (0.6, E_DOOR[0], -2.0), (5.2, -1.05, -1.72)],
              [(-0.6, PI), (0.5, PI + 0.3), (1.6, PI / 2 + 0.1), (5.2, PI / 2)], stride=0.62, t_start=-0.6,
              t_stop=5.2)
CAM11A = CamTrack([(0.0, v(E_DOOR[0] + 2.2, 1.45, -6.2), v(E_DOOR[0] + 0.2, 1.05, -1.4), 34.0),
                   (2.1, v(E_DOOR[0] + 2.6, 1.40, -5.8), v(E_DOOR[0] + 0.9, 1.00, -1.8), 34.0)])
CAM11B = CamTrack([(2.1, v(1.9, 1.35, -6.3), v(0.95, 0.98, -1.45), 30.0),
                   (3.6, v(1.9, 1.35, -6.0), v(0.95, 1.00, -1.45), 29.0)])
CAM11 = CamTrack([(3.6, v(8.5, 5.2, -21.0), v(-1.0, 2.0, 0.5), 42.0),
                  (5.2, v(7.4, 3.9, -17.5), v(-0.8, 1.4, -0.5), 40.0)])


def ryan_wait_pose(t):
    q = stand(1.10, -1.50, PI + 0.55, hip=HIP, lean=0.02, head=0.06)
    wave = ramp(t, 2.3, 2.6) * (1 - ramp(t, 4.4, 4.9))
    if wave > 0:
        f, r = r3d.basis(q["yaw"])
        top = shoulder(q, "R") + v(0, 0.46, 0) + r * 0.16 + f * 0.10 + r * 0.09 * math.sin(2 * PI * 2.0 * t)
        q["handR"] = swing(q, "R", hang(q, "R"), top, wave, ctrl=0.45)   # sobe pela frente (cotovelo sem saltos)
    return q


def street_shot(cam, t):
    s, ctx = new_surface()
    L.street_day(ctx, cam, t)
    qe = walk_pose(WALK11, t, AGE)
    qr = ryan_wait_pose(t)
    people = sorted([(cam.depth(qr["pel"]), "ryan", qr, RYAN_16),
                     (cam.depth(qe["pel"]), "ethan", qe, ETHAN_16)], key=lambda it: -it[0])
    near = 1 if cam.pos[0] > L.FENCE_X else -1
    for far_pass in (True, False):                     # quem está do lado de lá da cerca desenha-se antes dela
        for d, name, q, o in people:
            if ((q["pel"][0] - L.FENCE_X) * near < 0) == far_pass:
                shadow_at(ctx, cam, q["pel"][0], q["pel"][2], 0.28, 0.25)
                fig(ctx, cam, name, q, o, AGE)
        if far_pass:
            L.fence(ctx, cam)
    day_grade(ctx)
    return s, ctx


def shot11a(t):
    s, ctx = street_shot(CAM11A(t), t)
    tag(ctx, "ETHAN", t, 0.0, 2.1)
    return s


def shot11b(t):
    s, ctx = street_shot(CAM11B(t), t)
    tag(ctx, "RYAN", t, 2.1, 3.6, side="R")
    return s


def shot11(t):
    return street_shot(CAM11(t), t)[0]


# ================================================================ 1.2 · o buraco na cerca (5.2–11.6)
CAM12 = CamTrack([(5.2, v(3.4, 1.05, -3.9), v(0.0, 0.55, -1.70), 40.0),
                  (8.6, v(3.2, 1.05, -3.6), v(0.25, 0.60, -1.65), 40.0),
                  (11.6, v(2.8, 1.25, -3.4), v(0.6, 0.85, -0.9), 44.0)])
HZ = (L.HOLE[0] + L.HOLE[1]) / 2


CRAWL_D = 0.46                         # avanço por ciclo de gatinhar (m)
CRAWL_X0, CRAWL_X1, CRAWL_T0, CRAWL_T1 = -1.10, 0.66, 5.30, 8.20


def crawl_planted(x, z, s, head=-0.70):
    """De gatas a avançar em +x com mãos e joelhos ASSENTES no chão (cada apoio fica parado enquanto o corpo
    passa por cima e salta para o apoio seguinte): mão direita com joelho esquerdo e vice-versa."""
    yaw = PI / 2
    f, r = r3d.basis(yaw)
    pel = v(x, 0.42, z)
    q = dict(pel=pel, yaw=yaw, lean=1.28, roll=0.0, head=head, head_yaw=0.0)
    for side, sg, ph_h, ph_k in (("R", 1, 0.0, 0.5), ("L", -1, 0.5, 0.0)):
        for kind, ph, off, y0 in (("hand", ph_h, 0.46, 0.04), ("foot", ph_k, -0.36, 0.09)):
            m = s + ph
            n = math.floor(m)
            u = m - n
            base = lambda k: CRAWL_X0 + CRAWL_D * (k - ph + 0.325) + off
            if u < 0.65:
                bx, lift = base(n), 0.0
            else:
                w = ease((u - 0.65) / 0.35)
                bx, lift = base(n) + (base(n + 1) - base(n)) * w, math.sin(PI * w) * 0.06
            q[kind + side] = v(bx, y0 + lift, z) + r * ((0.16 if kind == "hand" else 0.11) * sg)
        q["knee_t" + side] = v(x + 0.05, 0.0, z) + r * (0.11 * sg)
    return q


def crawl_at(t):
    x = CRAWL_X0 + (CRAWL_X1 - CRAWL_X0) * clamp((t - CRAWL_T0) / (CRAWL_T1 - CRAWL_T0))
    return crawl_planted(x, HZ, (x - CRAWL_X0) / CRAWL_D)


def _kneel_up():
    q = dict(pel=v(0.86, 0.40, HZ), yaw=PI / 2 + 0.2, lean=0.30, roll=0.0, head=-0.25, head_yaw=0.0)
    q["footL"] = v(0.50, 0.08, HZ - 0.10)
    q["knee_tL"] = v(0.86, 0.0, HZ - 0.10)
    q["footR"] = v(1.12, 0.07, HZ + 0.16)
    q["knee_tR"] = v(1.20, 0.6, HZ + 0.16)
    q["handL"] = v(1.05, 0.40, HZ + 0.12)
    q["handR"] = v(1.05, 0.60, HZ + 0.05)
    return q


E_STAND = stand(1.00, HZ + 0.02, PI / 2 + 0.35, hip=HIP, lean=0.03, head=-0.10)
R_CROUCH = crouch(1.82, HZ + 0.35, -PI / 2 - 0.35, head=0.10, lean=0.80, low=1.0)
R_STAND = stand(1.84, HZ + 0.32, -PI / 2 - 0.45, hip=HIP, lean=0.05, head=0.05)
E_TRACK = PoseTrack([(CRAWL_T1, crawl_at(CRAWL_T1)), (8.65, _kneel_up()), (9.20, E_STAND)])
R_TRACK = PoseTrack([(8.15, R_CROUCH), (8.95, R_STAND)])
E_RUN = Walk([(9.25, 1.00, HZ + 0.02), (9.7, 1.05, HZ + 0.5), (11.8, 0.85, 3.3)],
             [(9.25, PI / 2 + 0.35), (9.6, 0.15), (11.8, 0.0)], stride=0.80, t_start=9.25)
R_RUN = Walk([(9.15, 1.84, HZ + 0.32), (9.6, 1.84, HZ + 0.8), (11.8, 1.80, 3.6)],
             [(9.15, -PI / 2 - 0.45), (9.45, 0.0), (11.8, 0.0)], stride=0.80, t_start=9.15)


def hold_point(t):
    """Mãos dadas: do chão (o Ryan agarra a mão do Ethan) até à altura do peito enquanto se levantam."""
    a = R_CROUCH["pel"] + r3d.basis(R_CROUCH["yaw"])[0] * 0.50 + v(0, -0.10, 0)
    b = v(1.42, 0.92, HZ + 0.20)
    return a + (b - a) * ramp(t, 8.2, 9.0)


def ethan12(t):
    """De gatas pelo buraco (5.3–8.2), levanta-se puxado pelo Ryan (8.2–9.2), corre para o quintal (9.25–)."""
    if t < CRAWL_T1:
        q = crawl_at(t)
        k = ramp(t, 7.75, 8.15)                     # a mão direita sobe para a do Ryan
        if k > 0:
            q["handR"] = q["handR"] + (hold_point(t) - q["handR"]) * k
        return q
    if t < 9.25:
        q = E_TRACK(t)
        rel = ramp(t, 9.0, 9.25)
        q["handR"] = hold_point(t) + (q["handR"] - hold_point(t)) * rel
        return q
    return walk_pose(E_RUN, t, AGE, amp=0.34, lean=0.12)


def ryan12(t):
    q = R_TRACK(t) if t < 9.15 else walk_pose(R_RUN, t, AGE, amp=0.34, lean=0.12)
    if t < 9.15:
        k = ramp(t, 7.2, 7.8) * (1 - ramp(t, 9.0, 9.15))
        q["handR"] = q["handR"] + (hold_point(t) - q["handR"]) * k
    elif t < 9.4:
        q = pmix(R_STAND, q, ramp(t, 9.15, 9.4))
    return q


def shot12(t):
    cam = CAM12(t)
    s, ctx = new_surface()
    L.street_day(ctx, cam, t)
    qe = ethan12(t)
    qr = ryan12(t)
    if t > 9.25 and t < 9.5:
        qe = pmix(E_STAND, qe, ramp(t, 9.25, 9.5))
    head_x = qe["pel"][0] + (0.45 if t < CRAWL_T1 else 0.0)
    if head_x < 0.0:                                 # a cabeça ainda do lado de lá da cerca
        fig(ctx, cam, "ethan", qe, ETHAN_16, AGE)
        L.fence(ctx, cam)
        people = [("ryan", qr, RYAN_16)]
    else:
        L.fence(ctx, cam)
        people = [("ethan", qe, ETHAN_16), ("ryan", qr, RYAN_16)]
    for name, q, o in sorted(people, key=lambda p: -cam.depth(p[1]["pel"])):
        shadow_at(ctx, cam, q["pel"][0], q["pel"][2], 0.30, 0.25)
        fig(ctx, cam, name, q, o, AGE)
    day_grade(ctx)
    return s


# ================================================================ 1.3 · escola (11.6–14.8)
WALK13E = Walk([(11.0, -0.45, -16.0), (15.0, -0.45, -9.2)], [(11.0, 0.0), (15.0, 0.0)], stride=0.58)
WALK13R = Walk([(11.0, 0.45, -16.2), (15.0, 0.45, -9.4)], [(11.0, 0.0), (15.0, 0.0)], stride=0.58)
EXTRAS13 = [Walk([(11.0, x, z), (15.0, x, z + 6.4)], [(11.0, 0.0), (15.0, 0.0)], stride=0.6)
            for x, z in ((-1.8, -12.5), (1.6, -11.0), (-0.9, -9.0), (2.4, -14.0), (-2.4, -15.5), (0.2, -6.5))]
CAM13 = CamTrack([(11.6, v(1.4, 1.55, -21.0), v(0.0, 1.6, -4.0), 42.0),
                  (14.8, v(1.0, 1.65, -18.8), v(0.0, 1.9, 0.0), 42.0)])


def shot13(t):
    cam = CAM13(t)
    s, ctx = new_surface()
    L.school_ext(ctx, cam)
    people = [("ethan", walk_pose(WALK13E, t, AGE), ETHAN_16_BAG), ("ryan", walk_pose(WALK13R, t, AGE), RYAN_16_BAG)]
    for i, wk in enumerate(EXTRAS13):
        o = dict(extra(i), backpack=(0.30, 0.30, 0.34))
        people.append((f"x{i}", walk_pose(wk, t, AGE), o))
    people.sort(key=lambda p: -cam.depth(p[1]["pel"]))
    for name, q, o in people:
        shadow_at(ctx, cam, q["pel"][0], q["pel"][2], 0.26, 0.22)
        fig(ctx, cam, name, q, o, AGE)
    day_grade(ctx)
    return s


# ================================================================ 1.4 · autocarro (14.8–15.7)
CAM14 = CamTrack([(14.8, v(-0.25, 1.55, -0.70), v(0.35, 0.95, 6.0), 52.0),
                  (15.7, v(-0.25, 1.53, -0.55), v(0.35, 0.95, 6.0), 52.0)])
BUS_ROWS = {2: [("ethan", 0.82, ETHAN_16, 0.55), ("ryan", 0.48, RYAN_16, -0.45)],
            4: [("x0", -0.80, extra(0), 0.0), ("x1", 0.70, extra(3), 0.2)],
            5: [("x2", -0.55, extra(2), -0.2)],
            6: [("x3", 0.80, extra(1), 0.3), ("x4", -0.85, extra(4), 0.0)]}


def bus_seat_pose(x, row, head_yaw):
    zb = -1.0 + 0.6 + row * 1.0
    q = sit(x, zb - 0.16, PI, seat=0.52, lean=0.06, head=0.06, knee=0.42, spread=0.10)
    q["head_yaw"] = head_yaw
    return q


def shot14(t):
    cam = CAM14(t)
    s, ctx = new_surface()

    def seats(c, row):
        for name, x, o, hy in BUS_ROWS.get(row, []):
            q = bus_seat_pose(x, row, hy + (0.1 * math.sin(t * 2.0) if name == "ryan" else 0.0))
            fig(c, cam, name, q, o, AGE)
    L.bus_interior(ctx, cam, t, seats)
    day_grade(ctx, 0.05, 0.30)
    return s


# ================================================================ 1.5 · a tabela partida (15.7–19.9)
CAM15 = CamTrack([(15.7, v(-4.2, 1.45, -3.8), v(0.2, 1.85, 4.2), 42.0),
                  (19.9, v(-3.8, 1.40, -3.2), v(0.2, 1.85, 4.2), 42.0)])
T_SHOT = 16.7          # o Ryan lança
T_RIM = 17.55          # a bola bate no aro torto


def ryan15(t):
    q = stand(0.7, 2.6, 0.12, hip=HIP, lean=0.04, head=-0.25)
    jump = math.sin(PI * clamp((t - (T_SHOT - 0.25)) / 0.6))
    q["pel"] = q["pel"] + v(0, 0.22 * jump, 0)
    for k in ("footL", "footR"):
        q[k] = q[k] + v(0, 0.22 * jump, 0)
    f, r = r3d.basis(q["yaw"])
    up = ramp(t, T_SHOT - 0.6, T_SHOT - 0.2)
    rel = ramp(t, T_SHOT - 0.05, T_SHOT + 0.15)
    for side, sg in (("R", 1), ("L", -1)):
        low = hang(q, side)
        load = shoulder(q, side) + v(0, 0.18, 0) + f * 0.22 + r * (0.05 * sg)
        hi = shoulder(q, side) + v(0, 0.52, 0) + f * 0.18 + r * (0.02 * sg)
        hnd = low + (load - low) * up
        hnd = hnd + (hi - hnd) * rel
        down = ramp(t, T_SHOT + 0.9, T_SHOT + 1.5)
        q["hand" + side] = hnd + (low - hnd) * down
    return q


def ethan15(t):
    q = stand(-1.25, 1.6, 0.35, hip=HIP, lean=0.02, head=0.0)
    laugh = ramp(t, T_RIM + 0.15, T_RIM + 0.45)
    q["head"] = -0.10 - 0.35 * laugh + 0.06 * laugh * math.sin(2 * PI * 4 * t)
    q["lean"] = 0.02 - 0.08 * laugh
    f, r = r3d.basis(q["yaw"])
    q["handR"] = hang(q, "R") + (q["pel"] + f * 0.20 + v(0, 0.05, 0) + r * 0.05 - hang(q, "R")) * laugh   # mão na barriga
    return q


def ball15(t):
    a = v(0.75, 2.35, 2.75)
    rim = v(1.15, 3.05, 4.65)
    if t < T_SHOT:
        return None
    if t < T_RIM:
        k = (t - T_SHOT) / (T_RIM - T_SHOT)
        return a + (rim - a) * k + v(0, 1.25 * math.sin(PI * k), 0)
    # ressalto para trás e para o lado, a cair
    u = t - T_RIM
    p = rim + v(0.9 * u, 2.2 * u - 4.9 * u * u, -1.6 * u)
    if p[1] < 0.12:
        p[1] = 0.12 + abs(math.sin(u * 6)) * 0.3 * math.exp(-u)
    return p


def shot15(t):
    cam = CAM15(t)
    s, ctx = new_surface()
    L.shop_back(ctx, cam, ball=None)
    for name, q, o in sorted([("ryan", ryan15(t), RYAN_16), ("ethan", ethan15(t), ETHAN_16)],
                             key=lambda p: -cam.depth(p[1]["pel"])):
        shadow_at(ctx, cam, q["pel"][0], q["pel"][2], 0.28, 0.25)
        fig(ctx, cam, name, q, o, AGE, eyes="sleep" if (name == "ethan" and t > T_RIM + 0.2) else "open")
    b = ball15(t)
    if b is None:                                   # antes do lançamento: a bola nas mãos do Ryan
        qr = ryan15(t)
        f, _ = r3d.basis(qr["yaw"])
        b = (np.asarray(qr["handL"]) + np.asarray(qr["handR"])) / 2 + f * 0.10
    if b is not None:
        L.shop_back(ctx, cam, ball=b) if False else _ball(ctx, cam, b)
    day_grade(ctx, 0.25, 0.30)
    return s


def _ball(ctx, cam, p):
    x, y = cam.px(p)
    r = 0.12 * cam.scale(p)
    ctx.arc(x, y, r + 1.6, 0, 2 * PI)
    ctx.set_source_rgb(*LINE)
    ctx.fill()
    ctx.arc(x, y, r, 0, 2 * PI)
    ctx.set_source_rgb(0.92, 0.48, 0.16)
    ctx.fill()
    ctx.set_source_rgb(*LINE)
    ctx.set_line_width(1.2)
    ctx.move_to(x - r, y)
    ctx.line_to(x + r, y)
    ctx.move_to(x, y - r)
    ctx.line_to(x, y + r)
    ctx.stroke()


# ================================================================ telhado (1.6–1.11)
PZ = L.ROOF_EDGE_Z - 0.15
EX, RX = -0.36, 0.36


def roof_scene(cam, t, poses, props=True, night_light=True):
    s, ctx = new_surface()
    L.roof_night(ctx, cam, t)
    if props:
        L.roof_props(ctx, cam)
    poses = sorted(poses, key=lambda p: -cam.depth(p[1]["pel"]))
    if cam.pos[2] < L.ROOF_EDGE_Z - 0.3:          # câmara no telhado: as pernas penduradas ficam atrás do parapeito
        for name, q, o, eyes in poses:
            fig(ctx, cam, name, q, o, AGE, only="legs")
        L.parapet(ctx, cam)
        for name, q, o, eyes in poses:
            fig(ctx, cam, name, q, o, AGE, eyes=eyes, only="upper")
    else:                                    # câmara cá fora, em frente: parapeito atrás deles
        L.parapet(ctx, cam)
        for name, q, o, eyes in poses:
            fig(ctx, cam, name, q, o, AGE, eyes=eyes)
    if night_light:
        S.light_mul(ctx, W, H, [(W * 0.5, H * 0.35, 1400, (0.30, 0.26, 0.30), 1.0)], (0.62, 0.64, 0.80))
    S.vignette(ctx, W, H, 0.45)
    return s, ctx


def ethan_roof(t, turn=0.0, head=0.10, laugh=0.0):
    """laugh: riso sem mexer muito a cabeça (ombros aos saltos, cabeça um pouco para baixo, olhos fechados)."""
    bounce = 0.02 * laugh * abs(math.sin(2 * PI * 3.2 * t))
    q = seated_edge(EX, PZ, yaw=0.0 + 0.45 * turn, head=head + 0.10 * laugh, head_yaw=0.25 * turn)
    q["lean"] = 0.10 + 0.10 * laugh
    q["pel"] = q["pel"] + v(0, bounce, 0)
    return q


def ryan_roof(t, turn=0.0, head=0.10, point=0.0, offer=0.0):
    q = seated_edge(RX, PZ, yaw=0.0 - 0.45 * turn, head=head, head_yaw=-0.25 * turn)
    f, r = r3d.basis(q["yaw"])
    if point > 0:                     # aponta para o hospital (à esquerda, ao longe)
        tgt = shoulder(q, "R") + r3d.norm(L.HOSP_FAR + v(0, 30, 0) - shoulder(q, "R")) * 0.56
        q["handR"] = q["handR"] + (tgt - q["handR"]) * point
    if offer > 0:                     # estende a mão para o Ethan
        tgt = v(0.0, 0.98, PZ + 0.30)
        q["handR"] = q["handR"] + (tgt - q["handR"]) * offer
    return q


# 1.6 · plano geral por trás (19.9–26.5)
CAM16 = CamTrack([(19.9, v(0.4, 2.6, -3.6), v(0.0, 0.4, 30.0), 50.0),
                  (26.5, v(0.3, 1.9, -1.9), v(0.0, 0.4, 30.0), 48.0)])


def shot16(t):
    cam = CAM16(t)
    s, ctx = roof_scene(cam, t, [("ethan", ethan_roof(t), ETHAN_16, "open"),
                                  ("ryan", ryan_roof(t, head=0.05 + 0.05 * math.sin(t)), RYAN_16, "open")])
    return s


# 1.7 · teleobjetiva para o hospital velho por cima dos ombros (26.5–29.8)
CAM17 = CamTrack([(26.5, v(0.05, 1.45, 0.75), v(-2.2, 4.5, 60.0), 34.0),
                  (29.8, v(0.05, 1.42, 1.05), v(-3.2, 4.6, 60.0), 24.0)])


def shot17(t):
    cam = CAM17(t)
    s, ctx = roof_scene(cam, t, [("ethan", ethan_roof(t), ETHAN_16, "open"),
                                  ("ryan", ryan_roof(t), RYAN_16, "open")], props=False)
    return s


# 1.8 · o Ryan aponta: "One day, we'll be doctors" (29.8–34.6)
CAM18 = CamTrack([(29.8, v(2.4, 1.45, 0.9), v(-0.3, 0.95, 3.6), 40.0),
                  (34.6, v(2.2, 1.40, 1.2), v(-0.3, 0.95, 3.6), 38.0)])


def shot18(t):
    cam = CAM18(t)
    point = ramp(t, 30.4, 31.0) * (1 - ramp(t, 33.6, 34.3))
    s, ctx = roof_scene(cam, t, [("ethan", ethan_roof(t, turn=ramp(t, 32.0, 33.0)), ETHAN_16, "open"),
                                  ("ryan", ryan_roof(t, turn=0.3 * ramp(t, 32.5, 33.5), point=point), RYAN_16,
                                   "open")])
    return s


# 1.9 · plano a dois de frente (cá fora, no ar): o Ethan ri-se, o Ryan responde e estende a mão (34.6–41.2)
CAM19 = CamTrack([(34.6, v(0.10, 1.25, 6.4), v(0.0, 1.02, 2.9), 30.0),
                  (41.2, v(0.05, 1.22, 5.5), v(0.0, 1.02, 2.9), 28.0)])


def shot19(t):
    cam = CAM19(t)
    laugh = ramp(t, 35.2, 35.6) * (1 - ramp(t, 37.3, 37.9))
    offer = ramp(t, 40.2, 40.9)
    s, ctx = roof_scene(cam, t, [("ethan", ethan_roof(t, turn=1.0, laugh=laugh), ETHAN_16,
                                  "sleep" if laugh > 0.5 else "open"),
                                 ("ryan", ryan_roof(t, turn=1.0, offer=offer), RYAN_16,
                                  "sleep" if 39.4 < t < 40.1 else "open")])
    return s


# 1.11 · o aperto de mão contra a cidade; a câmara recua e sobe; fade (41.2–50.0)
HS = v(0.0, 0.98, PZ + 0.30)
CAM111 = CamTrack([(41.2, v(0.15, 1.15, 1.05), v(0.0, 0.95, 6.0), 34.0),
                   (44.0, v(0.15, 1.20, 0.75), v(0.0, 0.95, 6.0), 36.0),
                   (50.0, v(0.4, 3.4, -4.2), v(0.0, 0.6, 30.0), 50.0)])


def shot111(t):
    cam = CAM111(t)
    k = ramp(t, 41.2, 41.8)
    shake = v(0, 0.025 * math.sin(2 * PI * 2.2 * (t - 41.8)) * (ramp(t, 41.8, 42.0) - ramp(t, 43.2, 43.6)), 0)
    qe = ethan_roof(t, turn=1.0)
    qr = ryan_roof(t, turn=1.0, offer=1.0)
    qe["handR"] = qe["handR"] + (HS + v(-0.02, 0, 0) - qe["handR"]) * k + shake
    qr["handR"] = HS + v(0.02, 0, 0) + shake
    rel = ramp(t, 44.2, 45.0)                        # soltam as mãos e ficam a olhar a cidade
    if rel > 0:
        e0, r0 = ethan_roof(t, turn=1.0 - rel), ryan_roof(t, turn=1.0 - rel)
        qe["handR"] = qe["handR"] + (e0["handR"] - qe["handR"]) * rel
        qr["handR"] = qr["handR"] + (r0["handR"] - qr["handR"]) * rel
        qe["yaw"], qr["yaw"] = e0["yaw"], r0["yaw"]
        qe["head_yaw"], qr["head_yaw"] = e0["head_yaw"], r0["head_yaw"]
    s, ctx = roof_scene(cam, t, [("ethan", qe, ETHAN_16, "open"), ("ryan", qr, RYAN_16, "open")])
    if t > 48.6:
        ctx.set_source_rgba(0, 0, 0, ramp(t, 48.6, 49.9))
        ctx.paint()
    return s


SHOTS = [(0.0, 2.1, shot11a, "ETHAN à porta"), (2.1, 3.6, shot11b, "RYAN à cerca"), (3.6, 5.2, shot11, "rua"),
         (5.2, 11.6, shot12, "buraco na cerca"), (11.6, 14.8, shot13, "escola"),
         (14.8, 15.7, shot14, "autocarro"), (15.7, 19.9, shot15, "tabela partida"), (19.9, 26.5, shot16, "telhado"),
         (26.5, 29.8, shot17, "hospital velho"), (29.8, 34.6, shot18, "Ryan aponta"), (34.6, 41.2, shot19, "Ethan ri / catch me"),
         (41.2, 50.01, shot111, "aperto de mão")]
CUTS = [a for a, *_ in SHOTS]
KEYS = [("1.1a", 1.2, "ETHAN sai de casa (portadas e porta azuis). «Ethan and Ryan grew up on the same street.»"),
        ("1.1b", 2.9, "RYAN acena do quintal dele, junto à cerca (portadas vermelhas)."),
        ("1.1c", 4.4, "Plano geral da rua: as duas casas lado a lado e a cerca. «Two houses, one fence…»"),
        ("1.2", 7.0, "O buraco na cerca: o Ethan passa de gatas, o Ryan agachado estende-lhe a mão. "
                     "«…a hole in that fence they had made themselves»"),
        ("1.3", 13.6, "Escola: os dois a subir o caminho lado a lado, de mochila, entre colegas. «Same school.»"),
        ("1.4", 15.3, "Autocarro escolar: no mesmo banco (Ethan à janela). «Same bus.»"),
        ("1.5", 17.75, "Traseiras da mercearia: tabela torta, aro dobrado; a bola bate no aro e o Ethan ri-se."),
        ("1.6", 23.0, "Noite, telhado do prédio do Ryan: sentados no parapeito, a cidade toda iluminada."),
        ("1.7", 28.4, "Por cima dos ombros, ao longe: as luzes do hospital velho e a cruz vermelha."),
        ("1.8", 31.6, "«One day, we'll be doctors. Same hospital.» O Ryan aponta para o hospital."),
        ("1.9", 36.4, "De frente, virados um para o outro: o Ethan ri-se («You'd faint…»)…"),
        ("1.9b", 40.9, "…«Then you'll have to catch me.» e o Ryan estende a mão."),
        ("1.10", 42.6, "O aperto de mão contra a cidade (imagem-chave, volta nos caps. 4 e 8); "
                       "a câmara recua e sobe; fade.")]
