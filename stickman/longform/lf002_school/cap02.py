"""LF002 · cap. 2 · The letters (1:03–2:01). Ethan e Ryan aos 18 anos.

2.1  rua de manhã, dois anos depois: o carteiro (farda caqui, boné, mala) vem pelo passeio
2.2  põe um envelope na caixa do Ethan (azul) · 2.2b e na do Ryan (vermelha), levanta a bandeirinha
2.3  inserts: envelope na caixa azul · envelope na caixa vermelha (mesmo papel, mesmo lacre vermelho)
2.4  os dois saem de casa ao mesmo tempo e vão às caixas
2.5  junto à cerca, um de cada lado, olham um para o outro; abrem os envelopes
2.6  ETHAN: a carta ACCEPTED · 2.7 RYAN: a carta REJECTED
2.8  cozinha do Ethan: a mãe lê duas vezes e chora de alegria
2.9  cozinha do Ryan: o pai olha para a carta, olha para ele, não diz nada
2.10 noite: o telhado vazio
2.11 estação: o Ethan com a mala no cais · 2.12 ETHAN olha para a entrada · 2.13 a entrada vazia · 2.14 o comboio parte
"""
from lf_core import *   # noqa: F401,F403
import sets_lf as L

DUR = 58.0
VO_AT = 0.6
AGE = "18"
HIP = hip(AGE)

ETHAN_18 = dict(top=ETHAN_C, sleeve="long", pants=D.JEANS, shoes=D.SNEAK)
ETHAN_18_TRAVEL = dict(ETHAN_18, backpack=(0.10, 0.27, 0.60))
RYAN_18 = dict(top=RYAN_C, sleeve="long", pants=(0.22, 0.22, 0.26), shoes=D.SNEAK, hood=RYAN_C)
MOM = dict(top=(0.86, 0.62, 0.50), sleeve="long", pants=(0.36, 0.30, 0.34), shoes=D.SHOE, hair=(0.38, 0.24, 0.14),
           bun=True)
DAD = dict(top=(0.42, 0.46, 0.36), sleeve="long", pants=(0.30, 0.30, 0.33), shoes=D.SHOE, hair=(0.58, 0.58, 0.58))
POSTMAN = dict(top=(0.62, 0.54, 0.38), sleeve="short", pants=(0.30, 0.26, 0.20), shoes=D.SHOE, cap=(0.34, 0.27, 0.17),
               satchel=(0.46, 0.31, 0.18))
GREEN_STAMP = (0.10, 0.55, 0.22)
MOM_SEAT = (-0.72, 0.90)
DAD_SEAT = (0.72, 0.90)
RED_STAMP = (0.80, 0.10, 0.12)


def tag(ctx, name, t, t0, t1, side="L"):
    name_tag(ctx, name, ramp(t, t0, t0 + 0.25) * (1 - ramp(t, t1 - 0.2, t1)), side)


def grade(ctx, warm=0.10, vig=0.28):
    if warm:
        ctx.set_source_rgba(1.0, 0.85, 0.6, warm * 0.35)
        ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)
    S.vignette(ctx, W, H, vig)


def holding_letter(q, dist=0.30, up=0.0, tilt=0.35, w=0.30, h=0.40, age=AGE):
    """Carta segura com as duas mãos à frente do peito: devolve (pose com as mãos nos cantos, centro, ex, ey)."""
    f, r = r3d.basis(q["yaw"])
    sh = (shoulder(q, "L") + shoulder(q, "R")) / 2
    c = sh + f * dist + v(0, -0.22 + up, 0)
    ey = r3d.norm(v(0, -1, 0) * math.cos(tilt) - f * math.sin(tilt))
    ex = r
    q = dict(q)
    q["handL"] = c - ex * (w / 2 - 0.02) + ey * (h / 2 - 0.02)
    q["handR"] = c + ex * (w / 2 - 0.02) + ey * (h / 2 - 0.02)
    return q, c, ex, ey


# ================================================================ 2.1 · o carteiro chega (0–4.2)
POST_WALK = Walk([(-0.8, -13.2, -6.9), (4.2, -8.0, -6.25), (4.6, -8.0, -6.25)],
                 [(-0.8, PI / 2), (3.4, PI / 2), (4.2, 0.0)], stride=0.62, t_start=-0.8, t_stop=4.2)
