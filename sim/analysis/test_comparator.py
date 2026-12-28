"""``comparator_eval`` brackets and ``sim/comparator/trip_bench.py``'s committed bench."""

import contextlib
import hashlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comparator_eval as ce  # noqa: E402

COMPARATOR = Path(__file__).resolve().parents[1] / "comparator"
sys.path.insert(0, str(COMPARATOR))
import trip_bench  # noqa: E402

LO, HI = ce.LEVELS_V[0], ce.LEVELS_V[-1]
TIMINGS = dict(zip(ce.STROBE, (4e-10, 8.2e-9, 2.2e-10, 1.16e-7)))


def model(up_trip, dn_trip, *, reverts=(), prior_failures=()):
    """Decisions ``{name: q}`` of a comparator that trips at ``up_trip`` going up
    and at ``dn_trip`` going down (``None``: never), reverts its repeat decision
    at the levels in ``reverts`` and misses its prior at the trials in
    ``prior_failures`` (``(direction, index)``)."""
    out = {}
    for dut in ce.DUTS:
        for direction, prior in ce.DIRECTIONS:
            for index, level in enumerate(ce.trial_levels(direction)):
                trip = up_trip if direction == "up" else dn_trip
                stepped = (level >= trip if prior == 0 else level <= trip) if trip is not None else False
                q = [prior, 1 - prior if stepped else prior]
                q.append(1 - q[1] if level in reverts else q[1])
                if (direction, index) in prior_failures:
                    q[0] = 1 - prior
                for read, value in zip(ce.READS, q):
                    out[ce.measurement_name(dut, direction, read, level)] = value
    return out


def rows(decisions, timings=TIMINGS):
    """klt measurement rows for every decision, then the strobe timings."""
    out = [{"name": n, "unit": "ratio", "status": "pass", "value": None if v is None else float(v)}
           for n, v in decisions.items()]
    out += [{"name": n, "unit": "s", "status": "pass", "value": v} for n, v in timings.items()]
    return out


class NamingTest(unittest.TestCase):
    def test_labels_and_names(self):
        self.assertEqual([ce.level_label(v) for v in (LO, -0.0095, 0.0, 0.0095, HI)],
                         ["m100", "m095", "p000", "p095", "p100"])
        self.assertEqual(ce.measurement_name("b", "dn", "repeat", 0.005), "b_dn2_p050")
        self.assertEqual(ce.trial_levels("up")[0], LO)
        self.assertEqual(ce.trial_levels("dn")[0], HI)
        self.assertEqual(len(ce.trial_levels("up")), 41)

    def test_trials_are_four_cycles_and_follow_each_other(self):
        self.assertEqual(ce.trial_start("up", 0), 0)
        self.assertEqual(ce.trial_start("up", 40), 160)
        self.assertEqual(ce.trial_start("dn", 0), 164)
        self.assertEqual(ce.trial_start("dn", 40), 324)
        self.assertEqual(ce.prior_decision("dn"), 1)


class BracketTest(unittest.TestCase):
    def test_closed_bracket(self):
        levels = ce.trial_levels("up")
        decisions = [0] * 21 + [1] * 20
        self.assertEqual(ce.bracket(levels, decisions, 0), (0.0, 0.0005))
        self.assertEqual(ce.bracket(levels[::-1], [1] * 20 + [0] * 21, 1), (0.0005, 0.0))

    def test_open_sides(self):
        levels = ce.trial_levels("up")
        self.assertEqual(ce.bracket(levels, [1] * 41, 0), (None, LO))  # changed at the first level
        self.assertEqual(ce.bracket(levels, [0] * 41, 0), (HI, None))  # never changed


