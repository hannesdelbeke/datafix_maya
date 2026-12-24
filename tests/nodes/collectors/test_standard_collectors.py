from datafix.core import Session


def test_collector(scene):
    """Test to ensure that the collector works as expected.
    a simple test to check a random collector (MeshCollector)"""
    from datafix_maya.nodes.collectors import MeshCollector

    scene.add_mesh("|a")
    scene.add_mesh("|b")

    session = Session()
    collector = MeshCollector(session)
    session.run()

    assert [x.data for x in collector.children] == ["|a|aShape", "|b|bShape"]
    assert [x.name for x in collector.children] == ["aShape", "bShape"]
