"""Lago com reflexo (#023 O Reflexo): plano lateral, ecrã dividido pela linha da água.

Mundo em metros como no `r3d` (x = direita, y = cima, z = para dentro). Os bonecos andam no caminho da margem
de lá (z = 0, virados para +x: yaw = pi/2) e a água fica entre a câmara e eles, por isso o reflexo aparece por
baixo dos pés, como num lago a sério.

- `Gait`: marcha/corrida em chão plano ou encosta (`ground(x)`), cadência e passada por chaves no tempo;
  `pose(t)` devolve uma pose do `r3d.solve` (pés com arco, bacia a balançar, braços em oposição, inclinação na
  subida). `stand(x, ...)` pose de pé. `sit(...)` sentado num sofá.
- `World`: céu em degradê (paleta que se mistura), sol, estrelas, montanhas/colinas/pinheiros em profundidade
  (parallax automático pela câmara), prado, margem com perfil `ground(x)` e face de terra até à água, juncos.
- `reflect(top, bottom, y_w, t, ...)`: compõe em numpy o mundo de cima com o mundo de baixo virado ao contrário
  pela linha da água (o mundo de baixo é OUTRO render, com outro boneco/luz: é assim que o reflexo "faz o contrário"),
  com ondulação que cresce para perto da câmara, tom azul-escuro, reflexo mais fraco perto da câmara e brilhos.
- `boxes(...)`: caixas 3D com faces sombreadas e contorno (objetos: sofá, mesa…), `ring(...)` anéis na água.
- `eyes(...)`: dois olhos pequenos no boneco quando a cara está virada para a câmara.
"""
import math

import cairo
import numpy as np

from . import r3d
from .r3d import v


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def mix(a, b, k):
    return tuple(np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k)


# ---------------------------------------------------------------- marcha
class Gait:
    """cad(t) = passos/s, stride(t) = m/passo. Integra s(t) (passos) e x(t) (m). run(t) 0..1."""

    def __init__(self, cad, stride, run, x0=0.0, s0=0.0, t1=25.0, ground=lambda x: 0.0, dt=1 / 600):
        self.ground = ground
        self.run = run
        ts = np.arange(-1.0, t1 + dt, dt)
        c = np.array([cad(t) for t in ts])
        L = np.array([stride(t) for t in ts])
        i0 = int(round(1.0 / dt))
        s = np.cumsum(c) * dt
        x = np.cumsum(c * L) * dt
        s += s0 - s[i0]
        x += x0 - x[i0]
        self.ts, self.s, self.x = ts, s + ts * 1e-7, x

    def S(self, t):
        return float(np.interp(t, self.ts, self.s))

    def X(self, t):
        return float(np.interp(t, self.ts, self.x))

    def x_of_s(self, s):
        return float(np.interp(s, self.s, self.x))

    def foot(self, s, q, lift):
        """Tornozelo do pé q (0 = direito, passos pares) com s passos dados."""
        n = q + 2 * math.floor((s + 0.5 - q) / 2)          # n - 0.5 <= s < n + 1.5
        fa = self.x_of_s(n)
        if s < n + 0.5:
            x = fa
            return v(x, self.ground(x) + 0.07, 0.0), 0.0
        w = (s - (n + 0.5)) / 1.0
        fb = self.x_of_s(n + 2)
        x = fa + (fb - fa) * ease(w)
        y = self.ground(fa) * (1 - w) + self.ground(fb) * w + 0.07 + lift * math.sin(math.pi * w)
        return v(x, y, 0.0), w

    def pose(self, t, lean=0.0, hip=0.84):
        s = self.S(t)
        run = self.run(t)
        x = self.X(t)
        fR, _ = self.foot(s, 0, 0.13 + 0.12 * run)
        fL, _ = self.foot(s, 1, 0.13 + 0.12 * run)
        g = self.ground
        slope = (g(x + 0.3) - g(x - 0.3)) / 0.6
        gy = max(g(x), (fR[1] + fL[1]) / 2 - 0.07)
        bob = (0.025 + 0.03 * run) * math.cos(2 * math.pi * s)
        pel = v(x, gy + hip - 0.07 * run - 0.03 * abs(slope) + bob, 0.0)
        pose = dict(pel=pel, yaw=math.pi / 2, lean=0.05 + 0.22 * run + 0.35 * max(0, slope) + lean,
                    roll=0.0, footR=fR, footL=fL, head=0.05 - 0.1 * run)
        sw = math.cos(math.pi * (s - 1.5))
        f, r = r3d.basis(math.pi / 2)
        nb = pel + v(0, r3d.TORSO, 0)
        for side, sg, ph in (("R", 1, -sw), ("L", -1, sw)):
            a = (0.22 + 0.14 * run) * ph
            sh = nb - v(0, 0.05, 0) + r * r3d.SH_W * sg
            pose["hand" + side] = sh + f * (0.04 + a + 0.16 * run) + v(0, -(0.52 - 0.22 * run - 0.08 * abs(a)), 0) \
                + r * (0.05 * sg)
        return pose


