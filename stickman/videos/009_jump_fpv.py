"""Stickman #009 · "JUMP" em primeira pessoa (FPV), estilo NÉON.

O espectador É a personagem: está à beira de um telhado à noite, do outro lado (GAP 8 m) há um prédio com a
porta dourada "YOUR DREAM". Motivation (azul) incentiva, Fear (roxo) agarra-lhe o braço, Ego (azul elétrico)
lembra que há gente a ver; Motivation desiste e recuas. Discipline (dourado) aparece atrás: "RUN."
Drop (17,00 s): corres, saltas em câmara lenta sobre a cidade a pulsar, olhas para trás (Fear e Ego a ficar
pequenos), aterras a rolar, levantas-te e a porta abre-se numa explosão de luz:
"WOULD YOU RISK IT ALL / FOR YOUR DREAM?" e corte seco.

Cena 3D por código (lib/cam3d.py): telhados, fachadas com janelas, cidade em grelha 60 m abaixo, carros,
céu e skyline. Pulsação ao ritmo real da música (lib/beats.py). Sem áudio no ficheiro final.
Música: Stakillaz (music/stakillaz.mp3), drop no segundo 20,97 -> começar aos 3,97 s (drop aos 17,00 s).

    python3 stickman/videos/009_jump_fpv.py                  # -> out/jump_v1.mp4 + preview + folha
    python3 stickman/videos/009_jump_fpv.py --frames 0,9,17 --dump /tmp/f
"""
import argparse
import math
import multiprocessing as mp
import os
import random
import subprocess
import sys

import cairo
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.core import FONT, FPS, H, THIN, W, Writer, clamp, ensure_font, lerp, pchip, ramp, window  # noqa: E402
from lib.fx import add_glow_hq, add_grain  # noqa: E402
from lib import stick as S  # noqa: E402
from lib import neon  # noqa: E402
from lib.beats import BeatSync  # noqa: E402
from lib.cam3d import Cam, head_motion, shake, step_bob  # noqa: E402

S.set_scale(1.0)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VER = "jump_v5"
OUT = os.path.join(ROOT, "out", VER + ".mp4")
MUSIC = os.path.join(ROOT, "music", "stakillaz.mp3")
MUSIC_DROP, MUSIC_BPM = 20.97, 129.2
HANDLE = "@ThePsychArena"

DURATION = 30.0
NF = int(DURATION * FPS)
DROP = 17.0
P = 60.0 / MUSIC_BPM
T_TO = DROP + 2 * P          # 17,93 descolagem
T_LAND = DROP + 13 * P       # 23,04 aterragem
T_DOOR = DROP + 20 * P       # 26,29 porta abre
T_L1, T_L2 = T_DOOR + 0.15, DROP + 22 * P     # 26,44 e 27,22 (frase mais cedo, v3)

MOT = (0.30, 0.74, 1.0)      # Motivation azul
FEAR = (0.66, 0.30, 1.0)     # Fear roxo
EGO = (0.20, 0.40, 1.0)      # Ego azul elétrico
DISC = (1.0, 0.78, 0.28)     # Discipline dourado
GOLD = (1.0, 0.80, 0.34)
WHITE = (0.96, 0.97, 1.0)
EDGE_A = (0.45, 0.85, 1.0)
EDGE_B = (1.0, 0.36, 0.70)
GREY = (0.58, 0.60, 0.70)

STREET_Y = -60.0
SYNC = None                  # BeatSync (definido em main antes de criar os processos)


# ======================= cena 3D (fixa) =======================
WARM = (1.0, 0.80, 0.50)
COOL = (0.55, 0.80, 1.0)
_NORMAL = {"z0": (2, -1), "z1": (2, 1), "x0": (0, -1), "x1": (0, 1)}


