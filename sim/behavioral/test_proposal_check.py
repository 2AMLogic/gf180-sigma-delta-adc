"""Regression checks for coherent folded-noise accounting in row 3.5."""
import math
import unittest

import proposal_check as proposal


class FoldedNoise(unittest.TestCase):
    def test_reinforcing_and_cancelling_aliases_from_one_bit_loop(self):
        cases = {name: (independent, coherent)
                 for name, independent, coherent in proposal.coherent_alias_cases()}
        # Direct circular CIC/FIR decimation of the two review bitstreams
        # gives these powers before rounding, using four circular moving
        # averages, retaining every 32nd sample, then the circular FIR.
        for name, expected in (('reinforcing', 9.21511078e-10), ('cancelling', 5.19192243e-11)):
            with self.subTest(name=name):
                independent, coherent = cases[name]
                self.assertLess(independent, proposal.FOLD_LIMIT)
                self.assertAlmostEqual(coherent / expected, 1.0, delta=0.001)
                expected_verdict = 'PASS' if name == 'cancelling' else 'FAIL'
                self.assertEqual(proposal.folded_verdict(coherent, periodic_record=True),
                                 expected_verdict)
                self.assertEqual(proposal.folded_verdict(coherent, periodic_record=False),
                                 'PENDING')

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

    def expected(self, bin_index, volts):
        f = bin_index * proposal.model.FS_HZ / self.N
        gain = proposal.cic_gain(f) * proposal.fir_gain(f)
        return (volts * gain) ** 2 / 2

    def graded(self, samples):
        response = proposal.fold_response(len(samples))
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
        response = proposal.fold_response(self.N)
        windowed = proposal.windowed_bins(samples)
        # Reproduce the retired one-bin guard: only three input bins are
        # nonzero, with the edge bin aliasing onto output Nyquist itself.
        edge_term = windowed[edge] * response[edge]
        above = proposal.folded_powers(windowed, response)[0]
        old_power = (above + (2 * edge_term.real) ** 2) * proposal.model.V_REF_V ** 2
        self.assertLess(old_power, proposal.FOLD_LIMIT)
        self.assertAlmostEqual(old_power / 5.855165e-10, 1.0, delta=1e-6)
        self.assertEqual(proposal.folded_verdict(old_power, periodic_record=False), 'PENDING')
        exact = self.graded(samples)
        self.assertAlmostEqual(exact / self.expected(edge + 1, 38e-6), 1.0, delta=1e-6)
        self.assertGreater(exact, proposal.FOLD_LIMIT)
        self.assertEqual(proposal.folded_verdict(exact, periodic_record=True), 'FAIL')
