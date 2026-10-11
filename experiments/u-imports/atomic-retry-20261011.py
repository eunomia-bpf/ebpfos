#!/usr/bin/env python3
"""Two touched canonical bodies; sole full-image measurement belongs to WK."""
import base64
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tarfile
import time

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = Path('/workspaces/canonical/20261006-2d3e88d9f')
RAW = ROOT/'results/u-atomic-retry-20261011'
BUILD = ROOT/'.build/u-atomic-retry/replay'
PRIOR = ROOT/'results/proto-atomic-or-retry-collapse-20261011'
FROZEN = ROOT/'.build/u-percpu-symbols'
NAMES = ['irq_work_claim', 'ring_buffer_record_off']
BASELINE_COMMIT = 'a998bb87c'


def packed(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data))


def run(label, argv, **kwargs):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True, **kwargs)
    packed(RAW/(label+'.log.gz'), json.dumps(dict(argv=argv, rc=result.returncode)).encode()+
           b'\n'+result.stdout+result.stderr)
    if result.returncode:
        raise RuntimeError(label+': '+result.stderr.decode(errors='replace')[-3000:])
    return result.stdout


def guest(label, image, commands, files):
    fs = BUILD/(label+'-fs')
    for name in ['bin', 'dev', 'proc', 'output']:
        (fs/name).mkdir(parents=True, exist_ok=True)
    shutil.copyfile('/bin/busybox', fs/'bin/busybox')
    (fs/'bin/busybox').chmod(0o755)
    for source, name in files:
        shutil.copyfile(source, fs/name)
        (fs/name).chmod(0o755)
    (fs/'init').write_text('#!/bin/busybox sh\n'
                         '/bin/busybox mount -t devtmpfs devtmpfs /dev\n'
                         '/bin/busybox mount -t proc proc /proc\n'
                         '/bin/busybox uname -a\n'+commands+'\n'
                         'echo RESULTS_BEGIN\n'
                         '/bin/busybox tar -cf - -C /output . | /bin/busybox gzip -c | /bin/busybox base64\n'
                         'echo RESULTS_END\necho CONTROL_COMPLETE\n'
                         'while :; do /bin/busybox sleep 1; done\n')
    (fs/'init').chmod(0o755)
    listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
    archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                             cwd=fs, input=listing, capture_output=True, check=True)
    initrd = BUILD/(label+'-initramfs.gz')
    packed(initrd, archive.stdout)
    argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4',
                         '-m', '1024', '-kernel', image, '-initrd', initrd,
                         '-append', 'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
                         '-nographic', '-no-reboot']))
    serial = BUILD/(label+'-serial.log')
    with serial.open('wb') as output:
        process = subprocess.Popen(argv, stdout=output, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic()+300
            while process.poll() is None and time.monotonic() < deadline:
                if b'CONTROL_COMPLETE' in serial.read_bytes()[-8192:]:
                    break
                time.sleep(.5)
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
    raw = serial.read_bytes()
    packed(RAW/(label+'-serial.log.gz'), raw)
    packed(RAW/(label+'-command.json.gz'), json.dumps(dict(argv=argv,
           image_sha256=hashlib.file_digest(image.open('rb'), 'sha256').hexdigest())).encode())
    if b'CONTROL_COMPLETE' not in raw:
        raise RuntimeError(label+' guest incomplete')
    encoded = b''.join(raw.split(b'RESULTS_BEGIN', 1)[1].split(b'RESULTS_END', 1)[0].split())
    data = base64.b64decode(encoded, validate=True)
    (RAW/(label+'-outputs.tar.gz')).write_bytes(data)
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as outputs:
        return {member.name.removeprefix('./'): outputs.extractfile(member).read()
                for member in outputs if member.isfile()}


def main():
    RAW.mkdir(); BUILD.mkdir(parents=True, exist_ok=True)
    for path in [Path(__file__), ROOT/'experiments/u-imports/atomic-retry-execute.cpp',
                 ROOT/'tools/componentizer/idioms/atomic_retry_updates.h',
                 ROOT/'tools/componentizer/idioms/memory_loops.cpp',
                 ROOT/'tools/componentizer/idioms/test_atomic_retry_updates.py']:
        packed(RAW/'sources'/(path.name+'.gz'), path.read_bytes())
    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                                '--system-libs', '--libs', 'core', 'analysis',
                                                'passes', 'transformutils', 'irreader', 'bitwriter'], text=True))
    baseline = BUILD/'memory-old.cpp'
    baseline.write_bytes(subprocess.check_output(['git', 'show', BASELINE_COMMIT+':tools/componentizer/idioms/memory_loops.cpp']))
    packed(RAW/'sources/memory-old.cpp.gz', baseline.read_bytes())
    for arm, source in [('old', baseline), ('new', ROOT/'tools/componentizer/idioms/memory_loops.cpp')]:
        tools = BUILD/arm; tools.mkdir(exist_ok=True)
        for path in FROZEN.glob('*.so'):
            if path.name != 'memory.so' and path.exists():
                (tools/path.name).symlink_to(path)
        run(arm+'-build', ['clang++-18', '-O2', *flags, '-std=c++17', '-fPIC', '-shared',
                           '-Wl,-z,defs', source, '-o', tools/'memory.so'])
    run('host', ['python3', ROOT/'tools/componentizer/idioms/test_atomic_retry_updates.py',
                '--plugin', BUILD/'new/memory.so', '--data', BUILD/'host.json'])
    packed(RAW/'host.json.gz', (BUILD/'host.json').read_bytes())
    sys.path.insert(0, str(ROOT/'experiments/wk-whole-kernel'))
    spec = importlib.util.spec_from_file_location('u_atomic_wk', ROOT/'experiments/wk-whole-kernel/run.py')
    wk = importlib.util.module_from_spec(spec); sys.modules[spec.name] = wk; spec.loader.exec_module(wk)
    wk.KERNEL_BUILD = ROOT/'.build/wk-typed-store-094d11884/image'
    libs = [CANONICAL/'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd']
    for tool in ['wrapper']:
        run(tool+'-build', ['clang++-18', '-O2', *flags, '-std=c++17',
                            ROOT/'experiments/proto/atomic-or-retry-collapse'/(tool+'.cpp'), '-o', BUILD/tool])
    common = ['clang++-18', '-O2', '-static', '-I', ROOT/'kernel/tools/lib', '-I', ROOT/'kernel/tools/include']
    run('loader-build', [*common, ROOT/'experiments/proto/atomic-or-retry-collapse/load.cpp', *libs, '-o', BUILD/'loader'])
    native = []; rows = []
    for index, name in enumerate(NAMES):
        unit = BUILD/(name+'.bc')
        unit.write_bytes(gzip.decompress((PRIOR/(name+'-unit.bc.gz')).read_bytes()))
        for arm in ['old', 'new']:
            work = BUILD/(arm+'-'+name); work.mkdir()
            stage, diagnostic, obj = wk.lower(BUILD/arm, unit, work, RAW/'compile'/(arm+'-'+name))
            if obj is None:
                raise RuntimeError(name+': '+stage+' '+diagnostic)
            run(arm+'-'+name+'-driver', [FROZEN/'driver', '--input', work/'types.bc', '--entry', name,
                                       '--btf', CANONICAL/'vmlinux.btf', '--out', work/'driver.bc'])
            number = 2*index+(arm == 'new')
            run(str(number)+'-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                                        work/'driver.bc', '-o', BUILD/(str(number)+'.o')])
            packed(RAW/(str(number)+'.o.gz'), (BUILD/(str(number)+'.o')).read_bytes())
            packed(RAW/(str(number)+'.ll.gz'), run(str(number)+'-ir', ['llvm-dis-18', work/'driver.bc', '-o', '-']))
            rows.append(dict(function=name, arm=arm, object=number,
                             body_instructions=wk.instruction_count(BUILD/(str(number)+'.o'), name)))
        run(name+'-native-wrapper', [BUILD/'wrapper', unit, name, 'native', BUILD/(name+'-native.bc')])
        run(name+'-native-codegen', ['llc-18', '-mtriple=x86_64-linux-gnu', '-filetype=obj',
                                   BUILD/(name+'-native.bc'), '-o', BUILD/(name+'-native.o')])
        native.append(BUILD/(name+'-native.o'))
    execute = ROOT/'experiments/u-imports/atomic-retry-execute.cpp'
    run('native-executor-build', [*common, '-DNATIVE_ORACLE', execute, *native, '-pthread', '-o', BUILD/'native'])
    run('bpf-executor-build', [*common, execute, *libs, '-pthread', '-o', BUILD/'bpf'])
    files = [(BUILD/'loader', 'loader')]+[(BUILD/f'{i}.o', f'{i}.o') for i in range(4)]
    loads = guest('stock-load', CANONICAL/'image.bzImage',
                  '\n'.join(f'/loader /{i}.o /output/{i} > /output/{i}.libbpf 2>&1' for i in range(4)), files)
    for row in rows:
        i = row['object']; verdict = json.loads(loads[f'{i}.json']); row.update(verdict)
        text = loads[f'{i}.verifier'].decode(errors='replace')
        row['verifier_summary'] = next(line for line in reversed(text.splitlines()) if line.startswith('processed '))
        row['global_safe'] = 'safe for any args that match' in text
        if row['arm'] == 'new':
            assert row['rc'] == 0 and row['global_safe'], row
        else:
            assert row['rc'] != 0, row
    packed(RAW/'verdicts.json.gz', json.dumps(rows, indent=2).encode())
    native_outputs = guest('native', CANONICAL/'image.bzImage',
        '\n'.join(f'/execute unused {name} {extent} > /output/{index}.csv 2> /output/{index}.err; echo $? > /output/{index}.rc'
                  for index, (name, extent) in enumerate(zip(NAMES, [32,256]))), [(BUILD/'native', 'execute')])
    bpf_outputs = guest('bpf', wk.KERNEL_BUILD/'arch/x86/boot/bzImage',
        '\n'.join(f'/execute /{2*index+1}.o {name} {extent} > /output/{index}.csv 2> /output/{index}.err; echo $? > /output/{index}.rc'
                  for index, (name, extent) in enumerate(zip(NAMES, [32,256]))),
        [(BUILD/'bpf', 'execute'), (BUILD/'1.o', '1.o'), (BUILD/'3.o', '3.o')])
    differentials = []
    for i, name in enumerate(NAMES):
        assert native_outputs[f'{i}.rc'].strip() == b'0', native_outputs[f'{i}.err']
        assert bpf_outputs[f'{i}.rc'].strip() == b'0', bpf_outputs[f'{i}.err']
        left = list(csv.DictReader(io.StringIO(native_outputs[f'{i}.csv'].decode())))
        right = list(csv.DictReader(io.StringIO(bpf_outputs[f'{i}.csv'].decode())))
        assert len(left) == len(right) == 4128
        assert all(x['outside'] == x['errors'] == '0' for x in left+right)
        mismatches = sum(x != y for x,y in zip(left,right))
        assert not mismatches, (name, mismatches)
        differentials.append(dict(function=name, sequential_cases=4096, concurrent_rounds=32,
                                  concurrent_calls_per_arm=8192, differences=mismatches))
    packed(RAW/'differential.json.gz', json.dumps(differentials, indent=2).encode())
    identities = {str(p.relative_to(ROOT)):hashlib.file_digest(p.open('rb'), 'sha256').hexdigest()
                  for p in [*BUILD.glob('*.o'), BUILD/'old/memory.so', BUILD/'new/memory.so',
                            FROZEN/'driver', BUILD/'loader', BUILD/'native', BUILD/'bpf']}
    packed(RAW/'identities.json.gz', json.dumps(identities, indent=2).encode())
    print(json.dumps(dict(verdicts=rows, differentials=differentials)), flush=True)


def resume_guests():
    # The failed init reached no loader. Reuse the already compiled bytes,
    # retain the panic console, and give the corrected transport a new name.
    packed(RAW/'sources/atomic-retry-20261011-fixed.py.gz', Path(__file__).read_bytes())
    sys.path.insert(0, str(ROOT/'experiments/wk-whole-kernel'))
    spec = importlib.util.spec_from_file_location('u_atomic_wk', ROOT/'experiments/wk-whole-kernel/run.py')
    wk = importlib.util.module_from_spec(spec); sys.modules[spec.name] = wk; spec.loader.exec_module(wk)
    rows = [dict(function=name, arm=arm, object=2*index+(arm=='new'),
                 body_instructions=wk.instruction_count(BUILD/f'{2*index+(arm=="new")}.o', name))
            for index, name in enumerate(NAMES) for arm in ['old', 'new']]
    files = [(BUILD/'loader', 'loader')]+[(BUILD/f'{i}.o', f'{i}.o') for i in range(4)]
    loads = guest('stock-load-fixed', CANONICAL/'image.bzImage',
                  '\n'.join(f'/loader /{i}.o /output/{i} > /output/{i}.libbpf 2>&1' for i in range(4)), files)
    for row in rows:
        i=row['object'];row.update(json.loads(loads[f'{i}.json']))
        text=loads[f'{i}.verifier'].decode(errors='replace')
        row['verifier_summary']=next(line for line in reversed(text.splitlines()) if line.startswith('processed '))
        row['global_safe']='safe for any args that match' in text
        assert (row['rc']==0 and row['global_safe']) if row['arm']=='new' else row['rc']!=0, row
    packed(RAW/'verdicts.json.gz',json.dumps(rows,indent=2).encode())
    native_outputs=guest('native',CANONICAL/'image.bzImage',
        '\n'.join(f'/execute unused {name} {extent} > /output/{index}.csv 2> /output/{index}.err; echo $? > /output/{index}.rc'
                  for index,(name,extent) in enumerate(zip(NAMES,[32,256]))),[(BUILD/'native','execute')])
    bpf_outputs=guest('bpf',ROOT/'.build/wk-typed-store-094d11884/image/arch/x86/boot/bzImage',
        '\n'.join(f'/execute /{2*index+1}.o {name} {extent} > /output/{index}.csv 2> /output/{index}.err; echo $? > /output/{index}.rc'
                  for index,(name,extent) in enumerate(zip(NAMES,[32,256]))),
        [(BUILD/'bpf','execute'),(BUILD/'1.o','1.o'),(BUILD/'3.o','3.o')])
    differences=[]
    for i,name in enumerate(NAMES):
        assert native_outputs[f'{i}.rc'].strip()==b'0',native_outputs[f'{i}.err']
        assert bpf_outputs[f'{i}.rc'].strip()==b'0',bpf_outputs[f'{i}.err']
        left=list(csv.DictReader(io.StringIO(native_outputs[f'{i}.csv'].decode())))
        right=list(csv.DictReader(io.StringIO(bpf_outputs[f'{i}.csv'].decode())))
        assert len(left)==len(right)==4128
        assert all(x['outside']==x['errors']=='0' for x in left+right)
        mismatches=sum(x!=y for x,y in zip(left,right));assert not mismatches,(name,mismatches)
        differences.append(dict(function=name,sequential_cases=4096,concurrent_rounds=32,
                                concurrent_calls_per_arm=8192,differences=mismatches))
    packed(RAW/'differential.json.gz',json.dumps(differences,indent=2).encode())
    identities={str(p.relative_to(ROOT)):hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
                for p in [*BUILD.glob('*.o'),BUILD/'old/memory.so',BUILD/'new/memory.so',FROZEN/'driver',
                          BUILD/'loader',BUILD/'native',BUILD/'bpf']}
    packed(RAW/'identities.json.gz',json.dumps(identities,indent=2).encode())
    print(json.dumps(dict(verdicts=rows,differentials=differences)),flush=True)


if __name__ == '__main__':
    if '--resume-guests' in sys.argv:
        resume_guests()
    else:
        main()
