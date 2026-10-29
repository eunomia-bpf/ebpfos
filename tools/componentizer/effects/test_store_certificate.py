"""Prove whole original stores and refuse silently changed write effects."""
from pathlib import Path
import subprocess
import os
import shutil
import tempfile

import pytest

from tools.componentizer.effects.scalar import certify
from tools.componentizer.effects.test_field_certificate import lean_project


@pytest.fixture(scope='module')
def store_project(lean_project):
    lake = Path('/workspaces/elan/bin/lake')
    env = dict(os.environ, ELAN_HOME='/workspaces/elan') if lake.is_file() else None
    executable = str(lake) if lake.is_file() else shutil.which('lake')
    subprocess.run([executable, 'build', 'Instances.EBPFOS.FieldWriter'],
                   cwd=lean_project, env=env, check=True)
    return lean_project


def compile_store(directory, stem, body):
    source = directory / (stem + '.c')
    source.write_text('struct record {unsigned first,second;};\n'
                      'void writer(struct record *p,unsigned value){' + body + '}\n')
    ir, obj = directory / (stem + '.ll'), directory / (stem + '.o')
    for flags, output in [(['-emit-llvm', '-S'], ir), (['-c'], obj)]:
        subprocess.run(['clang-18', '-O2', '-target', 'bpfel', *flags,
                        str(source), '-o', str(output)], check=True)
    return ir, obj


@pytest.mark.parametrize('field', ['first', 'second'])
def test_original_store_is_proved(store_project, field):
    with tempfile.TemporaryDirectory(prefix='store-proof-', dir='/var/tmp') as scratch:
        directory = Path(scratch)
        ir, obj = compile_store(directory, 'store', f'p->{field}=value;')
        certify(ir, obj, 'writer', 'StoreCase', store_project, directory / 'StoreCase.lean', kind='store')


def test_wrong_destination_cannot_certify(store_project):
    with tempfile.TemporaryDirectory(prefix='store-proof-', dir='/var/tmp') as scratch:
        directory = Path(scratch)
        ir, _ = compile_store(directory, 'first', 'p->first=value;')
        _, obj = compile_store(directory, 'second', 'p->second=value;')
        with pytest.raises(subprocess.CalledProcessError):
            certify(ir, obj, 'writer', 'StoreCase', store_project, directory / 'Wrong.lean', kind='store')


def test_second_source_store_cannot_disappear(store_project):
    with tempfile.TemporaryDirectory(prefix='store-proof-', dir='/var/tmp') as scratch:
        directory = Path(scratch)
        ir, _ = compile_store(directory, 'two', 'p->first=value;p->second=value;')
        _, obj = compile_store(directory, 'one', 'p->first=value;')
        with pytest.raises(subprocess.CalledProcessError):
            certify(ir, obj, 'writer', 'StoreCase', store_project, directory / 'Lost.lean', kind='store')


def test_changed_source_value_is_not_original_argument(store_project):
    with tempfile.TemporaryDirectory(prefix='store-proof-', dir='/var/tmp') as scratch:
        directory = Path(scratch)
        ir, _ = compile_store(directory, 'changed', 'p->first=value+1;')
        _, obj = compile_store(directory, 'original', 'p->first=value;')
        with pytest.raises(subprocess.CalledProcessError):
            certify(ir, obj, 'writer', 'StoreCase', store_project, directory / 'Changed.lean', kind='store')
