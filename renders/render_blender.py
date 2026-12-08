"""Studio renders of the DynaCam board + case with Blender Cycles (headless).
blender -b -P render_blender.py -- <shot: board|closed|exploded> <out.png> [samples] [width]
Inputs (made by renders/render.sh): blend/board.obj (KiCad VRML -> OBJ), blend/{body,front_cap,cell,tab_bracket}.stl
(v0.3 tube case, case/dynacam_tube.scad)."""
import bpy, sys, math, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
shot, out = argv[0], argv[1]
samples = int(argv[2]) if len(argv) > 2 else 96
width = int(argv[3]) if len(argv) > 3 else 2000
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blend")
MM = 0.001
# case constants (from dynacam_tube.scad echo "RENDER ...")
BX0, BY0, Z_BOARD, LENS_Y, LENS_Z, OL, OW, OH, T, CAP_T, PRONG_X = 16.0, 2.5, 22.6, 16.5, 20.1, 106.9, 33.0, 30.8, 2.2, 3.0, 59.45
BW, BD = 88.0, 28.0

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, rgb, rough=0.45, metal=0.0, alpha=1.0, trans=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if trans:
        b.inputs["Transmission Weight"].default_value = trans; b.inputs["IOR"].default_value = 1.49
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    b.inputs["Alpha"].default_value = alpha
    return m


def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


PLASTIC = mat("case", srgb("#1e2125"), rough=0.55)
PLASTIC_LID = mat("lid", srgb("#24282d"), rough=0.5)
GLASS = mat("window", (0.9, 0.95, 1.0), rough=0.02, trans=1.0)
BLACK = mat("cam", srgb("#111214"), rough=0.35)
LENS = mat("lens", (0.02, 0.02, 0.03), rough=0.05, coat=1.0)
WRAP = mat("cellwrap", srgb("#1f6fb2"), rough=0.35, coat=0.6)
FLOOR = mat("floor", srgb("#e9ebee"), rough=0.9)


def place(obj, loc=(0, 0, 0), m=None):
    obj.scale = (MM, MM, MM)
    obj.location = Vector(loc) * MM
    if m:
        obj.data.materials.clear(); obj.data.materials.append(m)
    return obj


def stl(name, m, loc=(0, 0, 0)):
    bpy.ops.wm.stl_import(filepath=os.path.join(D, name + ".stl"))
    o = bpy.context.selected_objects[0]
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    return place(o, loc, m)


def board(loc):
    bpy.ops.wm.obj_import(filepath=os.path.join(D, "board.obj"), forward_axis="Y", up_axis="Z")
    objs = bpy.context.selected_objects
    for o in objs:
        place(o, loc)
        for s in o.material_slots:     # MTL -> nicer principled settings
            b = s.material.node_tree.nodes.get("Principled BSDF")
            if not b:
                continue
            r, g, bl, _ = b.inputs["Base Color"].default_value
            mx, mn = max(r, g, bl), min(r, g, bl)
            if mx > 0.5 and mx - mn < 0.12:          # silver / tin / white parts
                b.inputs["Metallic"].default_value = 0.6 if mx < 0.9 else 0.0
                b.inputs["Roughness"].default_value = 0.3
            elif r > 0.6 and g > 0.45 and bl < 0.3:   # gold pads (ENIG)
                b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.25
            elif b.inputs["Alpha"].default_value < 0.99:   # solder mask (exported semi-transparent)
                b.inputs["Base Color"].default_value = (*srgb("#121417"), 1)   # black mask
                b.inputs["Alpha"].default_value = 0.93
                b.inputs["Roughness"].default_value = 0.3; b.inputs["Coat Weight"].default_value = 0.6
            elif g > r and g > bl:                    # solder mask
                b.inputs["Roughness"].default_value = 0.35; b.inputs["Coat Weight"].default_value = 0.4
            else:
                b.inputs["Roughness"].default_value = 0.45
            b.inputs["Specular IOR Level"].default_value = 0.5
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
    return objs


