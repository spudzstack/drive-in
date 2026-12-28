"""Flow-field pathfinding: one search from the player's cell guides every enemy."""

from math import floor, hypot


class FlowField:
    def __init__(self, half, boxes, clearance=0.55):
        self.half = half
        self.n = n = half * 2
        self.free = [
            not any(
                b.min_x - clearance < x < b.max_x + clearance
                and b.min_z - clearance < z < b.max_z + clearance
                for b in boxes
            )
            for z in (c + 0.5 - half for c in range(n))
            for x in (c + 0.5 - half for c in range(n))
        ]
        # Neighbour lists are precomputed so that each search stays cheap.
        self.adjacent = [self._neighbours(i, diagonal=False) for i in range(n * n)]
        self.around = [self._neighbours(i, diagonal=True) for i in range(n * n)]
        self.dist = [-1] * (n * n)
        self.target = None

    def _is_free(self, cx, cz):
        return 0 <= cx < self.n and 0 <= cz < self.n and self.free[cz * self.n + cx]

    def _neighbours(self, i, diagonal):
        cz, cx = divmod(i, self.n)
        found = []
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            if not self._is_free(cx + dx, cz + dz):
                continue
            if dx and dz:
                if not diagonal:
                    continue
                # Don't cut corners, unless escaping from a blocked cell.
                if self.free[i] and not (self._is_free(cx + dx, cz) and self._is_free(cx, cz + dz)):
                    continue
            found.append((cz + dz) * self.n + cx + dx)
        return found

    def cell(self, x, z):
        cx = min(max(floor(x + self.half), 0), self.n - 1)
        cz = min(max(floor(z + self.half), 0), self.n - 1)
        return cz * self.n + cx

    def update(self, x, z):
        """Point the field at (x, z), or at the nearest free cells if it is blocked."""
        cell = self.cell(x, z)
        if cell == self.target:
            return
        self.target = cell
        frontier = [cell] if self.free[cell] else self._nearest_free(cell)
        dist = self.dist = [-1] * (self.n * self.n)
        for i in frontier:
            dist[i] = 0
        step = 0
        while frontier:
            step += 1
            reached = []
            for i in frontier:
                for j in self.adjacent[i]:
                    if dist[j] < 0:
                        dist[j] = step
                        reached.append(j)
            frontier = reached

    def _nearest_free(self, cell):
        cz, cx = divmod(cell, self.n)
        for r in range(1, self.n):
            ring = [
                (cz + dz) * self.n + cx + dx
                for dz in range(-r, r + 1) for dx in range(-r, r + 1)
                if max(abs(dx), abs(dz)) == r and self._is_free(cx + dx, cz + dz)
            ]
            if ring:
                return ring
        return []

    def direction(self, x, z):
        """Unit (dx, dz) to walk from a position, or None when already there."""
        i = self.cell(x, z)
        here = self.dist[i]
        options = [j for j in self.around[i] if self.dist[j] >= 0 and (here < 0 or self.dist[j] < here)]
        if not options:
            return None
        cz, cx = divmod(min(options, key=self.dist.__getitem__), self.n)
        dx = cx + 0.5 - self.half - x
        dz = cz + 0.5 - self.half - z
        length = hypot(dx, dz) or 1
        return dx / length, dz / length