CAM21 = CamTrack([(0.0, v(6.5, 3.6, -20.0), v(-4.0, 1.6, -3.0), 42.0),
                  (4.2, v(5.5, 3.2, -18.5), v(-5.0, 1.5, -3.5), 40.0)])


def postman_pose(t, wk=POST_WALK, deliver=None):
    q = walk_pose(wk, t)
    if deliver is not None:                          # mão direita a meter o envelope na caixa
        k = ramp(t, deliver[0], deliver[0] + 0.4) * (1 - ramp(t, deliver[1], deliver[1] + 0.4))
        tgt = v(deliver[2][0], 1.18, deliver[2][1] - 0.30)
        q["handR"] = swing(q, "R", q["handR"], tgt, k, ctrl=0.4)
    return q


def person_item(cam, name, q, o, age, before=None, after=None):
    def fn(ctx):
        shadow_at(ctx, cam, q["pel"][0], q["pel"][2], 0.28, 0.25)
        fig(ctx, cam, name, q, o, age, before=before)
        if after:
            after(ctx)
    return (cam.depth(q["pel"]), fn, ("pt", np.asarray(q["pel"], float)))


def street(cam, t, people, mail=None, grade_k=0.10):
    s, ctx = new_surface()
    L.street_day(ctx, cam, t, mail=mail, boxes=False)
    L.layer(ctx, cam, [person_item(cam, name, q, o, age) for name, q, o, age in people], mail)
    grade(ctx, grade_k)
    return s, ctx


def shot21(t):
    return street(CAM21(t), t, [("post", postman_pose(t), POSTMAN, "adult")])[0]


# ================================================================ 2.2 · as duas caixas (4.2–8.4)
CAM22A = CamTrack([(4.2, v(-4.4, 1.50, -8.2), v(-8.0, 1.10, -5.9), 34.0),
                   (6.3, v(-4.7, 1.48, -7.9), v(-8.0, 1.12, -5.9), 32.0)])
POST_B = Walk([(6.0, 9.4, -6.25), (6.4, 9.4, -6.25)], [(6.0, 0.0), (6.4, 0.0)], stride=0.62)
CAM22B = CamTrack([(6.3, v(13.0, 1.50, -8.2), v(9.4, 1.10, -5.9), 34.0),
                   (8.4, v(12.7, 1.48, -7.9), v(9.4, 1.12, -5.9), 32.0)])


def shot22a(t):
    flag = ramp(t, 5.6, 5.9)
    mail = {"ethan": dict(open_=ramp(t, 4.5, 4.8) * (1 - ramp(t, 5.3, 5.6)), letter=t > 5.0, flag_up=flag)}
    return street(CAM22A(t), t, [("post", postman_pose(t, deliver=(4.5, 5.2, L.E_MAIL)), POSTMAN, "adult")],
                  mail=mail)[0]


def shot22b(t):
    flag = ramp(t, 7.7, 8.0)
    mail = {"ethan": dict(flag_up=1.0, letter=True),
            "ryan": dict(open_=ramp(t, 6.6, 6.9) * (1 - ramp(t, 7.4, 7.7)), letter=t > 7.1, flag_up=flag)}
    q = postman_pose(t, wk=POST_B, deliver=(6.6, 7.3, L.R_MAIL))
    return street(CAM22B(t), t, [("post", q, POSTMAN, "adult")], mail=mail)[0]


# ================================================================ 2.3 · inserts dos envelopes (8.4–13.4)
def mail_insert(t, who, t0, t1):
    x, z = L.E_MAIL if who == "ethan" else L.R_MAIL
    k = clamp((t - t0) / (t1 - t0))
    cam = look(v(x + 0.25 - 0.10 * k, 1.42, z - 0.95 + 0.12 * k), v(x, 1.17, z - 0.20), 30.0)
    s, ctx = new_surface()
    mail = {"ethan": dict(flag_up=1.0, open_=1.0, letter=who != "ethan"),
            "ryan": dict(flag_up=1.0, open_=1.0, letter=who != "ryan")}
    L.street_day(ctx, cam, t, mail=mail, boxes=False)
    L.layer(ctx, cam, [], mail)
    zf = z - 0.262
    L.envelope(ctx, cam, v(x, 1.165, zf + 0.06), v(1, 0, 0), r3d.norm(v(0, -1.0, -0.30)), w=0.22, h=0.15, back=True)
    grade(ctx, 0.12, 0.40)
    return s


