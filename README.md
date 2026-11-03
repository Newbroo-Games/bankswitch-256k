# Atari 2600 bank-switching cart, 4K to 256K
#### Last updated 11/03/2026

A cartridge board for Atari 2600 games from 2K up to 256K, using the
bank-switching schemes most homebrew games use: 4K, F8 (8K), F6 (16K),
F4 (32K), and EF, DF and BF for bigger games. No cartridge RAM (no Superchip).

![The first board built, label side](hardware/images/first-assembly.jpg)

The first board built: an SST39SF020A flash and an ATF22V10C. It came from
the first order, whose silkscreen says "newbroo.com" where the Gerbers here
have the Newbroo logo; the copper is the same.
`hardware/images/board_3d_top.png` shows the board as the Gerbers make it.

- The game goes in a modern 5 V flash chip (SST39SF010A or SST39SF020A,
  PLCC-32), in a socket, so it can be reprogrammed in seconds.
- A GAL chip (ATF22V10C) does the bank switching. Its program chooses the
  scheme, so one board runs any of the seven: program the GAL for the game.
- Everything is through-hole: two sockets and four small parts.
- It fits a stock Atari cartridge shell (41.3 x 46.9 mm).

## Tested on hardware

Every program has run on a real console with a built board (SST39SF020A,
ATF22V10C):

| Scheme | Size | Tested with | Console |
|---|---|---|---|
| 4K | 2K/4K | the 4K test ROM | Atari 2600+ |
| F8 | 8K | an 8K game | Atari 2600+ |
| F6 | 16K | a 16K game | Atari 2600+ |
| F4 | 32K | a 32K game | Atari 2600+ |
| EF | 64K | a 64K game | Atari 2600+ |
| DF | 128K | the DF test ROM | Atari 2600 Jr. and Atari 2600+ |
| BF | 256K | the BF test ROM (every bank); a 256K batari Basic game | Atari 2600 Jr. and Atari 2600+ |

**A note for the Atari 2600+:** it copies the cart and emulates the copy, and
it works out how big the cart is by comparing its banks. Banks that are nearly
identical look like mirrors of one bank, and it copies only 4K. The first DF
and BF test ROMs had the same code in every bank and differed in only 4 bytes,
so the 2600+ stopped them at once. Since 11/03/2026 the DF and BF test ROMs
fill each bank's free space with bytes that differ from bank to bank, and both
pass on the 2600+. A real game's banks differ anyway; this matters for test
ROMs and demos built from one repeated bank.

## Which program for which game

| Game size | Scheme | GAL program | Smallest flash | Test ROM |
|---|---|---|---|---|
| 2K or 4K | 4K | `pld/4k.jed` | SST39SF010A | `test-roms/4ktest.bin` |
| 8K | F8 | `pld/f8.jed` | SST39SF010A | `test-roms/f8test.bin` |
| 16K | F6 | `pld/f6.jed` | SST39SF010A | `test-roms/f6test.bin` |
| 32K | F4 | `pld/f4.jed` | SST39SF010A | `test-roms/f4test.bin` |
| 64K | EF | `pld/ef.jed` | SST39SF010A | `test-roms/eftest.bin` |
| 128K | DF | `pld/df.jed` | SST39SF010A | `test-roms/dftest.bin` |
| 256K | BF | `pld/bf.jed` | **SST39SF020A** | `test-roms/bftest.bin` |

The SST39SF020A (256K) works for every row; the 010A (128K) for every row but
BF. **The file you burn must be the size of your chip:** 256K for the 020A,
128K for the 010A ("Programming the chips" below).

**A game with Superchip RAM won't run on this board.** That's F8SC, F6SC,
F4SC and so on; some well-known games use it (Dig Dug and Fatal Run, for
example). Check a game's scheme before burning it: in the Stella emulator,
Game Properties shows it (F4, not F4SC).

## What you need

