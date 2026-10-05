#!/usr/bin/env python3
"""Run the existing whole-kernel census with whole-LTO indirect dispatch.

This experimental adapter keeps the compiler driver's existing entry, imports,
ABI, preflight and KVM loader. The optional lowering runs on IR, before llc.
Native addresses must describe the running image (ELF addresses only when the
image is non-relocatable). This is not a runtime symbol resolver.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--native-addresses', type=Path, required=True)
    parser.add_argument('--component-exports', type=Path)
    parser.add_argument('--native-globals-plugin', type=Path,
                        help='bind native linker-section globals before dispatch and ABI lowering')
    parser.add_argument('--abi-debug-plugin', type=Path,
                        help='describe generated ABI parameters before LLVM BTF emission')
    parser.add_argument('--driver-revision', required=True)
    parser.add_argument('--canonical', action='store_true')
    parser.add_argument('driver_args', nargs=argparse.REMAINDER)
    parser.add_argument('--dispatch-stage', choices=('codegen', 'pre-abi'), default='pre-abi',
                        help='codegen runs after specialization; pre-abi uses source signatures')
    args = parser.parse_args()
    if args.native_globals_plugin and args.dispatch_stage != 'pre-abi':
        parser.error('native global binding must run before ABI lowering and optimization')
    if args.abi_debug_plugin and args.dispatch_stage != 'pre-abi':
        parser.error('ABI debug descriptions require the pre-ABI pipeline')
    driver_args = args.driver_args
    if driver_args and driver_args[0] == '--':
        driver_args = driver_args[1:]
    def value(name):
        return driver_args[driver_args.index(name) + 1]
    original_ir = Path(value('--ir')).resolve()
    out = Path(value('--out')).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.canonical:
        subprocess.run([sys.executable, str(ROOT / 'experiments/m2-busybox-set/canonical.py'),
                        '--ir', str(original_ir), '--image', value('--image')], check=True)
    annotated = out / 'indirect-lto.bc'
    with (out / 'indirect-candidates.log').open('w') as log:
        subprocess.run(['opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                        '-passes=ebpfos-indirect-candidates,verify', str(original_ir),
                        '-o', str(annotated)], stdout=log, stderr=log, check=True)
    source = subprocess.check_output(['git', 'show', args.driver_revision +
                                     ':tools/componentizer/whole_kernel/run.py'], cwd=ROOT)
    sys.path.insert(0, str(ROOT / 'tools/componentizer/whole_kernel'))
    module = type(sys)('indirect_census_driver')
    module.__file__ = str(ROOT / 'tools/componentizer/whole_kernel/run.py')
    exec(compile(source, module.__file__, 'exec'), module.__dict__)
    driver_command = module.command
    def command(argv, log, env=None, timeout=120):
        argv = list(argv)
        if args.abi_debug_plugin and str(argv[0]) == 'opt':
            passes = next((i for i, option in enumerate(argv)
                           if str(option).startswith('-passes=') and
                           'internalize' in str(option)), None)
            if passes is not None:
                argv[passes] = str(argv[passes]) + ',ebpfos-abi-debug,verify'
                argv.insert(1, '-load-pass-plugin=' + str(args.abi_debug_plugin.resolve()))
        rc = driver_command(argv, log, env, timeout)
        # LLVM's assembly fallback can leave hundreds of MB per broad
        # dispatch. Once MC finishes, keep its diagnostics and object instead.
        if str(argv[0]) == 'llvm-mc' and '-filetype=obj' in argv:
            assembly = next((Path(str(part)) for part in argv
                             if str(part).endswith('.s')), None)
            if assembly is not None and assembly.is_relative_to(out):
                assembly.unlink(missing_ok=True)
        return rc
    if '--cut-native-callees' in driver_args:
        # Cut drivers dispatch their one-target imports in the same ABI stage.
        # Supply this plugin so discovered callbacks and cut imports share it.
        if '--native-addresses' not in driver_args:
            driver_args += ['--native-addresses', str(args.native_addresses.resolve())]
        if '--indirect-plugin' not in driver_args:
            driver_args += ['--indirect-plugin', str(args.plugin.resolve())]
        if args.component_exports and '--component-exports' not in driver_args:
            driver_args += ['--component-exports', str(args.component_exports.resolve())]
    lowered = set()
    def late_dispatch_command(argv, log, env=None, timeout=120):
        if str(argv[0]) == 'llc' and '-filetype=obj' in argv:
            current = Path(argv[-3])
            # O2 and the unoptimized codegen fallback can use different IR.
            # Transform each once; assembly fallback uses that same source.
            if current not in lowered and current.exists():
                revised = current.with_name(current.stem + '-dispatch.bc')
                lowering_env = dict(env or os.environ,
                                    EBPFOS_NATIVE_ADDRESSES=str(args.native_addresses.resolve()),
                                    U_BOUND_PAIRS=value('--bound-pairs'))
                if args.component_exports:
                    lowering_env['EBPFOS_COMPONENT_EXPORTS'] = str(args.component_exports.resolve())
                rc = command(['opt', '-load-pass-plugin=' + str(args.plugin.resolve()),
                              '-load-pass-plugin=' + str(out / 'abi.so'),
                              '-passes=ebpfos-indirect-dispatch,ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify', current, '-o', revised],
                             log.with_name('indirect-' + log.name), lowering_env, timeout)
                if rc:
                    log.write_text('indirect_dispatch_failed; see indirect-' + log.name + '\n')
                    return rc
                revised.replace(current)
                lowered.add(current)
        return command(argv, log, env, timeout)
    def dispatch_command(argv, log, env=None, timeout=120):
        # Frozen drivers can predate the generated counter's loader export.
        # Keep it public without llvm.used, which splits the ELF maps section.
        argv = list(argv)
        for i, option in enumerate(argv):
            prefix = '-internalize-public-api-list='
            if str(option).startswith(prefix):
                names = str(option)[len(prefix):].split(',')
                if 'i_native_calls' not in names:
                    argv[i] = str(option) + ',i_native_calls'
        if args.dispatch_stage == 'codegen':
            return late_dispatch_command(argv, log, env, timeout)
        # Dispatch must see source signatures. The ordinary ABI pass then packs
        # its new direct edges, including the private fault-result ABI.
        passes = next((i for i, value in enumerate(argv)
                       if str(value).startswith('-passes=') and
                       'ebpfos-arena-abi' in str(value)), None)
        if str(argv[0]) != 'opt' or passes is None:
            return command(argv, log, env, timeout)
        argv = list(argv)
        if 'ebpfos-indirect-dispatch' not in str(argv[passes]):
            argv[passes] = '-passes=ebpfos-indirect-dispatch,' + str(argv[passes])[8:]
            argv.insert(1, '-load-pass-plugin=' + str(args.plugin.resolve()))
        if args.native_globals_plugin:
            # Bind shared state before internalization/O2 can mistake its
            # initializer for component-owned data or specialize its loads.
            passes = next(i for i, option in enumerate(argv)
                          if str(option).startswith('-passes='))
            argv[passes] = '-passes=ebpfos-native-globals,' + str(argv[passes])[8:]
            argv.insert(1, '-load-pass-plugin=' + str(args.native_globals_plugin.resolve()))
        if args.abi_debug_plugin:
            passes = next(i for i, option in enumerate(argv)
                          if str(option).startswith('-passes='))
            argv[passes] = str(argv[passes]) + ',ebpfos-abi-debug,verify'
            argv.insert(1, '-load-pass-plugin=' + str(args.abi_debug_plugin.resolve()))
        lowering_env = dict(env or os.environ,
                            EBPFOS_NATIVE_ADDRESSES=str(args.native_addresses.resolve()),
                            U_BOUND_PAIRS=value('--bound-pairs'))
        if args.component_exports:
            lowering_env['EBPFOS_COMPONENT_EXPORTS'] = str(args.component_exports.resolve())
        return command(argv, log, lowering_env, timeout)
    module.command = dispatch_command
    driver_args[driver_args.index('--ir') + 1] = str(annotated)
    sys.argv = [module.__file__, *driver_args]
    try:
        module.main()
    finally:
        (out / 'indirect-origin.json').write_text(json.dumps({
            'ir': str(original_ir), 'plugin': str(args.plugin.resolve()),
            'addresses': str(args.native_addresses.resolve()),
            'driver_revision': args.driver_revision, 'dispatch_stage': args.dispatch_stage,
            'native_globals_plugin': (str(args.native_globals_plugin.resolve())
                                      if args.native_globals_plugin else None),
            'abi_debug_plugin': (str(args.abi_debug_plugin.resolve())
                                 if args.abi_debug_plugin else None),
        }, indent=2) + '\n')
        annotated.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
