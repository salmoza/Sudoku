def build_actions(steps):
    # turn the raw steps into a short list of things to show
    acts, removed, rnd = [], 0, 1

    def flush():    # thousands of 'remove' events become one log line per AC-3 round
        nonlocal removed, rnd
        if removed:
            acts.append(("log", f"Round {rnd} / AC-3: pruned {removed}"))
            rnd, removed = rnd + 1, 0

    for ev in steps:
        kind = ev[0]
        if kind == "guess":
            flush()
            acts.append(("guess", ev[1], ev[2]))
        elif kind == "remove":
            removed += 1
        elif kind == "assign":
            flush()
            acts.append(("fill", ev[1], ev[2]))
        elif kind == "undo":
            flush()
            acts.append(("undo", ev[1]))
    flush()
    return acts


class Player:
    def __init__(self, root, view, log, on_done):
        self.root, self.view, self.log, self.on_done = root, view, log, on_done
        self.token = 0

    def stop(self):
        self.token += 1                     # pending ticks see a new token and quit

    def start(self, solution, steps):
        self.stop()
        self.tok, self.sol = self.token, solution
        self.acts, self.i, self.tail = build_actions(steps), 0, False
        self.delay = 90 if len(self.acts) < 150 else 15     # many steps: play faster
        self.tick()

    def tick(self):
        if self.tok != self.token:
            return
        if self.i >= len(self.acts):
            if self.tail:
                return self.on_done()
            self.tail = True    # fill what is still empty with the final answer, cell by cell
            b = self.view.board
            self.acts += [("fill", (r, c), self.sol[r][c]) for r in range(9) for c in range(9)
                          if self.sol[r][c] and b[r][c] != self.sol[r][c]]
            return self.tick()
        a = self.acts[self.i]
        self.i += 1
        delay = self.delay
        if a[0] == "log":
            self.log(a[1])
            delay = 300
        else:
            r, c = a[1]
            if a[0] == "undo":
                self.view.set_cell(r, c, 0)
                self.log(f"undo R{r+1}C{c+1}")
            else:
                guess = a[0] == "guess"
                self.view.set_cell(r, c, a[2], "guess" if guess else "ai")
                self.log(("guess " if guess else "") + f"R{r+1}C{c+1} = {a[2]}")
            self.view.cur = (r, c)
            self.view.draw()
        self.root.after(delay, self.tick)
