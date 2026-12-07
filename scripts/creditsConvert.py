#!/usr/bin/env python3
# creditsConvert.py: cut the wide end credits PNG into levels.
#
#   creditsConvert.py --id N --disk sprite.png credits.png creditsDefs.asm creditsLevels.asm
#
# The PNG is 48 rows high and any width of at least 40, in the level
# palette. The game's camera slowly pans right over it, from 40 black
# columns added here (so it follows a black screen) until everything has
# gone off the left side: it stops on a black screen (40 more columns added
# after the last one that isn't all black).
#
# Each level is 128 columns and starts 88 after the one before, so the
# first 40 columns of a level repeat the last 40 of the previous one: the
# game loads the next level when the camera gets there and the picture
# doesn't change. The last level is padded with black.
#
# The background is black and there are no markers (no player start, so
# lone white pixels are fine), only the paths of platforms, drips,
# geysers and bullets, drawn as in a level (see imageConvert.py). They
# move as usual but start over when the next level loads: those on screen
# then are listed on stderr. An object must fit in every level that shows
# any of it (an error otherwise: move it).
#
# Bad Disk spins: the game draws the yellow boss's sprite over him. He is
# found by looking for the sprite's first frame (the left 8x8 of --disk),
# which must be in the PNG exactly once, black corners included; otherwise
# he just doesn't spin (a warning on stderr).
#
# creditsDefs.asm:   CREDITS_COUNT (levels), CREDITS_END (the camera's last
#                    column in the last level), CREDITS_ID, CREDITS_DISK_X/Y
#                    (counting the 40 black columns; X = $7FFF: not found)
# creditsLevels.asm: a .proc creditsDataN per level (N from 0), for levels.asm

import argparse
import contextlib
import os.path
import sys

sys.dont_write_bytecode = True  # no scripts\__pycache__
import imageConvert as ic

SCREEN_W = 40
LEVEL_W = ic.LEVEL_W
STEP = LEVEL_W - SCREEN_W       # columns between level starts
BG = 0
DISK_SIZE = 8


def read_wide(infile):
    """pix[y][x] like read_level, with 40 black columns before and after"""
    w, h = ic.Image.open(infile).size
    if h != ic.LEVEL_H or w < SCREEN_W:
        raise ic.LevelError(f"credits must be {ic.LEVEL_H} high and at least {SCREEN_W} wide, got {w}x{h}")
    ic.LEVEL_W = w              # (its functions use the global width)
    pix = [[BG] * SCREEN_W + row for row in ic.read_level(infile)]
    used = max((x + 1 for row in pix for x, p in enumerate(row) if p != BG), default=SCREEN_W)
    pix = [(row + [BG] * SCREEN_W)[:used + SCREEN_W] for row in pix]   # end on black
    ic.LEVEL_W = used + SCREEN_W
    for y, row in enumerate(pix):
        if 'mark' in row:
            raise ic.LevelError(f"marker at ({row.index('mark') - SCREEN_W},{y}): the credits "
                                f"can only have paths")
    objects = ic.find_platforms(pix, BG)
    ic.LEVEL_W = LEVEL_W
    objects.sort(key=lambda o: (o['x'], o['y']))
    for row in pix:             # paths and objects: background, as in a level
        row[:] = [BG if p in ic.PATH_MARKERS else p for p in row]
    for o in objects:
        for x in range(o['x'], o['x'] + o['width']):
            pix[o['y']][x] = BG
    return pix, objects


def find_disk(pix, sprite, name):
    """Position of the sprite's first frame in the picture, or None"""
    im = ic.Image.open(sprite).convert('RGB')
    frame = [[ic.APPLE2_PALETTE.index(im.getpixel((x, y))) for x in range(DISK_SIZE)]
             for y in range(DISK_SIZE)]
    found = [(x, y) for y in range(ic.LEVEL_H - DISK_SIZE + 1)
             for x in range(len(pix[0]) - DISK_SIZE + 1)
             if all(pix[y + j][x:x + DISK_SIZE] == frame[j] for j in range(DISK_SIZE))]
    if len(found) == 1:
        return found[0]
    print(f"{name}: Bad Disk won't spin: found {len(found)} exact copies of the first frame of "
          f"{os.path.basename(sprite)}, need 1", file=sys.stderr)
    return None


def span(o):
    """First and last column the object ever covers"""
    if o['type'] == 'OBJ_HPLAT':
        return o['min'], o['max'] + o['width'] - 1
    if o['type'] == 'OBJ_BULLET':
        return min(o['min'], o['max']), max(o['min'], o['max'])
    return o['x'], o['x'] + o['width'] - 1


def slice_objects(objects, start):
    """The objects in the level starting at column start, in its columns"""
    out = []
    for o in objects:
        left, right = span(o)
        if right < start or left >= start + LEVEL_W:
            continue
        if left < start or right >= start + LEVEL_W:
            raise ic.LevelError(f"{o['type']} covering columns {left - SCREEN_W}..{right - SCREEN_W}, row "
                                f"{o['y']}, is cut by the level covering columns {start - SCREEN_W}.."
                                f"{start + LEVEL_W - 1 - SCREEN_W}: move it")
        o = dict(o, x=o['x'] - start)
        if o['type'] in ('OBJ_HPLAT', 'OBJ_BULLET'):
            o['min'] -= start
            o['max'] -= start
        out.append(o)
    return out


def main():
    ap = argparse.ArgumentParser(description="Cut the wide credits PNG into levels")
    ap.add_argument("--id", type=int, required=True, help="levelId of every credits level")
    ap.add_argument("--disk", required=True, help="Bad Disk's sprite PNG (first frame on the left)")
    ap.add_argument("infile")
    ap.add_argument("defs")
    ap.add_argument("levels")
    a = ap.parse_args()
    name = os.path.basename(a.infile)
    try:
        pix, objects = read_wide(a.infile)
        width = len(pix[0])
        disk = find_disk(pix, a.disk, name) or (0x7FFF, 0)
        count = 1 + max(0, -(-(width - LEVEL_W) // STEP))
        for row in pix:
            row += [BG] * (STEP * count + SCREEN_W - width)

        with open(a.levels, 'w') as f, contextlib.redirect_stdout(f):
            print(f"; Generated by creditsConvert.py from {name}: don't edit, edit the PNG")
            for n in range(count):
                start = n * STEP
                part = slice_objects(objects, start)
                print(f"\n.proc creditsData{n}")
                ic.write_level_asm(a.infile, a.id, BG, None, BG, 0, 0, 0xFF, part,
                                   [row[start:start + LEVEL_W] for row in pix])
                print(".endproc")
                if n:
                    live = [f"{o['type'][4:].lower()} ({o['x'] + start - SCREEN_W},{o['y']})"
                            for o in part if span(o)[0] < SCREEN_W]
                    if live:
                        print(f"{name}: on screen when level {n + 1} of {count} loads (they start "
                              f"over): {', '.join(live)}", file=sys.stderr)
        with open(a.defs, 'w') as f:
            print(f"; Generated by creditsConvert.py from {name}: don't edit, edit the PNG", file=f)
            print(f"CREDITS_COUNT = {count}", file=f)
            print(f"CREDITS_END = {width - SCREEN_W - (count - 1) * STEP}", file=f)
            print(f"CREDITS_ID = {a.id}", file=f)
            print(f"CREDITS_DISK_X = {disk[0]}", file=f)
            print(f"CREDITS_DISK_Y = {disk[1]}", file=f)
    except ic.LevelError as e:
        sys.exit(f"{a.infile}: {e}")


if __name__ == '__main__':
    main()
