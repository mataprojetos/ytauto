"""LF002 · cap. 0 · abertura (0:00–0:13). Sem narração.

0.1  negro: só o bip e a linha verde do ECG
0.2  quarto de hospital na penumbra: um homem deitado (cara pouco visível); luz da lua e do monitor
0.3  a porta abre-se (luz do corredor), um médico de bata entra e aproxima-se da cama (contraluz, sem cara)
0.4  cartão 12 YEARS EARLIER
O homem é o Ryan e o médico o Ethan, mas aqui não se diz nem se mostra (nada de nomes no canto).
"""
from lf_core import *   # noqa: F401,F403
import sets_lf as L

DUR = 13.0
VO_AT = None
ECG_PER = 0.92                       # ~65 bpm, calmo
ECG_T0 = 0.55                        # primeiro bip

DOC_COAT = dict(coat=D.COAT, pants=(0.26, 0.36, 0.58), shoes=D.SHOE, steth=True, tie=D.BLUE, collar=True,
                vcol=(0.80, 0.88, 0.98), mask=0.0)
PATIENT = dict(top=(0.80, 0.88, 0.95), sleeve="short", pants=(0.80, 0.88, 0.95), bandage=True)

BED = (-0.48, 0.48, 1.0, 3.35)       # x0, x1, z0 (pés), z1 (cabeceira, encostada à parede do fundo)
DOOR_X = -2.6
DOOR_Z = (0.10, 1.05)


def ecg_black(t, x0=560, w=800, y=540, h=90, a=1.0):
    surf, ctx = new_surface()
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    if a <= 0:
        return surf
    sweep = (t / 2.6) % 1.0
    ctx.save()
    ctx.rectangle(x0 - 6, 0, w * sweep + 6, H)
    ctx.clip()
    ctx.new_path()
    ph = (0.45 - ((t - ECG_T0) / ECG_PER) / 3.0) % 1.0
    S.ecg_path(ctx, x0, y, w, h, phase=ph, beats=3)
    ctx.set_source_rgba(0.25, 1.0, 0.45, 0.9 * a)
    ctx.set_line_width(4)
    ctx.stroke()
    ctx.restore()
    S.glow(ctx, x0 + w * sweep, y, 70, (0.2, 1.0, 0.4), 0.55 * a)
    return surf


def patient_pose(top, t):
    """Deitado de costas, quase direito; a cabeça na almofada, virada um pouco para a janela (cara escondida)."""
    zc = 2.35
    q = dict(pel=v(0.0, top + 0.11, zc), yaw=PI, lean=-1.30, roll=0.0, head=0.25, head_yaw=0.35)
    for side, sg in (("R", 1), ("L", -1)):
        q["foot" + side] = v(-0.11 * sg, top + 0.07, 1.30)
        q["knee_t" + side] = v(-0.11 * sg, top + 0.40, 1.85)
    breath = 0.006 * math.sin(2 * PI * t / 4.2)
    q["handR"] = v(-0.22, top + 0.10 + breath, 2.26)          # braços ao longo do corpo, debaixo do cobertor
    q["handL"] = v(0.22, top + 0.10 + breath, 2.26)
    return q


DOC_WALK = Walk([(6.6, DOOR_X - 0.6, 0.55), (7.4, DOOR_X + 0.4, 0.60), (9.4, -0.92, 2.30), (10.4, -0.92, 2.30)],
                [(6.6, PI / 2), (7.4, PI / 2 - 0.25), (8.8, PI / 2 - 0.10), (9.4, PI / 2 - 0.05), (10.4, PI / 2 - 0.05)],
                stride=0.60, t_start=6.6, t_stop=9.4)


def doctor_pose(t):
    q = DOC_WALK.pose(t)
    if t > 9.3:                       # chega e inclina-se um pouco sobre a cama
        k = ramp(t, 9.3, 10.4)
        q = dict(q)
        q["lean"] = q["lean"] + 0.18 * k
        q["head"] = q["head"] + 0.30 * k
    return q


def door_open(t):
    return ramp(t, 5.6, 6.6)


