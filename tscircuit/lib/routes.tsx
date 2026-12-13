import type { JSX } from "react"

type TracePaths = NonNullable<JSX.IntrinsicElements["autoroutingphase"]["pcbTracePaths"]>

/**
 * Lays a board's saved tracks (routes/<board>.json, written by save_routes.py) instead
 * of autorouting it again, so every build of an unchanged board has the same tracks.
 * `pnpm route` builds with reroute set, to route afresh and save the result.
 */
export const SavedRoutes = ({ paths, reroute }: { paths: unknown; reroute?: boolean }) =>
  reroute ? null : <autoroutingphase pcbTracePaths={paths as TracePaths} />
