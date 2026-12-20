"""Regression checks for coherent folded-noise accounting in row 3.5."""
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
                self.assertAlmostEqual(coherent / expected, 1.0, delta=0.01)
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
