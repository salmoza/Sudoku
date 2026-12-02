# main solve function: AC-3 first, then backtracking if the board is not full

import time
from engine.board import find_conflicts
from engine.csp import CSP
from engine.ac3 import ac3
from engine.backtracking import backtrack


def solve(board, use_backtracking=True):
    # returns (board, steps)
    # board is None if there is no solution
    # steps is the list of events, the gui replays it
    steps = []
    if find_conflicts(board):
        return None, steps

    csp = CSP(board)
    filled = set(csp.initial_assignment())   # cells already set

    # run AC-3 once, then note the cells that have one value left
    # (assigning them changes no domain, so AC-3 is already at its fixed point: no second run needed)
    if not ac3(csp, steps):
        return None, steps
    for x in csp.X:
        if len(csp.D[x]) == 1 and x not in filled:
            steps.append(("assign", x, next(iter(csp.D[x]))))
            filled.add(x)

    if csp.is_solved():
        return csp.to_board(), steps

    if not use_backtracking:
        return csp.to_board(), steps         # partly filled board

    if backtrack(csp, steps):
        return csp.to_board(), steps
    return None, steps