class FiguresTest(unittest.TestCase):
    def evaluate(self, decisions):
        return ce.evaluate({**TIMINGS, **decisions})

    def test_ideal_comparator_brackets_both_directions_and_passes(self):
        m = self.evaluate(model(0.0005, 0.0))
        for dut in ce.DUTS:
            self.assertEqual((m[f"{dut}_up_hold_v"], m[f"{dut}_up_reverse_v"]), (0.0, 0.0005))
            self.assertEqual((m[f"{dut}_dn_reverse_v"], m[f"{dut}_dn_hold_v"]), (0.0, 0.0005))
            self.assertEqual(m[f"{dut}_open_sides"], 0)
            self.assertAlmostEqual(m[f"{dut}_offset_lo_v"], 0.0)
            self.assertAlmostEqual(m[f"{dut}_offset_hi_v"], 0.0005)
            self.assertAlmostEqual(m[f"{dut}_hysteresis_lo_v"], -0.0005)
            self.assertAlmostEqual(m[f"{dut}_hysteresis_hi_v"], 0.0005)
            for k in ("up", "dn"):
                self.assertEqual(m[f"{dut}_{k}_trip_error_max_v"], 0.0)
                self.assertEqual(m[f"{dut}_{k}_repeat_error_max_v"], 0.0)
                self.assertEqual(m[f"{dut}_{k}_prior_failures"], 0)

    def test_offset_beyond_the_limit_is_bracketed(self):
        m = self.evaluate(model(-0.0025, -0.0035))
        self.assertEqual((m["a_up_hold_v"], m["a_up_reverse_v"]), (-0.003, -0.0025))
        self.assertEqual((m["a_dn_reverse_v"], m["a_dn_hold_v"]), (-0.0035, -0.003))
        self.assertAlmostEqual(m["a_offset_lo_v"], -0.00325)
        self.assertAlmostEqual(m["a_offset_hi_v"], -0.00275)
        self.assertEqual(m["a_open_sides"], 0)
        self.assertEqual(m["a_up_trip_error_max_v"], 0.0025)
        self.assertEqual(m["a_dn_trip_error_max_v"], 0.003)  # it keeps decision 1 down to -3 mV

    def test_stuck_decision_opens_a_side_and_leaves_its_bounds_unavailable(self):
        m = self.evaluate(model(0.0005, None))
        self.assertEqual((m["b_dn_reverse_v"], m["b_dn_hold_v"]), (None, LO))
        self.assertEqual(m["b_open_sides"], 1)
        # the dn trip point is below -10 mV, with no lower bound
        self.assertIsNone(m["b_offset_lo_v"])
        self.assertIsNone(m["b_hysteresis_hi_v"])
        self.assertAlmostEqual(m["b_offset_hi_v"], (0.0005 + LO) / 2)
        self.assertAlmostEqual(m["b_hysteresis_lo_v"], -LO)
        self.assertEqual(m["b_dn_trip_error_max_v"], HI)

    def test_a_trip_point_beyond_the_range_is_not_moved_to_its_end(self):
        m = self.evaluate(model(0.0005, -0.025))
        self.assertIsNone(m["a_offset_lo_v"])
        self.assertIsNone(m["a_hysteresis_hi_v"])
        # the bounds that remain contain the model's -12.25 mV offset and 25.5 mV hysteresis
        self.assertGreaterEqual(m["a_offset_hi_v"], -0.01225)
        self.assertLessEqual(m["a_hysteresis_lo_v"], 0.0255)

    def test_several_crossings_make_the_threshold_ambiguous(self):
        decisions = model(0.0, 0.0)
        decisions[ce.measurement_name("a", "up", "trip", -0.0045)] = 1
        m = self.evaluate(decisions)
        self.assertEqual(m["a_up_transitions"], 3)
        self.assertEqual((m["a_up_reverse_v"], m["a_up_last_change_v"]), (-0.0045, 0.0))
        for name in ("offset_lo", "offset_hi", "hysteresis_lo", "hysteresis_hi"):
            self.assertIsNone(m[f"a_{name}_v"])
            self.assertIsNotNone(m[f"b_{name}_v"])

    def test_reads_between_the_valid_levels_are_unresolved(self):
        m = self.evaluate({k: 0.51 if v else 0.49 for k, v in model(0.0005, 0.0).items()})
        for dut in ce.DUTS:
            for k in ("up", "dn"):
                self.assertEqual(m[f"{dut}_{k}_unresolved"], 3 * 41)
                self.assertEqual(m[f"{dut}_{k}_prior_failures"], 41)
                self.assertIsNone(m[f"{dut}_{k}_hold_v"])
            self.assertIsNone(m[f"{dut}_offset_lo_v"])
            self.assertEqual(m[f"{dut}_open_sides"], 0)
        self.assertEqual(self.evaluate({k: 0.9 if v else 0.1 for k, v in model(0.0, 0.0).items()})["a_up_unresolved"], 0)

    def test_repeat_reverts_and_prior_failures_are_counted(self):
        m = self.evaluate(model(0.0, 0.0, reverts=(-0.005, 0.01, 0.02), prior_failures=(("up", 3), ("dn", 0))))
        for dut in ce.DUTS:
            self.assertEqual(m[f"{dut}_up_repeat_reverts"], 2)  # 0.02 is not a level
            self.assertEqual(m[f"{dut}_up_repeat_error_max_v"], 0.01)
            self.assertEqual(m[f"{dut}_dn_repeat_error_max_v"], 0.01)
            self.assertEqual(m[f"{dut}_up_prior_failures"], 1)
            self.assertEqual(m[f"{dut}_dn_prior_failures"], 1)

    def test_unread_decision_is_an_error(self):
        m = model(0.0, 0.0)
        del m["b_dn1_p000"]
        with self.assertRaisesRegex(ce.MissingObservation, "b_dn1_p000"):
            self.evaluate(m)

    def test_strobe_timings_pass_through(self):
        m = self.evaluate(model(0.0, 0.0))
        self.assertEqual({k: m[k] for k in ce.STROBE}, TIMINGS)


