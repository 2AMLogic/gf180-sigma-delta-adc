"""PDK-free consistency of the committed netlists with the schematics.

CI has no xschem, so this is not ``klt netlist --check``.  It catches the
common drift: a device or instance added to or removed from a schematic
without the netlist being regenerated.
"""

import re
import unittest
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[2] / "design"


def schematic_instances(path):
    names = re.findall(r"^C \{(?!devices/)[^}]*\} [^{]*\{name=(\w+)", path.read_text(), re.M)
    return sorted(names)


def netlist_instances(text, cell):
    body = re.search(rf"^\.subckt {cell} .*?^\.ends", text, re.M | re.S).group(0)
    return sorted(line.split()[0][1:] for line in body.splitlines() if line.startswith("X"))


class NetlistTest(unittest.TestCase):
    def test_netlists_hold_every_schematic_instance(self):
        netlists = sorted((DESIGN / "netlist").glob("*.spice"))
        self.assertTrue(netlists)
        for net in netlists:
            text = net.read_text()
            for cell in re.findall(r"^\.subckt (\w+)", text, re.M):
                with self.subTest(netlist=net.name, cell=cell):
                    self.assertEqual(netlist_instances(text, cell),
                                     schematic_instances(DESIGN / f"{cell}.sch"))


if __name__ == "__main__":
    unittest.main()
