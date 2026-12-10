#!/usr/bin/env python3
"""Layout generator for the rod-and-connector coaster.

You describe the ride as a side profile (straight lines and arcs). The script
  * places a support bent every bay and picks the rod stack + saddle riser
    that puts the track at the right height,
  * builds the whole frame as nodes and rods and checks that every rod is a
    standard size meeting a real socket,
  * cuts the track into printable pieces with splices kept clear of supports,
  * runs a simple energy model for several friction values,
  * writes a bill of materials, a side-elevation drawing and an OpenSCAD
    assembly you can open or render.

Usage:  python3 layout/coaster_layout.py [shuttle|camelback|all] [--no-render] [--no-verify]
All lengths are millimetres. z = 0 is the centre of the foot connectors; the
table top is 25 mm below that.
"""
import itertools, json, math, os, shutil, subprocess, sys
from collections import Counter, defaultdict

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---- system dimensions (keep in step with cad/params.scad) ----------------
SEAT = 11.0
CC = [56.57, 80.0, 113.14, 160.0, 226.27]
FINGER_TIP = 25.0
TRACK_T = 2.4
TRACK_W = 32.0
TIE_PITCH = 10.0
STANDOFF = 9.6
SLOT_PLAY = 5.5
RISERS = [0, 5, 10, 15, 20, 25, 30]
BENT_W = 160.0            # leg spacing across the track
G = 9810.0                # mm/s^2

PRESETS = {
    "c1": [0], "c2": [0, 180], "c2L": [0, 90], "c3": [0, 45, 90], "c3T": [0, 90, 180],
    "c4": [0, 45, 90, 135], "c5": [0, 45, 90, 135, 180],
    "c8": [0, 45, 90, 135, 180, 225, 270, 315],
}
PRESET_ORDER = ["c1", "c2", "c2L", "c3", "c3T", "c4", "c5", "c8"]

# ---- ride definitions -------------------------------------------------------
# Each profile is a start point (height of the rail top, heading in degrees,
# negative = downhill) and a list of moves:
#   ("line", length)            straight
#   ("arc", radius, heading)    turn until the heading reaches this many degrees
# The last line is stretched automatically so the final bent lands on the grid.
LAYOUTS = {
    "shuttle": {
        "title": "Starter: Half-Pipe Shuttle",
        "start": (345.0, -8.0),
        "moves": [("line", 110), ("arc", 200, -45), ("line", 205), ("arc", 200, 45), ("line", 310)],
        "max_piece": 200,       # longest track piece (fits a 220 mm bed straight)
        "min_radius": 150,      # tightest bend allowed for the flex track
        "bay": 160.0,
        "mode": "shuttle",
    },
    "camelback": {
        "title": "Full: Camelback Run",
        "start": (385.0, -8.0),
        "moves": [("line", 110), ("arc", 200, -45), ("line", 254), ("arc", 200, 30), ("line", 153),
                  ("arc", 350, -30), ("line", 153), ("arc", 200, 40), ("line", 277)],
        "max_piece": 200,
        "min_radius": 150,
        "bay": 160.0,
        "mode": "run",
    },
}

# ---- path -------------------------------------------------------------------
DS = 0.25


class Path:
    def __init__(self, start, moves):
        z0, th0 = start
        x, z, th = 0.0, z0, math.radians(th0)
        X, Z, TH, K = [x], [z], [th], [0.0]
        for mv in moves:
            if mv[0] == "line":
                n = max(1, int(round(mv[1] / DS)))
                step = mv[1] / n
                for _ in range(n):
                    x += step * math.cos(th); z += step * math.sin(th)
                    X.append(x); Z.append(z); TH.append(th); K.append(0.0)
            else:
                r, th1 = mv[1], math.radians(mv[2])
                sign = 1.0 if th1 > th else -1.0
                arc = abs(th1 - th) * r
                n = max(1, int(round(arc / DS)))
                dth = (th1 - th) / n
                step = arc / n
                for _ in range(n):
                    thm = th + dth / 2
                    x += step * math.cos(thm); z += step * math.sin(thm); th += dth
                    X.append(x); Z.append(z); TH.append(th); K.append(sign / r)
        self.X, self.Z, self.TH, self.K = map(np.array, (X, Z, TH, K))
        d = np.hypot(np.diff(self.X), np.diff(self.Z))
        self.S = np.concatenate([[0.0], np.cumsum(d)])
        self.L = float(self.S[-1])

    def at(self, s):
        """Rail-top point, heading and curvature at path distance s."""
        s = min(max(s, 0.0), self.L)
        return (float(np.interp(s, self.S, self.X)), float(np.interp(s, self.S, self.Z)),
                float(np.interp(s, self.S, self.TH)), float(np.interp(s, self.S, self.K)))

    def rod_centre(self, s, riser=0.0):
        x, z, th, _ = self.at(s)
        d = TRACK_T + STANDOFF + riser
        return x + math.sin(th) * d, z - math.cos(th) * d

    def nearest_below(self, cx, cz):
        """Path point whose normal passes through (cx, cz); returns (s, distance)."""
        m = np.abs(self.X - cx) < 90
        idx = np.where(m)[0]
        d = np.hypot(self.X[idx] - cx, self.Z[idx] - cz)
        i = idx[int(np.argmin(d))]
        return float(self.S[i]), float(d.min())


