"""LF002 · School vs Self-taught (vídeo longo 16:9): render por capítulo.

    python3 lf002.py --cap 1 --sb                  # storyboard do capítulo (folha out/capNN_storyboard.png)
    python3 lf002.py --cap 0,1 --sb                # vários capítulos numa só folha
    python3 lf002.py --cap 1 --frames 3.2,10       # frames soltos (tempo local do capítulo)
    python3 lf002.py --cap 1 --strip 3,5[,passo]   # tira de frames seguidos
    python3 lf002.py --cap 1 --check [a,b]         # mede saltos das articulações e pés fora do alvo
    python3 lf002.py --cap 1 [--test a,b]          # vídeo do capítulo com voz, legendas e ambiente (out/capNN_v1.mp4)
"""
import argparse
import importlib
import math
import os
import subprocess

import cairo
import numpy as np

import lf_core as C

CAP_AT = {0: 0.0, 1: 13.0}          # início de cada capítulo no vídeo completo (para os tempos da folha)


def chapter(n):
    return importlib.import_module(f"cap{n:02d}")


class Render:
    def __init__(self, n):
        self.n = n
        self.m = chapter(n)
        self.vo = C.load_vo(n) if self.m.VO_AT is not None else dict(lines=[])

    def shot_at(self, t):
        for a, b, fn, _ in self.m.SHOTS:
            if a <= t < b:
                return fn
        return self.m.SHOTS[-1][2]

    def __call__(self, t, subs=True):
        C.CUR_T[0] = t
        surf = self.shot_at(t)(t)
        ctx = cairo.Context(surf)
        over = getattr(self.m, "overlay", None)
        if over:
            over(ctx, t)
        if subs and self.m.VO_AT is not None:
            C.subtitle(ctx, C.subs_at(self.vo, t - self.m.VO_AT))
        return surf


def render_range(args):
    n, a, b, path = args
    R = Render(n)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
                          "-s", f"{C.W}x{C.H}", "-r", str(C.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "17", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(bytes(R(f / C.FPS).get_data()))
    p.stdin.close()
    p.wait()
    return path


def check_range(args):
    n, a, b = args
    R = Render(n)
    out = []
    for f in range(a, b):
        C.CHECK = {}
        R(f / C.FPS, subs=False)
        out.append((f, {k: [(j, e) for _, j, e in vals] for k, vals in C.CHECK.items()}))
    return out


def run_check(n, procs, a, b):
    from multiprocessing import Pool
    m = chapter(n)
    bounds = np.linspace(a, b, procs + 1).astype(int)
    with Pool(procs) as pool:
        parts = pool.map(check_range, [(n, int(bounds[i]), int(bounds[i + 1])) for i in range(procs)])
    frames = [x for p in parts for x in p]
    cuts = {int(math.ceil(c * C.FPS - 1e-6)) for c in list(getattr(m, "CUTS", [])) + [s[0] for s in m.SHOTS]}
    worst, feet = [], []
    for (f0, d0), (f1, d1) in zip(frames[:-1], frames[1:]):
        if f1 in cuts:
            continue
        for name in d1:
            if name not in d0 or len(d0[name]) != len(d1[name]):
                continue
            for (j0, _), (j1, e1) in zip(d0[name], d1[name]):
                for k in j1:
                    worst.append((float(np.linalg.norm(j1[k] - j0[k])), f1 / C.FPS, name, k))
                if e1 > 0.03:
                    feet.append((e1, f1 / C.FPS, name))
    worst.sort(reverse=True)
    print("maiores deslocamentos de uma articulação entre 2 frames (m):")
    seen, shown = set(), 0
    for dd, t, name, k in worst:
        key = (round(t, 1), name)
        if key in seen:
            continue
        seen.add(key)
        print(f"  {dd:.3f}  t={t:6.2f}  {name:10s} {k}")
        shown += 1
        if shown >= 25:
            break
    feet.sort(reverse=True)
    print("pés fora do alvo (> 3 cm):", len(feet))
    for e, t, name in feet[:10]:
        print(f"  {e:.3f}  t={t:6.2f}  {name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", default="1")
    ap.add_argument("--sb", action="store_true")
    ap.add_argument("--frames", default="")
    ap.add_argument("--strip", default="")
    ap.add_argument("--check", default=None, nargs="?", const="all")
    ap.add_argument("--test", default="")
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    caps = [int(x) for x in a.cap.split(",")]
    os.makedirs(C.OUT, exist_ok=True)
    if a.sb:
        frames = []
        for n in caps:
            R = Render(n)
            d = os.path.join(C.OUT, f"cap{n:02d}_sb")
            os.makedirs(d, exist_ok=True)
            for num, t, label in R.m.KEYS:
                s = R(t)
                s.write_to_png(os.path.join(d, f"{num}.png"))
                frames.append((num, CAP_AT[n] + t, label, s))
        tag = f"{caps[-1]:02d}"
        path = os.path.join(C.OUT, f"cap{tag}_storyboard.png")
        title = "LF002 · School vs Self-taught · storyboard · " + " + ".join(f"cap. {n}" for n in caps)
        C.sheet(frames, title).write_to_png(path)
        print("storyboard:", path)
        return
    n = caps[0]
    R = Render(n)
    d = os.path.join(C.OUT, f"cap{n:02d}_keys")
    os.makedirs(d, exist_ok=True)
    if a.frames:
        for t in [float(x) for x in a.frames.split(",")]:
            R(t).write_to_png(os.path.join(d, f"t{t:05.2f}.png"))
        print(d)
        return
    if a.strip:
        v_ = [float(x) for x in a.strip.split(",")]
        C.strip(R, v_[0], v_[1], os.path.join(d, f"strip_{v_[0]:.2f}_{v_[1]:.2f}.png"),
                step=int(v_[2]) if len(v_) > 2 else 1)
        return
    if a.check:
        if a.check == "all":
            run_check(n, a.procs, 0, int(R.m.DUR * C.FPS))
        else:
            t0, t1 = [float(x) for x in a.check.split(",")]
            run_check(n, a.procs, int(t0 * C.FPS), int(t1 * C.FPS))
        return
    print("render de vídeo: a fazer na fase 2")


if __name__ == "__main__":
    main()
