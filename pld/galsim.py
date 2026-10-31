"""Evaluate a GAL22V10 / ATF22V10 straight from its JEDEC fuse map.

This does not look at equations: it walks the AND array fuse by fuse, so it
checks the file that goes into the programmer, not the intentions behind it.

Semantics (the same as gal22v10.py, which round-trips the 2004 Pixels
Past JEDEC fuse for fuse):
  - a product term is the AND of every connected column ('0' fuse = connected);
    both columns of a pair connected = always false; no column connected = true
  - S1 = 1: combinational, the pin is OR(terms) (S0 = 1) or its inverse (S0 = 0),
    driven only while the output-enable term is true; the feedback column reads
    the PIN (so an I/O pin with OE false is an input)
  - S1 = 0: registered, D = OR(terms), the pin is Q (S0 = 1) or /Q (S0 = 0),
    loaded on the rising edge of pin 1
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gal22v10 as G   # noqa: E402

DEDICATED = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13]


class Gal:
    def __init__(self, fuses):
        self.fuses = fuses
        self.olmc = {}
        for i, (pin, oe_row, first, n) in enumerate(G.olmc_rows()):
            self.olmc[pin] = dict(s0=fuses[5808 + 2 * i], s1=fuses[5808 + 2 * i + 1],
                                  oe=self._row(oe_row),
                                  terms=[t for t in (self._row(r) for r in range(first, first + n))
                                         if t is not None])
        self.ar = self._row(0)
        self.sp = self._row(131)
        # a registered OLMC's feedback is the register, not the pin: refuse to
        # guess its polarity if any term actually uses it
        for pin, o in self.olmc.items():
            if o['s1'] == 0:
                for other in self.olmc.values():
                    for t in other['terms'] + ([other['oe']] if other['oe'] else []):
                        assert all(p != pin for p, _ in t), \
                            'a term uses the feedback of registered pin %d' % pin
        self.q = {pin: 0 for pin, o in self.olmc.items() if o['s1'] == 0}
        self.clk = 0

    def _row(self, row):
        """None = never, [] = always, else [(source pin, is_true)]."""
        return G.decode_row(self.fuses, row)

    @staticmethod
    def _term(t, val):
        if t is None:
            return 0
        for pin, is_true in t:
            if val[pin] != (1 if is_true else 0):
                return 0
        return 1

    def _values(self, inputs):
        """Levels of every column source for the given external inputs."""
        val = {p: inputs.get(p, 0) for p in DEDICATED}
        # combinational I/O pins used as inputs read the pin; outputs read themselves
        for pin, o in self.olmc.items():
            if o['s1'] == 1:
                val[pin] = inputs.get(pin, 0)       # provisional, fixed below for driven pins
            else:
                val[pin] = self.q[pin]
        # driven combinational outputs: settle (no term here uses them, but be general)
        for _ in range(3):
            for pin, o in self.olmc.items():
                if o['s1'] == 1 and self._term(o['oe'], val):
                    s = max((self._term(t, val) for t in o['terms']), default=0)
                    val[pin] = s if o['s0'] else 1 - s
        return val

    def outputs(self, inputs):
        """Pin levels of every driven output (None = not driven) for these inputs."""
        val = self._values(inputs)
        out = {}
        for pin, o in self.olmc.items():
            if not self._term(o['oe'], val):
                out[pin] = None
            elif o['s1'] == 1:
                out[pin] = val[pin]
            else:
                out[pin] = self.q[pin] if o['s0'] else 1 - self.q[pin]
        return out

    def d_inputs(self, inputs):
        """What each register would load on a clock edge now."""
        val = self._values(inputs)
        return {pin: max((self._term(t, val) for t in self.olmc[pin]['terms']), default=0)
                for pin in self.q}

    def clock(self, inputs, level):
        """Drive pin 1; registers load on a rising edge."""
        if level and not self.clk:
            d = self.d_inputs(inputs)
            self.q.update(d)
        self.clk = level
        val = self._values(inputs)
        if self._term(self.ar, val):
            for p in self.q:
                self.q[p] = 0
        if self._term(self.sp, val):
            for p in self.q:
                self.q[p] = 1


def load(path):
    text = open(path, encoding='latin-1', newline='').read()
    fuses, stated, tx_sum, tx_stated = G.parse_jed(text)
    assert G.fuse_checksum(fuses) == stated, 'fuse checksum mismatch'
    assert tx_sum == tx_stated, 'transmission checksum mismatch'
    return fuses
