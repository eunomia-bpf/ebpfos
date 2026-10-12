#!/usr/bin/env python3
"""Scoped carried-bitmap compiler check and separate native KVM differential."""
from pathlib import Path
import gzip
import importlib.util
import json
import random
import struct
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-bitmap-word'
RAW=ROOT/'results/u-bitmap-word-20261012'
KERNEL=ROOT/'.build/u-image-nonnull/image'
SOURCE=ROOT/'.build/u-cleared-bitmap/actual-wk-unit.bc'
SNAPSHOT=ROOT/'.build/u-cpu-pointer-stores/snapshot/experiments/wk-whole-kernel'
sys.path.insert(0,str(SNAPSHOT))
spec=importlib.util.spec_from_file_location('u_word_wk',SNAPSHOT/'run.py')
wk=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=wk
spec.loader.exec_module(wk)
wk.KERNEL_BUILD=KERNEL


def command(name,arguments):
    arguments=list(map(str,arguments))
    result=subprocess.run(arguments,capture_output=True,env=wk.environment())
    (RAW/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(
        dict(argv=arguments,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
    result.check_returncode()
    return result.stdout


def guests():
    spec=importlib.util.spec_from_file_location('u_word_guest',
        ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    helper=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=helper
    spec.loader.exec_module(helper)
    helper.BUILD=BUILD/'guests'
    helper.BUILD.mkdir(exist_ok=True)
    helper.RAW=RAW
    return helper


def build():
    import shutil
    snapshot=BUILD/'snapshot/tools'
    if not snapshot.exists():
        shutil.copytree(ROOT/'.build/u-null-joins/snapshot/tools',snapshot)
    for name in ('bitmap_scan_bounds.h','bitmap_word_progress.h',
                 'test_bitmap_word_progress.py','test_bitmap_scan_bounds.py'):
        shutil.copyfile(ROOT/'tools/componentizer/idioms'/name,
            snapshot/'componentizer/idioms'/name)
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags',
        '--system-libs','--libs','core','analysis','passes'],text=True).split()
    command('plugin-final-build',['clang++-18','-O2','-shared','-fPIC',*flags,
        '-std=c++17',snapshot/'componentizer/whole_kernel/lower_cttz.cpp',
        '-o',BUILD/'cttz.so'])
    tools=BUILD/'products'
    tools.mkdir(exist_ok=True)
    for path in (ROOT/'.build/u-bitmap-start/products-after').iterdir():
        target=tools/path.name
        if not target.exists():target.symlink_to(
            (BUILD/'cttz.so').resolve() if path.name=='cttz.so' else path.resolve())
    for label,name in [('word-controls','test_bitmap_word_progress.py'),
                       ('cursor-controls','test_bitmap_scan_bounds.py')]:
        command(label,['python3',snapshot/'componentizer/idioms'/name,
            '--plugin',BUILD/'cttz.so','--out',BUILD/label])


def core():
    tools=BUILD/'products'
    output=BUILD/'core-after'
    output.mkdir(exist_ok=True)
    stage,diagnostic,obj=wk.lower(tools,SOURCE,output,RAW/'core-after')
    assert obj,(stage,diagnostic)
    command('driver',[tools/'driver','--input',output/'types.bc','--entry',
        'hrtimer_bases_first','--btf',KERNEL/'vmlinux','--out',output/'driver.bc'])
    command('object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
        output/'driver.bc','-o',output/'driver.o'])
    command('fields',[tools/'field-tool','--input',output/'driver.bc','--btf',
        KERNEL/'vmlinux','--table',output/'scalar','--load-table',output/'fields',
        '--report',output/'sites'])
    outputs=guests().guest('bitmap-word-core-after',KERNEL/'arch/x86/boot/bzImage',
        '/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
        '/loader /after.o /output/after /after.fields > /output/load.log 2>&1',
        [(ROOT/'.build/u-log-quiet/loader','loader'),(output/'driver.o','after.o'),
         (output/'fields','after.fields')])
    for name,data in outputs.items():(RAW/('core-'+name+'.gz')).write_bytes(gzip.compress(data))
    assert json.loads(outputs['after.json'])['rc']==0
    assert b"('__wk_btf_687274696d65725f62617365735f6669727374') is safe" in outputs['after.verifier']


def differential():
    output=BUILD/'differential'
    output.mkdir(exist_ok=True)
    tools=BUILD/'products'
    command('diff-source',['clang-18','-O1','-g','-emit-llvm','-c',
        ROOT/'tests/typed-kernel-memory/bitmap_word_source.c','-o',output/'source.bc'])
    driver=ROOT/'.build/u-radix-shifts/scalar-driver'
    for arm,extra in [('native',['--native']),('bpf',[])]:
        command('diff-'+arm+'-entry',[driver,'--input',output/'source.bc',
            '--entry','bitmap_word_scan',*extra,'--out',output/(arm+'-source.bc')])
    command('diff-native-object',['llc-18','-relocation-model=pic',
        '-mtriple=x86_64-linux-gnu','-filetype=obj',output/'native-source.bc','-o',output/'native.o'])
    stage,diagnostic,obj=wk.lower(tools,output/'bpf-source.bc',output,RAW/'diff-lower')
    assert obj,(stage,diagnostic)
    command('diff-native-executor',['clang++-18','-O2','-static','-DNATIVE',
        ROOT/'tests/typed-kernel-memory/bitmap_scan_execute.cpp',output/'native.o','-o',output/'native'])
    base=ROOT/'.build/u-core-cpu/kernel-source/tools'
    command('diff-bpf-executor',['clang++-18','-O2','-static',
        '-I',base/'lib','-I',base/'include','-I',base/'include/uapi',
        ROOT/'tests/typed-kernel-memory/bitmap_scan_execute.cpp',base/'lib/bpf/libbpf.a',
        '-lelf','-lz','-lzstd','-o',output/'bpf'])
    words=[0,0xffffffff,0x80000000,0x7fffffff,0x55555555,0xaaaaaaaa]
    words += [1<<bit for bit in range(32)]
    generator=random.Random(20261012)
    words += [generator.getrandbits(32) for _ in range(2048-len(words))]
    inputs=[word | (generator.getrandbits(32)<<32) for word in words]
    (output/'inputs.bin').write_bytes(b''.join(struct.pack('<6Q',word,
        0x123456789abcdef0,0x0123456789abcdef,0xa55aa55aa55aa55a,
        0x55aa55aa55aa55aa,0xeeeeeeeeeeeeeeee) for word in inputs))
    helper=guests()
    records={}
    for arm,image in [('native',Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')),
                      ('bpf',KERNEL/'arch/x86/boot/bzImage')]:
        files=[(output/arm,'executor'),(output/'inputs.bin','inputs.bin')]
        if arm=='bpf':files.append((obj,'source.o'))
        command_text=('/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
            if arm=='bpf' else '')+'/executor /source.o /inputs.bin > /output/execute.log 2>&1\necho $? > /output/rc'
        outputs=helper.guest('bitmap-word-'+arm,image,command_text,files)
        assert outputs['rc'].strip()==b'0',(arm,outputs['execute.log'][-1000:])
        records[arm]=[line for line in outputs['execute.log'].splitlines() if line.startswith(b'SCALAR,')]
    assert len(records['native'])==len(records['bpf'])==2048
    assert records['native']==records['bpf']
    for row in records['bpf']:
        word=int(row.split(b',')[2]) & 0xffffffff
        actual=int(row.split(b',')[-1])
        expected=0 if word else 1<<63
        for bit in range(32):
            if word&(1<<bit):expected=(expected*33+bit+1)&0xffffffffffffffff
        assert actual==expected,(word,actual,expected)
    (RAW/'differential.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        records=2048,differences=0,independent_expected=True,packet_guards=5,
        source_zero_exits=words.count(0),source_full_masks=words.count(0xffffffff))).encode()))
    print('BITMAP_WORD_DIFFERENTIAL 2048 matches;5 packet guards',flush=True)


if __name__=='__main__':
    BUILD.mkdir(exist_ok=True)
    RAW.mkdir(exist_ok=True)
    build()
    core()
    differential()
