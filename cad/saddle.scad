// saddle.scad -- clips a track tie to a cross rod. Print on its side (the
// profile below lies on the bed), no supports, so every snap arm is strong.
//
//   slotted saddle : rod sits in a slot, so the track can slide +/- slot_play
//                    along its length. Use these almost everywhere.
//   fixed saddle   : play = 0. Use one or two per layout to anchor the track.
//   riser          : raises the track above the rod for fine height tuning.
//   bumper         : end stop that clips onto the last ties of the track.
//   collar         : small ring that stops a saddle walking along its rod.
include <params.scad>

slot_h = rod_cd + 0.3;                // rod can rotate inside
r_i = slot_h/2;
r_o = r_i + sad_wall;
arm_x = tie_w/2 + 0.1;                // inner face of the fork arms

// bore: inner radius; the collar passes a smaller one so it grips the rod
module rod_clip_2d(play, snap = sad_snap, bore = r_i) {
    open = rod_af/2 - snap;
    difference() {
        hull() for (sx = [-1, 1]) translate([sx*play, 0]) circle(r = r_o);
        hull() for (sx = [-1, 1]) translate([sx*play, 0]) circle(r = bore);
        polygon([[-open, 0], [open, 0], [open, -r_o + 0.7], [open + 0.9, -r_o - 0.01],
                 [-open - 0.9, -r_o - 0.01], [-open, -r_o + 0.7]]);
    }
}

// snap / bb / marks are only changed by the test pieces (marks = notches on
// the end of the clip so the variants can be told apart).
module saddle_2d(riser = 0, play = slot_play, snap = sad_snap, bb = barb, marks = 0) {
    seat_z = standoff + riser;                 // underside of the tie
    root_z = seat_z - fork_free;               // where the arms start to flex
    zb     = seat_z + track_t + 0.15;          // underside of the barbs
    difference() {
        rod_clip_2d(play, snap);
        if (marks > 0) for (k = [1 : marks]) translate([-play, 0])
            rotate(180 + (k - (marks + 1)/2)*28) translate([r_o, 0]) circle(r = 0.55, $fn = 16);
    }
    translate([-(arm_x + arm_t), r_i + 0.3]) square([2*(arm_x + arm_t), root_z - r_i - 0.3]);
    translate([-post_w/2, r_i + 0.3]) square([post_w, seat_z - r_i - 0.3]);
    for (m = [0, 1]) mirror([m, 0]) {
        translate([arm_x, root_z - 0.01]) square([arm_t, zb + 0.9 - root_z + 0.01]);
        polygon([[arm_x + 0.01, zb], [arm_x - bb, zb], [arm_x + 0.01, zb + 0.9]]);
    }
}

// End stop. Drawn with the track underside at height 0 and the gripped tie at
// x = 0. The post comes up through the tie window on the -x side, so the car
// must arrive from -x. Pads under the two neighbouring ties take the knock.
module bumper_2d() {
    zb   = track_t + 0.15;
    base = -fork_free;
    translate([-tie_pitch - 1.5, base - 2.5]) square([2*tie_pitch + 3, 2.5]);
    for (sx = [-1, 1]) translate([sx*tie_pitch - 1.5, base - 0.01]) square([3, fork_free - 0.1]);
    translate([-post_w/2, base - 0.01]) square([post_w, fork_free]);
    for (m = [0, 1]) mirror([m, 0]) {
        translate([arm_x, base - 0.01]) square([arm_t, zb + 0.9 - base]);
        polygon([[arm_x + 0.01, zb], [arm_x - barb, zb], [arm_x + 0.01, zb + 0.9]]);
    }
    translate([-arm_x - arm_t - 0.6 - 3.0, base - 0.01]) square([3.0, fork_free + track_t + 14]);
}

module saddle(riser = 0, play = slot_play, snap = sad_snap, bb = barb, marks = 0) {
    linear_extrude(sad_w) saddle_2d(riser, play, snap, bb, marks);
}
module bumper() { linear_extrude(sad_w) bumper_2d(); }
module collar() { linear_extrude(4) rod_clip_2d(0, 0.5, rod_cd/2 - 0.15); }

part   = "saddle";    // saddle | collar | bumper
riser  = 0;
play   = slot_play;   // 0 = fixed
if (part == "collar") collar();
else if (part == "bumper") bumper();
else saddle(riser, play);
