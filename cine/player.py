"""Plays Minecraft like a person, on paper: keys pressed and let go tick by tick, a mouse moved in strokes, and the game's own creative
flying, falling and walking worked out from them. What comes out (keys, view, events) is played back in the real game by Demo.java,
whose own physics then do the moving; the places worked out here are only kept to check it by.
"""
import math

import numpy as np

EYE = 1.62
FINE = 6  # view samples a tick


def wrap(a):
    return (a + 180) % 360 - 180


def angles(eye, at):
    d = np.subtract(at, eye)
    return math.degrees(math.atan2(-d[0], d[2])), -math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))


class Player:
    def __init__(self, at, yaw, pitch, floor, seed=1, speed=(0, 0, 0)):
        self.p, self.v = np.array(at, float), np.array(speed, float)
        self.yaw, self.pitch = yaw, pitch
        self.floor, self.flying, self.ground, self.sprint = floor, True, False, False
        self.rng = np.random.default_rng(seed)
        self.ticks, self.view, self.events = [], [(0.0, yaw, pitch)], []
        self.keys, self.since = set(), {}
        self.strokes, self.rest, self.pace = [], 0.0, 1.0  # (pace: over 1, an unhurried hand)
        self.aim = None        # a function: the place to look at, or None to keep the mouse still
        self.want = None       # x, z to go to; and
        self.high = None       # the height to go to (feet)
        self.near, self.run = 0.5, True
        self.jumped, self.trigger = False, 0  # (the double tap)

    @property
    def t(self):
        return len(self.ticks) / 20

    @property
    def eye(self):
        return self.p + (0, EYE, 0)

    # ---- the mouse

    def mouse(self, loose):
        """One tick of the hand: strokes toward what it wants to see, each a little short or past, the next begun before the last has
        quite ended, so that the view keeps flowing while there is something to follow."""
        soft = lambda u: u ** 3 * (10 - 15 * u + 6 * u * u)
        for i in range(1, FINE + 1):
            t = self.t + i / FINE / 20
            for s in self.strokes:
                t0, long, d, bow, was = s
                now = soft(min(1.0, (t - t0) / long) ** 0.85)  # (a hand gets going faster than it settles)
                side = (math.sin(math.pi * now) - math.sin(math.pi * was)) * bow
                self.yaw += d[0] * (now - was) - d[1] * side
                self.pitch = float(np.clip(self.pitch + d[1] * (now - was) + d[0] * side, -90, 90))
                s[4] = now
            self.strokes = [s for s in self.strokes if s[4] < 1]
            if self.aim is not None and t >= self.rest:
                goal = angles(self.eye + (self.v * 3 if self.flying else 0), self.aim())
                left = sum((s[2] * (1 - s[4]) for s in self.strokes), np.zeros(2))
                d = np.array([wrap(goal[0] - self.yaw), goal[1] - self.pitch]) - left
                far = math.hypot(d[0] * math.cos(math.radians(self.pitch)), d[1])
                if far > loose:
                    long = self.pace * (0.12 + 0.075 * math.log2(1 + far / 1.2)) * self.rng.uniform(0.88, 1.15)
                    if far > 14: d = d * self.rng.uniform(0.9, 1.02, 2)
                    if far > 75: d = d * 0.62  # (the hand runs out of desk)
                    self.strokes.append([t, long, d, self.rng.uniform(-0.05, 0.05), 0.0])
                    self.rest = t + long * self.rng.uniform(0.5, 0.75)
            self.view.append((round(t, 5), self.yaw, self.pitch))

    def off(self, at):
        """How many degrees the crosshair is off a place."""
        g = angles(self.eye, at)
        return math.hypot(wrap(g[0] - self.yaw) * math.cos(math.radians(self.pitch)), g[1] - self.pitch)

    # ---- the keys

    def hold(self, key, on, least=2):
        """Presses or lets go of a key, never quicker than fingers do."""
        now = len(self.ticks)
        if (key in self.keys) != on and now - self.since.get(key, -99) >= least:
            self.since[key] = now
            (self.keys.add if on else self.keys.discard)(key)

    def steer(self):
        go = set()
        if self.want is not None:
            coast = self.v[[0, 2]] * (10.1 if not self.ground else 1.2)
            need = np.array(self.want) - self.p[[0, 2]] - coast
            left = float(np.hypot(*need))
            moving = bool(self.keys & set("wasd"))
            if left > (self.near * 0.4 if moving else self.near):
                a = wrap(math.degrees(math.atan2(-need[0], need[1])) - self.yaw)  # 0 ahead, 90 right
                if left > 15 or abs(a) < 55:  # (on the way: forward only, steered with the mouse, and no going before it is turned about right)
                    go = {"w"} if abs(a) < (75 if moving else 55) else set()
                elif left > 2.5: go = {0: {"w"}, 1: {"w", "d"}, 2: {"d"}, 3: {"s", "d"}, 4: {"s"}, 5: {"s", "a"}, 6: {"a"}, 7: {"w", "a"}}[round(a / 45) % 8]
                if "w" in go and left > 9 and self.run: go = go | {"r"}
        for k in "wasd":
            self.hold(k, k in go, 3)
        self.hold("r", "r" in go, 2)
        up = 0
        if self.high is not None and self.flying:
            d = self.high - self.p[1] - self.v[1] * 1.5
            up = 1 if d > (0.15 if "j" in self.keys else 0.7) else -1 if d < (-0.15 if "c" in self.keys else -0.7) else 0
        self.hold("j", up > 0, 2 if "j" in self.keys else 9)  # (never a double tap by accident)
        self.hold("c", up < 0, 2)

    # ---- the game

    def tick(self, loose=0.6, steer=True):
        self.mouse(loose)
        if steer: self.steer()
        k = self.keys
        fwd, side = ("w" in k) - ("s" in k), ("a" in k) - ("d" in k)
        if "r" in k and fwd > 0: self.sprint = True
        if fwd <= 0: self.sprint = False
        v = self.v
        v[np.abs(v) < 0.003] = 0
        if "j" in k and not self.jumped:
            if self.trigger: self.flying, self.trigger = not self.flying, 0
            else: self.trigger = 7
        self.jumped = "j" in k
        self.trigger = max(0, self.trigger - 1)
        if self.flying: v[1] += 0.15 * (("j" in k) - ("c" in k))
        speed = (0.1 if self.sprint else 0.05) if self.flying else (0.026 if self.sprint else 0.02)
        if self.ground and not self.flying: speed = 0.13 if self.sprint else 0.1
        n = max(1.0, math.hypot(fwd, side))
        f, s, y = 0.98 * fwd / n, 0.98 * side / n, math.radians(self.yaw)
        if "j" in k and self.ground and not self.flying: v[1] = 0.42
        v[0] += speed * (s * math.cos(y) - f * math.sin(y))
        v[2] += speed * (f * math.cos(y) + s * math.sin(y))
        rub = 0.6 * 0.91 if self.ground else 0.91
        self.p = self.p + v
        self.ground = False
        if self.p[1] <= self.floor:
            self.p[1], v[1], self.ground = self.floor, 0, True
            self.flying = False
        v[0] *= rub
        v[2] *= rub
        v[1] = v[1] * 0.6 if self.flying else (v[1] - 0.08) * 0.98
        self.ticks.append({"k": "".join(sorted(k)), "p": [round(float(x), 4) for x in self.p]})

    def event(self, what, **o):
        self.events.append({"t": round(self.t, 3), "do": what, **o})

    def wait(self, seconds, loose=0.6):
        for _ in range(round(seconds * 20)):
            self.tick(loose)

    def until(self, done, loose=0.6, most=20):
        end = self.t + most
        while not done():
            self.tick(loose)
            if self.t > end: raise RuntimeError(f"stuck at {self.t:.1f} s: {self.p}, {self.v}")

    def go(self, x, z, y=None, near=0.5, slack=1.2, look=None, loose=2.5, early=0.0):
        """Flies there; looks where it goes unless `look` says else. `early`: is content this far off."""
        self.want, self.near = (x, z), near
        if y is not None: self.high = y
        self.aim = look or (lambda: (x, self.p[1] + EYE - 4, z))
        self.until(lambda: math.hypot(x - self.p[0], z - self.p[2]) < max(near + slack, early)
                   and (y is None or early or abs(y - self.p[1]) < 1), loose)

    def follow(self, path, ahead=20.0, look=None, loose=1.5, early=10.0, walk=0.0):
        """Flies along a line of (x, z) with the eyes on the way in front; `look`(place ahead) says where that is up or down.
        Runs only after `walk` blocks."""
        path = np.array(path, float)
        far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
        s = [0.0]

        def on(d):
            return np.array([np.interp(d, far, path[:, 0]), np.interp(d, far, path[:, 1])])

        def front():
            while s[0] < far[-1] and np.hypot(*(on(s[0]) - self.p[[0, 2]])) < ahead: s[0] += 0.25
            return on(s[0])

        self.near = 0.4
        self.aim = lambda: look(front())

        def done():
            self.want, self.run = tuple(front()), s[0] - ahead >= walk
            return np.hypot(*(path[-1] - self.p[[0, 2]])) < early
        self.until(done, loose)
        self.run = True

    def reach(self, at, x, z, far=4.4, loose=1.2):
        """Goes on toward x, z until a place is within arm's length (the game's is 5)."""
        self.want, self.near, self.aim = (x, z), 0.3, lambda: at
        self.until(lambda: np.linalg.norm(np.subtract(at, self.eye)) < far, loose)

    def click(self, at, what="use", within=1.2, pause=0.12, still=0.8, **o):
        """Puts the crosshair on a place and presses the button. `still`: how far off (degrees) the hand lets it be."""
        self.aim, self.want = lambda: at, None  # (hands off the walking keys: it drifts to a stop)
        self.until(lambda: self.off(at) < within and (within > 2 or not self.strokes), still)
        self.wait(pause * self.rng.uniform(0.8, 1.3), still)
        if what in ("use", "attack"):
            far = float(np.linalg.norm(np.subtract(at, self.eye)))
            assert far < 4.8, f"{at} is out of reach at {self.t:.2f} s: {far:.2f} blocks"
        self.event(what, **o)

    def steady(self, seconds):
        """Hands off keys and mouse (a screen is open)."""
        self.keys, self.strokes = set(), []
        for _ in range(round(seconds * 20)):
            aim, self.aim = self.aim, None
            self.tick(steer=False)
            self.aim = aim

    def fly(self):
        """The jump key twice, on the ground: up in the air."""
        self.want = self.high = None
        for on, n in ((1, 2), (0, 2), (1, 5)):
            (self.keys.add if on else self.keys.discard)("j")
            for _ in range(n): self.tick(2.5, steer=False)
        self.since["j"] = len(self.ticks)
        assert self.flying

    def fall(self):
        """The jump key twice: flying off."""
        self.want = self.high = None
        for on in (1, 0, 1, 0):
            (self.keys.add if on else self.keys.discard)("j")
            for _ in range(2): self.tick(2.5, steer=False)
        assert not self.flying
