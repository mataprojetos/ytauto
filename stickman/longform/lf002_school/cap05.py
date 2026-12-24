"""LF002 · cap. 5 · The rise (4:45–5:51). A clínica do Ryan nasce no terreno da colina e cresce até um hospital
(sem nome nem letreiro: só a cruz); o Ethan repete o exame, passa, gradua-se, procura emprego e recebe o convite.

5.1  RYAN empurra a tabuleta FOR SALE, que cai           5.8  ETHAN: a folha do exame repetido: 86, PASS
5.2  a clínica pequena e nova; dois médicos e uma enfermeira 5.9  graduação: os barretes ao ar
5.3  a avó a chegar com o Ryan                           5.10 ETHAN à secretária, abre o portátil
5.4  sala de espera nova: o relógio anda 4 minutos       5.11 ecrã: anúncios, APPLY -> APPLIED
5.5  time-lapse: 2.º piso, ala nova, grua                5.12 ecrã: «New hospital · young doctors» -> Send CV
5.6  a torre a subir com a grua                          5.13 à espera: dias a passar no quarto
5.7  o hospital acabado ao anoitecer (a cruz acesa)      5.14 ecrã: chega o email «Interview invitation»
"""
from lf_core import *   # noqa: F401,F403
import sets_lf as L
import cap03 as C3
import cap04 as C4

DUR = 65.5
VO_AT = 0.6
A = "adult"
HIP = hip(A)

RYAN_W = C3.RYAN_W
GRANNY = C3.GRANNY
ETHAN_U = C3.ETHAN_U
DOC_A = dict(coat=D.COAT, top=(0.70, 0.80, 0.86), pants=(0.32, 0.34, 0.40), shoes=D.SHOE, steth=True,
             hair=(0.30, 0.22, 0.16))
DOC_B = dict(coat=D.COAT, top=(0.86, 0.82, 0.70), pants=(0.40, 0.36, 0.30), shoes=D.SHOE, steth=True,
             hair=(0.12, 0.10, 0.08), bun=True)
NURSE = dict(top=(0.40, 0.72, 0.68), sleeve="short", pants=(0.40, 0.72, 0.68), shoes=D.SNEAK,
             hair=(0.55, 0.36, 0.18), bun=True)
GRAD = dict(gown=D.GOWN, pants=(0.20, 0.20, 0.24), shoes=D.SHOE, gradcap=D.GOWN, collar=True)
ETHAN_GRAD = dict(gown=D.GOWN, pants=D.JEANS, shoes=D.SHOE, gradcap=D.GOWN, collar=True, tie=D.BLUE)

tag = C4.tag
grade = C4.grade
ordered = C4.ordered


def standing(x, z, yaw, head=0.06, lean=0.02):
    q = stand(x, z, yaw, hip=HIP, lean=lean, head=head)
    for sd in ("L", "R"):
        q["hand" + sd] = hang(q, sd)
    return q


# ================================================================ 5.1 · a tabuleta cai (0–3.3)
CAM51 = CamTrack([(0.0, v(-3.0, 1.45, 1.2), v(1.4, 1.1, 7.0), 46.0),
                  (3.3, v(-2.8, 1.45, 1.8), v(1.4, 1.0, 7.0), 44.0)])
SIGN_POS = (1.2, 6.0)


def sign_fall(t):
    u = clamp((t - 1.0) / 1.0)
    return (PI / 2 - 0.06) * u * u


def shot51(t):
    cam = CAM51(t)
    a = sign_fall(t)
    q = standing(1.05, 5.05, 0.15, head=-0.05)
    f, r = r3d.basis(0.15)
    board = v(SIGN_POS[0], 0, SIGN_POS[1]) + v(0, 1.15 * math.cos(a), 1.15 * math.sin(a))
    push = ramp(t, 0.4, 0.9) * (1 - ramp(t, 1.45, 1.9))
    for sd, sg in (("L", -1), ("R", 1)):
        q["hand" + sd] = q["hand" + sd] + (board + r * (0.25 * sg) - v(0, 0, 0.06) - q["hand" + sd]) * push
    q["lean"] = 0.02 + 0.22 * push
    s, ctx = new_surface()
    L.hill_land(ctx, cam, k=1.0, sign_fall=a, extra=[(cam.depth(q["pel"]),
                                                       lambda: (shadow_at(ctx, cam, q["pel"][0], q["pel"][2]),
                                                                fig(ctx, cam, "ryan", q, RYAN_W, A)))])
    grade(ctx, 0.10, 0.30)
    tag(ctx, "RYAN", t, 0.0, 3.3)
    return s


