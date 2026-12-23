import bpy, sys
sys.path.insert(0, '/tmp/mdl2')
from lib import *
bpy.ops.wm.open_mainfile(filepath="/tmp/m470/470.blend")
bpy.data.objects['Rumpf']["hull"] = True
objs = [o for o in bpy.data.objects if o.type == 'MESH']
materials(objs)
RP = list(bpy.context.scene["RP"])
export("/tmp/mdl2/470.json", 4.70, RP)
