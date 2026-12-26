"""LF002 · cap. 4 · The fall (3:28–4:45). Ecrã inteiro para cada um; só no fim o ecrã divide-se, funde-se no
flashback do telhado (o aperto de mão aos 16 anos, os planos do cap. 1) e volta a dividir-se: nenhum desiste.

4.1  RYAN de fato a caminho do banco (pasta debaixo do braço)  4.9  RYAN fica a olhar até escurecer (a cidade acende)
4.2  gabinete: empurra o plano para o gerente                    4.10 «All in.» de frente, à noite
4.3  insert: o gerente folheia (nove segundos)                  4.11 ETHAN: o professor entrega os exames mesa a mesa
4.4  o gerente devolve o plano por cima da secretária            4.12 ponto de vista: vira a folha, nota vermelha, FAIL
4.5  «We don't lend money to dreams.» por cima do ombro          4.13 a cara do Ethan, a cabeça a descer
4.6  a colina ao fim da tarde: o carro chega e pára              4.14 a sala vazia, ele sozinho (silêncio)
4.7  RYAN em frente à tabuleta FOR SALE                          4.15 ecrã dividido: os dois prontos a desistir
4.8  insert no capô: poupanças, chave do carro, empréstimos      4.16 flashback do telhado -> 4.17 dividido: levantam-se
"""
from lf_core import *   # noqa: F401,F403
import sets_lf as L

DUR = 77.0
VO_AT = 0.6
A = "adult"
HIP = hip(A)

RYAN_SUIT = dict(top=(0.56, 0.12, 0.14), sleeve="long", pants=(0.20, 0.20, 0.24), shoes=D.SHOE, tie=(0.30, 0.06, 0.08),
                 collar=True)
ETHAN_U = dict(top=ETHAN_C, sleeve="long", pants=D.JEANS, shoes=D.SNEAK)
MANAGER = dict(top=(0.36, 0.38, 0.42), sleeve="long", pants=(0.36, 0.38, 0.42), shoes=D.SHOE, tie=(0.20, 0.40, 0.30),
               collar=True, hair=(0.62, 0.62, 0.64))
PROF = dict(top=(0.52, 0.40, 0.28), sleeve="long", pants=(0.34, 0.33, 0.32), shoes=D.SHOE, hair=(0.86, 0.86, 0.86),
            collar=True)
STUDENTS = [dict(top=c, sleeve="long", pants=p, shoes=D.SNEAK, hair=h, bun=b) for c, p, h, b in (
    ((0.86, 0.70, 0.30), D.JEANS, (0.20, 0.14, 0.10), True), ((0.40, 0.62, 0.40), (0.30, 0.30, 0.28), (0.55, 0.36, 0.18), False),
    ((0.70, 0.56, 0.72), D.JEANS, (0.12, 0.10, 0.08), True), ((0.86, 0.86, 0.84), (0.26, 0.26, 0.30), (0.40, 0.26, 0.14), False),
    ((0.40, 0.44, 0.50), D.KHAKI, (0.15, 0.12, 0.10), False), ((0.92, 0.56, 0.40), D.JEANS, (0.60, 0.40, 0.20), True),
    ((0.30, 0.50, 0.50), (0.22, 0.22, 0.26), (0.10, 0.08, 0.06), False))]


def tag(ctx, name, t, t0, t1, side="L"):
    name_tag(ctx, name, ramp(t, t0, t0 + 0.25) * (1 - ramp(t, t1 - 0.2, t1)), side)


def grade(ctx, warm=0.10, vig=0.30, tint=None, w=W, h=H):
    if warm:
        ctx.set_source_rgba(1.0, 0.85, 0.6, warm * 0.35)
        ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)
    if tint:
        ctx.set_source_rgba(*tint)
        ctx.paint()
    S.vignette(ctx, w, h, vig)


def ordered(items):
    for _, fn in sorted(items, key=lambda it: -it[0]):
        fn()


# ================================================================ 4.1 · RYAN a caminho do banco (0–5.6)
TO_BANK = Walk([(-0.6, -2.0, -1.6), (5.8, -0.4, 3.6)], [(-0.6, 0.30), (5.8, 0.30)], stride=0.60, t_start=-0.6)
CAM41 = CamTrack([(0.0, v(3.0, 1.45, -9.0), v(-0.9, 3.4, 5.0), 54.0),
                  (5.6, v(2.4, 1.45, -7.4), v(-0.6, 3.4, 6.0), 50.0)])


def folder_at(ctx, cam, p, yaw):
    r, u, f = S.rot_y(yaw)
    S.obox(ctx, cam, p, (r, u, f), (0.012, 0.15, 0.11), (0.92, 0.92, 0.90), lw=1.2)


def shot41(t):
    cam = CAM41(t)
    q = walk_pose(TO_BANK, t, A, amp=0.08, head=0.0)
    f, r = r3d.basis(q["yaw"])
    q["handR"] = shoulder(q, "R") + v(0, -0.36, 0) + r * 0.13 + f * 0.04      # pasta apertada debaixo do braço
    s, ctx = new_surface()
    L.bank_ext(ctx, cam, t)
    shadow_at(ctx, cam, q["pel"][0], q["pel"][2])
    J = fig(ctx, cam, "ryan", q, RYAN_SUIT, A)
    folder_at(ctx, cam, J["handR"] + r * 0.02 + v(0, 0.06, 0), q["yaw"])
    grade(ctx, 0.12, 0.30)
    tag(ctx, "RYAN", t, 0.0, 5.6)
    return s