def hosp_night(cam, t, doc=True):
    surf, ctx = new_surface()
    wall, floor = (0.70, 0.76, 0.80), (0.55, 0.60, 0.62)
    S.room(ctx, cam, -2.6, 2.6, -2.5, 3.5, 2.8, wall, floor, ceil=(0.80, 0.84, 0.86))
    S.tiles(ctx, cam, -2.6, 2.6, -2.5, 3.5, step=0.6, a=0.10)

    def view(c):
        S.vgrad(c, cam.W, cam.H, [(0, (0.03, 0.05, 0.12)), (1, (0.10, 0.13, 0.26))])
        S.city(c, cam, 40, -60, 60, seed=51, col=(0.08, 0.10, 0.18), hmin=4, hmax=20, base=-15, lit=0.25,
               win=(0.95, 0.80, 0.45), wcol=(0.06, 0.07, 0.13))
        mx, my = cam.px(v(-10, 22, 60))
        S.glow(c, mx, my, 90, (0.8, 0.85, 1.0), 0.5)
        c.arc(mx, my, 0.9 * cam.scale(v(-10, 22, 60)), 0, 2 * PI)
        c.set_source_rgb(0.95, 0.95, 0.90)
        c.fill()
    S.window(ctx, cam, ("z", 3.5), 0.75, 2.35, 0.95, 2.35, view, mullions=(1, 0))
    S.poly(ctx, cam, S.wall_rect(("z", 3.5), 0.45, 0.72, 0.8, 2.5, 0.03), (0.36, 0.48, 0.52), LINE, 1.2)
    # porta na parede da esquerda: abre para dentro, luz do corredor
    k = door_open(t)
    z0, z1 = DOOR_Z
    S.poly(ctx, cam, [v(DOOR_X + 0.004, 0, z0), v(DOOR_X + 0.004, 0, z1), v(DOOR_X + 0.004, 2.1, z1),
                      v(DOOR_X + 0.004, 2.1, z0)], S.mix((0.06, 0.06, 0.07), (1.0, 0.95, 0.82), k), LINE, 1.6)
    ang = k * 1.25
    hinge = v(DOOR_X, 0, z0)
    tip = hinge + v(math.sin(ang), 0, math.cos(ang)) * (z1 - z0)
    S.poly(ctx, cam, [hinge, tip, tip + v(0, 2.08, 0), hinge + v(0, 2.08, 0)], (0.62, 0.66, 0.70), LINE, 1.6)
    # calha de gases e monitor
    S.box(ctx, cam, -1.0, 0.7, 1.35, 1.55, 3.4, 3.5, (0.80, 0.82, 0.84), lw=1.2)
    S.seg(ctx, cam, v(0.85, 1.45, 3.45), v(0.85, 1.45, 3.15), LINE, 5)
    ph = (0.45 - ((t - ECG_T0) / ECG_PER) / 3.0) % 1.0
    S.monitor(ctx, cam, v(0.85, 1.60, 3.10), 0.75, phase=ph)
    bag_bottom = S.iv_stand(ctx, cam, 0.90, 2.35)
    if doc and t > 6.5:               # do lado de lá da cama (vista do lado dos pés/direita): antes da cama
        fig(ctx, cam, "doc", doctor_pose(t), dict(DOC_COAT, mask=0.0), eyes=None)
    S.hosp_bed(ctx, cam, *BED, parts=("frame",))
    top, (hz, ytop, ztop) = S.hosp_bed(ctx, cam, *BED, raise_head=0.30, parts=("mattress",))
    S.box(ctx, cam, -0.30, 0.30, ytop - 0.10, ytop + 0.03, ztop - 0.28, ztop + 0.02, (0.97, 0.97, 0.98), lw=1.2)
    q = patient_pose(top, t)
    J = fig(ctx, cam, "ryan", q, PATIENT, eyes="closed")
    L.soft_blanket(ctx, cam, -0.44, 0.44, 1.05, 2.80, top + 0.02, h=0.15 + 0.004 * math.sin(2 * PI * t / 4.2),
                   hump=lambda z: 0.05 * math.exp(-((z - 1.30) / 0.12) ** 2))     # os pés levantam o cobertor
    tip = v(0.30, top + 0.16, 2.30)                  # o tubo do soro entra por baixo do cobertor
    ctx.move_to(*cam.px(bag_bottom))
    ctx.curve_to(*cam.px(bag_bottom + v(-0.1, -0.6, 0)), *cam.px(tip + v(0.3, 0.1, 0)), *cam.px(tip))
    ctx.set_source_rgba(0.75, 0.85, 0.92, 0.8)
    ctx.set_line_width(2.5)
    ctx.stroke()
    # luz: noite azul, mancha verde do monitor, faixa quente da porta
    mx, my = cam.px(v(0.85, 1.60, 3.05))
    lights = [(mx, my, 520, (0.05, 0.22, 0.10), 1.0)]
    wx, wy = cam.px(v(1.5, 1.6, 3.5))
    lights.append((wx, wy, 900, (0.10, 0.14, 0.26), 1.0))
    if k > 0:
        dx, dy = cam.px(v(DOOR_X + 0.6, 0.4, 0.6))
        lights.append((dx, dy, 900, (0.55 * k, 0.48 * k, 0.34 * k), 1.0))
    S.light_mul(ctx, W, H, lights, (0.20, 0.23, 0.32))
    S.glow(ctx, mx, my, 160, (0.3, 1.0, 0.5), 0.25)
    if k > 0:
        dx, dy = cam.px(v(DOOR_X, 1.1, 0.6))
        S.glow(ctx, dx, dy, 380, (1.0, 0.86, 0.6), 0.22 * k)
    S.vignette(ctx, W, H, 0.55)
    return surf


