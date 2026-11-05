"""Reproduce the focused PLT continuation using committed sources.

Inputs contain build artifacts and JSON data. Source and job logic live here
and in the existing AOT builder and kernel-rule KVM function check.
"""
import argparse
import csv
import gzip
import statistics
import struct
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


def prepare_controller(args):
    recipe = json.loads((args.inputs.parent/'timing/controller-command.json').read_text())
    recipe[recipe.index('-o')+1] = str(args.inputs/'controller')
    # Use the current kernel UAPI, including any concurrent relaxed rule ABI.
    command(recipe, args.output/'controller-build.log')


def prepare(args):
    prepare_controller(args)
    work = args.inputs.parent/'build'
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


def prepare_version(args):
    from runtime.link.pipeline import emit
    library = next(value for value in json.loads(
        (args.inputs.parent/'timing/controller-command.json').read_text()) if value.endswith('/libbpf.a'))
    header_tool = args.inputs/'btf-header'
    command(['clang-18', '-O2', '-I'+str(ROOT/'kernel/tools/lib'),
        str(ROOT/'tools/componentizer/btf/btf_header.c'), library, '-lelf', '-lz', '-lzstd',
        '-o', str(header_tool)], args.output/'header-tool.log')
    with (args.inputs/'native_types.h').open('w') as out, (args.output/'header.log').open('w') as err:
        subprocess.run([str(header_tool), str(args.inputs/'aot.vmlinux'), 'ovl_fsync'],
                       cwd=ROOT, stdout=out, stderr=err, check=True)
    ir, load, obj = (args.inputs/name for name in ('ovl-fsync.bc', 'ovl-fsync-load.bc', 'ovl-fsync.o'))
    command(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-I'+str(args.inputs),
        '-c', str(ROOT/'runtime/tests/image_canary_version.c'), '-o', str(ir)], args.output/'version-ir.log')
    command([str(args.function_inputs/'census-unit'), str(ir), 'ovl_fsync', str(load)],
            args.output/'version-load.log')
    emit(args.inputs, load, obj, codegen=str(args.function_inputs/'bpf-codegen'))
    if args.paired_inputs:
        for name in ('controller', 'ovl-fsync.o'):
            shutil.copyfile(args.inputs/name, args.paired_inputs/name)


def prepare_dispatch(args):
    # Reuse the admitted same-body controls from the accepted dispatch protocol.
    for value in range(18, 33):
        name = 'body-'+str(value)+'.o'
        for destination in [args.inputs]+([args.paired_inputs] if args.paired_inputs else []):
            shutil.copyfile(args.inputs.parent/'dispatch/plt'/name, destination/name)


def prepare_composites(args):
    from runtime.link.pipeline import emit
    ir, load, obj = (args.inputs/name for name in ('body-other.bc','body-other-load.bc','body-other.o'))
    command(['clang-18','-target','bpf','-O2','-g','-emit-llvm',
        '-DL6_PLT_SYMBOL=l6_plt_unrelated','-DL6_PLT_BIAS=294','-c',
        str(ROOT/'runtime/tests/kernel_rule_plt_versions.bpf.c'),'-o',str(ir)],args.output/'other-ir.log')
    command([str(args.function_inputs/'census-unit'),str(ir),'l6_plt_unrelated',str(load)],
            args.output/'other-load.log')
    emit(args.inputs,load,obj,codegen=str(args.function_inputs/'bpf-codegen'))
    if args.paired_inputs:
        shutil.copyfile(obj,args.paired_inputs/obj.name)


