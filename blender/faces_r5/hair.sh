#!/bin/bash
# hair.sh DUMP PICTURES MODELS_DIR : hair.glb for the heads in DUMP with the hair painted in PICTURES
set -e; export DUMP=$(realpath "$1") PICS=$(realpath "$2"); O=$(realpath "$3")/hair.glb; cd "$(dirname "$0")/hair"; P=/tmp/claude-0/s/677024716647/scratchpad/venv/bin/python
$P strands.py > /dev/null; mkdir -p made/raw out
printf '%s\n' "f1 f2 f3 f4 f5 f6 f7 f8" "f9 f10 f11 f12 m1 m2 m3 m4" "m5 m6 m7 m8 m9 m10 m11 m12" | OMP_NUM_THREADS=1 xargs -P3 -I{} sh -c "nice $P grow.py {}"
$P raw.py; node pack.mjs "$O"
