// coupon.scad -- calibration prints. Print these first.
//   fit   : three sockets, loose / nominal / tight (1, 2, 3 dots)
//   ilock : two small interlock blanks to test the slot fit
include <params.scad>
use <connector.scad>

fits  = [0.18, 0.12, 0.08];
snaps = [0.22, 0.30, 0.38];

module fit_coupon() {
    difference() {
        connector([0, 120, 240], fit = fits, snap = snaps);
        for (i = [0 : 2]) rotate(i*120 + 180) for (k = [0 : i])
            translate([7, (k - i/2)*3.2, conn_t - 0.6]) cylinder(d = 1.8, h = 1, $fn = 16);
    }
}

part = "fit";    // fit | ilock
if (part == "fit") fit_coupon();
else connector([180], slot = true);
