"""LF002 · cap. 6 · The interview (5:51–6:33). O hospital com nome pela primeira vez (MERIDIAN); o Ethan, de fato
azul, chega cedo; Recursos Humanos no último piso; a cadeira ao fundo vira-se: é o Ryan. Memórias rápidas
(a rua, o buraco na cerca, o telhado, as duas cartas), o contrato, o aperto de mão.

6.1  exterior MERIDIAN: o Ethan entra pela porta automática  6.6  a cara do Ethan: ninguém respira
6.2  átrio: 9:45 no relógio, ele à espera, sozinho           6.7  memórias: a rua, a cerca, o telhado, as cartas
6.3  corredor: a porta HUMAN RESOURCES abre-se                6.8  o Ryan desliza o contrato; o Ethan assina
6.4  a sala: mesa comprida, cidade, cadeira de costas         6.9  o aperto de mão
6.5  «The director will see you now.» A cadeira roda.         6.10 os dois e a cidade; fade
"""
from lf_core import *   # noqa: F401,F403
import sets_lf as L
import cap04 as C4

DUR = 41.8
VO_AT = 0.6
A = "adult"
HIP = hip(A)
NAME = "MERIDIAN"

ETHAN_SUIT = dict(top=(0.20, 0.38, 0.72), sleeve="long", pants=(0.20, 0.38, 0.72), shoes=D.SHOE, tie=(0.10, 0.20, 0.45),
                  collar=True)
RYAN_SUIT = dict(top=(0.52, 0.10, 0.12), sleeve="long", pants=(0.22, 0.20, 0.22), shoes=D.SHOE, tie=(0.86, 0.14, 0.16),
                 collar=True)
ASSIST = dict(top=(0.62, 0.58, 0.70), sleeve="long", pants=(0.30, 0.30, 0.34), shoes=D.SHOE, hair=(0.20, 0.14, 0.10),
              bun=True)

tag = C4.tag
grade = C4.grade
ordered = C4.ordered


def standing(x, z, yaw, head=0.06, lean=0.02):
    q = stand(x, z, yaw, hip=HIP, lean=lean, head=head)
    for sd in ("L", "R"):
        q["hand" + sd] = hang(q, sd)
    return q


def memory_grade(surf):
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(0.5, 0.5, 0.5)
    ctx.set_operator(cairo.OPERATOR_HSL_SATURATION)
    ctx.paint_with_alpha(0.55)
    ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
    ctx.set_source_rgba(1.0, 0.80, 0.50, 0.45)
    ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    S.vignette(ctx, W, H, 0.55)
    return surf


# ================================================================ 6.1 · MERIDIAN: o Ethan entra (0–5.6)
IN_WALK = Walk([(-0.4, -0.4, -1.2), (4.6, 0.0, 4.6), (5.8, 0.0, 6.2)], [(-0.4, 0.05), (4.6, 0.0), (5.8, 0.0)],
               stride=0.62, t_start=-0.4)
CAM61 = CamTrack([(0.0, v(-9.0, 1.6, -14.0), v(1.0, 30.0, 9.0), 56.0),        # o nome no topo da torre
                  (2.6, v(-5.0, 1.5, -4.0), v(0.3, 3.5, 6.0), 50.0),
                  (5.6, v(-2.8, 1.45, -1.2), v(0.0, 1.8, 5.0), 46.0)])


def shot61(t):
    cam = CAM61(t)
    q = walk_pose(IN_WALK, t, A, amp=0.10, head=0.0)
    s, ctx = new_surface()
    person = [(cam.depth(q["pel"]), lambda: (shadow_at(ctx, cam, q["pel"][0], q["pel"][2]),
                                             fig(ctx, cam, "ethan", q, ETHAN_SUIT, A)))]
    L.clinic_site(ctx, cam, k=1.0, g=1.0, extra=person, name=NAME, door_open=ramp(t, 3.6, 4.4), morning=True)
    grade(ctx, 0.12, 0.28)
    tag(ctx, "ETHAN", t, 0.0, 5.6)
    return s


# ================================================================ 6.2 · átrio: 9:45, sozinho (5.6–7.7)
CAM62 = CamTrack([(5.6, v(1.6, 1.5, -1.4), v(-0.6, 1.3, 3.0), 50.0),
                  (7.7, v(1.4, 1.48, -1.1), v(-0.6, 1.3, 3.0), 47.0)])


