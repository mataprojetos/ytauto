"""LF002 · cap. 3 · Two roads (2:01–3:28). Dia a dia dos dois em planos de ecrã inteiro alternados (nome no canto),
depois a avó do Ryan adoece: a clínica cheia, 11 horas de espera, 4 minutos de consulta, o autocarro de volta.

3.1  a cidade de madrugada (o mesmo mundo)            3.9  RYAN ao portátil: as perguntas escritas no ecrã
3.2  ETHAN: despertador às 6:00 na residência          3.10 montagem cada vez mais rápida (meses, anos)
3.3  RYAN: sai do turno da noite no armazém            3.11 RYAN: a avó doente na cama, inverno
3.4  ETHAN: anfiteatro, diapositivo «206 BONES»        3.12 a sala de espera da clínica a abarrotar
3.5  RYAN: armazém à noite, a carregar caixas          3.13 o relógio da parede a correr (11 horas)
3.6  ETHAN: café no campus com colegas                 3.14 a consulta: o médico olha para o relógio (4 minutos)
3.7  RYAN: sozinho no autocarro à noite                3.15 autocarro: a avó segura-lhe a mão
3.8  ETHAN: a estudar o coração à noite                3.16 RYAN à janela, as luzes da cidade a passar
"""
from lf_core import *   # noqa: F401,F403
import sets_lf as L

DUR = 87.0
VO_AT = 0.6
Y = "18"                      # anos de faculdade
HIP_Y = hip(Y)

ETHAN_U = dict(top=ETHAN_C, sleeve="long", pants=D.JEANS, shoes=D.SNEAK)
ETHAN_PJ = dict(top=(0.62, 0.74, 0.92), sleeve="short", pants=(0.40, 0.48, 0.66), shoes=None)
RYAN_W = dict(top=RYAN_C, sleeve="long", pants=(0.22, 0.22, 0.26), shoes=(0.30, 0.24, 0.20), hood=RYAN_C)
GRANNY = dict(top=(0.62, 0.52, 0.70), sleeve="long", pants=(0.45, 0.45, 0.50), shoes=D.SHOE, hair=(0.74, 0.74, 0.77),
              bun=True)
GRANNY_BED = dict(top=(0.86, 0.80, 0.90), sleeve="long", pants=(0.86, 0.80, 0.90), hair=(0.74, 0.74, 0.77), bun=True)
DOCTOR = dict(coat=D.COAT, top=(0.70, 0.80, 0.86), pants=(0.32, 0.34, 0.40), shoes=D.SHOE, steth=True,
              hair=(0.30, 0.22, 0.16))
FRIEND_A = dict(top=(0.88, 0.70, 0.30), sleeve="long", pants=D.JEANS, shoes=D.SNEAK, hair=(0.20, 0.14, 0.10),
                bun=True)
FRIEND_B = dict(top=(0.40, 0.62, 0.40), sleeve="short", pants=(0.32, 0.30, 0.28), shoes=D.SNEAK,
                hair=(0.55, 0.36, 0.18))


def tag(ctx, name, t, t0, t1, side="L"):
    name_tag(ctx, name, ramp(t, t0, t0 + 0.25) * (1 - ramp(t, t1 - 0.2, t1)), side)


def grade(ctx, warm=0.10, vig=0.30, tint=None):
    if warm:
        ctx.set_source_rgba(1.0, 0.85, 0.6, warm * 0.35)
        ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)
    if tint:
        ctx.set_source_rgba(*tint)
        ctx.paint()
    S.vignette(ctx, W, H, vig)


def lying(x, z_pel, top, yaw=PI, lean=-1.45, head=0.20, sit_k=0.0):
    """Deitado de costas na cama (pés para -z), a sentar-se com sit_k (0 deitado .. 1 sentado)."""
    q = dict(pel=v(x, top + 0.10, z_pel), yaw=yaw, lean=lean + (1.45 - 0.12) * sit_k, roll=0.0,
             head=head - 0.10 * sit_k, head_yaw=0.0)
    f, r = r3d.basis(yaw)
    for side, sg in (("R", 1), ("L", -1)):
        q["foot" + side] = q["pel"] + f * 0.80 + r * (0.10 * sg) + v(0, -0.06, 0)    # pernas esticadas
        q["knee_t" + side] = q["pel"] + f * 0.40 + r * (0.11 * sg) + v(0, 0.04, 0)
        q["hand" + side] = q["pel"] + f * (0.25 + 0.10 * sit_k) + r * (0.24 * sg) + v(0, 0.05 + 0.10 * sit_k, 0)
    return q


def seated(x, z, yaw, seat=0.46, **kw):
    return sit(x, z, yaw, seat=seat, **kw)


def floor_sit(x, z, yaw, lean=-0.15, head=0.15, against=False):
    """Sentado no chão, pernas dobradas à frente (ou encostado à parede a dormir)."""
    f, r = r3d.basis(yaw)
    pel = v(x, 0.12, z)
    q = dict(pel=pel, yaw=yaw, lean=lean, roll=0.0, head=head, head_yaw=0.0)
    for side, sg in (("R", 1), ("L", -1)):
        ft = pel + f * 0.55 + r * (0.14 * sg)
        ft[1] = 0.07
        q["foot" + side] = ft
        q["knee_t" + side] = pel + f * 0.35 + r * (0.15 * sg) + v(0, 0.40, 0)
        q["hand" + side] = pel + f * 0.38 + r * (0.18 * sg) + v(0, 0.30, 0)
    if against:
        q["roll"] = 0.12
        q["head"] = 0.55
        q["head_yaw"] = 0.35
    return q


