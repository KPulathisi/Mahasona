"""Make the Mahasona sound clips (44.1 kHz, 16-bit WAV).
amb_night.wav   60 s stereo loop: crickets, insect bed, soft wind, far owl and dog
fire_loop.wav   20 s mono loop: burning torch rumble + crackles
axe_swing.wav   whoosh
axe_hit.wav     heavy chop into flesh
heartbeat.wav   2 s loop for when Mahasona is close (not used yet)
"""
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100
rng = np.random.default_rng(11)


def bp(x, lo, hi, order=4):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lp(x, f, order=4):
    return signal.sosfilt(signal.butter(order, f, fs=SR, output="sos"), x)


def hp(x, f, order=4):
    return signal.sosfilt(signal.butter(order, f, btype="high", fs=SR, output="sos"), x)


def loopify(x, xf=2.0):
    """crossfade the tail into the head so the clip loops without a click"""
    n = int(xf * SR)
    head, tail = x[:n], x[-n:]
    w = np.linspace(0, 1, n)
    if x.ndim == 2:
        w = w[:, None]
    mixed = tail * (1 - w) + head * w
    return np.concatenate([mixed, x[n:-n]])


def save(name, x, peak=0.89):
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    wavfile.write(name, SR, (x * 32767).astype(np.int16))
    print(name, x.shape[0] / SR, "s")


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def reverb(x, secs=1.6, wet=0.35):
    n = int(secs * SR)
    ir = rng.normal(size=n) * env_exp(n, secs / 5)
    ir = lp(ir, 3500)
    y = signal.fftconvolve(x, ir)[: len(x)]
    y = y / (np.max(np.abs(y)) + 1e-9) * np.max(np.abs(x))
    return x * (1 - wet) + y * wet


# ------------------------------------------------------------------ night ambience
def night():
    T = 64.0
    n = int(T * SR)
    t = np.arange(n) / SR
    L = np.zeros(n)
    R = np.zeros(n)

    # crickets: each one chirps in pulse groups at its own pitch and pace
    for c in range(7):
        f0 = rng.uniform(3900, 5200)
        period = rng.uniform(0.55, 1.1)
        pulses = rng.integers(2, 5)
        pan = rng.uniform(-0.9, 0.9)
        amp = rng.uniform(0.25, 1.0) * (0.5 if c > 3 else 1.0)
        sig = np.zeros(n)
        pl = int(0.014 * SR)
        gap = int(0.022 * SR)
        win = np.sin(np.linspace(0, np.pi, pl)) ** 2
        tone_t = np.arange(pl) / SR
        pos = rng.uniform(0, period)
        # crickets rest now and then
        while pos < T - 0.3:
            if rng.random() > 0.12:
                for k in range(pulses):
                    s = int((pos) * SR) + k * (pl + gap)
                    if s + pl < n:
                        sig[s:s + pl] += win * (np.sin(2 * np.pi * f0 * tone_t) + 0.3 * np.sin(4 * np.pi * f0 * tone_t))
            pos += period * rng.uniform(0.92, 1.08)
        sig *= amp
        L += sig * np.sqrt((1 - pan) / 2)
        R += sig * np.sqrt((1 + pan) / 2)

    # far insect bed: band noise with fast tremolo
    bed_l = bp(rng.normal(size=n), 6200, 7600) * (0.6 + 0.4 * np.sin(2 * np.pi * 43 * t))
    bed_r = bp(rng.normal(size=n), 6000, 7400) * (0.6 + 0.4 * np.sin(2 * np.pi * 47 * t + 1))
    L += bed_l * 0.10
    R += bed_r * 0.10

    # wind: low noise with slow gusts
    gust = lp(rng.normal(size=n), 0.15, 2)
    gust = (gust - gust.min()) / (gust.max() - gust.min())
    gust = 0.25 + gust ** 2 * 0.9
    wl = lp(hp(np.cumsum(rng.normal(size=n)) * 0.02, 40), 700) * gust
    wr = lp(hp(np.cumsum(rng.normal(size=n)) * 0.02, 40), 700) * gust
    wl /= np.max(np.abs(wl))
    wr /= np.max(np.abs(wr))
    L += wl * 0.35
    R += wr * 0.35

    # owl, far away: "hoo ... hoo-hoo"
    def hoot(dur, f):
        m = int(dur * SR)
        tt = np.arange(m) / SR
        fm = f * (1 + 0.03 * np.sin(np.pi * tt / dur)) * (1 - 0.04 * tt / dur)
        ph = 2 * np.pi * np.cumsum(fm) / SR
        e = np.sin(np.linspace(0, np.pi, m)) ** 1.5
        return (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.05 * rng.normal(size=m)) * e

    owl = np.zeros(n)
    for start in (9.0, 37.0):
        for off, d in ((0.0, 0.55), (0.9, 0.25), (1.25, 0.6)):
            h = hoot(d, 370)
            s = int((start + off) * SR)
            owl[s:s + len(h)] += h
    owl = reverb(lp(owl, 1800), 2.2, 0.55) * 0.22
    L += owl * 0.7
    R += owl * 1.0

    # distant dog barks (village feel)
    dog = np.zeros(n)
    for start in (22.0, 23.1, 51.5):
        m = int(0.18 * SR)
        tt = np.arange(m) / SR
        f = 520 * (1 - 0.35 * tt / 0.18)
        ph = 2 * np.pi * np.cumsum(f) / SR
        b = (np.sign(np.sin(ph)) * 0.4 + np.sin(ph)) * env_exp(m, 0.06) * (1 - np.exp(-tt * 300))
        b = bp(b + 0.3 * rng.normal(size=m) * env_exp(m, 0.03), 300, 2500)
        s = int(start * SR)
        dog[s:s + m] += b
    dog = reverb(lp(dog, 1500), 2.5, 0.6) * 0.10
    L += dog * 1.0
    R += dog * 0.6

    st = np.stack([L, R], 1)
    return loopify(st, 3.0)