# ================================================================ 5.2 · a clínica nova (3.3–10.8)
CAM52 = CamTrack([(3.3, v(-1.5, 1.7, -8.5), v(0.0, 2.0, 5.0), 46.0),
                  (10.8, v(-0.9, 1.6, -3.2), v(0.0, 1.6, 5.0), 44.0)])
STAFF = [("ryan", -1.9, RYAN_W), ("docA", -0.9, DOC_A), ("nurse", 0.9, NURSE), ("docB", 1.9, DOC_B)]


def shot52(t):
    cam = CAM52(t)
    people = []
    for i, (nm, x, o) in enumerate(STAFF):
        q = standing(x, 3.5, PI + 0.08 * (x / 2), head=0.02 + 0.03 * math.sin(t * 0.8 + i))
        people.append((cam.depth(q["pel"]), lambda q=q, nm=nm, o=o: (shadow_at(ctx, cam, q["pel"][0], q["pel"][2]),
                                                                      fig(ctx, cam, nm, q, o, A))))
    s, ctx = new_surface()
    L.clinic_site(ctx, cam, k=1.0, g=0.0, extra=people)
    grade(ctx, 0.12, 0.28)
    return s


# ================================================================ 5.3 · a avó a chegar (10.8–13.8)
GR_WALK = Walk([(9.2, -3.2, 1.9), (13.5, -0.35, 3.9), (14.4, -0.35, 3.9)], [(9.2, 0.95), (13.5, 0.15), (14.4, 0.15)],
               stride=0.40, t_start=9.2, t_stop=13.5)          # devagar (~0,8 m/s)
RY_WALK = Walk([(9.2, -2.9, 1.3), (13.5, 0.45, 3.6), (14.4, 0.45, 3.6)], [(9.2, 0.95), (13.5, 0.15), (14.4, 0.15)],
               stride=0.40, t_start=9.2, t_stop=13.5)
CAM53 = CamTrack([(10.8, v(-5.6, 1.55, -1.6), v(-0.6, 1.3, 4.8), 46.0),
                  (13.8, v(-4.2, 1.55, -0.8), v(-0.2, 1.4, 4.8), 42.0)])


def shot53(t):
    cam = CAM53(t)
    gq = walk_pose(GR_WALK, t, A, amp=0.05, head=0.10)
    rq = walk_pose(RY_WALK, t, A, amp=0.05, head=0.15)
    f, r = r3d.basis(rq["yaw"])
    rq["handL"] = swing(rq, "L", rq["handL"], np.asarray(gq["pel"]) + v(0, 0.20, 0) + r * 0.12, 1.0)  # ampara-a
    s, ctx = new_surface()
    items = [(cam.depth(gq["pel"]), lambda: (shadow_at(ctx, cam, gq["pel"][0], gq["pel"][2]),
                                             fig(ctx, cam, "granny", gq, GRANNY, A))),
             (cam.depth(rq["pel"]), lambda: (shadow_at(ctx, cam, rq["pel"][0], rq["pel"][2]),
                                             fig(ctx, cam, "ryan", rq, RYAN_W, A)))]
    L.clinic_site(ctx, cam, k=1.0, g=0.0, extra=items)
    grade(ctx, 0.12, 0.28)
    tag(ctx, "RYAN", t, 10.8, 13.8)
    return s


# ================================================================ 5.4 · quatro minutos (13.8–18.9)
CAM54 = CamTrack([(13.8, v(0.9, 1.55, -1.5), v(-0.2, 1.35, 3.0), 50.0),
                  (18.9, v(0.7, 1.50, -1.0), v(-0.2, 1.30, 3.0), 46.0)])


