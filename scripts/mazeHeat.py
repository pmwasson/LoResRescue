"""Heat map of a maze level: recolor its walls by how far the player is
from the exit (cold to hot), as a copy for planning (never the level PNG).

    python3 mazeHeat.py level.png out.png [--wall 9] [--equal] [--big]

The player's moves are simulated from the start with game.asm's physics
(the jump table, acceleration, coyote time, jump buffer, wrapping columns,
the top row as a ceiling), trying a fixed set of moves from every place
the player can stand. Each standing place gets its time to the exit (the
fastest way, full speed; the exit = falling off the bottom), and each wall
pixel the time of the passage beside it: a wall between two passages takes
the colder one, so a warm wall never shows before the player is there.

Bands (wall colors, cold to hot: purple, dark blue, medium blue, light
blue, orange): by default split at each checkpoint's time to the exit, so
the walls turn warmer as each checkpoint is reached (N checkpoints give
N + 1 bands, at most 4 checkpoints; fewer bands keep the hot end of the
list); --equal splits the time into 4 equal bands.

The background and spike colors are read from the level's markers (2x2:
the pixel left of it; a lone pixel: the pixel left of it). Checkpoints and
markers count as open (a checkpoint goes away when touched), the spike
color kills, every other color is solid. Only pixels of the --wall color
are recolored. --big also writes out_big.png at 8x, as RGB.

The moves tried start from standing still, so a move that only works from
a running start can be missed; the report says if a place can't reach the
exit."""

import argparse, heapq
from PIL import Image

W, H = 128, 48
MARK, START, CHECKPOINT_COLOR = 16, 15, 13
OPEN_EXTRA = {MARK, START, CHECKPOINT_COLOR, 17, 18}   # markers, start, checkpoints, paths
COLD_TO_HOT = [3, 2, 6, 7, 9]   # purple, dark blue, medium blue, light blue, orange

# Physics, from game.asm (jumpVelLo/Hi, ACCEL, DECEL, MAX_VX, ...)
LO = [0x86,0x8D,0x94,0x9A,0xA0,0xA7,0xAE,0xB4,0xBA,0xC1,0xC8,0xCE,
      0xD4,0xDB,0xE2,0xE8,0xEE,0xF5,0xFC,0x02,0x0C,0x15,0x1E,0x28,
      0x32,0x3B,0x44,0x4E,0x58,0x61,0x6A,0x74,0x7E,0x80,0x80]
HI = [0xFF] * 19 + [0] * 16
JV = [((h << 8) | l) - (0x10000 if h & 0x80 else 0) for l, h in zip(LO, HI)]
JUMP_LEN, CUT_IDX, FALL_IDX, COYOTE, BUFFER = 35, 11, 19, 6, 8
ACCEL, DECEL, MAXVX, TERM = 6, 4, 0x2B, 0x80


class Level:
    def __init__(self, path):
        im = Image.open(path)
        if im.size != (W, H) or im.mode != "P":
            raise SystemExit(f"{path}: need a {W}x{H} indexed PNG")
        self.image = im
        px = im.load()
        self.grid = [[px[x, y] for x in range(W)] for y in range(H)]
        self.bg, self.spike = self.marker_colors()
        starts = [(x, y) for y in range(H) for x in range(W) if self.grid[y][x] == START]
        if not starts:
            raise SystemExit(f"{path}: no white start pixel")
        self.start = starts[0]

    def marker_colors(self):
        """Background (left of the 2x2 marker) and spike color (left of a
        lone marker pixel that isn't a switch end); None if none"""
        g, seen, bg, spike = self.grid, set(), None, None
        for y in range(H):
            for x in range(W):
                if g[y][x] != MARK or (x, y) in seen:
                    continue
                group, todo = [], [(x, y)]
                seen.add((x, y))
                while todo:
                    cx, cy = todo.pop()
                    group.append((cx, cy))
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < W and 0 <= ny < H and g[ny][nx] == MARK and (nx, ny) not in seen:
                            seen.add((nx, ny)); todo.append((nx, ny))
                xs = {p[0] for p in group}; ys = {p[1] for p in group}
                left = min(xs)
                if len(group) == 4 and len(xs) == 2 and len(ys) == 2:
                    bg = g[min(ys)][left - 1]
                elif len(group) == 1:
                    lone = [(x + dx, y + dy) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
                            if 0 <= x + dx < W and 0 <= y + dy < H and g[y + dy][x + dx] == MARK]
                    if not lone:
                        spike = g[y][left - 1]
        if bg is None:
            raise SystemExit("no 2x2 background marker")
        return bg, spike

    def cell(self, x, y):
        if y >= H:
            return "open"
        c = self.grid[y][x % W]
        if c == self.bg or c in OPEN_EXTRA:
            return "open"
        return "spike" if c == self.spike else "solid"