def boots(args):
    record_file = args.output/"boots.json"
    records = json.loads(record_file.read_text()) if record_file.exists() else []
    for boot in range(1, args.boots+1):
        routes = [('candidate', args.inputs)]
        if args.paired_inputs:
            routes.append(('baseline', args.paired_inputs))
            if boot % 2:
                routes.reverse()
        for route, inputs in routes:
            if any(record["boot"] == boot and record["route"] == route and record["rc"] == 0 for record in records):
                print(args.case.upper(), "already completed", boot, route, flush=True)
                continue
            wait_for_guest_memory('PLT '+args.case+' KVM', minimum=12)
            out = args.output/'boots'/(str(boot)+'-'+route if args.paired_inputs else str(boot))
            out.mkdir(parents=True, exist_ok=True)
            scratch = args.scratch/(args.case+'-kvm')
            env = dict(os.environ, EBPFOS_KERNEL_RULE_INPUTS=str(inputs))
            test = 'runtime/tests/test_kernel_rule_kvm.py::test_task_entry_versions'
            if args.case == 'workers':
                env['EBPFOS_PLT_WORKERS'] = '1'
            elif args.case == 'tracing':
                env['EBPFOS_PLT_TRACING'] = '1'
            elif args.case == 'composites':
                env['EBPFOS_PLT_COMPOSITES'] = '1'
                if route == 'baseline':env['EBPFOS_PLT_DATA_BASELINE'] = '1'
                else:env.pop('EBPFOS_PLT_DATA_BASELINE',None)
            elif args.case == 'dispatch':
                env['EBPFOS_PLT_ROUTE'] = 'plt'
                test = 'runtime/tests/test_kernel_rule_kvm.py::test_task_entry_dispatch_cost'
            else:
                env.update(EBPFOS_AOTDEMO_INPUTS=str(args.function_inputs),
                    EBPFOS_PLT_REQUEST_INPUTS=str(inputs), EBPFOS_AOTDEMO_BTF=str(inputs/'aot.vmlinux'))
                if route == 'baseline':
                    env['EBPFOS_PLT_REQUEST_BASELINE'] = '1'
                else:
                    env.pop('EBPFOS_PLT_REQUEST_BASELINE', None)
                test = 'runtime/tests/test_image_canary_kvm.py::test_per_scope_versions_on_aot_image'
            (out/'host-boot-id').write_text(Path('/proc/sys/kernel/random/boot_id').read_text())
            start = time.time()
            argv = [sys.executable, '-m', 'pytest', '--guest',
                '--kernel-image='+str(inputs/'aot.bzImage'), '--guest-results='+str(out),
                '--basetemp='+str(scratch), '-q', test]
            try:
                command(argv, out/'pytest.log', env)
                records.append(dict(boot=boot, route=route, rc=0, seconds=time.time()-start))
            finally:
                (args.output/'boots.json').write_text(json.dumps(records, indent=2)+chr(10))
                if scratch.exists():
                    shutil.rmtree(scratch)
            print(args.case.upper(), records[-1], flush=True)


def disassemble_capture(args, path):
    captured = gzip.decompress(path.read_bytes())
    entry,base,token,error = struct.unpack_from('<QQIi',captured)
    binary = args.scratch/'disassembly'/(path.parent.parent.name+'-'+path.name.removesuffix('.gz'))
    binary.parent.mkdir(parents=True,exist_ok=True);binary.write_bytes(captured[40:552])
    log = path.with_name(path.name.replace('.bin.gz','.disassembly.txt'))
    command(['objdump','-D','-b','binary','-m','i386:x86-64','--insn-width=16',
             '--adjust-vma='+str(base),str(binary)],log)
    code = {};end = base
    for line in log.read_text().splitlines():
        parts = line.split(chr(9))
        if len(parts)<3:continue
        address = int(parts[0].strip().rstrip(':'),16)
        raw = bytes.fromhex(parts[1]);operation = parts[2].strip().split(None,1)
        mnemonic = operation[0];operands = operation[1] if len(operation)>1 else ''
        if mnemonic == 'int3':end = address;break
        code[address] = (mnemonic,operands,address+len(raw));end = address+len(raw)
    binary.unlink()
    return captured,base,token,code,end


def inspect_stubs(args):
    """Count task paths from captured bytes decoded by the system objdump."""
    output = args.output.resolve();cohort = str(output.relative_to(ROOT))
    table = Path(__file__).with_name('stubs.csv')
    with table.open(newline='') as stream:
        reader = csv.DictReader(stream);fields = reader.fieldnames
        rows = [row for row in reader if not row['pair'].startswith(cohort+'/')]
    for path in sorted((output/'boots').glob('*/*/code-v*-*.bin.gz')):
        mode = path.name.split('-',2)[2].split('.')[0]
        if mode not in ('unselected','selected_first','selected_last'):continue
        versions = int(path.name.split('-')[1][1:])
        captured,base,token,code,end = disassemble_capture(args,path)
        pc = base;count = indirect = 0;zero = True;carry = False
        while pc in code:
            mnemonic,operands,next_pc = code[pc];count += 1
            if mnemonic.startswith('cmp'):
                immediate = int(operands.split(',')[0].lstrip('$'),0)
                zero = token == immediate;carry = token < immediate
            elif mnemonic.startswith('test'):
                # Ordinary task context has no interrupt or PF_KTHREAD bits.
                zero = True;carry = False
            if mnemonic.startswith(('j','call')):
                indirect += '*' in operands
                take = mnemonic == 'jmp' or (mnemonic in ('je','jz') and zero) or (mnemonic in ('jne','jnz') and not zero) or (mnemonic == 'jbe' and (carry or zero))
                if take:next_pc = int(operands.split()[0],16)
            pc = next_pc
        rows.append(dict(pair=str(path.parent.parent.relative_to(ROOT)),versions=versions,mode=mode,
            token=token,case_position=0 if mode=='unselected' else 1 if mode=='selected_first' else versions-1,
            live_cases=versions-1,emitted_bytes=end-base,added_path_instructions=count,
            added_indirect_branches=indirect))
    with table.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,lineterminator=chr(10))
        writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(cohort=cohort,rows=sum(row['pair'].startswith(cohort+'/') for row in rows)),indent=2))