# ------------------------------------------------------------------ fire
def fire():
    T = 22.0
    n = int(T * SR)
    t = np.arange(n) / SR
    roar = lp(np.cumsum(rng.normal(size=n)) * 0.01, 380)
    roar = hp(roar, 35)
    flick = lp(rng.normal(size=n), 6, 2)
    flick = 0.6 + 0.4 * flick / np.max(np.abs(flick))
    roar = roar / np.max(np.abs(roar)) * flick
    hiss = hp(rng.normal(size=n), 2500) * 0.04 * flick
    crack = np.zeros(n)
    pos = 0.0
    while pos < T - 0.1:
        pos += rng.exponential(1 / 9.0)
        s = int(pos * SR)
        big = rng.random() < 0.12
        m = int(rng.uniform(0.002, 0.008 if not big else 0.025) * SR)
        burst = rng.normal(size=m) * env_exp(m, m / SR / 4)
        burst = burst * (rng.uniform(0.3, 1.0) * (2.5 if big else 1.0))
        if s + m < n:
            crack[s:s + m] += burst
    crack = bp(crack, 900, 9000, 2)
    x = roar * 0.55 + crack * 0.9 + hiss
    return loopify(x, 2.0)


# ------------------------------------------------------------------ axe
def swing():
    m = int(0.45 * SR)
    tt = np.arange(m) / SR
    e = np.sin(np.pi * np.clip(tt / 0.32, 0, 1)) ** 2
    noise = rng.normal(size=m)
    # sweep a band filter up then down by blocks
    out = np.zeros(m)
    blk = 512
    for i in range(0, m, blk):
        c = 400 + 1600 * np.sin(np.pi * min(i / (0.32 * SR), 1.0))
        out[i:i + blk] = bp(noise[max(0, i - 2048):i + blk], c * 0.6, c * 1.6, 2)[-len(out[i:i + blk]):]
    return out * e


def hit():
    m = int(0.7 * SR)
    tt = np.arange(m) / SR
    thud = np.sin(2 * np.pi * (95 - 40 * tt) * tt) * env_exp(m, 0.09)
    crunch = bp(rng.normal(size=m), 700, 5000) * env_exp(m, 0.035)
    wet = lp(rng.normal(size=m), 900) * env_exp(m, 0.12) * 0.6
    x = thud * 1.0 + crunch * 0.7 + wet
    return reverb(x, 0.6, 0.2)


def heartbeat():
    m = int(1.6 * SR)
    x = np.zeros(m)
    for s0, a in ((0.0, 1.0), (0.28, 0.7)):
        k = int(0.22 * SR)
        tt = np.arange(k) / SR
        b = np.sin(2 * np.pi * (55 - 15 * tt) * tt) * env_exp(k, 0.05) * a
        s = int(s0 * SR)
        x[s:s + k] += b
    return lp(x, 200)


save("amb_night.wav", night(), 0.8)
save("fire_loop.wav", fire(), 0.85)
save("axe_swing.wav", swing(), 0.8)
save("axe_hit.wav", hit(), 0.9)
save("heartbeat.wav", heartbeat(), 0.9)
