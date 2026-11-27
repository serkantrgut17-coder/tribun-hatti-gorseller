"""Tribün Hattı reel müziği: tamamen kodla üretilen, telifsiz, özgün spor/haber altlığı.
Kullanım: python3 make_music.py cikti.wav [sure_sn=9] [varyant=0..2]
"""
import sys, wave
import numpy as np

SR = 44100


def env(n, a=0.002, d=0.15):
    t = np.arange(n) / SR
    e = np.minimum(t / a, 1.0) * np.exp(-t / d)
    return e


def kick(n):
    t = np.arange(n) / SR
    f = 50 + 120 * np.exp(-t * 35)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * env(n, 0.001, 0.18)


def hat(n, rng):
    x = rng.standard_normal(n)
    x = np.diff(np.concatenate([[0], x]))  # basit yüksek geçiren
    return x * env(n, 0.0005, 0.03) * 0.175


def clap(n, rng):
    x = rng.standard_normal(n)
    e = env(n, 0.001, 0.09)
    e[: int(0.012 * SR)] *= (np.sin(np.linspace(0, 6 * np.pi, int(0.012 * SR))) ** 2)
    return x * e * 0.45


def saw(freq, n, detune=0.0):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for dt in (-detune, 0, detune):
        out += 2 * ((t * freq * (1 + dt)) % 1) - 1
    return out / 3


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.zeros_like(x); acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


PROGS = [
    [57, 57, 53, 55],   # Am F G (A minör)
    [52, 52, 48, 50],   # Em C D
    [55, 55, 51, 53],   # Gm Eb F
]


def make(path, dur=9.0, var=0):
    rng = np.random.default_rng(7 + var)
    bpm = 126
    beat = 60 / bpm
    N = int(dur * SR)
    mix = np.zeros(N + SR)
    prog = PROGS[var % len(PROGS)]

    def add(sig, start):
        s = int(start * SR)
        e = min(len(mix), s + len(sig))
        mix[s:e] += sig[: e - s]

    nbeats = int(dur / beat) + 1
    for b in range(nbeats):
        t0 = b * beat
        add(kick(int(0.35 * SR)) * 0.9, t0)
        add(hat(int(0.06 * SR), rng), t0 + beat / 2)
        if b % 2 == 1:
            add(clap(int(0.2 * SR), rng), t0)
        # bas: sekizlik notalar, 4 vuruşta bir akor değişir
        root = prog[(b // 4) % 4] - 24
        for k in range(2):
            n = int(beat / 2 * SR)
            sig = lowpass(saw(note(root), n, 0.004), 700) * env(n, 0.003, 0.12) * 0.55
            add(sig, t0 + k * beat / 2)
        # arpej (on altılık), 2. ölçüden sonra girer
        if b >= 4:
            chord = [prog[(b // 4) % 4] + i for i in (0, 3, 7, 12)]
            if prog[(b // 4) % 4] in (53, 48, 51):
                chord = [prog[(b // 4) % 4] + i for i in (0, 4, 7, 12)]
            for k in range(4):
                n = int(beat / 4 * SR)
                sig = lowpass(saw(note(chord[k] + 12), n, 0.006), 2600) * env(n, 0.002, 0.07) * 0.16
                add(sig, t0 + k * beat / 4)
    # açılış "whoosh" + darbe
    n = int(0.6 * SR)
    w = rng.standard_normal(n) * np.linspace(0, 1, n) ** 2 * 0.25
    mix[:n] += lowpass(w, 3000)
    mix = mix[:N]
    # yumuşak sıkıştırma, giriş/çıkış
    mix = np.tanh(mix * 1.4) / np.tanh(1.4)
    fade = int(0.8 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.175
    st = np.stack([mix, mix], axis=1)
    data = (st * 32767).astype(np.int16)
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes(data.tobytes())


if __name__ == "__main__":
    make(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 9.0, int(sys.argv[3]) if len(sys.argv) > 3 else 0)
