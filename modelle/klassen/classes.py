# Bootsmodelle der übrigen Klassen. Maße passend zu den Spezifikationen im Spiel (game z = -Blender Y).
import bpy, math, sys
import numpy as np
sys.path.insert(0, '/tmp/mdl2')
from lib import *

def opti():
    L = 2.31
    H = Hull(L, [0, 0.08, 0.3, 0.55, 0.8, 1.0], [0.34, 0.41, 0.53, 0.565, 0.54, 0.48], [0.38, 0.35, 0.31, 0.30, 0.30, 0.31],
             [-0.05, 0.03, 0.12, 0.15, 0.14, 0.10], style="chine", chineH=0.32, flare=0.06, bowT=True)
    o = [H.build(NT=40, NQ=12)]
    # Innenschale (dünn, versetzt) + Boden – offenes Boot
    Hi = Hull(L - 0.03, H.TS, [v - 0.014 for v in H.HBt], [v - 0.005 for v in H.SHt], [min(v, 0.0) - 0.0 for v in H.KDt], style="chine", chineH=0.32, flare=0.06, bowT=True)
    inner = Hi.build("Innen", NT=30, NQ=10, mat="inner", sub=1); inner["hull"] = False; o.append(inner)
    o.append(mesh_obj("Boden", [(-0.34, 0.7, 0.05), (0.34, 0.7, 0.05), (0.36, -1.0, 0.05), (-0.36, -1.0, 0.05)], [(0, 1, 2, 3)[::-1]], "deck", False))
    # Dollbord (Holzleiste) rundum, Bug- und Heckspiegelkante
    for side in (1, -1):
        pts = [(side * H.hb(t) * 1.01, H.y(t, 1), H.sh(t) + 0.005) for t in np.linspace(0, 1, 30)]
        o.append(tube("Dollbord%d" % side, pts, 0.016, "wood", 8))
    o.append(tube("Bugleiste", [(-H.hb(0), H.y(0, 1), H.sh(0)), (H.hb(0), H.y(0, 1), H.sh(0))], 0.016, "wood", 8))
    o.append(tube("Heckleiste", [(-H.hb(1), H.y(1, 1), H.sh(1)), (H.hb(1), H.y(1, 1), H.sh(1))], 0.016, "wood", 8))
    # Schwertkasten, Ducht (Schwertducht) und Mastducht mit Mastloch
    o.append(box("Schwertkasten", (0.07, 0.36, 0.22), (0, 0.15, 0.15), "inner", 0.01))
    o.append(box("Ducht", (1.0, 0.12, 0.04), (0, 0.10, 0.28), "wood", 0.008))
    o.append(box("Mastducht", (0.7, 0.14, 0.04), (0, 0.78, 0.33), "wood", 0.008))
    o.append(cyl("Mastfuss", 0.04, 0.03, (0, 0.78, 0.05), "metal"))
    # Auftriebskörper: Bug quer und zwei seitliche
    o.append(ellipsoid("SackBug", (0, 0.95, 0.17), (0.38, 0.12, 0.11), "bag"))
    for side in (1, -1): o.append(ellipsoid("Sack%d" % side, (side * 0.42, -0.35, 0.17), (0.09, 0.5, 0.11), "bag"))
    # Ausreitgurt und Lenzpütz
    o.append(tube("Gurt", [(0, -1.08, 0.08), (0, -0.6, 0.14), (0, 0.0, 0.1)], 0.015, "strap", 6))
    o.append(cyl("Puetz", 0.07, 0.06, (0.2, -0.7, 0.07), "inner"))
    # Schwert (Holz) durch den Kasten
    o.append(foil("Schwert", 0.30, 0.95, 0.09, (0, 0.24, 0.3), "wood", taper=0.95))
    # Ruder: Holzblatt, weißer Ruderkopf, Holzpinne – drehbar
    RP = (0, -1.205, 0.42)
    r = [box("Ruderkopf", (0.05, 0.12, 0.2), (0, -1.21, 0.3), "inner", 0.01),
         foil("Ruderblatt", 0.22, 0.75, 0.08, (0, -1.24, 0.22), "wood", taper=0.85),
         tube("Pinne", [(0, -1.2, 0.4), (0, -0.85, 0.44), (0, -0.62, 0.46)], 0.018, "wood", 8)]
    for x in r: x["rudder"] = True
    return o, r, RP