class Box:
    """Prédio/caixa: faces escuras com janelas em grelha (2 grupos a piscar em batidas alternadas), aro néon,
    faixas néon verticais nos cantos, antena com luz vermelha. detail=True (prédios perto): janelas em 3D
    com caixilho, vidros apagados e linhas de cada andar."""

    def __init__(self, x0, x1, y0, y1, z0, z1, face=(0.028, 0.03, 0.045), top=(0.05, 0.05, 0.07),
                 edge=None, edge_a=0.5, rnd=None, win=1.0, kind="city", detail=False, strips=None, antenna=None,
                 floor_h=3.3, col_w=2.6):
        self.b = (x0, x1, y0, y1, z0, z1)
        self.face, self.top, self.edge, self.edge_a, self.kind = face, top, edge, edge_a, kind
        self.detail, self.strips, self.antenna = detail, strips, antenna
        self.floor_h, self.col_w = floor_h, col_w
        self.win = {}
        if rnd is not None and win > 0:
            self._windows(rnd, win)

    def _windows(self, r, dens):
        x0, x1, y0, y1, z0, z1 = self.b
        fh, cw = self.floor_h, self.col_w
        for face in ("z0", "z1", "x0", "x1"):
            wdt = (x1 - x0) if face[0] == "z" else (z1 - z0)
            cols = max(1, int(wdt / cw))
            rows = max(1, int((y1 - y0 - 1.2) / fh))
            pts, grp, warm, lit = [], [], [], []
            p_lit = clamp(0.38 * dens, 0.05, 0.85)
            for i in range(cols):
                u = (i + 0.5) / cols
                for j in range(rows):
                    on = r.random() < p_lit
                    if not on and not self.detail:
                        continue
                    y = y0 + 1.2 + (j + 0.55) * fh
                    if y > y1 - 0.8:
                        continue
                    if face == "z0":
                        p = (x0 + u * (x1 - x0), y, z0 - 0.04)
                    elif face == "z1":
                        p = (x0 + u * (x1 - x0), y, z1 + 0.04)
                    elif face == "x0":
                        p = (x0 - 0.04, y, z0 + u * (z1 - z0))
                    else:
                        p = (x1 + 0.04, y, z0 + u * (z1 - z0))
                    pts.append(p)
                    grp.append(r.random() < 0.5)
                    warm.append(r.random() < 0.65)
                    lit.append(on)
            if len(pts) > 220 and not self.detail:
                idx = sorted(r.sample(range(len(pts)), 220))
                pts, grp, warm, lit = ([a[k] for k in idx] for a in (pts, grp, warm, lit))
            if pts:
                self.win[face] = (np.array(pts), np.array(grp), np.array(warm), np.array(lit))

    def dist(self, c):
        x0, x1, y0, y1, z0, z1 = self.b
        dx = max(x0 - c[0], 0, c[0] - x1)
        dy = max(y0 - c[1], 0, c[1] - y1)
        dz = max(z0 - c[2], 0, c[2] - z1)
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    def faces(self, c):
        x0, x1, y0, y1, z0, z1 = self.b
        out = []
        if c[2] < z0:
            out.append(("z0", [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]))
        if c[2] > z1:
            out.append(("z1", [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]))
        if c[0] < x0:
            out.append(("x0", [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)]))
        if c[0] > x1:
            out.append(("x1", [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)]))
        return out

    def draw(self, ctx, gctx, cam, light, pulse, beat_i):
        x0, x1, y0, y1, z0, z1 = self.b
        c = cam.pos
        vis = self.faces(c)
        quads = []
        for name, q in vis:      # faces laterais um pouco mais escuras (dá volume)
            k = 1.0 if name[0] == "z" else 0.75
            quads.append((q, tuple(v * k for v in self.face)))
        if c[1] > y1:
            quads.append(([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], self.top))
        for quad, rgb in quads:
            if quad is quads[-1][0] and c[1] > y1:
                ctx.set_source_rgb(*rgb)
            else:              # degradê vertical: base mais escura (bruma da rua), topo com luz da cidade
                pa, pb = cam.pt((quad[0][0], y1, quad[0][2])), cam.pt((quad[0][0], y0, quad[0][2]))
                if pa and pb and abs(pb[1] - pa[1]) > 1:
                    lg = cairo.LinearGradient(0, pa[1], 0, pb[1])
                    lg.add_color_stop_rgb(0, *(min(1, v * 1.5) for v in rgb))
                    lg.add_color_stop_rgb(1, *(v * 0.5 for v in rgb))
                    ctx.set_source(lg)
                else:
                    ctx.set_source_rgb(*rgb)
            if cam.poly(ctx, quad):
                ctx.fill()
                occlude(gctx, cam, quad)
        on = beat_i % 2 == 0
        for name, quad in vis:
            if self.detail:
                self._ledges(ctx, cam, name, light)
            if name not in self.win:
                continue
            if self.detail:
                self._windows3d(ctx, gctx, cam, name, light, pulse, on)
            else:
                self._windows2d(ctx, gctx, cam, name, light, pulse, on)
        if self.strips is not None:
            corners = []
            for name, _ in vis:
                corners += {"z0": [(x0, z0), (x1, z0)], "z1": [(x0, z1), (x1, z1)],
                            "x0": [(x0, z0), (x0, z1)], "x1": [(x1, z0), (x1, z1)]}[name]
            for (cx_, cz_) in set(corners):
                for cc, wd, a in ((gctx, 7 + 4 * pulse, 0.75 * (0.6 + 0.4 * pulse)), (ctx, 2.2, 0.95)):
                    cc.set_source_rgba(*self.strips, clamp(a * light))
                    cc.set_line_width(wd)
                    if cam.line(cc, (cx_, y0 + 6, cz_), (cx_, y1, cz_)):
                        cc.stroke()
        if self.edge is not None:
            pts = [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
            for cc, wd, a in ((gctx, 5 + 3 * pulse, self.edge_a * (0.6 + 0.4 * pulse)), (ctx, 1.6, self.edge_a)):
                cc.set_source_rgba(*self.edge, clamp(a * light))
                cc.set_line_width(wd)
                if cam.polyline(cc, pts, closed=True):
                    cc.stroke()
        if self.antenna is not None:
            ax, az, ah = self.antenna
            ctx.set_source_rgba(0.35, 0.35, 0.42, 0.9)
            ctx.set_line_width(1.5)
            if cam.line(ctx, (ax, y1, az), (ax, y1 + ah, az)):
                ctx.stroke()
            p = cam.pt((ax, y1 + ah, az))
            if p:
                blink = 0.25 + 0.75 * (beat_i % 2 == (int(ax) % 2)) * (0.5 + 0.5 * pulse)
                rr = clamp(cam.f * 0.35 / p[2], 1.5, 14)
                gctx.set_source_rgba(1.0, 0.15, 0.15, blink * light)
                gctx.arc(p[0], p[1], rr * 3, 0, 2 * math.pi)
                gctx.fill()
                ctx.set_source_rgba(1.0, 0.35, 0.3, blink * light)
                ctx.arc(p[0], p[1], rr, 0, 2 * math.pi)
                ctx.fill()

    def _ledges(self, ctx, cam, name, light):
        x0, x1, y0, y1, z0, z1 = self.b
        if name[0] == "z":
            zz = z0 - 0.03 if name == "z0" else z1 + 0.03
            seg = lambda y: ((x0, y, zz), (x1, y, zz))
        else:
            xx = x0 - 0.03 if name == "x0" else x1 + 0.03
            seg = lambda y: ((xx, y, z0), (xx, y, z1))
        ctx.set_source_rgba(0.55, 0.55, 0.7, 0.16 * light)
        ctx.set_line_width(1.2)
        y = y0 + 1.2
        while y < y1 - 0.4:
            cam.line(ctx, *seg(y))
            y += self.floor_h
        ctx.stroke()
        ctx.set_source_rgba(0.8, 0.8, 0.95, 0.30 * light)    # cornija
        ctx.set_line_width(2.4)
        if cam.line(ctx, *seg(y1 - 0.35)):
            ctx.stroke()

    def _windows2d(self, ctx, gctx, cam, name, light, pulse, on):
        pts, grp, warm, lit = self.win[name]
        sx, sy, z, ok = cam.project(pts)
        ok &= (sx > -20) & (sx < W + 20) & (sy > -20) & (sy < H + 20)
        if not ok.any():
            return
        ax, sg = _NORMAL[name]
        d = pts - cam.pos
        fs = np.abs(d[:, ax]) / (np.linalg.norm(d, axis=1) + 1e-6)          # encurtamento da face
        zz = np.maximum(z, 0.1)
        ww = np.clip(cam.f * 1.0 / zz * (0.25 + 0.75 * fs), 0.8, 14)
        hh = np.clip(cam.f * 1.4 / zz, 1.0, 20)
        for g in (True, False):
            for wm in (True, False):
                m = ok & (grp == g) & (warm == wm)
                if not m.any():
                    continue
                a = light * (0.55 + (0.45 * pulse if g == on else 0.0))
                rgb = WARM if wm else COOL
                ctx.set_source_rgba(*rgb, clamp(a))
                for X, Y, w_, h_ in zip(sx[m], sy[m], ww[m], hh[m]):
                    ctx.rectangle(X - w_ / 2, Y - h_ / 2, w_, h_)
                ctx.fill()
                big = m & (hh > 5)
                if big.any():
                    gctx.set_source_rgba(*rgb, clamp(a) * 0.45)
                    for X, Y, w_, h_ in zip(sx[big], sy[big], ww[big], hh[big]):
                        gctx.rectangle(X - w_ * 0.7, Y - h_ * 0.7, w_ * 1.4, h_ * 1.4)
                    gctx.fill()

    def _windows3d(self, ctx, gctx, cam, name, light, pulse, on):
        pts, grp, warm, lit = self.win[name]
        sx, sy, z, ok = cam.project(pts)
        ok &= (sx > -200) & (sx < W + 200) & (sy > -200) & (sy < H + 200)
        hw, hh = 0.65, 0.85
        for i in np.nonzero(ok)[0]:
            x, y, zc = pts[i]
            if name[0] == "z":
                q = [(x - hw, y - hh, zc), (x + hw, y - hh, zc), (x + hw, y + hh, zc), (x - hw, y + hh, zc)]
            else:
                q = [(x, y - hh, zc - hw), (x, y - hh, zc + hw), (x, y + hh, zc + hw), (x, y + hh, zc - hw)]
            if lit[i]:
                rgb = WARM if warm[i] else COOL
                a = clamp(light * (0.6 + (0.4 * pulse if grp[i] == on else 0.0)))
                ctx.set_source_rgba(*rgb, a)
                if cam.poly(ctx, q):
                    ctx.fill()
                gctx.set_source_rgba(*rgb, a * 0.55)
                if cam.poly(gctx, q):
                    gctx.fill()
                ctx.set_source_rgba(0.02, 0.02, 0.03, 0.8)           # caixilho (cruz)
                ctx.set_line_width(1.4)
                d = cam.line(ctx, ((q[0][0] + q[1][0]) / 2, y - hh, (q[0][2] + q[1][2]) / 2),
                             ((q[0][0] + q[1][0]) / 2, y + hh, (q[0][2] + q[1][2]) / 2))
                d |= cam.line(ctx, (q[0][0], y + 0.2, q[0][2]), (q[1][0], y + 0.2, q[1][2]))
                if d:
                    ctx.stroke()
            else:
                ctx.set_source_rgba(0.08, 0.09, 0.14, 0.9)
                if cam.poly(ctx, q):
                    ctx.fill()
                ctx.set_source_rgba(0.35, 0.4, 0.6, 0.18 * light)      # reflexo no vidro
                ctx.set_line_width(1.0)
                if cam.line(ctx, q[0], q[2]):
                    ctx.stroke()


class Prism:
    """Prisma de n lados (depósito de água): faces com normais (só as viradas para a câmara), aros néon."""

    def __init__(self, cx, cz, r, y0, y1, n=10, face=(0.06, 0.055, 0.07), edge=(0.2, 0.9, 1.0), legs=None):
        self.cx, self.cz, self.r, self.y0, self.y1, self.n = cx, cz, r, y0, y1, n
        self.face, self.edge, self.legs = face, edge, legs
        self.b = (cx - r, cx + r, legs if legs is not None else y0, y1, cz - r, cz + r)

    dist = Box.dist

    def draw(self, ctx, gctx, cam, light, pulse, beat_i):
        c = cam.pos
        if self.legs is not None:
            ctx.set_source_rgba(0.4, 0.4, 0.5, 0.8)
            ctx.set_line_width(2)
            for a in (0.8, 2.4, 3.9, 5.5):
                x, z = self.cx + self.r * 0.8 * math.cos(a), self.cz + self.r * 0.8 * math.sin(a)
                cam.line(ctx, (x, self.legs, z), (x, self.y0, z))
            ctx.stroke()
        ring = [(self.cx + self.r * math.cos(2 * math.pi * i / self.n), self.cz + self.r * math.sin(2 * math.pi * i / self.n))
                for i in range(self.n)]
        for i in range(self.n):
            (ax, az), (bx, bz) = ring[i], ring[(i + 1) % self.n]
            mx, mz = (ax + bx) / 2, (az + bz) / 2
            if (c[0] - mx) * (mx - self.cx) + (c[2] - mz) * (mz - self.cz) <= 0:
                continue
            q = [(ax, self.y0, az), (bx, self.y0, bz), (bx, self.y1, bz), (ax, self.y1, az)]
            shade = 0.7 + 0.5 * max(0, math.cos(math.atan2(mz - self.cz, mx - self.cx) + 2.2))
            ctx.set_source_rgb(*(v * shade for v in self.face))
            if cam.poly(ctx, q):
                ctx.fill()
                occlude(gctx, cam, q)
        if c[1] > self.y1:
            q = [(x, self.y1, z) for x, z in ring]
            ctx.set_source_rgb(*(v * 1.3 for v in self.face))
            if cam.poly(ctx, q):
                ctx.fill()
                occlude(gctx, cam, q)
        for y, a in ((self.y1, 0.9), (self.y0 + (self.y1 - self.y0) * 0.5, 0.35), (self.y0, 0.5)):
            pts = [(x, y, z) for x, z in ring]
            for cc, wd, al in ((gctx, 5 + 3 * pulse, a * 0.7), (ctx, 1.6, a)):
                cc.set_source_rgba(*self.edge, al * light)
                cc.set_line_width(wd)
                if cam.polyline(cc, pts, closed=True):
                    cc.stroke()


class Fan(Box):
    """Unidade de ar condicionado no telhado: caixa com ventoinha (círculo néon a rodar no topo)."""

    def draw(self, ctx, gctx, cam, light, pulse, beat_i):
        super().draw(ctx, gctx, cam, light, pulse, beat_i)
        x0, x1, y0, y1, z0, z1 = self.b
        cx, cz, r = (x0 + x1) / 2, (z0 + z1) / 2, min(x1 - x0, z1 - z0) * 0.36
        if cam.pos[1] <= y1:
            return
        pts = [(cx + r * math.cos(a), y1 + 0.01, cz + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16)]
        ctx.set_source_rgba(0.6, 0.65, 0.75, 0.55 * light)
        ctx.set_line_width(1.5)
        cam.polyline(ctx, pts, closed=True)
        for k in range(3):
            a = SPIN[0] * 9 + k * 2.09
            cam.line(ctx, (cx, y1 + 0.01, cz), (cx + r * 0.9 * math.cos(a), y1 + 0.01, cz + r * 0.9 * math.sin(a)))
        ctx.stroke()


SPIN = [0.0]       # tempo atual (para as ventoinhas)


class RoofGrid:
    """Juntas do chão do telhado (dão textura e sensação de velocidade)."""

    def __init__(self, x0, x1, z0, z1, y, step=2.0, col=(0.5, 0.45, 0.65), a=0.16):
        self.x0, self.x1, self.z0, self.z1, self.y, self.step, self.col, self.a = x0, x1, z0, z1, y, step, col, a

    def draw(self, ctx, gctx, cam, light, pulse, beat_i):
        if cam.pos[1] <= self.y:
            return
        ctx.set_source_rgba(*self.col, self.a * light)
        ctx.set_line_width(1.1)
        x = self.x0 + self.step
        while x < self.x1 - 0.01:
            cam.line(ctx, (x, self.y + 0.005, self.z0), (x, self.y + 0.005, self.z1))
            x += self.step
        z = self.z0 + self.step
        while z < self.z1 - 0.01:
            cam.line(ctx, (self.x0, self.y + 0.005, z), (self.x1, self.y + 0.005, z))
            z += self.step
        ctx.stroke()


class Sign:
    """Letreiro néon vertical espetado na fachada da frente do prédio B (letras a acender à batida)."""

    def __init__(self, x, y0, y1, z, text="HOTEL", col=(1.0, 0.3, 0.6)):
        self.x, self.y0, self.y1, self.z, self.text, self.col = x, y0, y1, z, text, col

    def draw(self, ctx, gctx, cam, light, pulse, beat_i):
        if cam.pos[2] > self.z:
            return
        x, z = self.x, self.z
        bx = Box(x - 0.15, x + 0.15, self.y0, self.y1, z - 1.6, z, face=(0.05, 0.03, 0.06), top=(0.06, 0.04, 0.07))
        bx.draw(ctx, gctx, cam, light, pulse, beat_i)
        n = len(self.text)
        side = x - 0.17 if cam.pos[0] < x else x + 0.17
        for cc, wd, a in ((gctx, 7 + 4 * pulse, 0.8), (ctx, 2.0, 1.0)):
            cc.set_source_rgba(*self.col, a * light)
            cc.set_line_width(wd)
            if cam.polyline(cc, [(side, self.y0 + 0.2, z - 1.45), (side, self.y1 - 0.2, z - 1.45),
                                 (side, self.y1 - 0.2, z - 0.15), (side, self.y0 + 0.2, z - 0.15)], closed=True):
                cc.stroke()
        for i, ch in enumerate(self.text):
            y = self.y1 - (i + 0.6) * (self.y1 - self.y0) / n
            p = cam.pt((side, y, z - 0.8))
            if not p:
                continue
            size = clamp(cam.f * 1.1 / p[2], 2, 220)
            lit = 0.55 + 0.45 * ((beat_i + i) % n < n - 1) * (0.6 + 0.4 * pulse)
            neon._glow_text(ctx, gctx, ch, p[0], p[1] + size * 0.36, size, self.col, lit * light, 0, "center",
                            0.8, font=FONT, lite=0.45)


def occlude(gctx, cam, quad):
    """Apaga o brilho que ficou por trás de uma superfície opaca (senão as luzes 'atravessam' as paredes)."""
    gctx.save()
    gctx.set_operator(cairo.OPERATOR_DEST_OUT)
    gctx.set_source_rgba(0, 0, 0, 1)
    if cam.poly(gctx, quad):
        gctx.fill()
    gctx.restore()


def build_city(seed=5):
    r = random.Random(seed)
    boxes = []
    pal = [(0.2, 0.9, 1.0), (1.0, 0.3, 0.75), (0.65, 0.4, 1.0), (1.0, 0.65, 0.2), (0.3, 1.0, 0.6)]
    for gx in range(-7, 8):
        for gz in range(-6, 11):
            cx, cz = gx * 30.0, gz * 32.0
            if abs(cx) < 20 and -24 < cz < 40:
                continue
            far = math.hypot(cx, cz)
            for k in range(r.choice((1, 2))):
                w = r.uniform(9, 18)
                d = r.uniform(9, 18)
                ox = r.uniform(-5, 5) + (k * 9 - 4.5 if k else 0)
                oz = r.uniform(-5, 5)
                top = r.uniform(-48, -12) if far < 120 else r.uniform(-30, 25)
                if r.random() < 0.08:
                    top = r.uniform(-5, 20)
                col = r.choice(pal)
                X0, X1, Z0, Z1 = cx + ox - w / 2, cx + ox + w / 2, cz + oz - d / 2, cz + oz + d / 2
                tall = top > -28
                strips = col if (tall and r.random() < 0.45) else None
                ant = None
                if tall and r.random() < 0.4:
                    ant = (cx + ox, cz + oz, r.uniform(4, 9))
                boxes.append(Box(X0, X1, STREET_Y, top, Z0, Z1, edge=col, edge_a=r.uniform(0.3, 0.6), rnd=r,
                                 win=0.85 if far < 150 else 0.45, strips=strips,
                                 antenna=None if (tall and r.random() < 0.6) else ant))
                if tall and r.random() < 0.6:          # andar recuado por cima (silhueta mais rica)
                    s = r.uniform(0.2, 0.32)
                    h2 = r.uniform(5, 14)
                    boxes.append(Box(X0 + w * s, X1 - w * s, top, top + h2, Z0 + d * s, Z1 - d * s, edge=col,
                                     edge_a=0.6, rnd=r, win=0.6, antenna=ant))
    # vizinhos próximos do beco (mais baixos), para dar escala ao olhar para baixo
    for (x0, x1, z0, z1, top) in ((-22, -9, -16, -2, -14), (9, 21, -18, -3, -20), (-24, -10, 9, 22, -26),
                                  (10, 23, 10, 24, -9), (-20, -8, 30, 44, -18), (8, 20, 30, 42, -30)):
        col = r.choice(pal)
        boxes.append(Box(x0, x1, STREET_Y, top, z0, z1, edge=col, edge_a=0.55, rnd=r, win=1.1, strips=col))
        boxes.append(Fan(x0 + 2, x0 + 4, top, top + 1.2, z0 + 2, z0 + 3.6, face=(0.08, 0.08, 0.1),
                         top=(0.1, 0.1, 0.12), edge=(0.5, 0.55, 0.7), edge_a=0.3))
    A = Box(-6, 6, STREET_Y, 0.0, -14, 0.0, face=(0.04, 0.04, 0.058), top=(0.07, 0.07, 0.09),
            edge=EDGE_A, edge_a=0.95, rnd=r, win=1.4, kind="A", detail=True, strips=EDGE_A)
    B = Box(-7, 7, STREET_Y, -1.0, 8.0, 26, face=(0.05, 0.04, 0.065), top=(0.08, 0.07, 0.09),
            edge=None, rnd=r, win=1.5, kind="B", detail=True, strips=EDGE_B)
    boxes += [A, B]
    # telhado B: muro baixo à volta (aro rosa), juntas no chão, ar condicionado, depósito de água, antena,
    # letreiro na fachada; a casinha da porta é desenhada à parte (draw_door_unit)
    par = dict(face=(0.07, 0.06, 0.08), top=(0.12, 0.1, 0.13), edge=EDGE_B, edge_a=0.9)
    propsB = [RoofGrid(-6.7, 6.7, 8.3, 25.7, -1.0, col=(0.7, 0.45, 0.7), a=0.14),
              Box(-7, 7, -1.0, -0.5, 8.0, 8.3, **par), Box(-7, 7, -1.0, -0.5, 25.7, 26, **par),
              Box(-7, -6.7, -1.0, -0.5, 8.0, 26, **par), Box(6.7, 7, -1.0, -0.5, 8.0, 26, **par),
              Fan(-5.6, -3.9, -1.0, -0.05, 10.8, 12.0, face=(0.09, 0.09, 0.11), top=(0.12, 0.12, 0.14),
                  edge=(0.5, 0.6, 0.75), edge_a=0.4),
              Fan(-5.6, -3.9, -1.0, -0.05, 12.8, 14.0, face=(0.09, 0.09, 0.11), top=(0.12, 0.12, 0.14),
                  edge=(0.5, 0.6, 0.75), edge_a=0.4),
              Prism(4.4, 21.0, 1.2, 0.4, 3.0, legs=-1.0, edge=(0.25, 0.95, 0.95)),
              Box(5.2, 5.4, -1.0, -0.8, 23.6, 23.8, antenna=(5.3, 23.7, 8.0))]
    signB = Sign(-5.4, -15.0, -3.0, 8.0, "HOTEL", (1.0, 0.32, 0.62))
    A_props = [RoofGrid(-5.8, 5.8, -13.8, -0.2, 0.0, col=(0.45, 0.6, 0.8), a=0.12),
               Box(-1.5, 1.5, 0.0, 2.6, -13.6, -11.4, face=(0.06, 0.06, 0.08), top=(0.08, 0.08, 0.1),
                   edge=EDGE_A, edge_a=0.4),
               Fan(3.2, 4.8, 0.0, 0.9, -12.8, -11.6, face=(0.09, 0.09, 0.11), top=(0.12, 0.12, 0.14),
                   edge=(0.5, 0.6, 0.75), edge_a=0.4)]
    # skyline distante (anel), só silhuetas
    sky = []
    for i in range(160):
        a = 2 * math.pi * i / 160 + r.uniform(-0.01, 0.01)
        R = r.uniform(380, 520)
        sky.append((R * math.sin(a), R * math.cos(a), r.uniform(4, 16), r.uniform(-20, 70)))
    streets_x = [4.0] + [gz * 32.0 + 16 for gz in range(-6, 10) if gz * 32 + 16 not in (16.0,)]
    streets_z = [gx * 30.0 + 15 for gx in range(-7, 7)]
    lamps = []
    for z in streets_x:
        for x in np.arange(-210, 211, 9.0):
            lamps.append((x, STREET_Y + 0.3, z + (2.5 if int(x / 9) % 2 else -2.5)))
    for x in streets_z:
        for z in np.arange(-190, 330, 9.0):
            lamps.append((x + (2.5 if int(z / 9) % 2 else -2.5), STREET_Y + 0.3, z))
    cars = []
    for _ in range(260):
        if r.random() < 0.55:
            cars.append(("x", r.choice(streets_x), r.uniform(-210, 210), r.choice((-1, 1)) * r.uniform(8, 16)))
        else:
            cars.append(("z", r.choice(streets_z), r.uniform(-190, 330), r.choice((-1, 1)) * r.uniform(8, 16)))
    stars = [(r.uniform(0, 2 * math.pi), r.uniform(0.04, 0.9), r.uniform(0.6, 1.8), r.uniform(0, 6)) for _ in range(220)]
    crowd = [(-3.4, -8.2), (-2.2, -7.6), (-1.0, -8.4), (0.3, -7.8), (1.6, -8.3), (2.9, -7.7), (4.0, -8.5)]
    return dict(boxes=boxes, A=A, B=B, propsB=propsB, signB=signB, A_props=A_props, sky=sky, streets_x=streets_x,
                streets_z=streets_z, lamps=np.array(lamps), cars=cars, stars=stars, crowd=crowd)


SCENE = build_city()
DOOR_BOX = Box(-1.7, 1.7, -1.0, 1.7, 15.0, 18.0)


# ======================= câmara / corpo ao longo do tempo =======================
def _deg(keys):
    return pchip([(t, math.radians(v)) for t, v in keys])


YAW = _deg([(0, 0), (1.9, 0), (4.0, 0), (4.45, 56), (7.55, 52), (7.95, 2),
            (8.0, 0), (8.3, -52), (9.15, -46), (9.55, -6), (10.7, 0), (11.0, 0), (11.4, 56), (12.35, 52),
            (12.8, 150), (13.45, 152), (13.9, 54), (14.05, 56), (14.75, 50), (15.15, 0), (16.0, 0),
            (16.32, -164), (16.62, -166), (16.92, 0), (30, 0)])
PITCH = _deg([(0, -74), (0.95, -80), (1.12, -79), (1.85, -5), (4.0, -3), (4.45, -6), (7.6, -5), (8.0, -5),
              (9.15, -9), (9.55, -58), (10.6, -54), (11.05, -7), (12.35, -6), (12.8, -3), (13.45, -3),
              (13.9, -6), (14.6, -10), (15.9, -4), (16.32, -2), (16.62, -2), (16.92, -6), (17.7, -12),
              (18.6, -58), (20.7, -68), (21.9, -24), (22.65, -28), (T_LAND, -32),
              (23.25, -100), (23.6, -250), (24.0, -372), (24.25, -404), (25.4, -405), (26.1, -362), (30, -360)])
ROLL = _deg([(0, -7), (1.0, -3), (1.9, 0), (8.2, 0), (8.5, -3), (9.6, 2), (10.6, -2), (11.0, 0),
             (17.9, 0), (18.6, -5), (20.7, 4), (21.9, 0), (22.6, 0), (T_LAND, -5), (23.6, 8), (24.2, 0), (30, 0)])
LEAN = pchip([(0, 0.42), (1.0, 0.52), (1.9, 0.12), (9.15, 0.12), (9.55, 0.3), (10.6, 0.3), (11.05, 0.12),
              (30, 0.12)])
FOCAL = pchip([(0, 600), (1.05, 700), (1.9, 700), (14.6, 700), (15.9, 660), (16.95, 640), (17.0, 600),
               (17.9, 600), (18.8, 690), (23.0, 690), (30, 700)])
BZ_PRE = pchip([(0, 0.03), (1.0, 0.03), (1.9, -0.6), (14.65, -0.6), (15.9, -3.6), (16.95, -3.6)])
BZ_POST = pchip([(T_LAND, 9.4), (24.1, 11.0), (26.4, 11.2), (30, 12.9)])
EYE_POST = pchip([(T_LAND, 1.15), (23.3, 0.55), (23.7, 0.45), (24.1, 0.72), (24.55, 1.62), (30, 1.65)])
S0, S1 = 24.15, 26.15          # selfie: a câmara vira-se para ti ("THANK YOU, DISCIPLINE.")


def selfie_k(t):
    return ramp(t, S0, S0 + 0.35) * (1 - ramp(t, S1 - 0.3, S1))


STEPS_BACK = [14.75, 15.1, 15.45, 15.8]
STEPS_RUN = [DROP + k * P / 2 for k in range(4)]
STEPS_WALK = [26.45 + k * P for k in range(9)]
STEPS_UP = [1.35, 1.7]


def slowmo(t):
    u = clamp((t - T_TO) / (T_LAND - T_TO))
    return u + 0.62 * math.sin(2 * math.pi * u) / (2 * math.pi)


def body(t):
    """(bz, gy, eye_y): posição do corpo (z), chão por baixo, altura dos olhos no mundo."""
    if t < DROP:
        return BZ_PRE(t), 0.0, 1.65
    if t < T_TO:
        u = (t - DROP) / (T_TO - DROP)
        return lerp(-3.6, -0.1, u * (0.6 + 0.4 * u)), 0.0, 1.65
    if t < T_LAND:
        s = slowmo(t)
        eye = 1.65 + 2.4 * 4 * s * (1 - s) - 1.0 * s - 0.5 * s ** 6
        return -0.1 + 9.5 * s, lerp(0.0, -1.0, s), eye
    return BZ_POST(t), -1.0, -1.0 + EYE_POST(t)


def camera(t):
    bz, gy, eye = body(t)
    breath, rate = 1.0, 0.3
    if 14.4 < t < 17.0:
        breath, rate = 1.0 + 3.0 * window(t, 14.6, 16.9, 0.4), 0.3 + 0.9 * window(t, 14.6, 16.9, 0.4)
    if 24.0 < t < 26.3:
        breath, rate = 3.0, 1.0
    dy, dyaw, dp, droll = head_motion(t, breath, rate)
    sh = 0.0
    sh += 0.010 * window(t, 8.05, 11.0, 0.2) + 0.018 * window(t, 9.5, 10.6, 0.15)
    sh += 0.006 * window(t, 0.0, 1.7, 0.2)
    for tt, a in ((DROP, 0.03), (T_LAND, 0.05), (T_DOOR, 0.025)):
        if t >= tt:
            sh += a * math.exp(-(t - tt) / 0.22)
    if t > DROP:
        k = SYNC.beat_index(t)
        if 0 <= k < len(SYNC.beats):
            sh += 0.006 * math.exp(-(t - SYNC.beats[k]) / 0.08)
    s1, s2, s3 = shake(t, sh, 4)
    bob = step_bob(t, STEPS_BACK, 0.03, 0.2) + step_bob(t, STEPS_RUN, 0.07, 0.11) + \
        step_bob(t, STEPS_WALK, 0.035, 0.2) + step_bob(t, STEPS_UP, 0.02, 0.2)
    lean = LEAN(t) if t < T_LAND else 0.0
    pos = (0.02 * math.sin(t * 0.7), eye + dy + bob, bz + lean)
    yaw, pitch, roll = YAW(t) + dyaw + s1, PITCH(t) + dp + s2, ROLL(t) + droll + s3
    sf = selfie_k(t)
    if sf > 0:       # telemóvel virado para ti: câmara à frente, a olhar para trás (para o salto que fizeste)
        sp = (0.32 + 0.02 * math.sin(t * 3), eye + 0.12 + 0.01 * math.sin(t * 5), bz + 1.4)
        pos = tuple(lerp(a, b, sf) for a, b in zip(pos, sp))
        yaw = lerp(yaw, math.pi + 0.05 + dyaw, sf)
        pitch = lerp(pitch, math.radians(-366) + dp, sf)
        roll = lerp(roll, math.radians(5) + droll, sf)
    return dict(pos=pos, yaw=yaw, pitch=pitch, roll=roll, focal=FOCAL(t), bz=bz, gy=gy, eye=eye, sf=sf)


# ======================= desenho: céu, ruas, cidade =======================
def draw_sky(ctx, gctx, cam, light, pulse):
    hy = cam.horizon_y()
    top_y = min(hy, H * 3)
    if hy > -2000:
        lg = cairo.LinearGradient(0, hy - 1400, 0, hy)
        lg.add_color_stop_rgb(0, 0.006, 0.006, 0.02)
        lg.add_color_stop_rgb(0.75, 0.03, 0.02, 0.07)
        lg.add_color_stop_rgb(1, 0.11, 0.04, 0.15)
        ctx.set_source(lg)
        ctx.rectangle(-600, -600, W + 1200, top_y + 600)
        ctx.fill()
    # estrelas (direções fixas no céu)
    for az, el, s, ph in SCENE["stars"]:
        d = (math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))
        p = cam.pt((cam.pos[0] + d[0] * 1000, cam.pos[1] + d[1] * 1000, cam.pos[2] + d[2] * 1000))
        if p and -50 < p[0] < W + 50 and -50 < p[1] < H + 50:
            ctx.set_source_rgba(0.85, 0.88, 1.0, 0.35 + 0.25 * math.sin(ph + 0.8 * cam.pos[1]))
            ctx.arc(p[0], p[1], s, 0, 2 * math.pi)
            ctx.fill()
    # skyline distante
    for x, z, w, top in SCENE["sky"]:
        c = cam.pos
        n = math.hypot(x, z)
        tx, tz = -z / n * w, x / n * w
        quad = [(x - tx, STREET_Y, z - tz), (x + tx, STREET_Y, z + tz), (x + tx, top, z + tz), (x - tx, top, z - tz)]
        ctx.set_source_rgb(0.03, 0.025, 0.05)
        if cam.poly(ctx, quad):
            ctx.fill()
    # brilho no horizonte (respira com a batida)
    if -800 < hy < H + 800:
        lg = cairo.LinearGradient(0, hy - 260, 0, hy + 120)
        lg.add_color_stop_rgba(0, 0.6, 0.2, 0.8, 0)
        lg.add_color_stop_rgba(0.7, 0.6, 0.2, 0.8, (0.10 + 0.05 * pulse) * light)
        lg.add_color_stop_rgba(1, 0.6, 0.2, 0.8, 0)
        gctx.set_source(lg)
        gctx.rectangle(-600, hy - 260, W + 1200, 380)
        gctx.fill()


