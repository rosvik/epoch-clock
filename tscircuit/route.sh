#!/bin/sh
# Route the boards afresh and save their tracks to routes/, which every other build lays
# instead of routing again. Run after moving a part or changing a net, then ./check.sh.
# usage: ./route.sh [main|display ...]   (both boards by default)
cd "$(dirname "$0")"
for b in ${@:-main display}; do
  echo "== $b"
  if ! out=$(pnpm exec tsci build $b.circuit.tsx --inject-props '{"reroute":true}' --ignore-warnings 2>&1); then
    printf '%s\n' "$out" | tail -20
    echo "$b: the build failed; routes/$b.json is unchanged"
    exit 1
  fi
  python3 -I save_routes.py $b || exit 1
done