# ---- supports ---------------------------------------------------------------
def stacks():
    out = []
    for n in range(1, 5):
        for combo in itertools.combinations_with_replacement(sorted(CC, reverse=True), n):
            # 160s first: they line up with the bracing and the level ties
            order = sorted(combo, key=lambda c: (c != 160.0, -c))
            out.append(tuple(order))
    return out


ALL_STACKS = stacks()


def choose_stack(path, xb):
    best = None
    for st in ALL_STACKS:
        h = sum(st)
        s, d = path.nearest_below(xb, h)
        _, z, _, _ = path.at(s)
        if z < h:
            continue
        r = d - (TRACK_T + STANDOFF)
        if r < -1.0 or r > RISERS[-1] + 2.5:
            continue
        rp = min(RISERS, key=lambda v: abs(v - r))
        cost = sum(1.0 if c == 160.0 else 1.3 for c in st) + rp / 30.0
        if best is None or cost < best[0]:
            best = (cost, st, rp, r - rp, s)
    if best is None:
        raise SystemExit(f"no rod stack fits the bent at x = {xb:.0f}")
    return best[1:]


def fit_layout(cfg):
    """Stretch the last line until the last support lands on the bay grid."""
    moves = list(cfg["moves"])
    end_margin = 20.0

    def span(extra):
        mv = moves[:-1] + [("line", moves[-1][1] + extra)]
        p = Path(cfg["start"], mv)
        x0, _ = p.rod_centre(end_margin)
        x1, _ = p.rod_centre(p.L - end_margin)
        return p, x0, x1

    p, x0, x1 = span(0)
    target = round((x1 - x0) / 80.0) * 80.0
    lo, hi = -90.0, 90.0
    for _ in range(60):
        mid = (lo + hi) / 2
        _, a, b = span(mid)
        if b - a < target:
            lo = mid
        else:
            hi = mid
    p, x0, x1 = span(hi)
    # make the whole track a multiple of the tie pitch with a tie on the first support
    bays = []
    rem = round(target)
    while rem > 0:
        b = cfg["bay"] if rem >= cfg["bay"] else float(rem)
        bays.append(b); rem -= b
    xs = [x0]
    for b in bays:
        xs.append(xs[-1] + b)
    return p, xs, bays, hi


# ---- frame ------------------------------------------------------------------
def key(p):
    return (round(p[0], 1), round(p[1], 1), round(p[2], 1))


class Frame:
    def __init__(self):
        self.members = []                 # (p, q, cc, kind)
        self.nodes = defaultdict(list)    # key -> [(unit dir, cc)]
        self.pos = {}                     # key -> exact position (keys are rounded)

    def add(self, p, q, kind):
        p, q = np.array(p, float), np.array(q, float)
        L = float(np.linalg.norm(q - p))
        size = min(CC, key=lambda c: abs(c - L))
        if abs(size - L) > 0.3:
            raise SystemExit(f"rod {kind} {p} -> {q} is {L:.2f} mm: not a standard size")
        d = (q - p) / L
        self.members.append((p, q, size, kind))
        self.nodes[key(p)].append((d, size))
        self.nodes[key(q)].append((-d, size))
        self.pos.setdefault(key(p), p)
        self.pos.setdefault(key(q), q)


def build_frame(xs, bents):
    f = Frame()
    hw = BENT_W / 2
    levels = []
    for xb, b in zip(xs, bents):
        zs = [0.0]
        for c in b["stack"]:
            zs.append(zs[-1] + c)
        levels.append(zs)
        for y in (-hw, hw):
            for z0, z1 in zip(zs[:-1], zs[1:]):
                f.add((xb, y, z0), (xb, y, z1), "leg")
        for z in zs:
            f.add((xb, -hw, z), (xb, hw, z), "rung")
        for z0, z1 in zip(zs[:-1], zs[1:]):
            if abs(z1 - z0 - BENT_W) < 0.01:
                f.add((xb, -hw, z0), (xb, hw, z1), "brace")
    for i in range(len(xs) - 1):
        dx = xs[i + 1] - xs[i]
        shared = [z for z in levels[i] if any(abs(z - w) < 0.01 for w in levels[i + 1])]
        tops = (levels[i][-1], levels[i + 1][-1])
        for z in shared:
            # a tie at the top of both bents would sit in the way of nothing, but
            # keep the rail zone clear: ties go on at foot level and mid levels only
            if z > 0 and (abs(z - tops[0]) < 0.01 and abs(z - tops[1]) < 0.01):
                continue
            for y in (-hw, hw):
                f.add((xs[i], y, z), (xs[i + 1], y, z), "tie")
        if abs(dx - 160.0) < 0.01 and len(levels[i]) > 1 and len(levels[i + 1]) > 1 \
                and abs(levels[i][1] - 160.0) < 0.01 and abs(levels[i + 1][1] - 160.0) < 0.01:
            lo, hi = (i, i + 1) if i % 2 == 0 else (i + 1, i)
            for y in (-hw, hw):
                f.add((xs[lo], y, 0.0), (xs[hi], y, 160.0), "long brace")
    return f


