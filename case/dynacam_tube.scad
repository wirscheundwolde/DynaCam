// DynaCam v0.3 tube enclosure + fork/rack mounts.
// Shape follows a bike headlight: a rounded tube, lens in the front cap, everything you touch in the rear cap
// (integral rear wall: USB-C + microSD under one TPU plug, 4-pin dynamo/light panel connector) and two side buttons + status LED on
// the right-hand side. A GoPro-style 2-prong on top bolts into a 3-prong bracket that sits on the existing
// front-light / fender tab (sandwiched under the light on the same bolt), on the fork-crown M6 hole, on a low-rider
// M5 eyelet, or on a fork blade with two hose clamps.
//
// X = length (0 = front face), Y = width (0 = left side), Z = height (0 = bottom). Board top side faces up.
// Parts: openscad -D 'part="body"' -o body.stl dynacam_tube.scad   (body front_cap gasket port_plug button
//        damper tab_bracket blade_clamp assembly cell board_ghost)
// Print body/cap/brackets in PETG or ASA; port_plug, button, damper and gasket in TPU 95A.

part = "assembly";
$fn = 64;

// ---------------------------------------------------------------- board + cell (from design.py tube variant)
BW = 88; BD = 28; BT = 1.6;          // board length (X), width (Y), thickness
comp_h = 3.6;                         // tallest top-side part (TS24CA switch / USB-C)
cell_d = 19.0; cell_l = 70;           // protected 18650 incl. sleeve tolerance
// ---------------------------------------------------------------- shell
// One-piece tube with an integral rear wall (USB-C, microSD, panel connector); the board slides in from the front
// until the USB-C shell touches the rear wall, then the front cap (4 x M2.5, TPU gasket) closes it.
t = 2.2;                              // wall
rw = 2.4;                             // rear wall
clr = 0.3;                            // board side clearance
front_zone = 12;                      // camera + antenna ahead of the board
gasket = 1.0;                         // TPU gasket between front cap and tube
IW = BD + 2 * clr;                    // inner width 28.6
OW = IW + 2 * t;
z_cell = t + 0.4 + cell_d / 2;        // cell axis
z_board = t + 0.4 + cell_d + 1.0;     // board bottom (1 mm over the cell; insulate the wire-pad solder joints)
IH = z_board + BT + comp_h + 0.8 - t; // inner height
OH = IH + 2 * t;
cap_t = 3.0;                          // front cap plate
x_body = cap_t + gasket;              // tube front face
bx0 = x_body + front_zone;            // board front edge X
OL = bx0 + BW + 0.5 + rw;             // overall length
R = 6;                                // corner radius (outside)
boss_off = 4.4; boss_d = 6.0; boss_len = front_zone - 1.5;   // front corner bosses, M2.5 x 8 self-tapping
by0 = t + clr;                        // board Y origin
lens_z = z_board - 2.5;               // lens axis: camera stands in front of the board edge
lens_y = OW / 2;
function bxp(x) = bx0 + x;
function byp(y) = by0 + BD - y;      // KiCad y points down = towards -Y here
sw = [19, 30];                        // SW2 RST, SW3 SAVE (board x) on the board's y=28 edge = case -Y side
led = [74, 27.0];                     // D10
sd_y = 8.8; usb_y = 22.75;            // rear-edge connectors (board y)
prong_x = (x_body + OL) / 2 + 4;      // mount near the centre of mass (cell + board)

module rrect(w, h, r) { offset(r) offset(-r) square([w, h]); }
module section(inset = 0) { translate([inset, inset]) rrect(OW - 2 * inset, OH - 2 * inset, max(0.5, R - inset)); }
module yz(x0, len) { translate([x0, 0, 0]) rotate([90, 0, 90]) linear_extrude(len) children(); }  // YZ profile along X

boss_pts = [[boss_off, boss_off], [OW - boss_off, boss_off], [boss_off, OH - boss_off], [OW - boss_off, OH - boss_off]];
gx_d = 12.2; gx_z = z_cell; gx_y = OW / 2;                       // GX12 / SP13-size 4-pin panel socket
usb_c = [byp(usb_y), z_board + BT + 1.6]; usb_wh = [9.6, 3.8];
sd_c = [byp(sd_y), z_board + BT + 0.9]; sd_wh = [12.6, 2.2];
pocket_z = sd_c[1] - 3.4; pocket_h = 7.2;                          // flush recess for the TPU port plug

