:: The build directory is not in git: make it in a fresh clone
if not exist ..\build mkdir ..\build
cd ..\build

::---------------------------------------------------------------------------
:: Convert images
::---------------------------------------------------------------------------
:: --id is each level's unique id (picks its event handler: levelHandlerLo/Hi in game.asm)
python3 ..\scripts\imageConvert.py --level --id 0 ..\images\level_title.png level_title.png >  ..\build\level_title.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 1 ..\images\level_warp.png level_warp.png >  ..\build\level_warp.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 2 ..\images\level_blue_1.png level_blue_1.png >  ..\build\level_blue_1.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 3 ..\images\level_purple_1.png level_purple_1.png >  ..\build\level_purple_1.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 4 ..\images\level_green_1.png level_green_1.png >  ..\build\level_green_1.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 5 ..\images\level_green_2.png level_green_2.png >  ..\build\level_green_2.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 6 ..\images\level_yellow_1.png level_yellow_1.png >  ..\build\level_yellow_1.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 7 ..\images\level_green_boss.png level_green_boss.png >  ..\build\level_green_boss.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 8 ..\images\level_blue_2.png level_blue_2.png >  ..\build\level_blue_2.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 9 ..\images\level_blue_3.png level_blue_3.png >  ..\build\level_blue_3.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 10 ..\images\level_blue_boss.png level_blue_boss.png >  ..\build\level_blue_boss.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 11 ..\images\level_purple_2.png level_purple_2.png >  ..\build\level_purple_2.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 12 ..\images\level_yellow_boss.png level_yellow_boss.png >  ..\build\level_yellow_boss.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 13 ..\images\level_green_3.png level_green_3.png >  ..\build\level_green_3.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 14 ..\images\level_purple_boss.png level_purple_boss.png >  ..\build\level_purple_boss.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 16 ..\images\level_purple_3.png level_purple_3.png >  ..\build\level_purple_3.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 17 ..\images\level_puzzle_3.png level_puzzle_3.png >  ..\build\level_puzzle_3.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 18 ..\images\level_yellow_3.png level_yellow_3.png >  ..\build\level_yellow_3.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 19 ..\images\level_puzzle_final.png level_puzzle_final.png >  ..\build\level_puzzle_final.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 20 ..\images\level_yellow_2.png level_yellow_2.png >  ..\build\level_yellow_2.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 21 ..\images\level_puzzle_1.png level_puzzle_1.png >  ..\build\level_puzzle_1.asm  || exit
python3 ..\scripts\imageConvert.py --level --id 22 ..\images\level_puzzle_2.png level_puzzle_2.png >  ..\build\level_puzzle_2.asm  || exit
python3 ..\scripts\diffFrames.py ..\images\level_purple_boss.png --window 2 2 35 38 --colors 8,13 --frame closed 0 --frame up2 47 --frame up3 87 --step pbJawOpen closed up2 --step pbJawShut up2 closed --step pbJawUp3 up2 up3 --step pbJawDown2 up3 up2 > ..\build\purpleJaw.asm  || exit

:: End credits: any width, cut into as many levels as needed (all with the same id)
python3 ..\scripts\creditsConvert.py --id 15 --disk ..\images\yellow_boss_sprite.png ..\images\credits.png ..\build\creditsDefs.asm ..\build\creditsLevels.asm  || exit

:: Title animation frames (copies of level_title with the hole opening): --rect X Y W H
:: grabs the part that changed from the frame before (Y and H even) for copyRect
python3 ..\scripts\imageConvert.py --rect 75 26 21 22 --label titleHole1 ..\images\level_title_hole1.png >  ..\build\titleHole1.asm  || exit
python3 ..\scripts\imageConvert.py --rect 73 20 26 28 --label titleHole2 ..\images\level_title_hole2.png >  ..\build\titleHole2.asm  || exit
python3 ..\scripts\imageConvert.py --rect 73 20 26 28 --label titleHole3 ..\images\level_title_hole3.png >  ..\build\titleHole3.asm  || exit

:: Yellow boss boulder: 8 frames of 8x8 side by side (drawn as a sprite)
python3 ..\scripts\imageConvert.py --rect 0 0 64 8 --label yellowBoulder ..\images\yellow_boss_sprite.png >  ..\build\yellowBoulder.asm  || exit

::---------------------------------------------------------------------------
:: Compile code
::   Assemble twice: 1 to generate listing, 2 to generate object
::---------------------------------------------------------------------------

:: Levels: raw data (levels.bin), packed (LZ) into levelsPacked.asm for game.asm
cl65 -I ..\src --asm-include-dir ..\build -t apple2 ..\src\levels.asm -o levels.bin -C ..\src\levels.cfg || exit
python3 ..\scripts\packLevels.py levels.bin >  ..\build\levelsPacked.asm  || exit

:: Lo-Res Rescue
ca65 -I ..\src -I ..\build -t apple2 ..\src\game.asm -l game.dis -o ..\build\game.o || exit
cl65 -g -I ..\src --asm-include-dir ..\build -t apple2 -u __EXEHDR__ ..\src\game.asm apple2.lib  -o loresrescue.apple2 -C ..\src\start2000.cfg -Ln loresrescue.lbl || exit

:: Lo-Res Rescue for the IIgs (draws page 2 into bank $E0: works on ROM 01)
cl65 -g -I ..\src --asm-include-dir ..\build -t apple2 -u __EXEHDR__ --asm-define IIGS=1 ..\src\game.asm apple2.lib  -o loresrescuegs.apple2 -C ..\src\start2000.cfg -Ln loresrescuegs.lbl || exit

::---------------------------------------------------------------------------
:: Build disk
::---------------------------------------------------------------------------

:: Start with a blank prodos disk
copy ..\disk\template_prodos.dsk loresrescue.dsk  || exit

ac-windows -as loresrescue.dsk rescue.system sys < loresrescue.apple2    || exit


:: Throw on basic
ac-windows -p   loresrescue.dsk basic.system sys < ..\disk\BASIC.SYSTEM  || exit

:: Copy results out of the build directory
copy loresrescue.dsk ..\disk || exit

:: The IIgs disk: the same, volume /LORES.RESCUE.GS
copy ..\disk\template_prodos.dsk loresrescuegs.dsk  || exit
ac-windows -n   loresrescuegs.dsk LORES.RESCUE.GS                        || exit
ac-windows -as  loresrescuegs.dsk rescue.system sys < loresrescuegs.apple2 || exit
ac-windows -p   loresrescuegs.dsk basic.system sys < ..\disk\BASIC.SYSTEM  || exit
copy loresrescuegs.dsk ..\disk || exit

::---------------------------------------------------------------------------
:: Test on emulator
::---------------------------------------------------------------------------

Applewin -no-printscreen-dlg -d1 loresrescue.dsk

