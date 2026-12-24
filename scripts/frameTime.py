"""Time the game's frames by running its real code in a 6502 emulator.

    python3 scripts\\frameTime.py LEVEL [--frames N] [--at X,Y]
        [--input "FRAME:STATE ..."] [--top N] [--csv FILE]

LEVEL is a level number or a name from the LEVEL_* enum in
src/levelDefs.asm (purple_3, LEVEL_PURPLE_3 or 15). Needs the build's
build\\loresrescue.apple2 and its label file build\\loresrescue.lbl (made
by build.bat: cl65 -g ... -Ln loresrescue.lbl).

How it runs: it starts a game (gameStart), then startLevel(LEVEL), as an
emulated 64K IIe (machineType IIe, no joystick), and runs gameLoop. Each
call of waitVBL ends a frame: the cycles since the last one are that
frame's work (gameTick + drawing), which must fit in a frame, 17,030
cycles (65 x 262), or the frame is dropped (the debug build's spill
flash). waitVBL's wait is skipped, but not its cost:
  - sound latency: waitVBL toggles the speaker between its checks for
    the blank, so it notices the blank up to one soundStep late (about
    soundPitch x 5 cycles, ~900 for the ride sound), and the next frame
    starts that much later. Counted at its worst: the next frame's
    budget is 17,030 minus the step of the sound playing at the wait.
  - soundTick (run after the blank begins) is run and counted in the
    next frame, so sounds end as in the game.

--at X,Y        start the player there instead of the level's start
--input         what is held from each frame on, e.g.
                "0:right 60:right+jump 64:right 200:none" (left, right,
                jump, combined with +; none = nothing)
--top N         the N slowest frames, each with its slowest procedures
                (inclusive cycles: a procedure's callees count in it);
                always printed: the average per frame of the slowest
                procedures (frame 0, the level start, left out)
--csv FILE      every frame's cycles, player position and slowest proc

Cycle counts are the 6502's (page crossings and taken branches
included); the IIe's memory refresh isn't modeled. Not modeled: sound
timing, the paddle and the IIc / IIgs differences.
"""

import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu6502 import CPU                         # noqa: E402

FRAME_CYCLES = 65 * 262                         # 17,030 on a IIe
SOUND_STEP_EXTRA = 30                           # soundStep + waitVBL's check, beyond the delay loop
HEADER = 0x3A                                   # start2000.cfg's EXEHDR
LOAD = 0x2000
SENTINEL = 0xFFF0                               # return address of call()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_labels(path):
    labels = {}
    for line in open(path):
        m = re.match(r'al\s+([0-9A-Fa-f]+)\s+\.(\S+)', line)
        if m:
            labels.setdefault(m.group(2), int(m.group(1), 16))
    return labels


def read_levels(path):
    names = []
    inside = False
    for line in open(path):
        line = line.split(';')[0].strip()
        if line == '.enum':
            inside = True
        elif line == '.endenum':
            break
        elif inside and re.fullmatch(r'LEVEL_\w+', line):
            names.append(line)
    return names


def level_number(arg, names):
    if arg.isdigit():
        return int(arg)
    key = arg.upper()
    if not key.startswith('LEVEL_'):
        key = 'LEVEL_' + key
    if key not in names:
        sys.exit('unknown level %s (known: %s)' % (arg, ', '.join(n[6:].lower() for n in names)))
    return names.index(key)


def parse_input(text):
    steps = []
    for item in (text or '').split():
        frame, state = item.split(':')
        held = set() if state == 'none' else set(state.split('+'))
        bad = held - {'left', 'right', 'jump'}
        if bad:
            sys.exit('unknown input %s' % ', '.join(sorted(bad)))
        steps.append((int(frame), held))
    return sorted(steps, key=lambda s: s[0])


