# Tools

These scripts generate [`wiring.svg`](../wiring.svg), and both circuit boards and their schematics in [`pcb/`](../pcb/), from one netlist, and check the results.

| File | Purpose |
|---|---|
| `netlist.json` | The circuit: each part's value, each net with its pins as `[ref, pin, pin name]`, and the pins left unconnected. One net per line. |
| `build_pcb.sh` | Runs everything below in order |
| `wiring.py` | Draws `wiring.svg` |
| `footprints.py` | Writes the two footprints KiCad's library lacks (NodeMCU, 5261AS) into `pcb/epoch-clock.pretty` |
| `symbols.py` | Writes the three symbols KiCad's library lacks (NodeMCU, 5261AS, GPS module) into `pcb/epoch-clock.kicad_sym` |
| `schematic.py` | Writes each board's schematic. Every pin gets a net label, a power symbol or a no-connect flag; there are no wires. |
| `parts.py` | Each part's symbol, footprint and value, shared by the board scripts and `schematic.py` |
| `main_board.py`, `display_board.py` | Place each board's parts |
| `pcbkit.py` | Placement through KiCad's `pcbnew` API, a two-layer router on a 0.635 mm grid, and the link from each footprint to its schematic symbol, read from KiCad's netlist export |
| `connectors.py` | Pin maps for the cable headers J2 and J3 and the NodeMCU footprint |
| `verify_boards.py` | Checks the two boards together against the netlist |
| `verify_schematics.py` | Checks the two schematics together against the netlist, from KiCad's netlist export |
| `sexpr.py`, `symlib.py` | Read and write KiCad's S-expression files; read symbols from KiCad's libraries |
| `review_svg.py` | Draws a routed board as SVG without copper fills, for review. Not part of the build. |

## Changing the circuit

Edit `netlist.json`, then from the repository root run:

```sh
tools/build_pcb.sh
```

It redraws `wiring.svg`, writes both schematics and runs KiCad's electrical rules check on each, places and routes both boards, runs KiCad's design rules check on each, including the parity check against its schematic, writes the JLCPCB zips, checks both boards against the netlist and renders the previews. It stops at the first failure.

- The board scripts take their nets from `netlist.json` and route them automatically. `wiring.py` lays out its wires by hand and only checks them against the netlist, so a change to the circuit needs a matching change there.
- A new part needs a symbol, footprint and value in `parts.py`, a position in `main_board.py` or `display_board.py`, and a position in the board's layout in `schematic.py`. A net that crosses to the display board needs a cable pin in `connectors.py`.
- The routing differs slightly from run to run, so a rebuild rewrites the board files, zips and renders even when the netlist hasn't changed. Every run passes the same checks.
- A rebuild overwrites hand edits to the boards and schematics; the KiCad boards in `pcb/` are no longer edited; the boards to order are in [`tscircuit/`](../tscircuit/).

Before writing `wiring.svg`, `wiring.py` works out the connections again from the drawn wires alone and checks that they equal the netlist. It also checks that no wire touches another net or passes through a part, and that the pin labels on U1–U5 match the netlist's pin names. The board checks are listed under [What `check.sh` checks](../tscircuit/README.md#what-checksh-checks).

## Requirements

- Python 3 for `wiring.py`, `symbols.py`, `schematic.py` and `verify_schematics.py`.
- KiCad 10 for everything else. `build_pcb.sh` runs KiCad's bundled Python and `kicad-cli` from `/Applications/KiCad`. Install it with `brew install --cask kicad`, which asks for a sudo password.
