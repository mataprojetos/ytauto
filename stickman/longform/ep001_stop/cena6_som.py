"""Som da cena 6 "Tuesday, 4:21 AM" (30 s), só por código (sem respiração, sem sons de telemóvel).

Quarto em silêncio (relógio) · garrafa a verter para o copo · flexões: um toque abafado no chão em cada uma ·
estores a subir (lâminas) e a manhã a entrar (pássaros, cidade ao longe) · fita-cola e palmada da lista ·
folha do calendário a virar · marcador a desenhar o círculo. Uso: python3 cena6_som.py saida.wav
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR, DUR = 44100, 30.0
N = int(SR * DUR)
rng = np.random.default_rng(61)
mix = np.zeros(N)
T_B, T_C, T_D, T_E = 4.5, 9.0, 17.0, 22.0
REPS = [9.6 + k * 0.72 for k in range(10)]
REPS = [r + max(0, k - 6) * 0.12 * (k - 6) for k, r in enumerate(REPS)]
T_BLINDS = (18.0, 19.6)
T_LIST, T_FLIP, T_CIRCLE = (22.2, 22.9), (23.7, 24.6), (25.2, 26.4)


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
room = f(np.cumsum(noise(DUR)) * 0.02, "low", 260)
room /= np.abs(room).max()
mix += room * 0.035
for k in range(int(T_B)):  # relógio só no primeiro plano
    put(f(noise(0.03), "band", [2600, 4200], 4) * env(int(0.03 * SR), 0.0004, 0.004), k + 0.02, 0.12)

# água a verter: jorro com o tom a subir à medida que o copo enche
a, b = T_B + 0.9, T_B + 3.5
n = int((b - a) * SR)
tt = np.arange(n) / SR
pour = np.zeros(n)
seg = int(0.05 * SR)
for k in range(0, n - seg, seg):
    fc = 500 + 900 * (k / n)
    pour[k:k + seg] += f(noise(0.05), "band", [fc * 0.7, fc * 1.4]) * np.hanning(seg)
put(pour * np.clip(tt / 0.2, 0, 1) * np.clip((b - a - tt) / 0.3, 0, 1), a, 0.06)
for k in range(5):  # "glub" curtos
    m = int(0.08 * SR)
    tt2 = np.arange(m) / SR
    put(np.sin(2 * np.pi * (300 + 200 * k / 5 + 400 * tt2 / 0.08) * tt2) * env(m, 0.005, 0.03), a + 0.3 + k * 0.45, 0.03)
put(f(noise(0.05), "low", 1500) * env(int(0.05 * SR), 0.001, 0.01), T_C - 0.6, 0.08)  # pousa o copo

# flexões: toque abafado das mãos/peito no fundo de cada uma + roçar da roupa
for k, r in enumerate(REPS):
    dur = 0.6 + max(0, k - 6) * 0.15
    m = int(0.14 * SR)
    tt2 = np.arange(m) / SR
    thud = np.sin(2 * np.pi * np.cumsum(70 * (1 + 0.5 * np.exp(-tt2 * 30))) / SR) * env(m, 0.003, 0.04)
    put(thud, r + dur / 2, 0.12 + 0.03 * (k >= 7))
    put(f(noise(0.25), "band", [300, 1500]) * np.hanning(int(0.25 * SR)), r + 0.05, 0.02)

# estores a subir: lâminas a bater + cordão
a, b = T_BLINDS
for x in np.arange(a, b, 0.07):
    put(f(noise(0.03), "band", [1500, 5000]) * env(int(0.03 * SR), 0.0005, 0.006), x + rng.uniform(-0.01, 0.01), 0.05)
put(f(noise(b - a), "band", [600, 2500]) * np.hanning(int((b - a) * SR)), a, 0.02)
# a manhã entra: pássaros e cidade ao longe, a crescer até ao fim
n = int((DUR - a) * SR)
tt = np.arange(n) / SR
morning = f(noise(DUR - a), "low", 260) * 0.02
for _ in range(int((DUR - a) * 2)):
    k = int(rng.uniform(0, DUR - a - 0.4) * SR)
    m = int(rng.uniform(0.06, 0.12) * SR)
    f0 = rng.uniform(2800, 4200)
    ch = np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(np.linspace(0, np.pi * rng.uniform(1, 3), m))) / SR)
    for r in range(rng.integers(1, 4)):
        q = k + r * int(0.11 * SR)
        if q + m < n:
            morning[q:q + m] += ch * np.hanning(m) * 0.02
put(morning * np.clip(tt / 1.5, 0, 1), a)

# a lista volta à parede: palmada + fita-cola
put(f(noise(0.25), "band", [300, 3000]) * env(int(0.25 * SR), 0.001, 0.03), T_LIST[1] - 0.05, 0.25)
for x in (T_LIST[1] + 0.25, T_LIST[1] + 0.5):
    put(f(noise(0.2), "band", [1500, 8000]) * (rng.random(int(0.2 * SR)) > 0.4) * np.hanning(int(0.2 * SR)), x, 0.07)
# folha do calendário a virar
put(f(noise(0.5), "band", [700, 5000]) * np.hanning(int(0.5 * SR)) * (0.6 + 0.4 * rng.random(int(0.5 * SR))), T_FLIP[0] + 0.1, 0.08)
# marcador a desenhar o círculo (chiar suave)
d = T_CIRCLE[1] - T_CIRCLE[0]
n = int(d * SR)
tt = np.arange(n) / SR
sq = f(noise(d), "band", [1500, 3500]) * 0.6 + 0.2 * np.sin(2 * np.pi * (1700 + 200 * np.sin(tt * 6)) * tt)
put(sq * np.hanning(n), T_CIRCLE[0], 0.035)

fi, fo = int(0.4 * SR), int(0.4 * SR)
mix[:fi] *= np.linspace(0, 1, fi)
mix[-fo:] *= np.linspace(1, 0, fo)
mix = f(mix, "high", 30)
mix = mix / np.abs(mix).max() * 0.6
d = int(0.011 * SR)
st = np.stack([mix, np.concatenate([np.zeros(d), mix[:-d]]) * 0.85 + mix * 0.15], 1)
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
