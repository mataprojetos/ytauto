"""Efeitos sonoros mínimos sintetizados em numpy (sem ficheiros externos): raspar de tijolo contínuo,
batimento cardíaco, pancada seca (thud), impacto grave (boom) e estilhaçar (tijolos/luz).
Volumes baixos: o dono junta a música na app do YouTube (os efeitos não podem lutar com ela).

    mix = Mix(30.0); mix.add(heartbeat(), 8.2, gain_db=-21); write_wav("x.wav", mix.render())
"""
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


def _band(x, lo, hi, order=2):
    nyq = SR / 2
    if lo <= 0:
        sos = butter(order, hi / nyq, "low", output="sos")
    elif hi >= nyq:
        sos = butter(order, lo / nyq, "high", output="sos")
    else:
        sos = butter(order, [lo / nyq, hi / nyq], "band", output="sos")
    return sosfilt(sos, x).astype(np.float32)


def _env(n, attack, decay):
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return (a * np.exp(-t / max(decay, 1e-4))).astype(np.float32)


def _sweep(n, f0, f1, k=6.0):
    t = np.arange(n) / SR
    dur = n / SR
    f = f1 + (f0 - f1) * np.exp(-k * t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph).astype(np.float32)


class Mix:
    def __init__(self, dur):
        self.buf = np.zeros((int(dur * SR) + 1, 2), np.float32)

    def add(self, sig, t0, gain_db=0.0, pan=0.0):
        g = 10 ** (gain_db / 20)
        if sig.ndim == 1:
            a = (pan + 1) * np.pi / 4
            st = np.stack([sig * np.cos(a), sig * np.sin(a)], 1) * np.sqrt(2)
        else:
            st = sig
        i0 = int(round(t0 * SR))
        if i0 < 0:
            st = st[-i0:]
            i0 = 0
        n = min(len(st), len(self.buf) - i0)
        if n > 0:
            self.buf[i0:i0 + n] += st[:n] * g

    def render(self, peak_db=-6.0):
        out = self.buf.copy()
        lim = 10 ** (peak_db / 20)
        pk = float(np.abs(out).max()) + 1e-9
        if pk > lim:
            out *= lim / pk
        fade = int(0.004 * SR)                     # corte seco no fim sem estalido
        out[-fade:] *= np.linspace(1, 0, fade)[:, None]
        return out


def write_wav(path, stereo):
    data = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


# ---------- sons ----------
def scrape(dur, ts, level, seed=0):
    """Raspar grave e contínuo de tijolo no chão; `level` (0..1) por instante `ts` (curva da velocidade)."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    x = rng.standard_normal(n).astype(np.float32)
    body = _band(x, 90, 650, 2) * 0.9 + _band(x, 900, 2600, 2) * 0.18
    grit = np.zeros(n, np.float32)                 # grãozinhos (pedra a ranger)
    for i in rng.integers(0, n - 2000, int(dur * 70)):
        L = int(rng.uniform(0.002, 0.009) * SR)
        grit[i:i + L] += rng.standard_normal(L).astype(np.float32) * np.exp(-np.arange(L) / (L / 3)) * rng.uniform(0.2, 1)
    grit = _band(grit, 300, 3200, 2)
    lfo = _band(rng.standard_normal(n).astype(np.float32), 0.5, 9, 1)
    lfo = 0.65 + 0.35 * lfo / (np.abs(lfo).max() + 1e-6)
    sig = (body + 0.6 * grit) * lfo
    env = np.interp(np.arange(n) / SR, ts, level).astype(np.float32)
    env = _band(env, 0, 25, 1)                     # sem degraus
    sig *= np.clip(env, 0, 1)
    return sig / (np.abs(sig).max() + 1e-6)


def heartbeat(amp=1.0):
    """Lub-dub grave e curto (sem tom musical forte)."""
    n = int(0.45 * SR)
    lub = _sweep(int(0.16 * SR), 68, 44, 5) * _env(int(0.16 * SR), 0.004, 0.045)
    dub = _sweep(int(0.14 * SR), 74, 52, 5) * _env(int(0.14 * SR), 0.003, 0.035) * 0.72
    out = np.zeros(n, np.float32)
    out[:len(lub)] += lub
    i = int(0.17 * SR)
    out[i:i + len(dub)] += dub
    rng = np.random.default_rng(3)
    click = _band(rng.standard_normal(int(0.012 * SR)).astype(np.float32), 0, 900, 2) * _env(int(0.012 * SR), 0.0005, 0.003)
    out[:len(click)] += 0.25 * click
    return out * amp / (np.abs(out).max() + 1e-6)


def thud(dur=0.6, freq=80, seed=0):
    """Pancada seca de parede a ceder/bater (grave + migalhas de pedra)."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    low = _sweep(n, freq * 1.4, freq * 0.7, 7) * _env(n, 0.002, 0.10)
    noise = rng.standard_normal(n).astype(np.float32)
    crunch = _band(noise, 250, 2200, 2) * _env(n, 0.001, 0.05)
    rub = _band(noise, 60, 400, 2) * _env(n, 0.003, 0.16)
    out = low + 0.45 * crunch + 0.5 * rub
    return out / (np.abs(out).max() + 1e-6)


