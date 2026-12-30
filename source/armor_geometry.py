"""RoboMaster 2027 armor module + support frame, rebuilt from the official V1.1.0 spec drawings
(Figures 3-15, 3-16, 3-22, 3-24 and Appendix 3 photos). Units: mm.
Module axes: x = right seen from the front, y = up the plate, z = out of the hit face. z = 0 is the back cover.
Frame axes: x = forward from the rear mounting face, y = sideways, z = up from the bottom mounting face.
[D] = dimensioned in the drawing, [M] = measured off the drawing (about +/-0.3), [E] = estimated / simplified."""
import math
import cadquery as cq
S, C = math.sin(math.radians(15)), math.cos(math.radians(15))      # [D] 75 deg face angle
W, H, T = 141.0, 125.0, 22.0                                       # [D] [D] [M]

def rpoly(pts, r=0.0, wp=None):
    """closed polygon with rounded corners; r is a number or per-point list"""
    n = len(pts); rs = r if isinstance(r, (list, tuple)) else [r]*n; seg = []
    for i, p in enumerate(pts):
        a, b = pts[i-1], pts[(i+1) % n]; rr = rs[i]
        ua = (a[0]-p[0], a[1]-p[1]); ub = (b[0]-p[0], b[1]-p[1]); la, lb = math.hypot(*ua), math.hypot(*ub)
        ua = (ua[0]/la, ua[1]/la); ub = (ub[0]/lb, ub[1]/lb)
        th = math.acos(max(-1, min(1, ua[0]*ub[0]+ua[1]*ub[1])))
        if rr <= 0 or abs(math.pi-th) < 0.05: seg.append((p, None, p)); continue
        d = min(rr/math.tan(th/2), 0.48*la, 0.48*lb); rr = d*math.tan(th/2)
        s, e = (p[0]+ua[0]*d, p[1]+ua[1]*d), (p[0]+ub[0]*d, p[1]+ub[1]*d)
        bis = (ua[0]+ub[0], ua[1]+ub[1]); lbs = math.hypot(*bis); bis = (bis[0]/lbs, bis[1]/lbs)
        k = rr/math.sin(th/2)-rr; seg.append((s, (p[0]+bis[0]*k, p[1]+bis[1]*k), e))
    w = (wp or cq.Workplane("XY")).moveTo(*seg[0][0])
    for i, (s, m, e) in enumerate(seg):
        if i: w = w.lineTo(*s)
        if m: w = w.threePointArc(m, e)
    return w.close()

def octo(hw, hh, c): return [(-hw+c, hh), (hw-c, hh), (hw, hh-c), (hw, -hh+c), (hw-c, -hh), (-hw+c, -hh), (-hw, -hh+c), (-hw, hh-c)]
def outline(o=0.0):
    """outer silhouette with the two side bumps, offset inward by o"""
    a, b, h, c = 67.5-o, 70.5-o, 62.5-o, 8.7-0.586*o               # [M] 135 body, [D] 141 over bumps, [D] 125
    y1, y2 = 30.2-0.41*o, 26.9-0.41*o
    R = [(a-c, h), (a, h-c), (a, y1), (b, y2), (b, -y2), (a, -y1), (a, -h+c), (a-c, -h)]
    return R + [(-x, y) for x, y in reversed(R)]
Y = lambda v: 62.5-v                                               # v = distance down from the top edge

# ---------------- module -----------------
def bevel(p_in, z_in, p_out, z_out, nx, ny, half=90):
    """half-space cutter removing everything outside a sloped facet; distances along (nx,ny)"""
    dp, dz = p_out-p_in, z_out-z_in; L = 60
    prof = [(p_in-dp*2, z_in-dz*2), (p_in+dp*L/abs(dp)*0.6, z_in+dz*L/abs(dp)*0.6), (p_in+60, 60), (p_in-dp*2, 60)]
    pl = cq.Plane(origin=(0, 0, 0), xDir=(nx, ny, 0), normal=(ny, -nx, 0))
    return cq.Workplane(pl).polyline(prof).close().extrude(half, both=True)