class DeckTest(unittest.TestCase):
    def readings(self, text):
        """``[(time in ns, dv in V)]`` of the deck's ``Vdv`` card."""
        body = text.split("Vdv dv 0 PWL(", 1)[1].split("+ )", 1)[0]
        tokens = body.replace("+", " ").split()
        return [(float(t[:-1]), float(v)) for t, v in zip(tokens[::2], tokens[1::2])]

    def test_every_cycle_carries_its_level_when_it_is_strobed_and_read(self):
        deck = trip_bench.deck()
        points = self.readings(deck)
        levels = trip_bench.cycle_levels()
        self.assertEqual(len(points), 2 * (len(levels) - 1) + 1)  # the last point is kept
        self.assertEqual(len(levels), ce.TRIAL_CYCLES * 2 * len(ce.LEVELS_V))
        for cycle, level in enumerate(levels):
            # dv is held from MOVE_S + MOVE_EDGE_S into the cycle to the next cycle's MOVE_S
            held = [v for t, v in points if cycle * 244.140625 + 1.0 <= t <= (cycle + 1) * 244.140625 + 0.5]
            self.assertTrue(held, f"no point holds cycle {cycle}")
            self.assertTrue(all(v == level for v in held), (cycle, held, level))
            read = trip_bench.read_time(cycle) * 1e9
            value = [v for t, v in points if t <= read][-1]
            self.assertEqual(value, level)

    def test_two_comparators_share_the_input_and_take_different_strobes(self):
        deck = trip_bench.deck()
        self.assertEqual(deck.count("0 sd_comparator\n"), 2)
        self.assertIn("Xduta inp inn clk_a qa qba vdd 0 sd_comparator", deck)
        self.assertIn("Xdutb inp inn phi1 qb qbb vdd 0 sd_comparator", deck)
        self.assertIn("Vclka clka 0 PULSE(0 1 10.000000n 0.500000n 0.500000n 121.570312n 244.140625n)", deck)
        self.assertIn("Vclkb clkb 0 PULSE(0 1 20.000000n 0.200000n 0.200000n 121.870312n 244.140625n)", deck)
        self.assertIn("Xck clk_b phi1 phi1b phi1d phi1db phi2 phi2b phi2d phi2db vdd 0 sd_clkgen", deck)
        self.assertEqual(deck.count(" 0 200f"), 8)
        saved = deck.split(".save ", 1)[1].splitlines()[0]
        for vector in ("v(clka)", "v(clkb)", "v(p1n)", "v(qan)", "v(qbn)"):
            self.assertIn(vector, saved)
        for m in trip_bench.measurements():
            for vector in ("v(qan)", "v(qbn)", "v(clka)", "v(clkb)", "v(p1n)"):
                if vector in m["spice"]:
                    self.assertIn(vector, saved)

    def test_measurements_read_each_trial_three_times_on_both_duts(self):
        meas = trip_bench.measurements()
        self.assertEqual(len(meas), 2 * 2 * 41 * 3 + len(ce.STROBE))
        self.assertEqual(len({m["name"] for m in meas}), len(meas))
        for dut in ce.DUTS:
            for direction, _ in ce.DIRECTIONS:
                for index, level in enumerate(ce.trial_levels(direction)):
                    start = ce.trial_start(direction, index)
                    for read in range(3):
                        name = ce.measurement_name(dut, direction, ce.READS[read], level)
                        m = next(m for m in meas if m["name"] == name)
                        self.assertEqual(m["spice"], f".meas tran {name} FIND v(q{dut}n) "
                                                     f"AT={trip_bench.ns(trip_bench.read_time(start + 1 + read))}")
        self.assertEqual({m["unit"] for m in meas}, {"ratio", "s"})
        self.assertEqual([m["name"] for m in meas[-4:]], list(ce.STROBE))

    def test_request_covers_the_grid_and_stays_under_the_job_ceiling(self):
        request = trip_bench.request()
        self.assertEqual(request["corners"], {"process": ["typical", "ff", "ss", "fs", "sf"],
                                              "supply_v": {"vdd": [2.97, 3.3, 3.63]}, "temperature_c": [-40, 27, 125]})
        # 0.05 ns: at 0.5 and 0.1 ns the decision of the ideal-strobe DUT depends on the step
        self.assertEqual(request["analysis"], {"kind": "tran", "args": "0.5n 80078.125000n 0 0.050000n"})
        self.assertEqual(request["batch"]["capacity_wait_s"], 600)
        # one job holds at most five units over five workers: its bound covers one unit's timeout
        self.assertLessEqual(request["options"]["timeout_s"], request["batch"]["job_timeout_s"])
        self.assertLessEqual(request["batch"]["max_units_per_job"], request["options"]["max_workers"])
        self.assertEqual(request["options"]["waveforms"], False)

    def test_committed_deck_and_request_are_what_the_script_writes(self):
        deck, request = trip_bench.files()
        self.assertEqual(trip_bench.DECK.read_text(), deck)
        self.assertEqual(trip_bench.REQUEST.read_text(), request)
        self.assertEqual(hashlib.sha256(deck.encode()).hexdigest(),
                         hashlib.sha256(trip_bench.DECK.read_bytes()).hexdigest())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(trip_bench.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
