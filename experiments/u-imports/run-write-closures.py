#!/usr/bin/env python3
"""Run original field-write closures and a separate native oracle in KVM."""
import argparse
import base64
import csv
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canonical', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True,
                        help='stock-verifier KVM test bed with CONFIG_NET/test_run')
    parser.add_argument('--admission-image', type=Path,
                        help='add a fresh stock load of the exact object in this canonical image')
    parser.add_argument('--results', type=Path, required=True)
    parser.add_argument('--build', type=Path, default=ROOT / '.build/u-field-closures')
    parser.add_argument('--libbpf',type=Path,
                        help='static libbpf for BTF tools and the stock loader (default: saved canonical library)')
    parser.add_argument('--guest-memory', default='2048')
    parser.add_argument('--coupled-bounds', action='store_true',
                        help='pilot the guarded distance/index exit normalization')
    parser.add_argument('--preserve-loop-indices', action='store_true',
                        help='disable LLVM loop strength reduction during BPF codegen')
    parser.add_argument('--rounded-indices', action='store_true',
                        help='pilot closed-caller nonnegative rounded-index normalization')
    parser.add_argument('--private-scalar-ranges', action='store_true',
                        help='carry LLVM-proved scalar reload bounds in a private closed call graph')
    parser.add_argument('--private-scalar-plugin', type=Path,
                        help='use a recorded C++ analysis plugin for a before/after control')
    parser.add_argument('--kfifo-backing-bytes', type=int, choices=(16,32,64), default=64,
                        help='physical allocation in the private FIFO closure fixture')
    parser.add_argument('--memory-loops', action='store_true',
                        help='expand dynamic nonvolatile memory intrinsics with LLVM loops')
    parser.add_argument('--source-abi-driver', action='store_true',
                        help='compile the driver with the source x86 ABI, then inline local aggregate calls')
    parser.add_argument('--source-linker', type=Path,
                        help='current C++ component linker; retain source data initializers for the extracted closure')
    parser.add_argument('--pilot', choices=('fields','buffers','hchacha','counters','refcount32','refinc','minmax','nullwrites','borrows','clone','inodecounts','filemodes','timewrites','rtc','rtcreturn','vmaprot','globalload','loadtick','loadexports','queueinit','bitmaps','bitmapranges','bitmapshifts','bitmaparrays','bytereader','timespecarith','population','maskedwrites','keyerasure','kfifo','kfiforecords','kfifolinear'), default='fields')
    args = parser.parse_args()
    if args.private_scalar_plugin and not args.private_scalar_ranges:
        parser.error('--private-scalar-plugin requires --private-scalar-ranges')
    source, image, run, build = [p.resolve() for p in
        (args.canonical, args.image, args.results, args.build)]
    run.mkdir(parents=True, exist_ok=True)
    build.mkdir(parents=True, exist_ok=True)
    commands = []
    buffers = args.pilot in ('buffers','hchacha','bytereader')
    byte_reads = args.pilot=='bytereader'
    timespecarith = args.pilot=='timespecarith'
    population = args.pilot=='population'
    maskedwrites = args.pilot=='maskedwrites'
    keyerasure = args.pilot=='keyerasure'
    kfifo = args.pilot in ('kfifo','kfiforecords','kfifolinear')
    kfifo_records = args.pilot in ('kfiforecords','kfifolinear')
    kfifo_linear = args.pilot=='kfifolinear'
    hchacha = args.pilot == 'hchacha'
    counters = args.pilot in ('counters','refcount32','refinc')
    refinc = args.pilot == 'refinc'
    refcount32 = args.pilot == 'refcount32'
    minmax = args.pilot == 'minmax'
    nullwrites = args.pilot == 'nullwrites'
    borrows = args.pilot == 'borrows'
    clone = args.pilot == 'clone'
    inodecounts = args.pilot == 'inodecounts'
    filemodes = args.pilot == 'filemodes'
    timewrites = args.pilot == 'timewrites'
    rtc = args.pilot == 'rtc'
    rtcreturn = args.pilot == 'rtcreturn'
    vmaprot = args.pilot == 'vmaprot'
    loadexports = args.pilot == 'loadexports'
    queueinit = args.pilot == 'queueinit'
    bitmaps = args.pilot in ('bitmaps','bitmapranges','bitmapshifts','bitmaparrays')
    loadtick = args.pilot in ('loadtick','loadexports')
    globalload = args.pilot in ('globalload','loadtick','loadexports')
    lifted = timespecarith or counters or timewrites or rtc or rtcreturn or vmaprot or loadtick or kfifo
    functions = ('chacha_permute','chacha_block_generic') if buffers else ('bprm_stack_limits','vm_stat_account')
    types = ('chacha_state',) if buffers else ('linux_binprm','mm_struct')
    driver = HERE / ('buffer_closure_driver.c' if buffers else 'write_closure_driver.c')
    if hchacha:
        functions=('chacha_permute','hchacha_block_generic')
    if byte_reads:
        functions=('memory_read_from_buffer','chacha_permute','chacha_block_generic')
        driver=HERE/'byte_read_closure_driver.c'
    if counters:
        functions=('__file_ref_put','__file_ref_put_badval')
        types=('file_ref_t',)
        driver=HERE/'reference_closure_driver.c'
    if refcount32:
        functions=('refcount_dec_if_one','refcount_warn_saturate')
        types=('refcount_t',)
        driver=HERE/'refcount32_closure_driver.c'
    if refinc:
        functions=('refcount_inc.3570','refcount_dec_if_one')
        types=('refcount_t',)
        driver=HERE/'refcount_inc_closure_driver.c'
    if minmax:
        functions=('minmax_running_max','minmax_running_min','minmax_subwin_update')
        types=('minmax',)
        driver=HERE/'minmax_closure_driver.c'
    if nullwrites:
        functions=('pidfs_prepare_pid','bpf_dynptr_set_null')
        types=('pid','bpf_dynptr_kern')
        driver=HERE/'null_write_closure_driver.c'
    if borrows:
        functions=('bpf_dynptr_init','bpf_dynptr_set_rdonly','__bpf_dynptr_is_rdonly','bpf_dynptr_set_null')
        types=('bpf_dynptr_kern','bpf_dynptr_type')
        driver=HERE/'borrow_write_closure_driver.c'
    if clone:
        functions=('bpf_dynptr_init','bpf_dynptr_clone','bpf_dynptr_is_null',
            'bpf_dynptr_is_rdonly','bpf_dynptr_set_rdonly','bpf_dynptr_set_null')
        types=('bpf_dynptr','bpf_dynptr_kern','bpf_dynptr_type')
        driver=HERE/'clone_write_closure_driver.c'
    if inodecounts:
        functions=('inode_set_bytes','__inode_add_bytes','__inode_sub_bytes')
        types=('inode',)
        driver=HERE/'inode_count_closure_driver.c'
    if filemodes:
        functions=('nonseekable_open','stream_open','shmem_file_open')
        types=('inode','file')
        driver=HERE/'file_mode_closure_driver.c'
    if timewrites:
        functions=('set_normalized_timespec64','time64_to_tm')
        types=('timespec64','tm')
        driver=HERE/'time_write_closure_driver.c'
    if timespecarith:
        functions=('timespec64_add_safe','ns_to_timespec64','set_normalized_timespec64')
        types=('timespec64',)
        driver=HERE/'timespec_arithmetic_closure_driver.c'
        if not args.source_abi_driver:
            parser.error('timespecarith needs the original source ABI driver')
    if population:
        functions=('pcpu_chunk_populated','pcpu_chunk_depopulated','__bitmap_set','__bitmap_clear')
        types=('pcpu_chunk',)
        driver=HERE/'population_closure_driver.c'
        if not args.source_linker:
            parser.error('population needs the C++ source linker for original globals')
    if maskedwrites:
        functions=('alps_decode_pinnacle','alps_decode_rushmore','alps_decode_buttons_v3')
        types=('alps_fields',)
        driver=HERE/'masked_write_closure_driver.c'
    if keyerasure:
        functions=('crng_fast_key_erasure','chacha_block_generic','chacha_permute')
        types=('chacha_state',)
        driver=HERE/'key_erasure_closure_driver.c'
        if not args.source_linker or not args.memory_loops:
            parser.error('key erasure needs the C++ data linker and memory-loop pass')
    if kfifo:
        functions=('__kfifo_init','__kfifo_in','__kfifo_out','__kfifo_out_peek')
        types=('__kfifo',)
        driver=HERE/'kfifo_source_closure_driver.c'
        if kfifo_records:
            functions=('__kfifo_init','__kfifo_in_r','__kfifo_out_r','__kfifo_out_peek_r',
                       '__kfifo_len_r','__kfifo_skip_r','kfifo_out_copy_r')
            driver=HERE/'kfifo_record_closure_driver.c'
            if kfifo_linear:
                functions+=('__kfifo_out_linear','__kfifo_out_linear_r')
    if rtc:
        functions=('rtc_time64_to_tm','rtc_tm_to_time64','rtc_valid_tm')
        types=('rtc_time',)
        driver=HERE/'rtc_write_closure_driver.c'
    if rtcreturn:
        functions=('rtc_ktime_to_tm','rtc_time64_to_tm')
        types=('rtc_time',)
        driver=HERE/'rtc_return_closure_driver.c'
    if vmaprot:
        functions=('vma_set_page_prot','vma_wants_writenotify','vma_fs_can_writeback')
        types=('vm_area_struct','vm_operations_struct')
        driver=HERE/'vma_protection_closure_driver.c'
    if globalload:
        functions=('do_timer','calc_global_load')
        types=('atomic_long_t',)
        driver=HERE/'global_load_closure_driver.c'
        if not args.source_linker:
            parser.error('globalload needs the C++ source linker for original storage and aliases')
    if loadtick:
        functions=('do_timer','calc_global_load','calc_global_load_tick')
        types=('atomic_long_t','rq')
        driver=HERE/'load_tick_closure_driver.c'
    if loadexports:
        functions+=('calc_load_fold_active','get_avenrun','calc_load_n')
        driver=HERE/'load_exports_closure_driver.c'
    if queueinit:
        functions=('__init_waitqueue_head','__init_swait_queue_head')
        types=('wait_queue_head','swait_queue_head')
        driver=HERE/'queue_init_closure_driver.c'
    if bitmaps:
        functions=('__bitmap_and','__bitmap_or','__bitmap_xor')
        types=()
        driver=HERE/'bitmap_write_closure_driver.c'
        if args.pilot == 'bitmapranges':
            functions=('__bitmap_set','__bitmap_clear')
            driver=HERE/'bitmap_range_closure_driver.c'
        if args.pilot == 'bitmapshifts':
            functions=('__bitmap_shift_left','__bitmap_shift_right','__bitmap_complement')
            driver=HERE/'bitmap_shift_closure_driver.c'
        if args.pilot == 'bitmaparrays':
            functions=('bitmap_from_arr32','bitmap_to_arr32','__bitmap_complement')
            driver=HERE/'bitmap_array_closure_driver.c'

    def command(label, argv, **kwargs):
        argv = list(map(str, argv))
        commands.append({'label': label, 'argv': argv})
        (run / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        with (run / (label + '.log')).open('w') as log:
            subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True, **kwargs)

    def flags(*args):
        return subprocess.check_output(['llvm-config-18', *args], text=True).split()

    library = args.libbpf.resolve() if args.libbpf else source / 'libbpf-current-cc0b.a'
    includes = ['-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include']
    command('build-contract', ['clang++-18', '-O2', *flags('--cxxflags'), '-std=c++17',
        *includes, ROOT / 'tools/componentizer/idioms/write_contract.cpp',
        *flags('--ldflags', '--system-libs', '--libs', 'core', 'irreader', 'bitwriter', 'analysis', 'passes'),
        library, '-lelf', '-lz', '-lzstd', '-o', build / 'write-contract'])
    command('extract', ['llvm-extract-18', '--recursive',
        *['--func='+function for function in functions], source / 'linked-ir.bc', '-o', build / 'source.bc'])
    command('build-body-report', ['clang++-18', '-O2',
        *flags('--cxxflags'), '-std=c++17',
        ROOT / 'tools/componentizer/idioms/inlined_bodies.cpp',
        *flags('--ldflags', '--system-libs', '--libs', 'core', 'irreader'),
        '-o', build / 'body-report'])
    command('source-closure', [build / 'body-report', '--graph', build / 'source.bc'])
    if args.source_linker:
        # LLVM extraction identifies the source bodies; the C++ linker follows
        # their IR operands to retain actual data definitions and initializers.
        # This parses only the graph report, never source or IR text.
        with (run/'source-closure.log').open() as stream:
            members=[row['caller'] for row in csv.DictReader(stream,delimiter='\t')
                     if row['kind']=='definition']
        (build/'members.txt').write_text('\n'.join(members)+'\n')
        command('source-data', [args.source_linker.resolve(), '--input',source/'linked-ir.bc',
            '--members',build/'members.txt', '--out',build/'source-data.bc',
            '--graph',run/'source-data-calls.tsv',
            *(['--data-symbols',source/'native-symbols.tsv'] if globalload else []),
            *[item for name in functions for item in ('--entry',name)]])
        command('source-data-symbols', [build/'body-report','--data',build/'source-data.bc'])
        with (run/'source-data-symbols.log').open() as stream:
            data=[row['symbol'] for row in csv.DictReader(stream,delimiter='\t')]
        # Extract from the C++-selected module, keeping every retained data
        # initializer. LLVM extraction omits unrelated module file assembly;
        # source inline assembly and unresolved calls remain in the bodies.
        command('extract-data', ['llvm-extract-18','--recursive',
            *['--func='+name for name in members], *['--glob='+name for name in data],
            build/'source-data.bc','-o',build/'source.bc'])
        command('source-closure', [build/'body-report','--graph',build/'source.bc'])
        command('source-symbols', ['llvm-nm-18',build/'source.bc'])
    contract_input=build/'source.bc'
    oracle_input=build/'closure.bc'
    if lifted:
        plugin_flags=flags('--cxxflags','--ldflags','--system-libs','--libs','core','passes','mc','mcparser')
        for name,path in (('sections','sections/pass.cpp'),('x86','plan/x86_ir_pass.cpp')):
            command('build-'+name,['clang++-18','-O2','-fPIC','-shared',
                ROOT/'tools/componentizer'/path,*plugin_flags,'-Wl,-z,defs','-o',build/(name+'.so')])
        command('sections',['opt-18','-load-pass-plugin='+str(build/'sections.so'),
            '-passes=u-section-conventions,verify',build/'source.bc','-o',build/'sections.bc'])
        (build/'opcodes.tsv').write_text('')
        command('lift',['opt-18','-load-pass-plugin='+str(build/'x86.so'),
            '-passes=p-x86-lower,verify',build/'sections.bc','-o',build/'lifted.bc'],
            env=dict(os.environ,P_X86_TABLE=str(build/'opcodes.tsv')))
        contract_input=build/'lifted.bc'
        oracle_input=build/'oracle.bc'
        command('oracle-abi',[build/'write-contract','--oracle-abi','--input',build/'source.bc',
            '--out',oracle_input,'--report',run/'oracle-abi.tsv'])
    if args.pilot == 'bitmapshifts' or args.memory_loops:
        command('build-memory-loops',['clang++-18','-O2','-fPIC','-shared',
            ROOT/'tools/componentizer/idioms/memory_loops.cpp',
            *flags('--cxxflags','--ldflags','--system-libs','--libs','core','passes','transformutils'),
            '-Wl,-z,defs','-o',build/'memory-loops.so'])
        command('memory-loops',['opt-18','-load-pass-plugin='+str(build/'memory-loops.so'),
            '-passes=ebpfos-memory-loops,verify',contract_input,'-o',build/'memory-loops.bc'])
        contract_input=build/'memory-loops.bc'
        # The oracle retains original source intrinsics, not the loop lowering.
        oracle_input=build/'oracle.bc'
        command('oracle-abi',[build/'write-contract','--oracle-abi','--input',build/'source.bc',
            '--out',oracle_input,'--report',run/'oracle-abi.tsv'])
    if args.coupled_bounds:
        if oracle_input == build/'closure.bc':
            oracle_input=build/'oracle.bc'
            command('oracle-abi',[build/'write-contract','--oracle-abi','--input',build/'source.bc',
                '--out',oracle_input,'--report',run/'oracle-abi.tsv'])
        command('build-coupled-bounds',['clang++-18','-O2','-fPIC','-shared',
            ROOT/'tools/componentizer/idioms/coupled_bounds.cpp',
            *flags('--cxxflags','--ldflags','--system-libs','--libs','core','passes','analysis'),
            '-Wl,-z,defs','-o',build/'coupled-bounds.so'])
        command('coupled-bounds',['opt-18','-load-pass-plugin='+str(build/'coupled-bounds.so'),
            '-passes=function(ebpfos-coupled-bounds),verify',contract_input,'-o',build/'coupled-source.bc'])
        contract_input=build/'coupled-source.bc'
    command('write-contract', [build / 'write-contract', '--input', contract_input,
        '--out', build / 'closure.bc', '--report', run / 'writes.tsv', '--btf',
        source / 'vmlinux.btf', '--header', build / 'types.h',
        *(['--bits-report',run/'bit-writes.tsv'] if maskedwrites else []),
        *(['--global','base_crng'] if keyerasure else []),
        *[item for name in types for item in ('--type',name)]])
    with (run / 'writes.tsv').open() as stream:
        writes = list(csv.DictReader(stream, delimiter='\t'))
    if buffers:
        fields = [r for r in writes if r['type']=='chacha_state']
        assert len(fields)==(16 if hchacha else 17) and {r['field'] for r in fields}=={'x['+str(i)+']' for i in range(16)}
        byte_writes = [r for r in writes if r['type']=='bytes' and r['function']!='memory_read_from_buffer']
        if hchacha:
            assert len(byte_writes)==2 and {
                tuple(r[key] for key in ('function','argument','offset','bytes','stride','count'))
                for r in byte_writes}=={
                    ('hchacha_block_generic','1','0','16','0','1'),
                    ('hchacha_block_generic','1','16','16','0','1')}
        else:
            assert len(byte_writes)==1 and all(byte_writes[0][key]==value for key,value in
                {'function':'chacha_block_generic','offset':'0','bytes':'4','stride':'4','count':'16'}.items())
        assert len([r for r in writes if r['type']=='stack'])==2
        if byte_reads:
            assert {(r['argument'],r['type'],r['bytes'],r['atomic'],r['volatile'])
                for r in writes if r['function']=='memory_read_from_buffer'}=={
                    ('0','symbolic-bytes','1','0','0'),('2','bytes','8','0','0')}
    elif bitmaps:
        widths=(['4']*3+['8']*4 if args.pilot=='bitmaparrays' else
                ['1','1','8','8','8'] if args.pilot=='bitmapshifts' else ['8']*4)
        assert len(writes)==len(widths) and {r['function'] for r in writes}==set(functions)
        assert sorted(r['bytes'] for r in writes)==widths
        assert all(r['type']=='symbolic-bytes' and r['argument']=='0' and
            r['offset']=='dynamic' and r['stride']=='dynamic' and r['count']=='dynamic' and
            r['atomic']=='0' and r['volatile']=='0' and r['pointer_clear']=='0' and
            r['pointer_argument']=='-1' for r in writes)
    elif queueinit:
        assert len(writes)==6 and {(r['function'],r['field'],r['bytes'],r['volatile'],
            r['pointer_argument'],r['pointer_offset']) for r in writes}=={
                ('__init_waitqueue_head','lock.<zero-storage>','4','0','-1','-1'),
                ('__init_swait_queue_head','lock.raw_lock.<zero-storage>','4','0','-1','-1')} | {
                (function,prefix+'.'+link,'8','1','0','8')
                for function,prefix in (('__init_waitqueue_head','head'),
                    ('__init_swait_queue_head','task_list')) for link in ('next','prev')}
        assert all(r['atomic']=='0' and r['pointer_clear']=='0' and r['argument']=='0' for r in writes)
    elif borrows or clone:
        pointer_rows=[r for r in writes if r['function']!='bpf_dynptr_clone']
        assert {(r['function'],r['field'],r['bytes'],r['pointer_clear'],r['pointer_argument']) for r in pointer_rows}=={
            ('bpf_dynptr_init','data','8','0','1'),
            ('bpf_dynptr_init','size','4','0','-1'),
            ('bpf_dynptr_init','offset','4','0','-1'),
            ('bpf_dynptr_set_rdonly','size','4','0','-1'),
            ('bpf_dynptr_set_null','data','8','1','-1'),
            ('bpf_dynptr_set_null','size','4','0','-1'),
            ('bpf_dynptr_set_null','offset','4','0','-1')}
        assert all(r['atomic']=='0' and r['volatile']=='0' for r in writes)
        if clone:
            copies=[r for r in writes if r['function']=='bpf_dynptr_clone']
            assert len(copies)==4 and {(r['argument'],r['type'],r['field'],r['offset'],r['bytes']) for r in copies}=={
                ('1','bpf_dynptr','__opaque[0]','0','8'),
                ('1','bpf_dynptr','__opaque[1]','8','8')}
    elif nullwrites:
        assert {(r['function'],r['field'],r['offset'],r['bytes'],r['pointer_clear']) for r in writes}=={
            ('pidfs_prepare_pid','ino','16','8','0'),
            ('pidfs_prepare_pid','stashed','32','8','1'),
            ('pidfs_prepare_pid','attr','40','8','1'),
            ('bpf_dynptr_set_null','data','0','8','1'),
            ('bpf_dynptr_set_null','size','8','4','0'),
            ('bpf_dynptr_set_null','offset','12','4','0')}
        assert all(r['atomic']=='0' and r['volatile']=='0' for r in writes)
    elif refinc:
        assert len(writes)==3 and {(r['function'],r['field'],r['bytes'],r['atomic'],r['volatile']) for r in writes}=={
            ('refcount_inc.3570','refs.counter','4','1','0'),
            ('refcount_inc.3570','refs.counter','4','0','1'),
            ('refcount_dec_if_one','refs.counter','4','1','0')}
    elif refcount32:
        assert {(r['function'],r['field'],r['bytes'],r['atomic'],r['volatile']) for r in writes}=={
            ('refcount_dec_if_one','refs.counter','4','1','0'),
            ('refcount_warn_saturate','refs.counter','4','0','1')}
    elif counters:
        assert {(r['function'],r['field'],r['bytes'],r['atomic']) for r in writes}=={
            ('__file_ref_put','refcnt.counter','8','1'),
            ('__file_ref_put_badval','refcnt.counter','8','0')}
    elif inodecounts:
        assert len(writes)==9 and {(r['function'],r['field'],r['bytes']) for r in writes}=={
            (function,field,width) for function in functions
            for field,width in (('i_blocks','8'),('i_bytes','2'))}
        assert all(r['atomic']=='0' and r['volatile']=='0' for r in writes)
    elif filemodes:
        assert len(writes)==3 and {(r['function'],r['type'],r['field'],r['bytes']) for r in writes}=={
            (function,'file','f_mode','4') for function in functions}
        assert all(r['argument']=='1' and r['atomic']=='0' and r['volatile']=='0' and
            r['pointer_clear']=='0' and r['pointer_argument']=='-1' for r in writes)
    elif kfifo_records:
        assert {r['function'] for r in writes} <= set(functions)
        assert sum(r['pointer_argument']=='1' for r in writes)==1
        assert any(r['type']=='borrowed-bytes' for r in writes)
    elif kfifo:
        assert len(writes)==13, writes
        assert sum(r['type']=='borrowed-bytes' for r in writes)==2
        assert sum(r['type']=='symbolic-bytes' for r in writes)==4
        assert sum(r['pointer_argument']=='1' for r in writes)==1
    elif keyerasure:
        assert any(r['function']=='crng_fast_key_erasure' and r['argument']=='0' and
            r['type']=='chacha_state' for r in writes)
        assert any(r['function']=='crng_fast_key_erasure' and r['argument']=='1' and
            r['type']=='symbolic-bytes' for r in writes)
        assert len([r for r in writes if r['type']=='global'])==32
    elif maskedwrites:
        assert len(writes)==22 and sum(r['type']=='bitfield' for r in writes)==10
        with (run/'bit-writes.tsv').open() as stream:
            bit_writes=list(csv.DictReader(stream,delimiter='\t'))
        assert len(bit_writes)==10 and all(r['storage_bytes']=='1' and
            r['storage_offset']=='36' and r['bit_width']=='1' for r in bit_writes)
        assert all(r['volatile']=='0' and r['atomic']=='0' for r in writes)
    elif population:
        assert len(writes)==12
        assert {(r['function'],r['type'],r['field'],r['bytes']) for r in writes if r['type']!='symbolic-bytes'}=={
            (function,kind,field,width) for function in functions[:2] for kind,field,width in (
                ('pcpu_chunk','nr_populated','4'),('pcpu_chunk','nr_empty_pop_pages','4'),
                ('global','pcpu_nr_populated','8'),('global','pcpu_nr_empty_pop_pages','4'))}
        assert all(r['atomic']=='0' and r['volatile']=='0' for r in writes)
    elif timespecarith:
        assert {(r['function'],r['type'],r['field'],r['bytes']) for r in writes if r['type']!='stack'}=={
            ('set_normalized_timespec64','timespec64',field,'8') for field in ('tv_sec','tv_nsec')}
        assert all(r['atomic']=='0' and r['volatile']=='0' for r in writes)
    elif timewrites:
        assert {(r['function'],r['field'],r['bytes']) for r in writes if r['type']!='stack'}=={
            ('set_normalized_timespec64',field,'8') for field in ('tv_sec','tv_nsec')} | {
            ('time64_to_tm',field,'8' if field=='tm_year' else '4')
            for field in ('tm_sec','tm_min','tm_hour','tm_mday','tm_mon','tm_year','tm_wday','tm_yday')}
        assert all(r['atomic']=='0' and r['volatile']=='0' for r in writes)
    elif globalload:
        globals=[r for r in writes if r['atomic']=='0' and r['type']=='global']
        assert {(r['function'],r['type'],r['field'],r['offset'],r['bytes'],r['volatile']) for r in globals}=={
            ('calc_global_load','global','avenrun['+str(i)+']',str(8*i),'8','0') for i in range(3)} | {
            ('calc_global_load','global','calc_load_update','0','8','1'),
            ('do_timer','global','jiffies_64','0','8','0')}
        assert len(globals)==5 and all(r['argument']=='-1' for r in globals)
        if loadtick:
            tick=[r for r in writes if r['function']=='calc_global_load_tick']
            assert len(writes)==(12 if loadexports else 8) and {(r['type'],r['field'],r['bytes'],r['atomic']) for r in tick}=={
                ('global','calc_load_tasks.counter','8','1'),
                ('rq','calc_load_active','8','0'),('rq','calc_load_update','8','0')}
            if loadexports:
                fold=[r for r in writes if r['function']=='calc_load_fold_active']
                assert len(fold)==1 and fold[0]['field']=='calc_load_active' and fold[0]['bytes']=='8'
                export=[r for r in writes if r['function']=='get_avenrun']
                assert len(export)==3 and {(r['type'],r['offset'],r['bytes'],r['argument']) for r in export}=={
                    ('bytes',str(offset),'8','0') for offset in (0,8,16)}
        else:
            assert len(writes)==5
    elif vmaprot:
        fields=[r for r in writes if r['type']!='stack']
        assert len(fields)==1 and all(fields[0][key]==value for key,value in {
            'function':'vma_set_page_prot','argument':'0','type':'vm_area_struct',
            'field':'vm_page_prot.pgprot','bytes':'8','volatile':'1','atomic':'0'}.items())
    elif rtcreturn:
        assert len(writes)==18 and {(r['function'],r['argument'],r['field'],r['bytes']) for r in writes}=={
            (function,argument,field,'4') for function,argument in
            (('rtc_ktime_to_tm','0'),('rtc_time64_to_tm','1')) for field in
            ('tm_sec','tm_min','tm_hour','tm_mday','tm_mon','tm_year','tm_wday','tm_yday','tm_isdst')}
        assert all(r['atomic']=='0' and r['volatile']=='0' for r in writes)
    elif rtc:
        assert len(writes)==9 and {(r['function'],r['type'],r['field'],r['bytes']) for r in writes}=={
            ('rtc_time64_to_tm','rtc_time',field,'4') for field in
            ('tm_sec','tm_min','tm_hour','tm_mday','tm_mon','tm_year','tm_wday','tm_yday','tm_isdst')}
        assert all(r['atomic']=='0' and r['volatile']=='0' and r['argument']=='1' for r in writes)
    elif minmax:
        fields=[r for r in writes if r['type']=='minmax']
        assert {r['function'] for r in fields}==set(functions)
        assert {r['field'] for r in fields}=={'s['+str(i)+'].'+name for i in range(3) for name in ('t','v')}
        assert all(r['bytes']=='4' and r['atomic']=='0' for r in fields)
    else:
        assert {(r['function'], r['field'], r['bytes']) for r in writes} == {
            ('bprm_stack_limits', 'argmin', '8'), ('vm_stat_account', 'total_vm', '8'),
            ('vm_stat_account', 'data_vm', '8'), ('vm_stat_account', 'stack_vm', '8'),
            ('vm_stat_account', 'exec_vm', '8')}
        assert next(r for r in writes if r['field'] == 'total_vm')['volatile'] == '1'
    command('build-subprograms', ['clang++-18', '-O2', '-shared', '-fPIC',
        *flags('--cxxflags'), '-std=c++17',
        ROOT / 'tools/componentizer/component_link/subprograms.cpp',
        *flags('--ldflags', '--system-libs', '--libs', 'core', 'passes'),
        '-Wl,-z,defs', '-o', build / 'subprograms.so'])
    driver_flags=['-DWRITE_BYTE_READ_DRIVER'] if kfifo else ['-DWRITE_VMA_DRIVER'] if population or maskedwrites or keyerasure else ['-DWRITE_LOAD_TICK_DRIVER'] if timespecarith else ['-DWRITE_BYTE_READ_DRIVER'] if byte_reads else ['-DWRITE_LOAD_EXPORT_DRIVER'] if loadexports else ['-DWRITE_LOAD_TICK_DRIVER'] if loadtick else ['-DWRITE_VMA_DRIVER'] if vmaprot or byte_reads else ['-DWRITE_BITMAP_DRIVER'] if bitmaps else ['-DWRITE_HCHACHA_DRIVER'] if hchacha else ['-DWRITE_TIME_DRIVER'] if timewrites or rtc or rtcreturn or globalload or timespecarith else []
    if kfifo:
        driver_flags.append('-DKFIFO_BACKING_BYTES='+str(args.kfifo_backing_bytes))
    if kfifo_linear:
        driver_flags.append('-DKFIFO_LINEAR')
    command('driver', ['clang-18', '-target', 'x86_64-linux-gnu' if args.source_abi_driver else 'bpf',
        *(['-mno-sse','-mno-sse2','-mno-mmx','-fno-vectorize','-fno-slp-vectorize'] if args.source_abi_driver else []),
        '-O2', '-g', '-fshort-wchar', *driver_flags,
        '-emit-llvm', '-I', build, '-c', driver,
        '-o', build / 'driver.bc'])
    command('link', ['llvm-link-18', build / 'closure.bc', build / 'driver.bc',
        '-o', build / 'linked.bc'])
    # Keep the original signatures: no IPO argument specialization into globals.
    command('placement', ['opt-18', '-load-pass-plugin', build / 'subprograms.so',
        '-passes=internalize,globaldce,'+
        ('ebpfos-inline-register-results,globaldce,' if args.source_abi_driver else '')+
        'cgscc(function-attrs),ebpfos-inline-stack-borrows,globaldce,ebpfos-component-subprograms,verify',
        '-internalize-public-api-list=write_closure_driver,closure_license',
        build / 'linked.bc', '-o', build / 'final.bc'])
    if args.rounded_indices:
        command('build-rounded-indices',['clang++-18','-O2','-fPIC','-shared',
            ROOT/'tools/componentizer/idioms/rounded_indices.cpp',
            *flags('--cxxflags','--ldflags','--system-libs','--libs','core','passes','analysis'),
            '-Wl,-z,defs','-o',build/'rounded-indices.so'])
        command('rounded-indices',['opt-18','-load-pass-plugin='+str(build/'rounded-indices.so'),
            '-passes=ebpfos-rounded-indices,verify',build/'final.bc','-o',build/'rounded-final.bc'])
        shutil.copy2(build/'rounded-final.bc',build/'final.bc')
    if args.private_scalar_ranges:
        if args.private_scalar_plugin:
            command('record-private-scalar-plugin',['cp',args.private_scalar_plugin.resolve(),
                build/'private-scalar-ranges.so'])
        else:
            command('build-private-scalar-ranges',['clang++-18','-O2','-fPIC','-shared',
                ROOT/'tools/componentizer/idioms/private_scalar_ranges.cpp',
                *flags('--cxxflags','--ldflags','--system-libs','--libs','core','passes','analysis','transformutils'),
                '-Wl,-z,defs','-o',build/'private-scalar-ranges.so'])
        command('private-scalar-ranges',['opt-18','-load-pass-plugin='+str(build/'private-scalar-ranges.so'),
            '-passes=ebpfos-private-scalar-ranges,verify',build/'final.bc','-o',build/'ranged-final.bc'])
        shutil.copy2(build/'ranged-final.bc',build/'final.bc')
    command('audit', [build / 'write-contract', '--audit-only', '--input',
        build / 'final.bc', '--out', build / 'audit.bc', '--report', run / 'audit.tsv'])
    command('final-closure', [build / 'body-report', '--graph', build / 'final.bc'])
    command('function-names', [build / 'body-report', '--names', build / 'final.bc'])
    with (run/'function-names.log').open() as stream:
        function_names={row['btf_name']:row['symbol'] for row in csv.DictReader(stream,delimiter='\t')}
    command('inlined-bodies', [build / 'body-report',build / 'final.bc'])
    with (run/'inlined-bodies.log').open() as stream:
        inlined=list(csv.DictReader(stream,delimiter='\t'))
    command('codegen', ['llc-18', *(['-disable-lsr'] if args.preserve_loop_indices else []),
        '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        build / 'final.bc', '-o', build / 'closure.o'])
    command('disassembly', ['llvm-objdump-18', '-dr', build / 'closure.o'])
    command('undefined-symbols', ['llvm-nm-18', '--undefined-only', build / 'closure.o'])
    if (run/'undefined-symbols.log').read_text().strip():
        raise RuntimeError('closure object still depends on external symbols; see undefined-symbols.log')
    command('native-driver', ['clang-18', '-O2', '-g', '-fshort-wchar', '-DNATIVE_ORACLE', *driver_flags,
        '-I', build, '-c', driver, '-o', build / 'oracle-driver.o'])
    command('native-source', ['clang-18', '-O2', '-c', oracle_input,
        '-o', build / 'oracle-closure.o'])
    command('native-link', ['clang-18', '-static', build / 'oracle-driver.o',
        build / 'oracle-closure.o', '-o', build / 'oracle'])
    command('loader', ['cc', '-O2', '-static',
        *(['-DWRITE_VALUE_WORDS=72'] if kfifo_linear else ['-DWRITE_BYTE_READ_DRIVER'] if kfifo else ['-DWRITE_VMA_DRIVER'] if population or maskedwrites or keyerasure else ['-DWRITE_LOAD_TICK_DRIVER'] if timespecarith else ['-DWRITE_BYTE_READ_DRIVER'] if byte_reads else ['-DWRITE_LOAD_EXPORT_DRIVER'] if loadexports else ['-DWRITE_LOAD_TICK_DRIVER'] if loadtick else ['-DWRITE_VMA_DRIVER'] if vmaprot or byte_reads else ['-DWRITE_BITMAP_DRIVER'] if bitmaps else ['-DWRITE_BUFFER_DRIVER'] if buffers else ['-DWRITE_MINMAX_DRIVER'] if minmax else ['-DWRITE_TIME_DRIVER'] if timewrites or rtc or rtcreturn or globalload or timespecarith else []),
        *includes, HERE / 'write_closure_runner.c',
        library, '-lelf', '-lz', '-lzstd', '-o', build / 'runner'])
    command('compiler', ['clang-18', '--version'])
    command('kernel-pin', ['git', '-C', ROOT / 'kernel', 'rev-parse', 'HEAD'])
    command('toolchain-pin', ['git', 'rev-parse', 'HEAD'])
    identities = {}
    for path in (source / 'linked-ir.bc', source / 'vmlinux.btf', source / 'kernel.config',
                 library, image, build / 'closure.o', build / 'final.bc', build / 'types.h',
                 ROOT / 'kernel/kernel/bpf/verifier.c',
                 ROOT / 'tools/componentizer/idioms/write_contract.cpp',
                 ROOT / 'tools/componentizer/idioms/bitfield_writes.h',
                 ROOT / 'tools/componentizer/idioms/debug_parameters.h',
                 ROOT / 'tools/componentizer/idioms/aggregate_returns.h',
                 ROOT / 'tools/componentizer/component_link/subprograms.h',
                 ROOT / 'tools/componentizer/component_link/subprograms.cpp',
                 ROOT / 'tools/componentizer/component_link/stack_borrows.h',
                 ROOT / 'tools/componentizer/component_link/register_results.h',
                 build / 'subprograms.so', build / 'write-contract',
                 ROOT / 'tools/componentizer/debug_linkage.h',
                 ROOT / 'tools/componentizer/idioms/inlined_bodies.cpp',
                 driver, HERE / 'write_closure_runner.c', Path(__file__)):
        with path.open('rb') as stream:
            identities[str(path)] = hashlib.file_digest(stream, 'sha256').hexdigest()
    if args.admission_image:
        path=args.admission_image.resolve()
        identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    if args.pilot == 'bitmapshifts' or args.memory_loops:
        for path in (ROOT/'tools/componentizer/idioms/memory_loops.cpp',build/'memory-loops.so',build/'oracle.bc'):
            identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    if args.coupled_bounds:
        for path in (ROOT/'tools/componentizer/idioms/coupled_bounds.cpp',build/'coupled-bounds.so'):
            identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    if args.rounded_indices:
        for path in (ROOT/'tools/componentizer/idioms/rounded_indices.cpp',build/'rounded-indices.so'):
            identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    if args.private_scalar_ranges:
        scalar_paths=[build/'private-scalar-ranges.so']
        scalar_paths.append(args.private_scalar_plugin.resolve() if args.private_scalar_plugin else
                            ROOT/'tools/componentizer/idioms/private_scalar_ranges.cpp')
        for path in scalar_paths:
            identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    if loadexports:
        path=HERE/'load_tick_closure_driver.c'
        identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    if args.source_linker:
        path=args.source_linker.resolve()
        identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
        if globalload:
            path=source/'native-symbols.tsv'
            identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
        for relative in ('component_link/link.cpp','component_link/unit_types.h'):
            path=ROOT/'tools/componentizer'/relative
            identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    if lifted:
        for relative in ('plan/x86_ir_pass.cpp','plan/asm_lifter.h','plan/mc_bit_update.h','sections/pass.cpp'):
            path=ROOT/'tools/componentizer'/relative
            identities[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
    (run / 'identities.json').write_text(json.dumps(identities, indent=2) + '\n')

    def guest(mode, guest_image=image):
        fs = build / 'rootfs'
        if fs.exists():
            shutil.rmtree(fs)
        for directory in ('bin', 'dev', 'proc', 'sys'):
            (fs / directory).mkdir(parents=True, exist_ok=True)
        shutil.copy2('/bin/busybox', fs / 'bin/busybox')
        shutil.copy2(build / ('oracle' if mode == 'native' else 'runner'), fs / 'run')
        if mode != 'native':
            shutil.copy2(build / 'closure.o', fs / 'closure.o')
        init = fs / 'init'
        init.write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
echo U_WRITE_CPUS=$(/bin/busybox nproc)
/run
status=$?
if [ -f /verifier.log ]; then
  echo VERIFIER_BEGIN
  /bin/busybox gzip -c /verifier.log | /bin/busybox base64
  echo VERIFIER_END
fi
echo U_WRITE_RC=$status
while true; do /bin/busybox sleep 60; done
'''.replace('/run\n','/run --load-only\n' if mode=='admission' else '/run\n'))
        init.chmod(0o755)
        listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
        archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
            input=listing, cwd=fs, capture_output=True, check=True).stdout
        with (build / 'initramfs.gz').open('wb') as output:
            subprocess.run(['gzip', '-1'], input=archive, stdout=output, check=True)
        argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host',
            '-smp', '4', '-m', args.guest_memory, '-kernel', guest_image, '-initrd',
            build / 'initramfs.gz', '-append',
            'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
            '-nographic', '-no-reboot']))
        commands.append({'label': mode + '-kvm', 'argv': argv})
        (run / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        path = run / (mode + '-kvm.log')
        with path.open('w') as log:
            process = subprocess.Popen(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 180
            try:
                while process.poll() is None and time.monotonic() < deadline:
                    if 'U_WRITE_RC=' in path.read_text():
                        break
                    time.sleep(0.2)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
        text = path.read_text()
        if 'VERIFIER_BEGIN' in text:
            encoded = text.split('VERIFIER_BEGIN', 1)[1].split('VERIFIER_END', 1)[0]
            (run / ('canonical-stock-verifier.log' if mode=='admission' else 'stock-verifier.log')).write_bytes(gzip.decompress(base64.b64decode(encoded)))
        if 'U_WRITE_CPUS=4' not in text or 'U_WRITE_RC=0' not in text:
            raise RuntimeError(f'{mode} guest did not complete successfully; raw failure in {path}')
        if mode!='native':
            bodies=[line.strip().split('=',1)[1] for line in text.splitlines()
                    if line.startswith('WRITE_BODY name=')]
            if set(bodies)!=set(function_names) or len(bodies)!=len(function_names):
                raise RuntimeError(f'{mode} loaded BTF membership differs from final module: {bodies}')
            body_symbols={function_names[name] for name in bodies}
            checked_inlines={row['inlined_source'] for row in inlined
                if row['containing_function'] in body_symbols and int(row['instructions'])>0}
            if not set(functions)<=body_symbols|checked_inlines:
                raise RuntimeError(f'{mode} program omitted source BTF function records: {bodies}')
            (run/('canonical-verified-bodies.json' if mode=='admission' else 'verified-bodies.json')).write_text(
                json.dumps({'write_closure_driver':bodies,'source_symbols':sorted(body_symbols),
                            'inlined_source':sorted(checked_inlines)},indent=2)+'\n')
        return [line.strip() for line in text.splitlines() if line.startswith('CASE ')]

    native = guest('native')
    bpf = guest('bpf')
    if len(native) != 1024 or bpf != native:
        raise RuntimeError('source closure differential mismatch or missing cases')
    if args.admission_image:
        guest('admission',args.admission_image.resolve())
    summary = {'functions': list(functions), 'pilot': args.pilot, 'compiled': len(functions),
        'admitted': len(functions), 'running': len(functions), 'cases': 1024, 'differences': 0,
        'external_source_implementations': 0,
        'source_scalar_fields': len([r for r in writes if r['type'] not in ('bytes','symbolic-bytes','borrowed-bytes','stack') and r['pointer_clear']=='0' and r['pointer_argument']=='-1']),
        'source_pointer_clears': len([r for r in writes if r['pointer_clear']=='1']),
        'source_pointer_arguments': len([r for r in writes if r['pointer_argument']!='-1']),
        'source_write_records': len(writes),
        'scope': ('private self-pointer construction; lock acquisition/shared publication/ownership unproven' if queueinit else
            'private source descriptor copy/clear; ownership/shared publication/destruction unproven' if clone else
            'private pointer-argument borrowing; ownership/shared publication/destruction unproven' if borrows else
            'private initialization/borrow clearing; ownership/publication/destruction unproven' if nullwrites else
            'private counter protocol only; ownership/destruction/concurrency unproven' if counters else
            'private source-layout fixtures in caller context; shared-object authority unproven')}
    if queueinit:
        summary['source_numeric_zero_storage']=sum('<zero-storage>' in r['field'] for r in writes)
        summary['source_scalar_fields']-=summary['source_numeric_zero_storage']
        summary['source_pointer_projections']=sum(r.get('pointer_offset','-1')!='-1' for r in writes)
        summary['inlined_source_functions']=sorted({r['inlined_source'] for r in inlined}&set(functions))
    if bitmaps:
        summary['source_symbolic_buffer_writes']=sum(r['type']=='symbolic-bytes' for r in writes)
        summary['scope']='private integer-buffer loops and tail writes; shared authority and arbitrary sizes unproven'
    if timespecarith:
        summary['scope']='private normalized/saturating by-value arithmetic and aggregate results; shared authority/context unproven'
    if population:
        summary['scope']='private unreserved chunk accounting, isolated and ordinary branches; allocation/page population/shared synchronization unproven'
    if maskedwrites:
        summary['source_bitfield_writes']=len(bit_writes)
        summary['scope']='private masked bitfield and scalar record updates, with aliased byte input; shared authority/synchronization unproven'
    if keyerasure:
        summary['scope']='private key rotation and output/state writes, including state-alias output; RNG locking/entropy/ownership unproven'
    if kfifo:
        summary['scope']='private caller-owned buffer constructed and consumed by source exports; allocation/ownership transfer/concurrency unproved'
        summary['physical_backing_bytes']=args.kfifo_backing_bytes
        summary['source_borrowed_byte_writes']=sum(r['type']=='borrowed-bytes' for r in writes)
    if byte_reads:
        summary['scope']='private source byte copy and cursor writes; shared authority/ownership/arbitrary extents unproven'
    if args.admission_image:
        summary['canonical_admission_image']=str(args.admission_image.resolve())
    (run / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)
    shutil.rmtree(build / 'rootfs')
    (build / 'initramfs.gz').unlink()


if __name__ == '__main__':
    main()