def facets(b, dz=0.0):
    """slope the front edges; dz shifts the facets down for the inside skin"""
    d = 1/math.sqrt(2)
    for s in (1, -1):
        b = b.cut(bevel(56.6, T-dz, 62.0, 20.3-dz, 0, s))          # top / bottom facet [M]
        b = b.cut(bevel(64.1, T-dz, 67.1, 20.6-dz, s, 0))          # side facet [M]
        for q in (1, -1): b = b.cut(bevel(111.2*d, T-dz, 120.6*d, 19.0-dz, s*d, q*d))   # corner facet [M]
        reg = cq.Workplane("XY").polyline([(s*50, 26.0), (s*61.9, 26.0), (s*64.5, 29.6), (s*80, 29.6), (s*80, -29.6), (s*64.5, -29.6), (s*61.9, -26.0), (s*50, -26.0)]).close().extrude(40)
        b = b.cut(bevel(61.9, T-dz, 70.0, 17.5-dz, s, 0).intersect(reg))                # deeper facet on each side bump [M]
    return b

def front_housing():
    b = facets(rpoly(outline(), 1.7).extrude(T, taper=1.8))        # [M] slight draft
    b = b.cut(facets(rpoly(outline(2.1), 0.8).extrude(19.6), 2.3)) # 2.1 wall, 2.4 front skin [M]
    b = b.cut(rpoly(octo(57.65, 50.1, 7.0), 0.6).extrude(40))      # visible window 115.3 x 100.2 [M]
    b = b.cut(cq.Workplane("XY", origin=(0, 0, 21.2)).polyline(octo(57.65, 50.1, 7.0)).close()
              .workplane(offset=0.8).polyline(octo(59.5, 51.95, 7.0)).close().loft(ruled=True))
    return b.cut(corner_tabs()).cut(latch_blocks(False)).cut(latch_holes()).cut(nub_notch())   # corner tabs belong to the back cover

def nub_notch():
    r = cq.Workplane("XY")
    for s in (1, -1): r = r.add(cq.Workplane("XY").box(6.6, 8.0, 3.0, centered=(True, True, False)).translate((s*U0, Y(-2.4), -0.1)))   # v -6.4 to 1.6
    return r.combine()

def corner_tabs(clear=0.0):
    r = cq.Workplane("XY")
    for sx in (1, -1):
        for sy in (1, -1): r = r.add(cq.Workplane("XY").box(20, 11.5, 7.0, centered=(True, True, False)).translate((sx*(58.0+10), sy*(62.5-5.75), 0)))
    return r.combine()

def perimeter_ring():
    return rpoly(octo(63.65, 56.1, 9.5), 0.8).extrude(4.5).cut(rpoly(octo(61.6, 54.1, 8.7), 0.8).extrude(4.5)).translate((0, 0, 15.1))  # [M], function not stated