def stand(x, ground, yaw=math.pi / 2, stance=0.10, hip=0.86, z=0.0):
    f, r = r3d.basis(yaw)
    gy = ground(x)
    pel = v(x, gy + hip, z)
    nb = pel + v(0, r3d.TORSO, 0)
    pose = dict(pel=pel, yaw=yaw, lean=0.02, roll=0.0, head=0.05)
    for side, sg in (("R", 1), ("L", -1)):
        pose["foot" + side] = pel + r * (0.10 * sg) + f * (stance * 0.5 * sg) + v(0, -hip + 0.07, 0)
        pose["foot" + side][1] = ground(pose["foot" + side][0]) + 0.07
        pose["hand" + side] = nb - v(0, 0.58, 0) + r * ((r3d.SH_W + 0.05) * sg) + f * 0.03
    return pose


def sit(seat, yaw, slouch=0.0, seat_h=0.44):
    """Sentado: seat = ponto do assento (3D, no chão por baixo), virado para yaw. slouch 0..1 = afundado."""
    f, r = r3d.basis(yaw)
    seat = np.asarray(seat, float)
    pel = seat + v(0, seat_h + 0.09 - 0.12 * slouch, 0) + f * (0.02 + 0.16 * slouch)
    pose = dict(pel=pel, yaw=yaw, lean=-0.18 - 0.42 * slouch, roll=0.0, head=0.10 + 0.35 * slouch)
    for side, sg in (("R", 1), ("L", -1)):
        ft = seat + f * (0.62 + 0.18 * slouch) + r * (0.13 * sg) + v(0, 0.07, 0)
        pose["foot" + side] = ft
        pose["knee_t" + side] = seat + f * (0.48 + 0.10 * slouch) + r * (0.12 * sg) + v(0, seat_h + 0.2, 0)
        pose["hand" + side] = pel + f * 0.20 + r * (0.20 * sg) + v(0, 0.05, 0)
    return pose


