"""Tempo, easing e render paralelo (segmentos por processo → ffmpeg) para as cenas dos vídeos longos."""
import os
import subprocess
import sys
from multiprocessing import Pool

import cairo

from . import gfx

W, H, FPS = 1920, 1080, 30


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1, max(0, x))
    return 1 - (1 - x) ** 3


def keys(t, ks):
    """Interpola chaves (t, *valores) com easing suave."""
    if t <= ks[0][0]:
        return ks[0][1:]
    for a, b in zip(ks, ks[1:]):
        if t <= b[0]:
            u = ease((t - a[0]) / (b[0] - a[0]))
            return tuple(va + (vb - va) * u for va, vb in zip(a[1:], b[1:]))
    return ks[-1][1:]


def fade_alpha(t, a, b, d=0.4):
    return min(ease((t - a) / d), 1 - ease((t - b) / d))


def blinks(t, times, d=0.09):
    v = 1.0
    for b in times:
        dd = abs(t - b)
        if dd < d:
            v = min(v, dd / d)
    return v


_FRAME = None
_DUR = None
_FADE = None


def _frame_bytes(i):
    t = i / FPS
    s = _FRAME(t)
    fi, fo = _FADE
    blk = 0.0
    if fi:
        blk = max(blk, 1 - t / fi)
    if fo:
        blk = max(blk, ease((t - (_DUR - fo)) / fo))
    if blk > 0:
        c = cairo.Context(s)
        c.set_source_rgba(0, 0, 0, blk)
        c.paint()
    return bytes(gfx.arr(s).copy().tobytes())


def _init(frame_fn, dur, fade):
    global _FRAME, _DUR, _FADE
    _FRAME, _DUR, _FADE = frame_fn, dur, fade


def _segment(args):
    i0, i1, out = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        p.stdin.write(_frame_bytes(i))
    p.stdin.close()
    p.wait()
    return out


def render(frame_fn, dur, out_mp4, wav=None, fade=(0.0, 0.0), procs=None, crf_final=27):
    """Renderiza frame_fn(t) -> cairo.ImageSurface em paralelo, junta o som e comprime para entrega."""
    global _FRAME, _DUR, _FADE
    _FRAME, _DUR, _FADE = frame_fn, dur, fade
    procs = procs or max(1, os.cpu_count() or 4)
    d = os.path.dirname(os.path.abspath(out_mp4))
    os.makedirs(d, exist_ok=True)
    n = int(round(dur * FPS))
    cuts = [round(n * k / procs) for k in range(procs + 1)]
    segs = [(cuts[k], cuts[k + 1], os.path.join(d, f"_seg{k}.mp4")) for k in range(procs)]
    with Pool(procs, initializer=_init, initargs=(frame_fn, dur, fade)) as pool:  # funciona também em macOS/Windows (spawn)
        files = pool.map(_segment, segs)
    lst = os.path.join(d, "_segs.txt")
    open(lst, "w").write("".join(f"file '{os.path.abspath(f)}'\n" for f in files))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst]
    if wav:
        cmd += ["-i", wav, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf_final), "-tune", "grain", "-pix_fmt", "yuv420p", out_mp4]
    subprocess.run(cmd, check=True)
    for f in files + [lst]:
        os.remove(f)
    return out_mp4


def still(frame_fn, times, out_png, width=960):
    """Folha de contacto com alguns instantes (para verificar antes do render)."""
    import tempfile
    tmp = tempfile.mkdtemp()
    paths = []
    for k, t in enumerate(times):
        p = os.path.join(tmp, f"{k}.png")
        frame_fn(t).write_to_png(p)
        paths.append(p)
    cols = 2
    args = []
    for p in paths:
        args += ["-i", p]
    rows = (len(paths) + cols - 1) // cols
    while len(paths) < rows * cols:
        paths.append(paths[-1]); args += ["-i", paths[-1]]
    fc = "".join(f"[{r * cols}]" + "".join(f"[{r * cols + c}]" for c in range(1, cols)) + f"hstack={cols}[r{r}];" for r in range(rows))
    fc += "".join(f"[r{r}]" for r in range(rows)) + (f"vstack={rows}" if rows > 1 else "null") + f",scale={width * cols}:-1"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", fc, out_png], check=True)
    return out_png