def shot62(t):
    cam = CAM62(t)

    def pose(q):
        f, r = r3d.basis(PI)
        look = ramp(t, 6.1, 6.4) * (1 - ramp(t, 7.0, 7.3))           # olha para o relógio do pulso
        wrist = np.asarray(q["pel"]) + f * 0.32 + v(0, 0.30, 0) + r * 0.05
        q["handL"] = q["handL"] + (wrist - q["handL"]) * look
        q["handR"] = q["handR"] + (wrist + r * 0.08 - v(0, 0.02, 0) - q["handR"]) * look
        q["head"] = 0.12 + 0.35 * look
        return q
    s, ctx = new_surface()
    L.new_waiting_room(ctx, cam, minutes=45.0, hour=9.0)
    def empty(x):                                    # cadeira vazia inteira (assento + encosto) de uma vez
        chair_parts(ctx, cam, x, 1.8, PI, (0.30, 0.56, 0.62), part="base")
        chair_parts(ctx, cam, x, 1.8, PI, (0.30, 0.56, 0.62), part="back")
    ordered([(cam.depth(v(-1.6, 0.6, 1.8)), lambda: empty(-1.6)),
             (cam.depth(v(-1.0, 0.6, 1.8)), lambda: seated_person(ctx, cam, "ethan", -1.0, 1.8, PI, ETHAN_SUIT, A,
                                                                 chair_col=(0.30, 0.56, 0.62), pose_fn=pose)),
             (cam.depth(v(-0.4, 0.6, 1.8)), lambda: empty(-0.4))])
    grade(ctx, 0.10, 0.25)
    tag(ctx, "ETHAN", t, 5.6, 7.7)
    return s


# ================================================================ 6.3 · corredor: HUMAN RESOURCES (7.7–12.4)
COR_WALK = Walk([(7.4, 0.0, 0.6), (10.6, 0.55, 4.75), (11.4, 0.55, 4.75)], [(7.4, 0.0), (10.6, 0.75), (11.4, 0.75)],
                stride=0.60, t_start=7.4, t_stop=10.6)
CAM63 = CamTrack([(7.7, v(-0.6, 1.6, -1.8), v(0.6, 1.5, 6.0), 46.0),
                  (12.4, v(-0.5, 1.6, -0.6), v(0.8, 1.6, 6.0), 42.0)])


def shot63(t):
    cam = CAM63(t)
    q = walk_pose(COR_WALK, t, A, amp=0.08, head=0.05)
    reach = ramp(t, 10.7, 11.1)
    f, r = r3d.basis(q["yaw"])
    a = 0.9 * ramp(t, 11.1, 12.0)
    knob = v(1.2 + 0.88 * math.sin(a), 1.0, 6.0 - 0.88 * math.cos(a))           # a mão acompanha a porta
    q["handR"] = swing(q, "R", q["handR"], knob, reach * (1 - ramp(t, 11.6, 12.1)))
    s, ctx = new_surface()
    L.corridor_hr(ctx, cam, door_ang=a)
    shadow_at(ctx, cam, q["pel"][0], q["pel"][2])
    fig(ctx, cam, "ethan", q, ETHAN_SUIT, A)
    grade(ctx, 0.08, 0.30)
    tag(ctx, "ETHAN", t, 7.7, 12.4)
    return s


# ================================================================ a sala de reuniões
RY_CH = (0.15, 5.55)              # cadeira do diretor, ao fundo (começa virada para a janela)
ET_CH = (-0.95, 4.60)            # cadeira do Ethan, na esquina, virada para o Ryan
ET_YAW = math.atan2(RY_CH[0] - ET_CH[0], RY_CH[1] - ET_CH[1])   # de frente para o Ryan
SIDE_CHAIRS = [(-1.05, 0.8), (-1.05, 2.0)] + [(1.05, z) for z in (0.8, 2.0, 3.2, 4.45)]


def chair_turn(t):
    """Rumo da cadeira do diretor: virada para a janela (0) até 20.9, roda para a sala (PI - 0.35) até 22.1."""
    return RY_END * ramp(t, 20.9, 22.1)              # roda até ficar de frente para o Ethan


RY_END = ET_YAW - PI


