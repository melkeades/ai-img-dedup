#!/bin/bash
# Camera-like sets, written to the SSD first (FAST), then the two trainings carry on with them:  FAST=folder bash bench/picker/camera.sh
export CUDA_DEVICE_ORDER=PCI_BUS_ID OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; W=G:/ai-img-dedup-models/datasets; L=/g/ai-img-dedup-models/datasets/log; P=/g/ai-img-dedup-models/picker; PY=.venv/Scripts/python; s=$(date +%s); say(){ echo "$1 $(( $(date +%s)-s )) s"; }
on(){ CUDA_VISIBLE_DEVICES=$1 $PY -u bench/picker/dataset.py make "$FAST/$2" $3 $4 $W/$2.json $5 > $L/$2-$3.log 2>&1 || echo "FAILED $2 $3"; }
export PHOTOS="$FAST/photos"; python -I - "$PHOTOS" <<'P'
import sys, zipfile
from pathlib import Path
o = Path(sys.argv[1]); o.mkdir(parents=True, exist_ok=True); R = Path("G:/ai-img-dedup-models/datasets")
for z in ("div2k/DIV2K_valid_HR.zip", "div2k/DIV2K_train_HR.zip", "flickr2k/Flickr2K.zip"):
    with zipfile.ZipFile(R / z) as f:
        for i in sorted(f.infolist(), key=lambda i: i.header_offset):
            n = i.filename.replace("\\", "/").rsplit("/", 1)[-1]
            if n.lower().endswith(".png") and not n.startswith("._") and not ((o / n).is_file() and (o / n).stat().st_size == i.file_size): (o / n).write_bytes(f.read(i))
print(len(list(o.iterdir())), "photos on the SSD")
P
say unpacked
on 0 train-camera 0 3 & on 1 train-camera 1 3 & on 0 train-camera 2 3 & on 1 limits-camera 0 1 & wait; say "train and limits made"
$PY bench/picker/dataset.py check "$FAST/train-camera" | head -1 || exit 1; $PY bench/picker/dataset.py check "$FAST/limits-camera" | head -1 || exit 1; for k in train-camera limits-camera; do mkdir -p /g/ai-img-dedup-models/datasets/$k; cp "$FAST/$k/"* /g/ai-img-dedup-models/datasets/$k/; done; say copied
OMP_NUM_THREADS=4 CUDA_VISIBLE_DEVICES=0 $PY -u bench/picker/train.py v2-0 10 18000 from=full-0 > $P/v2-0.log 2>&1 &
until grep -q -E "loaded|Error" $P/v2-0.log 2>/dev/null; do sleep 2; done; OMP_NUM_THREADS=4 CUDA_VISIBLE_DEVICES=1 $PY -u bench/picker/train.py v2-1 11 18000 from=full-1 > $P/v2-1.log 2>&1 & wait; tail -qn1 $P/v2-*.log; say trained
