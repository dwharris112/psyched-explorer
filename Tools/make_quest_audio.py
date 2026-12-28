"""Synthesises the sounds of the first quest: machines, paper, voices without words and the animals of the eternal afternoon.
make_audio.py calls it. Needs numpy.
"""
import numpy as np

import make_audio
from make_audio import SR, add_wrapped, band, noise, save, slow
from make_home_audio import creak, hit, mix, put, rustle, tone


def bell(f, seconds, release, parts=((1.0, 1.0), (2.76, 0.5), (5.4, 0.22), (8.9, 0.08))):
    return mix(*(g * tone(f * k, seconds, release / k ** 0.6) for k, g in parts))


def murmur(f0, f1, vowel, seconds):
    """A syllable of somebody large, heard through his own nose: a buzzing tone through two soft filters."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    k = t / seconds
    f = f0 + (f1 - f0) * k + 1.8 * np.sin(2 * np.pi * 5.5 * t)
    phase = 2 * np.pi * np.cumsum(f) / SR
    x = np.zeros(n)
    for h in range(1, 22):
        at = f0 * h
        gain = sum(g * np.exp(-((at - c) / w) ** 2) for c, w, g in vowel) + 0.02 / h
        x += np.sin(h * phase) * gain
    return x * np.sin(np.pi * np.clip(k, 0, 1)) ** 0.7


def call(notes):
    """An animal: a few gliding notes with a little breath in them."""
    out = []
    for f0, f1, seconds, gap, wobble in notes:
        n = int(seconds * SR)
        t = np.arange(n) / SR
        k = t / seconds
        f = f0 * (f1 / f0) ** k * (1 + 0.012 * np.sin(2 * np.pi * wobble * t))
        phase = 2 * np.pi * np.cumsum(f) / SR
        x = (np.sin(phase) + 0.25 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase)) * np.sin(np.pi * k) ** 1.2
        out += [x + 0.05 * noise(seconds, band(f0 * 0.8, f0 * 2.4)) * np.sin(np.pi * k), np.zeros(int(gap * SR))]
    return np.concatenate(out)


def echo(x, *times):
    out = np.zeros(len(x) + int(max(times) * SR) + 1)
    out[:len(x)] += x
    for i, at in enumerate(times):
        put(out, at, x, 0.34 / (i + 1))
    return out


def main():
    make_audio.rng = rng = np.random.default_rng(4000)
    vowels = (((330, 130, 1.0), (850, 200, 0.4)), ((480, 150, 1.0), (1050, 220, 0.35)), ((300, 110, 1.0), (700, 160, 0.5)), ((420, 140, 1.0), (1250, 260, 0.3)), ((360, 120, 1.0), (950, 200, 0.45)))
    for k, (vowel, f0, f1, s) in enumerate(zip(vowels, (104, 96, 92, 108, 100), (96, 99, 84, 97, 103), (0.17, 0.15, 0.21, 0.14, 0.18))):
        save("S_Mumble%d" % (k + 1), murmur(f0, f1, vowel, s), 0.42)

    save("S_Scrape", mix(creak(0.7, 150, 210, 0.012) * 0.5, noise(0.75, band(300, 2600, -0.4)) * np.sin(np.pi * np.linspace(0, 1, int(0.75 * SR))) ** 0.8 * 0.4), 0.5)
    chime = np.zeros(int(3.2 * SR))
    for at, f in ((0, 1318), (0.14, 1760), (0.30, 2217), (0.52, 2637)):
        put(chime, at, bell(f, 2.4, 0.55), 0.5)
    save("S_Chime", chime, 0.5)
    save("S_Take", mix(rustle(0.2, 0.3, 800, 4200) * 0.5, tone(330, 0.3, 0.05, 420) * 0.5), 0.4)
    save("S_Stone", mix(hit(0.4, 60, 330, 0.002, 0.05, -0.3), 0.5 * tone(86, 0.3, 0.06), 0.3 * hit(0.3, 700, 2600, 0.001, 0.02)), 0.65)
    lever = np.zeros(int(0.8 * SR))
    put(lever, 0, creak(0.32, 190, 280, 0.014), 0.5)
    put(lever, 0.34, mix(hit(0.25, 200, 1500, 0.001, 0.03), 0.6 * tone(410, 0.3, 0.05)))
    save("S_Lever", lever, 0.6)

    gears = np.zeros(int(4.4 * SR))
    at, k = 0.0, 0
    while at < 4.1:
        speed = np.interp(at, [0, 0.8, 3.2, 4.1], [0.30, 0.105, 0.105, 0.26])
        put(gears, at, mix(hit(0.09, 500, 2400, 0.0008, 0.010), 0.7 * tone((620, 540, 700, 580)[k % 4], 0.09, 0.012), 0.6 * hit(0.12, 80, 320, 0.002, 0.02)), rng.uniform(0.5, 0.85))
        if k % 5 == 2:
            put(gears, at + speed * 0.5, creak(0.18, 300, 260, 0.018), 0.3)
        at, k = at + speed, k + 1
    save("S_Gears", gears, 0.55)
    save("S_Clank", mix(bell(310, 1.1, 0.12, ((1, 1), (2.31, 0.8), (3.87, 0.5), (6.1, 0.2))), hit(0.2, 400, 3200, 0.0006, 0.014)), 0.6)

    n = int(1.1 * SR)
    t = np.arange(n) / SR
    spring = np.sin(2 * np.pi * np.cumsum(150 + 70 * np.sin(2 * np.pi * 21 * t * (1 - 0.25 * t)) * np.exp(-2.2 * t) + 60 * t) / SR) * np.exp(-3.4 * t)
    save("S_Boing", mix(spring, 0.4 * hit(0.1, 300, 2000, 0.001, 0.012)), 0.6)
    rattle, at = np.zeros(int(2.6 * SR)), 0.0
    while at < 2.3:
        put(rattle, at, mix(hit(0.05, 700, 3600, 0.0006, 0.007), 0.5 * tone(rng.uniform(380, 1500), 0.08, 0.012)), rng.uniform(0.2, 0.7) * np.sin(np.pi * (at + 0.1) / 2.6))
        at += rng.uniform(0.018, 0.06)
    save("S_Rattle", rattle, 0.5)
    broken = np.zeros(int(2.0 * SR))
    put(broken, 0, mix(hit(0.5, 90, 900, 0.001, 0.08, -0.3), 0.8 * bell(196, 1.0, 0.16)))
    for at, f in ((0.32, 520), (0.55, 430), (0.71, 610), (0.83, 480), (0.92, 560), (1.0, 500)):
        put(broken, at, mix(bell(f, 0.4, 0.05), hit(0.1, 300, 2000, 0.001, 0.012)), 0.5 - at * 0.3)
    save("S_Break", broken, 0.65)
    save("S_Whack", mix(hit(0.35, 80, 700, 0.0008, 0.035), 0.9 * bell(260, 1.2, 0.14, ((1, 1), (1.52, 0.6), (2.9, 0.5)))), 0.7)
    save("S_Paper", mix(rustle(0.5, 0.3), np.concatenate([np.zeros(int(0.2 * SR)), rustle(0.4, 0.5, 1200, 5200) * 0.7])), 0.4)

    # The animals. Far apart, so that nobody can say when the last one was.
    L = 34.0
    calls = np.zeros(int(L * SR))
    for at, notes, gain in ((2.0, [(210, 330, 0.9, 0.05, 6), (330, 180, 1.4, 0, 5)], 0.6), (10.5, [(620, 600, 0.12, 0.09, 30)] * 5 + [(600, 380, 0.7, 0, 9)], 0.32), (19.0, [(150, 190, 1.8, 0.2, 4), (188, 142, 2.1, 0, 4)], 0.7),
                            (28.2, [(900, 1350, 0.22, 0.05, 20), (1350, 1000, 0.3, 0.2, 20), (900, 1350, 0.22, 0, 20)], 0.22)):
        add_wrapped(calls, at * SR, echo(call(notes), 0.42, 0.9) * gain)
    save("S_CallsA", calls + 0.004 * noise(L, band(200, 900, -0.5)) * slow(L, (2, 3), 0.4, 1.0), 0.45)
    L = 27.0
    calls = np.zeros(int(L * SR))
    for at, notes, gain in ((4.0, [(300, 280, 0.08, 0.05, 40)] * 9, 0.4), (12.0, [(420, 250, 1.6, 0.3, 7), (260, 430, 1.2, 0, 7)], 0.5), (21.5, [(1200, 700, 0.5, 0.35, 14), (1150, 660, 0.6, 0, 14)], 0.24)):
        add_wrapped(calls, at * SR, echo(call(notes), 0.6, 1.1) * gain)
    save("S_CallsB", calls + 0.004 * noise(L, band(200, 900, -0.5)) * slow(L, (2, 5), 0.4, 1.0), 0.42)
    # Somewhere in the workshop something hums, ticks and has forgotten why.
    L = 12.0
    t = np.arange(int(L * SR)) / SR
    hum = 0.22 * (np.sin(2 * np.pi * 98 * t) + 0.5 * np.sin(2 * np.pi * 147 * t) + 0.2 * np.sin(2 * np.pi * 294 * t)) * slow(L, (1, 2, 3), 0.25, 1.0)
    for i in range(24):
        add_wrapped(hum, (i * 0.5 + (0.04 if i % 3 == 1 else 0)) * SR, mix(tone(1500 if i % 2 else 1180, 0.05, 0.006), hit(0.04, 500, 1500, 0.0006, 0.006)) * 0.35)
    for at in (3.3, 8.7):
        add_wrapped(hum, at * SR, creak(0.6, 240, 200, 0.03) * 0.3)
    save("S_Workshop", hum, 0.42)

    # The first evening: a small harmonium somewhere on the hill, and a bell now and then. It goes round without a seam.
    L = 48.0
    air = np.zeros(int(L * SR))
    chords = ((87.31, 130.81, 220.0, 329.63, 392.0), (110.0, 164.81, 220.0, 261.63, 392.0), (73.42, 146.83, 220.0, 261.63, 329.63), (58.27, 116.54, 174.61, 220.0, 293.66),
              (65.41, 130.81, 196.0, 293.66, 329.63), (87.31, 130.81, 174.61, 220.0, 261.63))
    long = 12.5
    t = np.arange(int(long * SR)) / SR
    swell = np.minimum(1.0, t / 4.0) * np.minimum(1.0, (long - t) / 5.0)
    swell = swell * swell * (3 - 2 * swell)
    for i, chord in enumerate(chords):
        x = np.zeros(len(t))
        for j, f in enumerate(chord):
            for off_, g in ((0.9988, 0.5), (1.0013, 0.5)):
                phase = 2 * np.pi * f * off_ * t + 0.25 * np.sin(2 * np.pi * (4.1 + 0.3 * j) * t + j)
                x += g * (0.9 if j == 0 else 0.55) * sum(np.sin(h * phase + j) / h ** 1.7 for h in range(1, 7))
        add_wrapped(air, i * 8.0 * SR, x * swell * 0.16)
    for at, f in ((3.2, 783.99), (6.1, 659.26), (11.5, 880.0), (14.6, 783.99), (20.2, 659.26), (22.9, 587.33), (27.4, 698.46), (34.8, 783.99), (37.2, 659.26), (39.6, 587.33), (44.3, 523.25)):
        add_wrapped(air, at * SR, bell(f, 3.4, 0.8, ((1.0, 1.0), (2.0, 0.22), (3.01, 0.1))) * np.minimum(1.0, np.arange(int(3.4 * SR)) / (0.012 * SR)) * 0.09)
    save("S_Evening", air + 0.012 * noise(L, band(140, 700, -0.6)) * slow(L, (2, 3), 0.4, 1.0), 0.4)


if __name__ == "__main__":
    main()