def shot54(t):
    cam = CAM54(t)
    minutes = 4.0 * clamp((t - 14.0) / 1.6)
    nq = standing(1.9, 2.55, PI + 0.7, head=0.05)
    wave = ramp(t, 16.0, 16.3) * (1 - ramp(t, 17.6, 18.0))
    f, r = r3d.basis(nq["yaw"])
    nq["handR"] = swing(nq, "R", hang(nq, "R"), shoulder(nq, "R") + v(0, 0.22, 0) + f * 0.18 + r * 0.12, wave)
    nq["handR"] = nq["handR"] + r * (0.05 * math.sin(t * 12) * wave)

    def gpose(q):
        q["head_yaw"] = -0.5 * ramp(t, 16.1, 16.5)
        return q

    def rpose(q):
        q["head_yaw"] = -0.4 * ramp(t, 16.2, 16.6)
        return q
    s, ctx = new_surface()
    L.new_waiting_room(ctx, cam, minutes)
    items = [(cam.depth(v(-1.0, 0.6, 1.8)), lambda: seated_person(ctx, cam, "granny", -1.0, 1.8, PI, GRANNY, A,
                                                                 chair_col=(0.30, 0.56, 0.62), pose_fn=gpose)),
             (cam.depth(v(-0.4, 0.6, 1.8)), lambda: seated_person(ctx, cam, "ryan", -0.4, 1.8, PI, RYAN_W, A,
                                                                 chair_col=(0.30, 0.56, 0.62), pose_fn=rpose)),
             (cam.depth(v(-1.6, 0.6, 1.8)), lambda: (L.chair_parts if False else chair_parts)(
                 ctx, cam, -1.6, 1.8, PI, (0.30, 0.56, 0.62), part="base")),
             (cam.depth(nq["pel"]), lambda: fig(ctx, cam, "nurse", nq, NURSE, A))]
    ordered(items)
    chair_parts(ctx, cam, -1.6, 1.8, PI, (0.30, 0.56, 0.62), part="back")
    grade(ctx, 0.10, 0.25)
    return s


# ================================================================ 5.5–5.7 · a clínica cresce (18.9–31.3)
def growth(t):
    return clamp((t - 19.2) / 8.6)


CAM55 = CamTrack([(18.9, v(-12.0, 2.2, -9.0), v(1.0, 3.0, 7.0), 50.0),
                  (23.4, v(-11.0, 2.4, -8.0), v(1.0, 4.0, 7.0), 50.0)])
CAM56 = CamTrack([(23.4, v(30.0, 2.0, -22.0), v(1.0, 14.0, 11.0), 40.0),
                  (27.5, v(28.5, 2.0, -20.5), v(1.0, 17.0, 11.0), 40.0)])
CAM57 = CamTrack([(27.5, v(-20.0, 2.0, -24.0), v(1.0, 17.0, 9.0), 52.0),
                  (31.3, v(-21.0, 3.5, -26.0), v(1.0, 18.0, 9.0), 54.0)])


def sky_cycle(t):
    """Time-lapse: o dia passa várias vezes (luz a pulsar), a acabar ao anoitecer."""
    if t < 27.5:
        return 0.75 + 0.25 * math.cos(2 * PI * (t - 18.9) / 2.2)
    return 1.0 - 0.85 * ramp(t, 27.6, 30.6)


def growth_shot(cam, t):
    k = sky_cycle(t)
    s, ctx = new_surface()
    L.clinic_site(ctx, cam, k=k, g=growth(t), night=clamp(1 - k * 1.2))
    grade(ctx, 0.10 * k, 0.32, tint=(0.04, 0.05, 0.14, 0.25 * (1 - k)))
    return s


def shot55(t):
    return growth_shot(CAM55(t), t)


def shot56(t):
    return growth_shot(CAM56(t), t)


def shot57(t):
    return growth_shot(CAM57(t), t)