def write_results(cohort, additions):
    master = Path(__file__).with_name('results.csv')
    with master.open(newline='') as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        rows = [row for row in reader if 'cohort='+cohort not in row['notes']]
    with master.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator=chr(10))
        writer.writeheader();writer.writerows(rows+additions)


def collect_dispatch(args):
    output = args.output.resolve();cohort = str(output.relative_to(ROOT))
    groups = {};samples = unavailable = multiplexed = 0
    for path in sorted((output/'boots').glob('*/*/cost.csv.gz')):
        route = args.reference_label if '-baseline' in str(path.parent.parent) else args.candidate_label
        boot = {}
        with gzip.open(path, 'rt') as stream:
            for row in csv.DictReader(stream):
                samples += 1;unavailable += int(row['perf_error']) != 0
                multiplexed += row['enabled'] != row['running']
                for source, metric in [('nanoseconds','ns_per_call'),
                                       ('retired_instructions','instructions_per_call')]:
                    key = (row['case'],row['mode'],int(row['versions']),metric)
                    value = None if source == 'retired_instructions' and int(row['perf_error']) else int(row[source])/int(row['iterations'])
                    boot.setdefault(key,[]).append(value)
        medians = {key: None if None in values else statistics.median(values)
                   for key,values in boot.items()}
        for key,value in medians.items():
            groups.setdefault((route,*key),[]).append(value)
        for case in ('source_function','unrelated_function'):
            for mode in ('unselected','selected_first','selected_last'):
                control = ('direct_first' if mode == 'selected_first' else 'direct_last') if case == 'source_function' and mode != 'unselected' else 'native'
                for versions in (2,4,16):
                    for metric in ('ns_per_call','instructions_per_call'):
                        selected = (case,mode,versions,metric);direct = (case,control,versions,metric)
                        if selected not in medians or direct not in medians:continue
                        value = None if medians[selected] is None or medians[direct] is None else medians[selected]-medians[direct]
                        groups.setdefault((route,case,mode,versions,'overhead_'+metric),[]).append(value)
    rows = [];summary = []
    for (route,case,mode,versions,metric),values in sorted(groups.items()):
        measured = None not in values
        row = dict(kind='continuation_dispatch',route=route,condition='v'+str(versions)+'/'+case+'/'+mode,
            metric=metric,unit='instructions/call' if 'instructions' in metric else 'ns/call',
            samples=len(values),iterations=1000000,value=statistics.median(values) if measured else '',
            minimum=min(values) if measured else '',maximum=max(values) if measured else '',
            status='measured' if measured else 'not measured',raw=cohort+'/boots',
            notes='Median of eight trials within each boot, then median/range of boot medians. Overheads subtract same-boot same-body direct controls, or native for unselected/unrelated. Shared host. cohort='+cohort)
        rows.append(row)
        if case == 'source_function' and metric.startswith('overhead_'):
            summary.append({key:row[key] for key in ('route','condition','metric','value','minimum','maximum')})
    write_results(cohort, rows)
    print(json.dumps(dict(cohort=cohort,samples=samples,pmu_unavailable=unavailable,
                          multiplexed=multiplexed,overheads=summary),indent=2))


