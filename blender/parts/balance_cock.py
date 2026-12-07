"""Balance cock: rhodium cock (z -4.0..-3.5) with its foot block standing on the plate
(z -1.0) inside keepOut.balanceCockFoot, waisted arm to the balance axis, anglage,
Incabloc-style shock setting over the staff (steel bloc, ruby hole jewel, ruby cap jewel,
gold lyre spring), regulator index with curb pins, stud carrier with the hairspring stud,
blued cock screw.  Static, movement frame."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from watchlib import *
import _escapement_common as EC

reset()
Z0, Z1 = EC.Z_COCK                     # -4.0, -3.5
kf = SPEC["keepOut"]["balanceCockFoot"]
CF, RF = tuple(kf["center"]), 2.0
B = EC.B_XY
RE = 1.25
th = math.degrees(math.atan2(B[1] - CF[1], B[0] - CF[0]))      # foot -> balance


def P(c, r, a):
    return (c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)))


def bez(p0, p1, p2, n=14):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            for t in (i / n for i in range(n + 1))]


def side(p0, p1, inward):
    m = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    ax = (math.cos(math.radians(th)), math.sin(math.radians(th)))
    nrm = (-ax[1], ax[0])
    s = 1 if (m[0] - CF[0]) * nrm[0] + (m[1] - CF[1]) * nrm[1] > 0 else -1
    return bez(p0, (m[0] - s * nrm[0] * inward, m[1] - s * nrm[1] * inward), p1)


out = [P(B, RE, th - 100 + 200 * i / 40) for i in range(41)]                       # end, round the front
out += side(P(B, RE, th + 100), P(CF, RF, th + 78), 0.55)[1:-1]
out += [P(CF, RF, th + 78 + (360 - 156) * i / 60) for i in range(61)]                # foot, round the back
out += side(P(CF, RF, th - 78), P(B, RE, th - 100), 0.55)[1:-1]
cock = extrude("cock", out, Z0, Z1, chamfer=0.0, slot="rhodium")
boolean(cock, cylinder("bore", 0.62, Z0 - 0.1, Z1 + 0.1, cx=B[0], cy=B[1], seg=64, chamfer=0))
boolean(cock, cylinder("cb", 0.53, Z0 - 0.1, Z0 + 0.10, cx=CF[0], cy=CF[1], seg=48, chamfer=0))
bevel(cock, width=0.12, segments=1, angle=40)
foot = extrude("foot", circle(1.88, 96, CF[0], CF[1]), -3.52, -1.0, chamfer=0.03, slot="rhodium")
objs = [cock, foot]
objs += EC.bl_screw("cock_screw", CF, Z0 - 0.12, 0.50, 0.22, slot="blued_steel", slot_angle=th + 30, shank_len=0.6, shank_r=0.24)


def at_b(obj):
    obj.location.x += B[0]
    obj.location.y += B[1]
    return apply(obj)


# --- shock setting (Incabloc style)
objs.append(at_b(tube("bloc", 0.30, 0.62, Z1 - 0.24, Z1, slot="steel_polished", chamfer=0.02)))      # z -3.74..-3.50
objs.append(at_b(lathe("hole_jewel", [(0.052, -3.66), (0.30, -3.66), (0.30, -3.52), (0.10, -3.52), (0.052, -3.55)], seg=48, slot="ruby")))
objs.append(at_b(lathe("cap_jewel", [(0, -3.745), (0.25, -3.745), (0.27, -3.735), (0.27, -3.67), (0, -3.67)], seg=48, slot="ruby")))
lyre_ring = [P((0, 0), 0.51, 35 + 290 * i / 40) for i in range(41)] + [P((0, 0), 0.42, 325 - 290 * i / 40) for i in range(41)]
lyre = extrude("lyre", transform2d(lyre_ring, rot=math.radians(th + 180)), -3.787, -3.747, chamfer=0.006, slot="gold")
for a in (35, -35, 180):
    ang = th + 180 + a
    tab = extrude("tab", transform2d([(0.17, -0.05), (0.47, -0.065), (0.47, 0.065), (0.17, 0.05)], rot=math.radians(ang)),
                  -3.784, -3.750, chamfer=0.005, slot="gold")
    boolean(lyre, tab, op="UNION")
objs.append(at_b(lyre))

# --- regulator index: ring round the setting, long tail along the cock arm, short arm with curb pins
ZI0, ZI1 = Z0 - 0.15, Z0 - 0.075          # index: on top of the stud carrier
ZC0, ZC1 = Z0 - 0.075, Z0 + 0.005          # stud carrier: on the cock face
hs = EC.HAIRSPRING
stud_a = hs["studAngleDeg"]
curb_a = stud_a - 12.0
idx = tube("index", 0.66, 0.90, ZI0, ZI1, slot="steel_polished", chamfer=0.015, seg=72)
tail = extrude("tail", transform2d([(0.8, -0.17), (4.0, -0.035), (4.08, 0.0), (4.0, 0.035), (0.8, 0.17)], rot=math.radians(curb_a + 180)),
               ZI0, ZI1, chamfer=0.015, slot="steel_polished")
boolean(idx, tail, op="UNION")
short = extrude("short", transform2d([(0.8, -0.16), (hs["outerRadius"] + 0.12, -0.13), (hs["outerRadius"] + 0.2, 0.0),
                                      (hs["outerRadius"] + 0.12, 0.13), (0.8, 0.16)], rot=math.radians(curb_a)),
                ZI0, ZI1, chamfer=0.015, slot="steel_polished")
boolean(idx, short, op="UNION")
objs.append(at_b(idx))
for dr in (-0.055, 0.055):
    c = P((0, 0), hs["outerRadius"] + dr, curb_a)
    objs.append(at_b(cylinder("curb", 0.03, -3.40, ZI0 + 0.02, cx=c[0], cy=c[1], slot="steel_polished", chamfer=0.008, seg=16)))

# --- stud carrier (outer ring) with the stud hanging to the hairspring plane
car = tube("carrier", 0.93, 1.16, ZC0, ZC1, slot="steel_polished", chamfer=0.015, seg=72)
arm = extrude("carm", transform2d([(1.0, -0.22), (hs["outerRadius"] + 0.30, -0.2), (hs["outerRadius"] + 0.42, 0.0),
                                   (hs["outerRadius"] + 0.30, 0.2), (1.0, 0.22)], rot=math.radians(stud_a)),
              ZC0, ZC1, chamfer=0.015, slot="steel_polished")
boolean(car, arm, op="UNION")
objs.append(at_b(car))
sc = P((0, 0), hs["outerRadius"] + 0.15, stud_a)
stud = extrude("stud", transform2d([(-0.14, -0.12), (0.14, -0.12), (0.14, 0.12), (-0.14, 0.12)], rot=math.radians(stud_a), dx=sc[0], dy=sc[1]),
               EC.Z_HAIRSPRING[0] - 0.02, Z0, chamfer=0.02, slot="steel_polished")
objs.append(at_b(stud))
sp = P(B, hs["outerRadius"] + 0.15, stud_a)
objs += EC.bl_screw("stud_screw", sp, ZC0 - 0.08, 0.13, 0.1, slot="blued_steel", slot_angle=stud_a)

meta = {"footCenter": list(CF), "footRadius": RF, "footPillarRadius": 1.88, "footZ": [-3.52, -1.0],
        "screwXY": list(CF), "screwHeadR": 0.5, "zTopIncludingRegulator": round(ZI0, 3),
        "armOutline": [[round(x, 3), round(y, 3)] for x, y in out[::6]],
        "studXY": [round(v, 4) for v in sp], "studAngleDeg": stud_a, "curbPinsAngleDeg": curb_a}
export_part("balance_cock", objs, meta=meta)
review("balance_cock", views=("three_quarter_back", "bottom"), size=900)
fr = EC.bl_frame((B[0] - 1.3, B[1] - 1.3, -4.2), (B[0] + 1.3, B[1] + 1.3, -3.4))
review("balance_cock_setting", target=[fr], views=((0.5, -0.6, -1.0),), size=800)
