#!/usr/bin/env python3
"""Build docs/PARTS_GUIDE.pdf: every part with its name, plus numbered
pictures of the three test plates.

Run tools/build.py first (needs the STLs and docs/img previews).
Needs OpenSCAD, Pillow, trimesh and reportlab.
"""
import os, shutil, subprocess, tempfile

import trimesh
from PIL import Image, ImageChops, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (Image as RLImage, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix="parts_guide_")
INK = colors.HexColor("#1f2933")
MUTED = colors.HexColor("#5b6770")
RULE = colors.HexColor("#d5dbe0")
ACCENT = colors.HexColor("#0f6e6e")


def openscad(out, *args):
    cmd = ["openscad", "-o", out, *args]
    if not os.environ.get("DISPLAY") and shutil.which("xvfb-run"):
        cmd = ["xvfb-run", "-a"] + cmd
    for _ in range(3):
        subprocess.run(cmd, capture_output=True, text=True)
        if os.path.exists(out):
            return
    raise SystemExit("OpenSCAD did not produce " + out)


def content_box(im, pad=0):
    box = ImageChops.difference(im, Image.new("RGB", im.size, im.getpixel((2, 2)))).getbbox()
    return (max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, im.width), min(box[3] + pad, im.height))


def font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


# ---- test plates: classify each piece, then number it on a top view -------
def classify(plate, parts):
    """Return [(number, piece mesh, badge placement)] for one plate."""
    def ext(m):
        return m.extents
    out = []
    if plate in ("A", "C"):
        discs = sorted([m for m in parts if 22 < ext(m)[0] < 26 and 22 < ext(m)[1] < 26], key=lambda m: m.centroid[0])
        for i, m in enumerate(discs):
            out.append((4 + i // 2, m, "center"))
        for m in parts:
            dx, dy, dz = ext(m)
            if 40 < dx < 60 and dy > 40:
                out.append((1, m, "center"))
            elif 30 < dx < 40 and dy < 7:
                out.append((2, m, "right"))
            elif dx > 120:
                out.append((3, m, "center"))
            elif 50 < dx < 56 and dy < 12:
                out.append((7, m, "right"))
    else:
        joints = sorted([m for m in parts if 44 < ext(m)[0] < 50 and ext(m)[1] > 30], key=lambda m: m.centroid[0])
        for i, m in enumerate(joints):
            out.append((2 + i, m, "center"))
        saddles = sorted([m for m in parts if 20 < ext(m)[0] < 23.5 and ext(m)[2] > 17 and ext(m)[1] < 22], key=lambda m: m.centroid[0])
        for i, m in enumerate(saddles):
            out.append((6 + i, m, "below"))
        for m in parts:
            dx, dy, dz = ext(m)
            if dx > 150:
                out.append((1, m, "center"))
            elif 40 < dx < 50 and dy < 10:
                out.append((5, m, "below"))
            elif dz > 17 and dy > 22:
                out.append((9, m, "below"))
            elif dz < 5 and dx < 14:
                out.append((10, m, "above"))
    if len(out) != len(parts):
        raise SystemExit(f"plate {plate}: recognised {len(out)} of {len(parts)} pieces")
    return out


def plate_picture(plate, stl_name):
    mesh = trimesh.load(os.path.join(ROOT, "stl", stl_name + ".stl"))
    parts = mesh.split(only_watertight=False)
    raw = os.path.join(TMP, f"plate_{plate}.png")
    openscad(raw, "--render", "--imgsize=2400,1700", "--colorscheme=Tomorrow", "--camera=0,0,0,0,0,0,100",
             "--projection=o", "--autocenter", "--viewall", "-D", f'plate="{plate}"',
             os.path.join(ROOT, "cad", "plates.scad"))
    im = Image.open(raw).convert("RGB")
    bx0, by0, bx1, by1 = content_box(im)
    (x0, y0, _), (x1, y1, _) = mesh.bounds
    sx, sy = (bx1 - bx0) / (x1 - x0), (by1 - by0) / (y1 - y0)

    def px(x, y):
        return bx0 + (x - x0) * sx, by1 - (y - y0) * sy

    d = ImageDraw.Draw(im)
    r, f = 30, font(34)
    for num, m, where in classify(plate, parts):
        (ax, ay, _), (bx, by, _) = m.bounds
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        off = r / sx + 1.5
        tx, ty = {"center": (cx, cy), "right": (bx + off, cy), "below": (cx, ay - off), "above": (cx, by + off)}[where]
        X, Y = px(tx, ty)
        d.ellipse([X - r, Y - r, X + r, Y + r], fill="white", outline=(15, 110, 110), width=5)
        t = str(num)
        w = d.textlength(t, font=f)
        d.text((X - w / 2, Y - 21), t, fill=(31, 41, 51), font=f)
    pad = 2 * r + 20
    out = os.path.join(TMP, f"plate_{plate}_numbered.png")
    im.crop((max(bx0 - pad, 0), max(by0 - pad, 0), min(bx1 + pad, im.width), min(by1 + pad, im.height))).save(out)
    return out


def scene(name, body, camera):
    """A small assembled view. Parts are imported from the STLs so the preview
    keeps its colours without the artefacts live boolean geometry gives."""
    src = os.path.join(TMP, name + ".scad")
    with open(src, "w") as fh:
        fh.write(f'module part(n) {{ import(str("{ROOT}/stl/", n, ".stl")); }}\nseat = 11;\n' + body)
    raw = os.path.join(TMP, name + ".png")
    openscad(raw, "--imgsize=1800,1300", "--colorscheme=Tomorrow", f"--camera={camera}", "--projection=o",
             "--autocenter", "--viewall", src)
    im = Image.open(raw).convert("RGB")
    im.crop(content_box(im, 30)).save(raw)
    return raw


def part_picture(name):
    src = os.path.join(ROOT, "docs", "img", name + ".png")
    im = Image.open(src).convert("RGB")
    out = os.path.join(TMP, "part_" + name + ".png")
    im.crop(content_box(im, 12)).save(out)
    return out


# ---- the document -----------------------------------------------------------
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=INK, spaceAfter=6)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=ACCENT, spaceBefore=10, spaceAfter=6, keepWithNext=1)
BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=10.5, leading=14.5, textColor=INK, spaceAfter=6)
SMALL = ParagraphStyle("small", fontName="Helvetica", fontSize=9.5, leading=13, textColor=INK)
NAME = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=INK)
CAP = ParagraphStyle("cap", fontName="Helvetica", fontSize=9, leading=12, textColor=MUTED, spaceAfter=8)