U0 = 43.0                                                          # [D] 86 between frames
def back_cover():
    b = rpoly(outline(2.15), 0.8).extrude(3.0)                     # 3.0 thick [M]
    ring = rpoly(outline(2.9), 0.8).extrude(8.3).cut(rpoly(outline(5.2), 0.8).extrude(8.3))
    ring2 = rpoly(outline(5.2), 0.8).extrude(5.3).cut(rpoly(outline(14.6), 2).extrude(5.3))
    b = b.union(ring).union(ring2)
    b = b.cut(cq.Workplane("XY").box(104, 8.0, 9, centered=(True, True, False)).translate((0, Y(120.4), 2.7)))     # lower edge has only a low rib [M]
    b = b.cut(cq.Workplane("XY").box(104, 5.0, 9, centered=(True, True, False)).translate((0, Y(110.9), 3.0)))
    tabs = corner_tabs().intersect(rpoly(outline(), 1.7).extrude(T, taper=1.8))
    inner = rpoly(outline(5.2), 0.8).extrude(7.0)
    b = b.union(tabs.cut(inner))
    for s in (1, -1):
        rim = rpoly([(s*U0+a, Y(v)) for a, v in ((-9, 22), (9, 22), (9, 43.5), (-9, 43.5))], 2.0).extrude(-2.4)   # raised rim [M]
        win = rpoly([(s*U0+a, Y(v)) for a, v in ((-7.2, 24.2), (7.2, 24.2), (7.2, 41.3), (-7.2, 41.3))], 1.5)
        b = b.union(rim).cut(win.extrude(30, both=True))
        b = b.cut(cq.Workplane("XY").rect(16.9, 9.2).extrude(30, both=True).translate((s*U0, Y(107.6), 0)))        # latch slot, v 103.0-112.2 [M]
        b = b.cut(cq.Workplane("XY").circle(1.0).extrude(10, both=True).translate((s*51.5, Y(72.0), 0)))          # [M]
        for sy in (1, -1):
            b = b.cut(cq.Workplane("XY").circle(3.1).extrude(3.5).translate((s*59.6, sy*54.65, 0)))               # screw recess [M]
            b = b.cut(cq.Workplane("XY").circle(1.6).extrude(12).translate((s*59.6, sy*54.65, 0)))
    b = b.cut(cq.Workplane("XY").rect(10.4, 13.0).extrude(0.4).translate((0, Y(17.0), 0)))                         # label pocket [M], depth [E]
    for s in (1, -1):                                              # room for the frame hook behind the lower bar, bar 1.8 thick [M]/[E]
        b = b.cut(cq.Workplane("XY").box(16.9, 15.0, 12.0, centered=(True, True, False)).translate((s*U0, Y(110.5), 1.8)))
    return b.cut(latch_blocks(False)).cut(latch_holes()).cut(nub_notch())

SCREW_X = 28.9                                                     # forward position of the M4 lock screw [M]
P0 = (23.35, 80.74)                                                # rear top edge of the module in frame axes (from [D] 40, 75, 125, 15 deg)
def to_mod(X, Z): return ((X-P0[0])*C+(Z-P0[1])*S, (X-P0[0])*S-(Z-P0[1])*C)   # -> (z, v)
def latch_axis():
    z, v = to_mod(SCREW_X, 90.0); return cq.Vector(0, Y(v), z), cq.Vector(0, -C, -S)
def latch_holes():
    o, d = latch_axis(); r = cq.Workplane("XY")
    for s in (1, -1): r = r.add(cq.Workplane(cq.Solid.makeCylinder(1.65, 14.0, o+cq.Vector(s*U0, 0, 0), d)))
    return r.combine()
def latch_blocks(holes=True):
    prof = [(0, 0.6), (0, -2.5), (1.0, -3.6), (2.3, -3.65), (11.3, -1.25), (11.7, 0.0), (11.7, 0.9)]              # [M]
    r = None
    for s in (1, -1):
        b = rpoly([(Y(v), z) for z, v in prof], [0, 1.0, 0.8, 0.3, 0.4, 0, 0], cq.Workplane("YZ")).extrude(7.65, both=True)
        b = b.translate((s*U0, 0, 0))
        r = b if r is None else r.union(b)
    return r.cut(latch_holes()).cut(nub_notch()) if holes else r

# LED lattice: 18 x 16, corners cut by a 3-LED diagonal, from the Appendix 3 photos
# text form: "columns,row;..." with col 0-17 from the left, row 0-15 from the top
GLYPH = {
"1": "8-10,2;7-10,3;6-10,4;5-10,5;5-6,6;8-10,6;8-10,7;8-10,8;8-10,9;8-10,10;8-10,11;8-10,12;8-10,13",
"3": "6-11,2;5-12,3;5-6,4;11-12,4;11-12,5;11-12,6;7-11,7;7-11,8;11-12,9;11-12,10;5-6,11;11-12,11;5-12,12;6-11,13",
"4": "11-12,2;10-12,3;9-12,4;8-12,5;7-8,6;10-12,6;6-7,7;10-12,7;5-6,8;10-12,8;4-5,9;10-12,9;4-13,10;4-13,11;10-12,12;10-12,13",
"7": "5-12,2;5-12,3;5-12,4;"+";".join(f"10-12,{r}" for r in range(5, 14)),
"base": "6-11,2;5,3;7,3;10,3;12,3;5,4;7,4;10,4;12,4;4,5;7,5;10,5;13,5;4,6;7,6;10,6;13,6;4,7;6-7,7;10-11,7;13,7;4,8;6,8;11,8;13,8;2-15,9;2,10;6,10;11,10;15,10;2,11;6,11;11,11;15,11;2,12;5,12;12,12;15,12;2-15,13",
"outpost": "6-11,2;6,3;11,3;6,4;8-9,4;11,4;6,5;11,5;6-11,6;6,7;8-9,7;11,7;6,8;8-9,8;11,8;6,9;8-9,9;11,9;5,10;7-10,10;12,10;4,11;7,11;10,11;13,11;3,12;6,12;11,12;14,12;3-14,13"}

