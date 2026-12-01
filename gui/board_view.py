# board_view.py - the 9x9 board: holds the cell state and draws it

import tkinter as tk
from engine.board import find_conflicts, copy_board
from .theme import *

KIND_COLOR = {"given": INK, "ai": AI, "guess": GUESS, "user": USER}


class BoardView(tk.Canvas):
    def __init__(self, master):
        super().__init__(master, width=9*CELL + 4, height=9*CELL + 4, bg=WIN, highlightthickness=0)
        self.board = [[0]*9 for _ in range(9)]
        self.kind = {}          # (r, c) -> "ai" / "guess" / "user"; missing = given
        self.given = set()      # cells that belong to the puzzle
        self.wrong = set()      # cells marked by the Check button
        self.sel = self.cur = None   # selected cell, cell being filled by the AI

    def load(self, puzzle):
        self.board = copy_board(puzzle)
        self.given = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c]}
        self.kind, self.wrong = {}, set()
        self.sel = self.cur = None

    def clear(self):
        self.load([[0]*9 for _ in range(9)])

    def set_cell(self, r, c, v, kind=None):
        self.board[r][c] = v
        if v and kind:
            self.kind[(r, c)] = kind
        else:
            self.kind.pop((r, c), None)

    def cell_at(self, e):
        r, c = (e.y - 2) // CELL, (e.x - 2) // CELL
        return (r, c) if 0 <= r < 9 and 0 <= c < 9 else None

    def draw(self):
        self.delete("all")
        bad = set(find_conflicts(self.board))
        for r in range(9):
            for c in range(9):
                x, y = 2 + c*CELL, 2 + r*CELL
                if (r, c) in bad:
                    bg = RED_BG
                elif (r, c) in self.wrong:
                    bg = WRONG_BG
                elif (r, c) in (self.sel, self.cur):
                    bg = CUR
                else:
                    bg = BOARD
                self.create_rectangle(x, y, x+CELL, y+CELL, fill=bg, outline=THIN)
                v = self.board[r][c]
                if v:
                    col = RED if (r, c) in bad else KIND_COLOR[self.kind.get((r, c), "given")]
                    self.create_text(x + CELL/2, y + CELL/2, text=str(v), font=("Courier New", 20, "bold"), fill=col)
        for i in range(0, 10, 3):   # thick lines between the 3x3 boxes
            self.create_line(2 + i*CELL, 2, 2 + i*CELL, 2 + 9*CELL, fill=BROWN, width=3)
            self.create_line(2, 2 + i*CELL, 2 + 9*CELL, 2 + i*CELL, fill=BROWN, width=3)