# ================================================================ gabinete: poses e plano
RY_X, RY_Z = 0.0, -0.40          # cadeira do Ryan (virado para +z)
MG_X, MG_Z = 0.0, 1.45           # cadeira do gerente (virado para -z)
PLAN_RY, PLAN_MID, PLAN_MG = 0.46, 0.60, 0.72    # z do plano: lado do Ryan / até onde cada um empurra / lado do gerente


def plan_z(t):
    """O plano: o Ryan empurra-o até ao meio e ele desliza o resto (6.4–7.6); o gerente lê-o; devolve-o do mesmo
    modo (14.8–16.2). Ninguém precisa de esticar o braço mais do que tem."""
    z = PLAN_RY + (PLAN_MID - PLAN_RY) * ramp(t, 6.4, 7.0) + (PLAN_MG - PLAN_MID) * ramp(t, 7.0, 7.6)
    return z - (PLAN_MG - PLAN_MID) * ramp(t, 14.8, 15.3) - (PLAN_MID - PLAN_RY) * ramp(t, 15.3, 16.1)


def plan_open(t):
    return 0.0 if t > 14.5 else 4.0 * clamp((t - 11.5) / 2.9)       # fecha-o antes de o devolver


def ryan_pose(t):
    def fn(q):
        f, r = r3d.basis(0.0)
        push = ramp(t, 6.0, 6.4) * (1 - ramp(t, 7.5, 8.1))
        rest = np.asarray(q["pel"]) + f * 0.30 + v(0, 0.12, 0)
        on = v(RY_X - 0.05, 0.80, min(plan_z(t), PLAN_MID) - 0.12)
        q["handR"] = rest + r * 0.12 + (on - rest - r * 0.12) * push
        q["handL"] = rest - r * 0.12
        q["lean"] = 0.12 + 0.22 * push
        q["head"] = 0.12 + 0.10 * ramp(t, 14.8, 16.0)       # o plano volta: olha para baixo
        return q
    return fn


def manager_pose(t):
    def fn(q):
        f, r = r3d.basis(PI)
        take = ramp(t, 7.4, 7.9)
        back = ramp(t, 14.6, 14.9) * (1 - ramp(t, 16.4, 17.0))
        rest = v(MG_X, 0.79, 0.88) + r * 0.0                   # em repouso: mãos pousadas no tampo, à frente dele
        pz = plan_z(t)
        # mão direita (-x) a virar as páginas / a empurrar o plano de volta; esquerda (+x) segura do lado da lombada
        flip = clamp((t - 11.5) / 2.9) * 4.0
        ph = flip - int(flip) if 11.5 < t < 14.4 else 0.0
        sw = math.sin(PI * ph)                       # a mão leva a página para a esquerda e volta (sem saltos)
        edge = v(-0.10 + 0.20 * sw, 0.80 + 0.06 * sw, max(pz, PLAN_MID) + 0.10)
        hold = v(0.13, 0.79, pz + 0.12)
        rR, rL = rest + r * 0.16, rest - r * 0.16                 # cada mão do seu lado (sem cruzar os braços)
        handR = rR + (edge - rR) * max(take * (1 - ramp(t, 14.4, 14.7)), back)
        handL = rL + (hold - rL) * take * (1 - ramp(t, 14.4, 14.7))
        q["handR"], q["handL"] = handR, handL
        q["lean"] = 0.10 + 0.25 * max(take * (1 - ramp(t, 16.4, 17.2)), back)
        q["head"] = 0.15 + 0.30 * take * (1 - ramp(t, 16.3, 16.8))
        return q
    return fn


def office_people(ctx, cam, t, mg_head_yaw=0.0):
    def plan():
        L.business_plan(ctx, cam, v(0.0, 0.757, plan_z(t)), yaw=PI, open_k=plan_open(t))

    def mg(q):
        q = manager_pose(t)(q)
        q["head_yaw"] = mg_head_yaw
        return q
    def manager_and_desk():
        """Gerente com as pernas DEBAIXO da secretária: cadeira + pernas, depois a secretária e o plano, depois o
        tronco e os braços (por cima do tampo). O encosto da cadeira fica atrás dele."""
        f, _ = r3d.basis(PI)
        q = mg(sit(MG_X + f[0] * 0.04, MG_Z + f[2] * 0.04, PI, seat=0.46))
        col = (0.16, 0.14, 0.14)
        back_front = float(np.dot(cam.pos - (v(MG_X, 0.71, MG_Z) - f * 0.20), f)) < 0     # câmara atrás da cadeira
        chair_parts(ctx, cam, MG_X, MG_Z, PI, col, part="base")
        if not back_front:
            chair_parts(ctx, cam, MG_X, MG_Z, PI, col, part="back")
        fig(ctx, cam, "manager", q, MANAGER, A, only="legs")
        fig(ctx, cam, "manager", q, MANAGER, A, only="body")      # tronco atrás do tampo (anca escondida)
        L.manager_desk(ctx, cam)
        plan()
        fig(ctx, cam, "manager", q, MANAGER, A, only="arms")      # os braços pousados por cima
        if back_front:
            chair_parts(ctx, cam, MG_X, MG_Z, PI, col, part="back")
    items = [(cam.depth(v(MG_X, 0.9, MG_Z)), manager_and_desk),
             (cam.depth(v(RY_X, 0.9, RY_Z)), lambda: seated_person(ctx, cam, "ryan", RY_X, RY_Z, 0.0, RYAN_SUIT, A,
                                                                  chair_col=(0.40, 0.30, 0.22), pose_fn=ryan_pose(t)))]
    ordered(items)


