"""Motor 2,5D "low-poly" reutilizável (#012 avalanche): malhas de triângulos com sombreado plano, desenhadas
com pycairo pela câmara de `cam3d` (pintor: de trás para a frente, com culling de faces de trás e névoa).

    cam = cam3d.Cam(focal=1100); lookat(cam, pos, alvo)
    m = mountain_mesh(hfunc, ...)          # montanha em grelha polar com ruído (facetas)
    scene = Scene([m, ranges_mesh(...), valley_mesh(...)], light=L)
    sky(ctx, cam, ...); stars.draw(ctx, cam, a); moon(ctx, cam, L, ...)
    scene.draw(ctx, cam, fog_col, fog_d, dim=1, tint=(1,1,1))
    draw_tris(ctx, cam, V, T, cores)       # objetos dinâmicos (pedras a rolar, blocos de neve)

Mundo em metros: x direita, y cima, z em frente (igual ao cam3d).
"""
import math

import cairo
import numpy as np

from .core import H, W


# ---------- câmara ----------
def lookat(cam, pos, target, roll=0.0, focal=None):
    d = np.subtract(target, pos)
    yaw = math.atan2(d[0], d[2])
    pitch = math.atan2(d[1], math.hypot(d[0], d[2]))
    cam.set(pos, yaw, pitch, roll, focal)
    return cam


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


# ---------- ruído determinístico ----------
def hash01(*a):
    """Ruído branco 0..1 vetorizado a partir de inteiros/floats (sem estado)."""
    s = np.zeros_like(np.asarray(a[0], float))
    for i, v in enumerate(a):
        s = s + np.asarray(v, float) * (12.9898 + 41.23 * i)
    return np.mod(np.sin(s) * 43758.5453, 1.0)


def vnoise(x, z, scale, seed=0):
    """Ruído de valor suave 2D (-1..1)."""
    x = np.asarray(x, float) / scale + seed * 17.1
    z = np.asarray(z, float) / scale - seed * 9.7
    xi, zi = np.floor(x), np.floor(z)
    fx, fz = x - xi, z - zi
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a = hash01(xi, zi)
    b = hash01(xi + 1, zi)
    c = hash01(xi, zi + 1)
    d = hash01(xi + 1, zi + 1)
    return ((a * (1 - fx) + b * fx) * (1 - fz) + (c * (1 - fx) + d * fx) * fz) * 2 - 1


# ---------- sombreado ----------
def normals(V, T):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    n = np.cross(b - a, c - a)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def orient_up(V, T):
    """Garante normais para cima (y>0) em malhas de terreno (troca a ordem dos vértices onde for preciso)."""
    n = normals(V, T)
    flip = n[:, 1] < 0
    T = T.copy()
    T[flip, 1], T[flip, 2] = T[flip, 2].copy(), T[flip, 1].copy()
    return T


def orient_out(V, T, center):
    """Normais para fora de um centro (pedras, blocos)."""
    n = normals(V, T)
    cen = V[T].mean(axis=1)
    flip = np.einsum("ij,ij->i", n, cen - center) < 0
    T = T.copy()
    T[flip, 1], T[flip, 2] = T[flip, 2].copy(), T[flip, 1].copy()
    return T


def shade(N, albedo, light, light_col=(0.78, 0.84, 1.0), amb=(0.15, 0.19, 0.31), jitter=0.05, seed=0,
          wrap=0.15):
    """Cor plana por face: albedo * (ambiente + difusa); jitter = variação por face (aspeto facetado)."""
    L = unit(light)
    d = np.clip((N @ L + wrap) / (1 + wrap), 0, 1)[:, None]
    up = np.clip(N[:, 1], 0, 1)[:, None]               # céu ilumina mais as faces viradas para cima
    albedo = np.broadcast_to(np.asarray(albedo, float), N.shape)
    col = albedo * (np.asarray(amb) * (0.6 + 0.6 * up) + np.asarray(light_col) * d)
    if jitter:
        j = hash01(np.arange(len(N)), seed + 3.3)[:, None]
        col = col * (1 - jitter + 2 * jitter * j)
    return np.clip(col, 0, 1)


