"""Synthesises the sounds of the home and the journal, and her steps. make_audio.py calls it. Needs numpy."""
import numpy as np

import make_audio
from make_audio import SR, add_wrapped, band, env, noise, save, slow


def hit(seconds, lo, hi, attack, release, tilt=0.0):
    return noise(seconds, band(lo, hi, tilt)) * env(int(seconds * SR), attack, release)


def tone(f, seconds, release, bend=0.0):
    t = np.arange(int(seconds * SR)) / SR
    return np.sin(2 * np.pi * (f * t + bend * t * t)) * env(len(t), 0.0015, release)


def mix(*parts):
    """Adds sounds of different lengths."""
    out = np.zeros(max(len(p) for p in parts))
    for p in parts:
        out[:len(p)] += p
    return out


def put(x, at, y, gain=1.0):
    i = int(at * SR)
    n = min(len(y), len(x) - i)
    x[i:i + n] += y[:n] * gain


def creak(seconds, f0, f1, rough):
    """Wood that gives: many small slips, close together."""
    x, at = np.zeros(int((seconds + 0.3) * SR)), 0.0
    while at < seconds:
        k = at / seconds
        f = f0 + (f1 - f0) * k
        put(x, at, mix(tone(f * make_audio.rng.uniform(0.96, 1.04), 0.05, 0.007), 0.6 * tone(f * 2.7, 0.03, 0.004)), np.sin(np.pi * k) ** 0.6 * make_audio.rng.uniform(0.5, 1.0))
        at += make_audio.rng.uniform(0.6, 1.4) * rough
    return x


def rustle(seconds, peak, lo=1800, hi=7500):
    t = np.linspace(0, 1, int(seconds * SR))
    shape = np.where(t < peak, t / peak, (1 - t) / (1 - peak)) ** 1.6
    return noise(seconds, band(lo, hi, -0.35)) * shape * (0.6 + 0.4 * noise(seconds, band(14, 50)))


def main():
    make_audio.rng = np.random.default_rng(814)
    rng = make_audio.rng
    L = 9.0
    fire = 0.16 * noise(L, band(70, 380, -0.5)) * slow(L, (2, 5, 9), 0.5, 1.0) + 0.05 * noise(L, band(1200, 5000, -0.4)) * slow(L, (3, 7), 0.2, 1.0)
    for _ in range(150):
        f, g = rng.uniform(900, 4200), rng.uniform(0.04, 0.3) ** 1.3
        add_wrapped(fire, rng.uniform(0, L) * SR, (hit(0.03, f * 0.6, f * 1.6, 0.0006, 0.0035) + 0.5 * tone(f * 0.4, 0.03, 0.004)) * g * 2)
    for _ in range(9):
        add_wrapped(fire, rng.uniform(0, L) * SR, hit(0.09, 200, 2600, 0.001, 0.014) * rng.uniform(0.3, 0.6))
    save("S_Fire", fire, 0.6)

    clock = np.zeros(int(4 * SR))
    for i in range(8):
        f = 2500 if i % 2 else 2050
        add_wrapped(clock, i * 0.5 * SR, mix(tone(f, 0.06, 0.006), 0.5 * tone(f * 1.9, 0.04, 0.004), 0.4 * hit(0.04, 700, 1800, 0.0005, 0.005)))
    save("S_Clock", clock, 0.4)

    # The forest through a wall, and now and then the house itself.
    M = 21.0
    rooms = noise(M, band(60, 260, -0.7)) * slow(M, (1, 3, 4), 0.35, 1.0)
    for at, call in ((3.1, make_audio.bird([(1500, 1420, 0.22, 0.09, 10), (1250, 1220, 0.3, 0.0, 12)])), (11.7, make_audio.bird([(1700, 1500, 0.12, 0.06, 30), (1500, 1800, 0.12, 0.0, 30)]))):
        add_wrapped(rooms, at * SR, call * 0.05)
    for at, f0, f1 in ((6.6, 190, 160), (16.4, 240, 270)):
        add_wrapped(rooms, at * SR, creak(0.7, f0, f1, 0.022) * 0.16)
    save("S_Indoors", rooms, 0.5)

    wood = np.zeros(int(0.3 * SR))
    put(wood, 0, mix(hit(0.25, 90, 340, 0.002, 0.03, -0.2), 0.7 * tone(128, 0.25, 0.035), 0.35 * tone(205, 0.2, 0.02)))
    put(wood, 0.045, hit(0.12, 500, 1900, 0.002, 0.012), 0.25)
    save("S_StepWood", wood, 0.55)
    save("S_StepGrass", hit(0.24, 110, 420, 0.008, 0.03, -0.3) * 0.6 + 0.8 * hit(0.24, 1900, 6500, 0.03, 0.045, -0.2), 0.42)
    dirt = hit(0.24, 90, 380, 0.004, 0.034, -0.3) + 0.35 * hit(0.24, 900, 3000, 0.008, 0.03)
    for _ in range(7):
        put(dirt, rng.uniform(0.01, 0.11), hit(0.02, 1500, 5000, 0.0008, 0.004), 0.3)
    save("S_StepDirt", dirt, 0.5)

    latch = np.zeros(int(0.2 * SR))
    put(latch, 0, mix(tone(1450, 0.08, 0.01), hit(0.05, 900, 3800, 0.0006, 0.006)))
    put(latch, 0.075, mix(tone(980, 0.08, 0.012), hit(0.05, 600, 2600, 0.0006, 0.008)), 0.8)
    door = np.zeros(int(1.5 * SR))
    put(door, 0, latch, 0.7)
    put(door, 0.16, creak(1.0, 310, 470, 0.017), 0.42)
    save("S_DoorOpen", door, 0.6)
    door = np.zeros(int(1.4 * SR))
    put(door, 0, creak(0.55, 430, 300, 0.016), 0.34)
    put(door, 0.62, hit(0.3, 60, 280, 0.002, 0.05, -0.3) + 0.6 * tone(92, 0.3, 0.06))
    put(door, 0.66, latch, 0.6)
    save("S_DoorClose", door, 0.65)
    save("S_Creak", creak(0.55, 220, 180, 0.021), 0.5)

    page = rustle(0.62, 0.45)
    put(page, 0.42, hit(0.12, 300, 1500, 0.006, 0.02), 0.35)
    save("S_PageTurn", page, 0.42)
    book = np.zeros(int(1.1 * SR))
    put(book, 0, hit(0.2, 120, 700, 0.01, 0.04), 0.5)
    put(book, 0.12, creak(0.35, 520, 640, 0.012), 0.16)
    put(book, 0.35, rustle(0.6, 0.35), 0.5)
    save("S_BookOpen", book, 0.5)
    book = np.zeros(int(0.8 * SR))
    put(book, 0, rustle(0.4, 0.7), 0.4)
    put(book, 0.36, mix(hit(0.25, 80, 520, 0.002, 0.035, -0.2), 0.4 * tone(140, 0.2, 0.03)))
    save("S_BookClose", book, 0.55)
    pencil, at = np.zeros(int(1.7 * SR)), 0.05
    while at < 1.45:
        d = rng.uniform(0.05, 0.16)
        put(pencil, at, rustle(d, rng.uniform(0.3, 0.7), 2400, 6500), rng.uniform(0.4, 1.0))
        at += d + rng.uniform(0.01, 0.07)
    save("S_Pencil", pencil, 0.4)


if __name__ == "__main__":
    main()
