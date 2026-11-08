"""Build entry points preserve supplied outputs and configurations."""
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]




def test_make_build_roots_share_the_tree_and_honor_environment_overrides(tmp_path):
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