def plane_angle(d, e1, e2):
    a = math.degrees(math.atan2(float(np.dot(d, e2)), float(np.dot(d, e1))))
    r = round(a / 45.0) * 45
    if abs(a - r) > 0.5:
        raise SystemExit(f"rod direction {d} is not on a 45 degree socket")
    return int(r) % 360


def match_preset(need):
    """Smallest flat connector covering the needed socket angles.
    Returns (type, rotation, flipped)."""
    need = set(need)
    for t in PRESET_ORDER:
        for flip in (False, True):
            for rot in range(0, 360, 45):
                have = {((-a if flip else a) + rot) % 360 for a in PRESETS[t]}
                if need <= have:
                    return t, rot, flip
    raise SystemExit(f"no connector covers sockets {sorted(need)}")


EX, EY, EZ = np.eye(3)


def assign_connectors(frame):
    """Decide which connector(s) sit at every node. Returns a list of
    (type, position, 3x3 matrix whose columns are the connector's local axes)."""
    out = []
    for k, ends in frame.nodes.items():
        pos = frame.pos[k]
        up = any(d[2] > 0.99 for d, _ in ends)
        down = any(d[2] < -0.99 for d, _ in ends)
        yz = [d for d, _ in ends if abs(d[0]) < 0.01 and abs(d[2]) < 0.99]
        xz = [d for d, _ in ends if abs(d[1]) < 0.01 and abs(d[2]) < 0.99]
        if len(yz) + len(xz) + up + down != len(ends):
            raise SystemExit(f"node {k}: a rod lies outside both connector planes")
        if not xz or not yz:
            e1, dirs = (EY, yz) if yz else (EX, xz)
            need = [plane_angle(d, e1, EZ) for d in dirs] + ([90] if up else []) + ([270] if down else [])
            t, rot, flip = match_preset(need)
            lx = math.cos(math.radians(rot)) * e1 + math.sin(math.radians(rot)) * EZ
            ly = (-math.sin(math.radians(rot)) * e1 + math.cos(math.radians(rot)) * EZ) * (-1 if flip else 1)
            out.append((t, pos, np.column_stack([lx, ly, np.cross(lx, ly)])))
            continue
        # 3D joint: two slotted connectors share the vertical axis. The one with
        # its slot pointing down carries the leg above, the other the leg below.
        for e1, dirs, slot_dir, has_leg in ((EY, yz, -EZ, up), (EX, xz, EZ, down)):
            lx = slot_dir
            ly = e1
            need = [plane_angle(d, lx, ly) for d in dirs] + ([180] if has_leg else [])
            if 0 in need:
                raise SystemExit(f"node {k}: socket needed where the interlock slot is")
            t = "i7" if (45 in need or 315 in need) else "i5"
            out.append((t, pos, np.column_stack([lx, ly, np.cross(lx, ly)])))
    return out


