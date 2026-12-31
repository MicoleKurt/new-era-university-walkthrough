#!/bin/bash
# build.sh MODELS_DIR : makes hair.glb in that folder from the people_*.glb and student_*.glb of the same folder. Run it after everything that changes heads (people/run.sh, crowd/arms.sh). Half a minute.
set -e; S=/tmp/claude-0/s/677024716647/scratchpad; K=$S/sw/keep/hair; M=$(realpath "$1"); cd $K
[ -n "$NODUMP" ] || for f in people_f_1 people_f_2 people_f_3 people_m_1 people_m_2 people_m_3 student_f student_m; do node pdump.mjs $M/$f.glb dump/$f; done
$S/venv/bin/python strands.py > /dev/null; $S/venv/bin/python grow.py | tail -30; $S/venv/bin/python raw.py; node pack.mjs $M/hair.glb
