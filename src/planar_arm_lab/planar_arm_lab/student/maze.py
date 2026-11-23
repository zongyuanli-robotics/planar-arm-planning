
from .util import angleToIdx, idxToAngle


class Maze:
    def __init__(self, input_map, offsets, granularity):
        if (
            not input_map
            or not input_map[0]
            or any(len(row) != len(input_map[0]) for row in input_map)
        ):
            raise ValueError("Maze must be a nonempty rectangular grid")
        self.offsets, self.granularity = tuple(offsets), granularity
        self._map = [list(row) for row in input_map]
        self._start, self._objectives = None, set()
        for i, row in enumerate(self._map):
            for j, char in enumerate(row):
                q = idxToAngle((i, j), self.offsets, granularity)
                if char == "P":
                    if self._start is not None:
                        raise ValueError("Multiple start cells")
                    self._start = q
                elif char == ".":
                    self._objectives.add(q)
                elif char not in ("%", " "):
                    raise ValueError("Unknown map symbol")
        if self._start is None:
            raise ValueError("Maze has no start")
        self._edges = None
        self._explored = 0

    def getStart(self):
        return self._start

    def setStart(self, start):
        self._start = tuple(start)

    def getObjectives(self):
        return sorted(self._objectives)

    def setObjectives(self, objectives):
        self._objectives = {tuple(q) for q in objectives}

    def getDimensions(self):
        return (len(self._map), len(self._map[0]))

    def get_map(self):
        return [row[:] for row in self._map]

    def getStatesExplored(self):
        return self._explored

    def resetStatesExplored(self):
        self._explored = 0

    def getChar(self, alpha, beta):
        i, j = angleToIdx((alpha, beta), self.offsets, self.granularity)
        n, m = self.getDimensions()
        if not (0 <= i < n and 0 <= j < m):
            raise ValueError("Outside grid")
        return self._map[i][j]

    def isWall(self, alpha, beta):
        return self.getChar(alpha, beta) == "%"

    def isObjective(self, alpha, beta):
        return (alpha, beta) in self._objectives

    def isValidMove(self, alpha, beta):
        try:
            return not self.isWall(alpha, beta)
        except (ValueError, TypeError, OverflowError):
            return False

    def candidateNeighbors(self, alpha, beta):
        g = self.granularity
        if not self.isValidMove(alpha, beta):
            return []
        return [
            q
            for q in ((alpha + g, beta), (alpha - g, beta), (alpha, beta + g), (alpha, beta - g))
            if self.isValidMove(*q)
        ]

    def setSafeEdges(self, edges):
        self._edges = set(edges)

    def edgeAllowed(self, a, b):
        return tuple(b) in self.candidateNeighbors(*a) and (
            self._edges is None or tuple(sorted((tuple(a), tuple(b)))) in self._edges
        )

    def getNeighbors(self, alpha, beta):
        self._explored += 1
        return [
            q for q in self.candidateNeighbors(alpha, beta) if self.edgeAllowed((alpha, beta), q)
        ]

    def saveToFile(self, filename):
        from pathlib import Path

        Path(filename).write_text(
            "\n".join(
                "".join(self._map[i][j] for i in range(len(self._map)))
                for j in range(len(self._map[0]))
            )
            + "\n"
        )
        return True

    def isValidPath(self, path):
        if not isinstance(path, list) or not path:
            return "Path must be a nonempty list"
        try:
            if tuple(path[0]) != self._start:
                return "Wrong start"
            if any(len(q) != 2 or not self.isValidMove(*q) for q in path):
                return "Invalid state"
            if any(not self.edgeAllowed(a, b) for a, b in zip(path, path[1:])):
                return "Invalid edge"
            if not self.isObjective(*path[-1]):
                return "Not a goal"
        except (TypeError, ValueError):
            return "Malformed path"
        return "Valid"
