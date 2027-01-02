#!/bin/bash
# pics.sh DUMP IN OUT [look ...] : hair lines of all heads, three at a time. What does not change is copied.
set -e; mkdir -p "$3"; D=$(realpath "$1") I=$(realpath "$2") O=$(realpath "$3"); cd "$(dirname "$0")"; shift 3; P=/tmp/claude-0/s/677024716647/scratchpad/venv/bin/python; cp "$I"/*.webp "$O"/; ALL="$*"; [ -n "$ALL" ] || ALL="f1 f2 f3 f4 f5 f6 f7 f8 f9 f10 f11 f12 m1 m2 m3 m4 m5 m6 m7 m8 m10 m11 m12"
printf '%s\n' $ALL | OMP_NUM_THREADS=1 xargs -P3 -n3 nice $P hairline5.py $D $I $O
