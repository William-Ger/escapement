"""Yoke spring (wind state).  Thin steel blade screwed down at SPRING_S; its tip knob bears down on
the yoke's knob, holding the yoke (and through it the sliding pinion) in the winding position.
In SET the blade is deflected: published as a small rotation about the screw."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _keyless_common import *

reset()
Z0, Z1 = LZ[0] + 0.03, LZ[1] - 0.03
T = SPRING_TIP
circles = spring_circles()
outline = belt(circles, step=0.03)
spring = extrude("yoke_spring_blade", outline, Z0, Z1, chamfer=0.03, slot="steel_polished")

# blued screw: domed slotted head on the bridge side, shank into the plate block
head = lathe("ys_screw", [(0, -2.99), (0.2, -2.985), (0.33, -2.95), (0.40, -2.89), (0.42, -2.82),
                          (0.42, Z0 - 0.005), (0.25, Z0 - 0.005), (0.25, Z1 + 0.02), (0, Z1 + 0.02)],
             seg=48, slot="blued_steel")
head.location.x, head.location.y = SPRING_S
apply(head)
# steel seat pillar under the spring foot, pressed into the mainplate's stud hole
pillar = lathe("ys_pillar", [(0, Z1 + 0.005), (0.40, Z1 + 0.005), (0.40, PLATE_FACE - 0.033), (0.37, PLATE_FACE - 0.003),
                             (STUD_FOOT_R, PLATE_FACE - 0.003), (STUD_FOOT_R, STUD_FOOT_Z + 0.03), (STUD_FOOT_R - 0.03, STUD_FOOT_Z),
                             (0, STUD_FOOT_Z)], seg=48, slot="steel_polished")
pillar.location.x, pillar.location.y = SPRING_S
apply(pillar)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(SPRING_S[0], SPRING_S[1], -3.0))
slot_cut = bpy.context.active_object
slot_cut.scale = (1.0, 0.09, 0.2)
slot_cut.rotation_euler.z = math.radians(35)
apply(slot_cut)
boolean(head, slot_cut)

export_part("yoke_spring", [spring, head, pillar])
log("spring screw", SPRING_S, "tip", T, "set angle", ANG_SPRING, "end gap", SPRING_END_GAP, "min gap", SPRING_MIN_GAP)
review("keyless_yoke_spring", views=("bottom", "three_quarter_back"), size=900, margin=1.05)
