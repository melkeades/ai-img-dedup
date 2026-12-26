"""Score the test half with Q-ReAlign Mini (2026), a model that judges one image at a time. python bench/qrealign.py"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
os.environ["HF_HUB_CACHE"] = "G:/ai-img-dedup-models/hub"; os.environ["HF_HUB_OFFLINE"] = "1"
import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor
D = Path(__file__).parent; sys.path.insert(0, str(D.parent)); from vision import load
C = "q-future/Q-ReAlign-Mini-0.8B"; pr = AutoProcessor.from_pretrained(C); pr.tokenizer.padding_side = "left"; m = AutoModelForImageTextToText.from_pretrained(C, dtype=torch.bfloat16).cuda().eval()
ids = [pr.tokenizer(" " + w, add_special_tokens=False).input_ids[0] for w in ("excellent", "good", "fair", "poor", "bad")]; w = torch.tensor([1, .75, .5, .25, 0]).cuda()
text = pr.apply_chat_template([{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": "How would you rate the quality of this image?"}]}], add_generation_prompt=True) + "The quality of the image is"
fs = [r["file"] for r in map(json.loads, open(D / "data/labels.jsonl")) if r["split"] == "test" and "ai_of" not in r]; out = {}; t = time.time()
with ThreadPoolExecutor(8) as th, torch.inference_mode():
    q = th.map(lambda f: Image.fromarray(load(D / "data" / f, 1280)), fs)
    for n in range(0, len(fs), 4):
        ims = [next(q) for _ in fs[n:n + 4]]; x = pr(text=[text] * len(ims), images=ims, return_tensors="pt", padding=True).to("cuda", torch.bfloat16)
        for f, s in zip(fs[n:n + 4], (m(**x).logits[:, -1, ids].float().softmax(-1) @ w.float()).tolist()): out[f] = s
        if n % 400 == 0: print(n, round(time.time() - t), flush=True)
json.dump(out, open(D / "results/raw/qrealign.json", "w")); print(len(out), "in", round(time.time() - t), "s")
