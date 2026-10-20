#!/usr/bin/env python3
"""Orchestrate object lifting and separate native/eBPF KVM differential runs."""
import argparse
import base64
import gzip
import json
import shutil
import subprocess
import time
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from kvm_guest import GuestProcess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lifter', type=Path, required=True)
    parser.add_argument('--object', type=Path, required=True)
    parser.add_argument('--set-object', type=Path)
    parser.add_argument('--pilot',choices=('weights','memory','strings','page','blake','module','sha256'),default='weights')
    parser.add_argument('--blake-symbol',choices=('blake2s_compress_ssse3','blake2s_compress_avx512'),default='blake2s_compress_ssse3')
    parser.add_argument('--sha256-symbol',default='sha256_ni_transform',help='assembly export for the existing SHA family differential')
    parser.add_argument('--page-clear',action='store_true',help='exercise the page family with the original register-ABI clear body')
    parser.add_argument('--memory-set-only',action='store_true',help='test the original fill body on both input request series')
    parser.add_argument('--memory-copy-only',action='store_true',help='one copy-family differential test on 1,024 distinct input requests')
    parser.add_argument('--assembly-overlay',type=Path,help='consume the complete assembly batch instead of lifting selected objects')
    parser.add_argument('--memory-copy-symbol',choices=('memcpy_orig','__memcpy','memmove'),default='memcpy_orig',
                        help='original copy entry; __memcpy also links its configured assembly callee')
    parser.add_argument('--memory-overlap',action='store_true',help='extend the memory family with overlapping moves and both original fill entries')
    parser.add_argument('--memory-alignment',type=int,choices=(8,256),default=8,
                        help='actual private-buffer alignment in native and BPF fixtures')
    parser.add_argument('--pointer-state',action='store_true',help='recover typed pointers and exact private-call address projections')
    parser.add_argument('--diagnose-native-lift',action='store_true',
                        help='also run LLVM-native output as an instruction-semantics diagnostic')
    parser.add_argument('--scheduler',choices=('default','source','list-hybrid'),default='default',
                        help='LLVM instruction scheduling strategy before register allocation')
    parser.add_argument('--canonical', type=Path, required=True)
    parser.add_argument('--test-image', type=Path, required=True)
    parser.add_argument('--results', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    args = parser.parse_args()
    if args.memory_set_only and args.pilot!='memory': parser.error('--memory-set-only requires --pilot memory')
    if args.memory_copy_only and (args.pilot!='memory' or args.memory_set_only): parser.error('--memory-copy-only requires --pilot memory without --memory-set-only')
    if args.memory_overlap and (args.pilot!='memory' or args.memory_copy_symbol!='memmove' or args.memory_copy_only or args.memory_set_only): parser.error('--memory-overlap requires the combined memmove memory family')
    build, run = args.build.resolve(), args.results.resolve()
    build.mkdir(parents=True, exist_ok=True)
    run.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(label, argv):
        argv = list(map(str, argv))
        commands.append({'label': label, 'argv': argv})
        (run/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        with (run/(label+'.log')).open('w') as log:
            subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)

    memory=args.pilot=='memory'
    sha256=args.pilot=='sha256'
    blake=args.pilot=='blake'
    page=args.pilot=='page'
    module=args.pilot=='module'
    strings=args.pilot in ('strings','page')
    alternatives=strings or args.memory_overlap or (memory and not args.memory_set_only and args.memory_copy_symbol=='__memcpy')
    feature_options=['--features',args.canonical/'feature-bits.tsv'] if alternatives else []
    functions={args.sha256_symbol} if sha256 else {'int3_selftest_callee'} if module else {args.blake_symbol} if blake else {'copy_page'} if page else {'__memcpy','memcpy_orig','copy_page'} if strings else {'memset_orig'} if args.memory_set_only else {'memcpy_orig','memset_orig'} if memory else {'__sw_hweight32','__sw_hweight64'}
    if page and args.page_clear: functions={'__clear_pages_unrolled'}
    driver=HERE/('sha256_driver.c' if sha256 else 'module_driver.c' if module else 'blake_driver.c' if blake else 'page_driver.c' if page else 'string_driver.c' if strings else 'memory_driver.c' if memory else 'weight_driver.c')
    (build/'selection.txt').write_text(args.sha256_symbol+'\n' if sha256 else 'int3_selftest_callee\n' if module else args.blake_symbol+'\n' if blake else 'copy_page\n' if page else '__memcpy\nmemcpy_orig\n' if strings else 'memset_orig\n' if args.memory_set_only else 'memcpy_orig\n' if memory else '__sw_hweight32\n__sw_hweight64\n')
    if page and args.page_clear: (build/'selection.txt').write_text('__clear_pages_unrolled\n')
    if memory and not args.memory_set_only and args.memory_copy_symbol=='__memcpy':
        functions.add('__memcpy')
        (build/'selection.txt').write_text('__memcpy\nmemcpy_orig\n')
    if args.memory_copy_only: functions.discard('memset_orig')
    if memory and args.memory_copy_symbol=='memmove':
        functions.discard('memcpy_orig');functions.add('memmove')
        (build/'selection.txt').write_text('memmove\n')
    if args.memory_overlap: functions.add('memset')
    driver_options=['-DBLAKE_SYMBOL='+args.blake_symbol] if blake else ['-DMEMORY_SET_ONLY'] if args.memory_set_only else []
    if sha256: driver_options+=['-DSHA256_SYMBOL='+args.sha256_symbol]
    if page and args.page_clear: driver_options+=['-DPAGE_CLEAR','-mno-red-zone']
    if args.memory_copy_only: driver_options+=['-DMEMORY_COPY_ONLY']
    if args.memory_overlap: driver_options+=['-DMEMORY_OVERLAP','-fno-builtin-memset','-fno-builtin-memmove']
    if memory: driver_options+=['-DMEMORY_ALIGNMENT='+str(args.memory_alignment),'-DMEMORY_COPY_SYMBOL='+args.memory_copy_symbol]
    if args.assembly_overlay and args.pilot=='weights': driver_options+=['-DREGISTER_ARGUMENTS']
    command('driver', ['clang-18','-target','bpf','-O2','-g',*driver_options,'-emit-llvm','-c',driver,'-o',build/'driver.bc'])
    if args.assembly_overlay:
        command('assembly-batch-link',['llvm-link-18',build/'driver.bc',args.assembly_overlay,'-o',build/'lifted.bc'])
        command('retain-family-subprograms',['opt-18','-passes=forceattrs,verify',
            *['-force-attribute='+f+':noinline' for f in sorted(functions)],build/'lifted.bc','-o',build/'lifted.bc'])
    else:
        command('lift', [args.lifter,build/'driver.bc',args.object,build/'selection.txt',build/'lifted.bc',run/'lift.json','--no-inline',*feature_options])
    second_object=(memory and not args.memory_set_only and not args.memory_copy_only) or (strings and not page)
    lift_second=second_object and not args.assembly_overlay
    if lift_second:
        if not args.set_object: raise ValueError('--set-object required for memory pilot')
        (build/'set-selection.txt').write_text('copy_page\n' if strings else
            'memset\nmemset_orig\n' if args.memory_overlap else 'memset_orig\n')
        command('lift-set', [args.lifter,build/'lifted.bc',args.set_object,build/'set-selection.txt',build/'memory.bc',run/'lift-set.json','--no-inline',*feature_options])
    command('opt', ['opt-18','-passes=internalize,default<O2>,verify',
        # Retain fixture-buffer BTF linkage: libbpf uses a page-aligned mmapable
        # data map for externally visible globals, satisfying their alignment.
        '-internalize-public-api-list=write_closure_driver,closure_license,closure_answer'+(',destination,source' if memory else ''),
        build/('memory.bc' if lift_second else 'lifted.bc'),'-o',build/'final.bc'])
    loop_flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','--system-libs'],text=True).split()
    plugin_dependencies = ['-I'+str(ROOT/'kernel/tools/lib'), '-I'+str(ROOT/'kernel/tools/include'),
                           '-l:libbpf.so.1', '-lelf', '-lz']
    loop_flags += plugin_dependencies
    command('constant-loop-plugin',['clang++-18','-shared','-fPIC',ROOT/'tools/componentizer/idioms/constant_loop_counts.cpp',*loop_flags,'-std=c++17','-O2','-o',build/'constant-loop-counts.so'])
    command('constant-loops',['opt-18','-load-pass-plugin='+str(build/'constant-loop-counts.so'),
        '-passes=function(loop-simplify,ebpfos-constant-loop-counts,instcombine,simplifycfg,dce),verify',build/'final.bc','-o',build/'final.bc'])
    command('pointer-offset-plugin',['clang++-18','-shared','-fPIC',ROOT/'tools/componentizer/idioms/constant_pointer_offsets.cpp',*loop_flags,'-std=c++17','-O2','-o',build/'constant-pointer-offsets.so'])
    command('constant-tables',['opt-18','-load-pass-plugin='+str(build/'constant-pointer-offsets.so'),
        '-passes=function(loop-simplify,loop-unroll-full,ebpfos-constant-pointer-offsets),default<O2>,verify',
        '-unroll-threshold=100000','-unroll-full-max-count=16',build/'final.bc','-o',build/'final.bc'])
    # O2 may restore pointer comparisons in loops that were not unrolled.
    command('remaining-constant-loops',['opt-18','-load-pass-plugin='+str(build/'constant-loop-counts.so'),
        '-passes=function(loop-simplify,ebpfos-constant-loop-counts,instcombine,simplifycfg,dce),verify',build/'final.bc','-o',build/'final.bc'])
    if args.pointer_state:
        for name in ('pointer_argument_bits','pointer_register_state'):
            command(name+'-plugin',['clang++-18','-shared','-fPIC',ROOT/('tools/componentizer/idioms/'+name+'.cpp'),*loop_flags,'-std=c++17','-O2','-o',build/(name+'.so')])
        command('pointer-state',['opt-18','-load-pass-plugin='+str(build/'pointer_argument_bits.so'),
            '-load-pass-plugin='+str(build/'pointer_register_state.so'),
            '-passes=ebpfos-pointer-argument-bits,ebpfos-pointer-argument-bits,function(ebpfos-pointer-register-state),default<O2>,verify',
            build/'final.bc','-o',build/'final.bc'])
        command('memory-loops-plugin',['clang++-18','-shared','-fPIC',ROOT/'tools/componentizer/idioms/memory_loops.cpp',*loop_flags,'-std=c++17','-O2','-o',build/'memory-loops.so'])
        command('memory-loops',['opt-18','-load-pass-plugin='+str(build/'memory-loops.so'),
            '-passes=ebpfos-memory-loops,function(instcombine,simplifycfg,dce),verify',build/'final.bc','-o',build/'final.bc'])
        command('scaled-guards-plugin',['clang++-18','-shared','-fPIC',ROOT/'tools/componentizer/idioms/scaled_nonzero_guards.cpp',*loop_flags,'-std=c++17','-O2','-o',build/'scaled-guards.so'])
        command('scaled-guards',['opt-18','-load-pass-plugin='+str(build/'scaled-guards.so'),
            '-passes=function(ebpfos-scaled-nonzero-guards),verify',build/'final.bc','-o',build/'final.bc'])
        command('integer-roundtrips-plugin',['clang++-18','-shared','-fPIC',ROOT/'tools/componentizer/idioms/guarded_integer_roundtrips.cpp',*loop_flags,'-std=c++17','-O2','-o',build/'integer-roundtrips.so'])
        command('integer-roundtrips',['opt-18','-load-pass-plugin='+str(build/'integer-roundtrips.so'),
            '-passes=function(ebpfos-guarded-integer-roundtrips,instcombine,simplifycfg,dce),verify',build/'final.bc','-o',build/'final.bc'])
        command('pointer-identities-plugin',['clang++-18','-shared','-fPIC',ROOT/'tools/componentizer/idioms/pointer_identities.cpp',*loop_flags,'-std=c++17','-O2','-o',build/'pointer-identities.so'])
        command('pointer-identities',['opt-18','-load-pass-plugin='+str(build/'pointer-identities.so'),
            '-passes=function(ebpfos-pointer-identities,instcombine,simplifycfg,dce),verify',build/'final.bc','-o',build/'final.bc'])
        command('pointer-induction-plugin',['clang++-18','-shared','-fPIC',ROOT/'tools/componentizer/idioms/pointer_induction.cpp',*loop_flags,'-std=c++17','-O2','-o',build/'pointer-induction.so'])
        command('pointer-induction',['opt-18','-load-pass-plugin='+str(build/'pointer-induction.so'),
            '-passes=function(ebpfos-pointer-induction,instcombine,simplifycfg,dce),verify',build/'final.bc','-o',build/'final.bc'])
    command('exact-loop-counts',['opt-18','-load-pass-plugin='+str(build/'constant-loop-counts.so'),
        '-passes=function(loop-simplify,ebpfos-exact-loop-counts,instcombine,simplifycfg,dce),verify',build/'final.bc','-o',build/'final.bc'])
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','--system-libs'],text=True).split()
    command('subprogram-plugin',['clang++-18','-shared','-fPIC',*flags,'-std=c++17',
        ROOT/'tools/componentizer/component_link/subprograms.cpp',*plugin_dependencies,'-o',build/'subprograms.so'])
    command('subprograms',['opt-18','-load-pass-plugin='+str(build/'subprograms.so'),
        '-passes=ebpfos-component-subprograms,verify',build/'final.bc','-o',build/'final.bc'])
    codegen_error=None
    try:
        # LLVM's late loop strength reduction restores separate pointer
        # recurrences. Preserve the count-derived addressing for BPF.
        command('codegen', ['llc-18','-mtriple=bpf','-mcpu=v3','-pre-RA-sched='+args.scheduler,*(['-disable-lsr'] if args.pointer_state else []),'-filetype=obj',build/'final.bc','-o',build/'closure.o'])
    except subprocess.CalledProcessError as failure:
        # Retain native diagnostics even when the BPF backend fails. Never
        # execute or count a stale/partial object from the failed codegen.
        codegen_error=failure
    (run/'compile-status.json').write_text(json.dumps({'bpf_codegen':codegen_error is None},indent=2)+'\n')
    command('native-driver', ['clang-18','-O2','-g','-DNATIVE_ORACLE',*driver_options,'-c',driver,'-o',build/'native-driver.o'])
    native_objects=[args.object]
    if module:
        native_objects=[build/'module-native.o']
        # Keep the original code sections and expose its local ELF entry.
        # Discard unrelated export/initcall records with undefined C targets.
        command('oracle-module-code',['llvm-objcopy-18','--only-section=.init.text',
            '--only-section=.entry.text','--only-section=.note.GNU-stack',
            '--globalize-symbol=int3_selftest_callee',args.object,native_objects[0]])
    if memory:
        # Expose local ELF symbols for the oracle; instruction bytes unchanged.
        native_objects=[build/'set-native.o'] if args.memory_set_only else [build/'copy-native.o'] if args.memory_copy_only else [build/'copy-native.o',build/'set-native.o']
        for source,dest,function in zip((args.object,) if args.memory_set_only or args.memory_copy_only else (args.object,args.set_object),native_objects,('memset_orig',) if args.memory_set_only else (args.memory_copy_symbol,) if args.memory_copy_only else (args.memory_copy_symbol,'memset_orig')):
            command('oracle-symbol-'+function,['llvm-objcopy-18','--globalize-symbol='+function,source,dest])
    oracle_options=[]
    if alternatives:
        if strings: native_objects=[args.object] if page else [args.object,args.set_object]
        features={int(row.split()[0]):int(row.split()[1]) for row in (args.canonical/'feature-bits.tsv').read_text().splitlines() if row and not row.startswith('#')}
        (build/'machine_features.h').write_text('static const unsigned char asm_machine_features[]={'+','.join(str(features.get(i,255)) for i in range(max(features)+1))+'};\n')
        (build/'alternatives.ld').write_text('SECTIONS { .altinstructions : { asm_alternatives_start = .; KEEP(*(.altinstructions)) asm_alternatives_end = .; } } INSERT AFTER .text;\n')
        command('native-alternatives',['clang++-18','-O2','-I',build,'-c',HERE/'native_alternatives.cpp','-o',build/'native-alternatives.o'])
        native_objects.append(build/'native-alternatives.o')
        oracle_options=['-Wl,-T,'+str(build/'alternatives.ld')]
    command('native-link', ['clang-18','-static',build/'native-driver.o',*native_objects,*oracle_options,'-o',build/'oracle'])
    if args.diagnose_native_lift:
        source_functions=build/('memory.bc' if lift_second else 'lifted.bc')
        command('extract-native-lift',['llvm-extract-18','--keep-const-init',*['--func='+f for f in sorted(functions)],source_functions,'-o',build/'native-functions.bc'])
        command('native-lift-codegen',['clang-18','-O2','-target','x86_64-linux-gnu','-c',build/'native-functions.bc','-o',build/'lifted-native.o'])
        command('native-lift-link',['clang-18','-static',build/'native-driver.o',build/'lifted-native.o','-o',build/'lifted-oracle'])
    memory_runner_options=[]
    if memory:
        command('memory-map-observer',['clang++-18','-O2','-DMEMORY_REQUIRED_ALIGNMENT='+str(args.memory_alignment),
            '-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include','-c',HERE/'memory_map_observer.cpp','-o',build/'memory-map-observer.o'])
        memory_runner_options=(*(['-DWRITE_VALUE_WORDS=256'] if args.memory_overlap else []),build/'memory-map-observer.o','-Wl,--wrap=bpf_object__load','-lstdc++')
    command('runner', ['clang++-18' if strings or blake else 'clang-18','-O2','-static',*(['-DASM_ANSWER_WORDS=48'] if blake else []),*(['-DWRITE_BITMAP_DRIVER'] if memory or sha256 else []),'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',HERE/'string_runner.cpp' if strings or blake else ROOT/'experiments/u-imports/write_closure_runner.c',
        *memory_runner_options,args.canonical/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',build/'runner'])
    for name in ('lifted.bc','final.bc','selection.txt',*(['closure.o'] if codegen_error is None else [])):
        shutil.copy2(build/name,run/name)

    def guest(mode, image):
        native_mode=mode in ('native','lifted-native')
        fs=build/('rootfs-'+mode)
        if fs.exists(): shutil.rmtree(fs)
        for directory in ('bin','dev','proc','sys'): (fs/directory).mkdir(parents=True,exist_ok=True)
        shutil.copy2('/bin/busybox',fs/'bin/busybox')
        shutil.copy2(build/('lifted-oracle' if mode=='lifted-native' else 'oracle' if native_mode else 'runner'),fs/'run')
        if not native_mode: shutil.copy2(build/'closure.o',fs/'closure.o')
        (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
echo ASM_CPUS=$(/bin/busybox nproc)
/run RUN_ARGUMENT > /execution.log 2>&1
status=$?
echo EXECUTION_BEGIN
/bin/busybox gzip -c /execution.log | /bin/busybox base64
echo EXECUTION_END
if [ -f /verifier.log ]; then
 echo VERIFIER_BEGIN
 /bin/busybox gzip -c /verifier.log | /bin/busybox base64
 echo VERIFIER_END
fi
echo ASM_RC=$status
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
'''.replace('RUN_ARGUMENT','--load-only' if mode=='admission' else ''))
        (fs/'init').chmod(0o755)
        listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
        archive=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],input=listing,cwd=fs,capture_output=True,check=True).stdout
        initramfs=build/(mode+'-initramfs.gz')
        initramfs.write_bytes(gzip.compress(archive,compresslevel=1))
        argv=list(map(str,['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m','2048',
            '-kernel',image,'-initrd',initramfs,'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']))
        commands.append({'label':mode+'-kvm','argv':argv})
        (run/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        path=run/(mode+'-kvm.log')
        with path.open('w') as log:
            process=GuestProcess(argv, timeout=600,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
            try:
                deadline=time.monotonic()+600
                while process.poll() is None and time.monotonic()<deadline:
                    if 'ASM_RC=' in path.read_text(): process.shutdown(); break
                    time.sleep(.2)
            finally:
                process.terminate()
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired: process.kill(); process.wait()
        text=path.read_text()
        if 'VERIFIER_BEGIN' in text:
            encoded=text.split('VERIFIER_BEGIN',1)[1].split('VERIFIER_END',1)[0]
            (run/(mode+'-verifier.log')).write_bytes(gzip.decompress(base64.b64decode(encoded)))
        execution=''
        if 'EXECUTION_END' in text:
            encoded_execution=text.split('EXECUTION_BEGIN',1)[1].split('EXECUTION_END',1)[0]
            execution=gzip.decompress(base64.b64decode(encoded_execution)).decode()
            (run/(mode+'-execution.log')).write_text(execution)
        if 'ASM_RC=0' not in text or 'ASM_CPUS=4' not in text:
            raise RuntimeError(f'{mode} failed; see {path}')
        if not native_mode:
            bodies={line.split('=',1)[1].strip() for line in execution.splitlines() if line.startswith('WRITE_BODY name=')}
            if not functions<=bodies:
                raise RuntimeError(f'{mode} did not retain the lifted bodies: {bodies}')
            (run/(mode+'-bodies.json')).write_text(json.dumps(sorted(bodies),indent=2)+'\n')
        return [line.strip() for line in execution.splitlines() if line.startswith('CASE ')]

    diagnostic=None
    if args.diagnose_native_lift:
        diagnostic=guest('lifted-native',args.canonical/'image.bzImage')
        if blake:
            from blake_review import expected_case
            for line in diagnostic:
                _,function,seed,result,untouched,*values=line.split()
                assert list(map(int,values))==expected_case(int(seed)+int(function)*512)
                assert int(result)==int(untouched)==0
            assert len(diagnostic)==1024
            (run/'native-lift-numeric-review.json').write_text(json.dumps({
                'cases':1024,'differences':0,'execution':'LLVM-native IR in KVM; not eBPF or same-function native differential evidence'},indent=2)+'\n')
    native_error=None
    try:
        native=guest('native',args.canonical/'image.bzImage')
    except RuntimeError as failure:
        native=None
        native_error=failure
    if diagnostic is not None and native is not None:
        if len(native)!=1024 or native!=diagnostic:
            raise RuntimeError('LLVM-native lifted-code diagnostic differs from the assembly oracle')
        (run/'native-lift-diagnostic.json').write_text(json.dumps({
            'paired_cases':1024,'differences':0,'execution':'native machine code in KVM; not eBPF admission'},indent=2)+'\n')
    if codegen_error is not None: raise codegen_error
    bpf=guest('bpf',args.test_image)
    guest('admission',args.canonical/'image.bzImage')
    if len(bpf)!=1024:raise RuntimeError('incomplete eBPF cases; raw guest logs retained')
    # Independent mathematical review is a bounded test, not a proof.
    for line in bpf:
        _,function,seed,result,untouched,*values = line.split()
        if sha256:
            from sha256_review import expected_case
            assert list(map(int,values))==expected_case(int(seed)+int(function)*512)
            assert int(result)==int(untouched)==0
        elif module:
            seed=int(seed);function=int(function)
            words=[((seed*0x01010101)^(i*0x1234567)^0xa5a5a5a5)&0xffffffff for i in range(8)]
            words[seed&7 if function else (seed>>3)&7]=0x1234
            expected=[words[2*i]|(words[2*i+1]<<32) for i in range(4)]
            assert list(map(int,values))==expected and int(result)==int(untouched)==0
        elif blake:
            from blake_review import expected_case
            assert list(map(int,values))==expected_case(int(seed)+int(function)*512)
            assert int(result)==0 and int(untouched)==0
        elif strings:
            seed=int(seed);function=int(function);seed=seed+function*512 if page else seed;mask=(1<<64)-1
            expected=bytearray().join((((i*0x0102030405060708)&mask)^((seed*0x0101010101010101)&mask)^0xa5a5a5a5a5a5a5a5).to_bytes(8,'little') for i in range(512))
            source=b''.join((((i*0x0807060504030201)&mask)^((seed*0x1717171717171717)&mask)^0x5a5a5a5a5a5a5a5a).to_bytes(8,'little') for i in range(512))
            dst=8+((seed>>4)&7);src=8+(seed&7);length=seed%97
            if page and args.page_clear: expected[:]=bytes(4096)
            elif page or function: expected[:]=source
            else: expected[dst:dst+length]=source[src:src+length]
            observed=b''.join(int(v).to_bytes(8,'little') for v in values)
            assert observed==expected+source and int(result)==0 and int(untouched)==0
        elif memory:
            seed=int(seed);function=int(function)
            if args.memory_overlap:
                expected=bytearray(((i*3+seed*7)^0xa5)&255 for i in range(1024))
                source=bytes(((i*17+seed*11)^0x5a)&255 for i in range(1024))
                length=seed if seed<8 else (seed*97)%769
                dst=128+((seed>>4)&15);src=128+(seed&15);overlap=(seed>>6)&3
                if overlap==1:dst=src
                if overlap==2:dst=src+16
                if overlap==3:src=dst+16
                if overlap in (2,3) and seed&32:
                    length=704
                    if overlap==2:src=seed&15;dst=src+256
                    else:dst=seed&15;src=dst+256
                original=bytes(expected) if overlap else source
                expected[dst:dst+length]=bytes([seed&255])*length if function else original[src:src+length]
                observed=b''.join(int(v).to_bytes(8,'little') for v in values)
                assert observed==expected+source
                assert int(result)==int(untouched)==0
                continue
            if args.memory_copy_only: seed+=function*512
            expected=bytearray(((i*3+seed*7)^0xa5)&255 for i in range(128))
            source=bytes(((i*17+seed*11)^0x5a)&255 for i in range(128))
            dst=8+((seed>>4)&7);src=8+(seed&7);length=seed%97
            expected[dst:dst+length]=bytes([seed&255])*length if args.memory_set_only or (function and not args.memory_copy_only) else source[src:src+length]
            observed=b''.join(int(v).to_bytes(8,'little') for v in values)
            assert observed==expected+source and int(result)==0 and int(untouched)==0
        else:
            expected=(int(values[0])&(0xffffffff if int(function)==0 else 0xffffffffffffffff)).bit_count()
            assert int(result)==expected and int(untouched)==0
    if native_error is not None:
        # Independent numerical checks and a stock load do not establish a
        # same-function native differential result or a qualified closure.
        (run/'bpf-control.json').write_text(json.dumps({
            'functions':sorted(functions),'canonical_stock_load':True,
            'bpf_execution_cases':1024,'numeric_review_differences':0,
            'same_function_native_differential':False,
            'native_failure':str(native_error),'qualified_closure':False},indent=2)+'\n')
        raise native_error
    if len(native)!=1024 or native!=bpf:
        raise RuntimeError('native/lifted result mismatch; raw guest logs retained')
    summary={'selections':len(functions),'paired_cases':1024,'differences':0,'numeric_review_cases':1024,
             'source_objects':list(map(str,(args.object,args.set_object) if second_object else (args.object,))),
             'functions':sorted(functions),'canonical_admission':True,
             **({'memory_alignment':args.memory_alignment,'memory_lengths':[0,768] if args.memory_overlap else [0,96],
                 'memory_overlap':args.memory_overlap,
                 'memory_copy_symbol':args.memory_copy_symbol} if memory else {}),
             **({'assembly_overlay':str(args.assembly_overlay)} if args.assembly_overlay else {}),
             'context':'private 128-byte state/guard and 128-byte source buffers; one/two full blocks; original caller contexts unmeasured' if sha256 else 'private 32-byte stack buffer for the plain module-assembly helper; INT3 exception caller unmeasured' if module else 'private 128-byte Blake2s state and 256-byte source; caller contexts unmeasured' if blake else 'private 4096-byte source/destination map buffers; caller contexts unmeasured' if strings else 'private memory buffers' if memory else 'private scalar fixture'}
    (run/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary),flush=True)


if __name__=='__main__': main()