def ryan_seated(t, yaw):
    q = sit(RY_CH[0], RY_CH[1], yaw, seat=0.52, lean=0.10, head=0.08)
    f, r = r3d.basis(yaw)
    for sd, sg in (("L", -1), ("R", 1)):
        q["hand" + sd] = np.asarray(q["pel"]) + f * 0.28 + r * (0.14 * sg) + v(0, 0.16, 0)
    return q


def exec_chair(ctx, cam, x, z, yaw, part, col=(0.12, 0.12, 0.14), back_h=0.95):
    S.office_chair(ctx, cam, x, z, yaw, col=col, back_h=back_h,
                   parts=("base", "seat") if part == "base" else ("back",))


def seated_at_table(ctx, cam, name, x, z, yaw, q, outfit, eyes="open", col=(0.12, 0.12, 0.14), back_h=0.95):
    """Sentado numa cadeira de escritório junto à mesa: devolve (antes da mesa, depois da mesa) para meter o tampo
    entre as pernas/tronco e os braços."""
    f, _ = r3d.basis(yaw)
    back_c = v(x, 0.52 + 0.06 + back_h / 2, z) - f * 0.24
    back_front = float(np.dot(cam.pos - back_c, f)) < 0      # a câmara está atrás da cadeira: o encosto tapa

    arms_low = max(float(q["handL"][1]), float(q["handR"][1])) < 0.74     # mãos no colo: o tampo tapa-as

    # ordem: tudo o que fica atrás do tampo (cadeira, pernas, tronco e, com a câmara atrás da cadeira, os braços e o
    # encosto) desenha-se ANTES da mesa; a mesa tapa depois a parte de baixo do encosto. Só os braços pousados na mesa
    # (com a câmara à frente da pessoa) vão por cima do tampo.
    def before():
        exec_chair(ctx, cam, x, z, yaw, "base", col, back_h)
        if not back_front:
            exec_chair(ctx, cam, x, z, yaw, "back", col, back_h)
        fig(ctx, cam, name, q, outfit, A, eyes=eyes, only="legs")
        fig(ctx, cam, name, q, outfit, A, eyes=eyes, only="body")
        if arms_low or back_front:
            fig(ctx, cam, name, q, outfit, A, eyes=eyes, only="arms")
        if back_front:
            exec_chair(ctx, cam, x, z, yaw, "back", col, back_h)

    def after():
        if not (arms_low or back_front):
            fig(ctx, cam, name, q, outfit, A, eyes=eyes, only="arms")
    return before, after


def room_scene(cam, t, ethan=None, ryan_yaw=0.0, ryan_pose_fn=None, assistant=None, contract=None, ethan_eyes="open",
               ethan_fn=None):
    """A sala de reuniões com a mesa entre as pernas/tronco e os braços de quem está sentado."""
    s, ctx = new_surface()
    rq = ryan_seated(t, ryan_yaw)
    if ryan_pose_fn:
        rq = ryan_pose_fn(rq) or rq
    r_before, r_after = seated_at_table(ctx, cam, "ryan", RY_CH[0], RY_CH[1], ryan_yaw, rq, RYAN_SUIT, back_h=1.05)
    pre, post = [r_before], [r_after]
    stand_people = []
    if ethan == "seated":
        eq = sit(ET_CH[0], ET_CH[1], ET_YAW, seat=0.52, lean=0.12, head=0.10)
        if ethan_fn:
            eq = ethan_fn(eq) or eq
        e_before, e_after = seated_at_table(ctx, cam, "ethan", ET_CH[0], ET_CH[1], ET_YAW, eq, ETHAN_SUIT,
                                            eyes=ethan_eyes, back_h=0.80)
        pre.append(e_before)
        post.append(e_after)
    elif ethan is not None:
        stand_people.append(("ethan", ethan, ETHAN_SUIT))
    if assistant is not None:
        stand_people.append(("assist", assistant, ASSIST))
    tz = (L.MEET_Z0 + L.MEET_Z1) / 2
    items = []
    for (cx, cz) in SIDE_CHAIRS:                                  # cadeiras vazias: à frente ou atrás da mesa
        if ethan == "seated" and (cx, cz) == ET_CH:
            continue
        near = (cx > 0) == (cam.pos[0] > 0.7) or (abs(cam.pos[0]) < 0.7 and False)
        items.append(("post" if near else "pre", cx, cz))

    def draw_side(which):                            # da mais longe para a mais perto (senão as de trás tapavam)
        for kind, cx, cz in sorted(items, key=lambda it: -cam.depth(v(it[1], 0.6, it[2]))):
            if kind == which:
                yaw = -PI / 2 if cx > 0 else PI / 2
                S.office_chair(ctx, cam, cx, cz, yaw, col=(0.34, 0.35, 0.40), back_h=0.62)

    def table_block():
        draw_side("pre")
        for fn in pre:
            fn()
        S.desk(ctx, cam, -0.7, 0.7, L.MEET_Z0, L.MEET_Z1, col=(0.34, 0.24, 0.18), legs=(0.06,))
        if contract is not None:
            contract(ctx)
        for fn in post:
            fn()
        draw_side("post")
    extra = [(cam.depth(v(0, 0.76, tz)), table_block)]
    for nm, q, o in stand_people:
        px = float(q["pel"][0])
        # de pé ao lado da mesa, do lado da câmara: fica sempre à frente da mesa (e da cadeira do diretor)
        dep = -1e9 if (abs(px) > 0.75 and px * cam.pos[0] > 0 and cam.depth(q["pel"]) <
                       cam.depth(v(RY_CH[0], 0.8, RY_CH[1]))) else cam.depth(q["pel"])
        extra.append((dep, lambda nm=nm, q=q, o=o: (shadow_at(ctx, cam, q["pel"][0], q["pel"][2]),
                                                                    fig(ctx, cam, nm, q, o, A,
                                                                        eyes=ethan_eyes if nm == "ethan" else "open"))))
    L.meeting_room(ctx, cam, extra=[])
    ordered(extra)
    return s, ctx


