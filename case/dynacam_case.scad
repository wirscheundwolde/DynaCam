// DynaCam enclosure for the v0.2 compact board (72 x 44 mm, 2-layer) + protected 18650 cell underneath.
// Coordinates: X = board x (KiCad), Y = 44 - board y  (front face = board edge with camera FPC + microSD at Y=0),
// Z up. Print base and lid in PETG/ASA, gasket + plunger in TPU 95A.
// part = "base" | "lid" | "plunger" | "sdplug" | "gasket" | "assembly"
part = "assembly";

$fn = 48;
// ---------------------------------------------------------------- parameters
BW = 72; BD = 44; BT = 1.6;       // board
clr = 0.4;                        // board-to-wall clearance
wall = 2.4; floor_t = 2.4; lid_t = 2.4;
r_out = 4;                        // outer corner radius
cell_d = 18.8; cell_l = 70;       // protected 18650 incl. button top
cell_gap = 1.0;                   // between cell and board underside
IW = max(BW + 2*clr, cell_l + 4); ID = BD + 2*clr; // inner footprint (cell is longer than the board)
offs = IW - BW - clr;              // board sits against the RIGHT wall (USB-C), gap on the left for dynamo + cell leads
z_board = floor_t + cell_d + cell_gap;    // board underside
z_top   = z_board + BT;                    // board top surface
split   = z_top + 4.2;            // base/lid split (above USB-C, SD, FPC)
comp_h  = 10.6;                   // tallest part: KF301 dynamo terminal (J1)
cam_h = 10.4;                     // camera module lens-holder square + margin
z_inner_top = max(z_top + comp_h + 1.0, split + cam_h + 0.6);
H = z_inner_top + lid_t;          // overall height
OW = IW + 2*wall; OD = ID + 2*wall;
boss = 10;                         // corner screw columns (outside the board)
OWb = OW + 2*boss - 2*wall; ODb = OD;   // screws sit in side "ears"
screw_d = 3.4; insert_d = 4.0; insert_h = 5.7;   // M3 heat-set insert
gasket_w = 1.6; gasket_d = 1.2;

// board-relative feature positions (from compact/dynacam.kicad_pcb)
function bx(x) = wall + offs + x;         // board x -> case X
function by(y) = wall + clr + (BD - y);   // board y -> case Y
cam_x   = 45.0;  // J3 camera FPC centre
sd_x    = 23.0;  // J4 microSD centre
usb_y   = 32.5;  // J2 USB-C centre (board y)
dyn_y   = 6.8;   // J1 dynamo terminal (board y)
light_y = 17.8;  // J5 series-light terminal (board y)
save_xy = [45.0, 4.0];    // SW3 BOOT / SAVE CLIP
rst_xy  = [45.0, 10.6];  // SW2 RESET
led_xy  = [45.0, 15.0];  // D10
cell_wire_y = 25.0;      // BT1 solder pads (board y); leads drop down in the left gap

// ---------------------------------------------------------------- helpers
module rbox(w, d, h, r) { hull() for (x=[r, w-r], y=[r, d-r]) translate([x, y, 0]) cylinder(r=r, h=h); }
module ears_outline(h) {   // body + screw ears on left/right
  hull() { rbox(OW, OD, h, r_out); translate([-boss+wall, 0, 0]) rbox(OWb, ODb, h, r_out); }
}
sx = (boss - wall)/2;
// left screws sit between/below the two cable glands (case Y = by(dyn_y) ~ 40 and by(light_y) ~ 29)
screw_pos = [[-sx, 7], [-sx, 20], [OW + sx, 7], [OW + sx, OD-7]];

