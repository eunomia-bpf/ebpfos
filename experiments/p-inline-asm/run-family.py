#!/usr/bin/env python3
"""One instruction-family test; native and eBPF run separately."""
import argparse
import base64
import gzip
import json
from pathlib import Path
import shutil
import shlex
import subprocess
import tarfile
import time
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from kvm_guest import GuestProcess

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--plugin',type=Path,required=True)
parser.add_argument('--asm-file-plugin',type=Path)
parser.add_argument('--kop-bindings-plugin',type=Path)
parser.add_argument('--units-tool',type=Path,help='normal WK module preparation for module-assembly tests')
parser.add_argument('--subprogram-plugin',type=Path,help='normal component subprogram finalization for outlined computational opcodes')
parser.add_argument('--import-subprogram-plugin',type=Path,help='normal source text-section and global-call preparation')
parser.add_argument('--gdtr-load',action='store_true',help='idtr family: read and reload this CPU GDTR')
parser.add_argument('--gdtr-read',action='store_true',help='idtr family: read GDTR with SGDT instead of IDTR transfers')
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--load-only',action='store_true',help='load the family on its declared image without executing cases')
parser.add_argument('--prepare-only',action='store_true',help='compile the family control for a shared load batch; start no guest')
parser.add_argument('--admission-define',action='append',default=[],help='compile a declared source control for a load-only check')
parser.add_argument('--rejection-fragment',help='expected verifier diagnostic in a load-only rejection check')
parser.add_argument('--build',type=Path,required=True)
parser.add_argument('--canonical',type=Path,default=Path('/workspaces/canonical/20261006-2d3e88d9f'))
parser.add_argument('--test-image',type=Path,required=True)
parser.add_argument('--file-user-windows',action='store_true',help='user-windows: real file body with two cleanup exits; compare AC and scalar/data outputs')
parser.add_argument('--irq-exports',action='store_true',help='irq-regions: retain real static pointer save/restore calls and check missing cleanup')
parser.add_argument('--native-image',type=Path,help='kernel with the built-in privileged native instruction-family control')
parser.add_argument('--test-btf',type=Path,help='BTF of the execution guest when instruction descriptors differ')
parser.add_argument('--libbpf',type=Path,help='loader archive with feature probes supported by the execution guest')
parser.add_argument('--admission-kernel-build',type=Path,help='alternate L1 build: use its vmlinux BTF and bzImage together for stock admission')
parser.add_argument('--xadd-descriptor',action='store_true',help='XADD family: omit source alignment facts for both widths and check rejection of an actually misaligned word')
parser.add_argument('--bit-descriptor',action='store_true',help='LOCK BTS/BTR64 family: omit source alignment facts and check signed bit-string addressing with existing recipes')
parser.add_argument('--local-bit-carry',action='store_true',help='local-bits family: bind the unlocked carry descriptor and test CF and inverted CF')
parser.add_argument('--inline-call-alternatives',action='store_true',help='caller-registers: configured inline arithmetic replaces the original calls and keeps native-proved upper bits')
parser.add_argument('--native-integer-definitions',action='store_true',help='caller-registers: prove upper halves after unconditional 32-bit integer writes')
parser.add_argument('--register-widths',action='store_true',help='arithmetic: constraint widths, decoded 32-bit definitions and subsequent full-register reads')
parser.add_argument('--unused-goto-results',action='store_true',help='branches: outputs defined only on successors that observe them')
parser.add_argument('--register-progress',action='store_true',help='configured-cfg: prove pointer/count progress at every return')
parser.add_argument('--register-alignment',action='store_true',help='configured-cfg: aligned addresses and word/tail count splitting')
parser.add_argument('--nonvolatile-cmov',action='store_true',help='conditional-moves: test non-sideeffect assembly and its unconditional memory source')
parser.add_argument('--baseline-plugin',type=Path,help='nonvolatile-cmov: compare admission of the false-predicate scalar source control')
parser.add_argument('--retired-source-objects',action='store_true',help='configured-cfg: recover missing census objects from exact linked image extents')
parser.add_argument('--linked-entry-tails',action='store_true',help='configured-cfg: stripped linked entries and separate tail-callee prototypes')
parser.add_argument('--constant-tables',action='store_true',help='configured-cfg: file-backed RIP-relative literals and indexed table addresses from assembled objects')
parser.add_argument('--phase-frames',action='store_true',help='indexed-frames: correlated counter/phase PHIs and direct C argument ranges')
parser.add_argument('--immediate-ports',action='store_true',help='port-io: include immediate encodings with a live unchanged RDX')
parser.add_argument('--string-ports',action='store_true',help='port-io: test INS/OUTS widths, REP, indices, count and flags')
parser.add_argument('--local-bit-toggle',action='store_true',help='local-bits carry family: also test unlocked BTC and its separate image binding')
parser.add_argument('--exchange-descriptor',action='store_true',help='XCHG family: omit helper alignment facts and check rejection of actually misaligned words')
parser.add_argument('--locked-xor',action='store_true',help='memory-logical: exact byte/halfword LOCK XOR and bounds refusals')
parser.add_argument('--narrow-exchanges',action='store_true',help='memory-exchange: exact byte and halfword exchanges, odd addresses and short-span refusal')
parser.add_argument('--late-memory',action='store_true',help='retry MC memory rules after the normal optimizer')
parser.add_argument('--offset-fixture-plugin',type=Path,help='narrow-bits or following-paths: test the same source addresses with GEP inbounds promises removed')
parser.add_argument('--atomic-witness',action='store_true',help='narrow-bits: original full-word atomic accesses establish the storage proof')
parser.add_argument('--following-alignment',action='store_true',help='exchange or narrow-bits family: use following source accesses for alignment/span facts')
parser.add_argument('--family',choices=('rep-bytes','fault-stores','fault-store-immediates','runtime-capture','idtr','control-writes','protected-calls','irq-regions','wrmsr-unchecked','rdmsr-unchecked','user-windows','unsigned-multiply','selector-read','fsbase-read','cache-control','combined-cr3','rep-words','ntstores','c-caller-registers','port-io','random','memory-logical','fault-prefetch','fault-movzx','constant-calls','caller-registers','configured-cfg','shared-fixups','local-bits','locked-addsub','locked-incdec','locked-compare','xadd','following-paths','pointer-compare','conditional-moves','merged-exchanges','memory-exchange','late-arithmetic','private-bit-updates','indexed-gs','module-writes','locked-logical','narrow-bits','narrow-arrays','memory-choices','sha256','avx2','indexed-frames','local-exchanges','local-arithmetic','arithmetic','atomics','bit-tests','locked-bits','carry','machine-queries','fences','cache','population','calls','branches','memory-writes','memory-compare','strings'),default='arithmetic')
args=parser.parse_args()
if (args.admission_define or args.rejection_fragment) and not args.load_only:
    parser.error('admission controls require --load-only')
if args.file_user_windows and args.family!='user-windows':
    parser.error('--file-user-windows requires user-windows')
if args.irq_exports and args.family!='irq-regions':
    parser.error('--irq-exports requires irq-regions')
if args.gdtr_load and (args.family!='idtr' or args.gdtr_read):
    parser.error('--gdtr-load requires idtr without --gdtr-read')
if args.gdtr_read and args.family!='idtr':
    parser.error('--gdtr-read requires idtr')
if args.narrow_exchanges and (args.family!='memory-exchange' or args.exchange_descriptor):
    parser.error('--narrow-exchanges requires memory-exchange without wide-word alignment controls')
if args.family in ('runtime-capture','idtr','control-writes','cache-control','selector-read','user-windows','rdmsr-unchecked','wrmsr-unchecked','irq-regions') and not args.native_image:
    parser.error('this family requires --native-image')
if args.family in ('runtime-capture','idtr','control-writes','user-windows','rdmsr-unchecked','wrmsr-unchecked','irq-regions') and not args.kop_bindings_plugin:
    parser.error('this family requires --kop-bindings-plugin and matching image BTF')
if args.phase_frames and args.family!='indexed-frames':
    parser.error('--phase-frames requires indexed-frames')
if args.linked_entry_tails and args.family!='configured-cfg':
    parser.error('--linked-entry-tails requires configured-cfg')
if args.constant_tables and (args.family!='configured-cfg' or args.linked_entry_tails or args.retired_source_objects):
    parser.error('--constant-tables requires configured-cfg with its assembled object')
