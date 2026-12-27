#!/bin/bash
# After the two trainings: the final test, then short trainings with one kind of damage left out
export CUDA_DEVICE_ORDER=PCI_BUS_ID OMP_NUM_THREADS=4; P=/g/ai-img-dedup-models/picker; PY=.venv/Scripts/python
until grep -q "^30000 " $P/full-0.log && grep -q "^30000 " $P/full-1.log; do grep -q -E "Error|FAILED" $P/full-*.log && { tail -5 $P/full-*.log; exit 1; }; sleep 5; done; sleep 8
CUDA_VISIBLE_DEVICES=0 $PY bench/picker/final.py run full-0,full-1 0 1 limits
CUDA_VISIBLE_DEVICES=0 $PY bench/picker/final.py run full-0,full-1 0 2 & CUDA_VISIBLE_DEVICES=1 $PY bench/picker/final.py run full-0,full-1 1 2 & wait
$PY bench/picker/final.py score full-0,full-1 > $P/final.txt 2>&1; cat $P/final.txt