# ---------------- support frame -----------------
def F(w, v): return (P0[0]+w*C+v*S, P0[1]+w*S-v*C)                 # module (z, v) -> frame (X, Z)
PL = cq.Plane(origin=(P0[0], 0, P0[1]), xDir=(0, 1, 0), normal=(C, 0, S))   # origin at module top rear edge
def plz(z): return cq.Plane(origin=(P0[0]+z*C, 0, P0[1]+z*S), xDir=(0, 1, 0), normal=(C, 0, S))
def side_frame():
    pts = [(0, 0), (0, 65.0), (13.9, 88.9), (33.2, 88.9), (33.2, 85.6), (30.9, 84.9), (25.4, 84.9), (24.6, 84.0), (25.9, 82.6), (25.9, 80.9), F(-0.2, 1.1),
           F(0, 1.6), F(0, 2.8), F(-2.5, 2.8), F(-2.5, 16.8), F(0, 16.8), F(0, 18.6), F(-2.45, 21.0), F(-2.45, 58.0), F(-2.5, 58.2), F(-2.5, 82.9), F(0, 82.9), F(0, 105.2),
           (51.6, -22.4), (55.2, -21.9), (57.0, -23.5), (58.6, -30.7), (57.6, -30.7), (54.0, -26.3), (52.4, -26.3), (52.4, -29.6), (51.0, -30.6), (48.4, -30.5), (36.3, -1.2), (33.5, 0)]
    r = [3, 3, 1.5, .4, .4, .3, .5, .5, .8, .8, .5, .3, .2, .2, .2, .2, .3, .5, .2, .1, .2, .2, .5, .8, 1, .8, .4, .4, .7, .7, .8, .8, 1.2, 2.5, 0]
    wp = cq.Workplane("XZ"); b = rpoly(pts, r, wp).extrude(7.5, both=True)
    C1 = [(15.6, 83.4), (13.2, 82.9), (5.4, 68.6), (22.3, 52.6), (24.5, 54.2), (21.6, 65.3), (19.2, 66.6), (17.7, 71.8), (19.2, 74.6), (17.4, 81.5)]
    C2 = [(5.0, 64.8), (3.2, 63.4), (3.2, 55.5), (7.1, 51.7), (7.1, 44.3), (5.2, 42.2), (6.0, 39.3), (23.8, 43.8), (24.8, 46.1)]
    C3 = [(13.0, 38.4), (3.2, 35.9), (3.2, 25.4), (7.15, 21.6), (7.15, 14.3), (3.1, 10.4), (3.1, 6.7), (12.8, 6.6), (15.3, 4.4), (23.2, 4.4), (14.25, 37.6)]
    for cc, rr in ((C1, 1.6), (C2, 1.6), (C3, 1.5)): b = b.cut(rpoly(cc, rr, cq.Workplane("XZ")).extrude(20, both=True))
    b = b.cut(cq.Workplane("XZ").center(33.7, 6.95).circle(3.75).extrude(20, both=True))                          # [M]
    for z in (18.0, 48.0): b = b.cut(cq.Workplane("YZ").center(0, z).circle(1.65).extrude(7.2))                   # rear M4 [D] 18 / 30
    b = b.cut(cq.Workplane("XY").center(9.0, 0).circle(1.65).extrude(6.8))                                        # bottom M4 [D] 9
    b = b.cut(cq.Workplane("XY").center(27.0, 0).circle(1.65).extrude(12.0))                                      # bottom M4 x 10 deep [D] 18, drill 12
    b = b.cut(cq.Workplane("XY", origin=(SCREW_X, 0, 80)).circle(2.25).extrude(20).intersect(cq.Workplane("XY").box(60, 40, 8).translate((SCREW_X, 0, 87))))
    # nub under the ear is only 5.8 wide [M]
    for s in (1, -1): b = b.cut(cq.Workplane("XY").box(6.6, 5.0, 5.2).translate((25.5, s*5.4, 82.3)))
    # ear corners [M]
    ear = cq.Workplane("XY").box(12, 15, 4.6).translate((27.2, 0, 87.0)).edges("|Z and >X").fillet(3.0)
    b = contact_recess(b)
    for y in (20.0, 73.5, 88.5): b = b.cut(cq.Workplane(PL).center(0, -(y-10.4)).circle(1.4).extrude(-8.0))        # brace screws
    return b.cut(cq.Workplane("XY").box(12, 15, 4.6).translate((27.4, 0, 87.0)).cut(ear))

