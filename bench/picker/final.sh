#!/bin/bash
# The final test on both cards:  bash bench/picker/final.sh NAME,NAME
export CUDA_DEVICE_ORDER=PCI_BUS_ID OMP_NUM_THREADS=2; PY=.venv/Scripts/python; P=/g/ai-img-dedup-models/picker; run(){ CUDA_VISIBLE_DEVICES=$1 $PY bench/picker/final.py run $N $2 $3 $4; }; N=$1
run 0 0 1 limits & run 1 0 1 limits-camera & wait; run 0 0 2 test & run 1 1 2 test & wait; run 0 0 2 test-camera & run 1 1 2 test-camera & wait
$PY bench/picker/final.py score $N test > $P/final.txt 2>&1; $PY bench/picker/final.py score $N test-camera > $P/final-camera.txt 2>&1; echo done
