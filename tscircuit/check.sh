#!/bin/sh
# Build both boards with tscircuit, which places and autoroutes them, then for each:
#  - compare it pad by pad with the KiCad board it re-creates (compare_kicad.py)
#  - export it to KiCad and run KiCad's design rules check on it (kicad_drc.py)
# and last, join the two through the cables and compare with tools/netlist.json
# (verify_netlist.py).
# Run from this directory. Needs KiCad 10 in /Applications, as tools/build_pcb.sh does.
KP=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
quiet() { grep -v -e 'wxApp' -e 'duplicate image handler' || true; }
status=0
for b in main display; do
  echo "== $b"
  # tsci exits 1 on any error it records, routing and design-rule errors included.
  out=$(pnpm exec tsci build $b.circuit.tsx --pcb-png --ignore-warnings 2>&1) || status=1
  printf '%s\n' "$out" | grep -e 'error' -e 'routed_traces' -e 'Circuits' || true
  out=$(cd .. && $KP tscircuit/compare_kicad.py pcb/$b/epoch-clock-$b.kicad_pcb tscircuit/dist/$b/circuit.json 2>&1) || status=1
  printf '%s\n' "$out" | quiet
  mkdir -p dist/$b/kicad
  pnpm exec tsci export dist/$b/circuit.json -f kicad_pcb -o kicad/$b.kicad_pcb > /dev/null 2>&1 || { echo "KiCad export failed"; status=1; continue; }
  python3 -I kicad_zones.py dist/$b/kicad/$b.kicad_pcb > /dev/null || status=1
  $K pcb drc --refill-zones --severity-all --format json -o dist/$b/kicad/drc.json dist/$b/kicad/$b.kicad_pcb > /dev/null 2>&1
  python3 -I kicad_drc.py dist/$b/kicad/drc.json || status=1
done
echo "== both boards, joined by the cables"
python3 -I verify_netlist.py ../tools/netlist.json dist/main/circuit.json dist/display/circuit.json || status=1
exit $status