def brace():
    f = lambda q: [(x, -(y-10.4)) for x, y in q]                   # drawing y -> plate coordinates
    L = [(0, 16.1), (-17.0, 16.1), (-21.8, 13.2), (-50.5, 13.2), (-50.5, 27.1), (-36.0, 27.1), (-27.0, 32.0), (-27.0, 63.9), (-36.0, 68.6), (-50.5, 68.6), (-50.5, 93.3), (-22.5, 93.3), (-17.3, 90.4), (0, 90.4)]
    pts = L[1:-1]; pts = pts+[(-x, y) for x, y in reversed(pts)]; k = [1, 1, 1.5, 1.5, 1, 2, 2, 1, 1.5, 1.5, 1, 1]
    b = rpoly(f(pts), k+k[::-1], cq.Workplane(PL)).extrude(-2.5)
    H1 = [(-35.5, 18.0), (-21.0, 18.0), (-25.4, 26.8), (-35.5, 21.2)]; H3 = [(-22.0, 34.7), (-13.8, 39.9), (-13.8, 56.4), (-22.0, 60.2)]
    H5 = [(-35.5, 74.0), (-26.4, 69.2), (-21.2, 88.5), (-35.5, 88.5)]
    H2 = [(-16.4, 21.2), (-20.6, 29.8), (-11.5, 35.2)]; H4 = [(-9.8, 39.7), (-9.8, 56.5)]; H6 = [(-11.5, 60.5), (-21.6, 66.0), (-16.6, 85.4)]
    for h, r in ((H1, 1.6), (H3, 1.8), (H5, 1.6)):
        for s in (1, -1): b = b.cut(rpoly(f([(s*x, y) for x, y in h]), r, cq.Workplane(PL)).extrude(10, both=True))
    for h in (H2, H4, H6): b = b.cut(rpoly(f(h+[(-x, y) for x, y in reversed(h)]), 2.2, cq.Workplane(PL)).extrude(10, both=True))
    for s in (1, -1): b = b.cut(cq.Workplane(PL).center(s*U0, -(81.0-10.4)).circle(2.2).extrude(10, both=True)).cut(cq.Workplane(PL).center(s*U0, -(81.0-10.4)).circle(2.8).workplane(offset=-.6).circle(2.2).loft())
    return b.cut(brace_screws())
def brace_screws(hexes=False):
    r = cq.Workplane("XY")
    for s in (1, -1):
        for y in (20.0, 73.5, 88.5):
            c = cq.Workplane(PL).center(s*U0, -(y-10.4)); r = r.add(c.circle(3.0).workplane(offset=-1.7).circle(1.4).loft()).add(c.circle(1.4).extrude(-8.0))
    r = r.combine()
    if hexes:
        for s in (1, -1):
            for y in (20.0, 73.5, 88.5): r = r.cut(cq.Workplane(PL).center(s*U0, -(y-10.4)).polygon(6, 2.31).extrude(-1.2))
    return r
def bx(y0, y1, v0, v1, w0, w1):
    """box in frame-side coordinates: y sideways, v down the plate, w out of the hit face (0 = back of the module)"""
    return cq.Workplane(plz(w0)).center((y0+y1)/2, -(v0+v1)/2).rect(y1-y0, v1-v0).extrude(w1-w0)
