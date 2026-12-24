"""
Not run by pytest, since it needs a real Maya. Run this in Maya's script editor.
Warning: it starts a new scene, without saving the current one.
"""

import datafix.ui.validator
from datafix_maya.sample_sessions import meshes

meshes.create_test_scene()
session = meshes.setup_datafix_session()
session.run()
print(session.report())

window = datafix.ui.validator.show(session=session)
