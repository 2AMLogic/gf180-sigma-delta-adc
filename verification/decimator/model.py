"""Bit-exact, cycle-accurate fixed-point model of rtl/decimator.v, for the
32 kS/s chain of DR-0003 (CIC order 4, R = 32; 53-tap FIR decimating by 4).

Adapted from the reference model of 2AMLogic/sky130-sigma-delta-adc
(verification/decimator/model.py at 6185d49a, REUSE.md section 1): same
register-by-register structure, constants and coefficient file updated.

Every register of the RTL has a counterpart here, updated with the same
"all registers take their next value from the old values" semantics, so the
cocotb test can compare dout_valid and dout on every clock. Coefficients are
read from rtl/decimator_coef.v, the file the RTL (and any synthesis run) uses,
and the RTL's parameter defaults are checked against the constants below.

Standard library only.
"""
import math
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
COEF_V = REPO / "rtl" / "decimator_coef.v"
DECIMATOR_V = REPO / "rtl" / "decimator.v"

FS = 4.096e6         # modulator clock (row 2.1)
BW = 8e3             # signal bandwidth (row 2.3)
FOUT = 32e3          # output word rate (rows 2.2, 2.3, 3.2)
CIC_N = 4            # CIC order (row 3.1)
CIC_LOG2R = 5        # CIC ratio R = 32
CIC_R = 1 << CIC_LOG2R
FIR_LOG2D = 2        # FIR decimation 4
FRAME = 1 << (CIC_LOG2R + FIR_LOG2D)   # clocks per output word = 128
CIC_W = CIC_N * CIC_LOG2R + 1          # 21-bit modular CIC registers
N_TAPS = 53
COEF_FRAC = 22       # output shift; the coefficient scale itself is 2**-18
COEF_W = 18          # coefficient width, signed
COEF_SCALE = 18      # coefficients are integers times 2**-COEF_SCALE
OUT_W = 16
MID = 1 << (CIC_N * CIC_LOG2R - 1)     # 2**19: CIC unipolar mid-scale
VALID_EDGE = N_TAPS                    # edge 0-based after reset that registers dout
SR_DEPTH = N_TAPS + ((N_TAPS - 1) >> CIC_LOG2R)
DISCARD_WORDS = 15                     # row 3.7: words 1..15 after each reset
FIRST_RETAINED_EDGE = FRAME * DISCARD_WORDS + VALID_EDGE   # word 16 at edge 1973


def load_coefs(path=COEF_V):
    """Quantized integer coefficients as used by the RTL ROM, in tap order."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    got = {int(k): int(v) for k, v in re.findall(r"\d+'d(\d+):\s*h\s*=\s*(-?\d+);", text)}
    if sorted(got) != list(range(N_TAPS)):
        raise ValueError(f"{path}: expected taps 0..{N_TAPS - 1}, found {sorted(got)}")
    return [got[k] for k in range(N_TAPS)]


def rtl_param(name, path=DECIMATOR_V):
    match = re.search(rf"parameter\s+{name}\s*=\s*(\d+)", pathlib.Path(path).read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{path}: parameter {name} not found")
    return int(match.group(1))


def check_rtl_params(path=DECIMATOR_V):
    """Raise unless rtl/decimator.v's defaults are the constants of this model."""
    for name in ("CIC_LOG2R", "FIR_LOG2D", "N_TAPS", "COEF_W", "COEF_FRAC"):
        if rtl_param(name, path) != globals()[name]:
            raise ValueError(f"{path}: {name}={rtl_param(name, path)} but model.py {name}={globals()[name]}")
    return rtl_param("ACC_W", path)


def acc_bits_needed(coefs):
    """Signed accumulator width that cannot overflow for any CIC output, the
    rounding offset included: |MAC| <= MID * sum|h| and rnd = MAC + 2**(COEF_FRAC-1)."""
    peak = MID * sum(abs(c) for c in coefs)
    return (peak + (1 << (COEF_FRAC - 1))).bit_length() + 1, peak


