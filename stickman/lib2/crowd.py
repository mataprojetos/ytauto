"""Multidões grandes baratas (#026 blindfold): milhares de bonecos 3D iguais em sincronia, desenhados como sprites.

Ideia: a multidão marcha em sincronia, por isso num frame todos têm a MESMA pose local. Desenha-se essa pose uma vez
por "molde" (um ângulo de visão x um nível de nevoeiro x uma cor) numa superfície pequena e cola-se escalada em cada
boneco (cairo, ~30 µs cada). Os bonecos perto da câmara (grandes no ecrã) desenham-se a sério com `blindfold.draw_person`.

    cr = Crowd(cam, fog_col, fog_near, fog_far)
    cr.add(J_local, yaw, offsets, band=Band(...), body=GREY, white_k=array)   # vários grupos
    cr.draw(ctx, t, full_px=150)                                              # de trás para a frente

- moldes por "balde" de ângulo (direção câmara -> boneco, 5 baldes no ecrã) e por nível de nevoeiro (8 níveis);
- `white_k` (0..1 por boneco): bonecos libertados ficam brancos (e sem venda); valores intermédios = mistura dos dois.
"""
import copy
import math

import cairo
import numpy as np

from . import r3d, topdown as td, blindfold as BF

GREY = (0.47, 0.48, 0.57)
GREY_F = (0.40, 0.41, 0.49)
WHITE = (0.975, 0.975, 0.97)
WHITE_F = (0.85, 0.85, 0.87)
LINE = (0.05, 0.05, 0.07)


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