def cyl(y, v, w0, w1, d): return cq.Workplane(plz(w0)).center(y, -v).circle(d/2).extrude(w1-w0)
def wv(pts, r, y0, y1):
    """profile in (w, v) extruded sideways from y0 to y1"""
    return rpoly([F(*q) for q in pts], r, cq.Workplane("XZ", origin=(0, y1, 0))).extrude(y1-y0)
def phillips(b, y, v, w, d):
    """cross recess in a screw head whose top is at w"""
    for a, c in ((d*.55, .45), (.45, d*.55)): b = b.cut(bx(y-a/2, y+a/2, v-c/2, v+c/2, w-.6, w+.1))
    return b

# Contact block, side cover and cable, all [M] from Figures 3-15 (section, front), 3-16 (side) and 3-23 (from above), +/-0.2
COVER = [(-17.9, 37.0), (-6.1, 37.0), (-6.1, 41.1), (-2.45, 41.1), (-2.45, 51.9), (-6.1, 51.9), (-6.1, 68.0), (-17.9, 68.0)]
COVER_R = [.8, .8, .8, 0, 0, .8, .8, .8]
def contact_recess(b):
    b = b.union(wv([(-3.0, 50.4), (-2.45, 47.2), (0, 50.3), (0, 58.0), (-3.0, 58.0)], [0, .5, .5, 0, 0], -7.5, -5.7))     # raised lip around the contact tray
    b = b.union(bx(5.7, 7.5, 51.9, 58.0, -3.0, 0)).union(bx(-5.8, 5.8, 56.35, 58.0, -3.0, 0))
    b = b.cut(bx(-5.7, 5.7, 37.0, 56.35, -4.5, 1))
    b = b.cut(bx(-7.6, 7.6, 27.0, 37.6, -4.5, 1))                                                # the upper part is open to both sides
    b = b.cut(wv([(-15.9, 39.2), (-8.0, 39.2), (-8.0, 66.5), (-15.9, 66.5)], 1.2, -6.5, 8))       # cable pocket, open to the cover side
    b = b.cut(bx(-5.7, 5.7, 41.2, 51.9, -8.5, -4.4)).cut(bx(-3.0, 3.0, 44.4, 49.9, -17.9, -15.8))
    b = b.cut(wv(COVER, COVER_R, 6.5, 8)).cut(cyl(0, 47.1, -21, -15, 5.0))
    for v in (30.9, 54.3): b = b.cut(cyl(0, v, -8.6, -4, 1.5))
    for w, v in COVER_SCREWS: b = b.cut(cq.Workplane("XZ", origin=(0, 6.6, 0)).center(*F(w, v)).circle(.7).extrude(5))
    return b
COVER_SCREWS = ((-16.2, 38.7), (-7.7, 66.4)); COVER_PINS = ((-7.7, 38.7), (-16.3, 66.4))

def contact_module():
    """5-pin contact block on its circuit board"""
    pcb = bx(-5.6, 5.6, 37.6, 56.2, -4.5, -3.3)
    b = pcb.union(bx(-7.0, 7.0, 29.2, 37.6, -4.5, -3.3)).union(bx(-7.0, 7.0, 29.2, 36.4, -3.3, -2.5))
    guide = cq.Workplane(plz(-3.3)).polyline([(-7.1, -31.8), (7.1, -31.8), (7.1, -29.1), (5.2, -27.2), (-5.2, -27.2), (-7.1, -29.1)]).close().extrude(5.6).edges(cq.selectors.ParallelDirSelector(cq.Vector(C, 0, S))).edges(cq.selectors.BoxSelector((-99, -99, F(0, 30)[1]-2), (99, 99, 99))).fillet(1.0)                         # raised guide, an upside-down U
    inner = cq.Workplane(plz(-3.3)).polyline([(-5.75, -32), (5.75, -32), (5.75, -30.2), (4.4, -28.85), (-4.4, -28.85), (-5.75, -30.2)]).close().extrude(7)
    b = b.union(guide.cut(inner))
    comb = bx(-6.95, 6.95, 33.1, 36.4, -3.3, 0)
    for i in range(6): comb = comb.cut(bx((i-2.5)*1.98-.55, (i-2.5)*1.98+.55, 34.2, 36.6, -1.4, .1))         # six slots between the contact ribs
    b = b.union(comb)
    for y in (-5.75, 5.75): b = b.cut(cyl(y*.98, 37.45, -3.9, -2, 1.0))
    return b.cut(cyl(0, 30.9, -5, 0, 1.5)).cut(cyl(0, 54.3, -5, 0, 1.5))
