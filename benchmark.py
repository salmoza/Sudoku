import argparse
import os
import statistics
import time

import engine.ac3 as ac3_module
from engine.board import copy_board
from engine.generator import generate_puzzle
from engine.solver import solve

LEVELS = ("easy", "intermediate", "hard")
GENERATOR_LEVEL = {"easy": "easy", "intermediate": "medium", "hard": "hard"}
OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark_results.txt")


def mean_ms(fn, repeats):
    # average wall-clock time of fn() in milliseconds
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.mean(times)


def counted_solve(board):
    # one solve that also counts the arc revisions (calls of revise); the step log does not hold them
    calls = 0
    original = ac3_module.revise

    def counting(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)

    ac3_module.revise = counting          # ac3() looks revise up in its module, so it sees the wrapper
    try:
        _, steps = solve(copy_board(board))
    finally:
        ac3_module.revise = original
    return steps, calls


def measure(level, label, board, repeats):
    empties = sum(v == 0 for row in board for v in row)
    ac3_board, _ = solve(copy_board(board), use_backtracking=False)    # what AC-3 alone leaves
    left = sum(v == 0 for row in ac3_board for v in row)
    steps, revisions = counted_solve(board)
    kinds = [ev[0] for ev in steps]
    return {
        "level": level, "board": label, "givens": 81 - empties,
        "solve_ms": mean_ms(lambda: solve(copy_board(board)), repeats),
        "ac3_ms": mean_ms(lambda: solve(copy_board(board), use_backtracking=False), repeats),
        "ac3_cells": empties - left,       # cells AC-3 filled with no search at all
        "left": left,                      # cells still empty when AC-3 stalls
        "guesses": kinds.count("guess"), "backtracks": kinds.count("undo"),
        "removals": kinds.count("remove"), "revisions": revisions,
    }


def table(header, rows):
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + \
           ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def grid(board):
    return "\n".join("".join("." if v == 0 else str(v) for v in row) for row in board)


def main():
    p = argparse.ArgumentParser(description="Benchmark the Sudoku solver on easy / intermediate / hard boards")
    p.add_argument("--count", type=int, default=10, help="generated boards per level (default 10)")
    p.add_argument("--repeats", type=int, default=10, help="timed runs per board (default 10)")
    p.add_argument("--seed", type=int, default=2026, help="base seed (same seed = same boards)")
    args = p.parse_args()

    rows, boards = [], []
    for li, level in enumerate(LEVELS):
        for i in range(args.count):
            board = generate_puzzle(GENERATOR_LEVEL[level], args.seed + 1000 * li + i)
            label = f"{level}-{i + 1}"
            rows.append(measure(level, label, board, args.repeats))
            boards.append((label, board))
            print(f"done {label}", flush=True)

    lines = [f"Solver benchmark: {len(rows)} generated boards (seed {args.seed}), "
             f"each timed {args.repeats} times (mean, in ms)", "", "Per board", ""]
    lines += table(["Board", "Givens", "Solve ms", "AC-3 only ms", "Cells by AC-3", "Left after AC-3",
                    "Guesses", "Backtracks", "Values removed", "Arc revisions"],
                   [(r["board"], r["givens"], f"{r['solve_ms']:.2f}", f"{r['ac3_ms']:.2f}", r["ac3_cells"],
                     r["left"], r["guesses"], r["backtracks"], r["removals"], r["revisions"]) for r in rows])
    lines += ["", "Per difficulty (averages)", ""]
    summary = []
    for level in LEVELS:
        g = [r for r in rows if r["level"] == level]
        avg = lambda k: statistics.mean(r[k] for r in g)
        bt = [r["backtracks"] for r in g]
        solved = sum(1 for r in g if r["left"] == 0)
        summary.append((level, len(g), f"{avg('givens'):.1f}", f"{avg('solve_ms'):.2f}", f"{avg('ac3_ms'):.2f}",
                        f"{avg('ac3_cells'):.1f}", f"{avg('backtracks'):.1f} ({min(bt)}-{max(bt)})",
                        f"{solved}/{len(g)}"))
    lines += table(["Difficulty", "Boards", "Givens", "Solve ms", "AC-3 only ms", "Cells by AC-3",
                    "Backtracks avg (min-max)", "AC-3 alone solved"], summary)
    lines += ["", "Boards used (. = empty cell)", ""]
    for label, board in boards:
        lines += [label, grid(board), ""]
    text = "\n".join(lines)
    print("\n" + text)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"saved {OUT_FILE}")


if __name__ == "__main__":
    main()