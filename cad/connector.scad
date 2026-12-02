// connector.scad -- flat snap connectors. Print flat, no supports.
//
// A socket holds a rod end three ways:
//   * the head sits in a pocket against the hub,
//   * a rigid ridge sits in the rod's groove (stops it pulling out),
//   * the finger tips carry 45-degree lips that the rod snaps past sideways.
// Rods go in sideways (pressed into the face of the connector), not end-on.
include <params.scad>

x_pocket = seat - 0.1;
x_ridge  = seat + head_len + 0.2;
x_cradle = x_ridge + ridge_len;

module finger_blank_2d(fit = fit) {
    hw = rod_af/2 + fit + finger_t;
    offset(r = 0.8) offset(delta = -0.8)
        translate([0, -hw]) square([finger_tip, 2*hw]);
}

module socket_cut_2d(fit = fit, snap = snap) {
    hw = rod_af/2 + fit;
    translate([x_pocket, -hw]) square([x_ridge - x_pocket, 2*hw]);
    translate([x_ridge - 0.01, -(neck_af/2 + neck_fit)])
        square([ridge_len + 0.02, neck_af + 2*neck_fit]);
    translate([x_cradle, -(rod_af/2 - snap)])
        square([finger_tip - x_cradle + 2, 2*(rod_af/2 - snap)]);
}

// the snap cradle: octagonal seat plus 45-degree lead-ins on both faces
module cradle_cut(fit = fit, snap = snap) {
    hw = rod_af/2 + fit;          // seat half width
    hl = rod_af/2 - snap;         // lip half gap
    zc = conn_t/2 - (hw - hl);    // where the lead-in chamfer starts
    translate([x_cradle, 0, 0]) extrude_x(finger_tip - x_cradle + 2) {
        oct2d(2*hw);
        for (m = [0, 1]) mirror([0, m])
            polygon([[-hl, zc], [hl, zc],
                     [hl + (conn_t/2 + 0.2 - zc), conn_t/2 + 0.2],
                     [-hl - (conn_t/2 + 0.2 - zc), conn_t/2 + 0.2]]);
    }
}

module ilock_slot_2d(fit = ilock_fit, bump = ilock_bump) {
    hw = conn_t/2 + fit;
    difference() {
        translate([-0.1, -hw]) square([hub_r + 3, 2*hw]);
        for (s = [-1, 1]) translate([7, s*(hw + 0.5 - bump)]) circle(r = 0.5, $fn = 24);
    }
}

// angles : socket directions in degrees
// hole   : centre hole for a rod to pass through
// slot   : interlock slot along +X (two slotted connectors slide together at
//          90 degrees to make a 3D joint). A slotted connector has no hole.
// fit / snap may be single numbers or one value per socket (test coupon).
module connector(angles = [0, 45, 90, 135, 180, 225, 270, 315],
                 hole = true, slot = false, fit = fit, snap = snap) {
    function f(i) = is_list(fit) ? fit[i] : fit;
    function s(i) = is_list(snap) ? snap[i] : snap;
    n = len(angles);
    translate([0, 0, conn_t/2]) difference() {
        linear_extrude(conn_t, center = true) difference() {
            union() {
                circle(r = hub_r);
                for (i = [0 : n - 1]) rotate(angles[i]) finger_blank_2d(f(i));
            }
            for (i = [0 : n - 1]) rotate(angles[i]) socket_cut_2d(f(i), s(i));
            if (hole && !slot) circle(d = hole_d);
            if (slot) ilock_slot_2d();
        }
        for (i = [0 : n - 1]) rotate(angles[i]) cradle_cut(f(i), s(i));
    }
}

function preset_angles(t) =
    t == "c1"  ? [0] :
    t == "c2"  ? [0, 180] :
    t == "c2L" ? [0, 90] :
    t == "c3"  ? [0, 45, 90] :
    t == "c3T" ? [0, 90, 180] :
    t == "c4"  ? [0, 45, 90, 135] :
    t == "c5"  ? [0, 45, 90, 135, 180] :
    t == "c8"  ? [0, 45, 90, 135, 180, 225, 270, 315] :
    t == "i5"  ? [90, 135, 180, 225, 270] :
    t == "i7"  ? [45, 90, 135, 180, 225, 270, 315] : [];

module connector_preset(t) { connector(preset_angles(t), slot = (t == "i5" || t == "i7")); }

type = "c8";   // c1 c2 c2L c3 c3T c4 c5 c8 | interlock: i5 i7
connector_preset(type);
