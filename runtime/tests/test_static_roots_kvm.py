"""Compiler-derived original static populations use the existing live epoch."""
import json
from pathlib import Path

import pytest

from runtime.tests.test_layout_users_kvm import test_layout_user_epoch as run_epoch
from tools.kvm_guest import case_option


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['native', 'verified'])
def test_static_population_epoch(request, tmp_path, mode):
    supplied=case_option(request, '--inputs', type=Path)
    if not supplied:
        pytest.skip('add prepared source-derived populations to --guest-config for this test')
    inputs=Path(supplied)
    report=json.loads((inputs/'roots.json').read_text())
    assert report['populations'] and not report['obligations']
    assert {row['symbol'] for row in report['populations']}=={'v_users_values'}
    run_epoch(request, tmp_path, mode)