# ================================================================ 4.2 · empurra o plano (5.6–11.2)
CAM42 = CamTrack([(5.6, v(2.6, 1.70, -1.6), v(-0.3, 0.95, 0.75), 48.0),
                  (11.2, v(2.3, 1.62, -1.2), v(-0.2, 0.95, 0.70), 44.0)])


def shot42(t):
    cam = CAM42(t)
    s, ctx = new_surface()
    L.bank_office(ctx, cam)
    office_people(ctx, cam, t)
    grade(ctx, 0.12, 0.30)
    return s


# ================================================================ 4.3 · insert: nove segundos a folhear (11.2–14.6)
CAM43 = CamTrack([(11.2, v(-0.30, 1.22, 0.02), v(0.0, 0.95, 0.95), 42.0),
                  (14.6, v(-0.26, 1.20, 0.10), v(0.0, 0.97, 0.95), 37.0)])


def shot43(t):
    """Do lugar do Ryan: o gerente a folhear o plano (de pernas para o ar para nós, como é real)."""
    cam = CAM43(t)
    s, ctx = new_surface()
    L.bank_office(ctx, cam)
    office_people(ctx, cam, t)
    grade(ctx, 0.12, 0.35)
    return s


# ================================================================ 4.4 · devolve o plano (14.6–17.3)
CAM44 = CamTrack([(14.6, v(-2.2, 1.35, 0.55), v(0.4, 0.95, 0.55), 44.0),
                  (17.3, v(-2.0, 1.33, 0.55), v(0.4, 0.95, 0.55), 40.0)])


def shot44(t):
    cam = CAM44(t)
    s, ctx = new_surface()
    L.bank_office(ctx, cam)
    office_people(ctx, cam, t)
    grade(ctx, 0.10, 0.35)
    return s


# ================================================================ 4.5 · «We don't lend money to dreams.» (17.3–20.5)
CAM45 = CamTrack([(17.3, v(0.62, 1.32, -1.45), v(-0.10, 1.10, MG_Z), 34.0),
                  (20.5, v(0.60, 1.31, -1.30), v(-0.10, 1.12, MG_Z), 30.0)])


def shot45(t):
    cam = CAM45(t)
    s, ctx = new_surface()
    L.bank_office(ctx, cam)
    shake = 0.12 * math.sin(2 * PI * 1.6 * (t - 18.1)) * ramp(t, 18.0, 18.3) * (1 - ramp(t, 19.6, 20.0))
    office_people(ctx, cam, t, mg_head_yaw=shake)
    grade(ctx, 0.05, 0.40)
    return s


# ================================================================ colina: o carro, o Ryan, a tabuleta
SIGN = (1.2, 6.0)
CAR_STOP = -3.0
TO_SIGN = Walk([(24.6, -1.2, -1.0), (28.3, -0.6, 3.7), (29.1, -0.6, 3.7)], [(24.6, 0.20), (28.3, 0.12), (29.1, 0.12)],
               stride=0.58, t_start=24.6, t_stop=28.3)


def car_x(t):
    u = clamp((t - 20.5) / 4.3)
    return -26.0 + (CAR_STOP + 26.0) * (1 - (1 - u) ** 2.4)


def ryan_hill(t):
    q = walk_pose(TO_SIGN, t, A, amp=0.06, head=0.0)     # depois de parar fica de pé (a Walk acaba com os dois pés)
    if t > 28.6:
        q["head"] = 0.02 + 0.04 * math.sin(t * 0.7)
    return q


def hill_extra(cam, q, J_out=None):
    def draw(ctx):
        shadow_at(ctx, cam, q["pel"][0], q["pel"][2])
        J = fig(ctx, cam, "ryan", q, RYAN_SUIT, A)
        if J_out is not None:
            J_out.append(J)
    return draw


# ================================================================ 4.6 · o carro chega (20.5–26.0)
CAM46 = CamTrack([(20.5, v(7.5, 1.7, -10.5), v(-2.0, 1.2, 3.0), 50.0),
                  (26.0, v(6.8, 1.6, -9.5), v(-1.0, 1.2, 3.0), 46.0)])


def shot46(t):
    cam = CAM46(t)
    s, ctx = new_surface()
    L.hill_land(ctx, cam, k=1.0 - 0.10 * ramp(t, 20.5, 26.0), car_x=car_x(t))
    grade(ctx, 0.18, 0.35)
    tag(ctx, "RYAN", t, 20.5, 26.0)
    return s


# ================================================================ 4.7 · em frente à tabuleta (26.0–29.8)
CAM47 = CamTrack([(26.0, v(2.0, 1.40, -0.4), v(0.0, 1.1, 8.0), 46.0),
                  (29.8, v(1.8, 1.40, 0.6), v(0.0, 1.1, 8.0), 42.0)])


