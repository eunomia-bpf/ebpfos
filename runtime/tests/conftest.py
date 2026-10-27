"""Compiler fixtures shared by the native ABI integration cases."""
import pytest

from tests.toolchain import build


@pytest.fixture(autouse=True)
def native_abi_tools(request, monkeypatch):
    if request.node.path.name != 'test_native_abi.py':
        return
    # These cases exercise exporters and composition on real IR. Compile each
    # unchanged tool once instead of rebuilding it for every export operation.
    def tools(work, helper, run, *, scalar_results=False, predicate_results=False):
        names = ['export_body_abi', 'merge_exports']
        if predicate_results:
            names = ['export_result_predicates', 'merge_exports', 'export_scalar_packets']
        if scalar_results:
            names.append('export_scalar_results')
        return [build('native_set/' + name + '.cpp') for name in names]

    monkeypatch.setattr('runtime.native.native_abi.interface_tools', tools)
