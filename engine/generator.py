# generator.py
# makes a random puzzle: random full board, then remove cells

import random
from engine.board import SIZE, copy_board
from engine.csp import CSP
from engine.backtracking import backtrack, count_solutions

# number of given cells we try to leave
GIVENS = {"easy": 38, "medium": 30, "hard": 25}


def generate_full_board():
    # backtracking with random value order gives a random solved board
    csp = CSP([[0] * SIZE for _ in range(SIZE)])
    backtrack(csp, randomize=True)
    return csp.to_board()


def generate_puzzle(difficulty="medium", seed=None):
    if seed is not None:
        random.seed(seed)

    puzzle = generate_full_board()
    cells = [(r, c) for r in range(SIZE) for c in range(SIZE)]
    random.shuffle(cells)

    givens = SIZE * SIZE
    for r, c in cells:
        if givens <= GIVENS[difficulty]:
            break
        old = puzzle[r][c]
        puzzle[r][c] = 0
        # keep the removal only if the puzzle still has exactly one solution
        if count_solutions(puzzle, 2) != 1:
            puzzle[r][c] = old
        else:
            givens -= 1
    return puzzle
