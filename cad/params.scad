// params.scad -- every shared dimension of the system, in millimetres.
// Change a value here and every part follows. Tolerances marked TUNE are the
// ones to adjust after printing the test plates (see docs/TEST_PLATES.md).

$fn = 64;

// ---------------------------------------------------------------- rods
rod_af      = 6.0;   // rod is a 6 x 6 square bar with a V notch along each corner
rod_shelf   = 2.1;   // half-height where each notch starts: the ledges the socket lips sit on
lip_angle   = 30;    // slope of those ledges (lower = holds harder, harder to pull out)
neck_af     = 4.0;   // across-flats of the locking groove near each end
head_len    = 3.0;   // length of the full-size head at each tip
neck_len    = 2.4;   // length of the groove
tip_chamfer = 0.4;

// ---------------------------------------------------------------- grid
// Centre-to-centre distances between connector hubs: 40 * sqrt(2)^k.
// Each size is the diagonal of a square made from the size two steps below,
// so right-angle and 45-degree bracing always closes.
seat = 11.0;                                   // hub centre -> rod tip
cc   = [56.57, 80, 113.14, 160, 226.27];       // sizes 1..5
function rod_len(c) = c - 2*seat;              // 34.57, 58, 91.14, 138, 204.27

// ---------------------------------------------------------------- connectors
conn_t     = 6.0;    // plate thickness (= rod_af, so rods sit flush)
fit        = 0.02;   // TUNE side clearance, rod between the fingers (negative = fingers squeeze)
snap       = 0.40;   // TUNE how far the lips reach over the rod's ledges
lip_z      = 0.02;   // TUNE clearance between lip and ledge (negative = lips press down)
head_fit   = 0.08;   // clearance per side around the rod head (rigid, so never negative)
neck_fit   = 0.12;   // clearance per side at the locking ridge
finger_t   = 1.5;    // socket finger thickness
finger_tip = 25.0;   // TUNE hub centre -> finger tip (longer = steadier rod)
lip_start  = 1.1;    // lips begin this far along the shaft, where the fingers can flex
ridge_len  = 2.15;
hub_r      = 12.0;
hole_d     = 7.7;    // centre hole: a rod passes through and can spin
ilock_fit  = 0.10;   // TUNE clearance per side in the interlock slot
ilock_bump = 0.25;   // grip bump height in the interlock slot

// ---------------------------------------------------------------- track
track_w   = 32;      // overall width
rail_w    = 6;       // each rail
track_t   = 2.4;     // thickness (2.0 for PLA, see print plan)
tie_w     = 4;       // cross-tie width
tie_pitch = 10;      // tie spacing
dt_len    = 3.6;     // puzzle-knob joint: overall length
dt_neck   = 1.6;     //                    neck width
dt_head   = 3.4;     //                    knob diameter
dt_fit    = 0.15;    // TUNE clearance around the knob

// ---------------------------------------------------------------- saddle
sad_w     = 18;      // width across the track (fits between the rails)
sad_wall  = 1.8;
sad_snap  = 0.35;    // TUNE interference per side, saddle onto rod
standoff  = 9.6;     // rod centre -> underside of track (riser = 0)
fork_free = 4.0;     // free arm length below the tie
arm_t     = 1.2;
post_w    = 1.6;
barb      = 0.35;    // TUNE barb overhang gripping the tie
slot_play = 5.5;     // +/- slide of a slotted saddle along the track

// ---------------------------------------------------------------- car
wheel_tread_d = 12;
wheel_flange_d = 16.4;
wheel_tread_w = 5.5;
wheel_flange_w = 1.2;
wheel_boss    = 0.5;
wheel_bore    = 2.3;   // TUNE spins freely on a 2 mm axle
axle_hole     = 2.25;  // TUNE through the chassis
cap_bore      = 1.9;   // TUNE press fit on a 2 mm axle
flange_play   = 0.8;   // side play between flange and rail edge
body_hw       = 10.5;  // chassis half width
car_len       = 46;
wheelbase     = 30;
floor_z0      = 2.8;   // heights are measured from the rail top
floor_z1      = 8.2;
body_top      = 14;
wall_t        = 1.6;
keeper_w      = 10.6;
keeper_t      = 1.4;
keeper_grab   = 1.3;   // how far the keeper hook reaches under the rail

// ---------------------------------------------------------------- helpers
module oct2d(af) { rotate(22.5) circle(d = af / cos(22.5), $fn = 8); }
// octagonal prism along +X starting at x = 0
module oct_prism(af, len) { rotate([0, 90, 0]) linear_extrude(len) oct2d(af); }

// Rod cross-section. Each corner of the square is cut by a V notch whose two
// faces slope at lip_angle; they are the ledges the socket lips rest on. The
// shape is the same after a quarter turn, so a rod fits connectors lying in
// either plane. Flats 4.2 mm wide sit on the bed.
rod_cd = 2*sqrt(pow(rod_af/2, 2) + pow(rod_shelf, 2));   // diameter the rod sweeps when spun
function rod_notch_v() = let(h = rod_af/2, t = (h - rod_shelf)/(cos(lip_angle) + sin(lip_angle)))
    h - t*cos(lip_angle);                                 // inner vertex of the notch (on the diagonal)
module rod_sec_2d(shrink = 0) {
    h = rod_af/2; v = rod_notch_v(); z = rod_shelf;
    offset(delta = -shrink) polygon([
        [ h,  z], [ v,  v], [ z,  h], [-z,  h], [-v,  v], [-h,  z],
        [-h, -z], [-v, -v], [-z, -h], [ z, -h], [ v, -v], [ h, -z]]);
}
module rod_prism(len, shrink = 0) { rotate([0, 90, 0]) linear_extrude(len) rod_sec_2d(shrink); }
// take a 2D shape drawn as (y, z) and extrude it along +X
module extrude_x(len) { rotate([90, 0, 90]) linear_extrude(len) children(); }
