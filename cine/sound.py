"""Makes the film's soundtrack: a launch and an explosion for every shell in wwy.json, timed to the picture.

Usage: python cine/sound.py <frames dir (…/screenshots)> <out.wav> [minecraft]
"minecraft" makes it from the game's own sounds instead (fireworks, explosions, thunder, fire); those are Mojang's, read
from Loom's download of the game, and must not be copied into the repo.
Needs numpy and ffmpeg, and two recordings of real firework displays, in RECORDINGS as bsb0831/0831.wav and
bsb2672/2672.wav: "Fireworks #1" (a Spanish town) and "Fireworks #2" (Cauterets, in the Pyrenees: the booms roll round
the valley) by Joseph SARDIN, bigsoundbank.com, public domain (CC0). Single launches, whistles, explosions and crackle are
cut out of them at the times listed below.

Each sound plays with its picture, not late by the real 1 to 8 seconds that sound takes over these distances: the shots
are 3 to 8 seconds long, so most explosions would land in the next shot. Farther shells are quieter, duller and echo
more. Tails ring on over the cuts.

No two shells sound the same: KINDS gives each kind of shell its own character, and within it every shell draws its own
sounds, pitch, length, brightness, second report, sizzle and echo. The recordings also need oga/, the unpacked "25 CC0
bang / firework SFX" (opengameart.org, CC0): short dry bangs, for the small shells and as an edge on the others.
"""
import glob
import json
import math
import os
import subprocess
import sys

import numpy as np

RATE = 48000
FPS = 24
HERE = os.path.dirname(os.path.abspath(__file__))
RECORDINGS = os.environ.get("FIREWORK_RECORDINGS", "D:/tokyo-mc-data/cinegame/firework-recordings")
rng = np.random.default_rng(7)

# single explosions: when each starts and how long until the next one, in seconds
BIG = [(52.72, 1.06), (54.55, 1.09), (56.70, 1.39), (62.23, 0.84), (66.22, 1.27), (68.14, 0.83)]  # 2672
SMALL = [(30.27, 1.09), (48.59, 1.05), (59.50, 0.92), (82.03, 1.12), (94.98, 1.06), (133.80, 0.92), (135.22, 1.01),
         (138.40, 1.30), (197.46, 1.60)]  # 0831
LAST = (73.45, 3.2)  # 2672: the last shell of the night, and its echo round the valley with nothing over it
MORTARS = [(3.08, 1.0), (5.48, 0.8), (6.69, 1.0), (8.17, 1.0), (10.40, 1.0), (11.60, 1.0)]  # 2672: single thuds, dulled below to stand in for the mortar (no launch can be told for sure)
WHISTLES = [(0.6, 2.0), (12.3, 1.9), (20.1, 2.0), (150.7, 1.9), (162.0, 1.8), (166.6, 1.8)]  # 0831: whistling fireworks, the pitch falling
CRACKLE = (24.0, 46.0)  # 2672: crackling stars


def recording(i):
    """One of the recordings, stereo."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(RECORDINGS, f"bsb{i}", f"{i}.wav"), "-f", "f32le",
                          "-ac", "2", "-ar", str(RATE), "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64).reshape(-1, 2).T


def mono(path):
    """A sound file on both channels, from its first audible moment."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"], check=True,
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.float32).astype(np.float64)
    a = a[int(np.argmax(np.abs(a) > 0.1 * np.abs(a).max())):]
    return np.array([a, a])


def game_sounds(*names):
    """Some of Minecraft's sounds."""
    assets = os.path.expanduser("~/.gradle/caches/fabric-loom/assets")
    index = max(glob.glob(os.path.join(assets, "indexes", "*.json")), key=os.path.getmtime)
    files = json.load(open(index, encoding="utf-8"))["objects"]
    keys = [files[f"minecraft/sounds/{n}.ogg"]["hash"] for n in names]
    return [mono(os.path.join(assets, "objects", k[:2], k)) for k in keys]


def pitched(a, k):
    """Played k times as fast (higher and shorter): slower makes a bigger shell of it."""
    t = np.arange(0, a.shape[-1] - 1, k)
    return np.array([np.interp(t, np.arange(a.shape[-1]), c) for c in np.atleast_2d(a)])


