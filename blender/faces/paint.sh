#!/bin/bash
# paint.sh : hairlines and sizes again, from what run.sh left in made/big and made/mesh
set -e; cd "$(dirname "$0")"; P=/tmp/claude-0/s/677024716647/scratchpad/venv/bin/python
printf '%s\n' "m1 m2 m3 m4 m5 m6 m7 m8" "m9 m10 m11 m12 f1 f2 f3 f4" "f5 f6 f7 f8 f9 f10 f11 f12" | OMP_NUM_THREADS=1 xargs -P${PROCS:-3} -I{} sh -c "nice $P hairline.py made/mesh made/big made/hair {}"
$P relief.py made/big made/hair
$P sizes.py made/big made/hair made/ordinary made/near
