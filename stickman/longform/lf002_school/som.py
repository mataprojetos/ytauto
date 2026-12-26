"""LF002 · som por capítulo: voz Kokoro (crua, só convertida de 24 para 48 kHz) + ambiente de cada sítio por código,
BAIXO e nada intrusivo. Sem música, sem respiração sintetizada, sem sons de telemóvel (regras dos longos).

    audio = cap_audio(1)      # estéreo float32, 48 kHz, com a duração do capítulo
"""
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from lib import sfx   # noqa: E402

SR = sfx.SR
RNG = np.random.default_rng(2)


def noise(dur, seed=None):
    rng = RNG if seed is None else np.random.default_rng(seed)
    return rng.standard_normal(int(round(dur * SR))).astype(np.float32)


def env_between(n, a, b, fade=0.25):
    """Envelope 0..1 entre a e b segundos (amostras de 0 a n), com fades."""
    t = np.arange(n) / SR
    return np.clip(np.minimum((t - a) / fade + 1, (b - t) / fade + 1), 0, 1).astype(np.float32) * \
        ((t > a - fade) & (t < b + fade))


def slow_lfo(n, rate, depth, seed):
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    return (1 - depth + depth * (0.5 + 0.5 * np.sin(2 * np.pi * rate * t + rng.uniform(0, 6)))).astype(np.float32)


# ---------------------------------------------------------------- camadas de ambiente (duração inteira)
def room_tone(n):
    return sfx._band(noise(n / SR), 50, 260, 2) * 0.8


def hospital_hum(n):
    t = np.arange(n) / SR
    hum = (np.sin(2 * np.pi * 100 * t) * 0.25 + np.sin(2 * np.pi * 200 * t) * 0.08).astype(np.float32)
    return hum * 0.25 + sfx._band(noise(n / SR), 80, 600, 2) * 0.6


def wind(n, seed=3):
    return sfx._band(noise(n / SR, seed), 150, 1200, 2) * slow_lfo(n, 0.11, 0.6, seed)


def traffic_far(n, seed=4):
    base = sfx._band(noise(n / SR, seed), 40, 350, 2) * slow_lfo(n, 0.05, 0.5, seed)
    return base


def crowd_far(n, seed=5):
    """Murmúrio de vozes ao longe (alunos): ruído na banda da voz com modulação silábica, muito baixo."""
    x = sfx._band(noise(n / SR, seed), 300, 1800, 2)
    m = slow_lfo(n, 3.1, 0.5, seed) * slow_lfo(n, 4.7, 0.4, seed + 1) * slow_lfo(n, 0.3, 0.4, seed + 2)
    return x * m


def bus_engine(n):
    t = np.arange(n) / SR
    eng = (np.sin(2 * np.pi * 42 * t) + 0.5 * np.sin(2 * np.pi * 84 * t)).astype(np.float32) * 0.3
    return eng + sfx._band(noise(n / SR), 60, 500, 2) * 0.9


# ---------------------------------------------------------------- sons pontuais
def beep(gain=1.0):
    n = int(0.11 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 980 * t) * np.minimum(1, t / 0.004) * np.minimum(1, (0.11 - t) / 0.01) * gain
            ).astype(np.float32)


def step(seed, soft=True):
    """Passo leve (sapato/ténis): pancada grave curta + roçar."""
    th = sfx.thud(0.14, 95 if soft else 120, seed=seed)
    sc = sfx._band(noise(0.08, seed), 1500, 6000, 2) * sfx._env(int(0.08 * SR), 0.002, 0.02)
    out = th.copy()
    out[:len(sc)] += sc * 0.25
    return out


def grass_step(seed):
    return sfx._band(noise(0.16, seed), 800, 5000, 2) * sfx._env(int(0.16 * SR), 0.01, 0.05)


def door_latch():
    click = sfx._band(noise(0.04), 1500, 7000, 2) * sfx._env(int(0.04 * SR), 0.0005, 0.008)
    th = sfx.thud(0.25, 140, seed=11)
    out = th * 0.6
    out[:len(click)] += click
    return out


def door_swish(dur=0.9):
    n = int(dur * SR)
    return sfx._band(noise(dur), 200, 1500, 2) * np.sin(np.linspace(0, np.pi, n)).astype(np.float32) ** 2


