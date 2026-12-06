"""Capa do #010 GET UP: o momento do impacto do gancho (luva do EXCUSES na cara) + "GET UP." grande.

    python3 stickman/videos/010_getup_thumb.py      # -> out/010_thumb.jpg
"""
import importlib.util
import os
import sys

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
spec = importlib.util.spec_from_file_location("getup", os.path.join(HERE, "010_getup_fpv.py"))
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)
from lib.core import W, H  # noqa: E402
from lib.ring import label  # noqa: E402


def main():
    G.setup()
    surf, glow, final, tmp, small = G._surfaces()
    G.render_hook(G.T_IMPACT + 0.16, surf, glow, final, tmp, small)
    c = cairo.Context(final)
    g = cairo.LinearGradient(0, 1150, 0, H)              # escurece em baixo para o texto
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.75)
    c.set_source(g)
    c.paint()
    label(c, "GET", 540, 1420, 250, G.WHITE, 1.0, 1.0, lite=0.6)
    label(c, "UP.", 540, 1660, 250, G.GOLD, 1.0, 1.2, lite=0.35)
    label(c, "NO EXCUSES", 540, 380, 110, (1.0, 0.3, 0.3), 1.0, 1.0, lite=0.3)
    out = os.path.join(HERE, "..", "out", "010_thumb.png")
    final.write_to_png(out)
    from PIL import Image
    Image.open(out).convert("RGB").save(out.replace(".png", ".jpg"), quality=90)
    os.remove(out)
    print("capa:", out.replace(".png", ".jpg"))


if __name__ == "__main__":
    main()
