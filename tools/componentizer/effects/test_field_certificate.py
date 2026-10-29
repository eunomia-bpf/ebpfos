"""Whole-function field certificates reject semantic source/object mismatches."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile

import pytest

from tools.componentizer.effects.scalar import certify

ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / 'formal'


@pytest.fixture(scope='module')
def lean_project():
    lake = Path('/workspaces/elan/bin/lake')
    if lake.is_file():
        env = dict(os.environ, ELAN_HOME='/workspaces/elan')
    else:
        lake = shutil.which('lake')
        env = None
    if not lake:
        pytest.skip('optional Lean toolchain is not installed')
    subprocess.run([str(lake), 'build', 'Instances.EBPFOS.FieldReader'], cwd=PROJECT, env=env, check=True)
    return PROJECT


def compile_source(directory, stem, returned, extra=''):
    source = directory / (stem + '.c')
    source.write_text('struct record {unsigned first,second;};\n' +
                      f'{returned} reader(struct record *p){{{extra}}}\n')
    ir, obj = directory / (stem + '.ll'), directory / (stem + '.o')
    for flags, output in [(['-emit-llvm', '-S'], ir), (['-c'], obj)]:
        subprocess.run(['clang-18', '-O2', '-target', 'bpfel', *flags, str(source), '-o', str(output)], check=True)
    return ir, obj


@pytest.mark.parametrize('returned,body', [
    ('unsigned', 'return p->second;'),
    ('unsigned long long', 'return p->second;'),
])
def test_complete_field_definition_is_proved(lean_project, returned, body):
    with tempfile.TemporaryDirectory(prefix='field-proof-', dir='/var/tmp') as scratch:
        directory = Path(scratch)
        ir, obj = compile_source(directory, 'field', returned, body)
        certify(ir, obj, 'reader', 'FieldCase', lean_project, directory / 'FieldCase.lean', kind='field')


def test_different_source_field_cannot_certify_object(lean_project):
    with tempfile.TemporaryDirectory(prefix='field-proof-', dir='/var/tmp') as scratch:
        directory = Path(scratch)
        original, _ = compile_source(directory, 'first', 'unsigned', 'return p->first;')
        _, candidate = compile_source(directory, 'second', 'unsigned', 'return p->second;')
        with pytest.raises(subprocess.CalledProcessError):
            certify(original, candidate, 'reader', 'FieldCase', lean_project, directory / 'Mismatch.lean', kind='field')


def test_unmodeled_store_is_not_discarded(lean_project):
    with tempfile.TemporaryDirectory(prefix='field-proof-', dir='/var/tmp') as scratch:
        directory = Path(scratch)
        ir, _ = compile_source(directory, 'effect', 'unsigned', 'p->first=3;return p->second;')
        _, obj = compile_source(directory, 'pure', 'unsigned', 'return p->second;')
        with pytest.raises(subprocess.CalledProcessError):
            certify(ir, obj, 'reader', 'FieldCase', lean_project, directory / 'Effect.lean', kind='field')