class Machine:
    KEY_CODES = {'left': 0x88, 'right': 0x95}   # KEY_LEFT / KEY_RIGHT

    def __init__(self, binary, labels):
        self.mem = bytearray(0x10000)
        data = open(binary, 'rb').read()[HEADER:]
        self.mem[LOAD:LOAD + len(data)] = data
        self.L = labels
        self.held = set()
        self.key = 0                            # last key (bit 7 = new)
        self.cpu = CPU(self.mem, self.io_read, self.io_write)

    # Apple II soft switches
    def io_read(self, addr):
        if addr == 0xC000:                      # KBD
            return self.key
        if addr == 0xC010:                      # KBDSTRB: clear; bit 7 = any key down
            self.key &= 0x7F
            return 0x80 if self.held & {'left', 'right'} else 0
        if addr == 0xC061:                      # BUTTON0
            return 0x80 if 'jump' in self.held else 0
        if addr == 0xC019:                      # RDVBLBAR: IIe, not in blank
            return 0x80
        return 0

    def io_write(self, addr, value):
        pass

    def set_input(self, held):
        new = [d for d in ('left', 'right') if d in held and d not in self.held]
        self.held = set(held)
        if new:
            self.key = self.KEY_CODES[new[0]] | 0x80

    def peek(self, name):
        return self.mem[self.L[name]]

    def poke(self, name, value):
        self.mem[self.L[name]] = value & 0xFF

    def call(self, name, a=0, x=0, y=0, limit=5_000_000):
        cpu = self.cpu
        cpu.a, cpu.x, cpu.y = a, x, y
        ret = SENTINEL - 1
        cpu.push(ret >> 8)
        cpu.push(ret)
        cpu.pc = self.L[name]
        start = cpu.cycles
        while cpu.pc != SENTINEL:
            cpu.step()
            if cpu.cycles - start > limit:
                sys.exit('%s did not return' % name)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('level')
    ap.add_argument('--frames', type=int, default=600)
    ap.add_argument('--at')
    ap.add_argument('--input')
    ap.add_argument('--top', type=int, default=5)
    ap.add_argument('--csv')
    ap.add_argument('--binary', default=os.path.join(ROOT, 'build', 'loresrescue.apple2'))
    ap.add_argument('--labels', default=os.path.join(ROOT, 'build', 'loresrescue.lbl'))
    args = ap.parse_args()

    if not os.path.exists(args.labels):
        sys.exit('no %s: build with build.bat (cl65 -g ... -Ln loresrescue.lbl)' % args.labels)
    if os.path.getmtime(args.labels) < os.path.getmtime(args.binary) - 2:
        print('warning: the label file is older than the binary', file=sys.stderr)
    labels = read_labels(args.labels)
    names = read_levels(os.path.join(ROOT, 'src', 'levelDefs.asm'))
    level = level_number(args.level, names)
    inputs = parse_input(args.input)

    m = Machine(args.binary, labels)
    cpu = m.cpu
    byaddr = {}
    for name, addr in labels.items():
        if not name.startswith('__'):
            byaddr.setdefault(addr, name)

    # main without the machine checks: a IIe (machineType 0), no joystick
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

    # Run gameLoop; waitVBL ends a frame (skipped: returns at once)
    wait = labels['waitVBL']
    quit_ = labels.get('quit')
    cpu.pc = labels['gameLoop']
    frames = []                                 # (cycles, x, y, procs)
    stack = []                                  # (target, start cycles, sp)
    procs = {}
    mark = cpu.cycles
    budget = FRAME_CYCLES
    step_input = 0
    while len(frames) < args.frames:
        while step_input < len(inputs) and inputs[step_input][0] <= len(frames):
            m.set_input(inputs[step_input][1])
            step_input += 1
        pc = cpu.pc
        if pc == wait:
            frames.append((cpu.cycles - mark, m.peek('playerXHi'), m.peek('playerYHi'), procs,
                           budget))
            procs = {}
            lo = cpu.pull()                     # RTS without running it
            cpu.pc = (((cpu.pull() << 8) | lo) + 1) & 0xFFFF
            while stack and stack[-1][2] < cpu.sp:
                stack.pop()
            latency = 0
            voice = 'sound' if m.peek('soundTicks') else 'note'     # (as waitVBL picks it)
            if m.peek(voice + 'Ticks'):         # a soundStep: its delay loop + the check
                latency = (m.peek(voice + 'Pitch') or 256) * 5 + SOUND_STEP_EXTRA
            budget = FRAME_CYCLES - latency
            mark = cpu.cycles
            resume = cpu.pc
            m.call('soundTick')                 # (counted in the next frame)
            cpu.pc = resume
            continue
        if pc == quit_:
            sys.exit('the game quit (frame %d)' % len(frames))
        if pc >= 0xC000:
            sys.exit('called ROM / IO at $%04X (frame %d)' % (pc, len(frames)))
        op = m.mem[pc]
        before = cpu.cycles
        cpu.step()
        if op == 0x20:                          # JSR
            stack.append((cpu.pc, before, cpu.sp))
        elif op == 0x60:                        # RTS: close what it returned from
            while stack and stack[-1][2] < cpu.sp:
                target, start, _ = stack.pop()
                procs[target] = procs.get(target, 0) + cpu.cycles - start

    # Report
    cyc = [f[0] for f in frames]
    over = [i for i, f in enumerate(frames) if f[0] > f[4]]
    print('%s (level %d), %d frames: average %d cycles (%d%%), max %d (%d%%), %d over budget'
          ' (%d, less the sound latency)'
          % (names[level][6:].lower(), level, len(cyc), sum(cyc) // len(cyc),
             100 * sum(cyc) // len(cyc) // FRAME_CYCLES, max(cyc), 100 * max(cyc) // FRAME_CYCLES,
             len(over), FRAME_CYCLES))
    tight = sorted(range(1, len(frames)), key=lambda i: frames[i][4] - frames[i][0])[:1]
    for i in tight:
        print('least room: frame %d, %d cycles of a %d budget (%d to spare)'
              % (i, frames[i][0], frames[i][4], frames[i][4] - frames[i][0]))
    if over:
        runs, start = [], over[0]
        for a, b in zip(over, over[1:] + [None]):
            if b != a + 1:
                runs.append((start, a))
                start = b
        print('over budget: ' + ', '.join(('%d' % s) if s == e else '%d-%d' % (s, e) for s, e in runs))
    total = {}
    for c, x, y, p, _ in frames[1:]:               # (frame 0: the level start)
        for a, n in p.items():
            total[a] = total.get(a, 0) + n
    count = max(len(frames) - 1, 1)
    top = sorted(total.items(), key=lambda kv: -kv[1])[:12]
    print('average per frame: ' + ', '.join('%s %d' % (byaddr.get(a, '$%04X' % a), n // count)
                                            for a, n in top))
    worst = sorted(range(len(cyc)), key=lambda i: -cyc[i])[:args.top]
    for i in sorted(worst):
        c, x, y, p, b = frames[i]
        top = sorted(p.items(), key=lambda kv: -kv[1])[:8]
        print('frame %4d: %5d cycles (%3d%%), budget %d, player (%d,%d)'
              % (i, c, 100 * c // FRAME_CYCLES, b, x, y))
        print('    ' + ', '.join('%s %d' % (byaddr.get(a, '$%04X' % a), n) for a, n in top))
    if args.csv:
        with open(args.csv, 'w') as f:
            f.write('frame,cycles,percent,budget,x,y,slowest\n')
            for i, (c, x, y, p, b) in enumerate(frames):
                skip = {labels['gameTick']}
                slow = max(((n, a) for a, n in p.items() if a not in skip), default=(0, 0))
                f.write('%d,%d,%d,%d,%d,%d,%s\n' % (i, c, 100 * c // FRAME_CYCLES, b, x, y,
                                                byaddr.get(slow[1], '')))


if __name__ == '__main__':
    main()