def contact_screws():
    r = cq.Workplane("XY")
    for v, w in ((30.9, -2.5), (54.3, -3.3)): r = r.add(phillips(cyl(0, v, w, w+.9, 3.4).union(cyl(0, v, -8.4, w, 1.5)), 0, v, w+.9, 3.4))
    return r
def side_cover():
    b = wv(COVER, COVER_R, 6.5, 7.5)
    for w, v in COVER_PINS: b = b.cut(cq.Workplane("XZ", origin=(0, 7.6, 0)).center(*F(w, v)).circle(1.0).extrude(.5))
    for w, v in COVER_SCREWS: b = b.cut(cq.Workplane("XZ", origin=(0, 7.6, 0)).center(*F(w, v)).circle(1.5).extrude(.7)).cut(cq.Workplane("XZ", origin=(0, 7.6, 0)).center(*F(w, v)).circle(.7).extrude(2))
    return b
def cover_screws():
    r = cq.Workplane("XY")
    for w, v in COVER_SCREWS:
        x, z = F(w, v); q = cq.Workplane("XZ", origin=(0, 7.5, 0)).center(x, z).circle(1.45).extrude(.6).union(cq.Workplane("XZ", origin=(0, 7.0, 0)).center(x, z).circle(.7).extrude(5))
        for k in (0, 90): q = q.cut(cq.Workplane("XZ", origin=(0, 7.6, 0)).center(x, z).transformed(rotate=(0, 0, 15+k)).rect(1.9, .4).extrude(.5))
        r = r.add(q)
    return r

CABLE_V, CABLE_Y, CABLE_D = 47.1, 11.3, 4.5
def rev(pts, y=CABLE_Y):
    """solid of revolution about the cable axis; pts = [(w, radius), ...] from front to back"""
    x, z = F(0, CABLE_V); pl = cq.Plane(origin=(x, y, z), xDir=(C, 0, S), normal=(S, 0, -C))
    return cq.Workplane(pl).polyline([(pts[0][0], 0)]+list(pts)+[(pts[-1][0], 0)]).close().revolve(360, (0, 0, 0), (1, 0, 0))
def ring(w0, w1, r0, r1): return rev([(w1, r1), (w0, r1)]).cut(rev([(w1+1, r0), (w0-1, r0)]))
def cable():
    """strain relief + cable; leaves the frame in its middle plane, then jogs sideways to run along the frame"""
    b = rev([(-16.5, 2.4), (-19.95, 2.4), (-19.95, 3.12), (-24.3, 2.9)], 0)
    for w in (-20.6, -21.7, -22.8):
        for s in (1, -1): b = b.cut(cq.Workplane(plz(w-.55)).center(0, -CABLE_V+s*2.6).rect(5, 1.5).extrude(.55).cut(cq.Workplane(plz(w-.55)).center(0, -CABLE_V).circle(2.3).extrude(.55)))
    x0, z0 = F(0, CABLE_V); pl = cq.Plane(origin=(x0, 0, z0), xDir=(0, 1, 0), normal=(S, 0, -C))              # local x = y, local y = -+ w
    sg = 1 if pl.toWorldCoords((0, 1, 0)).x > x0 else -1; R = CABLE_D/2+.05; q = math.sqrt(.5); w1, w2 = -29.35+R, -29.35
    P = lambda y, w: (y, sg*w)
    path = (cq.Workplane(pl).moveTo(*P(0, -24.0)).lineTo(*P(0, w1)).threePointArc(P(R-R*q, w1-R*q), P(R, w2)).lineTo(*P(CABLE_Y-R, w2)).threePointArc(P(CABLE_Y-R+R*q, w2-R+R*q), P(CABLE_Y, w2-R)).lineTo(*P(CABLE_Y, -131.2)))
    c = cq.Workplane(plz(-24.0)).center(0, -CABLE_V).circle(CABLE_D/2).sweep(path)
    return b.union(c)
