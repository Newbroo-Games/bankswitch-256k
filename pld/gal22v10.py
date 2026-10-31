"""GAL22V10 / ATF22V10 JEDEC fuse-map reader and writer.

Usage:
    python gal22v10.py decode  file.jed              # print equations, verify checksums
    python gal22v10.py roundtrip file.jed            # decode, re-encode, compare fuse by fuse

It reads Joe Grand's 2004 Pixels Past EF program (reference/a26bs64k.jed) and
writes it back fuse for fuse, so make_jed.py writes this board's programs with it.

Fuse map (standard 22V10, 5828 fuses):
    0..5807   132 rows x 44 columns of AND-array links ('0' = input connected)
              row 0 = async reset term, rows 1..130 = ten OLMCs, each with an
              output-enable term followed by 8/10/12/14/16/16/14/12/10/8 logic
              terms for pins 23,22,21,20,19,18,17,16,15,14; row 131 = sync preset
    5808..5827 S0,S1 per OLMC, pin 23 first.  S1: 1 = combinational, 0 = registered.
              S0: 1 = active-high output, 0 = active-low.
Columns come in true/complement pairs in the order pin 1, fb23, pin 2, fb22,
pin 3, fb21, ..., pin 10, fb14, pin 11, pin 13.
"""
import sys

ROWS, COLS = 132, 44
NFUSES = ROWS * COLS + 20
OLMC_PINS = [23, 22, 21, 20, 19, 18, 17, 16, 15, 14]
OLMC_TERMS = [8, 10, 12, 14, 16, 16, 14, 12, 10, 8]

# column pair index -> signal source (pin number; 'fb' = OLMC feedback / input on that pin)
COLUMN_SOURCES = [1, 23, 2, 22, 3, 21, 4, 20, 5, 19, 6, 18, 7, 17, 8, 16, 9, 15, 10, 14, 11, 13]

# Pin names for this board (make_jed.py sets the same ones).
PIN_NAMES = {1: 'CLK', 2: 'A10', 3: 'A0', 4: 'A1', 5: 'A2', 6: 'A3', 7: 'A4', 8: 'A5',
             9: 'A6', 10: 'A7', 11: 'A8', 13: 'A9', 19: 'A11', 23: 'A12',
             14: 'O15', 15: 'O14', 16: 'O13', 17: 'O16', 18: 'O17', 20: 'O12',
             21: 'CE', 22: 'CLK_OUT'}


def olmc_rows():
    """Yield (pin, oe_row, first_logic_row, nterms)."""
    row = 1
    for pin, n in zip(OLMC_PINS, OLMC_TERMS):
        yield pin, row, row + 1, n
        row += 1 + n
    assert row == 131


# ---------------------------------------------------------------- JEDEC I/O

def parse_jed(text):
    stx = text.index('\x02')
    etx = text.index('\x03', stx)
    body = text[stx + 1:etx]
    fields = [f.strip() for f in body.split('*') if f.strip()]
    default = 0
    fuses = None
    nfuses = None
    fuse_checksum = None
    for f in fields:
        if f.startswith('QF'):
            nfuses = int(f[2:])
            fuses = [default] * nfuses
        elif f.startswith('F') and f[1:].isdigit():
            default = int(f[1:])
            if fuses is not None:
                fuses = [default] * nfuses
        elif f.startswith('L'):
            addr_str, bits = f[1:].split(None, 1)
            addr = int(addr_str)
            bits = ''.join(bits.split())
            for i, b in enumerate(bits):
                fuses[addr + i] = int(b)
        elif f.startswith('C') and len(f) == 5:
            fuse_checksum = int(f[1:], 16)
    # transmission checksum: 16-bit sum of every byte from STX to ETX inclusive
    tx_sum = sum(ord(c) for c in text[stx:etx + 1]) & 0xFFFF
    tx_stated = int(text[etx + 1:etx + 5], 16)
    return fuses, fuse_checksum, tx_sum, tx_stated


def fuse_checksum(fuses):
    total = 0
    for i in range(0, len(fuses), 8):
        byte = 0
        for j, b in enumerate(fuses[i:i + 8]):
            byte |= b << j
        total += byte
    return total & 0xFFFF


def write_jed(fuses, header_lines, notes=()):
    out = []
    out.append('\x02')
    for h in header_lines:
        out.append(h)
    for n in notes:
        out.append('N ' + n + '*')
    out.append('QP24*')
    out.append('QF%d*' % len(fuses))
    out.append('G0*')
    out.append('F0*')
    for addr in range(0, len(fuses), 32):
        chunk = fuses[addr:addr + 32]
        if any(chunk):
            out.append('L%05d %s*' % (addr, ''.join(str(b) for b in chunk)))
    out.append('C%04X*' % fuse_checksum(fuses))
    body = '\n'.join(out) + '\n\x03'
    tx = sum(ord(c) for c in body) & 0xFFFF
    return body + '%04X\n' % tx


