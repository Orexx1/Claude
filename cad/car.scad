// car.scad -- coaster car. Heights are measured from the top of the rails.
//   chassis : print upright (floor on the bed), no supports
//   wheel   : print flange down, 4 per car
//   cap     : print flat, 4 per car, press onto the axle ends
//   keeper  : print on its side; snaps over the car once it is on the track
//             and hooks under both rails so the car cannot jump off
// Hardware: 2 axles, 2 mm steel or brass rod, 41 mm long.
include <params.scad>

axle_z   = wheel_tread_d/2;
rail_out = track_w/2;
y_flange = rail_out + flange_play;            // inner face of the wheel flange
y_cap    = y_flange + wheel_flange_w + 0.2;   // cap starts here
axle_len = 2*(y_cap + 2.5);

module body_plan_2d() {
    polygon([[-car_len/2, -body_hw], [wheelbase/2 + 2.5, -body_hw], [car_len/2, -body_hw + 4],
             [car_len/2, body_hw - 4], [wheelbase/2 + 2.5, body_hw], [-car_len/2, body_hw]]);
}

module chassis() {
    h = body_top - floor_z0;
    difference() {
        linear_extrude(h) offset(r = 1) offset(delta = -1) body_plan_2d();
        translate([0, 0, floor_z1 - floor_z0]) linear_extrude(h)
            offset(r = 0.6) offset(delta = -wall_t - 0.6) body_plan_2d();
        for (sx = [-1, 1]) translate([sx*wheelbase/2, 0, axle_z - floor_z0])
            rotate([90, 0, 0]) cylinder(d = axle_hole, h = 4*body_hw, center = true, $fn = 32);
        // notch for the keeper bar
        translate([-keeper_w/2 - 0.2, -2*body_hw, 11.4 - floor_z0]) cube([keeper_w + 0.4, 4*body_hw, h]);
    }
    // seat back
    translate([-car_len/2 + 9, -body_hw + 0.5, floor_z1 - floor_z0 - 0.01])
        cube([wall_t, 2*body_hw - 1, body_top - floor_z1 - 1.5]);
}

module wheel() {
    w = wheel_flange_w + wheel_tread_w;
    difference() {
        union() {
            cylinder(d = wheel_flange_d, h = wheel_flange_w);
            translate([0, 0, wheel_flange_w]) cylinder(d1 = wheel_tread_d + 1.4, d2 = wheel_tread_d, h = 0.7);
            cylinder(d = wheel_tread_d, h = w);
            cylinder(d = 5, h = w + wheel_boss);
        }
        translate([0, 0, -1]) cylinder(d = wheel_bore, h = w + 3, $fn = 32);
    }
}

module cap() {
    difference() {
        cylinder(d = 5.5, h = 3.2);
        translate([0, 0, 0.7]) cylinder(d = cap_bore, h = 3, $fn = 24);
    }
}

// profile across the track (drawn as y, z), extruded keeper_w along the track
module keeper_2d() {
    yi = rail_out + 1.4;                 // inner face of the side arms
    zt = -track_t - 1.1;                 // top of the hooks, below the track
    zh = zt - 1.4;
    for (m = [0, 1]) mirror([m, 0]) {
        translate([yi, zh]) square([keeper_t, 13 - zh]);
        polygon([[yi + 0.01, zt], [rail_out - keeper_grab, zt], [rail_out - keeper_grab, zt - 0.5],
                 [yi - 0.6, zh], [yi + 0.01, zh]]);
        translate([body_hw - wall_t - 1.5, 9]) square([1.3, 2.5]);   // locating prong
    }
    translate([-yi - keeper_t, 11.4]) square([2*(yi + keeper_t), 1.6]);
}
module keeper() { linear_extrude(keeper_w) keeper_2d(); }

part = "chassis";   // chassis | wheel | cap | keeper
if (part == "chassis") chassis();
else if (part == "wheel") wheel();
else if (part == "cap") cap();
else keeper();