def shot47(t):
    cam = CAM47(t)
    q = ryan_hill(t)
    s, ctx = new_surface()
    L.hill_land(ctx, cam, k=0.88, car_x=CAR_STOP, extra=[(cam.depth(q["pel"]), lambda: hill_extra(cam, q)(ctx))])
    grade(ctx, 0.18, 0.35)
    tag(ctx, "RYAN", t, 26.0, 29.8)
    return s


# ================================================================ 4.8 · insert no capô (29.8–35.9)
HOOD_Y = 0.952


def passbook(ctx, cam, c):
    c = np.asarray(c, float)
    ex, ez = v(-1, 0, 0), v(0, 0, -1)                 # para quem está do lado da câmara (+z): direita = -x
    w, h = 0.15, 0.10
    S.poly(ctx, cam, [c - ex * w - ez * h, c + ex * w - ez * h, c + ex * w + ez * h, c - ex * w + ez * h],
           (0.20, 0.30, 0.46), LINE, 1.2)
    for sg in (-1, 1):
        p0 = c + ex * (0.004 * sg) + v(0, 0.002, 0)
        S.poly(ctx, cam, [p0 - ez * (h - 0.008), p0 + ex * (sg * (w - 0.01)) - ez * (h - 0.008),
                          p0 + ex * (sg * (w - 0.01)) + ez * (h - 0.008), p0 + ez * (h - 0.008)],
               (0.96, 0.95, 0.90), LINE, 1.0)
    S.text3(ctx, cam, "SAVINGS", c - ex * 0.075 + ez * 0.04 + v(0, 0.003, 0), ex, -ez, 0.016, (0.20, 0.30, 0.46))
    S.text3(ctx, cam, "$ 23,480.00", c + ex * 0.074 + v(0, 0.003, 0), ex, -ez, 0.0135, (0.10, 0.10, 0.12))
    for j in range(3):
        a = c - ex * 0.13 - ez * (0.02 + 0.02 * j) + v(0, 0.003, 0)
        S.seg(ctx, cam, a, a + ex * 0.10, (0.62, 0.62, 0.66), 1.0)


def car_key(ctx, cam, c):
    c = np.asarray(c, float)
    ring = [c + v(0.025 * math.cos(a), 0.002, 0.025 * math.sin(a)) for a in np.linspace(0, 2 * PI, 17)]
    pp = [cam.px(p) for p in ring]
    ctx.new_path()
    ctx.move_to(*pp[0])
    for q in pp[1:]:
        ctx.line_to(*q)
    ctx.set_source_rgb(0.75, 0.75, 0.78)
    ctx.set_line_width(3.0)
    ctx.stroke()
    fob = c + v(0.07, 0.006, 0.01)
    S.obox(ctx, cam, fob, (v(1, 0, 0), v(0, 1, 0), v(0, 0, 1)), (0.035, 0.008, 0.022), (0.14, 0.14, 0.16), lw=1.2)
    S.obox(ctx, cam, c + v(-0.06, 0.004, -0.005), (v(1, 0, 0), v(0, 1, 0), v(0, 0, 1)), (0.05, 0.003, 0.009),
           (0.80, 0.80, 0.82), lw=1.0)


def loan_papers(ctx, cam, c):
    c = np.asarray(c, float)
    for k, (dx, dz) in enumerate(((0.02, -0.015), (0.01, -0.008), (0.0, 0.0))):
        p = c + v(dx, 0.002 * k, dz)
        ex, ez = v(-1, 0, 0), v(0, 0, -1)
        S.poly(ctx, cam, [p - ex * 0.105 - ez * 0.148, p + ex * 0.105 - ez * 0.148, p + ex * 0.105 + ez * 0.148,
                          p - ex * 0.105 + ez * 0.148], (0.97, 0.97, 0.95), LINE, 1.0)
    p = c + v(0, 0.006, 0)
    ex, ez = v(-1, 0, 0), v(0, 0, -1)
    S.text3(ctx, cam, "LOAN AGREEMENT", p + ez * 0.11, ex, -ez, 0.014, (0.15, 0.15, 0.18))
    for j in range(7):
        a = p - ex * 0.085 + ez * (0.08 - 0.022 * j)
        S.seg(ctx, cam, a, a + ex * (0.17 - 0.05 * (j % 3 == 2)), (0.62, 0.62, 0.66), 1.0)
    sig = [p - ex * (0.07 - 0.012 * i) + ez * (-0.11 + 0.008 * math.sin(i * 1.7)) for i in range(12)]
    pp = [cam.px(q) for q in sig]
    ctx.new_path()
    ctx.move_to(*pp[0])
    for q in pp[1:]:
        ctx.line_to(*q)
    ctx.set_source_rgb(0.12, 0.18, 0.40)
    ctx.set_line_width(1.6)
    ctx.stroke()


HOOD_ITEMS = [(31.75, passbook, v(0.15, HOOD_Y, -2.55)), (32.45, car_key, v(0.55, HOOD_Y, -2.10)),
              (33.20, loan_papers, v(0.92, HOOD_Y, -2.45))]
CAM48 = CamTrack([(29.8, v(0.55, 1.95, -1.25), v(0.55, HOOD_Y, -2.30), 44.0),
                  (35.9, v(0.55, 1.80, -1.35), v(0.55, HOOD_Y, -2.30), 40.0)])


