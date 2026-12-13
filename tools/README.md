# Tools

The circuit, and the script that draws [`wiring.svg`](../wiring.svg) from it. The circuit boards in [`tscircuit/`](../tscircuit/) read the same netlist.

| File | Purpose |
|---|---|
| `netlist.json` | The circuit: each part's value, each net with its pins as `[ref, pin, pin name]`, and the pins left unconnected. One net per line. |
| `wiring.py` | Draws `wiring.svg` |

## Changing the circuit

Edit `netlist.json`, then from the repository root run:

```sh
python3 -I tools/wiring.py tools/netlist.json wiring.svg
```

`wiring.py` lays out its wires by hand and only checks them against the netlist, so a change to the circuit needs a matching change there. Before writing `wiring.svg`, it works out the connections again from the drawn wires alone and checks that they equal the netlist. It also checks that no wire touches another net or passes through a part, and that the pin labels on U1–U5 match the netlist's pin names.

Both boards take their nets from `netlist.json` on their next build; see [Changing the circuit](../tscircuit/README.md#changing-the-circuit) for the rest.

The boards were first drawn in KiCad by scripts in this folder, into `pcb/`. The tscircuit boards re-create them pad for pad, and both were removed once the tscircuit boards passed the same checks; they are in Git history.

## Requirements

Python 3.