// ---------------------------------------------------------------- base
module base() {
  difference() {
    ears_outline(split);
    // inner cavity
    translate([wall, wall, floor_t]) cube([IW, ID, split]);
    // screw inserts
    for (p = screw_pos) translate([p[0], p[1], split - insert_h]) cylinder(d=insert_d, h=insert_h + 1);
    // gasket groove around cavity on the split face
    translate([0, 0, split - gasket_d]) difference() {
      translate([wall/2 - gasket_w/2 + 0.6, wall/2 - gasket_w/2 + 0.6, 0]) rbox(OW - wall + gasket_w - 1.2, OD - wall + gasket_w - 1.2, gasket_d + 1, 2.5);
      translate([wall/2 + gasket_w/2 + 0.6, wall/2 + gasket_w/2 + 0.6, -1]) rbox(OW - wall - gasket_w - 1.2, OD - wall - gasket_w - 1.2, gasket_d + 3, 2);
    }
    // FRONT (Y=0): microSD slot (card pushes in); no power switch in v0.2 (firmware deep sleep)
    translate([bx(sd_x) - 7, -1, z_top - 0.2]) cube([14, wall + 2, 3.2]);
    // RIGHT: USB-C
    translate([OW - wall - 1, by(usb_y) - 4.9, z_top + 0.0]) rotate([0, 90, 0]) translate([-1.65, 0, 0])
      hull() for (y=[1.65, 9.8-1.65]) translate([0, y, 0]) rotate([0, 0, 0]) cylinder(r=1.9, h=wall + 2 + boss);
    // LEFT: dynamo + light cable glands (M8 gland or 4 mm cable + grommet); leave the light one plugged if unused
    for (gy = [dyn_y, light_y]) translate([-boss, by(gy), z_top + 1.5]) rotate([0, 90, 0]) cylinder(d=8.2, h=boss + wall + 2);
  }
  // board ledge (1.4 mm) around the cavity, notched for battery leads at J5
  difference() {
    translate([wall, wall, floor_t]) cube([IW, ID, z_board - floor_t]);
    translate([wall + 1.4, wall + 1.4, floor_t - 1]) cube([IW - 2.8, ID - 2.8, z_board]);
    translate([bx(sd_x) - 9, wall - 1, z_board - 3]) cube([18, 4, 4]);                  // SD card body clearance
    translate([bx(3.2) - 3, by(dyn_y) - 5.5, z_board - 4]) cube([6, 11, 5]);            // J1 THT pins
  }
  // posts under the board's left corners (outside the cell's footprint)
  for (y = [wall, wall + ID - 5]) translate([bx(0) - 0.2, y, floor_t]) cube([3, 5, z_board - floor_t]);
  // battery cradle ribs
  for (x = [wall + IW/2 - cell_l/2 + 8, wall + IW/2, wall + IW/2 + cell_l/2 - 8])
    translate([x - 1, wall, floor_t]) difference() {
      cube([2, ID, cell_d * 0.45]);
      translate([-1, ID/2, cell_d/2 + 0.6]) rotate([0, 90, 0]) cylinder(d=cell_d + 0.8, h=4);
    }
  // battery end stops
  for (s = [-1, 1]) translate([wall + IW/2 + s*(cell_l/2 + 1.5) - 1, wall + ID/2 - 6, floor_t]) cube([2, 12, cell_d * 0.6]);
  // action-cam style 2-prong mount under the base (axis along X so the camera tilts up/down)
  for (s = [-1, 1]) translate([OW/2 + s*3.1 - 1.5, OD/2, 0]) mount_prong();
}
module mount_prong() {
  rotate([0, 0, 0]) difference() {
    hull() { translate([0, -9, -0.01]) cube([3.0, 18, 0.01]); translate([0, 0, -9.5]) rotate([0, 90, 0]) cylinder(r=7.5, h=3.0); }
    translate([-1, 0, -9.5]) rotate([0, 90, 0]) cylinder(d=5.3, h=5);
  }
}