def draw_streets(ctx, gctx, cam, t, light, pulse, beat_i):
    sc = SCENE
    # asfalto escuro (plano da rua) com ruas um pouco mais claras
    ctx.set_source_rgb(0.012, 0.012, 0.02)
    if cam.poly(ctx, [(-600, STREET_Y, -600), (600, STREET_Y, -600), (600, STREET_Y, 700), (-600, STREET_Y, 700)]):
        ctx.fill()
    ctx.set_source_rgba(0.45, 0.35, 0.85, 0.40 * light)
    ctx.set_line_width(1.6)
    for z in sc["streets_x"]:
        for dz in (-3.5, 3.5):
            cam.line(ctx, (-215, STREET_Y, z + dz), (215, STREET_Y, z + dz))
    for x in sc["streets_z"]:
        for dx in (-3.5, 3.5):
            cam.line(ctx, (x + dx, STREET_Y, -195), (x + dx, STREET_Y, 335))
    ctx.stroke()
    # candeeiros (pulsam na batida)
    sx, sy, z, ok = cam.project(sc["lamps"])
    ok &= (sx > -10) & (sx < W + 10) & (sy > -10) & (sy < H + 10)
    if ok.any():
        s = np.clip(cam.f * 0.5 / np.maximum(z, 0.1), 1.0, 9)
        a = clamp(light * (0.45 + 0.5 * pulse))
        gctx.set_source_rgba(1.0, 0.75, 0.45, a * 0.9)
        for X, Y, r in zip(sx[ok], sy[ok], s[ok]):
            gctx.rectangle(X - r * 1.4, Y - r * 1.4, r * 2.8, r * 2.8)
        gctx.fill()
        ctx.set_source_rgba(1.0, 0.85, 0.6, a)
        for X, Y, r in zip(sx[ok], sy[ok], s[ok]):
            ctx.rectangle(X - r * 0.5, Y - r * 0.5, r, r)
        ctx.fill()
    # carros (faróis brancos num sentido, farolins vermelhos no outro)
    pts, cols = [], []
    for ax, lane, p0, v in sc["cars"]:
        if ax == "x":
            x = (p0 + v * t + 210) % 420 - 210
            pts.append((x, STREET_Y + 0.4, lane + (1.6 if v > 0 else -1.6)))
        else:
            zz = (p0 + v * t + 190) % 520 - 190
            pts.append((lane + (1.6 if v > 0 else -1.6), STREET_Y + 0.4, zz))
        cols.append(v > 0)
    pts, cols = np.array(pts), np.array(cols)
    sx, sy, z, ok = cam.project(pts)
    ok &= (sx > -10) & (sx < W + 10) & (sy > -10) & (sy < H + 10)
    for white in (True, False):
        m = ok & (cols == white)
        if not m.any():
            continue
        rgb = (0.95, 0.95, 1.0) if white else (1.0, 0.18, 0.2)
        r = np.clip(cam.f * 0.7 / np.maximum(z, 0.1), 1.2, 10)
        gctx.set_source_rgba(*rgb, 0.8 * light)
        for X, Y, rr in zip(sx[m], sy[m], r[m]):
            gctx.rectangle(X - rr * 1.5, Y - rr, rr * 3, rr * 2)
        gctx.fill()
        ctx.set_source_rgba(*rgb, 0.95 * light)
        for X, Y, rr in zip(sx[m], sy[m], r[m]):
            ctx.rectangle(X - rr * 0.8, Y - rr * 0.4, rr * 1.6, rr * 0.8)
        ctx.fill()