CAM2 = CamTrack([(3.4, v(2.35, 1.95, 0.75), v(-0.05, 0.80, 2.45), 40.0),
                 (6.6, v(2.05, 1.85, 1.20), v(-0.05, 0.82, 2.45), 40.0)])
CAM3 = CamTrack([(6.6, v(2.25, 1.80, 0.45), v(-0.80, 0.95, 1.75), 46.0),
                 (10.4, v(2.05, 1.75, 0.85), v(-0.70, 1.00, 2.05), 46.0)])


def shot1(t):
    s = ecg_black(t)
    if t > 3.0:                                   # fade do negro para o quarto
        k = ramp(t, 3.0, 3.6)
        room = hosp_night(CAM2(3.4), t, doc=False)
        ctx = cairo.Context(s)
        ctx.set_source_surface(room, 0, 0)
        ctx.paint_with_alpha(k)
    return s


def shot2(t):
    return hosp_night(CAM2(t), t, doc=False)


def shot3(t):
    s = hosp_night(CAM3(t), t)
    if t > 10.0:
        ctx = cairo.Context(s)
        ctx.set_source_rgba(0, 0, 0, ramp(t, 10.0, 10.5))
        ctx.paint()
    return s


def shot4(t):
    s, ctx = new_surface()
    ctx.set_source_rgb(0, 0, 0)
    ctx.paint()
    a = ramp(t, 10.6, 11.0) * (1 - ramp(t, 12.5, 12.95))
    card(ctx, "12 YEARS EARLIER", a)
    return s


SHOTS = [(0.0, 3.6, shot1, "negro + ECG"), (3.6, 6.6, shot2, "quarto na penumbra"),
         (6.6, 10.5, shot3, "o médico entra"), (10.5, 13.0, shot4, "12 YEARS EARLIER")]
CUTS = [3.6, 6.6, 10.5]
KEYS = [("0.1", 1.6, "Negro. Só o bip do monitor e a linha verde do ECG."),
        ("0.2", 5.2, "Quarto de hospital na penumbra (lua + monitor). Um homem deitado, cara escondida."),
        ("0.3", 9.6, "A porta abre-se com a luz do corredor; um médico de bata chega ao lado da cama (contraluz, sem cara)."),
        ("0.4", 11.8, "Cartão: 12 YEARS EARLIER. A narração começa a seguir.")]
