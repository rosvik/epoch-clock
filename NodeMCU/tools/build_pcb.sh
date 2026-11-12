#!/bin/sh
# Rebuild both boards from kicad/epoch-clock.kicad_sch, check them, and write the
# JLCPCB zips, previews and wiring diagram. Run from NodeMCU/.
set -e
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
T=$(mktemp -d)
quiet() { grep -v -e 'wxApp' -e 'duplicate image handler' || true; }

python3 -I tools/netlist.py ../kicad/epoch-clock.kicad_sch > "$T/nets.json"
python3 -I tools/derive_nodemcu.py "$T/nets.json" > "$T/nets-nodemcu.json"
python3 -I tools/wiring_nodemcu.py "$T/nets-nodemcu.json" wiring.svg
$KP tools/footprints.py pcb/epoch-clock.pretty 2>&1 | quiet
$KP tools/main_board.py "$T/nets-nodemcu.json" pcb/main/epoch-clock-main.kicad_pcb 2>&1 | quiet
$KP tools/display_board.py "$T/nets-nodemcu.json" pcb/display/epoch-clock-display.kicad_pcb 2>&1 | quiet

for b in main display; do
  f=pcb/$b/epoch-clock-$b.kicad_pcb
  # Fill the ground zones and fail on any DRC finding, warnings included.
  $K pcb drc --refill-zones --save-board --severity-all --exit-code-violations --format json -o "$T/drc-$b.json" "$f" > /dev/null
  echo "$b: DRC clean"
  mkdir -p "$T/$b"
  $K pcb export gerbers --layers F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
    --subtract-soldermask --no-x2 --no-netlist --check-zones -o "$T/$b/" "$f" > /dev/null
  $K pcb export drill --format excellon --excellon-units mm --excellon-zeros-format decimal \
    --drill-origin absolute --excellon-separate-th -o "$T/$b/" "$f" > /dev/null
  rm -f "pcb/epoch-clock-$b-jlcpcb.zip"
  (cd "$T/$b" && zip -q -X - *.gtl *.gbl *.gts *.gbs *.gto *.gbo *.gm1 *-PTH.drl *-NPTH.drl) > "pcb/epoch-clock-$b-jlcpcb.zip"
done
$KP tools/verify_boards.py "$T/nets-nodemcu.json" pcb/main/epoch-clock-main.kicad_pcb pcb/display/epoch-clock-display.kicad_pcb 2>&1 | quiet

$K pcb render --side top --quality high -w 1400 -h 1150 --background opaque -o pcb/main/render-top.jpg pcb/main/epoch-clock-main.kicad_pcb > /dev/null
$K pcb render --side bottom --quality high -w 1400 -h 1150 --background opaque -o pcb/main/render-bottom.jpg pcb/main/epoch-clock-main.kicad_pcb > /dev/null
$K pcb render --side top --quality high -w 1800 -h 520 --zoom 2.6 --background opaque -o pcb/display/render-front.jpg pcb/display/epoch-clock-display.kicad_pcb > /dev/null
$K pcb render --side bottom --quality high -w 1800 -h 520 --zoom 2.6 --background opaque -o pcb/display/render-back.jpg pcb/display/epoch-clock-display.kicad_pcb > /dev/null
rm -rf "$T" pcb/main/*.kicad_prl pcb/display/*.kicad_prl
echo done