def tick(lv, s, inp, prevj):
    """One game tick, in playerUpdate's order. s = [x, xlo, y, ylo, vx,
    jumpIdx, ground, rising, coyote, buffer]; inp = (dir -1/0/1, jump
    held). Returns 'fell', 'dead' or None"""
    x, xlo, y, ylo, vx, ji, gr, ri, co, bf = s
    hit = [False]

    def solid(cx, cy):
        k = lv.cell(cx, cy)
        if k == "spike":
            hit[0] = True
        return k != "open"

    d, j = inp
    if d == 1:                                      # playerUpdateVX
        vx = vx + ACCEL + DECEL if vx < 0 else min(vx + ACCEL, MAXVX)
    elif d == -1:
        vx = vx - ACCEL - DECEL if vx > 0 else max(vx - ACCEL, -MAXVX)
    else:
        vx = max(vx - DECEL, 0) if vx > 0 else min(vx + DECEL, 0)
    if vx:                                          # playerMoveX
        nx = (x << 8 | xlo) + vx
        ncol = (nx >> 8) % W
        if ncol == x:
            xlo = nx & 0xFF
        elif solid(ncol, y):
            xlo = 0xFF if vx > 0 else 0
            vx = 0
        else:
            x, xlo = ncol, nx & 0xFF
    if gr and not solid(x, y + 1):                  # playerCheckWalkOff
        gr, ji, co = False, FALL_IDX, COYOTE
    if j and not prevj:                             # playerHandleJump
        bf = BUFFER
    if bf and (gr or co):
        ji, co, bf, gr, ri = 0, 0, 0, False, True
    if bf:
        bf -= 1
    if co:
        co -= 1
    if ri:
        if ji >= CUT_IDX:
            ri = False
        elif not j:
            ji, ri = CUT_IDX, False
    fell = False
    if not gr:                                      # playerStepY
        if ji < JUMP_LEN:
            v = JV[ji]; ji += 1
        else:
            v = TERM
        ny = (y << 8 | ylo) + v
        nrow = ny >> 8
        if nrow == y:
            ylo = ny & 0xFF
        elif v >= 0:
            if solid(x, nrow):
                ylo, gr, ri, ji = 0, True, False, 255
            else:
                y, ylo = nrow, ny & 0xFF
                fell = y >= H
        elif nrow < 0 or solid(x, nrow):
            ylo, ji, ri = 0, FALL_IDX, False
        else:
            y, ylo = nrow, ny & 0xFF
    s[:] = [x, xlo, y, ylo, vx, ji, gr, ri, co, bf]
    if hit[0]:
        return "dead"
    return "fell" if fell else None


# Moves tried from standing still at subpixel xlo: run d0 for n ticks,
# then (r = None) keep walking, or jump held for r ticks steering d1,
# switching to d2 after k ticks in the air. A move ends on landing
MOVES = []
for xlo in (0x00, 0xFF):
    for d0, n in [(0, 0)] + [(d, nn) for d in (-1, 1) for nn in (2, 6, 12, 24)]:
        for r in (None, 3, 99):
            for d1 in (-1, 0, 1):
                for d2, k in [(d1, 0)] + [(dd, kk) for dd in (-1, 0, 1) if dd != d1 for kk in (4, 10, 18)]:
                    if r is None and (d1 != d0 or k):
                        continue
                    MOVES.append((xlo, d0, n, r, d1, d2, k))


def run_move(lv, x, y, xlo, d0, n, r, d1, d2, k):
    """(standing place or ('EXIT', column), ticks), or None (died / never landed)"""
    s = [x, xlo, y, 0, 0, 255, True, False, 0, 0]
    prevj, air, left = False, 0, False
    for t in range(1, 400):
        if r is None:
            inp = (d0, False)
        elif t <= n:
            inp = (d0, False)
        else:
            inp = (d1 if air < k or k == 0 else d2, t - n <= r)
        res = tick(lv, s, inp, prevj)
        prevj = inp[1]
        if res == "dead":
            return None
        if res == "fell":
            return ("EXIT", s[0]), t
        if not s[6]:
            left = True; air += 1
        elif left:
            return (s[0], s[2]), t
        if r is None and t > n and not left and s[4] == 0:   # walked and stopped
            return (s[0], s[2]), t
    return None


def build_graph(lv):
    """{standing place: {next place: ticks}} for every place reachable from the start"""
    sx, sy = lv.start
    s = [sx, 0, sy, 0, 0, FALL_IDX, False, False, 0, 0]
    if lv.cell(sx, sy + 1) != "open":
        s[5], s[6] = 255, True
    for _ in range(400):
        if s[6]:
            break
        tick(lv, s, (0, False), False)
    first = (s[0], s[2])
    graph, todo = {}, [first]
    while todo:
        node = todo.pop()
        if node in graph:
            continue
        out = {}
        for m in MOVES:
            res = run_move(lv, node[0], node[1], *m)
            if res and (res[0] not in out or res[1] < out[res[0]]):
                out[res[0]] = res[1]
        graph[node] = out
        todo += [m for m in out if m[0] != "EXIT" and m not in graph]
    return first, graph


