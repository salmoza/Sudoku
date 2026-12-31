# Sudoku CSP Solver

A desktop Sudoku application and solver built with Python and Tkinter, modeling the 9×9 puzzle as a **Constraint Satisfaction Problem (CSP)** solved using **AC-3 arc consistency** and **backtracking search** (MRV, LCV, and MAC). It requires no third-party dependencies.

## Features

- **Mode 1 — Watch AI:** Generates a random puzzle with a unique solution (Easy, Medium, or Hard) and animates the solver step by step.
- **Mode 2 — Enter Your Board:** Input a custom puzzle with live conflict highlighting, solvability validation, undo/clear controls, and animated solving.
- **Interactive Mode:** Play generated puzzles manually with instant rule checks, undo/reset, and solution checking.
- **AC-3 Only vs. Backtracking Toggle:** Switch between pure AC-3 propagation (stops if stalled) and full AC-3 + backtracking search.
- **Arc Consistency Trace:** Displays summarized solving rounds in the side panel and writes the full revision log to `arc_tree.txt` on every solve.
- **Responsive GUI:** Puzzle generation and solving run on a background thread so the interface never freezes.

## How It Works

- **CSP Model (`engine/csp.py`):** 81 variables (`R1C1`–`R9C9`), domains `{1..9}` (or `{v}` for givens), and binary not-equal constraints across rows, columns, and 3×3 boxes (1,620 directed arcs; 20 neighbors per cell).
- **AC-3 (`engine/ac3.py`):** Uses a FIFO queue with deduplication to prune unsupported values from neighbor domains until reaching a fixed point or detecting an empty domain.
- **Backtracking Search (`engine/backtracking.py`):** When AC-3 stalls, applies **Minimum Remaining Values (MRV)** for variable selection, **Least Constraining Value (LCV)** for value ordering, and **Maintaining Arc Consistency (MAC)** by re-running AC-3 only on arcs pointing to the guessed cell.
- **Puzzle Generator (`engine/generator.py`):** Builds a random complete grid via randomized backtracking, then removes cells while verifying uniqueness (`count_solutions(board, 2) == 1`). Target givens: Easy `38`, Medium `30`, Hard `25`.

## Usage

Requires **Python 3** with Tkinter (included by default on macOS and Windows; install `python3-tk` on Debian/Ubuntu if needed). No external packages are required.

```bash
# Launch the GUI
python main.py

# Run the solver benchmark (default: 10 boards/level, 10 timed runs each, seed 2026)
python benchmark.py
python benchmark.py --count 10 --repeats 10 --seed 2026
```

`benchmark.py` prints per-board and per-difficulty tables and saves them to `benchmark_results.txt`.

## Benchmark Summary

Results reported in [Lab2-PartB_Sudoku_CSP.pdf](report/Lab2-PartB_Sudoku_CSP.pdf) across 30 generated boards (seed `2026`, mean wall-clock time of 10 runs per board):

| Difficulty | Boards | Avg Givens | Solve (ms) | AC-3 Only (ms) | Cells by AC-3 | Backtracks (min–max) | Solved by AC-3 Alone |
|---|---:|---:|---:|---:|---:|---:|---:|
| Easy | 10 | 38.0 | 11.23 | 10.37 | 38.1 | 0.2 (0–1) | 8/10 |
| Intermediate | 10 | 30.0 | 18.39 | 10.57 | 16.3 | 3.5 (0–17) | 2/10 |
| Hard | 10 | 25.2 | 49.67 | 10.09 | 4.6 | 37.2 (0–96) | 0/10 |

## Project Structure

```text
.
├── main.py              # GUI entry point
├── benchmark.py         # CLI benchmark script
├── engine/
│   ├── board.py         # Grid helpers and conflict checks
│   ├── csp.py           # Variables, domains, neighbors, and arcs
│   ├── ac3.py           # AC-3 arc consistency
│   ├── backtracking.py  # Backtracking with MRV, LCV, and MAC
│   ├── solver.py        # AC-3 -> backtracking pipeline
│   ├── generator.py     # Unique-solution puzzle generator
│   ├── game.py          # Interactive game state and undo history
│   └── trace.py         # Writes arc_tree.txt trace log
├── gui/
│   ├── app.py           # Main Tkinter window and background threading
│   ├── landing.py       # Mode selection screen
│   ├── board_view.py    # 9×9 canvas rendering
│   ├── controls.py      # Controls, difficulty selector, toggle, and log panel
│   ├── playback.py      # Animated step-by-step playback
│   ├── theme.py         # Palette, fonts, and layout constants
│   └── widgets.py       # Custom canvas buttons and toggle switch
└── report/
    └── Lab2-PartB_Sudoku_CSP.pdf
```