def shot23a(t):
    return mail_insert(t, "ethan", 8.4, 10.9)


def shot23b(t):
    return mail_insert(t, "ryan", 10.9, 13.4)


# ================================================================ 2.4 · saem de casa ao mesmo tempo (13.4–17.2)
E_DOOR_X = (L.ETHAN_HOUSE[0] + L.ETHAN_HOUSE[1]) / 2
R_DOOR_X = (L.RYAN_HOUSE[0] + L.RYAN_HOUSE[1]) / 2
E_OUT = Walk([(12.6, E_DOOR_X, -1.30), (15.2, E_DOOR_X, -5.7), (16.4, L.E_MAIL[0] + 0.45, -6.3),
              (17.4, L.E_MAIL[0] + 0.45, -6.3)],
             [(12.6, PI), (15.2, PI), (16.0, 2 * PI - 0.85), (17.4, 2 * PI - 0.85)], stride=0.62, t_start=12.6,
             t_stop=16.4)
R_OUT = Walk([(12.7, R_DOOR_X, -1.30), (15.3, R_DOOR_X, -5.7), (16.5, L.R_MAIL[0] - 0.45, -6.3),
              (17.5, L.R_MAIL[0] - 0.45, -6.3)],
             [(12.7, PI), (15.3, PI), (16.1, 0.85), (17.5, 0.85)], stride=0.62, t_start=12.7, t_stop=16.5)
CAM24 = CamTrack([(13.4, v(4.0, 4.2, -21.0), v(0.0, 1.6, -2.0), 46.0),
                  (17.2, v(3.5, 3.6, -19.0), v(0.0, 1.4, -3.0), 44.0)])


def reach_mail(q, mx, mz, k):
    if k <= 0:
        return q
    q = dict(q)
    q["handR"] = swing(q, "R", q["handR"], v(mx, 1.16, mz - 0.30), k, ctrl=0.4)
    return q


def shot24(t):
    qe = reach_mail(walk_pose(E_OUT, t, AGE), *L.E_MAIL, ramp(t, 16.3, 16.8))
    qr = reach_mail(walk_pose(R_OUT, t, AGE), *L.R_MAIL, ramp(t, 16.4, 16.9))
    mail = {"ethan": dict(flag_up=1.0, open_=ramp(t, 16.5, 16.8), letter=t < 17.0),
            "ryan": dict(flag_up=1.0, open_=ramp(t, 16.6, 16.9), letter=t < 17.1)}
    return street(CAM24(t), t, [("ethan", qe, ETHAN_18, AGE), ("ryan", qr, RYAN_18, AGE)], mail=mail)[0]


# ================================================================ 2.5 · junto às caixas, olham um para o outro (17.2–21.2)
# (pedido do dono: já não vão à cerca; cada um abre a carta dentro de casa)
E_BOX = (L.E_MAIL[0] + 0.45, -6.3)
R_BOX = (L.R_MAIL[0] - 0.45, -6.3)
CAM25 = CamTrack([(17.2, v(0.0, 1.60, -22.0), v(0.0, 1.30, -5.0), 42.0),
                  (21.2, v(0.0, 1.55, -20.5), v(0.0, 1.28, -5.0), 42.0)])


def box_look(who, t):
    """Junto à caixa, envelope na mão direita, vira-se para o outro do lado de lá da rua dos terrenos."""
    x, z = E_BOX if who == "ethan" else R_BOX
    turn = ramp(t, 17.3, 17.9)
    y0 = -0.85 if who == "ethan" else 0.85
    y1 = PI / 2 + 0.15 if who == "ethan" else -PI / 2 - 0.15
    q = stand(x, z, y0 + (y1 - y0) * turn, hip=HIP, lean=0.02, head=0.04)
    q["handR"] = hang(q, "R", fwd=0.20, down=0.40)
    q["handL"] = hang(q, "L")
    return q