module body() {
  difference() {
    union() {
      yz(x_body, OL - x_body) difference() { section(); section(t); }
      yz(OL - rw, rw) section();                                                            // rear wall
      yz(x_body, boss_len) intersection() { section(); for (p = boss_pts) translate(p) circle(d = boss_d + 2.4); }
      for (s = [0, 1]) yz(bx0 - 0.5, BW + 0.5)                                              // ledges under board edges
        translate([s ? OW - t - 1.3 : t - 0.01, z_board - 2.4]) square([1.31, 2.4]);
      for (x = [bx0 + 8, bx0 + 62]) translate([x, 0, 0]) cradle();
      // hex nut trap for the panel socket nut (turn the socket from outside, nut cannot spin)
      translate([OL - rw - 2.4, gx_y, gx_z]) rotate([0, 90, 0]) cylinder(d = 19.5, h = 2.41, $fn = 6);
      mount_prong2();
    }
    for (p = boss_pts) yz(x_body - 0.1, boss_len + 0.1) translate(p) circle(d = 2.2);
    // rear wall openings
    yz(OL - rw - 2.5, rw + 2.6) {
      translate(usb_c - usb_wh / 2) rrect(usb_wh[0], usb_wh[1], 1.2);
      translate(sd_c - sd_wh / 2) rrect(sd_wh[0], sd_wh[1], 0.6);
    }
    translate([OL - rw - 2.5, gx_y, gx_z]) rotate([0, 90, 0]) difference() {                // keyed panel hole
      cylinder(d = gx_d, h = rw + 2.6); translate([-gx_d / 2 - 1, -8, -1]) cube([1.8, 16, 10]); }
    translate([OL - rw - 2.5, gx_y, gx_z]) rotate([0, 90, 0]) cylinder(d = 16.2, h = 2.5, $fn = 6); // nut pocket
    yz(OL - 1.2, 1.3) translate([t + 1.0, pocket_z]) rrect(IW - 2.0, pocket_h, 2);         // plug recess
    translate([OL - 0.5, OW / 2, gx_z - 10.4]) rotate([90, 0, 90]) linear_extrude(1) text("DYN | LIGHT", 2.4, halign = "center");
    // buttons: TPU plungers through the right wall; status LED window (clear epoxy or 2 mm light pipe)
    for (x = sw) translate([bxp(x), -0.1, z_board + BT + 1.0]) rotate([-90, 0, 0]) cylinder(d = 3.6, h = t + 0.3);
    translate([bxp(led[0]), -0.1, z_board + BT + 0.6]) rotate([-90, 0, 0]) cylinder(d = 2.2, h = t + 0.3);
    for (l = [[sw[0], "RST"], [sw[1], "SAVE"], [led[0], "REC"]])
      translate([bxp(l[0]), 0.4, z_board - 4.5]) rotate([90, 0, 0]) linear_extrude(1) text(l[1], 2.4, halign = "center");
  }
}
module cradle() {   // saddle rib holding the cell centred under the board
  yz(0, 2.4) difference() {
    translate([t - 0.01, t - 0.01]) square([IW + 0.02, z_cell - t]);
    translate([OW / 2, z_cell]) circle(d = cell_d);
  }
}
// GoPro-style 2-prong: plates 3.0 thick, 3.2 gap, M5 bolt, axis 12 mm above the shell
prong_t = 3.0; prong_gap = 3.2; prong_h = 12; prong_r = 7.5;
module mount_prong2() {
  for (s = [-1, 1]) translate([prong_x, OW / 2 + s * (prong_gap + prong_t) / 2, OH - 1])
    rotate([90, 0, 0]) translate([0, 0, -prong_t / 2]) difference() {
      linear_extrude(prong_t) hull() { translate([-11, 0]) square([22, 1]); translate([0, prong_h]) circle(r = prong_r); }
      translate([0, prong_h, -1]) cylinder(d = 5.3, h = prong_t + 2);
    }
}
module front_cap() {   // lens window + camera holder + board hold-down; the FPC antenna sticks to the lower inner face
  difference() {
    union() {
      yz(0, cap_t) section();
      translate([cap_t - 0.01, lens_y - 6.5, lens_z - 6.5]) difference() {                 // OV2640 8.5 mm holder
        cube([6, 13, 13]);
        translate([2.0, 2.0, 2.0]) cube([4.1, 9, 9]);
      }
      // hold-down fingers on the board's front corners (beside the camera FPC connector)
      for (y = [by0 + 0.3, by0 + BD - 5.3]) translate([cap_t - 0.01, y, z_board + BT + 0.05]) cube([front_zone + gasket + 3, 5, 1.6]);
    }
    translate([-0.1, lens_y, lens_z]) rotate([0, 90, 0]) cylinder(d = 9.0, h = 20);          // lens bore
    translate([-0.1, lens_y, lens_z]) rotate([0, 90, 0]) cylinder(d = 14.2, h = 1.1);        // 14 x 1 mm window
    for (p = boss_pts) yz(-0.1, cap_t + 0.2) translate(p) circle(d = 2.8);
    for (p = boss_pts) yz(-0.1, 1.4) translate(p) circle(d = 5.0);
    translate([0.5, lens_y, 2.8]) rotate([90, 0, -90]) linear_extrude(1) text("DynaCam", 3.0, halign = "center", font = "Liberation Sans:style=Bold");
  }
  // antenna land: 26 x 6 mm FPC antenna between two ribs on the lower inner face
  for (z = [6.6, 13.4]) translate([cap_t, t + 2, z]) cube([1.5, IW - 4, 0.8]);
}
module gasket_ring() { yz(0, gasket) difference() { section(0.3); section(t - 0.2); } }   // TPU, 1 mm
module port_plug() {   // TPU: plate in the rear recess + two stoppers (USB-C, microSD) + pull tab
  linear_extrude(1.1) rrect(IW - 2.3, pocket_h - 0.3, 1.8);
  for (c = [[usb_c, usb_wh, 3.0], [sd_c, sd_wh, 2.4]]) {
    o = c[0] - [t + 1.15, pocket_z + 0.15];
    translate([o[0] - (c[1][0] - 0.25) / 2, o[1] - (c[1][1] - 0.25) / 2, 1.09]) linear_extrude(c[2]) rrect(c[1][0] - 0.25, c[1][1] - 0.25, min(1, c[1][1] / 2 - 0.2));
  }
  translate([(IW - 2.3) / 2 - 4, -6, 0]) cube([8, 6.5, 1.1]);
}
module button() {   // TPU plunger: stem through the wall, flange inside seals against the wall
  cylinder(d = 3.3, h = t + 0.6);
  translate([0, 0, t]) cylinder(d = 6.0, h = 0.8);
  translate([0, 0, t + 0.8]) cylinder(d = 2.0, h = 0.5);
}
module damper() { difference() { cylinder(d = 16, h = 1.5); translate([0, 0, -1]) cylinder(d = 5.4, h = 4); } }

