// splice.scad -- rigid splint that joins two track pieces between supports.
// Print on its side, no supports. Push the four hooks up through the tie
// windows from below, then slide the splice toward its long hook end until the
// latch clicks behind the joint. The puzzle joints carry the pull; the splice
// keeps the joint flat so the track bends smoothly across it.
include <params.scad>

base_top = -0.1;
base_th  = 3.6;
stem_w   = 2.0;
head_l   = 5.0;       // must be smaller than the tie window (tie_pitch - tie_w)
head_z   = track_t + 0.15;
head_th  = 1.2;

module hook_2d(tie_face) {           // tie_face = x of the tie edge the stem leans on
    xs = tie_face - 0.1 - stem_w;
    translate([xs, base_top - 0.01]) square([stem_w, head_z - base_top + 0.01]);
    translate([xs, head_z]) square([head_l, head_th]);
}

module splice_2d() {
    p = tie_pitch; h = tie_w/2;
    x0 = -2*p - h - 0.1 - stem_w;    // left end = outermost stem
    x1 = 2*p + h - 1;
    difference() {
        translate([x0, base_top - base_th]) square([x1 - x0, base_th]);
        // latch leaf: free end just right of the joint tie
        translate([-p + h + 0.5, base_top - 1.8]) square([p + 1.7, 0.8]);
        translate([h + 1.4, base_top - 1.8]) square([0.8, 1.9]);
    }
    polygon([[h + 0.15, base_top - 0.01], [h + 0.15, 0.45], [h + 0.9, 0.45], [h + 1.39, base_top - 0.01]]);
    for (f = [p - h, 2*p - h, -p - h, -2*p - h]) hook_2d(f);
}

module splice() { linear_extrude(sad_w) splice_2d(); }
splice();