# ======================= bonecos no mundo =======================
def draw_char(ctx, gctx, cam, foot, pose, col, alpha=1.0, glow=0.9, tilt=0.0, name=None, tags=None):
    """Boneco 2D (pose em coordenadas locais, pés em (0,0), ~120 px de altura) posto no mundo em `foot`."""
    if alpha <= 0.01:
        return None
    bb = cam.billboard(foot, 1.78, 120.0)
    if bb is None:
        return None
    x, y, k, z = bb
    if k > 40 or not (-600 < x < W + 600):
        return None
    for c in (ctx, gctx):
        c.save()
        c.translate(x, y)
        c.rotate(tilt)
        c.scale(k, k)
    neon.figure(ctx, gctx, pose, col, glow=glow, alpha=alpha, width=2.4)
    for c in (ctx, gctx):
        c.restore()

    def to_scr(q):
        ca, sa = math.cos(tilt), math.sin(tilt)
        return x + k * (q[0] * ca - q[1] * sa), y + k * (q[0] * sa + q[1] * ca)

    info = dict(head=to_scr(pose["head"]), neck=to_scr(pose["neck"]), k=k, z=z, alpha=alpha, col=col)
    if name and tags is not None:
        hx, hy = to_scr((pose["head"][0], pose["head"][1] - 22))
        tags.append((name, hx, hy, col, alpha, k))
    return info


def mot_pose(t):
    hop = abs(math.sin(math.pi * (t - 4.0) / P)) if t > 4 else 0
    p = neon.front_stand(-14 * hop, 0, "up", t)
    return p


def fear_pose(t):
    p = neon.front_stand(0, 0, "down")
    if t > 17.5:      # a meio do salto: estica o braço para ti
        p = S.reach_arm(p, (30, -95), "R")
        p = S.reach_arm(p, (-30, -95), "L")
    return p


def ego_pose(t):
    p = neon.front_stand(0, 0, "down")
    if 11.0 < t < 14.2:
        p = S.reach_arm(p, (-60, -100), "L")      # aponta para trás de ti
    if t > 14.2:
        p = S.reach_arm(p, (-6, -60), "L")
        p = S.reach_arm(p, (6, -60), "R")         # braços cruzados
    return p


def disc_pose(t):
    p = neon.front_stand(0, 0, "down")
    if S0 + 0.2 < t < S1:
        p = neon.front_stand(0, 0, "up", t)          # acena-te do outro lado
    if 16.3 < t < 16.9:
        p = S.reach_arm(p, (40, -120), "R", ramp(t, 16.3, 16.45))   # aponta em frente
    return p


FEAR_POS = (-0.95, 0.0, -0.18)
EGO_POS = (1.3, 0.0, -0.1)
MOT_POS = (1.5, 0.0, -0.15)
DISC_POS = (0.2, 0.0, -5.9)


def draw_actors_A(ctx, gctx, cam, t, pulse, tags, info):
    """Personagens no telhado A, do mais longe para o mais perto."""
    items = []
    for i, (cx, cz) in enumerate(SCENE["crowd"]):
        a = 0.75 * ramp(t, 10.9, 11.6)
        items.append(((cx, 0, cz), lambda tt, i=i: neon.front_stand(0, 0, "down"), GREY, a, 0.4, 0, None, None))
    gD = window(t, 15.95, 40, 0.12)
    items.append((DISC_POS, disc_pose, DISC, gD, 0.9 + 0.5 * pulse, 0, "DISCIPLINE", "disc"))
    items.append((FEAR_POS, fear_pose, FEAR, ramp(t, 7.7, 8.0), 0.8 + 0.3 * pulse, 0, "FEAR", "fear"))
    ego_tilt = -0.16 * window(t, 11.0, 14.0, 0.3)
    items.append((EGO_POS, ego_pose, EGO, ramp(t, 10.7, 11.0), 0.8 + 0.3 * pulse, ego_tilt, "EGO", "ego"))
    am = ramp(t, 3.7, 4.0) * (1 - ramp(t, 14.4, 15.2))
    if 14.4 < t < 15.2:
        am *= 0.6 + 0.4 * (math.sin(t * 60) > -0.2)
    items.append((MOT_POS, mot_pose, MOT, am, 0.8 + 0.4 * pulse, 0, "MOTIVATION", "mot"))
    c = cam.pos
    items.sort(key=lambda it: -math.dist((it[0][0], 1, it[0][2]), (c[0], c[1], c[2])))
    for foot, pf, col, a, gl, tilt, name, key in items:
        r = draw_char(ctx, gctx, cam, foot, pf(t), col, a, gl, tilt, name, tags)
        if key and r:
            info[key] = r


