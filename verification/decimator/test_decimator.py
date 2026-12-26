"""cocotb + Icarus tests for rtl/decimator.v against the bit-exact model.

Every test drives the DUT through Bench, which compares (dout_valid, dout) with
model.py on every clock edge, so output values, strobe timing, latency, reset
and saturation are all pinned at once. Edge numbering follows DR-0003 D5: edge 0
is the first rising edge with rst low, and word j (zero-based; word 16 of the
spec is j = 15) is strobed at edge 128*j + 53.

Evidence label: simulated RTL (cocotb + Icarus), no timing.
"""
import math
import pathlib
import sys
from fractions import Fraction

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

HERE = pathlib.Path(__file__).resolve().parent
for p in (HERE, HERE.parents[1] / "sim" / "behavioral", HERE.parents[1] / "sim" / "analysis"):
    sys.path.insert(0, str(p))

import decimator_selection as ds  # noqa: E402
import folded  # noqa: E402
import modulator_check  # noqa: E402
import model as m  # noqa: E402

CLOCK_NS = 1e9 / m.FS        # 244.140625 ns (row 2.1)
BENCH_CLOCK_NS = 244.140     # nearest period with an integer, even number of 1 ps ticks (the RTL's precision)
ONE_LSB = 1 << m.COEF_FRAC  # accumulator weight of one output LSB
TAPS = m.load_coefs()
MAX_MAC, MIN_MAC, MAX_RND, MIN_RND = m.mac_bound(TAPS)
class Mismatch(AssertionError):
    pass


def lfsr_bits(n, seed=1):
    """Deterministic mixed stream: the MSB of a 16-bit maximal LFSR (taps 16, 14, 13, 11)."""
    state = seed & 0xFFFF or 1
    out = []
    for _ in range(n):
        bit = (state >> 15) & 1
        fb = bit ^ ((state >> 13) & 1) ^ ((state >> 12) & 1) ^ ((state >> 10) & 1)
        state = ((state << 1) & 0xFFFF) | fb
        out.append(bit)
    return out


def pattern_bits(pattern, n):
    return [pattern[i % len(pattern)] for i in range(n)]


def modulator_bits(amp, freq_hz, n, coef=None):
    """Ideal second-order single-bit loop of this repository (modulator_check
    convention) from zero state, as the 0/1 stream of row 3.6: din = 1 is y = +1."""
    u = [amp * math.sin(2 * math.pi * freq_hz * i / m.FS) for i in range(n)]
    y, *_ = modulator_check.loop(u, coef or modulator_check.COEF)
    return [1 if v > 0 else 0 for v in y]


def model_strobes(bits):
    """(edge, word) of every strobe of an independent model run."""
    d = m.Decimator()
    out = []
    for edge, bit in enumerate(bits):
        v, w = d.step(bit)
        if v:
            out.append((edge, w))
    return out


def compare_strobes(rtl, ref):
    """Stream comparison of (edge, word) strobes; returns the list of differences."""
    diffs = []
    for i in range(max(len(rtl), len(ref))):
        a = rtl[i] if i < len(rtl) else None
        b = ref[i] if i < len(ref) else None
        if a != b:
            diffs.append((i, a, b))
    return diffs


def strobe_edges(n):
    return [m.VALID_EDGE + m.FRAME * j for j in range(n)]


