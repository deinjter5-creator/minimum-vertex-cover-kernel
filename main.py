"""Exact minimum vertex cover for a batch of undirected graphs.

Reads the batch from the single file in /input (``<id>.in``) and writes one
answer per graph to ``/output/<id>.out``.  When /input holds no file (the
public sample check), it falls back to standard input / standard output.

Method: a minimum vertex cover is the complement of a maximum independent
set, so each graph is solved as a maximum independent set problem.

  1. Peel: a vertex with at most one neighbour left can always join some
     maximum independent set (take it, drop it and its neighbour).
  2. Split the remaining graph into connected components and solve each
     apart (disjoint unions would otherwise multiply the search).
  3. Per component, run a Tomita-style branch and bound for a maximum
     clique of the complement graph (= maximum independent set of the
     original), bounded by a greedy colouring of the complement (a clique
     cover of the original) and seeded with a greedy independent set that
     repeatedly takes a vertex of fewest neighbours.  Sparse components
     whose degrees vary are first relabelled in ascending degree order,
     which makes the greedy colouring noticeably tighter there.

All adjacency is held in Python-int bitmasks (N <= 40).  Standard library
only, no network.
"""

import os
import sys


def _mcq(adj, cadj, cand):
    """Size of a maximum clique of the complement graph restricted to cand.

    adj/cadj are the original/complement adjacency bitmasks; a clique of
    the complement is an independent set of the original.
    """
    # Greedy independent set: repeatedly take a vertex of fewest neighbours.
    rem = cand
    best = 0
    while rem:
        m = rem
        bv = -1
        bd = 99
        while m:
            b = m & -m
            v = b.bit_length() - 1
            m ^= b
            d = (adj[v] & rem).bit_count()
            if d < bd:
                bd = d
                bv = v
        best += 1
        rem &= ~(adj[bv] | (1 << bv))

    def expand(r, p):
        nonlocal best
        # Greedy colouring of the complement: verts[i] got colour cols[i],
        # so r + cols[i] bounds any clique through verts[i].
        verts = []
        cols = []
        vappend = verts.append
        cappend = cols.append
        q = p
        colour = 0
        while q:
            colour += 1
            avail = q
            while avail:
                b = avail & -avail
                v = b.bit_length() - 1
                vappend(v)
                cappend(colour)
                q ^= b
                avail &= ~b & ~cadj[v]
        for i in range(len(verts) - 1, -1, -1):
            if r + cols[i] <= best:
                return
            v = verts[i]
            newp = p & cadj[v]
            if newp:
                expand(r + 1, newp)
            elif r + 1 > best:
                best = r + 1
            p ^= 1 << v

    expand(0, cand)
    return best


def _solve_component(adj, cadj, comp, n):
    """Maximum independent set size inside one connected component."""
    k = comp.bit_count()
    if k <= 2:
        return k - 1 if k == 2 else k
    degs = []
    verts = []
    m = comp
    while m:
        b = m & -m
        v = b.bit_length() - 1
        m ^= b
        verts.append(v)
        degs.append((adj[v] & comp).bit_count())
    if sum(degs) <= 13 * k // 2 and max(degs) - min(degs) >= 4:
        # Sparse with varied degrees: relabel ascending by degree so the
        # colouring meets low-degree vertices first.
        order = sorted(range(k), key=degs.__getitem__)
        pos = [0] * n
        for new, old in enumerate(order):
            pos[verts[old]] = new
        sub = []
        for old in order:
            mm = adj[verts[old]] & comp
            s = 0
            while mm:
                b = mm & -mm
                s |= 1 << pos[b.bit_length() - 1]
                mm ^= b
            sub.append(s)
        full = (1 << k) - 1
        subc = [full ^ sub[v] ^ (1 << v) for v in range(k)]
        return _mcq(sub, subc, full)
    return _mcq(adj, cadj, comp)


def min_vertex_cover(adj, n):
    """Exact minimum vertex cover size of the graph given by adj bitmasks."""
    mask = (1 << n) - 1
    taken = 0  # independent-set vertices fixed by peeling
    while mask:
        m = mask
        low = -1
        while m:
            b = m & -m
            v = b.bit_length() - 1
            m ^= b
            if (adj[v] & mask).bit_count() <= 1:
                low = v
                break
        if low < 0:
            break
        taken += 1
        mask &= ~(adj[low] | (1 << low))
    if not mask:
        return n - taken
    full = (1 << n) - 1
    cadj = [full ^ adj[v] ^ (1 << v) for v in range(n)]
    alpha = taken
    rest = mask
    while rest:
        seed = rest & -rest
        comp = seed
        frontier = seed
        while frontier:
            nb = 0
            m = frontier
            while m:
                b = m & -m
                v = b.bit_length() - 1
                m ^= b
                nb |= adj[v]
            frontier = nb & rest & ~comp
            comp |= frontier
        rest &= ~comp
        alpha += _solve_component(adj, cadj, comp, n)
    return n - alpha


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    t = nums[0]
    i = 1
    out = []
    for _ in range(t):
        n = nums[i]
        m = nums[i + 1]
        i += 2
        adj = [0] * n
        for _ in range(m):
            u = nums[i]
            v = nums[i + 1]
            i += 2
            adj[u] |= 1 << v
            adj[v] |= 1 << u
        out.append(str(min_vertex_cover(adj, n)))
    return ("\n".join(out) + "\n").encode()


def main():
    name = None
    try:
        for entry in os.listdir("/input"):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is not None:
        with open("/input/" + name, "rb") as fh:
            data = fh.read()
        result = solve(data)
        os.makedirs("/output", exist_ok=True)
        with open("/output/" + name[:-3] + ".out", "wb") as fh:
            fh.write(result)
    else:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
