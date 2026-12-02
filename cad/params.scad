// params.scad -- every shared dimension of the system, in millimetres.
// Change a value here and every part follows. Tolerances marked TUNE are the
// ones to adjust after printing the calibration coupon (see docs/PRINT_PLAN.md).

$fn = 64;

// ---------------------------------------------------------------- rods
rod_af      = 6.0;   // rod is an octagon: across-flats size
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
fit        = 0.12;   // TUNE clearance per side, rod in socket
neck_fit   = 0.15;   // TUNE clearance per side at the locking ridge
snap       = 0.30;   // TUNE interference per side at the snap lips
finger_t   = 1.5;    // socket finger thickness
finger_tip = 21.5;   // hub centre -> finger tip
ridge_len  = 2.0;
hub_r      = 12.0;
hole_d     = 6.8;    // centre hole: a rod passes through and can spin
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
standoff  = 9.2;     // rod centre -> underside of track (riser = 0)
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
// take a 2D shape drawn as (y, z) and extrude it along +X
module extrude_x(len) { rotate([90, 0, 90]) linear_extrude(len) children(); }
