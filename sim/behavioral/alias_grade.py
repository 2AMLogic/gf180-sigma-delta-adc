#!/usr/bin/env python3
"""Grade a single blocker's complete PCM alias (DR-0002 D3, row 3.4).

DR-0002 D3's equation `L_pin + G(f) - A(f)` is the contribution of the
blocker's own bitstream fundamental. The one-bit stream also carries other
components that fold into the same output bin with their own phase, so the
complete alias is graded from the PCM words (before and after rounding).
"""
import math

import modulator_check as model
import proposal_check as proposal

LIMIT_DBFS = -78.0


def folded_hz(frequency):
    """Output-rate alias of a blocker, in [0, F_OUT/2]."""
    return abs(math.remainder(frequency, model.F_OUT_HZ))


def component_dbfs(words, frequency):
    """Peak level, in dBFS (32768 counts), of the alias line in a coherent record.

    DC and output Nyquist have a phase-dependent signed value, so grade the
    mean or alternating mean; callers sweep input phase and keep the worst.
    Raise ValueError for empty captures or a fractional number of alias cycles.
    """
    count = len(words)
    if count == 0:
        raise ValueError("alias grading requires a nonempty PCM record")

    alias = folded_hz(frequency)
    nyquist = model.F_OUT_HZ / 2
    cycles = alias * count / model.F_OUT_HZ
    bin_index = round(cycles)
    # Allow floating-point roundoff without admitting an interior alias
    # that falls in a DC or Nyquist bin.
    if (not math.isclose(cycles, bin_index, rel_tol=0.0, abs_tol=4 * math.ulp(cycles))
            or (0 < alias < nyquist and not 0 < 2 * bin_index < count)):
        raise ValueError("the PCM record must contain an integer number of alias cycles")

    if alias == 0:
        peak = abs(sum(words) / count)
    elif alias == nyquist:
        peak = abs(sum(w if i % 2 == 0 else -w for i, w in enumerate(words)) / count)
    else:
        peak = proposal.peak_amplitude(words, model.F_OUT_HZ, alias)
    return proposal.gain_db(peak / 32768)


def blocker_bits(frequency, pin_dbfs, phase, clocks, coef=None):
    amplitude = 10 ** (pin_dbfs / 20)
    drive = [amplitude * math.sin(math.tau * frequency / model.FS_HZ * i + phase)
             for i in range(clocks)]
    return model.loop(drive, coef or model.COEF)[0]


def isolated_line_dbfs(bits, frequency, pin_dbfs, *, taps=proposal.TAPS):
    """D3's equation with the measured gain and the actual chain attenuation."""
    half = len(bits) // 2
    amplitude = 10 ** (pin_dbfs / 20)
    gain = proposal.gain_db(proposal.peak_amplitude(bits[half:], model.FS_HZ, frequency) / amplitude)
    return pin_dbfs + gain + proposal.gain_db(proposal.cic_gain(frequency) * proposal.fir_gain(frequency, taps))


def retained_word_start(clocks, word_count, taps=proposal.TAPS):
    """First usable PCM index in one reset epoch of the candidate decimator."""
    cic_samples_per_frame = model.DECIM // proposal.CIC_R
    discard = math.ceil(len(taps) / cic_samples_per_frame) + 1
    start = max(discard, clocks // (2 * model.DECIM))
    if start >= word_count:
        raise ValueError("no usable PCM words after the D7 start-up discard")
    return start


def complete_alias_dbfs(bits, frequency, *, rounded, wanted_only_bits=None, taps=proposal.TAPS):
    """Grade a blocker alone, or the blocker-induced error with a wanted tone.

    For a wanted tone, supply the equal-length blocker-off stream with the
    same wanted waveform, reset edge, clock phase and converter conditions.
    """
    if wanted_only_bits is not None and len(wanted_only_bits) != len(bits):
        raise ValueError("blocker-on and wanted-only captures must have the same length")
    words = proposal.pcm_words(bits, taps, rounded=rounded)
    start = retained_word_start(len(bits), len(words), taps)
    retained = words[start:]
    if wanted_only_bits is not None:
        reference = proposal.pcm_words(wanted_only_bits, taps, rounded=rounded)
        retained = [on - off for on, off in zip(retained, reference[start:])]
    return component_dbfs(retained, frequency)
