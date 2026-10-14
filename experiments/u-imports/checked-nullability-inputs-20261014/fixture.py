"""Recheck unchanged guarded-object execution on the corrected compiler."""
from pathlib import Path
import gzip, importlib.util, json, os, subprocess, sys

ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-checked-nullability-inputs-20261014'
R = ROOT / 'results/u-checked-nullability-inputs-20261014'
OLD = ROOT / '.build/u-guarded-object-inputs-20261014'
IMAGE = ROOT / '.build/p-native-unused-bulk-20261014/image'
if sys.argv[1] == 'build':
    for label, args in [
        ('types', ['opt-18', '-load-pass-plugin=' + str(B / 'types.so'), '-passes=ebpfos-btf-object-types,verify', OLD / 'fixture-source.bc', '-o', B / 'fixture.bc']),
        ('body', ['llvm-diff-18', OLD / 'fixture-source.bc', B / 'fixture.bc', 'guarded_owner']),
        ('object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', B / 'fixture.bc', '-o', B / 'fixture.o'])]:
        args = list(map(str, args))
        result = subprocess.run(args, env={**os.environ, 'EBPFOS_TYPE_BTF': str(IMAGE / 'vmlinux')}, capture_output=True)
        (R / ('fixture-' + label + '.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args, rc=result.returncode)).encode() + b'\n' + result.stdout + result.stderr))
        result.check_returncode()
    assert (B / 'fixture.o').read_bytes() == (OLD / 'fixture-after.o').read_bytes()
    print('representative ELF identical')
    sys.exit(0)
arm = sys.argv[1]
spec = importlib.util.spec_from_file_location('guest', ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.BUILD = B / 'guests'; m.RAW = R
commands = ['/bin/busybox mkdir -p /sys /dev', '/bin/busybox mount -t sysfs sysfs /sys']
if arm == 'native':
    image = ROOT / '.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
    files = [(OLD / 'module/oracle.ko', 'oracle.ko'), (OLD / 'execute-native', 'execute')]
    commands += ['/bin/busybox insmod /oracle.ko > /output/module.log 2>&1', '/bin/busybox mknod /dev/u_guarded_oracle c 240 0', '/execute > /output/records 2>&1']
else:
    assert arm == 'after'
    image = IMAGE / 'arch/x86/boot/bzImage'
    files = [(OLD / 'execute-bpf', 'execute'), (B / 'fixture.o', 'program.o'), (OLD / 'fixture-after.fields', 'fields')]
    commands += ['/execute /program.o /fields > /output/records 2>&1']
commands += ['echo $? > /output/rc']
outputs = m.guest('fixture-' + arm, image, '\n'.join(commands), files)
for name, data in outputs.items():
    (R / ('fixture-' + arm + '-' + name + '.gz')).write_bytes(gzip.compress(data))
print(arm, outputs.get('rc', b'').decode().strip())