# ---- track pieces -----------------------------------------------------------
def cut_track(total_ties, support_s, max_piece):
    """Piece lengths (in ties) so that no joint is within 35 mm of a support."""
    pieces, pos = [], 0
    while pos < total_ties:
        left = total_ties - pos
        chosen = None
        for n in range(int(max_piece // TIE_PITCH), 5, -1):
            if n > left:
                continue
            end = pos + n
            if end == total_ties:
                chosen = n; break
            if total_ties - end < 6:
                continue
            if all(abs(end * TIE_PITCH - s) >= 35 for s in support_s):
                chosen = n; break
        if chosen is None:
            raise SystemExit("could not place a track joint clear of the supports")
        pieces.append(chosen); pos += chosen
    return pieces


# ---- ride physics -----------------------------------------------------------
def crests(path):
    """Path distances of hill tops that come after the first valley."""
    out, seen_valley = [], False
    for i in range(1, len(path.S) - 1):
        if path.TH[i - 1] < 0 <= path.TH[i]:
            seen_valley = True
        if seen_valley and path.TH[i - 1] > 0 >= path.TH[i]:
            out.append(float(path.S[i]))
    return out


def simulate(path, mu, s0, t_max=90.0):
    """Point-mass car with rolling/bearing friction mu * normal force."""
    dt = 0.0005
    s, v, t = s0, 0.0, 0.0
    vmax, nmax, nmin = 0.0, 1.0, 1.0
    turns, smax = [], s0
    tops = {c: None for c in crests(path)}
    while t < t_max:
        _, _, th, k = path.at(s)
        n = G * math.cos(th) + v * v * k
        drive = -G * math.sin(th)
        fr = mu * abs(n)
        if abs(v) < 1e-6:
            if abs(drive) <= fr:
                break
            a = drive - math.copysign(fr, drive)
        else:
            a = drive - math.copysign(fr, v)
        v_new = v + a * dt
        if v != 0 and v_new * v < 0:
            turns.append(s); v_new = 0.0
        s_new = s + v_new * dt
        for c in tops:
            if tops[c] is None and s < c <= s_new:
                tops[c] = (v_new / 1000.0, n / G)
        v, s = v_new, s_new
        t += dt
        if abs(v) > 1.0:
            vmax = max(vmax, abs(v)); nmax = max(nmax, n / G); nmin = min(nmin, n / G)
        smax = max(smax, s)
        if s >= path.L - 45 or s <= 30:
            turns.append(s); break
    return {"mu": mu, "v_max": vmax / 1000.0, "g_max": nmax, "g_min": nmin,
            "reach_s": smax, "reach_z": path.at(smax)[1], "turns": turns, "tops": tops,
            "rest_s": s, "rest_z": path.at(s)[1], "time": t, "hit_end": s >= path.L - 45, "moved": smax > s0 + 5}


# ---- output -----------------------------------------------------------------
def mat(cols, origin):
    m = np.eye(4)
    m[:3, :3] = cols
    m[:3, 3] = origin
    return "[" + ",".join("[" + ",".join(f"{v:.4f}" for v in row) + "]" for row in m) + "]"


def frame_xz(th):
    t = np.array([math.cos(th), 0, math.sin(th)])
    n = np.array([-math.sin(th), 0, math.cos(th)])
    return t, n


def write_scad(fn, path, frame, conns, saddles, pieces, car_s):
    o = ["// generated by layout/coaster_layout.py -- assembly preview, not a printable part",
         "include <../../../cad/params.scad>", "use <../../../cad/rod.scad>", "use <../../../cad/connector.scad>",
         "use <../../../cad/saddle.scad>", "use <../../../cad/splice.scad>", "use <../../../cad/car.scad>", "$fn = 24;", ""]
    for p, q, size, kind in frame.members:
        d = (q - p) / np.linalg.norm(q - p)
        ref = EZ if abs(d[2]) < 0.9 else EX
        y = np.cross(ref, d); y /= np.linalg.norm(y)
        col = {"leg": "silver", "rung": "lightsteelblue", "tie": "lightsteelblue"}.get(kind, "goldenrod")
        o.append(f'color("{col}") multmatrix({mat(np.column_stack([d, y, np.cross(d, y)]), p + d * SEAT)}) '
                 f"translate([0,0,-rod_af/2]) rod({size - 2 * SEAT:.2f});")
    for t, pos, m in conns:
        col = "crimson" if t.startswith("i") else "orange"
        o.append(f'color("{col}") multmatrix({mat(m, pos)}) translate([0,0,-conn_t/2]) connector_preset("{t}");')
    for sd in saddles:
        t, n = frame_xz(sd["th"])
        c = np.array([sd["cx"], 0, sd["cz"]]) + t * sd["slide"]
        m = np.column_stack([t, n, np.cross(t, n)])
        o.append(f'color("limegreen") multmatrix({mat(m, c)}) translate([0,0,-sad_w/2]) saddle(riser={sd["riser"]});')
    # track drawn as short boxes following the path
    ties = int(round(sum(pieces)))
    o.append('color("dimgray") {')
    for k in range(ties + 1):
        s = k * TIE_PITCH
        x, z, th, _ = path.at(s)
        t, n = frame_xz(th)
        m = np.column_stack([t, EY, n])
        o.append(f"multmatrix({mat(m, np.array([x, 0, z]))}) translate([-tie_w/2,-track_w/2+rail_w,-track_t]) cube([tie_w, track_w-2*rail_w, track_t]);")
        if k < ties:
            x, z, th, _ = path.at(s + TIE_PITCH / 2)
            t, n = frame_xz(th)
            m = np.column_stack([t, EY, n])
            for sy in (-1, 1):
                o.append(f"multmatrix({mat(m, np.array([x, 0, z]))}) translate([-{TIE_PITCH/2 + 0.3},{sy}*(track_w-rail_w)/2-rail_w/2,-track_t]) cube([{TIE_PITCH + 0.6}, rail_w, track_t]);")
    o.append("}")
    pos = 0
    for n_t in pieces[:-1]:
        pos += n_t
        x, z, th, _ = path.at(pos * TIE_PITCH)
        t, n = frame_xz(th)
        m = np.column_stack([t, n, np.cross(t, n)])
        o.append(f'color("red") multmatrix({mat(m, np.array([x, 0, z]) - n * TRACK_T)}) translate([0,0,-sad_w/2]) splice();')
    for s_b, sgn in ((2 * TIE_PITCH, -1), ((ties - 2) * TIE_PITCH, 1)):     # end stops
        x, z, th, _ = path.at(s_b)
        t, n = frame_xz(th)
        m = np.column_stack([t * sgn, n, np.cross(t * sgn, n)])
        o.append(f'color("magenta") multmatrix({mat(m, np.array([x, 0, z]) - n * TRACK_T)}) translate([0,0,-sad_w/2]) bumper();')
    x, z, th, _ = path.at(car_s)
    t, n = frame_xz(th)
    m = np.column_stack([t, EY, n])
    o.append(f"multmatrix({mat(m, np.array([x, 0, z]))}) {{")
    o.append('  color("royalblue") translate([0,0,floor_z0]) chassis();')
    o.append('  color("white") for (sx=[-1,1], sy=[-1,1]) translate([sx*wheelbase/2, sy*(track_w/2+flange_play+wheel_flange_w), wheel_tread_d/2]) rotate([sy*90,0,0]) wheel();')
    o.append('  color("gold") translate([keeper_w/2,0,0]) rotate([90,0,-90]) keeper();')
    o.append("}")
    with open(fn, "w") as fh:
        fh.write("\n".join(o) + "\n")


def draw_elevation(fn, cfg, path, xs, bents, saddles, joints, sims):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(13, 5.6), dpi=130)
    ground = -FINGER_TIP
    ax.axhline(ground, color="0.55", lw=1)
    for xb, b in zip(xs, bents):
        z = 0.0
        ax.plot([xb], [0], "o", color="0.35", ms=5)
        for c in b["stack"]:
            ax.plot([xb, xb], [z, z + c], color="0.35", lw=2.2)
            ax.text(xb + 5, z + c / 2, f"{round(c)}", fontsize=7, color="0.25", va="center")
            z += c
            ax.plot([xb], [z], "o", color="0.35", ms=5)
        if b["riser"]:
            ax.text(xb + 5, z + 8, f"riser {b['riser']}", fontsize=7, color="tab:green")
        ax.text(xb, ground - 14, f"B{b['i'] + 1}\n{xb - xs[0]:.0f}", fontsize=7, ha="center", va="top", color="0.25")
    for i in range(len(xs) - 1):
        ax.plot([xs[i], xs[i + 1]], [0, 0], color="0.6", lw=1.5)
    ax.plot(path.X, path.Z, color="tab:red", lw=2.4, label="track (rail top)")
    for sd in saddles:
        x, z, _, _ = path.at(sd["s"])
        ax.plot([sd["cx"], x], [sd["cz"], z], color="tab:green", lw=1.6)
    for j in joints:
        x, z, _, _ = path.at(j)
        ax.plot([x], [z], "s", color="k", ms=4)
    ax.plot([], [], "s", color="k", ms=4, label="track joint + splice")
    ax.plot([], [], color="tab:green", lw=1.6, label="saddle")
    z0 = cfg["start"][0]
    for sim, ls in zip(sims, [":", "--", "-."]):
        # energy grade line: height the car could still reach
        ax.plot([path.X[0], path.X[-1]], [z0, z0 - sim["mu"] * (path.X[-1] - path.X[0])], ls=ls, lw=0.9, color="tab:blue",
                label=f"energy line, friction {sim['mu']:.2f} (first pass)")
    ax.set_aspect("equal")
    ax.set_xlabel("distance along the layout, mm   (B = bent number, with its distance from bent 1)")
    ax.set_ylabel("height above foot connector centres, mm")
    ax.set_title(f"{cfg['title']}: side elevation. Numbers beside the legs are rod sizes (grid length).")
    ax.legend(fontsize=7, loc="upper center", ncol=3)
    ax.grid(alpha=0.25)
    ax.set_ylim(ground - 60, z0 + 75)
    fig.tight_layout()
    fig.savefig(fn)
    plt.close(fig)


def verify_joints(frame, conns):
    """Put the real STL meshes where the layout says and test every joint:
    each rod end must sit clear inside a socket, and must be locked there
    (pulling it 1 mm along its axis has to hit a connector's ridge)."""
    try:
        import trimesh
    except ImportError:
        return None
    stl = os.path.join(ROOT, "stl")
    if not os.path.exists(os.path.join(stl, "connector_i5.stl")):
        return None
    cache = {}

    def mesh(name, cols, origin, pre):
        if name not in cache:
            cache[name] = trimesh.load(os.path.join(stl, name + ".stl"))
        m = cache[name].copy()
        m.apply_translation(pre)
        t = np.eye(4); t[:3, :3] = cols; t[:3, 3] = origin
        m.apply_transform(t)
        return m

    def vol(a, b):
        v = trimesh.boolean.intersection([a, b], engine="manifold")
        return 0.0 if v.is_empty else float(v.volume)

    at_node = defaultdict(list)
    for t, pos, m in conns:
        at_node[key(pos)].append((t, mesh("connector_" + t, m, pos, [0, 0, -3.0])))
    bad, ends = [], 0
    for p, q, size, kind in frame.members:
        d = (q - p) / np.linalg.norm(q - p)
        ref = EZ if abs(d[2]) < 0.9 else EX
        y = np.cross(ref, d); y /= np.linalg.norm(y)
        cols = np.column_stack([d, y, np.cross(d, y)])
        rod = mesh(f"rod_{round(size)}", cols, p + d * SEAT, [0, 0, -3.0])
        for node, out in ((p, d), (q, -d)):
            ends += 1
            here = at_node[key(node)]
            if any(vol(rod, c) > 0.01 for _, c in here):
                bad.append(f"{kind} rod at {key(node)} collides with a connector")
            pulled = rod.copy(); pulled.apply_translation(out * 1.0)
            if not any(vol(pulled, c) > 0.05 for _, c in here):
                bad.append(f"{kind} rod at {key(node)} is not locked in a socket")
    pairs = 0
    for k, here in at_node.items():
        if len(here) == 2:
            pairs += 1
            v = vol(here[0][1], here[1][1])
            if not 0.02 < v < 3.0:
                bad.append(f"interlock pair at {k} overlaps by {v:.2f} mm3")
    return {"rod_ends": ends, "interlock_pairs": pairs, "problems": bad}


def crop_image(fn, pad=40):
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return
    im = Image.open(fn).convert("RGB")
    box = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((2, 2)))).getbbox()
    if box:
        im.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, im.width), min(box[3] + pad, im.height))).save(fn)