# ================================================================ 6.4 · a sala; a cadeira de costas (12.4–16.8)
CAM64 = CamTrack([(12.4, v(0.9, 1.65, -1.6), v(0.0, 1.15, 5.6), 46.0),
                  (16.8, v(0.8, 1.62, -1.0), v(0.0, 1.15, 5.6), 42.0)])


def shot64(t):
    cam = CAM64(t)
    eq = standing(-0.55, -0.9, 0.1, head=0.02)
    s, ctx = room_scene(cam, t, ethan=eq, ryan_yaw=0.0)
    grade(ctx, 0.08, 0.28)
    return s


# ================================================================ 6.5 · «The director will see you now.» A cadeira roda (16.8–24.4)
ET_WALK = Walk([(16.7, -0.55, -0.9), (20.6, -1.25, 3.55), (21.4, -1.25, 3.55)], [(16.7, 0.10), (20.6, 0.30), (21.4, 0.30)],
               stride=0.58, t_start=16.7, t_stop=20.6)
CAM65 = CamTrack([(16.8, v(-2.3, 1.62, 0.6), v(-0.2, 1.15, 5.4), 46.0),
                  (20.6, v(-2.4, 1.66, 2.3), v(0.3, 1.10, 5.6), 40.0),
                  (24.4, v(-2.35, 1.64, 2.7), v(0.3, 1.10, 5.6), 32.0)])


def shot65(t):
    cam = CAM65(t)
    eq = walk_pose(ET_WALK, t, A, amp=0.06, head=0.0)
    aq = standing(-1.9, -0.6, 0.6, head=0.05)
    f, r = r3d.basis(aq["yaw"])
    gest = ramp(t, 17.0, 17.4) * (1 - ramp(t, 18.6, 19.0))         # indica a mesa com a mão
    aq["handR"] = swing(aq, "R", hang(aq, "R"), shoulder(aq, "R") + f * 0.40 + r * 0.25 + v(0, -0.10, 0), gest)
    s, ctx = room_scene(cam, t, ethan=eq, ryan_yaw=chair_turn(t), assistant=aq if t < 20.6 else None)
    grade(ctx, 0.08, 0.30)
    return s


# ================================================================ 6.6 · a cara do Ethan (24.4–26.8)
CAM66 = CamTrack([(24.4, v(-0.35, 1.62, 4.75), v(-1.25, 1.55, 3.55), 34.0),
                  (26.8, v(-0.40, 1.62, 4.65), v(-1.25, 1.56, 3.55), 28.0)])


def shot66(t):
    cam = CAM66(t)
    eq = walk_pose(ET_WALK, 21.2, A)
    eq["head"] = -0.04
    s, ctx = room_scene(cam, t, ethan=eq, ryan_yaw=RY_END, ethan_eyes="wide")   # incrédulo
    grade(ctx, 0.05, 0.35)
    return s