def shot48(t):
    cam = CAM48(t)
    s, ctx = new_surface()
    L.hill_land(ctx, cam, k=0.82, car_x=CAR_STOP)
    for t0, fn, p in HOOD_ITEMS:
        k = ramp(t, t0, t0 + 0.28)
        if k <= 0:
            continue
        off = v(0, 0.04 * (1 - k), 0.30 * (1 - k))                    # entra deslizado do lado dele (a mão)
        r3d.shadow(ctx, cam, np.asarray(p) + off - v(0, 0.001, 0), 0.10, 0.25 * k)
        fn(ctx, cam, np.asarray(p) + off)
    grade(ctx, 0.15, 0.40)
    return s


# ================================================================ 4.9 · fica a olhar até escurecer (35.9–39.2)
CAM49 = CamTrack([(35.9, v(3.8, 1.9, -0.8), v(-0.6, 0.6, 14.0), 50.0),
                  (39.2, v(3.6, 1.85, -0.4), v(-0.6, 0.4, 14.0), 48.0)])


def dusk_k(t):
    return 0.80 - 0.74 * ramp(t, 36.0, 39.0)


def shot49(t):
    cam = CAM49(t)
    q = ryan_hill(t)
    k = dusk_k(t)
    s, ctx = new_surface()
    L.hill_land(ctx, cam, k=k, car_x=CAR_STOP, extra=[(cam.depth(q["pel"]), lambda: hill_extra(cam, q)(ctx))])
    grade(ctx, 0.15 * k, 0.40, tint=(0.04, 0.05, 0.14, 0.25 * (1 - k)))
    return s


# ================================================================ 4.10 · «All in.» (39.2–42.4)
CAM410 = CamTrack([(39.2, v(-0.05, 1.50, 5.6), v(-0.62, 1.40, 3.7), 34.0),
                   (42.4, v(-0.08, 1.50, 5.3), v(-0.62, 1.42, 3.7), 30.0)])


def shot410(t):
    cam = CAM410(t)
    q = ryan_hill(t)
    q["head"] = -0.05 + 0.14 * ramp(t, 39.5, 39.8) * (1 - ramp(t, 39.9, 40.3))     # aceno: «All in.»
    s, ctx = new_surface()
    L.hill_land(ctx, cam, k=0.05, car_x=CAR_STOP, extra=[(cam.depth(q["pel"]), lambda: hill_extra(cam, q)(ctx))])
    px, py = cam.px(v(-0.6, 1.5, 3.6))
    S.light_mul(ctx, W, H, [(px, py, 700, (0.75, 0.80, 1.0), 1.0)], (0.30, 0.32, 0.45))
    grade(ctx, 0.0, 0.45, tint=(0.04, 0.05, 0.14, 0.15))
    tag(ctx, "RYAN", t, 39.2, 42.4)
    return s


# ================================================================ sala de aula
COLS = (-2.4, 0.0, 2.4)
ROWS_Z = (0.0, 1.6, 3.2)
ETHAN_SEAT = (0.0, 1)            # coluna x, fila
SEATS = [(x, i) for i in range(3) for x in COLS]


def desk_at(ctx, cam, x, zr):
    S.desk(ctx, cam, x - 0.55, x + 0.55, zr - 0.30, zr + 0.15, col=(0.62, 0.48, 0.32), open_side="z1")


def seat_z(zr):
    return zr + 0.62


def student_q(x, zr, head=0.30, t=0.0, look=0.0):
    def fn(q):
        f, r = r3d.basis(PI)
        q["handL"] = v(x + 0.14, 0.79, zr + 0.02)
        q["handR"] = v(x - 0.14, 0.79, zr + 0.02)
        q["head"] = head
        q["head_yaw"] = look
        return q
    return fn


PROF_WALK = Walk([(42.0, -1.25, -1.8), (47.6, -1.25, 1.75), (48.4, -1.25, 1.75)], [(42.0, 0.0), (47.6, 0.0), (48.4, 0.0)],
                 stride=0.52, t_start=42.0, t_stop=47.6)


def prof_pose(t):
    q = walk_pose(PROF_WALK, t, A, amp=0.06, head=0.15)
    q["yaw"] = q["yaw"] + PI / 2 * ramp(t, 47.7, 48.1) * 0.6   # vira-se para a mesa do Ethan (+x), já parado
    f, r = r3d.basis(q["yaw"])
    q["handL"] = shoulder(q, "L") + f * 0.28 + v(0, -0.22, 0)  # a pilha de exames
    give = ramp(t, 48.0, 48.5) * (1 - ramp(t, 48.9, 49.4))
    q["handR"] = swing(q, "R", hang(q, "R"), v(-0.30, 0.80, ROWS_Z[1] - 0.05), give)
    q["lean"] = 0.02 + 0.20 * give
    return q


