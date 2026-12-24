# datafix_maya

[Datafix](https://github.com/hannesdelbeke/datafix) nodes to validate assets in Maya. Still work in progress.

- **collectors** find data in the scene: a collector for every Maya node type (e.g. `MeshCollector`, `TransformCollector`), and for materials
- **validators** check that data: ngons, construction history, zeroed transforms, and if the scene has a mesh
- **actions** select, or fix the data that failed

## install

Install in Maya's Python with [mayapy](https://help.autodesk.com/view/MAYAUL/2024/ENU/?guid=GUID-72A245EC-CDB4-46AB-BEE0-4BBBF9791627). Install datafix from GitHub, the version on PyPI is too old.

```
mayapy -m pip install git+https://github.com/hannesdelbeke/datafix.git
mayapy -m pip install git+https://github.com/hannesdelbeke/datafix_maya.git
```

The nodes in `datafix_maya.nodes.pymel` also need [PyMEL](https://github.com/LumaPictures/pymel).

## quickstart

Run this in Maya's script editor, to check all meshes in your scene:

```python
import datafix.ui.validator
from datafix.core import Session
from datafix_maya.nodes.collectors import MeshCollector
from datafix_maya.nodes.validators.history import HistoryValidator
from datafix_maya.nodes.validators.ngons import NgonValidator

session = Session()
session.append(MeshCollector)
session.append(NgonValidator)
session.append(HistoryValidator)

session.run()
print(session.report())

datafix.ui.validator.show(session=session)  # or use the UI
```

See `datafix_maya/sample_sessions/meshes.py` for a sample that also creates a test scene.

## fixes

`Fix All` in the UI (or `session.fix()`) only runs actions that are safe to run on many assets at once. Right-click a result to run the other actions.

- `ClearHistory` runs in Fix All. It refuses if the history contains more than modeling, e.g. a skinCluster, blendShape or animation.
- `ZeroTransformsAction` doesn't run in Fix All, since it moves the asset. It doesn't freeze the transforms.

## materials

Validators with `required_type = Material` check the results of `MaterialsCollector` and `AppliedMaterialsCollector`. To also check materials collected by node type, e.g. with `LambertCollector`, run `session.register_adapter(MaterialAdapter())`.

## development

The tests use a fake Maya (`tests/fake_maya.py`), so they run without Maya. They don't prove that Maya itself behaves the same, use `tests/manual_test.py` to test in Maya.

```
git clone https://github.com/hannesdelbeke/datafix_maya.git
cd datafix_maya
pip install git+https://github.com/hannesdelbeke/datafix.git
pip install pytest -e .
python -m pytest
```