def mac_bound(coefs):
    """(largest, smallest) realizable MAC, and the same after the rounding add."""
    peak = MID * sum(abs(c) for c in coefs)
    half = 1 << (COEF_FRAC - 1)
    return peak, -peak, peak + half, -peak + half


def encode(acc):
    """Row 2.11 encoder of the RTL: add 2**21, arithmetic shift 22, saturate."""
    r = (acc + (1 << (COEF_FRAC - 1))) >> COEF_FRAC
    return max(-(1 << (OUT_W - 1)), min((1 << (OUT_W - 1)) - 1, r))


def _wrap(v, bits):
    return v & ((1 << bits) - 1)


def _signed(v, bits):
    v = _wrap(v, bits)
    return v - (1 << bits) if v >> (bits - 1) else v


class Decimator:
    """One call to step() is one rising clock edge with rst low."""

    def __init__(self, coefs=None):
        self.h = list(coefs) if coefs is not None else load_coefs()
        self.reset()

    def reset(self):
        """State after a rising edge with rst high (synchronous reset)."""
        self.i = [0] * CIC_N
        self.z = [0] * CIC_N
        self.fc = 0
        self.sr = [0] * SR_DEPTH
        self.acc = 0
        self.dout = 0
        self.valid = 0

    def step(self, din):
        """Advance one clock edge; return (valid, dout) as seen after it."""
        i, z, sr, fc = self.i, self.z, self.sr, self.fc
        n_i = [_wrap(i[0] + (din & 1), CIC_W)] + [_wrap(i[k] + i[k - 1], CIC_W) for k in range(1, CIC_N)]
        n_z, n_sr = list(z), list(sr)
        if fc & (CIC_R - 1) == CIC_R - 1:
            c = i[CIC_N - 1]
            for k in range(CIC_N):
                n_z[k] = c
                c = _wrap(c - z[k], CIC_W)
            n_sr = [_signed(c - MID, CIC_W)] + sr[:-1]
        acc, dout, valid = self.acc, self.dout, 0
        if fc < N_TAPS:
            idx = fc + (fc >> CIC_LOG2R)
            acc = (0 if fc == 0 else acc) + sr[idx] * self.h[fc]
        if fc == N_TAPS:
            dout = encode(self.acc)
            valid = 1
        self.i, self.z, self.sr = n_i, n_z, n_sr
        self.acc, self.dout, self.valid = acc, dout, valid
        self.fc = (fc + 1) & (FRAME - 1)
        return valid, dout

    def run(self, bits):
        """Feed bits; return the list of output words (one per valid strobe)."""
        out = []
        for b in bits:
            v, d = self.step(b)
            if v:
                out.append(d)
        return out


def run_unrounded(bits, coefs=None):
    """Serial register-level schedule, returning (edge, unrounded MAC, strobe)
    per clock; edge is counted from the first with rst low."""
    h = list(coefs) if coefs is not None else load_coefs()
    dec = Decimator(h)
    for edge, bit in enumerate(bits):
        fc, sr = dec.fc, dec.sr
        mac = dec.acc
        if fc < N_TAPS:
            mac = (0 if fc == 0 else dec.acc) + sr[fc + (fc >> CIC_LOG2R)] * h[fc]
        dec.step(bit)
        yield edge, mac, int(fc == N_TAPS)


# ---- response of the quantized chain at the input rate (no simulation) ----

def cic_mag(f):
    x = math.pi * f / FS
    s = math.sin(x)
    if abs(s) < 1e-15:
        return 1.0
    return abs(math.sin(CIC_R * x) / (CIC_R * s)) ** CIC_N


def fir_mag(f, coefs):
    w = 2 * math.pi * f / (FS / CIC_R)
    re_ = sum(c * math.cos(w * n) for n, c in enumerate(coefs))
    im_ = sum(c * math.sin(w * n) for n, c in enumerate(coefs))
    return math.hypot(re_, im_) / (1 << COEF_SCALE)


def chain_mag(f, coefs=None):
    coefs = load_coefs() if coefs is None else coefs
    return cic_mag(f) * fir_mag(f, coefs)