def ball_bounce(seed, hard=1.0):
    th = sfx.thud(0.22, 150, seed=seed) * hard
    return th


def rim_clang():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    tone = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((620, 1.0), (1530, 0.5), (2710, 0.3)))
    out = (tone * np.exp(-t / 0.22)).astype(np.float32) * 0.5
    th = sfx.thud(0.2, 160, seed=8) * 0.6
    out[:len(th)] += th
    return out


def steps_from_walk(mix, wk, t0, t1, gain_db, fn=step, age_offset=0.0):
    """Um passo em cada contacto de pé (s atravessa n + 0,5) do trajeto `wk` entre t0 e t1."""
    ts = np.arange(t0, t1, 1 / 200)
    ss = np.array([wk.S(t) for t in ts])
    k = 0
    for i in range(1, len(ts)):
        if np.floor(ss[i] - 0.5) > np.floor(ss[i - 1] - 0.5) and ss[i] - ss[i - 1] > 1e-4:
            mix.add(fn(k + 31), ts[i], gain_db=gain_db + RNG.uniform(-2, 1), pan=RNG.uniform(-0.2, 0.2))
            k += 1


def add_voice(mix, cap, at):
    p = os.path.join(HERE, "voz", f"cap{cap:02d}.wav")
    a, sr = sf.read(p, dtype="float32")
    a = resample_poly(a, SR // 1000 * 1, sr // 1000).astype(np.float32) if sr != SR else a
    mix.add(a, at, gain_db=0.0)


# ---------------------------------------------------------------- capítulos
def cap00_audio(m):
    mix = sfx.Mix(m.DUR)
    n = len(mix.buf)
    # bip do monitor (o mesmo voltará no cap. 7)
    tk = m.ECG_T0
    while tk < 10.3:
        mix.add(beep(), tk, gain_db=-19 if tk > 3.5 else -16)
        tk += m.ECG_PER
    mix.add(hospital_hum(n) * env_between(n, 3.2, 10.4, 0.5), 0.0, gain_db=-38)
    mix.add(door_latch(), 5.62, gain_db=-28, pan=-0.5)
    mix.add(door_swish(0.9), 5.65, gain_db=-34, pan=-0.5)
    # sem passos do médico (pedido do dono: o som dos passos no hospital incomodava)
    return mix


def cap01_audio(m):
    mix = sfx.Mix(m.DUR)
    n = len(mix.buf)
    street = (wind(n) * 0.6 + traffic_far(n) * 0.8) * env_between(n, 0.0, 11.6, 0.15)
    mix.add(street, 0.0, gain_db=-34)
    steps_from_walk(mix, m.WALK11, 0.0, 5.2, -36, fn=grass_step)
    for k, tt in enumerate(np.arange(5.45, 8.2, 0.55)):          # mãos e joelhos na erva
        mix.add(grass_step(60 + k), tt, gain_db=-38)
    steps_from_walk(mix, m.E_RUN, 9.25, 11.6, -36, fn=grass_step)
    steps_from_walk(mix, m.R_RUN, 9.15, 11.6, -36, fn=grass_step)
    mix.add(crowd_far(n) * env_between(n, 11.6, 14.8, 0.12), 0.0, gain_db=-38)
    mix.add(wind(n, 8) * env_between(n, 11.6, 14.8, 0.12), 0.0, gain_db=-40)
    mix.add(bus_engine(n) * env_between(n, 14.8, 15.7, 0.08), 0.0, gain_db=-32)
    mix.add(traffic_far(n, 9) * env_between(n, 15.7, 19.9, 0.12), 0.0, gain_db=-34)
    mix.add(ball_bounce(3, 0.8), m.T_SHOT - 0.75, gain_db=-30)
    mix.add(ball_bounce(4, 0.8), m.T_SHOT - 0.40, gain_db=-30)
    mix.add(rim_clang(), m.T_RIM, gain_db=-27)
    mix.add(ball_bounce(5, 1.0), m.T_RIM + 0.80, gain_db=-28)
    mix.add(ball_bounce(6, 0.6), m.T_RIM + 1.25, gain_db=-32)
    night = (traffic_far(n, 12) * 0.9 + wind(n, 13) * 0.5) * env_between(n, 19.9, m.DUR - 0.6, 0.15)
    night *= np.clip((m.DUR - 0.2 - np.arange(n) / SR) / 1.5, 0, 1).astype(np.float32)   # apaga com o fade
    mix.add(night, 0.0, gain_db=-34)
    add_voice(mix, 1, m.VO_AT)
    return mix


def mailbox_lid(seed=0):
    th = sfx.thud(0.18, 220, seed=seed) * 0.7
    tk = sfx._band(noise(0.03, seed), 2000, 7000, 2) * sfx._env(int(0.03 * SR), 0.0005, 0.006)
    th[:len(tk)] += tk * 0.6
    return th


def paper(dur=0.4, seed=0):
    n = int(dur * SR)
    x = sfx._band(noise(dur, seed), 1500, 7000, 2)
    return x * (0.4 + 0.6 * np.abs(np.sin(np.linspace(0, 7, n)))).astype(np.float32) * \
        np.sin(np.linspace(0, np.pi, n)).astype(np.float32)


def fridge_hum(n):
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 50 * t) * 0.3 + np.sin(2 * np.pi * 150 * t) * 0.08).astype(np.float32) + \
        sfx._band(noise(n / SR, 21), 80, 400, 2) * 0.4


