import pytest
from datafix.core import NodeState, Session

from datafix_maya.nodes.collectors import MeshCollector, TransformCollector
from datafix_maya.nodes.collectors.standard import FileCollector, LambertCollector, ShadingEngineCollector
from datafix_maya.nodes.validators.history import HistoryValidator
from datafix_maya.nodes.validators.ngons import NgonValidator
from datafix_maya.nodes.validators.zero_transforms import ZeroTransformsValidator


def run(*node_classes):
    session = Session()
    nodes = [session.append(node_class) for node_class in node_classes]
    session.run()
    return (session, *nodes)


def test_report_has_no_color_codes(scene):
    """Maya's script editor shows them as raw text"""
    scene.add_mesh("|cube")
    session, *_ = run(MeshCollector, NgonValidator)
    assert "succeed" in session.report()
    assert "\033" not in session.report()


def test_ngons(scene):
    scene.add_mesh("|good", faces=[4, 3])
    bad = scene.add_mesh("|bad", faces=[4, 5])
    _, _, validator = run(MeshCollector, NgonValidator)
    assert [result.state for result in validator.children] == [NodeState.SUCCEED, NodeState.FAIL]

    validator.children[1].actions[0].run()
    assert scene.selection == [f"{bad}.f[1]"]


def test_pymel_ngons(scene):
    from datafix_maya.nodes.pymel.collectors.pynodes import MeshCollector as PymelMeshCollector
    from datafix_maya.nodes.pymel.validators.no_ngons import NgonValidator as PymelNgonValidator

    scene.add_mesh("|good", faces=[4, 3])
    bad = scene.add_mesh("|bad", faces=[4, 5])
    _, _, validator = run(PymelMeshCollector, PymelNgonValidator)
    assert [result.state for result in validator.children] == [NodeState.SUCCEED, NodeState.FAIL]
    assert f"{bad}.f[1]" in validator.children[1].message


def test_pymel_deformer_collector(scene):
    """Maya has no node type named 'deformer', all deformers inherit from geometryFilter"""
    from datafix_maya.nodes.pymel.collectors.pynodes import DeformerCollector

    scene.add("skinCluster1", "skinCluster")
    _, collector = run(DeformerCollector)
    assert [node.data for node in collector.children] == ["skinCluster1"]


# ---------------- history ----------------


def test_fix_deletes_modeling_history(scene):
    shape = scene.add_mesh("|cube", history={"polyCube1": "polyCube", "groupParts1": "groupParts"})
    session, _, validator = run(MeshCollector, HistoryValidator)
    assert validator.state == NodeState.FAIL

    actions = session.fix()
    assert [action.state for action in actions] == [NodeState.SUCCEED]
    assert scene.history[shape] == []
    assert validator.state == NodeState.SUCCEED


@pytest.mark.parametrize("node_type", ["skinCluster", "blendShape", "nCloth"])
def test_fix_refuses_to_delete_other_history(scene, node_type):
    """deleting all history also deletes the skin of a rigged mesh"""
    history = {"important1": node_type, "polyCube1": "polyCube"}
    shape = scene.add_mesh("|rigged", history=history)
    session, _, validator = run(MeshCollector, HistoryValidator)

    (action,) = session.fix()
    assert action.state == NodeState.FAIL
    assert "important1" in action.message
    assert scene.history[shape] == list(history)
    assert validator.state == NodeState.FAIL


def test_fix_refuses_to_delete_animated_history(scene):
    shape = scene.add_mesh("|cube", history={"polyCube1": "polyCube"})
    scene.inputs["polyCube1"] = [scene.add("polyCube1_width", "animCurveTL")]
    session, *_ = run(MeshCollector, HistoryValidator)

    (action,) = session.fix()
    assert action.state == NodeState.FAIL
    assert "polyCube1_width" in action.message
    assert scene.history[shape] == ["polyCube1"]


# ---------------- transforms ----------------


def test_fix_all_does_not_move_assets(scene):
    scene.add_mesh("|cube", translation=[5, 0, 0])
    session, _, validator = run(TransformCollector, ZeroTransformsValidator)
    assert validator.state == NodeState.FAIL

    assert session.fix() == []
    assert scene.xforms["|cube"]["translation"] == [5, 0, 0]

    # still available as a manual action
    validator.children[0].actions[0].run()
    session.run()
    assert validator.state == NodeState.SUCCEED


def test_zero_transforms_ignores_float_noise(scene):
    """world space values are calculated, so they are rarely exactly 0 or 1"""
    noise = 1e-14
    scene.add_mesh("|cube", translation=[noise, 0, 0], rotation=[0, -noise, 0], scale=[1 + noise, 1, 1])
    scene.add_mesh("|moved", translation=[0.001, 0, 0])
    _, _, validator = run(TransformCollector, ZeroTransformsValidator)
    assert [result.state for result in validator.children] == [NodeState.SUCCEED, NodeState.FAIL]


def test_sample_session_validates_transforms(scene):
    from datafix_maya.sample_sessions.meshes import setup_datafix_session

    scene.add("|persp", "transform")  # the default cameras are never at the origin
    scene.xforms["|persp"] = {"translation": [28, 21, 28], "rotation": [0, 0, 0], "scale": [1, 1, 1]}
    shape = scene.add_mesh("|cube", history={"polyCube1": "polyCube"}, translation=[5, 0, 0])
    scene.intermediate.add(scene.add(f"{shape}Orig", "mesh"))

    session = setup_datafix_session()
    session.run()
    assert [result.data for result in session["ZeroTransformsValidator"].children] == ["|cube"]
    assert session["ZeroTransformsValidator"].state == NodeState.FAIL
    # the history of a transform is the history of its shape, don't report it twice
    failed = [r.data for r in session["HistoryValidator"].children if r.state == NodeState.FAIL]
    assert failed == [shape]


# ---------------- materials & sets ----------------


def test_material_adapter(scene):
    from datafix.core import Validator
    from datafix_maya.nodes.adapters import MaterialAdapter
    from datafix_maya.types import Material

    class MaterialValidator(Validator):
        required_type = Material

        def validate(self, data):
            assert type(data) is Material

    scene.add("lambert1", "lambert")
    scene.add("file1", "file")
    session, *_, validator = run(LambertCollector, FileCollector, MaterialValidator)
    assert validator.state == NodeState.SKIPPED  # adapting is opt-in

    session.register_adapter(MaterialAdapter())
    session.run()
    # a texture isn't a material
    assert [result.data for result in validator.children] == ["lambert1"]
    assert validator.state == NodeState.SUCCEED


@pytest.mark.parametrize("use_pymel", [False, True])
def test_select_shading_engine_selects_the_set_itself(scene, use_pymel):
    """by default Maya selects the members of a set instead"""
    from datafix_maya.nodes.pymel.collectors.pynodes import MaterialCollector

    scene.add("blinn1SG", "shadingEngine")
    _, collector = run(MaterialCollector if use_pymel else ShadingEngineCollector)
    collector.children[0].actions[0].run()
    assert scene.selection == ["blinn1SG"]
    assert scene.select_kwargs.get("noExpand") is True