# ================================================================ 6.7 · memórias (26.8–30.4)
MEMS = [(26.8, 27.6, 1, "shot11", 4.4), (27.6, 28.3, 1, "shot12", 7.6), (28.3, 29.0, 1, "shot16", 22.0),
        (29.0, 29.7, 2, "shot27", 26.2), (29.7, 30.41, 2, "shot28", 28.6)]


def shot67(t):
    import importlib
    for a, b, cap, fn, t1 in MEMS:
        if t < b:
            m = importlib.import_module(f"cap{cap:02d}")
            surf = getattr(m, fn)(t1 + (t - a))
            break
    surf = memory_grade(surf)
    ctx = cairo.Context(surf)
    ctx.set_source_rgba(1, 1, 1, 0.5 * (1 - ramp(t, a, a + 0.12)))     # pequeno clarão a cada memória
    ctx.paint()
    return surf


# ================================================================ 6.8 · o contrato (30.4–34.7)
def contract_pos(t):
    a, b = v(0.05, 0.765, 4.92), v(-0.42, 0.765, 4.72)
    return a + (b - a) * ramp(t, 30.9, 31.9)


def contract_draw(t):
    def draw(ctx):
        cam = draw.cam
        c = contract_pos(t)
        ex, ey = r3d.norm(v(1, 0, -1)), r3d.norm(v(-1, 0, -1))
        w, h = 0.21, 0.297
        pts = [c - ex * (w / 2) - ey * (h / 2), c + ex * (w / 2) - ey * (h / 2), c + ex * (w / 2) + ey * (h / 2),
               c - ex * (w / 2) + ey * (h / 2)]
        S.poly(ctx, cam, pts, (0.98, 0.98, 0.96), LINE, 1.2)
        S.text3(ctx, cam, "CONTRACT", c - ey * (h * 0.38) + v(0, 0.001, 0), ex, ey, 0.018, (0.15, 0.15, 0.18))
        for j in range(7):
            a = c - ex * (w * 0.38) + ey * (-0.24 * h + 0.06 * h * j) + v(0, 0.001, 0)
            S.seg(ctx, cam, a, a + ex * (w * (0.76 - 0.2 * (j % 3 == 2))), (0.62, 0.62, 0.66), 1.0)
        sig_k = ramp(t, 32.9, 33.9)                                  # a assinatura a aparecer
        if sig_k > 0:
            n = max(2, int(14 * sig_k))
            pts2 = [c + ex * (-0.06 + 0.009 * i) + ey * (0.32 * h + 0.008 * math.sin(i * 1.9)) + v(0, 0.002, 0)
                    for i in range(n)]
            pp = [cam.px(p) for p in pts2]
            ctx.new_path()
            ctx.move_to(*pp[0])
            for p in pp[1:]:
                ctx.line_to(*p)
            ctx.set_source_rgb(0.12, 0.20, 0.50)
            ctx.set_line_width(2.0)
            ctx.stroke()
    return draw


def ryan_slide(t):
    def fn(q):
        push = ramp(t, 30.6, 30.9) * (1 - ramp(t, 31.7, 32.2))
        q["handR"] = q["handR"] + (contract_pos(t) + v(0.06, 0.03, 0.08) - q["handR"]) * push
        q["lean"] = 0.10 + 0.25 * push
        return q
    return fn


def ethan_sign(t):
    def fn(q):
        on = ramp(t, 32.3, 32.8) * (1 - ramp(t, 34.0, 34.4))
        c = contract_pos(t)
        tip = c + v(0.03 * math.sin(t * 9) * (32.9 < t < 33.9), 0.03, -0.02)
        q["handR"] = q["handR"] + (tip - q["handR"]) * on
        q["handL"] = q["handL"] + (c + v(0.10, 0.03, 0.10) - q["handL"]) * on
        q["lean"] = 0.12 + 0.25 * on
        q["head"] = 0.10 + 0.40 * on
        return q
    return fn


CAM68 = CamTrack([(30.4, v(1.6, 1.75, 3.2), v(-0.5, 0.95, 4.9), 44.0),
                  (34.7, v(1.4, 1.70, 3.5), v(-0.5, 0.95, 4.9), 40.0)])


