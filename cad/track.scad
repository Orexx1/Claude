// track.scad -- flat, flexible ladder track. Print flat, no supports.
// Straights bend into hills and valleys by hand (see min radius in the print
// plan). Curves are printed pre-curved because a ladder does not bend sideways.
// Every end has the same puzzle-knob pattern, so any end joins any end.
include <params.scad>

rail_c = (track_w - rail_w)/2;       // rail centre offset
gap_hw = track_w/2 - rail_w;         // half the clear gap between rails

module knob_2d(grow = 0) {       // puzzle knob pointing +x from x = 0
    offset(delta = grow) {
        translate([-0.01 - grow, -dt_neck/2]) square([dt_len - dt_head/2 + 0.01 + grow, dt_neck]);
        translate([dt_len - dt_head/2, 0]) circle(d = dt_head, $fn = 40);
    }
}
// End frame: origin on the track centreline at the end, +x pointing out of
// the piece. Tab on the -y rail, matching notch in the +y rail.
module end_add() { translate([0, -rail_c]) knob_2d(); }
module end_cut(f = dt_fit) { translate([0,  rail_c]) mirror([1, 0]) knob_2d(f); }

// fit0 / fit1: joint clearance at the start / end; dots0 / dots1: marking holes
// on the tie next to each end (both only used by the test pieces).
module track_straight_2d(n, fit0 = dt_fit, fit1 = dt_fit, dots0 = 0, dots1 = 0) {
    L = n*tie_pitch;
    difference() {
        union() {
            for (s = [-1, 1]) translate([0, s*rail_c - rail_w/2]) square([L, rail_w]);
            for (k = [1 : n - 1])
                translate([k*tie_pitch - tie_w/2, -gap_hw - 0.01]) square([tie_w, 2*gap_hw + 0.02]);
            translate([0, -gap_hw - 0.01]) square([tie_w/2, 2*gap_hw + 0.02]);
            translate([L - tie_w/2, -gap_hw - 0.01]) square([tie_w/2, 2*gap_hw + 0.02]);
            translate([L, 0]) end_add();
            rotate(180) end_add();
        }
        translate([L, 0]) end_cut(fit1);
        rotate(180) end_cut(fit0);
        if (dots0 > 0) for (k = [1 : dots0]) translate([tie_pitch, (k - (dots0 + 1)/2)*3.2]) circle(d = 1.5, $fn = 16);
        if (dots1 > 0) for (k = [1 : dots1]) translate([L - tie_pitch, (k - (dots1 + 1)/2)*3.2]) circle(d = 1.5, $fn = 16);
    }
}

module sector_2d(r, a) {             // wedge from 0 to a degrees (a may be < 0)
    steps = 24;
    polygon(concat([[0, 0]], [for (i = [0 : steps]) r*[cos(a*i/steps), sin(a*i/steps)]]));
}

// radius = centreline radius, angle in degrees, left = turns left (CCW)
module track_curve_2d(radius, angle, left = true) {
    s = left ? 1 : -1;
    n = max(2, round(radius*angle*PI/180/tie_pitch));
    da = angle/n;
    difference() {
        union() {
            intersection() {
                union() for (rr = [radius - rail_c, radius + rail_c]) difference() {
                    circle(r = rr + rail_w/2, $fn = 360);
                    circle(r = rr - rail_w/2, $fn = 360);
                }
                sector_2d(radius + track_w, s*angle);
            }
            for (k = [1 : n - 1]) rotate(s*k*da)
                translate([radius - gap_hw - 0.3, -tie_w/2]) square([2*gap_hw + 0.6, tie_w]);
            translate([radius - gap_hw - 0.3, s > 0 ? 0 : -tie_w/2]) square([2*gap_hw + 0.6, tie_w/2]);
            rotate(s*angle) translate([radius - gap_hw - 0.3, s > 0 ? -tie_w/2 : 0]) square([2*gap_hw + 0.6, tie_w/2]);
            translate([radius, 0]) rotate(-90*s) end_add();
            rotate(s*angle) translate([radius, 0]) rotate(90*s) end_add();
        }
        translate([radius, 0]) rotate(-90*s) end_cut();
        rotate(s*angle) translate([radius, 0]) rotate(90*s) end_cut();
    }
}

module track_straight(n, fit0 = dt_fit, fit1 = dt_fit, dots0 = 0, dots1 = 0) {
    linear_extrude(track_t) track_straight_2d(n, fit0, fit1, dots0, dots1);
}
module track_curve(radius = 160, angle = 45, left = true) {
    linear_extrude(track_t) track_curve_2d(radius, angle, left);
}

part  = "straight";   // straight | curve
ties  = 16;           // straight: length = ties * tie_pitch
curve_r = 160;
curve_a = 45;
curve_left = true;
if (part == "straight") track_straight(ties);
else track_curve(curve_r, curve_a, curve_left);