def draw_door_unit(ctx, gctx, cam, t, light, pulse):
    """Casinha das escadas no telhado B com a porta dourada "YOUR DREAM"."""
    bx = Box(-1.7, 1.7, -1.0, 1.7, 15.0, 18.0, face=(0.05, 0.045, 0.06), top=(0.07, 0.065, 0.08),
             edge=GOLD, edge_a=0.5)
    bx.draw(ctx, gctx, cam, light, pulse, 0)
    if cam.pos[2] >= 15.0:
        return None
    op = ramp(t, T_DOOR, T_DOOR + 0.5)
    dz = 14.98
    hole = [(-0.62, -1.0, dz), (0.62, -1.0, dz), (0.62, 1.25, dz), (-0.62, 1.25, dz)]
    # interior: o "sonho" (céu dourado, sol, colinas) visto pela porta
    if op > 0:
        ctx.save()
        if cam.poly(ctx, hole):
            ctx.clip()
            p0, p1 = cam.pt((0, 1.25, dz)), cam.pt((0, -1.0, dz))
            pc = cam.pt((0, 0.1, dz))
            if p0 and p1 and pc:
                lg = cairo.LinearGradient(0, p0[1], 0, p1[1])
                lg.add_color_stop_rgb(0, 1.0, 0.78, 0.40)
                lg.add_color_stop_rgb(0.6, 1.0, 0.92, 0.72)
                lg.add_color_stop_rgb(1, 1.0, 0.85, 0.55)
                ctx.set_source(lg)
                ctx.paint()
                k = cam.scale_at(pc[2])
                ctx.set_source_rgba(1, 1, 0.95, 1)
                ctx.arc(pc[0], pc[1] + 0.2 * k, 0.22 * k, 0, 2 * math.pi)
                ctx.fill()
                ctx.set_source_rgba(0.75, 0.45, 0.22, 0.75)
                ctx.move_to(pc[0] - 2 * k, p1[1])
                for i in range(9):
                    xx = pc[0] - 2 * k + i * 0.5 * k
                    ctx.line_to(xx, pc[1] + (0.3 + 0.12 * math.sin(i * 1.7)) * k)
                ctx.line_to(pc[0] + 2.5 * k, p1[1])
                ctx.close_path()
                ctx.fill()
        ctx.restore()
    # folhas da porta a abrir para fora (dobradiças nas laterais)
    ang = op * 1.75
    for side in (-1, 1):
        hx = side * 0.62
        ex = hx - side * 0.62 * math.cos(ang)
        ez = dz - 0.62 * math.sin(ang)
        leaf = [(hx, -1.0, dz - 0.01), (ex, -1.0, ez - 0.01), (ex, 1.25, ez - 0.01), (hx, 1.25, dz - 0.01)]
        ctx.set_source_rgb(0.16, 0.11, 0.04)
        if cam.poly(ctx, leaf):
            ctx.fill()
        for cc, wd, a in ((gctx, 8 + 6 * pulse, 0.8), (ctx, 2.5, 1.0)):
            cc.set_source_rgba(*GOLD, a * light)
            cc.set_line_width(wd)
            if cam.polyline(cc, leaf, closed=True):
                cc.stroke()
    # aro da porta e frincha de luz
    for cc, wd, a in ((gctx, 14 + 10 * pulse, 0.9), (ctx, 3.5, 1.0)):
        cc.set_source_rgba(*GOLD, a * light)
        cc.set_line_width(wd)
        if cam.polyline(cc, [(-0.7, -1.0, dz), (-0.7, 1.33, dz), (0.7, 1.33, dz), (0.7, -1.0, dz)]):
            cc.stroke()
    # letreiro YOUR DREAM
    ps = cam.pt((0, 1.52, dz - 0.02))
    if ps:
        k = cam.scale_at(ps[2])
        size = 0.30 * k
        if 4 < size < 400:
            fade = 1 - 0.9 * ramp(t, T_DOOR, T_DOOR + 0.5)
            for cc, a in ((gctx, (0.9 + 0.1 * pulse) * fade), (ctx, fade)):
                neon._glow_text(cc, None, "YOUR DREAM", ps[0], ps[1] + size * 0.36, size, GOLD, a * light,
                                size * 0.08, "center", 0, font=FONT, lite=0.45 if cc is ctx else 0.0)
    # luz da porta no chão do telhado
    pc = cam.pt((0, -1.0, dz - 1.2))
    if pc:
        k = cam.scale_at(pc[2])
        a = (0.25 + 0.1 * pulse + 0.6 * op) * light
        rg = cairo.RadialGradient(pc[0], pc[1], 0, pc[0], pc[1], 2.2 * k)
        rg.add_color_stop_rgba(0, *GOLD, a)
        rg.add_color_stop_rgba(1, *GOLD, 0)
        gctx.set_source(rg)
        gctx.save()
        gctx.translate(pc[0], pc[1])
        gctx.scale(1, 0.35)
        gctx.translate(-pc[0], -pc[1])
        gctx.arc(pc[0], pc[1], 2.2 * k, 0, 2 * math.pi)
        gctx.fill()
        gctx.restore()
    return cam.pt((0, 0.1, dz))


def draw_gap_meter(ctx, gctx, cam, t, out):
    a = window(t, 1.95, 4.3, 0.25)
    if a <= 0:
        return
    grow = ramp(t, 1.95, 2.5)
    A, B = np.array((0, 0.03, 0.0)), np.array((0, -0.97, 8.0))
    E = A + (B - A) * grow
    n = 14
    for i in range(n):
        if i % 2:
            continue
        u0, u1 = i / n, (i + 1) / n
        if u0 > grow:
            break
        for cc, wd, al in ((gctx, 7, 0.8), (ctx, 2.5, 1.0)):
            cc.set_source_rgba(1, 1, 1, al * a)
            cc.set_line_width(wd)
            if cam.line(cc, A + (B - A) * u0, A + (B - A) * min(u1, grow)):
                cc.stroke()
    for P0 in (A, E):
        for cc, wd, al in ((gctx, 7, 0.8), (ctx, 2.5, 1.0)):
            cc.set_source_rgba(1, 1, 1, al * a)
            cc.set_line_width(wd)
            if cam.line(cc, P0 + (-0.5, 0, 0), P0 + (0.5, 0, 0)):
                cc.stroke()
    pm = cam.pt(tuple(A + (B - A) * 0.5 + (0, 0.25, 0)))
    if pm:
        out.append(("gap", pm[0], pm[1], a * ramp(t, 2.2, 2.5)))


# ======================= o teu corpo (pés, pernas, mãos) =======================
def feet(t, bz, gy, eye):
    """Posições dos pés [(x, y, z)] e se estão visíveis."""
    if T_TO <= t < T_LAND:          # no ar: pernas a correr no vazio
        ph = (t - T_TO) * 5.0
        out = []
        for side, off in ((-1, 0), (1, math.pi)):
            s = math.sin(ph + off)
            out.append((side * 0.16, eye - 1.45 + 0.18 * max(0, s), bz + 0.15 + 0.25 * s))
        return out
    if T_LAND <= t < 26.2:
        return []
    if DROP <= t < T_TO:
        ph = (t - DROP) / (P / 2) * math.pi
        out = []
        for side, off in ((-1, 0), (1, math.pi)):
            s = math.sin(ph + off)
            out.append((side * 0.15, gy + 0.22 * max(0, s), bz + 0.35 * math.cos(ph + off)))
        return out
    steps = STEPS_BACK if t < 17 else STEPS_WALK
    out = []
    for side in (-1, 1):
        z = bz + (0.03 if side < 0 else -0.03)
        lift = 0.0
        for k, s in enumerate(steps):
            if (k % 2 == 0) == (side < 0) and s - 0.2 < t < s:
                lift = 0.12 * math.sin(math.pi * (t - (s - 0.2)) / 0.2)
        out.append((side * 0.14, gy + lift, z))
    return out


SHOE = [(-0.10, 0.0), (-0.095, 0.03), (-0.07, 0.042), (0.0, 0.044), (0.08, 0.055), (0.14, 0.053),
        (0.175, 0.041), (0.192, 0.02), (0.197, 0.0)]


def _shoe_pts(x, y, z, side, scale=1.0, inset=0.0, v0=-1, v1=1):
    """Contorno de uma sapatilha vista de cima (v = para a frente), pés ligeiramente abertos para fora."""
    a = side * 0.14
    ca, sa = math.cos(a), math.sin(a)
    prof = [(v, max(0.0, hw - inset)) for v, hw in SHOE if v0 <= v <= v1]
    pts = [(hw, v) for v, hw in prof] + [(-hw, v) for v, hw in reversed(prof)]
    return [(x + (u * ca + v * sa) * scale, y, z + (-u * sa + v * ca) * scale) for u, v in pts]


def draw_body(ctx, gctx, cam, t, st, pulse):
    bz, gy, eye = st["bz"], st["gy"], st["eye"]
    col = WHITE
    glow = 0.7 + 0.3 * pulse
    for f in feet(t, bz, gy, eye):
        x, y, z = f
        side = 1 if x > 0 else -1
        hip = (x * 0.7, eye - 0.78, bz - 0.06)
        knee = (x * 1.15, y + 0.5, z + 0.16)
        ank = (x, y + 0.11, z - 0.04)
        sole = _shoe_pts(x, y + 0.01, z, side)
        upper = _shoe_pts(x, y + 0.075, z, side, 0.96, 0.012, -0.09, 0.17)
        ctx.set_source_rgba(0.04, 0.04, 0.06, 0.95)
        if cam.poly(ctx, sole):
            ctx.fill()
        # calças: canela como faixa escura com contorno néon
        for a_, b_, w0, w1 in ((knee, ank, 0.075, 0.06), (hip, knee, 0.09, 0.075)):
            q = [(a_[0] - w0, a_[1], a_[2]), (a_[0] + w0, a_[1], a_[2]), (b_[0] + w1, b_[1], b_[2]),
                 (b_[0] - w1, b_[1], b_[2])]
            ctx.set_source_rgba(0.03, 0.03, 0.045, 0.95)
            if cam.poly(ctx, q):
                ctx.fill()
            for cc, wd, rgba in ((gctx, 7, (*col, 0.45 * glow)), (ctx, 2.6, (*col, 0.9))):
                cc.set_source_rgba(*rgba)
                cc.set_line_width(wd)
                d = cam.line(cc, q[0], q[3])
                d |= cam.line(cc, q[1], q[2])
                if d:
                    cc.stroke()
        ctx.set_source_rgba(0.09, 0.09, 0.12, 1)
        if cam.poly(ctx, upper):
            ctx.fill()
        for cc, wd, rgba in ((ctx, 12, (0, 0, 0, 0.6)), (gctx, 9, (*col, 0.6 * glow)), (ctx, 4.0, (*col, 1.0)),
                             (ctx, 1.6, (1, 1, 1, 1))):
            cc.set_line_cap(cairo.LINE_CAP_ROUND)
            cc.set_line_join(cairo.LINE_JOIN_ROUND)
            cc.set_source_rgba(*rgba)
            cc.set_line_width(wd)
            if cam.polyline(cc, sole, closed=True):
                cc.stroke()
        # gáspea, atacadores e risca lateral
        ctx.set_source_rgba(*col, 0.75)
        ctx.set_line_width(1.6)
        cam.polyline(ctx, upper, closed=True)
        a = side * 0.14
        for k in range(4):
            v = 0.0 + k * 0.03
            u = 0.02
            cam.line(ctx, (x + (-u) * math.cos(a) + v * math.sin(a), y + 0.08, z + u * math.sin(a) + v * math.cos(a)),
                     (x + u * math.cos(a) + (v + 0.02) * math.sin(a), y + 0.08, z - u * math.sin(a) + (v + 0.02) * math.cos(a)))
        ctx.stroke()
        ctx.set_source_rgba(0.12, 0.12, 0.16, 1)                  # abertura do tornozelo
        op = [(x + 0.03 * math.cos(q_), y + 0.09, z - 0.055 + 0.035 * math.sin(q_)) for q_ in np.linspace(0, 6.28, 10)]
        if cam.poly(ctx, op):
            ctx.fill()


def draw_you_selfie(ctx, gctx, cam, t, st, pulse, info):
    """Tu, visto pela câmara do telemóvel: braço esticado para a câmara, a outra mão a acenar."""
    p = dict(neon.front_stand(0, 0, "down"))
    wave = math.sin(t * 9)
    nx, ny = p["neck"]
    p["elbL"] = (nx - 16, ny - 10)
    p["handL"] = (nx - 24 + 7 * wave, ny - 34)                     # acena
    a = ramp(st["sf"], 0.55, 0.8)
    if a <= 0:
        return
    r = draw_char(ctx, gctx, cam, (0.0, st["gy"], st["bz"]), p, WHITE, a, 0.8 + 0.4 * pulse)
    if r:
        info["you"] = r
        nx, ny = r["neck"]
        sh = (nx + 9 * r["k"], ny + 4 * r["k"])
        arm_2d(ctx, gctx, sh, (W + 80, H * 0.86), w=max(20, 2.4 * r["k"]), alpha=a, glow=0.6 + 0.4 * pulse)


