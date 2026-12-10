"""Amostra de som ambiente/ações feito só por código (sem música, sem créditos).

Uso: python3 stickman/longform/estudos/som_amostra.py saida.wav
Cenas (≈24 s): quarto à noite + despertador · tique-taque · voz interior (zumbido) · chuva na janela ·
coração a acelerar · silêncio · soco no saco de boxe · passos na rua.
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
DUR = 24.0
rng = np.random.default_rng(7)
N = int(SR * DUR)
mix = np.zeros(N)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "high", fs=SR, output="sos"), x)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def put(sig, t, gain=1.0):
    i = int(t * SR)
    j = min(N, i + len(sig))
    mix[i:j] += sig[: j - i] * gain


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def fade(sig, fi, fo):
    n = len(sig)
    e = np.ones(n)
    a, b = int(fi * SR), int(fo * SR)
    if a:
        e[:a] = np.linspace(0, 1, a)
    if b:
        e[-b:] = np.minimum(e[-b:], np.linspace(1, 0, b))
    return sig * e


def noise(sec):
    return rng.standard_normal(int(sec * SR))


# quarto à noite: tom de sala grave (todo o vídeo, muito baixo) + zumbido de frigorífico distante
room = lp(np.cumsum(noise(DUR)) * 0.02, 300)
room /= np.abs(room).max()
t = np.arange(N) / SR
fridge = (np.sin(2 * np.pi * 50 * t) + 0.4 * np.sin(2 * np.pi * 100 * t)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.3 * t))
put(fade(room * 0.05 + fridge * 0.006, 0.5, 1.0), 0)

# despertador digital (0,6–4,2 s): bip-bip-bip-bip, com eco curto do quarto
def beep(f=2050, sec=0.07):
    n = int(sec * SR)
    tt = np.arange(n) / SR
    s = np.sign(np.sin(2 * np.pi * f * tt)) * 0.5 + np.sin(2 * np.pi * f * tt) * 0.5
    return lp(s, 6000) * fade(np.ones(n), 0.003, 0.01)


for g in range(4):
    for k in range(4):
        tb = 0.6 + g * 0.9 + k * 0.11
        put(beep(), tb, 0.10)
        put(lp(beep(), 1500), tb + 0.03, 0.03)
# carregar no botão (clique de plástico)
put(bp(noise(0.03), 1500, 5000) * env(int(0.03 * SR), 0.001, 0.006), 4.25, 0.35)

# tique-taque de relógio (4,6–9 s): tique agudo / taque mais grave
for k in range(9):
    f0 = 3800 if k % 2 == 0 else 2900
    clk = bp(noise(0.04), f0 * 0.8, f0 * 1.2, 4) * env(int(0.04 * SR), 0.0005, 0.004)
    put(clk, 4.7 + k * 0.5, 0.5)

# voz interior (6–10 s): zumbido grave, desafinado, a respirar
n = int(4.5 * SR)
tt = np.arange(n) / SR
drone = sum(np.sin(2 * np.pi * f * tt + rng.uniform(0, 6)) for f in (55, 55.7, 82.4, 110.9))
drone = lp(drone, 400) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * tt))
breath = bp(noise(4.5), 300, 1500) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * tt)) ** 4
put(fade(drone * 0.05 + breath * 0.03, 1.5, 1.2), 6.0)

# chuva na janela (9,5–15 s): chiado filtrado + gotas a bater no vidro
rain = bp(noise(5.5), 800, 7000) * 0.025 + lp(noise(5.5), 400) * 0.02
put(fade(rain, 1.0, 1.2), 9.5)
for _ in range(140):
    td = rng.uniform(9.7, 14.6)
    f0 = rng.uniform(2500, 6000)
    d = bp(noise(0.02), f0 * 0.85, f0 * 1.15, 2) * env(int(0.02 * SR), 0.0003, 0.003)
    put(d, td, rng.uniform(0.04, 0.12))

# coração a acelerar (12,5–17 s)
def thump(f=48):
    n = int(0.18 * SR)
    tt = np.arange(n) / SR
    fs = f * (1 + 0.6 * np.exp(-tt * 40))
    return np.sin(2 * np.pi * np.cumsum(fs) / SR) * env(n, 0.004, 0.05)


tb, gap = 12.5, 0.95
while tb < 16.9:
    put(thump(), tb, 0.45)
    put(thump(42), tb + 0.22, 0.3)
    tb += gap
    gap = max(0.42, gap * 0.9)

# silêncio total 17,0–18,0 s (corta o tom de sala) e depois soco no saco de boxe
i0, i1 = int(17.0 * SR), int(18.0 * SR)
mix[i0:i1] *= np.linspace(1, 0, i1 - i0) ** 3
whoosh = bp(noise(0.25), 400, 2500) * np.hanning(int(0.25 * SR))
put(whoosh, 17.85, 0.10)
n = int(0.6 * SR)
tt = np.arange(n) / SR
body = np.sin(2 * np.pi * np.cumsum(70 * (1 + 1.5 * np.exp(-tt * 30))) / SR) * env(n, 0.002, 0.12)
slap = bp(noise(0.6), 600, 4000) * env(n, 0.0005, 0.015)
chain = sum(bp(noise(0.6), f * 0.97, f * 1.03, 2) * env(n, 0.01, 0.25) for f in (2400, 3150, 4100))
put(body * 0.8 + slap * 0.5 + chain * 0.12, 18.1)

# passos na rua (19,5–23,5 s): calçada, alternando pés, com trânsito ao longe
traffic = lp(noise(4.5), 250) * 0.03 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.15 * np.arange(int(4.5 * SR)) / SR))
put(fade(traffic, 1.0, 1.0), 19.3)
for k in range(8):
    n = int(0.12 * SR)
    st = lp(noise(0.12), 1800 if k % 2 else 1400) * env(n, 0.002, 0.03)
    grit = bp(noise(0.12), 2000, 6000) * env(n, 0.01, 0.04) * 0.2
    put(st + grit, 19.6 + k * 0.48 + rng.uniform(-0.02, 0.02), 0.4)

# master: corte de graves inúteis, normalizar a -3 dBFS, estéreo leve
mix = hp(mix, 30)
mix = mix / np.abs(mix).max() * 0.7
d = int(0.012 * SR)
st = np.stack([mix, np.concatenate([np.zeros(d), mix[:-d]]) * 0.9 + mix * 0.1], 1)
wavfile.write(sys.argv[1] if len(sys.argv) > 1 else "som_amostra.wav", SR, (st * 32767).astype(np.int16))
print("ok")
