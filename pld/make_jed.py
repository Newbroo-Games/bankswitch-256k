"""
EPISODE VI: RETURN OF THE JEDEC

Build and check the ATF22V10C programs (JEDEC files) for the 4K-256K
bank-switching cart, one per bank-switching scheme.

    python make_jed.py [MODE|all]     (default all; writes <mode>.jed beside this script)

Every scheme here works the same way: a 4K window at $1000-$1FFF, and an access
(read or write) to one of the scheme's hotspots near the top of it selects the
bank.  Only the hotspots and the number of bank bits differ, so one board runs
all of them; the GAL program picks the scheme.  The flash answers on all of
$1000-$1FFF.

    mode  file      banks  hotspots       Stella
    4k    4k.jed      1    none           4K
    f8    f8.jed      2    $1FF8-$1FF9    F8
    f6    f6.jed      4    $1FF6-$1FF9    F6
    f4    f4.jed      8    $1FF4-$1FFB    F4
    ef    ef.jed     16    $1FE0-$1FEF    EF
    df    df.jed     32    $1FC0-$1FDF    DF
    bf    bf.jed     64    $1F80-$1FBF    BF

  - The bank is the hotspot's offset from the first one ($1FF4 = bank 0 in F4,
    $1FFB = bank 7).  Bank bits the scheme doesn't use load 0 on every clock,
    so a smaller game runs from the start of the flash.

  - Every mode also loads bank 0 on a read of $1FFC (the reset vector), as the
    2004 Pixels Past EF board does.  4K has no hotspots and no bank bits: the
    reset vector is its only clock, and it loads 0 into every bank bit.

Checks, all of which must pass for each mode:

  1. the fuse map reads back identically, with both JEDEC checksums right.

  2. galsim.py (which walks the fuses, not these equations) is run over all
     8192 cartridge addresses and must match that mode's spec(), which is
     written from the table, not from the equations:
       CLK_OUT high on every hotspot and on $1FFC (reset vector), nowhere else;
       on a hotspot the register inputs = the bank number (the offset from the
       first hotspot), on $1FFC 0; the bank bits the scheme doesn't use load 0
       on EVERY address; ROM /CE high outside the cartridge, low inside it.

  3. (ef) the same fuse-level simulation of the 2004 Pixels Past EF JEDEC
     (reference/a26bs64k.jed), with that board's pins, gives the same CLK_OUT,
     CE and bank inputs on every address.

  4. if the board's parts list is here (../gen/parts.py), every GAL pin used
     is on the net the board gives it.

Pinout (the same for every mode):
  1 CLK (R1/C2 delay of CLK_OUT)   2 A10   3-10 A0-A7   11 A8   13 A9
  14 O15  15 O14  16 O13  17 O16  18 O17  20 O12   (registered bank bits -> flash A12-A17)
  19 A11, 23 A12 (I/O pins used as inputs)   21 CE (flash /CE)   22 CLK_OUT (to R1)
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, '..', 'gen')
REF_DIR = os.path.join(HERE, 'reference')
sys.path.insert(0, HERE)
import galsim                    # noqa: E402
from galsim import G, Gal        # noqa: E402

PINS = {'CLK': 1, 'A10': 2, 'A0': 3, 'A1': 4, 'A2': 5, 'A3': 6, 'A4': 7, 'A5': 8, 'A6': 9,
        'A7': 10, 'A8': 11, 'A9': 13, 'A11': 19, 'A12': 23,
        'O15': 14, 'O14': 15, 'O13': 16, 'O16': 17, 'O17': 18, 'O12': 20, 'CE': 21, 'CLK_OUT': 22}
ADDR_PIN = {b: PINS['A%d' % b] for b in range(13)}
BANK_PIN = [PINS['O%d' % n] for n in range(12, 18)]      # flash A12..A17

# the board's net for each GAL pin (gen/parts.py, U2)
BOARD_NET = {'CLK': 'CLK', 'CLK_OUT': 'CLK_OUT', 'CE': 'ROM_~{CE}',
             **{'A%d' % b: 'A%d' % b for b in range(13)},
             **{'O%d' % n: 'ROM_A%d' % n for n in range(12, 18)}}

# scheme: (first hotspot, last hotspot, bank bits); 4K has none of either
SCHEMES = {
    '4K': (None, None, 0),
    'F8': (0x1FF8, 0x1FF9, 1),
    'F6': (0x1FF6, 0x1FF9, 2),
    'F4': (0x1FF4, 0x1FFB, 3),
    'EF': (0x1FE0, 0x1FEF, 4),
    'DF': (0x1FC0, 0x1FDF, 5),
    'BF': (0x1F80, 0x1FBF, 6),
}

# mode: scheme; ref = the 2004 JEDEC it must equal
MODES = {}
for _s in SCHEMES:
    _m = _s.lower()
    MODES[_m] = dict(jed=_m + '.jed', scheme=_s, bits=SCHEMES[_s][2], ref=None)
MODES['ef']['ref'] = 'a26bs64k.jed'


def L(name, true=True):
    return (PINS[name], true)


def blocks(lo, hi):
    """Split the hotspot range into aligned power-of-two blocks: [(base, size)]."""
    out = []
    a = lo
    while a <= hi:
        size = 1
        while a % (size * 2) == 0 and a + size * 2 - 1 <= hi:
            size *= 2
        out.append((a, size))
        a += size
    return out


def hot_terms(mode):
    """[(product term, [source of bank bit k])]: one term per aligned block of hotspots.
    A bit's source is an address pin name (the block's own low bits) or 0/1."""
    lo, hi, bits = SCHEMES[MODES[mode]['scheme']]
    out = []
    if lo is None:                                  # 4K: no hotspots
        return out
    for base, size in blocks(lo, hi):
        m = size.bit_length() - 1                   # the block's free low address bits
        first = base - lo                           # the bank of the block's first hotspot
        assert first % size == 0                    # so bank = first + the low bits, no carry
        term = [L('A%d' % b, bool(base >> b & 1)) for b in range(12, m - 1, -1)]
        src = ['A%d' % k if k < m else (first >> k) & 1 for k in range(bits)]
        out.append((term, src))
    return out


def equations(mode):
    m = MODES[mode]
    hots = hot_terms(mode)
    rst = [L('A12'), L('A11'), L('A10'), L('A9'), L('A8'), L('A7'), L('A6'), L('A5'),
           L('A4'), L('A3'), L('A2'), L('A1', False), L('A0', False)]                   # $1FFC
    d = {'AR': None, 'SP': None}
    unused_input = dict(s0=0, s1=1, oe=None, terms=[])         # as in the 2004 JEDEC
    for pin in (PINS['A11'], PINS['A12']):
        d[pin] = dict(unused_input)
    d[PINS['CLK_OUT']] = dict(s0=1, s1=1, oe=[], terms=[t for t, _ in hots] + [rst])
    d[PINS['CE']] = dict(s0=1, s1=1, oe=[], terms=[[L('A12', False)]])
    for k, pin in enumerate(BANK_PIN):
        # an unused bank bit has no terms, so D = 0 and every clock edge loads 0
        terms = []
        for t, src in hots:
            if k < m['bits'] and src[k] == 1:
                terms.append(t)
            elif k < m['bits'] and src[k] != 0:
                terms.append(t + [L(src[k])])
        d[pin] = dict(s0=1, s1=0, oe=[], terms=terms)
    assert sorted(p for p in d if isinstance(p, int)) == sorted(G.OLMC_PINS)
    return d


# ---- the specification, written out from the table (not from the equations)

def spec(a, mode):
    lo, hi, bits = SCHEMES[MODES[mode]['scheme']]
    hot = lo is not None and lo <= a <= hi
    clk_out = 1 if hot or a == 0x1FFC else 0
    ce = 1 if a < 0x1000 else 0
    bank = a - lo if hot else 0
    dbits = [(bank >> k) & 1 for k in range(6)]
    return clk_out, ce, dbits


def always_zero(mode):
    """Bank bits whose D must be 0 on every address."""
    return list(range(MODES[mode]['bits'], 6))


def check_board_nets():
    """Number of GAL pins checked against gen/parts.py, or None if it isn't here."""
    if not os.path.exists(os.path.join(GEN, 'parts.py')):
        return None
    sys.path.insert(0, GEN)
    from parts import PARTS
    u2 = PARTS['U2'][3]
    bad = [(name, pin, u2.get(pin), BOARD_NET[name]) for name, pin in PINS.items()
           if u2.get(pin) != BOARD_NET[name]]
    assert not bad, 'GAL pins disagree with the board: %s' % bad
    return len(PINS)


