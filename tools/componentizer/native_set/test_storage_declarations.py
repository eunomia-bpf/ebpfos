#!/usr/bin/env python3
"""Configured capture keeps unused extern types and selects its own headers."""
import argparse
import gzip
import importlib.util
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    root = args.out.resolve()
    root.mkdir(parents=True)
    repository = Path(__file__).resolve().parents[3]
    source = root / 'source'
    (source / 'kernel/ebpfos').mkdir(parents=True)
    (source / 'tools').mkdir()
    for name in ['lib', 'include']:
        (source / 'tools' / name).symlink_to(repository / 'kernel/tools' / name)
    fallback = root / 'fallback/linux'
    selected = root / 'native-list/linux'
    fallback.mkdir(parents=True)
    selected.mkdir(parents=True)
    header = 'ebpfos_native_set.def'
    (fallback / header).write_text('typedef unsigned long selected_word;\n')
    (selected / header).write_text('typedef unsigned int selected_word;\n')
    (source / 'kernel/ebpfos/native_set.c').write_text(
        '#include <linux/ebpfos_native_set.def>\nextern selected_word unused;\n')
    spec = importlib.util.spec_from_file_location(
        'relink', Path(__file__).with_name('relink_registered_image.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    commands = []

    def run(label, command, env=None):
        argv = list(map(str, command))
        result = subprocess.run(argv, env=env, capture_output=True)
        commands.append(dict(stage=label, argv=argv, rc=result.returncode))
        (root / 'commands.json').write_text(json.dumps(commands))
        (root / (label + '.log.gz')).write_bytes(
            gzip.compress(result.stdout + result.stderr))
        result.check_returncode()
        return result.stdout

    # A metadata capture must not inherit an unrelated source-selection job.
    os.environ['EBPFOS_NATIVE_SET'] = str(root / 'absent-native-job')
    os.environ['EBPFOS_SOURCE_ROOTS'] = str(root / 'absent-roots-job')
    output = module.capture_storage_declarations(
        ['clang-18', '-g', '-O2', '-I' + str(fallback.parent),
         '-fpass-plugin='+str(root/'absent-native-job.so'),
         '-Xclang','-load','-Xclang',str(root/'absent/source-declarations.so'),
         '-Xclang','-add-plugin','-Xclang','ebpfos-source-declarations',
         '-Xclang','-plugin-arg-ebpfos-source-declarations','-Xclang','abi-types'], source, root, run)
    text = run('inspect', ['llvm-dis-18', output, '-o', '-']).decode()
    declaration = next(line for line in text.splitlines() if line.startswith('@unused ='))
    assert 'external global i32' in declaration and '!dbg ' in declaration, declaration
    assert 'DIGlobalVariable(name: "unused"' in text
    assert '__ebpfos_source_decl_' not in text
    assert not any(line.startswith('define ') for line in text.splitlines())
    capture=next(row for row in commands if row['stage']=='storage-declarations')
    assert not any('absent-native-job.so' in argument or 'absent/source-declarations.so' in argument
                   or argument == 'abi-types' for argument in capture['argv'])
    print(json.dumps(dict(unused_extern_retained=True, selected_header_width=32,
                          inherited_selection_ignored=True, executable_definitions=0)))