def moth():
    L = 3.35
    H = Hull(L, [0, 0.06, 0.2, 0.45, 0.7, 1.0], [0.03, 0.09, 0.16, 0.17, 0.155, 0.13], [0.30, 0.29, 0.27, 0.25, 0.24, 0.23],
             [0.03, 0.08, 0.15, 0.16, 0.13, 0.06], style="chine", chineH=0.15, flare=0.12, rake=-0.04)
    o = [H.build(NT=48, NQ=12)]
    o += H.deck(camber=0.02, NT=40, NX=6, mat="carbon")
    w, z0, z1, y = 1.12, -0.3, 1.0, 0.25 + 0.1   # Flügel (game z0..z1 -> Blender -z)
    for s in (1, -1):
        o.append(tube("FlBug%d" % s, [(0.1 * s, -(z0 - 0.4), 0.25), (s * w, -z0, y)], 0.022, "carbon", 10))
        o.append(tube("FlHeck%d" % s, [(0.1 * s, -(z1 + 0.4), 0.25), (s * w, -z1, y)], 0.022, "carbon", 10))
        o.append(tube("FlAussen%d" % s, [(s * w, -z0 + 0.02, y), (s * w, -z1 - 0.02, y)], 0.024, "carbon", 10))
        o.append(tube("FlMitte%d" % s, [(0.12 * s, -(z0 + z1) / 2, 0.26), (s * w, -(z0 + z1) / 2, y)], 0.016, "carbon", 8))
        o.append(net("Netz%d" % s, s * 0.14, s * (w - 0.02), -z0 + 0.15, -z1 - 0.15, y - 0.012))
    # Ruder-Ausleger (Gantry) zum Ruder hinter dem Heck
    for s in (1, -1): o.append(tube("Gantry%d" % s, [(0.12 * s, -(L / 2 - 0.1), 0.25), (0, -(L / 2 + 0.55), 0.3)], 0.018, "carbon", 8))
    o.append(box("Schwertkasten", (0.04, 0.16, 0.04), (0, 0.35, 0.27), "dark", 0.006))
    o.append(box("Mastfuss", (0.08, 0.1, 0.04), (0, 0.6, 0.27), "dark", 0.008))
    return o, [], None

def cat_hull(L, x0, B, sheer, depth, rake, chine=False, chineH=0.15):
    hb = B / 2
    TS = [0, 0.05, 0.2, 0.45, 0.7, 1.0]
    HB = [0.02 * hb / 0.22, 0.45 * hb, 0.9 * hb, hb, 0.95 * hb, 0.75 * hb]
    SH = [sheer * 1.06, sheer * 1.03, sheer, sheer * 0.98, sheer * 0.95, sheer * 0.92]
    KD = [depth * 0.25, depth * 0.6, depth * 0.95, depth, depth * 0.8, depth * 0.35]
    H = Hull(L, TS, HB, SH, KD, style="chine" if chine else "round", rake=rake, x0=x0, chineH=chineH, flare=0.05, a=(0.8, 0.9), b=(1.2, 1.5))
    return H

def nacra():
    L, x = 5.25, 1.08
    o = []
    for s in (1, -1):
        H = cat_hull(L, s * x, 0.44, 0.5, 0.33, -0.03)
        hh = H.build("Rumpf%d" % s, NT=50, NQ=12); hh["x0"] = s * x; o.append(hh)
        o += H.deck("Deck%d" % s, camber=0.06, NT=36, NX=6)
    y = 0.5 - 0.02
    o.append(tube("BalkenV", [(-x, 0.75, y), (x, 0.75, y)], 0.055, "carbon", 14))
    o.append(tube("BalkenH", [(-x, -1.9, y), (x, -1.9, y)], 0.048, "carbon", 14))
    o.append(net("Trampolin", -x + 0.15, x - 0.15, 0.72, -1.87, y + 0.02))
    o.append(tube("Bugspriet", [(0, 0.75, y), (0, L / 2 + 1.8, 0.3)], 0.035, "carbon", 10))
    o.append(tube("Stuetze", [(0, 0.75, y), (0, 0.9, 0.05)], 0.02, "carbon", 8))
    for s in (1, -1): o.append(tube("Spriet%d" % s, [(s * x, L / 2 - 0.2, 0.45), (0, L / 2 + 1.8, 0.3)], 0.006, "dark", 5))
    o.append(box("Mastfuss", (0.14, 0.12, 0.05), (0, 0.75, y + 0.06), "dark", 0.01))
    return o, [], None

