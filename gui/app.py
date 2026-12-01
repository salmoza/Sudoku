import os
import queue
import threading
import time
import tkinter as tk

from engine.board import find_conflicts, copy_board
from engine.game import Game
from engine.generator import generate_puzzle
from engine.solver import solve
from engine.trace import write_tree, TREE_FILE
from engine.backtracking import is_solvable

from .theme import *
from .landing import Landing
from .board_view import BoardView
from .controls import SidePanel
from .playback import Player


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sudoku CSP Solver")
        self.configure(bg=WIN)
        self.resizable(False, False)
        self.q, self.run_id, self.gen = queue.Queue(), 0, 0
        self.in_game, self.player = False, None
        bar = tk.Frame(self, bg=BROWN)              # title strip
        bar.pack(fill="x")
        self.bar_l = tk.Label(bar, bg=BROWN, fg=WIN, font=BODY, padx=14, pady=8)
        self.bar_l.pack(side="left")
        self.bar_r = tk.Label(bar, bg=BROWN, fg=WIN, font=BODY, padx=14)
        self.bar_r.pack(side="right")
        self.body = tk.Frame(self, bg=WIN)
        self.body.pack()
        self.bind("<Key>", self.on_key)
        self.show_landing()
        self.after(50, self.poll)

    # ---------- background work (generating / solving must not freeze the window)
    def bg(self, fn, cb):
        rid = self.run_id
        threading.Thread(target=lambda: self.q.put((rid, cb, fn())), daemon=True).start()

    def poll(self):
        try:
            while True:
                rid, cb, res = self.q.get_nowait()
                if rid == self.run_id:              # ignore results from a screen we already left
                    cb(res)
        except queue.Empty:
            pass
        self.after(50, self.poll)

    def reset_screen(self):
        self.run_id += 1
        if self.player:
            self.player.stop()
        for w in self.body.winfo_children():
            w.destroy()

    # ---------- screens
    def show_landing(self):
        self.reset_screen()
        self.in_game = False
        self.bar_l.config(text="Sudoku CSP")
        self.bar_r.config(text="", cursor="")
        self.bar_r.unbind("<Button-1>")
        Landing(self.body, self.show_game).pack()

    def show_game(self, mode):
        self.reset_screen()
        self.mode, self.in_game = mode, True
        self.bar_l.config(text=TITLES[mode])
        self.bar_r.config(text="Back", cursor="hand2")
        self.bar_r.bind("<Button-1>", lambda e: self.show_landing())
        self.start = self.solution = None      # original puzzle / its solution
        self.game = None                       # Game object, only used in Interactive mode
        self.undo_stack = []                   # undo history, only used in Mode 2
        self.busy = self.solved = False
        self.diff = "medium"
        row = tk.Frame(self.body, bg=WIN, padx=24, pady=24)
        row.pack()
        self.view = BoardView(row)
        self.view.pack(side="left", anchor="n")
        self.view.bind("<Button-1>", self.on_click)
        self.panel = SidePanel(row, mode, dict(
            diff=self.set_diff, new=self.new_puzzle, solve=self.solve_it, validate=self.validate,
            clear=self.clear_board, put=self.put, undo=self.undo_move, reset=self.reset_board, check=self.check))
        self.panel.pack(side="left", padx=(24, 0), anchor="n")
        self.player = Player(self, self.view, self.panel.log, self.finish)
        if mode == "enter":
            self.view.sel = (0, 0)
        self.view.draw()
        self.view.focus_set()
        if mode != "enter":
            self.new_puzzle()

    # ---------- user input (Mode 2 and Interactive)
    def on_click(self, e):
        self.view.focus_set()
        if self.busy or self.mode == "watch":
            return
        self.view.sel = self.view.cell_at(e)
        self.view.draw()

    def on_key(self, e):
        if not self.in_game or self.busy or self.mode == "watch":
            return
        if e.keysym in ("Up", "Down", "Left", "Right"):
            dr, dc = {"Up": (-1, 0), "Down": (1, 0), "Left": (0, -1), "Right": (0, 1)}[e.keysym]
            r, c = self.view.sel or (0, 0)
            self.view.sel = ((r + dr) % 9, (c + dc) % 9) if self.view.sel else (0, 0)
            self.view.draw()
        elif e.char and e.char in "0123456789":
            self.put(int(e.char))
        elif e.keysym in ("BackSpace", "Delete"):
            self.put(0)

    def put(self, n):
        # write a digit (0 = erase) into the selected cell and check it right away (bonus)
        if self.busy or self.mode == "watch":
            return
        if not self.view.sel:
            return self.panel.set_status("Click a cell first.")
        r, c = self.view.sel
        self.view.wrong = set()                     # marks from the Check button disappear on any edit
        if self.mode == "enter":                    # Mode 2: edit the board directly
            old = self.view.board[r][c]
            if old == n:
                return
            self.view.set_cell(r, c, n, "user")
            self.undo_stack.append((r, c, old))
            self.solved = False
            result = "conflict" if find_conflicts(self.view.board) else "ok"
        else:                                       # Interactive: the Game decides
            result = self.game.place(r, c, n)
            if result not in ("locked", "same"):
                if n:
                    self.view.kind[(r, c)] = "user"
                else:
                    self.view.kind.pop((r, c), None)
        self.view.draw()
        self.panel.set_status({
            "conflict": "That number already appears in its row, column or box.",
            "solved": "Solved! Nice work.",
            "locked": "That cell is part of the puzzle.",
        }.get(result, ""))

    def undo_move(self):
        if self.busy:
            return
        if self.mode == "enter":
            if not self.undo_stack:
                return
            r, c, old = self.undo_stack.pop()
            self.view.set_cell(r, c, old, "user")
            cell = (r, c)
        else:
            cell = self.game.undo() if self.game else None
            if not cell:
                return
            if self.view.board[cell[0]][cell[1]]:
                self.view.kind[cell] = "user"
            else:
                self.view.kind.pop(cell, None)
        self.view.sel, self.view.wrong = cell, set()
        self.view.draw()
        self.panel.set_status("")

    def reset_board(self):
        if self.busy or not self.game:
            return
        self.game.reset()
        self.view.kind, self.view.wrong, self.view.sel = {}, set(), None
        self.view.draw()
        self.panel.set_status("Board reset to the original puzzle.")

    def check(self):
        # marks numbers that break no rule but differ from the stored solution
        if self.busy or not self.game:
            return
        self.view.wrong = self.game.wrong_cells()
        self.view.draw()
        n = len(self.view.wrong)
        self.panel.set_status(f"{n} cell(s) don't match the solution." if n else "Everything so far is correct.")

    def clear_board(self):
        if self.busy:
            return
        self.view.clear()
        self.view.sel = (0, 0)
        self.undo_stack, self.start, self.solved = [], None, False
        self.panel.set_status("")
        self.panel.log_clear()
        self.view.draw()

    # ---------- puzzle generation
    def set_diff(self, d):
        if self.busy:
            return
        self.diff = d
        self.panel.set_diff(d)
        self.new_puzzle()

    def new_puzzle(self):
        if self.busy:
            return
        self.busy = True
        self.gen += 1
        gid, d, need_solution = self.gen, self.diff, self.mode == "play"
        self.panel.set_status("Generating a puzzle...")
        self.panel.log_clear()

        def work():
            p = generate_puzzle(d)
            return p, (solve(p)[0] if need_solution else None)

        self.bg(work, lambda res: self.got_puzzle(res) if gid == self.gen else None)

    def got_puzzle(self, res):
        puzzle, self.solution = res
        self.start = copy_board(puzzle)        # Mode 1 restores from this in solve_it
        self.view.load(puzzle)                 # resets given, kind, wrong and the selection
        if self.mode == "play":
            self.game = Game(puzzle, self.solution)
            self.view.board = self.game.board  # same list object, so the view draws the game's board
        self.busy = self.solved = False
        self.panel.set_status("Pick a cell, then a number." if self.mode == "play" else "")
        self.view.draw()

    # ---------- Mode 2 validation
    def validate(self):
        if self.busy:
            return
        bad = find_conflicts(self.view.board)
        if bad:
            self.panel.set_status(f"{len(bad)} cells break a rule (red).")
        elif not any(any(row) for row in self.view.board):
            self.panel.set_status("Enter some digits first.")
        else:
            self.busy = True
            self.panel.set_status("Checking solvability...")
            self.bg(lambda: is_solvable(copy_board(self.view.board)), self.validated)

    def validated(self, ok):
        self.busy = False
        self.panel.set_status("Valid: the puzzle is solvable." if ok else "No solution exists for this board.")

    # ---------- solving + playback (Mode 1 and Mode 2)
    def solve_it(self):
        if self.busy:
            return
        v = self.view
        base = self.start if (self.mode == "watch" or self.solved) else copy_board(v.board)
        if find_conflicts(base):
            return self.panel.set_status("Fix the red cells first, they break a rule.")
        self.start = copy_board(base)
        v.load(base)
        self.busy = True
        self.panel.set_status("Solving...")
        self.panel.log_clear()
        self.panel.log("Running AC-3...")
        v.draw()
        use_bt = self.panel.backtracking_on     # On: AC-3 + backtracking, Off: AC-3 only
        self.panel.log("Backtracking on" if use_bt else "Backtracking off: AC-3 only")

        def run():
            t = time.perf_counter()
            res = solve(base, use_backtracking=use_bt)
            return res, (time.perf_counter() - t) * 1000

        self.bg(run, self.play)

    def play(self, res):
        (sol, steps), ms = res
        try:    # the full arc consistency tree goes into one file, overwritten by every solve
            write_tree(TITLES[self.mode], self.start, steps, sol is not None, ms,
                       partial=sol is not None and any(v == 0 for row in sol for v in row))
            saved = f" Tree saved to {os.path.basename(TREE_FILE)}."
        except OSError:
            saved = " Could not save the tree file."
        if sol is None:
            self.busy = False
            return self.panel.set_status("No solution exists for this board." + saved)
        empties = sum(v == 0 for row in self.view.board for v in row)
        n_ac3 = sum(1 for ev in steps if ev[0] == "assign")
        n_undo = sum(1 for ev in steps if ev[0] == "undo")
        left = sum(v == 0 for row in sol for v in row)
        if left:        # AC-3 only (backtracking off) and it stalled: the board stays partly filled
            self.summary = (f"AC-3 filled {n_ac3} cells, {left} cells are still empty. "
                            f"Turn Backtracking on to finish the puzzle.{saved}")
        else:
            self.summary = f"Solved! AC-3 filled {n_ac3} cells, search filled {empties - n_ac3}, backtracks: {n_undo}.{saved}"
        self.player.start(sol, steps)

    def finish(self):
        self.busy, self.solved, self.view.cur = False, True, None
        self.view.draw()
        self.panel.set_status(self.summary)
        self.panel.log("Done.")