def carry(q, size=0.25):
    """Mãos dos lados de uma caixa à frente do peito; devolve (pose, centro da caixa)."""
    f, r = r3d.basis(q["yaw"])
    sh = (shoulder(q, "L") + shoulder(q, "R")) / 2
    c = sh + f * 0.30 + v(0, -0.28, 0)
    q = dict(q)
    q["handL"] = c - r * (size + 0.01)
    q["handR"] = c + r * (size + 0.01)
    return q, c


# ================================================================ 3.1 · a cidade de madrugada (0–5.8)
CAM31 = CamTrack([(0.0, v(0.0, 6.0, -10.0), v(0.0, 2.0, 60.0), 46.0),
                  (5.8, v(0.0, 3.5, -6.0), v(0.0, 0.0, 60.0), 44.0)])


def shot31(t):
    s, ctx = new_surface()
    L.dawn_city(ctx, CAM31(t), k=0.35 + 0.25 * ramp(t, 0, 5.8))
    grade(ctx, 0.15, 0.35)
    return s


# ================================================================ 3.2 · ETHAN: despertador (5.8–7.85)
BED_TOP = 0.50
CAM32 = CamTrack([(5.8, v(-0.2, 1.65, -1.3), v(-1.75, 0.70, 1.4), 44.0),
                  (7.85, v(-0.3, 1.60, -1.0), v(-1.75, 0.75, 1.5), 42.0)])


def in_bed(ctx, cam, name, q, o, age, blanket_col, sit_k, eyes="open", z1=1.95):
    """Deitado/sentado na cama: corpo, cobertor mole até ao peito, e os braços por cima só quando se senta."""
    fig(ctx, cam, name, q, o, age, eyes=eyes)
    L.soft_blanket(ctx, cam, -2.12, -1.33, -0.50, z1, BED_TOP + 0.02, h=0.14, col=blanket_col)
    if sit_k > 0.35:
        fig(ctx, cam, name, q, o, age, only="arms")


def shot32(t):
    cam = CAM32(t)
    k = ramp(t, 6.6, 7.6)
    q = lying(-1.72, 1.55, BED_TOP, sit_k=k)
    f, r = r3d.basis(q["yaw"])
    for side, sg in (("R", 1), ("L", -1)):           # deitado: mãos ao lado das ancas; sentado: no colo
        lay = q["pel"] + r * (0.20 * sg) + v(0, 0.02, 0) + f * 0.10
        lap = q["pel"] + f * 0.30 + r * (0.12 * sg) + v(0, 0.16, 0)
        q["hand" + side] = lay + (lap - lay) * k
    ring = 1.0 - ramp(t, 7.3, 7.6)
    s, ctx = new_surface()

    def under(c):
        in_bed(c, cam, "ethan", q, ETHAN_PJ, Y, (0.74, 0.82, 0.95), k, eyes="closed" if t < 6.9 else "open")
        L.alarm_clock(c, cam, -0.98, 0.55, 2.0, ring=ring, t=t)
    L.dorm(ctx, cam, dawn=0.25, under=under)
    grade(ctx, 0.05, 0.45, tint=(0.08, 0.10, 0.22, 0.25))
    tag(ctx, "ETHAN", t, 5.8, 7.85)
    return s


# ================================================================ 3.3 · RYAN: sai do turno da noite (7.85–11.5)
OUT33 = Walk([(7.4, 0.3, 4.0), (11.6, 0.0, 10.6)], [(7.4, 0.0), (11.6, 0.0)], stride=0.58, t_start=7.4)
CAM33 = CamTrack([(7.85, v(-1.2, 1.7, 0.6), v(0.0, 1.2, 9.0), 46.0),
                  (11.5, v(-1.0, 1.7, 2.6), v(0.0, 1.3, 12.0), 44.0)])


def shot33(t):
    cam = CAM33(t)
    q = walk_pose(OUT33, t, Y, amp=0.10, head=0.25)    # cabeça baixa, cansado
    s, ctx = new_surface()
    L.warehouse(ctx, cam, door_open=0.85)
    shadow_at(ctx, cam, q["pel"][0], q["pel"][2], 0.3, 0.3)
    fig(ctx, cam, "ryan", q, RYAN_W, Y, eyes="sleep")
    grade(ctx, 0.0, 0.45, tint=(0.10, 0.10, 0.22, 0.20))
    tag(ctx, "RYAN", t, 7.85, 11.5, side="R")
    return s


# ================================================================ 3.4 · ETHAN: anfiteatro (11.5–17.7)
ROWS = [(i, 1.0 + i * 1.3, i * 0.40) for i in range(7)]
STUDENTS = [(-2.4, 1), (-1.2, 1), (1.4, 1), (2.6, 1), (-3.0, 2), (-1.8, 2), (0.0, 2), (1.2, 2), (3.4, 2),
            (-2.2, 3), (-0.6, 3), (0.8, 3), (2.2, 3), (-3.2, 4), (-1.0, 4), (1.6, 4), (3.0, 4), (-2.0, 5), (0.4, 5),
            (2.4, 5)]