def cyl(r, depth, loc, rot, m):
    bpy.ops.mesh.primitive_cylinder_add(radius=r * MM, depth=depth * MM, location=Vector(loc) * MM, rotation=rot,
                                        vertices=64)
    o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o


def box(size, loc, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=Vector(loc) * MM)
    o = bpy.context.object; o.scale = Vector(size) * MM; o.data.materials.append(m); return o


def camera_module(dx=0):
    # OV2640 module in the front-cap holder, lens looking forward (-X) through the window
    box((4.5, 8.5, 8.5), (CAP_T + 4.3 + dx, LENS_Y, LENS_Z), BLACK)
    cyl(3.4, 3.2, (CAP_T + 0.6 + dx, LENS_Y, LENS_Z), (0, math.radians(90), 0), BLACK)
    cyl(2.1, 0.4, (CAP_T - 1.1 + dx, LENS_Y, LENS_Z), (0, math.radians(90), 0), LENS)
    cyl(7.0, 1.0, (0.6 + dx, LENS_Y, LENS_Z), (0, math.radians(90), 0), GLASS)


def light(name, loc, target, size, power, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.size = size; l.energy = power; l.color = color
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(loc, target, lens=70):
    c = bpy.data.cameras.new("cam"); c.lens = lens
    c.dof.use_dof = True; c.dof.aperture_fstop = 22.0 if shot == "board" else 11.0
    o = bpy.data.objects.new("cam", c); sc.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    c.dof.focus_distance = d.length
    sc.camera = o


board_center = Vector((BX0 + BW / 2, BY0 + BD / 2, Z_BOARD + 0.8))
if shot == "board":
    board((0, 0, 0))
    floor_z = -3.5
    tgt = Vector((0, 0, 0)) * MM
    camera(Vector((-70, -105, 90)) * MM, tgt, lens=55)
    keyspot = Vector((-120, -60, 200)) * MM
else:
    out_x = 0 if shot == "closed" else -55       # exploded: board slid out of the front, cap further forward
    cap_x = 0 if shot == "closed" else -115
    stl("body", PLASTIC)
    stl("cell", WRAP)
    stl("tab_bracket", PLASTIC_LID, (PRONG_X, OW / 2, OH - 1 + 12 + 14))   # bracket bolted onto the prong
    board((board_center.x + out_x, board_center.y, board_center.z))
    stl("front_cap", PLASTIC_LID, (cap_x, 0, 0))
    camera_module(cap_x)
    cyl(6.0, 3.0, (OL + 1.5, OW / 2, T + 0.4 + 9.5), (0, math.radians(90), 0), mat("gx", (0.75, 0.75, 0.78), 0.25, 1.0))
    floor_z = -0.01
    center = Vector((OL / 2 + (cap_x / 3 if shot != "closed" else 0), OW / 2, OH / 2 + 4))
    if shot == "closed":
        camera(Vector((center.x - 190, center.y - 160, center.z + 95)) * MM, center * MM, lens=70)
    else:
        camera(Vector((center.x - 110, center.y - 230, center.z + 160)) * MM, center * MM, lens=58)
    tgt = center * MM
    keyspot = Vector((center.x - 200, center.y - 120, center.z + 260)) * MM

# floor + studio lighting
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, floor_z * MM))
bpy.context.object.data.materials.append(FLOOR)
kscale = 0.4 if shot == "board" else 1.0
light("key", keyspot, tgt, 0.35, 5 * kscale)
light("fill", Vector((tgt.x + 0.35, tgt.y - 0.25, tgt.z + 0.15)), tgt, 0.5, 1.5 * kscale, (0.92, 0.96, 1.0))
light("rim", Vector((tgt.x + 0.05, tgt.y + 0.45, tgt.z + 0.30)), tgt, 0.3, 4 * kscale, (1.0, 0.97, 0.92))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.82, 0.84, 0.87, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = samples
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x = width
sc.render.resolution_y = int(width * 2 / 3)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("wrote", out)
