import tkinter as tk
from .theme import *


def rrect(cv, x1, y1, x2, y2, r, **kw):
    # rounded rectangle = smoothed polygon
    pts = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2, x2-r, y2,
           x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


class RButton(tk.Canvas):
    # rounded button, optionally with a second (smaller) line of text
    def __init__(self, master, text, command, w=120, h=44, fill=CARD, hover=CARD_H,
                 fg=INK, sub=None, font=BOLD):
        super().__init__(master, width=w, height=h, bg=WIN, highlightthickness=0, cursor="hand2")
        self.t, self.sub, self.cmd, self.w, self.h = text, sub, command, w, h
        self.fill, self.hover, self.fg, self.font = fill, hover, fg, font
        self.draw(fill)
        self.bind("<Enter>", lambda e: self.draw(self.hover))
        self.bind("<Leave>", lambda e: self.draw(self.fill))
        self.bind("<Button-1>", lambda e: self.cmd())

    def draw(self, color):
        self.delete("all")
        rrect(self, 2, 2, self.w-2, self.h-2, 14, fill=color, outline=BROWN, width=2)
        if self.sub:
            self.create_text(16, self.h*0.33, text=self.t, anchor="w", fill=self.fg, font=BOLD)
            self.create_text(16, self.h*0.70, text=self.sub, anchor="w", fill=MUTED, font=BODY)
        else:
            self.create_text(self.w/2, self.h/2, text=self.t, fill=self.fg, font=self.font)

    def style(self, fill, hover, fg):
        self.fill, self.hover, self.fg = fill, hover, fg
        self.draw(fill)


class Toggle(tk.Canvas):
    # on/off switch inside a rounded card
    def __init__(self, master, w=250, h=44):
        super().__init__(master, width=w, height=h, bg=WIN, highlightthickness=0, cursor="hand2")
        self.on, self.w, self.h = False, w, h
        self.bind("<Button-1>", self.flip)
        self.draw()

    def flip(self, e=None):
        self.on = not self.on
        self.draw()

    def draw(self):
        self.delete("all")
        rrect(self, 2, 2, self.w-2, self.h-2, 14, fill=CARD, outline=BROWN, width=2)
        rrect(self, 14, 12, 52, 32, 10, fill=SAGE if self.on else OFF, outline="")
        x = 34 if self.on else 18
        self.create_oval(x, 15, x+14, 29, fill=WIN, outline="")
        self.create_text(66, 22, text="On" if self.on else "Off", anchor="w", fill=INK, font=BODY)