def classroom_scene(cam, t, alone=False, ethan_head=0.30, papers_up=True):
    s, ctx = new_surface()
    L.classroom(ctx, cam)
    items = []
    for j, (x, i) in enumerate(SEATS):
        zr = ROWS_Z[i]
        ethan = (x, i) == ETHAN_SEAT
        if alone and not ethan:
            items.append((cam.depth(v(x, 0.6, zr)), lambda x=x, zr=zr: (desk_at(ctx, cam, x, zr),
                          chair_parts(ctx, cam, x, seat_z(zr) - 0.04, PI, (0.30, 0.32, 0.36), part="base"),
                          chair_parts(ctx, cam, x, seat_z(zr) - 0.04, PI, (0.30, 0.32, 0.36), part="back"))))
            continue
        has_paper = not ethan or t > 48.5

        def draw(x=x, zr=zr, ethan=ethan, j=j, has_paper=has_paper):
            if ethan:
                seated_person(ctx, cam, "ethan", x, seat_z(zr), PI, ETHAN_U, A, chair_col=(0.30, 0.32, 0.36),
                              pose_fn=student_q(x, zr, head=ethan_head), lean=0.15)
            else:
                seated_person(ctx, cam, f"st{j}", x, seat_z(zr), PI, STUDENTS[j % len(STUDENTS)], A,
                              chair_col=(0.30, 0.32, 0.36), pose_fn=student_q(x, zr, 0.35, look=0.1 * math.sin(j)),
                              lean=0.15)
            desk_at(ctx, cam, x, zr)
            if has_paper:
                L.exam_paper(ctx, cam, v(x, 0.758, zr - 0.08), v(-1, 0, 0), v(0, 0, 1), flip=0.0)
        # a secretária fica à frente da pessoa (vista de frente) ou atrás (vista de trás)
        items.append((cam.depth(v(x, 0.6, zr + 0.2)), draw))
    if not alone:
        q = prof_pose(t)
        items.append((cam.depth(q["pel"]), lambda: (fig(ctx, cam, "prof", q, PROF, A),
                                                    S.box(ctx, cam, *_stack_box(q), (0.96, 0.96, 0.94), lw=1.0))))
    ordered(items)
    return s, ctx


def _stack_box(q):
    p = np.asarray(q["handL"]) + v(0, 0.02, 0)
    return (p[0] - 0.11, p[0] + 0.11, p[1], p[1] + 0.05, p[2] - 0.15, p[2] + 0.15)


# ================================================================ 4.11 · o professor entrega os exames (42.4–49.9)
CAM411 = CamTrack([(42.4, v(4.3, 2.6, -2.4), v(0.2, 0.8, 1.6), 50.0),
                   (49.9, v(3.6, 2.3, -1.6), v(0.3, 0.8, 1.7), 44.0)])


def shot411(t):
    cam = CAM411(t)
    s, ctx = classroom_scene(cam, t)
    grade(ctx, 0.06, 0.30)
    tag(ctx, "ETHAN", t, 42.4, 49.9, side="R")
    return s


# ================================================================ 4.12 · ponto de vista: a folha (49.9–54.5)
EY_Z = seat_z(ROWS_Z[1])
CAM412 = CamTrack([(49.9, v(-0.42, 1.52, EY_Z + 0.12), v(0.0, 0.76, ROWS_Z[1] - 0.10), 38.0),
                   (51.6, v(-0.38, 1.48, EY_Z + 0.04), v(-0.02, 0.76, ROWS_Z[1] - 0.10), 26.0),
                   (54.5, v(-0.36, 1.46, EY_Z + 0.00), v(-0.03, 0.76, ROWS_Z[1] - 0.10), 20.0)])


def shot412(t):
    """Por cima do ombro direito do Ethan: vira a folha e vê a nota."""
    cam = CAM412(t)
    zr = ROWS_Z[1]
    flip = ramp(t, 50.3, 51.1)
    c = v(0.0, 0.758, zr - 0.08) + v(0, 0.11 * math.sin(PI * flip), 0)
    s, ctx = new_surface()
    L.classroom(ctx, cam)

    def pose(q):
        rest_r, rest_l = v(-0.20, 0.80, zr + 0.06), v(0.20, 0.80, zr + 0.06)
        edge = c + v(-0.10 * math.cos(PI * flip), 0.0, 0.05)
        q["handR"] = rest_r + (edge - rest_r) * (ramp(t, 50.0, 50.3) * (1 - ramp(t, 51.1, 51.5)))
        q["handL"] = rest_l
        q["head"] = 0.45 + 0.15 * ramp(t, 51.5, 53.5)
        return q
    chair_parts(ctx, cam, 0.0, EY_Z, PI, (0.30, 0.32, 0.36), part="base")
    desk_at(ctx, cam, 0.0, zr)
    L.exam_paper(ctx, cam, c, v(-1, 0, 0), v(0, 0, 1), flip=flip)
    seated_person(ctx, cam, "ethan", 0.0, EY_Z, PI, ETHAN_U, A, chair_col=(0.30, 0.32, 0.36), pose_fn=pose,
                  lean=0.25)
    grade(ctx, 0.0, 0.35 + 0.15 * ramp(t, 51.5, 54.0))
    return s


# ================================================================ 4.13 · a cara do Ethan (54.5–57.4)
CAM413 = CamTrack([(54.5, v(-0.40, 1.42, 0.45), v(0.0, 1.00, EY_Z - 0.2), 36.0),
                   (57.4, v(-0.36, 1.40, 0.65), v(0.0, 0.98, EY_Z - 0.2), 32.0)])


def shot413(t):
    cam = CAM413(t)
    s, ctx = classroom_scene(cam, t, alone=True, ethan_head=0.25 + 0.45 * ramp(t, 55.6, 56.8))
    grade(ctx, 0.0, 0.40)
    tag(ctx, "ETHAN", t, 54.5, 57.4)
    return s


