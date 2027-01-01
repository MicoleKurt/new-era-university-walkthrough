#!/bin/bash
# heads.sh DUMP OUT : shape.py for all looks, three at a time
cd "$(dirname "$0")"; P=/tmp/claude-0/s/677024716647/scratchpad/venv/bin/python
printf '%s\n' f1,f2,f3,f4 f5,f6,f7,f8 f9,f10,f11,f12 m2,m3,m4,m1 m5,m6,m7,m8 m9,m10,m11,m12 | OMP_NUM_THREADS=1 xargs -P${PROCS:-3} -I{} nice $P shape.py "$1" "$2" {}