def shaped(a, gain):
    """Filtered: gain(f) is how much of each frequency to keep."""
    n = 1 << (a.shape[-1] + RATE // 10).bit_length()  # (a power of two: other lengths can be many times slower)
    g = gain(np.maximum(np.fft.rfftfreq(n, 1 / RATE), 1e-3))
    return np.fft.irfft(np.fft.rfft(a, n) * g, n)[..., :a.shape[-1]]


def lowpass(high):
    return lambda f: 1 / np.sqrt(1 + (f / high) ** 4)


def highpass(low):
    return lambda f: 1 / np.sqrt(1 + (low / f) ** 6)


def deeper(f):
    """Gives back the bass the pocket recorder lost (+11 dB below 110 Hz, nothing under 22 Hz), and some of the snap that
    phone speakers, which have no bass, need to hear a boom at all (+8 dB above 900 Hz)."""
    return (1 + 2.6 / (1 + (f / 110) ** 2.2) + 1.5 / (1 + (900 / f) ** 2)) * highpass(22)(f)


def convolve(a, b):
    n = 1 << (len(a) + len(b)).bit_length()
    return np.fft.irfft(np.fft.rfft(a, n) * np.fft.rfft(b, n), n)[:len(a) + len(b) - 1]


def cut(a, at, seconds, fade=0.12):
    """A piece of a recording from the very start of a bang near `at`."""
    i = int((at - 0.03) * RATE)
    look = np.abs(a[:, i:i + int(0.12 * RATE)]).max(axis=0)
    i += max(0, int(np.argmax(look > 0.25 * look.max())) - int(0.004 * RATE))
    out = a[:, i:i + int(seconds * RATE)].copy()
    n = int(0.003 * RATE)
    out[:, :n] *= np.linspace(0, 1, n)
    n = int(fade * RATE)
    out[:, -n:] *= np.cos(np.linspace(0, math.pi / 2, n)) ** 2
    return out


def loudness(a):
    return math.sqrt(float((a ** 2).mean()) + 1e-12)


def full(a, bass):
    """A bang as it feels standing there. The pocket recorders caught the crack, but little of the boom under it: this
    lifts the body and the echo up toward the crack, and adds a copy slowed to a third under 110 Hz (bass: how much)."""
    a = shaped(a, deeper)
    n = int(0.012 * RATE)
    env = np.sqrt(np.convolve((a ** 2).mean(axis=0), np.ones(n) / n, "same")) + 1e-9
    a = a * np.minimum(2.6, (env / env.max()) ** -0.35)
    low = shaped(pitched(a[:, :int(1.1 * RATE)], 0.34), lambda f: lowpass(110)(f) * highpass(38)(f))[:, :a.shape[1]]
    m = int(0.5 * RATE)
    low[:, -m:] *= np.linspace(1, 0, m)
    a = a / np.abs(a).max()
    a[:, :low.shape[1]] += bass * low / np.abs(low).max()
    return a / np.abs(a).max()


def explosions(a, times, tail, bass):
    """Single bangs, each running on into the valley's echo where the next one would have started."""
    out = []
    for at, gap in times:
        fade = 0.25
        bang = cut(a, at, gap - 0.03, fade)
        n = int(0.15 * RATE)
        level = loudness(bang[:, -int((fade + 0.1) * RATE):-int(fade * RATE)])
        # join the echo where it has died away to the same level
        env = np.sqrt(np.convolve((tail ** 2).mean(axis=0), np.ones(n) / n, "same"))
        start = int(0.35 * RATE)
        below = np.flatnonzero(env[start:] < level)
        j = min(start + (int(below[0]) if len(below) else 0), tail.shape[1] - RATE)
        rest = tail[:, j:] * min(2.0, level / max(1e-6, env[j]))
        m = int(fade * RATE)
        rest = rest.copy()
        rest[:, :m] *= np.sin(np.linspace(0, math.pi / 2, m)) ** 2
        whole = np.zeros((2, bang.shape[1] - m + rest.shape[1]))
        whole[:, :bang.shape[1]] += bang
        whole[:, bang.shape[1] - m:] += rest
        out.append(full(whole, bass))
    return out


def whistle(a, at, seconds):
    """A rising rocket's whistle alone: only its own pitch and overtones, followed through the bangs around it."""
    x = a[:, int(at * RATE):int((at + seconds) * RATE)]
    size, hop = 2048, 512
    win = np.hanning(size + 1)[:size]
    frames = range(0, x.shape[1] - size, hop)
    spec = np.array([[np.fft.rfft(c[i:i + size] * win) for i in frames] for c in x])
    f = np.fft.rfftfreq(size, 1 / RATE)
    mag = np.abs(spec).mean(axis=0) + 1e-9
    # how far each bin stands out from its neighbours; the best path through time that moves at most 2 bins a step
    around = np.array([np.convolve(m, np.ones(31) / 31, "same") for m in mag])
    lo, hi = np.searchsorted(f, (1300, 5200))
    stand = np.log(mag / around)[:, lo:hi]
    best, back = stand[0].copy(), []
    for row in stand[1:]:
        options = np.array([np.roll(best, s) - 0.05 * abs(s) for s in range(-2, 3)])
        pick = options.argmax(axis=0)
        back.append(pick)
        best = options.max(axis=0) + row
    path = [int(best.argmax())]
    for pick in reversed(back):
        path.append(int(np.clip(path[-1] - (pick[path[-1]] - 2), 0, hi - lo - 1)))
    path = np.array(path[::-1]) + lo
    mask = np.zeros(mag.shape)
    for i, b in enumerate(path):
        for k in (1, 2, 3):
            mask[i] = np.maximum(mask[i], np.exp(-((np.arange(len(f)) - k * b) / (1.6 * k)) ** 2) * (0.7 ** (k - 1)))
    # even out the level: the bangs around it lift it here and there
    level = np.array([mag[i, b] for i, b in enumerate(path)])
    limit = np.median(level) * 1.5
    mask *= np.minimum(1, limit / level)[:, None]
    out = np.zeros(x.shape)
    for c in range(2):
        for n, i in enumerate(frames):
            out[c, i:i + size] += np.fft.irfft(spec[c, n] * mask[n], size) * win
    out = out[:, :frames[-1] + size]
    return out / np.abs(out).max()


def limited(a, ceiling):
    """Turned down for a moment wherever it would pass the ceiling, between the samples too. (The game's blasts are so
    sharp that the soft knee the other sounds get left peaks 5 dB higher between the samples.)"""
    n = 1 << a.shape[1].bit_length()
    fine = np.abs(np.fft.irfft(np.fft.rfft(a, n), 4 * n) * 4).max(axis=0)[:4 * a.shape[1]]
    ms = RATE // 1000
    peak = np.maximum.reduceat(fine, np.arange(0, len(fine), 4 * ms))
    reach = 15
    pad = np.pad(peak, reach + 1)
    held = np.max([pad[k:k + len(peak)] for k in range(2 * reach + 3)], axis=0)
    win = np.hanning(2 * reach + 3)[1:-1]
    gain = np.convolve(np.pad(np.minimum(1, ceiling / np.maximum(held, 1e-9)), reach, "edge"), win / win.sum(), "valid")
    return a * np.interp(np.arange(a.shape[1]), (np.arange(len(gain)) + 0.5) * ms, gain)


def echo(seconds, seed):
    """The city answering: a dull, dense tail."""
    r = np.random.default_rng(seed)
    n = int(RATE * seconds)
    t = np.arange(n) / RATE
    a = shaped(r.standard_normal(n), lambda f: lowpass(1300)(f) * highpass(70)(f)) * np.exp(-t * 6.9 / seconds)
    a *= np.minimum(1, t / 0.12)
    return a / math.sqrt(float((a ** 2).sum()))


def level(a):
    """How loud it is heard: its loudest fifth of a second, leaving out the deepest bass, which few speakers play."""
    b = shaped(a[:, :2 * RATE], highpass(150)).mean(axis=0) ** 2
    n = min(RATE // 5, len(b))
    total = np.concatenate([[0], np.cumsum(b)])
    return math.sqrt(float((total[n:] - total[:-n]).max()) / n) + 1e-9


def layered(parts):
    """Sounds on top of each other: (sound, seconds in, dB)."""
    out = np.zeros((2, max(int(at * RATE) + a.shape[1] for a, at, _ in parts)))
    for a, at, db in parts:
        i = int(at * RATE)
        out[:, i:i + a.shape[1]] += a / level(a) * 10 ** (db / 20)
    return out


def dying(a, seconds):
    """Dies away within about this time, if it does not anyway."""
    n = min(a.shape[1], int(2.2 * seconds * RATE))
    t = np.arange(n) / RATE
    return a[:, :n] * np.exp(-2.3 * np.maximum(0, t - 0.03) / seconds) * np.minimum(1, (n - np.arange(n)) / (0.04 * RATE))


def tilted(a, db):
    """Brighter (+) or duller (-): so many dB per factor of 4 above and below 500 Hz."""
    return shaped(a, lambda f: 10 ** (np.clip(np.log(f / 500) / math.log(4), -1.5, 2) * db / 20))


# what each kind of shell sounds like: loudness (dB), pitch, how long it rings (s), brightness (dB), and how often it has
# a second report, a rolling tail, and a sizzle
KINDS = {
    "chrys": dict(db=0, pitch=(0.62, 0.95), ring=(1.2, 3.0), bright=(-5, 2), second=0.25, roll=0.75, sizzle=0.4),   # great golden shells
    "pass": dict(db=-1, pitch=(0.80, 1.20), ring=(0.6, 1.8), bright=(0, 6), second=0.35, roll=0.4, sizzle=0.25),    # flown past, close
    "figure": dict(db=-4, pitch=(0.80, 1.30), ring=(0.3, 1.1), bright=(-4, 4), second=0.55, roll=0.2, sizzle=0.1),  # shapes
    "small": dict(db=-7, pitch=(1.00, 1.70), ring=(0.10, 0.45), bright=(-1, 7), second=0.2, roll=0.05, sizzle=0.15),
    "dots": dict(db=-9, pitch=(1.00, 1.50), ring=(0.12, 0.4), bright=(-6, 1), second=0.1, roll=0.0, sizzle=1.0),    # a soft pop, then twinkling
    "beads": dict(db=-9, pitch=(1.00, 1.40), ring=(0.15, 0.4), bright=(-6, 0), second=0.1, roll=0.0, sizzle=1.0),
    "comet": dict(db=-9, pitch=(0.70, 1.20), ring=(0.2, 0.6), bright=(-8, -2), second=0.0, roll=0.1, sizzle=0.3),
    "embers": dict(db=-5, pitch=(0.70, 1.00), ring=(0.4, 1.0), bright=(-6, -1), second=0.1, roll=0.3, sizzle=1.0),
}


def bag(n):
    """0 to n - 1 in random order, over and over, never the same one twice running."""
    last = -1
    while True:
        order = rng.permutation(n)
        if order[0] == last: order = np.roll(order, 1)
        for i in order: yield int(i)
        last = order[-1]


def camera(shot, t):
    """Where the camera is at t and its view direction on the ground (straight between keys: near enough for sound)."""
    keys = shot["keys"]
    get = lambda i, k: np.array(keys[i][k], float)
    for i in range(len(keys) - 1):
        if t <= keys[i + 1]["t"] or i == len(keys) - 2:
            u = min(1.0, max(0.0, (t - keys[i]["t"]) / max(1e-6, keys[i + 1]["t"] - keys[i]["t"])))
            p = get(i, "p") * (1 - u) + get(i + 1, "p") * u
            return p, get(i, "look") * (1 - u) + get(i + 1, "look") * u - p
    return get(0, "p"), get(0, "look") - get(0, "p")


def join(silent, wav, out, music=None, music_from=0, length=0, rate="192k", fade=None):
    """Puts the fireworks' sound to a silent video, alone or under a song from that second of it. fade: [when the song starts to
    fade, how long that takes], or it is the last 1.5 s."""
    start, long = fade or (length - 1.5, 1.5)
    song = ["-ss", str(music_from), "-t", f"{length:.3f}", "-i", music] if music else []
    mix = ["-filter_complex", f"[1:a]volume=0.4,aresample=48000[f];[2:a]volume=0.85,aresample=48000,afade=t=in:d=0.05,"
           f"afade=t=out:st={start:.3f}:d={long:.3f}[m];[m][f]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.8:level=0[a]",
           "-map", "0:v", "-map", "[a]", "-b:a", rate] if music else ["-map", "0:v", "-map", "1:a", "-b:a", "128k"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, *song, *mix, "-c:v", "copy", "-c:a", "aac",
                    "-movflags", "+faststart", out], check=True)


def main(frames, out, minecraft=False, only=None):
    """only: shots to make the sound for at their planned lengths (cine/preview.py), instead of the filmed frames."""
    root = json.load(open(os.path.join(HERE, "wwy.json"), encoding="utf-8"))
    # what to draw from: bangs for big and for small shells, close up and far away, an edge for some, and the rest
    if minecraft:
        blast, large, blast_far, large_far = game_sounds(*("fireworks/" + n for n in ("blast1", "largeblast1", "blast_far1", "largeblast_far1")))
        tnt = game_sounds(*(f"random/explode{i}" for i in range(1, 5)))
        big, big_far = [large, tnt[0], large, tnt[1], blast, tnt[2], tnt[3]], [large_far, tnt[0], large_far, blast_far, tnt[2]]
        small, small_far = [blast, tnt[3], blast, large, tnt[1]], [blast_far, tnt[3], blast_far, large_far]
        edge = [blast, large]
        rolls = game_sounds("ambient/weather/thunder1", "ambient/weather/thunder2", "ambient/weather/thunder3")
        launch = game_sounds("fireworks/launch1")
        whistles = []
        sizzles = game_sounds("fireworks/twinkle1", "fireworks/twinkle_far1")
        sizzle_at = (0.6, 1.0)  # (the game plays it 0.8 s after the blast)
    else:
        town, valley = recording("0831"), recording("2672")
        tail = cut(valley, *LAST, fade=1.4)
        dry_bangs = [mono(f) for f in sorted(glob.glob(os.path.join(RECORDINGS, "oga", "x", "**", "*.ogg"), recursive=True))
                     if os.path.basename(f)[:3] in ("fw_", "ban", "can") and "loop" not in f and "fw_02" not in f and "fw_04" not in f]
        big = explosions(valley, BIG, tail, 0.45) + [full(tail, 0.45)]
        middle = explosions(town, SMALL, tail, 0.25)
        big_far = big
        small, small_far = middle + dry_bangs, middle
        edge = dry_bangs
        rolls = [tail[:, int(x * RATE):] for x in (0.25, 0.5, 0.8)]
        launch = [shaped(cut(valley, at, d, 0.4), lambda f: deeper(f) * lowpass(650)(f)) for at, d in MORTARS]
        whistles = [whistle(town, at, d) for at, d in WHISTLES]
        crackle = shaped(valley[:, int(CRACKLE[0] * RATE):int(CRACKLE[1] * RATE)], highpass(1500))
        sizzles = [crackle[:, int(x * RATE):int((x + 3) * RATE)] for x in (0, 2.7, 5.4, 8.1, 10.8, 13.5, 16.2, 18.9)]
        sizzle_at = (0.15, 0.7)
    pools = {}

    def draw(name, sounds):
        """The next sound from a bag of them: all are heard before one comes again."""
        if name not in pools: pools[name] = bag(len(sounds))
        return sounds[next(pools[name])]

    def explosion(kind, bulk, d, twinkle):
        """One shell's own explosion, at a loudness of 1. bulk: its size against others of its kind."""
        k = KINDS.get(kind, KINDS["figure"])
        far = d > 400
        name, sounds = ("big", (big, big_far)) if kind in ("chrys", "pass", "comet", "embers") else ("small", (small, small_far))
        if kind == "figure" and rng.random() < 0.4: name, sounds = "big", (big, big_far)
        pitch = rng.uniform(*k["pitch"]) * bulk ** -0.3
        ring = rng.uniform(*k["ring"]) * bulk ** 0.4
        bang = lambda p, r: dying(pitched(draw(name + str(far), sounds[far]), p), r)
        parts = [(bang(pitch, ring), 0, 0)]
        if rng.random() < 0.5:  # another on top of it, so that even the same recording comes out different
            parts.append((bang(pitch * rng.uniform(0.7, 1.3), ring * 0.7), rng.uniform(0, 0.012), rng.uniform(-9, -3)))
        if not far and rng.random() < 0.4:
            parts.append((dying(pitched(draw("edge", edge), rng.uniform(0.9, 1.5)), 0.12), 0, rng.uniform(-9, -4)))
        if rng.random() < k["second"]:
            parts.append((bang(pitch * rng.uniform(0.9, 1.35), ring * 0.6), rng.uniform(0.05, 0.22), rng.uniform(-7, -1)))
        if rng.random() < k["roll"]:
            roll = pitched(draw("roll", rolls), rng.uniform(0.7, 1.15))[:, :int(3.5 * RATE)]
            fade = np.minimum(1, np.arange(roll.shape[1]) / (0.25 * RATE)) * np.minimum(1, (roll.shape[1] - np.arange(roll.shape[1])) / RATE)
            parts.append((roll * fade, 0.05, rng.uniform(-13, -7)))
        out = tilted(layered(parts), rng.uniform(*k["bright"]))
        if twinkle or rng.random() < k["sizzle"]:
            hiss = pitched(draw("sizzle", sizzles), rng.uniform(0.75, 1.35))
            n = min(hiss.shape[1], int(rng.uniform(0.9, 2.4) * RATE))
            u = np.arange(n) / n
            out = layered([(out, 0, 0), (hiss[:, :n] * np.minimum(1, u * 6) * (1 - u) ** rng.uniform(0.7, 2), rng.uniform(*sizzle_at),
                                         rng.uniform(-9, -4) if twinkle else rng.uniform(-18, -12))])
        return out / level(out)

    if only:
        root["shots"] = only
    lengths = {s["name"]: round(s["duration"] * FPS) / FPS for s in only} if only else {s["name"]: len(glob.glob(os.path.join(frames, s["name"], "f_*.png"))) / FPS for s in root["shots"]}
    total = sum(lengths.values())
    dry = np.zeros((2, int(RATE * (total + 8))))
    wet = np.zeros_like(dry)

    def put(sound, at, gain, pan, send):
        """Mixes a sound in at a time in the film; pan -1 left to 1 right; send: how much of it echoes."""
        i = int(round(at * RATE))
        if i < 0:  # begun before the film: a moment early is heard with its first frame, anything longer under way
            sound, i = sound if i > -0.2 * RATE else sound[:, -i:], 0
        sound = sound[:, :dry.shape[1] - i]
        for c, g in enumerate((math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4))):
            # (off to one side, the two channels run together, so that it does not just lose half the recording)
            v = sound[c] * (1 - abs(pan) / 2) + sound[1 - c] * abs(pan) / 2
            dry[c, i:i + len(v)] += v * gain * g * 1.4
            wet[c, i:i + len(v)] += v * gain * g * 1.4 * send

    # the usual size of each kind of shell
    sizes = {}
    for shot in root["shots"]:
        for f in shot["fireworks"]: sizes.setdefault(f.get("use"), []).append(f["scale"] * f.get("r", 1))
    usual = {k: float(np.median(v)) for k, v in sizes.items()}

    start, launches, whistled, blasts = 0.0, 0, 0, 0
    # (in name order, as assemble.py joins them)
    for shot in sorted((s for s in root["shots"] if lengths[s["name"]]), key=lambda s: s["name"]):
        dur = lengths[shot["name"]]
        for f in shot["fireworks"]:
            f = {**root["shells"].get(f.get("use"), {}), **f}
            t, rise, kind = f["t"], f.get("rise", 2.5), f.get("use")
            if t >= dur: continue
            pos, look = camera(shot, t)
            to = np.array(f["at"], float) - pos
            d = float(np.linalg.norm(to))
            # its side of the picture, from the angle between it and the middle of the view (seen from above)
            side = math.atan2(look[0] * to[2] - look[2] * to[0], look[0] * to[0] + look[2] * to[2])
            pan = max(-0.7, min(0.7, side / math.radians(45)))
            near = min(1.0, (300 / max(d, 100)) ** 0.45)     # 1 up to 300 blocks away, 0.6 at 900, 0.36 at 2,800
            far = min(1.0, max(0.0, (d - 250) / 1400))       # 0 close up, 1 from 1,650 blocks
            bulk = min(1.6, max(0.6, f["scale"] * f.get("r", 1) / usual[kind]))
            air = lowpass(11000 - 8000 * far ** 0.7)         # the air between takes the sharpness out
            loud = 0.1 * near * 10 ** ((KINDS.get(kind, KINDS["figure"])["db"] + 5 * math.log2(bulk) + rng.uniform(-3, 3)) / 20)

            # the launch, well under its own explosion: the thump or the hiss, then for some a whistle on the way up. A
            # shell already climbing when the shot starts is heard only from the cut on
            t0 = t - rise
            if t0 >= -0.12:
                up = tilted(dying(pitched(draw("launch", launch), rng.uniform(0.7, 1.35) * bulk ** -0.2), rng.uniform(0.35, 1.6)), rng.uniform(-6, 2))
                put(up / level(up), start + max(0.0, t0), loud * 10 ** (rng.uniform(-17, -10) / 20), pan, 0.3 if whistles else 0)
                launches += 1
            if whistles and kind != "comet" and rng.random() < 0.25:
                w = pitched(draw("whistle", whistles), rng.uniform(0.65, 1.25))
                # it ends just before the burst; what does not fit into the climb, or comes before the cut, is left out
                begin = max(t0 + 0.12, t - 0.06 - w.shape[1] / RATE, 0.0)
                n = int((t - 0.06 - begin) * RATE)
                if n > 0.35 * RATE:
                    w = w[:, -n:] * np.minimum(1, np.minimum(np.arange(n) / (0.15 * RATE), (n - np.arange(n)) / (0.12 * RATE)))
                    put(shaped(w / level(w), lowpass(7000 - 4000 * far)), start + begin, loud * 10 ** (rng.uniform(-18, -11) / 20), pan, 0.6)
                    whistled += 1

            # the explosion (a frame late: a shell's first sparks show in the frame after its time)
            at = start + t + 1 / FPS
            bang = shaped(explosion(kind, bulk, d, f.get("twinkle")), air)
            put(bang, at, loud, pan, rng.uniform(0.05, 0.5) + 0.35 * far if whistles else 0)
            if rng.random() < 0.35:  # thrown back by a building
                put(shaped(bang, lowpass(rng.uniform(500, 1600))), at + rng.uniform(0.18, 0.75), loud * 10 ** (rng.uniform(-14, -7) / 20),
                    float(np.clip(-pan + rng.uniform(-0.4, 0.4), -0.8, 0.8)), 0)
            blasts += 1
        # in a played shot: a rocket let off by hand, three steps away; and the game's own sounds at their times
        for t in shot.get("launches", ()):
            up = tilted(dying(pitched(draw("launch", launch), 1.15), 0.9), 2)
            put(up / level(up), start + t, 0.1 * 10 ** (-5 / 20), 0, 0.3 if whistles else 0)
            launches += 1
            if whistles:
                w = pitched(draw("whistle", whistles), 1.0)[:, :int((dur - t + 0.9) * RATE)]
                n = w.shape[1]
                w = w * np.minimum(1, np.minimum(np.arange(n) / (0.12 * RATE), (n - np.arange(n)) / (0.5 * RATE)))
                put(w / level(w), start + t + 0.1, 0.1 * 10 ** (-13 / 20), 0, 0.5)
        for t, name, pitch, db in shot.get("sounds", ()):
            s = pitched(game_sounds(name)[0], pitch)
            put(s / level(s), start + t, 0.1 * 10 ** (db / 20), 0, 0)
        start += dur

    mix = dry
    for c in range(2):
        mix[c] += 0.32 * convolve(wet[c], echo(3.0, 11 + c))[:mix.shape[1]]
    n = int(round(total * RATE))
    mix = mix[:, :n]
    mix[:, -RATE:] *= np.linspace(1, 0, RATE)
    # (limited to leave room for the peaks AAC adds)
    mix = limited(mix * (1.1 if minecraft else 1.35) / np.quantile(np.abs(mix).max(axis=0), 0.999), 0.62)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s24le", out], input=mix.T.astype(np.float32).tobytes(), check=True)
    print(f"sound {out}: {total:.2f} s, {launches} launches, {whistled} whistles, {blasts} explosions")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "minecraft" in sys.argv[3:])
