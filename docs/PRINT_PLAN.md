# Print plan

Work through the steps in order. Steps 1 and 2 cost about three hours of
printing and tell you whether the tolerances and the car work on your printer
before you start the long frame prints.

## Materials and hardware

| Item | Use | Amount (Starter) |
|---|---|---|
| PLA or PETG | Rods, connectors, car chassis, wheels | about 550 g |
| PETG | Track, splices, saddles, bumpers, collars, keeper | about 130 g |
| 2 mm steel or brass rod | Two axles, 41 mm long each | 82 mm |
| Two M8 nuts, or similar | Ballast in the car tub | optional |

PETG is the right choice for everything that flexes. PLA track cracks when
held in a bend: if you must use PLA, set `track_t = 2.0` in `cad/params.scad`,
re-export, and keep every bend above 200 mm radius.

The frame may be PLA. PETG snaps are more forgiving if a PLA finger breaks.

## Slicer settings

All STLs are already in their print orientation. Nothing needs supports.

| Setting | Value |
|---|---|
| Nozzle / layer height | 0.4 mm / 0.2 mm |
| Walls | 3 (rods and connectors come out nearly solid) |
| Top and bottom layers | 4 |
| Infill | 30 %, any pattern; 100 % for track |
| Elephant-foot compensation | 0.1 to 0.15 mm (the sockets and slots sit on the bed) |
| Brim | 5 mm on `rod_226` and track pieces over 160 mm; none elsewhere |
| Seam | Aligned, for wheels |

Orientation notes:

- Rods lie flat on one face. Connectors and track lie flat.
- Saddles, splices, bumpers, collars and the keeper lie on their side, so each
  snap arm is drawn in one continuous layer. Do not stand them up.
- The chassis prints upright, wheels flange-down.
- The track is the same on both faces. Use the bed side as the running
  surface: it is smoother.

## Step 1: calibration (about 1.5 hours)

Print:

- `coupon_fit` x 1, `rod_57` x 2
- `coupon_interlock` x 2
- `track_straight_80` x 2, `track_splice`, `saddle_slotted`, `track_bumper`,
  `rod_collar`, `rod_160`

Then test, and change the named value in `cad/params.scad` if a fit is wrong.
Re-export with `python3 tools/build.py`.

| Test | Good result | If too tight | If too loose |
|---|---|---|---|
| Press a rod sideways into each coupon socket. One dot is loose, two is the default, three is tight. | Clicks in with thumb pressure, stays put when shaken, pulls back out by hand | Use the one-dot values: `fit = 0.18`, `snap = 0.22` | Use the three-dot values: `fit = 0.08`, `snap = 0.38` |
| Pull the rod along its length | Does not move | | Lower `neck_fit` |
| Slide the two interlock coupons together | Firm push, holds its own weight | Raise `ilock_fit` | Raise `ilock_bump` |
| Join two track pieces | Presses together flat, no visible gap | Raise `dt_fit` | Lower `dt_fit` |
| Hook the splice up through the ties and slide it | Latch clicks, joint stays flat when bent | File the latch bump | |
| Clip the saddle on `rod_160`, then press a tie into it | Both click; saddle swings freely on the rod | Lower `sad_snap` or `barb` | Raise them |
| Bend a track piece around a 300 mm pot or bucket | No whitening or cracking | | |

If the two-dot socket works, the STLs in `stl/` are right as they are.

## Step 2: the car (about 1 hour)

Print `car_chassis`, `car_wheel` x 4, `car_axle_cap` x 4, `car_keeper`.

1. Cut two 41 mm axles and deburr the ends.
2. Push an axle through the chassis. Add a wheel on each end with the flange
   outward, then press a cap on each end. Leave a hair of side play.
3. Spin each wheel. It should turn for a second or two. If it binds, open
   `wheel_bore` or `axle_hole` by 0.1 mm.
4. Set the car on a track piece and snap the keeper over it. The hooks should
   sit under the rails without touching them.

**Measure the friction.** Lay a 200 mm track piece on a board with the car on
it. Raise one end slowly and tap the board until the car keeps rolling. Divide
the height you raised it by the length along the table. That number is the
car's friction. The layouts assume 0.03 to 0.10. A drop of dry lubricant on
the axles helps.

## Step 3: the Starter frame and track

Parts, the bent table and the track cut list are in
[layout/out/shuttle/README.md](../layout/out/shuttle/README.md). Suggested
plates for a 220 x 220 mm bed:

