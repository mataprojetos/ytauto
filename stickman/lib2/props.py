"""Estilo 2 (natural): objetos ("tentações") em ilustração plana com contorno escuro e luz de cima.

Todas as funções desenham centradas em (0, 0) depois de `place(ctx, x, y, s, rot)`; tamanho base ~100-160 px.
Efeitos: `Shards` (estilhaços determinísticos), `impact` (anel + riscos), `coins`.
"""
import math
import random

import cairo

LINE = (0.055, 0.05, 0.075)


def place(ctx, x, y, s=1.0, rot=0.0):
    ctx.translate(x, y)
    ctx.rotate(rot)
    s = s if abs(s) > 1e-3 else 1e-3
    ctx.scale(s, s)


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def vgrad(y0, y1, c0, c1, a=1.0):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, *c0, a)
    g.add_color_stop_rgba(1, *c1, a)
    return g


def fill_line(ctx, src, lw=3.0, a=1.0):
    """Preenche o caminho atual com `src` (cor rgb ou padrão) e contorna a escuro."""
    if isinstance(src, tuple):
        ctx.set_source_rgba(*src, a)
    else:
        ctx.set_source(src)
    ctx.fill_preserve()
    ctx.set_source_rgba(*LINE, a)
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def text(ctx, s, x, y, size, rgb, a=1.0, font="Oswald", bold=True, align="center", spacing=0.0):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    w = sum(ctx.text_extents(ch).x_advance + spacing for ch in s) - spacing
    xx = x - w / 2 if align == "center" else x
    ctx.set_source_rgba(*rgb, a)
    for ch in s:
        ctx.move_to(xx, y)
        ctx.show_text(ch)
        xx += ctx.text_extents(ch).x_advance + spacing
    return w


