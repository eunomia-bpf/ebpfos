"""Real inode_operations bindings through the component library and command."""
from pathlib import Path

import pytest

from runtime.tests.test_component_tables_kvm import run_table_commands


@pytest.mark.guest
def test_component_inode_commands(request, tmp_path, *, supplied=None):
    if not supplied:
        pytest.skip('set RT_COMPONENT_INODE_INPUTS to the prepared inode inputs')
    run_table_commands(request, tmp_path, Path(supplied), kind='inode')
