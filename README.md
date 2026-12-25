# Lo-Res Rescue

*A Half Byte Hero adventure starring Nibble*

A fast, smooth-scrolling platformer for the Apple II, written in 6502
assembly and played entirely in **lo-res graphics**: the whole screen is
40×48 chunky pixels, and you are one of them.

| | |
| --- | --- |
| ![Nibble jumps onto a moving platform and rides it over the lava, while the cave scrolls by](images/screenshots/yellow_2_ride.gif) | ![Nibble jumps a boulder thrown by D. Fragment, the blue world's boss](images/screenshots/blue_boss.gif) |
| Riding a platform over the lava, with smooth scrolling | Jumping a boulder thrown by D. Fragment |

**[Play it in your browser](https://apple2ts.com/?theme=minimal&#https://github.com/pmwasson/LoResRescue/raw/refs/heads/release/disk/loresrescue.dsk)** ·
**[Download the disk](https://github.com/pmwasson/LoResRescue/releases/latest/download/loresrescue.dsk)** (for a IIe, IIc or IIgs, limited II/II+ support, or an emulator)

## The story

Meet **Nibble**, a single white pixel: half a byte of screen memory, hence
the name. One sunny day, while his colorful friends **Peek**, **Poke**,
**G-Sub** and **Prof. Himem** hop happily around, the earth opens up beneath
them and they tumble into a vast underground labyrinth. Only Nibble is small
enough and brave enough to go after them.

The labyrinth has four worlds, green, blue, purple and yellow, and each
friend fell into a different one. From the warp zone Nibble picks a world
and drops in. To rescue his friend he'll have to run and jump through
hand-drawn caverns full of lava, moving platforms, crumbling ledges,
poison drips, geysers and bullets, dropping deeper and deeper: fall off
the bottom of the screen to reach the next level. At the bottom of each
world a monster holds the friend captive. Beat it and the friend escapes
to safety, while Nibble heads back to the warp zone to find
the rest.

### The friends

| Friend | Color | Lost in |
| --- | --- | --- |
| **Peek** | Orange | Blue world |
| **Poke** | Aqua | Green world |
| **G-Sub** | Light blue | Yellow world |
| **Prof. Himem** | Pink | Purple world |

If the names sound familiar, you've probably typed them into Applesoft BASIC.

### The bosses

| Boss | World | |
| --- | --- | --- |
| **The Heap** | Green | A slime monster rising out of the ooze, under poison drips |
| **D. Fragment** | Blue | A one-eyed giant who hops and throws boulders, standing on pillars you'll have to blow up |
| **Breakpoint** | Purple | A giant skull whose jaw snaps shut on anyone in its mouth |
| **Bad Disk** | Yellow | A boulder that chases you down a spiraling tunnel |

## Screenshots

| | |
| --- | --- |
| ![The title page](images/screenshots/title.png) | ![The earth opens and Nibble's friends fall in](images/screenshots/title_scene.gif) |
| The title page: Nibble is the white pixel | The earth opens under his friends |
| ![The warp zone](images/screenshots/warp.png) | ![Nibble jumps over the lava in the blue world](images/screenshots/blue_3.png) |
| The warp zone: one hole per world | The blue world: from a pillar to a crumbling ledge, over the lava |
| ![Poison geysers in the green world](images/screenshots/green_3.png) | ![Bad Disk on his ledge in the yellow world](images/screenshots/yellow_3.png) |
| Poison geysers in the green world | The yellow world: Bad Disk is watching |
| ![The Heap](images/screenshots/green_boss.png) | ![Breakpoint](images/screenshots/purple_boss.png) |
| The Heap rises out of the ooze | Breakpoint's eyes light up |

## Features

- **Full-screen lo-res at 60 frames per second**, double buffered and synced
  to the vertical blank for smooth, tear-free scrolling.
- **Hand-drawn levels**, drawn pixel by pixel.
- **Real physics for one pixel:** variable-height jumps (hold the button to
  jump higher), gravity and landing,
  with moving platforms that carry you, push you and can crush you.
- **Lots to dodge and use:**
  - **Lava:** each level picks its own deadly color.
  - **Moving platforms:** horizontal and vertical.
  - **Crumbling ledges:** they flash, crack and fall away after you step on
    them.
  - **Drips:** water is harmless, poison kills.
  - **Geysers:** ride a water geyser up like an elevator; a poison one
    kills.
  - **Bullets:** a flashing warning gives you half a second before each shot.
  - **Checkpoints:** touch one to set where you respawn.
  - **Switches:** press one by landing on it, bumping it with your head or
    walking into it. What it does depends on the level: open doors, make
    ghost platforms solid for a few seconds (listen to them tick), or hurt
    a boss. A gray switch does nothing right now.
- **Four bosses**, each a different kind of fight.
- **Little animated scenes:** the title page tells how Nibble's friends
  fell into the labyrinth, with the camera panning over to watch, the warp
  zone shows each friend dropping into their world, and every boss has an
  intro and an outro. The controls lock while a scene plays.
- **Sound and music** on the Apple's one-bit speaker: sound effects for
  jumps, landings, cracks, drips, shots, checkpoints, bubbling slime and
  more, plus short tunes, all played without slowing the game.
- **Background music** on any IIgs (from version 1.3), or with a
  Mockingboard (from version 1.2): each world and the boss fights get their
  own music, with the sound effects playing over it. A IIgs needs no extra
  card, and a Mockingboard is found automatically.
- **Joystick or keyboard:** the joystick is detected automatically, and the
  arrow keys (or A and D) work on a IIe or newer.

## Levels

| Level | |
| --- | --- |
| Title | It's playable: walk right to find your friends, watch them fall, then jump into the hole after them to start |
| Warp zone | Four holes, one per world. Drop into one to start that world; a beaten world's hole is filled in and its friend hops beside it |
| Green world | 3 levels and The Heap |
| Blue world | 3 levels and D. Fragment |
| Purple world | 3 levels and Breakpoint |
| Yellow world | 3 levels and Bad Disk |

Falling off the bottom of a level takes you to the next one. Dying (lava,
poison, bullets, boulders or being crushed) freezes the screen for a moment,
with a blinking pixel where you died, then sends you back to the start of
the level or to the last checkpoint you touched. Lives are unlimited.

## System requirements

- **Apple IIe**, **Apple IIc** or **Apple IIgs** (64K or more; any IIgs
  ROM)
- Color monitor or TV required
- One 5.25" floppy drive, or any ProDOS-compatible storage
- Joystick recommended (the keyboard works too; joystick required on a
  II/II+)
- For background music: a **IIgs** plays it on its own sound chip (from
  version 1.3). A IIe needs a **Mockingboard** or **Phasor** sound card, in
  any slot but 3 (from version 1.2). A IIgs can use the card too, if its slot
  is set to "Your Card" in the Control Panel. No music on a IIc
- **Apple II and II+: limited support** (from version 1.1). These machines
  have no vertical blank (VBL) status flag and can't tell when a key is
  held down, so the game shows a warning first and then plays with:
  - joystick only (no keyboard movement; without a joystick it won't start)
  - speed that varies slightly by level
  - some tearing when the screen scrolls

## Controls

| Action | Joystick | Keyboard |
| --- | --- | --- |
| Move | Left / right | ← / → arrow keys, or A / D |
| Jump (hold for higher) | Either button | Open-Apple or Solid-Apple (Option on a IIgs) |
| Respawn (if you get stuck) | | Return |
| Music off / on (IIgs or Mockingboard) | | M |
| Quit to ProDOS | | Esc |

The controls pause while a scene plays.

## Download and play

**[Play it in your browser](https://apple2ts.com/?theme=minimal&#https://github.com/pmwasson/LoResRescue/raw/refs/heads/release/disk/loresrescue.dsk)**
with the Apple2TS emulator: no download needed.

Download the ready-to-run disk image,
[`loresrescue.dsk`](https://github.com/pmwasson/LoResRescue/releases/latest/download/loresrescue.dsk)
from the [latest release](https://github.com/pmwasson/LoResRescue/releases/latest):
a 140K ProDOS disk that boots straight into the game on a IIe, IIc or IIgs. On a IIgs the game
draws its second lo-res screen straight into the IIgs video memory, so it
also works on the original (ROM 01) IIgs, which can't show that screen
otherwise.

### On an emulator

Any Apple IIe/IIc/IIgs emulator that runs ProDOS disks will work, for
example:

- **[AppleWin](https://github.com/AppleWin/AppleWin)** (Windows): choose an
  Apple //e (enhanced), insert `loresrescue.dsk` in drive 1 and reboot. The build
  script launches it this way:
  `Applewin -d1 loresrescue.dsk`. For the background music, choose a
  Mockingboard for slot 4 in the configuration's Slots tab.
- **[Crossrunner](https://www.crossrunner.gs/)** (Windows, Apple IIgs):
  boot `loresrescue.dsk` (the same disk). The background music plays with
  no setup.
- **Others:** [MAME](https://www.mamedev.org/),
  [Virtual ][](https://www.virtualii.com/) (macOS) and online emulators
  such as [Apple2js](https://www.scullinsteel.com/apple2/).

### On real hardware

Get the disk onto your Apple II any of these ways, then boot it:

- **Floppy disk:** write the image to a real 5.25" disk with
  [ADTPro](https://adtpro.com/) over a serial or audio cable.
- **Floppy or hard disk emulators:** Floppy Emu, BMOW, CFFA3000,
  MicroDrive/Turbo and similar devices can boot `.dsk` images directly.
- **Existing ProDOS volume:** copy the `RESCUE.SYSTEM` file to it and run it
  from your program launcher or with `-RESCUE.SYSTEM` from BASIC.SYSTEM.

## Under the hood

For Apple II programmers, a few of the tricks inside:

- **60 frames per second, double buffered:** each frame redraws the whole
  screen from the level into the hidden lo-res page with fully unrolled
  copy code (about 57% of a frame), then draws the moving things on top
  and flips pages during the vertical blank, found with the VBL status
  flag of the IIe, IIc or IIgs (each works a little differently).
- **The joystick is read while drawing:** reading an Apple II paddle
  normally means a loop counting until its timer runs out, which takes up
  to about 3,000 cycles and a different time on every read. Instead, the
  screen copy starts the paddle timer and checks it twice on its way,
  about a third and two thirds through the paddle's range: still running
  or not tells left, middle or right, for a few cycles and the same time
  every frame.
- **The level is the collision map:** there's no separate map of walls.
  Anything that isn't a background color is solid, so whatever is drawn
  in the image is what Nibble stands on.
- **Physics from a table:** the jump is a precomputed 8.8 fixed-point
  table, so every jump is the same, and holding the button longer jumps
  higher.
- **One file:** the code and every level fit in a single 37K ProDOS
  system file. The levels are LZ compressed and unpacked as each one
  starts.
- **Sound while drawing:** the one-bit speaker is clicked inside the loop
  that waits for the vertical blank, so effects and tunes cost the game
  no time.
- **Mockingboard without interrupts:** the card is found by reading its
  timer twice, 8 cycles apart, and checking that it counted 8. The game
  then updates the sound chip once a frame, writing only the registers that
  changed: melody and bass on two channels, sound effects on the third.
- **The IIgs sound chip as a Mockingboard:** on a IIgs the game swaps the
  routine that writes to the card for one that plays the same notes and
  volumes on the IIgs's Ensoniq chip, using one 256-byte square wave. The
  music code doesn't know the difference. It follows the Control Panel's
  volume, even when you change it while playing.
- **One disk for every machine:** the original (ROM 01) Apple IIgs can't
  show lo-res page 2 the usual way, so on any IIgs the game patches
  itself at startup to draw that page straight into the IIgs video memory
  with 65816 long addressing. A IIe or IIc runs the code unchanged.
- **No VBL on a II or II+:** with nothing to sync to, the game waits a
  fixed time after each frame, and keeps clicking the speaker during that
  wait so sounds keep their pitch.
- **Event-driven scenes:** levels and bosses are scripted with events,
  timers, tunes, camera pans and art copied onto the level.

## Building from source

The game is built on Windows with these tools:

| Tool | Used for |
| --- | --- |
| [cc65](https://cc65.github.io/) (`ca65`, `cl65`) | assembling and linking |
| [Python 3](https://www.python.org/) with [Pillow](https://python-pillow.org/) | converting the PNG images to assembly |
| [AppleCommander](https://applecommander.github.io/) (`ac-windows`) | putting the game on the disk image |
| [AppleWin](https://github.com/AppleWin/AppleWin) (optional) | running it when the build finishes |

With all of them on your `PATH`:

```
cd src
build.bat
```

This converts the images in `images/` to `build/*.asm`, packs the levels
(LZ compressed, so they all fit inside the program), converts the music,
assembles `src/game.asm`, writes the disk image to `disk/loresrescue.dsk`
and starts AppleWin.

For a debug build, set `DEBUG = 1` near the top of `src/game.asm`: Space
then skips to the next level (a boss level counts as beaten), and a white
pixel flashes in the top left corner whenever a frame takes too long.

## Making levels

Levels are 128×48 indexed PNG images in `images/`, drawn with the 16
Apple II lo-res colors plus three marker colors that tell the converter
where things go: the player start, spikes, checkpoints, ledges, switches,
the background and ghost colors, a locked screen, and the paths of
platforms, drips, geysers and bullets. The levels are drawn in
[Aseprite](https://www.aseprite.org/) with a 19-color palette: the 16
lo-res colors in Apple order, then the three markers.
`scripts/imageConvert.py --level` turns each image into level data, and
the comments at the top of that script describe every marker.

To add a level:

1. Draw the PNG in `images/`.
2. Add a conversion line for it to `src/build.bat`, with a new unique
   `--id N`.
3. In `src/levels.asm`, include it in a new `.proc levelNData` and add a
   `Level` line for it; add its `LEVEL_*` name at the same position in
   the list in `src/levelDefs.asm`.
4. In `src/game.asm`, add its `levelNext` entry (the level that follows
   it), its `levelMusic` entry (the background music) and an entry for
   its id to `levelHandlerLo` and `levelHandlerHi`: `defaultEventHandler`, or the level's own event handler if it needs
   special behavior (switches, scenes, music).

### Scenes and animation

Each level can have its own event handler in `src/game.asm`. The game
posts events to it (level start, falling off, death, checkpoints,
switches, timers, the player entering a region, tunes and camera moves
finishing). Handlers build scenes from a small toolkit:

- timers
- tunes and single notes
- locking the controls
- panning the camera
- actors (colored pixels drawn over the level, like Nibble's friends)
- sprites (small pictures drawn over the level, like the boulders)
- regions that notice the player walking in
- copying art onto the level, swapping colors in a rectangle, and sinking
  art into the ground

Animation frames can be drawn as full copies of a level image. Then
`scripts/imageConvert.py --rect X Y W H --label name` grabs just the
rectangle that changed, ready to copy into the level when the frame
plays. The title page's opening hole is made this way, from
`images/level_title_hole1.png` to `level_title_hole3.png`. For frames drawn
side by side in the level image itself, `scripts/diffFrames.py` writes code
that changes only the bytes that differ between two frames: that's how
Breakpoint's jaw moves.

## Changing the music

The background music is plain text in `music/themes.txt`: notes such as `C5`
and `F#4`, one per step, with `-` for a rest. The comments at the top of
the file explain the format. To hear a song without building the game,
this makes a WAV file that imitates the sound card:

```
python3 scripts/musicConvert.py music/themes.txt --wav . blue
```

## Project layout

| Path | Contents |
| --- | --- |
| `src/` | game source (`game.asm`), hardware defines, build script, linker config |
| `images/` | level PNGs (`level_title.png` is the title page), the title animation frames and the README's screenshots (`images/screenshots/`) |
| `music/` | the background music, as text (`themes.txt`) |
| `scripts/` | image/level converter, level packer, music converter, frame differ, jump table generator, a frame timer that runs the game in a 6502 emulator (`frameTime.py`), and a screenshot maker using the same emulator (`screenshot.py`) |
| `disk/` | the playable disk image and the blank ProDOS template |
| `build/` | generated files (not in git) |

## More Apple II games

For more about Lo-Res Rescue, and more exciting games for your Apple II,
visit **[lasermego.com/a2sw](https://www.lasermego.com/a2sw)**.

## Credits

Made by Paul Wasson. Thanks to BJW, PLD and SEW for playtesting.

The yellow boss's music is from Edvard Grieg's *In the Hall of the Mountain
King* (1875).

## License

MIT. See [LICENSE](LICENSE).
