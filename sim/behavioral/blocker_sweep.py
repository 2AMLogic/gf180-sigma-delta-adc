#!/usr/bin/env python3
"""Probe DR-0002 D3 at individual blocker frequencies and drives."""
import hashlib
from pathlib import Path

import alias_grade
import modulator_check as model
import proposal_check as proposal


# Multipliers of (b1, a1, c1, a2). The matched corner has unity b1/a1.
CORNERS = {
    'nominal': (1.0, 1.0, 1.0, 1.0),
    'matched': (1.1, 1.1, 1.1, 0.9),
    'wide': (1.1, 0.9, 1.1, 0.9),
}


def measure(frequency, pin_dbfs, factors, clocks):
    if clocks <= 0 or clocks % model.DECIM:
        raise ValueError("the sweep requires a positive number of whole PCM frames")
    if not 0 < alias_grade.folded_hz(frequency) < model.F_OUT_HZ / 2:
        raise ValueError("the single-phase sweep requires an interior alias")
    amplitude = 10 ** (pin_dbfs / 20)
    cycles = frequency * clocks / model.FS_HZ
    drive = model.tone(amplitude, cycles, clocks)
    coef = {name: model.COEF[name] * factor for name, factor in zip(model.RATIO_NAMES, factors)}
    bits = model.loop(drive, coef)[0]
    words = proposal.pcm_words(bits)
    start = alias_grade.retained_word_start(clocks, len(words))
    pcm_level = alias_grade.component_dbfs(words[start:], frequency)
    bit_peak = proposal.peak_amplitude(bits[start * model.DECIM:], model.FS_HZ, frequency)
    return proposal.gain_db(bit_peak / amplitude), pcm_level


def main():
    print('# Single-blocker gain and rounded PCM observations\n')
    print('Command: `python3 -B sim/behavioral/blocker_sweep.py`\n')
    for path in (Path(__file__), Path(model.__file__), Path(proposal.__file__), Path(alias_grade.__file__)):
        print(f'- SHA-256 `{path.name}` = `{hashlib.sha256(path.read_bytes()).hexdigest()}`')
    print('\nSupersedes the [earlier sweep](20261220-144452-56b1118.md). '
          'The grader now enforces the D7 start-up discard before checking capture coherence.')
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
