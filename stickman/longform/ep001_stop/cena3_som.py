"""Som da cena 3 "Monday" (25 s), só por código. Uso: python3 cena3_som.py saida.wav

Chuva fraca lá fora e quarto de madrugada · alarme do telemóvel (melodia de marimba) + vibração na mesa ·
edredão e expiração irritada · toque em Snooze e silêncio · toques de scroll e som abafado de vídeos ·
clique do ecrã a bloquear, respiração, zumbido grave e sopro no sorriso do reflexo · marcador a riscar o X.
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR, DUR = 44100, 25.0
N = int(SR * DUR)
rng = np.random.default_rng(31)
mix = np.zeros(N)
T_RING, T_TAP = 0.8, 6.6
T_C, T_OFF, T_REFL, T_SMIRK, T_E = 8.0, 14.0, 15.0, 16.3, 20.0
FLICKS = [10.8, 11.4, 11.95, 12.45, 12.9, 13.3, 13.65]
T_MARK = (21.2, 22.4)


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
# chuva fraca + tom de sala (mais abafado no plano do reflexo)
rain = f(noise(DUR), "band", [700, 6000]) * 0.02 + f(noise(DUR), "low", 350) * 0.015
room = f(np.cumsum(noise(DUR)) * 0.02, "low", 250)
room /= np.abs(room).max()
duck = np.where((t > T_OFF) & (t < T_E), 0.35, 1.0)
mix += (rain + room * 0.04) * duck
for _ in range(220):  # gotas na janela
    td = rng.uniform(0, DUR)
    fr = rng.uniform(2500, 6000)
    put(f(noise(0.02), "band", [fr * 0.85, fr * 1.15]) * env(int(0.02 * SR), 0.0003, 0.003), td, rng.uniform(0.02, 0.06) * (0.35 if T_OFF < td < T_E else 1))


# alarme: melodia de marimba em ciclo (para no toque em Snooze)
def marimba(fr, d=0.35):
    n = int(d * SR)
    tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * fr * tt) + 0.35 * np.sin(2 * np.pi * fr * 4 * tt) * np.exp(-tt * 30)
    return s * env(n, 0.002, 0.12)


notes = [784, 988, 1175, 988, 784, 1175, 1319, 1175]
tt, k = T_RING, 0
while tt < T_TAP:
    vol = 0.07 + 0.05 * min(1, (tt - T_RING) / 4)  # vai subindo
    put(marimba(notes[k % len(notes)]), tt, vol)
    tt += 0.16
    k += 1
    if k % 8 == 0:
        tt += 0.32
# vibração do telemóvel no tampo de madeira
for b0 in np.arange(T_RING, T_TAP, 1.0):
    n = int(0.5 * SR)
    tt_ = np.arange(n) / SR
    bz = np.sign(np.sin(2 * np.pi * 150 * tt_)) * 0.5 + f(noise(0.5), "band", [150, 600]) * 0.5
    put(f(bz, "low", 700) * np.hanning(n), b0, 0.05)
cut = int((T_TAP + 0.03) * SR)  # o alarme para seco
tail = int(0.05 * SR)
alarm_mask = np.ones(N)
alarm_mask[cut:cut + tail] = np.linspace(1, 0, tail)
alarm_mask[cut + tail:] = 0
# (o resto da mistura é somado depois do corte, para não ser afetado)
alarm = mix.copy() - (rain + room * 0.04) * duck
mix = (rain + room * 0.04) * duck + alarm * alarm_mask

# edredão + expiração irritada + toque no ecrã
d = 1.0
n = int(d * SR)
put(f(noise(d), "band", [300, 2500]) * np.hanning(n), 2.2, 0.08)
put(f(noise(0.9), "band", [300, 1200]) * np.hanning(int(0.9 * SR)) ** 1.5, 2.9, 0.08)
put(f(noise(1.0), "band", [300, 2500]) * np.hanning(int(1.0 * SR)), 5.4, 0.06)
put(f(noise(0.04), "band", [1500, 4500]) * env(int(0.04 * SR), 0.0005, 0.006), T_TAP, 0.3)

# empurra o edredão (8,0–8,9) e agarra o telemóvel na mesa de cabeceira (9,55) + puxa-o (arrasto curto)
put(f(noise(1.0), "band", [250, 2200]) * np.hanning(int(1.0 * SR)), 7.95, 0.10)
put(f(noise(0.06), "band", [500, 2500]) * env(int(0.06 * SR), 0.001, 0.012), 9.55, 0.3)
put(f(noise(0.25), "band", [800, 3500]) * np.hanning(int(0.25 * SR)), 9.6, 0.05)
put(f(noise(0.7), "band", [250, 1800]) * np.hanning(int(0.7 * SR)), 9.7, 0.05)

# scroll: toques no vidro + som abafado dos vídeos (muda a cada scroll)
for fl in FLICKS:
    put(f(noise(0.05), "band", [1800, 5000]) * env(int(0.05 * SR), 0.001, 0.008), fl, 0.15)
segs = [10.4] + FLICKS + [T_OFF]
for a, b in zip(segs, segs[1:]):
    d = b - a
    n = int(d * SR)
    tt_ = np.arange(n) / SR
    tone = rng.choice([180, 220, 260, 140])
    vid = f(noise(d) * (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(2, 5) * tt_)) + 0.3 * np.sin(2 * np.pi * tone * tt_), "band", [200, 900])
    put(vid * np.hanning(n) ** 0.3, a, 0.025)

# o ecrã bloqueia: clique, respiração, zumbido grave e sopro no sorriso
put(f(noise(0.04), "band", [1200, 3500]) * env(int(0.04 * SR), 0.0005, 0.006), T_OFF, 0.3)
for t0 in np.arange(T_OFF + 0.4, T_E, 3.0):
    put(f(noise(1.3), "band", [400, 1700]) * np.hanning(int(1.3 * SR)) ** 1.5, t0, 0.05)
    put(f(noise(1.5), "band", [250, 1100]) * np.hanning(int(1.5 * SR)) ** 1.5, t0 + 1.4, 0.04)
n = int((T_E - T_REFL + 0.6) * SR)
tt_ = np.arange(n) / SR
drone = sum(np.sin(2 * np.pi * fr * tt_ + rng.uniform(0, 6)) for fr in (49, 49.6, 73.4, 98.7))
drone = f(drone, "low", 300) * np.clip(tt_ / 2.0, 0, 1) * np.clip((T_E + 0.6 - T_REFL - tt_) / 0.6, 0, 1)
put(drone, T_REFL, 0.012)
put(f(noise(1.5), "band", [2500, 7000]) * np.hanning(int(1.5 * SR)) ** 2, T_SMIRK - 0.1, 0.03)

# marcador a riscar o X (2 traços com chiar) + folha a abanar
for k in range(2):
    a = T_MARK[0] + k * (T_MARK[1] - T_MARK[0]) / 2
    d = (T_MARK[1] - T_MARK[0]) / 2 * 0.85
    n = int(d * SR)
    tt_ = np.arange(n) / SR
    squeak = f(noise(d), "band", [1500, 4000]) * 0.6 + 0.3 * np.sin(2 * np.pi * (1800 + 300 * tt_ / d) * tt_)
    put(squeak * np.hanning(n), a, 0.06)
put(f(noise(0.6), "band", [400, 3000]) * np.hanning(int(0.6 * SR)), T_E + 0.3, 0.04)

fi, fo = int(0.3 * SR), int(0.5 * SR)
mix[:fi] *= np.linspace(0, 1, fi)
mix[-fo:] *= np.linspace(1, 0, fo)
mix = f(mix, "high", 30)
mix = mix / np.abs(mix).max() * 0.6
d = int(0.011 * SR)
st = np.stack([mix, np.concatenate([np.zeros(d), mix[:-d]]) * 0.85 + mix * 0.15], 1)
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
