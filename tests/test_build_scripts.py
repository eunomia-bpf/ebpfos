"""Build entry points preserve supplied outputs and configurations."""
import os
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ('build-kernel-image.sh', 'build-busybox-kernel.sh')


@pytest.mark.parametrize('script', SCRIPTS)
def test_build_scripts_forward_to_the_queued_rung(tmp_path, script):
    python = tmp_path/'python'
    arguments = tmp_path/'arguments'
    python.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$ARGUMENTS_FILE"\n')
    python.chmod(0o755)
    kernel = tmp_path/'kernel'
    environment = {**os.environ, 'PYTHON':str(python), 'ARGUMENTS_FILE':str(arguments)}
    for rung in ('01-minimal', '02-network'):
        subprocess.run(['sh', ROOT/'scripts'/script, kernel, '2'],
                       env={**environment, 'RUNG':rung}, check=True)
        assert arguments.read_text().splitlines() == [
            '-m','tools.eval','measure','--rung',rung,
            '--kernel-source',str(kernel),'--jobs','2']


def test_make_build_roots_follow_lane_and_environment_overrides(tmp_path):
    target = 'print-audit-root:;@echo $(KERNEL_OUT) $(LIBBPF_OUT) $(BPFTOOL_OUT) $(KERNEL_IMAGE)'
    def roots(lane, **values):
        return subprocess.check_output(['make', '-s', '--no-print-directory',
            '--eval=' + target, 'print-audit-root', 'LANE=' + lane], cwd=ROOT,
            env={**os.environ, **values}, text=True).strip().split()
    first, second = roots('AUDIT'), roots('OTHER')
    assert all(value.startswith('/workspaces/AUDIT-inputs/build') for value in first)
    assert all(value.startswith('/workspaces/OTHER-inputs/build') for value in second)
    override = str(tmp_path / 'supplied')
    assert roots('AUDIT', KERNEL_OUT=override, LIBBPF_OUT=override)[0:2] == [override, override]
    for target in ['kernel-image', 'busybox-kernel']:
        command = subprocess.check_output(['make', '-n', target, 'LANE=AUDIT'], cwd=ROOT, text=True)
        assert 'tools.eval measure --rung "01-minimal"' in command
        assert '--kernel-source' in command
