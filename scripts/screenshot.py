"""Save screenshots (and animated GIFs) by running the game in a 6502 emulator.

    python3 scripts\\screenshot.py LEVEL OUT.png [--frame N] [--at X,Y]
        [--input "FRAME:STATE ..."] [--gif FIRST:LAST] [--every N]
        [--hold MS] [--scale X,Y] [--sheet COLUMNS]

Runs the game as scripts\\frameTime.py does (gameStart, startLevel(LEVEL),
then gameLoop as a 64K IIe with no joystick; same LEVEL, --at and --input)
and saves the page the game shows after frame N (each waitVBL ends a
frame) as a PNG in the project's lo-res palette (imageConvert.py's). Not
part of the build. Needs build\\loresrescue.apple2 and its label file
build\\loresrescue.lbl (build.bat makes both).

--frame N       the frame to save (default 120: 2 seconds in)
--gif FIRST:LAST  an animated GIF of frames FIRST..LAST instead (OUT.gif),
                at the game's 60 frames per second, or every Nth (--every)
--hold MS       show the GIF's last frame MS milliseconds longer before it
                loops
--scale X,Y     pixels per lo-res pixel (default 14,8: 560x384, twice the
                Apple's 280x192, so the 4:3 screen keeps its shape)
--sheet COLUMNS a contact sheet of frames 0..--frame instead, numbered,
                small (every --every frames), to find the moment to save
"""

import argparse
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frameTime import Machine, ROOT, read_labels, read_levels, level_number, parse_input  # noqa: E402
from imageConvert import APPLE2_PALETTE        # noqa: E402


def screen_pixels(mem, base):
    """The 40x48 lo-res picture on the page at base ($400 or $800)."""
    rows = []
    for text_row in range(24):
        addr = base + 0x80 * (text_row % 8) + 0x28 * (text_row // 8)
        line = mem[addr:addr + 40]
        rows.append([b & 0x0F for b in line])  # top pixel: low nibble
        rows.append([b >> 4 for b in line])
    return rows


def picture(pixels, sx, sy):
    img = Image.new('P', (40, 48))
    img.putpalette([c for rgb in APPLE2_PALETTE for c in rgb])
    img.putdata([c for row in pixels for c in row])
    return img.resize((40 * sx, 48 * sy), Image.NEAREST)


def run(args):
    labels = read_labels(args.labels)
    names = read_levels(os.path.join(ROOT, 'src', 'levelDefs.asm'))
    level = level_number(args.level, names)
    inputs = parse_input(args.input)
    m = Machine(args.binary, labels)
    cpu = m.cpu
    m.poke('machineType', 0)
    m.poke('joystickFound', 0)
    m.call('gameStart')
    m.call('startLevel', a=level)
    if args.at:
        x, y = (int(v) for v in args.at.split(','))
        m.poke('playerStartX', x)
        m.poke('playerStartY', y)
        m.call('respawnPlayer')
    m.call('updateScrollOffset')
    m.call('drawScreen2')
    m.poke('screenPage', 0)

    wait = labels['waitVBL']
    quit_ = labels.get('quit')
    cpu.pc = labels['gameLoop']
    frame = 0
    step_input = 0
    while True:
        while step_input < len(inputs) and inputs[step_input][0] <= frame:
            m.set_input(inputs[step_input][1])
            step_input += 1
        if cpu.pc == wait:
            # the page just drawn, shown from this blank on
            base = 0x400 if m.peek('screenPage') == 0 else 0x800
            yield frame, screen_pixels(m.mem, base)
            frame += 1
            lo = cpu.pull()                     # RTS without the wait
            cpu.pc = (((cpu.pull() << 8) | lo) + 1) & 0xFFFF
            resume = cpu.pc
            m.call('soundTick')
            cpu.pc = resume
            continue
        if cpu.pc == quit_:
            sys.exit('the game quit (frame %d)' % frame)
        if cpu.pc >= 0xC000:
            sys.exit('called ROM / IO at $%04X (frame %d)' % (cpu.pc, frame))
        cpu.step()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('level')
    ap.add_argument('out')
    ap.add_argument('--frame', type=int, default=120)
    ap.add_argument('--at')
    ap.add_argument('--input')
    ap.add_argument('--gif')
    ap.add_argument('--every', type=int, default=1)
    ap.add_argument('--hold', type=int, default=0)
    ap.add_argument('--scale', default='14,8')
    ap.add_argument('--sheet', type=int)
    ap.add_argument('--binary', default=os.path.join(ROOT, 'build', 'loresrescue.apple2'))
    ap.add_argument('--labels', default=os.path.join(ROOT, 'build', 'loresrescue.lbl'))
    args = ap.parse_args()
    if not os.path.exists(args.labels):
        sys.exit('no %s: build with build.bat' % args.labels)
    sx, sy = (int(v) for v in args.scale.split(','))

    if args.gif:
        first, last = (int(v) for v in args.gif.split(':'))
        shots = []
        for frame, pixels in run(args):
            if frame >= first and (frame - first) % args.every == 0:
                shots.append(picture(pixels, sx, sy))
            if frame >= last:
                break
        # GIF times are in 1/100 s: carry the rounding so the total keeps
        # the game's speed (2 frames = 33 ms: 30, 40, 30, ...)
        durations, shown = [], 0
        for i in range(1, len(shots) + 1):
            end = round(i * args.every * 100 / 60) * 10
            durations.append(end - shown)
            shown = end
        durations[-1] += args.hold
        shots[0].save(args.out, save_all=True, append_images=shots[1:], loop=0,
                      duration=durations, optimize=False, disposal=1)
    elif args.sheet:
        small = []
        for frame, pixels in run(args):
            if frame % args.every == 0:
                small.append((frame, picture(pixels, 4, 3)))
            if frame >= args.frame:
                break
        cols = args.sheet
        w, h = 160, 144 + 12
        sheet = Image.new('RGB', (cols * w, (len(small) + cols - 1) // cols * h), (40, 40, 40))
        draw = ImageDraw.Draw(sheet)
        for i, (frame, img) in enumerate(small):
            x, y = i % cols * w, i // cols * h
            sheet.paste(img.convert('RGB'), (x, y + 12))
            draw.text((x + 2, y), str(frame), fill=(255, 255, 255))
        sheet.save(args.out)
    else:
        for frame, pixels in run(args):
            if frame >= args.frame:
                picture(pixels, sx, sy).save(args.out)
                break
    print(args.out)


if __name__ == '__main__':
    main()