admission_btf=args.admission_kernel_build.resolve()/'vmlinux' if args.admission_kernel_build else args.canonical/'vmlinux.btf'
admission_image=args.admission_kernel_build.resolve()/'arch/x86/boot/bzImage' if args.admission_kernel_build else args.canonical/'image.bzImage'
out=args.out.resolve();build=args.build.resolve()
out.mkdir(parents=True,exist_ok=True);build.mkdir(parents=True,exist_ok=True)
commands=[]
def command(label,argv,cwd=ROOT,**kwargs):
    argv=list(map(str,argv));commands.append(dict(label=label,argv=argv))
    (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    with (out/(label+'.log')).open('wb') as log:
        subprocess.run(argv,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,check=True,**kwargs)

def guest(mode,image,object_path=None,expect_rejected=False,rejection_fragment="misaligned"):
    native=mode=='native';kernel_oracle=native and args.family=='combined-cr3'
    native_builtin=native and args.family in ('runtime-capture','idtr','control-writes','cache-control','selector-read','user-windows','rdmsr-unchecked','wrmsr-unchecked','irq-regions');fs=build/('rootfs-'+mode)
    for directory in ('bin','dev','proc','sys'): (fs/directory).mkdir(parents=True,exist_ok=True)
    shutil.copy2('/bin/busybox',fs/'bin/busybox')
    shutil.copy2(build/('oracle' if native and not kernel_oracle and not native_builtin else 'runner'),fs/'run')
    if kernel_oracle:shutil.copy2(build/'native.o',fs/'closure.o')
    elif not native:shutil.copy2(object_path or build/('execution.o' if mode=='bpf' and args.test_btf else 'closure.o'),fs/'closure.o')
    (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/run ARG > /execution.log 2>&1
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
'''.replace('ARG','--load-only' if mode.startswith('admission') else '').replace(
        '/run  > /execution.log 2>&1',
        "/bin/busybox dmesg | /bin/busybox sed -n 's/^.*CASE /CASE /p' > /execution.log\n/bin/busybox dmesg | /bin/busybox grep -q NATIVE_DONE"
        if native_builtin else '/run  > /execution.log 2>&1'))
    if args.family in ('runtime-capture','idtr','control-writes','rdmsr-unchecked','wrmsr-unchecked','irq-regions'):
        script=(fs/'init').read_text().replace('echo ASM_RC=$status','echo KERNEL_BEGIN\n/bin/busybox dmesg | /bin/busybox gzip -c | /bin/busybox base64\necho KERNEL_END\necho ASM_RC=$status')
        (fs/'init').write_text(script)
    if args.family=='idtr' and not native:
        script=(fs/'init').read_text().replace('\n/run ', '\n/bin/busybox taskset -c 0 /run ')
        (fs/'init').write_text(script)
    (fs/'init').chmod(0o755)
    listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
    archive=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],input=listing,cwd=fs,capture_output=True,check=True).stdout
    initramfs=build/(mode+'-initramfs.gz');initramfs.write_bytes(gzip.compress(archive,compresslevel=1))
    argv=list(map(str,['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m','2048',
        '-kernel',image,'-initrd',initramfs,'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']))
    if args.family=='fsbase-read' and not native:argv[argv.index('-append')+1]+=' earlyprintk=serial,ttyS0,115200'
    if native_builtin:argv[argv.index('-append')+1]+={
        'runtime-capture':' p_runtime_capture_native','idtr':' p_idtr_native','control-writes':' p_control_writes_native','selector-read':' p_selector_native','cache-control':' p_cache_native',
        'user-windows':' p_user_window_native','rdmsr-unchecked':' p_rdmsr_unchecked_native','wrmsr-unchecked':' p_wrmsr_unchecked_native','irq-regions':' p_irq_region_native'}[args.family]
    if args.family=='port-io':argv+=['-device','pc-testdev']
    commands.append(dict(label=mode+'-kvm',argv=argv));(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    path=out/(mode+'-kvm.log')
    with path.open('w') as log:
        process=GuestProcess(argv, timeout=300,stdout=log,stderr=subprocess.STDOUT)
        try:
            deadline=time.monotonic()+300
            while process.poll() is None and time.monotonic()<deadline:
                if 'ASM_RC=' in path.read_text():process.shutdown(); break
                time.sleep(.2)
        finally:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait()
    text=path.read_text()
    for kind in ('EXECUTION','VERIFIER','KERNEL'):
        if kind+'_END' in text:
            data=gzip.decompress(base64.b64decode(text.split(kind+'_BEGIN',1)[1].split(kind+'_END',1)[0]))
            (out/(mode+'-'+kind.lower()+'.log')).write_bytes(data)
    if expect_rejected:
        verdict=(out/(mode+'-verifier.log')).read_text()
        if 'ASM_RC=1' not in text or rejection_fragment not in verdict:
            raise RuntimeError(f'{mode}: expected a stock {rejection_fragment} rejection: {path}')
    elif 'ASM_RC=0' not in text:raise RuntimeError(f'{mode} failed: {path}')
    return [line for line in (out/(mode+'-execution.log')).read_text().splitlines() if line.startswith('CASE ')]

def file_control(name,define,rejection_fragment):
    command(name+'-driver',['clang-18','-target','x86_64-linux-gnu','-O2','-g',
        '-D'+define,'-emit-llvm','-c',source,'-o',build/(name+'.bc')])
    command(name+'-file-lift',['opt-18',*file_bindings,'-load-pass-plugin='+str(args.asm_file_plugin.resolve()),
        '-passes='+file_pass+'ebpfos-asm-file-batch,verify',build/(name+'.bc'),'-o',build/(name+'-functions.bc')],
        env=dict(__import__('os').environ,EBPFOS_ASM_FILES_CATALOG=str(build/'catalog.json'),
            EBPFOS_TYPE_BTF=str(admission_btf),EBPFOS_ASM_FILES_FEATURES=str(args.canonical/'feature-bits.tsv'),
            EBPFOS_ASM_FILES_IMAGE='none',EBPFOS_ASM_FILES_REPORT=str(out/(name+'-assembly-report.json'))))
    command(name+'-lift',['opt-18',*fixture_options,*binding_plugins,'-load-pass-plugin='+str(args.plugin.resolve()),
        '-passes='+binding_pass+'p-x86-lower,internalize,default<O2>,verify',
        build/(name+'-functions.bc'),'-o',build/(name+'-lifted.bc')],
        env=dict(__import__('os').environ,EBPFOS_TYPE_BTF=str(admission_btf)))
    command(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/(name+'-lifted.bc'),'-o',build/(name+'.o')])
    for suffix in ('.bc','-lifted.bc','.o'):shutil.copy2(build/(name+suffix),out/(name+suffix))
    guest('admission-'+name,admission_image,build/(name+'.o'),expect_rejected=True,rejection_fragment=rejection_fragment)

def inline_control(name,define,rejection_fragment,plugin=None,expect_rejected=True):
    command(name+'-driver',['clang-18','-target','x86_64-linux-gnu','-O2','-g',
        '-D'+define,*(['-DIRQ_EXPORT_DRIVER'] if args.irq_exports else []),*(['-DGDTR_READ'] if args.gdtr_read else []),*(['-DGDTR_LOAD'] if args.gdtr_load else []),'-emit-llvm','-c',source,'-o',build/(name+'.bc')])
    command(name+'-lift',['opt-18',*binding_plugins,'-load-pass-plugin='+str((plugin or args.plugin).resolve()),
        '-passes='+binding_pass+'p-x86-lower,default<O2>,verify',
        build/(name+'.bc'),'-o',build/(name+'-lifted.bc')],
        env=dict(__import__('os').environ,EBPFOS_TYPE_BTF=str(admission_btf)))
    command(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/(name+'-lifted.bc'),'-o',build/(name+'.o')])
    for suffix in ('.bc','-lifted.bc','.o'):shutil.copy2(build/(name+suffix),out/(name+suffix))
    guest('admission-'+name,admission_image,build/(name+'.o'),expect_rejected=expect_rejected,rejection_fragment=rejection_fragment)

try:
    source=HERE/('selector_read_driver.c' if args.family=='selector-read' else 'fsbase_read_driver.c' if args.family=='fsbase-read' else 'cache_control_driver.c' if args.family=='cache-control' else 'combined_cr3_driver.c' if args.family=='combined-cr3' else 'rep_word_driver.c' if args.family in ('rep-words','rep-bytes') else 'ntstore_driver.c' if args.family=='ntstores' else 'c_caller_register_driver.c' if args.family=='c-caller-registers' else 'port_io_driver.c' if args.family=='port-io' else 'random_driver.c' if args.family=='random' else 'memory_logical_driver.c' if args.family=='memory-logical' else 'fault_prefetch_driver.c' if args.family=='fault-prefetch' else 'fault_movzx_driver.c' if args.family=='fault-movzx' else 'constant_call_driver.c' if args.family=='constant-calls' else 'caller_register_driver.c' if args.family=='caller-registers' else 'cfg_driver.c' if args.family=='configured-cfg' else 'shared_fixup_driver.c' if args.family=='shared-fixups' else 'local_bit_driver.c' if args.family=='local-bits' else 'addsub_driver.c' if args.family=='locked-addsub' else 'incdec_driver.c' if args.family=='locked-incdec' else 'locked_compare_driver.c' if args.family=='locked-compare' else 'xadd_driver.c' if args.family=='xadd' else 'following_paths_driver.c' if args.family=='following-paths' else 'pointer_cmp_driver.c' if args.family=='pointer-compare' else 'cmov_driver.c' if args.family=='conditional-moves' else 'merged_exchange_driver.c' if args.family=='merged-exchanges' else 'exchange_driver.c' if args.family=='memory-exchange' else 'late_arithmetic_driver.c' if args.family=='late-arithmetic' else 'private_bits_driver.c' if args.family=='private-bit-updates' else 'indexed_gs_driver.c' if args.family=='indexed-gs' else 'module_writes_driver.c' if args.family=='module-writes' else 'logical_driver.c' if args.family=='locked-logical' else 'narrow_array_driver.c' if args.family=='narrow-arrays' else 'narrow_bits_driver.c' if args.family=='narrow-bits' else 'move_choices_driver.c' if args.family=='memory-choices' else 'sha256_driver.c' if args.family=='sha256' else 'memory_compare_driver.c' if args.family=='memory-compare' else 'vector_driver.c' if args.family=='avx2' else 'frame_driver.c' if args.family=='indexed-frames' else 'cache_driver.c' if args.family=='cache' else 'fence_driver.c' if args.family=='fences' else 'string_driver.c' if args.family=='strings' else 'memory_driver.c' if args.family=='memory-writes' else 'branch_driver.c' if args.family=='branches' else 'query_driver.c' if args.family=='machine-queries' else 'call_driver.c' if args.family=='calls' else 'carry_driver.c' if args.family=='carry' else 'locked_bits_driver.c' if args.family=='locked-bits' else 'atomic_driver.c' if args.family in ('atomics','local-arithmetic','local-exchanges') else 'bits_driver.c' if args.family in ('bit-tests','population') else 'family_driver.c')
    if args.family=='rep-bytes':source=HERE/'rep_word_driver.c'
    if args.family=='user-windows':source=HERE/'user_window_driver.c'
    if args.family=='runtime-capture':source=HERE/'runtime_capture_driver.c'
    if args.family=='idtr':source=HERE/'idtr_driver.c'
    if args.family=='control-writes':source=HERE/'control_write_driver.c'
    if args.family=='rdmsr-unchecked':source=HERE/'rdmsr_unchecked_driver.c'
    if args.family=='wrmsr-unchecked':source=HERE/'wrmsr_unchecked_driver.c'
    if args.family=='irq-regions':source=HERE/'irq_region_driver.c'
    if args.family=='protected-calls':source=HERE/'protected_call_driver.c'
    if args.family in ('fault-stores','fault-store-immediates'):source=HERE/'fault_store_driver.c'
    if args.family=='unsigned-multiply':source=HERE/'unsigned_multiply_driver.c'
    if args.narrow_exchanges:source=HERE/'narrow_exchange_driver.c'
    if args.register_progress:
        if args.family!='configured-cfg':raise ValueError('--register-progress requires configured-cfg')
        source=HERE/'register_progress_driver.c'
    if args.register_alignment:
        if args.family!='configured-cfg':raise ValueError('--register-alignment requires configured-cfg')
        source=HERE/'register_alignment_driver.c'
    if args.locked_xor:
        if args.family!='memory-logical' or not args.kop_bindings_plugin:raise ValueError('--locked-xor requires memory-logical and instruction bindings')
        source=HERE/'locked_xor_driver.c'
    defines=['-DPOPULATION_DRIVER'] if args.family=='population' else ['-DLOCAL_ARITHMETIC_DRIVER'] if args.family=='local-arithmetic' else ['-DLOCAL_EXCHANGE_DRIVER'] if args.family=='local-exchanges' else []
    if args.family=='rep-bytes':defines.append('-DREP_BYTE_DRIVER')
    if args.gdtr_read:defines+=['-DGDTR_READ']
    if args.gdtr_load:defines+=['-DGDTR_LOAD']
    defines+=['-D'+control for control in args.admission_define]
    if args.unused_goto_results:
        if args.family!='branches':raise ValueError('--unused-goto-results requires branches')
        defines.append('-DUNUSED_GOTO_RESULTS')
    if args.nonvolatile_cmov:
        if args.family!='conditional-moves':raise ValueError('--nonvolatile-cmov requires conditional-moves')
        defines.append('-DCMOV_NONVOLATILE_DRIVER')
    if args.baseline_plugin and not args.nonvolatile_cmov:
        raise ValueError('--baseline-plugin requires --nonvolatile-cmov')
    if args.register_widths:
        if args.family!='arithmetic':raise ValueError('--register-widths requires arithmetic')
        source=HERE/'register_width_driver.c'
    if args.phase_frames:source=HERE/'phase_frame_driver.c'
    if args.string_ports:
        if args.family!='port-io':raise ValueError('--string-ports requires port-io')
        source=HERE/'string_port_driver.c'
    if args.immediate_ports:
        if args.family!='port-io':raise ValueError('--immediate-ports requires port-io')
        defines.append('-DIMMEDIATE_PORTS')
    if args.native_integer_definitions:
        if args.family!='caller-registers':raise ValueError('--native-integer-definitions requires caller-registers')
        defines.append('-DNATIVE_INTEGER_DEFINITIONS')
    if args.inline_call_alternatives:
        if args.family!='caller-registers':raise ValueError('--inline-call-alternatives requires caller-registers')
        defines+=['-DINLINE_CALL_ALTERNATIVES']
    if args.local_bit_carry:
        if args.family!='local-bits' or not args.kop_bindings_plugin:raise ValueError('--local-bit-carry requires local-bits and matching instruction bindings')
        defines+=['-DLOCAL_BITS_CARRY_DRIVER']
    if args.local_bit_toggle:
        if not args.local_bit_carry:raise ValueError('--local-bit-toggle requires --local-bit-carry')
        defines+=['-DLOCAL_BITS_TOGGLE_DRIVER']
    if args.bit_descriptor:
        if args.family!='locked-bits' or not args.kop_bindings_plugin:raise ValueError('--bit-descriptor requires locked-bits and matching instruction bindings')
        defines+=['-DLOCKED_BITS_DESCRIPTOR_DRIVER']
    if args.xadd_descriptor:
        if args.family!='xadd' or not args.kop_bindings_plugin:raise ValueError('--xadd-descriptor requires xadd and matching instruction bindings')
        defines+=['-DXADD_DESCRIPTOR_DRIVER']
    if args.exchange_descriptor:
        if args.family!='memory-exchange' or not args.kop_bindings_plugin:raise ValueError('--exchange-descriptor requires memory-exchange and matching instruction bindings')
        if args.following_alignment:raise ValueError('exchange descriptor test omits following alignment facts')
        defines+=['-DEXCHANGE_DESCRIPTOR_DRIVER']
    if args.atomic_witness:
        if args.family!='narrow-bits':raise ValueError('--atomic-witness requires narrow-bits')
        defines+=['-DNARROW_ATOMIC_WITNESS_DRIVER']
    if args.file_user_windows:defines+=['-DFILE_USER_WINDOW_DRIVER']
    if args.irq_exports:defines+=['-DIRQ_EXPORT_DRIVER']
    if args.late_memory:defines+=['-DLATE_MEMORY_DRIVER']
    if args.following_alignment:
        if args.family not in ('memory-exchange','narrow-bits'):raise ValueError('--following-alignment requires memory-exchange or narrow-bits')
        defines+=['-DNARROW_FOLLOWING_DRIVER' if args.family=='narrow-bits' else '-DFOLLOWING_ALIGNMENT_DRIVER']
    if args.family=='fault-store-immediates':defines+=['-DIMMEDIATE_STORES']
    if args.family in ('fault-stores','fault-store-immediates'):
        if not args.admission_kernel_build:raise ValueError('fault-store fixtures need their matching Kbuild flags')
        saved=(args.admission_kernel_build/'kernel/ebpfos/.fault_stores.o.cmd').read_text().splitlines()[0]
        flags=shlex.split(saved.split(':=',1)[1])
        flags[flags.index('-o')+1]=str(build/'driver.bc');flags[-1]=str(source)
        flags[1:1]=defines
        command('driver',flags,cwd=args.admission_kernel_build)
    else:
        command('driver',['clang-18','-target','x86_64-linux-gnu','-O2','-g',*defines,'-emit-llvm','-c',source,'-o',build/'driver.bc'])
    if args.offset_fixture_plugin:
        if args.family not in ('narrow-bits','following-paths'):raise ValueError('--offset-fixture-plugin requires narrow-bits or following-paths')
        shutil.copy2(build/'driver.bc',out/'original-driver.bc')
        command('plain-offsets',['opt-18','-load-pass-plugin='+str(args.offset_fixture_plugin.resolve()),'-passes=p-narrow-offset-fixture,verify',build/'driver.bc','-o',build/'plain-offsets.bc'])
        (build/'plain-offsets.bc').replace(build/'driver.bc')
    native_objects=[]
    native_built=args.family in ('runtime-capture','idtr','control-writes','cache-control','selector-read','user-windows','rdmsr-unchecked','wrmsr-unchecked','irq-regions')
    caller_image='none'
    if args.file_user_windows or args.family in ('protected-calls','fault-prefetch','fault-movzx','constant-calls','caller-registers','c-caller-registers','configured-cfg','shared-fixups','sha256','avx2','indexed-frames','calls','machine-queries','fences','cache'):
        if not args.asm_file_plugin:raise ValueError('--asm-file-plugin is required for '+args.family)
        if not args.kop_bindings_plugin:
            raise ValueError('--kop-bindings-plugin is required for '+args.family)
        fixture='asm_protected_calls.S' if args.family=='protected-calls' else 'asm_c_count_registers.S' if args.family=='c-caller-registers' else 'asm_fault_prefetch.S' if args.family=='fault-prefetch' else 'asm_fault_movzx.S' if args.family=='fault-movzx' else 'asm_constant_calls.S' if args.family=='constant-calls' else 'asm_caller_registers.S' if args.family=='caller-registers' else 'asm_cfg_state.S' if args.family=='configured-cfg' else 'asm_shared_fixup.S' if args.family=='shared-fixups' else 'asm_sha256_state.S' if args.family=='sha256' else 'asm_avx2_state.S' if args.family=='avx2' else 'asm_indexed_frames.S' if args.family=='indexed-frames' else 'asm_cache.S' if args.family=='cache' else 'asm_calls.S' if args.family=='calls' else 'asm_fences.S' if args.family=='fences' else 'asm_queries.S'
        names=('protected_call_leaf0','protected_call_leaf1') if args.family=='protected-calls' else ('c_count_leaf1','c_count_leaf2') if args.family=='c-caller-registers' else ('protected_hint','plain_hint') if args.family=='fault-prefetch' else ('zx16_8','zx32_8','zx32_16','zx64_8','zx64_16') if args.family=='fault-movzx' else ('selected_leaf_1','selected_leaf_2') if args.family=='constant-calls' else ('caller_leaf1','caller_leaf2') if args.family=='caller-registers' else ('cfg32','cfg64') if args.family=='configured-cfg' else tuple('shared_load'+str(bits) for bits in (8,16,32,64)) if args.family=='shared-fixups' else ('sha256_state',) if args.family=='sha256' else ('avx2_state','avx2_shuffle') if args.family=='avx2' else ('indexed_frame_state',) if args.family=='indexed-frames' else ('cache_state',) if args.family=='cache' else ('saved_call','saved_stack_call','scalar_call64','scalar_call32','scalar_call32_extend','scalar_call_pointer','scalar_tail64','scalar_tail32') if args.family=='calls' else ('fence_state',) if args.family=='fences' else ('query_cpuid_pair',)
        if args.file_user_windows:fixture='user_window_body.S';names=('file_user_window',)
        if args.linked_entry_tails:
            fixture='asm_linked_entries.S';names=('cfg32','cfg64','cfg32_impl','cfg64_impl')
        if args.phase_frames:fixture='asm_phase_frames.S';names=('phase_frame_state',)
        if args.constant_tables:fixture='asm_constant_tables.S'
        if args.register_progress:fixture='asm_register_progress_tail.S';names=('progress_transfer',)
        if args.register_alignment:fixture='asm_register_alignment.S';names=('alignment_transfer',)
        command('assemble',['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
            HERE/fixture if args.file_user_windows else ROOT/'tools/componentizer/plan/fixtures'/fixture,'-o',build/'calls.o'])
        catalog=dict(functions=[dict(function=name,size=1,
            source_candidates=[dict(object=str(build/'calls.o'),nonrelocated_bytes_match=True)])
            for name in names])
        if args.family in ('caller-registers','c-caller-registers','configured-cfg','protected-calls'):
            # Retain the actual linked native instruction stream. The
            # caller-register family either keeps original NOPs (297 absent)
            # or selects equivalent inline arithmetic (112 set). The CFG
            # family selects an equivalent JMP (112 set).
            command('native',['clang-18','-O2','-g','-static','-fuse-ld=lld-18',
                *(['-mno-red-zone'] if args.family=='protected-calls' else []),
                '-Wl,-Map='+str(build/'native.map'),'-DNATIVE_ORACLE',*defines,source,build/'calls.o','-o',build/'oracle'])
            native_built=True;caller_image=str(build/'oracle')
            catalog['linker_map']=str(build/'native.map')
            if args.family=='configured-cfg' and not args.constant_tables:
                # Exercise the unattributed-extent path with a linked ELF.
                # Its selected replacement JMP crosses executable sections;
                # an .o relocation must not stand in for that decoder test.
                command('native-symbols',['llvm-nm-18','-S','--defined-only',build/'oracle'])
                symbols={}
                for line in (out/'native-symbols.log').read_text().splitlines():
                    fields=line.split()
                    if len(fields)==4 and fields[3] in names:
                        symbols[fields[3]]=(fields[0],int(fields[1],16))
                catalog['functions']=[dict(function=name,address=symbols[name][0],
                    size=symbols[name][1],source_candidates=[]) for name in names]
                if args.linked_entry_tails:
                    command('strip-native-symbols',['llvm-strip-18','--strip-all',build/'oracle'])
                if args.retired_source_objects:
                    for row in catalog['functions']:
                        row['source_candidates']=[dict(object=str(build/'retired-census/calls.o'),
                            nonrelocated_bytes_match=True)]
            for original,retained in (('oracle','native.elf'),('native.map','native.map'),('calls.o','calls.o')):
                shutil.copy2(build/original,out/retained)
            retained=dict(catalog,linker_map=str(out/'native.map'))
            if args.family in ('caller-registers','c-caller-registers') or args.constant_tables:
                retained['functions']=[dict(function=name,size=1,
                    source_candidates=[dict(object=str(out/'calls.o'),nonrelocated_bytes_match=True)])
                    for name in names]
            (out/'retained-catalog.json').write_text(json.dumps(retained))
        (build/'catalog.json').write_text(json.dumps(catalog))
        file_bindings=['-load-pass-plugin='+str(args.kop_bindings_plugin.resolve())] if args.kop_bindings_plugin else []
        file_pass=('ebpfos-percpu-storage,' if args.family=='calls' else '')+'ebpfos-koperation-bindings,' if args.kop_bindings_plugin else ''
        command('lift-functions',['opt-18',*file_bindings,'-load-pass-plugin='+str(args.asm_file_plugin.resolve()),
            '-passes='+file_pass+'ebpfos-asm-file-batch,verify',build/'driver.bc','-o',build/'functions.bc'],
            env=dict(__import__('os').environ,EBPFOS_ASM_FILES_CATALOG=str(build/'catalog.json'),
                EBPFOS_TYPE_BTF=str(admission_btf),
                EBPFOS_ASM_FILES_FEATURES=str(args.canonical/'feature-bits.tsv'),EBPFOS_ASM_FILES_IMAGE=caller_image,
                EBPFOS_ASM_FILES_REPORT=str(out/'assembly-report.json')))
        shutil.copy2(build/'functions.bc',out/'functions.bc')
        native_objects=[build/'calls.o']
    if args.retired_source_objects and args.family!='configured-cfg':
        raise ValueError('--retired-source-objects requires configured-cfg')
    source_input=build/('functions.bc' if native_objects else 'driver.bc')
    if args.family=='module-writes':
        if not args.asm_file_plugin or not args.units_tool:
            raise ValueError('--asm-file-plugin and --units-tool are required for module-writes')
        (build/'catalog.json').write_text(json.dumps(dict(functions=[dict(function=name,size=1,
            source_candidates=[dict(object=str(build/'missing-module.o'),nonrelocated_bytes_match=True)])
            for name in ('module_store32','module_store64')])))
        command('lift-functions',['opt-18','-load-pass-plugin='+str(args.asm_file_plugin.resolve()),
            '-passes=ebpfos-asm-file-batch,verify',source_input,'-o',build/'functions.bc'],
            env=dict(__import__('os').environ,EBPFOS_ASM_FILES_CATALOG=str(build/'catalog.json'),
                EBPFOS_ASM_FILES_FEATURES=str(args.canonical/'feature-bits.tsv'),EBPFOS_ASM_FILES_IMAGE=caller_image,
                EBPFOS_ASM_FILES_REPORT=str(out/'assembly-report.json')))
        command('prepare-module',[args.units_tool.resolve(),'--input',build/'functions.bc',
            '--out',build/'prepared','--prepare'])
        source_input=build/'prepared/linked.bc'
    binding_plugins=['-load-pass-plugin='+str(args.kop_bindings_plugin.resolve())] if args.kop_bindings_plugin else []
    binding_pass=('ebpfos-percpu-storage,' if args.family in ('memory-choices','indexed-gs') else '')+('ebpfos-koperation-bindings,' if args.kop_bindings_plugin else '')
    # These families are closed test programs. Their computational helpers
    # are checked in the driver's context, retaining all real call bodies.
    fixture_pass='internalize,' if args.phase_frames or args.family in ('fault-prefetch','fault-movzx','constant-calls','caller-registers','c-caller-registers','configured-cfg','shared-fixups','sha256','avx2','cache') else ''
    fixture_options=['-internalize-public-api-list=write_closure_driver,closure_answer,closure_license'] if fixture_pass else []
    if args.family=='sha256' and not args.subprogram_plugin:
        raise ValueError('--subprogram-plugin is required for outlined SHA arithmetic')
    subprogram_plugins=['-load-pass-plugin='+str(args.subprogram_plugin.resolve())] if args.subprogram_plugin else []
    subprogram_pass='ebpfos-component-subprograms,' if args.subprogram_plugin else ''
    if args.import_subprogram_plugin:
        subprogram_plugins+=['-load-pass-plugin='+str(args.import_subprogram_plugin.resolve())]
        subprogram_pass='u-global-subprograms,'+subprogram_pass
    late_pass='p-x86-memory-lower,' if args.late_memory else ''
    command('lift',['opt-18',*fixture_options,*binding_plugins,*subprogram_plugins,'-load-pass-plugin='+str(args.plugin.resolve()),'-passes='+binding_pass+'p-x86-lower,'+fixture_pass+'default<O2>,'+late_pass+subprogram_pass+'verify',
        source_input,'-o',build/'lifted.bc'],env=dict(__import__('os').environ,P_X86_TABLE=str(args.canonical/'p-source-table.tsv'),
            EBPFOS_TYPE_BTF=str(admission_btf),
            EBPFOS_ASM_FILES_FEATURES=str(args.canonical/'feature-bits.tsv')))
    command('codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/'lifted.bc','-o',build/'closure.o'])
    if args.test_btf:
        if not args.kop_bindings_plugin:raise ValueError('--test-btf requires --kop-bindings-plugin')
        # Compile the source IR again against the actual execution image's
        # instruction descriptors. The canonical admission object is retained.
        if native_objects:
            command('lift-execution-functions',['opt-18',*file_bindings,'-load-pass-plugin='+str(args.asm_file_plugin.resolve()),
                '-passes='+file_pass+'ebpfos-asm-file-batch,verify',build/'driver.bc','-o',build/'execution-functions.bc'],
                env=dict(__import__('os').environ,EBPFOS_ASM_FILES_CATALOG=str(build/'catalog.json'),
                    EBPFOS_TYPE_BTF=str(args.test_btf.resolve()),EBPFOS_ASM_FILES_FEATURES=str(args.canonical/'feature-bits.tsv'),
                    EBPFOS_ASM_FILES_IMAGE=caller_image,EBPFOS_ASM_FILES_REPORT=str(out/'execution-assembly-report.json')))
            shutil.copy2(build/'execution-functions.bc',out/'execution-functions.bc')
            source_input=build/'execution-functions.bc'
        command('lift-execution',['opt-18',*fixture_options,*binding_plugins,*subprogram_plugins,'-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes='+binding_pass+'p-x86-lower,'+fixture_pass+'default<O2>,'+late_pass+subprogram_pass+'verify',source_input,'-o',build/'execution.bc'],
            env=dict(__import__('os').environ,P_X86_TABLE=str(args.canonical/'p-source-table.tsv'),
                EBPFOS_TYPE_BTF=str(args.test_btf.resolve()),EBPFOS_ASM_FILES_FEATURES=str(args.canonical/'feature-bits.tsv')))
        command('codegen-execution',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/'execution.bc','-o',build/'execution.o'])
    if args.prepare_only:
        (out/'report.json').write_text(json.dumps(dict(family=args.family,
            prepared_only=True, admission_measured=False, executed_cases=0,
            object=str(out/'closure.o')),indent=2)+'\n')
        print('Prepared family control; no guest, admission or execution.')
        raise SystemExit(0)
    if not native_built:
        if args.family=='combined-cr3':
            command('native-kernel-transport',['clang-18','-target','bpf','-O2','-g','-DNATIVE_KERNEL_ORACLE',source,'-o',build/'native.o','-c'])
        else:
            if args.family=='rep-words':
                native_objects.append(HERE/'rep_word_encoding_control.c')
                defines+=['-I'+str(ROOT/'kernel/kernel/ebpfos')]
            command('native',['clang-18','-O2','-g','-static','-DNATIVE_ORACLE',*defines,*(['-fno-stack-protector'] if args.family=='fsbase-read' else []),*(['-mno-red-zone'] if args.family=='protected-calls' else []),source,*native_objects,'-o',build/'oracle'])
    runner_source=HERE/'fsbase_runner.c' if args.family=='fsbase-read' else ROOT/'experiments/u-imports/write_closure_runner.c'
    runner_defines=['-fno-stack-protector'] if args.family=='fsbase-read' else ['-DWRITE_VALUE_WORDS=64'] if args.family=='avx2' else ['-DWRITE_VALUE_WORDS=16'] if args.family=='indexed-frames' else []
    command('runner',['clang-18','-O2','-static',*runner_defines,'-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
        runner_source,args.libbpf or args.canonical/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',build/'runner'])
    if args.load_only:
        guest('admission',admission_image,expect_rejected=bool(args.rejection_fragment),
            rejection_fragment=args.rejection_fragment or '')
        (out/'summary.json').write_text(json.dumps(dict(family=args.family,
            verifier='Linux L1',stock_load=not bool(args.rejection_fragment),executed_cases=0,
            admission_defines=args.admission_define,expected_rejection=args.rejection_fragment,
            admission_btf=str(admission_btf),admission_image=str(admission_image)),indent=2)+'\n')
        print('FAMILY_LOAD_ONLY_PASS executed_cases=0')
        raise SystemExit(0)
    native=guest('native',args.native_image if args.family in ('runtime-capture','idtr','control-writes','cache-control','selector-read','user-windows','rdmsr-unchecked','wrmsr-unchecked','irq-regions') else admission_image if args.family in ('port-io','combined-cr3') else args.canonical/'image.bzImage')
    bpf=guest('bpf',args.test_image)
    # The execution guest already loaded and verified this same object when
    # both images match and no alternate execution-BTF compilation was used.
    if args.test_btf or args.test_image.resolve()!=admission_image.resolve():
        guest('admission',admission_image)
    if args.family=='idtr' and not (args.gdtr_read or args.gdtr_load):
        inline_control('idtr-short','IDTR_SHORT','invalid access')
        inline_control('idtr-null','IDTR_NULL','Possibly NULL pointer')
        # CAP_PERFMON permits ordinary uninitialized stack reads. These are
        # load-only observations, never executions or initialization proofs.
        inline_control('idtr-uninitialized','IDTR_UNINITIALIZED','',expect_rejected=False)
        inline_control('idtr-partial','IDTR_PARTIAL','',expect_rejected=False)
    if args.gdtr_read or args.gdtr_load:
        inline_control('gdtr-short','IDTR_SHORT','outside of the allowed memory range')
        inline_control('gdtr-null','IDTR_NULL','invalid mem access' if args.gdtr_load else 'NULL')
    if args.narrow_exchanges:
        inline_control('short-span','NARROW_XCHG_SHORT_SPAN','outside of the allowed memory range')
        inline_control('unmarked-raw','NARROW_XCHG_UNMARKED_RAW','not registered as a KOperation')
    if args.nonvolatile_cmov:
        inline_control('cmov-source','CMOV_ADDRESS_CONTROL',"invalid mem access 'scalar'")
        if args.baseline_plugin:
            inline_control('baseline-cmov-source','CMOV_ADDRESS_CONTROL','',
                plugin=args.baseline_plugin,expect_rejected=False)
    if args.family=='fault-prefetch':
        file_control('read-control','PREFETCH_READ_CONTROL',"invalid mem access 'scalar'")
        file_control('plain-null-control','PREFETCH_PLAIN_NULL_CONTROL','Possibly NULL pointer')
    if args.family=='fault-movzx':
        for memory in (0,1,2):
            file_control('bounds'+str(memory),'MOVZX_BOUNDS_BYTES='+str(memory),
                'outside of the allowed memory range' if memory else 'Possibly NULL pointer')
    if args.family=='local-bits' or args.bit_descriptor or args.xadd_descriptor or args.exchange_descriptor or args.family in ('locked-addsub','locked-incdec','locked-compare'):
        negative_family='LOCAL_BITS' if args.family=='local-bits' else 'LOCKED_BITS' if args.bit_descriptor else 'ADDSUB' if args.family=='locked-addsub' else 'INCDEC' if args.family=='locked-incdec' else 'XCHG' if args.exchange_descriptor else 'CMP' if args.family=='locked-compare' else 'XADD'
        for bits in ((64,) if args.bit_descriptor or args.family=='local-bits' else (32,64)):
            name=('bounds' if args.family=='local-bits' else 'misaligned')+str(bits)
            control='BOUNDS' if args.family=='local-bits' else 'MISALIGNED'
            command(name+'-driver',['clang-18','-target','x86_64-linux-gnu','-O2','-g',*(['-DLOCAL_BITS_CARRY_DRIVER'] if args.local_bit_carry else []),*(['-DLOCAL_BITS_TOGGLE_DRIVER'] if args.local_bit_toggle else []),'-D'+negative_family+'_'+control+'_DRIVER','-D'+negative_family+'_'+control+'_BITS='+str(bits),'-emit-llvm','-c',source,'-o',build/(name+'.bc')])
            command(name+'-lift',['opt-18',*binding_plugins,'-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-koperation-bindings,p-x86-lower,default<O2>,verify',build/(name+'.bc'),'-o',build/(name+'-lifted.bc')],env=dict(__import__('os').environ,P_X86_TABLE=str(args.canonical/'p-source-table.tsv'),EBPFOS_TYPE_BTF=str(admission_btf)))
            command(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/(name+'-lifted.bc'),'-o',build/(name+'.o')])
            for suffix in ('.bc','-lifted.bc','.o'):shutil.copy2(build/(name+suffix),out/(name+suffix))
            guest('admission-'+name,admission_image,build/(name+'.o'),expect_rejected=True,rejection_fragment='invalid access' if args.family=='local-bits' else 'misaligned')
    if args.family in ('rep-words','rep-bytes','ntstores','memory-logical','random'):
        controls=[('null','REP_WORD_NULL_DRIVER'),('bounds','REP_WORD_BOUNDS_DRIVER'),('source-bounds','REP_WORD_SOURCE_BOUNDS_DRIVER')] if args.family in ('rep-words','rep-bytes') else [('null','NTSTORE_NULL_DRIVER'),('bounds','NTSTORE_BOUNDS_DRIVER')] if args.family=='ntstores' else [('bounds','RANDOM_BOUNDS_DRIVER')] if args.family=='random' else [('null','MEMORY_LOGICAL_NULL_DRIVER'),('bounds','MEMORY_LOGICAL_BOUNDS_DRIVER')]
        for name,define in controls:
            command(name+'-driver',['clang-18','-target','x86_64-linux-gnu','-O2','-g',*(['-DREP_BYTE_DRIVER']if args.family=='rep-bytes'else[]),'-D'+define,'-emit-llvm','-c',source,'-o',build/(name+'.bc')])
            command(name+'-lift',['opt-18',*binding_plugins,'-load-pass-plugin='+str(args.plugin.resolve()),'-passes=ebpfos-koperation-bindings,p-x86-lower,default<O2>,verify',build/(name+'.bc'),'-o',build/(name+'-lifted.bc')],env=dict(__import__('os').environ,EBPFOS_TYPE_BTF=str(admission_btf)))
            command(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/(name+'-lifted.bc'),'-o',build/(name+'.o')])
            for suffix in ('.bc','-lifted.bc','.o'):shutil.copy2(build/(name+suffix),out/(name+suffix))
            guest('admission-'+name,admission_image,build/(name+'.o'),expect_rejected=True,rejection_fragment='nonzero byte count requires a non-NULL buffer' if args.family in ('rep-words','rep-bytes') and name=='null' else 'Possibly NULL pointer' if args.family=='ntstores' and name=='null' else 'invalid mem access' if name=='null' else 'invalid access')
    if args.family=='random':
        observations={}
        def random_invariants(name,lines):
            normalized=[];failures=zeros=0
            for line in lines:
                fields=line.split()
                _,function,seed,result,untouched,attempts,errors,failed,zero=fields
                function,seed,result,untouched,attempts,errors,failed,zero=map(int,
                    (function,seed,result,untouched,attempts,errors,failed,zero))
                if (result or untouched or errors or attempts!=2*((seed&3)+1) or
                        not 0<=failed<=zero<=attempts):
                    raise RuntimeError('random instruction invariant failed; raw observations retained')
                failures+=failed;zeros+=zero
                normalized.append(' '.join(fields[:-2]+['0','0']))
            observations[name]=dict(failures=failures,zero_words=zeros)
            return normalized
        native=random_invariants('native',native);bpf=random_invariants('bpf',bpf)
        (out/'random-observations.json').write_text(json.dumps(observations,indent=2)+'\n')
    if args.family=='user-windows':
        def window_transitions(lines):
            normalized=[]
            for line in lines:
                fields=line.split()
                before,opened,closed=map(int,fields[5:8])
                ac=((before>>18)&1)|(((opened>>18)&1)<<1)|(((closed>>18)&1)<<2)
                changed_open=(before^opened)&~(1<<18)
                changed_close=(opened^closed)&~(1<<18)
                if args.file_user_windows:
                    if ac!=2 or fields[3:5]!=['0','0']:raise RuntimeError('file user-window AC/data invariant failed')
                    changed_open=changed_close=0 # Arithmetic flags are clobbered by the ordinary file-helper C call.
                normalized.append(' '.join(fields[:5]+list(map(str,(ac,changed_open,changed_close)))+fields[8:]))
            return normalized
        native=window_transitions(native);bpf=window_transitions(bpf)
    if args.family=='irq-regions':
        def irq_states(lines):
            normalized=[]
            for line in lines:
                fields=line.split();function,seed,result,bad=map(int,fields[1:5])
                before,during,after,data=map(int,fields[5:])
                state=((before>>9)&1)|(((during>>9)&1)<<1)|(((after>>9)&1)<<2)
                if result or bad or state!=(0 if function else 5) or data!=(1<<64)-1:
                    raise RuntimeError('IRQ state/data invariant failed; raw cases retained')
                normalized.append(' '.join(fields[:5]+list(map(str,(state,data)))))
            return normalized
        native=irq_states(native);bpf=irq_states(bpf)
    if args.family=='rep-words':
        encoding=(out/'native-execution.log').read_text()
        rows=[line for line in encoding.splitlines() if line.startswith('ENCODING ')]
        if len(rows)!=1:
            raise RuntimeError('REP native encoding control missing; raw retained')
        counts=dict(part.split('=') for part in rows[0].split()[1:])
        if (counts.get('cases')!='1024' or counts.get('candidate_flags')!='0' or
                counts.get('data_errors')!='0' or counts.get('seed_errors')!='0' or
                int(counts.get('baseline_flags','0'))<=0):
            raise RuntimeError('REP native encoding/flags control failed; raw retained')
    if args.family in ('fault-stores','fault-store-immediates'):
        if any(line.split()[3]!='1' or line.split()[4]!='0' for line in native+bpf):
            raise RuntimeError('fault-store carry or neighboring-byte invariant failed; raw retained')
    if args.family=='protected-calls':
        if any(line.split()[5]!=line.split()[7] for line in native+bpf):
            raise RuntimeError('protected CALL return invariant failed; raw retained')
    if len(native)!=1024 or native!=bpf:raise RuntimeError('instruction-family mismatch; raw cases retained')
    if args.string_ports or args.family in ('runtime-capture','idtr','control-writes','irq-regions','wrmsr-unchecked','rdmsr-unchecked','user-windows','selector-read','fsbase-read','cache-control','rep-words','rep-bytes','ntstores','local-bits','locked-addsub','locked-incdec','locked-compare','memory-exchange','merged-exchanges','conditional-moves','pointer-compare','following-paths'):
        if any(line.split()[4]!='0' for line in native+bpf):
            raise RuntimeError('instruction-family invariant failed; raw cases retained')
    if args.family=='idtr':
        mask=(1<<64)-1
        for observations in (native,bpf):
            seen=set()
            for line in observations:
                _,function,seed,flags,bad,changed,limit,a,b=line.split()
                function,seed,flags,bad,changed,limit,a,b=map(int,
                    (function,seed,flags,bad,changed,limit,a,b))
                difference=(a-b)&mask
                expected=(1 | ((a==b)<<1) | ((difference>>63)<<2) |
                    (bool((a^b)&(a^difference)&(1<<63))<<3) |
                    ((not ((difference&255).bit_count()&1))<<4))
                source_a=(seed*0x9e3779b97f4a7c15)&mask
                source_b=source_a if seed&1 else source_a^(1<<63)
                if (function not in (0,1) or not 0<=seed<512 or
                        (function,seed) in seen or flags!=expected or bad or changed or
                        (a,b)!=(source_a,source_b)):
                    raise RuntimeError('descriptor flags/data invariant failed; raw retained')
                seen.add((function,seed))
            if len(seen)!=1024:
                raise RuntimeError('descriptor cases incomplete; raw retained')
    if args.family=='user-windows':
        mask=(1<<64)-1
        for observations in (native,bpf):
            seen=set()
            for line in observations:
                _,function,seed,result,untouched,ac,changed_open,changed_close,data=line.split()
                function,seed,result,untouched,ac,changed_open,changed_close,data=map(int,
                    (function,seed,result,untouched,ac,changed_open,changed_close,data))
                a=((seed*0x9e3779b97f4a7c15)&mask)^0x89abcdef01234567
                b=((seed*0xd6e8feb86659fd93)&mask)^0xfedcba9876543210
                expected=a^((b*3)&mask)^(((~a&mask)*5)&mask)^(((~b&mask)*7)&mask)
                if args.file_user_windows:expected^=((a^(0x54321 if function else 0x12345))+(11 if function else 7))&mask
                if (function not in (0,1) or not 0<=seed<512 or
                        (function,seed) in seen or
                        (result,untouched,ac,changed_open,changed_close,data)!=(0,0,2,0,0,expected)):
                    raise RuntimeError('user-window flag/data invariant failed; raw cases retained')
                seen.add((function,seed))
            if len(seen)!=1024:
                raise RuntimeError('user-window cases incomplete; raw cases retained')
    if args.family=='rdmsr-unchecked':
        for line in native+bpf:
            _,function,seed,carry,bad,low,high,error,index=line.split()
            seed,carry,bad,low,high,error,index=map(int,(seed,carry,bad,low,high,error,index))
            if carry!=1 or bad or error!=(0xa5a5ffff00000000^seed) or (seed&3)==3 and (low or high):
                raise RuntimeError('unchecked RDMSR source invariant failed; raw retained')
        for mode in ('native','bpf'):
            kernel_log=(out/(mode+'-kernel.log')).read_text()
            if (kernel_log.count('unchecked MSR access error: RDMSR')!=1 or
                    'unchecked MSR access error: RDMSR from 0xdeadbeef ' not in kernel_log or 'Call Trace:' not in kernel_log):
                raise RuntimeError('unchecked RDMSR shared warning/stack observation failed; raw retained')
    if args.family=='wrmsr-unchecked':
        for line in native+bpf:
            _,function,seed,carry,bad,low,high,error,index=line.split()
            seed,carry,bad,low,high,error,index=map(int,(seed,carry,bad,low,high,error,index))
            if carry!=1 or bad or error!=(0xa5a5ffff00000000^seed) or index!=(0xdeadbeef if seed&1 else 0xc0000080):
                raise RuntimeError('unchecked WRMSR source invariant failed; raw retained')
        for mode in ('native','bpf'):
            kernel_log=(out/(mode+'-kernel.log')).read_text()
            if (kernel_log.count('unchecked MSR access error: WRMSR')!=1 or
                    'unchecked MSR access error: WRMSR to 0xdeadbeef (tried to write 0xabc00001feed0001)' not in kernel_log or 'Call Trace:' not in kernel_log):
                raise RuntimeError('unchecked WRMSR shared warning/stack observation failed; raw retained')
    if args.family=='memory-compare':
        for line in native:
            _,function,seed,flags,untouched,left,right,low,high=line.split()
            function,seed,flags,untouched,left,right,low,high=map(int,(function,seed,flags,untouched,left,right,low,high))
            bits=8<<(seed&3);variant=(seed>>2)&3;mask=(1<<bits)-1;sign=1<<(bits-1)
            a=left&mask;b=(-(1<<(min(bits,32)-1)) if variant==0 else -128 if variant==1 else right)&mask
            if variant==3:a,b=b,a
            value=(a&b if function else a-b)&mask
            carry=not function and a<b
            overflow=not function and bool((a^b)&(a^value)&sign)
            negative=bool(value&sign);parity=(value&255).bit_count()%2==0
            expected=int(carry)|(int(value==0)<<1)|(int(negative)<<2)|(int(overflow)<<3)|(int(parity)<<4)|(int(negative!=overflow)<<5)
            original=bytearray(((i*17+seed)^0xa5)&255 for i in range(16));offset=1
            original[offset:offset+8]=left.to_bytes(8,'little')
            assert flags==expected and untouched==0
            assert low.to_bytes(8,'little')+high.to_bytes(8,'little')==original
    if args.family=='unsigned-multiply':
        for line in native:
            _,function,seed,flags,untouched,low,high,left,right=line.split()
            function,seed,flags,untouched,low,high,left,right=map(int,(function,seed,flags,untouched,low,high,left,right))
            bits=8<<(seed&3);mask=(1<<bits)-1
            product=(left&mask)*(right&mask);upper=product>>bits
            expected_low=((left&~0xffff)|product) if bits==8 else ((left&~mask)|(product&mask)) if bits==16 else product&mask
            expected_high=0xa55afeeddeadbeef if bits==8 else (0xa55afeeddead0000|upper) if bits==16 else upper
            assert (low,high,flags,untouched)==(expected_low,expected_high,3*bool(upper),0)
    (out/'summary.json').write_text(json.dumps(dict(paired_cases=1024,differences=0,
        family=args.family,comparison=('defined flags and per-invocation relationships; hardware random words and availability differ between guests' if args.family=='random' else 'paired output values'),inline_call_alternatives=args.inline_call_alternatives,late_memory=args.late_memory,following_alignment=args.following_alignment,atomic_witness=args.atomic_witness,plain_offsets=bool(args.offset_fixture_plugin),
        instructions={'rep-bytes':['MOVSB','CMP64rr','STC'],'fault-stores':['MOV'+str(bits)+'mr' for bits in (8,16,32,64)],'fault-store-immediates':['MOV'+str(bits)+('mi32' if bits==64 else 'mi') for bits in (8,16,32,64)],'protected-calls':['CALL64pcrel32','LEA64r','ADD64ri8','XOR64ri32','RET64'],'irq-regions':['PUSHF64','CLI','STI'],'wrmsr-unchecked':['WRMSR','RDMSR','CMP32ri8','STC'],'rdmsr-unchecked':['RDMSR','CMP32ri8','STC'],'user-windows':['STAC','CLAC','PUSHF64','POP64r','CLC','STC'],'unsigned-multiply':['MUL'+str(bits)+form for bits in (8,16,32,64) for form in ('r','m')],'selector-read':['MOV32rs','CMP64rr'],'fsbase-read':['RDFSBASE','RDFSBASE64','CMP64rr'],'rep-words':['MOVSQ','SHR64ri','CMP64rr','STC'],'ntstores':['MOVNTImr','MOVNTI_64mr','SFENCE'],'c-caller-registers':['MOV32rr','MOV64rr','JMP_4','CALL64pcrel32','ADD64rr','XOR64rr','ROR64ri','RET64'],'port-io':[operation+str(bits)+'rr' for operation in ('IN','OUT') for bits in (8,16,32)],'random':['RDSEED64r','RDRAND64r','SETCCr','SETCCm','TEST32rr'],'memory-logical':[op+str(width)+form for op in ('AND','OR') for width in (8,16,32,64) for form in ('mr','mi' if width<64 else 'mi32')]+[op+str(width)+'mi8' for op in ('AND','OR') for width in (16,32,64)],'fault-prefetch':['PREFETCHT0','CMOV64rr','ADC64rr'], 'fault-movzx':['MOVZX16rm8','MOVZX32rm8','MOVZX32rm16','MOVZX64rm8','MOVZX64rm16'], 'constant-calls':['CALL64pcrel32','LEA64r','RET64'], 'caller-registers':['MOV32rr','CALL64pcrel32','ADD64ri8','ROR64ri','XOR64ri8','RET64'], 'configured-cfg':['JMP_1','JCC_1','ADD32rr','ADD64rr','RET64'],'shared-fixups':['MOV'+str(bits)+'rm' for bits in (8,16,32,64)]+['JCC_4','STC','ADC64rr'], 'local-bits':[op+'64'+form for op in ('BTS','BTR') for form in ('mr','mi8')],'locked-addsub':[op+str(width)+form for op in ('ADD','SUB') for width in (32,64) for form in ('mr','mi8','mi' if width==32 else 'mi32')],'locked-incdec':[op+str(width)+'m' for op in ('INC','DEC') for width in (32,64)],'locked-compare':['CMPXCHG32rm','CMPXCHG64rm'],'xadd':['XADD32rm','XADD64rm'],'following-paths':['XCHG32rm','XCHG64rm'],'pointer-compare':['CMPXCHG64rm'],'conditional-moves':['CMOV'+str(bits)+form for bits in (16,32,64) for form in ('rr','rm')],'merged-exchanges':['XCHG32rm','XCHG64rm'],'memory-exchange':['XCHG32rm','XCHG64rm'],'late-arithmetic':[op+str(width)+form for op,form in (('INC','m'),('DEC','m'),('ADD','mr'),('SUB','mr')) for width in (32,64)],'private-bit-updates':[op+str(width)+'mr' for op in ('BTS','BTR','BTC') for width in (32,64)]+[op+str(width)+'mi8' for op in ('BTS','BTR') for width in (32,64)],'indexed-gs':['MOV32rm','MOV32mr','MOV64rm','MOV64mr'],'module-writes':['MOV32mr','MOV32mi','MOV64mr','MOV64mi32','ENDBR64','RET64'],'locked-logical':[op+str(width)+form for op in ('AND','OR','XOR') for width in (32,64) for form in ('mr','mi8', 'mi' if width==32 else 'mi32')],'narrow-arrays':[op+'8'+form for op in ('OR','AND','XOR') for form in ('mi','mr')],'narrow-bits':['OR8mi','OR8mr','AND8mi','AND8mr','XOR8mi','XOR8mr'],'memory-choices':['MOV64mr','MOV64mi32','MOV64rm'],'sha256':['SHA256MSG1rr','SHA256MSG2rr','SHA256RNDS2rr','VMOVDQUrm','VMOVDQUmr'],'avx2':['VPSHUFBYrr','VPALIGNRYrri','VPERM2I128rr','VPSHUFDYri','VPSLLDYri','VPSRLDYri','VPSLLQYri','VPSRLQYri','VPADDDYrr','VPADDDYrm','VPORYrr','VPXORYrr','RORX32ri','RORX64ri'],'indexed-frames':['MOV32mr','MOV64rm','MOV64mr','MOV64toPQIrr','PSLLDQri','MOVDQAmr','BSWAP32r','BSWAP64r'],'local-exchanges':['XADD32rm','XADD64rm','CMPXCHG32rm','CMPXCHG64rm'],'local-arithmetic':[op+str(width)+form for op,form in [('INC','m'),('DEC','m'),('ADD','mr'),('SUB','mr'),('ADD','mi8'),('SUB','mi8')] for width in (32,64)],'atomics':['CMPXCHG64rm','XADD64rm'],'arithmetic':[op+str(width)+'rr' for op in ('ADD','SUB') for width in (8,16,32,64)]+['MOV64rr'],
            'bit-tests':['BT32rr','BT64rr','BTS32rr','BTS64rr','BTR32rr','BTR64rr','BTC32rr','BTC64rr'],
            'locked-bits':['BTS32mr','BTS64mr','BTR32mr','BTR64mr','BTC32mr','BTC64mr','BTS32mi8','BTS64mi8'],
            'carry':[operation+str(width)+form for operation in ('ADD','SUB','ADC','SBB') for width in (8,16,32,64) for form in ('rm',)] + ['CLC','STC','CMC','ADC8ri','SBB8ri'] + [operation+str(width)+'ri8' for operation in ('ADC','SBB') for width in (16,32,64)],
            'machine-queries':['CPUID','RDTSC','RDTSCP'],
            'fences':['LFENCE','RDTSC'],
            'cache':['CLFLUSH','CLFLUSHOPT','CLWB','PREFETCHT0','PREFETCHW','MOV64rm','MOV64mr'],
            'runtime-capture':['MOV64ri','SHR32ri'],
            'idtr':['SGDT64m','CMP64rr','STC'] if args.gdtr_read else ['SGDT64m','LGDT64m','CMP64rr','STC'] if args.gdtr_load else ['SIDT64m','LIDT64m','CMP64rr','STC'],
            'control-writes':['MOV64rc','MOV64cr','CMP64rr','STC'],
            'combined-cr3':['MOV64rc','MOV64cr'],
            'cache-control':['WBINVD','WBNOINVD','CMP64rr'],
            'population':['POPCNT32rr','POPCNT64rr'],
            'branches':['TEST32rr','TEST64rr','BT32rr','BT64rr','ADD32rr','ADD64rr','SETCCr','JCC_1','JCC_4','MOVSB'],
            'memory-writes':['MOV'+str(width)+form for width in (8,16,32,64) for form in (('mr',) if width==64 else ('mr','mi'))]+['MOV64mi32'],
            'memory-compare':['CMP'+str(width)+form for width in (8,16,32,64) for form in ('mr','rm')]+['TEST'+str(width)+'mr' for width in (8,16,32,64)]+['TEST8mi','TEST16mi','TEST32mi','TEST64mi32','CMP8mi','CMP16mi','CMP32mi','CMP64mi32','CMP16mi8','CMP32mi8','CMP64mi8'],
            'strings':['MOVSB','MOVSW','MOVSL','MOVSQ','STOSB','STOSW','STOSL','STOSQ','TEST8ri','TEST64rr','JCC_1'],
            'calls':['JMP_4','CALL64pcrel32','PUSH64r','POP64r','INC64m','DEC64m','MOV64rm']}[args.family],
        canonical_stock_load=not bool(args.admission_kernel_build),stock_load=True,
        admission_btf=str(admission_btf),admission_image=str(admission_image),execution_image=str(args.test_image.resolve())),indent=2)+'\n')
    if args.register_widths:
        if any(int(line.split()[4]) for line in bpf+native):
            raise RuntimeError('decoded register-width invariant failed; raw cases retained')
        summary=json.loads((out/'summary.json').read_text())
        summary['register_widths']=True
        summary['instructions']=['MOV64rr','MOV32rr','ADD32rr','SHR32ri','NOT64r']
        summary['observables']='full 64-bit outputs after MOV32/ADD32/masked-zero SHR32, with nonzero incoming high halves; narrow input widened only after its decoded MOV32; native/BPF run separately'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.unused_goto_results:
        summary=json.loads((out/'summary.json').read_text())
        summary['unused_goto_results']=True
        summary['instructions']=['TEST32rr','TEST64rr','TEST32ri','TEST64ri32',
            'BT32rr','BT64rr','MOV32rr','MOV64rr','SETCCr','JCC_1','JCC_4','MOVSB']
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.register_progress or args.register_alignment:
        if any(line.split()[3:5]!=['0','0'] for line in native+bpf):
            raise RuntimeError('register progress relation failed; raw cases retained')
        summary=json.loads((out/'summary.json').read_text())
        summary['register_progress']=True
        summary['instructions']=['CMP64ri8','TEST32rr','TEST64rr','JCC_1','MOV8mr','ADD64ri8','SUB32ri8','SUB64ri8','RET64']
        summary['observables']='zero through 31 byte stores, wide-count loops and bounded 32-bit tail decrements, full completion and explicit early exits, remaining count, final pointer, independent stop counter and whole-buffer hash; no fault is provoked'
        if args.register_alignment:
            summary.pop('register_progress')
            summary['register_alignment']=True
            summary['instructions']=['CMP64ri8','MOV64rm','MOV64mr','LEA64r','AND64ri8','ADD64rr','SUB64rr','SHR64ri','TEST64rr','MOVSQ','SUB64ri8','SHL64ri','JCC_1','RET64']
            summary['observables']='counts zero through 95, eight destination and source alignments; both final pointers, remaining byte count and complete source/destination hashes; straight-line word copies with scalar alignment offsets and unchanged small-count exits; no fault is provoked'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='rdmsr-unchecked':
        summary=json.loads((out/'summary.json').read_text())
        summary['verifier']='Linux L1';summary['native_oracle']='source RDMSR type-9 family built into native Linux, enabled only in its separate KVM guest'
        summary['observables']='full AX/DX, unchanged error sentinel, virtual source CF/ZF; 256 faults across two source sites; one shared Linux warning/stack per guest; native/JIT addresses differ'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.irq_exports:
        inline_control('missing-irq-restore','IRQ_EXPORT_MISSING_RESTORE','bpf_local_irq_save-ed region')
    if args.family=='irq-regions':
        summary=json.loads((out/'summary.json').read_text())
        summary['verifier']='Linux L1';summary['irq_exports']=args.irq_exports
        summary['native_oracle']='original local and nested IRQ source family built into separate native Linux guest'
        summary['observables']='IF before/disabled/restored; unchanged outer entry IF; complete XOR data; 512 initially enabled and 512 nested initially disabled regions; arithmetic flags are caller-clobbered'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='wrmsr-unchecked':
        summary=json.loads((out/'summary.json').read_text())
        summary['verifier']='Linux L1';summary['native_oracle']='source WRMSR type-8 family built into native Linux, enabled only in its separate KVM guest'
        summary['observables']='full AX/DX, unchanged error sentinel, virtual source CF/ZF, unchanged EFER readback; 512 invalid-index cases across two source sites and 512 unchanged-value successful EFER writes; one shared Linux warning/stack per guest; native/JIT addresses differ'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='user-windows':
        summary=json.loads((out/'summary.json').read_text())
        summary['file_user_windows']=args.file_user_windows
        summary['native_oracle']='source family compiled into native Linux, enabled only by p_user_window_native in its separate KVM guest'
        summary['native_image']=str(args.native_image.resolve())
        summary['observables']='AC before/open/close, XOR of all non-AC RFLAGS bits across each operation, four unchanged live data words; two source carry variants, 512 seeds each; initial physical flags can differ between guests; every source window closes before validation or reporting; no user-memory access'
        summary['verifier']='Linux L1' if args.admission_kernel_build else 'canonical Linux'
        summary['stock_load']=not bool(args.admission_kernel_build)
        if args.file_user_windows:
            summary['observables']='outer AC before/opened/closed, final AC after both real file cleanup exits, scalar helper result and four-word data digest; arithmetic flags are caller-clobbered; no user-memory access'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='selector-read':
        summary=json.loads((out/'summary.json').read_text())
        summary['native_oracle']='source family compiled into native Linux, enabled only by p_selector_native in its separate KVM guest'
        summary['native_image']=str(args.native_image.resolve())
        summary['observables']='visible CS/SS/DS/ES/FS/GS selectors, full zero-extended destination values, CF/ZF/SF/OF/PF; hidden bases and selector writes are outside this read-only family'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='cache-control':
        summary=json.loads((out/'summary.json').read_text())
        summary['native_oracle']='source family compiled into native Linux, enabled only by p_cache_native in its separate KVM guest'
        summary['native_image']=str(args.native_image.resolve())
        summary['observables']='1,024 complete scalar/memory results and CF/ZF/SF/OF/PF outcomes; architectural cache effects are the emitted opcode, not independently measured writeback or residency'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='combined-cr3':
        summary=json.loads((out/'summary.json').read_text())
        summary['native_oracle']='unchanged native Linux bpf_ebpfos_x86_read_cr3/reload_cr3 through a BPF transport, in a separate native Linux KVM guest; no instruction-descriptor lowering in oracle'
        summary['observables']='two GP-temporary forms; CR3 value unchanged across reload; preserved live scalar values; TLB invalidation details, interrupts and task switches not tested'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='rep-words':
        summary=json.loads((out/'summary.json').read_text())
        summary['bounds_rejections']=['null destination','eight-byte destination beyond a 64-byte map','eight-byte source beyond a 64-byte map']
        summary['observables']='REP MOVSQ, exception types 3/14, zero through three words, unaligned and overlapping buffers, full buffer guards, RCX element progress, RSI/RDI byte advancement and preserved CF/ZF/SF/OF/PF; actual faults and MCE untested'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.native_integer_definitions:
        summary=json.loads((out/'summary.json').read_text())
        summary['native_integer_definitions']=True
        summary['instructions']+=['BSWAP32r','IMUL32rr','NOT32r','NEG32r','INC32r','DEC32r','ADC32ri8','SBB32ri8']
        summary['observables']='32-bit integer definitions carried through physical RAX into full-register assembly reads; live zero, UINT32_MAX, every input bit and arithmetic wrap'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='c-caller-registers':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='ordinary C i32 arguments consumed as full RDX by assembly leaves, native 32-bit definitions propagated through tail-forwarding C wrappers, live values including UINT32_MAX and every individual bit'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.linked_entry_tails:
        summary=json.loads((out/'summary.json').read_text())
        summary['linked_entry_tails']=True
        summary['instructions']+=['ENDBR64','JMP_4']
        summary['observables']='stripped linked ELF; exact cross-extent tail entries; recovered C i32/i64 prototypes; arithmetic carry/sign/overflow paths and input wrap, native/BPF run separately'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.constant_tables:
        summary=json.loads((out/'summary.json').read_text())
        summary['constant_tables']=True
        summary['instructions']=['MOVDQUrm','MOVDQUmr','PSHUFDri','MOV32rm','LEA64r','MOV64rm','XOR64rm']
        summary['observables']='assembled-object PC-relative vector/scalar literals and displaced table address; all four indexed words, i32/i64 inputs and preserved scalars; native/BPF run separately'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='port-io':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='8/16/32-bit register-port reads/writes, source accumulator partial writes and EAX zero extension, unchanged CMP carry/zero/sign flags, and all neighboring port-register bytes; primary and split-byte QEMU ISA test-device regions; sequential differential, no device concurrency proof'
        if args.immediate_ports:
            summary['instructions'] += [op+str(bits)+form for op,form in (('IN','ri'),('OUT','ir')) for bits in (8,16,32)]
            summary['observables'] += '; immediate byte ports with independent live full RDX'
            summary['immediate_ports']=True
        if args.string_ports:
            summary['instructions']=['INSB','INSW','INSL','OUTSB','OUTSW','OUTSL']
            summary['observables']='bare and REP string I/O, zero through eight elements, byte/word/dword widths, unaligned buffers, whole-buffer guards, RSI/RDI advancement, RCX exhaustion or preservation, unchanged full RDX and RAX, preserved CMP carry/zero/sign, and device bytes; native/BPF run separately'
            summary['string_ports']=True
        summary['native_image']=str(admission_image)
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        if args.string_ports:
            inline_control('short-string-buffer','STRING_PORTS_OOB','invalid read from stack')
    if args.family=='memory-logical':
        summary=json.loads((out/'summary.json').read_text())
        summary['bounds_rejections']=['null byte destination','eight-byte destination starting at final byte of map']
        summary['observables']='unlocked AND/OR8/16/32/64, register and sign-extended immediate masks, multiple instructions, constant and CF/OF flag outputs, aligned/unaligned addresses and every neighboring byte; sequential differential, not a concurrency proof'
        if args.locked_xor:
            summary['locked_xor']=True
            summary['instructions']=['XOR8mr','XOR8mi','XOR16mr','XOR16mi','XOR16mi8']
            summary['bounds_rejections']=['null byte destination','halfword destination starting at final byte of map']
            summary['observables']='LOCK XOR8/16, register and literal/input immediate masks, SF and inverted SF from the same instruction, Linux lock-section metadata, odd-address halfwords and all neighboring bytes; sequential differential, not a contention proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='fault-prefetch':
        if any(line.split()[3:5]!=['0','0'] for line in native+bpf):
            raise RuntimeError('protected hint changed register/flags or memory')
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='protected PREFETCHT0, valid and intentionally out-of-object/null/low unmapped addresses, CF/ZF/OF through CMOV/ADC, unchanged buffer; actual exception occurrence and cache timing unmeasured'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='fault-movzx':
        if any(line.split()[3:5]!=['0','0'] for line in native+bpf):
            raise RuntimeError('MOVZX register or read-only memory invariant failed')
        summary=json.loads((out/'summary.json').read_text())
        summary['bounds_rejections']=['null source','byte source one past a one-byte map','word source in a one-byte map']
        summary['observables']='five MOVZX memory opcodes, 16-bit partial writes, 32-bit upper-half clearing, zero extension, unaligned byte/word sources, preserved CF and ordinary branch into shared recovery; actual faults untested'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='constant-calls':
        if any(line.split()[3]!='0' for line in native+bpf):
            raise RuntimeError('constant-selected CALL arithmetic invariant failed')
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='constant-selected CALL symbols, scalar register arguments/results and proved stack forwarding; immediate encoding operands do not become callee register inputs'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='shared-fixups':
        if any(line.split()[3:5]!=['0','0'] for line in native+bpf):
            raise RuntimeError('shared recovery or read-only memory invariant failed')
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='original shared recovery code reached by ordinary branch, MOV8/16/32/64 valid unaligned loads, preserved CF and partial-register state, unchanged memory; actual faults untested'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='machine-queries':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='CPUID register words, non-volatile leaves 0/1 without ECX inputs, indexed leaves and preserved flags; timestamp upper halves and flags, not time values (independent clocks)'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='branches':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']=('32/64-bit asm-goto results written only on the default successor, explicit SETC, constant skipped-successor observations, compiler memory clobbers and subsequent REP transfer bytes/pointers; no exception is provoked' if args.unused_goto_results else
            'void and valued asm-goto successors, tied fixed-RAX 32/64-bit register results, explicit SETC byte results written before each branch, compiler memory clobbers, clear direction flag and subsequent string-transfer bytes/pointers')
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='fences':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='preserved scalar registers and arithmetic flags; ordered timestamp upper halves, not time values; no timing or concurrency proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='cache':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='registers, arithmetic flags, full buffer bytes and overlapping unaligned eight-word snapshots through inline constraints and file assembly; no cache-latency or persistence-ordering proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='local-bits':
        summary=json.loads((out/'summary.json').read_text())
        summary['out_of_bounds_bit_offset_rejected']=256
        summary['actual_unaligned_inputs']=True
        summary['observables']='void unlocked BTS/BTR64 on shared words, signed register offsets -256 through 255, immediate wrapping, with and without compiler clobbers; all nine aligned or actually unaligned words checked against scalar expectations, untouched arrays and neighboring bytes; no helper alignment facts; sequential differential, not a concurrency proof'
        if args.local_bit_carry:
            summary['observables']='unlocked BTS/BTR64 with CF and inverted CF, volatile and nonvolatile source sites, signed offsets -256 through 255 and immediate wrapping; all aligned and actually unaligned words, untouched arrays and neighboring bytes; sequential differential, not a concurrency proof'
        if args.local_bit_toggle:
            summary['instructions']=[op+'64'+form for op in ('BTS','BTR','BTC') for form in ('mr','mi8')]
            summary['observables']='unlocked BTS/BTR/BTC64, CF and inverted CF, signed register offsets -256 through 255, immediate wrapping and ignored CF; all aligned and actually unaligned words, untouched arrays and neighboring bytes; sequential differential, not a concurrency proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.bit_descriptor:
        summary=json.loads((out/'summary.json').read_text())
        summary['bit_descriptor']=True
        summary['instructions']=[op+'64'+form for op in ('BTS','BTR') for form in ('mr','mi8')]
        summary['misaligned_words_rejected']=[64]
        summary['observables']='signed register bit-string offsets from -256 through 255, immediate wrapping of 255 to bit 63, CF and inverted CF together, void updates, all nine words and unchanged outer-word digest; with and without compiler memory clobbers, no helper alignment facts; sequential differential, not a concurrency proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='locked-addsub':
        summary=json.loads((out/'summary.json').read_text())
        summary['misaligned_words_rejected']=[32,64]
        summary['observables']='32/64-bit SF and ZF, register inputs, signed imm8 and imm32, wrapping boundary deltas, final words and unchanged neighbors; flags and void outputs with and without compiler clobbers; no helper alignment facts; sequential differential, not a concurrency proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='locked-incdec':
        summary=json.loads((out/'summary.json').read_text())
        summary['misaligned_words_rejected']=[32,64]
        summary['observables']='32/64-bit SF and ZF outputs at zero and signed wrapping boundaries, final words and unchanged neighbors; flags and void outputs, with and without compiler clobbers; no helper alignment facts; sequential differential, not a concurrency proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='locked-compare':
        summary=json.loads((out/'summary.json').read_text())
        summary['misaligned_words_rejected']=[32,64]
        summary['observables']='32/64-bit old words, ZF on success and failure, accumulator-only and both aggregate orders, unchanged neighboring words; LOCK accesses with and without compiler clobbers; no IR alignment facts in helpers; sequential differential, not a concurrency proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.exchange_descriptor:
        summary=json.loads((out/'summary.json').read_text())
        summary['exchange_descriptor']=True
        summary['misaligned_words_rejected']=[32,64]
        summary['observables']='32/64-bit old words, final words and unchanged neighboring fields; implicitly locked XCHG with and without an explicit LOCK prefix and compiler clobber; no helper alignment facts; sequential differential, not a concurrency proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='xadd':
        summary=json.loads((out/'summary.json').read_text())
        summary['xadd_descriptor']=args.xadd_descriptor
        summary['misaligned_words_rejected']=[32,64] if args.xadd_descriptor else []
        summary['observables']='32/64-bit old words, wrapping sums and unchanged neighboring fields; LOCK accesses with and without compiler memory clobbers; descriptor mode omits IR alignment facts for both widths; sequential differential, not an interruption or concurrency proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='narrow-arrays':
        if any(line.split()[4]!='0' for line in native+bpf):
            raise RuntimeError('initialized-array flags or neighboring byte invariant failed')
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='LOCK byte AND/OR/XOR, variable/immediate masks, SF/ZF, every array byte and surrounding guards; sequential differential, not a concurrency proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='narrow-bits':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='all byte offsets in initialized integer fields, immediate/register masks, full words and neighboring fields; atomic linearization follows the word-mask equivalence, not a concurrency stress proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='following-paths':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='implicit/explicit LOCK XCHG32/64, old/final words and neighbors; every source continuation reaches an aligned access before exits, stopping operations or unchecked cycles'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='pointer-compare':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='typed integral pointer representations, null/high-bit values, successful/failed comparisons, accumulator result and ZF, final slot and unchanged neighboring storage; no pointee dereference or ownership transfer'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='conditional-moves':
        if any(line.split()[3:5]!=['0','0'] for line in native+bpf):
            raise RuntimeError('CMOV selected-value or condition-flag invariant failed')
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='all sixteen conditions after CMP, unchanged condition flags, true/false results, 16-bit upper-lane preservation and 32-bit upper-half clearing, register and memory sources; valid memory operands only, no fault recovery claim'
        summary['nonvolatile_cmov']=args.nonvolatile_cmov
        if args.nonvolatile_cmov:
            summary['source_access_control']='false-predicate scalar memory source rejected on load; never executed'
            if args.baseline_plugin:summary['baseline_source_access_control']='admitted after the compiler deleted the required source load; never executed'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='merged-exchanges':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='implicitly locked and explicit-LOCK XCHG32/64 old words, final words and unchanged neighbors; typed record arguments with different alignment-proving incoming accesses; no concurrency stress proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='memory-exchange':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='old values from implicitly locked and explicit-LOCK XCHG32/64, intermediate and final words, unchanged neighbors, and an optimized register-derived address; no concurrency stress proof'
        if args.narrow_exchanges:
            summary['instructions']=['XCHG8rm','XCHG16rm']
            summary['observables']='exact byte/halfword old values, intermediate/final words and all neighboring guards; implicit and explicit LOCK, including odd-address halfwords; no concurrency stress proof'
            summary['short_span_control']='halfword exchange to a one-byte buffer rejected; never executed'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='late-arithmetic':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='SF/ZF from atomic INC/DEC/ADD/SUB at a computed register address, full words and unchanged neighbors; no concurrency stress proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='private-bit-updates':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']=('computed BSF index, ' if args.late_memory else '')+'CF/NC, signed neighboring-word indices within a private allocation, immediate index wrapping, full words and unchanged neighbors; no concurrency stress proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='memory-choices':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='register/immediate memory MOV choices, signed 32-bit immediate limits, full 64-bit values and neighboring GS scalar fields; no migration or concurrency-interleaving proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='indexed-gs':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='bounded indexed GS MOV32/64 reads and writes, complete array words and unchanged neighbors; CPU-storage identity must be closed independently'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='sha256':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='SHA message and two-round arithmetic, explicit source/destination aliases with implicit XMM0, legacy upper-lane preservation, comparison flags, unaligned operands, full output bytes and unchanged inputs; one instruction-family representative, not full kernel transforms'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='avx2':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='YMM words/bytes, 128-bit lane boundaries, mask zeroing, ten loop-carried shuffles with destination/data/mask aliases and shared private scratch, half selection, saturated shifts, VEX upper-lane zeroing, unaligned source operands, RORX results and preserved flags, overlapping vector stores at byte displacement 4, output guards, and sequential counted private-frame fills'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='indexed-frames':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='bounded indexed private-frame bytes, overlapping writes, scalar byte swaps, qword-to-XMM transfer, SIMD byte shift, preserved carry/zero flags and signed 32/64-bit comparison conditions including overflow'
        if args.phase_frames:
            summary['instructions']=['CMP32ri8','CMP64ri8','JCC_1','JMP_1','SUB64ri8','SUB64rr','MOV64mr','XOR64rm']
            summary['observables']='eight literal caller lengths (65,118,119,120,127,128,129,191), counter recurrence, correlated phase PHIs, guarded indexed qword stores and whole-frame byte checksum; separate native and BPF executions; variable-length stack subtraction remains rejected'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='fsbase-read':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='512 controlled task FS bases per destination width, including nonzero high halves; zero-extension of 32-bit reads; preserved CF/ZF/SF/OF/PF and neighboring RDX; scalar results grant no pointer authority'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='local-arithmetic':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='packed 32/64-bit global memory words, sign/zero outputs, intermediate results and neighboring bytes; no interruption-interleaving proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='local-exchanges':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='packed 32/64-bit global words, old-register results, success/failure zero flags and neighboring bytes; no interruption-interleaving proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    if args.family=='calls':
        summary=json.loads((out/'summary.json').read_text())
        summary['observables']='scalar arguments/results, direct external tail jumps, saved registers, memory effects and CPU-local counter before/after CALL; no scheduling-interleaving proof'
        (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    for name in ('driver.bc','lifted.bc','closure.o'):shutil.copy2(build/name,out/name)
    if args.test_btf:
        for name in ('execution.bc','execution.o'):shutil.copy2(build/name,out/name)
finally:
    # Preserve the actual producer output even when a guest rejects it.
    for name in ('driver.bc','lifted.bc','closure.o','execution.bc','execution.o'):
        artifact=build/name
        if artifact.is_file():shutil.copy2(artifact,out/name)
    with tarfile.open(str(out)+'.tar.gz','w:gz') as archive:archive.add(out,arcname=out.name)
    shutil.rmtree(build)
