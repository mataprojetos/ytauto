"""Estilo 2 (natural): poço vertical de rocha em 3D a sério (#022 rock bottom).

Mundo em metros (como `r3d`): x direita, y cima, z para dentro. O poço é um cilindro de raio `R` com a borda a
y = 0 e o fundo a y = -depth. As paredes desenham-se por ray-casting em numpy (a meia resolução, com amostragem
bilinear e desfoque de movimento vertical pré-calculado), o resto (saliências, destroços, boneco, texto) em cairo
com a mesma câmara (`Cam` tem a interface da `r3d.Camera`: project/px/scale/depth/facing/pos).

Luz: fria do céu (cai com a profundidade), quente "da esperança" (`warm`, alcance `reach` em metros a partir da
borda; sobe com o boneco na subida) e um ponto de luz quente no alto (`star`).
"""
import math
import random

import cairo
import numpy as np

COLD = np.array((0.60, 0.70, 0.86), np.float32)
WARM = np.array((1.00, 0.70, 0.36), np.float32)


# ---------------------------------------------------------------- câmara livre (yaw / pitch / roll)
class Cam:
    def __init__(self, pos, yaw=0.0, pitch=0.0, roll=0.0, fov_deg=74.0, W=1080, Hs=1920):
        self.pos = np.asarray(pos, float)
        cp = math.cos(pitch)
        self.f = np.array((math.sin(yaw) * cp, math.sin(pitch), math.cos(yaw) * cp))
        r = np.cross((0.0, 1.0, 0.0), self.f)
        r /= np.linalg.norm(r)
        u = np.cross(self.f, r)
        cr, sr = math.cos(roll), math.sin(roll)
        self.r, self.u = r * cr + u * sr, u * cr - r * sr
        self.W, self.H = W, Hs
        self.focal = (Hs / 2) / math.tan(math.radians(fov_deg) / 2)
        self.cx, self.cy = W / 2, Hs / 2

    @staticmethod
    def look(pos, target, roll=0.0, fov_deg=74.0):
        d = np.asarray(target, float) - np.asarray(pos, float)
        yaw = math.atan2(d[0], d[2])
        pitch = math.atan2(d[1], math.hypot(d[0], d[2]))
        return Cam(pos, yaw, pitch, roll, fov_deg)

    def depth(self, p):
        return float(np.dot(np.asarray(p, float) - self.pos, self.f))

    def project(self, p):
        d = np.asarray(p, float) - self.pos
        z = max(float(np.dot(d, self.f)), 0.05)
        return (self.cx + self.focal * float(np.dot(d, self.r)) / z,
                self.cy - self.focal * float(np.dot(d, self.u)) / z, z)

    def px(self, p):
        x, y, _ = self.project(p)
        return x, y

    def scale(self, p):
        return self.focal / max(self.depth(p), 0.05)

    def facing(self, p, n):
        return float(np.dot(self.pos - np.asarray(p, float), n)) > 0

    def rays(self, w, h):
        """Direções (h, w, 3) para uma grelha de w x h píxeis que cobre o ecrã."""
        xs = (np.arange(w, dtype=np.float32) + 0.5) * (self.W / w) - self.cx
        ys = (np.arange(h, dtype=np.float32) + 0.5) * (self.H / h) - self.cy
        X, Y = np.meshgrid(xs / self.focal, ys / self.focal)
        f, r, u = (np.asarray(a, np.float32) for a in (self.f, self.r, self.u))
        return f[None, None] + X[..., None] * r[None, None] - Y[..., None] * u[None, None]


