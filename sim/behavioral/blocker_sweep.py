#!/usr/bin/env python3
"""Probe DR-0002 D3 at individual blocker frequencies and drives."""
import hashlib
import math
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


def complete_alias_cases():
    """Sample both PCM grades with phase-aligned wanted-only controls."""
    clocks = proposal.N_CLOCKS
    settings = (
        (1.0, proposal.R_NOM),
        (proposal.MATCH_GAIN[0], proposal.R_MIN),
        (proposal.MATCH_GAIN[0], proposal.R_MAX),
        (proposal.MATCH_GAIN[-1], proposal.R_MIN),
        (proposal.MATCH_GAIN[-1], proposal.R_MAX),
    )
    for frequency in (8062.5, 8093.75, 15000):
        # Include the reviewer’s adverse blocker phase at 8093.75 Hz.
        phases = (0.0, math.pi / 2, 13 / 3) if frequency == 8093.75 else (0.0, math.pi / 2)
        alias = alias_grade.folded_hz(frequency)
        pin_limit = proposal.mask_db(frequency) - 78 - 1.75
        wanted_inputs = (
            ('off', [0.0] * clocks),
            ('DC', [0.5] * clocks),
            ('sine', model.tone(0.5, alias * clocks / model.FS_HZ, clocks)),
        )
        for g, r in settings:
            coef = dict(model.COEF, b1=model.COEF['a1'] * g,
                        c1=r * model.COEF['a2'] / model.COEF['a1'])
            for wanted_name, wanted in wanted_inputs:
                reference = (None if wanted_name == 'off' else
                             model.loop(wanted, coef)[0])
                for extra_db in (0, 1):
                    level = pin_limit - extra_db
                    amplitude = 10 ** (level / 20)
                    for phase in phases:
                        drive = [
                            w + amplitude * math.sin(math.tau * frequency * i / model.FS_HZ + phase)
                            for i, w in enumerate(wanted)
                        ]
                        bits = model.loop(drive, coef)[0]
                        before = alias_grade.complete_alias_dbfs(
                            bits, frequency, rounded=False, wanted_only_bits=reference)
                        after = alias_grade.complete_alias_dbfs(
                            bits, frequency, rounded=True, wanted_only_bits=reference)
                        yield frequency, level, g, r, wanted_name, phase, before, after


def main():
    print('# Single-blocker gain and rounded PCM observations\n')
    print('Command: `python3 -B sim/behavioral/blocker_sweep.py`\n')
    for path in (Path(__file__), Path(model.__file__), Path(proposal.__file__), Path(alias_grade.__file__)):
        print(f'- SHA-256 `{path.name}` = `{hashlib.sha256(path.read_bytes()).hexdigest()}`')
    print('\nSupersedes the [earlier sweep](20261220-155925-1882545.md). '
          'The original sampled rounded grades are retained. The complete-alias table '
          'adds the two opposite matching-envelope corners, the 8093.75 Hz blocker '
          'and its adverse phase of 13/3 radians.')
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
    print('\n## Complete-alias observations with wanted-input controls')
    print('\nBoth captures start from reset and have 262144 clocks. The retained '
          '512 PCM words are coherent at the blocker alias. With a wanted input, '
          'the second capture has the identical wanted waveform and the blocker off. '
          'The wanted input is either zero, +0.5 reference DC, or a 0.5-reference '
          'sine at the alias frequency starting at a rising zero crossing. '
          'The blocker phase is relative to that reset edge. The two pin levels '
          'are the planning level and 1 dB below it. All combined input peaks '
          'are below 0.8 reference.')
    print('\nThe sampled normalized ratios are nominal and all four corners of '
          'the proposed matching envelope, with g = b1/a1 and r = a1*c1/a2. '
          'They are ideal-loop settings. The earlier 8093.75 Hz counterexample '
          'at -77.6406640625 dBFS remains a failure; the levels below use the '
          'isolated-line planning allocation and 1 dB below it.')
    print('\n| Blocker (Hz) | Pin (dBFS) | g | r | Wanted | Phase (rad) | '
          'Before rounding (dBFS) | Rounded (dBFS) | Both ≤ −78 dBFS |')
    print('|---:|---:|---:|---:|---|---:|---:|---:|---|')
    for frequency, level, g, r, wanted, phase, before, after in complete_alias_cases():
        verdict = 'PASS' if max(before, after) <= alias_grade.LIMIT_DBFS else 'FAIL'
        print(f'| {frequency:g} | {level:.6f} | {g:g} | {r:.8f} | {wanted} | '
              f'{phase:.6f} | {before:.5f} | {after:.5f} | {verdict} |', flush=True)
    print('\nEach verdict covers only its retained PCM record. '
          'The complete-alias pin mask remains pending until coverage or conservative bounds '
          'over the admitted drives, phases, ratios, frequencies and PVT are available.')


if __name__ == '__main__':
    main()
