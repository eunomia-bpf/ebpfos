#!/usr/bin/env python3
"""Replay a prepared clock export and its separate native/body comparisons."""
from pathlib import Path
import sys, json, gzip, subprocess
sys.path.insert(0, str(Path('.').resolve()))
from runtime.batch import build_runtime
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--work',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--prepared',type=Path,required=True)
args=parser.parse_args()
w=args.work.resolve()
w.mkdir(parents=True,exist_ok=True)
prepared=json.loads(args.prepared.read_text())
source_clock=Path(next(v['object']for v in prepared if v['function']=='clocks_calc_mult_shift')).with_name('component-final.bc')
r=args.out.resolve()
r.mkdir(parents=True,exist_ok=True)
s=Path(__file__).resolve().parent
base = Path('.build/rt-credential-batches-20261020-01')
sdk = Path('.build/rt-distinct-components-image-20261018-01/policy-selection/sdk/kernel')

def run(label, a):
    a = list(map(str, a))
    p = subprocess.run(a, capture_output=True)
    (r / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=a, rc=p.returncode, stdout=p.stdout.decode(errors='replace'), stderr=p.stderr.decode(errors='replace'))).encode()))
    print(label, p.returncode, p.stdout.decode()[-800:], p.stderr.decode()[-1700:], flush=True)
    p.check_returncode()
run('probe-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', '-fshort-wchar', '-I', sdk / 'include/uapi', '-I', sdk / 'tools/include', '-I', sdk / 'tools/lib', '-I', '/usr/include/x86_64-linux-gnu', '-emit-llvm', '-c', s / 'clock_probe.bpf.c', '-o', w / 'probe.bc'])
run('extract-clock', ['llvm-extract-18', '--func=clocks_calc_mult_shift', '--recursive', source_clock, '-o', w / 'clock.bc'])
run('join-probe', [Path('.build/rt-pid-provider-batches-20261020-01/runtime-tools/compiled-imports'), '--source-closure', w / 'probe.bc', w / 'probe-linked.bc', w / 'clock.bc'])
run('probe-codegen', ['llc-18', '-march=bpf', '-mcpu=v3', '-filetype=obj', w / 'probe-linked.bc', '-o', w / 'clock-probe.o'])
run('native-extract', ['llvm-extract-18', '--func=clocks_calc_mult_shift', '--recursive', '/var/tmp/sc-native-inline-cr4-20261012/image/kernel/time/clocksource.o', '-o', w / 'native-clock.bc'])
run('native-object', ['clang-18', '-O2', '-c', w / 'native-clock.bc', '-o', w / 'native-clock.o'])
run('driver-build', ['clang-18', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-static', '-I', 'kernel/tools/lib', '-I', 'kernel/tools/include', s / 'clock_driver.c', w / 'native-clock.o', '.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a', '-lelf', '-lz', '-lzstd', '-o', w / 'clock-test'])
run('hotplug-build', ['clang-18', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-static', s / 'hotplug.c', '-o', w / 'hotplug'])
getters = json.loads(Path('.build/rt-unicode-batches-20261020-01/credential-regression/functions.json').read_text())
getters = [v for v in getters if v['function'] in ['__x64_sys_getuid', '__x64_sys_geteuid']]
clocks = prepared
clocks = [v for v in clocks if v['function'] == 'clocks_calc_mult_shift']
assert len(clocks) == 1 and clocks[0]['status'] == 'emitted'
catalog = getters + clocks
(w / 'catalog.json').write_text(json.dumps(catalog))
rt = w / 'runtime'
rr = r / 'runtime'
rt.mkdir(exist_ok=True)
rr.mkdir(exist_ok=True)
controller, manager = build_runtime([catalog], (base / 'runtime-inputs.json').resolve(), rt, rr)
(w / 'samples.json').write_text(json.dumps([dict(function=v['function'], slot=i, result_bits=v['site']['result_bits'], scalar_differential=False) for i, v in enumerate(catalog)]))
names = [v['function'] for v in catalog]
commands = [dict(op='link', functions=names[:2], require_all=True), dict(op='exec', argv=['/credential-workload'], native_stdout='credentials.txt', stdout='/output/credentials.txt'), dict(op='link', functions=names[2:], require_all=True), dict(op='exec', argv=['/hotplug'], native_stdout='hotplug.csv', stdout='/output/hotplug-first.csv'), dict(op='exec', argv=['/clock-test', 'bpf'], native_stdout='clock.csv', stdout='/output/clock-first.csv'), dict(op='unlink', functions=names, require_all=True), dict(op='rollback'), dict(op='exec', argv=['/hotplug'], native_stdout='hotplug.csv', stdout='/output/hotplug-restored.csv'), dict(op='exec', argv=['/clock-test', 'bpf'], native_stdout='clock.csv', stdout='/output/clock-restored.csv'), dict(op='unlink', functions=names, require_all=True)]
(w / 'commands.jsonl').write_text(''.join((json.dumps(v) + '\n' for v in commands)))
plan = dict(image=str((base / 'framework-image-final/arch/x86/boot/bzImage').resolve()), controller='controller', manager='manager.o', files={'controller': str(controller), 'manager.o': str(manager), 'clock-test': str(w / 'clock-test'), 'clock-probe.o': str(w / 'clock-probe.o'), 'hotplug': str(w / 'hotplug'), 'credential-workload': str((base / 'credential-workload').resolve()), 'sample-plan.json': str(w / 'samples.json'), 'sample-observer.o': str(Path('.build/rt-unicode-batches-20261020-01/batches/sample-observer.o').resolve())}, sessions=[dict(catalog=str(w / 'catalog.json'), commands=str(w / 'commands.jsonl'), environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')], native='/credential-workload > /output/credentials.txt && /hotplug > /output/hotplug.csv && /clock-test native > /output/clock.csv', compare=[dict(native='credentials.txt', compiled='credentials.txt')] + [dict(native=k + '.csv', compiled=k + '-' + phase + '.csv') for k in ['clock', 'hotplug'] for phase in ['first', 'restored']])
(w / 'plan.json').write_text(json.dumps(plan, indent=2))
run('run', ['python3', 'tools/rt.py', 'run', '--plan', w / 'plan.json', '--work', w / 'guest-sleep', '--out', r / 'guest-sleep', '--guest-jobs', '1'])