CAM34 = CamTrack([(11.5, v(6.3, 3.4, 6.5), v(-1.0, 1.9, 1.0), 50.0),
                  (17.7, v(6.0, 3.2, 5.5), v(-0.6, 1.8, 1.4), 44.0)])


def student_pose(x, row, write=0.0, t=0.0):
    i, z0, y = ROWS[row]
    q = seated(x, z0 + 0.75, PI, seat=y + 0.45, lean=0.25, head=0.35)
    f, r = r3d.basis(PI)
    q["handR"] = v(x - 0.12 + 0.03 * math.sin(t * 9) * write, y + 0.78, z0 + 0.18)
    q["handL"] = v(x + 0.16, y + 0.78, z0 + 0.22)
    for side, sg in (("R", 1), ("L", -1)):
        q["foot" + side] = v(x - 0.12 * sg, y + 0.07, z0 + 0.25)
    return q


def shot34(t):
    cam = CAM34(t)
    s, ctx = new_surface()
    L.lecture_hall(ctx, cam, slide=lambda c: L.skeleton_slide(c, cam, t))
    people = []
    for k, (x, row) in enumerate(STUDENTS):
        people.append((f"s{k}", student_pose(x, row, write=k % 2, t=t + k), extra(k)))
    people.append(("ethan", student_pose(0.15, 1, write=1.0, t=t), ETHAN_U))
    for name, q, o in sorted(people, key=lambda p: -cam.depth(p[1]["pel"])):
        fig(ctx, cam, name, q, o, Y, eyes="open")
    grade(ctx, 0.12, 0.30)
    tag(ctx, "ETHAN", t, 11.5, 17.7, side="R")   # à esquerda o ecrã branco tapava o nome
    return s


# ================================================================ 3.5 · RYAN: armazém à noite (17.7–22.7)
CARRY35 = Walk([(17.2, -1.0, 1.0), (22.9, 1.6, 7.6)], [(17.2, 0.4), (22.9, 0.4)], stride=0.56, t_start=17.2)
CAM35 = CamTrack([(17.7, v(0.9, 1.55, 5.6), v(-0.6, 1.0, 1.9), 44.0),
                  (22.7, v(2.7, 1.55, 10.0), v(1.3, 1.0, 6.8), 44.0)])


def shot35(t):
    cam = CAM35(t)
    q = walk_pose(CARRY35, t, Y, amp=0.0, head=0.20, lean=0.10)
    q, c = carry(q)
    s, ctx = new_surface()
    L.warehouse(ctx, cam, door_open=0.0)
    shadow_at(ctx, cam, q["pel"][0], q["pel"][2], 0.3, 0.3)
    J = solve(q, Y)
    if cam.depth(c) > cam.depth(J["chest"]):          # vemo-lo por trás: a caixa fica escondida à frente do peito
        L.cardboard(ctx, cam, c, q["yaw"])
        fig(ctx, cam, "ryan", q, RYAN_W, Y)
    else:
        fig(ctx, cam, "ryan", q, RYAN_W, Y, before=lambda c_: L.cardboard(c_, cam, c, q["yaw"]))
    grade(ctx, 0.0, 0.45, tint=(0.10, 0.10, 0.20, 0.22))
    tag(ctx, "RYAN", t, 17.7, 22.7, side="R")
    return s


# ================================================================ 3.6 · ETHAN: café com colegas (22.7–27.0)
CAM36 = CamTrack([(22.7, v(1.9, 1.45, -1.6), v(0.0, 0.95, 0.4), 40.0),
                  (27.0, v(1.6, 1.40, -1.2), v(0.0, 0.95, 0.4), 38.0)])
TABLE36 = (0.0, 0.4)


def cafe_sitter(ang, t, laugh=0.0, phase=0.0):
    x = TABLE36[0] + math.sin(ang) * 0.72
    z = TABLE36[1] + math.cos(ang) * 0.72
    yaw = ang + PI
    q = seated(x, z, yaw, seat=0.46, lean=0.10, head=0.08 - 0.20 * laugh)
    f, r = r3d.basis(yaw)
    q["handR"] = v(x, 0.78, z) + f * 0.30 + r * 0.10
    q["pel"] = q["pel"] + v(0, 0.012 * laugh * abs(math.sin(2 * PI * 3.0 * t + phase)), 0)
    return q