def check_truth_table(fuses, mode):
    g = Gal(fuses)
    assert sorted(g.q) == sorted(BANK_PIN), g.q
    inputs_hiz = [p for p, v in g.outputs({}).items() if v is None]
    assert sorted(inputs_hiz) == sorted([PINS['A11'], PINS['A12']]), inputs_hiz
    zero = always_zero(mode)
    bad = []
    for a in range(0x2000):
        ins = {ADDR_PIN[b]: (a >> b) & 1 for b in range(13)}
        out = g.outputs(ins)
        d = g.d_inputs(ins)
        clk_out, ce, dbits = spec(a, mode)
        got = [d[p] for p in BANK_PIN]
        if (out[PINS['CLK_OUT']] != clk_out or out[PINS['CE']] != ce or (clk_out and got != dbits)
                or any(got[k] for k in zero)):
            bad.append((hex(a), out[PINS['CLK_OUT']], out[PINS['CE']], got))
    return bad


def check_reference(fuses, ref):
    """Compare with the 2004 board's JEDEC (A8/A9 on pins 17/18, bank bits on 20/16/15/14)."""
    rg, g = Gal(galsim.load(os.path.join(REF_DIR, ref))), Gal(fuses)
    ref_addr = {0: 3, 1: 4, 2: 5, 3: 6, 4: 7, 5: 8, 6: 9, 7: 10, 8: 17, 9: 18, 10: 2, 11: 19, 12: 23}
    ref_bank = [20, 16, 15, 14]
    bad = []
    for a in range(0x2000):
        ri = {ref_addr[b]: (a >> b) & 1 for b in range(13)}
        ins = {ADDR_PIN[b]: (a >> b) & 1 for b in range(13)}
        ro, rd = rg.outputs(ri), rg.d_inputs(ri)
        o, d = g.outputs(ins), g.d_inputs(ins)
        want = (ro[22], ro[21], [rd[p] for p in ref_bank] + [0, 0])
        got = (o[PINS['CLK_OUT']], o[PINS['CE']], [d[p] for p in BANK_PIN])
        if want != got:
            bad.append((hex(a), want, got))
    return bad


