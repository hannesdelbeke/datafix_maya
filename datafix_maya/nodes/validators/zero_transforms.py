from datafix.core import Validator, Action
from maya import cmds
from datafix_maya.types import Transform


def is_close(values, expected):
    """world space values are calculated, so ignore float noise like 1e-16"""
    return all(abs(value - expected_value) < 1e-5 for value, expected_value in zip(values, expected))


class ZeroTransformsAction(Action):
    """
    Move the node back to its parent's origin, with no rotation and a scale of 1.
    This is not the same as freezing transforms, which keeps the asset in place.
    """

    name = "Reset Transforms"
    # Not a fix: Fix All would stack all failed assets on top of each other, or break the pose of a rig.
    is_fix = False

    def action(self):
        cmds.xform(self.parent.data, translation=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1))


class ZeroTransformsValidator(Validator):
    """Check if a transform node has zeroed-out transforms."""
    child_actions = [ZeroTransformsAction]
    required_type = Transform

    def validate(self, data):
        translate_values = cmds.xform(data, query=True, translation=True, worldSpace=True)
        rotate_values = cmds.xform(data, query=True, rotation=True, worldSpace=True)
        scale_values = cmds.xform(data, query=True, scale=True, worldSpace=True)

        if not is_close(translate_values, [0, 0, 0]):
            raise Exception(f"{data} has non-zero translation: {translate_values}")
        if not is_close(rotate_values, [0, 0, 0]):
            raise Exception(f"{data} has non-zero rotation: {rotate_values}")
        if not is_close(scale_values, [1, 1, 1]):
            raise Exception(f"{data} has non-default scale: {scale_values}")