def shot25(t):
    cam = CAM25(t)
    s, ctx = new_surface()
    mail = {"ethan": dict(flag_up=1.0), "ryan": dict(flag_up=1.0)}
    L.street_day(ctx, cam, t, mail=mail, boxes=False)
    items = []
    for who, o in (("ethan", ETHAN_18), ("ryan", RYAN_18)):
        q = box_look(who, t)

        def after(c, q=q):
            L.envelope(c, cam, np.asarray(q["handR"]) + v(0, -0.02, 0), r3d.basis(q["yaw"])[1], v(0, -1, 0),
                       w=0.22, h=0.14, back=True)
        items.append(person_item(cam, who, q, o, AGE, after=after))
    L.layer(ctx, cam, items, mail)
    grade(ctx)
    return s


# ================================================================ 2.5b · cada um abre a carta em casa (21.2–25.2)
OPEN_E, OPEN_R = 21.45, 23.45


def opening(base, t, t_open):
    """Envelope fechado na mão -> abre e lê (cabeça para baixo, carta à frente)."""
    q = dict(base)
    q["head"] = 0.05 + 0.40 * ramp(t, t_open, t_open + 0.6)
    k = ramp(t, t_open, t_open + 0.7)
    if k <= 0:
        q["handR"] = hang(q, "R", fwd=0.20, down=0.40)
        q["handL"] = hang(q, "L")
        return q, None
    ql, c, ex, ey = holding_letter(q, dist=0.30, up=0.02, tilt=0.55)
    q["handR"] = hang(q, "R", fwd=0.20, down=0.40) * (1 - k) + ql["handR"] * k
    q["handL"] = hang(q, "L") * (1 - k) + ql["handL"] * k
    return q, (c, ex, ey)


def ethan_home():
    return stand(-0.25, 1.75, PI + 0.55, hip=HIP, lean=0.02, head=0.05)


def ryan_home():
    return stand(0.30, -0.35, 0.25, hip=HIP, lean=0.02, head=0.05)


def mom_wait(t):
    q = sit(MOM_SEAT[0], MOM_SEAT[1], PI / 2, seat=0.46, lean=0.15, head=-0.12)
    q["head_yaw"] = -0.85                             # a olhar para o Ethan
    q["handL"] = v(-0.40, 0.79, 0.72)
    q["handR"] = v(-0.40, 0.79, 1.08)
    return q


def dad_wait(t):
    q = sit(DAD_SEAT[0], DAD_SEAT[1], -PI / 2, seat=0.46, lean=0.18, head=-0.05)
    q["head_yaw"] = 0.55                              # a olhar para o Ryan
    q["handL"] = v(0.30, 0.79, 0.80)
    q["handR"] = v(0.30, 0.79, 1.08)
    return q


def person_with_letter(ctx, cam, name, q, o, lt, age=AGE):
    if lt is None:
        fig(ctx, cam, name, q, o, age)
        L.envelope(ctx, cam, np.asarray(q["handR"]) + v(0, -0.02, 0), r3d.basis(q["yaw"])[1], v(0, -1, 0),
                   w=0.22, h=0.14, back=True)
    else:
        fig(ctx, cam, name, q, o, age,
            before=lambda c: S.letter(c, cam, lt[0], lt[1], lt[2], "", (0.5, 0.5, 0.5), w=0.30, h=0.40))


CAM26A = CamTrack([(21.2, v(1.9, 1.55, -1.7), v(-0.30, 1.05, 1.2), 38.0),
                   (23.2, v(1.7, 1.52, -1.4), v(-0.30, 1.08, 1.3), 36.0)])
CAM26B = CamTrack([(23.2, v(-0.9, 1.55, 1.75), v(0.30, 1.10, -0.35), 38.0),
                   (25.2, v(-0.8, 1.52, 1.55), v(0.30, 1.12, -0.35), 36.0)])


def shot26a(t):
    cam = CAM26A(t)
    qm = mom_wait(t)
    qe, le = opening(ethan_home(), t, OPEN_E)
    s, ctx = new_surface()
    L.kitchen(ctx, cam, warm=True, extra=lambda c_: fig(c_, cam, "mom", qm, MOM, only="legs"))
    fig(ctx, cam, "mom", qm, MOM, only="upper")
    person_with_letter(ctx, cam, "ethan", qe, ETHAN_18, le)
    grade(ctx, 0.30, 0.30)
    return s


