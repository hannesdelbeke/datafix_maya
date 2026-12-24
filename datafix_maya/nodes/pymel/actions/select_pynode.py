from datafix.core import Action
import pymel.core as pm


class SelectNode(Action):
    # required_type = pymel.core.general.PyNode

    def action(self):
        # noExpand: select a set (e.g. a shadingEngine) itself, instead of its members
        pm.select(self.parent.data, noExpand=True)