def plug_body():
    b = rev([(-131.2, 3.85), (-141.9, 4.3), (-143.8, 4.72), (-157.4, 4.75), (-157.7, 4.45), (-157.7, 3.1), (-159.0, 3.1)])
    for w in (-155.5, -153.2, -151.0, -148.8, -146.6): b = b.cut(ring(w-.45, w+.45, 4.35, 6))                  # grip grooves
    x, z = F(0, CABLE_V)
    for w in (-133.1, -135.6, -138.1):                                                                        # windows in the bend relief
        g = ring(w-.75, w+.75, 3.3, 6); d = cq.Workplane(plz(w-1)).center(CABLE_Y, -CABLE_V); b = b.cut(g.cut(d.rect(.9, 12).extrude(2)).cut(d.rect(12, .9).extrude(2)))
    return b
def plug_nut():
    b = cq.Workplane(plz(-160.7)).center(CABLE_Y, -CABLE_V).polygon(6, 10.2).extrude(2.0).intersect(rev([(-158.6, 4.75), (-160.8, 4.75)])).union(rev([(-160.7, 4.8), (-161.0, 5.1), (-163.6, 5.1), (-163.9, 4.8)]))
    k = cq.Workplane(plz(-164.0)).center(CABLE_Y, -CABLE_V).polarArray(5.1, 0, 360, 36).circle(.18).extrude(3.4)       # knurl
    b = b.cut(k).cut(rev([(-158, 3.1), (-164.5, 3.1)]))
    return b
def plug_shell():
    """M8 x 1 male thread (ridges, not a helix)"""
    p = [(-159.0, 3.1), (-163.9, 3.1), (-163.9, 3.45)]; w = -164.0
    for i in range(5): p += [(w-.15, 3.45), (w-.45, 4.0), (w-.6, 4.0), (w-.9, 3.45)]; w -= 1.0
    return rev(p+[(-170.1, 3.45), (-170.4, 3.2)]).cut(rev([(-165.4, 2.75), (-171, 2.75)]))
def plug_pins():
    r = cq.Workplane("XY")
    for i in range(5):
        a = math.radians(90+72*i); r = r.add(cq.Workplane(plz(-169.6)).center(CABLE_Y+1.6*math.cos(a), -CABLE_V+1.6*math.sin(a)).circle(.4).extrude(4.2))      # [E] pin layout
    return r
def lock_screw():
    return cq.Workplane("XY", origin=(SCREW_X, 0, 88.9)).circle(3.5).extrude(4.0).faces(">Z").workplane().polygon(6, 3.46).cutBlind(-2.0).union(cq.Workplane("XY", origin=(SCREW_X, 0, 88.9)).circle(1.6).extrude(-10.0))

def frame_parts(with_cable=True):
    o = [("rear_brace", brace(), "alu"), ("brace_screws", brace_screws(True), "steel")]
    P = dict(side_frame=(side_frame(), 'alu'), contact_block=(contact_module(), 'pcb'), contact_screw=(contact_screws(), 'steel'), side_cover=(side_cover(), 'plastic'), cover_screw=(cover_screws(), 'steel'), lock_screw_M4x10=(lock_screw(), 'steel'))
    if with_cable: P.update(cable=(cable(), 'rubber'), plug_body=(plug_body(), 'rubber'), plug_nut=(plug_nut(), 'nickel'), plug_shell_M8=(plug_shell(), 'nickel'), plug_pin=(plug_pins(), 'gold'))
    for s, n in ((1, "right"), (-1, "left")):
        for k, (b, c) in P.items(): o.append((k+'_'+n, b.translate((0, s*U0, 0)), c))
    return o
MOD_LOC = cq.Location(cq.Plane(origin=(P0[0]+62.5*S, 0, P0[1]-62.5*C), xDir=(0, 1, 0), normal=(C, 0, S)))

