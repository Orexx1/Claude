#!/usr/bin/env python3
"""Digital fit check: put exported parts in their assembled positions and
measure how much solid overlaps. Seated parts must not overlap; parts pushed
past a lock or snap must (that overlap is what holds them).

Run tools/build.py first. Needs trimesh + manifold3d.
"""
import os, sys
import numpy as np
import trimesh
from trimesh.transformations import rotation_matrix as rot, translation_matrix as tr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
X, Y, Z = [1, 0, 0], [0, 1, 0], [0, 0, 1]
SEAT, T = 11.0, 6.0
STANDOFF, TRACK_T = 9.6, 2.4


def load(name):
    return trimesh.load(os.path.join(ROOT, "stl", name + ".stl"))


def moved(mesh, *mats):
    m = mesh.copy()
    for a in mats:            # applied left to right
        m.apply_transform(a)
    return m


def overlap(a, b):
    v = trimesh.boolean.intersection([a, b], engine="manifold")
    return 0.0 if v.is_empty else float(v.volume)


results = []


def expect(label, vol, want_overlap):
    ok = (vol > 0.05) if want_overlap else (vol < 0.01)
    results.append(ok)
    kind = "must overlap" if want_overlap else "must be clear"
    print(f"{'PASS' if ok else 'FAIL'}  {label:58s} {vol:7.3f} mm3  ({kind})")


# 1. rod in a socket ------------------------------------------------------
conn = load("connector_c8")
rod = load("rod_80")
seated = moved(rod, tr([SEAT, 0, 0]))
expect("rod seated in socket", overlap(conn, seated), False)
expect("rod pulled out 0.3 mm along its axis (ridge lock)", overlap(conn, moved(seated, tr([0.3, 0, 0]))), True)
expect("rod lifted 0.3 mm out of the face (lips hold it)", overlap(conn, moved(seated, tr([0, 0, 0.3]))), True)
expect("rod pushed 0.3 mm sideways (finger wall)", overlap(conn, moved(seated, tr([0, 0.3, 0]))), True)
expect("rod through the centre hole", overlap(conn, moved(rod, tr([-20, 0, -3]), rot(np.pi/2, Y), tr([0, 0, 3]))), False)

# 1b. graded test coupon: every grade must seat a rod and still hold it ------
cp = load("coupon_socket5")
short = load("rod_57")
for i in range(5):
    r = moved(short, tr([SEAT, 0, 0]), rot(np.radians(72*i), Z))
    if i < 4:
        expect(f"test coupon grade {i + 1}: rod seated", overlap(cp, r), False)
    else:       # grade 5 is a deliberate squeeze: a thin skin of overlap, nothing more
        v = overlap(cp, r)
        ok = 0.05 < v < 6.0
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {'test coupon grade 5: rod seated (squeeze fit only)':58s} {v:7.3f} mm3")
    expect(f"test coupon grade {i + 1}: rod lifted 0.3 mm (lips hold it)", overlap(cp, moved(r, tr([0, 0, 0.3]))), True)
    expect(f"test coupon grade {i + 1}: rod pulled 0.3 mm out (ridge lock)", overlap(cp, moved(r, tr([0.3*np.cos(np.radians(72*i)), 0.3*np.sin(np.radians(72*i)), 0]))), True)
for g in (1, 2, 3):
    a_ = moved(load(f"coupon_interlock_{g}"), tr([0, 0, -T/2]))
    v = overlap(a_, moved(a_, rot(np.pi/2, X), rot(np.pi, Z)))
    ok = 0.02 < v < 5.0
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {f'interlock test pair grade {g} (grip bumps only)':58s} {v:7.3f} mm3")
# joint test pieces: ends with the same number of dots mate (piece: start at x=0, end at x=40)
ja, jb, jc = load("coupon_joint_a"), load("coupon_joint_b"), load("coupon_joint_c")
pairs = {1: (moved(ja, rot(np.pi, Z)), jb),                                   # a start + b start
         2: (moved(ja, tr([-40, 0, 0])), jc),                                 # a end   + c start
         3: (moved(jb, tr([-40, 0, 0])), moved(jc, rot(np.pi, Z), tr([40, 0, 0])))}   # b end + c end
for g, (left, right) in pairs.items():
    expect(f"joint test grade {g}: pressed together", overlap(left, right), False)
    expect(f"joint test grade {g}: pulled 0.6 mm apart", overlap(left, moved(right, tr([0.6, 0, 0]))), True)

