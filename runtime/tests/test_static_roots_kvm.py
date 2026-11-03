"""Compiler-derived original static populations use the existing live epoch."""
import json
import os
from pathlib import Path

import pytest

from runtime.tests.test_layout_users_kvm import test_layout_user_epoch as run_epoch


@pytest.mark.guest
@pytest.mark.parametrize('mode', ['native', 'verified'])
def test_static_population_epoch(request, tmp_path, monkeypatch, mode):
    supplied=os.environ.get('RT_STATIC_ROOTS_INPUTS')
    if not supplied:
        pytest.skip('set RT_STATIC_ROOTS_INPUTS to prepared source-derived populations')
    inputs=Path(supplied)
    report=json.loads((inputs/'roots.json').read_text())
    assert report['populations'] and not report['obligations']
    assert {row['symbol'] for row in report['populations']}=={'v_users_values'}
    monkeypatch.setenv('RT_LAYOUT_USERS_INPUTS', supplied)
    run_epoch(request, tmp_path, mode)