def draw_torso(ctx, gctx, cam, st, pulse):
    """Tronco visto de cima (barriga/peito), a ligar as calças ao fundo do ecrã, como na capa."""
    bz, eye = st["bz"], st["eye"]
    hl, hr = cam.pt((-0.19, eye - 0.78, bz - 0.03)), cam.pt((0.19, eye - 0.78, bz - 0.03))
    if not hl or not hr or min(hl[1], hr[1]) > H - 30 or abs(hr[0] - hl[0]) > 900:
        return
    ctx.move_to(hl[0], hl[1])
    ctx.curve_to(hl[0] + 40, hl[1] - 30, hr[0] - 40, hr[1] - 30, hr[0], hr[1])
    ctx.curve_to(hr[0] + 120, hr[1] + 90, hr[0] + 230, max(hr[1] + 100, H - 120), hr[0] + 260, H + 40)
    ctx.line_to(hl[0] - 260, H + 40)
    ctx.curve_to(hl[0] - 230, max(hl[1] + 100, H - 120), hl[0] - 120, hl[1] + 90, hl[0], hl[1])
    ctx.close_path()
    _outline(ctx, gctx, 1.0, 0.6 + 0.4 * pulse)
    mx, my = (hl[0] + hr[0]) / 2, (hl[1] + hr[1]) / 2
    ctx.set_source_rgba(1, 1, 1, 0.5)                   # fecho do casaco
    ctx.set_line_width(2.5)
    ctx.move_to(mx, my - 10)
    ctx.line_to(mx, H + 40)
    ctx.stroke()


def depth_marker(ctx, cam, t):
    """Gancho: seta tracejada pelo meio do beco até à estrada, com "60 m" lá em baixo (como na capa)."""
    a = window(t, -1.0, 1.6, 0.15)
    p = cam.pt((0.0, STREET_Y, 4.0))
    if a <= 0 or not p:
        return
    x1, y1 = p[0], p[1]
    x0, y0 = x1, max(760, y1 - 300)
    grow = ramp(t, 0.0, 0.35)
    y1g = lerp(y0, y1, grow)
    for wd, rgba in ((16, (0, 0, 0, 0.7 * a)), (6, (1, 1, 1, 0.95 * a))):
        ctx.set_source_rgba(*rgba)
        ctx.set_line_width(wd)
        ctx.set_dash([26, 16])
        ctx.move_to(x0, y0)
        ctx.line_to(x1, y1g - 30)
        ctx.stroke()
        ctx.set_dash([])
        ctx.move_to(x1 - 34, y1g - 52)
        ctx.line_to(x1, y1g)
        ctx.line_to(x1 + 34, y1g - 52)
        ctx.stroke()
    label(ctx, "60 m", x1 + 6, y1g + 95, 86, WHITE, a * grow, 0.8)


def arm_2d(ctx, gctx, sh, hand, col=WHITE, w=30, alpha=1.0, glow=0.7, fist=True, dark=False):
    for c, wd, rgba in ((gctx, w * 1.5, (*col, glow * alpha)), (ctx, w + 14, (0, 0, 0, 0.85 * alpha)),
                        (ctx, w * 0.62, (*((0.02, 0.02, 0.03) if dark else col), alpha)),
                        (ctx, w * 0.24, (1, 1, 1, alpha * (0.4 if dark else 1.0)))):
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(*rgba)
        c.set_line_width(wd)
        c.move_to(*sh)
        c.line_to(*hand)
        c.stroke()
        if fist:
            c.arc(hand[0], hand[1], wd * 0.95, 0, 2 * math.pi)
            c.fill()
    if dark:       # contraluz: aro branco fino à volta do braço
        ctx.set_source_rgba(1, 0.95, 0.8, 0.9 * alpha)
        ctx.set_line_width(2.5)
        dx, dy = hand[0] - sh[0], hand[1] - sh[1]
        n = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / n * w * 0.45, dx / n * w * 0.45
        ctx.move_to(sh[0] + nx, sh[1] + ny)
        ctx.line_to(hand[0] + nx, hand[1] + ny)
        ctx.stroke()


def _outline(ctx, gctx, alpha=1.0, glow=0.6):
    """Preenche o caminho atual a escuro com contorno branco fino (mesmo estilo das calças e da capa)."""
    ctx.set_source_rgba(0.04, 0.04, 0.06, alpha)
    ctx.fill_preserve()
    path = ctx.copy_path()
    for wd, rgba in ((14, (1, 1, 1, 0.18 * alpha)), (4, (1, 1, 1, 0.95 * alpha))):
        ctx.set_source_rgba(*rgba)
        ctx.set_line_width(wd)
        ctx.stroke_preserve()
    ctx.new_path()
    gctx.new_path()
    gctx.append_path(path)
    gctx.set_source_rgba(1, 1, 1, 0.4 * glow * alpha)
    gctx.set_line_width(8)
    gctx.stroke()


def sleeve(ctx, gctx, pts, widths, alpha=1.0, glow=0.6):
    """Braço/dedo como faixa com espessura (manga escura), contorno branco fino."""
    if alpha <= 0.01:
        return
    left, right = [], []
    for i, (p, w) in enumerate(zip(pts, widths)):
        o = pts[i - 1] if i > 0 else p
        q = pts[i + 1] if i < len(pts) - 1 else p
        dx, dy = q[0] - o[0], q[1] - o[1]
        n = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / n * w / 2, dx / n * w / 2
        left.append((p[0] + nx, p[1] + ny))
        right.append((p[0] - nx, p[1] - ny))
    ctx.move_to(*left[0])
    for q in left[1:]:
        ctx.line_to(*q)
    e = pts[-1]
    a0 = math.atan2(left[-1][1] - e[1], left[-1][0] - e[0])
    ctx.arc_negative(e[0], e[1], widths[-1] / 2, a0, a0 - math.pi)     # ponta arredondada
    for q in reversed(right[:-1]):
        ctx.line_to(*q)
    ctx.close_path()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    _outline(ctx, gctx, alpha, glow)


def open_hand(ctx, gctx, p, side, alpha=1.0, glow=0.6, k=1.0, spread=0.0, up=-math.pi / 2):
    """Mão aberta (dedos afastados), no mesmo estilo das mangas."""
    x, y = p
    for f in range(5):
        a = up + side * (-0.9 + (0.38 + spread) * f)
        ln = (70 if f else 52) * k
        bx, by = x + 34 * k * math.cos(a), y + 34 * k * math.sin(a)
        sleeve(ctx, gctx, [(bx, by), (bx + ln * math.cos(a), by + ln * math.sin(a))], [26 * k, 21 * k], alpha, glow)
    ctx.arc(x, y, 48 * k, 0, 2 * math.pi)
    _outline(ctx, gctx, alpha, glow)


def fist(ctx, gctx, p, alpha=1.0, glow=0.6, k=1.0):
    ctx.arc(p[0], p[1], 50 * k, 0, 2 * math.pi)
    _outline(ctx, gctx, alpha, glow)
    ctx.set_source_rgba(1, 1, 1, 0.6 * alpha)            # nós dos dedos
    ctx.set_line_width(2.5)
    for d in (-1, 0, 1):
        ctx.move_to(p[0] + d * 18 * k, p[1] - 30 * k)
        ctx.line_to(p[0] + d * 18 * k, p[1] - 12 * k)
    ctx.stroke()


def draw_hands(ctx, gctx, cam, t, st, pulse, info):
    """Braços em primeira pessoa: mangas escuras com contorno branco fino (coerentes com as pernas e a capa)."""
    g = 0.6 + 0.4 * pulse
    if t < 1.9:          # equilíbrio à beira: braços abertos, mãos abertas (como na capa)
        off = 520 * ramp(t, 1.35, 1.9)
        wob = 18 * math.sin(t * 5)
        for side in (-1, 1):
            sh = (W / 2 + side * 470, H + 40 + off)
            el = (W / 2 + side * (500 + wob * side * 0.5), 1640 + off)
            wr = (W / 2 + side * (410 + wob), 1470 + off + 10 * math.sin(t * 6 + side))
            sleeve(ctx, gctx, [sh, el, wr], [120, 96, 72], glow=g)
            open_hand(ctx, gctx, wr, side, glow=g)
    if 8.0 <= t < 11.1:  # Fear agarra-te o braço esquerdo
        a = ramp(t, 8.0, 8.25) * (1 - ramp(t, 10.8, 11.1))
        hand = (360 + 10 * math.sin(t * 9), 1480)
        sh = (-80, H + 40)
        sleeve(ctx, gctx, [sh, hand], [120, 76], a, g)
        open_hand(ctx, gctx, hand, 1, a, g, 0.85, -0.06, up=-math.pi / 2 + 0.5)
        grip = (lerp(sh[0], hand[0], 0.62), lerp(sh[1], hand[1], 0.62))
        fi = info.get("fear")
        if fi:
            ns = fi["neck"]
            src = (ns[0] + 30 * fi["k"] / 6, ns[1] + 10)
            pull = ramp(t, 8.0, 8.3)
            gp = (lerp(src[0], grip[0], pull), lerp(src[1], grip[1], pull))
            arm_2d(ctx, gctx, src, gp, FEAR, w=26, alpha=a, glow=0.8 * g, fist=False)
            # mão roxa a apertar: palma + dedos a envolver o antebraço
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            for i in range(4):
                ang = -0.9 + i * 0.35
                for c, wd, rgba in ((gctx, 22, (*FEAR, 0.7 * a)), (ctx, 18, (0, 0, 0, 0.8 * a)),
                                    (ctx, 9, (*FEAR, a)), (ctx, 3, (1, 0.9, 1, a))):
                    c.set_line_width(wd)
                    c.set_source_rgba(*rgba)
                    c.arc(gp[0] + 4, gp[1] + i * 13 - 20, 46, ang - 0.2, ang + 2.3)
                    c.stroke()
            for c, rgba in ((ctx, (0, 0, 0, 0.9 * a)), (ctx, (*FEAR, a))):
                c.set_source_rgba(*rgba)
                c.arc(gp[0] - 18, gp[1], 26 if rgba[0] == 0 else 20, 0, 2 * math.pi)
                c.fill()
    if DROP <= t < T_TO + 0.15:   # corrida: braços a bombear no tempo, punhos fechados
        ph = (t - DROP) / (P / 2) * math.pi
        for side, off in ((-1, 0), (1, math.pi)):
            s_ = math.sin(ph + off)
            hand = (W / 2 + side * (300 - 60 * s_), H - 160 - 360 * max(0.0, s_))
            sh = (W / 2 + side * 520, H + 80)
            el = ((sh[0] + hand[0]) / 2 + side * 70, (sh[1] + hand[1]) / 2 + 40)
            sleeve(ctx, gctx, [sh, el, hand], [130, 104, 80], glow=g)
            fist(ctx, gctx, hand, glow=g)
    if T_TO <= t < T_LAND:        # no ar: braços abertos, mãos abertas a tremer ao vento
        u = ramp(t, T_TO, T_TO + 0.4) * (1 - ramp(t, T_LAND - 0.3, T_LAND))
        for side in (-1, 1):
            sl = 40 * math.sin(t * 2.1 + side * 1.3)
            fl = 9 * math.sin(t * 23 + side) + 6 * math.sin(t * 31)
            sh = (W / 2 + side * 600, H + 120)
            elb = (W / 2 + side * (640 + 0.4 * sl), lerp(H + 140, 1560 + 0.5 * sl, u))
            hand = (W / 2 + side * (500 + sl + fl), lerp(H + 160, 1270 - sl + fl, u))
            sleeve(ctx, gctx, [sh, elb, hand], [120, 96, 72], glow=g)
            open_hand(ctx, gctx, hand, side, glow=g, spread=0.04 * math.sin(t * 19))
    if 26.6 < t:                  # estende a mão para a luz (silhueta escura contra a luz)
        u = ramp(t, 26.6, 28.0)
        hand = (lerp(1000, 690, u), lerp(H + 100, 1430, u))
        sh = (W + 80, H + 120)
        el = ((sh[0] + hand[0]) / 2 + 40, (sh[1] + hand[1]) / 2 + 60)
        sleeve(ctx, gctx, [sh, el, hand], [130, 104, 78], glow=0.2)
        open_hand(ctx, gctx, hand, -1, glow=0.2, k=1.05, up=-math.pi / 2 - 0.35)


