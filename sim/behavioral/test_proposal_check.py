"""Regression checks for coherent folded-noise accounting in row 3.5."""
import math
import unittest

import proposal_check as proposal


class FoldedNoise(unittest.TestCase):
    def test_reinforcing_and_cancelling_aliases_from_one_bit_loop(self):
        cases = {name: (independent, coherent)
                 for name, independent, coherent in proposal.coherent_alias_cases()}
        # Direct circular CIC/FIR decimation of the two review bitstreams
        # gives these powers before rounding.
        for name, expected in (('reinforcing', 9.196e-10), ('cancelling', 5.973e-11)):
            with self.subTest(name=name):
                independent, coherent = cases[name]
                self.assertLess(independent, proposal.FOLD_LIMIT)
                # The windowed grade keeps the edge bin, so it may exceed the
                # direct decimation by the leakage of the edge guard, never undercut it.
                self.assertGreaterEqual(coherent / expected, 0.99)
                self.assertLess(coherent / expected, 1.10)
                self.assertEqual(coherent <= proposal.FOLD_LIMIT, name == 'cancelling')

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

    def line(self, bin_index, volts):
        amp = volts / proposal.model.V_REF_V
        return [amp * math.cos(math.tau * bin_index * i / self.N) for i in range(self.N)]

    def expected(self, bin_index, volts):
        f = bin_index * proposal.model.FS_HZ / self.N
        gain = proposal.cic_gain(f) * proposal.fir_gain(f)
        return (volts * gain) ** 2 / 2

    def graded(self, samples, windowed):
        response = proposal.fold_response(self.N)
        if windowed:
            bins, guard = proposal.windowed_bins(samples), 1
        else:
            bins, guard = proposal.periodic_bins(samples), 0
        return proposal.folded_powers(bins, response, guard)[0] * proposal.model.V_REF_V ** 2

    def test_line_just_above_edge_counts_in_full_on_periodic_record(self):
        samples = self.line(33, 38e-6)
        got = self.graded(samples, False)
        self.assertAlmostEqual(got / self.expected(33, 38e-6), 1.0, delta=1e-6)

    def test_line_at_edge_is_not_folded_on_periodic_record(self):
        self.assertLess(self.graded(self.line(32, 135e-6), False), 1e-24)

    def test_windowed_guard_never_undercounts_line_above_edge(self):
        # Hann leakage puts part of the line in the edge bin; the guard keeps it.
        # Without the guard the windowed grade is below the exact power.
        samples = self.line(33, 38e-6)
        response = proposal.fold_response(self.N)
        bins = proposal.windowed_bins(samples)
        bare = proposal.folded_powers(bins, response)[0] * proposal.model.V_REF_V ** 2
        guarded = self.graded(samples, True)
        self.assertGreaterEqual(guarded, self.expected(33, 38e-6) * 0.999)
        self.assertGreater(guarded, bare)
