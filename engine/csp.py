# CSP: variables = cells, domains = digits, constraints = neighbors differ

from engine.board import SIZE, box_cells, copy_board
class CSP:
    def __init__(self, board):
        self.board = copy_board(board)
        self.X = [(r, c) for r in range(SIZE) for c in range(SIZE)]   # variables
        self.neighbors = self._build_neighbors()
        self.arcs = [(xi, xj) for xi in self.X for xj in self.neighbors[xi]]
        self.D = self._init_domains()                                 # domains

    def _build_neighbors(self):
        # cells in the same row, column or box
        neighbors = {}
        for r, c in self.X:
            peers = set()
            for i in range(SIZE):
                peers.add((r, i))
                peers.add((i, c))
            peers.update(box_cells(r, c))
            peers.discard((r, c))
            neighbors[(r, c)] = peers
        return neighbors

    def _init_domains(self):
        # given cell -> its value, empty cell -> 1..9
        domains = {}
        for r, c in self.X:
            v = self.board[r][c]
            domains[(r, c)] = {v} if v != 0 else set(range(1, SIZE + 1))
        return domains

    # constraints
    @staticmethod
    def satisfies(vi, vj):
        # neighbors must have different values
        return vi != vj

    def is_consistent(self, var, value, assignment):
        # no assigned neighbor has the same value
        return all(assignment.get(n) != value for n in self.neighbors[var])

    def initial_assignment(self):
        # the given numbers
        return {x: next(iter(d)) for x, d in self.D.items() if len(d) == 1}

    def copy_domains(self):
        # backup, used to undo changes in backtracking
        return {x: set(d) for x, d in self.D.items()}

    def has_empty_domain(self):
        return any(len(d) == 0 for d in self.D.values())

    def is_solved(self):
        return all(len(d) == 1 for d in self.D.values())

    def to_board(self):
        # cells with one value are filled, others stay 0
        board = [[0] * SIZE for _ in range(SIZE)]
        for (r, c), d in self.D.items():
            if len(d) == 1:
                board[r][c] = next(iter(d))
        return board
