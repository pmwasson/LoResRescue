"""Convert the background music (music/themes.txt, format described there).

    python3 musicConvert.py themes.txt > music.asm
    python3 musicConvert.py themes.txt --wav OUTFOLDER [name ...]

music.asm: MUSIC_* song numbers, musicPeriodLo/Hi (AY tone periods: the bass's
notes, which a IIgs turns into its own frequencies, then the melody's, low
bytes only as their high bytes are 0), one table per song setting, and a block per song (at most 256 bytes): the melody's bar
offsets, the bass's bar offsets, then the bars themselves (equal bars are
stored once). A bar is note bytes until its steps are used up: steps - 1 in
the top 3 bits, note in the low 5 (from MUSIC_MELODY_BASE / MUSIC_BASS_BASE;
MUSIC_TIE = no new note: rests at the start of a bar).

--wav: each song played twice, as a Mockingboard would (whole AY periods,
3 dB volume steps, changes once a 60 Hz frame).
"""

import argparse
import os
import re
import sys
import wave
from array import array

CLOCK = 1020484                                 # cycles per second
FPS = CLOCK / 17030
NAMES = 'C C# D D# E F F# G G# A A# B'.split()
TIE = 31
MELODY_VOLUME, BASS_VOLUME = 11, 10             # as in game.asm (for --wav)
ECHO_DROP, FADE_DROP = 3, 2


def semitone(note):
    m = re.fullmatch(r'([A-G]#?)([0-8])', note)
    if not m or m.group(1) not in NAMES:
        sys.exit('bad note %r' % note)
    return NAMES.index(m.group(1)) + 12 * int(m.group(2))


def period(semi):
    return round(CLOCK / 16 / (440 * 2 ** ((semi - 57) / 12)))


def read_songs(path):
    songs, song, section = {}, None, None
    for line in open(path, encoding='utf-8'):
        if line.lstrip().startswith('#'):
            continue
        words = line.replace('|', ' ').split()
        if not words:
            continue
        m = re.fullmatch(r'\[(\w+)\]', words[0])
        if m:
            song = songs[m.group(1)] = dict(melody=[], bass=[], chord={}, bar=8, echo=0)
            section = None
        elif words[0] in ('melody', 'bass'):
            section = words[0]
            song[section] += words[1:]
        elif words[0] == 'chord':
            song['chord'][words[1]] = words[2:]
            section = None
        elif words[0] in ('step', 'bar', 'echo', 'decay', 'pattern', 'chords'):
            section = None
            v = words[1:]
            if words[0] in ('step', 'decay'):
                v = [int(x) for x in v]
            elif words[0] in ('bar', 'echo'):
                v = int(v[0])
            song[words[0]] = v
        elif section:
            song[section] += words
        else:
            sys.exit('what is this? %s' % line.strip())
    for name, s in songs.items():
        if 'chords' in s:
            if len(s['pattern']) != s['bar']:
                sys.exit('%s: the pattern is not a bar long' % name)
            for c in s['chords']:
                s['bass'] += [x if x == '-' else s['chord'][c][int(x) - 1] for x in s['pattern']]
        if len(s['step']) == 1:
            s['step'] = s['step'] * 2 + [4]
        if len(s['melody']) != len(s['bass']) or len(s['melody']) % s['bar']:
            sys.exit('%s: melody %d and bass %d steps, bars of %d'
                     % (name, len(s['melody']), len(s['bass']), s['bar']))
        if s['bar'] > 8 or s['step'][1] < 3:
            sys.exit('%s: a bar is at most 8 steps, a step at least 3 frames' % name)
    return songs


def bars(song, voice, base):
    """The voice's bars as note bytes."""
    out = []
    for i in range(0, len(song[voice]), song['bar']):
        data = []
        for x in song[voice][i:i + song['bar']]:
            if x == '-' and data:
                data[-1] += 0x20
            else:
                data.append(TIE if x == '-' else semitone(x) - base)
        out.append(bytes(data))
    return out


