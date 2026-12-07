"""Third wheel: 8-leaf pinion driven by the centre wheel, 60-tooth wheel driving the fourth pinion."""
from watchlib import *
reset()
G = SPEC["gears"]
w, p = G["thirdWheel"], G["thirdPinion"]
rp = w["z"] * w["m"] / 2
wheel = gear("wheel", w["z"], w["m"], *w["zRange"], bore=0.2, slot="brass",
             windows=dict(r_in=0.85, r_out=rp - 0.75, n=5, spoke=0.42, corner=0.22))
pin = gear("pinion", p["z"], p["m"], *p["zRange"], pinion=True, slot="steel_polished", chamfer=0.02)
arbor = lathe("arbor", [(0, -3.42), (0.07, -3.42), (0.07, -3.25), (0.2, -3.2), (0.2, -2.3), (0.34, -2.3), (0.34, -2.1),
                        (0.2, -2.1), (0.2, -1.2), (0.07, -1.15), (0.07, -0.95), (0, -0.95)], seg=32, slot="steel_polished", chamfer=0.015)
export_part("third_wheel", [wheel, pin, arbor])
review("third_wheel", views=("three_quarter_back", "bottom"), size=800)
