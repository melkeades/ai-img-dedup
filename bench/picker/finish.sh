#!/bin/bash
# The camera-like test pictures while the networks train, then the final test:  FAST=folder bash bench/picker/finish.sh
export CUDA_DEVICE_ORDER=PCI_BUS_ID OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 PHOTOS="$FAST/photos"; W=G:/ai-img-dedup-models/datasets; L=/g/ai-img-dedup-models/datasets/log; P=/g/ai-img-dedup-models/picker; PY=.venv/Scripts/python; N=v2-0,v2-1
until grep -q "loaded" $P/v2-1.log 2>/dev/null; do sleep 5; done
for i in 0 1; do CUDA_VISIBLE_DEVICES=0 $PY -u bench/picker/dataset.py make "$FAST/test-camera" $i 2 $W/test-camera.json test > $L/test-camera-$i.log 2>&1 & done; wait; $PY bench/picker/dataset.py check "$FAST/test-camera" test | head -1; mkdir -p /g/ai-img-dedup-models/datasets/test-camera; cp "$FAST/test-camera/"* /g/ai-img-dedup-models/datasets/test-camera/
until grep -q "^18000 " $P/v2-0.log && grep -q "^18000 " $P/v2-1.log; do grep -q Error $P/v2-*.log && { tail -5 $P/v2-*.log; exit 1; }; sleep 5; done; sleep 10
run(){ CUDA_VISIBLE_DEVICES=$1 $PY bench/picker/final.py run $N $2 $3 $4; }
run 0 0 1 limits & run 1 0 1 limits-camera & wait; run 0 0 2 test & run 1 1 2 test & wait; run 0 0 2 test-camera & run 1 1 2 test-camera & wait
$PY bench/picker/final.py score $N test > $P/final.txt 2>&1; $PY bench/picker/final.py score $N test-camera > $P/final-camera.txt 2>&1; cat $P/final.txt; echo; echo; cat $P/final-camera.txt
