"""The main census command uses component packaging for fresh full runs."""
import argparse
from unittest.mock import patch
import pytest
import run
from tools.eval.whole_image import component_census


def test_fresh_full_run_uses_component_census_without_legacy_preparation():
    args = argparse.Namespace(limit=0, functions_file=None, compiler_snapshot=None)
    with patch.object(component_census, 'run_from_args', return_value={}) as measured, \
         patch.object(run, 'source_key', return_value='current-source'), \
         patch.object(run, 'configure_image', side_effect=AssertionError('legacy census')):
        assert run.run_once(args) == 'current-source'
    measured.assert_called_once_with(args)
    assert args.component_census_mode


@pytest.mark.parametrize('option', ['--component-config', '--resume-components', '--kernel-build'])
def test_explicit_component_command_dispatches_before_legacy_inputs(monkeypatch, option):
    monkeypatch.setattr(run.sys, 'argv', ['python3 -m tools.eval run', option, '/saved-input'])
    with patch.object(component_census, 'run_from_args', return_value={}) as measured, \
         patch.object(run, 'source_key', side_effect=AssertionError('legacy input lookup')):
        run.main()
    assert measured.call_count == 1
    assert str(getattr(measured.call_args.args[0], option[2:].replace('-', '_'))) == '/saved-input'
