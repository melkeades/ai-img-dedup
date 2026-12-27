#!/bin/bash
# Short trainings with one kind of damage left out, two on each card
export CUDA_DEVICE_ORDER=PCI_BUS_ID OMP_NUM_THREADS=4; P=/g/ai-img-dedup-models/picker; PY=.venv/Scripts/python
until [ -s $P/final.txt ]; do sleep 5; done
one(){ for k in $2; do CUDA_VISIBLE_DEVICES=$1 $PY -u bench/picker/train.py no-$k 0 6000 without=$k > $P/no-$k.log 2>&1 && CUDA_VISIBLE_DEVICES=$1 $PY bench/picker/final.py run no-$k 0 1 limits && CUDA_VISIBLE_DEVICES=$1 $PY bench/picker/final.py run no-$k 0 1 && $PY bench/picker/final.py score no-$k > $P/no-$k.txt 2>&1; done; }
one 0 "noise smooth" & one 1 "sharpen palette" & wait; echo done