# 2. two interlock connectors at 90 degrees ------------------------------
a = moved(load("connector_i5"), tr([0, 0, -T/2]))
b = moved(a, rot(np.pi/2, X), rot(np.pi, Z))
v = overlap(a, b)
ok = 0.02 < v < 3.0
results.append(ok)
print(f"{'PASS' if ok else 'FAIL'}  {'interlock pair (only the grip bumps may overlap)':58s} {v:7.3f} mm3")
rod_in_b = moved(rod, tr([SEAT, 0, -T/2]), rot(np.pi/2, Z), rot(np.pi/2, X), rot(np.pi, Z))
expect("rod in one interlock half vs. the other half", overlap(a, rod_in_b), False)

# 3. saddle on a rod, tie in the saddle ----------------------------------
# saddle model: x along track, y up (rod centre at 0,0), z across the track
for name in ["saddle_slotted", "saddle_fixed"]:
    sad = load(name)
    rod_s = moved(load("rod_160"), tr([-60, 0, -3]), rot(-np.pi/2, Y))   # along saddle z
    expect(f"{name}: rod in clip", overlap(sad, rod_s), False)
    expect(f"{name}: rod pulled 2 mm down (clip snap)", overlap(sad, moved(rod_s, tr([0, -2.0, 0]))), True)
    trk = moved(load("track_straight_80"), tr([-40, 0, 0]), rot(np.pi/2, X), tr([0, STANDOFF + TRACK_T, 9]))
    expect(f"{name}: tie seated in fork", overlap(sad, trk), False)
    expect(f"{name}: track lifted 0.5 mm (barbs)", overlap(sad, moved(trk, tr([0, 0.5, 0]))), True)

# 4. splice across a joint -----------------------------------------------
# splice model: x along track (joint at 0), y up (track underside at 0), z across
p1 = moved(load("track_straight_80"), tr([-80, 0, 0]))
p2 = load("track_straight_80")
expect("puzzle joint between two track pieces", overlap(p1, p2), False)
expect("puzzle joint pulled 0.4 mm apart", overlap(p1, moved(p2, tr([0.4, 0, 0]))), True)
spl = moved(load("track_splice"), tr([0, 0, -9]), rot(np.pi/2, X))      # -> track coords
for lab, t in [("p1", p1), ("p2", p2)]:
    expect(f"splice locked on, vs track piece {lab}", overlap(spl, t), False)
both = trimesh.util.concatenate([p1, p2])
expect("splice slid back 1 mm (latch)", overlap(moved(spl, tr([-1.0, 0, 0])), both), True)
expect("splice pulled 0.5 mm down (hooks)", overlap(moved(spl, tr([0, 0, -0.5])), both), True)

# 4b. end bumper on the track ----------------------------------------------
bmp = moved(load("track_bumper"), tr([0, 0, -9]), rot(np.pi/2, X))      # tie at x=0, underside z=0
t_b = moved(load("track_straight_80"), tr([-40, 0, 0]))
expect("bumper clipped on a tie", overlap(bmp, t_b), False)
expect("bumper pulled 0.5 mm down (barbs)", overlap(moved(bmp, tr([0, 0, -0.5])), t_b), True)
expect("bumper pushed 1 mm along the track", overlap(moved(bmp, tr([1.0, 0, 0])), t_b), True)

# 5. car on the track -----------------------------------------------------
trk = moved(load("track_straight_160"), tr([-80, 0, -TRACK_T]))          # rail top at z = 0
ch = moved(load("car_chassis"), tr([0, 0, 2.8]))
keeper = moved(load("car_keeper"), tr([0, 0, -5.3]), rot(np.pi/2, X), rot(np.pi/2, Z))
wheel = load("car_wheel")
wheels = []
for sx in (-15, 15):
    for sy in (-1, 1):
        # flange outboard: wheel printed flange-down, axis z -> car y
        w = moved(wheel, rot(sy*np.pi/2, X), tr([sx, sy*(16 + 0.8 + 1.2), 6.0]))
        wheels.append(w)
allw = trimesh.util.concatenate(wheels)
expect("chassis vs track", overlap(ch, trk), False)
expect("wheels vs track (running clearance)", overlap(allw, moved(trk, tr([0, 0, -0.02]))), False)
expect("wheels vs chassis", overlap(allw, ch), False)
expect("keeper vs track", overlap(keeper, trk), False)
expect("keeper vs chassis", overlap(keeper, ch), False)
expect("keeper vs wheels", overlap(keeper, allw), False)
expect("car lifted 2 mm: keeper catches the rails", overlap(moved(keeper, tr([0, 0, 2.0])), trk), True)
expect("car pushed 1.5 mm sideways: flange meets rail", overlap(moved(allw, tr([0, 1.5, 0])), moved(trk, tr([0, 0, -0.02]))), True)

print()
print("all checks passed" if all(results) else f"{results.count(False)} check(s) FAILED")
sys.exit(0 if all(results) else 1)