def clock_tick(n, t0, t1):
    out = np.zeros(n, np.float32)
    tk = sfx._band(noise(0.012, 5), 2500, 8000, 2) * sfx._env(int(0.012 * SR), 0.0003, 0.003)
    t = t0
    while t < t1:
        i = int(t * SR)
        out[i:i + len(tk)] += tk
        t += 1.0
    return out


def train_idle(n, seed=30):
    return sfx._band(noise(n / SR, seed), 40, 250, 2) * 0.8 + sfx._band(noise(n / SR, seed + 1), 300, 1200, 2) * 0.15


def train_depart(dur, seed=31):
    """Comboio a arrancar: ronco grave a subir + ritmo das rodas a acelerar."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    rumble = sfx._band(noise(dur, seed), 40, 300, 2) * np.clip(t / 1.0, 0, 1).astype(np.float32)
    clacks = np.zeros(n, np.float32)
    tc, k = 0.6, 0
    while tc < dur:
        i = int(tc * SR)
        th = sfx.thud(0.08, 160, seed=seed + k) * 0.5
        clacks[i:i + len(th)] += th[:max(0, n - i)]
        tc += max(0.12, 0.7 - 0.25 * tc)
        k += 1
    return rumble + clacks


def cap02_audio(m):
    mix = sfx.Mix(m.DUR)
    n = len(mix.buf)
    street = (wind(n, 40) * 0.6 + traffic_far(n, 41) * 0.8) * env_between(n, 0.0, 21.2, 0.12)
    mix.add(street, 0.0, gain_db=-35)
    steps_from_walk(mix, m.POST_WALK, 0.0, 4.2, -36)
    mix.add(mailbox_lid(1), 4.55, gain_db=-30)
    mix.add(mailbox_lid(2), 5.45, gain_db=-31)
    mix.add(mailbox_lid(3), 6.65, gain_db=-30)
    mix.add(mailbox_lid(4), 7.55, gain_db=-31)
    steps_from_walk(mix, m.E_OUT, 13.4, 16.4, -37, fn=grass_step)
    steps_from_walk(mix, m.R_OUT, 13.4, 16.5, -37, fn=grass_step)
    mix.add(mailbox_lid(5), 16.6, gain_db=-32, pan=-0.4)
    mix.add(mailbox_lid(6), 16.7, gain_db=-32, pan=0.4)
    mix.add(paper(0.6, 7), m.OPEN_E + 0.05, gain_db=-30)
    mix.add(paper(0.6, 8), m.OPEN_R + 0.05, gain_db=-30)
    mix.add(sfx.thud(0.25, 120, seed=12), 25.2, gain_db=-31)       # o resultado aparece (só imagem, sem voz)
    mix.add(sfx.thud(0.25, 100, seed=13), 27.6, gain_db=-31)
    warm = env_between(n, 21.2, 23.2, 0.06) + env_between(n, 25.2, 27.6, 0.06) + env_between(n, 29.8, 35.6, 0.08)
    cold = env_between(n, 23.2, 25.2, 0.06) + env_between(n, 27.6, 29.8, 0.06) + env_between(n, 35.6, 44.4, 0.08)
    mix.add(fridge_hum(n) * np.clip(warm, 0, 1), 0.0, gain_db=-40)
    mix.add(fridge_hum(n) * np.clip(cold, 0, 1), 0.0, gain_db=-44)
    mix.add(clock_tick(n, 35.9, 44.3), 0.0, gain_db=-36)
    night = (traffic_far(n, 42) * 0.9 + wind(n, 43) * 0.5) * env_between(n, 44.4, 47.4, 0.12)
    mix.add(night, 0.0, gain_db=-34)
    mix.add(train_idle(n) * env_between(n, 47.4, 56.5, 0.12), 0.0, gain_db=-36)
    mix.add(crowd_far(n, 44) * env_between(n, 47.4, 56.2, 0.12), 0.0, gain_db=-42)
    dep = train_depart(2.2)
    dep *= np.clip((2.2 - np.arange(len(dep)) / SR) / 1.2, 0, 1).astype(np.float32)
    mix.add(dep, 56.3, gain_db=-32)
    add_voice(mix, 2, m.VO_AT)
    return mix


def alarm_beeps(dur):
    """Despertador: pares de bips curtos (baixo)."""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    t = 0.0
    while t < dur - 0.2:
        for dt in (0.0, 0.14):
            i = int((t + dt) * SR)
            m = int(0.08 * SR)
            tt = np.arange(m) / SR
            out[i:i + m] += (np.sin(2 * np.pi * 1760 * tt) * np.minimum(1, tt / 0.003) *
                             np.minimum(1, (0.08 - tt) / 0.01))[:max(0, n - i)].astype(np.float32)
        t += 0.55
    return out


def key_taps(dur, seed=40, rate=7.0):
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(seed)
    t = 0.0
    while t < dur - 0.05:
        i = int(t * SR)
        m = int(0.015 * SR)
        tk = sfx._band(noise(0.015, int(rng.integers(0, 9999))), 1500, 6000, 2) * sfx._env(m, 0.0005, 0.004)
        out[i:i + m] += tk[:max(0, n - i)] * rng.uniform(0.5, 1.0)
        t += rng.uniform(0.6, 1.4) / rate
    return out


def clock_ticks(t0, t1, accel=False):
    ts, t = [], t0
    while t < t1:
        ts.append(t)
        k = (t - t0) / max(t1 - t0, 1e-3)
        t += (1.0 - 0.85 * k) * 0.5 if accel else 1.0
    return ts


def cap03_audio(m):
    mix = sfx.Mix(m.DUR)
    n = len(mix.buf)
    E = lambda a, b, f=0.10: env_between(n, a, b, f)
    mix.add((wind(n, 50) * 0.5 + traffic_far(n, 51)) * E(0.0, 5.8), 0.0, gain_db=-36)          # cidade de madrugada
    mix.add(alarm_beeps(1.7), 5.85, gain_db=-30)                                               # despertador
    mix.add(room_tone(n) * E(5.8, 7.85), 0.0, gain_db=-44)
    hum = sfx._band(noise(n / SR, 52), 50, 220, 2)
    mix.add(hum * (E(7.85, 11.5) + E(17.7, 22.7)), 0.0, gain_db=-36)                          # armazém
    steps_from_walk(mix, m.OUT33, 7.85, 11.5, -36)
    steps_from_walk(mix, m.CARRY35, 17.7, 22.7, -36)
    mix.add(crowd_far(n, 53) * E(11.5, 17.7), 0.0, gain_db=-40)                                # anfiteatro
    mix.add((crowd_far(n, 54) * 0.8 + wind(n, 55) * 0.4) * E(22.7, 27.0), 0.0, gain_db=-38)   # esplanada
    for k, tt in enumerate((23.4, 25.1)):
        mix.add(sfx.thud(0.12, 900, seed=60 + k) * 0.5, tt, gain_db=-34)                      # chávena no pires
    mix.add(bus_engine(n) * (E(27.0, 31.6) + E(69.6, m.DUR - 0.8, 0.12)), 0.0, gain_db=-34)  # autocarro
    mix.add(room_tone(n) * (E(31.6, 35.4) + E(35.4, 46.4)), 0.0, gain_db=-44)
    mix.add(paper(0.5, 61), 33.0, gain_db=-36)                                                 # folha do livro
    for a, b in m.Q_T:
        mix.add(key_taps(b - a - 0.3, seed=int(a)), a, gain_db=-36)                           # teclado
    mix.add((wind(n, 56) * 0.6) * E(50.2, 53.6), 0.0, gain_db=-38)                            # inverno lá fora
    for tt in clock_ticks(50.4, 53.5):
        mix.add(sfx._band(noise(0.012, 7), 2500, 8000, 2) * sfx._env(int(0.012 * SR), 0.0003, 0.003), tt,
                gain_db=-36)
    mix.add((crowd_far(n, 57) * 0.8 + hospital_hum(n) * 0.4) * E(53.6, 66.4), 0.0, gain_db=-40)  # sala de espera
    for tt in clock_ticks(63.4, 66.4, accel=True):
        mix.add(sfx._band(noise(0.012, 8), 2500, 8000, 2) * sfx._env(int(0.012 * SR), 0.0003, 0.003), tt,
                gain_db=-32)
    mix.add(hospital_hum(n) * E(66.4, 69.6), 0.0, gain_db=-42)                                 # consultório
    fade = np.clip((m.DUR - 0.2 - np.arange(n) / SR) / 1.2, 0, 1).astype(np.float32)
    mix.buf *= fade[:, None]
    add_voice(mix, 3, m.VO_AT)
    return mix


def crickets(n, seed=60):
    """Grilos ao longe: pulsos de ~4,6 kHz em trios, aleatórios, baixos."""
    rng = np.random.default_rng(seed)
    out = np.zeros(n, np.float32)
    t = 0.0
    while t < n / SR - 0.3:
        f = rng.uniform(4300, 4900)
        for k in range(3):
            i = int((t + k * 0.045) * SR)
            m = int(0.025 * SR)
            tt = np.arange(m) / SR
            out[i:i + m] += (np.sin(2 * np.pi * f * tt) * np.sin(np.pi * tt / 0.025)).astype(np.float32)[:max(0, n - i)]
        t += rng.uniform(0.25, 0.9)
    return out * 0.5


def car_engine(n, seed=61):
    t = np.arange(n) / SR
    base = 0.6 * np.sin(2 * np.pi * 38 * t) + 0.3 * np.sin(2 * np.pi * 76 * t)
    return (base * 0.4 + sfx._band(noise(n / SR, seed), 60, 400, 2) * 0.8).astype(np.float32)


def soft_place(seed=0):
    return sfx._band(noise(0.08, seed), 300, 2500, 2) * sfx._env(int(0.08 * SR), 0.002, 0.05)


def cap04_audio(m):
    mix = sfx.Mix(m.DUR)
    n = len(mix.buf)
    E = lambda a, b, f=0.10: env_between(n, a, b, f)
    mix.add(traffic_far(n, 62) * E(0.0, 5.6), 0.0, gain_db=-34)                                 # rua do banco
    steps_from_walk(mix, m.TO_BANK, 0.0, 5.6, -34)
    office = E(5.6, 20.5)
    mix.add(room_tone(n) * office, 0.0, gain_db=-42)
    mix.add(clock_tick(n, 5.6, 20.5) * office, 0.0, gain_db=-44)
    mix.add(paper(0.5, 63), 6.4, gain_db=-34)                                                   # empurra o plano
    for k in range(4):                                                                          # nove segundos a folhear
        mix.add(paper(0.35, 64 + k), 11.6 + k * 0.72, gain_db=-34)
    mix.add(paper(0.9, 68), 14.8, gain_db=-35)                                                  # devolve-o
    eng = car_engine(n) * np.clip(1 - (np.arange(n) / SR - 24.3) / 0.8, 0, 1).astype(np.float32)
    mix.add(eng * E(20.5, 25.2), 0.0, gain_db=-34)                                              # o carro a chegar
    mix.add(door_latch(), 24.9, gain_db=-34)
    hill = E(20.5, 42.4, 0.15)
    mix.add(wind(n, 65) * hill, 0.0, gain_db=-36)
    steps_from_walk(mix, m.TO_SIGN, 25.0, 28.6, -38, fn=grass_step)
    for k, (t0, _, _) in enumerate(m.HOOD_ITEMS):
        mix.add(soft_place(70 + k), t0 + 0.25, gain_db=-34)
    mix.add(crickets(n, 66) * (E(36.5, 42.4, 0.4) + E(60.0, 65.5, 0.3) + E(72.5, m.DUR, 0.3)), 0.0, gain_db=-40)
    mix.add(crowd_far(n, 67) * E(42.4, 49.9), 0.0, gain_db=-42)                                 # sala de exame
    steps_from_walk(mix, m.PROF_WALK, 42.4, 48.0, -38)
    mix.add(paper(0.4, 71), 48.3, gain_db=-34)
    mix.add(paper(0.5, 72), 50.3, gain_db=-32)                                                  # vira a folha
    mix.add(room_tone(n) * E(49.9, 60.0), 0.0, gain_db=-46)
    mix.add(clock_tick(n, 60.0, 65.5), 0.0, gain_db=-46)                                       # quarto do Ethan
    mix.add((traffic_far(n, 73) * 0.6 + wind(n, 74) * 0.4) * E(65.5, 72.5, 0.4), 0.0, gain_db=-38)  # memória
    fade = np.clip((m.DUR - 0.2 - np.arange(n) / SR) / 1.0, 0, 1).astype(np.float32)
    mix.buf *= fade[:, None]
    add_voice(mix, 4, m.VO_AT)
    return mix


def applause(n, seed=80):
    """Aplausos de uma multidão ao longe: muitas palmas curtas de ruído filtrado."""
    rng = np.random.default_rng(seed)
    out = np.zeros(n, np.float32)
    m = int(0.012 * SR)
    clap = sfx._env(m, 0.0005, 0.008)
    for _ in range(int(n / SR * 260)):
        i = int(rng.integers(0, max(1, n - m)))
        out[i:i + m] += sfx._band(noise(0.012, int(rng.integers(0, 99999))), 800, 5000, 2) * clap * rng.uniform(0.3, 1)
    return out * 0.35


def far_clank(seed=0):
    """Pancada metálica de obra ao longe (baixa e abafada)."""
    t = np.arange(int(0.5 * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((523, 9), (1180, 14), (1730, 18)))
    return sfx._band(x.astype(np.float32), 300, 2500, 2) * 0.4


def mail_ping():
    t = np.arange(int(0.45 * SR)) / SR
    x = np.sin(2 * np.pi * 880 * t) * np.exp(-t * 9) * (t < 0.2) + np.sin(2 * np.pi * 1320 * (t - 0.12)) * \
        np.exp(-np.maximum(t - 0.12, 0) * 8) * (t >= 0.12)
    return (x * np.minimum(1, t / 0.004)).astype(np.float32) * 0.5


def soft_click(seed=0):
    return sfx._band(noise(0.02, seed), 1500, 5000, 2) * sfx._env(int(0.02 * SR), 0.0005, 0.01) * 0.5


def cap05_audio(m):
    mix = sfx.Mix(m.DUR)
    n = len(mix.buf)
    E = lambda a, b, f=0.10: env_between(n, a, b, f)
    out = E(0.0, 13.8) + E(18.9, 31.3, 0.3)
    mix.add(wind(n, 81) * out, 0.0, gain_db=-38)                                                # colina
    mix.add(sfx.thud(0.25, 140, seed=82), 2.0, gain_db=-30)                                     # a tabuleta cai
    steps_from_walk(mix, m.GR_WALK, 10.8, 13.8, -38)
    steps_from_walk(mix, m.RY_WALK, 10.8, 13.8, -39)
    mix.add(room_tone(n) * E(13.8, 18.9), 0.0, gain_db=-44)
    mix.add(clock_tick(n, 13.8, 18.9), 0.0, gain_db=-42)
    for k, tt in enumerate((20.2, 21.7, 23.9, 25.1, 26.6)):                                    # obra muito longe
        mix.add(far_clank(k), tt, gain_db=-40)
    mix.add(paper(0.5, 83), 31.5, gain_db=-34)
    crowd = E(35.0, 40.9, 0.15)
    mix.add(crowd_far(n, 84) * crowd, 0.0, gain_db=-38)
    mix.add(applause(n, 85) * E(m.THROW - 0.2, 40.9, 0.3), 0.0, gain_db=-34)
    mix.add(room_tone(n) * E(40.9, m.DUR), 0.0, gain_db=-44)
    mix.add(key_taps(1.6, seed=86), 43.1, gain_db=-40)
    for k, (_, _, t_ap) in enumerate(m.JOBS):
        mix.add(soft_click(87 + k), t_ap, gain_db=-40)
    mix.add(soft_click(95), 55.3, gain_db=-36)
    mix.add(mail_ping(), 58.6, gain_db=-34)
    mix.add(soft_click(96), 60.6, gain_db=-40)
    fade = np.clip((m.DUR - 0.2 - np.arange(n) / SR) / 1.0, 0, 1).astype(np.float32)
    mix.buf *= fade[:, None]
    add_voice(mix, 5, m.VO_AT)
    return mix


def chair_creak(dur=1.0, seed=0):
    """Rodar de cadeira de escritório: chiar grave e abafado, curto."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 180 + 60 * np.sin(2 * np.pi * 1.3 * t)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3 + sfx._band(noise(dur, seed), 200, 900, 2) * 0.6
    return (x * np.sin(np.pi * t / dur) ** 2).astype(np.float32) * 0.5


