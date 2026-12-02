# AC-3: removes domain values that have no support in a neighbor cell
# and keeps a queue of arcs and revises them until nothing changes

from collections import deque


def revise(csp, xi, xj, log=None):
    # remove values of xi that have no different value left in xj
    revised = False
    for x in list(csp.D[xi]):
        if not any(csp.satisfies(x, y) for y in csp.D[xj]):
            csp.D[xi].discard(x)
            revised = True
            if log is not None:
                log.append(("remove", xi, x, xj))
    return revised


def ac3(csp, log=None, arcs=None, skip_queued=True):
    queue = deque(arcs if arcs is not None else csp.arcs)
    waiting = set(queue)                    # the arcs that are in the queue right now
    if log is not None:
        log.append(("ac3", len(queue)))

    while queue:
        xi, xj = queue.popleft()
        waiting.discard((xi, xj))
        old = tuple(sorted(csp.D[xi])) if log is not None else None
        xj_value = next(iter(csp.D[xj])) if log is not None and len(csp.D[xj]) == 1 else None
        changed = revise(csp, xi, xj, log)
        # D[xi] changed, so re-check the arcs pointing to xi (not the one back to xj)
        added = [(xk, xi) for xk in csp.neighbors[xi] if xk != xj] if changed and csp.D[xi] else []
        skipped = 0
        if skip_queued:
            new_arcs = [a for a in added if a not in waiting]
            skipped, added = len(added) - len(new_arcs), new_arcs
            waiting.update(added)
        if log is not None:
            log.append(("arc", xi, xj, old, tuple(sorted(csp.D[xi])), tuple(sorted(added)), xj_value, skipped))
        if changed:
            if len(csp.D[xi]) == 0:
                return False
            queue.extend(added)
    return True