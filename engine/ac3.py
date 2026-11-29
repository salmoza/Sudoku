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


def ac3(csp, log=None, arcs=None):
    # returns False if a domain becomes empty, True otherwise
    queue = deque(arcs if arcs is not None else csp.arcs)

    while queue:
        xi, xj = queue.popleft()
        if revise(csp, xi, xj, log):
            if len(csp.D[xi]) == 0:
                return False
            # D[xi] changed, so re-check the arcs pointing to xi
            for xk in csp.neighbors[xi]:
                if xk != xj:
                    queue.append((xk, xi))
    return True
