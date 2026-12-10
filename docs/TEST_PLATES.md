# Tolerance test plates

Two plates, about two hours each, that settle every snap and slip fit before
any real parts are printed. Each test piece comes in several grades marked
with dots or notches: **more dots = tighter**. Find the grade that feels right,
note it in the table at the bottom, and those numbers go into
`cad/params.scad`.

Print with the settings you will use for the real parts (0.4 mm nozzle, 0.2 mm
layers, 3 walls, no supports, elephant-foot compensation 0.1 to 0.15 mm). A fit
tuned at one set of settings does not carry over to another.

## Plate C: rod socket re-test

`stl/test_plate_C_socket.stl`, 138 x 62 mm, about 11 cm3, under an hour. Print
in the frame plastic. **If you already printed plate A before the joint was
reworked, this is the only plate you need to print again.**

![Plate C](test_plate_C.png)

The first version of the socket held the rod only near the finger tips, on
45-degree faces, and rods wobbled even on the tight grades. The joint was
changed in two ways:

- The rod is now a square bar with a V notch along each corner. The notches
  make near-flat ledges, and the socket lips hook over them. A sideways load
  presses on the lips instead of wedging the fingers apart.
- The fingers can be longer, so the rod is held over more of its length.

Old rods and old connectors do not mix with the new ones.

| Dots | Fingers | `finger_tip` | `fit` | `snap` | `lip_z` |
|---|---|---|---|---|---|
| 1 | short | 21.5 | 0.06 | 0.35 | 0.06 |
| 2 | short | 21.5 | 0.02 | 0.40 | 0.02 |
| 3 | long | 25 | 0.06 | 0.35 | 0.06 |
| 4 (current default) | long | 25 | 0.02 | 0.40 | 0.02 |
| 5 | long, squeezing the rod | 25 | -0.04 | 0.45 | -0.02 |

How to test:

1. Lay a rod end over a socket with one of its flat faces down, and press it
   into the face of the coupon until it clicks. It should take firm thumb
   pressure.
2. Use the long rod for the wobble test, because its length shows up any
   play. Hold the coupon flat and move the far end of the rod up and down,
   then side to side, then try to slide it in and out.
3. Compare grade 2 with grade 4. They have the same fit and differ only in
   finger length, so this shows whether the longer fingers are worth the
   larger connector.
4. Take the rod out by pulling it straight out of the face, close to the
   fingers. It is meant to be harder to remove than the first version. Do not
   lever it out from the far end.

Things worth reporting: which grade is the first with no wobble you care
about, whether any grade is too hard to get in or out, and whether a finger
cracks or turns white at its root.

## Plate A: frame fits

`stl/test_plate_A_frame.stl`, 138 x 94 mm, about 28 cm3. Print in the plastic
you will use for rods and connectors.

![Plate A](test_plate_A.png)

| Piece | Count | Tests |
|---|---|---|
| Five-socket coupon, 1 to 5 dots behind each socket | 1 | Rod snap (same coupon as plate C) |
| Short rods | 3 | Go in the coupon |
| Slotted discs, 1 to 3 dots | 2 of each | Interlock slide fit |
| Hole gauge | 1 | Holes for the 2 mm axle |
| Long rod | 1 | Wobble test, and the saddles on plate B |

**Rod sockets.** See plate C above. Also push a rod through the coupon's
centre hole: it should pass and spin freely.

**Interlock.** Take the two discs with the same number of dots, turn one a
quarter turn so the slots face each other, and slide them together until the
centres meet. The right grade needs a firm push and holds together when you
pick it up by one disc.

| Dots | `ilock_fit` | `ilock_bump` |
|---|---|---|
| 1 | 0.15 | 0.20 |
| 2 (current default) | 0.10 | 0.25 |
| 3 | 0.05 | 0.30 |

**Hole gauge.** Only if you already have the 2 mm axle rod. The holes run from
1.8 to 2.5 mm in 0.1 mm steps, smallest at the end with the cut-off corner.
One row is printed upright, the other sideways. Note three sizes:

- the largest upright hole the rod must be pressed into (axle caps),
- the smallest upright hole it spins in freely (wheels),
- the smallest sideways hole it slides through freely (chassis).

## Plate B: track fits

`stl/test_plate_B_track.stl`, 167 x 105 mm, about 26 cm3. Print in PETG, or
whatever the track will be made of.

![Plate B](test_plate_B.png)

| Piece | Count | Tests |
|---|---|---|
| Short track pieces with dots on the end ties | 3 | Track joint |
| 160 mm track piece | 1 | Bending |
| Splice | 1 | Hooks and latch |
| Saddles, 1 to 3 notches on the end of the clip | 3 | Clip on rod, tie in fork |
| Bumper | 1 | Clip on a tie |
| Collars | 2 | Grip on a rod |

**Track joint.** Each end of a short piece has 1, 2 or 3 dots on the tie next
to it. Press together two ends with the same number of dots, flat on a table.
The right grade goes together with finger pressure, sits flush, and does not
rattle when you pull it lengthwise.

| Dots | `dt_fit` |
|---|---|
| 1 | 0.22 |
| 2 (current default) | 0.15 |
| 3 | 0.08 |

**Splice.** Join the two-dot ends. From underneath, push the four splice hooks
up through the tie windows, then slide the splice the way the hooks point
until the latch clicks behind the joint. The joint should stay flat when you flex the
track. There is only one splice grade; tell me if the hooks will not go
through, or the latch does not click.

**Saddles.** Two separate things to check on each:

1. Clip it on the long rod from plate A or C. The rod got slightly fatter
   across its corners when the joint was reworked, so saddles and collars
   printed before that change are a little too small: reprint plate B's
   saddles and collars with the current files. It should snap on, swing freely
   around the rod, and not fall off.
2. Press a track tie down into the fork. It should click under both barbs and
   lift out again with a firm pull.

| Notches | `sad_snap` | `barb` |
|---|---|---|
| 1 | 0.25 | 0.25 |
| 2 (current default) | 0.35 | 0.35 |
| 3 | 0.45 | 0.45 |

The clip and the fork are set independently, so note a grade for each.

**Bumper and collars.** The bumper clips onto a tie the same way as a saddle
fork. A collar should snap on the rod and grip it; it is meant to be stiff.

**Bend test.** Wrap the 160 mm piece around something about 300 mm across (a
bucket or a large pot). It should bend without whitening or cracking and spring
most of the way back. This is the tightest bend the track is rated for; both
layouts stay gentler than that.

## Results

| Fit | Grade that worked | Notes |
|---|---|---|
| Rod socket (1 to 5): first grade with no wobble | | |
| Rod socket: short fingers (2) versus long (4) | | |
| Interlock (1 to 3) | | |
| Track joint (1 to 3) | | |
| Saddle clip on rod (1 to 3) | | |
| Saddle fork on tie (1 to 3) | | |
| Splice | works / too tight / too loose | |
| Bend test | pass / fail | |
| Axle holes (press / wheel / chassis) | | |

If nothing in a row feels right (even grade 1 is too tight, or grade 5 too
loose), say which way it is off and the range can be shifted. With the grades
filled in, the values go into `cad/params.scad` and `python3 tools/build.py`
re-exports every part to match.

These grades have been checked on the computer only: every one seats its
mating part without overlap and still engages its snap or lock. How they feel
in plastic is what the plates are for.