# ================================================================ 5.8 · o exame outra vez: 86, PASS (31.3–35.0)
EY_Z = C4.EY_Z
ZR = C4.ROWS_Z[1]
CAM58 = CamTrack([(31.3, v(-0.42, 1.52, EY_Z + 0.12), v(0.0, 0.76, ZR - 0.10), 36.0),
                  (32.6, v(-0.38, 1.48, EY_Z + 0.04), v(-0.02, 0.76, ZR - 0.10), 24.0),
                  (35.0, v(-0.36, 1.46, EY_Z + 0.00), v(-0.03, 0.76, ZR - 0.10), 20.0)])


def shot58(t):
    cam = CAM58(t)
    flip = ramp(t, 31.5, 32.2)
    c = v(0.0, 0.758, ZR - 0.08) + v(0, 0.11 * math.sin(PI * flip), 0)
    s, ctx = new_surface()
    L.classroom(ctx, cam)

    def pose(q):
        rest_r, rest_l = v(-0.20, 0.80, ZR + 0.06), v(0.20, 0.80, ZR + 0.06)
        edge = c + v(-0.10 * math.cos(PI * flip), 0.0, 0.05)
        q["handR"] = rest_r + (edge - rest_r) * (ramp(t, 31.3, 31.5) * (1 - ramp(t, 32.2, 32.6)))
        q["handL"] = rest_l
        q["head"] = 0.45 - 0.25 * ramp(t, 33.2, 33.8)              # levanta a cabeça: passou
        return q
    chair_parts(ctx, cam, 0.0, EY_Z, PI, (0.30, 0.32, 0.36), part="base")
    C4.desk_at(ctx, cam, 0.0, ZR)
    L.exam_paper(ctx, cam, c, v(-1, 0, 0), v(0, 0, 1), flip=flip, grade="86", mark="PASS", ink=(0.12, 0.58, 0.28))
    seated_person(ctx, cam, "ethan", 0.0, EY_Z, PI, ETHAN_U, A, chair_col=(0.30, 0.32, 0.36), pose_fn=pose, lean=0.25)
    grade(ctx, 0.10, 0.30)
    tag(ctx, "ETHAN", t, 31.3, 35.0)
    return s


# ================================================================ 5.9 · graduação: os barretes ao ar (35.0–40.9)
THROW = 37.3
GRADS = []
_rng = np.random.default_rng(55)
for _row in range(5):
    for _i in range(9):
        _x = (_i - 4) * 0.85 + (0.42 if _row % 2 else 0.0) + _rng.uniform(-0.08, 0.08)
        _z = 6.0 + _row * 1.1 + _rng.uniform(-0.1, 0.1)
        GRADS.append((_x, _z, _rng.uniform(0, 2 * PI), _rng.uniform(-0.18, 0.18), _rng.uniform(-0.15, 0.15)))
ETHAN_I = 4                         # na fila da frente, ao centro
CAM59 = CamTrack([(35.0, v(0.4, 1.45, 1.2), v(0.0, 1.55, 9.0), 50.0),
                  (37.3, v(0.3, 1.45, 2.0), v(0.0, 1.70, 9.0), 46.0),
                  (40.9, v(0.2, 1.30, 2.3), v(0.0, 2.60, 9.0), 50.0)])


def grad_pose(x, z, t, ph, lag):
    q = standing(x, z, PI, head=0.0)
    up = ramp(t, THROW - 0.35 + lag, THROW + lag) * (1 - ramp(t, THROW + 1.6 + lag, THROW + 2.4 + lag))
    for sd, sg in (("L", 1), ("R", -1)):
        top = shoulder(q, sd) + v(0.12 * sg, 0.52, 0.05)
        q["hand" + sd] = swing(q, sd, hang(q, sd), top + v(0, 0.03 * math.sin(t * 9 + ph), 0), up)
    q["head"] = -0.25 * up
    return q


def cap_flight(x, z, t, ph, lag, dx):
    """Barrete: na cabeça até ao lançamento; depois balístico (sobe ~2 m, roda, cai)."""
    t0 = THROW + lag
    if t < t0:
        return None
    u = t - t0
    p = v(x + dx * u, 1.95 + 6.4 * u - 4.9 * u * u, z - 0.15 * u)
    return p, ph + u * 7.0