def shot26b(t):
    cam = CAM26B(t)
    qd = dad_wait(t)
    qr, lr = opening(ryan_home(), t, OPEN_R)
    s, ctx = new_surface()
    L.kitchen(ctx, cam, warm=False, extra=lambda c_: fig(c_, cam, "dad", qd, DAD, only="legs"))
    person_with_letter(ctx, cam, "ryan", qr, RYAN_18, lr)
    fig(ctx, cam, "dad", qd, DAD, only="upper")
    grade(ctx, 0.0, 0.42)
    ctx.set_source_rgba(0.10, 0.14, 0.22, 0.18)
    ctx.paint()
    return s


# ================================================================ 2.6/2.7 · as cartas (25.2–29.8), em casa
def letter_shot(t, who, t0, t1):
    """Ponto de vista de quem lê: a câmara nos olhos, a carta nas mãos, a cozinha dele por trás."""
    base = ethan_home() if who == "ethan" else ryan_home()
    q, (c, ex, ey) = opening(base, 30.0, 0.0)
    f, r = r3d.basis(q["yaw"])
    k = clamp((t - t0) / (t1 - t0))
    J = solve(q, AGE)
    eye = J["head"] - f * (0.12 - 0.04 * k) + v(0, 0.04, 0)
    cam = look(eye, c + v(0, 0.03, 0), 46.0 - 4 * k)
    s, ctx = new_surface()
    if who == "ethan":
        qm = mom_wait(t)
        L.kitchen(ctx, cam, warm=True, extra=lambda c_: fig(c_, cam, "mom", qm, MOM, only="legs"))
        fig(ctx, cam, "mom", qm, MOM, only="upper")
    else:
        qd = dad_wait(t)
        L.kitchen(ctx, cam, warm=False, extra=lambda c_: fig(c_, cam, "dad", qd, DAD, only="legs"))
        fig(ctx, cam, "dad", qd, DAD, only="upper")
    word, col = ("ACCEPTED", GREEN_STAMP) if who == "ethan" else ("REJECTED", RED_STAMP)
    show = ramp(t, t0 - 0.02, t0 + 0.08)             # o carimbo entra com a palavra da voz
    o = ETHAN_18 if who == "ethan" else RYAN_18
    S.letter(ctx, cam, c, ex, ey, word if show > 0.5 else "", col, w=0.30, h=0.40)
    if who == "ryan" and t > 28.2:                   # "We regret to inform you…": a 1.ª linha sublinhada
        a = c - ey * 0.40 * 0.20 - ex * 0.30 * 0.38
        S.seg(ctx, cam, a, a + ex * 0.30 * 0.76 * ramp(t, 28.2, 29.2), (0.80, 0.10, 0.12), 2.0, alpha=0.6)
    fig(ctx, cam, who, q, o, AGE, only="arms")       # só os braços (o resto do corpo está atrás da câmara)
    grade(ctx, 0.25 if who == "ethan" else 0.0, 0.45)
    tag(ctx, who.upper(), t, t0, t1, side="L" if who == "ethan" else "R")
    return s


def shot27(t):
    return letter_shot(t, "ethan", 25.2, 27.6)


def shot28(t):
    return letter_shot(t, "ryan", 27.6, 29.8)


# ================================================================ 2.8 · cozinha do Ethan (29.8–35.6)
CAM29 = CamTrack([(29.8, v(1.9, 1.55, -1.9), v(-0.35, 1.0, 1.1), 40.0),
                  (35.6, v(1.6, 1.50, -1.4), v(-0.40, 1.0, 1.0), 38.0)])


def mom_pose(t):
    q = sit(MOM_SEAT[0], MOM_SEAT[1], PI / 2, seat=0.46, lean=0.18, head=0.30)
    read = math.sin(2 * PI * (t - 30.0) / 1.6) * (1 - ramp(t, 32.8, 33.2))   # lê duas vezes: a cabeça desce
    q["head"] = 0.32 + 0.10 * read
    ql, c, ex, ey = holding_letter(q, dist=0.32, up=0.04, tilt=0.65, age="adult")
    q = ql
    cry = ramp(t, 32.9, 33.5)
    if cry > 0:                                       # mão esquerda à boca, ombros a tremer
        f, r = r3d.basis(q["yaw"])
        J = solve(q)
        mouth = J["head"] + f * 0.13 + v(0, -0.06, 0)
        q["handL"] = swing(q, "L", q["handL"], mouth, cry, ctrl=0.3)
        q["pel"] = q["pel"] + v(0, 0.012 * cry * math.sin(2 * PI * 4.5 * t), 0)
        q["head"] = 0.20
    return q, (c, ex, ey)


