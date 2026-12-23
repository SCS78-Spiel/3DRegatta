# Exportiert das Blender-Modell ins kompakte Spielformat (Positionen, Normalen, UV, Index, Materialgruppen).
import bpy, bmesh, json, base64, math, sys
import numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index('--') + 1])
out_path = sys.argv[sys.argv.index('--') + 2]
L = 4.70
MATN = ["hull", "deck", "dark", "metal", "strap", "foil", "inner", "rub"]
RP = list(bpy.context.scene["RP"])
dg = bpy.context.evaluated_depsgraph_get()

def collect(objs, origin):
    tris = {k: [] for k in range(len(MATN))}
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        M = ob.matrix_world; N3 = M.to_3x3().inverted().transposed()
        cn = me.corner_normals
        for lt in me.loop_triangles:
            mname = me.materials[lt.material_index].name if me.materials else "hull"
            mi = MATN.index(mname.split('.')[0])
            tri = []
            for li in lt.loops:
                v = me.vertices[me.loops[li].vertex_index].co
                p = M @ v
                n = (N3 @ cn[li].vector).normalized()
                tri.append((p.x - origin[0], p.y - origin[1], p.z - origin[2], n.x, n.y, n.z))
            tris[mi].append(tri)
        ev.to_mesh_clear()
    return tris

def pack(tris):
    rows = []; groups = []
    for mi in range(len(MATN)):
        if not tris[mi]: continue
        start = len(rows)
        for t in tris[mi]: rows.extend(t)
        groups.append([start, len(rows) - start, mi])
    A = np.array(rows, dtype=np.float64)
    # Blender (X rechts, Y vorn, Z oben) -> Spiel (x rechts, y oben, z achtern)
    P = np.stack([A[:, 0], A[:, 2], -A[:, 1]], 1); Nn = np.stack([A[:, 3], A[:, 5], -A[:, 4]], 1)
    # Projektions-UV (Seitenansicht) für die Rumpflackierung: u = Länge, v = Höhe, Steuerbord oben
    UV = np.stack([(P[:, 2] + L / 2) / L, P[:, 1] * 0.5 + 0.2 + (P[:, 0] > 0) * 0.5], 1)
    # Indizes: identische Ecken zusammenfassen (je Gruppe getrennt)
    keyarr = np.concatenate([np.round(P, 4), np.round(Nn, 2), np.repeat(np.arange(len(groups)), [g[1] for g in groups])[:, None]], 1)
    u, first, inv = np.unique(keyarr, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    pos = P[first].astype(np.float32); nrm = (np.clip(Nn[first], -1, 1) * 127).round().astype(np.int8); uv = UV[first].astype(np.float32)
    idx = inv.astype(np.uint32 if len(u) > 65535 else np.uint16)
    b64 = lambda a: base64.b64encode(a.tobytes()).decode()
    return {'pos': b64(pos), 'nrm': b64(nrm), 'uv': b64(uv), 'idx': b64(idx), 'i32': idx.dtype == np.uint32, 'n': int(len(u)), 'groups': groups}, P

stat = [o for o in bpy.data.objects if o.type == 'MESH' and not o.get('rudder')]
rud = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('rudder')]
S, Ps = pack(collect(stat, (0, 0, 0)))
R, _ = pack(collect(rud, RP))
# halbe Breite an der Wasserlinie (Rumpf) für das Ausblenden des Wassers im Boot
hull = bpy.data.objects['Rumpf'].evaluated_get(dg).to_mesh()
wl = 0
for e in hull.edges:
    a = hull.vertices[e.vertices[0]].co; b = hull.vertices[e.vertices[1]].co
    if (a.z > 0) != (b.z > 0):
        f = a.z / (a.z - b.z); wl = max(wl, abs(a.x + (b.x - a.x) * f))
data = {'static': S, 'rudder': R, 'mats': MATN, 'rig': {'rudPivot': [RP[0], RP[2], -RP[1]], 'wlHalf': wl}}
open(out_path, 'w').write(json.dumps(data))
print('static verts', S['n'], 'tris', sum(g[1] for g in S['groups']) // 3, 'rudder verts', R['n'], 'wl', round(wl, 3), 'KB', len(json.dumps(data)) // 1024)
