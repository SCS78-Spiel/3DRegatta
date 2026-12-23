import bpy, math
from mathutils import Vector, Matrix
bpy.ops.wm.open_mainfile(filepath="/tmp/crew/crew.blend")
sc = bpy.context.scene
off = {'pelvis': (0, 0, 0), 'harness': (0, 0, 0), 'spine': (0, 0, 0), 'head': (0, 0.66, 0), 'helmet': (0, 0.66, 0), 'cap': None,
       'uarm': (0.2, 0.5, 0), 'farm': (0.2, 0.22, 0), 'hand': (0.2, -0.05, 0), 'thigh': (0.095, -0.03, 0), 'shin': (0.095, -0.47, 0)}
for ob in list(bpy.data.objects):
    if ob.type != 'MESH': continue
    o = off.get(ob["seg"])
    if o is None: ob.hide_render = True; continue
    L0 = ob.location.copy(); ob.location = (L0.x + o[0], L0.y - o[2], L0.z + o[1] + 1.0)
    if ob["seg"] in ('uarm', 'farm', 'hand', 'thigh', 'shin'):
        d = ob.copy(); d.data = ob.data; sc.collection.objects.link(d)
        d.location = (-(L0.x + o[0]), L0.y - o[2], L0.z + o[1] + 1.0); d.scale = (-1, 1, 1)
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.7, 0.85, 1)
bpy.ops.object.light_add(type='SUN', location=(2, -3, 4)); s = bpy.context.active_object; s.data.energy = 3; s.rotation_euler = (math.radians(50), 0, math.radians(30))
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.resolution_x = 700; sc.render.resolution_y = 700
cd = bpy.data.cameras.new("c"); cd.lens = 50; cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
for name, pos in (('front', (1.3, -3.2, 1.5)), ('back', (-1.5, 3.0, 1.4)), ('face', (0.25, -0.9, 1.78))):
    cam.location = pos; d = Vector((0, 0, 1.7 if name == 'face' else 0.95)) - Vector(pos); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"/tmp/crew/c_{name}.png"; bpy.ops.render.render(write_still=True)