def boom(dur=2.0, seed=0, pitch=1.0):
    """Impacto grave do drop: sub a descer + estrondo filtrado + estalo curto (estéreo largo)."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    sub = _sweep(n, 78 * pitch, 30 * pitch, 5) * _env(n, 0.003, 0.55)
    noise = rng.standard_normal(n).astype(np.float32)
    rumble = _band(noise, 25, 260, 2) * _env(n, 0.002, 0.35)
    crack = _band(noise, 900, 9000, 2) * _env(n, 0.0005, 0.018)
    mono = sub + 0.7 * rumble + 0.35 * crack
    mono /= np.abs(mono).max() + 1e-6
    d = int(0.011 * SR)                            # alargar: o lado direito ligeiramente atrasado
    right = np.concatenate([np.zeros(d, np.float32), mono[:-d]])
    return np.stack([mono, 0.85 * mono + 0.15 * right], 1)


def shatter(dur=2.0, seed=0, bright=1.0):
    """Parede a rebentar em tijolos de luz: muitos grãos (pedra + vidro), sopro a descer e pancada."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros((n, 2), np.float32)
    for _ in range(int(320 * bright) + 60):
        t0 = rng.exponential(0.22)
        if t0 > dur - 0.1:
            continue
        L = int(rng.uniform(0.008, 0.06) * SR)
        i = int(t0 * SR)
        L = min(L, n - i)
        if L < 32:
            continue
        g = rng.standard_normal(L).astype(np.float32)
        if rng.random() < 0.55 * bright:
            fc = rng.uniform(2500, 8500)
            g = _band(g, fc * 0.8, min(fc * 1.25, SR / 2 - 100), 2)
        else:
            fc = rng.uniform(300, 1600)
            g = _band(g, fc * 0.7, fc * 1.5, 2)
        g *= np.exp(-np.arange(L) / (L / 4)) * rng.uniform(0.3, 1.0) * np.exp(-t0 * 1.8)
        p = rng.uniform(-0.8, 0.8)
        a = (p + 1) * np.pi / 4
        out[i:i + L, 0] += g * np.cos(a)
        out[i:i + L, 1] += g * np.sin(a)
    whoosh = _band(rng.standard_normal(n).astype(np.float32), 400, 5000, 2) * _env(n, 0.02, 0.35)
    out += 0.35 * np.stack([whoosh, whoosh], 1)
    t = thud(min(dur, 0.8), 70, seed + 1)
    out[:len(t)] += 0.6 * np.stack([t, t], 1)
    return out / (np.abs(out).max() + 1e-6)
