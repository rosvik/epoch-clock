#!/bin/sh
# Rebuild the wiring diagram, both schematics and both boards from tools/netlist.json,
# check them, and write the JLCPCB zips and renders. Run from the repository root.
set -e
set -o pipefail          # a failing script stops the build even when its output is filtered
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
T=$(mktemp -d)
quiet() { grep -v -e 'wxApp' -e 'duplicate image handler' || true; }

N=tools/netlist.json

python3 -I tools/wiring.py $N wiring.svg
$KP tools/footprints.py pcb/epoch-clock.pretty 2>&1 | quiet
python3 -I tools/symbols.py pcb/epoch-clock.kicad_sym
$K sym upgrade --force pcb/epoch-clock.kicad_sym > /dev/null

for b in main display; do
  s=pcb/$b/epoch-clock-$b.kicad_sch
  python3 -I tools/schematic.py $N $b "$s"
  $K sch upgrade --force "$s" > /dev/null          # KiCad's own formatting, so the editor won't rewrite it
  # Fail on any ERC finding, warnings included.
  $K sch erc --severity-all --exit-code-violations -o "$T/erc-$b.rpt" "$s" > /dev/null || { cat "$T/erc-$b.rpt"; exit 1; }
  echo "$b: ERC clean"
  $K sch export netlist --format kicadsexpr -o "$T/$b.net" "$s" > /dev/null
done
python3 -I tools/verify_schematics.py $N "$T/main.net" "$T/display.net"
$KP tools/main_board.py $N "$T/main.net" pcb/main/epoch-clock-main.kicad_pcb 2>&1 | quiet
$KP tools/display_board.py $N "$T/display.net" pcb/display/epoch-clock-display.kicad_pcb 2>&1 | quiet

for b in main display; do
  f=pcb/$b/epoch-clock-$b.kicad_pcb
  # Fill the ground zones and fail on any DRC finding, warnings included, and on any
  # difference from the schematic.
  $K pcb drc --refill-zones --save-board --schematic-parity --severity-all --exit-code-violations --format json -o "$T/drc-$b.json" "$f" > /dev/null
  echo "$b: DRC clean, matches the schematic"
  mkdir -p "$T/$b"
  $K pcb export gerbers --layers F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
    --subtract-soldermask --no-x2 --no-netlist --check-zones -o "$T/$b/" "$f" > /dev/null
  $K pcb export drill --format excellon --excellon-units mm --excellon-zeros-format decimal \
    --drill-origin absolute --excellon-separate-th -o "$T/$b/" "$f" > /dev/null
  rm -f "pcb/epoch-clock-$b-jlcpcb.zip"
  (cd "$T/$b" && zip -q -X - *.gtl *.gbl *.gts *.gbs *.gto *.gbo *.gm1 *-PTH.drl *-NPTH.drl) > "pcb/epoch-clock-$b-jlcpcb.zip"
done
$KP tools/verify_boards.py $N pcb/main/epoch-clock-main.kicad_pcb pcb/display/epoch-clock-display.kicad_pcb 2>&1 | quiet

$K pcb render --side top --quality high -w 1400 -h 1150 --background opaque -o pcb/main/render-top.jpg pcb/main/epoch-clock-main.kicad_pcb > /dev/null
$K pcb render --side bottom --quality high -w 1400 -h 1150 --background opaque -o pcb/main/render-bottom.jpg pcb/main/epoch-clock-main.kicad_pcb > /dev/null
$K pcb render --side top --quality high -w 1800 -h 520 --zoom 2.6 --background opaque -o pcb/display/render-front.jpg pcb/display/epoch-clock-display.kicad_pcb > /dev/null
$K pcb render --side bottom --quality high -w 1800 -h 520 --zoom 2.6 --background opaque -o pcb/display/render-back.jpg pcb/display/epoch-clock-display.kicad_pcb > /dev/null
rm -rf "$T" pcb/main/*.kicad_prl pcb/display/*.kicad_prl pcb/main/~*.lck pcb/display/~*.lck
echo done
