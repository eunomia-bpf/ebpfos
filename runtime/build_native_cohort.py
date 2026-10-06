#!/usr/bin/env python3
"""Compile normal native entries with the C++ passes; emit no source or IR."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from resource_lock import output_lock

ROOT = Path(__file__).resolve().parents[1]


def native_metadata_environment(cfg):
    """Use the round's frozen metadata tools, overriding shared-shell defaults."""
    env = dict(os.environ)
    if cfg.get('native_var_plugin'):
        env['EBPFOS_NATIVE_VAR_DEBUG_PLUGIN'] = cfg['native_var_plugin']
    if cfg.get('native_pahole'):
        env['PAHOLE_BINARY'] = cfg['native_pahole']
    return env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--registry-plugin', type=Path, required=True)
    parser.add_argument('--imports-include', type=Path,
                        help='C++ authority include for this image and program type')
    parser.add_argument('--context-defs', type=Path,
                        help='C++ generated typed context wrapper definitions')
    parser.add_argument('--context-ids', type=Path,
                        help='C++ generated context kfunc ID entries')
    args = parser.parse_args()
    cfg = json.loads(args.config.read_text())
    manifest = args.manifest or Path(cfg.get('canonical_manifest',
                                        ROOT / 'experiments/m2-busybox-set/canonical.json'))
    pin = json.loads(manifest.read_text())
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    source, output, owner = work / 'kernel-src', work / 'kernel-build', work / 'owner'
    revision = pin['kernel_gitlink']
    revision_file = work / 'kernel-revision.txt'
    if revision_file.exists() and revision_file.read_text().strip() != revision:
        raise ValueError('reuse one native build directory per kernel variant')
    if not source.exists():
        source.mkdir()
        archive = subprocess.Popen(['git', '-C', str(ROOT / 'kernel'), 'archive', revision],
                                   stdout=subprocess.PIPE)
        subprocess.run(['tar', '-x', '-C', str(source)], stdin=archive.stdout, check=True)
        archive.stdout.close()
        if archive.wait(): raise RuntimeError('kernel source snapshot failed')
        revision_file.write_text(revision + '\n')
    output.mkdir(exist_ok=True)
    owner.mkdir(exist_ok=True)
    for name in ('cohort_bindings.c', 'cohort_bindings.h'):
        shutil.copy2(ROOT / 'runtime' / name, owner / name)
    shutil.copy2(ROOT / 'runtime/cohort-native.mk', owner / 'Makefile')
    if not (output / '.config').exists():
        shutil.copy2(pin['config'], output / '.config')
    cohort = work / 'cohort.txt'
    with Path(cfg['cohort']).open() as stream:
        names = [row['function'] for row in csv.DictReader(stream, delimiter='\t')]
    cohort.write_text(''.join(name + '\n' for name in names))
    plugins = [*cfg.get('native_pass_plugins', []), cfg['entry_plugin'],
               str(Path(cfg['entry_plugin']).parent / 'route_binding.so'),
               str(args.registry_plugin.resolve())]
    flags = ' '.join('-fpass-plugin=' + plugin for plugin in plugins)
    # These pass inputs are read through the environment, outside clang's
    # dependency file. Changing a cohort on reused output previously retained
    # the old binding records. Put their content key in Kbuild's .cmd so the
    # ordinary command-change rule recompiles the affected native objects.
    inputs = [cohort, Path(cfg['btf']), Path(cfg['native_abi']),
              *(Path(plugin) for plugin in plugins)]
    inputs.extend(path.resolve() for path in
                  (args.imports_include, args.context_defs, args.context_ids) if path)
    key = hashlib.sha256()
    for path in inputs:
        key.update(hashlib.sha256(path.read_bytes()).digest())
    key.update(json.dumps(cfg.get('native_pass_env', {}), sort_keys=True).encode())
    flags += ' -DEBPFOS_NATIVE_PASS_INPUTS=' + key.hexdigest()
    env = {**native_metadata_environment(cfg), **cfg.get('native_pass_env', {}),
           'EBPFOS_ROUTE_EMIT': '1', 'EBPFOS_ROUTE_TYPED_NATIVE': '1',
           'EBPFOS_ROUTE_COHORT': str(cohort), 'EBPFOS_ROUTE_BTF': cfg['btf'],
           'EBPFOS_ROUTE_RUNTIME_BTF': cfg['btf'],
           'EBPFOS_ROUTE_NATIVE_ABI': cfg['native_abi']}
    env.pop('EBPFOS_ROUTE_SYMBOL', None)
    env.pop('EBPFOS_ROUTE_TYPED_ORACLE', None)
    base = ['nice', '-n', '10', 'make', '-C', str(source), 'O=' + str(output), 'LLVM=1',
            'PAHOLE=' + str(ROOT / 'scripts/pahole-globals.sh'),
            'LD=' + str(ROOT / 'scripts/lld-native-vars.sh')]
    if args.imports_include:
        include = args.imports_include.resolve()
        if not include.is_file():
            raise ValueError('native import authority include is missing')
        hook = {'SYSCALL': 'EBPFOS_CUT_IMPORTS_INCLUDE',
                'TRACING': 'EBPFOS_CUT_TRACING_IMPORTS_INCLUDE'}.get(cfg.get('program_type'))
        if not hook:
            raise ValueError('no native import kfunc set for this program type')
        base.append(hook + '=' + str(include))
    if args.context_defs or args.context_ids:
        if not (args.context_defs and args.context_ids) or cfg.get('program_type') != 'TRACING':
            raise ValueError('context wrappers require paired TRACING build outputs')
        for option, path in (('EBPFOS_CONTEXT_DEFS_INCLUDE', args.context_defs),
                             ('EBPFOS_CONTEXT_IDS_INCLUDE', args.context_ids)):
            include = path.resolve()
            if not include.is_file():
                raise ValueError('context wrapper include is missing: ' + str(include))
            base.append(option + '=' + str(include))
    jobs = '-j' + str(cfg.get('native_jobs', os.cpu_count() or 1))
    commands = [base + ['olddefconfig'],
                base + [jobs, 'prepare'],
                base + ['M=' + str(owner), 'cohort_bindings.o'],
                base + [jobs, 'KCFLAGS=' + flags,
                        'KBUILD_VMLINUX_OBJS=built-in.a lib/lib.a arch/x86/lib/lib.a ' +
                        str(owner / 'cohort_bindings.o'), 'bzImage']]
    (out / 'native-build-command.json').write_text(json.dumps(commands, indent=2) + '\n')
    with output_lock(output):
        for index, command in enumerate(commands):
            with (out / ('native-build-' + str(index) + '.log')).open('w') as log:
                subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    print(output / 'arch/x86/boot/bzImage', flush=True)


if __name__ == '__main__':
    main()
