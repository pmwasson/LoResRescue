;-----------------------------------------------------------------------------
; Paul Wasson - 2026
;-----------------------------------------------------------------------------
; Level definitions shared by game.asm and levels.asm
;-----------------------------------------------------------------------------

; Object types (objType values, used by the generated level files)
OBJ_NONE            = 0         ; empty slot
OBJ_HPLAT           = 1         ; horizontal moving platform
OBJ_VPLAT           = 2         ; vertical moving platform
OBJ_CHECKPOINT      = 3         ; checkpoint column (new respawn point)
OBJ_LEDGE           = 4         ; crumbling ledge
OBJ_DRIP            = 5         ; drip falling from the ceiling
OBJ_BULLET          = 6         ; bullet fired along a horizontal path
OBJ_SWITCH          = 7         ; 3 pixel switch: posts EVT_SWITCH when pressed
OBJ_GEYSER          = 8         ; column shooting up from its pixel and back
OBJ_GHOST_SWITCH    = 9         ; switch pressed by passing through it (not solid)

; Every level is the same size, page aligned (asserted in levels.asm and
; game.asm)
LEVEL_SIZE          = $D00
LEVEL_PAGES         = LEVEL_SIZE / 256

.include "creditsDefs.asm"     ; CREDITS_COUNT, _END, _ID (creditsConvert.py)

; Level numbers (startLevel, levelNext, warpLevel): the order of the
; levels in levels.asm (asserted there) and of the packed streams
.enum
    LEVEL_TITLE                 ; 0 level_title (title page)
    LEVEL_WARP                  ; 1 pick a world
    LEVEL_BLUE_1                ; 2
    LEVEL_PURPLE_1              ; 3
    LEVEL_GREEN_1               ; 4
    LEVEL_GREEN_2               ; 5
    LEVEL_YELLOW_1              ; 6
    LEVEL_GREEN_BOSS            ; 7
    LEVEL_BLUE_2                ; 8
    LEVEL_BLUE_3                ; 9
    LEVEL_BLUE_BOSS             ; 10
    LEVEL_PURPLE_2              ; 11
    LEVEL_YELLOW_BOSS           ; 12
    LEVEL_GREEN_3               ; 13
    LEVEL_PURPLE_BOSS           ; 14
    LEVEL_PURPLE_3              ; 15 (id 16: the credits have id 15)
    LEVEL_PUZZLE_3              ; 16 (id 17: a flip puzzle)
    LEVEL_YELLOW_3              ; 17 (id 18)
    LEVEL_PUZZLE_FINAL          ; 18 (id 19)
    LEVEL_YELLOW_2              ; 19 (id 20)
    LEVEL_PUZZLE_1              ; 20 (id 21: a flip puzzle, the bonus world's first)
    LEVEL_PUZZLE_2              ; 21 (id 22: a flip puzzle)
    LEVEL_CREDITS               ; 22 end credits: CREDITS_COUNT levels
    LEVEL_COUNT = LEVEL_CREDITS + CREDITS_COUNT
.endenum
