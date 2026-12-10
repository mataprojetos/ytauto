"""Som da cena 4 "The Loop" (31 s), só por código. Uso: python3 cena4_som.py saida.wav

Cada corte muda o som do sítio: chuva · verão (pássaros e trânsito) · outono (vento e folhas) · neve (silêncio abafado).
Um "tique" seco em cada corte, toques de scroll e um aviso suave em cada notificação. No último plano tudo se apaga.
"""
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR, DUR = 44100, 31.0
N = int(SR * DUR)
rng = np.random.default_rng(41)
mix = np.zeros(N)
SHOT_T = [0.0, 2.5, 5.0, 7.5, 10.0, 12.5, 15.0, 17.5, 20.0, 22.5, 25.0, 27.5, DUR]
SEASON = ["rain"] * 3 + ["summer"] * 3 + ["autumn"] * 3 + ["snow"] * 3
NOTIFS = [5.5, 10.5, 15.5, 20.5, 25.5]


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


def ambience(season, d):
    n = int(d * SR)
    tt = np.arange(n) / SR
    if season == "rain":
        s = f(noise(d), "band", [700, 6000]) * 0.03 + f(noise(d), "low", 350) * 0.02
        for _ in range(int(d * 14)):
            k = rng.integers(0, max(1, n - 900))
            fr = rng.uniform(2500, 6000)
            s[k:k + 882] += f(noise(0.02), "band", [fr * 0.85, fr * 1.15]) * env(882, 0.0003, 0.003) * 0.06
        return s
    if season == "summer":
        s = f(noise(d), "low", 250) * 0.025  # trânsito ao longe
        for _ in range(int(d * 2.5)):  # pássaros: chilreios curtos
            k = int(rng.uniform(0, d - 0.4) * SR)
            m = int(rng.uniform(0.06, 0.12) * SR)
            f0 = rng.uniform(2800, 4200)
            ch = np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(np.linspace(0, np.pi * rng.uniform(1, 3), m))) / SR)
            for r in range(rng.integers(1, 4)):
                a = k + r * int(0.11 * SR)
                if a + m < n:
                    s[a:a + m] += ch * np.hanning(m) * 0.03
        return s
    if season == "autumn":
        wind = f(noise(d), "band", [200, 1200]) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.4 * tt + rng.uniform(0, 6))) * 0.04
        leaves = f(noise(d), "band", [2500, 7000]) * (rng.random(n) > 0.97) * 0.05
        return wind + leaves
    # neve: quase silêncio, vento muito suave e abafado
    return f(noise(d), "band", [120, 600]) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * tt)) * 0.02


for i, (a, b) in enumerate(zip(SHOT_T, SHOT_T[1:])):
    d = b - a
    s = ambience(SEASON[i], d + 0.05)
    n = len(s)
    fade = int(0.02 * SR)
    s[:fade] *= np.linspace(0, 1, fade)
    s[-fade:] *= np.linspace(1, 0, fade)
    if i == len(SHOT_T) - 2:  # último plano: o som vai-se apagando
        s *= np.linspace(1, 0.15, n)
    put(s, a)
    # toques de scroll dentro do plano
    for off in (0.6, 1.6):
        if a + off < b:
            put(f(noise(0.05), "band", [1800, 5000]) * env(int(0.05 * SR), 0.001, 0.008), a + off, 0.08)

# "tique" seco em cada corte (como o virar de uma página do calendário)
for a in SHOT_T[1:-1]:
    put(f(noise(0.05), "band", [600, 2500]) * env(int(0.05 * SR), 0.0005, 0.01), a, 0.18)
    put(f(noise(0.08), "low", 300) * env(int(0.08 * SR), 0.001, 0.02), a, 0.12)

# notificações: aviso curto e suave (dois tons)
for tn in NOTIFS:
    for k, fr in enumerate((1047, 1568)):
        n = int(0.25 * SR)
        tt = np.arange(n) / SR
        put(np.sin(2 * np.pi * fr * tt) * env(n, 0.004, 0.08), tn + k * 0.09, 0.05)

# batimento grave muito baixo no último plano (o peso do ano perdido)
for k, t0 in enumerate(np.arange(27.8, DUR - 0.3, 1.1)):
    n = int(0.18 * SR)
    tt = np.arange(n) / SR
    th = np.sin(2 * np.pi * np.cumsum(46 * (1 + 0.6 * np.exp(-tt * 40))) / SR) * env(n, 0.004, 0.05)
    put(th, t0, 0.07)
    put(th, t0 + 0.22, 0.045)

fi, fo = int(0.2 * SR), int(0.5 * SR)
mix[:fi] *= np.linspace(0, 1, fi)
mix[-fo:] *= np.linspace(1, 0, fo)
mix = f(mix, "high", 30)
mix = mix / np.abs(mix).max() * 0.6
d = int(0.011 * SR)
st = np.stack([mix, np.concatenate([np.zeros(d), mix[:-d]]) * 0.85 + mix * 0.15], 1)
wavfile.write(sys.argv[1], SR, (st * 32767).astype(np.int16))
