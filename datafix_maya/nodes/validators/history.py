from datafix.core import Validator, Action
import maya.cmds as cmds


# History that is safe to delete, the shape keeps its current look.
# An allow list, so unknown nodes (skinCluster, blendShape, nCloth, plugin nodes, ...) are never deleted by accident.
SAFE_HISTORY_TYPES = [
    "polyBase",  # base type of all polygon creators & modifiers, e.g. polyCube, polyExtrudeFace
    "polySeparate",
    "transformGeometry",  # freeze transforms
    "deleteComponent",
    "createColorSet",
    "deleteColorSet",
    "createUVSet",
    "deleteUVSet",
    "groupId",
    "groupParts",
    "mesh",
]


class ClearHistory(Action):
    """delete construction history, refuses if this would also delete a deformer (e.g. a skinCluster) or animation"""

    is_fix = True

    def action(self):
        data = self.parent.data
        history = cmds.ls(cmds.listHistory(data))
        safe = cmds.ls(history, type=SAFE_HISTORY_TYPES)
        unsafe = [node for node in history if node not in safe]
        unsafe += cmds.listConnections(history, source=True, destination=False, type="animCurve") or []
        if unsafe:
            raise Exception(f"Didn't delete the history of {data}, since it contains more than modeling: {unsafe}")
        cmds.delete(data, constructionHistory=True)


class HistoryValidator(Validator):
    """check if the node has deleted its construction history"""
    child_actions = [ClearHistory]

    def validate(self, data):
        """data: long meshname, or long material name, or ..."""
        if len(cmds.listHistory(data)) > 1:
            raise Exception('Node has construction history')
