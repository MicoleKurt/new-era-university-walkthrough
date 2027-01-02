#!/bin/bash
# run.sh MODELS_DIR : faces, necks, collars and skin of all 24 looks, into people_*.glb and student_*.glb of MODELS_DIR and, for close faces, MODELS_DIR/../faces/*.webp. Five to ten minutes.
# Run it AFTER keep/hair/run.sh. It makes hair.glb in the same folder again. Any version of the files will do. Files that have the new shapes already keep them and only get the pictures again (they are kept here in made/).
# master/ holds the 24 pictures at full size, made by photo_skin.py (ANEW=1 makes them again from the Rocketbox originals, 15 minutes).
set -e; M=$(realpath "$1"); cd "$(dirname "$0")"; S=/tmp/claude-0/s/677024716647/scratchpad; P=$S/venv/bin/python; ALL="people_f_1 people_f_2 people_f_3 people_m_1 people_m_2 people_m_3 student_f student_m"
[ -z "$ANEW" ] || { $S/sw/face_out/parts/pictures/run1.sh m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 f1 f2 f3 f4 f5 f6 f7 f8 f9 f10 f11 f12; cp $S/sw/face_out/parts/pictures/out/master/*.png master/; }
if node check.mjs $M/people_*.glb $M/student_*.glb 2>/dev/null; then
  W=$(mktemp -d "$S/face.XXXX"); trap 'rm -rf "$W"' EXIT; mkdir -p $W/m $W/big $W/dump $W/made; for f in $ALL; do cp $M/$f.glb $W/m/; done
  $P big.py master $W/big; $P put.py $W/big $W/m/*.glb
  for f in $ALL; do node pdump.mjs $W/m/$f.glb $W/dump/$f; done
  $P collar.py $W/dump $W/made; LOOKPIC=0 Q=97 ./heads.sh $W/dump $W/made; [ "$(ls $W/made/*_head.webp | wc -l)" = 24 ] || { echo "not all heads were made, nothing changed"; exit 1; }
  node shape.mjs $W/made $W/m/*.glb; node ../hair/slim.mjs $W/m/*.glb; node brow.mjs $W/m/*.glb; node glasses.mjs $W/m/*.glb; rm -rf made; mkdir made; $P pull.py $W/m made/big; node mesh.mjs made/mesh $W/m/*.glb; ./paint.sh; $P put.py made/ordinary $W/m/*.glb; cp $W/m/*.glb $M/
else
  for f in $ALL; do node check.mjs $M/$f.glb 2>/dev/null && { echo "Some files have the new shapes and $f has not. Put all eight back to the version before this step, then run again."; exit 1; }; done
  node brow.mjs $M/people_*.glb $M/student_*.glb; node glasses.mjs $M/people_*.glb; $P put.py made/ordinary $M/people_*.glb $M/student_*.glb
fi
# Strands fit the new hair lines, so hair.glb is made once more, on the shapes that hair/run.sh left in ../hair/dump.
PICS=$PWD/made/hair NODUMP=1 ../hair/build.sh $M
mkdir -p $M/../faces; cp made/near/*.webp $M/../faces/; du -sh $M/../faces
