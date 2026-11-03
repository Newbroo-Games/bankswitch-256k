# Assembling the 4K-256K bank-switching cart
### This guide is intended for beginners, so a lot of it is going to be obvious if you have soldering experience.

A step-by-step build of one board, from bare board to a test ROM on the TV.
It takes about an hour the first time. `README.md` has the parts list. This
guide assumes the **SST39SF020A** flash (256K), which runs all seven schemes.

**Using the SST39SF010A (128K) instead?** Four changes: add `--size 128` to
the fill command below (or drop the files on `tools/fill128k.cmd`), burn the
`_128k.bin` files it writes, choose **SST39SF010A** in the programmer, and
skip the BF test (BF needs the 020A). The DF test then takes BF's place as
the test of every bank line the 010A has.

I got my F020As off of eBay for a little over $1 each. I buy them 20 at a time.

Build **two** boards: if the first fails, the second tells you whether it's
a bad joint or something else. Just a suggestion if you're new to soldering.

## What you need

- The parts, per board: the board, XU1 (PLCC-32 socket), XU2 (24-pin DIP
  socket, 0.3" narrow), R1 (2.2 kOhm), C2 (100 pF, marked **101**), C1 and C4
  (100 nF, marked **104**), U1 (SST39SF020A, PLCC-32), U2 (ATF22V10C, DIP-24).

- A soldering iron (about 330-350 C for leaded solder, 370 C for lead-free),
  thin solder (0.5-0.8 mm), flux.

- Flush cutters, small pliers, a meter with a continuity beep, a magnifier.

- A programmer for both chips (an XGecu T48 or TL866II) with its
  PLCC32-to-DIP32 adapter, and a PLCC extractor. I use the T48 and love it. I paid about $80 for it at Amazon. Make sure it comes with the PLCC adapter.

- Python 3, to make the flash files.

## How to hold the board

Every "left", "right", "top" and "bottom" below is seen from the **label
side**: the side with the white parts outlines and the NEWBROO logo, held
with the **gold fingers at the bottom**, toward you.

```
   +----------------------------------+
   | ( XU2: 24-pin socket, notch LEFT |
   +----------------------------------+
 R1 [==]     +------------\        (C1)
             |     XU1     |
 C2 (  )     |  cut corner |       (C4)
             |  top right  |
             +-------------+
          4K-256K  Rev A draft
               NEWBROO
   | | | | | | | | | | | |   fingers 1 (left) to 12 (right)
```

The small parts have no names printed on the label side (only outlines), so
go by where they sit. The back of the board lists the values.

## Before you start: test-fit a cheap PLCC socket

Only if your PLCC sockets aren't the Assmann or Mill-Max ones in the parts
list (those are checked against the board). Don't solder it for this.


1. Push one socket into XU1's holes, its cut corner at the top right, over
   the outline's cut corner. All 32 pins must drop through without bending.

2. Push a flash chip into it: it seats firmly, flat, its cut corner in the
   socket's.

3. Pull the chip out with the PLCC extractor (the hooks go in the two slots
   at opposite corners).

If all three work, use it.

## Soldering, lowest parts first

The general way for every part: push its leads through from the label side,
turn the board over, solder from the back, check the joint, then trim the
leads (not the socket pins) just above the joint with the flush cutters.

A good joint is a small shiny cone that wets both the pad and the lead. A
ball that sits on the lead, or a dull grainy joint, needs reheating with a
touch of flux. Keep solder off the gold fingers.

1. **R1** (2.2 kOhm, red-red-red), the **left column, top**. Bend both leads
   down right at the ends of the body, so they're 7.62 mm apart (the holes
   show you where). It lies flat. Either way round.
   Tip: after pushing it through, bend the leads outward a little on the
   back so it stays put when you turn the board over.

2. **C2** (100 pF, marked **101**), the **left column, under R1**. Read the
   marking before you fit it: C2 and C1/C4 look alike. Push it down until
   the kink in its leads stops it. Either way round.

3. **C1 and C4** (100 nF, marked **104**), the **right column**, one above
   the other. Either way round.

4. **XU2**, the 24-pin socket, across the top, its **notch to the left**,
   over the notch in the outline.
   Solder **two corner pins first** (one at each end, on opposite rows), then
   check the socket is flat against the board. If it's not, press it down
   while you reheat one of those two pins. Then solder the other 22.

5. **XU1**, the PLCC socket, its **cut corner to the top right**, over the
   outline's cut corner. If the socket has a small arrow or dot at pin 1, it
   points at the square pad (in the middle of the right side). Same as XU2:
   two opposite corners first, check it's flat, then the rest.

## Check with the meter, before any chip goes in

No chips in the sockets, and the board not in the console.