| Plate | Contents | Plates needed | Rough time each |
|---|---|---|---|
| Connectors | 16 per plate | 4 | 3.5 h |
| `rod_160` | 14 per plate, side by side | 3 | 4 h |
| Other rods | 8 x `rod_226`, 8 x `rod_113`, 4 x `rod_80`, 2 x `rod_57` | 2 | 3 h |
| Track | 3 pieces per plate | 2 | 2 h |
| Small parts | Saddles, splices, bumpers, collars | 1 | 3.5 h |

Times assume about 4 mm3 of plastic a second, typical of a bed-slinger at
moderate speed. A fast printer takes less than half. Trust your slicer over
this table. `rod_226` is 204 mm long: if your bed's usable width is under
210 mm, turn it diagonally.

Total for the Starter: about 540 cm3 of plastic and roughly 38 hours at that
rate.

### Assembly

Each bent is a ladder across the track: two legs, a rung at every level, and a
diagonal brace in every 160 mm cell. Bents are joined along the track by tie
rods at floor level and at 160 mm.

1. **Joints.** Where a node has rods both across and along the track, it uses
   two interlock connectors. The rule is the same at every joint: the
   connector across the track (holding the rung) has its slot pointing
   **down**; the connector along the track (holding the ties) has its slot
   pointing **up**. The leg above plugs into the across-track connector, the
   leg below into the along-track one.
2. **Base.** Lay out the two rows of along-track connectors, slots up, joined
   by tie rods. Check the bay lengths against the bent table.
3. **First level.** For each bent, snap a rung between two across-track
   connectors, slots down, and press them onto the base connectors. Add the
   first leg rods and any brace.
4. **Go up one level at a time** using the stack in the bent table. A node
   with no rods along the track takes one flat connector: the smallest type
   with the sockets it needs. `i7` is only needed where a diagonal arrives
   right beside the slot; everywhere else the interlock is an `i5`. The
   assembly picture shows each node, and `assembly.scad` opens in OpenSCAD if
   you want to look closer.
5. **Saddles.** Clip the listed saddle on the middle of each top rung, with a
   collar each side.
6. **Track.** Join the pieces in cut-list order with a splice at each joint,
   on a table. Starting at bent 1, press the nearest tie into each saddle. The
   saddles slide a few millimetres in their slots; do not force a tie that is
   further away than that, check the bent instead.
7. **Bumpers.** Clip one on the second tie from each end, with its post on
   the side the car arrives from.
8. Put the car on at the top and snap the keeper over it.

### First runs

Release the car just past bent 1 and watch how high it climbs on the far side.
The layout sheet lists the expected height for three friction values. A car
that climbs much less than the 0.10 row has a binding wheel or a keeper
rubbing a rail.

Things to look for:

- **Track bounces between supports.** Spans reach 230 mm on the steep parts.
  Raise `track_t` to 2.8 and reprint the affected pieces, or add a bent.
- **Car hunts from side to side.** Reduce `flange_play`.
- **A joint clicks under the wheels.** The splice latch is not home, or the
  joint sits within a saddle's reach: slide the saddle clear.
- **A leg wobbles.** That node's snap is loose; swap the connector, or
  re-export with a larger `snap`.

## Step 4: the Camelback

Sheet: [layout/out/camelback/README.md](../layout/out/camelback/README.md). It
reuses the Starter's parts; the sheet lists the extra ones (about 295 cm3,
20 hours at the same rate).

The model has the car clearing the 225 mm hill for friction up to 0.10. At
0.03 it is close to weightless on the way over, which is what the keeper is
for. If your measured friction is above
0.10, lower the hill before printing: in `layout/coaster_layout.py`, shorten
the two `("line", 153)` moves on either side of the hill and re-run. The
script re-plans the bents, risers, cut list and bill of materials, and checks
every joint again.

## Designing your own ride

A layout is a start height and a list of straight lines and arcs in
`LAYOUTS` at the top of `layout/coaster_layout.py`. Rules that keep it
buildable:

- Bends no tighter than 150 mm radius in PETG track. Both layouts use 200 mm.
- If you change a dimension in `cad/params.scad`, copy it to the constants at
  the top of the layout script too.
- Keep each hill top below the height the car can still reach. The energy
  lines on the elevation drawing show that height for each friction value.
- Over a hill top the car needs speed squared less than g times the radius,
  or it lifts into the keeper. Use a big radius on hills.
- The far end of a shuttle must be higher than the start.

## Not done yet

- **Turns.** `track_curve_r160_45_left` and `_right` are in `stl/`, but the
  support frame for a turn is not designed and the layout script only handles
  straight-line rides. Curves are flat, so a turn has to sit where the car is
  slow.
- **Lift hill.** There is no chain or motor. The car is placed at the top by
  hand.
- **Trains.** One car only; there is no coupler.
- **Real-world testing.** See the status note in the README.

Small parts: keep away from children under three.