def shot36(t):
    cam = CAM36(t)
    laugh = ramp(t, 24.0, 24.4) * (1 - ramp(t, 26.0, 26.6))
    s, ctx = new_surface()
    L.cafe(ctx, cam)
    sitters = []
    for name, ang, o, ph in (("ethan", PI + 0.5, ETHAN_U, 0.0), ("fa", -0.9, FRIEND_A, 1.0), ("fb", 1.3, FRIEND_B, 2.0)):
        x = TABLE36[0] + math.sin(ang) * 0.78
        z = TABLE36[1] + math.cos(ang) * 0.78
        sitters.append((name, x, z, ang + PI, o, ph))
    tdep = cam.depth(v(TABLE36[0], 0.7, TABLE36[1]))

    def draw(name, x, z, yaw, o, ph):
        def pf(q):
            f, r = r3d.basis(yaw)
            q["handR"] = v(TABLE36[0], 0.80, TABLE36[1]) - f * 0.0 + (v(x, 0, z) - v(TABLE36[0], 0, TABLE36[1])) * 0.55 \
                + r * 0.10 + v(0, 0, 0)
            q["handR"][1] = 0.80
            q["head"] = 0.08 - 0.20 * laugh
            q["pel"] = np.asarray(q["pel"]) + v(0, 0.012 * laugh * abs(math.sin(2 * PI * 3.0 * t + ph)), 0)
            return q
        seated_person(ctx, cam, name, x, z, yaw, o, Y, chair_col=(0.35, 0.36, 0.40), lean=0.10,
                      eyes="sleep" if laugh > 0.5 else "open", pose_fn=pf)
    order = sorted(sitters, key=lambda p: -cam.depth(v(p[1], 0.8, p[2])))
    for it in order:
        if cam.depth(v(it[1], 0.8, it[2])) > tdep:
            draw(*it)
    L.round_table(ctx, cam, *TABLE36)
    for k, a in enumerate((PI + 0.5, -0.9, 1.3)):
        L.cup(ctx, cam, TABLE36[0] + math.sin(a) * 0.25, 0.74, TABLE36[1] + math.cos(a) * 0.25)
    for it in order:
        if cam.depth(v(it[1], 0.8, it[2])) <= tdep:
            draw(*it)
    grade(ctx, 0.35, 0.30)
    return s


# ================================================================ 3.7 · RYAN: sozinho no autocarro (27.0–31.6)
CAM37 = CamTrack([(27.0, v(-0.45, 1.45, 0.20), v(1.6, 1.05, 3.4), 48.0),
                  (31.6, v(-0.40, 1.43, 0.55), v(1.6, 1.05, 3.4), 46.0)])


def bus_seat(x, row, head_yaw=0.0, head=0.10):
    zb = -1.0 + 0.6 + row * 1.0
    q = sit(x, zb - 0.16, PI, seat=0.52, lean=0.06, head=head, knee=0.42, spread=0.10)
    q["head_yaw"] = head_yaw
    return q


def shot37(t):
    cam = CAM37(t)
    q = bus_seat(0.78, 3, head_yaw=-0.75, head=0.20)  # olha pela janela (+x)
    f, r = r3d.basis(q["yaw"])
    q["handL"] = np.asarray(q["pel"]) + f * 0.28 - r * 0.11 + v(0, 0.14, 0)      # mãos no colo
    q["handR"] = np.asarray(q["pel"]) + f * 0.28 + r * 0.11 + v(0, 0.14, 0)
    s, ctx = new_surface()

    def seats(c, row):
        if row == 3:
            fig(c, cam, "ryan", q, RYAN_W, Y)
    L.bus_interior(ctx, cam, t, seats, night=True)
    grade(ctx, 0.0, 0.45, tint=(0.05, 0.06, 0.16, 0.18))
    tag(ctx, "RYAN", t, 27.0, 31.6, side="R")
    return s


# ================================================================ 3.8 · ETHAN: o coração, à noite (31.6–35.4)
CAM38 = CamTrack([(31.6, v(2.00, 1.40, -0.55), v(1.35, 0.95, 0.60), 46.0),
                  (35.4, v(1.98, 1.38, -0.35), v(1.38, 0.95, 0.62), 42.0)])


def heart_book(ctx, cam, c, reader_yaw=PI / 2):
    """Livro aberto na secretária, virado para quem o lê: página da esquerda com texto, página da direita com um
    coração humano (anatómico)."""
    f, r = r3d.basis(reader_yaw)
    down = -f                                          # o "para baixo" da página aponta para quem lê
    pts = [c - r * 0.24 - down * 0.16, c + r * 0.24 - down * 0.16, c + r * 0.24 + down * 0.16, c - r * 0.24 + down * 0.16]
    S.poly(ctx, cam, pts, (0.97, 0.96, 0.92), LINE, 1.2)
    S.seg(ctx, cam, c - down * 0.16, c + down * 0.16, (0.6, 0.6, 0.6), 1.0)
    for k in range(6):                                 # texto da página da esquerda
        a = c - r * 0.21 + down * (-0.11 + 0.045 * k) + v(0, 0.001, 0)
        S.seg(ctx, cam, a, a + r * (0.17 - 0.04 * (k == 5)), (0.62, 0.62, 0.66), 1.0)
    L.anatomical_heart(ctx, cam, c + r * 0.12 + v(0, 0.002, 0), r, down, 0.11, lw=1.0)


def shot38(t):
    cam = CAM38(t)
    lamp_pt = [v(1.9, 1.1, 0.55)]
    q = seated(1.12, 0.55, PI / 2, seat=0.46, lean=0.32, head=0.60)
    q["handL"] = v(1.42, 0.79, 0.43)                  # antebraços pousados na beira da mesa, cotovelos dobrados
    q["handR"] = v(1.42, 0.79, 0.76) + v(0, 0.006 * math.sin(t * 3), 0)
    q["head"] = 0.55 + 0.04 * math.sin(t * 1.3)
    s, ctx = new_surface()

    def under(c):
        chair_parts(c, cam, 1.08, 0.55, PI / 2, (0.30, 0.32, 0.38), part="base")
        chair_parts(c, cam, 1.08, 0.55, PI / 2, (0.30, 0.32, 0.38), part="back")
        fig(c, cam, "ethan", q, ETHAN_U, Y, only="legs")

    def extra(c):
        heart_book(c, cam, v(1.72, 0.765, 0.70))
        lamp_pt[0] = L.desk_lamp(c, cam, 2.02, 0.76, 0.20, toward=v(1.72, 0.77, 0.70))
        fig(c, cam, "ethan", q, ETHAN_U, Y, only="upper")
    L.dorm(ctx, cam, night=True, under=under, extra=extra)
    lx, ly = cam.px(lamp_pt[0])
    S.light_mul(ctx, W, H, [(lx, ly, 900, (0.95, 0.80, 0.50), 1.0)], (0.22, 0.24, 0.36))
    S.glow(ctx, lx, ly, 90, (1.0, 0.85, 0.55), 0.30)
    grade(ctx, 0.0, 0.45)
    tag(ctx, "ETHAN", t, 31.6, 35.4)
    return s


