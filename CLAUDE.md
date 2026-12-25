# Lo-Res Rescue (A Half Byte Hero adventure starring Nibble) — notes for Claude

An Apple II full-screen lo-res (40×48) side-scrolling platformer written in
6502 assembly (ca65 / cc65), built on Windows. Levels are drawn as PNGs
and converted to assembly data.

Lore (used in README.md): the player is **Nibble**, a white pixel ("he"),
rescuing his friends who have fallen into an underground labyrinth;
falling off the bottom of a level goes deeper. A rescued friend takes a
shortcut to safety (boss1: runs off screen right, then the exit is
plugged); Nibble keeps going deeper, with more levels and bosses
planned, so the player must not follow the friend out.

## Working with the author

- The author is an experienced Apple II 6502 programmer. They build with
  `src\build.bat` and test in AppleWin themselves; Claude can build but
  can't play the game, so report changes as "builds, untested in emulator".
- When asked "how would we…", "describe…" or "don't change anything, but…",
  explain the approach (costs, catches, a recommendation) and wait for
  approval before writing code.
- Keep changes scoped to what was asked. Mention side issues instead of
  fixing them unasked.

## Building

- `src\build.bat` (run from `src`) converts the images, assembles, builds
  `disk\loresrescue.dsk` and launches AppleWin.
