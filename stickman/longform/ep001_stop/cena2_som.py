"""Som da cena 2 "Sunday Night" (30 s), só por código. Uso: python3 cena2_som.py saida.wav

Quarto à noite com trânsito distante · caneta a escrever (rabiscos no plano A; cada linha da lista no plano B) ·
folha arrancada · palmada na parede + 2 fitas-cola · toque no ecrã + som de confirmação do alarme ·
edredão, suspiro satisfeito · clique do candeeiro a apagar · noite calma (vento leve).
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

OFF = 4.2
SR, DUR = 44100, 30.0 - OFF
N = int(SR * DUR)
rng = np.random.default_rng(21)
mix = np.zeros(N)
T_B, T_C, T_D, T_E = 8.0 - OFF, 16.5 - OFF, 21.5 - OFF, 25.5 - OFF
# sem som de escrita no plano A (pedido do dono); só no plano da folha, mais baixo e suave
WRITES = [(8.3 - OFF, 9.3 - OFF, 1.0)] + [(t0 - OFF, t0 - OFF + 1.4, 1.0) for t0 in (9.5, 11.1, 12.7, 14.3)]
T_SLAP, T_TAPE1, T_TAPE2, T_TOGGLE, T_LAMP_OFF = 16.9 - OFF, 17.45 - OFF, 17.75 - OFF, 22.6 - OFF, 28.2 - OFF
T_THINK = 0.9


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
# ambiente: tom de sala + trânsito ao longe (mais baixo depois do candeeiro apagar)
room = f(np.cumsum(noise(DUR)) * 0.02, "low", 260)
room /= np.abs(room).max()
traffic = f(noise(DUR), "low", 220) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.07 * t))
amb = room * 0.045 + traffic * 0.012
mix += amb * np.where(t < T_LAMP_OFF, 1.0, 0.6)

# caneta: riscos curtos com ritmo de escrita
for (a, b, g) in WRITES:
    tt = a
    while tt < b:
        d = rng.uniform(0.06, 0.18)
        n = int(d * SR)
        stroke = f(noise(d), "band", [1800, 4500], 2) * np.hanning(n) * (0.6 + 0.4 * rng.random())
        put(stroke, tt, 0.018 * g)
        tt += d + rng.uniform(0.02, 0.07)

# toques da caneta no queixo + "pop" muito suave da nuvem de pensamento
for k in range(3):
    put(f(noise(0.03), "band", [800, 2500]) * env(int(0.03 * SR), 0.0005, 0.006), 0.25 + k * 0.9, 0.08)
for k, fr in enumerate((660, 990)):
    n = int(0.3 * SR)
    tt_ = np.arange(n) / SR
    put(np.sin(2 * np.pi * fr * tt_) * env(n, 0.01, 0.12), T_THINK + 0.3 + k * 0.08, 0.035)

# folha arrancada do bloco (antes do corte para a parede)
d = 0.55
n = int(d * SR)
rip = f(noise(d), "band", [1200, 6000]) * (rng.random(n) > 0.55) * np.linspace(0.4, 1, n) * np.hanning(n)
put(rip, 16.15 - OFF, 0.35)
# palmada na parede
n = int(0.25 * SR)
slap = f(noise(0.25), "band", [300, 3000]) * env(n, 0.001, 0.03) + f(noise(0.25), "low", 200) * env(n, 0.002, 0.05)
put(slap, T_SLAP, 0.5)
# fita-cola (2x)
for tt in (T_TAPE1, T_TAPE2):
    d = 0.22
    n = int(d * SR)
    tape = f(noise(d), "band", [1500, 8000]) * (rng.random(n) > 0.4) * np.hanning(n)
    put(tape, tt - 0.12, 0.18)
    put(f(noise(0.05), "band", [600, 2500]) * env(int(0.05 * SR), 0.001, 0.01), tt, 0.25)

# toque no ecrã + confirmação do alarme (dois tons suaves)
put(f(noise(0.04), "band", [1500, 4500]) * env(int(0.04 * SR), 0.0005, 0.006), T_TOGGLE, 0.25)
for k, fr in enumerate((880, 1320)):
    n = int(0.22 * SR)
    tt = np.arange(n) / SR
    put(np.sin(2 * np.pi * fr * tt) * env(n, 0.005, 0.07), T_TOGGLE + 0.08 + k * 0.11, 0.08)

# edredão a ajeitar + suspiro satisfeito
d = 1.2
n = int(d * SR)
put(f(noise(d), "band", [300, 2500]) * np.hanning(n) ** 0.8, T_E + 0.1, 0.07)
d = 1.6
n = int(d * SR)
sigh = f(noise(d), "band", [350, 1400]) * (np.hanning(n) ** 1.2) * np.linspace(1, 0.4, n)
pass  # (sem suspiro sintetizado)

# candeeiro: clique do interruptor
n = int(0.05 * SR)
put(f(noise(0.05), "band", [1800, 6000]) * env(n, 0.0004, 0.004), T_LAMP_OFF - 0.02, 0.4)
put(f(noise(0.08), "low", 400) * env(int(0.08 * SR), 0.001, 0.015), T_LAMP_OFF, 0.25)
# noite: vento leve lá fora
wind = f(noise(DUR - T_LAMP_OFF), "band", [200, 900]) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * np.arange(int((DUR - T_LAMP_OFF) * SR)) / SR))
put(wind * np.linspace(0, 1, len(wind)) ** 0.5, T_LAMP_OFF, 0.02)

fi, fo = int(0.3 * SR), int(0.6 * SR)
mix[:fi] *= np.linspace(0, 1, fi)
mix[-fo:] *= np.linspace(1, 0, fo)
mix = f(mix, "high", 30)
mix = mix / np.abs(mix).max() * 0.6
d = int(0.011 * SR)
st = np.stack([mix, np.concatenate([np.zeros(d), mix[:-d]]) * 0.85 + mix * 0.15], 1)
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