def convert(songs):
    notes = {v: [semitone(x) for s in songs.values() for x in s[v] if x != '-'] for v in ('melody', 'bass')}
    base = {v: min(n) for v, n in notes.items()}
    for v, n in notes.items():
        if max(n) - min(n) >= TIE:
            sys.exit('the %s covers more than %d semitones' % (v, TIE))
    if period(base['melody']) > 255:
        sys.exit('the melody goes below B3 (its period must fit a byte)')
    count = {v: max(n) - base[v] + 1 for v, n in notes.items()}
    print('; Made by musicConvert.py from music/themes.txt: do not edit\n')
    for i, name in enumerate(songs):
        print('MUSIC_%-15s = %d' % (name.upper(), i))
    print('MUSIC_COUNT           = %d' % len(songs))
    print('MUSIC_TIE             = %d' % TIE)
    print('MUSIC_MELODY_BASE     = %d' % count['bass'])
    print('MUSIC_BASS_BASE       = 0')
    print('MUSIC_BASS_NOTES      = %d\n' % count['bass'])
    bass, melody = ([period(base[v] + i) for i in range(count[v])] for v in ('bass', 'melody'))
    for label, table in (('musicPeriodLo:', [p & 255 for p in bass + melody]),
                         ('musicPeriodHi:', [p >> 8 for p in bass])):
        print(label)
        for i in range(0, len(table), 12):
            print('    .byte   ' + ', '.join('%3d' % p for p in table[i:i + 12]))
    total = 2 * len(bass) + len(melody)
    for label, f in (('musicBars:', lambda s: len(s['melody']) // s['bar']), ('musicBarSteps:', lambda s: s['bar']),
                     ('musicStepFirst:', lambda s: s['step'][0]), ('musicStepLast:', lambda s: s['step'][1]),
                     ('musicFasterBars:', lambda s: s['step'][2]), ('musicEchoes:', lambda s: s['echo']),
                     ('musicMelodyDecay:', lambda s: s['decay'][0]), ('musicBassDecay:', lambda s: s['decay'][1])):
        print('%-20s.byte   %s' % (label, ', '.join('%3d' % f(s) for s in songs.values())))
        total += len(songs)
    for part, op in (('Lo', '<'), ('Hi', '>')):
        print('%-20s.byte   %s' % ('musicData%s:' % part, ', '.join('%smusicSong%d' % (op, i) for i in range(len(songs)))))
        total += len(songs)
    for i, (name, s) in enumerate(songs.items()):
        lists = bars(s, 'melody', base['melody']), bars(s, 'bass', base['bass'])
        pool, order = b'', []
        for b in sorted(set(lists[0] + lists[1]), key=lambda b: (-len(b), b)):
            if b not in pool:
                pool += b
        start = 2 * len(lists[0])
        block = bytes(start + pool.index(b) for l in lists for b in l) if start + len(pool) <= 256 else None
        if block is None:
            sys.exit('%s is over 256 bytes' % name)
        block += pool
        print('\nmusicSong%d:                     ; %s' % (i, name))
        for j in range(0, len(block), 16):
            print('    .byte   ' + ','.join('$%02X' % b for b in block[j:j + 16]))
        total += len(block)
        print('%-12s %4d bytes' % (name, len(block)), file=sys.stderr)
    print('music        %4d bytes with the tables' % total, file=sys.stderr)


def frames(song, step=None):
    """(melody period, volume, bass period, volume) for each frame."""
    out, mp, bp, mv, bv, echo = [], 1, 1, 0, 0, 0
    first, last, every = song['step']
    for i, (m, b) in enumerate(zip(song['melody'], song['bass'])):
        n = step or max(first - i // song['bar'] // every, last)
        if m != '-':
            mp, mv, echo = period(semitone(m)), MELODY_VOLUME, 0
        else:
            echo += 1
            if song['echo'] == 0:
                mv = max(mv - FADE_DROP, 0)
            else:
                mv = max(mv - ECHO_DROP, 0) if echo <= song['echo'] else 0
        if b != '-':
            bp, bv = period(semitone(b)), BASS_VOLUME
        for f in range(n):
            out.append((mp, max(mv - f // song['decay'][0], 0), bp, bv))
            if (f + 1) % song['decay'][1] == 0:
                bv = max(bv - 1, 0)
    return out


def write_wav(play, path):
    rate = 88200                                # halved below
    per = rate / FPS
    end = len(play) * per
    buf = [0.0] * (int(end) + 2)
    for ch in (0, 2):
        t, high = 0.0, False
        while t < end:                          # one half period at a time
            stop = min(t + 8 * play[int(t / per)][ch] * rate / CLOCK, end)
            a = t
            while high and a < stop - 1e-9:     # (the volume can change at a frame)
                k = int(a / per + 1e-9)
                b = min(stop, (k + 1) * per)
                v = play[min(k, len(play) - 1)][ch + 1]
                if v:
                    g = 2 ** (-(15 - v) / 2)
                    i, j = int(a), int(b)
                    if i == j:
                        buf[i] += g * (b - a)
                    else:
                        buf[i] += g * (i + 1 - a)
                        buf[j] += g * (b - j)
                        for q in range(i + 1, j):
                            buf[q] += g
                a = b
            high, t = not high, stop
    out, x1, y1 = [], 0.0, 0.0
    for q in range(1, len(buf) - 1, 2):
        x = (buf[q - 1] + 2 * buf[q] + buf[q + 1]) / 4
        y1 = x - x1 + 0.996 * y1                # no DC
        x1 = x
        out.append(y1)
    peak = max(map(abs, out))
    with wave.open(path, 'wb') as w:
        w.setparams((1, 2, rate // 2, 0, 'NONE', ''))
        w.writeframes(array('h', [int(v / peak * 26000) for v in out]).tobytes())
    print('%s: %.1f s' % (path, len(play) / FPS))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('themes')
    ap.add_argument('--wav', metavar='OUTFOLDER')
    ap.add_argument('names', nargs='*')
    args = ap.parse_args()
    songs = read_songs(args.themes)
    if not args.wav:
        return convert(songs)
    for name in args.names or songs:
        if name not in songs:
            sys.exit('no song %s' % name)
        s = songs[name]
        write_wav(frames(s) + frames(s, s['step'][1]), os.path.join(args.wav, 'music_%s.wav' % name))


if __name__ == '__main__':
    main()