def shot59(t):
    cam = CAM59(t)
    s, ctx = new_surface()
    L.grad_stage(ctx, cam)
    items = []
    for i, (x, z, ph, lag, dx) in enumerate(GRADS):
        q = grad_pose(x, z, t, ph, lag)
        ethan = i == ETHAN_I
        o = dict(ETHAN_GRAD if ethan else GRAD)
        if t >= THROW + lag:
            o.pop("gradcap", None)
        items.append((cam.depth(q["pel"]), lambda q=q, o=o, i=i, ethan=ethan:
                      fig(ctx, cam, "ethan" if ethan else f"g{i}", q, o, A)))
    ordered(items)
    caps = []
    for i, (x, z, ph, lag, dx) in enumerate(GRADS):
        cf = cap_flight(x, z, t, ph, lag, dx)
        if cf and cf[0][1] > 0.1:
            caps.append((cam.depth(cf[0]), cf))
    for _, (p, ang) in sorted(caps, key=lambda it: -it[0]):
        L.flying_cap(ctx, cam, p, ang)
    grade(ctx, 0.12, 0.25)
    tag(ctx, "ETHAN", t, 35.0, 40.9)
    return s


# ================================================================ quarto do Ethan: o portátil
LAP = (1.72, 0.76, 0.60)


def ethan_at_laptop(t, typing=True):
    q = sit(1.12, 0.55, PI / 2, seat=0.46, lean=0.22, head=0.30)
    k = 0.008 * math.sin(t * 17) if typing else 0.0
    q["handL"] = v(1.56, 0.79, 0.50 + k)
    q["handR"] = v(1.56, 0.79, 0.70 - k)
    return q


def dorm_with_laptop(cam, t, content=None, lid=1.85, night=False, dawn=0.85, q=None, pov=False):
    q = q or ethan_at_laptop(t)
    s, ctx = new_surface(cam.W, cam.H)

    def under(c):
        if pov:
            return
        chair_parts(c, cam, 1.08, 0.55, PI / 2, (0.30, 0.32, 0.38), part="base")
        chair_parts(c, cam, 1.08, 0.55, PI / 2, (0.30, 0.32, 0.38), part="back")
        fig(c, cam, "ethan", q, ETHAN_U, A, only="legs")

    def extra(c):
        if content is not None:
            content.cam = cam
        S.laptop(c, cam, *LAP, PI / 2, scr=(0.94, 0.96, 1.0), body=(0.40, 0.42, 0.46), ang=lid, content=content)
        if not pov:                                   # no ponto de vista dele a câmara está na cabeça
            fig(c, cam, "ethan", q, ETHAN_U, A, only="upper")
    L.dorm(ctx, cam, dawn=dawn, night=night, under=under, extra=extra)
    return s, ctx


# ================================================================ 5.10 · abre o portátil (40.9–44.8)
CAM510 = CamTrack([(40.9, v(0.30, 1.55, -0.40), v(1.60, 0.95, 0.65), 46.0),
                   (44.8, v(0.45, 1.50, -0.15), v(1.65, 0.95, 0.62), 40.0)])


def shot510(t):
    cam = CAM510(t)
    lid = 0.02 + 1.83 * ramp(t, 41.6, 42.6)
    q = ethan_at_laptop(t, typing=t > 43.0)
    if t < 43.1:                                      # mão na tampa a abri-la, depois volta ao teclado
        tip = v(LAP[0] + 0.12 - 0.20 * math.sin(lid) * 0.6, LAP[1] + 0.03 + 0.22 * math.sin(lid), LAP[2] + 0.05)
        q["handR"] = swing(q, "R", q["handR"], tip, ramp(t, 41.2, 41.6) * (1 - ramp(t, 42.6, 43.1)))
    s, ctx = dorm_with_laptop(cam, t, content=L.ui_panel(jobs_ui(t)) if lid > 1.2 else None, lid=lid, q=q)
    grade(ctx, 0.12, 0.30)
    tag(ctx, "ETHAN", t, 40.9, 44.8)
    return s


