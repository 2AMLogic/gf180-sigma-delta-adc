"""Stimulus of the row 2.4 spectral capture and the file plumbing of tb_capture.v.

The stimulus is a coherent 1 kHz tone at -3 dBFS through the ideal second-order
loop of sim/behavioral/modulator_check.py (coefficients COEF, zero state, no
thermal noise, no non-ideality). Results from it are quantization-only evidence
of the digital chain and are never converter SNDR. Standard library only.
"""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "sim" / "behavioral"))

import modulator_check  # noqa: E402
import model as m  # noqa: E402

TONE_HZ = 1000.0
AMP = 10 ** (-3 / 20)  # -3 dBFS of the DAC reference (row 2.4)
BUILD = HERE / "sim_build_capture"


def capture_clocks(words):
    """Clocks needed for `words` retained words after the 15-word discard: the
    last strobe (word index words + 14) is at edge 128*(words + 14) + 53."""
    return m.FRAME * (words + m.DISCARD_WORDS) + m.VALID_EDGE


def bitstream(clocks):
    u = [AMP * math.sin(2 * math.pi * TONE_HZ * i / m.FS) for i in range(clocks)]
    y, *_ = modulator_check.loop(u, modulator_check.COEF)
    return [1 if v > 0 else 0 for v in y]


def write_hex(bits, path):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as fh:
        fh.write("".join(f"{b}\n" for b in bits))
    return path


def read_hex(path, bits_per_value=16):
    tokens = []
    for line in pathlib.Path(path).read_text().splitlines():
        if line.startswith("//"):          # $writememh writes "// 0x<address>" comment lines
            continue
        tokens += line.split()
    return [None if "x" in v.lower() or "z" in v.lower() else int(v, 16) for v in tokens]


def paths(words):
    tag = f"{words}"
    return {"bits": BUILD / f"bits_{tag}.hex", "words": BUILD / f"words_{tag}.hex", "edges": BUILD / f"edges_{tag}.hex"}
