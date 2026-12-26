"""Negative control for the stream comparison, run by run_tests.py with ACC_W = 32.

With a 32-bit accumulator the full-scale MAC 2^19 * sum|taps| = 2^37 wraps on an
all-ones stream. The cycle-by-cycle comparison with the bit-exact model must
raise Mismatch; this module passes only when it does.
"""
import pathlib
import sys

import cocotb

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import model as m  # noqa: E402
from test_decimator import Bench, Mismatch  # noqa: E402


@cocotb.test()
async def wrapped_accumulator_is_caught(dut):
    assert int(dut.ACC_W.value) == 32, int(dut.ACC_W.value)
    b = Bench(dut)
    await b.start()
    try:
        await b.feed([1] * (m.FRAME * 20))
    except Mismatch as exc:
        dut._log.info(f"ACC_W = 32: the comparison caught the wrap: {exc}")
    else:
        raise AssertionError("ACC_W = 32 did not wrap on an all-ones stream, or the comparison missed it")
