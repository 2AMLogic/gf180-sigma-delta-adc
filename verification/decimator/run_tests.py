#!/usr/bin/env python3
"""Build the RTL with Icarus Verilog and run the cocotb + Icarus regressions.

    uv run --no-project --with cocotb==2.1.0 --with numpy==2.5.5 --with scipy==1.18.1 --with mpmath==1.4.1 \\
        python -B verification/decimator/run_tests.py                                  # CI regression (2^11-word capture)
    ... python -B verification/decimator/run_tests.py --capture 131072 --capture-out <dir>
                                                                                         # + the full 2^17-word spectral capture
    ... python -B verification/decimator/run_tests.py --test tone_gain_matches_analytic_response

Exit 0 when every test of test_decimator.py and test_capture.py passes and the
ACC_W = 32 control of test_narrow_accumulator.py reports that the comparison
caught the wrapped accumulator. Evidence label: simulated RTL (cocotb + Icarus),
no timing.
"""
import argparse
import json
import os
import pathlib
import platform
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

import capture_stim as cs  # noqa: E402

RTL = [REPO / "rtl" / "decimator.v", REPO / "rtl" / "decimator_coef.v"]
BUILD_ARGS = ["-g2012", "-Wall"]
CAPTURE_SOURCES = RTL + [HERE / "tb_capture.v"]
DECIMATOR_TESTS = (
    "mixed_stream_matches_model_every_clock",
    "periodic_orbit_phase_matches_reset_alignment",
    "dc_step_saturates_without_wrap",
    "periodic_patterns_give_the_dc_codes",
    "strobe_schedule_reset_and_first_retained_word",
    "second_reset_during_active_operation",
    "encoder_rounding_ties_and_saturation",
    "stream_comparison_detects_errors",
    "tone_gain_matches_analytic_response",
)
CONTROL_TESTS = ("wrapped_accumulator_is_caught",)
CAPTURE_TESTS = ("spectral_capture_minus3dbfs_1khz",)


def tool_versions():
    out = {"python": platform.python_version()}
    try:
        first = subprocess.run(["iverilog", "-V"], capture_output=True, text=True, check=True).stdout.splitlines()[0]
        out["icarus"] = first.strip()
    except (OSError, subprocess.CalledProcessError, IndexError):
        out["icarus"] = "iverilog not found"
    for name in ("cocotb", "numpy"):
        try:
            out[name] = __import__(name).__version__
        except ImportError:
            out[name] = "missing"
    return out


def read_results(xml_path):
    """{passed, failed, skipped} test names from a cocotb results.xml."""
    names = {"passed": [], "failed": [], "skipped": []}
    for case in ET.parse(xml_path).getroot().iter("testcase"):
        tags = {child.tag for child in case}
        if tags & {"failure", "error"}:
            verdict = "failed"
        elif "skipped" in tags:
            verdict = "skipped"
        else:
            verdict = "passed"
        names[verdict].append(f"{case.get('classname')}.{case.get('name')}")
    return names


def verify_results(module, expected_tests, names):
    expected = {f"{module}.{name}" for name in expected_tests}
    passed = set(names["passed"])
    missing = expected - passed
    unexpected = passed - expected
    print(f"{module} passed: {len(names['passed'])}/{len(expected)}")
    if missing or unexpected or names["failed"] or names["skipped"] or len(names["passed"]) != len(expected):
        print(f"{module}: missing passing results {sorted(missing)}, unexpected passes {sorted(unexpected)}, "
              f"failed: {names['failed']}, skipped: {names['skipped']}")
        return False
    return True


def run(module, expected_tests, build_dir, sources=RTL, toplevel="decimator", **kwargs):
    from cocotb_tools.runner import get_runner
    runner = get_runner("icarus")
    runner.build(sources=sources, hdl_toplevel=toplevel, build_dir=build_dir, always=True,
                 build_args=BUILD_ARGS, parameters=kwargs.pop("parameters", {}))
    xml = runner.test(hdl_toplevel=toplevel, test_module=module, build_dir=build_dir, **kwargs)
    return verify_results(module, expected_tests, read_results(xml))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--capture", type=int, default=int(os.environ.get("DECIMATOR_CAPTURE_WORDS", "2048")),
                    help="retained PCM words of the -3 dBFS 1 kHz capture (power of two, >= 512; default 2048)")
    ap.add_argument("--capture-out", default=os.environ.get("DECIMATOR_CAPTURE_OUT"),
                    help="directory to receive the capture (pcm_<words>.npy/.json)")
    ap.add_argument("--test", help="run only the named cocotb test(s) of test_decimator.py")
    args = ap.parse_args()
    if args.capture < 512 or args.capture & (args.capture - 1):
        ap.error("--capture must be a power of two >= 512")
    tests = DECIMATOR_TESTS
    selection = {}
    if args.test is not None:
        tests = tuple(name.strip() for name in args.test.split(","))
        unknown = sorted(set(tests) - set(DECIMATOR_TESTS))
        if unknown:
            ap.error(f"unknown test_decimator test(s): {unknown}")
        selection["test_filter"] = r"^test_decimator\.(" + "|".join(map(re.escape, tests)) + ")$"
    versions = tool_versions()
    print("tools:", json.dumps(versions, sort_keys=True))
    passed = run("test_decimator", tests, HERE / "sim_build", **selection)
    if args.test is None:
        caught = run("test_narrow_accumulator", CONTROL_TESTS, HERE / "sim_build_narrow",
                     parameters={"ACC_W": 32})
        print(f"control ACC_W=32: {'the wrapped accumulator was caught by the comparison' if caught else 'NOT CAUGHT'}")
        passed &= caught
        files = cs.paths(args.capture)
        cs.write_hex(cs.bitstream(cs.capture_clocks(args.capture)), files["bits"])
        # The cocotb runner gives the parent environment precedence over extra_env.
        os.environ["DECIMATOR_CAPTURE_WORDS"] = str(args.capture)
        os.environ["DECIMATOR_CAPTURE_OUT"] = str(pathlib.Path(args.capture_out).resolve()) if args.capture_out else ""
        passed &= run("test_capture", CAPTURE_TESTS, cs.BUILD, sources=CAPTURE_SOURCES, toplevel="decimator_capture",
                      plusargs=[f"+bits={files['bits']}", f"+count={cs.capture_clocks(args.capture)}",
                                f"+words_out={files['words']}", f"+edges_out={files['edges']}"])
    print("regression:", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
