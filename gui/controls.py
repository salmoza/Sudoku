import tkinter as tk
from .theme import *
from .widgets import RButton, Toggle


class SidePanel(tk.Frame):
    def __init__(self, master, mode, cb):
        super().__init__(master, bg=WIN)
        self.cb, self.chips, self.txt, self.tog = cb, {}, None, None
        if mode in ("watch", "play"):
            self.difficulty()
        if mode in ("enter", "play"):
            self.numbers()
        if mode == "enter":
            self.row((("Undo", cb["undo"]), ("Clear", cb["clear"]), ("Validate", cb["validate"])))
        if mode == "play":
            self.row((("Undo", cb["undo"]), ("Reset", cb["reset"]), ("Check", cb["check"])))
        if mode in ("watch", "enter"):
            self.backtracking()
            self.big("Solve", cb["solve"], True)
        if mode == "watch":
            self.big("New puzzle", cb["new"], False)
        if mode == "play":
            self.big("New puzzle", cb["new"], True)
        self.status = tk.Label(self, text="", font=BODY, bg=WIN, fg=INK, wraplength=250, justify="left")
        self.status.pack(anchor="w", pady=(4, 0))
        if mode in ("watch", "enter"):      # arc consistency log
            self.txt = tk.Text(self, width=30, height=6 if mode == "watch" else 4, font=MONO, bg=LOG, fg=INK,
                               relief="flat", padx=8, pady=6, state="disabled")
            self.txt.pack(anchor="w", pady=(6, 0))

    # ----- building blocks
    def label(self, text):
        tk.Label(self, text=text.upper(), font=("Segoe UI", 9, "bold"), bg=WIN, fg=MUTED).pack(anchor="w", pady=(8, 2))

    def big(self, text, cmd, main):
        RButton(self, text, cmd, w=250, h=44, fill=SAGE if main else CARD,
                hover=SAGE_H if main else CARD_H, fg=WIN if main else INK).pack(anchor="w", pady=3)

    def row(self, items):
        f = tk.Frame(self, bg=WIN)
        f.pack(anchor="w", pady=(6, 2))
        for text, cmd in items:
            RButton(f, text, cmd, w=80, h=40).pack(side="left", padx=(0, 5))

    def difficulty(self):
        self.label("Difficulty")
        f = tk.Frame(self, bg=WIN)
        f.pack(anchor="w")
        for d in ("easy", "medium", "hard"):
            b = RButton(f, d.title(), lambda d=d: self.cb["diff"](d), w=80, h=40, font=BODY)
            b.pack(side="left", padx=(0, 6))
            self.chips[d] = b
        self.set_diff("medium")

    def numbers(self):
        self.label("Numbers")
        pad = tk.Frame(self, bg=WIN)
        pad.pack(anchor="w")
        for i in range(9):
            RButton(pad, str(i + 1), lambda n=i + 1: self.cb["put"](n), w=60, h=46,
                    font=("Georgia", 16, "bold")).grid(row=i // 3, column=i % 3, padx=(0, 6), pady=3)
        RButton(pad, "Erase", lambda: self.cb["put"](0), w=192, h=40).grid(row=3, column=0, columnspan=3, pady=3, sticky="w")

    def backtracking(self):
        self.label("Backtracking")
        self.tog = Toggle(self)
        self.tog.pack(anchor="w")
        tk.Label(self, text="Off: solve by AC-3 only (may stall).\nOn: backtracking runs, guesses and undos shown.",
                 font=SMALL, bg=WIN, fg=MUTED, justify="left").pack(anchor="w", pady=4)

    # ----- used by the app
    def set_diff(self, d):
        for k, b in self.chips.items():
            on = k == d
            b.style(SAGE if on else CARD, SAGE_H if on else CARD_H, WIN if on else INK)

    def set_status(self, text):
        self.status.config(text=text)

    def log(self, s):
        if self.txt:
            self.txt.config(state="normal")
            self.txt.insert("end", s + "\n")
            self.txt.see("end")
            self.txt.config(state="disabled")

    def log_clear(self):
        if self.txt:
            self.txt.config(state="normal")
            self.txt.delete("1.0", "end")
            self.txt.config(state="disabled")

    @property
    def backtracking_on(self):
        return bool(self.tog and self.tog.on)
