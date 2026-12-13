"""Summarise KiCad's design rules check of a board tscircuit exported, and fail on any error.

tscircuit's own checks passed boards with 0.2 mm vias and tracks narrowed to 0.15 mm, so
check.sh exports each board to KiCad and runs KiCad's check too, with KiCad's default
rules (kicad/epoch-clock.kicad_pro).

Warnings are listed but don't fail: lib_footprint_issues only says the exported
footprints aren't linked to KiCad's libraries.

usage: kicad_drc.py DRC.json
"""
import json
import sys
from collections import Counter

d = json.load(open(sys.argv[1]))
errors = [v for v in d['violations'] if v['severity'] == 'error']
warnings = Counter(v['type'] for v in d['violations'] if v['severity'] != 'error')
print(f"KiCad DRC: {len(errors)} errors, {len(d['unconnected_items'])} unconnected items"
      + (f", warnings {dict(warnings)}" if warnings else ''))
for v in errors:
    print(f"  {v['description']}: {', '.join(i['description'] for i in v['items'])}")
for v in d['unconnected_items']:
    print(f"  unconnected: {', '.join(i['description'] for i in v['items'])}")
sys.exit(1 if errors or d['unconnected_items'] else 0)
