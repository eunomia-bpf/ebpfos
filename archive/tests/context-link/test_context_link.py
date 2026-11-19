"""Historical integration test; excluded from discovery."""
def test_v_uses_the_same_checker_after_loading(library):
    from types import SimpleNamespace
    from runtime.link.component_version import _admit_context
    loaded = SimpleNamespace(lib=library, programs=lambda: [dict(fd=7)])
    _admit_context([loaded], program([]))
    with pytest.raises(OSError, match='sleep in atomic context'):
        _admit_context([loaded], program([op('sleep')], kind='hardirq'))
    unloaded = SimpleNamespace(lib=library, programs=lambda: [dict(fd=-1)])
    with pytest.raises(OSError, match='load programs before context admission'):
        _admit_context([unloaded], program([]))