def load_volumes():
    try:
        with open(os.path.join(ROOT, "stl", "parts.json")) as fh:
            return {k: v["volume_cm3"] for k, v in json.load(fh).items()}
    except FileNotFoundError:
        return {}


def run(name, render=True, verify=True):
    cfg = LAYOUTS[name]
    path, xs, bays, stretched = fit_layout(cfg)
    total_ties = int(path.L // TIE_PITCH)
    track_len = total_ties * TIE_PITCH

    bents = []
    for i, xb in enumerate(xs):
        st, riser, err, s = choose_stack(path, xb)
        bents.append({"i": i, "x": xb, "stack": st, "riser": riser, "err": err, "s": s, "h": sum(st)})
    frame = build_frame(xs, bents)
    conns = assign_connectors(frame)

    # saddles: all slotted. Each grips the tie nearest its rod and sits a little
    # off-centre in its slot; together those offsets pin the track lengthwise.
    saddles = []
    for b in bents:
        s_sup = b["s"]
        tie_s = round(s_sup / TIE_PITCH) * TIE_PITCH
        _, _, th, _ = path.at(s_sup)
        saddles.append({"s": tie_s, "s_support": s_sup, "cx": b["x"], "cz": b["h"], "th": th,
                        "riser": b["riser"], "slide": tie_s - s_sup})
    creep_fwd = min(SLOT_PLAY - sd["slide"] for sd in saddles)
    creep_back = min(SLOT_PLAY + sd["slide"] for sd in saddles)
    support_s = [sd["s"] for sd in saddles]
    pieces = cut_track(total_ties, support_s, cfg["max_piece"])
    joints = list(np.cumsum(pieces)[:-1] * TIE_PITCH)

    # checks
    joints_ok = verify_joints(frame, conns) if verify else None
    if joints_ok and joints_ok["problems"]:
        raise SystemExit("joint check failed:\n  " + "\n  ".join(joints_ok["problems"][:20]))
    rmin = float(1.0 / np.abs(path.K).max()) if np.abs(path.K).max() > 0 else float("inf")
    spans = [support_s[i + 1] - support_s[i] for i in range(len(support_s) - 1)]
    car_s = support_s[0] + 40
    sims = [simulate(path, mu, car_s) for mu in (0.03, 0.06, 0.10)]

    # bill of materials
    rods = Counter(m[2] for m in frame.members)
    ctypes = Counter(c[0] for c in conns)
    sad = Counter(f"saddle_riser_{sd['riser']:02d}" if sd["riser"] else "saddle_slotted" for sd in saddles)
    tp = Counter(pieces)
    vols = load_volumes()
    bom = []
    for c in sorted(rods):
        bom.append((f"rod_{round(c)}", rods[c], f"{c - 2 * SEAT:.2f} mm long"))
    for t in sorted(ctypes):
        bom.append((f"connector_{t}", ctypes[t], "interlock half" if t.startswith("i") else "flat"))
    for n_t in sorted(tp, reverse=True):
        bom.append((f"track_straight_{n_t * 10}", tp[n_t], f"ties={n_t} in track.scad"))
    bom.append(("track_splice", len(joints), "one per track joint"))
    for k in sorted(sad):
        bom.append((k, sad[k], ""))
    bom.append(("track_bumper", 2, "end stops"))
    bom.append(("rod_collar", 2 * len(saddles), "one each side of every saddle"))
    bom += [("car_chassis", 1, ""), ("car_wheel", 4, ""), ("car_axle_cap", 4, ""), ("car_keeper", 1, "")]

    def vol(part, n):
        base = part.split(" ")[0]
        if base in vols:
            return vols[base] * n
        if base.startswith("track_straight_"):
            return vols.get("track_straight_160", 7.67) * int(base.split("_")[-1]) / 160.0 * n
        return 0.0
    v_frame = sum(vol(p, n) for p, n, _ in bom if p.startswith(("rod_", "connector_")) and not p.startswith("rod_collar"))
    v_track = sum(vol(p, n) for p, n, _ in bom if p.startswith(("track_", "saddle_", "rod_collar")))
    v_car = sum(vol(p, n) for p, n, _ in bom if p.startswith("car_"))
    v_all = v_frame + v_track + v_car

    out = os.path.join(ROOT, "layout", "out", name)
    os.makedirs(out, exist_ok=True)
    scad = os.path.join(out, "assembly.scad")
    write_scad(scad, path, frame, conns, saddles, pieces, car_s)
    draw_elevation(os.path.join(out, "elevation.png"), cfg, path, xs, bents, saddles, joints, sims)

    L = []
    L.append(f"# {cfg['title']}\n")
    L.append("Generated by `layout/coaster_layout.py`. Edit the profile in that file and re-run to change the ride.\n")
    L.append("![side elevation](elevation.png)\n")
    if os.path.exists(os.path.join(out, "assembly.png")) or render:
        L.append("![assembly](assembly.png)\n")
    xlen = xs[-1] - xs[0]
    L.append("## Size\n")
    L.append(f"- Footprint: about {xlen + 2 * FINGER_TIP:.0f} mm long x {BENT_W + 2 * FINGER_TIP:.0f} mm wide, "
             f"{path.Z.max() + FINGER_TIP + 15:.0f} mm tall")
    L.append(f"- Track length: {track_len:.0f} mm ({total_ties} ties) in {len(pieces)} pieces")
    L.append(f"- {len(bents)} bents, bays of " + ", ".join(f"{b:.0f}" for b in sorted(set(bays), reverse=True)) + " mm")
    L.append(f"- Tightest track bend in the design: {rmin:.0f} mm radius (limit {cfg['min_radius']} mm)")
    L.append(f"- Longest stretch of track between supports: {max(spans):.0f} mm")
    L.append(f"- Lengthwise play of the track in its slotted saddles: +{creep_fwd:.1f} / -{creep_back:.1f} mm\n")
    if joints_ok:
        L.append(f"Joint check: all {joints_ok['rod_ends']} rod ends sit clear in a socket and are locked by its ridge, and all "
                 f"{joints_ok['interlock_pairs']} interlock pairs mesh, tested with the exported STL meshes in their assembled positions.\n")
    L.append("## Bents\n")
    L.append("Heights are from the centre of the foot connectors. Stack is listed from the floor up, by grid size.\n")
    L.append("| Bent | Distance from bent 1 | Leg stack (each leg) | Top rung height | Saddle | Height error |")
    L.append("|---|---|---|---|---|---|")
    for b, sd in zip(bents, saddles):
        kind = f"riser {b['riser']}" if b["riser"] else "standard"
        L.append(f"| B{b['i'] + 1} | {b['x'] - xs[0]:.0f} | {' + '.join(str(round(c)) for c in b['stack'])} | {b['h']:.1f} | {kind} | {b['err']:+.1f} mm |")
    L.append("\n\"Track joint error\" is how far the printed riser height is from the ideal one; the flexible track absorbs it.\n")
    L.append("## Track pieces, in order from the start\n")
    pos = 0
    L.append("| # | Piece | From (mm along track) | To |")
    L.append("|---|---|---|---|")
    for i, n_t in enumerate(pieces):
        L.append(f"| {i + 1} | track_straight_{n_t * 10} | {pos * 10} | {(pos + n_t) * 10} |")
        pos += n_t
    L.append("\nEvery joint gets one `track_splice`. Joints are kept at least 35 mm from every support.\n")
    L.append("## Bill of materials\n")
    L.append("| Part (STL name) | Qty | Note |")
    L.append("|---|---|---|")
    for p, n, note in bom:
        L.append(f"| {p} | {n} | {note} |")
    L.append("| 2 mm steel or brass rod, 41 mm long | 2 | car axles (not printed) |")
    L.append("| ballast: two M8 nuts or similar | 1 set | optional, in the car tub |\n")
    base_json = os.path.join(ROOT, "layout", "out", "shuttle", "layout.json")
    if name != "shuttle" and os.path.exists(base_json):
        with open(base_json) as fh:
            have = json.load(fh)["bom"]
        extra = [(p, n - have.get(p, 0)) for p, n, _ in bom if n > have.get(p, 0)]
        spare = [(p, n - dict((q, m) for q, m, _ in bom).get(p, 0)) for p, n in have.items()
                 if n > dict((q, m) for q, m, _ in bom).get(p, 0)]
        v_extra = sum(vol(p, n) for p, n in extra)
        L.append("## Upgrading from the Starter\n")
        L.append(f"If you already built the Half-Pipe Shuttle, print only these ({v_extra:.0f} cm3, "
                 f"about {v_extra * 1000 / 4 / 3600:.0f} h at 4 mm3/s):\n")
        L.append("| Part | Extra needed |")
        L.append("|---|---|")
        for p, n in extra:
            L.append(f"| {p} | {n} |")
        if spare:
            L.append("\nLeft over from the Starter: " + ", ".join(f"{n} x {p}" for p, n in spare) + ".\n")
    L.append("## Plastic and time\n")
    L.append("Volumes are the solid volumes of the exported STLs. Mass assumes near-solid parts (they are thin, so "
             "walls fill them). Time is volume divided by an average deposition rate, so it is a rough guide only: "
             "use your slicer's figure.\n")
    L.append("| Group | Volume | Mass | Time at 4 mm3/s | Time at 10 mm3/s |")
    L.append("|---|---|---|---|---|")
    for lab, v, rho in (("Frame: rods and connectors (PLA or PETG)", v_frame, 1.24),
                        ("Track, splices, saddles, collars (PETG)", v_track, 1.27), ("Car", v_car, 1.24)):
        L.append(f"| {lab} | {v:.0f} cm3 | {v * rho:.0f} g | {v * 1000 / 4 / 3600:.1f} h | {v * 1000 / 10 / 3600:.1f} h |")
    L.append(f"| **Total** | **{v_all:.0f} cm3** | **{v_frame * 1.24 + v_track * 1.27 + v_car * 1.24:.0f} g** | "
             f"**{v_all * 1000 / 4 / 3600:.0f} h** | **{v_all * 1000 / 10 / 3600:.0f} h** |\n")
    L.append("## Ride check (computer model, not a test)\n")
    L.append("A point-mass car released from rest just after bent 1. Friction is a single number: the fraction of the "
             "car's weight lost to rolling and axle drag. The three values are an assumed range, not measurements: "
             "measure your own car (print plan, step 2) before trusting any hill.\n")
    if cfg["mode"] == "shuttle":
        L.append("| Friction | Top speed | Max g in valley | Far-side height reached (start is %.0f) | Swings before rest |" % path.at(car_s)[1])
        L.append("|---|---|---|---|---|")
        for sim in sims:
            if not sim["moved"]:
                L.append(f"| {sim['mu']:.2f} | does not self-start: give it a push | | | |")
                continue
            L.append(f"| {sim['mu']:.2f} | {sim['v_max']:.2f} m/s | {sim['g_max']:.1f} | "
                     f"{sim['reach_z']:.0f} mm{' (reaches the end bumper)' if sim['hit_end'] else ''} | {len(sim['turns'])} |")
    else:
        L.append("| Friction | Over the hill? | Speed at the hill top | g at the hill top (1 = normal weight, below 0 = keeper holds it down) | Top speed | Max g in a valley |")
        L.append("|---|---|---|---|---|---|")
        for sim in sims:
            if not sim["moved"]:
                L.append(f"| {sim['mu']:.2f} | does not self-start: give it a push | | | | |")
                continue
            for c, hit in sim["tops"].items():
                if hit is None:
                    L.append(f"| {sim['mu']:.2f} | **no**: rolls back from {sim['reach_z']:.0f} mm, hill top is {path.at(c)[1]:.0f} mm | | | {sim['v_max']:.2f} m/s | {sim['g_max']:.1f} |")
                else:
                    L.append(f"| {sim['mu']:.2f} | yes{', and reaches the end bumper' if sim['hit_end'] else ''} | {hit[0]:.2f} m/s | {hit[1]:.2f} | {sim['v_max']:.2f} m/s | {sim['g_max']:.1f} |")
    L.append("")
    with open(os.path.join(out, "README.md"), "w") as fh:
        fh.write("\n".join(L) + "\n")
    with open(os.path.join(out, "layout.json"), "w") as fh:
        json.dump({"bents": [{"x": round(b["x"] - xs[0], 1), "stack": [round(c, 2) for c in b["stack"]], "riser": b["riser"]} for b in bents],
                   "track_pieces_ties": pieces, "bom": {p: n for p, n, _ in bom},
                   "volume_cm3": {"frame": round(v_frame, 1), "track": round(v_track, 1), "car": round(v_car, 1)}}, fh, indent=1)

    if render and shutil.which("openscad"):
        cmd = ["openscad", "-o", os.path.join(out, "assembly.png"), "--imgsize=2000,1000", "--colorscheme=Tomorrow",
               "--camera=0,0,0,70,0,22,100", "--autocenter", "--viewall", scad]
        if not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
            cmd = ["xvfb-run", "-a"] + cmd
        subprocess.run(cmd, capture_output=True, text=True)
        crop_image(os.path.join(out, "assembly.png"))

    print(f"== {cfg['title']} ==")
    print(f"  {len(bents)} bents over {xlen:.0f} mm, track {track_len:.0f} mm in {len(pieces)} pieces, last line stretched {stretched:.1f} mm")
    for b in bents:
        print(f"  B{b['i'] + 1}: x={b['x'] - xs[0]:6.0f}  stack {[round(c) for c in b['stack']]}  riser {b['riser']:2d}  err {b['err']:+.1f}")
    print(f"  rods {dict((round(k), v) for k, v in sorted(rods.items()))}  connectors {dict(sorted(ctypes.items()))}")
    print(f"  min radius {rmin:.0f}, max span {max(spans):.0f}, plastic {v_all:.0f} cm3")
    if joints_ok:
        print(f"  joint check: {joints_ok['rod_ends']} rod ends and {joints_ok['interlock_pairs']} interlock pairs OK")
    print(f"  start z {path.at(car_s)[1]:.0f}, end z {path.Z[-1]:.0f}, lowest {path.Z.min():.0f}, hill tops {[round(path.at(c)[1]) for c in crests(path)]}, "
          f"track creep +{creep_fwd:.1f}/-{creep_back:.1f} mm")
    for sim in sims:
        tops = ["stall" if h is None else f"v={h[0]:.2f} g={h[1]:.2f}" for h in sim["tops"].values()]
        print(f"  mu={sim['mu']:.2f}: vmax {sim['v_max']:.2f} m/s, g {sim['g_min']:.1f}..{sim['g_max']:.1f}, reach z {sim['reach_z']:.0f}, "
              f"hit_end {sim['hit_end']}, turns {len(sim['turns'])}, rest z {sim['rest_z']:.0f}, tops {tops}")
    if rmin < cfg["min_radius"]:
        raise SystemExit("track bend tighter than the limit")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    which = args[0] if args else "all"
    for nm in (LAYOUTS if which == "all" else [which]):
        run(nm, render="--no-render" not in sys.argv, verify="--no-verify" not in sys.argv)