# ================================================================ ecrãs (2D dentro do ecrã do portátil)
JOBS = [("Resident Doctor", "General Hospital · North District", 45.3),
        ("Junior Doctor", "St. Anne's Hospital · Riverside", 46.0),
        ("Foundation Doctor", "City Medical Center", 46.6),
        ("Resident Doctor", "Coastal Hospital · Harbour", 47.2),
        ("Junior Doctor", "Valley Clinic Group", 47.7),
        ("Resident Doctor", "University Hospital", 48.2),
        ("Junior Doctor", "Eastside Hospital", 48.6)]


def jobs_ui(t):
    def draw(c, uw, uh):
        c.set_source_rgb(0.97, 0.97, 0.98)
        c.paint()
        scroll = 150.0 * clamp((t - 45.8) / 3.0)
        for i, (title, place, t_ap) in enumerate(JOBS):
            y = 150 + i * 150 - scroll
            L.ui_rrect(c, 40, y, uw - 80, 128, 14, (1, 1, 1))
            L.ui_text(c, title, 80, y + 55, 44, (0.12, 0.14, 0.20), cairo.FONT_WEIGHT_BOLD)
            L.ui_text(c, place, 80, y + 102, 32, (0.45, 0.48, 0.55))
            done = t > t_ap
            L.ui_rrect(c, uw - 360, y + 32, 280, 64, 32, (0.20, 0.62, 0.36) if done else (0.20, 0.42, 0.80))
            L.ui_text(c, "APPLIED  \u2713" if done else "APPLY", uw - 320 if done else uw - 275, y + 76, 34, (1, 1, 1),
                      cairo.FONT_WEIGHT_BOLD)
        c.rectangle(0, 0, uw, 110)                        # a barra de cima por cima da lista que sobe
        c.set_source_rgb(0.18, 0.36, 0.62)
        c.fill()
        L.ui_text(c, "JOBS  ·  Medicine  ·  Residency", 50, 72, 46, (1, 1, 1), cairo.FONT_WEIGHT_BOLD)
    return draw


def offer_ui(t):
    def draw(c, uw, uh):
        c.set_source_rgb(0.97, 0.97, 0.98)
        c.paint()
        c.rectangle(0, 0, uw, 110)
        c.set_source_rgb(0.18, 0.36, 0.62)
        c.fill()
        L.ui_text(c, "JOBS  ·  Medicine  ·  Residency", 50, 72, 46, (1, 1, 1), cairo.FONT_WEIGHT_BOLD)
        hl = ramp(t, 49.3, 49.9)
        L.ui_rrect(c, 40, 160, uw - 80, 640, 22, S.mix((1, 1, 1), (1.0, 0.97, 0.86), hl))
        c.set_line_width(6)
        c.set_source_rgba(0.95, 0.70, 0.20, hl)
        c.rectangle(43, 163, uw - 86, 634)
        c.stroke()
        L.ui_text(c, "NEW HOSPITAL  \u2022  opening soon", 90, 260, 40, (0.86, 0.14, 0.14), cairo.FONT_WEIGHT_BOLD)
        L.ui_text(c, "Looking for young doctors", 90, 360, 70, (0.10, 0.12, 0.18), cairo.FONT_WEIGHT_BOLD)
        L.ui_text(c, "All specialties  \u00b7  Residency places  \u00b7  Start this year", 90, 440, 36,
                  (0.40, 0.44, 0.52))
        for j in range(3):
            c.rectangle(90, 500 + j * 46, 1000 - 220 * (j == 2), 16)
            c.set_source_rgb(0.86, 0.87, 0.90)
            c.fill()
        sent = t > 55.4
        L.ui_rrect(c, 90, 660, 420, 96, 48, (0.20, 0.62, 0.36) if sent else (0.86, 0.20, 0.20))
        L.ui_text(c, "CV SENT  \u2713" if sent else "SEND CV", 175 if sent else 190, 723, 46, (1, 1, 1),
                  cairo.FONT_WEIGHT_BOLD)
        # cursor a ir ao botão e a clicar
        mk = ramp(t, 53.6, 55.2)
        cx, cy = 1250 + (300 - 1250) * mk, 900 + (708 - 900) * mk
        press = 1.0 - 0.25 * (ramp(t, 55.2, 55.3) * (1 - ramp(t, 55.35, 55.5)))
        c.save()
        c.translate(cx, cy)
        c.scale(press, press)
        c.move_to(0, 0)
        for px, py in ((0, 62), (16, 48), (28, 74), (38, 70), (26, 44), (46, 44)):
            c.line_to(px, py)
        c.close_path()
        c.set_source_rgb(1, 1, 1)
        c.fill_preserve()
        c.set_source_rgb(0, 0, 0)
        c.set_line_width(3)
        c.stroke()
        c.restore()
    return draw


