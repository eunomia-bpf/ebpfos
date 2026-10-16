#!/usr/bin/env python3
"""Compile the complete original/modified VMA source, then emit one entry.

This focused evaluation uses existing C++ compiler passes. It does not alter
IR to insert the policy: the proposal is applied to the Linux C file first.
The tools directory contains the exact binaries named in the recorded recipe.
"""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'tools', 'image', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    source, build, tools, image, work, out = [getattr(args, n).resolve() for n in ['source', 'build', 'tools', 'image', 'work', 'out']]
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(image))

    def run(label, command, **kwargs):
        result = subprocess.run(list(map(str, command)), capture_output=True, env=env, **kwargs)
        record = dict(argv=result.args, cwd=str(kwargs.get('cwd', ROOT)), rc=result.returncode)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(record).encode()+b'\n'+result.stdout+result.stderr))
        print(label, result.returncode, flush=True)
        result.check_returncode()
        return result.stdout

    saved = (build/'mm/.vma.o.cmd').read_text().split(':=', 1)[1].split('\n', 1)[0]
    command = shlex.split(saved)
    prior_source = str(Path(command[-1]).parents[1])
    command = [word.replace(prior_source, str(source)) for word in command if not word.startswith('-Wp,-MMD,')]
    for version in ['original', 'revised']:
        folder = work/version; folder.mkdir()
        shutil.copyfile(source/'mm/vma.c', folder/'vma.c')
        if version == 'revised':
            run(version+'-patch', ['patch', '-p2', '--directory='+str(folder), '--input='+str(ROOT/'experiments/eval/usefulness/single-user-merge.patch')])
        compile_command = command.copy()
        compile_command[compile_command.index('-o')+1] = str(folder/'vma.bc')
        compile_command[-1] = str(folder/'vma.c')
        compile_command[1:1] = ['-emit-llvm', '-MD', '-MF', str(folder/'vma.d')]
        run(version+'-compile', compile_command, cwd=build)
        units = folder/'units'
        run(version+'-units', [tools/'source-units', '--input', folder/'vma.bc', '--select-function=is_mergeable_anon_vma', '--out', units])
        member = next(row for row in csv.DictReader((units/'functions-0.tsv').open(), delimiter='\t') if row['function'] == 'is_mergeable_anon_vma')
        entries = folder/'entries'; entries.write_text(member['function']+'\n')
        recipe = [
            ('storage', ['opt-18', '-load-pass-plugin='+str(tools/'configured-storage.so'), '-passes=ebpfos-native-kernel-globals,globaldce,verify', units/(member['id']+'.bc'), '-o', folder/'storage.bc']),
            ('assembly', ['opt-18', '-load-pass-plugin='+str(tools/'kop-bindings.so'), '-load-pass-plugin='+str(tools/'assembly.so'), '-passes=ebpfos-koperation-bindings,p-x86-lower,verify', folder/'storage.bc', '-o', folder/'assembly.bc']),
            ('reads', ['opt-18', '-load-pass-plugin='+str(tools/'source-types.so'), '-passes=ebpfos-btf-native-object-arguments,ebpfos-btf-read-chains,verify', folder/'assembly.bc', '-o', folder/'reads.bc']),
            ('exports', [tools/'export-abi', folder/'reads.bc', folder/'exports.bc', '--inline-entry', entries]),
            ('contracts', ['opt-18', '-load-pass-plugin='+str(tools/'publication-current.so'), '-passes=ebpfos-btf-publication-arguments,verify', folder/'exports.bc', '-o', folder/'contracts.bc']),
            ('nullable-uses', ['opt-18', '-load-pass-plugin='+str(tools/'null-checks.so'), '-passes=ebpfos-checked-null-uses,verify', folder/'contracts.bc', '-o', folder/'checked.bc']),
            ('driver', [tools/'component-driver-current', '--input', folder/'checked.bc', '--entry-list', entries, '--btf', image, '--published-contracts', '--out', folder/'load.bc']),
            ('prepare', ['opt-18', '-mtriple=bpf', '-load-pass-plugin='+str(tools/'prepare.so'), '-passes=ebpfos-component-elf,verify', folder/'load.bc', '-o', folder/'component-final.bc']),
            ('emit', ['llc-18', '-march=bpf', '-mcpu=v3', '-O2', '-filetype=obj', folder/'component-final.bc', '-o', folder/'component.o']),
            ('fields', [tools/'field-tool-published', '--input', folder/'component-final.bc', '--btf', image, '--table', folder/'scalar.tsv', '--report', folder/'writes.tsv', '--load-table', folder/'fields.tsv']),
            ('abi', [tools/'entry-abi', folder/'component-final.bc', image, entries, folder/'abi.json']),
        ]
        for label, cmd in recipe: run(version+'-'+label, cmd)
        sites = json.loads(run(version+'-sites', [tools/'entry-points-emitted', image, folder/'abi.json', folder/'component.o']))
        destination = out/version; destination.mkdir()
        for name in ['vma.c', 'component-final.bc', 'component.o', 'fields.tsv', 'abi.json']:
            shutil.copyfile(folder/name, destination/name)
        site = next(row for row in sites['entries'] if row['function'] == member['function'])
        row = dict(function=member['function'], module='mm', status='emitted', object=str(destination/'component.o'), fields=str(destination/'fields.tsv'), site=site)
        (destination/'functions.json').write_text(json.dumps([row], indent=2))
    # Headers and generated configuration actually read by Clang accompany the
    # full translation units. Compiler binaries belong to the run's tool archive.
    dependencies = {build/'.config', build/'mm/.vma.o.cmd'}
    for version in ['original', 'revised']:
        words = shlex.split((work/version/'vma.d').read_text().replace('\\\n', ' '))
        for word in words[1:]:
            path = Path(word); dependencies.add(path if path.is_absolute() else build/path)
    with tarfile.open(out/'source-headers.tar.gz', 'w:gz') as archive:
        for path in sorted(dependencies): archive.add(path, arcname=str(path).lstrip('/'), recursive=False)


if __name__ == '__main__': main()