def collect_composites(args):
    output = args.output.resolve();cohort = str(output.relative_to(ROOT))
    groups = {};totals = dict(strict_calls=0,load_calls=0,wrong=0,boots=0)
    def add(route,condition,metric,unit,value):
        groups.setdefault((route,condition,metric,unit),[]).append(value)
    for folder in sorted((output/'boots').glob('*/task-entries')):
        route = args.reference_label if '-baseline' in folder.parent.name else args.candidate_label
        totals['boots'] += 1
        with gzip.open(folder/'composites.csv.gz','rt') as stream:events=list(csv.DictReader(stream))
        for operation in sorted({row['operation'] for row in events}):
            rows = [row for row in events if row['operation']==operation]
            add(route,operation,'roundtrip_ns','ns',statistics.median(int(row['nanoseconds']) for row in rows))
            add(route,operation,'ns_per_update','ns/update',statistics.median(int(row['nanoseconds'])/int(row['updates']) for row in rows))
            for which in ('first','second'):
                add(route,operation,which+'_anchor_reuse_fraction','fraction',statistics.mean(int(row[which+'_reused']) for row in rows))
        with gzip.open(folder/'composite-threads.csv.gz','rt') as stream:threads=list(csv.DictReader(stream))
        totals['strict_calls'] += sum(int(row['strict_pairs'])*2 for row in threads)
        totals['load_calls'] += sum(int(row['load_pairs'])*2 for row in threads)
        totals['wrong'] += sum(int(row['wrong']) for row in threads)
        add(route,'threads','wrong_returns','calls',sum(int(row['wrong']) for row in threads))
        add(route,'scope_ids','maximum_observed_id','id',max([int(row['token']) for row in events]+[int(row['token']) for row in threads]))
        for which in (0,1):
            original = disassemble_capture(args,folder/('composite-initial-'+str(which)+'.bin.gz'))
            for phase in ('initial','bound','after-stress','new-body','restored'):
                decoded = original if phase=='initial' else disassemble_capture(args,folder/('composite-'+phase+'-'+str(which)+'.bin.gz'))
                blob,base,token,code,end = decoded
                condition=phase+'/function'+str(which)
                add(route,condition,'captured_code_bytes','bytes',end-base)
                add(route,condition,'same_stub_address','bool',int(base==original[1]))
                add(route,condition,'same_captured_code','bool',int(blob[40:40+end-base]==original[0][40:40+original[4]-original[1]]))
                add(route,condition,'indirect_branches','instructions',sum(m.startswith(('j','call')) and '*' in o for m,o,_ in code.values()))
    rows=[]
    for (route,condition,metric,unit),values in sorted(groups.items()):
        rows.append(dict(kind='continuation_composite',route=route,condition=condition,metric=metric,unit=unit,
            samples=len(values),iterations=128 if condition in ('select_composite','rollback_composite') else 1,
            value=statistics.median(values),minimum=min(values),maximum=max(values),status='measured',
            raw=cohort+'/boots',notes='Per-boot medians then median/range across boots. API rounds include lazy user-return binding; phase update counts differ. Anchor reuse alone is not a code-generation counter. Whole-code comparisons use captured extent. cohort='+cohort))
    write_results(cohort,rows)
    print(json.dumps(dict(cohort=cohort,totals=totals),indent=2))


def collect_tracing(args):
    output=args.output.resolve();cohort=str(output.relative_to(ROOT));groups={}
    def add(condition,metric,value):groups.setdefault((condition,metric),[]).append(value)
    for folder in sorted((output/'boots').glob('*/task-entries')):
        def read(name):return gzip.decompress((folder/(name+'.gz')).read_bytes()).decode()
        for phase in ('native','stubbed'):
            add(phase,'ftrace_events',sum('l6_plt_target <-' in line for line in read('ftrace-'+phase+'.txt').splitlines()))
            profile=next(line.split() for line in read('kprobe-'+phase+'-profile.txt').splitlines() if 'plt_poc' in line)
            add(phase,'kprobe_hits',int(profile[1]));add(phase,'kprobe_missed',int(profile[2]))
            status=list(csv.DictReader(read('kprobe-'+phase+'-status.csv').splitlines()))
            for operation,metric in [('kprobe_events','kprobe_registration_errno'),('events/kprobes/plt_poc/enable','kprobe_enable_errno')]:
                add(phase,metric,int(next(row for row in status if row['operation']==operation)['errno']))
        add('guest','ftrace_bugs',read('dmesg').count('[ ftrace bug ]'))
    rows=[]
    for (condition,metric),values in sorted(groups.items()):
        expected=100 if metric in ('ftrace_events','kprobe_hits') else 0
        rows.append(dict(kind='continuation_tracing',route='plt_data',condition=condition,metric=metric,unit='events' if 'events' in metric or 'hits' in metric else 'count',
            samples=len(values),iterations=100,value=statistics.median(values),minimum=min(values),maximum=max(values),
            status='pass' if all(value==expected for value in values) else 'miss',raw=cohort+'/boots',
            notes='Native positive control and unselected calls through a stub kept live by a selected child. Probes use the native entry symbol. Report arming failure and ftrace bug; no production coexistence fix. cohort='+cohort))
    write_results(cohort,rows);print(json.dumps(rows,indent=2))


