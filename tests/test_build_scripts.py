"""Build entry points preserve supplied outputs and configurations."""
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]




def test_make_build_roots_share_the_tree_and_honor_environment_overrides(tmp_path, pytestconfig):
    from unittest.mock import patch
    selected = tmp_path/'case-inputs.json'
    with patch.object(pytestconfig.option, 'guest_config', selected):
        assert pytestconfig.getoption('--guest-config') == selected
        assert pytestconfig.getoption('--compiler-config') == selected
    target = 'print-audit-root:;@echo $(KERNEL_OUT) $(LIBBPF_OUT) $(BPFTOOL_OUT) $(KERNEL_IMAGE)'
    def roots(lane, **values):
        return subprocess.check_output(['make', '-s', '--no-print-directory',
            '--eval=' + target, 'print-audit-root', 'LANE=' + lane], cwd=ROOT,
            env={**os.environ, **values}, text=True).strip().split()
    first, second = roots('AUDIT'), roots('OTHER')
    assert first == second
    assert first[0] == '/workspaces/store/trees/edit-loop-native/build'
    assert first[3] == '/workspaces/store/trees/edit-loop-native/inputs/native.bzImage'
    override = str(tmp_path / 'supplied')
    assert roots('AUDIT', KERNEL_OUT=override, LIBBPF_OUT=override)[0:2] == [override, override]
    for target in ['kernel-image', 'busybox-kernel']:
        command = subprocess.check_output(['make', '-n', target, 'LANE=AUDIT'], cwd=ROOT, text=True)
        assert 'tools.jobs submit --heavy' in command
        assert 'experiments/edit-loop/pipeline_run.sh' in command
        assert 'config boot' in command
    # The LLVM-format adapter and direct helper entry consume the same
    # explicit configuration, including a path that needs shell quoting.
    import json
    import runpy
    import shlex
    import sys
    from types import SimpleNamespace
    from unittest.mock import patch
    from tests.compiler import run_case
    from lit.TestRunner import applySubstitutions
    row = json.loads((ROOT/'tests/compiler/cases.json').read_text())[0]
    settings = tmp_path/'selected inputs.json'
    settings.write_text(json.dumps({row['path']: ['--supplied-from-config']}))
    with patch.object(run_case, 'run') as execute:
        run_case.main(['--config', str(settings), row['path']])
    assert execute.call_args.args[0] == row['path']
    assert execute.call_args.args[1][0] == '--supplied-from-config'
    for configured in (str(settings), None):
        config = SimpleNamespace(environment={}, available_features=set(), substitutions=[])
        runner = SimpleNamespace(params={'compiler-config': configured} if configured else {},
                                 note=lambda message: None)
        with patch('tools.toolchain.path', return_value=tmp_path/'existing-tool'):
            runpy.run_path(str(ROOT/'tests/compiler/lit.cfg.py'),
                           init_globals={'config': config, 'lit_config': runner})
        command, = applySubstitutions(['%compiler_case '+shlex.quote(row['path'])], config.substitutions)
        expected = [sys.executable, '-m', 'tests.compiler.run_case']
        if configured:
            expected += ['--config', str(settings)]
            assert 'case-'+row['path'].removesuffix('.py').replace('/', '__') in config.available_features
        assert shlex.split(command) == [*expected, row['path']]
