"""test the parts of the repo that don't need a scene"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_importing_types_does_not_print_or_need_maya():
    """it used to query and print all ~1300 node types on every import"""
    result = subprocess.run(
        [sys.executable, "-c", "import datafix_maya.types"], cwd=str(ROOT), capture_output=True, text=True
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


def test_collector_stubs_are_up_to_date():
    from stubs.generate.collector_stubs import STUB_FILE, get_collector_stubs

    assert STUB_FILE.read_text() == get_collector_stubs()
