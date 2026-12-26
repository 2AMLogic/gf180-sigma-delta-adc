import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from record_subblocks import mim_sections  # noqa: E402


def request(*process):
    return {"corners": {"process": list(process)}}


class MimSectionsTest(unittest.TestCase):
    def test_sections_are_collected_over_corners(self):
        r = request({"sections": ["typical", "mimcap_typical"]},
                    {"sections": ["ff", "mimcap_typical"]})
        self.assertEqual(mim_sections(r), ["mimcap_typical"])

    def test_a_corner_without_a_mim_section_is_an_error(self):
        for bad in ("typical", {"sections": ["ff"]}):
            with self.assertRaises(ValueError):
                mim_sections(request({"sections": ["mimcap_ss"]}, bad))

    def test_explicit_units_are_read_too(self):
        r = {"corners": {"units": [
            {"process": {"name": "typical", "sections": ["typical", "mimcap_typical"]}},
            {"process": "ss", "sections": None}]}}
        del r["corners"]["units"][1]["sections"]
        r["corners"]["units"][1]["process"] = {"name": "ss", "sections": ["ss", "mimcap_ss"]}
        self.assertEqual(mim_sections(r), ["mimcap_ss", "mimcap_typical"])


if __name__ == "__main__":
    unittest.main()