# ---------- desenho ----------
def draw_tris(ctx, cam, V, T, C, N=None, fog=None, fog_d=900.0, dim=1.0, tint=None, cull=True, seams=True,
              alpha=1.0, return_order=False):
    """Desenha triângulos (pintor). C = cor por face (m,3). Recorte no plano próximo só nos que cruzam."""
    if len(T) == 0:
        return
    sx, sy, z, ok = cam.project(V)
    if N is None:
        N = normals(V, T)
    cen = V[T].mean(axis=1)
    if cull:
        front = np.einsum("ij,ij->i", N, cam.pos[None] - cen) > 0
    else:
        front = np.ones(len(T), bool)
    zt = z[T]
    anyin = (zt > cam.near).any(axis=1)
    allin = (zt > cam.near).all(axis=1)
    X, Y = sx[T], sy[T]
    m = 200
    onscr = ~((X.max(1) < -m) | (X.min(1) > W + m) | (Y.max(1) < -m) | (Y.min(1) > H + m))
    vis = front & anyin & (onscr | ~allin)
    idx = np.nonzero(vis)[0]
    if len(idx) == 0:
        return
    depth = zt[idx].mean(axis=1)
    order = idx[np.argsort(-depth)]
    col = np.asarray(C, float)[order]
    if tint is not None:
        col = col * np.asarray(tint)
    if fog is not None:
        dist = np.linalg.norm(cen[order] - cam.pos, axis=1)
        f = (1 - np.exp(-dist / fog_d))[:, None]
        col = col * (1 - f) + np.asarray(fog) * f
    col = np.clip(col * dim, 0, 1)
    ctx.set_line_width(1.1)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for k, i in enumerate(order):
        if allin[i]:
            ctx.move_to(X[i, 0], Y[i, 0])
            ctx.line_to(X[i, 1], Y[i, 1])
            ctx.line_to(X[i, 2], Y[i, 2])
            ctx.close_path()
        else:
            if not cam.poly(ctx, V[T[i]]):
                continue
        r, g, b = col[k]
        ctx.set_source_rgba(r, g, b, alpha)
        if seams:
            ctx.fill_preserve()
            ctx.stroke()
        else:
            ctx.fill()


class Mesh:
    def __init__(self, V, T, C):
        self.V, self.T, self.C = np.asarray(V, float), np.asarray(T, int), np.asarray(C, float)
        self.N = normals(self.V, self.T)


class Scene:
    """Junta malhas estáticas e desenha-as todas ordenadas de uma vez."""

    def __init__(self, meshes):
        V, T, C, off = [], [], [], 0
        for m in meshes:
            V.append(m.V)
            T.append(m.T + off)
            C.append(m.C)
            off += len(m.V)
        self.V, self.T, self.C = np.vstack(V), np.vstack(T), np.vstack(C)
        self.N = normals(self.V, self.T)

    def draw(self, ctx, cam, fog=(0.08, 0.1, 0.2), fog_d=900.0, dim=1.0, tint=None):
        draw_tris(ctx, cam, self.V, self.T, self.C, self.N, fog, fog_d, dim, tint)


# ---------- geradores ----------
def polar_grid(radii, sectors, hfun, jitter_th=0.0, seed=0, keep_ray=None):
    """Grelha polar (centro + anéis) -> (V, T). hfun(x, z) -> y. keep_ray: ângulo sem jitter (caminho)."""
    V = [[0.0, float(hfun(np.array([0.0]), np.array([0.0]))[0]), 0.0]]
    nr = len(radii)
    th0 = np.arange(sectors) * 2 * math.pi / sectors
    for k, r in enumerate(radii):
        j = (hash01(np.arange(sectors), k + seed) - 0.5) * jitter_th * 2 * math.pi / sectors
        th = th0 + j
        if keep_ray is not None:
            i0 = int(round((keep_ray % (2 * math.pi)) / (2 * math.pi / sectors))) % sectors
            th[i0] = keep_ray
        x, z = r * np.cos(th), r * np.sin(th)
        y = hfun(x, z)
        V += list(np.stack([x, y, z], 1))
    V = np.array(V)
    T = []
    for j in range(sectors):
        T.append([0, 1 + j, 1 + (j + 1) % sectors])
    for k in range(nr - 1):
        a0, b0 = 1 + k * sectors, 1 + (k + 1) * sectors
        for j in range(sectors):
            j2 = (j + 1) % sectors
            p, q, r_, s = a0 + j, a0 + j2, b0 + j, b0 + j2
            if (j + k) % 2:
                T += [[p, r_, s], [p, s, q]]
            else:
                T += [[p, r_, q], [q, r_, s]]
    T = orient_up(V, np.array(T))
    return V, T


