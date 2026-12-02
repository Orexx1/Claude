// plates.scad -- the two tolerance test plates, laid out ready to print.
// Each fits inside 170 x 115 mm. Slicers will treat a plate as one object
// made of separate pieces; that is intended.
//   A : frame fits  -- print in the plastic you will use for rods/connectors
//   B : track fits  -- print in PETG (or whatever the track will be)
include <params.scad>
use <rod.scad>
use <track.scad>
use <saddle.scad>
use <splice.scad>
use <coupon.scad>

module plate_A() {
    translate([22, 22]) coupon_socket5();
    for (g = [1 : 3], j = [0, 1]) translate([60 + (g - 1)*27, 13 + j*27]) rotate(90) coupon_interlock(g);
    for (i = [0 : 2]) translate([0, 52 + i*10, 0]) rod(rod_len(cc[0]));
    translate([42, 60]) gauge_bore();
    translate([0, 84, 0]) rod(rod_len(cc[3]));
}

module plate_B() {
    translate([4, 16]) track_straight(16);
    translate([4, 52]) coupon_joint("a");
    translate([60, 52]) coupon_joint("b");
    translate([116, 52]) coupon_joint("c");
    translate([26, 80]) splice();
    for (g = [1 : 3]) translate([38 + g*27, 80]) coupon_saddle(g);
    translate([150, 82]) bumper();
    for (i = [0, 1]) translate([8 + i*14, 100]) collar();
}

plate = "A";
if (plate == "A") plate_A(); else plate_B();