class Crowd:
    def __init__(self, cam, fog_col=(0.11, 0.11, 0.14), fog_near=6.0, fog_far=60.0, fog_max=0.92, tpl_px=170,
                 nbuck=5, nfog=8):
        self.cam = cam
        self.fog_col, self.fog_near, self.fog_far, self.fog_max = fog_col, fog_near, fog_far, fog_max
        self.tpl_px, self.nbuck, self.nfog = tpl_px, nbuck, nfog
        self.groups = []
        self.cache = {}

    def fog(self, d):
        k = (d - self.fog_near) / max(1e-6, self.fog_far - self.fog_near)
        k = max(0.0, min(1.0, k))
        return self.fog_max * (1 - (1 - k) ** 1.6)

    def add(self, J_local, yaw, offsets, band=None, white_k=None, body=GREY, far=GREY_F, extra=None):
        """J_local: esqueleto com a bacia na origem (pose local, virado para +z); yaw: rumo de todos;
        offsets: (N, 3) posições no mundo; white_k: (N,) 0 = cinzento com venda, 1 = branco sem venda."""
        offsets = np.asarray(offsets, float)
        J = td.transform(J_local, yaw, np.zeros(3))
        wk = np.zeros(len(offsets)) if white_k is None else np.asarray(white_k, float)
        self.groups.append(dict(J=J, yaw=yaw, off=offsets, band=band, wk=wk, body=body, far=far, extra=extra))

    # ------------------------------------------------------------ moldes
    def _template(self, gi, buck, fl, white, anchor_world):
        key = (gi, buck, fl, white)
        if key in self.cache:
            return self.cache[key]
        g = self.groups[gi]
        cam = self.cam
        Jw = {k: (p + anchor_world if k not in td.DIR_KEYS and k != "hf" else p) for k, p in g["J"].items()}
        pel = Jw["pel"]
        d = cam.pos - pel
        dist = float(np.linalg.norm(d))
        dist_t = cam.focal * 2.1 / self.tpl_px
        tc = copy.copy(cam)
        tc.pos = pel + d / dist * dist_t
        tc.cx, tc.cy = 0.0, 0.0
        ax, ay = tc.px(pel)
        S = int(self.tpl_px * 1.5)
        tc.cx, tc.cy = S / 2 - ax, S / 2 - ay + self.tpl_px * 0.05
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
        c = cairo.Context(surf)
        fogk = (fl + 0.5) / self.nfog * self.fog_max if fl >= 0 else 0.0
        if white:
            body, far, band = WHITE, WHITE_F, None
        else:
            body, far, band = g["body"], g["far"], g["band"]
        body, far = mix(body, self.fog_col, fogk), mix(far, self.fog_col, fogk)
        line = mix(LINE, self.fog_col, fogk * 0.85)
        if band is not None:
            band = copy.copy(band)
            band.col = mix(band.col, self.fog_col, fogk * 0.8)
        BF.draw_person(c, tc, Jw, body=body, far=far, line=line, band=band, t=self.t, lw=0.016)
        sc_t = tc.scale(pel)
        out = (surf, sc_t, tc.px(pel))
        self.cache[key] = out
        return out

    def draw(self, ctx, t, full_px=150.0, near_cb=None, skip=None, xlim=(-200, 1280), ylim=(-300, 2300), extra=()):
        """Desenha tudo de trás para a frente. Bonecos com altura no ecrã > full_px: desenho completo.
        near_cb(ctx, gi, i, J, wk, fog): opcional, para o script desenhar ele próprio um boneco perto.
        extra: lista de (profundidade, função(ctx)) desenhadas na ordem certa no meio da multidão."""
        self.t = t
        self.cache = {}
        cam = self.cam
        items = []
        for gi, g in enumerate(self.groups):
            off = g["off"]
            if len(off) == 0:
                continue
            pel_l = g["J"]["pel"]
            P = off + pel_l
            rel = P - cam.pos
            dep = rel @ cam.f
            ok = dep > 0.3
            xs = cam.cx + cam.focal * (rel @ cam.r) / np.maximum(dep, 0.05)
            ys = cam.cy - cam.focal * (rel @ cam.u) / np.maximum(dep, 0.05)
            sc = cam.focal / np.maximum(dep, 0.05)
            hpx = sc * 1.9
            ok &= (xs > xlim[0] - hpx) & (xs < xlim[1] + hpx) & (ys > ylim[0] - hpx) & (ys < ylim[1] + hpx)
            ok &= hpx > 1.2
            # baldes de ângulo pela posição no ecrã
            bx = np.clip(((xs / cam.W) * self.nbuck).astype(int), 0, self.nbuck - 1) * 10 + \
                np.clip(((ys / cam.H) * 3).astype(int), 0, 2)
            fogv = np.array([self.fog(d) for d in dep]) if len(dep) < 50 else \
                self.fog_max * (1 - (1 - np.clip((dep - self.fog_near) / (self.fog_far - self.fog_near), 0, 1)) ** 1.6)
            fl = np.clip((fogv / self.fog_max * self.nfog).astype(int), 0, self.nfog - 1)
            for i in np.nonzero(ok)[0]:
                if skip is not None and skip(gi, i):
                    continue
                items.append((dep[i], gi, i, xs[i], ys[i], sc[i], hpx[i], bx[i], fl[i], fogv[i]))
        for d, fn in extra:
            items.append((d, -1, fn))
        items.sort(key=lambda it: -it[0])
        for it in items:
            if it[1] == -1:
                it[2](ctx)
                continue
            dep, gi, i, x, y, sc, hpx, bk, fl, fv = it
            g = self.groups[gi]
            wk = g["wk"][i]
            if hpx > full_px:
                J = {k: (p + g["off"][i] if k not in td.DIR_KEYS and k != "hf" else p) for k, p in g["J"].items()}
                if near_cb is not None and near_cb(ctx, gi, i, J, wk, fv):
                    continue
                self.draw_full(ctx, J, wk, g, fv, t)
                continue
            # moldes: âncora = o primeiro boneco deste balde (ângulo parecido)
            for white, a in ((False, 1 - wk), (True, wk)):
                if a <= 0.01:
                    continue
                key_anchor = g["off"][i]
                surf, sc_t, apx = self._template(gi, bk, fl, white, key_anchor)
                k = sc / sc_t
                ctx.save()
                ctx.translate(x, y)
                ctx.scale(k, k)
                ctx.set_source_surface(surf, -apx[0], -apx[1])
                ctx.get_source().set_filter(cairo.FILTER_GOOD)
                ctx.paint_with_alpha(min(1.0, a * 1.0))
                ctx.restore()

    def draw_full(self, ctx, J, wk, g, fv, t, band_override=None):
        fogk = fv
        if wk >= 0.5:
            body, far = WHITE, WHITE_F
        else:
            body, far = g["body"], g["far"]
        if 0 < wk < 1:
            kk = min(1.0, wk * 1.0)
            body = mix(g["body"], WHITE, kk)
            far = mix(g["far"], WHITE_F, kk)
        band = band_override if band_override is not None else (g["band"] if wk < 0.5 else None)
        body, far = mix(body, self.fog_col, fogk), mix(far, self.fog_col, fogk)
        line = mix(LINE, self.fog_col, fogk * 0.85)
        if band is not None and fogk > 0:
            band = copy.copy(band)
            band.col = mix(band.col, self.fog_col, fogk * 0.8)
        BF.draw_person(ctx, self.cam, J, body=body, far=far, line=line, band=band, t=t)