class Bench:
    def __init__(self, dut):
        self.dut = dut
        self.model = m.Decimator()
        self.edges = 0        # clock edges since reset release; edge 0 is the first with rst low
        self.strobes = []     # (edge, word, unrounded MAC read back from the DUT) per dout_valid
        self.mismatches = []  # (edge, rtl (valid, word), model (valid, word))
        self.expect_mismatch = False

    async def start(self):
        cocotb.start_soon(Clock(self.dut.clk, BENCH_CLOCK_NS, unit="ns").start())
        self.dut.din.value = 0
        await self.reset(cycles=3)

    async def reset(self, cycles=2):
        """Synchronous reset held for `cycles` edges; edge numbering restarts afterwards."""
        self.dut.rst.value = 1
        for _ in range(cycles):
            await RisingEdge(self.dut.clk)
        await Timer(1, unit="ns")
        self.dut.rst.value = 0
        self.model.reset()
        self.edges = 0
        self.strobes = []
        self.check("reset")

    def read(self):
        return int(self.dut.dout_valid.value), self.dut.dout.value.to_signed()

    def check(self, what):
        rtl, ref = self.read(), (self.model.valid, self.model.dout)
        if rtl != ref:
            self.mismatches.append((self.edges, rtl, ref))
            if not self.expect_mismatch:
                raise Mismatch(f"{what}: edge {self.edges}: rtl valid={rtl[0]} dout={rtl[1]}, "
                               f"model valid={ref[0]} dout={ref[1]}")

    async def clock(self, bit, acc=None):
        """One rising edge with rst low. `acc` deposits an unrounded MAC in the
        accumulator just before the edge that registers dout (pre-edge fc == N_TAPS)."""
        self.dut.din.value = bit
        if acc is not None:
            self.dut.acc.value = acc
        await RisingEdge(self.dut.clk)
        await Timer(1, unit="ns")
        if acc is not None:
            self.model.acc = acc
        self.model.step(bit)
        self.check("clock")
        if int(self.dut.dout_valid.value):
            self.strobes.append((self.edges, self.dut.dout.value.to_signed(), self.dut.acc.value.to_signed()))
        self.edges += 1

    async def feed(self, bits):
        for b in bits:
            await self.clock(b)

    async def run_to_edge(self, bits, edge):
        while self.edges < edge:
            await self.clock(bits[self.edges % len(bits)])

    def words(self):
        return [w for _, w, _ in self.strobes]


@cocotb.test()
async def mixed_stream_matches_model_every_clock(dut):
    """Deterministic mixed input: an LFSR stream and 1/4 and 3/4 density patterns."""
    b = Bench(dut)
    await b.start()
    words = 40
    bits = lfsr_bits(m.FRAME * words + 17, seed=0xACE1)
    await b.feed(bits)
    assert len(b.strobes) == words, len(b.strobes)
    assert [e for e, _, _ in b.strobes] == strobe_edges(words)
    assert compare_strobes([(e, w) for e, w, _ in b.strobes], model_strobes(bits)) == []
    for pattern in ((1, 0, 0, 0, 0, 0, 0, 0), (0, 1, 1, 1, 1, 1, 1, 1)):
        await b.feed(pattern_bits(pattern, m.FRAME * 8))
    dut._log.info(f"{b.edges} clocks compared on every edge; {len(b.strobes)} strobes")


@cocotb.test()
async def periodic_orbit_phase_matches_reset_alignment(dut):
    """Row 3.5 phase convention on an orbit entered at a nonzero edge: one settled
    period of unrounded RTL MACs equals folded.py's reset-aligned schedule."""
    orbit, start, period = ds.periodic_orbit(Fraction(-65, 116), ds.exact_coef(modulator_check.COEF), 16 * 116)
    assert (start, period) == (9, 1392), (start, period)
    aligned = folded.align_to_reset(orbit, start)
    words = period // math.gcd(period, m.FRAME)
    settled = 16
    b = Bench(dut)
    await b.start()
    await b.run_to_edge([1 if v > 0 else 0 for v in aligned], strobe_edges(settled + words)[-1] + 1)
    rtl = [acc for _, _, acc in b.strobes[settled:]]

    def predicted(x):
        y = folded.direct_decimate(x, TAPS)  # full scale 1; MAC full scale is MID * 2**COEF_SCALE
        return [round(float(y[j % words]) * m.MID * (1 << m.COEF_SCALE)) for j in range(settled, settled + words)]

    assert len(rtl) == words == 87, (len(rtl), words)
    assert rtl == predicted(aligned), "reset-aligned orbit differs from the RTL"
    assert rtl != predicted(orbit), "the check cannot tell the alignment apart"


