#!/bin/bash
# One whole round: pictures, two trainings, the tests.  PICKER_OUT=folder bash bench/picker/round.sh
export CUDA_DEVICE_ORDER=PCI_BUS_ID OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; O=$PICKER_OUT; PY=.venv/Scripts/python; mkdir -p "$O"; s=$(date +%s); say(){ echo "$1 $(( $(date +%s)-s )) s"; }
on(){ local g=$1 l=$2; shift 2; CUDA_VISIBLE_DEVICES=$g $PY -u "$@" > "$O/$l.log" 2>&1 || echo "FAILED $l"; }
on 0 make-a bench/picker/canary.py make train 0 3 & on 1 make-b bench/picker/canary.py make train 1 3 & on 1 make-c bench/picker/canary.py make train 2 3 & on 0 make-d bench/picker/canary.py make test 0 2 & on 0 make-e bench/picker/canary.py make test 1 2 & wait; say pictures
[ $(ls "$O"/*.pkl | wc -l) = 5 ] || exit 1
on 0 train-0 bench/picker/canary.py train 0 & on 1 train-1 bench/picker/canary.py train 1 & wait; say trained
[ -f "$O/canary-1.json" ] && [ -f "$O/canary.json" ] || exit 1
for i in 0 1 2; do on $((i%2)) groups-$i bench/picker/groups.py compare $i 3 & done; on 0 shift bench/picker/shift.py & wait; $PY bench/picker/groups.py score > "$O/groups-score.log" 2>&1; say tested