# ---------------------------------------------------------------- ruído periódico
def fbm(h, w, beta, seed, lo=0.0):
    """Ruído fractal periódico nas duas direções (espetro 1/f^beta); `lo` corta as frequências mais baixas."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.rfftfreq(w)[None, :] * w
    k = np.sqrt(fx * fx + fy * fy)
    k[0, 0] = 1.0
    amp = 1.0 / k ** beta
    if lo > 0:
        amp *= 1 - np.exp(-(k / lo) ** 2)
    amp[0, 0] = 0
    spec = amp * (rng.standard_normal(k.shape) + 1j * rng.standard_normal(k.shape))
    n = np.fft.irfft2(spec, s=(h, w))
    n -= n.mean()
    return (n / (n.std() + 1e-9)).astype(np.float32)


def _blur_v(a, s):
    """Desfoque (caixa tripla ~ gaussiano) ao longo do eixo 0, em texels."""
    if s < 0.5:
        return a
    from scipy.ndimage import uniform_filter1d
    k = max(1, int(round(s)))
    out = a
    for _ in range(3):
        out = uniform_filter1d(out, k, axis=0, mode="nearest")
    return out


def _bilinear(tex, u, v):
    """tex (H, W, C) periódico em u (colunas), preso em v (linhas). u, v em texels (float)."""
    H, W = tex.shape[:2]
    u0 = np.floor(u)
    v = np.clip(v, 0, H - 1.001)
    v0 = np.floor(v)
    fu, fv = (u - u0)[..., None], (v - v0)[..., None]
    iu0 = (u0.astype(np.int64) % W)
    iu1 = (iu0 + 1) % W
    iv0 = v0.astype(np.int64)
    iv1 = np.minimum(iv0 + 1, H - 1)
    a = tex[iv0, iu0].astype(np.float32)
    b = tex[iv0, iu1].astype(np.float32)
    c = tex[iv1, iu0].astype(np.float32)
    d = tex[iv1, iu1].astype(np.float32)
    return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv


# ---------------------------------------------------------------- o poço
class Shaft:
    PPM = 128                     # texels por metro na parede
    BLURS = (0, 5, 11, 22, 44)    # níveis de desfoque vertical (texels)

    def __init__(self, R=2.1, depth=19.0, seed=22, ytop=1.0):
        self.R, self.depth, self.seed = R, depth, seed
        self.ytop = ytop                                    # a textura cobre [-depth-1, ytop]
        circ = 2 * math.pi * R
        self.tw = int(math.ceil(circ * self.PPM / 16) * 16)
        self.th = int(math.ceil((depth + 1 + ytop) * self.PPM / 16) * 16)
        self._make_wall()
        self._make_floor()
        self._make_ground()

    # -- texturas
    def _make_wall(self):
        from scipy.spatial import cKDTree
        th, tw, s, ppm = self.th, self.tw, self.seed, self.PPM
        rng = np.random.default_rng(s)
        # blocos de rocha (Voronoi periódico em u; células mais largas do que altas, como lajes)
        circ, hgt = tw / ppm, th / ppm
        n = int(circ * hgt / 0.30)
        pts = np.stack([rng.uniform(0, circ, n), rng.uniform(0, hgt, n)], 1)
        sy = 1.7
        P = np.concatenate([pts + (dx, 0) for dx in (-circ, 0, circ)])
        tree = cKDTree(P * (1, sy))
        uu, vv = np.meshgrid(np.arange(tw, dtype=np.float32) / ppm, np.arange(th, dtype=np.float32) / ppm)
        wu = uu + 0.22 * fbm(th, tw, 2.2, s + 8) + 0.03 * fbm(th, tw, 1.6, s + 18, lo=20)
        wv = vv + 0.14 * fbm(th, tw, 2.2, s + 9) + 0.02 * fbm(th, tw, 1.6, s + 19, lo=20)
        d, idx = tree.query(np.stack([wu.ravel(), wv.ravel() * sy], 1), k=2, workers=-1)
        d = d.reshape(th, tw, 2)
        idx = idx[..., 0].reshape(th, tw) % n
        ga = rng.normal(0, 1, n)                     # inclinação de cada bloco (cima/baixo)
        gb = rng.normal(0, 0.6, n)                   # (esquerda/direita)
        off = rng.normal(0, 1, n)
        c = P[idx] if False else pts[idx]
        du = (wu - c[..., 0] + circ / 2) % circ - circ / 2
        dv = wv - c[..., 1]
        facets = 0.9 * (ga[idx] * dv + gb[idx] * du) * 3.0 + 0.25 * off[idx]
        edge = d[..., 1] - d[..., 0]                  # 0 nas juntas
        bevel = np.clip(edge / 0.09, 0, 1) ** 0.7
        big = fbm(th, tw, 2.3, s)
        mid = fbm(th, tw, 1.8, s + 1, lo=14)
        fine = fbm(th, tw, 1.3, s + 2, lo=80)
        yy = vv
        warp = fbm(th, tw, 2.4, s + 3) * 0.4
        strata = np.sin((yy + warp) * 2 * math.pi / 1.3)
        cr = fbm(th, tw, 2.0, s + 4, lo=5)
        crack = np.exp(-(cr / 0.05) ** 2) * (fbm(th, tw, 2.1, s + 5) > 0.3)
        joint = np.exp(-(edge / 0.010) ** 2) * np.clip(0.5 + fbm(th, tw, 2.0, s + 10), 0, 1)
        height = 0.45 * facets * bevel + 0.55 * big + 0.10 * mid + 0.025 * fine + 0.06 * strata
        height = height - 0.35 * joint - 0.6 * crack
        gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * ppm / 2      # por metro (v cresce p/ baixo)
        gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * ppm / 2
        k = 0.11
        nx, ny = -gx * k, gy * k                     # ny > 0 = face virada para cima
        inv = 1.0 / np.sqrt(nx * nx + ny * ny + 1.0)
        up = ny * inv
        diff = np.clip(0.50 + 1.25 * up + 0.10 * nx * inv, 0.04, 1.7)
        ao = np.clip(0.80 + 0.5 * (height - _blur_v(_blur_v(height.T, 25).T, 25)), 0.35, 1.15)
        ao *= (1 - 0.7 * joint) * (1 - 0.8 * crack)
        tint = fbm(th, tw, 2.6, s + 7)
        albedo = 0.27 + 0.05 * fbm(th, tw, 2.6, s + 6) + 0.035 * strata + 0.03 * rng.normal(0, 1, n)[idx]
        rgb = np.stack([albedo * (1.0 + 0.06 * tint), albedo * 0.97, albedo * (0.93 - 0.06 * tint)], -1)
        shade = rgb * (diff * ao)[..., None]
        self.wall_h = height
        self.wall = [_blur_v(shade, b).astype(np.float16) for b in self.BLURS]

    def _make_floor(self):
        n = 512
        self.fppm = n / (2.4 * self.R)
        a = fbm(n, n, 1.8, self.seed + 11)
        b = fbm(n, n, 1.2, self.seed + 12, lo=40)
        # pedras soltas (calhaus) = manchas claras com sombra
        rnd = random.Random(self.seed)
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        rocks = np.zeros((n, n), np.float32)
        for _ in range(140):
            cx, cy, r = rnd.uniform(0, n), rnd.uniform(0, n), rnd.uniform(4, 22)
            d = ((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)
            rocks = np.maximum(rocks, np.clip(1 - d, 0, 1) ** 0.5 * rnd.uniform(0.5, 1.0))
        h = 0.4 * a + 0.2 * b + rocks
        g = np.roll(h, 1, 0) - h
        alb = 0.30 + 0.05 * a + 0.08 * rocks
        sh = np.clip(0.8 + 2.5 * g, 0.2, 1.5)
        self.floor = (np.stack([alb, alb * 0.97, alb * 0.93], -1) * sh[..., None]).astype(np.float32)

    def _make_ground(self):
        n = 512
        a = fbm(n, n, 2.0, self.seed + 21)
        b = fbm(n, n, 1.3, self.seed + 22, lo=40)
        c = fbm(n, n, 1.7, self.seed + 23, lo=10)
        h = 0.6 * a + 0.25 * c + 0.08 * b
        g = (np.roll(h, 1, 0) - h) * 6 + (np.roll(h, 1, 1) - h) * 2
        alb = 0.15 + 0.04 * a + 0.025 * b
        sh = np.clip(0.85 + 3.0 * g, 0.25, 1.6)
        self.ground = (np.stack([alb * 1.03, alb * 0.95, alb * 0.86], -1) * sh[..., None]).astype(np.float32)
        self.gppm = n / 9.0

    # -- luz
    def light(self, y, warm=0.0, reach=1.5, cold=1.0):
        """Cor da luz (…, 3) que chega à parede à altura y (y <= 0 dentro do poço)."""
        d = np.maximum(-np.asarray(y, np.float32), 0.0)
        ic = cold * 1.0 / (1.0 + (d / 2.6) ** 1.7)
        iw = warm * np.exp(-d / max(reach, 0.05))
        amb = 0.010
        return ic[..., None] * COLD + iw[..., None] * WARM * 1.25 + amb

    # -- render
    def render(self, cam, w=540, h=960, vblur=0.0, warm=0.0, reach=1.5, cold=1.0, sky=None, gold=0.0):
        """Imagem (h, w, 3) float32 linear-ish 0..1 das paredes/fundo/chão/céu. vblur em metros."""
        D = cam.rays(w, h)
        o = cam.pos.astype(np.float32)
        R = self.R
        out = np.zeros((h, w, 3), np.float32)
        dx, dy, dz = D[..., 0], D[..., 1], D[..., 2]
        dist = np.full((h, w), 1e3, np.float32)
        kind = np.zeros((h, w), np.int8)       # 0 céu, 1 parede, 2 fundo, 3 chão de fora
        P = np.zeros((h, w, 3), np.float32)
        # origem efetiva de cada raio dentro do poço
        if o[1] > 0:
            with np.errstate(divide="ignore", invalid="ignore"):
                t0 = np.where(dy < -1e-6, -o[1] / dy, np.inf)
            q = o[None, None] + D * np.where(np.isfinite(t0), t0, 0)[..., None]
            rq = np.hypot(q[..., 0], q[..., 2])
            gmask = np.isfinite(t0) & (rq > R)
            kind[gmask] = 3
            P[gmask] = q[gmask]
            dist[gmask] = t0[gmask]
            inside = np.isfinite(t0) & (rq <= R)
            O = np.where(inside[..., None], q, o[None, None])
            tb = np.where(inside, t0, 0)
            active = inside
        else:
            O = np.broadcast_to(o, D.shape)
            tb = np.zeros((h, w), np.float32)
            active = np.ones((h, w), bool)
        ox, oy, oz = O[..., 0], O[..., 1], O[..., 2]
        a = dx * dx + dz * dz + 1e-9
        b = 2 * (ox * dx + oz * dz)
        c = ox * ox + oz * oz - R * R
        disc = np.maximum(b * b - 4 * a * c, 0)
        tc = (-b + np.sqrt(disc)) / (2 * a)
        hy = oy + dy * tc
        # fundo antes da parede?
        with np.errstate(divide="ignore", invalid="ignore"):
            tf = np.where(dy < -1e-6, (-self.depth - oy) / dy, np.inf)
        floor_m = active & (tf < tc)
        wall_m = active & ~floor_m & (hy <= 0.0)
        # parede
        if wall_m.any():
            hx, hz = ox + dx * tc, oz + dz * tc
            th = np.arctan2(hz, hx)
            u = (th / (2 * math.pi)) * self.tw
            v = (self.ytop - hy) * self.PPM
            lv = np.interp(vblur * self.PPM, self.BLURS, np.arange(len(self.BLURS)))
            i0 = int(math.floor(lv))
            i1 = min(i0 + 1, len(self.BLURS) - 1)
            fr = lv - i0
            m = wall_m
            col = _bilinear(self.wall[i0], u[m], v[m])
            if fr > 0.01 and i1 != i0:
                col = col * (1 - fr) + _bilinear(self.wall[i1], u[m], v[m]) * fr
            lit = self.light(hy[m], warm, reach, cold)
            # borda: a pedra junto à boca apanha mais luz (aresta arredondada)
            rim = np.exp(-np.maximum(-hy[m], 0) / 0.12)[..., None] * 0.35
            out[m] = col * (lit + rim * (COLD * cold + WARM * warm))
            kind[m] = 1
            dist[m] = (tb + tc)[m]
            P[m] = np.stack([hx[m], hy[m], hz[m]], -1)
        if floor_m.any():
            m = floor_m
            fx = ox[m] + dx[m] * tf[m]
            fz = oz[m] + dz[m] * tf[m]
            iu = ((fx + 1.2 * R) * self.fppm).astype(np.int64) % self.floor.shape[1]
            iv = ((fz + 1.2 * R) * self.fppm).astype(np.int64) % self.floor.shape[0]
            col = self.floor[iv, iu]
            rr = np.hypot(fx, fz) / R
            lit = self.light(np.full(fx.shape, -self.depth, np.float32), warm, reach, cold)
            out[m] = col * lit * (1.0 - 0.45 * rr[..., None] ** 3)
            kind[m] = 2
            dist[m] = (tb + tf)[m]
            P[m] = np.stack([fx, np.full(fx.shape, -self.depth, np.float32), fz], -1)
        # chão de fora (só com a câmara acima da borda)
        gm = kind == 3
        if gm.any():
            q = P[gm]
            gh = self.ground.shape[0]
            col = _bilinear(self.ground, q[:, 0] * self.gppm, (q[:, 2] * self.gppm) % (gh - 1))
            rr = np.hypot(q[:, 0], q[:, 2])
            # terra batida mais escura numa coroa à volta da boca + manchas grandes
            ring = 1 - 0.35 * np.exp(-((rr - R - 0.9) / 0.9) ** 2)
            col = col * ring[:, None] * (0.85 + 0.3 * np.sin(q[:, 0] * 0.35 + 1) * np.sin(q[:, 2] * 0.27))[:, None]
            edge = np.exp(-(rr - R) / 0.06)[:, None] * 0.9
            lit = COLD * 0.45 * cold + WARM * 1.10 * max(warm, 0.0) + 0.02
            fade = np.exp(-dist[gm] / 30.0)[:, None]
            skyc = np.array((1.00, 0.70, 0.42), np.float32) * 0.42
            out[gm] = (col * lit * (1 + edge)) * fade + skyc * (1 - fade)
        # céu (raios que saem pela boca)
        sm = kind == 0
        if sm.any():
            out[sm] = self.sky(D[sm], warm, cold, gold) if sky is None else sky(D[sm])
        # bruma fria muito leve com a distância (dentro do poço)
        hz_ = np.clip(1 - np.exp(-dist / 55.0), 0, 0.5)[..., None]
        out = out * (1 - hz_) + hz_ * np.array((0.015, 0.02, 0.03), np.float32)
        self.last_kind, self.last_dist, self.last_P = kind, dist, P
        return out

    SUN_AZ, SUN_EL = 0.22, 0.075          # sol baixo, por trás da parede de +z (ligeiramente à direita)

    def _ridge(self, az, amp, base, seed, scale):
        """Altura (elevação) de uma cordilheira em função do azimute (soma de senos, periódica)."""
        rnd = np.random.default_rng(seed)
        h = np.zeros_like(az)
        for k in range(1, 9):
            f = k * scale
            h += rnd.uniform(0.3, 1.0) / k ** 1.1 * np.sin(az * f + rnd.uniform(0, 6.3))
        return base + amp * (h * 0.5 + 0.5)

    def sky(self, d, warm, cold, gold=0.0):
        """Céu: cinzento-azulado frio que passa a dourado de fim de tarde com `gold`; sol baixo, nuvens em
        faixas e duas cordilheiras em silhueta (a de trás mais clara, na bruma)."""
        el = np.clip(d[:, 1], -0.2, 1.0)
        az = np.arctan2(d[:, 0], d[:, 2])
        top = np.array((0.50, 0.55, 0.62), np.float32)
        hor = np.array((1.00, 0.70, 0.42), np.float32)
        k = np.clip(el / 0.6, 0, 1)[:, None] ** 0.6
        base = hor * (1 - k) + top * k
        gtop = np.array((0.62, 0.52, 0.50), np.float32)
        ghor = np.array((1.00, 0.62, 0.30), np.float32)
        gb = ghor * (1 - k) + gtop * k
        col = base * (1 - gold) + gb * gold
        # sol (disco + halo largo)
        da = np.arccos(np.clip(np.cos(el) * np.cos(self.SUN_EL) * np.cos(az - self.SUN_AZ)
                               + np.sin(el) * np.sin(self.SUN_EL), -1, 1))
        sun = (np.exp(-(da / 0.020) ** 2) * 2.5 + np.exp(-da / 0.10) * 0.55 + np.exp(-da / 0.45) * 0.25)
        col = col + np.array((1.0, 0.80, 0.52), np.float32) * (sun * (0.35 + 0.65 * gold))[:, None]
        # nuvens: faixas finas, mais densas perto do horizonte, iluminadas por baixo
        u = az * 3.0
        vv = 1.0 / np.maximum(el + 0.06, 0.02)
        n = (np.sin(u * 1.7 + vv * 0.9) * 0.5 + np.sin(u * 3.1 - vv * 0.45 + 1.3) * 0.3
             + np.sin(u * 7.3 + vv * 1.7 + 0.4) * 0.2)
        cl = np.clip((n - 0.25) * 2.2, 0, 1) * np.clip((el - 0.03) / 0.05, 0, 1) * np.clip(1 - (el - 0.15) / 0.5, 0, 1)
        ccol = np.array((1.0, 0.72, 0.50), np.float32) * (0.75 + 0.6 * gold) + np.array((0.2, 0.15, 0.2), np.float32)
        col = col * (1 - 0.55 * cl[:, None]) + ccol * 0.55 * cl[:, None]
        # cordilheiras
        far = self._ridge(az, 0.050, 0.010, 41, 3.0)
        near = self._ridge(az, 0.032, -0.004, 42, 5.0)
        hz = np.array((0.95, 0.62, 0.40), np.float32)
        mfar = el < far
        col[mfar] = col[mfar] * 0.35 + hz * 0.38
        mnear = el < near
        col[mnear] = np.array((0.30, 0.17, 0.12), np.float32) * (0.6 + 0.4 * gold)
        return col * (0.42 + 0.35 * gold)

    # -- utilidades de posição
    def wall_point(self, ang, y, inset=0.0):
        """Ponto na parede ao ângulo `ang` (rad, 0 = +x, pi/2 = +z), altura y; inset > 0 = para dentro."""
        r = self.R - inset
        return np.array((r * math.cos(ang), y, r * math.sin(ang)))

    def wall_frame(self, ang):
        """(normal para dentro, tangente para a direita de quem olha a parede, cima)."""
        n = np.array((-math.cos(ang), 0.0, -math.sin(ang)))
        t = np.array((math.sin(ang), 0.0, -math.cos(ang)))     # direita de quem está virado para a parede
        return n, t, np.array((0.0, 1.0, 0.0))


def upscale(img, W, H):
    h, w = img.shape[:2]
    if (w, h) == (W, H):
        return img
    if (2 * w, 2 * h) == (W, H):
        from lib.fx import _up2
        return _up2(img.astype(np.float32))
    from scipy.ndimage import zoom
    return zoom(img, (H / h, W / w, 1), order=1)


_DITHER = {}
_LUT = (np.clip(np.linspace(0, 1, 4096) ** (1 / 2.2), 0, 1) * 255).astype(np.float32)


def surface_from(img, W=1080, H=1920):
    """float (h, w, 3) linear -> ImageSurface ARGB32 W x H (gama 2.2 por tabela, dithering, aumento 2x)."""
    h, w = img.shape[:2]
    q = (np.clip(img, 0, 1) * 4095).astype(np.int32)
    g = _LUT[q]
    big = upscale(g, W, H)
    if (W, H) not in _DITHER:
        _DITHER[(W, H)] = np.random.default_rng(0).uniform(0, 1, (H, W, 1)).astype(np.float32)
    a = np.clip(big + _DITHER[(W, H)], 0, 255).astype(np.uint8)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, surf.get_stride() // 4, 4), np.uint8, surf.get_data())
    buf[:, :W, 2::-1] = a
    buf[:, :W, 3] = 255
    surf.mark_dirty()
    return surf


# ---------------------------------------------------------------- à volta da boca (cá em cima)
class RimProps:
    """Pedras, tufos de erva seca e uma árvore seca à volta da boca do poço, em contraluz do sol baixo
    (corpo escuro quente + aresta dourada do lado do sol). Só se desenham com a câmara acima da borda."""

    def __init__(self, R, seed=5, avoid_x=0.75):
        rnd = random.Random(seed)
        self.R = R
        self.rocks, self.tufts = [], []
        tries = 0
        while len(self.rocks) < 26 and tries < 2000:
            tries += 1
            a = rnd.uniform(0, 2 * math.pi)
            r = R + rnd.uniform(0.35, 7.5) ** 1.0
            x, z = r * math.cos(a), r * math.sin(a)
            size = rnd.uniform(0.10, 0.45) * (1 + 0.15 * (r - R))
            if abs(x) < avoid_x + size and z > 0 and r < R + 1.6:
                continue                     # não tapar o boneco nem as mãos na borda
            self.rocks.append(dict(x=x, z=z, s=size, sd=rnd.random() * 100, n=rnd.randint(7, 11)))
        tries = 0
        while len(self.tufts) < 70 and tries < 3000:
            tries += 1
            a = rnd.uniform(0, 2 * math.pi)
            r = R + rnd.uniform(0.15, 4.0) ** 1.3 * 0.6
            x, z = r * math.cos(a), r * math.sin(a)
            if abs(x) < avoid_x and z > 0 and r < R + 1.0:
                continue
            self.tufts.append(dict(x=x, z=z, h=rnd.uniform(0.14, 0.34), sd=rnd.random() * 100,
                                   k=rnd.randint(5, 9)))
        self.tree = (3.6, 7.2)

    def draw(self, ctx, cam, t, gold=1.0):
        a = float(np.clip((cam.pos[1] + 0.25) / 0.45, 0, 1))
        if a <= 0.01:
            return
        items = [(cam.depth(np.array((r["x"], 0.0, r["z"]))), "rock", r) for r in self.rocks]
        items += [(cam.depth(np.array((u["x"], 0.0, u["z"]))), "tuft", u) for u in self.tufts]
        items.append((cam.depth(np.array((self.tree[0], 0.0, self.tree[1]))), "tree", None))
        items.sort(key=lambda it: -it[0])
        rim = (1.0, 0.78, 0.45)
        for d, kind, o in items:
            if d < 0.3:
                continue
            if kind == "rock":
                self._rock(ctx, cam, o, a, rim, gold)
            elif kind == "tuft":
                self._tuft(ctx, cam, o, a, rim, t)
            else:
                self._tree(ctx, cam, a, rim)

    def _rock(self, ctx, cam, o, a, rim, gold):
        rnd = random.Random(o["sd"])
        c = np.array((o["x"], o["s"] * 0.15, o["z"]))
        cx, cy = cam.px(c)
        sc = cam.scale(c) * o["s"]
        if not (-sc - 50 < cx < cam.W + sc + 50 and -sc - 50 < cy < cam.H + sc + 50):
            return
        pts = []
        n = o["n"]
        for i in range(n):
            th = 2 * math.pi * i / n
            rr = sc * rnd.uniform(0.75, 1.1)
            y = math.sin(th) * rr * 0.95
            if y < 0:
                y *= 0.25                     # base achatada (assente no chão)
            pts.append((cx + math.cos(th) * rr * 1.15, cy - y))
        ctx.new_path()
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.close_path()
        g = cairo.LinearGradient(cx, cy - sc * 0.7, cx, cy + sc * 0.4)
        g.add_color_stop_rgba(0, 0.52, 0.38, 0.27, a)
        g.add_color_stop_rgba(1, 0.17, 0.12, 0.09, a)
        ctx.set_source(g)
        ctx.fill_preserve()
        ctx.set_line_width(max(1.0, sc * 0.05))
        ctx.set_source_rgba(0.03, 0.02, 0.02, 0.8 * a)
        ctx.stroke()
        # aresta de cima apanha o sol (contraluz)
        top = [p for p in pts if p[1] < cy - sc * 0.1]
        if len(top) >= 2:
            top.sort(key=lambda p: p[0])
            ctx.move_to(*top[0])
            for p in top[1:]:
                ctx.line_to(*p)
            ctx.set_line_width(max(1.2, sc * 0.07))
            ctx.set_source_rgba(*rim, 0.55 * a * (0.5 + 0.5 * gold))
            ctx.stroke()
        # sombra no chão
        ctx.save()
        ctx.translate(cx, cy + sc * 0.28)
        ctx.scale(1.0, 0.25)
        gg = cairo.RadialGradient(0, 0, 0, 0, 0, sc * 1.6)
        gg.add_color_stop_rgba(0, 0, 0, 0, 0.35 * a)
        gg.add_color_stop_rgba(1, 0, 0, 0, 0)
        ctx.set_source(gg)
        ctx.arc(0, 0, sc * 1.6, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()

    def _tuft(self, ctx, cam, o, a, rim, t):
        rnd = random.Random(o["sd"])
        b = np.array((o["x"], 0.0, o["z"]))
        bx, by = cam.px(b)
        sc = cam.scale(b)
        if not (-80 < bx < cam.W + 80 and -80 < by < cam.H + 80):
            return
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(o["k"]):
            lean = rnd.uniform(-0.5, 0.5) + 0.08 * math.sin(t * 1.6 + o["sd"] + i)
            h = o["h"] * rnd.uniform(0.6, 1.0) * sc
            x0 = bx + rnd.uniform(-0.04, 0.04) * sc
            ex, ey = x0 + math.sin(lean) * h, by - math.cos(lean) * h
            ctx.move_to(x0, by)
            ctx.curve_to(x0, by - h * 0.5, ex - math.sin(lean) * h * 0.2, ey + h * 0.2, ex, ey)
            ctx.set_line_width(max(0.8, 0.012 * sc))
            ctx.set_source_rgba(0.20, 0.13, 0.08, 0.95 * a)
            ctx.stroke_preserve()
            ctx.set_line_width(max(0.5, 0.005 * sc))
            ctx.set_source_rgba(*rim, 0.45 * a)
            ctx.stroke()

    def _tree(self, ctx, cam, a, rim):
        """Árvore seca em silhueta (ramos por recursão determinística)."""
        x, z = self.tree
        b = np.array((x, 0.0, z))
        if cam.depth(b) < 0.5:
            return
        rnd = random.Random(9)
        sc = cam.scale(b)
        bx, by = cam.px(b)

        def branch(px, py, ang, ln, w, lvl):
            ex, ey = px + math.sin(ang) * ln, py - math.cos(ang) * ln
            ctx.move_to(px, py)
            ctx.line_to(ex, ey)
            ctx.set_line_width(max(0.8, w))
            ctx.stroke()
            if lvl < 5:
                for dd in (-1, 1):
                    branch(ex, ey, ang + dd * rnd.uniform(0.25, 0.6), ln * rnd.uniform(0.62, 0.78), w * 0.62, lvl + 1)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(0.12, 0.07, 0.05, a)
        branch(bx, by, 0.08, 0.9 * sc, 0.09 * sc, 0)