@cocotb.test()
async def dc_step_saturates_without_wrap(dut):
    """All ones then all zeros: +32767 then -32768; the step's overshoot is clipped
    identically in RTL and model; nothing wraps."""
    b = Bench(dut)
    await b.start()
    await b.feed([1] * (m.FRAME * 20))
    hi = b.words()
    assert hi[-1] == 32767, hi[-1]
    assert all(v > 0 for v in hi[m.DISCARD_WORDS:]), "a settled all-ones word is not positive"
    await b.feed([0] * (m.FRAME * 20))
    lo = b.words()[len(hi):]
    assert lo[-1] == -32768, lo[-1]
    assert all(v < 0 for v in lo[m.DISCARD_WORDS:]), "a settled all-zeros word is not negative"
    # once the output has reached a rail it never flips sign: a wrap would read as the opposite rail
    assert all(v > 0 for v in hi[hi.index(32767):]) and all(v < 0 for v in lo[lo.index(-32768):]), "a rail wrapped"
    dut._log.info(f"all ones: {len(hi)} words, max {max(hi)}, settled +32767; "
                  f"all zeros: {len(lo)} words, min {min(lo)}, settled -32768")


@cocotb.test()
async def periodic_patterns_give_the_dc_codes(dut):
    """din = 1 is +1 and din = 0 is -1: a pattern of density d settles, once the
    start-up words are gone, to code round((2d - 1) * 32768) exactly."""
    b = Bench(dut)
    await b.start()
    nine = (1, 0) * 4 + (1, 1, 1, 1, 1, 0, 0, 0)
    cases = (((1, 0), 0), ((1, 0, 0, 0, 0, 0, 0, 0), -24576), ((1, 0, 0, 0), -16384), ((1, 0, 1, 0, 1, 0, 0, 0), -8192),
             ((1, 1, 1, 0), 16384), ((1, 1, 1, 1, 1, 1, 1, 0), 24576), (nine, 4096), (tuple(1 - v for v in nine), -4096))
    for pattern, code in cases:
        await b.feed(pattern_bits(pattern, m.FRAME * 24))
        words = b.words()[-24:]
        assert words[-1] == code, (pattern, words[-1], code)
        assert all(w == code for w in words[m.DISCARD_WORDS:]), (pattern, words)
        dut._log.info(f"pattern {''.join(map(str, pattern))} (density {sum(pattern)}/{len(pattern)}): "
                      f"settled code {code}")


@cocotb.test()
async def strobe_schedule_reset_and_first_retained_word(dut):
    """Rows 3.2 and 3.7: reset clears dout and dout_valid; the first strobe is at
    edge 53 and the rest every 128 clocks; word 16 at edge 1973 is the first to retain."""
    b = Bench(dut)
    await b.start()
    assert b.read() == (0, 0), b.read()
    await b.feed(lfsr_bits(m.FRAME * 20 + 53, seed=7))
    edges = [e for e, _, _ in b.strobes]
    assert edges == strobe_edges(20), edges[:4]
    assert b.strobes[15][0] == m.FIRST_RETAINED_EDGE == 1973, b.strobes[15]
    base = lfsr_bits(m.FRAME * 20, seed=3)
    flipped = list(base)
    flipped[0] ^= 1
    runs = []
    for bits in (base, flipped):
        await b.reset(cycles=2)
        await b.feed(bits)
        runs.append(list(b.strobes))
    macs = [[mac for _, _, mac in run] for run in runs]
    words = [[w for _, w, _ in run] for run in runs]
    assert macs[0][0] == macs[1][0] == words[0][0] == words[1][0] == 0
    assert all(a != c for a, c in zip(macs[0][1:m.DISCARD_WORDS], macs[1][1:m.DISCARD_WORDS])), \
        "every discarded word's MAC must change"
    assert words[0][1:m.DISCARD_WORDS] != words[1][1:m.DISCARD_WORDS], "no discarded word changed"
    assert words[0][m.DISCARD_WORDS:] == words[1][m.DISCARD_WORDS:] and \
        macs[0][m.DISCARD_WORDS:] == macs[1][m.DISCARD_WORDS:], "a retained word changed"
    dut._log.info(f"first strobe edge {edges[0]}, then every {m.FRAME} clocks; word 16 at edge "
                  f"{b.strobes[15][0]}; an edge-0 decision changes words 2..15 and no later word")


