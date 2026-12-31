#!/bin/bash
# run.sh MODELS_DIR : everything of this folder on people_*.glb and student_*.glb of MODELS_DIR, and hair.glb beside them. About three minutes.
# 1 armpit: sleeves follow the arm, straps lie on the shirt. 2 lace: the ID lace of 2023. 3 skin: hands, folds, button band. 4 build: hair in strands.
# Any version of the files will do. A second run changes nothing but hair.glb, which it makes again.
set -e; S=/tmp/claude-0/s/677024716647/scratchpad; K=$S/sw/keep/hair; M=$(realpath "$1"); P=$S/venv/bin/python; cd $K; ALL="people_f_1 people_f_2 people_f_3 people_m_1 people_m_2 people_m_3 student_f student_m"
dump() { rm -rf dump; for f in $ALL; do node pdump.mjs $M/$f.glb dump/$f; done; }
mkdir -p tmp; for f in $ALL; do node armpit.mjs $M/$f.glb tmp/_a.glb && mv tmp/_a.glb $M/$f.glb; done
dump; $P lace.py || true; $P skin.py > made/skin.log; node lace.mjs $M/people_*.glb $M/student_*.glb; node skin.mjs $M/people_*.glb; NODUMP=1 ./build.sh $M
