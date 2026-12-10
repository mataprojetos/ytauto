"""Som da cena 7 (final, 15 s), só por código: atacadores, manhã lá fora, puxador e porta, a rua a entrar, dois passos,
e tudo se abre em luz (sem música, sem respiração). Uso: python3 cena7_som.py saida.wav"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR, DUR = 44100, 15.0
N = int(SR * DUR)
rng = np.random.default_rng(71)
mix = np.zeros(N)
T_B = 6.0
T_PULL, T_LOOP, T_TIGHT = (0.8, 1.8), (2.0, 3.6), (3.8, 4.6)
T_OPEN = (6.8, 8.2)
T_STEP = 8.4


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


def birds(d, dens, g):
    n = int(d * SR)
    out = np.zeros(n)
    for _ in range(int(d * dens)):
        k = int(rng.uniform(0, d - 0.4) * SR)
        m = int(rng.uniform(0.06, 0.12) * SR)
        f0 = rng.uniform(2800, 4200)
        ch = np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(np.linspace(0, np.pi * rng.uniform(1, 3), m))) / SR)
        for r in range(rng.integers(1, 4)):
            q = k + r * int(0.11 * SR)
            if q + m < n:
                out[q:q + m] += ch * np.hanning(m) * g
    return out


t = np.arange(N) / SR
room = f(np.cumsum(noise(DUR)) * 0.02, "low", 260)
room /= np.abs(room).max()
mix += room * 0.03
put(birds(T_B, 1.2, 0.012), 0.0)  # pássaros abafados lá fora (dentro de casa)
# atacadores: puxões curtos (fricção do cordão) e o aperto final
for a, b, nn in ((T_PULL[0], T_PULL[1], 3), (T_LOOP[0], T_LOOP[1], 4), (T_TIGHT[0], T_TIGHT[1], 2)):
    for x in np.linspace(a, b - 0.15, nn):
        d = 0.12
        put(f(noise(d), "band", [1500, 4500]) * np.hanning(int(d * SR)), x, 0.05)
put(f(noise(0.06), "low", 900) * env(int(0.06 * SR), 0.001, 0.015), T_TIGHT[1] - 0.1, 0.1)
# porta: puxador, trinco e a porta a abrir (rangido suave e grave)
put(f(noise(0.05), "band", [1200, 4000]) * env(int(0.05 * SR), 0.0005, 0.008), T_OPEN[0] - 0.25, 0.25)
put(f(noise(0.08), "band", [400, 2000]) * env(int(0.08 * SR), 0.001, 0.02), T_OPEN[0] - 0.1, 0.25)
d = T_OPEN[1] - T_OPEN[0]
n = int(d * SR)
tt = np.arange(n) / SR
creak = np.sin(2 * np.pi * np.cumsum(180 + 60 * np.sin(tt * 3) + 20 * rng.standard_normal(n).cumsum() / n) / SR)
put(f(creak, "band", [150, 900]) * np.hanning(n) ** 0.7, T_OPEN[0], 0.025)
# a rua entra: pássaros nítidos, cidade ao longe, vento leve — cresce até ao fim
n = int((DUR - T_OPEN[0]) * SR)
tt = np.arange(n) / SR
street = f(noise(DUR - T_OPEN[0]), "low", 300) * 0.03 + f(noise(DUR - T_OPEN[0]), "band", [300, 1200]) * 0.012
street += birds(DUR - T_OPEN[0], 3.0, 0.03)
put(street * np.clip(tt / 1.2, 0, 1), T_OPEN[0])
# dois passos na soleira
for k in range(2):
    m = int(0.12 * SR)
    put(f(noise(0.12), "low", 1200) * env(m, 0.002, 0.03), T_STEP + 0.4 + k * 0.6, 0.14)
fi, fo = int(0.3 * SR), int(1.2 * SR)
mix[:fi] *= np.linspace(0, 1, fi)
mix[-fo:] *= np.linspace(1, 0, fo)
mix = f(mix, "high", 30)
mix = mix / np.abs(mix).max() * 0.6
d = int(0.011 * SR)
st = np.stack([mix, np.concatenate([np.zeros(d), mix[:-d]]) * 0.85 + mix * 0.15], 1)
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