@cocotb.test()
async def second_reset_during_active_operation(dut):
    """A second reset at several frame phases while words are flowing (during the
    MAC, at the comb strobe, just before the output strobe, in the idle tail)
    clears every register, suppresses the strobe, and restarts the schedule."""
    bits = lfsr_bits(m.FRAME * 30 + 200, seed=11)
    b = Bench(dut)
    await b.start()
    regs = ("i1", "i2", "i3", "i4", "z1", "z2", "z3", "z4", "acc")
    for phase, held in ((10, 2), (31, 2), (52, 4), (100, 3)):
        await b.feed(bits[:m.FRAME * 7 + 23])
        assert len(b.strobes) == 7
        await b.run_to_edge(bits, m.FRAME * 9 + phase)   # the next edge has pre-edge fc == phase
        await b.reset(cycles=held)
        assert b.read() == (0, 0)
        assert int(dut.fc.value) == 0 and all(int(v.value) == 0 for v in dut.sr)
        assert all(int(getattr(dut, n).value) == 0 for n in regs)
        rest = bits[m.FRAME * 9 + phase + held:]
        await b.feed(rest)
        fresh = m.Decimator().run(rest)
        assert [e for e, _, _ in b.strobes] == strobe_edges(len(fresh))
        assert b.words() == fresh, "words after the second reset differ from a fresh run"
        dut._log.info(f"reset at frame phase {phase} held {held} cycles: every register cleared, "
                      f"strobe suppressed, {len(fresh)} words equal a fresh run")
        await b.reset(cycles=2)


@cocotb.test()
async def encoder_rounding_ties_and_saturation(dut):
    """Rows 2.11 and 3.8 at the implemented encoder: exact values are deposited in
    the accumulator on the edge that registers dout. Round half up (ties toward
    +inf), saturate at the rails, and no overflow or wrap over the full MAC range."""
    b = Bench(dut)
    await b.start()
    half = ONE_LSB // 2
    cases = [
        ("+0.125", 4096 * ONE_LSB, 4096), ("-0.125", -4096 * ONE_LSB, -4096),
        ("+4096.5 LSB, half-LSB tie", 4096 * ONE_LSB + half, 4097),
        ("-4096.5 LSB, half-LSB tie", -4096 * ONE_LSB - half, -4096),
        ("-4095.5 LSB, half-LSB tie", -4095 * ONE_LSB - half, -4095),
        ("+0.5 LSB, half-LSB tie", half, 1), ("-0.5 LSB, half-LSB tie", -half, 0),
        ("+1.5 LSB, half-LSB tie", ONE_LSB + half, 2), ("-1.5 LSB, half-LSB tie", -ONE_LSB - half, -1),
        ("+32767.5 LSB, ties to 32768 then saturates", 32767 * ONE_LSB + half, 32767),
        ("-32768.5 LSB, ties to -32768", -32768 * ONE_LSB - half, -32768),
        ("+1.0", 32768 * ONE_LSB, 32767), ("-1.0", -32768 * ONE_LSB, -32768),
        ("largest MAC, 2^19 * sum|taps|", MAX_MAC, 32767), ("smallest MAC", MIN_MAC, -32768),
        ("largest MAC plus one rounding offset (beyond any realizable MAC)", MAX_RND, 32767),
        ("smallest MAC plus one rounding offset", MIN_RND, -32768),
        ("zero", 0, 0),
    ]
    for name, acc, code in cases:
        assert m.encode(acc) == code, (name, m.encode(acc), code)
        while b.model.fc != m.N_TAPS:
            await b.clock(b.edges & 1)
        await b.clock(b.edges & 1, acc=acc)
        edge, word, mac = b.strobes[-1]
        assert (edge, word, mac) == (m.VALID_EDGE + m.FRAME * (len(b.strobes) - 1), code, acc), (name, b.strobes[-1])
        dut._log.info(f"{name}: acc {acc} -> {word}")
    needed, peak = m.acc_bits_needed(TAPS)
    assert needed <= m.check_rtl_params(), (needed, m.check_rtl_params())
    dut._log.info(f"accumulator: |MAC| <= {peak}, after the rounding add [{MIN_RND}, {MAX_RND}] against "
                  f"signed {m.check_rtl_params()}-bit range +-{2 ** 38}; {needed} bits needed, "
                  f"ACC_W = {m.check_rtl_params()}")