| Ref | Part | Notes |
|---|---|---|
| U1 | SST39SF010A-70-4C-NHE or SST39SF020A-70-4C-NHE | PLCC-32 (the `-NHE` ending). Not the DIP-32 `-PHE`. An SST39SF040 works too (only its first 256K is used). I got my SST39SF020A-70-4C-NHE off of eBay for a little over $1 each.|
| XU1 | PLCC-32 through-hole socket | Assmann A-CCS 032-Z-T or Mill-Max 940-44-032-24-000000. |
| U2 | ATF22V10C-15PU | DIP-24. Not the ATF22V10CEXT. |
| XU2 | 24-pin DIP socket, 0.3" narrow | So the GAL can be swapped for another scheme. |
| R1 | 2.2 kOhm resistor, 1/4 W axial (red, red, red) | 7.62 mm (0.3") lead spacing. |
| C2 | **100 pF** ceramic capacitor, C0G/NP0, marked **101** | 5 mm lead spacing. |
| C1, C4 | **100 nF** ceramic capacitor, marked **104** | 5 mm lead spacing. |

C2 and C1/C4 look alike: read the marking. The values are also printed on
the back of the board.

Buy the flash and the GAL from a distributor if you can. A marketplace flash
chip should show the right ID in your programmer (BF B6 for the 020A).

You also need a programmer that writes both chips: an XGecu T48 (or TL866II)
with its PLCC32-to-DIP32 adapter does.

**The board:** 2 layers, 1.6 mm, ENIG recommended. Upload
`hardware/bankswitch256k_gerbers.zip` to the board maker (the tested boards
came from OSH Park, $15 for 3 of them). The silkscreen says "Rev A draft": that's the
board that was built and tested.

## Building it

`ASSEMBLY.md` is the full step-by-step build, with meter checks and the first
tests. In short, holding the board **label side up** (the side with the parts
outlines), fingers toward you:

1. **R1** in the left column, top position. Either way round.
2. **C2** (100 pF, "101") in the left column, under R1. Either way round.
3. **C1 and C4** (100 nF, "104") in the right column. Either way round.
4. **XU2**, the DIP-24 socket, across the top: its notch to the left, to
   match the outline.
5. **XU1**, the PLCC socket: its cut corner to the top right, to match the
   cut corner of the U1 outline. Pin 1 is the square pad.
6. Before fitting any chip: check with a meter that +5V (finger 11, counting
   from the left on the label side) and GND (finger 12) are not shorted.

## Programming the chips

**The GAL (U2):** choose ATF22V10C in the programmer's software, load the
game's `.jed` from the table above, then Program and Verify. Label the chip
with its scheme: one GAL per scheme you want ready to swap in.

**The flash (U1):** the file you burn must be **the size of your chip**, with
a smaller game **repeated to fill it**. `tools/fill256k.py` makes it:

| Your chip | Command | Writes | Or, on Windows, drop the ROMs on |
|---|---|---|---|
| SST39SF020A (256K) | `python tools/fill256k.py game.bin` | `game_256k.bin` | `tools/fill256k.cmd` |
| SST39SF010A (128K) | `python tools/fill256k.py --size 128 game.bin` | `game_128k.bin` | `tools/fill128k.cmd` |

Python 3 is needed either way. A 256K game (BF) only fits the 020A: the
128K command refuses it.

Put the chip in the PLCC32 adapter, choose your chip in its PLCC32 version,
load the file at offset 0, then Erase, Program, Verify.

**Fitting them:** U2 into its socket with its notch to the left. U1 into its
socket with the chip's cut corner in the socket's cut corner (top right).

## Testing a new board

Program the GAL for one scheme and the flash with that scheme's test ROM
(made the size of your chip, as above), and plug the cart in **label side toward the
back of the console** (away from you). Plugged in backwards, +5V lands on a
data line.

| On screen | Meaning |
|---|---|
| Dark blue, steady white digits counting (the bank number, a new bank every half second; the 4K test counts half seconds) | It works. |
| **Orange**, digits blinking **slowly** (about once a second), frozen at a number | A bank line is wrong: see the next table. |
| **Orange**, digits blinking **fast**, frozen at 00 | The flash isn't answering in the first 256 bytes of the cart: the GAL holds a wrong program (not one from `pld/`). |
| Black screen or garbage | The game isn't running: the flash isn't programmed or seated, the GAL isn't programmed or seated, a chip is turned the wrong way, or a solder joint. |

| Frozen at (slow blink) | Check |
|---|---|
| 00 | A bank line stuck high, or the reset isn't choosing bank 0 (R1, C2) |
| 01 | No bank switching at all (R1, C2, the GAL program), or A12: GAL pin 20 to flash pin 4 |
| 02 | A13: GAL pin 16 to flash pin 28 |
| 04 | A14: GAL pin 15 to flash pin 29 |
| 08 | A15: GAL pin 14 to flash pin 3 |
| 16 | A16: GAL pin 17 to flash pin 2 |
| 32 | A17: GAL pin 18 to flash pin 30, or a 128K SST39SF010A fitted for BF |

Each test ROM can only show the lines its scheme uses: the BF test checks
them all, so run it on an original 2600.

## How it works

- **The flash** holds the game, read as 4K banks at $1000-$1FFF. Its /OE is
  on ground; the GAL turns it on through /CE whenever the console reads the
  cartridge.
- **The GAL** holds the bank number in six registers that drive the flash's
  A12-A17. Each scheme has its "hotspots" near the top of the 4K window
  (F8: $1FF8-$1FF9, F6: $1FF6-$1FF9, F4: $1FF4-$1FFB, EF: $1FE0-$1FEF,
  DF: $1FC0-$1FDF, BF: $1F80-$1FBF). Touching one selects the bank: the
  bank is the hotspot's offset from the first one. A read of $1FFC (the reset
  vector) selects bank 0, so the game always starts in bank 0.