| Probe | Probe | Expect | If not |
|---|---|---|---|
| Finger 11 (second from the right) | Finger 12 (rightmost) | **No beep** (the meter may flicker as the capacitors charge, then read open) | A short between +5V and ground: look for a solder bridge, worst near C1 and C4. Don't plug it in. |
| Finger 11 | XU2 pin 24 (top row, left end, beside the notch) | Beep | XU2's power pin isn't soldered. |
| Finger 12 | XU2 pin 12 (bottom row, right end) | Beep | XU2's ground pin isn't soldered. |
| XU2 pin 1 (bottom row, left end) | XU2 pin 22 (top row, third from the left) | About **2.2 kOhm** | R1 or one of those two socket pins isn't soldered. |

To probe a socket pin from the label side, touch the probe tip to the metal
contact inside the socket's hole.

Then look over every joint on the back with the magnifier: no bridges
between neighbouring pins, no pin left dry.

## Programming the chips

**Make the flash files.** From this folder:

```
python tools/fill256k.py test-roms/4ktest.bin test-roms/f8test.bin test-roms/f6test.bin test-roms/f4test.bin test-roms/eftest.bin test-roms/dftest.bin test-roms/bftest.bin
```

It writes each test ROM repeated to fill 256K beside it (for example
`test-roms/4ktest_256k.bin` is the 4K test 64 times). On Windows you can
instead select the seven `.bin` files and drop them onto `tools/fill256k.cmd`.
For an 010A: `--size 128` (or `tools/fill128k.cmd`), which writes
`_128k.bin` files and refuses `bftest.bin`, too big for the chip.

**The GAL (U2):** in the programmer's software (Xgpro for the T48) choose
**ATF22V10C**, put the chip in the ZIF socket as the software's picture shows,
open the program (`pld/4k.jed` first), then Program and Verify. Write the
scheme on the chip (a sticker or a marker): 4K.

**The flash (U1):** put it in the PLCC32 adapter, cut corner as the adapter
shows, and the adapter in the ZIF socket. Choose **SST39SF020A**, its
**PLCC32** entry. Read its ID first: it must say **BF B6** (a marketplace chip
that doesn't is not a real 020A). Then open `test-roms/4ktest_256k.bin`, and
Erase, Program, Verify.

## Fitting the chips

- **U2** into XU2, its **notch to the left** (pin 1 bottom left). Check every
  pin went into its hole and none folded under.
- **U1** into XU1, the **chip's cut corner in the socket's cut corner** (top
  right). Press straight down until it's flat.

Backwards in either socket, a chip gets hot and can die: check both before
power.

## The first test

1. **Console off.** Always switch off before putting a cart in or taking one
   out. Kinda goes without saying.
2. Plug the cart in **label side toward the back of the console**, away from
   you. Backwards puts +5V on a data line.
3. Switch on. **Dark blue screen, white digits counting: it works.**
4. A black screen: switch off within a few seconds and touch both chips. A
   hot chip is in backwards or a pin is shorted. Cold: see "Testing a new
   board" in `README.md` for every screen and what it means.

## The full test: BF, then the rest

The 4K test proves the board runs. **BF** proves the bank wiring, since it
uses all six bank lines. It runs on an original 2600 and on an Atari 2600+.

### NOTE: use the DF and BF test ROMs dated 11/03/2026 or later on a 2600+. The older ones read as 4K there and stopped at bank 01 (see the 2600+ note in `README.md`).

1. Console off, cart out. Pull U2 and U1 (the extractor for U1; for U2 lift
   each end a little at a time with a small flat screwdriver).
2. Program a second GAL with `pld/bf.jed`, label it BF. Program the
   flash with `test-roms/bftest_256k.bin` (the same as `test-roms/bftest.bin`:
   it's 256K already).
3. Fit both, plug in label side to the back, switch on: dark blue, the digits
   counting through the banks.

An **orange** screen with the digits blinking slowly and stopped at a number
names the bank line that's wrong: the table under "Testing a new board" in
`README.md` says which GAL pin to which flash pin to check.

Then the other five, each a GAL program and a flash file of the same name:

| GAL (`pld/`) | Flash (`test-roms/`) |
|---|---|
| `f8.jed` | `f8test_256k.bin` |
| `f6.jed` | `f6test_256k.bin` |
| `f4.jed` | `f4test_256k.bin` |
| `ef.jed` | `eftest_256k.bin` |
| `df.jed` | `dftest_256k.bin` |

These test the GAL programs more than the board. One labelled GAL per scheme
can then stay in a drawer, ready for a game of that size: program the flash
with the game repeated to fill it (`tools/fill256k.py`; `--size 128` for an
010A).
