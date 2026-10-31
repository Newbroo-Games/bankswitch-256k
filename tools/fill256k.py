"""Repeat a ROM to fill a flash chip, ready to burn.

    python fill256k.py game.bin [more.bin ...]          (256K: the SST39SF020A)
    python fill256k.py --size 128 game.bin              (128K: the SST39SF010A)

Writes game_256k.bin (or game_128k.bin) beside each file.  The ROM's size must
divide the chip's: 2K, 4K, 8K, 16K, 32K, 64K, 128K or 256K.  Burn the output at
offset 0.
"""
import os
import sys


def main(args):
    kb = 256
    if args[:1] == ['--size']:
        kb, args = int(args[1]), args[2:]
    if not args:
        sys.exit(__doc__)
    total = kb * 1024
    failed = False
    for path in args:
        data = open(path, 'rb').read()
        n = len(data)
        if n > total:
            print('%s: %d bytes is bigger than a %dK chip' % (path, n, kb))
            failed = True
            continue
        if n == 0 or total % n:
            print('%s: %d bytes does not divide %dK' % (path, n, kb))
            failed = True
            continue
        out = '%s_%dk.bin' % (os.path.splitext(path)[0], kb)
        open(out, 'wb').write(data * (total // n))
        print('%s (%d bytes x %d)' % (out, n, total // n))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main(sys.argv[1:])