def collect(args):
    """Extract the paired protocol's measured values, preserving older cohorts."""
    if args.case == 'tracing':
        return collect_tracing(args)
    if args.case == 'dispatch':
        return collect_dispatch(args)
    if args.case == 'composites':
        return collect_composites(args)
    output = args.output.resolve()
    cohort = str(output.relative_to(ROOT))
    worker = args.case == 'workers'
    filename = 'workers.csv.gz' if worker else 'requests.csv.gz'
    groups = {}
    totals = dict(iterations=0, native=0, selected=0, wrong=0)
    for path in sorted((output/'boots').glob('*/*/'+filename)):
        route = 'plt_before_request_capture' if '-baseline' in str(path.parent.parent) else 'plt_request_capture'
        with gzip.open(path, 'rt') as stream:
            for row in csv.DictReader(stream):
                condition = row['phase']+'/'+row['case'] if worker else row['case']
                groups.setdefault((route, condition), []).append((path, row))
                totals['iterations'] += int(row['calls' if worker else 'iterations'])
                totals['native'] += int(row['native_calls' if worker else 'native_returns'])
                totals['selected'] += int(row['selected_calls' if worker else 'selected_returns'])
                totals['wrong'] += int(row['other_calls' if worker else 'wrong'])
    rows = []
    notes = ('Absolute instrumented callback-loop costs; different native/BPF bodies. '
             if worker else 'Batch64 real FSYNC requests; different native/BPF bodies. ')
    notes += 'Whole-guest kernel PMU; shared host; not isolated dispatch overhead. cohort='+cohort
    metrics = [('nanoseconds', 'ns_per_call', 'ns/call'),
               ('retired_instructions', 'instructions_per_call', 'instructions/call'),
               ('native_calls' if worker else 'native_returns', 'native_returns', 'calls'),
               ('selected_calls' if worker else 'selected_returns', 'selected_returns', 'calls'),
               ('other_calls' if worker else 'wrong', 'unexpected_returns', 'calls')]
    if worker:
        metrics.append(('wrong', 'default_expectation_mismatches', 'calls'))
        notes += ' The wrong column counts legacy default-expectation mismatches, separately from out-of-set returns.'
    if worker:
        metrics.append(('wrong', 'default_expectation_mismatches', 'calls'))
        notes += ' The wrong column counts legacy default-expectation mismatches, separately from out-of-set returns.'
    for (route, condition), data in sorted(groups.items()):
        iterations = int(data[0][1]['calls' if worker else 'iterations'])
        for source, metric, unit in metrics:
            measured = source != 'retired_instructions' or all(int(row['perf_error']) == 0 for _, row in data)
            values = [int(row[source])/(iterations if unit.endswith('/call') else 1) for _, row in data]
            rows.append(dict(kind='continuation_request_worker' if worker else 'continuation_request',
                route=route, condition=condition, metric=metric, unit=unit, samples=len(data),
                iterations=iterations, value=statistics.median(values) if measured else '',
                minimum=min(values) if measured else '', maximum=max(values) if measured else '',
                status=('pass' if max(values) == 0 else 'miss') if metric == 'unexpected_returns' else ('measured' if measured else 'not measured'),
                raw=cohort+'/boots', notes=notes))
    write_results(cohort, rows)
    print(json.dumps(dict(cohort=cohort, cells=sum(len(v) for v in groups.values()),
                          groups=len(groups), totals=totals), indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step', choices=('build', 'prepare_controller', 'prepare', 'prepare_version', 'prepare_dispatch', 'prepare_composites', 'boots', 'collect', 'inspect_stubs'))
    parser.add_argument('--inputs', type=Path, default=Path('/workspaces/plt-inputs/continuation'))
    parser.add_argument('--aot-inputs', type=Path, default=Path('/workspaces/AOTDEMO-inputs'))
    parser.add_argument('--output', type=Path, default=ROOT/'results/plt-poc-2026-11-04/workers-current')
    parser.add_argument('--scratch', type=Path, default=Path('/var/tmp/plt-poc'))
    parser.add_argument('--pahole', type=Path, default=Path('/workspaces/IMAGE-inputs/pahole'))
    parser.add_argument('--case', choices=('workers', 'requests', 'dispatch', 'composites', 'tracing'), default='workers')
    parser.add_argument('--paired-inputs', type=Path)
    parser.add_argument('--function-inputs', type=Path, default=Path('/workspaces/plt-inputs/function-inputs'))
    parser.add_argument('--boots', type=int, default=5)
    parser.add_argument('--reference-label', default='plt_linear')
    parser.add_argument('--candidate-label', default='plt_balanced')
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    args.inputs.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    globals()[args.step](args)


if __name__ == '__main__':
    main()
