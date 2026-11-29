# board = 9x9 list of lists, 0 means empty cell

SIZE = 9
BOX = 3


def load_board(path):
    # read board from a txt file, 9 lines, 0 or . = empty
    board = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue  # skip empty lines
            row = [0 if ch == "." else int(ch) for ch in line.replace(" ", "")]
            if len(row) != SIZE:
                raise ValueError(f"Bad row length: {line}")
            board.append(row)
    if len(board) != SIZE:
        raise ValueError("Board must have 9 rows")
    return board


def print_board(board):
    # print the board in the console, with lines between the boxes
    for r in range(SIZE):
        if r % BOX == 0 and r != 0:
            print("------+-------+------")
        row = ""
        for c in range(SIZE):
            if c % BOX == 0 and c != 0:
                row += "| "
            row += (str(board[r][c]) if board[r][c] else ".") + " "
        print(row)


def copy_board(board):
    # copy so the solver doesn't change the original board
    return [row[:] for row in board]


def box_cells(r, c):
    # all cells in the same 3x3 box as (r, c)
    br, bc = (r // BOX) * BOX, (c // BOX) * BOX  # top left of the box
    return [(i, j) for i in range(br, br + BOX) for j in range(bc, bc + BOX)]


def is_valid_placement(board, r, c, value):
    # check if value can go in (r, c)
    # look at the row, the column, then the box
    for i in range(SIZE):
        if i != c and board[r][i] == value:   # same row
            return False
        if i != r and board[i][c] == value:   # same column
            return False
    for i, j in box_cells(r, c):              # same box
        if (i, j) != (r, c) and board[i][j] == value:
            return False
    return True


def find_conflicts(board):
    # returns the cells that break a rule
    # used to check user input and show wrong cells in the gui
    bad = []
    for r in range(SIZE):
        for c in range(SIZE):
            v = board[r][c]
            if v != 0 and not is_valid_placement(board, r, c, v):
                bad.append((r, c))
    return bad


def is_complete(board):
    # full board with no conflicts
    return all(v != 0 for row in board for v in row) and not find_conflicts(board)

