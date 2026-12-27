#!/bin/bash
# The whole dataset, once the photos are unpacked:  bash bench/picker/make_all.sh
export CUDA_DEVICE_ORDER=PCI_BUS_ID OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; R=/g/ai-img-dedup-models/datasets; W=G:/ai-img-dedup-models/datasets; PY=.venv/Scripts/python; s=$(date +%s); say(){ echo "$1 $(( $(date +%s)-s )) s"; }; mkdir -p $R/log
$PY bench/picker/sources.py || exit 1; say split
on(){ CUDA_VISIBLE_DEVICES=$1 $PY -u bench/picker/dataset.py make $W/$2 $3 $4 $W/$2.json $5 > $R/log/$2-$3.log 2>&1 || echo "FAILED $2 $3"; }
for i in 0 1 2 3; do on $((i%2)) train $i 4 & done; wait; say train
on 0 test 0 3 test & on 1 test 1 3 test & on 0 test 2 3 test & on 1 limits 0 1 & wait; say "test and limits"
$PY bench/picker/dataset.py check $W/train & $PY bench/picker/dataset.py check $W/limits & $PY bench/picker/dataset.py check $W/test test & wait; tail -qn1 $R/log/*.log; say checked
