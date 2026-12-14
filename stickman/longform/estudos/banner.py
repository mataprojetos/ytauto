"""Banner do canal @ThePsychArena (2560x1440, mesmo estilo da foto de perfil, só por código).

Tudo o que importa fica na zona segura do YouTube (1546x423 ao centro, a que se vê no telemóvel):
a personagem dividida (stickman | rapaz do capuz, da foto de perfil) + "THE PSYCH ARENA" + "you vs you.".
Fundo: preto com poucas estrelas. Uso: python3 estudos/banner.py <pasta>
"""
import math
import os
import random
import subprocess
import sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from lib import gfx  # noqa: E402
from lib.gfx import INK  # noqa: E402

W, H = 2560, 1440
SAFE = (W / 2 - 773, H / 2 - 211.5, 1546, 423)
ORANGE = (1.0, 0.55, 0.18)


def stars(c, n=170, seed=7):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        r = rnd.choice([0.9, 1.1, 1.3, 1.6, 2.2])
        a = rnd.uniform(0.25, 0.85)
        c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, a); c.fill()
        if r > 2:  # algumas com brilho em cruz
            for dx, dy in ((1, 0), (0, 1)):
                gfx.line(c, [(x - dx * 9, y - dy * 9), (x + dx * 9, y + dy * 9)], 1.2, (1, 1, 1, a * 0.5))


def main(out):
    gfx.ensure_fonts()
    s, c = gfx.surface(W, H)
    c.set_source(gfx.rad(c, W / 2, H / 2, W * 0.6, [(0, (0.05, 0.05, 0.08)), (1, (0.0, 0.0, 0.01))]))
    c.paint()
    stars(c)
    sx, sy, sw, sh = SAFE
    # personagem (da foto de perfil) com as bordas a desvanecer para o fundo
    av = os.path.join(HERE, "avatar", "avatar_E_800.png")
    tmp = os.path.join(out, "_av.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", av, "-vf", "scale=440:440:flags=lanczos,format=rgba", tmp], check=True)
    img = cairo.ImageSurface.create_from_png(tmp)
    a = gfx.arr(img).astype(np.float32)
    yy, xx = np.mgrid[0:440, 0:440]
    d = np.hypot((xx - 220) / 220, (yy - 200) / 240)
    mask = np.clip((1.02 - d) / 0.22, 0, 1)
    mask[yy > 410] *= np.clip((440 - yy[yy > 410]) / 30, 0, 1)
    a[..., :4] *= mask[..., None]
    gfx.arr(img)[...] = a.astype(np.uint8); img.mark_dirty()
    ax, ay = sx + 60, sy - 8
    c.set_source_surface(img, ax, ay); c.paint()
    os.remove(tmp)
    # nome do canal + frase
    tx = ax + 500
    title = "THE PSYCH ARENA"
    size = 128
    c.select_font_face(gfx.TITLE); c.set_font_size(size)
    while c.text_extents(title).x_advance > (sx + sw - 90) - tx:
        size -= 2; c.set_font_size(size)
    ty = H / 2 + 20
    c.move_to(tx, ty); c.text_path(title)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgb(*INK); c.set_line_width(16); c.stroke_preserve()
    c.set_source_rgb(1, 1, 1); c.fill()
    w = c.text_extents(title).x_advance
    gfx.line(c, [(tx + 4, ty + 34), (tx + w * 0.42, ty + 34)], 8, ORANGE)
    gfx.label(c, "you  vs  you.", tx + 4, ty + 105, 54, (1, 1, 1, 0.9), font="Caveat SemiBold")
    gfx.label(c, "SHORTS  ·  ANIMATED FILMS", tx + w, ty + 98, 26, (1, 1, 1, 0.5), align="right", spacing=5)
    gfx.grade(s, grain=2, vignette=0.25)
    path = os.path.join(out, "banner_2560.png")
    s.write_to_png(path)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-q:v", "2", os.path.join(out, "banner_2560.jpg")], check=True)
    # pré-visualização com as zonas: TV (tudo), computador (2560x423), telemóvel/seguro (1546x423)
    p = cairo.ImageSurface.create_from_png(path)
    pc = cairo.Context(p)
    pc.rectangle(0, H / 2 - 211.5, W, 423); pc.set_line_width(6); pc.set_source_rgba(0.3, 0.8, 1, 0.9); pc.stroke()
    pc.rectangle(*SAFE); pc.set_source_rgba(1, 0.3, 0.3, 0.95); pc.stroke()
    gfx.label(pc, "computador", 30, H / 2 - 225, 34, (0.3, 0.8, 1, 1))
    gfx.label(pc, "telemóvel / zona segura", sx + 10, sy + sh + 50, 34, (1, 0.4, 0.4, 1))
    p.write_to_png(os.path.join(out, "banner_zonas.png"))
    # como aparece no telemóvel (só a faixa segura)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"crop=1546:423:{int(sx)}:{int(sy)}",
                    os.path.join(out, "banner_telemovel.png")], check=True)
    print("ok")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "banner")
    os.makedirs(out, exist_ok=True)
    main(out)
