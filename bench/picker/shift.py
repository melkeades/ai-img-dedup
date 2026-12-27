"""In the app copies are laid on each other, so one of them is moved by part of a pixel and gets a little softer. Does the pick survive that?
python bench/picker/shift.py [canary.pt ...]"""
import sys, numpy as np, torch, canary as c
from collections import defaultdict
F = torch.nn.functional; dev = "cuda"

def moved(x, dx, dy, zoom=1.):
    """x (n, 3, h, w) redrawn a little off its own grid, like the app does (bicubic)."""
    n, _, h, w = x.shape; m = torch.tensor([[zoom, 0, 2 * dx / w], [0, zoom, 2 * dy / h]], device=x.device, dtype=torch.float32).expand(n, 2, 3)
    return F.grid_sample(x.float(), F.affine_grid(m, x.shape, align_corners=False), mode="bicubic", padding_mode="reflection", align_corners=False).clamp(0, 255)

if __name__ == "__main__":
    te, pe, _ = c.load("test"); nets = []
    for f in sys.argv[1:] or ["canary.pt", "canary-1.pt"]: n = c.network().to(dev).eval(); n.load_state_dict(torch.load(c.OUT / f)); nets.append(n)
    ways = {"lined up exactly": lambda a, b: (a.float(), b.float()), "better copy moved half a pixel": lambda a, b: (moved(a, .5, .5), b.float()), "worse copy moved half a pixel": lambda a, b: (a.float(), moved(b, .5, .5)), "both ways, scores added": None}
    print(f"{'photos / graphics right':38}" + "".join(f"{f'start {i}':>18}" for i in range(len(nets)))); worst = defaultdict(list)
    for name, way in ways.items():
        ok = [defaultdict(list) for _ in nets]
        with torch.no_grad(), torch.autocast(dev, torch.bfloat16):
            for n, a, b, kind, g, what, *_ in pe:
                v = torch.from_numpy(te[n][:, [a, b]]).to(dev).permute(1, 0, 4, 2, 3); x = [way(v[0], v[1])] if way else [(moved(v[0], .5, .5), v[1].float()), (v[0].float(), moved(v[1], -.5, -.5))]
                for o, net in zip(ok, nets): right = sum(net(*y).float().mean().item() for y in x) > 0; o["photo" if kind == "photo" else "graphic"].append(right); worst[name, what].append(right)
        print(f"{name:38}" + "".join(f"{np.mean(o['photo']):>9.1%} /{np.mean(o['graphic']):>6.1%}" for o in ok), flush=True)
    for name in list(ways)[1:2]: print("weakest when the better copy is moved:", ", ".join(f"{w} {np.mean(v):.0%}" for (k, w), v in sorted(worst.items(), key=lambda t: np.mean(t[1])) if k == name and np.mean(v) < .97))