- **R1 and C2** delay the GAL's own clock output by about 220 ns and feed it
  back into its clock pin, so the bank registers load the bank number while
  the address is still on the bus.
- **C1 and C4** decouple the two chips.

`hardware/bankswitch256k_schematic.pdf` has the full schematic.

## Files

| Path | What |
|---|---|
| `hardware/bankswitch256k_gerbers.zip` | Gerbers and drill file: upload this to the board maker. |
| `hardware/gerber/` | The same files, unzipped. |
| `hardware/bankswitch256k_schematic.pdf` | The schematic. |
| `hardware/bankswitch256k.step` | A 3D model of the built board, for designing shells. |
| `hardware/images/` | Pictures of the board. |
| `pld/` | The seven GAL programs, and the Python script that writes and checks them (see below). |
| `test-roms/` | The seven test ROMs and their source, `carttest.asm`. |
| `tools/fill256k.py` | Repeats a ROM to fill the flash (`fill256k.cmd` and `fill128k.cmd`: the same for a 256K or 128K chip, for dropping files on in Windows). |
| `ASSEMBLY.md` | Building and testing a board, step by step. |

## Rebuilding the GAL programs and test ROMs

**The GAL programs:** `python pld/make_jed.py` (Python 3, nothing to install)
writes all seven into `pld/` and checks each one: it reads the fuse map back,
then simulates the GAL fuse by fuse over all 8192 cartridge addresses against
the scheme's table. The EF program is also checked against the original 2004
Pixels Past EF program (`pld/reference/a26bs64k.jed`): the same outputs on
every address. The files it writes are identical to the ones in `pld/`.

**The test ROMs:** with DASM, from `test-roms/`:

```
dasm carttest.asm -f3 -DF8=1 -of8test.bin
```

The defines are `-DFOURK=1` (4K), `-DF8=1`, `-DF6=1`, `-DF4=1`, `-DEF=1`,
`-DDF=1` and `-DBF=1`. The builds are identical to the ROMs in `test-roms/`.
DF and BF fill their banks' free space with bank-specific bytes (see the note
on the Atari 2600+ above); `-DNOFILL=1` builds them without it.

## License

Copyright (C) 2026 Newbroo Games, LLC (newbroo.com).

This project uses two licenses:

- **The board** (everything in `hardware/`, and this README and
  `ASSEMBLY.md`) is licensed under the Creative Commons
  Attribution-ShareAlike 4.0 International License
  (https://creativecommons.org/licenses/by-sa/4.0/). See
  `LICENSE-CC-BY-SA-4.0.txt`.
- **The code** (`pld/`, `test-roms/` and `tools/`) is free software:
  you can redistribute it and/or modify it under the terms of the GNU General
  Public License as published by the Free Software Foundation, either version
  3 of the License, or (at your option) any later version. It is distributed
  in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even
  the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR
  PURPOSE. See `LICENSE-GPL-3.0.txt`.

**Based on** Joe Grand's Pixels Past Atari 2600 cartridges (Grand Idea
Studio, originally 2004:
https://grandideastudio.com/portfolio/gaming/pixels-past/), licensed under
Creative Commons Attribution 4.0 International
(https://creativecommons.org/licenses/by/4.0/). Taken from his 64K
bankswitch board: the GAL bank register with its R1/C2 clock delay, and its
EF logic. Changed: a 5 V flash in a PLCC-32 socket instead of a 27C512
EPROM, the GAL re-pinned for seven schemes up to 256K, and a new schematic
and layout. `pld/reference/a26bs64k.jed` is his original EF program,
unchanged, under his license, kept for the comparison above.
