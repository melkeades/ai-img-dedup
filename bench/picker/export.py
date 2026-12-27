"""The trained networks as one file for the app: python bench/picker/export.py NAME,NAME SURE LIKELY OUT.npz"""
import math, sys; import numpy as np, torch
names, sure, likely, out = sys.argv[1].split(","), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
lo = lambda p: math.log(p / (1 - p)); slope = (lo(.85) - lo(.4)) / (sure - likely); middle = sure - lo(.85) / slope  # the app's own limits: .85 is Sure, .4 is Likely
np.savez(out, nets=len(names), slope=slope, middle=middle, **{f"{n}_{k}": v.cpu().numpy() for n, m in enumerate(names) for k, v in torch.load(f"G:/ai-img-dedup-models/picker/{m}.pt", map_location="cpu").items()}); print(out, "slope", round(slope, 2), "middle", round(middle, 2))
