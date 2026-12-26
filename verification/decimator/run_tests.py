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
        verdict = "passed"
        for child in case:
            if child.tag in ("failure", "error"):
                verdict = "failed"
            elif child.tag == "skipped":
                verdict = "skipped"
        names[verdict].append(f"{case.get('classname')}.{case.get('name')}")
    return names


def run(module, build_dir, sources=RTL, toplevel="decimator", **kwargs):
    from cocotb_tools.runner import get_runner
    runner = get_runner("icarus")
    runner.build(sources=sources, hdl_toplevel=toplevel, build_dir=build_dir, always=True,
                 build_args=BUILD_ARGS, parameters=kwargs.pop("parameters", {}))
    xml = runner.test(hdl_toplevel=toplevel, test_module=module, build_dir=build_dir, test_dir=HERE, **kwargs)
    return read_results(xml)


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
    env = {"DECIMATOR_CAPTURE_WORDS": str(args.capture)}
    if args.capture_out:
        env["DECIMATOR_CAPTURE_OUT"] = args.capture_out
    versions = tool_versions()
    print("tools:", json.dumps(versions, sort_keys=True))
    status = 0
    if args.test:
        names = run("test_decimator", HERE / "sim_build", testcase=args.test.split(","), extra_env=env)
    else:
        names = run("test_decimator", HERE / "sim_build", extra_env=env)
        control = run("test_narrow_accumulator", HERE / "sim_build_narrow", parameters={"ACC_W": 32})
        caught = bool(control["passed"]) and not control["failed"] and not control["skipped"]
        print(f"control ACC_W=32: {'the wrapped accumulator was caught by the comparison' if caught else 'NOT CAUGHT'} "
              f"({control})")
        status |= 0 if caught else 1
        files = cs.paths(args.capture)
        cs.write_hex(cs.bitstream(cs.capture_clocks(args.capture)), files["bits"])
        cap = run("test_capture", HERE / "sim_build_capture", sources=CAPTURE_SOURCES, toplevel="decimator_capture",
                  extra_env=env, plusargs=[f"+bits={files['bits']}", f"+count={cs.capture_clocks(args.capture)}",
                                           f"+words_out={files['words']}", f"+edges_out={files['edges']}"])
        for k in names:
            names[k] += cap[k]
    for k in ("passed", "failed", "skipped"):
        print(f"{k}: {len(names[k])}" + (f" {names[k]}" if k != "passed" or len(names[k]) < 12 else ""))
        if k != "passed":
            status |= 1 if names[k] else 0
    print("regression:", "PASS" if status == 0 else "FAIL")
    return status


if __name__ == "__main__":
    sys.exit(main())
