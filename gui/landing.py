import tkinter as tk
from .theme import *
from .widgets import RButton

MODES = (("watch", "Mode 1", "Watch the AI solve a puzzle"),
         ("enter", "Mode 2", "Enter your board, AI solves"),
         ("play", "Interactive", "Play it yourself, live checks"))


class Landing(tk.Frame):
    def __init__(self, master, on_pick):
        super().__init__(master, bg=WIN, padx=40, pady=28)
        tk.Label(self, text="Sudoku\nSolver", font=HEAD, bg=WIN, fg=INK, justify="left").pack(anchor="w")
        tk.Label(self, text="Arc consistency + backtracking", font=BODY, bg=WIN, fg=MUTED).pack(anchor="w", pady=(2, 16))
        for mode, title, sub in MODES:
            RButton(self, title, lambda m=mode: on_pick(m), w=420, h=72, sub=sub).pack(pady=6)