# ================================================================ 3.9 · RYAN: as perguntas no portátil (35.4–46.4)
QUESTIONS = ["How do you start a business?", "How do you read a balance sheet?",
             "How do you build something from nothing?"]
Q_T = [(39.0, 41.0), (41.0, 43.1), (43.1, 45.8)]


def typed_count(t):
    n = 0.0
    for (a, b), qtxt in zip(Q_T, QUESTIONS):
        n += len(qtxt) * clamp((t - a) / (b - a - 0.3))
    return n


CAM39A = CamTrack([(35.4, v(-1.0, 1.55, 0.9), v(0.95, 0.95, 2.0), 42.0),
                   (39.0, v(-0.7, 1.50, 1.05), v(0.95, 0.95, 2.0), 40.0)])
CAM39B = CamTrack([(39.0, v(1.05, 1.16, 1.50), v(1.05, 0.95, 2.02), 40.0),      # ponto de vista dele
                   (46.4, v(1.05, 1.13, 1.60), v(1.05, 0.95, 2.02), 36.0)])


def ryan_desk_pose(t):
    q = seated(1.05, 1.15, 0.0, seat=0.46, lean=0.25, head=0.30)
    tap = 0.015 * abs(math.sin(t * 14)) if 39.0 < t < 45.8 else 0.0
    q["handL"] = v(0.93, 0.80 + tap, 1.80)
    q["handR"] = v(1.17, 0.80 + 0.015 * abs(math.cos(t * 13)) * (39 < t < 45.8), 1.80)
    return q


def shot39(t):
    cam = CAM39A(t) if t < 39.0 else CAM39B(t)
    q = ryan_desk_pose(t)
    s, ctx = new_surface()

    def under(c):
        if pov:
            return
        chair_parts(c, cam, 1.05, 1.11, 0.0, (0.25, 0.26, 0.30), part="base")
        chair_parts(c, cam, 1.05, 1.11, 0.0, (0.25, 0.26, 0.30), part="back")
        fig(c, cam, "ryan", q, RYAN_W, Y, only="legs")

    pov = t >= 39.0

    def extra(c):
        S.laptop(c, cam, 1.05, 0.76, 1.95, 0.0, scr=(0.88, 0.93, 1.0), body=(0.40, 0.42, 0.46),
                 content=L.screen_text(cam, QUESTIONS, typed_count(t)))
        if not pov:                                   # no ponto de vista dele os ombros tapavam o ecrã: só o ecrã
            fig(c, cam, "ryan", q, RYAN_W, Y, only="upper")
    L.ryan_room(ctx, cam, under=under, extra=extra)
    sx, sy = cam.px(v(1.05, 0.95, 2.05))
    S.light_mul(ctx, W, H, [(sx, sy, 800, (0.55, 0.65, 0.85), 1.0)], (0.16, 0.17, 0.24))
    S.glow(ctx, sx, sy, 200, (0.6, 0.75, 1.0), 0.25)
    grade(ctx, 0.0, 0.45)
    tag(ctx, "RYAN", t, 35.4, 46.4, side="R")
    return s


# ================================================================ 3.10 · montagem: meses, anos (46.4–50.2)
MONTAGE = [(shot32, 7.2), (shot33, 9.5), (shot34, 14.0), (shot35, 20.0), (shot36, 25.0), (shot37, 29.0),
           (shot38, 33.0), (shot39, 44.0)]


def shot310(t):
    """Os mesmos planos a passar cada vez mais depressa, com um calendário a desfolhar por cima."""
    u = clamp((t - 46.4) / 3.8)
    n = int(len(MONTAGE) * 3 * (u ** 1.6))
    fn, base_t = MONTAGE[n % len(MONTAGE)]
    s = fn(base_t + (t - 46.4) * 0.3)
    ctx = cairo.Context(s)
    ctx.set_source_rgba(0, 0, 0, 0.25)
    ctx.paint()
    # folhas de calendário a voar
    for k in range(int(6 + 30 * u)):
        ph = (t * (1.5 + 2.5 * u) + k * 0.137) % 1.0
        x = W * (0.5 + 0.45 * math.sin(k * 2.1)) + ph * 120 * math.cos(k)
        y = H * (0.15 + 0.8 * ph)
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(k + ph * 4)
        ctx.rectangle(-26, -32, 52, 64)
        ctx.set_source_rgba(0.98, 0.98, 0.96, 0.85 * (1 - ph))
        ctx.fill_preserve()
        ctx.set_source_rgba(0.8, 0.15, 0.15, 0.85 * (1 - ph))
        ctx.set_line_width(2)
        ctx.stroke()
        ctx.restore()
    return s