# ---------------------------------------------------------------- caixas
def boxes(ctx, cam, items, line=(0.03, 0.03, 0.035), lw=0.012):
    """items: (centro, (sx, sy, sz), yaw, cor). Faces visíveis com luz de cima/esquerda e contorno."""
    faces = []
    for c, sz, yaw, col in items:
        c = np.asarray(c, float)
        f, r = r3d.basis(yaw)
        u = v(0, 1, 0)
        hx, hy, hz = sz[0] / 2, sz[1] / 2, sz[2] / 2
        # eixos locais: r (largura), u (altura), f (profundidade: frente = +f)
        ax = [(r, hx), (u, hy), (f, hz)]
        shades = {(1, 1): 1.0, (1, -1): 0.4, (2, 1): 0.80, (2, -1): 0.6, (0, 1): 0.68, (0, -1): 0.88}
        for i in range(3):
            for sg in (1, -1):
                n = ax[i][0] * sg
                (a, ha), (b, hb) = [ax[j] for j in range(3) if j != i]
                fc = c + n * ax[i][1]
                if not cam.facing(fc, n):
                    continue
                pts = [fc + a * ha * sa + b * hb * sb for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                faces.append((cam.depth(c) + 0.001 * cam.depth(fc), pts,
                              tuple(np.clip(np.asarray(col) * shades[(i, sg)], 0, 1))))
    faces.sort(key=lambda it: -it[0])
    w = lw * cam.scale(items[0][0]) if items else 1
    for _, pts, col in faces:
        ctx.new_path()
        for i, p in enumerate(pts):
            x, y = cam.px(p)
            (ctx.move_to if i == 0 else ctx.line_to)(x, y)
        ctx.close_path()
        ctx.set_source_rgb(*col)
        ctx.fill_preserve()
        ctx.set_source_rgb(*line)
        ctx.set_line_width(w)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke()


# ---------------------------------------------------------------- olhos
def eyes(ctx, cam, J, look=None, a=1.0, col=(0.03, 0.03, 0.035)):
    """Dois olhos (pontos ovais) na frente da cabeça; só os que estão virados para a câmara."""
    hc = J["head"]
    f = r3d.norm(J["head"] - J["ntop"])           # "cima" da cabeça
    fw = J["f"] if look is None else r3d.norm(np.asarray(look, float))
    fw = r3d.norm(fw - f * float(np.dot(fw, f)))
    rt = r3d.norm(np.cross(f, fw))
    R = r3d.HEAD_R
    for sg in (-1, 1):
        d = r3d.norm(fw * 0.82 + rt * 0.36 * sg + f * 0.10)
        p = hc + d * R
        if not cam.facing(p, d):
            continue
        k = float(np.dot(r3d.norm(cam.pos - p), d))
        x, y = cam.px(p)
        s = cam.scale(p) * R
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(max(0.25, k) * 0.11 * s, 0.17 * s)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(*col, a * min(1, k * 3))
        ctx.fill()


# ---------------------------------------------------------------- cenário
class World:
    """Fundo da margem de lá. ground(x) = perfil do caminho (z = 0)."""

    def __init__(self, ground, x0=-30, x1=80, seed=23):
        rng = np.random.default_rng(seed)
        self.ground = ground
        self.x0, self.x1 = x0, x1
        xs = np.linspace(x0 * 4, x1 * 4, 160)
        self.mount = [(x, 9 + 7 * math.sin(x * 0.011 + 1) + 4 * math.sin(x * 0.037) + 2 * rng.random()) for x in xs]
        xs2 = np.linspace(x0 * 2, x1 * 2, 140)
        self.hills = [(x, 3.2 + 1.6 * math.sin(x * 0.05) + 0.9 * math.sin(x * 0.13 + 2) + 0.3 * rng.random())
                      for x in xs2]
        self.trees = []
        x = x0 * 1.3
        while x < x1 * 1.3:
            self.trees.append((x, 2.4 + 2.6 * rng.random(), 0.0 + rng.random()))
            x += 0.7 + 1.6 * rng.random()
        self.reeds = []
        x = x0
        while x < x1:
            self.reeds.append((x, 0.25 + 0.35 * rng.random(), rng.uniform(-0.25, 0.25)))
            x += 0.15 + 0.9 * rng.random() ** 2
        self.tufts = []
        x = x0
        while x < x1:
            self.tufts.append((x, 0.07 + 0.08 * rng.random()))
            x += 0.25 + 0.5 * rng.random()
        self.stars = [(rng.random(), rng.random() ** 1.5, 0.4 + 0.6 * rng.random()) for _ in range(140)]

    # céu: pal = dict(top, mid, hor, sun, sun_y (m acima do horizonte a 200 m), sun_a, stars, haze, meadow, bank,
    #                 bank_face, tree, hill, mount, grass, fig)
    def draw(self, ctx, cam, pal, W=1080, H=1920):
        hy = cam.cy                                         # horizonte (câmara sem inclinação)
        g = cairo.LinearGradient(0, 0, 0, hy)
        g.add_color_stop_rgb(0, *pal["top"])
        g.add_color_stop_rgb(0.62, *pal["mid"])
        g.add_color_stop_rgb(1, *pal["hor"])
        ctx.rectangle(0, -400, W, hy + 400)
        ctx.set_source(g)
        ctx.fill()
        if pal["stars"] > 0.01:
            for sx, sy, b in self.stars:
                ctx.arc(sx * W, sy * hy * 0.85, 1.6 * b, 0, 2 * math.pi)
                ctx.set_source_rgba(0.9, 0.92, 1.0, pal["stars"] * b)
                ctx.fill()
        # sol (direção fixa no mundo, muito longe: quase não se mexe com a câmara)
        if pal["sun_a"] > 0.01:
            sp = cam.pos + v(pal.get("sun_x", 28.0), pal["sun_y"], 200.0)
            sx, sy = cam.px(sp)
            rr = 0.030 * cam.focal
            gl = cairo.RadialGradient(sx, sy, rr * 0.5, sx, sy, rr * 9)
            gl.add_color_stop_rgba(0, *pal["sun"], 0.55 * pal["sun_a"])
            gl.add_color_stop_rgba(1, *pal["sun"], 0.0)
            ctx.rectangle(0, -400, W, hy + 400)
            ctx.set_source(gl)
            ctx.fill()
            ctx.arc(sx, sy, rr, 0, 2 * math.pi)
            ctx.set_source_rgba(*mix(pal["sun"], (1, 1, 0.95), 0.6), pal["sun_a"])
            ctx.fill()
        self._ridge(ctx, cam, self.mount, 180.0, pal["mount"], hy, H)
        self._ridge(ctx, cam, self.hills, 60.0, pal["hill"], hy, H)
        # névoa no horizonte
        gh = cairo.LinearGradient(0, hy - 120, 0, hy + 40)
        gh.add_color_stop_rgba(0, *pal["hor"], 0)
        gh.add_color_stop_rgba(1, *pal["hor"], pal["haze"])
        ctx.rectangle(0, hy - 120, W, 160)
        ctx.set_source(gh)
        ctx.fill()
        # prado até ao caminho
        ctx.rectangle(0, hy, W, H)
        gm = cairo.LinearGradient(0, hy, 0, hy + 60)
        gm.add_color_stop_rgb(0, *pal["hill"])
        gm.add_color_stop_rgb(1, *pal["meadow"])
        ctx.set_source(gm)
        ctx.fill()
        self._trees(ctx, cam, pal, 22.0)
        self._trees(ctx, cam, pal, 12.0, k=0.6)

    def _ridge(self, ctx, cam, pts, z, col, hy, H):
        ctx.new_path()
        first = True
        for x, h in pts:
            p = v(x, h, z)
            sx, sy = cam.px(p)
            if first:
                ctx.move_to(sx, sy)
                first = False
            else:
                ctx.line_to(sx, sy)
        ctx.line_to(cam.px(v(pts[-1][0], 0, z))[0], H)
        ctx.line_to(cam.px(v(pts[0][0], 0, z))[0], H)
        ctx.close_path()
        ctx.set_source_rgb(*col)
        ctx.fill()

    def _trees(self, ctx, cam, pal, z, k=1.0):
        col = pal["tree"] if k == 1.0 else mix(pal["tree"], pal["meadow"], 0.0)
        cxl, cxr = cam.pos[0] - 0.6 * (z + 8), cam.pos[0] + 0.6 * (z + 8)
        for i, (x, h, jit) in enumerate(self.trees):
            x = x * (z / 22.0) + (7.3 if k != 1.0 else 0)
            if not (cxl < x < cxr):
                continue
            hh = h * (0.8 if k != 1.0 else 1.0)
            base = v(x, 0, z + jit * 2)
            sc = cam.scale(base)
            bx, by = cam.px(base)
            ctx.new_path()
            ctx.move_to(bx, by - hh * sc)
            for lv in range(4):
                yy = by - hh * sc * (0.78 - lv * 0.22)
                ww = hh * sc * (0.18 + lv * 0.07)
                ctx.line_to(bx + ww, yy + hh * sc * 0.06)
                ctx.line_to(bx + ww * 0.45, yy)
            ctx.line_to(bx + 0.03 * sc, by)
            ctx.line_to(bx - 0.03 * sc, by)
            for lv in reversed(range(4)):
                yy = by - hh * sc * (0.78 - lv * 0.22)
                ww = hh * sc * (0.18 + lv * 0.07)
                ctx.line_to(bx - ww * 0.45, yy)
                ctx.line_to(bx - ww, yy + hh * sc * 0.06)
            ctx.close_path()
            ctx.set_source_rgb(*(col if k == 1.0 else mix(pal["tree"], pal["bank"], 0.35)))
            ctx.fill()

    def bank(self, ctx, cam, pal, W=1080, mound=2.2):
        """Margem: monte por trás do caminho (mound x a altura do caminho), caminho (topo) e face de terra até à
        água (z = -0.25)."""
        g = self.ground
        x0 = cam.pos[0] - 0.65 * cam.pos[2] * -1 - 3
        x1 = cam.pos[0] + 0.65 * -cam.pos[2] + 3
        xs = np.linspace(x0, x1, 90)
        # monte por trás (dá corpo à encosta)
        ctx.new_path()
        for i, x in enumerate(xs):
            sx, sy = cam.px(v(x, g(x) * mound + 0.05, 2.5))
            (ctx.move_to if i == 0 else ctx.line_to)(sx, sy)
        for x in xs[::-1]:
            ctx.line_to(*cam.px(v(x, 0, 0.0)))
        ctx.close_path()
        ctx.set_source_rgb(*mix(pal["meadow"], pal["bank"], 0.5))
        ctx.fill()
        # topo do caminho (de z = 0.35 para -0.25)
        ctx.new_path()
        for i, x in enumerate(xs):
            (ctx.move_to if i == 0 else ctx.line_to)(*cam.px(v(x, g(x), 0.35)))
        for x in xs[::-1]:
            ctx.line_to(*cam.px(v(x, g(x), -0.25)))
        ctx.close_path()
        ctx.set_source_rgb(*pal["bank"])
        ctx.fill()
        # face até à água
        ctx.new_path()
        for i, x in enumerate(xs):
            (ctx.move_to if i == 0 else ctx.line_to)(*cam.px(v(x, g(x), -0.25)))
        for x in xs[::-1]:
            ctx.line_to(*cam.px(v(x, -0.05, -0.25)))
        ctx.close_path()
        sy0 = cam.px(v(cam.pos[0], 0.9, -0.25))[1]
        sy1 = cam.px(v(cam.pos[0], 0.0, -0.25))[1]
        gf = cairo.LinearGradient(0, sy0, 0, sy1)
        gf.add_color_stop_rgb(0, *pal["bank_face"])
        gf.add_color_stop_rgb(1, *mix(pal["bank_face"], (0, 0, 0), 0.35))
        ctx.set_source(gf)
        ctx.fill()
        # aresta do caminho
        ctx.new_path()
        for i, x in enumerate(xs):
            (ctx.move_to if i == 0 else ctx.line_to)(*cam.px(v(x, g(x), -0.25)))
        ctx.set_source_rgba(*pal["grass"], 0.9)
        ctx.set_line_width(0.035 * cam.scale(v(cam.pos[0], 0, 0)))
        ctx.stroke()
        # tufos de erva na aresta
        sc = cam.scale(v(cam.pos[0], 0, -0.25))
        for x, h in self.tufts:
            if not (x0 < x < x1):
                continue
            bx, by = cam.px(v(x, g(x), -0.22))
            ctx.new_path()
            for k in (-1, 0, 1):
                ctx.move_to(bx + k * 0.03 * sc, by)
                ctx.line_to(bx + k * 0.06 * sc + 0.01 * sc, by - h * sc * (1 - 0.25 * abs(k)))
            ctx.set_source_rgb(*pal["grass"])
            ctx.set_line_width(0.012 * sc)
            ctx.stroke()

    def reeds_draw(self, ctx, cam, pal, t, sway=1.0):
        g = self.ground
        sc = cam.scale(v(cam.pos[0], 0, -0.3))
        for i, (x, h, lean) in enumerate(self.reeds):
            if abs(x - cam.pos[0]) > 3.2 or g(x) > 0.08:
                continue
            bx, by = cam.px(v(x, 0.0, -0.3))
            sw = (lean + 0.05 * sway * math.sin(t * 1.3 + i)) * h
            ctx.move_to(bx, by)
            ctx.curve_to(bx, by - h * sc * 0.5, bx + sw * sc * 0.5, by - h * sc * 0.8, bx + sw * sc, by - h * sc)
            ctx.set_source_rgb(*mix(pal["bank_face"], (0, 0, 0), 0.25))
            ctx.set_line_width(0.012 * sc)
            ctx.stroke()


# ---------------------------------------------------------------- reflexo
def to_np(surf):
    surf.flush()
    a = np.ndarray((surf.get_height(), surf.get_width(), 4), np.uint8, surf.get_data())
    return a


def reflect(top, bot, y_w, t, off=0, amp=1.0, tint=(0.55, 0.64, 0.80), water=(0.04, 0.07, 0.12),
            near_a=0.50, far_a=0.92, gloss=(0.85, 0.9, 1.0), gloss_a=0.12):
    """top, bot: arrays HxWx4 (BGRA do cairo). bot foi desenhado com o conteúdo deslocado `off` px para baixo.
    Devolve um array novo: em cima o top; por baixo de y_w o bot virado, ondulado, escurecido e azulado."""
    H, W = top.shape[:2]
    out = top.copy()
    yw = int(round(y_w))
    rows = np.arange(yw, H)
    d = np.maximum(rows - y_w, 0).astype(np.float32)
    xs = np.arange(W, dtype=np.float32)
    # ondulação: ondas mais juntas perto da linha (longe) e maiores perto da câmara
    ph = (d ** 0.82) / 9.0 - t * 0.9
    A = amp * (0.25 + d * 0.0045)
    dx = A[:, None] * np.sin(2 * np.pi * ph[:, None] + xs[None, :] * 0.011) \
        + 0.4 * A[:, None] * np.sin(2 * np.pi * (ph[:, None] * 1.7 + 0.3) - xs[None, :] * 0.023)
    dy = 0.35 * A[:, None] * np.sin(2 * np.pi * ph[:, None] * 1.3 + xs[None, :] * 0.007 + 1.1)
    sr = (2 * y_w - rows + off)[:, None] + dy
    sc = xs[None, :] + dx
    sr = np.clip(sr, 0, bot.shape[0] - 1).astype(np.int32)
    sc = np.clip(sc, 0, W - 1).astype(np.int32)
    refl = bot[sr, sc, :3].astype(np.float32)
    sc2 = np.clip(sc + 2, 0, W - 1)
    refl = 0.6 * refl + 0.4 * bot[sr, sc2, :3].astype(np.float32)
    tb = np.array(tint[::-1], np.float32)            # BGR
    wb = np.array(water[::-1], np.float32) * 255
    k = np.clip(d / max(1.0, H - y_w), 0, 1)
    alpha = (far_a + (near_a - far_a) * k ** 0.8)[:, None, None]
    res = refl * tb * alpha + wb * (1 - alpha)
    # brilhos: cristas das ondas apanham a luz do céu
    crest = np.sin(2 * np.pi * ph[:, None] * 1.0 + xs[None, :] * 0.011 + 0.9) \
        * (0.55 + 0.45 * np.sin(xs[None, :] * 0.0137 + ph[:, None] * 3.1))
    gl = np.clip((crest - 0.80) / 0.2, 0, 1) * (0.4 + 0.6 * (1 - k[:, None]))
    gb = np.array(gloss[::-1], np.float32) * 255
    res = res + gl[:, :, None] * gloss_a * (gb - res)
    out[yw:, :, :3] = np.clip(res, 0, 255).astype(np.uint8)
    out[yw:, :, 3] = 255
    return out


def ring(ctx, cx, cy, r, a, col=(0.85, 0.92, 1.0), lw=2.0, squash=0.16):
    """Anel na água (elipse achatada pela perspetiva)."""
    if a <= 0.01 or r <= 0:
        return
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(1.0, squash)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(*col, a)
    ctx.set_line_width(lw)
    ctx.stroke()


class Pads:
    """Nenúfares a flutuar perto da câmara (z0..z1), desenhados por cima do reflexo: dão profundidade e parallax."""

    def __init__(self, x0, x1, z0=-6.3, z1=-5.2, seed=5):
        rng = np.random.default_rng(seed)
        self.items = []
        x = x0
        while x < x1:
            self.items.append((x, rng.uniform(z0, z1), rng.uniform(0.08, 0.15), rng.uniform(0, 2 * math.pi)))
            x += rng.uniform(0.5, 2.0)

    def draw(self, ctx, cam, pal, t):
        for i, (x, z, r, a0) in enumerate(self.items):
            c = v(x, 0.0, z)
            if cam.depth(c) < 0.3:
                continue
            sx, sy = cam.px(c)
            if not (-200 < sx < cam.W + 200):
                continue
            bob = 0.004 * math.sin(t * 1.7 + i)
            ctx.new_path()
            for k in range(25):
                ang = a0 + 0.35 + (2 * math.pi - 0.7) * k / 24
                p = c + v(r * math.cos(ang), bob, r * math.sin(ang))
                (ctx.move_to if k == 0 else ctx.line_to)(*cam.px(p))
            ctx.line_to(sx, sy)
            ctx.close_path()
            ctx.set_source_rgb(*pal["pad"])
            ctx.fill_preserve()
            ctx.set_source_rgba(0.02, 0.03, 0.03, 0.9)
            ctx.set_line_width(2.0)
            ctx.stroke()
