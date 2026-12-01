# trace.py - writes the arc consistency trace of one solve as a text tree into ONE file
#
# the tree is built from the step list that engine.solver.solve returns:
#   ("remove", xi, value, xj)  revise(xi, xj) removed value from the domain of xi
#   ("assign", cell, value)    cell became a singleton after an AC-3 round
#   ("guess", cell, value)     backtracking tried value in cell
#   ("undo", cell, value)      that guess failed and was taken back
# instead of one line per revise call, every AC-3 run lists the cells whose domain changed,
# each with its new domain. the domains are rebuilt from the steps the same way backtrack()
# works: a guess saves a copy of the domains, an undo restores it.
# every solve overwrites the same file (arc_tree.txt in the project root).

import contextlib
import io
import os

from engine.board import print_board
from engine.csp import CSP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # project folder
TREE_FILE = os.path.join(ROOT, "arc_tree.txt")
CELLS_PER_LINE = 4  # domains written on one line of the tree


class Node:
    def __init__(self, label):
        self.label, self.kids = label, []


def name(cell):
    # (0, 2) -> R1C3
    return f"R{cell[0] + 1}C{cell[1] + 1}"


def ac3_node(label, cells, D, assigned):
    # one AC-3 run: the domain of every cell that changed, then the singletons it found
    node = Node(label)
    if cells:
        dom = Node(f"Domains of the {len(cells)} cells that changed:")
        items = [f"{name(c)}={{{','.join(str(v) for v in sorted(D[c]))}}}" for c in cells]
        for i in range(0, len(items), CELLS_PER_LINE):
            dom.kids.append(Node("  ".join(items[i:i + CELLS_PER_LINE])))
        node.kids.append(dom)
    if assigned:
        single = Node(f"Singletons found ({len(assigned)}), grid updated:")
        items = [f"{name(c)} = {v}" for c, v in assigned]
        for i in range(0, len(items), 6):       # 6 per line keeps the tree narrow
            single.kids.append(Node(", ".join(items[i:i + 6])))
        node.kids.append(single)
    return node


def build_tree(board, steps, solved=True, partial=False):
    givens = sum(v != 0 for row in board for v in row)
    root = Node(f"Initial board: {givens} givens, domains set from the givens")
    removed, assigned = [], []      # events of the AC-3 run that is being read
    stack = []                      # guesses that are still open (the current path)
    search = None                   # node "backtracking search starts"
    rounds = 0
    D = {x: set(d) for x, d in CSP(board).D.items()}    # domains, rebuilt while reading the steps
    saved = []                                          # copies taken at each open guess

    def flush():
        # close the current AC-3 run and attach it to the tree
        nonlocal removed, assigned, rounds
        if not removed and not assigned:
            return
        cells = sorted({xi for xi, _, _ in removed})    # cells whose domain changed in this run
        if stack:                   # inside the search: it belongs to the latest guess
            stack[-1].kids.append(ac3_node(f"AC-3 after the guess: {len(removed)} values removed",
                                           cells, D, assigned))
        else:
            rounds += 1
            root.kids.append(ac3_node(f"Round {rounds}: AC-3, {len(removed)} values removed",
                                      cells, D, assigned))
        removed, assigned = [], []

    for ev in steps:
        kind = ev[0]
        if kind == "remove":
            if assigned:            # singletons were assigned, so this is a new round
                flush()
            removed.append(ev[1:])  # (xi, value, xj)
            D[ev[1]].discard(ev[2])
        elif kind == "assign":
            assigned.append((ev[1], ev[2]))
        elif kind == "guess":
            flush()
            if search is None:
                search = Node("AC-3 stalled, backtracking search starts")
                root.kids.append(search)
            saved.append({x: set(d) for x, d in D.items()})   # like copy_domains() in backtrack
            D[ev[1]] = {ev[2]}
            guess = Node(f"guess {name(ev[1])} = {ev[2]}")
            (stack[-1] if stack else search).kids.append(guess)
            stack.append(guess)
        elif kind == "undo":
            flush()
            D = saved.pop()         # the domains from before the guess come back
            stack.pop().kids.append(Node("undo: dead end, the value is taken back"))
    flush()
    if partial:
        root.kids.append(Node("AC-3 stalled: some cells still have several values (backtracking was off)"))
    else:
        root.kids.append(Node("Solved: every cell has one value left" if solved else "No solution"))
    return root


def render(node, prefix="", last=True, top=True, out=None):
    # draws the tree with plain ASCII so it opens and pastes anywhere (Notepad, Word, LaTeX)
    if top:
        out.append(node.label)
        kid_prefix = ""
    else:
        out.append(prefix + ("`-- " if last else "|-- ") + node.label)
        kid_prefix = prefix + ("    " if last else "|   ")
    for i, kid in enumerate(node.kids):
        render(kid, kid_prefix, i == len(node.kids) - 1, False, out)
    return out


def format_run(title, board, steps, solved, ms, partial=False):
    # the whole text of one solve: header, puzzle, result, summary line and the tree
    root = build_tree(board, steps, solved, partial)
    grid = io.StringIO()
    with contextlib.redirect_stdout(grid):
        print_board(board)
    count = {k: sum(1 for ev in steps if ev[0] == k) for k in ("remove", "assign", "guess", "undo")}
    rounds = sum(1 for k in root.kids if k.label.startswith("Round"))
    givens = sum(v != 0 for row in board for v in row)
    result = (f"AC-3 only, not fully solved ({ms:.1f} ms)" if partial else f"Solved in {ms:.1f} ms") if solved else f"No solution (found out in {ms:.1f} ms)"
    lines = [f"{'=' * 16} {title} {'=' * 16}", f"Puzzle: {givens} givens", "",
             grid.getvalue().rstrip(), "", result,
             f"AC-3 rounds: {rounds}, values removed: {count['remove']}, "
             f"cells set by AC-3: {count['assign']}, guesses: {count['guess']}, "
             f"backtracks: {count['undo']}", "", "Arc consistency tree:", ""]
    return "\n".join(lines + render(root, out=[])) + "\n"


def write_tree(title, board, steps, solved, ms, path=TREE_FILE, partial=False):
    # overwrites the file, so it always holds the latest solve
    with open(path, "w", encoding="utf-8") as f:
        f.write(format_run(title, board, steps, solved, ms, partial))
    return path