// ---------------------------------------------------------------- lid (cap that also carries the camera lens pocket)
lens_z = (split + z_inner_top)/2;   // lens centred in the lid's inner height
module lid() {
  difference() {
    translate([0, 0, split]) ears_outline(H - split);
    translate([wall, wall, split - 1]) cube([IW, ID, z_inner_top - split + 1]);
    // screw holes + counterbores
    for (p = screw_pos) { translate([p[0], p[1], split - 1]) cylinder(d=screw_d, h=H); translate([p[0], p[1], H - 3]) cylinder(d=6.2, h=4); }
    // camera lens hole + window recess (glue in a 10 mm x 1.5 mm glass/acrylic disc) on the FRONT face
    translate([bx(cam_x), -1, lens_z]) rotate([-90, 0, 0]) cylinder(d=7.6, h=wall + 2);
    translate([bx(cam_x), -0.01, lens_z]) rotate([-90, 0, 0]) cylinder(d=10.4, h=1.6);
    // SAVE CLIP plunger hole, RESET pinhole, LED light pipe
    translate([bx(save_xy[0]), by(save_xy[1]), H - lid_t - 1]) cylinder(d=6.6, h=lid_t + 2);
    translate([bx(rst_xy[0]),  by(rst_xy[1]),  H - lid_t - 1]) cylinder(d=1.6, h=lid_t + 2);
    translate([bx(led_xy[0]),  by(led_xy[1]),  H - lid_t - 1]) cylinder(d=3.1, h=lid_t + 2);
  }
  // lens pocket: holds a 24-pin OV2640/OV5640 module (8.5 x 8.5 mm lens holder) against the front wall
  translate([bx(cam_x), wall, 0]) difference() {
    translate([-7, 0, split]) cube([14, 5, z_inner_top - split + 0.01]);          // stays inside the lid
    translate([-4.4, -1, lens_z - 4.4]) cube([8.8, 7, 8.8]);
    translate([-4.4, -1, split - 1]) cube([8.8, 7, lens_z - split + 1]);          // open below for the flex
  }
  // plunger guide tube + reset guide
  translate([bx(save_xy[0]), by(save_xy[1]), H - lid_t - 4]) difference() { cylinder(d=9, h=4); translate([0, 0, -1]) cylinder(d=6.6, h=6); }
  // hold-down ribs pressing the board edge onto the ledge (corners)
  for (x = [wall + 0.2, wall + IW - 2.2], y = [wall + 0.2, wall + ID - 2.2])
    translate([x, y, z_top + 0.2]) cube([2, 2, z_inner_top - z_top - 0.2 + 0.01]);
  // inner lip that keys into the gasket groove
  translate([0, 0, split - gasket_d + 0.3]) difference() {
    translate([wall/2 - gasket_w/2 + 0.9, wall/2 - gasket_w/2 + 0.9, 0]) rbox(OW - wall + gasket_w - 1.8, OD - wall + gasket_w - 1.8, gasket_d - 0.3, 2.5);
    translate([wall/2 + gasket_w/2 + 0.3, wall/2 + gasket_w/2 + 0.3, -1]) rbox(OW - wall - gasket_w - 0.6, OD - wall - gasket_w - 0.6, gasket_d + 3, 2);
  }
}

// ---------------------------------------------------------------- small TPU parts
module plunger() {   // SAVE CLIP: press-fit TPU, flange inside stops it falling out
  cylinder(d=6.2, h=lid_t + 4.2 + 1.2);
  cylinder(d=8.4, h=1.0);
  translate([0, 0, -(z_inner_top - 4 - (z_top + 1.5)) + 0.4]) cylinder(d=3.0, h=z_inner_top - 4 - (z_top + 1.5));
}
module sdplug() {    // push-in bung for the microSD slot
  cube([13.6, 3.2, 3.0]); translate([-1.5, -1.2, -0.6]) cube([16.6, 1.2, 4.2]);
}
module gasket() {    // print in TPU, or use 1.5 mm silicone cord
  difference() {
    translate([wall/2 - gasket_w/2 + 0.7, wall/2 - gasket_w/2 + 0.7, 0]) rbox(OW - wall + gasket_w - 1.4, OD - wall + gasket_w - 1.4, gasket_d + 0.4, 2.5);
    translate([wall/2 + gasket_w/2 + 0.5, wall/2 + gasket_w/2 + 0.5, -1]) rbox(OW - wall - gasket_w - 1.0, OD - wall - gasket_w - 1.0, gasket_d + 3, 2);
  }
}
module board_ghost() {
  color("green", 0.8) translate([bx(0), by(BD), z_board]) cube([BW, BD, BT]);
  color("silver", 0.8) translate([wall + IW/2 - cell_l/2, wall + ID/2, floor_t + cell_d/2 + 0.6]) rotate([0, 90, 0]) cylinder(d=cell_d, h=cell_l);
}

if (part == "base") base();
else if (part == "lid") translate([0, OD, H]) rotate([180, 0, 0]) lid();   // printed top-down
else if (part == "plunger") plunger();
else if (part == "sdplug") sdplug();
else if (part == "gasket") gasket();
else if (part == "closed") { color("#2b3440") base(); color("#3d4a5a") lid(); }
else if (part == "lid_inplace") lid();
else if (part == "cell") translate([wall + IW/2 - cell_l/2, wall + ID/2, floor_t + cell_d/2 + 0.6]) rotate([0, 90, 0]) cylinder(d=cell_d, h=cell_l);
else { color("#3a4a5a") base(); board_ghost(); color("#5a7a9a", 0.55) translate([0, 0, 8]) lid(); }
echo(str("RENDER z_board=", z_board, " bx0=", bx(0), " by_front=", by(BD), " lens_z=", lens_z, " lens_x=", bx(cam_x), " split=", split, " H=", H, " OW=", OW, " OD=", OD, " wall=", wall));
echo(str("Outer size: ", OWb, " x ", OD, " x ", H, " mm (+ ", 9.5 + 7.5, " mm mount)"));
