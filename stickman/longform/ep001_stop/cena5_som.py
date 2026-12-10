"""Som da cena 5 "4:20 AM" (22 s), só por código. Uso: python3 cena5_som.py saida.wav

Quarto à noite (frigorífico, relógio, scroll) · aviso de bateria fraca · o ecrã falha e apaga (estalido elétrico) ·
SILÊNCIO quase total, só respiração lenta e o relógio muito baixo · nada de música no momento da frase.
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR, DUR = 44100, 22.0
N = int(SR * DUR)
rng = np.random.default_rng(51)
mix = np.zeros(N)
T_B, T_WARN, T_DIE = 6.5, 6.9, 9.3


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
room = f(np.cumsum(noise(DUR)) * 0.02, "low", 280)
room /= np.abs(room).max()
fridge = np.sin(2 * np.pi * 50 * t) + 0.4 * np.sin(2 * np.pi * 100 * t)
duck = np.where(t < T_DIE, 1.0, 0.12)  # quando o ecrã morre, o quarto "desaparece"
mix += (room * 0.05 + fridge * 0.007) * duck

for k in range(int(DUR)):  # relógio
    n = int(0.03 * SR)
    put(f(noise(0.03), "band", [2600, 4200], 4) * env(n, 0.0004, 0.004), k + 0.02, 0.2 if k < T_DIE else 0.06)
for fl in (1.6, 3.0, 4.4, 5.6):  # scroll no plano da capa
    put(f(noise(0.05), "band", [1800, 5000]) * env(int(0.05 * SR), 0.001, 0.008), fl, 0.15)

# aviso de bateria fraca: dois tons descendentes, suaves
for k, fr in enumerate((880, 660)):
    n = int(0.3 * SR)
    tt = np.arange(n) / SR
    put(np.sin(2 * np.pi * fr * tt) * env(n, 0.005, 0.1), T_WARN + k * 0.16, 0.07)

# o ecrã falha (zumbidos curtos) e apaga com um estalido
for k in range(4):
    n = int(0.04 * SR)
    tt = np.arange(n) / SR
    put(f(np.sign(np.sin(2 * np.pi * 120 * tt)) + noise(0.04) * 0.3, "band", [100, 2000]) * np.hanning(n), T_DIE - 0.45 + k * 0.1, 0.05)
put(f(noise(0.06), "band", [800, 4000]) * env(int(0.06 * SR), 0.0005, 0.01), T_DIE, 0.3)
put(f(noise(0.3), "low", 200) * env(int(0.3 * SR), 0.002, 0.08), T_DIE, 0.15)

# silêncio: só respiração lenta, cada vez mais pesada
for t0 in np.arange(T_DIE + 1.2, DUR - 1.0, 3.6):
    put(f(noise(1.5), "band", [350, 1500]) * np.hanning(int(1.5 * SR)) ** 1.5, t0, 0.045)
    put(f(noise(1.8), "band", [220, 1000]) * np.hanning(int(1.8 * SR)) ** 1.5, t0 + 1.6, 0.04)
# um soluço/fungadela leve quando cai a lágrima
put(f(noise(0.35), "band", [500, 2500]) * np.hanning(int(0.35 * SR)) ** 2, 16.6, 0.05)

fi, fo = int(0.3 * SR), int(1.0 * SR)
mix[:fi] *= np.linspace(0, 1, fi)
mix[-fo:] *= np.linspace(1, 0, fo)
mix = f(mix, "high", 30)
mix = mix / np.abs(mix).max() * 0.6
d = int(0.011 * SR)
st = np.stack([mix, np.concatenate([np.zeros(d), mix[:-d]]) * 0.85 + mix * 0.15], 1)
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
