"""Regression checks for blocker aliases and folded noise in rows 3.4–3.5."""
import cmath
from fractions import Fraction
import math
import random
import unittest

import alias_grade
import blocker_sweep
import dc_alias_check
import proposal_check as proposal


ORIGINAL_TAPS = proposal.ORIGINAL_TAPS


def reference_words(bits, taps):
    """Direct causal boxcars and frame-start convolution for one reset epoch."""
    filtered = [int(bit > 0) for bit in bits]
    for _ in range(4):
        filtered = [sum(filtered[max(0, i - 31):i + 1]) for i in range(len(bits))]
    cic = [filtered[edge - 4] - (1 << 19) for edge in range(31, len(bits), 32)]
    history = [0] * len(taps) + cic
    expected = []
    for edge in range(min(len(taps), 256) - 1, len(bits), proposal.model.DECIM):
        start = edge // proposal.model.DECIM * 8
        samples = reversed(history[start:start + len(taps)])
        mac = sum(h * x for h, x in zip(taps, samples))
        expected.append(proposal.rounded_pcm(mac))
    return expected


class OutputEncoder(unittest.TestCase):
    def test_exact_values_at_the_rounding_stage(self):
        # Rows 2.11 and 3.8: the MAC holds value * 2^37 before rounding.
        full_scale = 1 << 37
        self.assertEqual(proposal.rounded_pcm(full_scale // 8), 4096)
        self.assertEqual(proposal.rounded_pcm(-full_scale // 8), -4096)
        self.assertEqual(proposal.rounded_pcm(full_scale), 32767)
        self.assertEqual(proposal.rounded_pcm(-full_scale), -32768)


class FoldedNoise(unittest.TestCase):
    def test_revised_fir_meets_fold_allocation_at_free_running_dc(self):
        cycle = dc_alias_check.dc_cycle()
        drive = [float(dc_alias_check.DC)] * (3 * len(cycle))
        self.assertEqual(proposal.model.loop(drive, proposal.model.COEF)[0], cycle * 3)
        transition, stop, cross, total = dc_alias_check.folded_dc_powers(ORIGINAL_TAPS)
        self.assertAlmostEqual((transition + stop + cross) / total, 1.0, places=8)
        self.assertAlmostEqual(total / 1.071250175e-9, 1.0, places=8)
        self.assertGreater(total, proposal.FOLD_LIMIT)
        transition, stop, cross, total = dc_alias_check.folded_dc_powers()
        self.assertAlmostEqual((transition + stop + cross) / total, 1.0, places=8)
        self.assertLess(total, proposal.FOLD_LIMIT)

    def test_exact_dc_odd_even_periods_and_transients(self):
        # Odd period 507 has no Nyquist singleton. The 508-clock cycle
        # has one and starts after a transient at either polarity.
        cases = (
            (Fraction(37, 169), 0, 507, 6.579643693e-10),
            (Fraction(90, 127), 2, 508, 1.144222375e-9),
            (Fraction(-90, 127), 12, 508, 1.144222375e-9),
        )
        for dc, start, period, expected in cases:
            with self.subTest(dc=dc):
                prefix, bits = dc_alias_check.settled_dc_cycle(dc)
                self.assertEqual((len(prefix), len(bits)), (start, period))
                transition, stop, cross, total = dc_alias_check.folded_dc_powers(dc=dc)
                circular = dc_alias_check.circular_dc_power(proposal.TAPS, dc, prefix, bits)
                self.assertAlmostEqual(total / expected, 1.0, places=7)
                self.assertAlmostEqual((transition + stop + cross) / total, 1.0, places=8)
                self.assertAlmostEqual(circular / total, 1.0, places=8)
                self.assertGreater(total, proposal.FOLD_LIMIT)

    def test_reported_periodic_dc_family_failures(self):
        cases = {
            dc_alias_check.NOMINAL_R: [
                Fraction(-48, 127),
                *(sign * Fraction(n, 127) for sign in (-1, 1) for n in (66, 84, 90)),
                *(sign * Fraction(n, 169) for sign in (-1, 1) for n in (37, 109, 119, 125)),
                *(sign * Fraction(84, 113) for sign in (-1, 1)),
                *(sign * Fraction(69, 116) for sign in (-1, 1)),
            ],
            dc_alias_check.DC_RATIO_STRESS: [Fraction(-7, 40), Fraction(7, 40)],
        }
        for r, levels in cases.items():
            for dc in levels:
                with self.subTest(r=r, dc=dc):
                    prefix, cycle = dc_alias_check.settled_dc_cycle(dc, r)
                    power = dc_alias_check.circular_dc_power(proposal.TAPS, dc, prefix, cycle)
                    self.assertGreater(power, proposal.FOLD_LIMIT)

    def test_reinforcing_and_cancelling_aliases_from_one_bit_loop(self):
        cases = {name: (independent, coherent)
                 for name, independent, coherent, _ in proposal.coherent_alias_cases(ORIGINAL_TAPS)}
        # Direct circular CIC/FIR decimation of the two review bitstreams
        # gives these powers before rounding, using four circular moving
        # averages, a four-clock register delay, fixed CIC strobes, then
        # the circular FIR. The rotated replay failed with the pinned RTL
        # timing but passed at 5.562271e-10 V² without the register delay.
        for name, expected in (
            ('reinforcing', 9.01257651e-10),
            ('reinforcing, rotated right 97 clocks', 6.41115210e-10),
            ('cancelling', 7.20166247e-11),
        ):
            with self.subTest(name=name):
                independent, coherent = cases[name]
                self.assertLess(independent, proposal.FOLD_LIMIT)
                self.assertAlmostEqual(coherent / expected, 1.0, delta=0.001)
                expected_verdict = 'PASS' if name == 'cancelling' else 'FAIL'
                self.assertEqual(proposal.folded_verdict(coherent, periodic_record=True),
                                 expected_verdict)
                self.assertEqual(proposal.folded_verdict(coherent, periodic_record=False),
                                 'PENDING')

    def test_registered_pcm_matches_delayed_moving_averages(self):
        # Independent time-domain reference: four causal boxcars on the
        # unipolar stream, delayed by four clocks as measured in the pinned
        # RTL. The FIR takes the history before each output frame starts.
        rng = random.Random(1234)
        bits = [rng.choice((-1, 1)) for _ in range(67 * proposal.model.DECIM)]
        for taps in (ORIGINAL_TAPS, proposal.TAPS):
            with self.subTest(taps=len(taps)):
                expected = reference_words(bits, taps)
                trace = list(proposal.pcm_edges(bits, taps))
                strobes = [(edge, word) for edge, (word, valid) in enumerate(trace) if valid]
                start = min(len(taps), 256) - 1
                self.assertEqual(strobes, list(zip(range(start, len(bits), 256), expected)))

        # Frame 65 is the first retained word of the revised 512-tap chain.
        # Its oldest input is 65*256 - 1 - 511*32 - 128 = 159.
        taps = list(proposal.TAPS)
        taps[0] = taps[-1] = 1
        edge = 65 * 256 + 255
        early, boundary = bits.copy(), bits.copy()
        early[158] = -early[158]
        boundary[159] = -boundary[159]
        baseline = proposal.pcm_words(bits[:edge + 1], taps, rounded=False)[-1]
        self.assertEqual(proposal.pcm_words(early[:edge + 1], taps, rounded=False)[-1], baseline)
        self.assertNotEqual(proposal.pcm_words(boundary[:edge + 1], taps, rounded=False)[-1], baseline)
        self.assertEqual(alias_grade.retained_word_start(67 * 256, 67), 65)

    def test_final_mac_restarts_on_second_reset(self):
        # Each fixture makes the last MAC product significant, including
        # both center samples of the 512-tap paired filter.
        for size, indices in (
            (256, (0, 1, 6, 7, 248, 249, 254, 255)),
            (512, (0, 1, 6, 255, 256, 505, 510, 511)),
        ):
            rng = random.Random(size)
            taps = [32768 if k in indices else 0 for k in range(size)]
            discard = size // 8 + 1
            # The second reset preempts the next would-be strobe.
            epoch = [rng.choice((-1, 1)) for _ in range((discard + 2) * 256 - 1)]
            clocks = [1] + epoch + [1] + epoch
            second_reset = 1 + len(epoch)
            trace = list(proposal.pcm_edges(clocks, taps, reset_edges={0, second_reset}))
            expected = reference_words(epoch, taps)
            self.assertEqual(len(expected), discard + 1)
            missing_pair = taps.copy()
            missing_pair[255] = 0
            if size == 512:
                missing_pair[256] = 0
            self.assertNotEqual(expected[-1], reference_words(epoch, missing_pair)[-1])
            for reset in (0, second_reset):
                with self.subTest(taps=size, reset=reset):
                    self.assertEqual(trace[reset], (0, False))
                    active = trace[reset + 1:reset + 1 + len(epoch)]
                    strobes = [(edge, word) for edge, (word, valid) in enumerate(active) if valid]
                    self.assertEqual(strobes, list(zip(range(255, len(epoch), 256), expected)))
                    self.assertEqual(strobes[discard], ((discard + 1) * 256 - 1, expected[-1]))
                    held = 0
                    for word, valid in active:
                        if valid:
                            held = word
                        self.assertEqual(word, held)

    def test_first_retained_words_depend_only_on_settled_history(self):
        # At max taps, word 34 reads CIC history ending at edge 8447.
        # The earliest input is 8447 - 255*32 - 4 - 4*31 = 159.
        # An impulse one clock earlier affects word 33 but cannot affect
        # word 34. The boundary impulse must affect word 34's full MAC.
        taps = [1 << 15 if k in (0, 1, 5, 6, 249, 250, 254, 255) else 0
                for k in range(256)]
        bits = [-1] * 8704

        def words(impulse_edge=None):
            drive = bits.copy()
            if impulse_edge is not None:
                drive[impulse_edge] = 1
            return [word for word, valid in proposal.pcm_edges(
                drive, taps, rounded=False) if valid]

        baseline = words()
        early = words(158)
        boundary = words(159)
        self.assertNotEqual(early[32], baseline[32])
        self.assertEqual(early[33], baseline[33])
        self.assertEqual(boundary[33] - baseline[33], taps[-1] / (1 << 22))

    def test_short_period_folds_fir_taps_into_cic_period(self):
        # 4096 clocks give 128 CIC samples, fewer than the 255 FIR taps.
        # A circular replay and repetitions of that replay have the same
        # phase-preserving grade, including coherent aliases.
        n = 4096
        samples = [math.cos(math.tau * 15 * i / n) +
                   math.sin(math.tau * 17 * i / n + 0.7) for i in range(n)]
        short_response = proposal.fold_response(n)
        long_response = proposal.fold_response(2 * n)
        for k, value in enumerate(short_response):
            self.assertAlmostEqual(abs(value - long_response[2 * k]), 0.0, places=10)
        short = proposal.folded_powers(proposal.periodic_bins(samples), short_response)
        long = proposal.folded_powers(proposal.periodic_bins(samples * 2), long_response)
        for actual, expected in zip(short, long):
            self.assertAlmostEqual(actual, expected, places=12)
        self.assertGreater(short[0], 0.0)

    def test_periodic_fft_rejects_unsupported_lengths(self):
        for n in (0, 128, 3 * proposal.model.DECIM):
            with self.subTest(n=n):
                with self.assertRaisesRegex(ValueError, "power of two"):
                    proposal.fold_response(n)
                with self.assertRaisesRegex(ValueError, "power of two"):
                    proposal.periodic_bins([0] * n)

    def test_cross_band_aliases_at_output_dc_and_nyquist(self):
        # One kHz input bins. A unity response isolates the alias bookkeeping.
        bins = [0j] * 2049
        bins[8] = 10  # in band, excluded from the result
        bins[16] = 1 + 5j  # transition to output DC
        bins[32] = -1  # stopband cancels DC
        bins[24] = 2  # stopband join, aliases to output Nyquist
        bins[-1] = 0.5  # input Nyquist is its own partner and folds to DC
        response = [1] * len(bins)
        self.assertEqual(proposal.folded_powers(bins, response), (16.25, 4.0, 18.25))


class BandEdge(unittest.TestCase):
    """Row 3.5 edge attribution; 16384 clocks put 8 kHz at bin 32."""
    N = 16384

    def line(self, bin_index, volts, phase=0.0):
        amp = volts / proposal.model.V_REF_V
        return [amp * math.cos(math.tau * bin_index * i / self.N + phase) for i in range(self.N)]

    def expected(self, bin_index, volts, taps=proposal.TAPS):
        f = bin_index * proposal.model.FS_HZ / self.N
        gain = proposal.cic_gain(f) * proposal.fir_gain(f, taps)
        return (volts * gain) ** 2 / 2

    def graded(self, samples, taps=proposal.TAPS):
        response = proposal.fold_response(len(samples), taps)
        bins = proposal.periodic_bins(samples)
        return proposal.folded_powers(bins, response)[0] * proposal.model.V_REF_V ** 2

    def test_line_just_above_edge_counts_in_full_on_periodic_record(self):
        for phase in (0, 2, -2):
            with self.subTest(phase=phase):
                got = self.graded(self.line(33, 38e-6, phase))
                self.assertAlmostEqual(got / self.expected(33, 38e-6), 1.0, delta=1e-6)

    def test_line_at_edge_is_not_folded_on_periodic_record(self):
        self.assertLess(self.graded(self.line(32, 135e-6)), 1e-24)

    def test_phase_dependent_hann_false_pass_at_matching_length(self):
        # Judge's counterexample: a unit-RMS Hann moves energy into the
        # output Nyquist bin, where conjugates can partially cancel.
        self.N = proposal.N_CLOCKS
        edge = self.N // 512
        samples = self.line(edge + 1, 38e-6, 2)
        response = proposal.fold_response(self.N, ORIGINAL_TAPS)
        windowed = proposal.windowed_bins(samples)
        # Reproduce the retired one-bin guard: only three input bins are
        # nonzero, with the edge bin aliasing onto output Nyquist itself.
        # The historical guard also used the old, undelayed CIC phase.
        old_response = [value * cmath.exp(1j * math.tau * 4 * k / self.N)
                        for k, value in enumerate(response)]
        edge_term = windowed[edge] * old_response[edge]
        above = proposal.folded_powers(windowed, old_response)[0]
        old_power = (above + (2 * edge_term.real) ** 2) * proposal.model.V_REF_V ** 2
        self.assertLess(old_power, proposal.FOLD_LIMIT)
        self.assertAlmostEqual(old_power / 5.855165e-10, 1.0, delta=1e-6)
        self.assertEqual(proposal.folded_verdict(old_power, periodic_record=False), 'PENDING')
        exact = self.graded(samples, ORIGINAL_TAPS)
        self.assertAlmostEqual(exact / self.expected(edge + 1, 38e-6, ORIGINAL_TAPS), 1.0, delta=1e-6)
        self.assertGreater(exact, proposal.FOLD_LIMIT)
        self.assertEqual(proposal.folded_verdict(exact, periodic_record=True), 'FAIL')


class CompleteBlockerAlias(unittest.TestCase):
    """DR-0002 D3: the pin limit is graded on the complete PCM alias."""

    def test_revised_fir_passes_8192_hz_planning_level_with_admitted_dc_input(self):
        clocks, level, before, after = next(dc_alias_check.blocker_cases(ORIGINAL_TAPS))
        self.assertEqual(clocks, 256000)
        self.assertAlmostEqual(level, -78.8888)
        self.assertAlmostEqual(before, -77.825161, places=5)
        self.assertGreater(before, alias_grade.LIMIT_DBFS)
        self.assertLess(after, alias_grade.LIMIT_DBFS)
        _, _, before, after = next(dc_alias_check.blocker_cases())
        self.assertLessEqual(max(before, after), alias_grade.LIMIT_DBFS)

    def test_wanted_tone_in_alias_bin_uses_aligned_blocker_off_reference(self):
        clocks = 1 << 18
        frequency = 15000
        model = proposal.model
        wanted = model.tone(0.5, 1000 * clocks / model.FS_HZ, clocks)
        blocker = model.tone(10 ** (-44.81 / 20), frequency * clocks / model.FS_HZ, clocks)
        reference = model.loop(wanted, model.COEF)[0]
        blocker_off = model.loop(wanted, model.COEF)[0]
        combined = model.loop([w + b for w, b in zip(wanted, blocker)], model.COEF)[0]
        for rounded, expected in ((False, -86.6871), (True, -86.5728)):
            with self.subTest(rounded=rounded):
                grade = alias_grade.complete_alias_dbfs
                self.assertAlmostEqual(grade(reference, frequency, rounded=rounded, taps=ORIGINAL_TAPS),
                                       -6.0153, places=3)
                self.assertEqual(grade(blocker_off, frequency, rounded=rounded,
                                       wanted_only_bits=reference, taps=ORIGINAL_TAPS),
                                 proposal.gain_db(0))
                self.assertAlmostEqual(grade(combined, frequency, rounded=rounded,
                                             wanted_only_bits=reference, taps=ORIGINAL_TAPS), expected, places=3)
        with self.assertRaisesRegex(ValueError, "same.*length"):
            alias_grade.complete_alias_dbfs(combined, frequency, rounded=True,
                                            wanted_only_bits=reference[:-1])

    def test_startup_words_cannot_pass_or_fail_a_blocker(self):
        for clocks, frequency, level, phase in ((256, 16000, -10, 1), (8192, 15000, -44.81, 0)):
            bits = alias_grade.blocker_bits(frequency, level, phase, clocks)
            for rounded in (True, False):
                with self.subTest(clocks=clocks, rounded=rounded):
                    with self.assertRaisesRegex(ValueError, "start-up discard"):
                        alias_grade.complete_alias_dbfs(bits, frequency, rounded=rounded)
        with self.assertRaisesRegex(ValueError, "start-up discard"):
            blocker_sweep.measure(15000, -44.81, blocker_sweep.CORNERS['nominal'], 8192)
        settled = alias_grade.blocker_bits(16000, -10, 1, 1 << 18)
        for rounded, expected in ((False, -76.0083), (True, -76.3296)):
            self.assertAlmostEqual(alias_grade.complete_alias_dbfs(settled, 16000, rounded=rounded, taps=ORIGINAL_TAPS),
                                   expected, places=3)

    def test_coherence_is_checked_after_removing_startup_words(self):
        # The 255-tap candidate discards words 1..33. Of 64 words only
        # 31 remain (fractional 1 kHz cycles); of 65 words, 32 remain.
        frequency, level = 15000, -44.81
        bits = alias_grade.blocker_bits(frequency, level, 0, 65 * proposal.model.DECIM)
        with self.assertRaisesRegex(ValueError, "integer number of alias cycles"):
            alias_grade.complete_alias_dbfs(bits[:-proposal.model.DECIM], frequency, rounded=True, taps=ORIGINAL_TAPS)
        expected = alias_grade.component_dbfs(proposal.pcm_words(bits, ORIGINAL_TAPS)[33:], frequency)
        self.assertEqual(alias_grade.complete_alias_dbfs(bits, frequency, rounded=True, taps=ORIGINAL_TAPS), expected)
        ratios = blocker_sweep.CORNERS['nominal']
        with self.assertRaisesRegex(ValueError, "integer number of alias cycles"):
            blocker_sweep.measure(frequency, level, ratios, 64 * proposal.model.DECIM, taps=ORIGINAL_TAPS)
        _, measured = blocker_sweep.measure(frequency, level, ratios, len(bits), taps=ORIGINAL_TAPS)
        self.assertAlmostEqual(measured, expected, places=6)

    def test_isolated_line_passes_while_complete_alias_exceeds_limit(self):
        frequency, level, phase, clocks = 8093.75, -77.6406640625, 13 / 3, 1 << 18
        bits = alias_grade.blocker_bits(frequency, level, phase, clocks)
        isolated = alias_grade.isolated_line_dbfs(bits, frequency, level, taps=ORIGINAL_TAPS)
        before = alias_grade.complete_alias_dbfs(bits, frequency, rounded=False, taps=ORIGINAL_TAPS)
        after = alias_grade.complete_alias_dbfs(bits, frequency, rounded=True, taps=ORIGINAL_TAPS)
        self.assertLess(isolated, alias_grade.LIMIT_DBFS)  # the old rule passes
        self.assertAlmostEqual(isolated, -78.0552, places=3)
        self.assertGreater(before, alias_grade.LIMIT_DBFS)  # the complete alias fails
        self.assertAlmostEqual(before, -77.89786, places=3)
        self.assertGreater(after, alias_grade.LIMIT_DBFS)
        self.assertAlmostEqual(after, -77.77446, places=3)

    def test_isolated_line_and_rounding_can_change_the_verdict(self):
        frequency, clocks = 8093.75, 1 << 18
        for level, phase, expected in (
            (-77.6200, 2, (-77.99779, -78.01816, -78.02900)),
            (-77.6707, 4, (-78.04108, -77.93423, -78.00483)),
        ):
            with self.subTest(level=level, phase=phase):
                bits = alias_grade.blocker_bits(frequency, level, phase, clocks)
                observed = (
                    alias_grade.isolated_line_dbfs(bits, frequency, level, taps=ORIGINAL_TAPS),
                    alias_grade.complete_alias_dbfs(bits, frequency, rounded=False, taps=ORIGINAL_TAPS),
                    alias_grade.complete_alias_dbfs(bits, frequency, rounded=True, taps=ORIGINAL_TAPS),
                )
                for actual, reference in zip(observed, expected):
                    self.assertAlmostEqual(actual, reference, places=4)

    def test_near_endpoint_aliases_require_coherent_records(self):
        rate = proposal.model.F_OUT_HZ
        for frequency, bin_index in ((16003.90625, 1), (23996.09375, 2047)):
            with self.subTest(frequency=frequency):
                levels = []
                for k in range(32):
                    phase = k * math.tau / 32
                    words = [round(4 * math.cos(math.tau * bin_index * i / 4096 + phase))
                             for i in range(4096)]
                    with self.assertRaisesRegex(ValueError, "integer number of alias cycles"):
                        alias_grade.component_dbfs(words[:512], frequency)
                    levels.append(alias_grade.component_dbfs(words, frequency))
                self.assertEqual(alias_grade.folded_hz(frequency), rate * bin_index / 4096)
                self.assertAlmostEqual(max(levels), -78.15208, places=4)
                self.assertLess(max(levels), alias_grade.LIMIT_DBFS)

    def test_endpoint_grading_requires_a_nonempty_record_and_even_nyquist_length(self):
        with self.assertRaisesRegex(ValueError, "nonempty"):
            alias_grade.component_dbfs([], 16000)
        with self.assertRaisesRegex(ValueError, "integer number of alias cycles"):
            alias_grade.component_dbfs([1, -1, 1], 24000)

    def test_dc_and_output_nyquist_blockers_are_graded_by_signed_mean(self):
        self.assertEqual(alias_grade.folded_hz(16000), 0)
        self.assertEqual(alias_grade.folded_hz(24000), 8000)
        peak = 3276.8  # -20 dBFS
        for frequency, sign in ((16000, 1), (24000, -1)):
            worst = max(
                alias_grade.component_dbfs(
                    [peak * math.cos(phase) * (sign ** i) for i in range(64)], frequency)
                for phase in (k * math.tau / 16 for k in range(16)))
            self.assertAlmostEqual(worst, -20.0, places=9)
            # A quadrature phase hides the line; one phase alone is not a grade.
            quiet = alias_grade.component_dbfs(
                [peak * math.cos(math.pi / 2) * (sign ** i) for i in range(64)], frequency)
            self.assertLess(quiet, -200)
