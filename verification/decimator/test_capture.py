"""Row 2.4 spectral capture from the RTL, through tb_capture.v (cocotb + Icarus).

A coherent 1 kHz, -3 dBFS ideal-loop bitstream (capture_stim.py) is replayed
into the unmodified rtl/decimator.v; every strobe and word is compared with the
bit-exact model and the behavioral vectorized model, and the retained words are
graded by the DR-0001 section 4 estimator (four-term Blackman-Harris window,
DC bins 0-4 and tone bins k0 +/- 4 excluded, residual through 8 kHz inclusive).

DECIMATOR_CAPTURE_WORDS sets the retained words (power of two, >= 512): 2048 is
the short record of DR-0001 section 4 and the CI default; 131072 is the full
2^17-word capture. DECIMATOR_CAPTURE_OUT, if set, receives pcm_<words>.npy/.json.
Quantization-only evidence of the digital chain: never converter SNDR.
Evidence label: simulated RTL (cocotb + Icarus), no timing.
"""
import json
import math
import os
import pathlib
import sys
import time

import cocotb
from cocotb.triggers import First, RisingEdge, Timer

HERE = pathlib.Path(__file__).resolve().parent
for p in (HERE, HERE.parents[1] / "sim" / "behavioral", HERE.parents[1] / "sim" / "analysis"):
    sys.path.insert(0, str(p))

import capture_stim as cs  # noqa: E402
import decimator_selection as ds  # noqa: E402
import model as m  # noqa: E402
from test_decimator import BENCH_CLOCK_NS, compare_strobes  # noqa: E402


def signed16(v):
    return v - 65536 if v & 0x8000 else v


@cocotb.test()
async def spectral_capture_minus3dbfs_1khz(dut):
    import numpy as np
    import spectrum
    words = int(os.environ["DECIMATOR_CAPTURE_WORDS"])
    assert words >= 512 and words & (words - 1) == 0, words
    clocks = cs.capture_clocks(words)
    files = cs.paths(words)
    bits = cs.read_hex(files["bits"], 1)
    assert len(bits) == clocks and all(b in (0, 1) for b in bits), len(bits)
    dut.rst.value = 1
    dut.start.value = 0
    await Timer(1, unit="us")
    dut.rst.value = 0
    dut.start.value = 1                       # the next rising edge is DUT edge 0
    t0 = time.perf_counter()
    await First(RisingEdge(dut.done), Timer(math.ceil(clocks * BENCH_CLOCK_NS * 1.02), unit="ns"))
    elapsed = time.perf_counter() - t0
    assert int(dut.done.value) == 1, "capture did not finish"
    rtl_words = cs.read_hex(files["words"])
    rtl_edges = cs.read_hex(files["edges"])
    ref = list(m.Decimator().iter_strobes(bits))
    assert len(ref) == words + m.DISCARD_WORDS, len(ref)
    assert all(v is None for v in rtl_words[len(ref):]), "the DUT produced more strobes than the model"
    rtl = list(zip(rtl_edges[:len(ref)], (signed16(w) for w in rtl_words[:len(ref)])))
    diffs = compare_strobes(rtl, ref)
    assert diffs == [], f"RTL strobes differ from the bit-exact model: {diffs[:3]}"
    out = [w for _, w in rtl]
    # the vectorized model also forms a word from the final, incomplete frame; only strobed words count
    assert out == ds.decimate(bits).tolist()[:len(ref)], "capture differs from the behavioral vectorized model"
    pcm = np.asarray(out[m.DISCARD_WORDS:], dtype=np.int16)
    assert pcm.shape == (words,)
    metrics = spectrum.analyze(pcm / 32768, fs_hz=m.FOUT, f_tone_hz=cs.TONE_HZ)
    summary = {"words": words, "discarded": m.DISCARD_WORDS, "clocks": clocks, "strobe_edges": [e for e, _ in rtl[:1]] + [e for e, _ in rtl[-1:]],
               "amplitude": cs.AMP, "amplitude_dbfs": -3.0, "tone_hz": cs.TONE_HZ,
               "sndr_db": metrics["sndr_db"], "enob_bits": (metrics["sndr_db"] - 1.76) / 6.02,
               "sfdr_db": metrics["sfdr_db"], "spur_hz": metrics["spur_hz"],
               "signal_power": metrics["signal_power"], "residual_power": metrics["residual_power"],
               "tone_amplitude": math.sqrt(2 * metrics["signal_power"]), "sim_seconds": elapsed}
    dut._log.info(f"capture: {clocks} clocks in {elapsed:.1f} s of wall time; {words} retained words after "
                  f"{m.DISCARD_WORDS} discarded, first strobe edge {rtl[0][0]}, last {rtl[-1][0]}; every strobe and word "
                  f"equals the bit-exact model; stimulus ideal second-order loop, -3 dBFS, coherent 1 kHz, no thermal noise; "
                  f"tone amplitude {summary['tone_amplitude']:.6f} ({20 * math.log10(summary['tone_amplitude']):+.3f} dBFS); "
                  f"SNDR {summary['sndr_db']:.2f} dB, ENOB {summary['enob_bits']:.2f} bits, SFDR {summary['sfdr_db']:.2f} dB, "
                  f"largest residual window at {summary['spur_hz']:.4f} Hz; quantization-only, not converter SNDR")
    out_dir = os.environ.get("DECIMATOR_CAPTURE_OUT")
    if out_dir:
        path = pathlib.Path(out_dir)
        path.mkdir(parents=True, exist_ok=True)
        pcm_path = path / f"pcm_{words}.npy"
        np.save(pcm_path, pcm)
        saved = np.load(pcm_path)
        assert saved.dtype == np.int16 and np.array_equal(saved, pcm), "export differs from the graded PCM"
        (path / f"pcm_{words}.json").write_text(json.dumps(summary, indent=1) + "\n")
