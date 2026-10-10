#!/usr/bin/env python3
"""Two read-only four-vCPU canonical KVM guests; never a whole-image run."""
import base64
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import time

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / '.build/u-current-task-control'
OUT = ROOT / 'results/u-current-task-control-20261010'
IMAGE = Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')
BPF_IMAGE = IMAGE


def prepare(btf):
    canonical=IMAGE.parent
    commands=[]
    def run(label,argv,env=None):
        commands.append({'label':label,'argv':list(map(str,argv))})
        with (OUT/(label+'.log')).open('wb') as log:
            subprocess.run(commands[-1]['argv'],stdout=log,stderr=subprocess.STDOUT,
                           cwd=ROOT,env=env,check=True)
        (OUT/'build-commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    def flags(*libs):
        return subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags',
          '--system-libs','--libs',*libs],text=True).split()
    BUILD.mkdir(parents=True,exist_ok=True)
    (BUILD/'libbpf').mkdir(exist_ok=True)
    run('libbpf',['make','-C',ROOT/'kernel/tools/lib/bpf',
                 'OUTPUT='+str(BUILD/'libbpf')+'/', 'EXTRA_CFLAGS=-fPIC'])
    library=BUILD/'libbpf/libbpf.a'
    link=[library,'-lelf','-lz','-lzstd']
    run('prepare-build',['clang++-18',*flags('core','irreader','bitwriter','transformutils'),
        '-O1','-Ikernel/tools/lib',ROOT/'tests/typed-kernel-memory/prepare.cpp',*link,'-o',BUILD/'prepare'])
    run('loader-build',['clang++-18','-std=c++17','-O2','-static','-Ikernel/tools/lib',
        '-Ikernel/tools/include','-Ikernel/include/uapi',ROOT/'tests/typed-kernel-memory/current_task.cpp',
        *link,'-o',BUILD/'control'])
    run('source-extract',['llvm-extract-18','--func=task_prio',
        canonical/'linked-ir.bc','-o',BUILD/'paired.source.bc'])
    run('native-prepare',[BUILD/'prepare',BUILD/'paired.source.bc','task_prio','native-task',BUILD/'native.bc'])
    run('native-opt',['opt-18','-passes=default<O2>,globaldce,verify',BUILD/'native.bc','-o',BUILD/'native.opt.bc'])
    run('native-build',['clang-18','-O2','-static',BUILD/'native.opt.bc','-o',BUILD/'native'])
    run('source-prepare',[BUILD/'prepare',BUILD/'paired.source.bc','task_prio','current-kop-inline',BUILD/'source-control.bc'],
        dict(os.environ,EBPFOS_TYPE_BTF=str(btf)))
    run('source-opt',['opt-18','-passes=default<O2>,globaldce,verify',
        BUILD/'source-control.bc','-o',BUILD/'kop.opt.bc'])
    run('source-codegen',['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',BUILD/'kop.opt.bc','-o',BUILD/'kop.o'])


def guest(label):
    fs = BUILD / ('fs-' + label)
    for directory in ('bin', 'dev', 'proc', 'sys'):
        (fs / directory).mkdir(parents=True, exist_ok=True)
    shutil.copy2('/bin/busybox', fs / 'bin/busybox')
    binary = 'native' if label == 'native' else 'control'
    shutil.copy2(BUILD / binary, fs / binary)
    lines = ['#!/bin/busybox sh', '/bin/busybox mount -t devtmpfs devtmpfs /dev',
             '/bin/busybox mount -t proc proc /proc', '/bin/busybox mount -t sysfs sysfs /sys',
             '/bin/busybox uname -a', 'echo CPUS=$(/bin/busybox nproc)', 'cd /']
    if label == 'native':
        lines += ['/native', 'echo TEST_RC=$?']
    else:
        shutil.copy2(BUILD / 'kop.o', fs / 'kop.o')
        lines += ['/control kop.o', 'echo TEST_RC=$?', 'echo LOGS_BEGIN',
                  '/bin/busybox tar -cf - current-task.* | /bin/busybox gzip -c | /bin/busybox base64',
                  'echo LOGS_END']
    lines += ['echo CONTROL_COMPLETE', 'while true; do /bin/busybox sleep 60; done']
    (fs / 'init').write_text('\n'.join(lines) + '\n')
    (fs / 'init').chmod(0o755)
    listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
    archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                             cwd=fs, input=listing, capture_output=True, check=True).stdout
    initrd = BUILD / (label + '.initramfs.gz')
    initrd.write_bytes(gzip.compress(archive, compresslevel=1))
    argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4',
                          '-m', '1024', '-kernel', IMAGE if label=='native' else BPF_IMAGE, '-initrd', initrd,
                          '-append', 'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
                          '-nographic', '-no-reboot']))
    (OUT / (label + '-command.json')).write_text(json.dumps(argv))
    serial = OUT / (label + '.serial')
    with serial.open('wb') as stream:
        process = subprocess.Popen(argv, stdout=stream, stderr=subprocess.STDOUT)
        deadline = time.monotonic() + 180
        try:
            while time.monotonic() < deadline:
                raw = serial.read_text(errors='replace')
                if 'CONTROL_COMPLETE' in raw:
                    return raw
                if process.poll() is not None:
                    raise RuntimeError(f'{label}: exited before completion')
                time.sleep(1)
            raise RuntimeError(f'{label}: incomplete KVM control')
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def main():
    global OUT,BPF_IMAGE
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--bpf-image',type=Path,default=IMAGE)
    parser.add_argument('--out',type=Path,default=OUT)
    parser.add_argument('--btf',type=Path,help='Prepare objects against this matching image BTF')
    args=parser.parse_args()
    BPF_IMAGE=args.bpf_image.resolve();OUT=args.out.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.btf:
        prepare(args.btf.resolve())
    native = guest('native')
    bpf = guest('bpf')
    encoded = bpf.split('LOGS_BEGIN\n', 1)[1].split('LOGS_END', 1)[0]
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(encoded)), mode='r:gz') as archive:
        for name in ('current-task.verifier', 'current-task.jit'):
            if name in archive.getnames():
                (OUT / name).write_bytes(archive.extractfile(name).read())
    def values(raw, prefix):
        rows = []
        for line in raw.splitlines():
            if line.startswith(prefix + ' nice='):
                row = dict(word.split('=') for word in line.split()[1:])
                rows.append({key: int(value) for key, value in row.items()})
        return rows
    n, b = values(native, 'NATIVE'), values(bpf, 'BPF')
    result = {'native_image': str(IMAGE), 'native_sha256': hashlib.sha256(IMAGE.read_bytes()).hexdigest(),
              'bpf_image': str(BPF_IMAGE), 'bpf_sha256': hashlib.sha256(BPF_IMAGE.read_bytes()).hexdigest(),
              'cpus': 4, 'native': n, 'bpf': b, 'admitted': 'LOAD rc=0 ' in bpf,
              'matches': len(b) == len(n) == 5 and all(
                  x['nice'] == y['nice'] and x['result'] == y['result'] and
                  x['rc'] == y['rc'] == 0 and y['set'] == 0 for x, y in zip(n, b)),
              'wk_gain': None,
              'scope': 'Existing current-task KOperation plus original inlined task_prio; no compiler binding.',
              'native_scope': 'Original canonical IR on a private source-layout task; priority from getpriority.',
              'bpf_scope': 'Original canonical task_prio IR reads the live calling task.',
              'verifier_rules_changed': False, 'limits_changed': False}
    (OUT / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    return 0 if result['matches'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
