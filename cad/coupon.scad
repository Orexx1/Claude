// coupon.scad -- graded test pieces. Each carries dots (or notches): more dots
// = tighter. Print the two plates in plates.scad, find the grade that feels
// right, and copy its numbers into params.scad. Values per grade are below
// and in docs/PRINT_PLAN.md.
include <params.scad>
use <connector.scad>
use <track.scad>
use <saddle.scad>

// ---- rod sockets: 5 grades ------------------------------------------------
// [finger tip radius, side fit, lip reach, lip clearance]. Grades 1-2 have the
// short fingers, 3-5 the long ones; within each group more dots = tighter.
// Grade 4 is the default; grade 5 squeezes the rod from the sides and on top.
sock_grades = [[21.5,  0.06, 0.35,  0.06],
               [21.5,  0.02, 0.40,  0.02],
               [25.0,  0.06, 0.35,  0.06],
               [25.0,  0.02, 0.40,  0.02],
               [25.0, -0.04, 0.45, -0.02]];

module coupon_socket5() {
    difference() {
        connector([0, 72, 144, 216, 288], socks = sock_grades);
        for (i = [0 : 4]) rotate(i*72) for (k = [0 : i])
            translate([7.6, (k - i/2)*2.0, conn_t - 0.6]) cylinder(d = 1.3, h = 1, $fn = 16);
    }
}

// ---- interlock slot: 3 grades, print two of each ---------------------------
ilk_fit  = [0.15, 0.10, 0.05];                // grade 2 = the default
ilk_bump = [0.20, 0.25, 0.30];

module coupon_interlock(grade = 2) {
    difference() {
        linear_extrude(conn_t) difference() {
            circle(r = hub_r);
            ilock_slot_2d(ilk_fit[grade - 1], ilk_bump[grade - 1]);
        }
        for (k = [1 : grade]) rotate(180 + (k - (grade + 1)/2)*22)
            translate([9, 0, conn_t - 0.6]) cylinder(d = 1.6, h = 1, $fn = 16);
    }
}

// ---- track joint: 3 grades on three short pieces ---------------------------
// Each end has dots on its nearest tie. Join two ends with the same count.
joint_fit = [0.22, 0.15, 0.08];               // grade 2 = the default
module coupon_joint(which = "a") {
    g = which == "a" ? [1, 2] : which == "b" ? [1, 3] : [2, 3];
    track_straight(4, joint_fit[g[0] - 1], joint_fit[g[1] - 1], g[0], g[1]);
}

// ---- saddle: 3 grades (notches on the end of the clip) ---------------------
sad_snaps = [0.25, 0.35, 0.45];               // grade 2 = the default
sad_barbs = [0.25, 0.35, 0.45];
module coupon_saddle(grade = 2) {
    saddle(snap = sad_snaps[grade - 1], bb = sad_barbs[grade - 1], marks = grade);
}

// ---- hole gauge for the 2 mm axle ------------------------------------------
// Eight upright holes and eight sideways holes, 1.8 to 2.5 mm in 0.1 steps.
// The smallest holes are at the end with the cut-off corner.
bore_d = [1.8, 1.9, 2.0, 2.1, 2.2, 2.3, 2.4, 2.5];
module gauge_bore() {
    L = 8*6 + 4; W = 9; H = 8;
    difference() {
        linear_extrude(H) polygon([[2.5, 0], [L, 0], [L, W], [0, W], [0, 2.5]]);
        for (i = [0 : 7]) {
            translate([4 + i*6, W/2, -1]) cylinder(d = bore_d[i], h = H + 2, $fn = 32);
            translate([7 + i*6, -1, H/2]) rotate([-90, 0, 0]) cylinder(d = bore_d[i], h = W + 2, $fn = 32);
        }
    }
}

part  = "socket5";   // socket5 | interlock | joint | saddle | bore
grade = 2;
which = "a";
if (part == "socket5") coupon_socket5();
else if (part == "interlock") coupon_interlock(grade);
else if (part == "joint") coupon_joint(which);
else if (part == "saddle") coupon_saddle(grade);
else gauge_bore();