def spread(seed, allowed):
    """Smallest seed value + 6 per pixel step through allowed pixels"""
    val, pq = {}, [(d, n) for n, d in seed.items()]
    heapq.heapify(pq)
    while pq:
        d, (x, y) = heapq.heappop(pq)
        if (x, y) in val:
            continue
        val[(x, y)] = d
        for nx, ny in (((x + 1) % W, y), ((x - 1) % W, y), (x, y + 1), (x, y - 1)):
            if 0 <= ny < H and (nx, ny) not in val and (nx, ny) not in seed and allowed(nx, ny):
                heapq.heappush(pq, (d + 6, (nx, ny)))
    return val


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("level")
    ap.add_argument("out")
    ap.add_argument("--wall", type=int, default=9, help="wall color to recolor (default 9, orange)")
    ap.add_argument("--equal", action="store_true", help="4 equal time bands instead of the checkpoints")
    ap.add_argument("--big", action="store_true", help="also write an 8x RGB copy")
    a = ap.parse_args()

    lv = Level(a.level)
    first, graph = build_graph(lv)

    # time to the exit from every standing place (reverse Dijkstra)
    rev = {}
    for p, g in graph.items():
        for q, t in g.items():
            rev.setdefault(q, []).append((p, t))
    dist = {}
    for q in rev:
        if q[0] == "EXIT":
            for p, t in rev[q]:
                dist[p] = min(t, dist.get(p, 1e9))
    if not dist:
        raise SystemExit("no way to the exit (falling off the bottom) from the start")
    pq = [(d, n) for n, d in dist.items()]
    heapq.heapify(pq)
    while pq:
        d, n = heapq.heappop(pq)
        if d > dist[n]:
            continue
        for p, t in rev.get(n, ()):
            if d + t < dist.get(p, 1e9):
                dist[p] = d + t
                heapq.heappush(pq, (d + t, p))
    stuck = [n for n in graph if n not in dist]
    if stuck:
        print(f"warning: {len(stuck)} places with no way to the exit, e.g. {sorted(stuck)[:8]}")

    g = lv.grid
    wall = lambda x, y: g[y][x % W] == a.wall
    openv = spread(dist, lambda x, y: not wall(x, y))
    seed = {}
    for y in range(H):
        for x in range(W):
            if wall(x, y):
                ns = [openv[(nx % W, ny)] for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                      if 0 <= ny < H and (nx % W, ny) in openv]
                if not ns:
                    ns = [openv[(nx % W, ny)] for nx in (x - 1, x + 1) for ny in (y - 1, y + 1)
                          if 0 <= ny < H and (nx % W, ny) in openv]
                if ns:
                    seed[(x, y)] = max(ns)          # shared wall: the colder side
    wallv = spread(seed, wall)

    worst = max(dist.values())
    if a.equal:
        limits = [worst * 3 / 4, worst / 2, worst / 4]
    else:
        # checkpoint = a yellow column with 2 markers under it: its base
        bases = [(x, y + 2) for x in range(W) for y in range(H - 2)
                 if g[y][x] == CHECKPOINT_COLOR and g[y + 1][x] != CHECKPOINT_COLOR]
        limits = sorted((dist.get(b, openv.get(b)) for b in bases if b in dist or b in openv), reverse=True)
        if len(limits) + 1 > len(COLD_TO_HOT):
            raise SystemExit(f"{len(limits)} checkpoints: at most {len(COLD_TO_HOT) - 1} (use --equal)")
        print("checkpoints:", ", ".join(f"{b} {dist.get(b, openv.get(b)) / 60:.1f} s"
                                         for b in sorted(bases, key=lambda b: -dist.get(b, openv.get(b, 0)))))
    colors = COLD_TO_HOT[len(COLD_TO_HOT) - len(limits) - 1:]   # fewer bands: keep the hot end

    px = lv.image.load()
    count = [0] * len(colors)
    for y in range(H):
        for x in range(W):
            if wall(x, y) and (x, y) in wallv:
                band = sum(1 for lim in limits if wallv[(x, y)] < lim)
                px[x, y] = colors[band]
                count[band] += 1
    lv.image.save(a.out)
    if a.big:
        big = a.out[:-4] + "_big.png" if a.out.lower().endswith(".png") else a.out + "_big.png"
        lv.image.convert("RGB").resize((W * 8, H * 8), Image.NEAREST).save(big)
    print(f"start {dist[first] / 60:.1f} s from the exit, farthest {worst / 60:.1f} s; "
          f"band limits (s): {[round(lim / 60, 1) for lim in limits]}; wall pixels cold to hot: {count}")


if __name__ == "__main__":
    main()