// ---------------------------------------------------------------- brackets (3-prong female side)
module prong3(len = 14) {   // three plates on the -Z side of the bracket, axis at depth len
  for (i = [-1, 0, 1]) translate([0, i * (prong_t + prong_gap), 0]) rotate([90, 0, 0]) translate([0, 0, -(prong_t - 0.2) / 2])
    difference() {
      linear_extrude(prong_t - 0.2) hull() { translate([-9, -1]) square([18, 1]); translate([0, -len]) circle(r = prong_r); }
      translate([0, -len, -1]) cylinder(d = 5.3, h = prong_t + 2);
      if (i == 1) translate([0, -len, prong_t - 2.8]) cylinder(d = 9.4, h = 3, $fn = 6);  // M5 nut trap
    }
}
// Sandwich plate for a front-light / fender tab or the fork-crown hole: goes on the existing bolt between tab and
// light (or under the crown nut). Slot fits M5 and M6; the side lip keys against the tab edge so it can't turn.
module tab_bracket() {
  difference() {
    union() {
      translate([-10, -11, 0]) cube([20, 34, 4]);
      translate([-10, -11, 0]) cube([2.5, 34, 7]);                     // anti-rotation lip on the tab edge
    }
    hull() for (y = [8, 14]) translate([0, y, -1]) cylinder(d = 6.4, h = 10);   // M5/M6 slot, adjustable reach
  }
  prong3();                                                          // hangs below the tab
}
// Fork-blade cradle: V-saddle for 22-36 mm blades, two 9 mm hose clamps (or zip ties), 3-prong facing forward.
module blade_clamp() {
  difference() {
    translate([-14, -12, 0]) cube([28, 24, 12]);
    translate([0, 0, 12 + 11]) rotate([0, 90, 0]) cylinder(d = 32, h = 40, center = true);   // saddle
    for (x = [-8, 8]) translate([x - 4.75, -13, 4]) cube([9.5, 26, 1.6]);                      // hose-clamp slots
  }
  prong3();
}

// ---------------------------------------------------------------- ghosts for renders / fit checks
module cell() { translate([bx0 + 2, OW / 2, z_cell]) rotate([0, 90, 0]) cylinder(d = 18.6, h = 69); }
module board_ghost() { translate([bx0, by0, z_board]) cube([BW, BD, BT]); }

module assembly() {
  body();
  front_cap();
  %cell(); %board_ghost();
}

if (part == "body") body();
else if (part == "front_cap") rotate([0, -90, 0]) front_cap();
else if (part == "front_cap_inplace") front_cap();
else if (part == "gasket") gasket_ring();
else if (part == "port_plug") port_plug();
else if (part == "button") button();
else if (part == "damper") damper();
else if (part == "tab_bracket") tab_bracket();
else if (part == "blade_clamp") blade_clamp();
else if (part == "cell") cell();
else if (part == "board_ghost") board_ghost();
else assembly();

echo(str("RENDER bx0=", bx0, " by0=", by0, " z_board=", z_board, " lens_x=0 lens_y=", lens_y, " lens_z=", lens_z,
         " OL=", OL, " OW=", OW, " OH=", OH, " t=", t, " cap_t=", cap_t, " prong_x=", prong_x));
echo(str("Outer size: ", OL, " x ", OW, " x ", OH, " mm (+", prong_h + prong_r - 1, " mm prong)"));
