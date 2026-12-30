"""Build the STEP files.   pip install cadquery   then   python source/build_cad.py
Only needed if you want to change the geometry. For new light patterns use pattern-maker/index.html.

Every panel is one part with the same geometry: each of the 288 LEDs is its own round face on the front plate,
and a pattern is nothing but the colors of those faces."""
import os, sys, re, json, csv, base64, gzip
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import cadquery as cq
import armor_geometry as A
from OCP.BRepAlgoAPI import BRepAlgoAPI_Splitter
from OCP.TopTools import TopTools_ListOfShape
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.Interface import Interface_Static

PITCH = 6.43          # LED spacing, fitted to official photos (the drawing alone gives 6.5 +/- 0.1)
LED_DIA = 3.0         # size of the colored faces: about how wide a dot looks. The real LED is smaller and sits behind the plate
FACE_Z = 19.5         # hit face
RED, BLUE, OFF = (1.0, .10, .04), (.05, .28, 1.0), (.075, .075, .085)
COL = dict(housing=(.055, .058, .062), plate=(.02, .02, .024), ring=(.2, .2, .22), alu=(.17, .17, .19), steel=(.36, .36, .39), pcb=(.05, .16, .09), plastic=(.10, .10, .11), rubber=(.045, .045, .05), nickel=(.70, .69, .66), gold=(.80, .62, .25))
PLATE_FACE = (.022, .022, .026)
GROOVE = dict(inner=(54.106, 47.866, 6.564, 4.3), outer=(56.433, 50.193, 7.937, 5.463), depth=2.2, lip=.9)   # fitted to photos

def lattice():
    """All 288 LEDs as (col, row, x, y, is_border). col 0-17 from the left, row 0-15 from the top."""
    o = []
    for r in range(16):
        for c in range(18):
            cx, cy = c-8.5, 7.5-r; corner = c in (0, 17) and r in (0, 15)
            if corner: cx, cy = (8 if cx > 0 else -8), (7 if cy > 0 else -7)      # corner LEDs are pulled inward
            o.append((c, r, round(cx*PITCH, 3), round(cy*PITCH, 3), c in (0, 17) or r in (0, 15)))
    return o
def pattern(name):
    s = set()
    for t in filter(None, A.GLYPH.get(name, "").split(";")):
        c, r = t.split(","); a = [int(x) for x in c.split("-")]; s |= {(k, int(r)) for k in range(a[0], a[-1]+1)}
    return s

def plate():
    b = A.rpoly(A.octo(59.75, 52.2, 7.9), .8).extrude(4.5)
    i, o = GROOVE["inner"], GROOVE["outer"]
    core = A.rpoly(A.octo(*i[:3]), i[3]).extrude(GROOVE["depth"]).faces("<Z").edges().fillet(GROOVE["lip"])
    b = b.cut(A.rpoly(A.octo(*o[:3]), o[3]).extrude(GROOVE["depth"]).cut(core)).translate((0, 0, FACE_Z-4.5)).val()
    args, tools = TopTools_ListOfShape(), TopTools_ListOfShape(); args.Append(b.wrapped)
    for _, _, x, y, _ in lattice(): tools.Append(cq.Face.makeFromWires(cq.Wire.makeCircle(LED_DIA/2, cq.Vector(x, y, FACE_Z), cq.Vector(0, 0, 1))).wrapped)
    sp = BRepAlgoAPI_Splitter(); sp.SetArguments(args); sp.SetTools(tools); sp.Build()
    sol = cq.Shape.cast(sp.Shape()).Solids(); assert len(sol) == 1, len(sol); s = sol[0]
    small = [(f, f.Center()) for f in s.Faces() if f.geomType() == "PLANE" and abs(f.Center().z-FACE_Z) < 1e-6 and f.Area() < 9]
    led = [min(small, key=lambda q: (q[1].x-x)**2+(q[1].y-y)**2) for _, _, x, y, _ in lattice()]
    assert all(abs(c.x-x)+abs(c.y-y) < .01 for (_, c), (_, _, x, y, _) in zip(led, lattice())) and len({hash(f) for f, _ in led}) == 288
    led = [f for f, _ in led]
    return s, led

