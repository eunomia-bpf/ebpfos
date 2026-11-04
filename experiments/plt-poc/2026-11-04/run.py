"""Reproduce the focused PLT continuation using committed sources.

Inputs contain build artifacts and JSON data. Source and job logic live here
and in the existing AOT builder and kernel-rule KVM function check.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import wait_for_guest_memory


def command(argv, log, env=None):
    log.parent.mkdir(parents=True, exist_ok=True)
    log.with_suffix(log.suffix + '.command.json').write_text(json.dumps(argv, indent=2)+'\n')
    with log.open('w') as stream:
        subprocess.run(argv, cwd=ROOT, env=env, stdout=stream,
                       stderr=subprocess.STDOUT, check=True)


def build(args):
    wait_for_guest_memory('PLT small-image build', minimum=12)
    work = args.inputs.parent/'build'
    base = ['make', '-C', str(ROOT/'kernel'), 'O='+str(work),
            'LLVM=-18', 'PAHOLE='+str(args.pahole)]
    command([str(ROOT/'kernel/scripts/config'), '--file', str(work/'.config'),
             '--enable', 'IO_URING', '--enable', 'KPROBES', '--enable', 'KPROBE_EVENTS'],
            args.output/'configure.log')
    command(base+['olddefconfig'], args.output/'olddefconfig.log')
    capture = args.inputs/'capture.json'
    capture.write_text(json.dumps(dict(native_object=str(args.inputs/'native.o'),
        capture_native=True, lto_pass=str(args.aot_inputs/'init-sections.so')))+'\n')
    env = dict(os.environ, AOTLINK_CONFIG=str(capture), AOTLINK_LD='ld.lld-18')
    # Force capture from current objects, rather than reuse a prior native link.
    (work/'vmlinux.o').unlink(missing_ok=True)
    command(base+['LD='+str(ROOT/'tools/aot/ld.py'), '-j2', 'bzImage', 'vmlinux'],
            args.output/'native-build.log', env)
    for source, name in [(work/'vmlinux', 'native.vmlinux'),
            (work/'arch/x86/boot/bzImage', 'native.bzImage'), (work/'.config', 'kernel.config')]:
        shutil.copyfile(source, args.inputs/name)
    (args.inputs/'native-kcflags.txt').write_text('\n')
    wait_for_guest_memory('PLT small AOT link', minimum=12)
    command([sys.executable, '-m', 'tools.aot.build', '--kernel-source', 'kernel',
        '--work', str(work), '--inputs', str(args.inputs), '--config', str(args.inputs/'kernel.config'),
        '--manifest', str(args.aot_inputs/'fixed-component-manifest.json'), '--link-only',
        '--pahole', str(args.pahole), '--jobs', '2'], args.output/'aot-build.log', env)


def prepare(args):
    work = args.inputs.parent/'build'
    recipe = json.loads((args.inputs.parent/'timing/controller-command.json').read_text())
    recipe[recipe.index('-o')+1] = str(args.inputs/'controller')
    # Use the current kernel UAPI, including any concurrent relaxed rule ABI.
    command(recipe, args.output/'controller-build.log')
    shutil.copyfile(args.inputs/'aot.vmlinux', work/'vmlinux')
    exports = args.inputs/'io-uring.symvers'
    lines = [line for line in (work/'vmlinux.symvers').read_text().splitlines()
             if any(name in line.split() for name in
                    ('__io_uring_cmd_do_in_task', '__io_uring_cmd_done'))]
    exports.write_text('\n'.join(lines)+'\n')
    scratch = args.scratch/'module'
    scratch.mkdir(parents=True, exist_ok=True)
    command(['make', '-C', str(ROOT/'kernel'), 'O='+str(work),
        'M='+str(ROOT/'runtime/tests'), 'MO='+str(scratch), 'LLVM=-18',
        'PAHOLE='+str(args.pahole), 'KBUILD_EXTRA_SYMBOLS='+str(exports), '-j2', 'modules'],
        args.output/'module-build.log')
    shutil.copyfile(scratch/'kernel_rule_fixture.ko', args.inputs/'fixture.ko')
    shutil.rmtree(scratch)


def boots(args):
    records = []
    for boot in range(1, args.boots+1):
        wait_for_guest_memory('PLT worker KVM', minimum=12)
        out = args.output/'boots'/str(boot)
        out.mkdir(parents=True, exist_ok=True)
        scratch = args.scratch/'worker-kvm'
        env = dict(os.environ, EBPFOS_KERNEL_RULE_INPUTS=str(args.inputs), EBPFOS_PLT_WORKERS='1')
        (out/'host-boot-id').write_text(Path('/proc/sys/kernel/random/boot_id').read_text())
        start = time.time()
        argv = [sys.executable, '-m', 'pytest', '--guest',
            '--kernel-image='+str(args.inputs/'aot.bzImage'), '--guest-results='+str(out),
            '--basetemp='+str(scratch), '-q',
            'runtime/tests/test_kernel_rule_kvm.py::test_task_entry_versions']
        try:
            command(argv, out/'pytest.log', env)
            records.append(dict(boot=boot, rc=0, seconds=time.time()-start))
        finally:
            (args.output/'boots.json').write_text(json.dumps(records, indent=2)+'\n')
            if scratch.exists():
                shutil.rmtree(scratch)
        print('WORKERS', records[-1], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=('build', 'prepare', 'boots'))
    parser.add_argument('--inputs', type=Path, default=Path('/workspaces/plt-inputs/continuation'))
    parser.add_argument('--aot-inputs', type=Path, default=Path('/workspaces/AOTDEMO-inputs'))
    parser.add_argument('--output', type=Path, default=ROOT/'results/plt-poc-2026-11-04/workers-current')
    parser.add_argument('--scratch', type=Path, default=Path('/var/tmp/plt-poc'))
    parser.add_argument('--pahole', type=Path, default=Path('/workspaces/IMAGE-inputs/pahole'))
    parser.add_argument('--boots', type=int, default=5)
    args = parser.parse_args()
    args.inputs.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    globals()[args.step](args)


if __name__ == '__main__':
    main()
