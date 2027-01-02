#!/bin/bash
# again.sh MODELS_DIR look ... : hair line, sizes and strands of some looks again, after a change in hairline.py or grow.py. Needs what run.sh left in made/.
set -e; M=$(realpath "$1"); cd "$(dirname "$0")"; shift; P=/tmp/claude-0/s/677024716647/scratchpad/venv/bin/python
[ -z "$1" ] || printf '%s\n' "$@" | OMP_NUM_THREADS=1 xargs -P3 -n1 nice $P hairline.py made/mesh made/big made/hair
[ -z "$1" ] || $P relief.py made/big made/hair "$@"
$P sizes.py made/big made/hair made/ordinary made/near; $P put.py made/ordinary $M/people_*.glb $M/student_*.glb; PICS=$PWD/made/hair NODUMP=1 ../hair/build.sh $M; cp made/near/*.webp $M/../faces/