# ================================================================ 4.14 · a sala vazia (57.4–60.0)
CAM414 = CamTrack([(57.4, v(-4.2, 2.7, 6.2), v(0.0, 0.7, 1.2), 46.0),
                   (60.0, v(-4.0, 2.6, 5.8), v(0.0, 0.7, 1.4), 44.0)])


def shot414(t):
    cam = CAM414(t)
    s, ctx = classroom_scene(cam, t, alone=True, ethan_head=0.72)
    grade(ctx, 0.0, 0.45, tint=(0.20, 0.24, 0.40, 0.18))
    return s


# ================================================================ ecrã dividido: os dois de noite
HW = W // 2
HOOD_SIT = (0.70, -1.30)          # sentado no capô, virado para a cidade (+z)


def ryan_hood_pose(t, up=0.0):
    sitq = sit(HOOD_SIT[0], HOOD_SIT[1], 0.15, seat=0.95, lean=0.30, head=0.55, knee=0.30, foot_y=0.42)
    f, r = r3d.basis(0.15)
    for side, sg in (("L", -1), ("R", 1)):
        sitq["hand" + side] = np.asarray(sitq["pel"]) + f * 0.25 + r * (0.16 * sg) + v(0, 0.14, 0)
    standq = stand(HOOD_SIT[0] + 0.10, HOOD_SIT[1] + 0.70, 0.15, hip=HIP, head=0.0)
    for side in ("L", "R"):
        standq["hand" + side] = hang(standq, side)
    return pmix(sitq, standq, up)


def ethan_desk_pose(up=0.0):
    q = sit(1.12, 0.55, PI / 2, seat=0.46, lean=0.55 - 0.35 * up, head=0.75 - 0.55 * up)
    J = solve(q, A)
    f, r = r3d.basis(PI / 2)
    head = J["head"]
    inh = [head + f * 0.05 + r * (0.11 * sg) + v(0, -0.06, 0) for sg in (-1, 1)]     # cabeça nas mãos
    book = [v(1.50, 0.80, 0.50), v(1.52, 0.80, 0.86)]
    q["handL"] = inh[0] + (book[0] - inh[0]) * up
    q["handR"] = inh[1] + (book[1] - inh[1]) * up
    return q


def half_ryan(t, up=0.0):
    cam = S.look(v(5.2, 1.55, -6.4), v(-0.4, 1.0, 0.4), 46.0, W=HW, Hs=H)
    q = ryan_hood_pose(t, up)
    s, ctx = new_surface(HW, H)
    L.hill_land(ctx, cam, k=0.04, car_x=CAR_STOP,
                extra=[(cam.depth(v(HOOD_SIT[0], 1.0, HOOD_SIT[1])) - 3.0, lambda: fig(ctx, cam, "ryan", q, RYAN_SUIT, A))])
    S.vignette(ctx, HW, H, 0.45)
    ctx.set_source_rgba(0.04, 0.05, 0.14, 0.18)
    ctx.paint()
    return s


def half_ethan(t, up=0.0):
    import cap03 as C3
    cam = S.look(v(2.15, 1.42, -0.30), v(1.30, 0.98, 0.65), 46.0, W=HW, Hs=H)
    q = ethan_desk_pose(up)
    s, ctx = new_surface(HW, H)
    lamp = [v(1.9, 1.1, 0.55)]

    def under(c):
        chair_parts(c, cam, 1.08, 0.55, PI / 2, (0.30, 0.32, 0.38), part="base")
        chair_parts(c, cam, 1.08, 0.55, PI / 2, (0.30, 0.32, 0.38), part="back")
        fig(c, cam, "ethan", q, ETHAN_U, A, only="legs")

    def extra(c):
        C3.heart_book(c, cam, v(1.72, 0.765, 0.70))
        L.exam_paper(c, cam, v(1.80, 0.762, 0.28), v(0, 0, -1), v(-1, 0, 0), flip=1.0)
        lamp[0] = L.desk_lamp(c, cam, 2.02, 0.76, 0.20, toward=v(1.72, 0.77, 0.70))
        fig(c, cam, "ethan", q, ETHAN_U, A, only="upper")
    L.dorm(ctx, cam, night=True, under=under, extra=extra)
    lx, ly = cam.px(lamp[0])
    S.light_mul(ctx, HW, H, [(lx, ly, 700, (0.95, 0.80, 0.50), 1.0)], (0.20, 0.22, 0.34))
    S.glow(ctx, lx, ly, 70, (1.0, 0.85, 0.55), 0.28)
    S.vignette(ctx, HW, H, 0.45)
    return s


def split(t, up_r=0.0, up_e=0.0, line_a=1.0):
    s, ctx = new_surface()
    ctx.set_source_surface(half_ryan(t, up_r), 0, 0)
    ctx.paint()
    ctx.set_source_surface(half_ethan(t, up_e), HW, 0)
    ctx.paint()
    if line_a > 0:
        ctx.rectangle(HW - 3, 0, 6, H)
        ctx.set_source_rgba(0.96, 0.96, 0.94, line_a)
        ctx.fill()
    return s, ctx


# ================================================================ 4.15 · os dois prontos a desistir (60.0–65.5)
def shot415(t):
    s, ctx = split(t, line_a=1.0 - ramp(t, 65.0, 65.5))
    a = ramp(t, 60.0, 60.3) * (1 - ramp(t, 64.8, 65.2))
    name_tag(ctx, "RYAN", a, "L")
    name_tag(ctx, "ETHAN", a, "R")
    return s