def rock_mesh(center, radius, seed=0, squash=(1.0, 0.75, 1.0), rough=0.28):
    """Pedra low-poly (icosaedro deformado). Devolve (V local + center, T)."""
    p = (1 + 5 ** 0.5) / 2
    v = np.array([[-1, p, 0], [1, p, 0], [-1, -p, 0], [1, -p, 0], [0, -1, p], [0, 1, p], [0, -1, -p], [0, 1, -p],
                  [p, 0, -1], [p, 0, 1], [-p, 0, -1], [-p, 0, 1]], float)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    f = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2],
                  [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5],
                  [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    k = 1 + rough * (hash01(np.arange(12), seed) - 0.5) * 2
    V = v * k[:, None] * radius * np.asarray(squash)
    T = orient_out(V, f, np.zeros(3))
    return V + np.asarray(center, float), T


def rotm(ax, a):
    """Matriz de rotação à volta de um eixo."""
    ax = unit(ax)
    x, y, z = ax
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def ranges_mesh(n, dist, hmin, hmax, light, seed=0, albedo=(0.55, 0.6, 0.72), skip=None, base_y=-2.0):
    """Anel de montanhas distantes low-poly (pirâmides irregulares de 5–7 lados)."""
    rnd = np.random.default_rng(seed)
    Vs, Ts, Cs, off = [], [], [], 0
    for i in range(n):
        a = 2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / n
        if skip is not None and skip(a):
            continue
        d = dist * rnd.uniform(0.8, 1.25)
        cx, cz = d * math.cos(a), d * math.sin(a)
        hgt = rnd.uniform(hmin, hmax)
        rad = hgt * rnd.uniform(1.3, 2.0)
        ns = rnd.integers(5, 8)
        apex = np.array([cx + rnd.uniform(-0.2, 0.2) * rad, hgt, cz + rnd.uniform(-0.2, 0.2) * rad])
        V = [apex]
        mid = []
        for j in range(ns):
            b = 2 * math.pi * j / ns + rnd.uniform(-0.25, 0.25)
            rr = rad * rnd.uniform(0.75, 1.15)
            V.append([cx + rr * math.cos(b), base_y, cz + rr * math.sin(b)])
            rr2 = rr * rnd.uniform(0.4, 0.6)
            mid.append([cx + rr2 * math.cos(b + 0.3), hgt * rnd.uniform(0.35, 0.6), cz + rr2 * math.sin(b + 0.3)])
        V += mid
        V = np.array(V)
        T = []
        for j in range(ns):
            j2 = (j + 1) % ns
            m1, m2 = 1 + ns + j, 1 + ns + j2
            T += [[0, m1, m2], [m1, 1 + j2, m2], [m1, 1 + j, 1 + j2]]
        T = orient_out(V, np.array(T), np.array([cx, -hgt, cz]))
        N = normals(V, T)
        snow = (V[T][:, :, 1].mean(1) > hgt * 0.45)[:, None]
        alb = np.where(snow, np.array(albedo), np.array(albedo) * 0.45)
        Cs.append(shade(N, alb, light, jitter=0.08, seed=seed + i))
        Vs.append(V)
        Ts.append(T + off)
        off += len(V)
    return Mesh(np.vstack(Vs), np.vstack(Ts), np.vstack(Cs))


# ---------- céu ----------
def sky(ctx, cam, top, horizon, below=None, glow_dir=None, glow_col=(1.0, 0.55, 0.25), glow_k=0.0,
        glow_r=900):
    hy = cam.horizon_y()
    below = below or horizon
    g = cairo.LinearGradient(0, hy - 1400, 0, hy + 200)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(0.86, *horizon)
    g.add_color_stop_rgb(1, *below)
    ctx.set_source(g)
    ctx.paint()
    if glow_dir is not None and glow_k > 0:
        p = cam.pt(cam.pos + unit(glow_dir) * 5000)
        if p is not None:
            x, y, _ = p
            rg = cairo.RadialGradient(x, y, 0, x, y, glow_r)
            rg.add_color_stop_rgba(0, *glow_col, 0.95 * glow_k)
            rg.add_color_stop_rgba(0.35, *glow_col, 0.45 * glow_k)
            rg.add_color_stop_rgba(1, *glow_col, 0)
            ctx.set_source(rg)
            ctx.paint()


class Stars:
    def __init__(self, n=420, seed=7):
        rnd = np.random.default_rng(seed)
        az = rnd.uniform(0, 2 * math.pi, n)
        el = np.arcsin(rnd.uniform(0.02, 1.0, n))
        self.D = np.stack([np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)], 1)
        self.s = rnd.uniform(0.6, 2.2, n) ** 1.6
        self.ph = rnd.uniform(0, 6.28, n)

    def draw(self, ctx, cam, alpha=1.0, t=0.0):
        if alpha <= 0.01:
            return
        sx, sy, z, ok = cam.project(cam.pos + self.D * 8000)
        for i in np.nonzero(ok & (sx > -5) & (sx < W + 5) & (sy > -5) & (sy < H + 5))[0]:
            a = alpha * (0.55 + 0.45 * math.sin(t * 2.3 + self.ph[i])) * min(1.0, 0.35 + self.s[i] / 3)
            ctx.set_source_rgba(0.85, 0.9, 1.0, a)
            ctx.arc(sx[i], sy[i], 0.7 + self.s[i] * 0.6, 0, 2 * math.pi)
            ctx.fill()


