#!/bin/bash
# run.sh MODELS_DIR : round 5 of the 24 heads. Own face shapes, resting looks and shorter necks (looks.py, shape5.py), tones and brows (paint5.py, body5.py), hair lines (line5.py, hairline5.py)
# hair (hair/), the hair of the girls as a shape: long, in a bob, a high tail or a bun (graft6.mjs, hair6.py, put6.mjs, under6.py), glasses (glasses5.mjs), round necks and apron straps (wear5.mjs). Writes people_*.glb, student_*.glb and hair.glb of MODELS_DIR in place and MODELS_DIR/../faces/*.webp. About ten minutes on three cores.
# MODELS_DIR: files that went through keep/face/run.sh. Clothes may have changed since, only the heads, their pictures, glasses and the skin in the picture of the body are touched.
# Files that have these heads already (extras.r5) only get pictures and strands again, from made/. To change a head, start from the files before this step.
# base/ holds the pictures of keep/face at full size (made/big with made/hair over it). HEADS="f1 m3" makes the pictures of these looks only and takes the others from made/.
set -e; M=$(realpath "$1"); cd "$(dirname "$0")"; P=/tmp/claude-0/s/677024716647/scratchpad/venv/bin/python; ALL="people_f_1 people_f_2 people_f_3 people_m_1 people_m_2 people_m_3 student_f student_m"
n=$(node marked.mjs $M/people_*.glb $M/student_*.glb); W=$(mktemp -d /tmp/claude-0/s/677024716647/scratchpad/r5.XXXX); trap 'rm -rf "$W"' EXIT; mkdir $W/m; for f in $ALL; do cp $M/$f.glb $W/m/; done
if [ "$n" = 0 ]; then
  node graft6.mjs $W/m/people_f_1.glb; for f in $ALL; do node pdump.mjs $W/m/$f.glb $W/a/$f; done; $P shape5.py $W/a; node put5.mjs $W/a $W/m/*.glb; node glasses5.mjs $W/m/people_*.glb; node wear5.mjs $W/m/people_f_*.glb; $P body5.py $W/body $W/m/*.glb
  for f in people_f_1 people_f_2 people_f_3 student_f; do node pdump.mjs $W/m/$f.glb $W/b/$f; done; $P hair6.py $W/b; node put6.mjs $W/b $W/m/people_f_*.glb $W/m/student_f.glb
elif [ "$n" != 8 ]; then echo "Some files have the heads of round 5 and some have not. Put all eight back first."; exit 1; fi
for f in $ALL; do node pdump.mjs $W/m/$f.glb $W/d/$f; done
if [ "$n" = 0 ] || [ ! -d made/big ]; then mkdir -p made/big; $P paint5.py base $W/p $HEADS; BASE=$PWD/base $P under6.py $W/d $W/p $HEADS; rm -f made/edge.json.lock; ./pics.sh $W/d $W/p made/big $HEADS; $P sizes.py made/big made/big made/ordinary made/near; fi
$P put.py made/ordinary $W/m/*.glb; ./hair.sh $W/d made/big $W/m; cp $W/m/*.glb $M/; mkdir -p $M/../faces; cp made/near/*.webp $M/../faces/; du -sh $M/../faces
