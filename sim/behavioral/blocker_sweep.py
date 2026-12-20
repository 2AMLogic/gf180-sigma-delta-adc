#!/usr/bin/env python3
"""Probe DR-0002 D3 at individual blocker frequencies and drives."""
import hashlib
import math
from pathlib import Path

import modulator_check as model
import proposal_check as proposal


# Multipliers of (b1, a1, c1, a2). The matched corner has unity b1/a1.
CORNERS = {
    'nominal': (1.0, 1.0, 1.0, 1.0),
    'matched': (1.1, 1.1, 1.1, 0.9),
    'wide': (1.1, 0.9, 1.1, 0.9),
}


def measure(frequency, pin_dbfs, factors, clocks):
    amplitude = 10 ** (pin_dbfs / 20)
    cycles = frequency * clocks / model.FS_HZ
    drive = model.tone(amplitude, cycles, clocks)
    coef = {name: model.COEF[name] * factor for name, factor in zip(model.RATIO_NAMES, factors)}
    bits = model.loop(drive, coef)[0]
    words = proposal.pcm_words(bits)
    half = clocks // 2
    folded_hz = abs((frequency + model.F_OUT_HZ / 2) % model.F_OUT_HZ - model.F_OUT_HZ / 2)
    # The peak estimator uses 2/N at interior, coherent bins. DC and
    # output Nyquist require a different normalization and phase test.
    if cycles % 2 or half % model.DECIM or not 0 < folded_hz < model.F_OUT_HZ / 2:
        raise ValueError("the retained half must contain a coherent interior alias")
    bit_peak = proposal.peak_amplitude(bits[half:], model.FS_HZ, frequency)
    pcm_peak = proposal.peak_amplitude(words[half // model.DECIM:], model.F_OUT_HZ, folded_hz)
    return proposal.gain_db(bit_peak / amplitude), proposal.gain_db(pcm_peak / 32768)


def main():
    print('# Single-blocker gain and rounded PCM observations\n')
    print('Command: `python3 -B sim/behavioral/blocker_sweep.py`\n')
    for path in (Path(__file__), Path(model.__file__), Path(proposal.__file__)):
        print(f'- SHA-256 `{path.name}` = `{hashlib.sha256(path.read_bytes()).hexdigest()}`')
    print('\nOne sine from a zero crossing and reset, with no wanted tone. '
          'Each row measures the second half of a continuous ideal-loop run. '
          'The 255-tap integer candidate supplies the rounded PCM. '
          'The first pin level uses the +1.75 dB planning allowance and is '
          'capped at 0.8 reference peak. The second is 1 dB lower.')
    print('\nRatio multipliers (b1, a1, c1, a2): ' +
          ', '.join(f'{name} {factors}' for name, factors in CORNERS.items()) + '.')
    print('\n| Blocker (Hz) | Pin (dBFS) | Ratios | Input clocks | Bitstream gain (dB) | '
          'PCM alias (dBFS) | PCM ≤ −78 dBFS |')
    print('|---:|---:|---|---:|---:|---:|---|')
    for frequency in (8062.5, 8125, 15000, 127000, 150000):
        pin_limit = min(proposal.gain_db(model.DC_MAX), proposal.mask_db(frequency) - 78 - 1.75)
        for extra_db in (0, 1):
            level = pin_limit - extra_db
            for name, factors in CORNERS.items():
                lengths = (proposal.N_CLOCKS,)
                if frequency == 8062.5 and name == 'wide':
                    lengths += (4 * proposal.N_CLOCKS,)
                for clocks in lengths:
                    gain, pcm = measure(frequency, level, factors, clocks)
                    print(f'| {frequency:g} | {level:.6f} | {name} | {clocks} | '
                          f'{gain:+.5f} | {pcm:.5f} | {"PASS" if pcm <= -78 else "FAIL"} |')
    print('\nEach verdict covers its PCM record. Gain over frequency, drive and PVT '
          'and the corresponding qualified pin mask remain open.')


if __name__ == '__main__':
    main()