def draw_hands_3d(ctx, gctx, cam, t, st, pulse):
    """Mãos a tocar no chão ao aterrar/rolar e de joelhos."""
    a = window(t, T_LAND - 0.05, 23.45, 0.06) + window(t, 24.05, 24.35, 0.08)
    if a <= 0:
        return
    bz, gy, eye = st["bz"], st["gy"], st["eye"]
    zc = bz + (0.55 if t < 24 else 0.45)
    for side in (-1, 1):
        palm = (side * 0.26, gy + 0.01, zc)
        sh = (side * 0.22, eye - 0.25, bz + 0.05)
        pts = [(palm[0] + 0.07 * math.cos(q), gy + 0.01, palm[2] + 0.08 * math.sin(q)) for q in np.linspace(0, 6.28, 12)]
        for cc, wd, rgba in ((ctx, 22, (0, 0, 0, 0.8 * a)), (gctx, 14, (*WHITE, 0.6 * a)),
                             (ctx, 7, (*WHITE, a)), (ctx, 2.5, (1, 1, 1, a))):
            cc.set_line_cap(cairo.LINE_CAP_ROUND)
            cc.set_source_rgba(*rgba)
            cc.set_line_width(wd)
            d = cam.line(cc, sh, palm)
            d |= cam.polyline(cc, pts, closed=True)
            for f in range(4):
                fa = -0.6 + f * 0.4
                d |= cam.line(cc, (palm[0] + 0.05 * math.sin(fa), gy + 0.01, palm[2] + 0.06),
                              (palm[0] + 0.13 * math.sin(fa), gy + 0.01, palm[2] + 0.17))
            if d:
                cc.stroke()
    # pó e onda de choque no chão ao aterrar
    if T_LAND <= t < T_LAND + 0.6:
        u = (t - T_LAND) / 0.6
        ring = [(1.6 * u * math.cos(q), gy + 0.02, bz + 0.6 + 1.6 * u * math.sin(q)) for q in np.linspace(0, 6.28, 28)]
        for cc, wd, al in ((gctx, 12, 0.8), (ctx, 3, 1.0)):
            cc.set_source_rgba(*EDGE_B, al * (1 - u))
            cc.set_line_width(wd)
            if cam.polyline(cc, ring, closed=True):
                cc.stroke()


# ======================= efeitos no ecrã =======================
def speed_lines(ctx, gctx, t, cx, cy, strength, seed=3, col=WHITE):
    if strength <= 0:
        return
    r = random.Random(seed)
    for _ in range(60):
        a = r.uniform(0, 2 * math.pi)
        rr = (r.random() + t * r.uniform(1.6, 2.6)) % 1.0
        r0 = 220 + rr * rr * 1200
        L = r.uniform(80, 260) * (0.5 + rr)
        al = strength * clamp(rr * 3) * (1 - rr) * 0.8
        dx, dy = math.cos(a), math.sin(a)
        for c, wd, k in ((gctx, 6, al), (ctx, 1.8, al * 0.8)):
            c.set_source_rgba(*col, k)
            c.set_line_width(wd)
            c.move_to(cx + dx * r0, cy + dy * r0)
            c.line_to(cx + dx * (r0 + L), cy + dy * (r0 + L))
            c.stroke()


def beat_sparks(ctx, gctx, t, cx, cy, strength):
    """Partículas em cada batida (depois do drop)."""
    if strength <= 0 or t < DROP:
        return
    k = SYNC.beat_index(t)
    for j in (k, k - 1):
        if j < 0 or j >= len(SYNC.beats):
            continue
        age = t - SYNC.beats[j]
        if not 0 <= age < 0.7:
            continue
        r = random.Random(1000 + j)
        pal = (EDGE_A, EDGE_B, GOLD, MOT)
        for _ in range(26):
            a = r.uniform(0, 2 * math.pi)
            v = r.uniform(500, 1100)
            d = 260 + v * age
            x, y = cx + math.cos(a) * d, cy + math.sin(a) * d + 300 * age * age
            col = r.choice(pal)
            al = strength * (1 - age / 0.7)
            s = r.uniform(2, 5)
            gctx.set_source_rgba(*col, al)
            gctx.arc(x, y, s * 2.5, 0, 2 * math.pi)
            gctx.fill()
            ctx.set_source_rgba(*col, al)
            ctx.arc(x, y, s, 0, 2 * math.pi)
            ctx.fill()


def wind(ctx, t, strength, seed=11):
    if strength <= 0:
        return
    r = random.Random(seed)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for _ in range(26):
        y0 = r.uniform(200, 1800)
        v = r.uniform(900, 1700)
        x = (r.uniform(0, 1600) + v * t) % 1700 - 300
        L = r.uniform(80, 240)
        ctx.set_source_rgba(0.85, 0.9, 1.0, strength * r.uniform(0.05, 0.16))
        ctx.set_line_width(r.uniform(1, 2.5))
        ctx.move_to(x, y0)
        ctx.line_to(x + L, y0 + L * 0.12)
        ctx.stroke()


def vignette(ctx, k):
    rg = cairo.RadialGradient(W / 2, H / 2, 380, W / 2, H / 2, 1150)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0)
    rg.add_color_stop_rgba(1, 0, 0, 0, clamp(k))
    ctx.set_source(rg)
    ctx.paint()