def f50():
    L, x = 15.0, 3.95
    o = []
    for s in (1, -1):
        H = cat_hull(L, s * x, 0.95, 1.05, 0.6, -0.35, chine=True, chineH=0.15)
        hh = H.build("Rumpf%d" % s, NT=56, NQ=12); hh["x0"] = s * x; o.append(hh)
        # Crew-Wanne im Rumpf (game z 1.5..5.5)
        t0, t1 = (1.5 + L / 2) / L, (5.6 + L / 2) / L
        o += H.deck("Deck%d" % s, camber=0.05, NT=40, NX=6, recesses=[(s * x - 0.34, s * x + 0.34, t0, t1, -0.15)])
    y = 1.0
    o.append(tube("BalkenV", [(-x, 2.6, y), (x, 2.6, y)], 0.22, "carbon", 16))
    o.append(tube("BalkenH", [(-x, -4.6, y), (x, -4.6, y)], 0.18, "carbon", 16))
    o.append(net("Netz", -x + 0.5, x - 0.5, 2.4, -4.4, y + 0.06))
    # Zentraler Pod mit Mastfuß
    o.append(box("Pod", (1.4, 6.5, 0.9), (0, 0.4, 0.9), "carbon", 0.25))
    o.append(tube("Spriet", [(0, 3.6, 1.1), (0, L / 2 - 0.3, 0.9)], 0.1, "carbon", 12))
    for s in (1, -1):
        o.append(tube("Diag%d" % s, [(s * x, 2.6, y), (s * 0.7, -0.5, 1.2)], 0.06, "carbon", 8))
    return o, [], None

def ac75():
    L = 22.86
    TS = [0, 0.04, 0.15, 0.35, 0.55, 0.75, 1.0]
    H = Hull(L, TS, [0.8, 1.35, 2.05, 2.45, 2.5, 2.4, 2.15], [1.6, 1.52, 1.42, 1.34, 1.3, 1.28, 1.25], [0.1, 0.35, 0.6, 0.72, 0.75, 0.7, 0.45],
             style="chine", chineH=0.35, flare=0.0, rake=-0.4, bowT=True)
    o = [H.build(NT=60, NQ=14)]
    t = lambda z: (z + L / 2) / L
    o += H.deck(camber=0.08, NT=56, NX=16, recesses=[(-1.0, 1.0, t(0.65), t(10.15), 0.75), (-1.8, -0.9, t(1.8), t(9.8), 0.1), (0.9, 1.8, t(1.8), t(9.8), 0.1)], mat="deck")
    # Kielflosse (Bustle) entlang der Mitte
    o.append(ellipsoid("Bustle", (0, -1.2, -0.62), (0.45, 7.5, 0.55), "hull", 24, 12))
    # Verkleidung am Mastfuß
    o.append(box("Mastverkleidung", (1.4, 3.0, 0.35), (0, 3.2, 1.38), "carbon", 0.15))
    for s in (1, -1):
        for z in (3.0, 4.6, 7.2, 9.2):
            # Grindersockel vor jedem Crewplatz (Kurbeln auf Handhöhe)
            o.append(cyl("Grinder%d_%d" % (s, int(z * 10)), 0.09, 1.05, (s * 1.35, -z + 0.55, 0.62), "carbon", verts=12))
            o.append(cyl("Kurbel%d_%d" % (s, int(z * 10)), 0.02, 0.36, (s * 1.35, -z + 0.47, 1.18), "metal", (0, math.pi / 2, 0), verts=8))
    return o, [], None

