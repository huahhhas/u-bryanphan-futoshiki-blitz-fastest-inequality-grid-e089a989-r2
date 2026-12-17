import os
import sys
sys.setrecursionlimit(10000)

# Futoshiki solver: bitmask domains, queue-driven propagation.
# - a singleton value is removed from its row and column
# - an inequality a < b trims a below max(b) and b above min(a)
# - hidden singles in a row/column are assigned
# - branch on the cell with fewest remaining values (MRV), most
#   inequality neighbours first on ties

POP = [bin(i).count("1") for i in range(256)]
LOW = [0] * 256   # lowest set bit value (1-based), 0 if none
HIGH = [0] * 256  # highest set bit value (1-based), 0 if none
for _m in range(1, 256):
    _b = _m & -_m
    LOW[_m] = _b.bit_length()
    HIGH[_m] = _m.bit_length()
BELOW = [0] * 10  # mask of values < v
ABOVE = [0] * 10  # mask of values > v
for _v in range(10):
    BELOW[_v] = (1 << (_v - 1)) - 1 if _v >= 1 else 0
    ABOVE[_v] = 0xFF ^ ((1 << _v) - 1)


def solve_one(n, givens, ineqs):
    nn = n * n
    full = (1 << n) - 1
    # inequality adjacency: less[i] = cells that must be > i,
    # greater[i] = cells that must be < i
    less = [[] for _ in range(nn)]
    greater = [[] for _ in range(nn)]
    for a, b in ineqs:
        less[a].append(b)
        greater[b].append(a)
    degree = [len(less[i]) + len(greater[i]) for i in range(nn)]

    # Chain bounds: longest inequality chain ending/starting at a cell
    # bounds its value away from the extremes before search starts.
    lo_bound = [1] * nn
    hi_bound = [n] * nn
    for _ in range(nn):
        changed = False
        for a, b in ineqs:
            if lo_bound[b] < lo_bound[a] + 1:
                lo_bound[b] = lo_bound[a] + 1
                changed = True
            if hi_bound[a] > hi_bound[b] - 1:
                hi_bound[a] = hi_bound[b] - 1
                changed = True
        if not changed:
            break

    rows = [[r * n + c for c in range(n)] for r in range(n)]
    cols = [[r * n + c for r in range(n)] for c in range(n)]
    units = rows + cols
    peers = []
    for r in range(n):
        for c in range(n):
            peers.append([p for p in rows[r] + cols[c] if p != r * n + c])

    masks0 = [0] * nn
    for i in range(nn):
        g = givens[i]
        if g:
            masks0[i] = 1 << (g - 1)
        else:
            m = full & ABOVE[lo_bound[i] - 1] & BELOW[hi_bound[i] + 1]
            masks0[i] = m if m else full

    def propagate(masks, queue):
        inq = bytearray(nn)
        for i in queue:
            inq[i] = 1
        head = 0
        while True:
            while head < len(queue):
                i = queue[head]
                head += 1
                inq[i] = 0
                mi = masks[i]
                if mi == 0:
                    return False
                if mi & (mi - 1) == 0:
                    # singleton: remove value from row/column peers
                    notmi = ~mi
                    for p in peers[i]:
                        if p != i and masks[p] & mi:
                            nm = masks[p] & notmi
                            if nm == 0:
                                return False
                            masks[p] = nm
                            if not inq[p]:
                                inq[p] = 1
                                queue.append(p)
                # inequality bounds through this cell
                hi = HIGH[mi]
                lo = LOW[mi]
                for a in greater[i]:  # a < i : a below max(i)
                    nm = masks[a] & BELOW[hi]
                    if nm != masks[a]:
                        if nm == 0:
                            return False
                        masks[a] = nm
                        if not inq[a]:
                            inq[a] = 1
                            queue.append(a)
                for b in less[i]:  # i < b : b above min(i)
                    nm = masks[b] & ABOVE[lo]
                    if nm != masks[b]:
                        if nm == 0:
                            return False
                        masks[b] = nm
                        if not inq[b]:
                            inq[b] = 1
                            queue.append(b)
            # hidden singles: a value fitting one cell of a unit goes there
            found = False
            for unit in units:
                seen_once = 0
                seen_more = 0
                for i in unit:
                    m = masks[i]
                    seen_more |= seen_once & m
                    seen_once |= m
                singles = seen_once & ~seen_more
                if singles:
                    for i in unit:
                        hit = masks[i] & singles
                        if hit and masks[i] != hit:
                            if hit & (hit - 1):
                                return False
                            masks[i] = hit
                            if not inq[i]:
                                inq[i] = 1
                                queue.append(i)
                            found = True
                if seen_once != full:
                    return False
            if not found:
                return True

    def search(masks):
        # pick MRV cell
        best = -1
        best_cnt = 99
        best_deg = -1
        for i in range(nn):
            m = masks[i]
            if m & (m - 1):
                cnt = POP[m]
                if cnt < best_cnt or (cnt == best_cnt and degree[i] > best_deg):
                    best = i
                    best_cnt = cnt
                    best_deg = degree[i]
                    if cnt == 2 and degree[i] >= 4:
                        pass
        if best < 0:
            return masks
        m = masks[best]
        while m:
            bit = m & -m
            m ^= bit
            child = masks[:]
            child[best] = bit
            if propagate(child, [best]):
                got = search(child)
                if got is not None:
                    return got
        return None

    masks = masks0[:]
    if not propagate(masks, list(range(nn))):
        return None
    solved = search(masks)
    if solved is None:
        return None
    return [LOW[m] for m in solved]


def run(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 0
    t = nums[pos]
    pos += 1
    out_lines = []
    for _ in range(t):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        givens = nums[pos:pos + n * n]
        pos += n * n
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos], nums[pos + 1], nums[pos + 2], nums[pos + 3]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        sol = solve_one(n, givens, ineqs)
        for r in range(n):
            out_lines.append(" ".join(str(sol[r * n + c]) for c in range(n)))
    return "\n".join(out_lines) + "\n"


def main():
    inp = "/input"
    if os.path.isdir(inp):
        names = [f for f in os.listdir(inp) if f.endswith(".in")]
        if names:
            name = sorted(names)[0]
            with open(os.path.join(inp, name), "rb") as fh:
                data = fh.read()
            result = run(data)
            os.makedirs("/output", exist_ok=True)
            out_name = name[:-3] + ".out"
            with open(os.path.join("/output", out_name), "w") as fh:
                fh.write(result)
            return
    data = sys.stdin.buffer.read()
    sys.stdout.write(run(data))


if __name__ == "__main__":
    main()