# ================================================================ 3.11 · RYAN: a avó adoece (50.2–53.6)
CAM311 = CamTrack([(50.2, v(-0.45, 1.70, -1.25), v(-1.30, 0.80, 1.80), 42.0),
                   (53.6, v(-0.55, 1.65, -0.95), v(-1.30, 0.82, 1.80), 38.0)])


def shot311(t):
    cam = CAM311(t)
    g = lying(-1.72, 1.55, BED_TOP, head=0.25)
    g["head_yaw"] = 0.5
    def rpf(q):
        q["handR"] = v(-1.36, 0.70, 1.40)            # a mão dele pousada no cobertor, junto à dela
        q["head"] = 0.30
        return q
    s, ctx = new_surface()

    f, r = r3d.basis(g["yaw"])
    for side, sg in (("R", 1), ("L", -1)):
        g["hand" + side] = g["pel"] + r * (0.20 * sg) + v(0, 0.02, 0) + f * 0.10

    def under(c):
        in_bed(c, cam, "granny", g, GRANNY_BED, "adult", (0.72, 0.58, 0.68), 0.0, eyes="closed")

    def extra(c):
        seated_person(c, cam, "ryan", -0.55, 1.25, -PI / 2, RYAN_W, "adult", chair_col=(0.45, 0.36, 0.28),
                      lean=0.30, pose_fn=rpf)
    L.dorm(ctx, cam, dawn=0.6, under=under, extra=extra)
    # neve a cair lá fora (por cima de tudo, só na zona da janela)
    rng = np.random.default_rng(4)
    for k in range(60):
        p = v(rng.uniform(-0.6, 0.6), 1.0 + ((rng.uniform(0, 1.1) - t * 0.25) % 1.1), 2.45)
        x, y = cam.px(p)
        ctx.arc(x, y, 2.0, 0, 2 * PI)
        ctx.set_source_rgba(1, 1, 1, 0.8)
        ctx.fill()
    grade(ctx, 0.0, 0.40, tint=(0.70, 0.78, 0.90, 0.10))
    return s


# ================================================================ 3.12 · a sala de espera (53.6–63.4)
# Refeita (pedido do dono): uma só fila de 6 cadeiras encostada à parede do fundo, todas ocupadas, e pouca gente à
# volta, cada um num sítio livre (nada a atravessar cadeiras nem pessoas).
ROW_Z, ROW_X0, ROW_DX = 5.25, -4.10, 0.58
SEATED = [("w0", extra(1)), ("w1", extra(2)), ("granny", None), ("ryan", None), ("w2", extra(4)), ("w3", extra(0))]
OLD_MAN = dict(top=(0.52, 0.40, 0.30), sleeve="long", pants=(0.35, 0.34, 0.32), shoes=D.SHOE, hair=(0.74, 0.74, 0.77))
KID = dict(top=(0.95, 0.75, 0.30), sleeve="short", pants=(0.30, 0.40, 0.70), shoes=D.SNEAK)
MOTHER = dict(top=(0.70, 0.45, 0.55), sleeve="long", pants=(0.30, 0.30, 0.36), shoes=D.SHOE, hair=(0.25, 0.16, 0.10),
              bun=True)
CAM312A = CamTrack([(53.6, v(0.9, 1.75, 0.6), v(-2.4, 0.85, 5.0), 46.0),
                    (57.6, v(0.6, 1.70, 1.2), v(-2.6, 0.85, 5.0), 44.0)])
CAM312B = CamTrack([(57.6, v(-1.0, 1.55, 2.2), v(-2.6, 0.75, 5.0), 42.0),
                    (60.0, v(-2.4, 1.50, 2.0), v(-4.0, 0.70, 4.4), 42.0),
                    (63.4, v(-3.6, 1.40, 1.4), v(-5.55, 0.55, 2.9), 40.0)])


def waiting_scene(cam, t, clock_h=9.0):
    s, ctx = new_surface()
    L.waiting_room(ctx, cam)
    L.clock_face(ctx, cam, v(0.8, 2.3, 5.98), v(0, 0, -1), v(0, 1, 0), 0.28, clock_h)
    items = []
    for i, (name, o) in enumerate(SEATED):
        x = ROW_X0 + i * ROW_DX
        if name == "granny":
            o, eyes, kw = GRANNY, "closed", dict(lean=0.35, head=0.40)
        elif name == "ryan":
            o, eyes, kw = RYAN_W, "open", dict(lean=0.25, head=0.15)
        else:
            eyes, kw = ("closed" if i % 2 else "open"), dict(lean=0.15 + 0.1 * (i % 3), head=0.2 + 0.1 * (i % 2))
        items.append((cam.depth(v(x, 0.6, ROW_Z)),
                      (lambda x=x, name=name, o=o, eyes=eyes, kw=kw:
                       lambda: seated_person(ctx, cam, name, x, ROW_Z, PI, o, "adult", chair_col=(0.30, 0.52, 0.70),
                                             eyes=eyes, **kw))()))
    floor_q = floor_sit(-0.35, 5.45, PI, lean=-0.25, head=0.25)         # encostado à parede do fundo
    old = floor_sit(-5.55, 2.9, PI / 2, against=True)                    # o velho a dormir encostado à parede
    mom = stand(-0.95, 3.9, PI + 0.5, lean=0.04, head=0.30)
    kid = stand(-0.60, 3.70, PI + 0.9, hip=hip("10"), head=-0.05)
    f, r = r3d.basis(mom["yaw"])
    mom["handL"] = np.asarray(kid["pel"]) + v(0, 0.45, 0) - f * 0.05    # a mão no ombro da criança
    for name, q, o, age, eyes in (("floor", floor_q, extra(3), "adult", "open"), ("oldman", old, OLD_MAN, "adult", "sleep"),
                                  ("mom", mom, MOTHER, "adult", "open"), ("kid", kid, KID, "10", "sleep")):
        def fn(name=name, q=q, o=o, age=age, eyes=eyes):
            J = fig(ctx, cam, name, q, o, age, eyes=eyes)
            if name == "kid":
                tears(ctx, cam, J, t)
        items.append((cam.depth(q["pel"]), fn))
    for _, fn in sorted(items, key=lambda it: -it[0]):
        fn()
    return s, ctx


