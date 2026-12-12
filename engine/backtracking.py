# backtracking search with MRV, LCV and AC-3 after every guess

import random
from engine.board import find_conflicts
from engine.csp import CSP
from engine.ac3 import ac3


def select_unassigned_variable(csp):
    # MRV: the cell with the fewest values left (more than 1)
    open_cells = [x for x in csp.X if len(csp.D[x]) > 1]
    return min(open_cells, key=lambda x: len(csp.D[x]))


def order_domain_values(csp, var, randomize=False):
    values = list(csp.D[var])
    if randomize:
        random.shuffle(values)
        return values
    # LCV: try first the value that removes the fewest options from neighbors
    def cost(v):
        return sum(1 for n in csp.neighbors[var] if v in csp.D[n])
    return sorted(values, key=cost)


def backtrack(csp, log=None, randomize=False):
    # returns True if it finds a solution (stored in csp.D)
    if csp.is_solved():
        return True
    var = select_unassigned_variable(csp)   # MRV
    for value in order_domain_values(csp, var, randomize):  # LCV
        saved = csp.copy_domains()
        csp.D[var] = {value}
        if log is not None:
            log.append(("guess", var, value))
        # only the arcs pointing to var changed
        arcs = [(xk, var) for xk in csp.neighbors[var]]
        if ac3(csp, log, arcs) and backtrack(csp, log, randomize):
            return True
        csp.D = saved                      # wrong guess, undo
        if log is not None:
            log.append(("undo", var, value))
    return False


def is_solvable(board):
    # used to check the board the user typed
    if find_conflicts(board):
        return False
    csp = CSP(board)
    if not ac3(csp):
        return False
    return backtrack(csp)


def count_solutions(board, limit=2):
    # counts solutions but stops at limit (the generator only needs 0, 1 or 2)
    if find_conflicts(board):
        return 0
    csp = CSP(board)
    if not ac3(csp):
        return 0
    return _count(csp, limit)


def _count(csp, limit):
    if csp.is_solved():
        return 1
    var = select_unassigned_variable(csp)
    total = 0
    for value in sorted(csp.D[var]):
        saved = csp.copy_domains()
        csp.D[var] = {value}
        arcs = [(xk, var) for xk in csp.neighbors[var]]
        if ac3(csp, None, arcs):
            total += _count(csp, limit - total)
        csp.D = saved
        if total >= limit:
            break
    return total
