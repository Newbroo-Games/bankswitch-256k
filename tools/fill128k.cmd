@echo off
rem Repeats a ROM to fill a 128K flash (the SST39SF010A): game.bin -> game_128k.bin.
rem Drop one or more ROMs on this file, or run it: fill128k game.bin [more.bin ...]
rem For the 256K SST39SF020A, use fill256k.cmd instead.
rem Needs Python 3; the work is done by fill256k.py, beside this file.
rem On an error the window waits for a key, so a drop shows what went wrong.
python "%~dp0fill256k.py" --size 128 %*
if errorlevel 1 (
  pause
  exit /b 1
)
