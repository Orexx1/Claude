// connector.scad -- flat snap connectors. Print flat, no supports.
//
// A socket holds a rod end three ways:
//   * the head sits in a pocket against the hub,
//   * a rigid ridge sits in the rod's groove (stops it pulling out),
//   * lips along both faces of each finger hook over the ledges on the rod's
//     corners. The ledges are nearly flat, so a sideways load on the rod
//     presses on the lips instead of wedging the fingers apart.
// Rods go in sideways (pressed into the face of the connector), not end-on.
include <params.scad>

x_pocket = seat - 0.1;
x_ridge  = seat + head_len + (neck_len - ridge_len)/2;
x_cradle = x_ridge + ridge_len;
x_lip    = seat + head_len + neck_len + lip_start;

// One socket's tunable numbers: [finger tip radius, side fit, lip reach, lip clearance]
function sock_default() = [finger_tip, fit, snap, lip_z];

module finger_blank_2d(s = sock_default()) {
    hw = rod_af/2 + head_fit + finger_t;
    offset(r = 0.8) offset(delta = -0.8)
        translate([0, -hw]) square([s[0], 2*hw]);
}

module socket_cut_2d(s = sock_default()) {
    hh = rod_af/2 + head_fit;
    hw = rod_af/2 + s[1];
    translate([x_pocket, -hh]) square([x_ridge - x_pocket, 2*hh]);
    translate([x_ridge - 0.01, -(neck_af/2 + neck_fit)])
        square([ridge_len + 0.02, neck_af + 2*neck_fit]);
    translate([x_cradle - 0.01, -hw]) square([x_lip - x_cradle + 0.02, 2*hw]);
    translate([x_lip - 0.01, -(hw - s[2])]) square([s[0] - x_lip + 2, 2*(hw - s[2])]);
}

// the lip zone: straight walls beside the rod, a sloped lip over each ledge,
// and a 45-degree lead-in on both faces so the rod can be pressed past
module lip_cut(s = sock_default()) {
    hw = rod_af/2 + s[1];
    e  = s[2];
    z0 = rod_shelf + s[3];                 // lip underside at the wall
    zu = z0 + e*tan(lip_angle);            // lip underside at its tip
    zc = conn_t/2 - e - 0.1;               // lead-in chamfer starts here
    zt = conn_t/2 + 0.2;
    translate([x_lip - 0.01, 0, 0]) extrude_x(s[0] - x_lip + 2)
        for (my = [0, 1], mz = [0, 1]) mirror([my, 0]) mirror([0, mz])
            polygon([[-0.01, -0.01], [hw, -0.01], [hw, z0], [hw - e, zu], [hw - e, zc],
                     [hw - e + (zt - zc), zt], [-0.01, zt]]);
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
// socks  : leave unset for the standard socket, or give one [tip, fit, snap,
//          lip_z] list per socket (used by the test coupon).
module connector(angles = [0, 45, 90, 135, 180, 225, 270, 315],
                 hole = true, slot = false, socks = undef) {
    function sk(i) = is_undef(socks) ? sock_default() : socks[i];
    n = len(angles);
    translate([0, 0, conn_t/2]) difference() {
        linear_extrude(conn_t, center = true) difference() {
            union() {
                circle(r = hub_r);
                for (i = [0 : n - 1]) rotate(angles[i]) finger_blank_2d(sk(i));
            }
            for (i = [0 : n - 1]) rotate(angles[i]) socket_cut_2d(sk(i));
            if (hole && !slot) circle(d = hole_d);
            if (slot) ilock_slot_2d();
        }
        for (i = [0 : n - 1]) rotate(angles[i]) lip_cut(sk(i));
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
