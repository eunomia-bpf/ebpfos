"""Real socket operations with verified scalar members and native cleanup."""
from pathlib import Path
import pytest
from runtime.tests.test_component_tables_kvm import run_table_commands


@pytest.mark.guest
def test_component_socket_commands(request, tmp_path, *, supplied=None):
    if not supplied:
        pytest.skip('set RT_COMPONENT_SOCKET_INPUTS to the prepared socket inputs')
    run_table_commands(request, tmp_path, Path(supplied), kind='socket')
