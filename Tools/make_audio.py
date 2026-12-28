"""Synthesises every sound of the game. Needs numpy. Run: python Tools/make_audio.py

Loops are built from noise with whole cycles only, so they repeat without a click.
"""
import os
import wave

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SourceArt", "Audio")
SR = 44100
rng = np.random.default_rng(1970)


def noise(seconds, shape):
    """Looping noise. shape(freqs) gives the loudness of each frequency."""
    n = int(seconds * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = shape(np.maximum(f, 1.0)) * np.exp(1j * rng.uniform(0, 2 * np.pi, len(f)))
    spec[0] = 0
    x = np.fft.irfft(spec, n)
    return x / np.max(np.abs(x))


def slow(seconds, cycles, low, high):
    """Slow looping swell between low and high."""
    n = int(seconds * SR)
    t = np.arange(n) / n
    s = sum(np.sin(2 * np.pi * (c * t + rng.random())) / (i + 1) for i, c in enumerate(cycles))
    s = (s - s.min()) / (s.max() - s.min())
    return low + (high - low) * s


def band(lo, hi, tilt=0.0):
    return lambda f: np.exp(-np.maximum(0, np.log2(lo / f)) ** 2 * 2) * np.exp(-np.maximum(0, np.log2(f / hi)) ** 2 * 2) * f ** tilt


def add_wrapped(x, at, y):
    idx = (np.arange(len(y)) + int(at)) % len(x)
    np.add.at(x, idx, y)


def env(n, attack, release):
    t = np.arange(n) / SR
    return np.minimum(1, t / attack) * np.exp(-np.maximum(0, t - attack) / release)


def save(name, x, peak=0.8):
    x = x / np.max(np.abs(x)) * peak
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print("%-14s %5.2f s  rms %.3f" % (name, len(x) / SR, float(np.sqrt(np.mean(x ** 2)))))


def bird(notes):
    x = np.zeros(int(SR * (sum(n[2] + n[3] for n in notes) + 0.4)))
    at = 0.02
    for f0, f1, dur, gap, wob in notes:
        n = int(dur * SR)
        t = np.arange(n) / n
        f = f0 + (f1 - f0) * t + wob * np.sin(2 * np.pi * 28 * t * dur)
        ph = 2 * np.pi * np.cumsum(f) / SR
        y = (np.sin(ph) + 0.18 * np.sin(2 * ph)) * np.sin(np.pi * t) ** 0.7
        i = int(at * SR)
        x[i:i + n] += y
        at += dur + gap
    # A short tail, as if between trees.
    for d, g in ((0.061, 0.25), (0.113, 0.16), (0.187, 0.1)):
        k = int(d * SR)
        x[k:] += x[:-k] * g
    return x


def main():
    L = 12.0
    save("S_Wind", noise(L, band(90, 520, -0.5)) * slow(L, (1, 2, 5), 0.35, 1.0) + 0.25 * noise(L, band(900, 2600, -0.4)) * slow(L, (2, 3), 0.1, 1.0), 0.6)

    rustle = noise(L, band(2200, 7500, -0.2)) * slow(L, (2, 3, 7), 0.15, 1.0) * (0.55 + 0.45 * noise(L, band(5, 14)))
    save("S_Leaves", rustle, 0.55)

    creek = 0.5 * noise(L, band(350, 1500, -0.3)) + 0.22 * noise(L, band(2500, 6000, -0.3))
    for _ in range(520):
        n = int(rng.uniform(0.02, 0.07) * SR)
        t = np.arange(n) / SR
        f = rng.uniform(380, 1500)
        y = np.sin(2 * np.pi * (f * t + f * rng.uniform(1.5, 5) * t ** 2)) * env(n, 0.004, 0.014)
        add_wrapped(creek, rng.uniform(0, len(creek)), y * rng.uniform(0.1, 0.5))
    save("S_Creek", creek, 0.6)

    # Three long loops of calls with quiet in between. Their lengths differ, so the birds never repeat together.
    calls = [bird([(3900, 3300, 0.11, 0.05, 60), (3500, 4300, 0.09, 0.05, 40), (3900, 3200, 0.16, 0.0, 90)]), bird([(2700, 2650, 0.22, 0.09, 15), (2250, 2200, 0.34, 0.0, 20)]),
             bird([(4700, 5200, 0.045, 0.035, 0)] * 6 + [(5000, 3900, 0.12, 0.0, 120)])]
    for name, length, first in (("S_BirdsA", 19.0, 0), ("S_BirdsB", 23.0, 1), ("S_BirdsC", 29.0, 2)):
        song, at = np.zeros(int(length * SR)), rng.uniform(0.5, 2.0)
        while at < length - 1.5:
            call = calls[first] if rng.random() < 0.7 else calls[rng.integers(3)]
            add_wrapped(song, at * SR, call * rng.uniform(0.45, 1.0))
            at += rng.uniform(2.2, 6.0)
        save(name, song, 0.5)

    # The other dimension: slow beating tones that never agree with each other, and air in reverse.
    M = 16.0
    n = int(M * SR)
    t = np.arange(n) / SR
    air = np.zeros(n)
    for f, g, c in ((55, 1.0, 3), (58.0625, 0.7, 5), (82.5, 0.5, 2), (87.1875, 0.42, 7), (116.625, 0.3, 4), (164.8125, 0.16, 9), (233.0625, 0.08, 6)):
        f = round(f * M) / M
        wob = 0.9 * np.sin(2 * np.pi * c / M * t + rng.random() * 6)
        air += g * np.sin(2 * np.pi * f * t + wob) * (0.6 + 0.4 * np.sin(2 * np.pi * (c + 1) / M * t + rng.random() * 6))
    air += 0.7 * noise(M, band(300, 900, -0.4)) * slow(M, (3, 4), 0.0, 1.0)
    for _ in range(9):
        k = int(rng.uniform(0.9, 1.9) * SR)
        tt = np.arange(k) / k
        f = rng.choice([311.0, 370.0, 466.0, 622.0]) * rng.uniform(0.985, 1.015)
        y = np.sin(2 * np.pi * f * (tt * k / SR) + 2.5 * np.sin(2 * np.pi * 3 * tt)) * tt ** 3 * (1 - tt ** 40)
        add_wrapped(air, rng.uniform(0, n), 0.2 * y)
    save("S_OtherAir", air, 0.6)

    rum = noise(L, band(26, 70, -0.6)) * slow(L, (2, 5), 0.4, 1.0) + 0.3 * noise(L, band(90, 190, -0.8)) * slow(L, (3, 7), 0.0, 1.0)
    save("S_Rumble", np.tanh(rum * 2.2), 0.8)

    breath = np.zeros(int(9.0 * SR))
    for start, dur, lo, hi, g in ((0.0, 2.0, 220, 700, 0.8), (2.3, 2.1, 140, 420, 1.0), (4.6, 2.0, 240, 760, 0.7), (6.8, 2.0, 130, 400, 0.95)):
        k = int(dur * SR)
        y = noise(dur, band(lo, hi, -0.3)) * np.sin(np.pi * np.arange(k) / k) ** 1.6
        add_wrapped(breath, start * SR, g * y)
    for _ in range(7):
        k = int(rng.uniform(0.15, 0.4) * SR)
        tt = np.arange(k) / SR
        f = rng.uniform(70, 130)
        y = np.sign(np.sin(2 * np.pi * (f * tt + 60 * tt ** 2))) * env(k, 0.05, 0.09)
        y = np.convolve(y, np.ones(48) / 48, "same")
        add_wrapped(breath, rng.uniform(0, len(breath)), 0.12 * y)
    save("S_TreeBreath", breath, 0.7)

    bite = np.zeros(int(0.75 * SR))
    for at, g in ((0.0, 1.0), (0.035, 0.7), (0.07, 0.5), (0.30, 0.35), (0.345, 0.3), (0.52, 0.22)):
        k = int(0.09 * SR)
        y = noise(0.09, band(900, 4200)) * env(k, 0.002, 0.016) + 0.6 * noise(0.09, band(180, 500)) * env(k, 0.003, 0.02)
        i = int(at * SR)
        bite[i:i + k] += g * y
    save("S_Bite", bite, 0.8)

    k = int(0.22 * SR)
    save("S_Step", noise(0.22, band(110, 420, -0.3)) * env(k, 0.006, 0.035) + 0.5 * noise(0.22, band(1800, 6000)) * env(k, 0.02, 0.045), 0.5)


if __name__ == "__main__":
    main()
