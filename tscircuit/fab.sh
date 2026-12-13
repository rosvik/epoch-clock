#!/bin/sh
# Check both boards (check.sh), then plot the KiCad board it checked, with its zones
# filled by KiCad, into the Gerber and drill files JLCPCB takes:
# fab/epoch-clock-<board>-jlcpcb.zip, and render both sides of each board with KiCad's 3D
# models (kicad_models.py) to renders/. The settings are tools/build_pcb.sh's.
# Run from this directory. Needs KiCad 10 in /Applications.
cd "$(dirname "$0")"
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
./check.sh || { echo "fab.sh: the checks failed, no fab files written"; exit 1; }
T=$(mktemp -d)
mkdir -p fab
for b in main display; do
  f=dist/$b/kicad/$b.kicad_pcb
  mkdir -p "$T/$b"
  $K pcb export gerbers --layers F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
    --subtract-soldermask --no-x2 --no-netlist --check-zones -o "$T/$b/" "$f" > /dev/null 2>&1 || exit 1
  $K pcb export drill --format excellon --excellon-units mm --excellon-zeros-format decimal \
    --drill-origin absolute --excellon-separate-th -o "$T/$b/" "$f" > /dev/null 2>&1 || exit 1
  rm -f "fab/epoch-clock-$b-jlcpcb.zip"
  (cd "$T/$b" && zip -q -X - *.gtl *.gbl *.gts *.gbs *.gto *.gbo *.gm1 *-PTH.drl *-NPTH.drl) > "fab/epoch-clock-$b-jlcpcb.zip" || exit 1
  echo "fab/epoch-clock-$b-jlcpcb.zip: $(cd "$T/$b" && ls *.gtl *.gbl *.gts *.gbs *.gto *.gbo *.gm1 *-PTH.drl *-NPTH.drl | tr '\n' ' ')"
done

mkdir -p renders
render() {  # board side width height zoom out
  $K pcb render --side $2 --quality high -w $3 -h $4 --zoom $5 --background opaque -o "renders/$6" "$T/$1.kicad_pcb" > /dev/null 2>&1 || exit 1
  echo "renders/$6"
}
for b in main display; do python3 -I kicad_models.py dist/$b/kicad/$b.kicad_pcb "$T/$b.kicad_pcb" || exit 1; done
render main top 1400 1150 1 main-top.jpg
render main bottom 1400 1150 1 main-bottom.jpg
render display top 1800 520 2.6 display-front.jpg
render display bottom 1800 520 2.6 display-back.jpg
rm -rf "$T"
