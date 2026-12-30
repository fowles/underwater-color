# SPDX-License-Identifier: MIT
"""Cache raw DICAM input/output pairs at the working size. DICAM's own output,
never dicam.transfer(): photo -> work_input (longest side 1024) -> network."""
import random, sys, time
from pathlib import Path
import numpy as np, torch
from underwater_color import dicam
from underwater_color._imageio import open_image

photos, cache = Path(sys.argv[1]), Path(sys.argv[2]); per_dive = int(sys.argv[3])
rng = random.Random(0)
todo = []
for d in sorted(p for p in photos.iterdir() if p.is_dir()):
    keep = []
    for f in sorted(d.glob("*.webp")):
        if "." in f.stem: continue                       # a file-backed correction
        s = f.with_suffix(".yaml")
        if s.exists() and "\nculled: true" in "\n" + s.read_text(): continue
        keep.append(f)
    todo += rng.sample(keep, min(per_dive, len(keep)))
print(len(todo), "photos", flush=True)
net = dicam._get_model(); dev = next(net.parameters()).device; print(dev)
t0 = time.time()
for i, f in enumerate(todo):
    out = cache / f"{f.parent.name}__{f.stem}.npz"
    if out.exists(): continue
    x = dicam.work_input(np.asarray(open_image(f).convert("RGB")))
    with torch.no_grad():
        y = net(torch.from_numpy(x).permute(2,0,1)[None].to(dev)).clamp(0,1)[0].permute(1,2,0).cpu().numpy()
    extra = {}
    dp = list(f.parent.glob(f.stem + ".dive-plus.*"))
    if dp:
        import cv2
        a = np.asarray(open_image(dp[0]).convert("RGB"))
        if abs(a.shape[0]/a.shape[1] - x.shape[0]/x.shape[1]) < .01:
            extra["diveplus"] = cv2.resize(a, (x.shape[1], x.shape[0]), interpolation=cv2.INTER_AREA)
    np.savez(out, x=np.rint(x*255).astype(np.uint8), y=np.rint(y*255).astype(np.uint8), **extra)
    if i % 25 == 0: print(i, round(time.time()-t0), "s", flush=True)
print("done", round(time.time()-t0))
