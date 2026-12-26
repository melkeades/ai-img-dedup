"""Turn every test image into a vector with one model. python bench/embed.py <model> [all8]
all8: also the 7 turned and mirrored versions of each image. Writes results/raw/<model>[_all8].npz"""
import json, os, sys, time, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
os.environ.setdefault("HF_HUB_CACHE", "G:/ai-img-dedup-models/hub"); os.environ["HF_HUB_OFFLINE"] = "1"
import cv2, numpy as np, torch
import torch.nn.functional as F
from PIL import Image
D = Path(__file__).parent / "data"; HUB = Path("G:/ai-img-dedup-models/hub")
snap = lambda repo, hub=HUB: str(next((hub / ("models--" + repo.replace("/", "--")) / "snapshots").iterdir()))
name = sys.argv[1]; all8 = "all8" in sys.argv; torch.set_grad_enabled(False); torch.backends.cuda.matmul.allow_tf32 = True

def turned(a, k): a = np.rot90(a, k % 4); return np.ascontiguousarray(a[:, ::-1] if k >= 4 else a)

def timm_model(repo, size, pool):
    import timm
    m = timm.create_model("hf-hub:" + repo, pretrained=True, num_classes=0, img_size=size).cuda().eval().to(torch.bfloat16)
    c = m.pretrained_cfg; mean, std = (torch.tensor(c[k]).view(1, 3, 1, 1).cuda() for k in ("mean", "std"))
    def prep(a): return cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA)
    def run(batch):
        x = torch.from_numpy(np.stack(batch)).cuda().permute(0, 3, 1, 2).float() / 255
        f = m.forward_features(((x - mean) / std).to(torch.bfloat16))
        if pool == "head": return {"": m.forward_head(f, pre_logits=True).float()}
        n = m.num_prefix_tokens; cls, p = f[:, 0].float(), f[:, n:].float()
        gem = p.clamp(min=1e-6).pow(3).mean(1).pow(1 / 3)
        return {"cls": cls, "mean": p.mean(1), "gem": gem, "cls+mean": torch.cat([F.normalize(cls, dim=1), F.normalize(p.mean(1), dim=1)], 1)}
    return prep, run, 64

def st_model(path, side, **kw):
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(path, device="cuda", model_kwargs={"dtype": torch.bfloat16}, **kw)
    def prep(a):
        k = (side * side / (a.shape[0] * a.shape[1])) ** .5
        return Image.fromarray(cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else a)
    ready = lambda b: {k: v.cuda() if torch.is_tensor(v) else v for k, v in m.preprocess(b).items()}  # the model's own preparation, one thread
    def run(b):
        with torch.autocast("cuda", enabled=False): return {"": m(b)["sentence_embedding"].float()}
    run.ready = ready
    return prep, run, 16

def siglip2():
    from transformers import AutoModel
    m = AutoModel.from_pretrained(snap("google/siglip2-so400m-patch14-384"), dtype=torch.bfloat16).vision_model.cuda().eval()
    def run(b):
        x = torch.from_numpy(np.stack(b)).cuda().permute(0, 3, 1, 2).float() / 127.5 - 1
        return {"": m(pixel_values=x.to(torch.bfloat16)).pooler_output.float()}
    return lambda a: cv2.resize(a, (384, 384), interpolation=cv2.INTER_AREA), run, 64

MODELS = {
    "dinov3_l_256": lambda: timm_model("timm/vit_large_patch16_dinov3.lvd1689m", 256, "tokens"),
    "dinov3_l_448": lambda: timm_model("timm/vit_large_patch16_dinov3.lvd1689m", 448, "tokens"),
    "pe_core_l": lambda: timm_model("timm/vit_pe_core_large_patch14_336.fb", 336, "head"),
    "siglip2": siglip2,
    "gemma2": lambda: st_model(snap("google/embeddinggemma-2", Path("D:/huggingface/hub")), 768, config_kwargs={"audio_config": None}),
    "qwen3vl_2b": lambda: st_model(snap("Qwen/Qwen3-VL-Embedding-2B"), 512),
    "qwen3vl_8b": lambda: st_model(snap("Qwen/Qwen3-VL-Embedding-8B"), 512),
}

if __name__ == "__main__":
    rows = [json.loads(l) for l in open(D / "labels.jsonl")]
    if "quick" in sys.argv: rows = rows[:200]
    if "third" in sys.argv: rows = [r for r in rows if zlib.crc32(r["picture"].split("#")[0].encode()) % 3 == 0]  # for the slow models; score.py scores the others on the same third
    read = lambda r: cv2.imread(str(D / "thumbs" / (r["file"].replace("/", "__") + ".jpg")))[..., ::-1]
    prep, run, bs = MODELS[name]()
    ks = range(8) if all8 else [0]; out = {}; pool = ThreadPoolExecutor(12); gpu = n = 0
    def job(r): a = read(r); return [prep(turned(a, k)) for k in ks]
    ready = getattr(run, "ready", lambda b: b); run(ready([prep(np.zeros((512, 512, 3), np.uint8))] * bs))  # warm up
    t0 = time.time(); step = max(1, bs // len(ks)) * 4
    for i in range(0, len(rows), step):
        x = [v for g in pool.map(job, rows[i:i + step]) for v in g]
        for j in range(0, len(x), bs):
            q = ready(x[j:j + bs]); torch.cuda.synchronize(); t = time.time(); y = run(q); torch.cuda.synchronize(); gpu += time.time() - t; n += len(x[j:j + bs])
            for k, v in y.items(): out.setdefault(k, []).append(F.normalize(v, dim=1).half().cpu().numpy())
    out = {k or "v": np.concatenate(v).reshape(len(rows), len(ks), -1) for k, v in out.items()}
    info = dict(model=name, images=n, gpu_ms=round(gpu / n * 1000, 2), dims={k: v.shape[-1] for k, v in out.items()}, vram_gb=round(torch.cuda.max_memory_allocated() / 2**30, 1),
                gpu=torch.cuda.get_device_name(0), total_s=round(time.time() - t0, 1), nan=bool(any(np.isnan(v).any() for v in out.values())))
    print(json.dumps(info), flush=True)
    if "quick" not in sys.argv:
        R = Path(__file__).parent / "results" / "raw"; R.mkdir(parents=True, exist_ok=True)
        np.savez(R / f"{name}{'_all8' if all8 else ''}.npz", info=json.dumps(info), files=np.array([r["file"] for r in rows]), **out)