def ethan_kitchen(t):
    q = stand(-0.25, 1.75, PI + 0.55, hip=HIP, lean=0.02, head=0.05)
    f, r = r3d.basis(q["yaw"])
    q["handL"] = hang(q, "L")
    q["handR"] = hang(q, "R")
    return q


def tears(ctx, cam, J, t, t0):
    """Lágrimas: gotas azuis a nascer junto aos olhos e a escorrer."""
    hf, hu = J["hf"], J["hu"]
    rt = r3d.norm(np.cross(hu, hf))
    for k, sg in enumerate((-1, 1)):
        for n in range(3):
            u = ((t - t0) * 0.9 + n / 3 + k * 0.17) % 1.0
            if t < t0 + n * 0.3:
                continue
            p = J["head"] + hf * r3d.HEAD_R * 0.92 + rt * (0.045 * sg) + hu * (0.02 - 0.12 * u)
            if not D._faces_cam(cam, p, hf):
                continue
            x, y = cam.px(p)
            rr = 0.012 * cam.scale(p)
            ctx.new_path()
            ctx.move_to(x, y - rr * 1.8)
            ctx.curve_to(x + rr, y - rr * 0.3, x + rr, y + rr, x, y + rr)
            ctx.curve_to(x - rr, y + rr, x - rr, y - rr * 0.3, x, y - rr * 1.8)
            ctx.set_source_rgba(0.45, 0.70, 0.98, 0.9 * (1 - u))
            ctx.fill()


def shot29(t):
    cam = CAM29(t)
    qm, (c, ex, ey) = mom_pose(t)
    qe = ethan_kitchen(t)
    s, ctx = new_surface()
    L.kitchen(ctx, cam, warm=True, extra=lambda c_: fig(c_, cam, "mom", qm, MOM, only="legs"))
    fig(ctx, cam, "ethan", qe, ETHAN_18, AGE, eyes="sleep" if t > 33.0 else "open")
    Jm = fig(ctx, cam, "mom", qm, MOM, only="upper", eyes="sleep" if t > 32.9 else "open",
             before=lambda c_: S.letter(c_, cam, c, ex, ey, "ACCEPTED", GREEN_STAMP, w=0.30, h=0.40))
    if t > 32.9:
        tears(ctx, cam, Jm, t, 32.9)
    grade(ctx, 0.30, 0.30)
    return s


# ================================================================ 2.9 · cozinha do Ryan (35.6–44.4)
CAM210 = CamTrack([(35.6, v(-1.9, 1.50, -1.8), v(0.30, 1.0, 1.2), 40.0),
                   (44.4, v(-1.2, 1.40, -0.9), v(0.45, 1.0, 1.0), 34.0)])


def dad_pose(t):
    q = sit(DAD_SEAT[0], DAD_SEAT[1], -PI / 2, seat=0.46, lean=0.20, head=0.45)
    f, r = r3d.basis(q["yaw"])
    up = ramp(t, 37.6, 38.4)                         # olha para a carta... depois para o filho
    q["head"] = 0.50 - 0.55 * up
    q["head_yaw"] = 0.55 * up
    q["handL"] = v(0.30, 0.79, 0.80)                 # mãos pousadas na mesa, ao lado da carta
    q["handR"] = v(0.30, 0.79, 1.08)
    return q


def ryan_kitchen(t):
    q = stand(0.30, -0.35, 0.25, hip=HIP, lean=0.02, head=0.05)
    q["head"] = 0.05 + 0.45 * ramp(t, 41.0, 42.0)    # baixa a cabeça
    q["handL"] = hang(q, "L")
    q["handR"] = hang(q, "R")
    return q


def shot210(t):
    cam = CAM210(t)
    qd = dad_pose(t)
    qr = ryan_kitchen(t)
    s, ctx = new_surface()
    L.kitchen(ctx, cam, warm=False, extra=lambda c_: fig(c_, cam, "dad", qd, DAD, only="legs"))
    S.letter(ctx, cam, v(0.10, 0.765, 0.95), v(0, 0, -1), v(-1, 0, 0), "REJECTED", RED_STAMP, w=0.30, h=0.40)
    fig(ctx, cam, "dad", qd, DAD, only="upper")
    fig(ctx, cam, "ryan", qr, RYAN_18, AGE)
    grade(ctx, 0.0, 0.42)
    ctx.set_source_rgba(0.10, 0.14, 0.22, 0.18)
    ctx.paint()
    return s


