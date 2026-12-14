"""Xuan-de Gate, in metres. East +X, north +Y, the imperial way lies to the south."""

from dataclasses import dataclass
from functools import lru_cache
from math import copysign

import bpy

from arch_geometry import pigments
from arch_joinery import frame
from arch_roof import roof
from arch_ornaments import crown


@dataclass(eq=False)
class Tier:
    name: str
    kind: str
    width: float
    depth: float
    eave: float
    rise: float
    xcols: tuple
    ycols: tuple
    floor: float
    jumps: int
    fen: float
    radius: float
    tail: float
    lift: float

    def __post_init__(self):
        self.w = self.width / 2
        self.d = self.depth / 2
        self.hall = self.kind in {"upper", "lower"}
        self.walk = self.kind == "walk"
        self.run = 7.95 if self.kind == "lower" else self.d
        self.hip_break = {"upper": 3.66, "lower": 3.45, "wing": 2.1,
                          "tower": 1.76, "child": 1.10, "walk": 0}[self.kind]
        self.hip_max = {"upper": 1.16, "lower": .81, "wing": .63,
                        "tower": .49, "child": .33, "walk": 0}[self.kind]
        self.ridge_height = {"upper": 1.34, "lower": 0, "wing": .83,
                             "tower": .70, "child": .49, "walk": .39}[self.kind]
        self.overhang = self.d - self.ycols[-1]
        self.scale = self.fen / 0.0171
        self.pitch = 30 * self.fen
        self.outset = self.pitch * self.jumps
        self.inset = self.overhang - self.outset
        self.top = 12 + 21 * (self.jumps + 1) + 15
        if self.kind == "upper":
            self.column = 24.55
        elif self.kind == "lower":
            self.column = 17.40
        else:
            self.column = self.eave - self.fen * self.top - 0.11
        self.fang = self.column + self.fen * self.top
        self.spring = self.fen * (13 if self.hall else 8)
        if self.walk:
            self.spring = 0
        # Lay off purlins from the ridge, subtracting 1/10, then half the
        # previous drop, at each successive construction line (vol. V, 举折).
        spans = {"upper": 6, "lower": 3, "wing": 4, "tower": 3, "child": 2, "walk": 2}
        n = spans[self.kind]
        at_fang = self.fang + 0.76 * self.scale - self.eave
        length = self.run - self.inset
        h = self.rise - at_fang
        drop = 0.1 * h
        profile = [(self.run, self.rise)]
        for j in range(n-1, 0, -1):
            h = h * j / (j+1) - drop
            profile.append((self.inset + length*j/n, at_fang+h))
            drop *= 0.5
        profile.extend([(self.inset, at_fang), (0.0, 0.0)])
        self.profile = list(reversed(profile))

    @lru_cache(maxsize=8192)
    def z(self, t):
        # Mortar bedding rounds off the breaks above each purlin.
        points = self.profile
        h = 0
        previous = 0
        for i, ((u, a), (v, b)) in enumerate(zip(points, points[1:])):
            slope = (b-a) / (v-u)
            dt = t-u
            if i == 0:
                h = slope * dt
            else:
                r = min(0.61, 0.36 * (v-u))
                if dt < -r:
                    break
                h += (slope-previous) * (dt if dt > r else (r+dt)**2/(4*r))
            previous = slope
        return self.eave + h

    def hip_height(self, t):
        foot = self.hip_max * (.33 + .08 * t / self.hip_break)
        rise = min(1, max(0, (t-self.hip_break) / (.12*self.scale)))
        return (1-rise)*foot + rise*self.hip_max*(.83+.17*t/self.run)

    def point(self, x, t, dz=0, side=False):
        """x is along an eave, t runs toward the ridge. Adjacent hips coincide."""
        span = self.d if side else self.w
        y = t - (self.w if side else self.d)
        fold = max(0, 1 - (span - abs(x)) / self.d) * (1 - t/self.d)
        extension = 0
        up = 0
        if not self.walk:
            extension = 0.125 * self.lift * fold**6
            up = self.lift * (0.15*fold**2 + 0.85*fold**5.7)
        return x + copysign(extension, x), y - extension, self.z(t) + up + dz


def _pair(*values):
    return tuple(-x for x in reversed(values)) + values


def build():
    pigments()
    hall = bpy.data.collections.new("宣德楼 · 重檐四阿")
    bpy.context.scene.collection.children.link(hall)
    upper = Tier("七间殿身", "upper", 53, 26.8, 27, 8.2, _pair(3.75, 10.65, 17.05, 22.5),
                 _pair(3.3, 9.4), 12, 4, 0.0171, 0.39, 3.95, 1.70)
    lower = Tier("副阶周匝", "lower", 60.6, 34.4, 19.65, 3.38, _pair(3.75, 10.65, 17.05, 22.5, 26.3),
                 _pair(3.3, 9.4, 13.2), 12, 4, 0.01555, 0.38, 0, 1.53)
    wing = Tier("转角朵楼", "wing", 24, 16, 6.55, 4.82, _pair(3.1, 8.9),
                _pair(1.8, 4.9), 0, 3, 0.0145, 0.32, 2.23, 1.06)
    tower = Tier("母阙", "tower", 18, 12, 5.60, 3.20, _pair(2.3, 6.3),
                 _pair(3.3), 0, 3, 0.0137, 0.28, 2.0, 0.88)
    child = Tier("子阙", "child", 9, 7, 4.0, 1.80, _pair(2.55),
                 _pair(1.55), 0, 2, 0.0119, 0.22, 1.3, 0.53)
    walk = Tier("行廊", "walk", 5, 6.4, 4.30, 1.46, (-2.5, 2.5),
                _pair(1.75), 0, 1, 0.0117, 0.20, 0, 0)
    parts = {}
    terminals = {}
    for tier in (upper, lower, wing, tower, child, walk):
        group = bpy.data.collections.new(tier.name)
        if tier.hall:
            hall.children.link(group)
        else:
            parts["corridor" if tier.walk else tier.kind] = group
        frame(tier, group)
        roof(tier, group)
        crown(tier, group, terminals)
    parts["perches"] = [(-12.36, 0.0, 39.15), (12.36, 0.0, 39.15)]
    return parts