def write_step(path, name, bodies, face_colors=()):
    """bodies = [(name, Solid, rgb)], one multibody part"""
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf")); st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    comp = cq.Compound.makeCompound([b for _, b, _ in bodies]) if len(bodies) > 1 else bodies[0][1]
    top = st.AddShape(comp.wrapped, False); TDataStd_Name.Set_s(top, TCollection_ExtendedString(name))
    q = lambda c: Quantity_Color(*c, Quantity_TOC_sRGB)
    for n, b, c in bodies:
        l = st.AddSubShape(top, b.wrapped); TDataStd_Name.Set_s(l, TCollection_ExtendedString(n)); ct.SetColor(l, q(c), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    for f, c in face_colors: ct.SetColor(st.AddSubShape(top, f.wrapped), q(c), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    w = STEPCAFControl_Writer(); Interface_Static.SetCVal_s("write.step.schema", "AP214IS"); Interface_Static.SetIVal_s("write.stepcaf.subshapes.name", 1); Interface_Static.SetCVal_s("write.step.product.name", name)
    w.SetColorMode(True); w.SetNameMode(True); assert w.Transfer(doc, STEPControl_AsIs); w.Write(path)

def solids(wp, name, col): v = wp.solids().vals(); return [(name if len(v) == 1 else f"{name}_{i+1}", s, col) for i, s in enumerate(v)]
def panel_bodies(pl):
    fh = A.front_housing()
    return solids(fh, "front_housing", COL["housing"])+[("strike_plate", pl, COL["plate"])]+solids(A.perimeter_ring().cut(fh), "perimeter_ring", COL["ring"])+solids(A.back_cover(), "back_cover", COL["housing"])+solids(A.latch_blocks(), "latch_block", COL["housing"])
def mount_bodies(cable=True):
    """support frame moved into panel axes, so panel and mount fit together when both sit at the origin"""
    inv = A.MOD_LOC.inverse; o = []
    for n, b, c in A.frame_parts(cable):
        o += [(m, s.located(inv*s.location()), k) for m, s, k in solids(b, n, COL[c])]
    return o

def tokens(txt):
    """In the template every LED has its own code color (r = index/1000, g = .123, b = .456). Swap them for slots."""
    n = 0
    def f(m):
        nonlocal n
        r, g, b = (float(x) for x in m.group(2, 3, 4))
        if abs(g-.123) > 2e-3 or abs(b-.456) > 2e-3: return m.group(0)
        i = round(r*1000)-100; n += 1; return f"{m.group(1)}@{i}@)"
    t = re.sub(r"(COLOUR_RGB\s*\(\s*''\s*,)\s*([^,()]+),\s*([^,()]+),\s*([^,()]+)\)", f, txt); return t, n
def fill(tpl, lit, rgb, name):
    s = lambda c: ",".join(f"{v:.6f}" for v in c); L = lattice()
    t = re.sub(r"@(\d+)@", lambda m: s(rgb if (L[int(m[1])][0], L[int(m[1])][1]) in lit else OFF), tpl); return t.replace("ARMOR_PANEL_TEMPLATE", name)

if __name__ == "__main__":
    L = lattice(); pl, led = plate(); B = panel_bodies(pl); M = mount_bodies()
    for n, s, _ in B+M:
        bb = s.BoundingBox(); print(f"{n:28s} valid {s.isValid()} vol {s.Volume()/1000:7.2f} cm3  x[{bb.xmin:.2f},{bb.xmax:.2f}] y[{bb.ymin:.2f},{bb.ymax:.2f}] z[{bb.zmin:.2f},{bb.zmax:.2f}]")
    tmp = os.path.join(ROOT, "cad", "_t.step")
    write_step(tmp, "ARMOR_PANEL_TEMPLATE", B, [(f, ((i+100)/1000, .123, .456)) for i, f in enumerate(led)]+
               [(f, PLATE_FACE) for f in pl.Faces() if hash(f) not in set(map(hash, led))])      # SolidWorks needs the plate colored face by face
    raw = open(tmp).read(); os.remove(tmp); tpl, n = tokens(raw); print("LED color slots", n); assert n == 288 and len(set(re.findall(r"@(\d+)@", tpl))) == 288
    border = {(c, r) for c, r, _, _, b in L if b}
    for team, rgb in (("red", RED), ("blue", BLUE)):
        for k in A.GLYPH:
            nm = f"armor_{team}_{k}"; open(os.path.join(ROOT, "cad", "panels", nm+".step"), "w", newline="\n").write(fill(tpl, border | pattern(k), rgb, nm))
    open(os.path.join(ROOT, "cad", "panels", "armor_off.step"), "w", newline="\n").write(fill(tpl, set(), RED, "armor_off"))
    write_step(os.path.join(ROOT, "cad", "mount", "armor_mount.step"), "armor_mount", M)
    write_step(os.path.join(ROOT, "cad", "mount", "armor_mount_no_cable.step"), "armor_mount_no_cable", mount_bodies(False))
    data = dict(leds=[[c, r, x, y, int(b)] for c, r, x, y, b in L], patterns={k: sorted(map(list, pattern(k))) for k in A.GLYPH}, red=RED, blue=BLUE, off=OFF, template=base64.b64encode(gzip.compress(tpl.encode(), 9, mtime=0)).decode())
    open(os.path.join(ROOT, "pattern-maker", "panel_data.js"), "w", newline="\n").write("// generated by source/build_cad.py\nconst PANEL="+json.dumps(data, separators=(",", ":"))+";\n")
    with open(os.path.join(ROOT, "cad", "led_positions.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["col", "row", "x_mm", "y_mm", "border"]+list(A.GLYPH)); P = {k: pattern(k) for k in A.GLYPH}
        for c, r, x, y, b in L: w.writerow([c, r, x, y, int(b)]+[int(b or (c, r) in P[k]) for k in A.GLYPH])