def pen_scribble(dur=1.0, seed=0):
    x = sfx._band(noise(dur, seed), 2000, 6000, 2)
    t = np.arange(len(x)) / SR
    return (x * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 4.5 * t))) * np.sin(np.pi * t / dur)).astype(np.float32) * 0.6


def cap06_audio(m):
    mix = sfx.Mix(m.DUR)
    n = len(mix.buf)
    E = lambda a, b, f=0.10: env_between(n, a, b, f)
    mix.add((traffic_far(n, 101) + wind(n, 102) * 0.3) * E(0.0, 5.6), 0.0, gain_db=-36)     # exterior de manhã
    steps_from_walk(mix, m.IN_WALK, 0.0, 5.6, -36)
    mix.add(door_swish(0.9), 3.6, gain_db=-34)                                                # porta automática
    mix.add(room_tone(n) * E(5.6, m.DUR, 0.05), 0.0, gain_db=-44)
    mix.add(clock_tick(n, 5.6, 7.7), 0.0, gain_db=-40)
    steps_from_walk(mix, m.COR_WALK, 7.7, 11.0, -37)
    mix.add(door_latch(), 11.1, gain_db=-34)
    steps_from_walk(mix, m.ET_WALK, 16.8, 20.8, -38)
    mix.add(chair_creak(1.2, 103), 20.9, gain_db=-34)                                         # a cadeira roda
    mix.add(paper(0.9, 104), 30.9, gain_db=-34)                                               # contrato a deslizar
    mix.add(pen_scribble(1.0, 105), 32.9, gain_db=-40)                                        # assinatura
    mix.add(traffic_far(n, 106) * E(36.6, m.DUR, 0.5), 0.0, gain_db=-44)                      # a cidade lá em baixo
    fade = np.clip((m.DUR - 0.2 - np.arange(n) / SR) / 1.0, 0, 1).astype(np.float32)
    mix.buf *= fade[:, None]
    add_voice(mix, 6, m.VO_AT)
    return mix


def cap_audio(n_cap):
    import importlib
    m = importlib.import_module(f"cap{n_cap:02d}")
    mix = {0: cap00_audio, 1: cap01_audio, 2: cap02_audio, 3: cap03_audio, 4: cap04_audio, 5: cap05_audio, 6: cap06_audio}[n_cap](m)
    out = mix.buf.copy()
    pk = float(np.abs(out).max())
    if pk > 0.98:                                    # só por segurança (não deve acontecer: a voz anda a ~0,6)
        out *= 0.98 / pk
    return out