def shot68(t):
    cam = CAM68(t)
    cd = contract_draw(t)
    cd.cam = cam
    s, ctx = room_scene(cam, t, ethan="seated", ryan_yaw=RY_END, ryan_pose_fn=ryan_slide(t), contract=cd,
                        ethan_fn=ethan_sign(t))
    grade(ctx, 0.08, 0.30)
    return s


# ================================================================ 6.9 · o aperto de mão (34.7–36.6)
SHAKE = v((RY_CH[0] + ET_CH[0]) / 2, 1.02, (RY_CH[1] + ET_CH[1]) / 2)   # a meio dos dois


def shake_fn(t, side):
    def fn(q):
        k = ramp(t, 34.75, 35.2)
        bob = v(0, 0.025 * math.sin(2 * PI * 2.2 * (t - 35.2)) * ramp(t, 35.2, 35.4), 0)
        q["handR"] = q["handR"] + (SHAKE + v(0.03 * side, 0, 0) + bob - q["handR"]) * k
        if side > 0:                                   # o Ryan pousa a outra mão no tampo (não fica no colo
            q["handL"] = q["handL"] + (v(0.32, 0.79, 4.90) - q["handL"]) * k   # por cima da borda da mesa)
        q["lean"] = 0.10 + 0.35 * k
        return q
    return fn


CAM69 = CamTrack([(34.7, v(1.0, 1.32, 3.5), v(-0.42, 1.0, 5.0), 38.0),
                  (36.6, v(0.9, 1.30, 3.7), v(-0.42, 1.0, 5.0), 32.0)])


def shot69(t):
    cam = CAM69(t)
    cd = contract_draw(34.6)
    cd.cam = cam
    s, ctx = room_scene(cam, t, ethan="seated", ryan_yaw=RY_END, ryan_pose_fn=shake_fn(t, 1), contract=cd,
                        ethan_fn=shake_fn(t, -1))
    grade(ctx, 0.10, 0.30)
    return s


# ================================================================ 6.10 · os dois e a cidade (36.6–41.8)
CAM610 = CamTrack([(36.6, v(1.3, 1.60, 3.3), v(-0.42, 1.05, 5.1), 44.0),       # os dois contra a cidade, a recuar
                   (41.8, v(2.5, 2.10, 1.0), v(-0.42, 1.05, 5.2), 56.0)])


def shot610(t):
    cam = CAM610(t)
    cd = contract_draw(34.6)
    cd.cam = cam

    def calm(q):
        return q
    s, ctx = room_scene(cam, t, ethan="seated", ryan_yaw=RY_END, contract=cd)
    grade(ctx, 0.12, 0.30)
    if t > 40.7:
        ctx.set_source_rgba(0, 0, 0, ramp(t, 40.7, 41.75))
        ctx.paint()
    return s


SHOTS = [(0.0, 5.6, shot61, "MERIDIAN"), (5.6, 7.7, shot62, "9:45"), (7.7, 12.4, shot63, "corredor RH"),
         (12.4, 16.8, shot64, "a sala"), (16.8, 24.4, shot65, "a cadeira roda"), (24.4, 26.8, shot66, "a cara"),
         (26.8, 30.4, shot67, "memórias"), (30.4, 34.7, shot68, "contrato"), (34.7, 36.6, shot69, "aperto de mão"),
         (36.6, 41.81, shot610, "os dois")]
CUTS = [a for a, *_ in SHOTS]
KEYS = [("6.1", 3.0, "Pela primeira vez o nome: MERIDIAN. O Ethan, de fato azul, entra pela porta automática."),
        ("6.2", 6.6, "Átrio: 9:45 no relógio; ele chegou cedo e olha para o relógio do pulso."),
        ("6.3", 11.6, "Último piso: a porta HUMAN RESOURCES abre-se."),
        ("6.4", 14.5, "A sala: mesa comprida, a cidade na janela, ao fundo uma cadeira de costas."),
        ("6.5", 23.0, "«The director will see you now.» O Ethan aproxima-se; a cadeira roda: é o Ryan."),
        ("6.6", 25.5, "A cara do Ethan: ninguém respira."),
        ("6.7", 28.6, "Memórias rápidas: a rua, o buraco na cerca, o telhado, as duas cartas."),
        ("6.8", 33.3, "O Ryan desliza o contrato pela mesa; o Ethan assina."),
        ("6.9", 35.6, "O aperto de mão."),
        ("6.10", 38.5, "Os dois e a cidade pela janela. Nenhum fala das cartas. Fade.")]