# ================================================================ 2.10 · o telhado vazio (44.4–47.4)
CAM211 = CamTrack([(44.4, v(0.4, 2.4, -3.2), v(0.0, 0.4, 30.0), 50.0),
                   (47.4, v(0.3, 2.2, -2.6), v(0.0, 0.4, 30.0), 49.0)])


def shot211(t):
    cam = CAM211(t)
    s, ctx = new_surface()
    L.roof_night(ctx, cam, t)
    L.roof_props(ctx, cam)
    L.parapet(ctx, cam)
    S.light_mul(ctx, W, H, [(W * 0.5, H * 0.35, 1400, (0.30, 0.26, 0.30), 1.0)], (0.55, 0.57, 0.72))
    S.vignette(ctx, W, H, 0.5)
    return s


# ================================================================ 2.11–2.14 · estação (47.4–58.0)
E_PLAT = (-0.65, 10.0)


def suitcase(ctx, cam, hand, yaw):
    f, r = r3d.basis(yaw)
    c = np.asarray(hand, float) + v(0, -0.30, 0)
    S.obox(ctx, cam, c, (r, v(0, 1, 0), f), (0.10, 0.28, 0.20), (0.20, 0.32, 0.55))
    S.seg(ctx, cam, np.asarray(hand) + v(0, -0.01, 0), c + v(0, 0.28, 0), LINE, 3)


def ethan_platform(t, look_back=0.0):
    q = stand(E_PLAT[0], E_PLAT[1], PI + 0.25, hip=HIP, lean=0.02, head=0.05)   # de frente para o comboio...
    q["yaw"] = -PI / 2 + 0.15                        # virado para o comboio (à esquerda)
    q = stand(E_PLAT[0], E_PLAT[1], q["yaw"], hip=HIP, lean=0.02, head=0.05)
    q["head_yaw"] = 1.15 * look_back                 # olha por cima do ombro para a entrada (ao fundo, +z)
    q["handR"] = hang(q, "R", out=0.10)
    q["handL"] = hang(q, "L")
    return q


PASSENGERS = [(-0.7, 6.0, -PI / 2, 2), (0.4, 13.5, -PI / 2 - 0.3, 0), (1.2, 8.5, PI, 4), (-0.6, 15.5, -PI / 2, 1)]


def platform_scene(cam, t, ethan=True, look_back=0.0, train_dz=0.0, clear_view=False):
    s, ctx = new_surface()
    L.station(ctx, cam, train_dz=train_dz)
    people = []
    for i, (x, z, yaw, c) in enumerate(PASSENGERS):
        if (train_dz > 0.1 and x < 0) or (clear_view and z > 10.5):
            continue
        people.append((f"p{i}", stand(x, z, yaw, lean=0.02), extra(c), "adult"))
    if ethan:
        people.append(("ethan", ethan_platform(t, look_back), ETHAN_18_TRAVEL, AGE))
    for name, q, o, age in sorted(people, key=lambda p: -cam.depth(p[1]["pel"])):
        shadow_at(ctx, cam, q["pel"][0], q["pel"][2], 0.28, 0.25)
        fig(ctx, cam, name, q, o, age)
        if name == "ethan":
            suitcase(ctx, cam, q["handR"], q["yaw"])
    grade(ctx, 0.08, 0.30)
    return s, ctx


CAM212 = CamTrack([(47.4, v(2.6, 2.2, -2.0), v(-0.8, 1.2, 12.0), 46.0),
                   (51.6, v(2.4, 2.0, -0.5), v(-0.8, 1.2, 12.0), 44.0)])
CAM213 = CamTrack([(51.6, v(0.10, 1.50, 12.6), v(-0.62, 1.35, 10.0), 32.0),
                   (54.4, v(0.05, 1.50, 12.3), v(-0.62, 1.37, 10.0), 30.0)])
CAM214 = CamTrack([(54.4, v(-0.4, 1.55, 10.4), v(3.0, 1.3, 26.0), 26.0),
                   (56.2, v(-0.4, 1.55, 10.7), v(3.0, 1.3, 26.0), 24.0)])