def fit_image(path, max_w, max_h):
    w, h = Image.open(path).size
    k = min(max_w / w, max_h / h)
    return RLImage(path, width=w * k, height=h * k)


def code(t):
    return f'<font face="Courier" size="9.5" color="#0f6e6e">{t}</font>'


def legend(rows, widths):
    data = [[Paragraph("<b>#</b>", SMALL), Paragraph("<b>What I call it</b>", SMALL),
             Paragraph("<b>File in stl/</b>", SMALL), Paragraph("<b>How to recognise it, and what it is for</b>", SMALL)]]
    for n, call, fn, note in rows:
        data.append([Paragraph(f"<b>{n}</b>", SMALL), Paragraph(call, SMALL), Paragraph(code(fn), SMALL), Paragraph(note, SMALL)])
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE),
                           ("LINEBELOW", (0, 0), (-1, 0), 1, INK), ("TOPPADDING", (0, 0), (-1, -1), 5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LEFTPADDING", (0, 0), (-1, -1), 4),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 6)]))
    return t


def catalogue(rows):
    data = []
    for name, call, note in rows:
        data.append([fit_image(part_picture(name), 1.55 * inch, 1.0 * inch),
                     [Paragraph(call, NAME), Paragraph(code(name + ".stl"), SMALL), Paragraph(note, SMALL)]])
    t = Table(data, colWidths=[1.75 * inch, 5.25 * inch])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(0.75 * inch, 0.5 * inch, "Rod-and-connector coaster: parts guide")
    canvas.drawRightString(letter[0] - 0.75 * inch, 0.5 * inch, f"Page {doc.page}")
    canvas.restoreState()


def build():
    W = [0.35 * inch, 1.45 * inch, 2.05 * inch, 3.15 * inch]
    s = []
    s.append(Paragraph("Parts guide", H1))
    s.append(Paragraph("Every printed piece, what I call it in our conversation, and the file it comes from. "
                       "File names are the names of the STL files in the <b>stl/</b> folder. "
                       "The test plates come first, with each piece numbered.", BODY))
    s.append(Paragraph("How the names work", H2))
    s.append(Paragraph(
        "<b>Rods</b> are named by the distance between the centres of the two connectors they join, not by "
        "their own length: " + code("rod_160") + " is 138 mm long.<br/>"
        "<b>Connectors</b> starting with " + code("c") + " are flat and the number is how many sockets they have. "
        "Those starting with " + code("i") + " are interlock connectors: they have a slot, and two of them slide "
        "together at right angles to make a 3D joint.<br/>"
        "<b>Test pieces</b> start with " + code("coupon_") + " or " + code("gauge_") + ". They carry dots or "
        "notches: more dots means a tighter fit.", BODY))

    s.append(Paragraph("The two fits that are easy to mix up", H2))
    a = scene("fit_socket", '''color("orange") part("coupon_socket5");
color("steelblue") rotate(216) translate([seat, 0, 0]) part("rod_57");
color("steelblue") translate([0, 0, 12]) rotate(0) translate([seat, 0, 0]) part("rod_57");''', "0,0,0,60,0,20,100")
    b = scene("fit_interlock", '''module d() { translate([0, 0, -3]) part("coupon_interlock_2"); }
module pair(gap) { color("orange") d(); color("steelblue") translate([gap, 0, 0]) rotate([0, 0, 180]) rotate([90, 0, 0]) d(); }
pair(26);
translate([0, 48, 0]) pair(0);''', "0,0,0,62,0,35,100")
    pics = Table([[fit_image(a, 3.4 * inch, 2.5 * inch), fit_image(b, 3.4 * inch, 2.5 * inch)],
                  [Paragraph("<b>Rods go in the five-socket coupon.</b> Hold the rod end over a pair of fingers, flat "
                             "face down (the raised rod), and press it straight down into the face of the coupon "
                             "until it clicks (the seated rod).", CAP),
                   Paragraph("<b>Slotted discs go with each other.</b> Take two with the same number of dots, turn "
                             "one a quarter turn so the slots face each other (front pair), and slide them together "
                             "until the centres meet (back pair). Rods do not go in these.", CAP)]],
                 colWidths=[3.5 * inch, 3.5 * inch])
    pics.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, 0), "CENTER")]))
    s.append(pics)

    # --- plate C
    s.append(PageBreak())
    s.append(Paragraph("Test plate C: rod socket re-test", H1))
    s.append(Paragraph(code("test_plate_C_socket.stl") + " &nbsp; Print in the frame plastic. This is the current rod and socket design.", BODY))
    s.append(fit_image(plate_picture("C", "test_plate_C_socket"), 7 * inch, 3.3 * inch))
    s.append(Spacer(1, 8))
    rows_sock = [
        (1, "Five-socket coupon", "coupon_socket5.stl",
         "The star with five pairs of fingers and a hole in the middle. Dots behind each socket give its grade, 1 to 5. "
         "Grades 1 and 2 have short fingers, 3 to 5 long ones."),
        (2, "Short rod", "rod_57.stl", "34.6 mm long. Three of them, for trying the sockets."),
        (3, "Long rod", "rod_160.stl", "138 mm long. Use it for the wobble test; its length shows up any play."),
    ]
    s.append(legend(rows_sock, W))

    # --- plate A
    s.append(PageBreak())
    s.append(Paragraph("Test plate A: frame fits", H1))
    s.append(Paragraph(code("test_plate_A_frame.stl") + " &nbsp; Print in the frame plastic.", BODY))
    s.append(fit_image(plate_picture("A", "test_plate_A_frame"), 7 * inch, 3.9 * inch))
    s.append(Spacer(1, 8))
    s.append(legend(rows_sock + [
        (4, "Slotted disc, grade 1", "coupon_interlock_1.stl", "Round disc with a slot to the centre and <b>one dot</b>. Two of them. Loosest interlock."),
        (5, "Slotted disc, grade 2", "coupon_interlock_2.stl", "<b>Two dots.</b> Two of them. The current default."),
        (6, "Slotted disc, grade 3", "coupon_interlock_3.stl", "<b>Three dots.</b> Two of them. Tightest interlock."),
        (7, "Hole gauge", "gauge_bore.stl", "Bar with two rows of holes, 1.8 to 2.5 mm, smallest at the end with the cut-off corner. For sizing the holes that take the 2 mm car axle."),
    ], W))
    s.append(Spacer(1, 6))
    s.append(Paragraph("If you printed plate A before the joint was reworked, the pieces have the same names, but your "
                       "coupon has five equal short sockets and the rods are eight-sided. The slotted discs and the "
                       "hole gauge have not changed.", CAP))

    # --- plate B
    s.append(PageBreak())
    s.append(Paragraph("Test plate B: track fits", H1))
    s.append(Paragraph(code("test_plate_B_track.stl") + " &nbsp; Print in PETG, or whatever the track will be made of.", BODY))
    s.append(fit_image(plate_picture("B", "test_plate_B_track"), 7 * inch, 3.0 * inch))
    s.append(Spacer(1, 8))
    s.append(legend([
        (1, "Bend-test track piece", "track_straight_160.stl", "The long ladder, 160 mm. A normal straight track piece; here it is for the bend test."),
        (2, "Joint test piece a", "coupon_joint_a.stl", "Short ladder with <b>1 dot</b> on one end tie and <b>2 dots</b> on the other."),
        (3, "Joint test piece b", "coupon_joint_b.stl", "Short ladder with <b>1 dot</b> and <b>3 dots</b>."),
        (4, "Joint test piece c", "coupon_joint_c.stl", "Short ladder with <b>2 dots</b> and <b>3 dots</b>. Join ends that have the same number of dots."),
        (5, "Splice", "track_splice.stl", "Flat bar with four hooks and a small latch. Hooks under four ties to hold a track joint flat."),
        (6, "Saddle, grade 1", "coupon_saddle_1.stl", "Clip with a two-pronged fork on top and <b>one notch</b> on the rounded end. Loosest."),
        (7, "Saddle, grade 2", "coupon_saddle_2.stl", "<b>Two notches.</b> The current default."),
        (8, "Saddle, grade 3", "coupon_saddle_3.stl", "<b>Three notches.</b> Tightest. A saddle clips onto a rod and grips a track tie in its fork."),
        (9, "Bumper", "track_bumper.stl", "Like a saddle fork on a flat base, with one tall post. The end stop for the track."),
        (10, "Collar", "rod_collar.stl", "Small open ring. Two of them. Snaps on a rod either side of a saddle to stop it sliding."),
    ], W))

    # --- catalogue
    s.append(PageBreak())
    s.append(Paragraph("All the parts", H1))
    s.append(Paragraph("Everything the coaster itself is built from.", BODY))
    s.append(Paragraph("Rods", H2))
    s.append(catalogue([
        ("rod_57", "Rod 57", "34.6 mm long. Joins hubs 56.57 mm apart."),
        ("rod_80", "Rod 80", "58 mm long. Joins hubs 80 mm apart."),
        ("rod_113", "Rod 113", "91.1 mm long. Joins hubs 113.14 mm apart."),
        ("rod_160", "Rod 160", "138 mm long. Joins hubs 160 mm apart. The most common rod: legs, rungs and ties."),
        ("rod_226", "Rod 226", "204.3 mm long. Joins hubs 226.27 mm apart. The diagonal brace of a 160 mm square."),
    ]))
    s.append(Paragraph("Flat connectors", H2))
    s.append(catalogue([
        ("connector_c1", "End connector (c1)", "One socket."),
        ("connector_c2", "Straight connector (c2)", "Two sockets, opposite each other. Joins two rods end to end."),
        ("connector_c2L", "Elbow (c2L)", "Two sockets at a right angle. The top corner of every support."),
        ("connector_c3", "Corner (c3)", "Three sockets across a quarter turn: 0, 45 and 90 degrees."),
        ("connector_c3T", "Tee (c3T)", "Three sockets: straight through plus one at a right angle."),
        ("connector_c4", "Four-way (c4)", "Four sockets across 135 degrees."),
        ("connector_c5", "Half star (c5)", "Five sockets across a half turn."),
        ("connector_c8", "Star (c8)", "Eight sockets, all the way round."),
    ]))
    s.append(Paragraph("Interlock connectors", H2))
    s.append(catalogue([
        ("connector_i5", "Interlock, five sockets (i5)", "Has a slot to the centre. Two interlocks slide together at right angles to make a 3D joint. The usual one."),
        ("connector_i7", "Interlock, seven sockets (i7)", "The same with two extra sockets beside the slot, for joints where a diagonal brace arrives there."),
    ]))
    s.append(Paragraph("Track", H2))
    s.append(catalogue([
        ("track_straight_160", "Straight track", "The number in the file name is the length in mm. Files run from track_straight_60 to track_straight_200 in 10 mm steps. Bends by hand into hills and valleys."),
        ("track_curve_r160_45_left", "Curve, left", "An eighth of a circle, 160 mm radius. There is a matching track_curve_r160_45_right. Not used by either layout yet."),
        ("track_splice", "Splice", "Hooks under four ties across a joint between two track pieces and keeps it flat."),
        ("track_bumper", "Bumper", "End stop. Clips onto a tie near each end of the track."),
    ]))
    s.append(Paragraph("Track supports", H2))
    s.append(catalogue([
        ("saddle_slotted", "Saddle", "Clips onto a rod; the fork on top grips a track tie. The rod sits in a slot so the track can settle lengthwise."),
        ("saddle_riser_20", "Riser saddle", "A saddle with a taller neck, to lift the track. Files saddle_riser_05 to saddle_riser_30; the number is the extra height in mm."),
        ("saddle_fixed", "Fixed saddle", "A saddle with a round clip instead of a slot, so the track cannot slide. Spare option; the layouts do not need it."),
        ("rod_collar", "Collar", "Open ring that snaps on a rod each side of a saddle."),
    ]))
    s.append(Paragraph("Car", H2))
    s.append(catalogue([
        ("car_chassis", "Chassis", "The body of the car. Two 2 mm metal axles pass through the holes."),
        ("car_wheel", "Wheel", "Four per car. The wide flange goes on the outside of the rail."),
        ("car_axle_cap", "Axle cap", "Four per car. Presses onto each axle end to keep the wheel on."),
        ("car_keeper", "Keeper", "Snaps over the car once it is on the track. Its hooks sit under both rails so the car cannot jump off."),
    ]))
    out = os.path.join(ROOT, "docs", "PARTS_GUIDE.pdf")
    SimpleDocTemplate(out, pagesize=letter, leftMargin=0.75 * inch, rightMargin=0.75 * inch, topMargin=0.7 * inch,
                      bottomMargin=0.8 * inch, title="Parts guide", author="").build(s, onFirstPage=footer, onLaterPages=footer)
    print("wrote", out)


if __name__ == "__main__":
    build()
    shutil.rmtree(TMP, ignore_errors=True)
