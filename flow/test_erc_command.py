import json
import shlex
import unittest
from pathlib import Path


FLOW = Path(__file__).resolve().parent


class ErcCommandTest(unittest.TestCase):
    def test_rerun_commands_use_repository_root_paths(self):
        par = json.loads((FLOW / "request-par.json").read_text(encoding="utf-8"))
        gds = Path("flow") / par["outputs"]["dir"] / f"{par['hdl_toplevel']}.gds"
        spec = json.loads((FLOW / "erc-supply.json").read_text(encoding="utf-8"))
        readme = (FLOW / "README.md").read_text(encoding="utf-8").replace("\\\n", "")
        readme_command = next(line for line in readme.splitlines() if line.startswith("klt erc "))
        comment_command = spec["_comment"].split("Re-run: ", 1)[1]

        args = shlex.split(comment_command)
        self.assertEqual(args[:4], ["klt", "erc", gds.as_posix(), "flow/erc-supply.json"])
        self.assertEqual(args, shlex.split(readme_command))


if __name__ == "__main__":
    unittest.main()