MAILS = [("Coastal Hospital", "Re: your application \u2014 Unfortunately, at this time..."),
         ("University Hospital", "Re: your application \u2014 Thank you, but..."),
         ("General Hospital", "Application received")]


def mail_ui(t):
    def draw(c, uw, uh):
        c.set_source_rgb(0.98, 0.98, 0.99)
        c.paint()
        c.rectangle(0, 0, uw, 110)
        c.set_source_rgb(0.24, 0.26, 0.32)
        c.fill()
        L.ui_text(c, "Inbox", 50, 72, 50, (1, 1, 1), cairo.FONT_WEIGHT_BOLD)
        arrive = ramp(t, 58.6, 59.1)
        opened = ramp(t, 60.6, 61.1)
        off = 150 * arrive
        for i, (who, subj) in enumerate(MAILS):
            y = 130 + i * 150 + off
            L.ui_text(c, who, 70, y + 60, 38, (0.45, 0.48, 0.55), cairo.FONT_WEIGHT_BOLD)
            L.ui_text(c, subj, 70, y + 108, 32, (0.55, 0.58, 0.64))
            c.rectangle(40, y + 138, uw - 80, 2)
            c.set_source_rgb(0.88, 0.88, 0.90)
            c.fill()
        if arrive > 0:
            y = 130 - 150 * (1 - arrive)
            L.ui_rrect(c, 30, y + 6, uw - 60, 136, 14, (0.90, 0.94, 1.0))
            c.arc(62, y + 72, 12, 0, 2 * PI)
            c.set_source_rgb(0.20, 0.45, 0.90)
            c.fill()
            L.ui_text(c, "Recruitment Office", 92, y + 60, 40, (0.10, 0.12, 0.18), cairo.FONT_WEIGHT_BOLD)
            L.ui_text(c, "Interview invitation \u2014 Thursday, 10:00 AM", 92, y + 110, 38, (0.10, 0.12, 0.18),
                      cairo.FONT_WEIGHT_BOLD)
        if opened > 0:                                  # o email abre por cima da lista
            c.save()
            c.translate(0, (1 - opened) * uh)
            L.ui_rrect(c, 0, 110, uw, uh - 110, 0, (1, 1, 1))
            L.ui_text(c, "Interview invitation", 80, 250, 84, (0.10, 0.12, 0.18), cairo.FONT_WEIGHT_BOLD)
            L.ui_text(c, "From: Recruitment Office", 80, 320, 34, (0.45, 0.48, 0.55))
            L.ui_text(c, "Dear Ethan,", 80, 440, 42, (0.15, 0.18, 0.25))
            L.ui_text(c, "we would like to invite you for an interview.", 80, 500, 42, (0.15, 0.18, 0.25))
            L.ui_rrect(c, 80, 570, 900, 130, 18, (0.92, 0.96, 1.0))
            L.ui_text(c, "Thursday, 10:00 AM", 120, 655, 64, (0.18, 0.36, 0.70), cairo.FONT_WEIGHT_BOLD)
            c.restore()
    return draw


def screen_cam(t, k_in=0.0):
    """Câmara de frente para o ecrã (dos olhos dele), a aproximar-se com k_in."""
    eye = v(1.16 + 0.12 * k_in, 1.14 - 0.03 * k_in, LAP[2])
    return S.look(eye, v(LAP[0] + 0.14, 0.90, LAP[2]), 34.0 - 7.0 * k_in, W=W, Hs=H)


def screen_shot(t, ui, t0, t1):
    cam = screen_cam(t, ramp(t, t0, t1))
    s, ctx = dorm_with_laptop(cam, t, content=L.ui_panel(ui), q=ethan_at_laptop(t), pov=True)
    grade(ctx, 0.05, 0.35)
    return s