# ======================= texto (desenhado depois do zoom, fixo) =======================
def _text_path(ctx, txt, x, y, size, spacing, font=FONT, italic=False):
    ctx.select_font_face(font, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_NORMAL if font == THIN else cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    w = sum(ctx.text_extents(ch).x_advance + spacing for ch in txt) - spacing
    cx = x - w / 2
    ctx.new_path()
    for ch in txt:
        ctx.move_to(cx, y)
        ctx.text_path(ch)
        cx += ctx.text_extents(ch).x_advance + spacing
    return w


def label(ctx, txt, x, y, size, col, alpha=1.0, glow=0.6, font=FONT, italic=False, spacing=None, scale=1.0,
          jitter=0.0, seed=0, rot=0.0, lite=0.35):
    """Texto centrado com contorno escuro, halo na cor e núcleo claro (lê-se sobre qualquer fundo)."""
    if alpha <= 0.01:
        return
    sp = size * 0.03 if spacing is None else spacing
    ctx.save()
    if jitter:
        r = random.Random(seed)
        ctx.translate(r.uniform(-jitter, jitter), r.uniform(-jitter, jitter))
    ctx.translate(x, y)
    if rot:
        ctx.translate(0, -size * 0.35)
        ctx.rotate(rot)
        ctx.translate(0, size * 0.35)
    ctx.scale(scale, scale)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for wd, a in ((size * 0.42, 0.10 * glow), (size * 0.22, 0.22 * glow)):
        _text_path(ctx, txt, 0, 0, size, sp, font, italic)
        ctx.set_source_rgba(*col, a * alpha)
        ctx.set_line_width(wd)
        ctx.stroke()
    _text_path(ctx, txt, 0, 0, size, sp, font, italic)
    ctx.set_source_rgba(0, 0, 0, 0.85 * alpha)
    ctx.set_line_width(max(4, size * 0.11))
    ctx.stroke_preserve()
    lite = tuple(c + (1 - c) * lite for c in col)
    ctx.set_source_rgba(*lite, alpha)
    ctx.fill()
    ctx.restore()


RED = (1.0, 0.10, 0.10)


def warning(ctx, x, y, size, col, alpha, rot=0.0):
    """Triângulo de aviso com "!" (emergência), a abanar com o texto."""
    if alpha <= 0.01:
        return
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    h = size
    ctx.move_to(0, -h * 0.6)
    ctx.line_to(h * 0.62, h * 0.48)
    ctx.line_to(-h * 0.62, h * 0.48)
    ctx.close_path()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for wd, rgba in ((size * 0.45, (*col, 0.12 * alpha)), (size * 0.25, (*col, 0.25 * alpha)),
                     (size * 0.16, (0, 0, 0, 0.85 * alpha)), (size * 0.09, (*col, alpha))):
        ctx.set_source_rgba(*rgba)
        ctx.set_line_width(wd)
        ctx.stroke_preserve()
    ctx.new_path()
    ctx.set_source_rgba(1, 0.85, 0.85, alpha)
    ctx.rectangle(-h * 0.055, -h * 0.25, h * 0.11, h * 0.42)
    ctx.fill()
    ctx.arc(0, h * 0.32, h * 0.07, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def popk(t, t0, dur=0.25):
    u = clamp((t - t0) / dur)
    if u >= 1:
        return 1.0
    return max(0.0, 1 + 2.4 * (u - 1) ** 3 + 3.4 * (u - 1) ** 2)


def speech_pos(info, key, dy=-150, default=(W / 2, 700)):
    fi = info.get(key)
    if not fi:
        return default
    hx, hy = fi["head"]
    return clamp(hx, 250, 740), clamp(hy + dy, 380, 1420)


def draw_overlays(ctx, t, pulse, info, marks, tags):
    for name, hx, hy, col, a, k in tags:
        if -50 < hx < W + 50 and 300 < hy < 1560 and a > 0.2:
            label(ctx, name, clamp(hx, 120, 880), hy, 24, col, a * 0.95, 0.5, font=THIN, spacing=4)
    # gancho
    a = window(t, -1.0, 1.65, 0.12)
    if a > 0:      # alarme: vermelho, a tocar como um telefone (abanões rápidos em rajadas) e a piscar
        burst = (t % 0.6) / 0.6
        ring = math.sin(2 * math.pi * 11 * t) * (0.16 * (1 - burst) if burst < 0.7 else 0.0)
        blink = 0.75 + 0.25 * (math.sin(2 * math.pi * 3.3 * t) > 0)
        sc = 1 + 0.06 * math.exp(-burst * 6)
        warning(ctx, W / 2, 400, 70, RED, a * blink, ring * 0.8)
        label(ctx, "DON'T LOOK DOWN.", W / 2, 560, 100, RED, a * blink, 1.0, rot=ring, scale=sc, lite=0.12)
    for name, x, y, a in marks:
        if name == "gap":
            label(ctx, "GAP: 8 m", clamp(x, 200, 760), clamp(y, 380, 1450), 64, WHITE, a, 0.8)
    # falas
    lines = [("mot", "YOU GOT THIS!", 4.45, 7.7, MOT, 0, 66), ("mot", "JUMP!", 5.2, 7.7, MOT, 80, 90),
             ("fear", "YOU'LL FALL.", 8.3, 10.95, FEAR, 0, 84),
             ("ego", "PEOPLE ARE WATCHING.", 11.4, 13.95, EGO, 0, 58),
             ("ego", "DON'T LOOK STUPID.", 12.2, 13.95, EGO, 72, 58)]
    for key, txt, t0, t1, col, off, size in lines:
        a = window(t, t0, t1, 0.15)
        if a <= 0:
            continue
        x, y = speech_pos(info, key, -170)
        if key == "ego" and 12.6 < t < 13.6:      # câmara virada para trás: fala fixa no topo
            x, y = W / 2 - 40, 470
        sh = 3 if key == "fear" else 0
        label(ctx, txt, x, y + off, size * (1 + 0.03 * pulse), col, a, 0.8, scale=popk(t, t0),
              jitter=sh, seed=int(t * 30))
    a = window(t, 14.15, 15.4, 0.2)
    x, y = speech_pos(info, "mot", -170)
    label(ctx, "...maybe tomorrow", x, y, 54, MOT, a * 0.9, 0.5, font=THIN, italic=True, spacing=1.5)
    a = window(t, S0 + 0.45, S1 - 0.05, 0.12)
    label(ctx, "THANK YOU,", W / 2 - 40, 450, 84 * (1 + 0.03 * pulse), WHITE, a, 0.7, scale=popk(t, S0 + 0.45))
    label(ctx, "DISCIPLINE.", W / 2 - 40, 610, 96 * (1 + 0.03 * pulse), DISC, a * ramp(t, S0 + 0.75, S0 + 0.8),
          0.9, scale=popk(t, S0 + 0.75))
    a = window(t, 16.33, 16.98, 0.04)
    x, y = speech_pos(info, "disc", -120, (W / 2 - 40, 760))
    label(ctx, "RUN.", x, y, 150 * (1 + 0.04 * pulse), DISC, a, 1.0, scale=popk(t, 16.33, 0.18))


def final_phrase(ctx, t, pulse):
    for i, (t0, parts, y) in enumerate(((T_L1, [("WOULD YOU RISK IT ALL", (0.10, 0.06, 0.03))], 1090),
                                        (T_L2, [("FOR YOUR ", (0.10, 0.06, 0.03)), ("DREAM?", (0.85, 0.42, 0.0))], 1210))):
        if t < t0:
            continue
        age = t - t0
        sc = popk(t, t0, 0.3) * (1 + 0.025 * (t - t0)) * (1 + 0.02 * pulse)
        ctx.save()
        ctx.translate(W / 2, y)
        ctx.scale(sc, sc)
        neon.phrase_line(ctx, parts, 0, 0, 80, clamp(age / 0.15))
        ctx.restore()


# ======================= frame =======================
def render_frame(t, surf, glow, final, sheet=None):
    pulse_raw = SYNC.pulse(t)
    post = t >= DROP
    pk = (0.55 + 0.45 * ramp(t, DROP - 0.1, DROP)) * (0.75 if 14.4 < t < 16.95 else 1.0)
    pulse = pulse_raw * pk
    beat_i = max(0, SYNC.beat_index(t))
    SPIN[0] = t
    st = camera(t)
    cam = Cam(focal=st["focal"])
    cam.set(st["pos"], st["yaw"], st["pitch"], st["roll"], focal=st["focal"])
    quiet = window(t, 14.5, 16.95, 0.4)
    light = (0.85 - 0.4 * quiet) * (1.0 + 0.15 * post)

    ctx, gctx = cairo.Context(surf), cairo.Context(glow)
    ctx.set_source_rgb(0.006, 0.006, 0.012)
    ctx.paint()
    gctx.set_operator(cairo.OPERATOR_CLEAR)
    gctx.paint()
    gctx.set_operator(cairo.OPERATOR_OVER)
    tags, info, marks = [], {}, []
    door_scr = None
    with cam.rolled(ctx, gctx):
        draw_sky(ctx, gctx, cam, light, pulse)
        draw_streets(ctx, gctx, cam, t, light, pulse, beat_i)
        c = cam.pos
        boxes = sorted(SCENE["boxes"], key=lambda b: -b.dist(c))
        for b in boxes:
            b.draw(ctx, gctx, cam, light * (1.0 if b.kind == "city" else 1.1), pulse, beat_i)
            if b.kind == "B":
                SCENE["signB"].draw(ctx, gctx, cam, light, pulse, beat_i)
                props = SCENE["propsB"][:1] + sorted(SCENE["propsB"][1:] + [DOOR_BOX],
                                                     key=lambda q: -q.dist(c))
                for q in props:
                    if q is DOOR_BOX:
                        door_scr = draw_door_unit(ctx, gctx, cam, t, light, pulse)
                    else:
                        q.draw(ctx, gctx, cam, light, pulse, beat_i)
            if b.kind == "A":
                for q in SCENE["A_props"]:
                    q.draw(ctx, gctx, cam, light, pulse, beat_i)
                draw_gap_meter(ctx, gctx, cam, t, marks)
                draw_actors_A(ctx, gctx, cam, t, pulse, tags, info)
        if st["sf"] > 0.02:
            draw_you_selfie(ctx, gctx, cam, t, st, pulse, info)
        draw_hands_3d(ctx, gctx, cam, t, st, pulse)
        if st["sf"] < 0.05:
            draw_body(ctx, gctx, cam, t, st, pulse)
            if feet(t, st["bz"], st["gy"], st["eye"]):
                draw_torso(ctx, gctx, cam, st, pulse)
        if t < 1.7:
            depth_marker(ctx, cam, t)
    # efeitos de ecrã (sem roll)
    run = window(t, DROP, T_TO + 0.9, 0.08)
    speed_lines(ctx, gctx, t, W / 2, H / 2 - 60, run * (0.6 + 0.4 * pulse))
    beat_sparks(ctx, gctx, t, W / 2, H / 2, 0.9 * (1 - ramp(t, 28.5, 29.5)))
    wind(ctx, t, 1.0 - ramp(t, 1.4, 2.2) + 0.6 * window(t, T_TO, T_LAND, 0.4))
    draw_hands(ctx, gctx, cam, t, st, pulse, info)
    # explosão de luz da porta
    op = ramp(t, T_DOOR - 0.05, T_DOOR + 0.6)
    if op > 0 and door_scr:
        dx, dy = door_scr[0], door_scr[1]
        neon.god_rays(ctx, gctx, dx, dy, op * (0.55 + 0.35 * pulse), t, GOLD, n=22, length=1700, seed=4)
        R = 300 + 1300 * op + 100 * (t - T_DOOR)
        rg = cairo.RadialGradient(dx, dy, 0, dx, dy, R)
        rg.add_color_stop_rgba(0, 1.0, 0.95, 0.82, 0.82 * op)
        rg.add_color_stop_rgba(0.35, 1.0, 0.85, 0.55, 0.5 * op)
        rg.add_color_stop_rgba(1, 1.0, 0.75, 0.35, 0)
        ctx.set_source(rg)
        ctx.paint()
    vignette(ctx, 0.55 + 0.3 * quiet + 0.15 * window(t, 8.0, 11.0) - 0.4 * op)
    ha = window(t, -1.0, 1.75, 0.2)
    if ha > 0:           # gancho: cantos vermelhos de perigo (como na capa), a respirar com o alarme
        k_ = 0.5 + 0.12 * math.sin(2 * math.pi * 3.3 * t)
        rg = cairo.RadialGradient(W / 2, H * 0.55, 420, W / 2, H * 0.55, 1250)
        rg.add_color_stop_rgba(0, 0.6, 0, 0, 0)
        rg.add_color_stop_rgba(1, 0.55, 0.0, 0.02, k_ * ha)
        ctx.set_source(rg)
        ctx.paint()
    add_glow_hq(surf, glow, gain=0.95 + (0.35 if not post else 0.75) * pulse, seed=int(t * FPS))

    # composição: zoom-murro na batida (+ forte depois do drop)
    z = 1 + (0.012 if not post else 0.028) * pulse_raw
    fctx = cairo.Context(final)
    fctx.set_source_rgb(0, 0, 0)
    fctx.paint()
    fctx.save()
    fctx.translate(W / 2, H * 0.48)
    fctx.scale(z, z)
    fctx.translate(-W / 2, -H * 0.48)
    fctx.set_source_surface(surf, 0, 0)
    fctx.paint()
    fctx.restore()
    # flashes curtos e moderados
    fl = 0.0
    for tt, a in ((DROP, 0.42), (T_LAND, 0.28), (T_DOOR, 0.5), (15.95, 0.18)):
        if t >= tt:
            fl += a * math.exp(-(t - tt) / 0.12)
    if post and t < T_DOOR:
        fl += 0.05 * pulse_raw
    if fl > 0.005:
        fctx.set_source_rgba(1.0, 0.96, 0.88, clamp(fl))
        fctx.paint()
    draw_overlays(fctx, t, pulse, info, marks, tags)
    final_phrase(fctx, t, pulse)
    from lib.core import draw_text
    draw_text(fctx, HANDLE, 34, 262, 22, (0.9, 0.9, 0.95, 0.6), 1.5)
    add_grain(final, 3.0, seed=int(t * FPS))


def render_range(args):
    a, b, path, dump, sheet_frames = args
    ensure_font()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    glow = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    final = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    writer = Writer(path, silent_audio=False, crf=16) if path else None
    out = {}
    for f in range(a, b):
        t = f / FPS
        render_frame(t, surf, glow, final)
        if writer:
            writer.write(final)
        if dump:
            os.makedirs(dump, exist_ok=True)
            final.write_to_png(os.path.join(dump, f"t{t:05.2f}.png"))
        if f in sheet_frames:
            p = os.path.join(ROOT, "out", f"_{VER}_f{f:03d}.png")
            final.write_to_png(p)
            out[sheet_frames[f]] = p
        if (f - a) % 60 == 0:
            print(f"  frame {f} ({t:.1f}s)", flush=True)
    if writer:
        writer.close()
    return out


def make_sheet(imgs, path):
    from PIL import Image, ImageDraw, ImageFont
    keys = sorted(imgs)
    tw, th = 270, 480
    sheet = Image.new("RGB", (tw * len(keys) + 10 * (len(keys) + 1), th + 60), (20, 20, 20))
    font = ImageFont.truetype(os.path.expanduser("~/.fonts/Oswald-Bold.ttf"), 30)
    d = ImageDraw.Draw(sheet)
    for j, k in enumerate(keys):
        im = Image.open(imgs[k]).convert("RGB").resize((tw, th), Image.LANCZOS)
        x = 10 + j * (tw + 10)
        sheet.paste(im, (x, 50))
        d.text((x + 4, 8), f"{k:g} s", fill=(230, 230, 230), font=font)
        os.remove(imgs[k])
    sheet.save(path)
    print("folha:", path)


def main():
    global SYNC
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="só estes tempos (s), separados por vírgula")
    ap.add_argument("--dump", help="pasta para gravar os frames em PNG")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--sheet", default=os.path.join(ROOT, "out", VER + "_frames.png"))
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    args = ap.parse_args()
    ensure_font()
    SYNC = BeatSync.from_audio(MUSIC, DROP, duration=DURATION + 1, bpm=MUSIC_BPM, music_drop=MUSIC_DROP)
    print(f"música: BPM {SYNC.bpm}, drop detetado no segundo {SYNC.info['drop']} (usado {MUSIC_DROP}) "
          f"-> começar no segundo {SYNC.offset:.2f}; drop do vídeo aos {DROP:.2f} s")

    if args.frames:
        fr = [int(round(float(s) * FPS)) for s in args.frames.split(",")]
        surf, glow, final = (cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H) for _ in range(3))
        d = args.dump or os.path.join(ROOT, "out", "_frames")
        os.makedirs(d, exist_ok=True)
        for f in fr:
            render_frame(f / FPS, surf, glow, final)
            final.write_to_png(os.path.join(d, f"t{f / FPS:05.2f}.png"))
        print("frames em", d)
        return

    sheet_t = [0, 3, 9, 15, 17, 21, 25, 29]
    sheet_f = {int(round(s * FPS)): s for s in sheet_t}
    n = args.jobs
    bounds = [round(i * NF / n) for i in range(n + 1)]
    tmp = os.path.join(ROOT, "out", "_seg")
    os.makedirs(tmp, exist_ok=True)
    jobs = [(bounds[i], bounds[i + 1], os.path.join(tmp, f"seg{i}.mp4"), args.dump,
             {f: s for f, s in sheet_f.items() if bounds[i] <= f < bounds[i + 1]}) for i in range(n)]
    with mp.get_context("fork").Pool(n) as pool:
        res = pool.map(render_range, jobs)
    imgs = {}
    for r in res:
        imgs.update(r)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as fh:
        for j in jobs:
            fh.write(f"file '{os.path.abspath(j[2])}'\n")
    # junta, recomprime com grão (x264 slow, crf 21, tune grain) e põe faixa silenciosa
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "25", "-tune", "grain", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", args.out], check=True)
    print("vídeo:", args.out)
    prev = args.out.replace(".mp4", "_preview_musica.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", args.out, "-ss", f"{SYNC.offset:.3f}",
                    "-i", MUSIC, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", prev], check=True)
    print("pré-visualização com música:", prev)
    for j in jobs:
        os.remove(j[2])
    os.remove(lst)
    if imgs:
        make_sheet(imgs, args.sheet)


if __name__ == "__main__":
    main()
