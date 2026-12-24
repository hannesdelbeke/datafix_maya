"""run from the repo root: python -m stubs.generate.collector_stubs"""

import inspect
from pathlib import Path
from datafix_maya import types
from datafix_maya.types.standard import _MayaNode

STUB_FILE = Path(__file__).parents[2] / "datafix_maya/nodes/collectors/standard.pyi"


def get_collector_stubs() -> str:
    """the content of the stub file, for the collectors created dynamically in standard.py"""
    output_lines = [
        "from typing import List",
        "from datafix.core.collector import Collector",
        "from datafix_maya.nodes.actions.select_node import SelectNodeByName",
        "from datafix_maya import types",
        "",
        "class _NodeCollector(Collector):",
        "    child_actions: list = [SelectNodeByName]",
        "    def run(self): ...",
        "",
    ]

    for name, obj in inspect.getmembers(types, inspect.isclass):
        if issubclass(obj, _MayaNode) and not name.startswith("_"):
            output_lines.append(f"class {name}Collector(_NodeCollector):")
            output_lines.append(f"    def collect(self) -> List[types.{name}]: ...")
            output_lines.append("")

    return "\n".join(output_lines)


if __name__ == "__main__":
    STUB_FILE.write_text(get_collector_stubs())
    print(f"Stub written to: {STUB_FILE}")
