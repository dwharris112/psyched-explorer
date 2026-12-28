"""What the tests of the first quest have in common. It plays without Unreal, once with the nodes and once with the understudy,
like test_blueprint.py, whose stand-in for Unreal it borrows. Shows that every scene can be reached and ends, not how it looks.
Every test of a part of the story starts with exec(compile(...)) of this file.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "test_blueprint.py"), encoding="utf-8") as f:
    exec(compile(f.read().split("# ---- the first morning")[0], os.path.join(HERE, "test_blueprint.py"), "exec"))
import psyche_quest as quest  # noqa: E402

TEXTS = {unit: (who, words) for unit, who, words in quest.STORY["texts"]}
SCENES = quest.STORY["scenes"]
heard = []


def listen():
    line = (round(now("Line")), round(now("TStop")), now("LineFor") > 0)
    if (line[1] == 1 or line[2]) and (not heard or heard[-1] != TEXTS[line[0]]):
        heard.append(TEXTS[line[0]])


def talk(*picks, most=120):
    """Goes on through a conversation, and takes the answers that hold these words."""
    picks, begin = list(picks), clock
    while now("TAt") > -0.5 or now("Held") > 0.5:
        listen()
        if now("TStop") == 1.0 and now("LineTime") > 0.2:
            frame((), ("E",))
        elif now("TStop") == 2.0 and now("OptUp") > 0.9:
            offered = [TEXTS[round(now("Opt%d" % (k + 1)))][1] for k in range(round(now("OptN")))]
            want = picks.pop(0)
            k = next((i for i, words in enumerate(offered) if want in words), None)
            assert k is not None, (want, offered)
            while round(now("OptPick")) != k:
                frame((), ("Down",))
            frame((), ("E",))
        else:
            frame()
        assert clock - begin < most, ("this never ends", now("TAt"), now("TWait"), now("TStop"), heard[-3:])
    assert not picks, picks


def said(words): return any(words in w for _, w in heard)


def jump(times=1):
    for _ in range(times):
        frame({"LeftControl"}, ("PageDown",))
        frame()


P = quest.STORY["spots"]


def place(scene):
    """Where the story lets her do this."""
    w = quest.STORY["spot_widths"]
    for r in range(P["rows"]):
        if int(P["scene"][r * w["scene"]:(r + 1) * w["scene"]]) == SCENES[scene]:
            return [float(P[n][r * w[n]:(r + 1) * w[n]]) for n in "xy"]


def use(scene, near=70.0, most=1.0):
    go(*place(scene), near=near)
    wait(0.8)
    assert now("HailUp") > 0.9, (scene, now("SpotNear"))
    tag = TEXTS[round(now("Hail"))][1]
    frame((), ("E",))
    frame()
    return tag


def step():
    """What the slip on her map says."""
    k = round(now("NextStep"))
    return next((s["text"].replace("\n", " ") for w in quest.journal.WORLDS for s in w["steps"] if s["when"][0][0] == "NextStep" and s["when"][0][1] <= k <= s["when"][0][2]), "")


def carry_on(seconds=2.0):
    wait(seconds)
    talk()


def put(name):
    """Stands somewhere at once."""
    for e in (one, two):
        e.at[:] = [*quest.mark(name)[:2], e.at[2]]


def begin(stage):
    """Uses the test key."""
    frame()
    wait(0.2)
    jump(stage)
    wait(1)


def report(what):
    print("%s: %d seconds, %d lines were said, the nodes (%d) and the understudy agree in %d frames (largest gap %.3f in %s)" % (what, clock, len(set(heard)), count + more, checks, *worst))