@cocotb.test()
async def stream_comparison_detects_errors(dut):
    """Negative controls: the comparison must flag a changed word, a word wrapped
    past full scale, a wrong, missing or moved strobe, and a changed accumulator."""
    bits = lfsr_bits(m.FRAME * 6 + 7, seed=5)
    b = Bench(dut)
    await b.start()
    await b.feed(bits)
    assert not b.mismatches
    clean = [(e, w) for e, w, _ in b.strobes]
    ref = model_strobes(bits)
    assert compare_strobes(clean, ref) == []

    def wrap(w):
        return -32768 if w >= 0 else 32767
    for label, mutate in (
            ("one word changed by one LSB", lambda s: s[:3] + [(s[3][0], s[3][1] + 1)] + s[4:]),
            ("one word wrapped past full scale", lambda s: s[:3] + [(s[3][0], wrap(s[3][1]))] + s[4:]),
            ("one strobe missing", lambda s: s[:2] + s[3:]),
            ("one extra strobe", lambda s: s[:3] + [(s[3][0] - 1, 0)] + s[3:]),
            ("one strobe moved by a clock", lambda s: s[:3] + [(s[3][0] + 1, s[3][1])] + s[4:]),
            ("last strobe missing", lambda s: s[:-1])):
        assert compare_strobes(mutate(clean), ref), label
    await b.reset(cycles=2)
    b.expect_mismatch = True
    await b.run_to_edge(bits, m.VALID_EDGE)       # the edge of the first strobe
    await b.clock(bits[b.edges % len(bits)])
    good = b.read()
    b.mismatches.clear()
    dut.dout.value = (good[1] + 1) & 0xFFFF           # a word changed after its strobe
    await b.clock(bits[b.edges % len(bits)])
    changed = ((good[1] + 1 + 32768) % 65536) - 32768
    assert b.mismatches[-1][0] == m.VALID_EDGE + 1 and b.mismatches[-1][1] == (0, changed), b.mismatches
    dut.dout.value = good[1] & 0xFFFF
    await b.clock(bits[b.edges % len(bits)])
    n = len(b.mismatches)
    dut.dout_valid.value = 1                         # a strobe on a non-strobe edge, read before the next edge clears it
    await Timer(1, unit="ns")                       # cocotb applies the deposit when the coroutine yields
    b.check("injected strobe")
    assert len(b.mismatches) == n + 1 and b.mismatches[-1][1][0] == 1 and b.mismatches[-1][2][0] == 0, b.mismatches
    dut.dout_valid.value = 0
    while b.model.fc != m.N_TAPS:
        await b.clock(bits[b.edges % len(bits)])
    n = len(b.mismatches)
    dut.acc.value = b.model.acc + (1 << m.COEF_FRAC)   # DUT accumulator off by one LSB; the model keeps the true MAC
    await b.clock(bits[b.edges % len(bits)])
    assert len(b.mismatches) == n + 1 and b.mismatches[-1][1][1] != b.mismatches[-1][2][1], b.mismatches
    flagged = [d[0] for d in b.mismatches]
    b.expect_mismatch = False
    b.mismatches.clear()
    await b.reset(cycles=2)                   # the comparison is strict again and the DUT is back in reset
    assert not b.mismatches
    dut._log.info(f"6 stream mutations and 3 DUT deposits (changed word, strobe on a non-strobe edge, accumulator off "
                  f"by one LSB at the strobe) flagged at edges {flagged}")


@cocotb.test()
async def tone_gain_matches_analytic_response(dut):
    """The RTL output tone equals the analytic response of the implemented integer
    chain at 1 kHz and at 7.5 kHz, near the 8 kHz passband edge."""
    amp = 0.5
    n_out, settle = 512, 16
    for k in (16, 120):
        f0 = k * m.FOUT / n_out
        bits = modulator_bits(amp, f0, m.FRAME * (n_out + settle))
        b = Bench(dut)
        await b.start()
        await b.feed(bits)
        y = b.words()[settle:settle + n_out]
        assert len(y) == n_out
        re_ = sum(v * math.cos(2 * math.pi * k * n / n_out) for n, v in enumerate(y))
        im_ = sum(v * math.sin(2 * math.pi * k * n / n_out) for n, v in enumerate(y))
        got = 2 * math.hypot(re_, im_) / n_out / (amp * 32768)
        want = m.chain_mag(f0)
        dut._log.info(f"tone {f0 / 1e3:g} kHz: rtl gain {20 * math.log10(got):+.4f} dB, "
                      f"analytic {20 * math.log10(want):+.4f} dB")
        assert abs(20 * math.log10(got / want)) < 0.02, (f0, got, want)
