import contextlib
import io
import os

from engine.board import print_board

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # project folder
TREE_FILE = os.path.join(ROOT, "arc_tree.txt")
ARCS_PER_LINE = 5   # added arcs written on one line
MAX_INDENT = 8      # deepest indent level (hard boards can have 50+ open guesses)


def name(cell):
    # (0, 2) -> R1C3
    return f"R{cell[0] + 1}C{cell[1] + 1}"


def dom(values):
    return "{" + ",".join(str(v) for v in values) + "}"


def build_log(steps, solved=True, partial=False):
    # returns the lines of the log
    out = []
    depth = 0                       # open guesses
    rounds = 0                      # AC-3 runs outside the search
    run = None                      # counters of the AC-3 run that is being read
    assigned = []                   # singletons found after the run
    search = False                  # backtracking search started

    def ind(extra=0):
        return "  " * min(depth, MAX_INDENT) + " " * extra

    def close_run():
        # writes the summary of the open AC-3 run, returns the cell whose domain became empty (or None)
        nonlocal run
        if run is None:
            return None
        tail = f", a domain became empty: {name(run['empty'])}" if run["empty"] else ""
        out.append(ind() + f"AC-3 finished: {run['arcs']} arcs processed, {run['changed']} changed a domain, "
                           f"{run['removed']} values removed{tail}")
        empty, run = run["empty"], None
        return empty

    def flush_assigned():
        nonlocal assigned
        if not assigned:
            return
        out.append(ind() + f"Singletons found ({len(assigned)}), grid updated:")
        items = [f"{name(c)} = {v}" for c, v in assigned]
        for i in range(0, len(items), 6):
            out.append(ind(2) + ", ".join(items[i:i + 6]))
        out.append("")
        assigned = []

    for ev in steps:
        kind = ev[0]
        if kind == "ac3":
            close_run()
            flush_assigned()
            if depth == 0:
                rounds += 1
                out.append(ind() + f"Round {rounds}: AC-3 (initial queue: {ev[1]} arcs)")
            else:
                out.append(ind() + f"AC-3 after the guess (initial queue: {ev[1]} arcs)")
            out.append("")
            run = {"arcs": 0, "changed": 0, "removed": 0, "empty": None}
        elif kind == "arc":
            _, xi, xj, old, new, added, xj_value, skipped = ev
            run["arcs"] += 1
            out.append(ind() + f"#{run['arcs']}  Arc ({name(xi)}, {name(xj)})")
            out.append(ind(4) + f"Domain of {name(xi)}: {dom(old)}")
            if old == new:
                out.append(ind(4) + "No change")
            else:
                run["changed"] += 1
                gone = tuple(v for v in old if v not in new)
                run["removed"] += len(gone)
                why = f"  ({name(xj)} = {xj_value})" if xj_value is not None else ""
                out.append(ind(4) + f"Removed: {dom(gone)}{why}")
                mark = ""
                if not new:
                    run["empty"] = xi
                    mark = "   <- EMPTY, AC-3 fails"
                elif len(new) == 1:
                    mark = f"   <- singleton, {name(xi)} = {new[0]}"
                out.append(ind(4) + f"New domain of {name(xi)}: {dom(new)}{mark}")
            if added:
                items = [f"({name(a)},{name(b)})" for a, b in added]
                out.append(ind(4) + f"New arcs added ({len(added)}): " + " ".join(items[:ARCS_PER_LINE]))
                for i in range(ARCS_PER_LINE, len(items), ARCS_PER_LINE):
                    out.append(ind(4) + " " * len(f"New arcs added ({len(added)}): ") + " ".join(items[i:i + ARCS_PER_LINE]))
            else:
                out.append(ind(4) + "New arcs added: none")
            if skipped:
                out.append(ind(4) + f"({skipped} arcs already in the queue, not added again)")
            out.append("")
        elif kind == "assign":
            close_run()
            assigned.append((ev[1], ev[2]))
        elif kind == "guess":
            close_run()
            flush_assigned()
            if not search:
                search = True
                out.append("AC-3 stalled, backtracking search starts")
                out.append("")
            out.append(ind() + f"guess [level {depth + 1}] {name(ev[1])} = {ev[2]}")
            out.append("")
            depth += 1
        elif kind == "undo":
            empty = close_run()
            depth = max(depth - 1, 0)
            why = (f"AC-3 emptied the domain of {name(empty)}" if empty
                   else "every value tried below it failed")
            out.append(ind() + f"undo {name(ev[1])} = {ev[2]}: dead end ({why}), domains restored")
            out.append("")
    close_run()
    flush_assigned()
    if partial:
        out.append("AC-3 stalled: some cells still have several values (backtracking was off)")
    else:
        out.append("Solved: every cell has one value left" if solved else "No solution")
    return out


def format_run(title, board, steps, solved, ms, partial=False):
    # the whole text of one solve: header, puzzle, result, summary line and the log
    grid = io.StringIO()
    with contextlib.redirect_stdout(grid):
        print_board(board)
    count = {k: sum(1 for ev in steps if ev[0] == k) for k in ("arc", "remove", "assign", "guess", "undo")}
    changed = sum(1 for ev in steps if ev[0] == "arc" and ev[3] != ev[4])
    givens = sum(v != 0 for row in board for v in row)
    result = (f"AC-3 only, not fully solved ({ms:.1f} ms)" if partial else f"Solved in {ms:.1f} ms") if solved else f"No solution (found out in {ms:.1f} ms)"
    lines = [f"{'=' * 16} {title} {'=' * 16}", f"Puzzle: {givens} givens", "",
             grid.getvalue().rstrip(), "", result,
             f"Arcs processed: {count['arc']}, arcs that changed a domain: {changed}, "
             f"values removed: {count['remove']}, cells set by AC-3: {count['assign']}, "
             f"guesses: {count['guess']}, backtracks: {count['undo']}", "",
             f"Arc consistency log (initial board: {givens} givens, domains set from the givens):", ""]
    return "\n".join(lines + build_log(steps, solved, partial)) + "\n"


def write_tree(title, board, steps, solved, ms, path=TREE_FILE, partial=False):
    # overwrites the file, so it always holds the latest solve
    # (the name is kept from the old tree version so gui/app.py does not change)
    with open(path, "w", encoding="utf-8") as f:
        f.write(format_run(title, board, steps, solved, ms, partial))
    return path