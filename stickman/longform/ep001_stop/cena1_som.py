"""Som da cena 1 (20 s), só por código: quarto à noite, relógio, toques no ecrã, vibração; depois silêncio,
respiração e um zumbido grave quando o reflexo sorri. Uso: python3 cena1_som.py saida.wav"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR, DUR = 44100, 20.0
N = int(SR * DUR)
rng = np.random.default_rng(11)
mix = np.zeros(N)
T_OFF, T_SMIRK = 12.0, 14.6
FLICKS = [1.0, 2.6, 3.9, 5.4, 7.0, 8.3, 9.6, 11.0]


def f(x, kind, fr, order=2):
    return sosfilt(butter(order, fr, kind, fs=SR, output="sos"), x)


def noise(sec):
    return rng.standard_normal(int(sec * SR))


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def put(sig, t, g=1.0):
    i = int(t * SR)
    j = min(N, i + len(sig))
    if i < N:
        mix[i:j] += sig[: j - i] * g


t = np.arange(N) / SR
# quarto: tom de sala + frigorífico (corta quase tudo quando o ecrã apaga)
room = f(np.cumsum(noise(DUR)) * 0.02, "low", 280)
room /= np.abs(room).max()
fridge = (np.sin(2 * np.pi * 50 * t) + 0.4 * np.sin(2 * np.pi * 100 * t) + 0.15 * np.sin(2 * np.pi * 150 * t))
amb = room * 0.05 + fridge * 0.007
duck = np.where(t < T_OFF, 1.0, 0.18)
mix += amb * duck

# relógio: tique por segundo (mais baixo depois do corte)
for k in range(int(DUR)):
    n = int(0.03 * SR)
    clk = f(noise(0.03), "band", [2600, 4200], 4) * env(n, 0.0004, 0.004)
    put(clk, k + 0.02, 0.22 if k < T_OFF else 0.12)

# toques de scroll no vidro
for fl in FLICKS:
    n = int(0.05 * SR)
    put(f(noise(0.05), "band", [1800, 5000]) * env(n, 0.001, 0.008), fl, 0.18)
    sw = f(noise(0.3), "band", [900, 3000]) * np.hanning(int(0.3 * SR))
    put(sw, fl + 0.02, 0.02)

# vibração de notificação (2 impulsos)
for b0 in (10.4, 10.62):
    n = int(0.16 * SR)
    tt = np.arange(n) / SR
    bz = np.sign(np.sin(2 * np.pi * 165 * tt)) * 0.6 + np.sin(2 * np.pi * 330 * tt) * 0.4
    put(f(bz, "low", 900) * np.hanning(n), b0, 0.12)

# clique do ecrã a bloquear
n = int(0.04 * SR)
put(f(noise(0.04), "band", [1200, 3500]) * env(n, 0.0005, 0.006), T_OFF, 0.35)

# respiração lenta no silêncio
for k, t0 in enumerate(np.arange(12.4, DUR, 3.4)):
    for part, (d, lo, hi, g) in enumerate(((1.4, 400, 1800, 0.05), (1.6, 250, 1200, 0.04))):
        n = int(d * SR)
        put(f(noise(d), "band", [lo, hi]) * np.hanning(n) ** 1.5, t0 + part * 1.5, g)

# zumbido grave da voz interior (entra com o reflexo, cresce no sorriso)
n = int((DUR - 13.2) * SR)
tt = np.arange(n) / SR
drone = sum(np.sin(2 * np.pi * fr * tt + rng.uniform(0, 6)) for fr in (49, 49.6, 73.4, 98.7))
drone = f(drone, "low", 300) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.5 * tt))
gain = np.clip(tt / 2.5, 0, 1) * (0.5 + 0.5 * np.clip((tt - (T_SMIRK - 13.2)) / 1.5, 0, 1))
put(drone * gain, 13.2, 0.06)
# sopro/sussurro no sorriso
n = int(1.6 * SR)
wh = f(noise(1.6), "band", [2500, 7000]) * np.hanning(n) ** 2
put(wh, T_SMIRK - 0.1, 0.03)

# master: fades, normalizar, estéreo leve
fi, fo = int(0.5 * SR), int(0.6 * SR)
mix[:fi] *= np.linspace(0, 1, fi)
mix[-fo:] *= np.linspace(1, 0, fo)
mix = f(mix, "high", 30)
mix = mix / np.abs(mix).max() * 0.6
d = int(0.011 * SR)
st = np.stack([mix, np.concatenate([np.zeros(d), mix[:-d]]) * 0.85 + mix * 0.15], 1)
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