def shot511(t):
    return screen_shot(t, jobs_ui(t), 44.8, 49.0)


def shot512(t):
    return screen_shot(t, offer_ui(t), 49.0, 56.0)


# ================================================================ 5.13 · à espera: os dias a passar (56.0–57.8)
CAM513 = CamTrack([(56.0, v(-1.6, 1.75, -2.2), v(1.2, 0.9, 1.2), 50.0),
                   (57.8, v(-1.5, 1.72, -2.0), v(1.2, 0.9, 1.2), 48.0)])


def shot513(t):
    cam = CAM513(t)
    ph = (t - 56.0) / 1.8 * 3.0                     # três dias em 1,8 s
    day = 0.5 + 0.5 * math.cos(2 * PI * ph)
    q = ethan_at_laptop(t, typing=False)
    q["head"] = 0.45
    q["handR"] = v(1.45, 0.80, 0.80)
    s, ctx = dorm_with_laptop(cam, t, content=L.ui_panel(mail_ui(56.0)), dawn=day, q=q)
    grade(ctx, 0.0, 0.35, tint=(0.03, 0.04, 0.14, 0.45 * (1 - day)))
    return s


# ================================================================ 5.14 · o email (57.8–65.5)
def shot514(t):
    cam = screen_cam(t, ramp(t, 57.8, 62.0))
    s, ctx = dorm_with_laptop(cam, t, content=L.ui_panel(mail_ui(t)), q=ethan_at_laptop(t, typing=False), pov=True)
    grade(ctx, 0.05, 0.35)
    if t > 64.4:
        ctx.set_source_rgba(0, 0, 0, ramp(t, 64.4, 65.45))
        ctx.paint()
    return s


SHOTS = [(0.0, 3.3, shot51, "tabuleta cai"), (3.3, 10.8, shot52, "clínica nova"), (10.8, 13.8, shot53, "avó chega"),
         (13.8, 18.9, shot54, "4 minutos"), (18.9, 23.4, shot55, "cresce"), (23.4, 27.5, shot56, "torre"),
         (27.5, 31.3, shot57, "hospital"), (31.3, 35.0, shot58, "86 PASS"), (35.0, 40.9, shot59, "graduação"),
         (40.9, 44.8, shot510, "portátil"), (44.8, 49.0, shot511, "anúncios"), (49.0, 56.0, shot512, "send CV"),
         (56.0, 57.8, shot513, "à espera"), (57.8, 65.51, shot514, "o email")]
CUTS = [a for a, *_ in SHOTS]
KEYS = [("5.1", 1.6, "RYAN empurra a tabuleta FOR SALE, que cai para trás."),
        ("5.2", 7.5, "No lugar dela, uma clínica pequena e nova (1 piso, só a cruz); dois médicos, uma enfermeira e o Ryan."),
        ("5.3", 12.5, "A avó chega, amparada pelo Ryan: a primeira doente."),
        ("5.4", 16.5, "Sala de espera nova: o relógio anda só 4 minutos e a enfermeira já a chama."),
        ("5.5", 22.0, "Time-lapse (os dias a passar): 2.º piso, ala nova, a grua."),
        ("5.6", 26.0, "De baixo: a torre a subir com a grua."),
        ("5.7", 30.0, "O hospital acabado ao anoitecer, janelas acesas, a cruz vermelha (sem nome)."),
        ("5.8", 33.5, "ETHAN repete o exame: 86, PASS, a verde."),
        ("5.9", 38.0, "Graduação: trezentos barretes ao ar; o Ethan na fila da frente (gravata azul)."),
        ("5.10", 43.5, "Em casa: abre o portátil."),
        ("5.11", 48.0, "Anúncios de hospitais, um atrás do outro: APPLY -> APPLIED."),
        ("5.12", 55.6, "«NEW HOSPITAL · Looking for young doctors» -> SEND CV -> CV SENT."),
        ("5.13", 57.0, "À espera: os dias passam pela janela."),
        ("5.14", 62.5, "Chega o email: «Interview invitation — Thursday, 10:00 AM». Fade.")]
