"""Tests for Scene lifecycle, creation, and basic queries."""



def test_scene_creation(scene):
    """Scene() succeeds, trap_count==0, atom_count==0."""
    assert scene.trap_count == 0
    assert scene.atom_count == 0


def test_scene_clear(scene):
    """Add entities, clear(), verify counts back to 0."""
    scene.add_trap(0.0, 0.0)
    scene.add_atom(1.0, 2.0)
    assert scene.trap_count == 1
    assert scene.atom_count == 1

    scene.clear()
    assert scene.trap_count == 0
    assert scene.atom_count == 0


def test_scene_context_after_clear(scene):
    """clear then add new entities works."""
    scene.add_trap(0.0, 0.0)
    scene.clear()
    assert scene.trap_count == 0

    scene.add_trap(1.0, 1.0)
    scene.add_atom(2.0, 3.0)
    assert scene.trap_count == 1
    assert scene.atom_count == 1


def test_scene_is_not_animating_initially(scene):
    """is_animating is False on a fresh scene."""
    assert scene.is_animating is False


def test_create_trap_grid(scene):
    """create_trap_grid(4, 3) returns 12 trap handles; trap_count==12."""
    traps = scene.create_trap_grid(4, 3, spacing=1.0, origin=(0.0, 0.0))
    assert len(traps) == 12
    assert scene.trap_count == 12
    # Row-major: second trap sits one spacing along +x from the first.
    assert traps[1].position == (1.0, 0.0, 0.0)


def test_create_trap_tensor_grid(scene):
    """tensor grid places a trap at every x×y crossing."""
    traps = scene.create_trap_tensor_grid([0.0, 1.0], [0.0, 1.0, 2.0])
    assert len(traps) == 6
    assert scene.trap_count == 6


def test_scene_repr_no_crash(scene):
    """repr(scene) doesn't crash."""
    r = repr(scene)
    assert "Scene" in r
    assert "0 traps" in r
    assert "0 atoms" in r

    scene.add_trap(0.0, 0.0)
    scene.add_atom(1.0, 2.0)
    r = repr(scene)
    assert "1 traps" in r
    assert "1 atoms" in r


def test_queries_return_every_hit(scene):
    """Hit-test and validation queries don't stop at a fixed buffer size."""
    for i in range(300):
        scene.add_atom(float(i % 20), float(i // 20))
        scene.add_trap(float(i % 20), float(i // 20))
    assert len(scene.atoms_outside(100, 100, 101, 101)) == 300
    assert len(scene.traps_outside(100, 100, 101, 101)) == 300
    assert len(scene.pick(10, 7, radius=100)) == 600
    # Every atom has a twin on top of it, so 300 overlapping pairs.
    for i in range(300):
        scene.add_atom(float(i % 20), float(i // 20))
        scene.add_trap(float(i % 20), float(i // 20))
    assert len(scene.overlapping_atoms(0.1)) == 300
    assert len(scene.overlapping_traps(0.1)) == 300