def tears(ctx, cam, J, t):
    hf, hu = J["hf"], J["hu"]
    rt = r3d.norm(np.cross(hu, hf))
    for k, sg in enumerate((-1, 1)):
        for n in range(3):
            u = ((t * 0.9) + n / 3 + k * 0.17) % 1.0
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


def shot312a(t):
    s, ctx = waiting_scene(CAM312A(t), t, 9.0 + (t - 53.6) * 0.02)
    grade(ctx, 0.0, 0.35, tint=(0.70, 0.85, 0.75, 0.06))
    return s


def shot312b(t):
    s, ctx = waiting_scene(CAM312B(t), t, 9.2)
    grade(ctx, 0.0, 0.35, tint=(0.70, 0.85, 0.75, 0.06))
    return s


# ================================================================ 3.13 · o relógio corre: 11 horas (63.4–66.4)
CAM313 = CamTrack([(63.4, v(0.8, 2.25, 4.6), v(0.8, 2.30, 6.0), 34.0),
                   (66.4, v(0.8, 2.28, 5.0), v(0.8, 2.30, 6.0), 34.0)])


def shot313(t):
    u = clamp((t - 63.4) / 3.0)
    hours = 9.0 + 11.0 * (u * u * (3 - 2 * u))
    s, ctx = waiting_scene(CAM313(t), t, hours)
    dark = 0.35 * u                                  # a luz da janela vai-se (anoitece)
    grade(ctx, 0.0, 0.35 + 0.2 * u, tint=(0.05, 0.06, 0.16, dark))
    return s


# ================================================================ 3.14 · a consulta: 4 minutos (66.4–69.6)
CAM314 = CamTrack([(66.4, v(1.9, 1.50, -1.30), v(-0.10, 1.00, 1.00), 44.0),
                   (69.6, v(1.7, 1.48, -1.00), v(-0.10, 1.00, 1.05), 42.0)])


def shot314(t):
    cam = CAM314(t)
    doc = stand(0.9, 0.8, -PI / 2 - 0.4, lean=0.03, head=0.10)
    watch = ramp(t, 67.3, 67.7) * (1 - ramp(t, 68.9, 69.3))
    f, r = r3d.basis(doc["yaw"])
    wrist = shoulder(doc, "L") + f * 0.30 + v(0, -0.18, 0) + r * 0.05
    doc["handL"] = swing(doc, "L", hang(doc, "L"), wrist, watch, ctrl=0.35)
    doc["head"] = 0.10 + 0.40 * watch
    rq = stand(-0.85, 0.15, PI / 2 - 0.2, hip=hip("adult"), lean=0.02, head=0.15)   # ao lado da avó, longe da secretária
    gx, gz, gyaw = -0.15, 0.85, PI / 2 - 0.25        # a cadeira e a avó com o MESMO sítio e rumo

    def gpf(q):
        f, r = r3d.basis(gyaw)
        q["handL"] = np.asarray(q["pel"]) + f * 0.28 + r * -0.12 + v(0, 0.12, 0)     # mãos no colo
        q["handR"] = np.asarray(q["pel"]) + f * 0.28 + r * 0.12 + v(0, 0.12, 0)
        q["head_yaw"] = 0.15
        return q
    s, ctx = new_surface()
    L.doctor_office(ctx, cam)
    items = [(cam.depth(doc["pel"]), lambda: fig(ctx, cam, "doc", doc, DOCTOR, "adult")),
             (cam.depth(rq["pel"]), lambda: fig(ctx, cam, "ryan", rq, RYAN_W, "adult")),
             (cam.depth(v(gx, 0.6, gz)), lambda: seated_person(ctx, cam, "granny", gx, gz, gyaw, GRANNY, "adult",
                                                               chair_col=(0.50, 0.52, 0.56), lean=0.20, pose_fn=gpf))]
    for _, fn in sorted(items, key=lambda it: -it[0]):
        fn()
    grade(ctx, 0.0, 0.35, tint=(0.10, 0.12, 0.20, 0.10))
    return s


# ================================================================ 3.15 · autocarro: «Somebody should fix that place.» (69.6–77.6)
CAM315 = CamTrack([(69.6, v(-0.05, 1.35, 0.9), v(0.55, 1.00, 2.6), 42.0),
                   (77.6, v(0.05, 1.32, 1.25), v(0.62, 1.02, 2.6), 36.0)])


