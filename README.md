# Rod-and-connector roller coaster for 3D printing

> Also in this repository: [a marble chess cabinet for the Snapmaker U1](chess/README.md).

A construction-toy coaster in the spirit of K'Nex: snap rods, flat connectors
that lock together into 3D joints, flexible ladder track and a rolling car.
Every part prints without supports on a 220 x 220 mm bed.

![Starter layout](layout/out/shuttle/assembly.png)

**Status: designed and checked on the computer, not yet printed.** Every snap
tolerance is a starting value. Print the two
[tolerance test plates](docs/TEST_PLATES.md) first; the
[print plan](docs/PRINT_PLAN.md) covers everything after that.

These parts use their own dimensions. They are not designed to mate with real
K'Nex pieces.

## What is here

| Path | What it is |
|---|---|
| `docs/TEST_PLATES.md` | **Start here**: two tolerance test plates and how to read them |
| `docs/PARTS_GUIDE.pdf` | Every part pictured with its name, and the test plates with each piece numbered |
| `docs/PRINT_PLAN.md` | The plan: materials, slicer settings, calibration, print batches, assembly, tuning |
| `stl/` | Every part, already exported in its print orientation |
| `cad/` | Parametric OpenSCAD sources; all dimensions live in `cad/params.scad` |
| `layout/out/shuttle/` | Starter layout: drawing, bent table, track cut list, bill of materials |
| `layout/out/camelback/` | Full layout with a hill, same contents |
| `layout/coaster_layout.py` | Generator that produced both layouts; edit the profile to design your own |
| `tools/build.py` | Re-exports all STLs and preview images from the CAD |
| `tools/parts_guide.py` | Rebuilds the parts guide PDF |
| `tools/fitcheck.py` | Places parts in their assembled positions and tests every fit |

## The two layouts

| | Starter: Half-Pipe Shuttle | Full: Camelback Run |
|---|---|---|
| Ride | Drop, valley, and a climb the car swings back from | Drop, valley, hill, valley, run-out |
| Size | 0.93 m long, 0.21 m wide, 0.42 m tall | 1.73 m long, 0.21 m wide, 0.43 m tall |
| Track | 1.11 m | 1.95 m |
| Plastic | about 740 g | about 1.1 kg |
| Sheet | [layout/out/shuttle](layout/out/shuttle/README.md) | [layout/out/camelback](layout/out/camelback/README.md) |

Build the Starter first. It has no hill to stall on, so it works whatever your
car's friction turns out to be, and it is the rig for measuring that friction
before you commit plastic to the Camelback.

## The parts

![All parts](docs/parts_overview.png)

- **Rods** are 6 mm square bars with a small V notch along each corner, so
  they print lying flat with no supports. Each end has a head and a groove.
- **Connectors** are 6 mm plates with sockets every 45 degrees. A rod presses
  in sideways: a ridge drops into the groove so it cannot pull out, and lips
  along the fingers hook over the ledges the corner notches make. `c1` to `c8`
  are flat connectors; `i5` and `i7` have a slot so two of them slide together
  at right angles into a 3D joint.
- **Grid.** Hub-to-hub distances are 56.57, 80, 113.14, 160 and 226.27 mm. Each
  is the diagonal of a square two sizes down, so 45-degree braces always fit.
- **Track** is a flat ladder, 32 mm wide and 2.4 mm thick. Straight pieces bend
  by hand into hills and valleys. Ends join with a puzzle knob and a splice
  that hooks under four ties.
- **Saddles** clip a tie to a cross rod. The rod sits in a slot so the track
  can find its own position; risers lift the track in 5 mm steps.
- **Car**: chassis, four flanged wheels on two 2 mm metal axles, and a keeper
  that snaps over the car and hooks under both rails.

## Rebuilding

```
python3 tools/build.py              # STLs + previews (needs OpenSCAD)
python3 tools/fitcheck.py           # fit tests (needs trimesh, manifold3d)
python3 layout/coaster_layout.py    # layouts, drawings, bills of materials
```

What the checks cover: every STL is a single watertight solid; seated parts do
not overlap and every snap, lock and hook does engage when a part is pushed
past it; in both layouts every rod is a standard length, lands in a real
socket and is locked there.

What they do not cover: how the snaps feel in your plastic on your printer, how
the track behaves when bent, and how fast the car really rolls. Those need a
print.