# ---------------------------------------------------------------- decode

def decode_row(fuses, row):
    """Return None if the term is always false, [] if always true, else a
    list of (pin, is_true) literals."""
    base = row * COLS
    lits = []
    for pair, src in enumerate(COLUMN_SOURCES):
        t = fuses[base + 2 * pair]
        c = fuses[base + 2 * pair + 1]
        if t == 0 and c == 0:
            return None          # input AND its complement: always false
        if t == 0:
            lits.append((src, True))
        elif c == 0:
            lits.append((src, False))
    return lits


def lit_str(pin, is_true):
    name = PIN_NAMES.get(pin, 'P%d' % pin)
    return name if is_true else '!' + name


def decode(fuses):
    result = {}
    ar = decode_row(fuses, 0)
    sp = decode_row(fuses, 131)
    result['AR'] = ar
    result['SP'] = sp
    for i, (pin, oe_row, first, n) in enumerate(olmc_rows()):
        s0 = fuses[5808 + 2 * i]
        s1 = fuses[5808 + 2 * i + 1]
        oe = decode_row(fuses, oe_row)
        terms = [decode_row(fuses, r) for r in range(first, first + n)]
        terms = [t for t in terms if t is not None]
        result[pin] = dict(s0=s0, s1=s1, oe=oe, terms=terms)
    return result


def term_str(t):
    if t is None:
        return "'b'0"
    if not t:
        return "'b'1"
    return ' & '.join(lit_str(p, v) for p, v in t)


def print_decoded(d):
    print('AR =', term_str(d['AR']))
    print('SP =', term_str(d['SP']))
    for pin in OLMC_PINS:
        o = d[pin]
        kind = 'combinational' if o['s1'] else 'registered'
        pol = 'active-high' if o['s0'] else 'active-low'
        name = PIN_NAMES.get(pin, 'P%d' % pin)
        print('pin %2d %-8s %s, %s, OE = %s, %d term(s)' %
              (pin, name, kind, pol, term_str(o['oe']), len(o['terms'])))
        if not o['terms']:
            print('    (no terms: output constant low before polarity)')
        for t in o['terms']:
            print('    ' + term_str(t))


# ---------------------------------------------------------------- encode

def encode_row(fuses, row, lits):
    """lits: None = always false, [] = always true, else list of (pin, is_true)."""
    base = row * COLS
    if lits is None:
        for c in range(COLS):
            fuses[base + c] = 0
        return
    for c in range(COLS):
        fuses[base + c] = 1
    for pin, is_true in lits:
        pair = COLUMN_SOURCES.index(pin)
        fuses[base + 2 * pair + (0 if is_true else 1)] = 0


def encode(d):
    fuses = [0] * NFUSES
    encode_row(fuses, 0, d['AR'])
    encode_row(fuses, 131, d['SP'])
    for i, (pin, oe_row, first, n) in enumerate(olmc_rows()):
        o = d[pin]
        fuses[5808 + 2 * i] = o['s0']
        fuses[5808 + 2 * i + 1] = o['s1']
        encode_row(fuses, oe_row, o['oe'])
        terms = o['terms']
        assert len(terms) <= n, 'pin %d: %d terms, only %d available' % (pin, len(terms), n)
        for k in range(n):
            encode_row(fuses, first + k, terms[k] if k < len(terms) else None)
    return fuses


# ---------------------------------------------------------------- commands

def cmd_decode(path):
    text = open(path, encoding='latin-1', newline='').read()
    fuses, stated, tx_sum, tx_stated = parse_jed(text)
    calc = fuse_checksum(fuses)
    print('%s: %d fuses, fuse checksum %04X (stated %04X) %s, transmission %04X (stated %04X) %s'
          % (path, len(fuses), calc, stated, 'OK' if calc == stated else 'MISMATCH',
             tx_sum, tx_stated, 'OK' if tx_sum == tx_stated else 'MISMATCH'))
    d = decode(fuses)
    print_decoded(d)
    return fuses, d


def cmd_roundtrip(path):
    fuses, d = cmd_decode(path)
    again = encode(d)
    diff = [i for i in range(NFUSES) if fuses[i] != again[i]]
    print('round trip: %d fuse(s) differ' % len(diff), diff[:20])
    return len(diff) == 0


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'decode':
        cmd_decode(sys.argv[2])
    elif cmd == 'roundtrip':
        sys.exit(0 if cmd_roundtrip(sys.argv[2]) else 1)
    else:
        print(__doc__)