def imoca():
    L = 18.3
    TS = [0, 0.04, 0.15, 0.35, 0.55, 0.75, 1.0]
    H = Hull(L, TS, [0.88, 1.5, 2.3, 2.8, 2.92, 2.85, 2.6], [1.95, 1.85, 1.7, 1.6, 1.55, 1.5, 1.45], [0.2, 0.55, 0.85, 0.95, 0.9, 0.7, 0.3],
             style="chine", chineH=0.12, flare=0.03, rake=-0.2, bowT=True)
    o = [H.build(NT=60, NQ=14)]
    t = lambda z: (z + L / 2) / L
    o += H.deck(camber=0.12, NT=56, NX=16, recesses=[(-1.75, 1.75, t(2.25), t(7.75), 1.1)], mat="deck")
    # Kajütaufbau mit Fensterband
    o.append(box("Kajuete", (2.45, 5.2, 0.75), (0, 0.6, 1.95), "hull", 0.18))
    o.append(box("Fenster", (2.47, 4.6, 0.25), (0, 0.6, 2.05), "glass", 0.06))
    o.append(box("Kajuetdach", (2.2, 4.8, 0.06), (0, 0.6, 2.33), "deck", 0.03))
    for s in (1, -1):
        o.append(cyl("Winsch%d" % s, 0.25, 0.35, (s * 1.6, -3.8, 1.8), "carbon", verts=16))
        o.append(cyl("Winsch2_%d" % s, 0.2, 0.3, (s * 1.0, -5.6, 1.4), "carbon", verts=16))
    # Bugkorb und Heckreling
    o.append(tube("Bugkorb", [(-1.1, 6.65, 1.65), (-0.5, 7.95, 2.35), (0.5, 7.95, 2.35), (1.1, 6.65, 1.65)], 0.03, "metal", 8))
    for s in (1, -1):
        o.append(tube("Relingsseil%d" % s, [(s * 2.7, 5.5, 2.15), (s * 2.85, -2.0, 2.15), (s * 2.6, -8.5, 2.1)], 0.012, "metal", 6))
        for yy in (5.5, 2.0, -2.0, -5.5): o.append(tube("Stuetze%d_%d" % (s, int(yy * 10)), [(s * 2.75, yy, 1.55), (s * 2.78, yy, 2.15)], 0.02, "metal", 6))
    o.append(tube("Bugspriet", [(0, 8.0, 1.95), (0, L / 2 + 2.6, 1.9)], 0.12, "carbon", 12))
    return o, [], None

