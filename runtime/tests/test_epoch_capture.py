"""Snapshot data buffers must not overwrite live data or another undo log."""
from pathlib import Path
import subprocess
import pytest


def test_enumerate_before_capture(tmp_path):
    source=Path(__file__).with_name('epoch_capture_check.c');program=tmp_path/'capture'
    subprocess.run(['clang-18','-std=gnu11','-O2','-Wall','-Wextra','-Werror',source,'-o',program],check=True)
    result=subprocess.run([program],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    assert 'enumeration_capture_and_rollback,passed'in result.stdout


def test_group_cannot_mix_collecting_and_eager_adapters(tmp_path):
    from runtime.link.component_version import ComponentVersion
    with pytest.raises(ValueError,match='every population must collect'):
        ComponentVersion.build_population_epoch([
            dict(helpers=dict(collect='collect_first')),dict(helpers={})],
            entry='epoch',work=tmp_path,out=tmp_path/'out.o',tool='unused')