def shot315(t):
    cam = CAM315(t)
    rq = bus_seat(0.82, 3, head_yaw=0.0, head=0.12)
    gq = bus_seat(0.42, 3, head_yaw=-0.55 * ramp(t, 71.0, 71.6), head=0.20)
    hold = ramp(t, 69.9, 70.8)
    hp = (rq["pel"] + gq["pel"]) / 2 + v(0, 0.12, -0.28)
    rq["handR"] = rq["handR"] + (hp + v(0.03, 0, 0) - rq["handR"]) * hold
    gq["handL"] = gq["handL"] + (hp - v(0.03, 0, 0) - gq["handL"]) * hold
    # olha para a avó (à esquerda dele, -x) e depois para a janela (+x)
    rq["head_yaw"] = 0.45 * ramp(t, 72.0, 72.5) * (1 - ramp(t, 74.6, 75.4)) - 0.95 * ramp(t, 74.8, 75.8)
    s, ctx = new_surface()

    def seats(c, row):
        if row == 3:
            for name, q, o in sorted([("ryan", rq, RYAN_W), ("granny", gq, GRANNY)],
                                     key=lambda p: -cam.depth(p[1]["pel"])):
                fig(c, cam, name, q, o, "adult", eyes="closed" if name == "granny" and t > 74.5 else "open")
    L.bus_interior(ctx, cam, t, seats, night=True)
    grade(ctx, 0.0, 0.45, tint=(0.05, 0.06, 0.16, 0.18))
    return s


# ================================================================ 3.16 · RYAN à janela (77.6–87.0)
CAM316 = CamTrack([(77.6, v(0.30, 1.32, 0.70), v(0.95, 1.18, 1.75), 40.0),
                   (87.0, v(0.40, 1.30, 0.95), v(0.95, 1.18, 1.75), 32.0)])


def shot316(t):
    cam = CAM316(t)
    rq = bus_seat(0.82, 3, head_yaw=-0.85, head=0.05)  # a olhar pela janela
    gq = bus_seat(0.42, 3, head_yaw=0.0, head=0.55)
    s, ctx = new_surface()

    def seats(c, row):
        if row == 3:
            fig(c, cam, "granny", gq, GRANNY, "adult", eyes="closed")
            fig(c, cam, "ryan", rq, RYAN_W, "adult")
    L.bus_interior(ctx, cam, t, seats, night=True)
    grade(ctx, 0.0, 0.45, tint=(0.05, 0.06, 0.16, 0.16))
    if t > 85.9:
        ctx.set_source_rgba(0, 0, 0, ramp(t, 85.9, 86.95))
        ctx.paint()
    return s


SHOTS = [(0.0, 5.8, shot31, "cidade"), (5.8, 7.85, shot32, "despertador"), (7.85, 11.5, shot33, "turno"),
         (11.5, 17.7, shot34, "anfiteatro"), (17.7, 22.7, shot35, "caixas"), (22.7, 27.0, shot36, "café"),
         (27.0, 31.6, shot37, "autocarro"), (31.6, 35.4, shot38, "coração"), (35.4, 46.4, shot39, "portátil"),
         (46.4, 50.2, shot310, "montagem"), (50.2, 53.6, shot311, "avó doente"), (53.6, 57.6, shot312a, "clínica"),
         (57.6, 63.4, shot312b, "sala de espera"), (63.4, 66.4, shot313, "relógio"), (66.4, 69.6, shot314, "consulta"),
         (69.6, 77.6, shot315, "autocarro avó"), (77.6, 87.01, shot316, "janela")]
CUTS = [a for a, *_ in SHOTS]
KEYS = [("3.1", 3.0, "A cidade de madrugada: o mesmo mundo, duas vidas."),
        ("3.2", 6.3, "ETHAN: o despertador toca às 6:00 na residência; senta-se na cama."),
        ("3.3", 10.0, "RYAN: às 6:00 sai do turno da noite no armazém, cansado, para a madrugada."),
        ("3.4", 15.0, "ETHAN no anfiteatro a tirar notas; no ecrã, o esqueleto e «206 BONES»."),
        ("3.5", 20.5, "RYAN carrega caixas entre as estantes do armazém, à noite."),
        ("3.6", 25.0, "ETHAN no café do campus com colegas, a rir."),
        ("3.7", 29.5, "RYAN sozinho no autocarro à noite, a olhar pela janela (a cidade a passar)."),
        ("3.8", 33.8, "ETHAN à secretária à noite, a estudar o coração no livro."),
        ("3.9", 44.5, "RYAN ao portátil: «How do you start a business?»… escritas no ecrã."),
        ("3.10", 48.5, "Montagem cada vez mais rápida dos mesmos planos, folhas de calendário a voar."),
        ("3.11", 52.0, "Inverno: a avó do Ryan doente na cama, ele sentado ao lado (neve lá fora)."),
        ("3.12", 55.5, "A sala de espera da clínica cheia: gente no chão, crianças, a avó e o Ryan."),
        ("3.12b", 61.5, "Um velho a dormir encostado à parede; uma criança a chorar."),
        ("3.13", 65.0, "O relógio da parede a correr: 11 horas; lá fora anoitece."),
        ("3.14", 68.5, "A consulta: o médico olha para o relógio. 4 minutos."),
        ("3.15", 72.5, "Autocarro à noite: a avó segura-lhe a mão. «Somebody should fix that place.»"),
        ("3.16", 82.0, "RYAN à janela, as luzes da cidade a passar; fade.")]
