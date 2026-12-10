#!/usr/bin/env python3
"""Export every printable part to stl/ and a preview image to docs/img/.

Usage: python3 tools/build.py [--no-png] [name ...]
Needs OpenSCAD on PATH. Preview images also need a display (or xvfb-run).
"""
import json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CC = [56.57, 80, 113.14, 160, 226.27]

PARTS = []  # (name, scad, {defines})
for i, c in enumerate(CC):
    PARTS.append((f"rod_{round(c)}", "rod.scad", {"size": i}))
for t in ["c1", "c2", "c2L", "c3", "c3T", "c4", "c5", "c8", "i5", "i7"]:
    PARTS.append((f"connector_{t}", "connector.scad", {"type": t}))
for n in range(6, 21):          # 60 .. 200 mm; longer: openscad -D ties=N cad/track.scad
    PARTS.append((f"track_straight_{n*10}", "track.scad", {"part": "straight", "ties": n}))
PARTS += [
    ("track_curve_r160_45_left", "track.scad", {"part": "curve", "curve_left": True}),
    ("track_curve_r160_45_right", "track.scad", {"part": "curve", "curve_left": False}),
    ("saddle_slotted", "saddle.scad", {"part": "saddle"}),
    ("saddle_fixed", "saddle.scad", {"part": "saddle", "play": 0}),
    ("track_bumper", "saddle.scad", {"part": "bumper"}),
    ("rod_collar", "saddle.scad", {"part": "collar"}),
    ("track_splice", "splice.scad", {}),
    ("car_chassis", "car.scad", {"part": "chassis"}),
    ("car_wheel", "car.scad", {"part": "wheel"}),
    ("car_axle_cap", "car.scad", {"part": "cap"}),
    ("car_keeper", "car.scad", {"part": "keeper"}),
    ("test_plate_A_frame", "plates.scad", {"plate": "A"}),
    ("test_plate_B_track", "plates.scad", {"plate": "B"}),
    ("test_plate_C_socket", "plates.scad", {"plate": "C"}),
    ("coupon_socket5", "coupon.scad", {"part": "socket5"}),
    ("gauge_bore", "coupon.scad", {"part": "bore"}),
]
for g in (1, 2, 3):
    PARTS.append((f"coupon_interlock_{g}", "coupon.scad", {"part": "interlock", "grade": g}))
    PARTS.append((f"coupon_saddle_{g}", "coupon.scad", {"part": "saddle", "grade": g}))
for w in "abc":
    PARTS.append((f"coupon_joint_{w}", "coupon.scad", {"part": "joint", "which": w}))
for r in [5, 10, 15, 20, 25, 30]:
    PARTS.append((f"saddle_riser_{r:02d}", "saddle.scad", {"part": "saddle", "riser": r}))


def define(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return f'"{v}"'
    return str(v)


def run(part, png=True):
    name, scad, defs = part
    args = []
    for k, v in defs.items():
        args += ["-D", f"{k}={define(v)}"]
    src = os.path.join(ROOT, "cad", scad)
    stl = os.path.join(ROOT, "stl", name + ".stl")
    r = subprocess.run(["openscad", "-o", stl, *args, src], capture_output=True, text=True)
    if r.returncode != 0:
        return name, "FAILED: " + r.stderr.strip()[-400:]
    warn = [l for l in r.stderr.splitlines() if "WARNING" in l or "ERROR" in l]
    if png:
        img = os.path.join(ROOT, "docs", "img", name + ".png")
        if os.path.exists(img):
            os.remove(img)
        # --render takes an optional value, so it must not sit directly before the file name
        cmd = ["openscad", "-o", img, "--render", "--imgsize=640,480", "--colorscheme=Tomorrow",
               "--autocenter", "--viewall", *args, src]
        if not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
            cmd = ["xvfb-run", "-a"] + cmd
        for _ in range(3):                     # xvfb can lose a race when run in parallel
            subprocess.run(cmd, capture_output=True, text=True)
            if os.path.exists(img):
                break
    return name, "; ".join(warn) if warn else "ok"


def check():
    """Watertightness, size and volume of every exported STL."""
    try:
        import trimesh
    except ImportError:
        print("trimesh not installed: skipping mesh checks")
        return
    out = {}
    for name, _, _ in PARTS:
        path = os.path.join(ROOT, "stl", name + ".stl")
        if not os.path.exists(path):
            continue
        m = trimesh.load(path)
        ext = [round(float(x), 2) for x in m.extents]
        out[name] = {"watertight": bool(m.is_watertight), "bodies": int(m.body_count),
                     "size_mm": ext, "volume_cm3": round(float(m.volume)/1000, 3)}
        one = m.body_count == 1 or name.startswith("test_plate_")     # plates hold many pieces
        flag = "" if m.is_watertight and one else "   <-- CHECK"
        print(f"{name:28s} {ext[0]:7.1f} x {ext[1]:6.1f} x {ext[2]:5.1f} mm  {out[name]['volume_cm3']:7.2f} cm3{flag}")
    with open(os.path.join(ROOT, "stl", "parts.json"), "w") as f:
        json.dump(out, f, indent=1)


def overview():
    """One contact sheet of all part previews, for the README."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return
    skip = {f"track_straight_{n*10}" for n in range(6, 21)} - {"track_straight_160"}
    names = [p[0] for p in PARTS if p[0] not in skip and not p[0].startswith("saddle_riser_") or p[0] == "saddle_riser_20"]
    ims = []
    for n in names:
        f = os.path.join(ROOT, "docs", "img", n + ".png")
        if os.path.exists(f):
            ims.append((n, Image.open(f).convert("RGB").resize((320, 240))))
    cols = 6
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 320, rows * 240), "white")
    for i, (n, im) in enumerate(ims):
        sheet.paste(im, ((i % cols) * 320, (i // cols) * 240))
        ImageDraw.Draw(sheet).text(((i % cols) * 320 + 8, (i // cols) * 240 + 6), n, fill=(0, 0, 0))
    sheet.save(os.path.join(ROOT, "docs", "parts_overview.png"))


if __name__ == "__main__":
    argv = sys.argv[1:]
    png = "--no-png" not in argv
    names = [a for a in argv if not a.startswith("--")]
    todo = [p for p in PARTS if not names or p[0] in names]
    os.makedirs(os.path.join(ROOT, "stl"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "docs", "img"), exist_ok=True)
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
        for name, status in ex.map(lambda p: run(p, png), todo):
            if status != "ok":
                print(f"{name}: {status}")
    check()
    if png:
        overview()
