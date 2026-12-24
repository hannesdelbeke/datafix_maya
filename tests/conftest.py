"""install the fake Maya modules before any test imports datafix_maya"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import fake_maya

fake_maya.install()


@pytest.fixture
def scene():
    """an empty fake Maya scene"""
    fake_maya.scene.clear()
    return fake_maya.scene
