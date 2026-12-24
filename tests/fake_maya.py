"""
A small fake of maya.cmds, maya.api.OpenMaya and pymel.core, so tests run without Maya.

It only supports what datafix_maya uses, and follows the official docs of the commands:
https://help.autodesk.com/cloudhelp/2024/ENU/Maya-Tech-Docs/CommandsPython/
Passing tests prove our Python logic, not that Maya behaves like this fake.
"""

import re
import sys
import types

# node type: parent type. from the "Parents" field in the Maya node docs
PARENT_TYPES = {
    "transform": None,
    "joint": "transform",
    "mesh": None,
    "camera": None,
    "polyBase": None,
    "polyCube": "polyBase",
    "polyTweak": "polyBase",
    "geometryFilter": None,
    "skinCluster": "geometryFilter",
    "blendShape": "geometryFilter",
    "groupId": None,
    "groupParts": None,
    "transformGeometry": None,
    "deleteComponent": None,
    "polySeparate": None,
    "createColorSet": None,
    "deleteColorSet": None,
    "createUVSet": None,
    "deleteUVSet": None,
    "nCloth": None,
    "animCurve": None,
    "animCurveTL": "animCurve",
    "lambert": None,
    "file": None,
    "objectSet": None,
    "shadingEngine": "objectSet",
}


def is_type(node_type, wanted):
    while node_type:
        if node_type == wanted:
            return True
        node_type = PARENT_TYPES[node_type]
    return False


class Scene:
    def __init__(self):
        self.clear()

    def clear(self):
        self.nodes = {}  # name: type
        self.intermediate = set()  # names of intermediate shapes
        self.history = {}  # mesh: names of upstream nodes
        self.faces = {}  # mesh: vertex count per face
        self.xforms = {}  # transform: {translation, rotation, scale}
        self.inputs = {}  # node: names of connected source nodes
        self.selection = []
        self.select_kwargs = {}

    def add(self, name, node_type):
        self.nodes[name] = node_type
        return name

    def add_mesh(self, transform, faces=(4,), history=(), **xform):
        """add a transform with a mesh shape, returns the shape. history: {name: type}"""
        self.add(transform, "transform")
        self.xforms[transform] = {"translation": [0, 0, 0], "rotation": [0, 0, 0], "scale": [1, 1, 1], **xform}
        shape = self.add(f"{transform}|{transform.split('|')[-1]}Shape", "mesh")
        self.faces[shape] = list(faces)
        for name, node_type in dict(history).items():
            self.add(name, node_type)
        self.history[shape] = list(history)
        return shape

    # ---------------- commands ----------------

    def ls(self, *names, type=None, long=False, flatten=False, noIntermediate=False, materials=False, mat=False):
        if names and isinstance(names[0], (list, tuple)):
            names = names[0]
        if flatten:
            result = []
            for name in names:
                match = re.match(r"(.+\.vtx)\[(\d+):(\d+)\]$", name)
                result += [f"{match[1]}[{i}]" for i in range(int(match[2]), int(match[3]) + 1)]
            return result
        wanted_types = [type] if isinstance(type, str) else type
        for wanted in wanted_types or []:
            if wanted not in PARENT_TYPES:
                raise RuntimeError(f"Unknown object type: {wanted}")
        result = [n for n in (names or self.nodes) if n in self.nodes]
        if wanted_types:
            result = [n for n in result if any(is_type(self.nodes[n], wanted) for wanted in wanted_types)]
        if noIntermediate:
            result = [n for n in result if n not in self.intermediate]
        if materials or mat:
            result = [n for n in result if self.nodes[n] == "lambert"]
        return result

    def listHistory(self, name):
        # docs: for a transform, the history of its shape is returned
        shapes = [n for n in self.history if n.rpartition("|")[0] == str(name)]
        shape = shapes[0] if shapes else str(name)
        return [shape] + self.history.get(shape, [])

    def listRelatives(self, names, parent=False, fullPath=False):
        assert names, "Maya falls back to the selection"
        assert parent and fullPath, "not supported by this fake"
        return [n.rpartition("|")[0] for n in names]

    def listConnections(self, names, source=True, destination=True, type=None):
        names = [names] if isinstance(names, str) else names
        found = [source_node for n in names for source_node in self.inputs.get(n, [])]
        return [n for n in found if is_type(self.nodes[n], type)] or None  # Maya returns None if there are none

    def delete(self, name, constructionHistory=False):
        assert constructionHistory, "not supported by this fake"
        for node in self.history[name]:
            self.nodes.pop(node, None)
        self.history[name] = []

    def select(self, names, **kwargs):
        self.selection = names if isinstance(names, list) else [names]
        self.select_kwargs = kwargs

    def xform(self, name, query=False, worldSpace=False, **kwargs):
        if query:
            return self.xforms[name][next(iter(kwargs))]
        self.xforms[name].update({key: list(value) for key, value in kwargs.items()})

    def objExists(self, name):
        return str(name) in self.nodes

    def polyEvaluate(self, name, face=False):
        return len(self.faces[str(name)])

    def polyListComponentConversion(self, component, fromFace=False, toVertex=False):
        mesh, index = re.match(r"(.+)\.f\[(\d+)\]$", component).groups()
        return [f"{mesh}.vtx[0:{self.faces[mesh][int(index)] - 1}]"]


scene = Scene()
COMMANDS = [name for name in vars(Scene) if not name.startswith("_") and name not in ("clear", "add", "add_mesh")]


class PyMesh:
    """fake pymel.core.nodetypes.Mesh: not a string, but formats to the node name"""

    def __init__(self, name):
        self._name = name

    def __str__(self):
        return self._name


def install():
    def module(name, **attributes):
        new_module = sys.modules[name] = types.ModuleType(name)
        vars(new_module).update(attributes)
        return new_module

    commands = {name: getattr(scene, name) for name in COMMANDS}
    cmds = module("maya.cmds", **commands)
    open_maya = module("maya.api.OpenMaya", MItSelectionList=object, MIntArray=object)
    module("maya", cmds=cmds, api=module("maya.api", OpenMaya=open_maya))

    def pymel_ls(*args, **kwargs):
        result = scene.ls(*args, **kwargs)
        return [PyMesh(n) if scene.nodes.get(n) == "mesh" else n for n in result]

    nodetypes = module("pymel.core.nodetypes", Mesh=PyMesh)
    core = module("pymel.core", nodetypes=nodetypes, **{**commands, "ls": pymel_ls})
    module("pymel", core=core)
