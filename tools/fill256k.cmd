@echo off
rem Repeats a ROM to fill the flash: game.bin -> game_256k.bin, beside it.
rem Drop one or more ROMs on this file, or run it:
rem   fill256k game.bin [more.bin ...]
rem   fill256k --size 128 game.bin        (game_128k.bin, for the SST39SF010A)
rem Needs Python 3; the work is done by fill256k.py, beside this file.
rem On an error the window waits for a key, so a drop shows what went wrong.
python "%~dp0fill256k.py" %*
if errorlevel 1 (
  pause
  exit /b 1
)