def ilca():
    # ILCA 7 (Laser) mit realen Maßen: LOA 4,23 m, LWL 3,81 m, Breite 1,39 m, Tiefgang 0,787 m,
    # Schwert-Sehne 341 mm, Ruder-Sehne 203 mm, Mast 6,46 m (Unterteil 2,865 + Oberteil 3,60), Baum 2,74 m
    L = 4.23
    t = lambda z: (z + L / 2) / L               # game z -> Station
    Y = lambda z: -z                              # game z -> Blender y
    TS = [0, 0.04, 0.1, 0.2, 0.32, 0.46, 0.6, 0.75, 0.9, 1.0]
    HB = [0.01, 0.1, 0.23, 0.41, 0.56, 0.665, 0.695, 0.68, 0.62, 0.55]      # Deckslinie (halbe Breite)
    SH = [0.43, 0.415, 0.395, 0.37, 0.35, 0.335, 0.325, 0.315, 0.305, 0.3]   # Deckskante über WL-Bezug
    KD = [-0.02, 0.05, 0.1, 0.135, 0.15, 0.15, 0.14, 0.115, 0.08, 0.05]      # Kiel unter WL-Bezug (Sprung)
    H = Hull(L, TS, HB, SH, KD, style="round", flare=0.07, rake=0.13, a=(0.55, 0.32), b=(1.6, 3.2))
    o = [H.build(NT=72, NQ=18)]
    # Fußraum: ca. 1,25 m lang, vorn 0,46 / hinten 0,40 breit, 0,17 tief
    cz0, cz1 = 0.22, 1.68
    o += H.deck(camber=0.045, NT=64, NX=16, inset=0.975, recesses=[(-0.23, 0.23, t(cz0), t(cz1), 0.17)], mat="deck")
    # gerundete Rumpf-Deck-Kante (die typische Laser-"Lippe")
    for sd in (1, -1):
        pts = [(sd * H.hb(tt) * 0.995, H.y(tt, 1), H.sh(tt) - 0.004) for tt in np.linspace(0.005, 0.995, 60)]
        o.append(tube("Kante%d" % sd, pts, 0.014, "hull", 8))
    o.append(tube("Heckkante", [(-H.hb(1) * 0.99, H.y(1, 1), H.sh(1) - 0.004), (H.hb(1) * 0.99, H.y(1, 1), H.sh(1) - 0.004)], 0.014, "hull", 8))
    # Mast-Köcher 1,03 m hinter dem Bug, Bugauge
    mz = -L / 2 + 1.03
    o.append(cyl("Mastkoecher", 0.045, 0.02, (0, Y(mz), H.sh(t(mz)) + 0.045 + 0.01), "dark", verts=18))
    o.append(tube("Bugauge", [(0, Y(-L / 2 + 0.08), 0.43), (0, Y(-L / 2 + 0.11), 0.47), (0, Y(-L / 2 + 0.14), 0.425)], 0.008, "metal", 6))
    # Schwertschlitz vor dem Fußraum, Schwert 341 mm Sehne, Tiefgang 0,787 m
    sz = cz0 - 0.32
    o.append(box("Schwertschlitz", (0.035, 0.36, 0.012), (0, Y(sz), H.sh(t(sz)) + 0.04), "dark", 0.004))
    o.append(foil("Schwert", 0.341, 1.02, 0.019 / 0.341, (0, Y(sz), H.sh(t(sz)) + 0.24), "hull", taper=0.92))
    o.append(box("Griff", (0.03, 0.12, 0.03), (0, Y(sz) - 0.05, H.sh(t(sz)) + 0.26), "dark", 0.008))
    # Beschläge: Klemmen für Cunningham/Unterliek/Vang neben dem Schlitz, Ratschblock im Fußraum
    for sd in (1, -1):
        o.append(box("Klemme%d" % sd, (0.04, 0.085, 0.025), (sd * 0.17, Y(sz + 0.1), H.sh(t(sz)) + 0.055), "dark", 0.006))
        o.append(box("Fuehrung%d" % sd, (0.03, 0.05, 0.02), (sd * 0.1, Y(sz - 0.3), H.sh(t(sz - 0.3)) + 0.05), "metal", 0.005))
    o.append(cyl("Ratsche", 0.04, 0.07, (0, Y(cz0 + 0.45), 0.21), "dark", verts=14))
    o.append(box("Lenzer", (0.14, 0.06, 0.02), (0, Y(cz1 - 0.08), 0.18), "metal", 0.005))
    # Ausreitgurt: vorn am Fußraum, hinten am Spiegel, Gummizug in der Mitte
    o.append(tube("Gurt", [(0, Y(cz0 + 0.02), 0.2), (0, Y(cz0 + 0.5), 0.29), (0, Y(cz0 + 1.0), 0.29), (0, Y(cz1 + 0.05), 0.24)], 0.02, "strap", 6))
    # Großschot-Traveller (Seil zwischen den Spiegelecken) mit Block, Deckel der Inspektionsluke
    tz = L / 2 - 0.05
    o.append(tube("Traveller", [(-0.38, Y(tz), 0.31), (-0.1, Y(tz), 0.42), (0.1, Y(tz), 0.42), (0.38, Y(tz), 0.31)], 0.006, "strap", 6))
    o.append(cyl("Travellerblock", 0.03, 0.045, (0, Y(tz), 0.44), "dark", verts=12))
    o.append(cyl("Luke", 0.085, 0.012, (0, Y(cz0 - 0.08), 0.375), "dark", verts=20))
    # Ruder: Alu-Ruderkopf, Blatt 203 mm Sehne / 0,78 m, Pinne ~1,0 m mit Ausleger 0,9 m
    RP = (0, -(L / 2 + 0.03), 0.34)
    r = [box("Ruderkopf", (0.07, 0.2, 0.3), (0, -(L / 2 + 0.08), 0.26), "metal", 0.015),
         foil("Ruderblatt", 0.203, 0.78, 0.02 / 0.203, (0, -(L / 2 + 0.11), 0.16), "hull", taper=0.85),
         tube("Pinne", [(0, -(L / 2 + 0.05), 0.39), (0, -(L / 2 - 0.4), 0.41), (0, -(L / 2 - 0.98), 0.42)], 0.017, "wood", 8),
         tube("Ausleger", [(0, -(L / 2 - 0.98), 0.42), (0.04, -(L / 2 - 1.85), 0.47)], 0.0095, "dark", 6),
         cyl("Auslgriff", 0.016, 0.1, (0.045, -(L / 2 - 1.86), 0.47), "dark", (math.pi / 2, 0, 0), verts=8)]
    for x in r: x["rudder"] = True
    return o, r, RP

BUILD = {'ilca7': ilca, 'opti': opti, 'moth': moth, 'nacra': nacra, 'f50': f50, 'ac75': ac75, 'imoca': imoca}
LEN = {'ilca7': 4.23, 'opti': 2.31, 'moth': 3.35, 'nacra': 5.25, 'f50': 15.0, 'ac75': 22.86, 'imoca': 18.3}

if __name__ == "__main__":
    k = sys.argv[sys.argv.index('--') + 1]
    clear()
    objs, rud, RP = BUILD[k]()
    materials(objs + rud)
    bpy.ops.wm.save_as_mainfile(filepath=f"/tmp/mdl2/{k}.blend")
    export(f"/tmp/mdl2/{k}.json", LEN[k], RP)
    if '--render' in sys.argv:
        L = LEN[k]
        render(f"/tmp/mdl2/r_{k}", {'quarter': ((L * 0.95, L * 0.75, L * 0.5), (0, 0, 0.2 * L / 5)), 'stern': ((L * 0.45, -L * 1.15, L * 0.33), (0, -L * 0.2, 0.3))}, L)
