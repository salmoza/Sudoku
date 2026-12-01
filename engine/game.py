from engine.board import copy_board, find_conflicts, is_complete

class Game:
    def __init__(self, puzzle, solution=None):
        self.start = copy_board(puzzle)          # original puzzle, used by reset
        self.board = copy_board(puzzle)          # current state (the GUI draws this same list)
        self.given = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c]}
        self.solution = solution                 # stored answer, used by wrong_cells
        self.history = []                        # (r, c, old value) for undo

    def place(self, r, c, n):
        # returns "locked", "same", "conflict", "solved" or "ok"
        if (r, c) in self.given:
            return "locked"
        old = self.board[r][c]
        if old == n:
            return "same"
        self.board[r][c] = n
        self.history.append((r, c, old))
        if find_conflicts(self.board):
            return "conflict"
        return "solved" if is_complete(self.board) else "ok"

    def undo(self):
        # returns the restored cell, or None when there is nothing to undo
        if not self.history:
            return None
        r, c, old = self.history.pop()
        self.board[r][c] = old
        return (r, c)

    def reset(self):
        for r in range(9):                       # in place: the GUI keeps pointing at this list
            self.board[r][:] = self.start[r]
        self.history = []

    def wrong_cells(self):
        # numbers that break no rule but differ from the stored solution
        if not self.solution:
            return set()
        return {(r, c) for r in range(9) for c in range(9)
                if (r, c) not in self.given and self.board[r][c]
                and self.board[r][c] != self.solution[r][c]}