- **IIgs** (2026-12-16, the author's request; one binary for every machine,
  after a separate IIgs build and disk were tried the same day): a ROM 01
  IIgs can't shadow text page 2 (only ROM 03 has `SHADOW` bit 5), so lo-res
  page 2 showed garbage; the Control Panel's Alternate Display Mode copies
  it on each VBL interrupt, too slow for the game (half speed, long sounds).
  On any IIgs, `initMachine` patches the game to write page 2 straight into
  bank `$E0` (65816 long addressing, emulation mode only):
  - every screen read/write through `screenPtr` (`plotWhite`, `plotColor`,
    the sprite rows) is the `LdaScreen` / `StaScreen` macro, assembled as
    `(screenPtr0),y`; each records its address (`ScreenSite`: global
    `screenSiteN` labels and the `screenSiteCount` counter, set with `::`
    from inside the procs) and `screenSites` (built after the last one; a
    warning if the count isn't 16) lists them; the patch ORs `$06` into each
    opcode (`$B1` → `$B7`, `$91` → `$97`: `[screenPtr0],y`) with
    `screenBank` (`$1D`) = `$E0` (page 1 is read there too: bank 0 page 1 is
    shadowed). Any new code that draws on the screen through `screenPtr`
    must use the macros. `copyLevel`, `copyRect`, `copyArea` and
    `shiftAreaDown` use `screenPtr` for level memory: keep them plain.
  - `drawScreen2` and `drawScreen2GS` are the same macro
    (`DrawScreen2Body`); the GS copy's 24 stores are long (`sta
    f:$E00000+addr,x`, 5 cycles like `sta abs,x`; `.pushcpu` / `.setcpu
    "65816"` around that one line only, the rest of the file stays 6502). The patch puts `jmp drawScreen2GS` over drawScreen2's start.
  A segment for the site table was tried: with `.org` in `CODE`, switching
  segments put the wrong addresses on the labels after it. The IIe/IIc
  code is the same as before (checked: same opcodes, only moved
  addresses); the IIgs path costs ~250 bytes and 1 cycle per screen
  access. Checked in Crossrunner ROM 01 (`Crossrunner.exe -ROM01
  disk\loresrescue.dsk`, installed in
  `%USERPROFILE%\OneDrive\Documents\Emulators\Crossrunner`; `-ROM03` is
  built in; its window grabs can always land on the same page). Played by
  the author in Crossrunner (the separate builds): ROM 01 and ROM 03 both
  work; both feel choppy there, but a debug build shows no dropped frames
  and sound and movement keep time: Crossrunner's frame pacing on that PC,
  not the game.
  On the author's real ROM 01 IIgs (2026-12-16): the regular build showed
  the page 2 garbage, the separate IIgs build played smoothly (no
  choppiness). The single version still needs a run on real hardware.
- To just check that it assembles, from `build\`:
  `cmd /c "cl65 -I ..\src --asm-include-dir ..\build -t apple2 -u __EXEHDR__ ..\src\game.asm apple2.lib -o loresrescue.apple2 -C ..\src\start2000.cfg"`
  It includes `build\levelsPacked.asm`, so after a level change first
  rebuild that: `cl65 -I ..\src --asm-include-dir ..\build -t apple2
  ..\src\levels.asm -o levels.bin -C ..\src\levels.cfg`, then
  `python3 ..\scripts\packLevels.py levels.bin > levelsPacked.asm`
  (through `cmd /c`).
- Single system file: the disk gets only `RESCUE.SYSTEM` (and BASIC.SYSTEM);
  volume `/LORES.RESCUE` (set in `template_prodos.dsk` with `ac -n`).
  `template_prodos.dsk` holds only PRODOS (its old empty `DATA`
  directory was removed).
- Run conversions through `cmd /c` with `>`: PowerShell's `>` writes a BOM
  that breaks ca65.
- cl65's `-I` is for C only; assembler includes need `--asm-include-dir`.
- After changing `scripts\imageConvert.py`, reconvert every level (and the
  `--rect` frames) and check the untouched output is byte identical.
- Assemble after every edit.

## Coding conventions (src/game.asm)

- **Line endings: always DOS (CRLF)** in every text file Claude writes or
  edits (author's rule; git stores LF and converts: `core.autocrlf`,
  `.gitattributes` `text=auto`). In edit scripts, read and write with
  `newline=''` (or bytes) and convert `\n` to `\r\n` exactly once: a
  doubled conversion once left `\r\r\n` in game.asm (it assembled, but git
  saw the whole file as changed). Afterwards check: no `\r\r\n`, no bare
  LF, and `git ls-files --eol` shows `w/crlf`.
- `.proc` names are camelCase (`playerUpdate`, `drawScreen1`, `moveHPlat`).
- Game state lives in normal memory, never zero page, named like
  `playerXHi` / `playerYLo`. Zero page is only the pointers in
  `src/defines.asm` (`screenPtr0/1`, `mapPtr0/1`, `tilePtr0/1` (only `copyLevel`),
  `tempZP`, `temp2ZP`).
- Hardware addresses go in `src/defines.asm` (includes `apple2.inc`).
- Name colors by pixel (top/bottom), not nibble (low/high).
- Object data is one table per field (`objX`, `objY`, …).
- Inside a `.proc`, test global assembly constants as `.if ::DEBUG`
  (plain `DEBUG` gives "Constant expression expected").
- Don't hand edit generated files (`build\*.asm`, the jump table from
  `scripts/genjump.py`).

## Engine design

- **Display:** 60Hz double buffering. `gameLoop` per page: `gameTick`
  (`readInput`, `moveObjects`, `playerUpdate`, `checkObjects`,
  `checkRegions`, `updateTimers`, `processEvents`, `updateScrollOffset`),
  `drawScreen1/2`, `drawOverlays`, `drawActors`, `drawSprites`, `drawPlayer`,
  `drawDeathSpot`, (`drawSpillFlash` in debug), `waitVBL`, flip.
- **Death freeze:** the default `EVT_PLAYER_DEATH` handler sets
  `deathTicks` = `DEATH_TICKS` (20, 1/3 s) instead of respawning. While
  it counts down, `gameTick` only runs `readInput` (Esc quits; Return is
  ignored, the player is already dead): objects, timers, events and the
  camera all freeze, so a death doesn't use up a ghost's time. The frozen
  level is drawn with a white pixel blinking where the player died
  (`drawDeathSpot`, `DEATH_BLINK` bit 2; tested by the author: blinking
  inside a crushing platform reads well); at 0 `respawnPlayer` and play
  resumes. (A 2-frame white screen flash was tried and removed: the
  author found it annoying.) `DEATH_KEY` (Return) respawns quietly at once as before.
  `startLevel` clears `deathTicks`.
- **background** (`$C00` bytes, page aligned, 128 columns wide, wrapping) is
  both the picture and the collision map. `drawScreen1/2` are unrolled
  copies (~10K cycles, ~57% of a frame).
- **Collision:** `isSolid` = color ≠ `levelBgColor` and ≠ `levelShadowColor`
  (the shadow color is a second, not solid background color; = the
  background color when a level has none). `playerIsSolid` also
  counts touches of `levelSpikeColor` as spike hits. White is solid too.
  Every collision test goes through `isSolid`.
- **Player:** always white, drawn with ORA via `plotWhite` (so it's
  invisible over white; white is only used for clouds out of reach).
  Screen column = `playerXHi − scrollOffset`; that is `PLAYER_SCREEN_X`
  (20) unless the level is locked. Not drawn if off screen.
  `playerMinX` (0 = none): `playerMoveX` treats moving left of that
  column as a wall (no level uses it now: blue_boss's limit was
  removed); `startLevel` clears it. On a locked screen (`levelScroll` ≠
  $FF) its edges are walls too: `playerMoveX` won't enter a column
  outside `levelScroll`..+39 (author's request, for every locked level).
  `playerHold` bit 7 (a handler holds Nibble in the air: `playerUpdate`
  does nothing; `startLevel` clears it; the purple boss's sink).
- **Scrolling:** `scrollOffset = playerXHi − 20`, or the fixed
  `levelScroll` column on a locked level (`followColumn`). Camera pans
  for handlers: `panCamera` (A = left column) slides one column every
  `CAMERA_TICKS`=2 the short way round, then holds (`CAMERA_HOLD`);
  `returnCamera` slides back to `followColumn` (recomputed each step)
  then follows again. Each posts `EVT_CAMERA_DONE` (X = `CAMERA_PAN` /
  `CAMERA_RETURN`) on arrival. `cameraMode` lives in
  `updateScrollOffset`; `startLevel` resets it. The player isn't drawn
  while off screen.
- **Jump:** 8.8 fixed-point table (35 ticks) from `scripts/genjump.py`.
  `playerInit` starts standing if solid below, else falling (no coyote time),
  so levels can start in mid-air.
- **Vsync:** IIe, IIc and IIgs (detected in `initMachine`, which also
  patches page 2 drawing on a IIgs, see Building).
  On a IIgs `initMachine` saves `CYAREG` (`savedSpeed`) before
  slowing to 1MHz, and `quit` puts the speed bit back.
  It also makes the border black (`CLOCKCTL` low nibble, `savedClockCtl`;
  author's request), and `quit` puts the startup color back.
- **II / II+: limited support** (2026-12-21, after someone patched v1.0
  to run on a II+ with a fixed `WAIT` and one `soundStep` a frame: a
  buzz). `initMachine` checks ProDOS `MACHID` first: bit 7 = 0 (II or
  II+) → `MACHINE_IIPLUS` (3), nothing else set up. `waitVBL` then can't
  sync: it calls `soundStep` for about `IIPLUS_WAIT` (4,000) cycles,
  each pass subtracting its cost in 5-cycle units (`IIPLUS_SILENT_COST`
  11, `IIPLUS_PLAY_COST` 14 + pitch; checked in the 6502 emulator: 4.1–4.3K
  cycles, the pitches right but ~37 cycles longer per half period than
  the IIe loop, so high sounds are lower: the jump ~14%). Frames are their
  work (11–14K) + the wait: ~57–67 fps, unsynced flips (some tearing).
  The keyboard's held-key test (`KBDSTRB` bit 7) doesn't exist there, so
  joystick only. A floating-bus beam sync was discussed (real 60 Hz, no
  tearing; needs Sather's video address map and a real II+), not done.
  Played by the author in AppleWin (II+): plays well. ProDOS 2.4.2 runs
  on a II / II+ and won't boot without 64K, so no memory check is needed.
- **Startup.** `main`: `initMachine`, `detectJoystick`, `checkMachine`
  (on a II / II+ only, in uppercase with `inlinePrint` from
  `inline_print.asm`: with a joystick a "LIMITED SUPPORT" warning listing
  the limits, then Esc quits and a button (waits for its release, so it
  isn't a held jump) or any other key plays; without one "A JOYSTICK IS
  REQUIRED ON A II OR II+." and `pressKeyToExit`), `gameStart`. (Commit a7351ab had the levels in aux
  memory loaded from `DATA/LEVELS`, 128K only; replaced by packing them
  into the binary.)
- **Input:** joystick X read with "paddle taps" inside `drawScreen`.
  `detectJoystick` (PREAD = 255 → none) decides whether paddle input is used.
  Jump = button 0 or 1 (open-apple or solid-apple / Option; the
  author's request, button 1 had no use). Keyboard: arrows or A/D (either
  case) move (held while any key is down), Return = respawn,
  Esc = quit to ProDOS, Space = next level (debug build only), Ctrl-C =
  open the bonus world (debug build only, below). The author
  does NOT want joystick/keyboard mode keys.
- **Controls lock:** `lockInput` / `unlockInput` (`inputLocked` bit 7) for
  handlers, e.g. a boss intro. Locked: `readInput` reports `inputState` = 0
  and Return is ignored (Esc and Space still work); the player is drawn
  and physics and platforms still apply, but drips and bullets wait
  (`checkObjects` skips them: no movement, hits or sound) so a cutscene
  is quiet. A bullet frozen inside its warning time would show a steady
  (not flashing) warning pixel; no current cutscene has bullets. `unlockInput` sets
  `inputState` = `INPUT_JUMP` so a jump held through the lock needs a new
  press. `startLevel` unlocks. Drive animations with a timer re-armed on
  each `EVT_TIMER`; an `EVT_TICK` (posted only while locked) was discussed
  and deferred, maybe later.
- **Hooks** (direct calls, sounds only): `onJumpStart`, `onLanded`,
  `onHeadBump`. Everything else goes through events (below).
- **Player active:** `playerActive` bit 7. `killPlayer` (A = `DEATH_*`) and
  `fellOff` (leaves `playerYHi` = 48) clear it and post an event; while
  clear the player isn't updated, drawn, pushed or touching anything
  (`playerInSpan` and the touch checks test it), and a second death is
  ignored. `playerInit` (respawn, new level) sets it.
- **Lives:** infinite (author's choice): a death always respawns, no
  lives counter or game over.
- **random:** 8-bit Galois LFSR (poly `$1D`, seed `$A5`); same sequence
  every run.

## Events

- `postEvent` (A = `EVT_*`, X, Y = parameters) into an 8-slot ring buffer
  (`eventId/X/Y`, `eventHead/Tail`, holds 7; full = dropped; the debug build `BRK`s instead, with A/X/Y =
  the dropped event). `processEvents` runs once per tick before
  drawing and calls `jmp (eventHandler)` with A/X/Y until the queue is
  empty (handlers may post more; same tick).
- Each level's header `levelId` (from `--id N` in `build.bat`) indexes
  `levelHandlerLo/Hi` (next to `levelNext`); missing ids get
  `defaultEventHandler`. `startLevel` empties the queue, stops the timers,
  unlocks the controls, sets `eventHandler` and posts `EVT_LEVEL_START`, so
  handlers can call it.
- Level handlers handle what they want and `jmp defaultEventHandler` for
  the rest (A/X/Y unchanged). Examples: `boss1Events` (switch →
  `swapColorRect` + `SND_SWITCH`), `titleEvents` (title tune),
  `ghostEvents` (ghosts, blue_2 and blue_3).

| Event | X | Y | Default |
| --- | --- | --- | --- |
| `EVT_LEVEL_START` 0 | levelId | | nothing |
| `EVT_LEVEL_END` 1 | | | `advanceLevel` (level sound, next level, wraps to 0); Space cheat posts it |
| `EVT_FALL_OFF` 2 | column | | posts `EVT_LEVEL_END` |
| `EVT_PLAYER_DEATH` 3 | `DEATH_SPIKE/CRUSH/DRIP/BULLET/KEY/BOULDER` | | death sound, freeze (`deathTicks`), then `respawnPlayer`; KEY = Return: quietly, at once |
| `EVT_CHECKPOINT` 4 | object | | checkpoint sound |
| `EVT_SWITCH` 5 | object | `SWITCH_TOP/BELOW/SIDE/INSIDE` | `pressSwitch` (flash + click; otherwise acts as background) |
| `EVT_TIMER` 6 | timer | | `TUNE_TIMER` (0): `tuneTimer` (next note); others nothing |
| `EVT_SOUND_END` 7 | `SND_*` | | nothing (not posted when a sound is replaced) |
| `EVT_TUNE_END` 8 | `TUNE_*` | | nothing (posted after the last note + gap) |
| `EVT_REGION` 9 | region slot | | nothing (player entered it; once until they leave) |
| `EVT_CAMERA_DONE` 10 | `CAMERA_PAN` / `CAMERA_RETURN` | | nothing (pan arrived / back on the player) |
| `EVT_RESPAWN` 11 | | | nothing (posted by `respawnPlayer`: after the death freeze, or Return) |

- Timers: `startTimer` (X = 0..4, `TIMER_COUNT` = 5, A/Y = 16-bit ticks, 0 stops),
  `updateTimers` posts `EVT_TIMER` at 0.
- Helpers for handlers: `respawnPlayer`, `startLevel`,
  `advanceLevel`, `playSound`, `playNote`, `playTune` (A = `TUNE_*`),
  `lockInput` / `unlockInput`, `startTimer` (use timers 1–4 alongside
  tunes), `setRegion` / `clearRegion`, `copyRect`, `copyArea`,
  `shiftAreaDown`, `swapColorRect`, actors, sprites, `playBubble`,
  `panCamera` / `returnCamera`.
- **swapColorRect** (A = from color, X = to color, rectangle `swapX/Y`,
  `swapW` columns × `swapH` pixel rows, any row/height, columns wrap,
  rows within 0–47, W/H ≥ 1): recolors matching background pixels,
  objects untouched (keep moving objects out). ~45 cycles/pixel. Returns
  carry set if the player is active and now inside a solid pixel. Meant
  for a ghost ledge: a switch swaps the shadow color to a solid color
  unused elsewhere in the level, a timer swaps it back (`ghostEvents`).
- **Friends** (generic, used by title and boss): `addFriend` (X = column,
  Y = standing row, A = color; returns X = index) uses actors
  0..friendCount-1. A handler calls `updateFriends` every `FRIEND_TICKS`
  on its own timer; it returns A = friends not gone (Z = none left, stop
  the timer). States `FRIEND_HOP` (random rest/height, `SND_HOP` on
  takeoff via `hopChirp`; `friendStopHops` bit 7 → stand once landed;
  `friendLowHops` bit 7 → hops of 1 or 2 rows, never 3, for a low cage),
  `STAND`, `FALL` (gone below row 47), `CHEER` (`cheerProfile` from
  `friendHopPos` = 0: 3 quick hops, bit 7 = chirp, $FF → `RUN`), `RUN`
  (a column right per step, gone off screen), `GONE`. `startLevel` clears
  `friendCount`, `friendStopHops` and `friendLowHops`.
- **Actors:** `actorX/Y/Color` (8, `ACTOR_HIDDEN` = $FF) drawn over the
  screen by `drawActors` with `plotColor` (screen only: not solid, never
  change the level). Handlers move them. `startLevel` hides them.
- **Regions:** `setRegion` (X = slot 0–1, Y = `REGION_*` rectangle from
  `regionDefLeft/Right/Top/Bottom`, inclusive, no wrap). `checkRegions`
  posts `EVT_REGION` on entry, re-arms on leaving; skipped while the
  player is inactive. `startLevel` clears them.
- **copyRect** (X = `RECT_*`): copies art (`rectSrcLo/Hi`, `rectX/Y`,
  `rectWidth`, `rectHeight` in pixel rows) onto the background; rectY and
  height must be even (byte copy). Source = `imageConvert.py --rect`
  output (see Art rectangles). Uses `screenPtr` as the source (free
  outside drawing). Permanent until the level restarts. Fast path when
  the rectangle doesn't wrap past column 127 (~16 cycles/byte; 364
  bytes ≈ 6K cycles), else ~48 cycles/byte.
- **copyArea** (`areaSrcX/Y`, `areaDstX/Y`, `areaW`, `areaH` even):
  background → background (art parked off screen on a locked level), no
  wrap, ~16 cycles/byte. (A keep-the-bottom-row option was removed once
  the boss art was made byte aligned.)
- **shiftAreaDown** (`areaDstX/Y`, `areaW`, `areaH` even, ≥ 2): moves
  that background rectangle down a byte row (bottom-up copy): the bottom
  2 rows are lost, the top 2 become `levelBgColor`. ~16 cycles/byte
  (blue_boss sink: 25×36 ≈ 7K cycles a step).
- **Sprites:** `spriteX/Y/SrcX/SrcY/W/H` (`SPRITE_COUNT` = 2,
  `SPRITE_HIDDEN` = $FF in `spriteY`), drawn by `drawSprites` after the
  actors: the W×H art at (SrcX, SrcY) in `background` (source row and
  height even), or in art of its own if `spriteArtHi` ≠ 0
  (`spriteArtLo/Hi`, `spriteArtStride` bytes per byte row: `--rect`
  output; `startLevel` sets `spriteArtHi` = 0), any destination row (odd
  rows shift the nibbles: `spriteOddTop/Bottom`), `levelBgColor` pixels
  transparent. Screen only (not solid; handlers check touches). Cut at
  every edge (left clipping added for the yellow boss's boulder); only
  `spriteY` = $FF is hidden, so a sprite may start above the screen at
  an even negative row ($F8..$FE; an odd one would draw wrong). ~45 cycles/byte
  (4×4: ~600 cycles, ~1000 on an odd row). `startLevel` hides them.
  Verified in the emulator (odd row, transparency).
- **Title scene** (`titleEvents`, timers 1 friends / 2 script, region
  slot 0, camera pan): tune; 4 friend actors hop randomly via `random`:
  each rests
  `HOP_WAIT_MIN` + (`random` & `HOP_WAIT_RANDOM`) steps (8–70 ticks),
  then hops 1/2/2/3 rows (`hopStart` by `random & 3`, `hopProfile`
  entries end with 0), `SND_HOP` on takeoff if on screen
  (`playSoundIfIdle`). The LFSR always starts the same, so the pattern
  repeats each boot; `REGION_TITLE` → lock,
  pan, 2 s of hopping, friends land, 3 earth frames (`copyRect` + a long sad note each: G5 Eb5
  C5 falling C minor, `titleFramePitch/Note/Delay` 124,158,189 /
  28,28,44 / 32,32,52 ticks), friends fall one
  by one left to right (note each), unlock when all gone; the player
  jumps in (fall off → level 1). All positions/colors/timing/art are in
  the `title*` and `regionDef*` tables; hole frame rectangles are in
  `build.bat`. New art (author's): `level_title.png` (closed) and
  `level_title_hole1..3.png` exported from Aseprite layers (the `.ase` stays
  out of the build by request: use the PNGs). Frames = smallest
  rectangle of change from the previous frame: (75,26) 21×22, then
  (73,20) 26×28 twice (frame 2 adds flying gray debris, frame 3 clears
  it). Friends on row 31 at 83/86/88/90 (was 91; moved so Nibble fits beside
  them in the ending) (mound top row 32, columns
  79–92); region (72,31)–(75,34) (moved there so the hopping friends
  are visible on the way). The scene pans the camera to
  `TITLE_CAMERA_X`=66 (shows 66–105) while the friends keep hopping; on
  `EVT_CAMERA_DONE` it waits `TITLE_FIRST_DELAY`=120 ticks (2 s, author's
  request) of hopping, then the first earth frame sets `titleStopHops`
  (friends stand once they land). On unlock it pans back
  (`returnCamera`).

- **Friend colors per world** (`FRIEND_*_WORLD`, used by the title, warp
  and boss tables; need not match the world): green = aqua $E, blue =
  orange $9, purple = pink $B, yellow = light blue $7 (was yellow: the yellow boss's
  checkpoint and sparkles are yellow). Title and warp order left to
  right: blue, green, purple, yellow world (blue and green swapped: the
  author finds blue easier).
- **Warp scene** (`warpEvents`, timer 1): only the first time level_warp
  starts in a game (`warpVisited` bit 7), the 4 friends (in hole order) appear on `WARP_FRIEND_Y`=35 at columns 5/15/25/35 above the
  4-wide holes (3–6, 13–16, 23–26, 33–36), stand `WARP_FALL_DELAY`=30
  ticks (1/2 s), then fall (`FRIEND_FALL`, gone below row 47).
  `EVT_FALL_OFF` (`warpFallOff`) picks the next level by column:
  0–9 blue_1, 10–19 green_1, 20–29 purple_1, 30+ yellow_1 (blue and
  green swapped, art too: the dark blue / dark green specks by each hole
  and in its off-screen fill) (`warpLevel`,
  `WARP_HOLE_WIDTH`=10), with `SND_LEVEL`. The `LEVEL_*` constants
  (`LEVEL_GREEN_1`, …) are the `.enum` in `levelDefs.asm`.
- **levelNext** (with `levelHandlerLo/Hi` just before the page-aligned
  `lineOffset` table, so they fill its padding; one entry per level, asserted):
  the level `advanceLevel` goes to (falling off by default, the Space
  cheat). green_1 → green_2 → green_3 → green_boss; blue_1 → blue_2 → blue_3 →
  blue_boss; purple_1 → purple_2 → purple_3 → purple_boss; yellow_1 →
  yellow_2 → yellow_3 → yellow_boss; bosses → warp; puzzle_1 → puzzle_2 → puzzle_3 → puzzle_final → title (the bonus world:
  three flip puzzles; 2026-12-14 the author's maze puzzle_2 and its colored
  hint copy were deleted, play testers didn't like it, and the puzzles
  renumbered: the old puzzle_1 is now puzzle_3).
- **Ghosts** (`ghostEvents`, the handler of level_blue_2 and
  level_blue_3): timed color swaps, one row per switch in the shared
  `ghost*` tables (`ghostLevel` = levelId, `ghostSwitchX` = the switch's
  objX, `ghostSeconds`, `ghostFrom/To`, `ghostRectX/Y/W/H`). A level's rows must be
  together, at most `GHOST_MAX` = 4 (`TIMER_COUNT` − 1, one timer each; the debug build
  `BRK`s at `EVT_LEVEL_START` if not). `EVT_LEVEL_START`
  finds them (`ghostFirst`, `ghostLevelCount`; 0 = none); the level's
  ghost k uses timer `GHOST_TIMER`+k with its own `ghostStepsLeft`, so
  they can run at once (`ghostIndex` = the row being handled). Medium blue
  ($6) = a solid ghost (author's art: the doors match the solid ledge);
  it's only in the door rectangle, and a level's rectangles don't overlap,
  so sharing it is safe. Moving a switch or a ghost in the art means
  updating its row by hand (blue_2's upper switch moved once and stopped
  working). blue_2: ledge = upper switch (22,20), the 3 pink (shadow)
  platforms (row 11, columns 20–60) → medium blue (solid); doors = lower
  switch (71,38), the 6 medium blue doors (columns 15–59, rows 32–40) →
  pink (open). blue_3: 4 ghosts, see Levels. blue_boss: 1, timer only
  (`ghostFrom` = `ghostTo`: `ghostSwap` swaps nothing, the debug art
  check skips it; the clunk and clinks still play), the switch's
  cooldown (gray while it runs; author removed the ledge once switches
  showed active/inactive). Pink
  is the only possible "open" color: swapping to the background couldn't
  be undone. A swap that leaves the player inside something solid (a
  door closing on them) pushes them one column right (`ghostPushOut`;
  right of every door is open; author's choice: right, not left, so the
  last door can't skip to the exit), else one row down (author's
  choice: blue_boss's ledge turns solid while the player is in it,
  bumping the switch above), or `DEATH_CRUSH` if both are solid. The door swap is
  405 pixels, ~18K cycles: may drop a frame. Each switch (if its
  `ghostStepsLeft` = 0) swaps with `swapColorRect` + `SND_CLUNK`,
  for its `ghostSeconds` (blue_2: 8 s, tested: author says 8 is right; 3 too short, 10 too easy; blue_3's bridge 10 s, the author's choice for its round trip): `SND_CLINK` every second
  (e.g. 1–7 s of 8), plus 2 quick clinks in the last second (`GHOST_QUICK_STEPS`=3
  steps of `GHOST_QUICK_TICKS`=20: 7⅓, 7⅔ s of 8), swapped back + clunk at
  the end, then re-armed; presses meanwhile are ignored. `ghostStepsLeft`
  counts timer steps (seconds + `GHOST_QUICK_STEPS` − 1). `EVT_LEVEL_START` re-arms.
- **Beaten worlds:** `bossesDefeated` (`DEFEATED_GREEN/BLUE/PURPLE/YELLOW`
  = $01/$02/$04/$08 per world; `warpHoleBit` = each hole's bit); set only when a boss's
  outro is over (author's choice: the friend has run off, the controls
  come back: `bossFriendStep` green, `blueFriendStep` blue), except
  the debug Space cheat on a boss level (`cheatBeatBoss`), so the
  ending can be reached quickly. Each warp start fills every beaten hole: `copyArea` of its 10
  columns from +`WARP_FILL_SRC`=64, rows `WARP_FILL_Y`=38–47, and adds its
  friend hopping (`FRIEND_HOP`, title style) at `warpFriendX`, row
  `WARP_HOP_Y`=37. `gameStart` clears it. `warpFriendX/Color` tables.
- **Ending** (author's design; tested by the author in AppleWin): leaving the last boss with every world beaten
  (`advanceLevel`: next = warp and `bossesDefeated` = `DEFEATED_ALL`)
  starts level 0 with `endingPending`. `titleInit` adds the 4 friends
  as usual (no tune yet), then `endingStart`: `endingOn`, controls
  locked, the player inactive (not drawn) with `playerXHi` set so the
  camera shows the friends (`ENDING_CAMERA_X` = `TITLE_CAMERA_X` 66),
  Nibble = a fifth hopping friend, white, at (92, row 31, on the mound's top like them); no title region. `ENDING_HOLD` 360 ticks (6 s; author's choice), then
  `panCamera` to `ENDING_TITLE_X` 1 (the title, columns 9–32, centered;
  the short way from 66 is right, wrapping past 127: asserted, author's
  request); on arrival `TUNE_TITLE` and `endingWait`: Return (`readKeys`) calls
  `gameStart`, Esc quits as always; Return before that is ignored.
  `startLevel` clears `endingOn` / `endingWait`, `gameStart`
  `endingPending`.
  Easter egg (author's): a happy sun in level_title's sky, columns
  108–118, rows 0–7, which only the ending's pan shows, until the bonus
  path is open (below). Until then the camera never shows past column
  107 (the title scene's pan: 66–105; falling into the hole: up to 107)
  or left of 119 (the tree stops Nibble at column 11). Keep it that way
  when changing the title page, `TITLE_CAMERA_X` or the hole.
- **Bonus world** (author's design and title art): `advanceLevel` sets
  `bonusUnlocked` when leaving the last boss starts the ending (only a
  real ending; the idle credits don't), which `gameStart` keeps until
  reboot (not saved to disk). Every title page start from then on
  (`titleInit`), the ending's own included (author's idea: its pan shows
  the open path and hole as a teaser), swaps `BONUS_CLOSED_COLOR` gray 2 ($A)
  to `BONUS_OPEN_COLOR` medium blue ($6, the sky) in `BONUS_PATH_X/Y/W/H`
  (columns 113..127 and 0..11, rows 34..47; `swapColorRect`, ~17K
  cycles): the bases of the left tree (7–11, row 34) and the right tree
  (118–121, row 36) open, and the shaft under the sun (113–121 at row
  36, column 116 at rows 37–39, then column 115 down, 113–117 at the
  bottom) shows as a new hole.
  level_title.png uses gray 2 only there (every other gray, trunks and
  the hole frames' debris included, is gray 1, $5; no other image uses
  gray 2 since 2026-12-12) and must have no shadow
  ring: gray 2 has to be solid until the swap (a ring with a gray 2
  middle would make it open from the first game). Falling off at
  columns `BONUS_HOLE_LEFT`..`RIGHT` (113–117) with `bonusUnlocked`
  starts `LEVEL_PUZZLE_1` (`titleEvents`, `SND_LEVEL`); elsewhere the
  default (the warp). Simulated (title-scene region as a stop): closed,
  Nibble reaches columns 11–74 and nothing falls off; open, also 0–74
  and 112–127, falling off at 114–116, and the trunk at 109–111 keeps
  the sun side from the friends' mound. The ending's pan (columns 66 →
  127 → 40) shows the open hole and the left tree's open base. Bonus levels
  chain by `levelNext`; the last goes back to the title.
- **End credits** (author's design and art; emulator-tested, not yet in
  AppleWin): `ENDING_TITLE_HOLD` 300 ticks (5 s) after the title shows,
  `endingRoll` scrolls it up in the background: 2 rows per
  `ENDING_ROLL_TICKS` 12 with `copyArea` over itself (columns 1–40; ~2
  frames a step), followed by black (extra dirt rows were tried and
  removed); `objCount` = 0 so the title's platform scrolls too.
  After 24 steps it's black: `startLevel(LEVEL_CREDITS)`,
  `creditsEvents`. `images\credits.png` is 48 high, any width (256 now);
  `scripts\creditsConvert.py` adds 40 black columns before and after the
  art and cuts it into `CREDITS_COUNT` levels (4, the last nearly empty), each starting 88 columns after the one
  before, so 40 columns repeat. The handler holds the camera and moves
  `scrollOffset` a column per `CREDITS_TICKS` 12 (author's choice; 6 was too fast),
  `CREDITS_FAST_TICKS` 6 while the jump button is held (author's idea); at 88 it loads the next
  level and shows it from 0 (the load's `CREDITS_LOAD_TICKS` 5 frames are
  taken out of the wait, all of it at the fast speed, so the pan stays
  even; emulator-checked). Stops on the black screen after
  the art (`CREDITS_END`), and `CREDITS_END_HOLD` 60 later `gameStart`
  starts a new game (author's requests). Also an attract mode (author's
  idea): `TITLE_IDLE` 3600 ticks (1 minute, timer 3; `titleFriendStep`
  restarts it on any input) without input on the title page, with the
  camera where the game starts, and `titleIdle` goes straight to
  `endingRoll` (no friends, no sun), Nibble held and scrolled up with the
  title; then the credits and a new game. Not once the friends have
  fallen in. No player; the controls are unlocked so drips and
  geysers run; `endingWait` = `$C0` in the credits and the idle title
  scroll: bit 6 = any key but Esc calls `gameStart` (2026-12-22, the
  author's request; the debug Space too); the ending's title page and
  scroll keep `$80`, Return only, so a stray key doesn't lose the ending.
  Esc always quits.
  The PNG has no markers (no start or background), only object paths;
  objects start over at a load (the script lists those on screen then)
  and may not be cut by a level's edge (error). All credits levels share
  one id, `CREDITS_ID` 15 (the next new level is id 23); in the `LEVEL_*`
  enum keep them last (new levels go before `LEVEL_CREDITS`, in
  `levels.asm` and `levelNext` too). A wider PNG only needs a rebuild.
  Bad Disk spins (silent; `creditsDisk` / `creditsSpin`, sprite 0 with
  `yellowBoulder`, timer 2, `CREDITS_SPIN_TICKS` 8 a frame) over the one
  in the PNG: the script finds him (an exact copy of the sprite's first
  frame, exactly once; else a warning and he doesn't spin).
  The debug spill flash is off from the title on.
  Names: friends Peek (orange), Poke (aqua), Prof. Himem (pink), G-Sub
  (light blue; GOSUB); bosses The Heap (green), D. Fragment (blue),
  Breakpoint (purple), Bad Disk (yellow).
- **gameStart** (called by `main`): resets whole-game state (so far
  `warpVisited`, `bossesDefeated`, `endingPending`; not `bonusUnlocked`) and starts level 0. Call it to restart the game.

## Levels

- Each level is `$D00` bytes: `.align 256`, `levelData:` header page,
  `.align 256`, `background:`, `levelDataEnd:` (asserted).
- Header: `levelBgColor`, `levelSpikeColor`, `levelStartX/Y`, `levelScroll`
  (`$FF` = scroll), `levelId`, `levelShadowColor`, `objCount`, then 8
  tables (`objType`, `objX`, `objY`, `objWidth`, `objColor`, `objMin`,
  `objMax`, `objDir`) of `OBJ_TABLE_SIZE = 30` entries each = 248 bytes.
  8 bytes left for new header state; add new bytes after
  `levelShadowColor` (the active level's labels follow automatically).
- The active level lives at `ACTIVE_LEVEL` = `$1000`–`$1CFF` (free RAM
  between lo-res page 2 and the binary), not in the binary: game.asm
  includes `level_title.asm` in the `ACTIVE` segment (`start2000.cfg`: memory
  area at `$1000` with `file = ""`), so its global labels (`levelBgColor`,
  `objX`, `background`, …) get real addresses but no bytes are written.
  ca65's `.org` isn't per segment, so the code saves `codeOrg = *` and
  restores `.org codeOrg` after the include. Garbage until `gameStart` →
  `startLevel(0)` copies level 0 in.
- **Stored levels** are LZ packed inside the binary. `src/levels.asm`
  (each level inside its `.proc levelNData`, back to back in level
  order, `LEVEL_SIZE` = `$D00` each; a `Level` macro line per level
  asserts size and position) links with `src/levels.cfg` into the raw
  `build\levels.bin`; `scripts/packLevels.py` packs each level into
  `build\levelsPacked.asm` (`levelPackLo/Hi` + `levelPackN:` streams, an
  assert on `LEVEL_COUNT`; it unpacks every stream again to check, and
  prints each level's packed size and the total on stderr), which
  game.asm includes before the level tables. `src/levelDefs.asm`
  (included by levels.asm and game.asm) has `OBJ_*`, `LEVEL_SIZE/PAGES`
  and the `LEVEL_*` enum + `LEVEL_COUNT`.
- **LZ format** (replaced RLE, 23,296 → 16,077 bytes for the same 22
  levels): per level, tokens with a control byte C: `$00–$7F` = literal,
  the next C+1 bytes; `$80–$FF` = match, (C & `$7F`) + 2 bytes (2–129)
  copied from what is already unpacked, 1–256 bytes back; the next byte
  = 256 − distance (`$FF` = 1 back = a run, `$80` = the same column a
  byte row up). Matches may overlap what they write, so the copy must go
  forward. No end marker: a stream unpacks to exactly `LEVEL_SIZE`
  bytes. The packer finds the cheapest tokens (working backward; fewest
  bytes, then fewest tokens). Tried and dropped: 2-byte distances (only
  ~900 bytes less in all), a faster loop for runs (no faster: runs are
  few). The author said changing art for packing is a last resort.
- `startLevel(A)` → `copyLevel` (unpacks the stream into `$1000` until
  `levelDataEnd`, using `mapPtr` source / `screenPtr` destination /
  `tilePtr` match; ~18 cycles/byte; 65–91K cycles = 3.8–5.3 frames
  per level, checked by running the assembled code in a small 6502
  emulator against levels.bin) → reset queue/timers, pick handler →
  `initObjects` → player start → `playerInit` → post
  `EVT_LEVEL_START`.
- Order (= ids 0–14): 0 `level_title` (title page, was level0), 1 `level_warp` (pick a
  world), 2 `level_blue_1`, 3 `level_purple_1`, 4 `level_green_1`,
  5 `level_green_2`, 6 `level_yellow_1`, 7 `level_green_boss`,
  8 `level_blue_2`, 9 `level_blue_3`, 10 `level_blue_boss`,
  11 `level_purple_2` (the author's, done for now), 12
  `level_yellow_boss`, 13 `level_green_3` (the author's, with geysers,
  done for now), 14 `level_purple_boss` (appended; play order comes from `levelNext`).
  Then number ≠ id (id 15 = the credits): 15 `level_purple_3` (id 16),
  16 `level_puzzle_3` (id 17; was level_yellow_2, then level_bonus_1, then
  level_puzzle_1), 17 `level_yellow_3` (id 18), 18 `level_puzzle_final` (id 19),
  19 `level_yellow_2` (id 20; the author's, done), 20 `level_puzzle_1` (id 21),
  21 `level_puzzle_2` (id 22). 22+ credits. Procs are
  `levelTitleData`, `levelWarpData`, `levelBlue1Data`, … Worlds: each has a
  friend whose color matches the world, 2–4 levels + a boss (planned).
  The boss level's dark green spike color is intentional.
- **level_blue_3** (the author's design; tested and liked; replaced
  Claude's generated placeholder). Start (55,2).
  Four ghosts (all 8 s), switches matched by objX:
  top left switch (13,6) → top middle pink ledge (columns
  62–68, row 12); top right switch (116,6) → the medium blue
  horizontal door (62–68, row 18) turns pink (open); lower middle switch (52,37) → the 2
  bottom pink ledges (rectangle 38,37 33×1: 38–48, 58–70); lower
  left switch (32,37) → the medium blue door (column 73, rows
  31–42, gray caps at rows 30 and 43) turns pink (open). Ledges turn
  medium blue (solid). Medium blue is the ghost swap color: the doors
  are drawn in it (closed = solid), ledges turn it; it's in no other
  pixel, and the rectangles don't overlap. The shadow ring
  (pink center) is at 116–118, rows 31–33, with 2 more pink pixels above
  it (117, rows 29–30): open decoration, outside every ghost rectangle.
  Pink must be the shadow color, or the ghosts do nothing useful. Right
  of the door is open on all its rows (push-out is safe). 6 crumbling
  ledges on row 12 (12, 28, 44, 81, 98, 115). Checkpoints (22,11) (so dying can't skip the wait for the ghost bridge), (65,29),
  (75,11), (78,37) and (109,11); the last is there so hitting the top
  right switch and dying can't respawn the player back in the middle.
  Switches never set the respawn point here (author's choice: a
  crumbling ledge is under the top right switch); only `bossSwitch`
  does that.
- **level_blue_boss** (id 10, `blueBossEvents`; the author's art and
  design; played and beaten by the author in AppleWin). Locked
  screen 0–39; start (24,3). Art (all byte aligned): bricks rows 32–33
  (columns 3–25), 3 pillars rows 34–41 at columns 3–8, 12–17, 20–25
  (undamaged, slightly, more), magenta lava below, row 42 the way out
  (stays), the cage (medium blue, columns 31–37, rows 35–39, on a dark
  blue floor, row 40; friend at (34,39); its way out medium blue along
  row 39 to the right wall pixel (39,39)), a dark blue floor block above
  it (columns 29–39, rows 31–33: Nibble lands there when the crumbling
  ledges are gone; author's change, replacing a lava → wall swap in
  the outro), the exit plug (medium blue, column 1, rows 42–47), a
  staircase of 5 gray crumbling ledges (rows 27…11) up to the
  switch (35–37, row 6, in a dark blue box, nothing under it; no
  shadow color). Off screen: arm-up frame (rock in hand) columns 41–63 and
  straight-arms frame 79–101, rows 8–31, both drawn at columns 1–23
  (they're 38 apart, so offsets +40 and +78: the bodies line up); rows
  6–7 and 32–33 of the copies are blank, so a 26-row copy erases above
  or below him (`blueBossDraw`: A = source column, X = source row, Y =
  destination row). Boulder 4×4 at (41,38) (same as the rock in the
  arm-up frame at screen (1,16)); explosion 72–77 × 34–41; blank
  64–69 × 34–41 (erases a pillar).
  Script (`bluePhase`, timer 2): locked, wait until Nibble lands
  (`FLAG_GROUND`), `BLUE_DROP_DELAY` 30, the boss drops in (top at rows
  2, 4, 6, 8, `BLUE_DROP_TICKS` 3), thunk (`SND_BUMP`) that bumps
  Nibble from 24 to 25 (`bluePushPlayer`, introducing what his hops do;
  author's request), `BLUE_SONG_DELAY` 30, `TUNE_BOSS`; its
  `EVT_TUNE_END` unlocks (like green). Fight:
  idle `BLUE_IDLE_MIN` 40 + (`random` & $3F) ticks (`BLUE_THROW_IDLE_MIN`
  80 + that after a throw; author's request), then 1 in 2 a hop
  (`BLUE_HOP_CHANCE` 1; was 1 in 4)
  (`SND_JUMP`, 2 rows up for `BLUE_HOP_TICKS` 10, down with a thunk;
  `bluePushPlayer`: Nibble standing on row 31 at column ≤ 25 is pushed a
  column right if open, so from 25 into the lava), else a throw (arm-up
  frame for `BLUE_ARM_TICKS` 60, then the straight frame + a boulder,
  `SND_PEW`). Nibble may climb on him (author's request; the old
  `BLUE_LEFT_LIMIT` 22 was removed): after every frame `blueBossDraw`
  checks whether it was drawn over Nibble and lifts him 1 or 2 rows (he
  rides a hop up, falls when it lands), else `DEATH_CRUSH` (under a
  foot landing from a hop: author's choice).
  Boulders (`throwBoulder`, `moveBoulders`, `boulderTouch`; timer 4,
  every tick): start at (1,16), a column right every `BOULDER_STEP` 3
  ticks, rows by an 8.8 slope = (player row − 18) × 256 / (player
  column − 3) (a small divide; |slope| < 1), aimed so the boulder's
  middle crosses the player; kept on rows 0–44; smashed (`SND_CRACK`)
  after column 35 (the wall is 39). Touching a non-transparent pixel of
  the art kills (`DEATH_BOULDER`). Simulated: an idle Nibble on the
  bricks gets hit.
  Switch: a timer-only row in the `ghost*` tables (cooldown 8 s, the
  switch gray meanwhile); `blueBossEvents` passes everything it doesn't
  handle to `ghostEvents`. `blueSwitch`: during the fight, with the
  ghost armed and no pillar exploding, the press goes to `ghostEvents`
  first, then `bluePillarHit`: each pillar left takes the next one's art
  (right to left), the explosion goes on the rightmost
  (`SND_CRUMBLE`), `BLUE_EXPLODE_TICKS` 20 later the blank (`blueTick`).
  Last pillar (author worried about dying in the outro): lock, stop the
  script, stop the switch's cooldown timer and remove the crumbling
  ledges (a quiet outro: their cracks, crumbles and the clinks were
  noise; author's request), hide the boulders (Nibble falling down the crumbling ledges
  lands on the floor block), the friend stands. After the blank: sink (18 steps of
  `shiftAreaDown` on columns 1–25, rows 6–41, `playBubble`, 6 ticks
  each; rows 6–7 in case he's mid hop), medium blue
  gone (`blueSwap` tables: the cage, columns 31–39 × rows 35–39, incl.
  the way out along row 39 → black; exit → black),
  `SND_SWITCH`, 60 ticks, `TUNE_TITLE`, its end + 60, the friend cheers
  and runs off through (39,39), which is then plugged dark blue,
  `DEFEATED_BLUE`, unlock. Falling off at column 1 ends the level.
  Emulator-tested with this art: Nibble ends the outro safe at (36,30). Friend steps run from timer 4 (a counter),
  so timers are 0 tune, 1 ghost, 2 script, 4 every tick (3 free; fewer
  events per tick). Emulator test: intro, fight (hops, throws, deaths),
  3 presses (one during the cooldown ignored), outro to the end; rows
  42–47 unchanged except the exit, no medium blue left, the sink area
  empty.
- **level_yellow_boss** (id 12, `yellowBossEvents`; the boulder run, the
  author's idea; played by the author in AppleWin, incl. the steady
  boulder fix).
  Art: Claude's spiral slope, then the author's bumps, specks, cage,
  checkpoint and the friend's way out: one corridor down a row every 8
  columns on average, twice round the 128 columns (lap 2 under lap 1),
  gray rock with yellow sparkles (author's choice: the world's color as
  detail, like green's brown walls; was yellow rock with orange specks),
  black background, start (13,1), checkpoint at
  column 0 (row 28: the start of lap 2, halfway). Distance = column (+128
  on lap 2: row ≥ 17 + column/8); formula floor = `YB_TOP` 13 +
  distance/8. The boulder: sprite 0 with its own art (`yellowBoulder`,
  from `images\yellow_boss_sprite.png`: 8 frames of 8×8 side by side,
  black transparent; frame = ((distance − `YB_DROP_X`)/2) & 7, so frame
  0, upright, is at column 2; the author's PNG had another emulator's
  palette, swapped for the project's, indices unchanged), row from the
  distance (bottom on the formula floor under distance+2; drawn over
  bumps; column, frame and row all from the shown distance = Nibble's
  + floor(boulder − Nibble) in 8.8, one column back while its fraction
  is behind his, so it doesn't shake while the camera follows him:
  author's report, measured 56 → 1 direction reversals in 4 s of
  running; `ybPassed` uses the true distance), `YB_SPEED` $29 (Nibble's `MAX_VX` $2B), random hops
  (`ybHopRows`, up to 3 rows, `SND_BUMP` landing; none from `YB_NO_HOP`
  232). Touching its art = `DEATH_BOULDER` (`ybTouch`), and so does its
  left edge passing Nibble's distance (`ybPassed`; author's request: a
  dip or a hop let it by and he could walk the rest; the final hole is
  past where it stops). Intro (level start, and a respawn at the start):
  locked while Nibble falls; once he lands the boulder drops in at
  column 2 from 8 rows above its resting row (2 rows every 3 ticks,
  from above the screen), thunk; the first time `TUNE_BOSS` plays and
  the controls stay locked until it ends, then they come back and it
  rolls (`ybWait` = `YB_WAIT_TUNE`; author's request); a respawn at the
  start: controls back at once, and it rolls at once (`YB_WAIT` 0). A checkpoint respawn
  (`EVT_RESPAWN`) puts it `YB_GAP` 16 columns behind him, rolling at once
  (author's request: a 60-tick wait after dying was too easy; a gap of 8 too hard). Timers: 0 tune, 1 every tick (`ybTick`: boulder, friend
  steps), 2 outro (`ybPhase`: FALL, DROP, RUN, SPIN, SMASHED, SONG, CHEER,
  RUNOFF, DONE).
  End: the yellow world's friend (light blue) hops in the cage (medium blue $6, like the other bosses; columns
  120–126, rows 36–41, standing row 40); the cage's left wall stops
  Nibble over the 1-wide hole at column 119 (rows 43–44), which drops
  into a tunnel (row 45) leading left and off the bottom at columns
  107–109. `REGION_YELLOW_HOLE` (119, 43–45) locks the controls, once
  (the handler clears the region: after the outro Nibble may climb out
  and drop back in, which used to lock him for good); at
  `YB_CAGE_HIT` 242 the boulder smashes into it (`SND_CRACK`), the cage
  → background (`swapColorRect`), the friend stands on row 41; the
  boulder spins in place (`ybSpinStep`: 16 frames, 4 ticks each, a
  `playBubble` each; author's request), blinks 4 times (6 ticks each
  way) and is gone, 60 ticks,
  `TUNE_TITLE`, its end + 60, cheer, run off (row 41 past column 127 into
  the author's passage, columns 0–15, and its shaft at 15),
  `DEFEATED_YELLOW`, (0,41) plugged gray (`YB_ROCK_COLOR`) (the player must not follow
  the friend), unlock; Nibble walks the tunnel and falls off → warp.
  Emulator run: intro (locked fall, drop rows −8…4 then 5, frame 0,
  tune, roll at its end), idle death, start respawn (intro, no tune),
  checkpoint respawn (boulder at 112 for Nibble at 128), passing kills,
  the ending through to the warp with the yellow bit set and the plug.
- **level_purple_boss** (id 14, `purpleBossEvents`; the skull, the
  author's art and design; played in AppleWin by the author several
  times: works great). Locked screen 0–39 (lock L middle column 20), start (18,0).
  Yellow skull with brown outlines (brown specks in the lower jaw, the
  same in all frames); its jaw has 3 frames in the PNG: closed in place
  (columns 2–36, top row 6; walls at columns 0 and 39, the geyser at 37), 2-up at +47 columns and
  3-up at +87 (the upper jaw 2 / 3 rows higher; checked: the rest is
  identical). `scripts/diffFrames.py` (run by build.bat) writes
  `build\purpleJaw.asm`: straight-line `lda #v` / `sta background+off`
  routines that store only the bytes that change (`pbJawOpen` closed→2-up
  and `pbJawShut` back: 279 bytes, ~1.1K cycles; `pbJawUp3` / `pbJawDown2`
  2-up↔3-up: 183), only for pixels that are skull colors (8, 13) in some
  frame, so the switch frame inside the window is untouched; the
  background must show the frame the routine starts from. `pbJawTo` steps
  the jaw (3 → closed via 2-up), thunk (crack for the chomp), then fixes
  Nibble: rising lifts him (riding the top, up to 3 rows), 3→2 pushes him
  down a row (the art always leaves room), the chomp crushes him in the
  mouth (`DEATH_CRUSH`). Intro: locked; once Nibble lands, the glowing
  eyes light up (the eye sprite), 30 ticks, `TUNE_BOSS`, at its end the
  eyes go off and the controls unlock (the jaw opening in the intro was
  dropped once the jaw opened at random in the fight; author's request). Switches (by objX): lower (1,34) and upper (36,1),
  both gray in the intro. While the lower one is armed the jaw opens and
  shuts at random (`PB_IDLE_MIN` 90 + random & $7F ticks, open
  `PB_IDLE_OPEN` 30; lifts a rider, crushes in the mouth; author's idea;
  phase IDLE_OPEN, a lower press then starts the pattern from 2-up).
  Lower (armed = its aqua) → the upper armed
  (aqua, lower gray) and the jaw pattern: 2-up `pbLong`, 3-up `pbUp3Min`
  + random & $0F, 2-up long, 3-up, 2-up `pbShort`, chomp (tables per
  round, faster each hit: 100/84/70, 40/34/28, 20/17/14 ticks), so
  Nibble crosses the mouth to the geyser (37,37, dark blue elevator to
  row 6) and jumps off its top into the upper switch. After the chomp the
  upper switch stays armed `PB_ARM_TICKS` 270 (4.5 s, ~2 geyser cycles,
  the same every round; author's choice), then it goes gray and the lower
  one is armed again (`SND_CLUNK`); the lower one is ignored while the
  upper is armed. A respawn (`EVT_RESPAWN`, `pbRespawn`) while the upper is
  armed disarms it the same way, stopping the pattern and shutting the
  jaw (author's request: dying in the chomp, then running to the geyser
  was a cheat). Upper pressed = a hit (the jaw chomps shut if open):
  the lake dries (`swapColorRect` dark blue → gray, columns 2–35, rows
  37–39, 40–42, 43–44), `SND_CRUMBLE`, and the glowing eyes flash 4 times
  (sprite 0 from the off-screen art at (60,42) 17×6, the orange on rows
  43–46, black transparent, drawn at (12, 14 − the jaw's rise) so it
  stays in the sockets; `PB_EYE_TIMER` 4, 6 ticks each way; a sprite, so
  the background and the jaw code are untouched). Third hit: lock, `playerHold`, the
  lower switch removed (erased, `OBJ_NONE`; author's request), the lower
  jaw (6–33 × 36–39) yellow → gray (part of the dry lake bed), once the eyes are done the skull
  above it sinks (`shiftAreaDown` columns 2–36, rows 6–35, 15 steps of 6
  ticks, `playBubble`), Nibble falls, the cage (light blue: bars,
  floor and the way out along it, 34–39 × 42–46) → black, the friend
  drops a row onto row 46, `SND_SWITCH`, 60, `TUNE_TITLE`, its end + 60,
  the pink friend (hopping in the cage at (36,45) during the fight, author's
  request; only 3 rows tall, so `friendLowHops`) cheers and runs off right through (39,46), then plugged purple, `DEFEATED_PURPLE`, the light blue path inside the left
  wall (columns 1–4, rows 34–47) → black, `geyserStop`, unlock; falling
  off → warp.
  Column 0 is wall (the author's), so Nibble walking left stops over the
  hole and drops.
  Timers: 0 tune, 1 script (`pbPhase`: WAIT, OPEN, SHUT, FIGHT, PATTERN,
  SINK, SONG, CHEER, DONE, IDLE_OPEN), 2 the upper switch's time, 3
  friend steps, 4 the eyes. The jaw window (`diffFrames.py --window`) and
  the sink are columns 2–36: keep column 1 and the geyser's column out.
  Emulator test: intro (lift, frames), the pattern (each frame checked
  against the PNG), lower ignored while armed, time-out, chomp crush,
  push down, lift, 3 hits (lake), the outro to the end, the exit to the
  warp, the right edge wall.
- **level_yellow_3** (id 18, `yellow3Events`; the author's design, a
  peek at the yellow boss; done, played by the author in AppleWin;
  Nibble can't get past column 110, so the boulder only shows at the start
  and the end). Bad
  Disk sits on a ledge out of reach, drawn in the art as an exact copy
  of the boulder's frame 0 at (`Y3_DISK_X`, `Y3_DISK_Y`) = (2,2). Falling
  off the exit (near column 20, so the camera still shows him) doesn't end
  the level: his 3 colors (orange, pink, brown) in that 8×8 square become
  the background, sprite 0 takes his place (`yellowBoulder`, as in the
  credits), `Y3_PAUSE_TICKS` 30, rocks (frame 0 a column right and back, twice,
  `Y3_ROCK_TICKS` 12; frames 1,0,1,0 looked like rolling), rolls right to `Y3_FALL_X` 6 (a frame a column, `Y3_ROLL_TICKS`
  5), falls down his shaft by `geyserFall` spinning (a frame and a
  `playBubble` every `Y3_SPIN_TICKS` 4), and when his bottom reaches row
  47 (drawn there once) `startLevel(levelNext)` = the boss, without the
  level sound (author's choice); the boss level then drops him in again.
  His shaft must be open at columns 6–13 from row 10 down (the author
  widened it). Timer 1.
- **Flip puzzles** (`flipEvents`): level_puzzle_1, _2 (below) and
  level_puzzle_3 (id 17; was level_yellow_2, then puzzle_1; a logic
  puzzle, the author's idea and art; moved to the bonus world because it
  is a puzzle, not a platform level; checked by a simulation: shortest
  solution 12 room moves, two one-way drops, nothing stuck): every press of any switch exchanges medium blue (solid) and pink
  (open, the shadow color: needs the ring) in the whole background
  (`flipLevel`, a 256 byte `flipTable`). `EVT_LEVEL_START` lists the
  background bytes with either color (`flipFind`; `flipListLo/Hi` at
  `$1D00`/`$1E00`, at most `FLIP_MAX` 255, debug `BRK` if more), so a
  press only visits those: ~42 cycles/byte, aim for ≤ ~120 bytes to fit a
  frame (the example has 46). No timer, no rectangles: doors and ledges can move in the art
  without code changes, but use those two colors for nothing else (moving
  objects included). Switches never go gray. `flipState` bit 7 = flipped;
  `EVT_CHECKPOINT` saves it, `EVT_RESPAWN` goes back to the saved one
  (start = as drawn).
  Planning: rooms = nodes, doors = edges marked always / 0 (drawn pink) /
  1 (drawn blue), switches = moves between a room's two states; ledges are
  the reverse (a blue one is usable in 0). A ghost switch in a drop = a
  one-way edge that also changes the state.
- **Planning more flip puzzles** (2026-12-14, the author's request: two
  more like puzzle_1, the author draws them, Claude makes the graphs).
  The author's spec: 7–10 rooms, a loop or two at the start, and an exit
  route of 3–4 rooms that **reuses rooms of the loops** through passages
  of its own that open only in the right polarity, so the player has to
  bring a room into the state that opens the exit (as in puzzle_1). A
  tail of new rooms after a gateway was rejected: a plain path, no
  challenge. Say where every switch is, solid and ghost. Never stuck.
  Method (Claude's, scripts were in the session scratchpad, not the
  repo; rebuild them if needed): state = (room, polarity), 0 = as drawn;
  an edge = (a, b, open in any/0/1, two-way or one-way drop, ghost flip
  or not; ghosts only on drops); a solid switch = (r, p) → (r, 1−p).
  BFS from (S, 0) for the shortest solution; a reverse BFS from the exit
  states finds stuck states (any reachable state that can't reach the
  exit). Constraints: drops acyclic (they must stack by height), every
  room reached, every passage used in some reachable state, the exit
  passages only at the end of the shortest solution. Random sampling
  gave short, easy graphs (walk to a switch, press, leave); hill
  climbing (mutate one passage's condition / direction / ghost, or the
  switch set) worked, scored on room moves, polarity changes (presses +
  ghosts, capped), rooms revisited, the longest distance to the exit,
  exit rooms visited earlier in the wrong polarity, minus extra
  switches and a switch in the exit route's first room. Then prune by
  hand (a room only entered by an exit passage is a dead tail: removed).
  Drawn by the author and checked with the game's physics (Claude's
  simulator: every place × polarity, presses at the moment of contact;
  no stuck state in either):
  - **level_puzzle_1** (id 21): rooms S, A–F; switches in B and D;
    ghosts in the drops E→D, D→C and B→E. S↔A 1, B↔C 1, C↔S 0, C↔F 0,
    F↔E 0; exit route B→E ghost, E↔A 1, A→X. Fewest polarity changes 5.
    The S↔A door is never usable (S is only reached in 0): a tease, the
    author's choice.
  - **level_puzzle_2** (id 22): rooms S, A, B, C, D, F, G; switches in
    B, D and G; a ghost in the walled 3-wide drop C→corridor to D (a
    1-wide ghost in a wider shaft can be left and re-entered: two flips).
    S↔A pink door, B→S through the wrap (a pink door, or S is a dead end
    in 1), B↔C pink door, B↔D blue hatch + lift, G↔corridor the ring
    (pink), G→F pink stairs (the top step, blue, opens into F in 1), C↔A
    pink ladder under a blue hatch, A→X a blue ledge. Fewest polarity
    changes 3: press B, drop to D, press D, walk to G, press G, climb to
    F, C, up the ladder, out.
  Once a level is drawn, encode its real doors and ledges and re-check
  (jump reach can add passages).
- **level_puzzle_final** (id 19, `puzzleFinalEvents`; the author's art
  and idea): the bonus world's last room, "THANKS FOR PLAYING" in purple
  letters (rows 17–23) in an orange cave. Nibble starts at (26,11) and
  falls onto a 7-wide light blue platform (row 14, columns 23 → 104, the
  credits' pace: 5 columns/s), so riding shows the message with no input;
  he may also climb the letters or run on the floor. A light blue
  elevator (112–113, rows 14–29) and the exit shaft (110–114, row 33
  down) at the right end; falling off → title. The 4 friends hop on the
  floor's 4 mounds (tops on row 31; `finalFriendX` 37/58/81/100, row 30,
  `titleFriendColor` order), stepped by `updateFriends` on timer 1 every
  `FRIEND_TICKS`. Simulated: everything reachable (columns 21–115) can
  reach the exit; nothing stuck.
- **Color conventions** (author's, all worlds except yellow): moving
  platforms light blue, checkpoints yellow, crumbling ledges orange,
  switches aqua (gray when inactive, set by code), drips = the spike color (poison). Spike colors: blue and
  purple magenta ($1; the author didn't like pink in purple, so the two
  worlds share it), green dark green, yellow purple ($3; author's choice, was
  magenta; the yellow boss has none). Background black
  with dark blue / brown / purple walls. Ghost (shadow) pink / solid
  medium blue in level_blue_2.
- **Add a level:** PNG in `images\`, a line in `build.bat` with a new
  unique `--id`; in `levels.asm` a `.proc levelNData` include and a
  `Level` line; a `LEVEL_*` entry at the same position in the
  `levelDefs.asm` enum; a `levelNext` entry and a `levelHandlerLo/Hi`
  entry for its id in `game.asm`.
- **Memory** (2026-12-12, every planned level in: 22 levels + 4 of
  credits): the binary loads at `$2000` and ends at `$B130` (asserted at
  most `$BF00`). `lineOffset` is page aligned, so the end moves in 256
  byte steps: 3,554 bytes really left for code and levels
  (`levelHandlerEnd` `$B01E` to `$BE00`; debug build). Below the binary,
  `$0E00`–`$0FFF` and `$1F00`–`$1FFF` are free too, and `$0C00`–`$0DFF` except on a IIgs (its sound tables) (not loaded: garbage
  at startup; `$1D00`–`$1EFF` is the flip puzzles' byte list). 17,932
  bytes are packed levels (26, incl. 4 of credits; 2026-12-14); a playable level is
  470–1,000. If it ever runs out: aux memory (as in
  commit a7351ab).

## Level PNG format (scripts/imageConvert.py --level)

**Aseprite sources:** some PNGs are exported from layered `.ase` files
(not in the build): `images\level_title.ase` (→ `level_title.png`,
`level_title_hole1..3.png`) and `images\level_purple_boss.ase` (→
`level_purple_boss.png`). Whenever reading or converting one of those
PNGs, compare modification times and warn the author if the `.ase` is
newer than its PNG (an edit not exported yet; author's request).

Drawn in Aseprite. 128×48 indexed PNG, 19-entry palette: 0–15 the lo-res colors in Apple
order, 16 MARK chartreuse (128,255,0), 17 PATH cyan (0,255,255),
18 PATH2 rose (255,0,128).

**Player start:** exactly one lone white pixel (no white among its 8
neighbors). White blobs are ordinary pixels. Not directly on a spike.

**MARK groups** (4-connected, must not touch), told apart by shape:

| Shape | Meaning |
| --- | --- |
| 1 pixel | spike color = pixel to its left; becomes a spike (at most one that isn't a switch end; none = no spikes, `levelSpikeColor` = `$FF`, which matches no color, so the engine needs no check; the converter notes it on stderr. Title and warp have none) |
| two 1 pixel markers, 2 apart in a row or column | switch: the pixel between is the switch color (not white, background or spike); becomes 3 solid pixels. A lone pixel 2 from two others is an error. Shadow color between = ghost switch (aqua, not solid; see Objects) |
| 2×2 | background color = pixel left of its top left (exactly one) |
| 1w×2h | checkpoint: bottom 2 pixels of a column ≥3 tall on solid ground |
| 2w×1h | crumbling ledge: 2 end pixels of a 1-high row ≥3 wide |
| 3×3 L (left column + bottom row) | lock the screen; L's middle column = screen column 20 (at most one; start must be on that screen) |
| 3×3 ring (8 pixels around the middle) | shadow color = the middle pixel (at most one; not background or spike; no object or switch may be that color); the ring becomes the shadow color |

**Paths** (PATH and PATH2 behave the same; alternate them so paths can
touch). Fill the pixels the object sweeps but doesn't start on:

- Horizontal: one row beside the platform. Platforms must be ≥2 wide.
- Bullet: a single pixel at one end of a horizontal path; fires toward
  the other end.
- Vertical: a rectangle the platform's width above/below it.
- Drip: 1-wide vertical path with the drip pixel at the top.
- Geyser: 1-wide vertical path with the geyser pixel at the bottom (it
  may be part of a wider row of its color, e.g. a lava pool's surface:
  then just the pixel under the path). A pixel mid-path is an error. A
  geyser that isn't the spike color needs the pixel above its path open
  (converter error otherwise).
- Ambiguity rules: a strip with path on both sides wins, else the only
  strip 1 pixel high. A same-colored pixel above/below with its own path
  beside it doesn't count as thickness (stacked bullets). A strip ABOVE a
  vertical path is split where the other path color is below it, so
  drips/vertical platforms can sit side by side. Ledge markers use the
  same 1-pixel-high rule.
- More than 30 objects is an error.

## Frame timing (scripts/frameTime.py)

`python3 scripts\frameTime.py LEVEL [--frames N] [--at X,Y] [--input
"0:right 60:right+jump 64:none"] [--top N] [--csv FILE]` (not part of the
build) runs the real game in a 6502 emulator (`scripts/emu6502.py`:
cycle-counting NMOS core, page crossings and branches counted, no
decimal mode): `gameStart`, `startLevel(LEVEL)` (number or enum name,
e.g. purple_3), then `gameLoop` as a 64K IIe with no joystick; each
`waitVBL` call ends a frame (its wait skipped, `soundTick` run and
counted in the next frame). **Sound latency:** `waitVBL` checks for the
blank only between speaker toggles, so the next frame can start one
`soundStep` late (~`soundPitch` × 5 cycles: ~900 for the ride sound,
pitch 180): each frame's budget is 17,030 minus the step of the sound
playing at the previous wait (at its worst). This was green_1's drop
while riding its platform (2026-12-12: 97% work + the ride sound).
Prints the average and worst frames against 17,030 cycles (65 × 262)
and the frame with the least room, the procedures costing most
per frame (inclusive) and the slowest frames' breakdown. Needs
`build\loresrescue.lbl`: `build.bat` assembles with `-g -Ln
loresrescue.lbl` (the binary is byte identical). Checked against the
known numbers: drawScreen ~9,500 cycles, the yellow boss 81% average,
91% worst (CLAUDE.md said ~87%). Known spills (standing at the start,
1200 frames): the green boss's rise step (one `copyArea`, ~102%) and the
blue boss's frames (`blueStand` / `copyArea`, up to ~118%, 18 frames in
20 s); both were there before the speed-ups; not fixed. Every other level fits with ≥ 590 cycles to spare.

## Screenshots (scripts/screenshot.py)

`python3 scripts\screenshot.py LEVEL OUT.png [--frame N] [--at X,Y]
[--input ...] [--gif FIRST:LAST --every N --hold MS] [--sheet
COLUMNS]` (not part
of the build) runs the game like frameTime.py (same LEVEL, `--at`,
`--input`) and saves the page shown after frame N, 14×8 per lo-res pixel
(560×384), in imageConvert.py's palette; `--gif` saves frames as an
animated GIF (rounding carried so it keeps 60 fps time), `--sheet` a
numbered contact sheet of frames 0..N to find a moment. The README's
shots (`images/screenshots/`, 2026-12-16; none of the ending, credits or
bonus world) were made with:
title.png `title --frame 30`; title_scene.gif `title --at 73,30 --gif
60:342 --every 2 --hold 1000` (hopping, the earth opens, the friends fall;
ends before the camera pans back at 343); warp.png `warp --frame 15`;
blue_3.png `blue_3 --input "40:left 60:left+jump" --frame 68` (Nibble
over the gap between the pillar and the crumbling ledge, rising, lava
below; he lands on the ledge); yellow_3.png `yellow_3 --frame 30`;
green_3.png `green_3 --at 30,7 --frame 150`; green_boss.png `green_boss
--frame 300`; purple_boss.png `purple_boss --frame 80`; blue_boss.gif
`blue_boss --gif 570:750 --every 2 --input "445:jump 475:none 635:jump
665:none"` (the second throw: Nibble has stood on the bricks since 400;
wind-up 587, he jumps the boulder at 635; frame 752 is identical to 570,
so the loop is seamless; the boss's hop at ~846 pushes him into the lava).
yellow_2_ride.gif `yellow_2 --at 88,34 --input "0:left 34:left+jump
52:left 72:none" --gif 0:440 --every 2` (Nibble runs off the ledge,
jumps onto the upper platform (row 35, 79 -> 32) and rides it left; the
lower one passes under him around 180-300, bullets fly above; ends before
the wall at column 41 scrapes him off at ~470; not a seamless loop).
Rerun them after changing those levels' art (the frames may need a new
pick: random and timing change with the code).

## Checking animation art (technique, no script kept)

A one-time check (2026-12-16), after the D. Fragment GIF showed a pink
chest pixel blinking: his arm-up frame had a pink pixel the standing
frame didn't (fixed in the PNG). Redo it after editing frame art: read
the PNGs with Pillow (palette indices) and compare frames pixel by pixel;
everything outside the part that should move must match. What to compare:
- **D. Fragment** (level_blue_boss.png): arm-up (columns 41–63) vs
  standing (79–101), rows 8–31: only the eye (13–16 × 12–13) and the
  throwing arm and rock (columns 1–7, rows 16–25, screen columns) differ.
- **The Heap** (level_green_boss.png): normal (70–96) vs hurt (98–124),
  rows 14–35: differences only inside the face rectangle (75–91 × 20–27).
- **Breakpoint** (level_purple_boss.png, skull colors 8 and 13 only): the
  2-up (+47) and 3-up (+87) frames' cranium = the closed frame's shifted
  up 2 / 3 rows (rows 2–26); the lower jaw (rows 35–39) and lower teeth
  identical in all frames. The eye sprite (60,42, 17×6) drawn at
  (12, 14 − rise) must land only on black socket pixels at each rise.
- **Bad Disk** (yellow_boss_sprite.png, 8 frames of 8×8): frame k+2 =
  frame k rotated 90° clockwise (`new[y][x] = old[7−x][y]`), so 0/90/180/
  270 and the 45° set each match; frame 0's non-black pixels exactly
  equal his copies in level_yellow_3.png (2,2) and credits.png (224,23).
- **Title hole frames:** each frame changes nothing outside its
  `build.bat` rectangle (the game copies only that).
Then confirm in the game: run `screenshot.py`'s `run()` over the frames
and list the pixels that change between consecutive frames (the boulder
passing in front of the boss also blinks his pink spots: that's
expected).

## Level design hints (player reach)

`scripts/mazeHeat.py level.png out.png [--equal] [--big]` (not part of the build):
simulates the player's moves from the start (game.asm's physics) and
writes a copy with the walls (orange $9, `--wall`) colored by time to the exit, purple /
dark blue / medium blue / light blue / orange, split at the checkpoints
(at most 4; or 4 equal bands); a wall between passages takes the colder one. Made for
the author's maze (deleted 2026-12-14); warns about places with no way out.


**Never stuck** (author's rule, every level): the player must never have to
press Return, or even know about it. From every place (and, in a flip
puzzle, every state) they can reach, there must be a way on, or a death
that respawns them somewhere with one. The flip puzzles have no way to die and no
checkpoints, so there every reachable room and state needs a route to the
exit without Return.

Simulated from the jump table, 8.8 positions and the tick order (X, jump,
Y), over every subpixel start:

- **Speed:** `MAX_VX` = $2B = 0.168 columns/tick ≈ 10 columns/s (the
  source comment's "5 cells/sec" is stale); ~8 ticks to reach it from a
  standstill (about half a column lost).
- **Jump:** 38 ticks in the air on level ground (0.63 s), ~6.4 columns.
- **Gap, same height, full speed:** 5 columns always; 6 with a jump at
  the edge, or any coyote jump 0–4 ticks after walking off (the first
  6 ticks of the fall stay in the same row); 7 only on the last coyote
  tick with a lucky subpixel. Design: ≤5 easy, 6 hard (full speed and
  timing), 7+ needs a platform.
- **Height:** a held jump peaks 5 rows up and hangs there 14 ticks
  (~2.3 columns at full speed); rising: 1 row 2 ticks, 2 rows 2, 3 rows 3,
  4 rows 4. So a ledge top up to 5 rows above the floor is reachable
  (comfortably, thanks to the hang); 6+ needs a platform or lift. The
  ledge's side blocks until the player is above its top, and its
  underside is a head bump: jump from just before the wall. A tap
  (released at once) reaches only 2 rows.

## Art rectangles (scripts/imageConvert.py --rect)

`--rect X Y W H --label name input.png` (stdout) grabs a W×H rectangle
for `copyRect`: exact Apple colors only (markers are an error), Y and H
even. Emits `NAME_X/_Y/_WIDTH/_HEIGHT` (label → UPPER_SNAKE, e.g.
`titleHole1` → `TITLE_HOLE1_X`) and `name:` with H/2 rows of W bytes
(byte = 2 rows, low nibble top). The coordinates live only in
`build.bat`; game.asm's `rect*` tables use the constants. Title frames:
`images\level_title_hole1..3.png` = full copies of level_title with the hole
opening, each rectangle = what changed since the previous frame (no
auto-detection, by request). The old picture mode was removed (author
deleted `title.png`).

## Objects

Types: `OBJ_NONE=0`, `HPLAT=1`, `VPLAT=2`, `CHECKPOINT=3`, `LEDGE=4`,
`DRIP=5`, `BULLET=6`, `SWITCH=7`, `GEYSER=8`, `GHOST_SWITCH=9`. Each platform moves once every
`PLAT_TICKS=12` ticks, on the tick given by `objPhase` = starting row mod
12 (a 30-byte table in game memory, set by `initObjects`), so the drawing
is spread over frames and platforms starting in the same row stay in
step. `checkObjects` dispatches the rest (platforms that didn't move
this tick are skipped first, the others go through the `checkObjectLo/Hi`
table by type: keep it in `OBJ_*` order; saved ~600 cycles a frame in
purple_3's 26 objects). Staggering plus the fast
`drawObjRow` (~36 cycles/pixel) fixed level2's (now level_purple_1) dropped frames (11
platforms; tested).

- **Platforms:** carry riders (`checkRider`), push the player, crush if no
  room. (Sleeping gray platforms that woke at a checkpoint, made for
  purple_2, were removed with purple_2's vertical platforms after
  feedback: it has lava under its horizontal platform instead.)
  Horizontal moves erase 1 pixel and draw 1; vertical moves erase and
  redraw a row (`drawObjRow`).
- **Checkpoint:** solid column; touching it sets the respawn point, removes
  it, posts `EVT_CHECKPOINT`.
- **Crumbling ledge:** an idle one calls `checkRider` only when the
  player is on the row above it (green_1's 13 ledges: ~1,000 cycles a
  frame). Stepping on it starts a timer: white `LEDGE_FLASH=4`,
  own color `LEDGE_SOLID=36`, white `LEDGE_WARN=20`, gone, then reappears
  (silently, on purpose) when the player isn't in its span.
- **Drip:** solid pixel in the background. Waits `DRIP_WAIT=60`, falls a row
  every `DRIP_FALL=2`. Spike color kills; other colors are harmless and
  splash on the player. Start timers staggered by `(objX*4) & $3F`.
- **Geyser** (author's idea; played by the author in AppleWin: purple boss,
  green_3): a column of its color shooting up from
  its bottom pixel (`objMax`) to the top of its path (`objMin`) and
  falling back like a thrown ball: shared table `geyserFall[t]` = rows
  fallen from rest after t ticks at gravity `GEYSER_G` 12/256 rows/tick²
  (built by `.repeat`; Nibble falls at 9.5/256, so the column drops away
  from under a rider at the peak: one landing, no repeated land sounds);
  `geyserInit` stores T (ticks to rise its height H, first t with
  geyserFall ≥ H) in `objPhase`; flight tick k = 0..2T puts the top at
  `objMin` + geyserFall[|k−T|] (fast at the bottom, hanging at the top;
  a 20-row path is ~58 ticks in the air). Waits `GEYSER_WAIT` (=
  `DRIP_WAIT`, 60) between shots, staggered like drips (`staggerTimer`),
  a bubble (`SND_BUBBLE`, random pitch) on launch if on screen and idle
  (the author loves it in the purple boss),
  skipped while the controls are locked. Drawn incrementally (only the
  rows the top moves through; the bottom pixel is never erased, so a
  pool stays whole). Spike color: kills like spikes, and rising into the
  player kills (`DEATH_SPIKE`). Other colors: an elevator: rising into
  the player lifts them a row per row (`geyserHit`; `DEATH_CRUSH` if
  that row is solid). `geyserStop` bit 7 (global; `startLevel` clears
  it): each geyser becomes `OBJ_NONE` once back at the bottom, so no
  column is left standing (set by the purple boss's outro). Emulator test: 20-row elevator rides to the row
  above its path and lands once; rock added above crushes; a lava one
  kills.
- **Bullet:** invisible until the timer hits `BULLET_WAIT=120`, then moves a
  column every `BULLET_STEP=3` ticks; afterwards waits a random
  `random & $3F`. For the last `BULLET_WARN=30` ticks before firing, a white
  pixel flashes at the start (screen overlay, not solid). Spike color kills,
  other colors push (crush if blocked).
- **Switch:** 3 solid background pixels, horizontal (`objWidth` 3) or
  vertical (`objWidth` 1); `objMax` = height, `objMin` = pressed latch.
  `checkSwitch` presses it when the player stands on it (incl. landing,
  walking onto it), head bumps it (`bumpHead`) or walks/jumps into its side
  (`bumpSideX/Y` from `playerMoveX`); just being beside/under it doesn't
  count (author's choice). Posts `EVT_SWITCH` once; the latch clears when
  none of the player's 4 neighbors is part of it. **Press feedback:**
  `pressSwitch` (X = object) paints the switch white in the background
  (`paintSwitch`; white is solid like the switch and presses go by
  position) for `SWITCH_FLASH`=8 ticks, timed in `objDir` (unused by
  switches before) and counted down in `checkSwitch`, which repaints
  `objColor` (so the converter's switch color is now used), and plays
  `SND_CLICK` (pitch 60, 2 ticks). The default handler calls it for every
  `EVT_SWITCH`; level handlers call it only for presses they act on:
  `ghostEvents` when a ghost starts (not while it runs, so no flash = not
  armed; switches that aren't ghost switches go to the default),
  `bossSwitch` for the lit switch. Their own sound (clunk, switch)
  replaces the click on the same tick. What it does is up to
  the level handler, e.g. `swapColorRect` (the old whole-level
  `clearColor` was removed: a rectangle is much faster).
  **Inactive = gray** (author's request, everywhere): `switchOff` /
  `switchOn` (X = switch) → `setSwitchColor` (sets `objColor`, paints
  now unless it's flashing, then `checkSwitch` paints it when the flash
  ends). Off = `SWITCH_OFF_COLOR` gray ($5); on = the switch's own
  color from the level (`objOnColor`, a game-memory table filled from
  `objColor` by `initObjects`; author's request, so switches can be
  color coded). `ghostEvents`: off while the ghost runs, on when it
  re-arms (`ghostObj` = each
  row's switch object, stored at the press). Green boss: the switch to
  press on, the other off, both gray once beaten. Blue boss: gray
  during the cooldown and for good after the last pillar (presses then
  ignored; its timer-1 hook re-grays it when the ghost re-arms). Plain
  switches (default handler) stay on. Don't use gray as a level's
  background or shadow color if it has switches (yellow_1's background
  is gray $5, no switches yet): a gray switch would be open, not solid.
  Emulator-tested: blue_2, blue_3 (gray after the flash, back on 481
  ticks later; with switches recolored light green/yellow they come
  back in their own colors), the blue boss, the green boss.
- **Overlays:** `drawOverlays` (bullet warnings, ghost switches) does
  nothing in a level with neither (`overlayCount`, counted by
  `initObjects`; ~650 cycles a frame in purple_3). With the `checkObjects`
  skip, purple_3 (26 objects) went from 87% / 99–101% worst to 79% / 92%
  (frameTime.py); the author saw no more dropped frames in AppleWin.
- **Ghost switch** (the author's idea, for flip puzzles): not solid, posts
  `EVT_SWITCH` (`SWITCH_INSIDE`) when the player enters it, re-armed once
  they're out. Never in the background (`paintSwitch` skips it):
  `drawOverlays` (was `drawBulletWarnings`) draws it steady
  aqua like a solid switch (author's choice, replacing a flicker: falling
  through shows what it is), white for `SWITCH_FLASH` after a press. For a 3-wide shaft, at least 6 rows above
  the player's row at the bottom, so it can't be avoided or repeated.
  Emulator-tested.

## Sound

Two voices, one heard at a time (2026-12-24, step 1 of the author's sound
upgrade): effects (`soundId/Ticks/Pitch/Slide`) and notes (`noteTicks`,
`notePitch`: `playNote`, tunes). An effect covers the note, which keeps
time and is heard again after it. `waitVBL` picks the voice once a frame
(`stepTicks/stepPitch`); `soundStep` runs in its wait loops (delay
`stepPitch×5` cycles, toggle speaker); `soundTick` once per frame applies
the slide and counts both down. `playSound` replaces the effect,
`playSoundIfIdle` only plays if silent (no note either) or the same sound.
`playTune` stops the effect playing (its first note is heard); `startLevel`
stops the note, not the effect (the level sound). Checked in the 6502
emulator by timing the speaker toggles: effects and tunes the same as
before when they don't overlap.

**Mockingboard** (2026-12-24, step 2): `detectMockingboard` (from `main`)
looks for a 6522 whose timer 1 counts 8 in 8 cycles, 8 times running, in
slots 4, 5, 7, 6, 2, 1 (not 3; not on a IIc), and sets `mbFound` bit 7 and
`mbPtr0/1` ($FC/$FD = `$Cn00`, in use for the whole game). With one, it
plays everything and the speaker is silent (effects on the speaker were
tried first: much louder than the notes, and the balance can't be set, so
the author dropped that split): notes on tone channel A, effects on B, both
chips alike, volumes `MB_NOTE_VOLUME` / `MB_EFFECT_VOLUME`. They overlap:
`playSoundIfIdle` ignores the note and `playTune` doesn't stop the effect.
No interrupts: `mbWrite` (X = AY register, A = value, ~120 cycles) runs
when a note starts or ends, and `mbEffect` (once a frame, from `waitVBL`)
writes channel B's period and volume when they change. The chip plays until
told to stop: `muteSound` runs before the level load in `startLevel` and
in `quit` (with `stopMusic`). One effect at a time (the author: fine). AY period = 5 x pitch / 8 + 4. Without a
board the sound is as in step 1. Tested in the 6502 emulator with a
simulated board (scratch copy of emu6502.py passing $C100-$C7FF to
`io_read` / `io_write`: the repo's stops at $C0FF). Played by the author in
AppleWin with a Mockingboard C and with a Phasor (works the same: it starts
in Mockingboard mode); not on a real board.

**IIgs sound chip** (2026-12-24; Ensoniq DOC, square waves only so far): a
IIgs without a Mockingboard plays all of the Mockingboard's sound and music
on it. `detectMockingboard` ends in `gsSoundInit`, which sets `mbFound` (so
it means "a sound chip plays everything") and puts `jmp gsWrite` over
`mbWrite`: nothing else in the sound or music code knows. Any new sound code
must write the chip through `mbWrite`, with the registers `gsWrite` handles.
- Oscillators 0-2 = AY channels A-C, free running on one 256 byte square wave
  at 0 in sound RAM; 8 are enabled. `quit` halts them and puts the count back
  (`gsSoundQuit`). No interrupts.
- `gsEnable` changes the oscillator count: oscillators that aren't enabled
  forget their registers in a second or two (all ones: interrupt on and
  waiting), so enabling them can stop the IIgs with "Unclaimed Sound
  Interrupt" (theory, from MAME; the author got that error quitting Little
  More Brickout on 2026-12-24). It halts all 32 before and after, and clears
  `$E0`, with interrupts masked. The first version (440184e) didn't: in a
  simulated DOC it interrupts at startup (count was 1) or quit (was 32).
- Frequencies = `GS_FREQUENCY` / AY period, divided at startup (~0.27 s):
  `gsFreqLo/Hi` at `$0C00` / `$0D00` by period (so those pages are taken:
  the yellow boss's mask tables, see Open items, need another place), and the
  bass's `musicPeriodLo/Hi` entries in place (`musicConvert.py` keeps the bass
  and melody entries apart for this).
- Loudness: `GS_WAVE_HIGH` / `_LOW` = `$90` / `$70`. The first, `$C0` / `$40`,
  was very loud on the real IIgs even with the Control Panel volume low, but
  not in Crossrunner. Theory: the DOC plays its oscillators in turn, so with
  8 enabled each is heard longer than with the usual 32 (the author's games
  with 15 sounded fine). `$90` / `$70` sounded right to the author on the real
  IIgs, following the Control Panel's volume.
- Volume: every `SOUNDCTL` write ORs in `$E100CA` (`SYSVOLUME`, the Control
  Panel's volume), as the ROM 01 firmware does everywhere. Don't read it from
  `$C03C`: MAME says those bits always read as 1. Wait for the busy bit before
  each access, no indexed addressing on `$C03D`.
- `gsVolume`: the AY's 3 dB steps through the DOC's volume curve as measured by
  MAME (hardly anything below ~22); steps 1-5 are tapered by hand.
- Checked with a simulated DOC (scratch): every song within 1.5 cents and the
  same volumes as the Mockingboard frame by frame, frame times a little lower.
  Boots in Crossrunner ROM 01. 314 bytes.

**Background music** (2026-12-24; Mockingboard or IIgs only: the speaker has too
few cycles left a frame). Claude's loops, approved by the author as WAV
previews, plus Grieg's Mountain King (public domain, checked against a
score) for the yellow boss; Danse macabre was tried for purple, the author
liked the original waltz better. The notes are text in `music\themes.txt`
(format explained there); `scripts\musicConvert.py` makes `build\music.asm`
(from `build.bat`; before assembling by hand run it through `cmd /c`), or
previews: `python3 scripts\musicConvert.py music\themes.txt --wav FOLDER
[name ...]`. 8 songs = 969 bytes with the tables.
- `startMusic` (A = `MUSIC_*`; the same song just goes on) / `stopMusic`.
  `levelMusic` (by level number, next to `levelNext`; a new level needs an
  entry) is started by `startLevel` before the load, so a world's levels
  share their music without a break; deaths don't touch it. The bonus
  world's four levels share `MUSIC_BONUS`. Title, warp and the bosses: none. The bosses start `MUSIC_BOSS` /
  `MUSIC_YELLOW_BOSS` where `TUNE_BOSS`'s end unlocks the controls, and stop
  it when beaten (the outro is quiet until the happy tune).
- `musicTick` (from `waitVBL`): melody on tone channel A, bass on C, the
  bass a frame later so their writes don't share a frame. Channel A is also
  the notes': `playTune` stops the music; no `playNote` while it plays. It uses
  `tilePtr0/1`. The credits' song plays once, timed to end just before they do
  (at normal speed): a wider credits.png needs a new length.
- Volumes: `MUSIC_MELODY_VOLUME` 11, `MUSIC_BASS_VOLUME` 10 (effects 15);
  musicConvert.py has copies for the previews.
- **M** (`toggleMusic`, `musicOff` bit 7, kept until reboot) turns the
  music off and on, also in the credits (where other keys start over);
  effects and tunes play on. Without a board M is an ordinary key.
- Checked in the emulator with the simulated board: every song's registers
  equal the converter's frames, frame by frame; about 300 more cycles a
  frame than the speaker on average, and no level spills that didn't before
  (frameTime.py runs without a board, so it doesn't show this).

Keep pitch ≤ ~200 so VBL latency stays low.

```
;   jump land ride crack crumble death checkpoint bump level drip pew switch hop bubble clunk clink click
soundPitchTable: 40,120,180,30,60,100,80,150,180,35,20,200,50,150,170,30,60
soundSlideTable: <-2,8,0,6,10,6,<-4,10,<-8,<-6,8,<-5,<-6,<-12,5,0,0
soundTicksTable: 10,4,2,4,12,16,16,3,20,3,6,36,5,4,6,3,2
```

- "Progress" sounds rise, "bad" sounds fall. Checkpoint and level should
  stay similar (both rising, checkpoint shorter).
- The author likes the current sounds (especially the drip); keep them
  unless asked.
- Ride only ticks when platforms actually move. Drip/objectSound play only
  if the object is on screen; pew plays if any part of the path is.
- `playNote` (A = pitch, X = ticks, no slide; its `EVT_SOUND_END` has X =
  `SND_NOTE` $FF) plays a plain tone. pitch ≈ (1020484 / (2 × Hz) − 30) / 5; pitch ≤ ~200
  means the lowest note is ~B4.
- **Tunes:** `playTune` (A = `TUNE_*` = index of the first note in the
  shared `tunePitch` / `tuneTicks` tables; each tune ends with a 0 length).
  One tune at a time, on `TUNE_TIMER` = timer 0: each note plays for its
  length, the next starts after length + `TUNE_GAP`=4.
  `defaultEventHandler` advances it (`tuneTimer`), so level handlers just
  pass `EVT_TIMER` on; `EVT_TUNE_END` (X = `TUNE_*`) at the end
  (`tunePlaying` guards against a stray timer 0). A sound effect covers
  the tune, which keeps time; `startLevel` stops it. Add a tune: append
  notes + a 0 to both tables, `TUNE_X` = index of its first note.
- Tunes so far: `TUNE_TITLE` = 0, `TUNE_BOSS` = 5 (index of first note).
- **Title tune:** `TUNE_TITLE` = C5 E5 G5 C6 (189,149,124,92 /
  8,8,8,24), played by `titleEvents` (level 0's handler) every time level
  0 starts. Controls stay live on purpose (the author likes moving to it).
- **Boss intro** (`boss1Events` / `bossRise`, timer 1): lock; after
  `BOSS_RISE_DELAY`=60 the slime boss rises out of the ooze in
  `BOSS_BYTE_ROWS`=10 steps of `BOSS_RISE_TICKS`=6: step k copies the top
  k byte rows of the copy of him at columns 70–96 (64 to the right, off
  the locked screen; level_green_boss.png has him blank at 6–32 × 16–35) to the
  bottom of his area with `copyArea`. The author redrew him to rows
  16–35 (whole bytes) with the ooze top at row 36, so no nibble work is
  needed. Each step plays `SND_BUBBLE` with `soundPitch` set to
  `BUBBLE_PITCH`=120 + (`random` & `BUBBLE_RANDOM`=$3F). When risen:
  `playTune(TUNE_BOSS)` = G5 F#5 F5 C#5 (124,132,140,178 / 12,12,12,40:
  chromatic creep down then a tritone drop); the controls unlock on its
  `EVT_TUNE_END`, not when he's up. `BOSS_SONG_DELAY`=90 ticks (1.5 s)
  between the last rise step and the tune (author's request: only the
  rising should be heard). Caged friend (aqua, `BOSS_FRIEND_X/Y` = 36,30,
  removed from level_green_boss.png and made friend 0): stands during the intro,
  hops (timer 2) after the unlock; cage interior rows 27–30 fits the
  3-row hop. Two switches, pressed in turn (author's design, so the
  player crosses under the drips 4 times): `bossSwitchOrder` = objX 36
  (right), 1 (left, in the start area), 36, then the exit on the left.
  `bossPresses` counts; `bossLightSwitches` paints the one to press
  on and the other off (`switchOn` / `switchOff`, all off once beaten). The gray one, or any press while
  his face flashes or in the outro, does nothing (no flash). Each press:
  `pressSwitch`, respawn = the player's position (dying can't skip a
  ride), the next switch lit, and he's hurt: he sinks 2 rows
  (`bossLower`, one step of the sink, drawn from the hurt copy:
  `bossSrcX` = hurt from the first hit on; author's request), then
  `BOSS_PHASE_HURT`: his face is the hurt (squinting) copy at 98–124
  (`BOSS_HURT_SRC_X`, author's art; rows 14–15 above it blank too), and
  `bossHurtStep` puts the normal face back (`bossFace`: the rectangle
  columns 11–27, rows 20–27 where the copies differ, 2 rows lower per
  byte row sunk).
  Hurt held `BOSS_HURT_TICKS` 60, then normal (author's choice; a
  flashing option was tried and removed with its flag). The last press ends hurt and starts the outro, controls
  locked throughout: `swapColorRect` medium blue → background in two
  rectangles that hold all of the level's medium blue, each as small as
  possible: the cage (`BOSS_CAGE_*`: columns 34–39, rows 26–30) and the
  player's way out on the far left (`BOSS_EXIT_*`: columns 1–3, rows
  12–47), ~6K cycles together, `lockInput`,
  `removeObjects(OBJ_DRIP)` (drips gone for good: easy way back;
  author's choice), `SND_SWITCH`, friend stands. `bossPhase` (`BOSS_PHASE_INTRO /
  SINK / SONG / CHEER / HURT`) drives timer 1 (`bossStep`): after the
  hurt second `bossSink` (`bossLower` steps) = the rise in reverse from
  the hurt copy (`bossSrcX`, so he sinks squinting) with the same
  bubbles, going on from where the hits left him (7 byte rows) (each step copies the rows left plus the
  blank rows 14–15 above the copy to erase; those must stay blank);
  `BOSS_OUTRO_DELAY`=60; `TUNE_TITLE` (the happy tune; its
  `EVT_TUNE_END` → CHEER phase, while `TUNE_BOSS`'s end = intro unlock);
  60 more; the friend cheers and runs off; when he's gone
  `bossFriendStep` plugs his exit (39,30) with brown (`setPixel`;
  the switch had opened the right wall there, and columns 40–63 are
  empty, so the player could leave off screen and fall off → title) and
  unlocks. The cage bars and wall gaps are medium blue (was light blue,
  so the platform could be light blue like every level's). `bossShow` =
  the shared copy (`bossSrcX`) + bubble. Emulator-tested: unlit presses
  ignored, colors swap, each hit drawn hurt 2 rows lower and back to
  the normal face a second later, the last press sinks him hurt (each
  step = the top of the hurt copy), beaten and unlocked at the end.
- **removeObjects** (A = `OBJ_*`): erases every row object of that type
  from the background and sets it to `OBJ_NONE` (not checkpoints).
  Verified by a pixel
  simulation: the last frame = the copy pasted in place, nothing else
  changes.

## Debug build

`DEBUG = 1` near the top of `game.asm`; set it to 0 for release. It
enables:

- the Space next-level cheat (on a boss level it also marks that world
  beaten: `cheatBeatBoss`; author's request, to reach the ending),
- Ctrl-C on the title page (not the ending or the idle credits, once):
  sets `bonusUnlocked` and opens the path at once (`bonusOpen`, also
  used by `titleInit`), for testing the bonus levels (author's request),
- `checkFrameTime` (start of `waitVBL`): detects a frame that didn't fit
  (IIe/IIgs already in vertical blank, or the IIc VBL flag already set),
  counts `missedFrames` (stops at 255) and flashes a white pixel at screen
  (0,0) for 8 frames. Level starts are expected spills.
- a full event queue `BRK`s in `postEvent` (A/X/Y = the event that didn't
  fit; release drops it). Replaced the `droppedEvents` counter, which
  nobody read.
- `ghostEvents` table checks at `EVT_LEVEL_START` of a ghost level: `BRK`
  if the level has more than `GHOST_MAX` rows (Y = the row after them) or
  its rows aren't together (Y = the stray row); either would otherwise be
  ignored silently. Then `ghostCheckRows` checks each of the level's rows
  against the art: `BRK` with Y = the row and A = 1 if no switch has
  objX = `ghostSwitchX` (a moved switch), A = 2 if its rectangle has no
  `ghostFrom` pixel (a moved or recolored ghost).

## Making a release

- **Always move the `release` branch** (2026-12-22, the author's request)
  after `gh release create vX.Y`: `git push origin
  "vX.Y^{commit}:refs/heads/release"`. It exists only on GitHub and always
  points at the newest release's commit; never commit to it. The README's
  Apple2TS links load `raw/refs/heads/release/disk/loresrescue.dsk` from
  it, so they need no edit at a release (GitHub may serve the old disk for
  a few minutes).
- So the tagged commit's `disk/loresrescue.dsk` must be the disk attached
  to the release, still named `loresrescue.dsk` (the README's download links
  use `releases/latest/download/loresrescue.dsk`).

## Open items

- **Released v1.0** (2026-12-16): `gh release create v1.0` on commit
  71d0e5c with `disk/loresrescue.dsk` attached, after the author played
  that disk on a real IIe and a ROM 01 IIgs. The README's download links
  go to `releases/latest/download/loresrescue.dsk`; its browser (Apple2TS)
  links used the tag until 2026-12-22, now the `release` branch (see Making
  a release), and so does the lasermego page (its download link is the
  `releases/latest` one; checked 2026-12-24): no links to edit at a
  release. A fix is
  1.0.1 and so on.
- **Released v1.1** (2026-12-21): limited II / II+ support (see Engine
  design), a minor version since it adds machines. Commit 4e5b998 has
  the code, then 9170705 moved the README's Apple2TS links to v1.1;
  `gh release create v1.1` on 9170705 with the disk attached (the asset
  checked byte identical to the committed disk; the tag's raw disk link
  answers). Release notes in 1.0's layout (IIe/IIc/IIgs unchanged, the
  II / II+ limits). Played by the author in AppleWin as a II+; not run
  on a real II / II+. The author updated the lasermego page (links,
  intro, FAQ "How well does it run on an Apple II or II+?", release
  notes) and the 1.0 Facebook post. Direct disk link:
  `releases/download/v1.1/loresrescue.dsk`.
- **Released v1.2** (2026-12-24): Mockingboard sound and background music,
  the M key, any key skips the credits, the restart jump fix. Tag, `main` and
  the `release` branch on 417c164, the disk attached (all three links
  checked byte identical to the committed disk). Notes in 1.1's layout; they
  and the README don't mention the ending, credits or bonus world (the
  credits skip is the "title page demo"). Played by the author in AppleWin
  (Mockingboard C and Phasor); not on a real sound card. The author
  switched the lasermego page to the permanent links; its text is theirs to
  update.
- **IIgs sound chip** (2026-12-24, in the code, for a v1.3; see Sound):
  the author played it in Crossrunner ROM 01 ("the music sounds great").
  Tested by the author on the real ROM 01 IIgs (2026-12-24): everything
  worked, loudness, quitting and restarting included. Left: the README (it says the music needs a
  Mockingboard) and the release. Later, by ear if wanted: other waves
  (a triangle bass, noise for crumbles).
- **Remaining game:** the yellow world is done (2026-12-12). Left: the
  author's purple_3 (in progress; chained after purple_2, handler
  `flipEvents` like puzzle_1: its switch (11,6) opens the medium blue
  door (15–17, rows 20–22) and makes the pink shadow ring (7–9, rows
  29–31) solid, and back, no timer), then the bonus world's flip puzzles (done 2026-12-14).
  Yellow's theme: long levels (routes well over 128 columns, like yellow_1 and
  the boss), bullets.
- Yellow boss frames run ~87% busy (the 8×8 own-art boulder costs ~3,800
  cycles on an odd row), so its sounds are gated shorter each frame and
  sound lower/rougher than the other bosses (67–70%). Author's call: keep
  it (no dropped frames; a rough boulder run fits). Planned fix, not
  done (discussed 2026-12-12, author: later): masked drawing. The cost
  is `drawSprite`'s per-pixel transparency test (~30 cycles a pixel, odd
  rows doing each source row twice), so a shifted copy alone saves
  little (~2,800). With a mask per art byte (screen AND mask OR art, ~24
  cycles a byte): even ~1,800 → ~900, odd ~3,800 → ~1,200 using an
  odd-row copy shifted down a pixel (5 byte rows). Tables for all 8
  frames (64 columns): odd art 320 + odd mask 320 + even mask 256 = 896
  bytes, built at startup from `yellowBoulder` into the free
  `$0C00`–`$0FFF` (only an unused `DHGR_LOADER` constant names it); ~100
  bytes to build them + ~100 for a masked path in `drawSprite`. Gains
  the yellow boss's sound (frames down to ~70%, like the other bosses);
  nothing else draws own-art sprites during play. The free alternative,
  even rows only, would float the boulder a row above the slope half the
  time.
- Tune rests (discussed, not needed yet): no rest note now (every gap is
  `TUNE_GAP`; pitch 0 would buzz: the delay loop counts 256). Plan: in
  `tuneTimer`, pitch 0 = a rest: skip `playNote` but still start timer 0
  (length + gap; length can't be 0, that ends the tune); a sound effect
  plays on through it.
- Not done / offered: seed `random` from the first input (Claude
  recommended skipping it: the seed carries across levels, so play
  timing already varies the sequence).
- Declined by the author: per-platform speeds; joystick/keyboard mode keys.
