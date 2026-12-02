// rod.scad -- octagonal snap rod. Prints lying flat on one face, no supports.
include <params.scad>

module rod_end() {            // tip at x = 0, pointing +x: head then groove
    hull() {
        oct_prism(rod_af - 2*tip_chamfer, 0.01);
        translate([tip_chamfer, 0, 0]) oct_prism(rod_af, head_len - tip_chamfer);
    }
    translate([head_len - 0.01, 0, 0]) oct_prism(neck_af, neck_len + 0.02);
}

// len = overall length. Use rod_len(cc[k]) for the standard sizes.
module rod(len) {
    translate([0, 0, rod_af/2]) {
        rod_end();
        translate([len, 0, 0]) mirror([1, 0, 0]) rod_end();
        translate([head_len + neck_len, 0, 0])
            oct_prism(rod_af, len - 2*(head_len + neck_len));
    }
}

size = 3;                     // 0..4 -> 56.57 / 80 / 113.14 / 160 / 226.27 grid
rod(rod_len(cc[size]));