def notes_for(mode):
    m = MODES[mode]
    lo, hi, bits = SCHEMES[m['scheme']]
    name, kind = m['jed'][:-4], m['scheme']
    nb = 1 << bits
    if lo is None:
        what = '1 x 4K'
        where = 'no hotspots: the game sits in the first 4K of the flash'
        logic = 'CLK_OUT = $1FFC; O12-O17 = 0 on every clock; CE = !A12'
    else:
        what = '%d x 4K, %dK' % (nb, nb * 4)
        where = 'the game sits in the first %dK of the flash' % (nb * 4)
        logic = ('CLK_OUT = $%04X-$%04X # $1FFC; bank = offset from $%04X, latched in O12-O%d;'
                 ' CE = !A12' % (lo, hi, lo, 11 + bits))
    notes = [
        '%s: Atari 2600 %s (%s) for the 4K-256K bank-switching cart, Rev A' % (name, kind, what),
        where,
        'built and checked by pld/make_jed.py',
        logic,
        'Device: ATF22V10C (generic P22V10 fuse map, 5828 fuses)',
    ]
    header = ['%s: %s bank register and flash enable, 4K-256K bank-switching cart*' % (name, kind)]
    assert not any('*' in n for n in notes)
    return header, notes


def build(mode):
    print('==== %s -> %s' % (mode, MODES[mode]['jed']))
    d = equations(mode)
    fuses = G.encode(d)
    header, notes = notes_for(mode)
    text = G.write_jed(fuses, header, notes)
    path = os.path.join(HERE, MODES[mode]['jed'])
    open(path, 'w', encoding='latin-1', newline='\n').write(text)

    # 1. read back
    back, stated, tx_sum, tx_stated = G.parse_jed(open(path, encoding='latin-1', newline='').read())
    assert back == fuses, 'read-back differs'
    assert G.fuse_checksum(back) == stated and tx_sum == tx_stated, 'checksum'
    assert G.encode(G.decode(back)) == back, 'decode/encode round trip differs'
    print('1. %s: %d fuses, fuse checksum %04X, transmission checksum %04X, round trip exact'
          % (os.path.basename(path), len(back), stated, tx_stated))
    # 2. truth table from the fuses
    bad = check_truth_table(back, mode)
    print('2. fuse-level simulation over 8192 addresses against the %s spec: %d mismatch(es)'
          % (mode, len(bad)), bad[:5])
    assert not bad
    # 3. the 2004 reference
    ref = MODES[mode]['ref']
    if ref:
        bad = check_reference(back, ref)
        print('3. same CLK_OUT, CE and bank inputs as %s (2004 board pins) on all 8192 addresses:'
              ' %d mismatch(es)' % (ref, len(bad)), bad[:5])
        assert not bad
    # 4. the board
    n = check_board_nets()
    if n is not None:
        print('4. all %d GAL pins match the board netlist (gen/parts.py, U2)' % n)
    # the equations, read back from the fuse map, with this board's pin names
    G.PIN_NAMES = {v: k for k, v in PINS.items()}
    print()
    G.print_decoded(G.decode(back))
    print()
    return stated


def main():
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else 'all'
    modes = list(MODES) if arg == 'all' else [arg]
    for mode in modes:
        if mode not in MODES:
            sys.exit('usage: python make_jed.py [%s|all]' % '|'.join(MODES))
    sums = {mode: build(mode) for mode in modes}
    print('fuse checksums: %s' % ', '.join('%s %04X' % (MODES[m]['jed'], s) for m, s in sums.items()))


if __name__ == '__main__':
    main()