def glow(ctx, x, y, r, rgb, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *rgb, a)
    g.add_color_stop_rgba(1, *rgb, 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


# ---------------------------------------------------------------- tentações
def phone(ctx, t=0.0, vib=1.0, a=1.0):
    """Telemóvel a vibrar com notificações (~50x92)."""
    jx = vib * 3.0 * math.sin(t * 95)
    ctx.save()
    ctx.translate(jx, 0)
    ctx.rotate(vib * 0.05 * math.sin(t * 80))
    if vib > 0:
        ctx.set_line_width(2.5)
        ctx.set_source_rgba(1, 1, 1, 0.55 * vib * a)
        for sgn in (-1, 1):
            for k in (0, 1):
                ctx.arc(0, 0, 40 + 10 * k, (-0.35 if sgn > 0 else math.pi - 0.35), (0.35 if sgn > 0 else math.pi + 0.35))
                ctx.new_sub_path()
            ctx.stroke()
    rrect(ctx, -25, -46, 50, 92, 9)
    fill_line(ctx, (0.08, 0.08, 0.10), 3, a)
    rrect(ctx, -21, -40, 42, 80, 5)
    ctx.set_source(vgrad(-40, 40, (0.45, 0.62, 0.95), (0.20, 0.25, 0.55), a))
    ctx.fill()
    for i in range(3):
        yy = -30 + i * 22
        rrect(ctx, -17, yy, 34, 17, 4)
        ctx.set_source_rgba(1, 1, 1, 0.88 * a)
        ctx.fill()
        ctx.set_source_rgba(0.95, 0.25, 0.35, a)
        ctx.arc(-11, yy + 8.5, 4, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(0.3, 0.3, 0.38, a)
        ctx.rectangle(-4, yy + 5, 16, 2.5)
        ctx.rectangle(-4, yy + 10, 10, 2.5)
        ctx.fill()
    # selo "99+"
    ctx.arc(24, -44, 12, 0, 2 * math.pi)
    fill_line(ctx, (0.92, 0.18, 0.25), 2.5, a)
    text(ctx, "99+", 24, -40, 11, (1, 1, 1), a)
    ctx.restore()


def tv(ctx, t=0.0, count=5, a=1.0, crack=0.0):
    """Ecrã de série "NEXT EPISODE IN 5…" (~170x120)."""
    rrect(ctx, -86, -58, 172, 110, 10)
    fill_line(ctx, vgrad(-58, 52, (0.22, 0.22, 0.25), (0.09, 0.09, 0.11), a), 3.2, a)
    rrect(ctx, -76, -49, 152, 90, 4)
    ctx.set_source(vgrad(-49, 41, (0.10, 0.10, 0.14), (0.03, 0.03, 0.05), a))
    ctx.fill()
    # imagem da série desfocada (miniatura) e caixa "next episode"
    rrect(ctx, -70, -43, 64, 40, 3)
    ctx.set_source(vgrad(-43, -3, (0.85, 0.35, 0.25), (0.30, 0.10, 0.20), a))
    ctx.fill()
    text(ctx, "NEXT", 30, -28, 15, (1, 1, 1), a, spacing=1)
    text(ctx, "EPISODE", 30, -11, 15, (1, 1, 1), a, spacing=1)
    text(ctx, "IN %d..." % count, 0, 28, 24, (1.0, 0.86, 0.35), a, spacing=1.5)
    # barra de progresso
    k = (t * 1.2) % 1.0
    rrect(ctx, -60, 34, 120, 4, 2)
    ctx.set_source_rgba(1, 1, 1, 0.25 * a)
    ctx.fill()
    rrect(ctx, -60, 34, 120 * k, 4, 2)
    ctx.set_source_rgba(0.95, 0.25, 0.3, a)
    ctx.fill()
    # reflexo do vidro
    ctx.move_to(-76, -49)
    ctx.line_to(-30, -49)
    ctx.line_to(-76, 10)
    ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, 0.06 * a)
    ctx.fill()
    # pés
    for sx in (-50, 50):
        ctx.move_to(sx - 6, 52)
        ctx.line_to(sx - 14 * (1 if sx < 0 else -1), 66)
        ctx.set_line_width(6)
        ctx.set_source_rgba(*LINE, a)
        ctx.stroke()
    if crack > 0:
        rnd = random.Random(4)
        ctx.set_source_rgba(1, 1, 1, 0.8 * a * crack)
        ctx.set_line_width(1.6)
        for i in range(9):
            ang = i * 0.7 + rnd.uniform(-0.2, 0.2)
            r = rnd.uniform(40, 90) * crack
            ctx.move_to(5, -5)
            ctx.line_to(5 + r * 0.5 * math.cos(ang + 0.2), -5 + r * 0.5 * math.sin(ang + 0.2))
            ctx.line_to(5 + r * math.cos(ang), -5 + r * math.sin(ang))
        ctx.stroke()


def burger(ctx, a=1.0, sep=0.0):
    """Hambúrguer (~110x90). sep > 0 separa as camadas (a rebentar)."""
    def lay(i):
        return -sep * (i - 2) * 18
    # pão de baixo
    ctx.save(); ctx.translate(0, lay(0))
    rrect(ctx, -50, 22, 100, 22, 10)
    fill_line(ctx, vgrad(22, 44, (0.92, 0.62, 0.30), (0.70, 0.40, 0.15), a), 3, a)
    ctx.restore()
    # carne
    ctx.save(); ctx.translate(0, lay(1))
    rrect(ctx, -54, 4, 108, 20, 9)
    fill_line(ctx, vgrad(4, 24, (0.45, 0.24, 0.14), (0.25, 0.12, 0.07), a), 3, a)
    ctx.restore()
    # queijo
    ctx.save(); ctx.translate(0, lay(2))
    ctx.move_to(-52, -2)
    ctx.line_to(52, -2)
    ctx.line_to(44, 6)
    ctx.line_to(30, 16)
    ctx.line_to(20, 6)
    ctx.line_to(-30, 6)
    ctx.line_to(-38, 15)
    ctx.line_to(-46, 6)
    ctx.close_path()
    fill_line(ctx, (1.0, 0.80, 0.20), 2.5, a)
    ctx.restore()
    # alface
    ctx.save(); ctx.translate(0, lay(3))
    ctx.move_to(-56, -6)
    for i in range(9):
        x = -56 + i * 14
        ctx.curve_to(x + 3, 4, x + 10, 4, x + 14, -6)
    ctx.line_to(56, -12)
    ctx.line_to(-56, -12)
    ctx.close_path()
    fill_line(ctx, (0.45, 0.80, 0.30), 2.5, a)
    ctx.restore()
    # pão de cima com sésamo
    ctx.save(); ctx.translate(0, lay(4))
    ctx.move_to(-54, -10)
    ctx.curve_to(-54, -60, 54, -60, 54, -10)
    ctx.close_path()
    fill_line(ctx, vgrad(-48, -10, (1.0, 0.72, 0.35), (0.80, 0.46, 0.18), a), 3, a)
    ctx.set_source_rgba(1, 0.95, 0.8, a)
    for (sx, sy) in ((-25, -30), (-8, -40), (12, -36), (28, -26), (0, -24), (-36, -20), (38, -18)):
        ctx.save()
        ctx.translate(sx, sy)
        ctx.scale(3.2, 1.8)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        ctx.fill()
    ctx.restore()


def fries(ctx, a=1.0):
    """Batatas fritas num pacote vermelho (~60x90)."""
    rnd = random.Random(2)
    for i in range(7):
        x = -22 + i * 7.5
        h = rnd.uniform(28, 45)
        rrect(ctx, x - 3.5, -18 - h, 8, h + 10, 2)
        fill_line(ctx, (1.0, 0.82, 0.30), 2, a)
    ctx.move_to(-30, -18)
    ctx.line_to(30, -18)
    ctx.line_to(22, 40)
    ctx.line_to(-22, 40)
    ctx.close_path()
    fill_line(ctx, vgrad(-18, 40, (0.95, 0.20, 0.20), (0.65, 0.08, 0.10), a), 3, a)
    ctx.set_source_rgba(1, 0.85, 0.3, a)
    ctx.arc(0, 10, 9, 0, 2 * math.pi)
    ctx.fill()


def controller(ctx, t=0.0, a=1.0, glow_k=1.0):
    """Comando de jogos a brilhar (~150x90)."""
    if glow_k > 0:
        glow(ctx, 0, 0, 130, (0.45, 0.55, 1.0), 0.35 * glow_k * a * (0.8 + 0.2 * math.sin(t * 12)))
    ctx.move_to(-40, -32)
    ctx.line_to(40, -32)
    ctx.curve_to(70, -32, 78, -10, 76, 12)
    ctx.curve_to(74, 40, 56, 48, 46, 36)
    ctx.curve_to(36, 24, 26, 18, 0, 18)
    ctx.curve_to(-26, 18, -36, 24, -46, 36)
    ctx.curve_to(-56, 48, -74, 40, -76, 12)
    ctx.curve_to(-78, -10, -70, -32, -40, -32)
    ctx.close_path()
    fill_line(ctx, vgrad(-32, 44, (0.30, 0.32, 0.40), (0.10, 0.10, 0.14), a), 3.2, a)
    # cruz
    ctx.set_source_rgba(0.06, 0.06, 0.08, a)
    ctx.rectangle(-52, -10, 26, 8)
    ctx.rectangle(-43, -19, 8, 26)
    ctx.fill()
    # botões
    for (bx, by, col) in ((40, -16, (0.95, 0.3, 0.3)), (52, -4, (0.3, 0.6, 1.0)),
                          (28, -4, (0.3, 0.85, 0.45)), (40, 8, (1.0, 0.8, 0.25))):
        ctx.arc(bx, by, 6, 0, 2 * math.pi)
        fill_line(ctx, col, 1.8, a)
    # analógicos
    for bx in (-16, 16):
        ctx.arc(bx, 8, 9, 0, 2 * math.pi)
        fill_line(ctx, (0.15, 0.15, 0.18), 2, a)
    # luz
    rrect(ctx, -12, -26, 24, 5, 2.5)
    ctx.set_source_rgba(0.5, 0.75, 1.0, a * (0.7 + 0.3 * math.sin(t * 9)))
    ctx.fill()


def bed(ctx, t=0.0, a=1.0, sign=True):
    """Cama de lado (~220x120) com "5 MORE MINUTES" e Zz."""
    # pernas e estrutura
    ctx.set_source_rgba(*LINE, a)
    for lx in (-100, 96):
        ctx.rectangle(lx - 4, 10, 9, 26)
    ctx.fill()
    rrect(ctx, -110, -8, 220, 22, 5)
    fill_line(ctx, vgrad(-8, 14, (0.45, 0.30, 0.20), (0.25, 0.15, 0.10), a), 3, a)
    # cabeceira
    rrect(ctx, -118, -70, 20, 92, 6)
    fill_line(ctx, vgrad(-70, 22, (0.50, 0.34, 0.22), (0.25, 0.15, 0.10), a), 3, a)
    # colchão
    rrect(ctx, -100, -26, 200, 22, 8)
    fill_line(ctx, (0.92, 0.92, 0.95), 2.5, a)
    # almofada
    rrect(ctx, -96, -46, 50, 24, 11)
    fill_line(ctx, (1, 1, 1), 2.5, a)
    # cobertor
    ctx.move_to(-50, -30)
    ctx.curve_to(-30, -46, 60, -44, 104, -30)
    ctx.line_to(104, 0)
    ctx.line_to(-50, 0)
    ctx.close_path()
    fill_line(ctx, vgrad(-46, 0, (0.40, 0.55, 0.95), (0.18, 0.26, 0.60), a), 3, a)
    if sign:
        rrect(ctx, -70, -128, 160, 40, 8)
        fill_line(ctx, (0.98, 0.95, 0.86), 3, a)
        text(ctx, "5 MORE MINUTES", 10, -100, 21, (0.15, 0.12, 0.2), a, spacing=0.5)
        for i, (zx, zy, zs) in enumerate(((-110, -95, 16), (-122, -120, 22), (-104, -148, 28))):
            k = 0.5 + 0.5 * math.sin(t * 4 - i)
            text(ctx, "Z", zx, zy - 6 * k, zs, (0.75, 0.85, 1.0), a * (0.5 + 0.5 * k))


def slot(ctx, t=0.0, a=1.0, spin=0.0):
    """Slot machine "777" (~130x190)."""
    # alavanca
    ctx.move_to(64, -20)
    ctx.line_to(84, -20)
    ctx.line_to(84, -70 + 30 * spin)
    ctx.set_line_width(6)
    ctx.set_source_rgba(*LINE, a)
    ctx.stroke()
    ctx.arc(84, -76 + 30 * spin, 11, 0, 2 * math.pi)
    fill_line(ctx, (0.92, 0.2, 0.25), 2.5, a)
    # corpo
    rrect(ctx, -64, -90, 128, 180, 14)
    fill_line(ctx, vgrad(-90, 90, (0.85, 0.15, 0.22), (0.45, 0.05, 0.10), a), 3.2, a)
    # topo dourado
    rrect(ctx, -54, -110, 108, 30, 12)
    fill_line(ctx, vgrad(-110, -80, (1.0, 0.85, 0.40), (0.75, 0.50, 0.15), a), 3, a)
    text(ctx, "JACKPOT", 0, -88, 17, (0.45, 0.10, 0.05), a, spacing=1)
    # janela
    rrect(ctx, -50, -60, 100, 56, 6)
    fill_line(ctx, (0.98, 0.96, 0.90), 3, a)
    for i in range(3):
        x = -33 + i * 33
        off = (spin * 40 + i * 11) % 20 - 10 if spin > 0 else 0
        text(ctx, "7", x, -16 + off, 40, (0.85, 0.12, 0.15), a)
        if i < 2:
            ctx.set_source_rgba(0, 0, 0, 0.2 * a)
            ctx.rectangle(x + 15, -58, 2, 52)
            ctx.fill()
    # luzinhas a piscar
    for i in range(7):
        on = (int(t * 10) + i) % 2
        ctx.arc(-48 + i * 16, 8, 4.5, 0, 2 * math.pi)
        ctx.set_source_rgba(1.0, 0.85 if on else 0.4, 0.3 if on else 0.15, a)
        ctx.fill()
    # bandeja de moedas
    rrect(ctx, -44, 40, 88, 26, 6)
    fill_line(ctx, (0.15, 0.12, 0.12), 2.5, a)
    for i in range(5):
        ctx.arc(-28 + i * 14, 48, 6, 0, 2 * math.pi)
        fill_line(ctx, (1.0, 0.80, 0.25), 1.5, a)


def coin(ctx, x, y, r, spin, a=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(max(0.15, abs(math.cos(spin))), 1)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    fill_line(ctx, vgrad(-r, r, (1.0, 0.90, 0.45), (0.85, 0.58, 0.12), a), 2, a)
    ctx.restore()


def drinks(ctx, t=0.0, a=1.0, tip=0.0):
    """Mesa redonda com garrafas e copos (~170x170)."""
    # pé e tampo
    ctx.set_source_rgba(*LINE, a)
    ctx.rectangle(-5, 0, 10, 70)
    ctx.fill()
    ctx.save(); ctx.translate(0, 72); ctx.scale(40, 8); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    ctx.fill()
    ctx.save(); ctx.translate(0, 0); ctx.scale(82, 14); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    fill_line(ctx, vgrad(-14, 14, (0.55, 0.36, 0.22), (0.30, 0.18, 0.10), a), 3, a)
    bottles = [(-50, (0.20, 0.55, 0.25), 92), (-22, (0.70, 0.40, 0.10), 104), (8, (0.85, 0.88, 0.92), 86),
               (36, (0.45, 0.10, 0.15), 98)]
    for i, (bx, col, h) in enumerate(bottles):
        ctx.save()
        ctx.translate(bx, -4)
        ctx.rotate(tip * (0.4 if i % 2 else -0.3))
        ctx.move_to(-11, 0)
        ctx.line_to(-11, -h * 0.55)
        ctx.curve_to(-11, -h * 0.68, -5, -h * 0.70, -4, -h * 0.80)
        ctx.line_to(-4, -h)
        ctx.line_to(4, -h)
        ctx.line_to(4, -h * 0.80)
        ctx.curve_to(5, -h * 0.70, 11, -h * 0.68, 11, -h * 0.55)
        ctx.line_to(11, 0)
        ctx.close_path()
        fill_line(ctx, vgrad(-h, 0, tuple(min(1, c * 1.35) for c in col), col, a * 0.95), 2.5, a)
        rrect(ctx, -9, -h * 0.45, 18, 20, 3)
        ctx.set_source_rgba(0.98, 0.95, 0.85, a * 0.9)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.3 * a)
        ctx.rectangle(-7, -h * 0.52, 3, h * 0.45)
        ctx.fill()
        ctx.restore()
    # copos
    for gx in (60, -70):
        ctx.move_to(gx - 9, -32)
        ctx.line_to(gx + 9, -32)
        ctx.line_to(gx + 6, -4)
        ctx.line_to(gx - 6, -4)
        ctx.close_path()
        fill_line(ctx, (0.85, 0.92, 1.0), 2, a * 0.8)
        ctx.rectangle(gx - 7, -18, 14, 13)
        ctx.set_source_rgba(1.0, 0.75, 0.25, 0.85 * a)
        ctx.fill()


def cart(ctx, t=0.0, a=1.0, wheel=0.0):
    """Carrinho de compras com sacos e etiqueta "SALE -70%" (~180x150)."""
    # sacos/caixas dentro
    for (bx, by, w, h, col) in ((-50, -62, 44, 52, (0.95, 0.75, 0.35)), (-4, -74, 40, 64, (0.35, 0.65, 0.95)),
                                (34, -56, 36, 46, (0.95, 0.40, 0.55))):
        rrect(ctx, bx, by, w, h, 4)
        fill_line(ctx, col, 2.5, a)
    # cesto em grelha
    ctx.move_to(-78, -40)
    ctx.line_to(84, -40)
    ctx.line_to(70, 20)
    ctx.line_to(-62, 20)
    ctx.close_path()
    ctx.set_source_rgba(0.75, 0.78, 0.85, 0.25 * a)
    ctx.fill_preserve()
    ctx.set_source_rgba(*LINE, a)
    ctx.set_line_width(4.5)
    ctx.stroke_preserve()
    ctx.set_source_rgba(0.82, 0.84, 0.90, a)
    ctx.set_line_width(2.2)
    ctx.stroke()
    ctx.set_source_rgba(0.82, 0.84, 0.90, 0.9 * a)
    ctx.set_line_width(1.6)
    for i in range(1, 8):
        x = -78 + 162 * i / 8
        ctx.move_to(x, -40)
        ctx.line_to(-62 + 132 * i / 8, 20)
    ctx.move_to(-72, -12)
    ctx.line_to(77, -12)
    ctx.stroke()
    # pega e chassis
    ctx.move_to(-78, -40)
    ctx.line_to(-98, -62)
    ctx.line_to(-112, -62)
    ctx.move_to(-62, 20)
    ctx.line_to(-56, 38)
    ctx.line_to(66, 38)
    ctx.line_to(70, 20)
    ctx.set_line_width(5)
    ctx.set_source_rgba(*LINE, a)
    ctx.stroke()
    for wx in (-48, 56):
        ctx.arc(wx, 46, 9, 0, 2 * math.pi)
        fill_line(ctx, (0.2, 0.2, 0.24), 2.5, a)
        ctx.move_to(wx, 46)
        ctx.line_to(wx + 7 * math.cos(wheel), 46 + 7 * math.sin(wheel))
        ctx.set_source_rgba(0.6, 0.6, 0.65, a)
        ctx.set_line_width(2)
        ctx.stroke()
    # etiqueta SALE
    ctx.save()
    ctx.translate(-2, 2)
    ctx.rotate(-0.12 + 0.05 * math.sin(t * 6))
    rrect(ctx, -50, -18, 100, 38, 6)
    fill_line(ctx, (0.95, 0.15, 0.20), 3, a)
    text(ctx, "SALE -70%", 0, 10, 22, (1, 1, 1), a, spacing=0.5)
    ctx.restore()


def heart(ctx, r=1.0, a=1.0, col=(0.96, 0.25, 0.40)):
    """Coração de 'like' (r=1 -> ~50 px)."""
    ctx.save()
    ctx.scale(r, r)
    ctx.move_to(0, 18)
    ctx.curve_to(-30, -2, -26, -26, -12, -26)
    ctx.curve_to(-4, -26, 0, -18, 0, -14)
    ctx.curve_to(0, -18, 4, -26, 12, -26)
    ctx.curve_to(26, -26, 30, -2, 0, 18)
    ctx.close_path()
    fill_line(ctx, vgrad(-26, 18, tuple(min(1, c * 1.2) for c in col), tuple(c * 0.7 for c in col), a), 3 / r, a)
    ctx.set_source_rgba(1, 1, 1, 0.45 * a)
    ctx.arc(-11, -15, 4.5, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def like_bubble(ctx, label="+1.2K", a=1.0):
    """Balão de notificação com coração e número (~110x46)."""
    rrect(ctx, -55, -22, 110, 44, 22)
    fill_line(ctx, (1, 1, 1), 3, a)
    ctx.move_to(-20, 20)
    ctx.line_to(-30, 34)
    ctx.line_to(-8, 21)
    ctx.close_path()
    fill_line(ctx, (1, 1, 1), 2.5, a)
    ctx.save()
    ctx.translate(-30, 0)
    heart(ctx, 0.55, a)
    ctx.restore()
    text(ctx, label, 14, 9, 24, (0.9, 0.15, 0.3), a)


def door(ctx, t=0.0, open_k=0.0, a=1.0, party=1.0):
    """Porta (~110x210, base em y=0) a abrir para uma festa com luzes."""
    w, h = 110, 210
    # interior da festa (só visível com a porta aberta)
    if open_k > 0:
        ctx.save()
        rrect(ctx, -w / 2, -h, w, h, 4)
        ctx.clip()
        ctx.set_source_rgba(0.10, 0.03, 0.14, a)
        ctx.paint()
        cols = [(1.0, 0.2, 0.6), (0.2, 0.8, 1.0), (1.0, 0.85, 0.2), (0.6, 0.3, 1.0)]
        for i, c in enumerate(cols):
            ang = math.pi / 2 + 0.7 * math.sin(t * 3.5 + i * 1.7)
            ctx.move_to(0, -h + 20)
            ctx.line_to(220 * math.cos(ang - 0.15), -h + 20 + 220 * math.sin(ang - 0.15))
            ctx.line_to(220 * math.cos(ang + 0.15), -h + 20 + 220 * math.sin(ang + 0.15))
            ctx.close_path()
            ctx.set_source_rgba(*c, 0.45 * a * party)
            ctx.fill()
        # bola de espelhos
        ctx.arc(0, -h + 26, 12, 0, 2 * math.pi)
        fill_line(ctx, (0.85, 0.85, 0.92), 2, a)
        # silhuetas a dançar
        for i, dx in enumerate((-30, 0, 28)):
            bob = 6 * abs(math.sin(t * 6 + i))
            yy = -40 - bob
            ctx.set_source_rgba(0.02, 0.0, 0.04, a)
            ctx.arc(dx, yy - 70, 9, 0, 2 * math.pi)
            ctx.fill()
            ctx.set_line_width(9)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(dx, yy - 60)
            ctx.line_to(dx, yy - 20)
            ctx.move_to(dx, yy - 54)
            ctx.line_to(dx - 16, yy - 80 + 10 * math.sin(t * 6 + i))
            ctx.move_to(dx, yy - 54)
            ctx.line_to(dx + 16, yy - 84 + 10 * math.cos(t * 6 + i))
            ctx.move_to(dx, yy - 20)
            ctx.line_to(dx - 9, yy + 30)
            ctx.move_to(dx, yy - 20)
            ctx.line_to(dx + 9, yy + 30)
            ctx.stroke()
        ctx.restore()
    # aro
    ctx.rectangle(-w / 2 - 10, -h - 10, w + 20, h + 10)
    ctx.rectangle(-w / 2, -h, w, h)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    fill_line(ctx, vgrad(-h - 10, 0, (0.42, 0.28, 0.18), (0.22, 0.13, 0.08), a), 3, a)
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    # folha da porta (roda à volta da dobradiça esquerda: escala em x)
    k = max(0.0, 1.0 - open_k)
    if k > 0.02:
        ctx.save()
        ctx.translate(-w / 2, 0)
        ctx.scale(k, 1)
        rrect(ctx, 0, -h, w, h, 3)
        fill_line(ctx, vgrad(-h, 0, (0.55, 0.36, 0.22), (0.30, 0.18, 0.10), a), 3, a)
        ctx.set_source_rgba(0, 0, 0, 0.25 * a)
        rrect(ctx, 14, -h + 16, w - 28, 76, 4)
        ctx.fill()
        rrect(ctx, 14, -h + 110, w - 28, 84, 4)
        ctx.fill()
        ctx.arc(w - 14, -h * 0.48, 5, 0, 2 * math.pi)
        ctx.set_source_rgba(1.0, 0.82, 0.4, a)
        ctx.fill()
        ctx.restore()
    if open_k > 0:
        # luz a sair pela porta (no chão)
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.RadialGradient(0, -h / 2, 10, 0, -h / 2, 220)
        g.add_color_stop_rgba(0, 1.0, 0.4, 0.8, 0.22 * open_k * a * party)
        g.add_color_stop_rgba(1, 0.4, 0.2, 1.0, 0)
        ctx.set_source(g)
        ctx.arc(0, -h / 2, 220, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()


def ghost(ctx, name, t=0.0, a=1.0, f=1, reach=0.0, col=(0.32, 0.36, 0.52), tag=True):
    """Fantasma (FEAR / DOUBT): corpo fumado translúcido, olhos ocos, braços compridos a agarrar.
    Desenhado em (0,0) = centro do corpo; f = para onde olha; reach 0..1 estica os braços."""
    ctx.save()
    ctx.scale(f, 1)
    wob = math.sin(t * 5)
    # cauda/corpo
    ctx.move_to(-34, -40)
    ctx.curve_to(-38, -95, 38, -95, 34, -40)
    ctx.curve_to(36, 10, 24 + 8 * wob, 50, 6 + 10 * wob, 92)
    ctx.curve_to(-2, 70, -12, 60, -16 - 6 * wob, 78)
    ctx.curve_to(-22, 50, -34, 20, -34, -40)
    ctx.close_path()
    g = cairo.LinearGradient(0, -90, 0, 92)
    g.add_color_stop_rgba(0, *(min(1, c * 1.7) for c in col), 0.92 * a)
    g.add_color_stop_rgba(0.6, *col, 0.75 * a)
    g.add_color_stop_rgba(1, *col, 0.0)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgba(*LINE, 0.6 * a)
    ctx.set_line_width(3)
    ctx.stroke()
    # olhos e boca ocos
    for ex in (-12, 12):
        ctx.save()
        ctx.translate(ex + 6, -52)
        ctx.scale(6.5, 9)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(0.02, 0.02, 0.04, a)
        ctx.fill()
    ctx.save()
    ctx.translate(6, -30)
    ctx.scale(8, 5 + 2 * wob)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0.02, 0.02, 0.04, a)
    ctx.fill()
    # braços (curvas grossas que afinam) a esticar para a frente
    for k, yy in ((0, -20), (1, -6)):
        L = 50 + 70 * reach
        ex, ey = 24 + L, yy + 10 * math.sin(t * 6 + k)
        ctx.move_to(22, yy)
        ctx.curve_to(40, yy - 10, ex - 30, ey + 12, ex, ey)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(13)
        ctx.set_source_rgba(*LINE, 0.55 * a)
        ctx.stroke_preserve()
        ctx.set_line_width(8)
        ctx.set_source_rgba(*(min(1, c * 1.5) for c in col), 0.85 * a)
        ctx.stroke()
        # dedos
        for d in (-0.6, 0, 0.6):
            ctx.move_to(ex, ey)
            ctx.line_to(ex + 12 * math.cos(d), ey + 12 * math.sin(d))
        ctx.set_line_width(4)
        ctx.stroke()
    ctx.restore()


# ---------------------------------------------------------------- efeitos
class Shards:
    """Estilhaços determinísticos: tudo é função do tempo desde o impacto."""

    def __init__(self, seed, n, colors, size=(6, 16), speed=(260, 620), spread=(-2.6, -0.2), grav=1500,
                 life=1.3, spin=8.0):
        rnd = random.Random(seed)
        self.items = []
        for _ in range(n):
            ang = rnd.uniform(*spread)
            v = rnd.uniform(*speed)
            sz = rnd.uniform(*size)
            k = rnd.randint(3, 5)
            pts = [(sz * rnd.uniform(0.5, 1.0) * math.cos(2 * math.pi * i / k + rnd.uniform(-0.3, 0.3)),
                    sz * rnd.uniform(0.5, 1.0) * math.sin(2 * math.pi * i / k + rnd.uniform(-0.3, 0.3)))
                   for i in range(k)]
            self.items.append(dict(vx=v * math.cos(ang), vy=v * math.sin(ang), pts=pts,
                                   col=rnd.choice(colors), w=rnd.uniform(-spin, spin), r0=rnd.uniform(0, 6),
                                   life=life * rnd.uniform(0.7, 1.15)))
        self.grav = grav

    def draw(self, ctx, x, y, dt, a=1.0):
        if dt < 0:
            return
        for it in self.items:
            if dt > it["life"]:
                continue
            fade = 1 - max(0.0, (dt - it["life"] * 0.6) / (it["life"] * 0.4))
            px = x + it["vx"] * dt
            py = y + it["vy"] * dt + 0.5 * self.grav * dt * dt
            ctx.save()
            ctx.translate(px, py)
            ctx.rotate(it["r0"] + it["w"] * dt)
            ctx.move_to(*it["pts"][0])
            for p in it["pts"][1:]:
                ctx.line_to(*p)
            ctx.close_path()
            ctx.set_source_rgba(*it["col"], a * fade)
            ctx.fill_preserve()
            ctx.set_source_rgba(*LINE, 0.8 * a * fade)
            ctx.set_line_width(1.5)
            ctx.stroke()
            ctx.restore()


def impact(ctx, x, y, dt, size=1.0, col=(1.0, 0.93, 0.75), a=1.0, seed=0):
    """Impacto: clarão curto + anel a abrir + riscos radiais (contido, sem néon)."""
    if dt < 0 or dt > 0.45:
        return
    k = dt / 0.45
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    if dt < 0.10:
        glow(ctx, x, y, 90 * size, col, 0.55 * (1 - dt / 0.10) * a)
    ctx.set_source_rgba(*col, 0.65 * (1 - k) * a)
    ctx.set_line_width(5 * size * (1 - k) + 1)
    ctx.arc(x, y, (20 + 110 * (1 - (1 - k) ** 3)) * size, 0, 2 * math.pi)
    ctx.stroke()
    rnd = random.Random(seed)
    for i in range(10):
        ang = rnd.uniform(0, 2 * math.pi)
        r0 = (30 + 120 * k) * size
        r1 = r0 + (40 * (1 - k)) * size
        ctx.move_to(x + r0 * math.cos(ang), y + r0 * math.sin(ang))
        ctx.line_to(x + r1 * math.cos(ang), y + r1 * math.sin(ang))
    ctx.set_line_width(3 * size)
    ctx.set_source_rgba(*col, 0.7 * (1 - k) * a)
    ctx.stroke()
    ctx.restore()


def smoke_puff(ctx, x, y, dt, col=(0.55, 0.35, 0.80), size=1.0, a=1.0, seed=0, dur=0.9):
    """Nuvem de fumo (para fantasmas a desfazer-se ou a Distraction a reaparecer)."""
    if dt < 0 or dt > dur:
        return
    k = dt / dur
    rnd = random.Random(seed)
    for i in range(12):
        ang = rnd.uniform(0, 2 * math.pi)
        d = (20 + 80 * rnd.uniform(0.5, 1.0)) * (1 - (1 - k) ** 2) * size
        r = (18 + 22 * rnd.uniform(0.5, 1)) * size * (0.6 + 0.6 * k)
        glow(ctx, x + d * math.cos(ang), y + d * math.sin(ang) - 30 * k * size, r, col, 0.7 * (1 - k) * a)
