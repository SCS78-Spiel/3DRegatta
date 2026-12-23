import bpy, math, sys
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/tmp/m470/470.blend")
sc = bpy.context.scene
# Wasserebene (halbtransparent dunkel) und Licht
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
w = bpy.context.active_object
wm = bpy.data.materials.new("water"); wm.use_nodes = True
b = wm.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.02, 0.12, 0.18, 1); b.inputs["Roughness"].default_value = 0.08
b.inputs["Alpha"].default_value = 0.75
w.data.materials.append(wm)
show_water = "--nowater" not in sys.argv
w.hide_render = not show_water
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (0.55, 0.7, 0.9, 1); bg.inputs["Strength"].default_value = 0.9
bpy.ops.object.light_add(type='SUN', location=(3, 4, 6)); sun = bpy.context.active_object; sun.data.energy = 3.5
sun.rotation_euler = (math.radians(40), math.radians(20), math.radians(130))
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x = 900; sc.render.resolution_y = 560
cam_data = bpy.data.cameras.new("cam"); cam_data.lens = 40
cam = bpy.data.objects.new("cam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
views = {
    'quarter': ((4.8, 3.6, 2.6), (0, 0, 0.2)),
    'top': ((2.2, -1.2, 5.6), (0, -0.2, 0.2)),
    'stern': ((2.0, -5.5, 1.6), (0, -1.5, 0.3)),
    'side': ((6.5, 0.0, 0.3), (0, 0, 0.1)),
}
for name in sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else views:
    if name.startswith('-'): continue
    pos, tgt = views[name]
    cam.location = pos
    d = Vector(tgt) - Vector(pos); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"/tmp/m470/r_{name}.png"
    bpy.ops.render.render(write_still=True)
print("done")
