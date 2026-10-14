"""Execute the admitted exec-release body and the native original separately."""
from pathlib import Path
import subprocess, json, gzip, sys, importlib.util, shutil
ROOT = Path('/workspaces/repository')
B = ROOT / '.build/u-bound-native-callers-20261014'
R = ROOT / 'results/u-bound-native-callers-20261014'
HERE = Path(__file__).resolve().parent
def run(label, args):
    args = list(map(str, args)); p = subprocess.run(args, capture_output=True)
    (R / (label + '.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args, rc=p.returncode)).encode() + b'\n' + p.stdout + p.stderr))
    p.check_returncode()
if sys.argv[1] == 'build':
    module = B / 'module'; module.mkdir(exist_ok=True)
    shutil.copyfile(HERE / 'oracle.c', module / 'oracle.c')
    (module / 'Makefile').write_text('obj-m := oracle.o\n')
    run('oracle-build', ['make', '-s', '-C', ROOT / 'kernel', 'O=' + str(ROOT / '.build/kvm-test-kernel-x86_64'), 'M=' + str(module), '-j2', 'modules'])
    run('native-executor-build', ['clang++-18', '-O2', '-static', '-DNATIVE', HERE / 'execute.cpp', '-o', B / 'execute-native'])
    frozen = ROOT / '.build/wk-busybox-open-scope-20261014T125904Z'
    library = ROOT / '.build/p-formatted-bindings-20261014/image/tools/bpf/resolve_btfids/libbpf/libbpf.a'
    run('bpf-executor-build-matching-library', ['clang++-18', '-O2', '-static', '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/tools/include/uapi'), HERE / 'execute.cpp', frozen / 'field_authority.o', frozen / 'field_authority_load.o', library, '-lelf', '-lz', '-lzstd', '-o', B / 'execute-bpf'])
    sys.exit(0)
arm = sys.argv[1]
label = sys.argv[2] if len(sys.argv) > 2 else 'execution-' + arm
assert arm in ('native', 'bpf')
spec = importlib.util.spec_from_file_location('guest', ROOT / 'experiments/u-imports/atomic-retry-20261011.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.BUILD = B / 'guests'; m.RAW = R
commands = ['/bin/busybox mkdir -p /sys /dev', '/bin/busybox mount -t sysfs sysfs /sys']
files = [(B / ('execute-' + arm), 'execute')]
if arm == 'native':
    image = ROOT / '.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage'
    files.append((B / 'module/oracle.ko', 'oracle.ko'))
    commands += ['/bin/busybox insmod /oracle.ko > /output/module.log 2>&1', '/bin/busybox mknod /dev/u_futex_oracle c 240 0', '/execute > /output/records 2>&1', 'echo $? > /output/rc']
else:
    image = ROOT / '.build/p-formatted-bindings-20261014/image/arch/x86/boot/bzImage'
    files += [(B / '6633/after.o', 'program.o'), (B / '6633/after.fields', 'fields.tsv')]
    commands += ['/execute /program.o /fields.tsv > /output/records 2>&1', 'echo $? > /output/rc']
outputs = m.guest(label, image, '\n'.join(commands), files)
for name, data in outputs.items():
    (R / (label + '-' + name + '.gz')).write_bytes(gzip.compress(data))
print(arm, outputs.get('rc', b'').decode().strip(), outputs.get('records', b'').decode()[-200:])