def moon(ctx, cam, direction, radius=58, alpha=1.0, gctx=None):
    p = cam.pt(cam.pos + unit(direction) * 8000)
    if p is None or alpha <= 0.01:
        return None
    x, y, _ = p
    rg = cairo.RadialGradient(x, y, radius * 0.8, x, y, radius * 6)
    rg.add_color_stop_rgba(0, 0.75, 0.82, 1.0, 0.30 * alpha)
    rg.add_color_stop_rgba(0.3, 0.55, 0.65, 0.95, 0.10 * alpha)
    rg.add_color_stop_rgba(1, 0.4, 0.5, 0.9, 0)
    ctx.set_source(rg)
    ctx.arc(x, y, radius * 6, 0, 2 * math.pi)
    ctx.fill()
    rg = cairo.RadialGradient(x - radius * 0.3, y - radius * 0.3, 0, x, y, radius)
    rg.add_color_stop_rgba(0, 1.0, 1.0, 0.97, alpha)
    rg.add_color_stop_rgba(1, 0.86, 0.89, 0.95, alpha)
    ctx.set_source(rg)
    ctx.arc(x, y, radius, 0, 2 * math.pi)
    ctx.fill()
    for (dx, dy, rr) in ((-0.3, -0.15, 0.22), (0.25, 0.2, 0.16), (0.05, -0.4, 0.1), (0.35, -0.2, 0.09),
                         (-0.2, 0.35, 0.13)):
        ctx.set_source_rgba(0.72, 0.76, 0.86, 0.45 * alpha)
        ctx.arc(x + dx * radius, y + dy * radius, rr * radius, 0, 2 * math.pi)
        ctx.fill()
    if gctx is not None:
        gctx.set_source_rgba(0.6, 0.7, 1.0, 0.5 * alpha)
        gctx.arc(x, y, radius * 1.05, 0, 2 * math.pi)
        gctx.fill()
    return x, y


def vignette(ctx, k=0.5, inner=0.35):
    rg = cairo.RadialGradient(W / 2, H / 2, H * inner, W / 2, H / 2, H * 0.75)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0)
    rg.add_color_stop_rgba(1, 0, 0, 0, k)
    ctx.set_source(rg)
    ctx.paint()


def pines_mesh(points, heights, light, seed=0, sides=6, col=(0.10, 0.20, 0.20), snow=(0.82, 0.88, 1.0),
               snow_k=0.45):
    """Pinheiros low-poly: dois cones empilhados por árvore (base mais larga), pontas com neve."""
    rnd = np.random.default_rng(seed)
    Vs, Ts, Cs, off = [], [], [], 0
    for (x, y, z), h in zip(points, heights):
        V, T, isnow = [], [], []
        a0 = rnd.uniform(0, 6.28)
        for (yb, yt, rr, sn) in ((0.18, 0.72, 0.30, False), (0.45, 1.0, 0.20, True)):
            base = len(V)
            V.append([x, y + h * yt, z])
            for j in range(sides):
                a = a0 + 2 * math.pi * j / sides
                r = h * rr * rnd.uniform(0.85, 1.15)
                V.append([x + r * math.cos(a), y + h * yb, z + r * math.sin(a)])
            for j in range(sides):
                T.append([base, base + 1 + j, base + 1 + (j + 1) % sides])
                isnow.append(sn and rnd.uniform() < snow_k + 0.4)
        V = np.array(V)
        T = orient_out(V, np.array(T), np.array([x, y + h * 0.3, z]))
        N = normals(V, T)
        alb = np.where(np.array(isnow)[:, None], np.array(snow), np.array(col))
        Cs.append(shade(N, alb, light, jitter=0.1, seed=seed + off))
        Vs.append(V)
        Ts.append(T + off)
        off += len(V)
    return Mesh(np.vstack(Vs), np.vstack(Ts), np.vstack(Cs))