# ================================================================ 4.16 · flashback do telhado (65.5–72.5)
FLASH = [(65.5, 68.9, 16, 21.0), (68.9, 69.7, 17, 27.6), (69.7, 70.9, 111, 42.2), (70.9, 72.5, 19, 39.0)]


def flash_frame(t):
    import cap01 as C1
    for a, b, n, t1 in FLASH:
        if t < b or (a, b) == FLASH[-1][:2]:
            surf = getattr(C1, f"shot{n}")(t1 + (t - a))
            break
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(0.5, 0.5, 0.5)                   # memória: meio dessaturado, quente, bordas suaves
    ctx.set_operator(cairo.OPERATOR_HSL_SATURATION)
    ctx.paint_with_alpha(0.55)
    ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
    ctx.set_source_rgba(1.0, 0.80, 0.50, 0.45)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    S.vignette(ctx, W, H, 0.55)
    return surf, ctx


def shot416(t):
    surf, ctx = flash_frame(t)
    if t < 66.2:                                         # o meio do ecrã divide-se e funde-se na memória
        base, _ = split(min(t, 65.49), line_a=0.0)
        out, c = new_surface()
        c.set_source_surface(base, 0, 0)
        c.paint()
        c.set_source_surface(surf, 0, 0)
        c.paint_with_alpha(ramp(t, 65.5, 66.2))
        return out
    if t > 72.2:
        ctx.set_source_rgba(1, 1, 1, ramp(t, 72.2, 72.5) * 0.8)
        ctx.paint()
    return surf


# ================================================================ 4.17 · nenhum desistiu (72.5–77.0)
def shot417(t):
    s, ctx = split(t, up_r=ramp(t, 73.0, 74.6), up_e=ramp(t, 73.4, 75.0), line_a=ramp(t, 72.5, 72.8))
    ctx.set_source_rgba(1, 1, 1, 0.8 * (1 - ramp(t, 72.5, 72.9)))
    ctx.paint()
    a = ramp(t, 72.7, 73.0) * (1 - ramp(t, 75.8, 76.2))
    name_tag(ctx, "RYAN", a, "L")
    name_tag(ctx, "ETHAN", a, "R")
    if t > 76.2:
        ctx.set_source_rgba(0, 0, 0, ramp(t, 76.2, 76.95))
        ctx.paint()
    return s


SHOTS = [(0.0, 5.6, shot41, "banco"), (5.6, 11.2, shot42, "gabinete"), (11.2, 14.6, shot43, "folheia"),
         (14.6, 17.3, shot44, "devolve"), (17.3, 20.5, shot45, "dreams"), (20.5, 26.0, shot46, "colina"),
         (26.0, 29.8, shot47, "tabuleta"), (29.8, 35.9, shot48, "capô"), (35.9, 39.2, shot49, "anoitece"),
         (39.2, 42.4, shot410, "all in"), (42.4, 49.9, shot411, "exames"), (49.9, 54.5, shot412, "a folha"),
         (54.5, 57.4, shot413, "a cara"), (57.4, 60.0, shot414, "sala vazia"), (60.0, 65.5, shot415, "dividido"),
         (65.5, 72.5, shot416, "flashback"), (72.5, 77.01, shot417, "nenhum desistiu")]
CUTS = [a for a, *_ in SHOTS]
KEYS = [("4.1", 3.0, "RYAN de fato (que não lhe serve) a caminho do CITY BANK, o plano debaixo do braço."),
        ("4.2", 7.0, "Gabinete do gerente: o Ryan empurra o plano de negócio por cima da secretária."),
        ("4.3", 13.0, "Insert: o gerente folheia as páginas, nove segundos."),
        ("4.4", 15.8, "Devolve o plano por cima da secretária; o Ryan baixa os olhos."),
        ("4.5", 18.5, "Por cima do ombro do Ryan: «I'm sorry. We don't lend money to dreams.»"),
        ("4.6", 23.5, "Fim de tarde: o carro vermelho dele sobe a colina e pára junto ao terreno vazio."),
        ("4.7", 28.5, "RYAN em frente ao terreno: ervas, lama, a tabuleta enferrujada FOR SALE, a cidade lá em baixo."),
        ("4.8", 34.5, "Insert no capô: a caderneta das poupanças, a chave do carro, os papéis do empréstimo."),
        ("4.9", 38.5, "Fica a olhar até escurecer; as luzes da cidade acendem-se."),
        ("4.10", 40.5, "«All in. Everything or nothing.» De frente, à noite."),
        ("4.11", 46.0, "ETHAN: o professor anda entre as mesas a entregar os exames."),
        ("4.12", 53.0, "Ponto de vista: vira a folha. 38, circulado a vermelho. FAIL."),
        ("4.13", 56.5, "A cara do Ethan; a cabeça desce."),
        ("4.14", 59.0, "A sala vazia, ele sozinho na mesa (silêncio)."),
        ("4.15", 62.5, "Ecrã dividido, à noite: RYAN sentado no capô na colina | ETHAN de cabeça nas mãos."),
        ("4.16", 68.0, "A linha do meio desaparece: flashback do telhado aos 16 anos (cidade, aperto de mão)."),
        ("4.17", 75.0, "Volta a dividir-se: o Ryan levanta-se, o Ethan volta ao livro. Nenhum desistiu.")]