CAM215 = CamTrack([(56.2, v(2.7, 2.6, -6.0), v(-1.5, 1.2, 14.0), 44.0),
                   (58.0, v(2.7, 2.6, -6.0), v(-1.5, 1.2, 16.0), 44.0)])


def shot212(t):
    return platform_scene(CAM212(t), t)[0]


def shot213(t):
    s, ctx = platform_scene(CAM213(t), t, look_back=ramp(t, 52.0, 52.6), clear_view=True)
    tag(ctx, "ETHAN", t, 51.6, 54.4)
    return s


def shot214(t):
    return platform_scene(CAM214(t), t, ethan=False, clear_view=True)[0]


def shot215(t):
    dz = 6.0 * max(0.0, t - 56.4) ** 2               # o comboio arranca devagar e acelera
    s, ctx = platform_scene(CAM215(t), t, ethan=False, train_dz=dz)
    if t > 57.0:
        ctx.set_source_rgba(0, 0, 0, ramp(t, 57.0, 57.95))
        ctx.paint()
    return s


SHOTS = [(0.0, 4.2, shot21, "carteiro"), (4.2, 6.3, shot22a, "caixa do Ethan"), (6.3, 8.4, shot22b, "caixa do Ryan"),
         (8.4, 10.9, shot23a, "envelope azul"), (10.9, 13.4, shot23b, "envelope vermelho"),
         (13.4, 17.2, shot24, "saem de casa"), (17.2, 21.2, shot25, "olham-se das caixas"),
         (21.2, 23.2, shot26a, "Ethan abre em casa"), (23.2, 25.2, shot26b, "Ryan abre em casa"),
         (25.2, 27.6, shot27, "ACCEPTED"), (27.6, 29.8, shot28, "REJECTED"), (29.8, 35.6, shot29, "mãe"),
         (35.6, 44.4, shot210, "pai"), (44.4, 47.4, shot211, "telhado vazio"), (47.4, 51.6, shot212, "estação"),
         (51.6, 54.4, shot213, "Ethan olha"), (54.4, 56.2, shot214, "entrada vazia"),
         (56.2, 58.01, shot215, "comboio parte")]
CUTS = [a for a, *_ in SHOTS]
KEYS = [("2.1", 2.6, "Dois anos depois, de manhã: o carteiro (farda caqui, boné, mala) vem pelo passeio."),
        ("2.2", 4.9, "Mete um envelope na caixa azul do Ethan…"),
        ("2.2b", 7.2, "…e na caixa vermelha do Ryan; levanta a bandeirinha. (2 s de silêncio)"),
        ("2.3", 9.6, "Insert: o envelope na caixa azul. «Two envelopes. Same university.»"),
        ("2.3b", 12.2, "Insert: o mesmo envelope na caixa vermelha. «…Same red seal.»"),
        ("2.4", 16.2, "Os dois saem de casa ao mesmo tempo e vão às caixas."),
        ("2.5", 19.0, "Cada um junto à sua caixa, envelope na mão, olham um para o outro."),
        ("2.5b", 22.4, "ETHAN abre o envelope na cozinha, a mãe à mesa a olhar (2 s de silêncio)."),
        ("2.5c", 24.4, "RYAN abre o dele na cozinha, o pai à mesa."),
        ("2.6", 26.4, "ETHAN: ACCEPTED (carimbo verde). «Accepted.»"),
        ("2.7", 29.0, "RYAN: REJECTED (carimbo vermelho). «We regret to inform you…»"),
        ("2.8", 33.8, "Cozinha do Ethan (manhã quente): a mãe lê duas vezes e chora de alegria, mão à boca."),
        ("2.9", 39.5, "Cozinha do Ryan (fria): o pai olha para a carta, depois para ele, e não diz nada."),
        ("2.10", 45.8, "Noite: o telhado vazio. «That night, Ryan didn't go up to the roof.»"),
        ("2.11", 49.5, "Três semanas depois: o Ethan no cais com a mala e a mochila, o comboio à espera."),
        ("2.12", 53.2, "ETHAN olha por cima do ombro para a entrada da estação."),
        ("2.13", 55.3, "A entrada (WAY OUT) vazia. «Ryan never came.»"),
        ("2.14", 57.0, "O comboio arranca e sai; fade.")]
