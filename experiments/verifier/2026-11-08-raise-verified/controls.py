"""Normal-load verifier precision controls, using the AOT loader."""
import argparse
import csv
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from tools.aot.export import export_units, collect_verification, csv_rows


def report_csv_controls(saved, output, batch):
    """Reproduce saved verdict rows without loading or inspecting an image."""
    import io
    from tools.aot.census_export import summarize_verification

    rows = [dict(row, batch=row.get('batch', batch)) for row in json.loads(saved.read_text())]
    rows.sort(key=lambda row: (row['batch'], row['object'], row['program']))
    fields = [key for key in rows[0] if key != 'diagnostic'] if rows else [
        'object', 'program', 'function', 'status', 'bodies']
    # Keep an independent reference for the original CSV byte contract.
    expected = io.StringIO(newline='')
    writer = csv.DictWriter(expected, fields, lineterminator='\n', extrasaction='ignore')
    writer.writeheader();writer.writerows(rows)
    output.mkdir(parents=True, exist_ok=True)
    summarize_verification(output, rows)
    if (output/'entries.csv').read_bytes() != expected.getvalue().encode():
        raise AssertionError('retained verdict CSV differs from its original row serialization')
    result = dict(input=str(saved), batch=batch, rows=len(rows), csv_bytes_equal=True,
                  new_loads=0, new_compiler_calls=0)
    (output/'csv-control.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result), flush=True)


def instruction_preservation(tree, output):
    """Compare native-frame and ordinary instruction readback in the real verifier."""
    import gzip
    from tools.kvm_guest import guest

    output.mkdir(parents=True, exist_ok=True)
    guest(output/'staging', output, tree/'inputs/native.bzImage',
          {'trusted-load': tree/'inputs/workloads/trusted-load'},
          '/trusted-load --instruction-preservation-only > /output/controller.stdout '
          '2> /output/controller.stderr\necho $? > /output/controller.rc\n',
          'run', memory_mib=2048, timeout_seconds=90, retire_staging=True)
    rc = gzip.decompress((output/'run/controller.rc.gz').read_bytes()).strip()
    rows = list(csv_rows(output/'run/trusted-load.csv.gz'))
    print(gzip.decompress((output/'run/controller.stdout.gz').read_bytes()).decode(),
          end='', flush=True)
    if rc != b'0' or not rows or any(row['passed'] != '1' for row in rows):
        raise RuntimeError('instruction-preservation control failed; see '+str(output))


def irq_restore_diagnosis(tree, output, requested):
    """Retain the requested boot-failure disassembly without gating the boot."""
    from tools.aot.compare_bodies import functions, replacement_entries
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((tree/'inputs/export/bound-manifest.json').read_text())

    def inspect(label):
        image = tree/'inputs'/(label+'.vmlinux')
        names = functions(image)
        entries = replacement_entries(names, manifest if label == 'aot' else ())
        selected = sorted({symbol for name in requested
                           for symbol in [name, *entries.get(name, [])] if symbol in names})
        with (output/(label+'.txt')).open('w') as stream:
            if selected:
                subprocess.run(['llvm-objdump-18', '-d', '--disassemble-symbols='+','.join(selected),
                                str(image)], stdout=stream, stderr=subprocess.STDOUT, check=True)
        stat = image.stat()
        return label, dict(image=str(image), size=stat.st_size, mtime_ns=stat.st_mtime_ns,
                           requested=requested, symbols=selected)

    with ThreadPoolExecutor(max_workers=2) as workers:
        records = dict(workers.map(inspect, ('native', 'aot')))
    (output/'images.json').write_text(json.dumps(records, indent=2)+'\n')


def aot_lifetime(tree, output):
    """Read back native-record programs twice, then close every loaded owner."""
    import gzip
    output.mkdir(parents=True, exist_ok=True)
    def build(index):
        entry = 'aot_lifetime_control_'+str(index)
        ir, obj = output/f'owner-{index}.ll', output/f'owner-{index}.o'
        commands = [
            ['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE=2',
             '-Dkops_control='+entry, '-DKOPS_NAME="'+entry+'"', '-emit-llvm', '-S', '-c',
             str(Path(__file__).with_name('kops_preserving_controls.c')), '-o', str(ir)],
            [str(tree/'compiler/bpf-codegen'), '--source-invariants', str(ir), '-o', str(obj)]]
        for command in commands:
            subprocess.run(command, check=True)
        return obj, entry, commands
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as workers:
        owners = list(workers.map(build, range(8)))
    commands = [command for _, _, steps in owners for command in steps]
    (output/'build.json').write_text(json.dumps(commands, indent=2)+'\n')
    plan = output/'image.tsv'
    plan.write_text(''.join(f'{obj.name}\t{entry}\t{entry}\tauto\t-\n'
                            for obj, entry, _ in owners))
    files = {obj.name: obj for obj, _, _ in owners} | {'image.tsv': plan}
    options = SimpleNamespace(run=output/'raw', reload_plan=None,
        driver=tree/'inputs/exporter/image_export', kernel_image=tree/'inputs/native.bzImage',
        verify_only=False, private_prototypes=False, load_jobs=4, memory_mib=2048,
        cpus=4, timeout_seconds=180)
    options.run.mkdir()
    export_units(files, options)
    raw = options.run/'run'
    loads = list(csv_rows(raw/'objects/loads.csv.gz'))
    bodies = list(csv_rows(raw/'objects/objects.csv.gz'))
    receipt = dict(loads=len(loads), bodies=len(bodies),
                   export_rc=int(gzip.decompress((raw/'export.rc.gz').read_bytes())),
                   tiers=[row['tier'] for row in loads],
                   errors=[int(row['error']) for row in bodies])
    (output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    if (receipt['export_rc'] or len(loads) != 8 or len(bodies) != 8 or
            any(row['tier'] != 'verified' or int(row['load_error']) for row in loads) or
            any(int(row['error']) or not row['file'] for row in bodies)):
        raise AssertionError(receipt)
    for row in bodies:
        data = gzip.decompress((raw/'objects'/(row['file']+'.gz')).read_bytes())
        if data[:4] != b'\x7fELF' or len(data) != int(row['bytes']):
            raise AssertionError('incomplete AOT readback: '+row['file'])
    print('Native-record AOT readback and close: 8 independent owners passed', flush=True)


def assembly_group(tree, output, report, baseline, opcode, requires=None, reprepare=False, prepared=None,
                   memory_mib=2048, load_jobs=0, native_family=None, diagnostic=None, collect_only=False,
                   baseline_cohort=False, batch_size=512, load_cpu_seconds=60, timeout_seconds=1200,
                   error_class=None, retained_missing=False, collect_censuses=()):
    """Reverify a complete source-opcode family using retained prepared objects."""
    from tools.aot.prepare import pool_labels
    output.mkdir(parents=True, exist_ok=True)
    selected = set()
    opcodes=set(opcode.split(','))
    opcode_pattern=re.compile(opcode[3:]) if opcode.startswith('re:') else None
    required=set(requires.split(',')) if requires else set()
    before={row['function']:row for row in csv.DictReader((baseline/'entries.csv').open())}
    if error_class:
        selected={name for name,row in before.items() if row.get('first_error_class')==error_class}
    elif native_family:
        for page in sorted(report.glob('records*.csv')):
            for row in csv.DictReader(page.open()):
                if native_family in row['machine_mnemonics'].split('; '):
                    selected.add(row['function'])
    for page in (() if native_family or error_class else sorted(report.glob('definitions*.csv'))):
        for row in csv.DictReader(page.open()):
            present=set(row['mc_opcodes'].split('; ')) if row['mc_opcodes'] else set()
            complete=(all(opcode_pattern.fullmatch(item) for item in present)
                      if opcode_pattern else present<=opcodes)
            if (present and (opcodes=={'*'} or row['status']=='decoded' and complete) and
                (not required or present & required)):
                selected.add(row['function'])
    if baseline_cohort:
        selected.intersection_update(before)
    if diagnostic:
        selected={name for name in selected if before.get(name,{}).get('first_diagnostic')==diagnostic}
    if not selected:
        raise ValueError('source inventory has no complete '+opcode+' family')
    source = prepared or tree/'inputs/prepared/export'
    if reprepare:
        from tools.aot.census import ProviderLowering, prepare
        # Repackaging alone consumes retained lowered.bc and can miss the
        # compiler repair being tested. Refresh the whole selected class
        # through the same make writer already used for imported providers.
        rows = json.loads((tree/'units/compilation.json').read_text())
        ProviderLowering(tree/'units', os.cpu_count() or 1).require(
            str(row['id']) for row in rows if row['function'] in selected)
        prepare(tree/'units',tree/'inputs/native.o',tree/'inputs/prepared',
                tree/'compiler/census-unit',tree/'compiler/bpf-codegen',
                jobs=os.cpu_count() or 1,selection=selected,
                providers=tree/'inputs/prepared/source-providers.json',
                native_symbols=tree/'inputs/native-callable-symbols.txt',
                report_output=output/'plan')
        # Use the shared image-input finalizer for the new plan as well:
        # current target bindings and constant pools belong to this Native,
        # independently of which base produced the historical cohort.
        subprocess.run([sys.executable, '-m', 'tools.aot.prepare_image_inputs',
            '--inputs', str(output/'plan'), '--names-tool', str(tree/'compiler/constant-names'),
            '--bindings', str(tree/'raw/bindings.log'),
            '--codegen', str(tree/'compiler/bpf-codegen'), '--jobs', str(os.cpu_count() or 1),
            '--target-image', str(tree/'inputs/native.btf'),
            '--census-unit', str(tree/'compiler/census-unit'),
            '--koperation-ids', str(tree/'compiler/koperation-ids')], check=True)
        source=output/'plan/export'
    files = json.loads((source/'files.json').read_text())
    lines = [line for line in Path(files['image.tsv']).read_text().splitlines()
             if line.split('\t')[2] in selected]
    retained_sources=[]
    if retained_missing:
        # A historical cohort can contain retired Source roots. Reuse their
        # exact saved plans and inputs, never guess a renamed source symbol.
        selected.difference_update(line.split('\t')[2] for line in lines)
        lines=[]
        for label in json.loads((baseline/'batches.json').read_text()):
            folder=baseline/label
            original=json.loads((folder/'files.json').read_text())
            restored=[line for line in Path(original['image.tsv']).read_text().splitlines()
                      if line.split('\t')[2] in selected]
            for line in restored:
                for name in (line.split('\t')[0],line.split('\t')[4]):
                    if name!='-':
                        files[name]=original[name]
            if restored:
                lines.extend(restored)
                retained_sources.append((original,json.loads((folder/'pools.json').read_text())
                                         if (folder/'pools.json').is_file() else {}))
    unmapped=sorted(selected-{line.split('\t')[2] for line in lines})
    missing=[dict(function=name,before=before.get(name,{}).get('status','absent'),
                  after='unmapped',first_diagnostic='definition absent from current prepared manifest')
             for name in unmapped]
    with (output/'unmapped-definitions.csv').open('w') as stream:
        writer=csv.DictWriter(stream,['function','before','after','first_diagnostic'],lineterminator='\n')
        writer.writeheader();writer.writerows(missing)
    (output/'image.tsv').write_text(''.join(line+'\n' for line in lines))
    required_files={field for line in lines for field in (line.split('\t')[0],line.split('\t')[4])}
    required_files.add('field-authority.tsv')
    subset={name:path for name,path in files.items() if name in required_files}
    subset['image.tsv']=str(output/'image.tsv')
    (output/'files.json').write_text(json.dumps(subset, indent=2)+'\n')
    pool_source=source/'pools.json' if reprepare or prepared else tree/'inputs/prepared/pools.json'
    pools = pool_labels(subset, json.loads(pool_source.read_text()), source_files=files)
    for original,original_pools in retained_sources:
        pools.update(pool_labels(subset,original_pools,source_files=original))
    (output/'pools.json').write_text(json.dumps(pools)+'\n')
    (output/'cohort.json').write_text(json.dumps(dict(opcode=opcode, requires=requires, source=str(report),
        native_family=native_family,diagnostic=diagnostic,baseline_cohort=baseline_cohort,
        batch_size=batch_size,memory_mib=memory_mib,load_jobs=load_jobs,
        load_cpu_seconds=load_cpu_seconds,timeout_seconds=timeout_seconds,
        selection_error_class=error_class,unmapped_definitions=len(unmapped),
        retained_missing=retained_missing,
        selected_definitions=len(selected), prepared_entries=len(lines)), indent=2)+'\n')
    if collect_censuses:
        # Recovery replaces only the same definition's previous incomplete
        # row. Every other completed verdict stays in the joined cohort.
        from tools.aot.census_export import summarize_verification
        verification=output/'verification';verification.mkdir(exist_ok=True)
        collected={}
        for census in collect_censuses:
            for row in json.loads((census/'diagnostics.json').read_text()):
                if row['function'] in selected:
                    collected[row['function']]=row
        summarize_verification(verification,list(collected.values()))
        missing=[dict(function=name,before=before.get(name,{}).get('status','absent'),
                      after='unmapped',first_diagnostic='definition absent from collected census rows')
                 for name in sorted(selected-collected.keys())]
        with (output/'unmapped-definitions.csv').open('w') as stream:
            writer=csv.DictWriter(stream,['function','before','after','first_diagnostic'],lineterminator='\n')
            writer.writeheader();writer.writerows(missing)
        cohort=json.loads((output/'cohort.json').read_text())
        cohort.update(current_manifest_unmapped_definitions=len(unmapped),
                      unmapped_definitions=len(missing),observed_definitions=len(collected),
                      collected_censuses=[str(path) for path in collect_censuses])
        (output/'cohort.json').write_text(json.dumps(cohort,indent=2)+'\n')
    elif collect_only:
        # Read both retained single-guest runs and current batched runs.
        # Collection alone never starts a guest or borrows a new verdict.
        from tools.aot.census_export import summarize_verification
        verification=output/'verification'
        batches=verification/'batches.json'
        labels=json.loads(batches.read_text()) if batches.is_file() else ['batch-000']
        rows=[dict(row,batch=label) for label in labels for row in
              json.loads((verification/label/'objects/verifications.json').read_text())]
        # The comparison below is scoped to selected definitions. Supplying
        # the full previous census here calls every unselected verified root
        # a regression, although it was never part of this focused load.
        from tools.aot.outputs import set_aside
        set_aside(verification/'receipt.json')
        summarize_verification(verification,rows)
    else:
        subprocess.run([sys.executable,'-m','tools.aot.census_export','--verify-only',
        '--files',str(output/'files.json'),'--constant-pools',str(output/'pools.json'),
        '--driver',str(tree/'inputs/exporter/image_export'),
        '--kernel-image',str(tree/'inputs/native.bzImage'),
        '--run',str(output/'verification/guests'),'--output',str(output/'verification'),
        '--native',str(tree/'inputs/native.o'),'--objtool',str(tree/'build/tools/objtool/objtool'),
        '--config',str(tree/'kernel.config'),'--source-config',str(tree/'kernel.config'),
        '--jobs','0','--memory-mib',str(memory_mib),
        '--load-jobs',str(load_jobs),'--batch-size',str(batch_size),
        '--load-cpu-seconds',str(load_cpu_seconds),'--timeout-seconds',str(timeout_seconds)],check=True)
    after=list(csv.DictReader((output/'verification/entries.csv').open()))
    with (output/'comparison.csv').open('w') as stream:
        writer=csv.DictWriter(stream,['function','before','after','first_diagnostic'],lineterminator='\n');writer.writeheader()
        writer.writerows(dict(function=row['function'],before=before.get(row['function'],{}).get('status','absent'),
                              after=row['status'],first_diagnostic=row['first_diagnostic']) for row in after)
        writer.writerows(missing)
    print('Focused '+(native_family or opcode)+' admissions:',sum(row['status']=='verified' for row in after),'/',len(after),flush=True)


def literal_group(tree, output, censuses):
    """Reprepare the complete observed missing-kernel-object binding class."""
    from tools.aot.census import prepare
    output.mkdir(parents=True, exist_ok=True)
    baseline = {}
    cohorts = []
    selected = set()
    for census in censuses:
        cohort = {}
        for row in csv.DictReader((census/'entries.csv').open()):
            if row['first_diagnostic'].startswith('ldimm64 failed to find the address for kernel symbol '):
                selected.add(row['function'])
                baseline.setdefault(row['function'], row)
                cohort[row['function']] = row
        cohorts.append((census, cohort))
    rows = [row for row in json.loads((tree/'units/compilation.json').read_text())
            if row['function'] in selected]
    subprocess.run(['make','-f','tools/aot/units.mk','T='+str(tree),'-j'+str(os.cpu_count() or 1),
                    *[str(tree/'units'/row['id']/'result.json') for row in rows]],check=True)
    plan = output/'plan'
    preparation = prepare(tree/'units',tree/'inputs/native.o',tree/'inputs/prepared',
            tree/'compiler/census-unit',tree/'compiler/bpf-codegen',jobs=os.cpu_count() or 1,
            selection=selected,providers=tree/'inputs/prepared/source-providers.json',
            native_symbols=tree/'inputs/native-callable-symbols.txt',report_output=plan)
    subprocess.run([sys.executable,'-m','tools.aot.census_export','--verify-only',
        '--files',str(plan/'export/files.json'),'--constant-pools',str(plan/'export/pools.json'),
        '--driver',str(tree/'inputs/exporter/image_export'),
        '--kernel-image',str(tree/'inputs/native.bzImage'),
        '--run',str(output/'verification/guests'),'--output',str(output/'verification'),
        '--native',str(tree/'inputs/native.o'),'--objtool',str(tree/'build/tools/objtool/objtool'),
        '--config',str(tree/'kernel.config'),'--source-config',str(tree/'kernel.config'),
        '--jobs',str(os.cpu_count() or 1),'--memory-mib','4096','--batch-size','512'],check=True)
    after=list(csv.DictReader((output/'verification/entries.csv').open()))
    outcomes = {row['function']: dict(status=row['status'], first_diagnostic=row.get('error',''))
                for row in preparation}
    outcomes.update({row['function']: row for row in after})
    fields = ['function','before','after','first_diagnostic']
    def comparison(before):
        return [dict(function=name,before=row['status'],after=outcomes[name]['status'],
                     first_diagnostic=outcomes[name]['first_diagnostic'])
                for name,row in sorted(before.items())]
    with (output/'comparison.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fields,lineterminator='\n')
        writer.writeheader()
        writer.writerows(comparison(baseline))
    reports = []
    for index,(census,before) in enumerate(cohorts):
        rows = comparison(before)
        destination = output/('comparison-cohort-'+str(index)+'.csv')
        with destination.open('w') as stream:
            writer=csv.DictWriter(stream,fields,lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        statuses = Counter(row['after'] for row in rows)
        reports.append(dict(census=str(census),comparison=str(destination),
                            selected_definitions=len(rows),statuses=dict(statuses)))
        print('Missing-kernel-object binding cohort:',census,dict(statuses),flush=True)
    (output/'cohort.json').write_text(json.dumps(dict(selected_definitions=len(selected),
        prepared_entries=len(after),cohorts=reports),indent=2)+'\n')


def kops_controls(tree, output, family='ud2'):
    """Real normal loads distinguish UD2 continuation semantics from byte transport."""
    output.mkdir(parents=True, exist_ok=True)
    commands=[]
    fixture={'ud2':'kops_controls.c','percpu':'kops_percpu_controls.c',
             'preserving':'kops_preserving_controls.c','lea':'kops_lea_controls.c',
             'rmw':'kops_rmw_controls.c','percpu_indirect':'kops_percpu_indirect_controls.c',
             'percpu_rmw':'kops_percpu_rmw_controls.c','alternatives':'kops_alternatives_controls.c',
             'literals':'kops_literal_controls.c','architectural':'kops_arch_controls.c',
             'msr_fault':'kops_msr_fault_controls.c','flags':'kops_flags_controls.c',
             'arithmetic':'kops_arithmetic_controls.c','ports':'kops_port_controls.c',
             'exchange':'kops_exchange_controls.c','conditions':'kops_condition_controls.c',
             'literal_binding':'kops_literal_binding_controls.c','bits':'kops_bits_controls.c',
             'thunks':'kops_thunk_controls.c','cpu':'kops_cpu_controls.c',
             'port_partial':'kops_port_partial_controls.c',
             'descriptor':'kops_descriptor_controls.c',
             'absolute_gs':'kops_absolute_gs_controls.c',
             'stack_barrier':'kops_stack_barrier_controls.c',
             'store':'kops_store_controls.c','load':'kops_load_controls.c',
             'typed_exchange':'kops_typed_exchange_controls.c',
             'half_rmw':'kops_half_rmw_controls.c',
             'readonly':'kops_readonly_controls.c',
             'fault_read':'kops_fault_read_controls.c',
             'fault_write':'kops_fault_write_controls.c','strings':'kops_string_controls.c'}[family]
    cases=range({'alternatives':12,'literals':6,'msr_fault':8,'arithmetic':18,'conditions':8,
                 'literal_binding':5,'bits':29,'thunks':10,'port_partial':8,'descriptor':14,
                 'absolute_gs':18,'stack_barrier':8,'store':20,'load':33,
                 'typed_exchange':12,'half_rmw':16,'readonly':16,'fault_read':12,'fault_write':16,
                 'cpu':11,'flags':11,'strings':26,'exchange':18,'architectural':25}.get(family,10))
    definitions=[]
    if family in ('percpu_indirect','percpu_rmw'):
        command=[str(tree/'build/tools/bpf/bpftool/bpftool'),'-j','btf','dump',
                 'file',str(tree/'inputs/native.btf'),'format','raw']
        types=json.loads(subprocess.check_output(command))['types']
        layout=next(row for row in types if row['kind']=='STRUCT' and row.get('name')=='__percpu_layout')
        offsets={row['name']:row['bits_offset']//8 for row in layout['members']}
        for macro,field in [('CPU','cpu_number'),('OFFSET','this_cpu_off'),
                            ('BYTE','hardirq_stack_inuse'),('WORD','__softirq_pending')]:
            definitions.append('-DKOPS_'+macro+'='+str(offsets[field]))
        commands.append(command)
    if family=='typed_exchange':
        command=[str(tree/'build/tools/bpf/bpftool/bpftool'),'-j','btf','dump',
                 'file',str(tree/'inputs/native.btf'),'format','raw']
        types=json.loads(subprocess.check_output(command))['types']
        task=next(row for row in types if row['kind']=='STRUCT' and row.get('name')=='task_struct')
        offsets={row['name']:row['bits_offset']//8 for row in task['members']}
        definitions.extend(['-DKOPS_PARENT='+str(offsets['real_parent']),'-DKOPS_PID='+str(offsets['pid'])])
        commands.append(command)
    def build(case):
        entry='kops_control_'+str(case)
        ir,obj=output/f'case-{case}.ll',output/f'case-{case}.o'
        frontend=['clang-18','-target','bpf','-O2','-g','-DCASE='+str(case),
            '-Dkops_control='+entry,'-DKOPS_NAME="'+entry+'"',*definitions,'-emit-llvm','-S','-c',
            str(Path(__file__).with_name(fixture)),'-o',str(ir)]
        backend=[str(tree/'compiler/bpf-codegen'),'--source-invariants',str(ir),'-o',str(obj)]
        subprocess.run(frontend,check=True)
        if family=='literal_binding':
            contents,changes=re.subn(r'^(\@\w+ = )internal (?:unnamed_addr )?constant',
                r'\1weak_odr unnamed_addr constant',ir.read_text(),flags=re.M)
            if changes!=(2 if case==2 else 1):
                raise AssertionError('source literal fixture definitions changed')
            ir.write_text(contents)
        if family=='architectural' and case!=6:
            # The C BPF frontend accepts generic GPR constraints. Bind this
            # architecture fixture's implicit registers in its retained IR,
            # before the real native-asm backend assembles the instruction.
            bindings={0:('rdmsr','=r,=r,r','={rax},={rdx},{rcx}'),
                      1:('wrmsr','r,r,r','{rax},{rdx},{rcx}'),
                      2:('cpuid','=r,=r,=r,=r,r,r','={rax},={rbx},={rcx},={rdx},{rax},{rcx}'),
                      3:('rdtsc','=r,=r','={rax},={rdx}'),
                      4:('rdtscp','=r,=r,=r','={rax},={rdx},={rcx}'),
                      7:('rdmsr; nop','=r,=r,r','={rax},={rdx},{rcx}'),
                      8:('rdmsr','=r,=r,r','={rax},={rdx},{rcx}'),
                      9:('wrmsr; rdmsr','=r,=r,r,r,r','={rax},={rdx},{rax},{rdx},{rcx}'),
                      10:('rdpmc','=r,=r,r','={rax},={rdx},{rcx}'),
                      11:('xgetbv','=r,=r,r','={rax},={rdx},{rcx}'),
                      12:('xsetbv','r,r,r','{rax},{rdx},{rcx}'),
                      13:('rdpmc','=r,=r,r','={rax},={rdx},{rdx}'),
                      14:('xgetbv','=r,=r,r','={rbx},={rdx},{rcx}'),
                      15:('xsetbv; nop','r,r,r','{rax},{rdx},{rcx}')}
            if case in bindings:
                operation,original,fixed=bindings[case]
                pattern=r'(asm sideeffect "'+re.escape(operation)+r'", ")'+re.escape(original)+r'(?=,|")'
                contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
                if changes!=1:
                    raise AssertionError('architectural fixture constraint shape changed')
                ir.write_text(contents)
        if family=='msr_fault':
            original,fixed=('r,r,r','{rax},{rdx},{rcx}') if case in (1,4) else (
                '=r,=r,r','={rax},={rdx},{rcx}')
            pattern=r'(asm sideeffect "[^"]*", ")'+re.escape(original)+r'(?=,|")'
            contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
            if changes!=1:
                raise AssertionError('MSR recovery fixture constraint shape changed')
            ir.write_text(contents)
        if family=='flags' and case in (4,5):
            original,fixed=('=r','={r13}') if case==4 else ('r','{r13}')
            pattern=r'(asm sideeffect "[^"]*", ")'+re.escape(original)+r'(?=,|")'
            contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
            if changes!=1:
                raise AssertionError('flags fixture constraint shape changed')
            ir.write_text(contents)
        if family=='ports':
            original,fixed=(('r','{rax}') if case in (0,7) else
                ('r','{rcx}') if case==8 else
                ('r,r','{rax},{rdx}') if case in (1,2,3) else
                ('=r','={rax}') if case==5 else ('=r,r','={rax},{rdx}'))
            pattern=r'(asm sideeffect "[^"]*", ")'+re.escape(original)+r'(?=,|")'
            contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
            if changes!=1:
                raise AssertionError('port fixture constraint shape changed')
            ir.write_text(contents)
        if family=='port_partial':
            original,fixed=('=r','={rax}') if case in (2,3) else (
                '=r,r','={rax},{rcx}' if case==6 else '={rax},{rdx}')
            pattern=r'(asm sideeffect "[^"]*", ")'+re.escape(original)+r'(?=,|")'
            contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
            if changes!=1:
                raise AssertionError('partial port fixture constraint shape changed')
            ir.write_text(contents)
        if family=='exchange' and case in (3,4,9):
            pattern=r'(asm sideeffect "[^"]*", ")=r,'
            contents,changes=re.subn(pattern,lambda match:match[1]+'={rax},',ir.read_text())
            if changes!=1:
                raise AssertionError('compare-exchange fixture constraint shape changed')
            ir.write_text(contents)
        if family=='exchange' and case>=10:
            pattern=r'(asm sideeffect "[^"]*", ")=r,=r,'
            contents,changes=re.subn(pattern,lambda match:match[1]+'={rax},={rdx},',ir.read_text())
            if changes!=1:
                raise AssertionError('recovery exchange register constraints changed')
            ir.write_text(contents)
        if family=='bits' and case>=23:
            pattern=r'(asm sideeffect "[^"]*", ")=r,=r,'
            contents,changes=re.subn(pattern,lambda match:match[1]+'=r,={@ccc},',ir.read_text())
            if changes!=1:
                raise AssertionError('entropy condition fixture constraint shape changed')
            ir.write_text(contents)
        if family=='conditions' and case<6:
            original,fixed=('=r,=r,','={@ccz},={rax},') if case==4 else (
                '=r,','={@ccc},' if case==3 else '={@ccs},' if case==2 else '={@ccz},')
            pattern=r'(asm sideeffect "[^"]*", ")'+re.escape(original)
            contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
            if changes!=1:
                raise AssertionError('native condition fixture constraint shape changed')
            ir.write_text(contents)
        if family=='absolute_gs' and case in (7,9):
            pattern=r'(asm sideeffect "[^"]*", ")=r,'
            contents,changes=re.subn(pattern,lambda match:match[1]+('={@ccz},' if case==7 else '={@ccc},'),ir.read_text())
            if changes!=1:
                raise AssertionError('absolute GS condition fixture constraint changed')
            ir.write_text(contents)
        if family=='absolute_gs' and case in (16,17):
            pattern=r'(asm sideeffect "[^"]*", ")=r(?=,|")'
            contents,changes=re.subn(pattern,lambda match:match[1]+'={rax}',ir.read_text())
            if changes!=1:
                raise AssertionError('absolute GS live result fixture constraint changed')
            ir.write_text(contents)
        if family=='store' and case==9:
            # R0 is also the absolute-GS abstract address temporary. Keep
            # this value live afterwards to exercise its exact restoration.
            pattern=r'(asm sideeffect "[^"]*", ")r(?=,|")'
            contents,changes=re.subn(pattern,lambda match:match[1]+'{rax}',ir.read_text())
            if changes!=1:
                raise AssertionError('absolute GS store source constraint changed')
            ir.write_text(contents)
        if family=='load' and case in (0,1,8,9,12,13,19,21):
            pattern=r'(asm sideeffect "[^"]*", ")=r(?=,|")'
            contents,changes=re.subn(pattern,lambda match:match[1]+'={rax}',ir.read_text())
            if changes!=1:
                raise AssertionError('partial load output constraint changed')
            ir.write_text(contents)
        if family=='typed_exchange' and case in (1,2,3,4,6,8,9):
            original,fixed=('=r,=r,','={@ccz},={rax},') if case==2 else ('=r,','={rax},')
            pattern=r'(asm sideeffect "[^"]*", ")'+re.escape(original)
            contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
            if changes!=1:
                raise AssertionError('typed exchange register constraints changed')
            ir.write_text(contents)
        if family=='half_rmw' and case in (9,10,12):
            fixed='={rax},' if case==9 else '={@ccc},'
            pattern=r'(asm sideeffect "[^"]*", ")=r,'
            contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
            if changes!=1:
                raise AssertionError('halfword register constraints changed')
            ir.write_text(contents)
        if family=='fault_read':
            pattern=r'(asm sideeffect "[^"]*", ")=r,=r,'
            contents,changes=re.subn(pattern,lambda match:match[1]+'={rax},={rdx},',ir.read_text())
            if changes!=1:
                raise AssertionError('fault-read register constraints changed')
            ir.write_text(contents)
        if family=='fault_write':
            pattern=r'(asm sideeffect "[^"]*", ")=r,0,r,'
            contents,changes=re.subn(pattern,lambda match:match[1]+'={rcx},0,{rax},~{rbx},',ir.read_text())
            if changes!=1:
                raise AssertionError('fault-write register constraints changed')
            ir.write_text(contents)
        if family=='strings':
            store=case in (1,3,5,7,17,21,25)
            original,fixed=(('=r,=r,=r,=r,1,2,3','={rax},={rdi},={rsi},={rcx},1,2,3')
                if case==24 else ('=r,=r,r,0,1','={rdi},={rcx},{rax},0,1') if store else (
                '=r,=r,=r,0,1,2','={rdi},={rsi},={rcx},0,1,2'))
            pattern=r'(asm sideeffect "[^\"]*", ")'+re.escape(original)
            contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
            if changes!=1:
                raise AssertionError('REP string register constraints changed')
            ir.write_text(contents)
        if family=='bits' and case in (7,8,9,10,12,14,16,17,18,19,20,21,22):
            original,fixed=('=r,r','={rax},{rdi}') if case==12 else ('=r,','={@ccc},')
            pattern=r'(asm sideeffect "[^"]*", ")'+re.escape(original)
            contents,changes=re.subn(pattern,lambda match:match[1]+fixed,ir.read_text())
            if changes!=1:
                raise AssertionError('bit-operation fixture constraint shape changed')
            ir.write_text(contents)
        subprocess.run(backend,check=True)
        if family=='thunks' and case in (8,9):
            # Exercise the exact SP masks observed on resident Source CALL
            # records. The call bytes are unchanged. Actual fixed-register
            # frontend/lowering transport is covered by the CPU fixtures.
            import io,struct
            from elftools.elf.elffile import ELFFile
            contents=bytearray(obj.read_bytes())
            section=ELFFile(io.BytesIO(contents)).get_section_by_name('.bpf.native')
            at=section['sh_offset']
            if struct.unpack_from('<I',contents,at+4)[0]!=section['sh_size']:
                raise AssertionError('stack-mask control requires one native record')
            masks=struct.unpack_from('<HHHH',contents,at+40)
            if any(masks):
                raise AssertionError('unbound call control already has register masks')
            struct.pack_into('<HHHH',contents,at+40,1<<11,1<<11,1<<4,0)
            obj.write_bytes(contents)
        if family=='literal_binding':
            from tools.aot.elf import ELF
            import io,struct
            from elftools.elf.elffile import ELFFile
            records=next(section.data for section in ELF(obj,machine=247).sections
                         if section.name=='.bpf.native')
            at=0;objects=[]
            while at<len(records):
                size=struct.unpack_from('<I',records,at+4)[0]
                offset,length=struct.unpack_from('<II',records,at+16)
                native=ELFFile(io.BytesIO(records[at+offset:at+offset+length]))
                metadata=native.get_section_by_name('.bpf.native.literals')
                if metadata:
                    for row in json.loads(metadata.data())['objects']:
                        allocation=native.get_section_by_name(row['native_section'])
                        if allocation['sh_flags']!=2 or allocation.data()!=(bytes(16) if case==4 else b'native literal\0'):
                            raise AssertionError('native literal lost its immutable initializer')
                        objects.append(row)
                at+=size
            if len(objects)!=(2 if case==2 else 1) or len({r['source_symbol'] for r in objects})!=len(objects):
                raise AssertionError('literal object identity was merged or duplicated')
        return obj,entry,[frontend,backend]
    files,plan={},[]
    with ThreadPoolExecutor(max_workers=min(len(cases),os.cpu_count() or 1)) as workers:
        for obj,entry,steps in workers.map(build,cases):
            commands+=steps
            files[obj.name]=obj
            plan.append('\t'.join((obj.name,entry,entry,'auto','-')))
    (output/'build.json').write_text(json.dumps(commands,indent=2)+'\n')
    (output/'image.tsv').write_text('\n'.join(plan)+'\n')
    files['image.tsv']=output/'image.tsv'
    options=SimpleNamespace(run=output/'raw',reload_plan=None,
        driver=tree/'inputs/exporter/image_export',kernel_image=tree/'inputs/native.bzImage',
        verify_only=True,private_prototypes=False,load_jobs=4,memory_mib=2048,cpus=4,timeout_seconds=600)
    options.run.mkdir()
    export_units(files,options)
    rows=collect_verification(options.run,output,files)
    if not all(row['native_sequence'] for row in rows):
        raise AssertionError('a KOperation control bypassed the native-sequence input path')
    expected=(['verified','verified','verified','verified','rejected','verified','rejected','rejected','verified','rejected']
              if family=='ud2' else ['verified']*6+['rejected']*4 if family=='percpu'
              else ['verified']*8+['rejected']*2 if family=='preserving'
              else ['verified']*6+['rejected']*6 if family=='alternatives'
              else ['verified']*2+['rejected']*4 if family=='literals'
              else ['verified']*5+['rejected']*5+['verified']*3+['rejected']*3+
                   ['verified']*6+['rejected']*3 if family=='architectural'
              else ['verified']*2+['rejected']*6 if family=='msr_fault'
              else ['verified']*12+['rejected']*6 if family=='arithmetic'
              else ['verified']*6+['rejected']*2 if family=='conditions'
              else ['verified']*5 if family=='literal_binding'
              else ['verified']*12+['rejected']*4+
                   ['verified','rejected','verified','rejected','verified','rejected','rejected']+
                   ['verified']*3+['rejected']*3 if family=='bits'
              else ['verified']*2+['rejected']*6+['verified','rejected'] if family=='thunks'
              else ['verified']*7+['rejected']*4 if family=='cpu'
              else ['verified']*6+['rejected']*5 if family=='flags'
              else ['verified']*4+['rejected']*4 if family=='port_partial'
              else ['verified']*8+['rejected']*6 if family=='descriptor'
              else ['verified']*10+['rejected']*6+['verified']*2 if family=='absolute_gs'
              else ['verified']*4+['rejected']*4 if family=='stack_barrier'
              else ['verified']*14+['rejected']*6 if family=='store'
              else ['verified']*12+['rejected']*8+['verified']*4+['rejected']+
                   ['verified']+['rejected']*4+['verified']+['rejected']*2 if family=='load'
              else ['verified']*10+['rejected']*2 if family=='typed_exchange'
              else ['verified']*12+['rejected']*4 if family=='half_rmw'
              else ['verified']*6+['rejected']*10 if family=='readonly'
              else ['verified']*8+['rejected']*4 if family=='fault_read'
              else ['verified']*8+['rejected']*7+['verified'] if family=='fault_write'
              else ['verified']*8+['rejected']*7+['verified']+['rejected']*4+['verified']*2+['rejected']*4 if family=='strings'
              else ['verified']*7+['rejected']*2+['verified']*3+['rejected']*3+
                   ['verified']+['rejected']*2 if family=='exchange'
              else ['verified']*6+['rejected']*4)
    actual=[row['status'] for row in rows]
    (output/'receipt.json').write_text(json.dumps(dict(expected=expected,actual=actual),indent=2)+'\n')
    if actual!=expected:
        raise AssertionError([(i,row['status'],row['first_diagnostic']) for i,row in enumerate(rows)])
    if family=='ud2' and 'scalar' not in rows[7]['first_diagnostic']:
        raise AssertionError('UD2 granted a scalar address a pointer capability')
    print(family+' KOperation controls: '+str(len(cases))+' expected normal-verifier verdicts',flush=True)


def field_group(tree, output, report, baseline, rank=0):
    """Iterate one measured class in the shared unit/preparation directories."""
    from tools.aot.census import prepare
    output.mkdir(parents=True, exist_ok=True)
    measured_image(tree, output)
    groups=defaultdict(dict)
    for page in sorted(report.glob('field-loads*.csv')):
        for row in csv.DictReader(page.open()):
            key=(row['base_register_class'],row['base_btf_type'],row['field_btf_type'])
            groups[key][row['function']]=row
    key,group=sorted(groups.items(),key=lambda item:(-len(item[1]),item[0]))[rank]
    jobs=os.cpu_count() or 1
    cohort=[dict(function=name,id=row['object'].removeprefix('object-').removesuffix('.o'))
            for name,row in sorted(group.items())]
    (output/'cohort.json').write_text(json.dumps(dict(group=key,entries=cohort),indent=2)+'\n')
    print('Measured field group:',key,'entries:',len(cohort),flush=True)
    subprocess.run(['make','-f','tools/aot/units.mk','T='+str(tree),'-j'+str(jobs),
                    'JOBS='+str(jobs),*[str(tree/'units'/row['id']/'result.json') for row in cohort]],check=True)
    plan=output/'plan'
    prepare(tree/'units',tree/'inputs/native.o',tree/'inputs/prepared',
            tree/'compiler/census-unit',tree/'compiler/bpf-codegen',jobs=jobs,
            selection=set(group),providers=tree/'inputs/prepared/source-providers.json',
            native_symbols=tree/'inputs/native-callable-symbols.txt',
            report_output=plan)
    subprocess.run([sys.executable,'-m','tools.aot.census_export','--verify-only',
                    '--files',str(plan/'export/files.json'),'--constant-pools',str(plan/'export/pools.json'),
                    '--driver',str(tree/'inputs/exporter/image_export'),
                    '--kernel-image',str(tree/'inputs/native.bzImage'),
                    '--run',str(output/'verification/guests'),'--output',str(output/'verification'),
                    '--native',str(tree/'inputs/native.o'),'--objtool',str(tree/'build/tools/objtool/objtool'),
                    # A guest holds one preparation window, so the load count
                    # follows the unit numbers rather than the cohort size: a
                    # single window over a thousands-wide cohort OOM-killed its
                    # guest and lost every entry (2026-11-13).
                    # Two concurrent loads per guest: eight inside one 4 GiB
                    # guest made the guest OOM-kill load workers, which costs
                    # the entry's verdict and reads as an unexplained
                    # incomplete (2026-11-13).
                    '--config',str(tree/'kernel.config'),'--source-config',str(tree/'kernel.config'),
                    '--jobs',str(min(jobs,6)),'--load-jobs','2','--memory-mib','4096'],check=True)
    before={row['function']:row for row in csv.DictReader((baseline/'entries.csv').open())}
    after=list(csv.DictReader((output/'verification/entries.csv').open()))
    with (output/'comparison.csv').open('w') as stream:
        writer=csv.DictWriter(stream,['function','before','after','first_diagnostic'],lineterminator='\n');writer.writeheader()
        writer.writerows(dict(function=row['function'],before=before.get(row['function'],{}).get('status','absent'),
                              after=row['status'],first_diagnostic=row['first_diagnostic']) for row in after)
    print('Focused field admissions:',sum(row['status']=='verified' for row in after),'/',len(after),flush=True)


def measured_image(tree, output):
    """Record which image a subset actually loaded.

    These targets have no `native` prerequisite: a subset reuses whatever
    Native image the tree holds. Job 781 named kernel ec4ce832cf in its step
    log and still loaded the 22:01 image built before that commit, so its
    store rule was never measured. The identity is recorded beside every
    subset, and a verifier object newer than the image is called out.
    """
    image = tree/'inputs/native.bzImage'
    vmlinux = tree/'inputs/native.vmlinux'
    object_file = tree/'build/kernel/bpf/verifier.o'
    commit = subprocess.run(['git', '-C', str(tree/'kernel'), 'rev-parse', 'HEAD'],
                            capture_output=True, text=True, check=True).stdout.strip()
    stat = image.stat()
    record = dict(kernel_commit=commit, image=str(image), image_mtime_ns=stat.st_mtime_ns,
                  image_bytes=stat.st_size,
                  vmlinux_mtime_ns=(vmlinux.stat().st_mtime_ns if vmlinux.is_file() else None),
                  verifier_object_mtime_ns=(object_file.stat().st_mtime_ns
                                             if object_file.is_file() else None))
    record['image_predates_verifier_object'] = bool(
        record['verifier_object_mtime_ns'] and
        record['verifier_object_mtime_ns'] > record['image_mtime_ns'])
    (output/'image.json').write_text(json.dumps(record, indent=2)+'\n')
    if record['image_predates_verifier_object']:
        print('Subset image predates the built verifier object: '+str(image), flush=True)
    return record


def cohort(tree, output, cohort_files, baseline):
    """Reverify the union of KOPS's published cohorts in one guest pass.

    A pointer-provenance fix reaches many of their refusals at once, so their
    own comparison rows are re-measured together and the compound gain is
    reported next to each fix's own field group.
    """
    output.mkdir(parents=True, exist_ok=True)
    measured_image(tree, output)
    selected = set()
    for path in cohort_files:
        if path.suffix == '.json':
            for row in json.loads(path.read_text())['failures']:
                selected.update(row['functions'])
        else:
            for row in csv.DictReader(path.open()):
                selected.add(row['function'])
    if not selected:
        raise ValueError('cohort files name no functions')
    files = json.loads((tree/'inputs/prepared/export/files.json').read_text())
    lines = [line for line in Path(files['image.tsv']).read_text().splitlines()
             if line.split('\t')[2] in selected]
    (output/'cohort.json').write_text(json.dumps(dict(
        cohorts=[str(path) for path in cohort_files], selected_definitions=len(selected),
        prepared_entries=len(lines)), indent=2)+'\n')
    reverify(tree, output, lines, baseline)

def refusal_class(tree, output, census, pattern, baseline=None, limit=0):
    """Reverify every definition a census refused with a matching diagnostic.

    One measured class, prepared inputs held fixed, so a verifier rule is
    measured on its own entries before any whole-image confirmation. The
    ordinary field group is chosen by a field table from an older census; this
    one starts from the current refusal text and takes the names from it.
    """
    baseline = Path(baseline or census)
    rows = list(csv.DictReader((Path(census)/'entries.csv').open()))
    matched = [row for row in rows
               if row['status'] != 'verified' and re.search(pattern, row['first_diagnostic'])]
    selected = sorted({row['function'] for row in matched})
    if limit:
        selected = selected[:limit]
    if not selected:
        raise ValueError('no census row matches '+pattern)
    files = json.loads((tree/'inputs/prepared/export/files.json').read_text())
    lines = [line for line in Path(files['image.tsv']).read_text().splitlines()
             if line.split('\t')[2] in set(selected)]
    output.mkdir(parents=True, exist_ok=True)
    measured_image(tree, output)
    (output/'cohort.json').write_text(json.dumps(dict(
        census=str(census), pattern=pattern, matched_rows=len(matched),
        selected_definitions=len(selected), prepared_entries=len(lines)), indent=2)+'\n')
    print('Refusal class:', pattern, 'rows:', len(matched),
          'prepared entries:', len(lines), flush=True)
    reverify(tree, output, lines, baseline)

def manifest_class(tree, output, pattern, limit=0, timeout_seconds=600):
    """Reverify the definitions one refusal class holds in the current manifest.

    A class subset needs a "before" column, and will has no census of its own
    yet: the export manifest carries each definition's tier and first refusal
    text, so it supplies both the selection and the baseline.
    """
    manifest = json.loads((tree/'inputs/export/manifest.json').read_text())
    matched = [row for row in manifest
               if row['tier'] != 'verified' and
               re.search(pattern, (row.get('verifier_rejection') or {}).get('cause') or '')]
    selected = sorted({row['function'] for row in matched})
    if limit:
        selected = selected[:limit]
    if not selected:
        raise ValueError('no manifest row matches '+pattern)
    files = json.loads((tree/'inputs/prepared/export/files.json').read_text())
    lines = [line for line in Path(files['image.tsv']).read_text().splitlines()
             if line.split('\t')[2] in set(selected)]
    output.mkdir(parents=True, exist_ok=True)
    measured_image(tree, output)
    (output/'cohort.json').write_text(json.dumps(dict(
        manifest=str(tree/'inputs/export/manifest.json'), pattern=pattern,
        matched_rows=len(matched), selected_definitions=len(selected),
        prepared_entries=len(lines)), indent=2)+'\n')
    print('Manifest class:', pattern, 'rows:', len(matched),
          'definitions:', len(selected), 'prepared entries:', len(lines), flush=True)
    reverify(tree, output, lines, None, timeout_seconds=timeout_seconds,
             before={row['function']: 'trusted' if row['tier'] != 'verified' else 'verified'
                     for row in manifest})



def reverify(tree, output, lines, baseline, before=None, timeout_seconds=600):
    """Load one prepared selection and compare it with the census baseline."""
    from tools.aot.prepare import pool_labels
    files = json.loads((tree/'inputs/prepared/export/files.json').read_text())
    (output/'image.tsv').write_text(''.join(line+'\n' for line in lines))
    subset = dict(files, **{'image.tsv': str(output/'image.tsv')})
    (output/'files.json').write_text(json.dumps(subset, indent=2)+'\n')
    pools = pool_labels(subset, json.loads((tree/'inputs/prepared/pools.json').read_text()),
                        source_files=files)
    (output/'pools.json').write_text(json.dumps(pools)+'\n')
    subprocess.run([sys.executable, '-m', 'tools.aot.census_export', '--verify-only',
        '--files', str(output/'files.json'), '--constant-pools', str(output/'pools.json'),
        '--driver', str(tree/'inputs/exporter/image_export'),
        '--kernel-image', str(tree/'inputs/native.bzImage'),
        '--run', str(output/'verification/guests'), '--output', str(output/'verification'),
        '--native', str(tree/'inputs/native.o'), '--objtool', str(tree/'build/tools/objtool/objtool'),
        '--config', str(tree/'kernel.config'), '--source-config', str(tree/'kernel.config'),
        '--jobs', str(os.cpu_count() or 1), '--memory-mib', '2048', '--batch-size', '512',
        '--timeout-seconds', str(timeout_seconds)], check=True)
    if before is None:
        before = {row['function']: row for row in csv.DictReader((Path(baseline)/'entries.csv').open())}
    prior = {name: (row.get('status', 'absent') if isinstance(row, dict) else row)
             for name, row in before.items()}
    after = list(csv.DictReader((output/'verification/entries.csv').open()))
    with (output/'comparison.csv').open('w') as stream:
        writer = csv.DictWriter(stream, ['function', 'before', 'after', 'first_diagnostic'],
                                lineterminator='\n')
        writer.writeheader()
        writer.writerows(dict(function=row['function'],
                              before=prior.get(row['function'], 'absent'),
                              after=row['status'], first_diagnostic=row['first_diagnostic'])
                         for row in after)
    gained = sum(1 for row in after
                 if row['status'] == 'verified' and prior.get(row['function']) != 'verified')
    lost = sum(1 for row in after
               if row['status'] != 'verified' and prior.get(row['function']) == 'verified')
    print('Refusal class admissions:', sum(row['status'] == 'verified' for row in after),
          '/', len(after), 'gained', gained, 'lost', lost, flush=True)



def jit_tier_bytes(tree, output, limit=20):
    """Load each verified definition both ways in one guest and cmp the JIT images.

    The coordinator asks whether a verifier verdict reaches a byte of the image
    (2026-11-14). One guest loads the same compiled definition twice: the
    verify-only load the census makes, and the trusted load the image makes.
    Both JIT images are kept and compared with cmp, so the answer needs no
    digest of ours and no second image.
    """
    import gzip
    from tools.kvm_guest import guest

    output.mkdir(parents=True, exist_ok=True)
    measured_image(tree, output)
    manifest = json.loads((tree/'inputs/export/manifest.json').read_text())
    verified = {row['function'] for row in manifest if row['tier'] == 'verified'}
    files = json.loads((tree/'inputs/prepared/export/files.json').read_text())
    plan = Path(files['image.tsv']).read_text().splitlines()
    selected, chosen = [], set()
    for line in plan:
        function = line.split('\t')[2]
        if function in verified and function not in chosen:
            chosen.add(function)
            selected.append(line)
            if len(selected) == limit:
                break
    if len(selected) < limit:
        raise ValueError('fewer than %d verified definitions in the plan' % limit)
    subset = output/'image.tsv'
    subset.write_text('\n'.join(selected)+'\n')
    needed = {line.split('\t')[0] for line in selected} | {line.split('\t')[4] for line in selected}
    supplied = {name: path for name, path in files.items() if name in needed}
    supplied['image.tsv'] = subset
    supplied['image_export'] = tree/'inputs/exporter/image_export'
    guest(output/'staging', output, tree/'inputs/native.bzImage', supplied,
          '/image_export --dump-jited-pair /image.tsv /output/objects '
          '> /output/export.stdout 2> /output/export.stderr\n'
          'echo $? > /output/export.rc\n/bin/busybox dmesg > /output/kernel.log\n',
          'run', memory_mib=2048, timeout_seconds=900, retire_staging=True)
    rc = gzip.decompress((output/'run/export.rc.gz').read_bytes()).strip()
    loads = {row['function']: row for row in csv_rows(output/'run/objects/loads.csv.gz')}
    (output/'jit').mkdir(exist_ok=True)
    kinds = ('', '-trusted', '-repeat')
    rows = []
    for index, line in enumerate(selected):
        function = line.split('\t')[2]
        names = {}
        for kind in kinds:
            stem = 'entry-%d%s' % (index, kind)
            jited = output/'run/objects'/(stem+'.jited.gz')
            xlated = output/'run/objects'/(stem+'.xlated.gz')
            names[kind] = stem
            for source, suffix in ((jited, '.jited'), (xlated, '.xlated')):
                if source.is_file():
                    (output/'jit'/(function+('' if not kind else kind)+suffix)).write_bytes(
                        gzip.decompress(source.read_bytes()))

        def compare(left, right, suffix):
            a, b = output/'jit'/(function+left+suffix), output/'jit'/(function+right+suffix)
            if not (a.is_file() and b.is_file()):
                return None
            return int(subprocess.run(['cmp', '-s', str(a), str(b)]).returncode == 0)

        sizes = {suffix: (output/'jit'/(function+suffix)).stat().st_size
                 if (output/'jit'/(function+suffix)).is_file() else 0
                 for suffix in ('.xlated', '.jited')}
        rows.append(dict(
            function=function, tier=loads.get(function, {}).get('tier', 'absent'),
            xlated_verified=sizes['.xlated'],
            xlated_identical=compare('', '-trusted', '.xlated'),
            repeat_xlated_identical=compare('', '-repeat', '.xlated'),
            jited_verified=sizes['.jited'],
            jited_identical=compare('', '-trusted', '.jited'),
            repeat_jited_identical=compare('', '-repeat', '.jited')))
    with (output/'jit-bytes.csv').open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    done = [row for row in rows if row['xlated_identical'] is not None]
    print('Tier bytes over %d definitions (manifest %s): xlated identical %d, '
          'jited identical %d, repeated verified load identical %d (jited), %d (xlated)'
          % (len(done), 'verified' if all(r['tier'] == 'verified' for r in rows) else 'mixed',
             sum(row['xlated_identical'] for row in done),
             sum(row['jited_identical'] for row in done),
             sum(row['repeat_jited_identical'] or 0 for row in done),
             sum(row['repeat_xlated_identical'] or 0 for row in done)), flush=True)
    if rc != b'0':
        raise RuntimeError('paired load exited '+rc.decode()+'; see '+str(output))

def package_crash(tree, output):
    """Trace the first recorded compiler crash without changing its products."""
    output.mkdir(parents=True, exist_ok=True)
    prepared = tree/'inputs/prepared'
    units = tree/'units'
    paths = [units/row['id']/'logs/codegen.pipeline-bug.json'
             for row in json.loads((units/'compilation.json').read_text())
             if row['stage'] == 'codegen']
    paths += [prepared/row['id']/'package.pipeline-bug.json'
              for row in csv.DictReader((prepared/'preparation-failed.csv').open())
              if row['status'] == 'package_failed']
    # Once a fixed compiler re-emits the unit, the current table no longer
    # calls it a failure. Keep the captured producer receipt replayable.
    paths += [Path(json.loads(record.read_text())['input'])
              for record in sorted((tree/'raw').glob('verified-package-crash-*/command.json'),reverse=True)]
    for path in paths:
        if not path.exists():
            continue
        failure = json.loads(path.read_text())
        if failure.get('returncode') != -11:
            continue
        command = failure['command'][:-1] + ['/dev/null']
        debugger = ['gdb', '--batch', '-ex', 'set pagination off',
                    '-ex', 'set debuginfod enabled off', '-ex', 'run',
                    '-ex', 'thread apply all bt 20', '--args', *command]
        (output/'command.json').write_text(json.dumps(dict(input=str(path), command=debugger), indent=2)+'\n')
        with (output/'debugger.log').open('w') as log:
            subprocess.run(debugger, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180)
        print('Compiler crash trace: '+str(output/'debugger.log'), flush=True)
        return
    raise RuntimeError('retained lowering/preparation contains no compiler SIGSEGV receipt')


def source_origin_facts(tree, output, source):
    """Exercise unchanged and changed assembly origins inside the source control."""
    variants = [('original', 'movq $1, $0', 0, 0),
                ('unchanged', 'movq $1, $0', 0, 0),
                ('instruction', 'leaq 8($1), $0', 0, 0),
                ('operand', 'movq $1, $0', 8, 0),
                ('narrow', 'movq $1, $0', 0, 1)]

    def inspect(variant):
        name, assembly, offset, narrow = variant
        ir, facts = output/('origin-'+name+'.ll'), output/('origin-'+name+'.json')
        steps = [['clang-18', '-target', 'bpf', '-O2', '-g', '-DSOURCE_ORIGIN_FACTS',
                  '-DORIGIN_ASM="'+assembly+'"', '-DORIGIN_OFFSET='+str(offset),
                  '-DORIGIN_NARROW='+str(narrow), '-emit-llvm', '-S', '-c', str(source), '-o', str(ir)],
                 [str(tree/'compiler/bpf-codegen'), '--source-invariant-facts='+str(facts), str(ir)]]
        for step in steps:
            subprocess.run(step, check=True)
        return name, json.loads(facts.read_text())['functions']['source_origin'], steps

    with ThreadPoolExecutor(max_workers=len(variants)) as pool:
        records = list(pool.map(inspect, variants))
    facts = {name: paths for name, paths, _ in records}
    if not facts['original'] or facts['unchanged'] != facts['original']:
        raise AssertionError('unchanged assembly lost its original source precondition')
    if any(set(facts[name]) & set(facts['original']) for name in ('instruction', 'operand', 'narrow')):
        raise AssertionError('changed assembly borrowed an original source precondition')
    return [step for _, _, steps in records for step in steps]


def run(tree, output, private_prototypes=False, source_invariants=False):
    import sysconfig
    output.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).with_suffix('.c')
    files, plan, commands = {}, [], []
    for case in range(38 if source_invariants else 20 if private_prototypes else 17):
        obj = output/f'case-{case}.o'
        entry = 'context_control_'+str(case)
        command = ['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE='+str(case),
                   '-Dcontext_control='+entry,
                   '-c', str(source), '-o', str(obj)]
        if source_invariants and case >= 33:
            # Reuse the existing protocol suite without its optional tag:
            # progress comes from a producer, while every iteration and
            # exit still face normal memory and resource verification.
            kind = (0, 1, 2, 3, 5)[case - 33]
            fixture = Path(__file__).resolve().parents[3]/'tools/componentizer/tests/protocol_loops/program.c'
            command = ['clang-18', '-target', 'bpf', '-O2', '-g', '-DKIND='+str(kind),
                       '-I/usr/include/'+sysconfig.get_config_var('MULTIARCH'),
                       '-I'+str(tree/'build/tools/bpf/bpftool/libbpf/include'),
                       '-DTAG=0', '-DPROGRAM_SECTION="syscall"', '-Dentry='+entry,
                       '-c', str(fixture), '-o', str(obj)]
        if source_invariants and case == 25:
            # A changed version takes its original's unchecked set by field
            # path. The original (case 26, same names) tests task->fs before
            # reading fs->users; this version reads it without the test, so
            # that field stays nullable.
            codegen = str(tree/'compiler/bpf-codegen')
            original, facts = output/'case-25-original.ll', output/'case-25-original.json'
            ir = output/f'case-{case}.ll'
            for variant, path in ((26, original), (case, ir)):
                step = ['clang-18', '-target', 'bpf', '-O2', '-g', '-DCASE='+str(variant),
                        '-Dcontext_control='+entry, '-c', str(source), '-emit-llvm', '-S', '-o', str(path)]
                commands.append(step)
                subprocess.run(step, check=True)
            for step in ([codegen, '--source-invariant-facts='+str(facts), str(original)],
                         [codegen, '--source-invariants', str(ir), '-o', str(output/'case-25-self.o')]):
                commands.append(step)
                subprocess.run(step, check=True)
            command = [codegen, '--source-invariants-from='+str(facts), str(ir), '-o', str(obj)]
        elif source_invariants and case >= 20 and case != 21:
            ir = output/f'case-{case}.ll'
            command = command[:-2] + ['-emit-llvm', '-S', '-o', str(ir)]
            commands.append(command)
            subprocess.run(command, check=True)
            command = [str(tree/'compiler/bpf-codegen'), '--source-invariants', str(ir), '-o', str(obj)]
        commands.append(command)
        subprocess.run(command, check=True)
        if source_invariants and case == 25:
            commands.extend(source_origin_facts(tree, output, source))
            from tools.aot.elf import btf_types

            def unchecked(path):
                types = btf_types(path)
                roots = {index for index, item in types.items() if item['kind'] == 12 and item['name'] == 'fs_users'}
                return any(item['kind'] == 17 and item['target'] in roots and
                           item['name'].startswith('source:unchecked:') and
                           len(item['name'].split('|', 1)[1].split(',')) > 1 for item in types.values())
            if not unchecked(output/'case-25-self.o'):
                raise AssertionError('the version compiled as its own original lost its unchecked read')
            if unchecked(obj):
                raise AssertionError('a version promoted a read that its original tested')
        elif source_invariants and 20 <= case <= 24 and case != 21:
            from tools.aot.elf import btf_types
            types = btf_types(obj)
            roots = {index for index, item in types.items() if item['kind'] == 12 and item['name'] == entry}
            if not any(item['kind'] == 17 and item['target'] in roots and
                       item['name'].startswith('source:unchecked:') for item in types.values()):
                raise AssertionError('production compiler omitted the source-use condition')
            if not any(item['kind'] == 17 and item['name'] == 'arg:nonnull' for item in types.values()):
                raise AssertionError('production compiler emitted no source-derived arg:nonnull')
            if case == 24:
                import re
                text = ir.read_text()
                body = text.split('define dso_local i32 @'+entry, 1)[1].split('\n}', 1)[0]
                debug_id = re.findall(r'load i32[^\n]*!dbg !(\d+)', body)[-1]
                line, column = map(int, re.search(r'!'+debug_id+r' = !DILocation\(line: (\d+), column: (\d+)', text).groups())
                coordinate = str((line << 10) | (column & 1023))
                contracts = [item['name'] for item in types.values() if item['kind'] == 17 and item['target'] in roots and item['name'].startswith('source:unchecked:')]
                if any(coordinate in group.split('|', 1)[1].split(',') for contract in contracts for group in contract.removeprefix('source:unchecked:').split(';')):
                    raise AssertionError('an explicitly guarded source read was marked unchecked')

        files[obj.name] = obj
        plan.append(f'{obj.name}\t{entry}\t{entry}\tauto\t-')
    (output/'build.json').write_text(json.dumps(commands, indent=2)+'\n')
    table = output/'image.tsv'
    table.write_text('\n'.join(plan)+'\n')
    files['image.tsv'] = table
    options = SimpleNamespace(run=output/'raw', reload_plan=None,
                              driver=tree/'inputs/exporter/image_export',
                              kernel_image=tree/'inputs/native.bzImage',
                              verify_only=True, private_prototypes=private_prototypes, load_jobs=1, memory_mib=2048,
                              cpus=4, timeout_seconds=600)
    options.run.mkdir()
    export_units(files, options)
    rows = collect_verification(options.run, output, files)
    expected = ['verified', 'verified', 'rejected', 'rejected',
                'verified', 'verified', 'verified', 'rejected',
                'verified', 'rejected', 'verified', 'rejected', 'verified', 'rejected',
                'verified', 'rejected', 'rejected']
    if private_prototypes:
        expected = ['prototype_pass' if status == 'verified' else status for status in expected]
        expected += ['rejected', 'prototype_pass', 'rejected']
    if source_invariants:
        expected += ['rejected', 'verified', 'rejected', 'verified', 'rejected', 'verified', 'rejected', 'verified',
                     'rejected']
        # Case 26 is the unchanged, guarded original used by case 25.
        expected += ['verified']
        # Address-word origin: a plain 64-bit copy and 64-bit address
        # arithmetic keep it; MOV32, sign extension, negate and byte swap
        # make the word a value.
        expected += ['verified', 'rejected', 'rejected', 'rejected', 'rejected', 'verified']
        expected += ['verified', 'rejected', 'rejected', 'rejected', 'verified']
    actual = [row['status'] for row in rows]
    (output/'receipt.json').write_text(json.dumps(dict(expected=expected, actual=actual), indent=2)+'\n')
    if actual != expected:
        raise AssertionError([(i, row['status'], row['first_diagnostic'])
                              for i, row in enumerate(rows)])
    if not all(rows[i]['caller_context_calls'] for i in (2, 7)):
        raise AssertionError('negative controls did not reach their caller-context bodies')
    if 'scalar' not in rows[13]['first_diagnostic']:
        raise AssertionError('a field-crossing scalar read supplied a pointer capability')
    if rows[15]['first_error_class'] != 'offset_bounds':
        raise AssertionError('array-range negative failed outside the offset proof')
    if 'or_null' not in rows[16]['first_diagnostic']:
        raise AssertionError('array element lost its nullable pointer result')
    if private_prototypes:
        from tools.aot.census_export import prototype_body_status
        obligations = ['conditionally_passed_copy_rejected', 'conditionally_passed', 'own_body_rejected']
        own = [prototype_body_status(row) for row in rows[17:]]
        if own != obligations or not all(row['prototype_functions'] for row in rows[17:]):
            raise AssertionError(dict(own=own, expected=obligations, rows=rows[17:]))
    if source_invariants:
        if rows[21]['first_error_class'] != 'pointer_provenance' or 'or_null' not in rows[21]['first_diagnostic']:
            raise AssertionError('unannotated field control lost its normal nullable barrier')
        if rows[22]['status'] != 'verified' or "invalid mem access 'scalar'" not in rows[23]['first_diagnostic']:
            raise AssertionError('probe-safe scalar reads or scalar-address rejection changed')
        if rows[25]['first_error_class'] != 'pointer_provenance' or 'or_null' not in rows[25]['first_diagnostic']:
            raise AssertionError("a version's unchecked read of a field its original tested verified")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report-csv-rows', type=Path, help='reproduce retained verdict CSV bytes without a load')
    parser.add_argument('--report-csv-batch', default='unrecorded', help='batch label for saved rows without one')
    parser.add_argument('--private-prototypes', action='store_true')
    parser.add_argument('--source-invariants', action='store_true')
    parser.add_argument('--package-crash', action='store_true')
    parser.add_argument('--jit-tier-bytes', nargs='?', type=int, const=20)
    parser.add_argument('--aot-lifetime', action='store_true')
    parser.add_argument('--irq-restore-diagnosis', nargs='+')
    parser.add_argument('--instruction-preservation', action='store_true')
    parser.add_argument('--field-group', type=Path)
    parser.add_argument('--cohort', type=Path, nargs='+')
    parser.add_argument('--refusal-class', type=Path,
                        help='census directory; reverify the definitions a matching refusal names')
    parser.add_argument('--refusal-pattern')
    parser.add_argument('--refusal-limit', type=int, default=0)
    parser.add_argument('--manifest-class',
                        help='refusal pattern; select its definitions from the current export manifest')
    parser.add_argument('--manifest-limit', type=int, default=0)
    parser.add_argument('--guest-timeout', type=int, default=600,
                        help='seconds one verify-only guest may run before it is torn down')
    parser.add_argument('--literal-group', type=Path, nargs='+')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--field-rank', type=int, default=0)
    parser.add_argument('--assembly-group', type=Path)
    parser.add_argument('--assembly-opcode', default='TRAP')
    parser.add_argument('--assembly-requires')
    parser.add_argument('--assembly-reprepare', action='store_true')
    parser.add_argument('--assembly-prepared', type=Path)
    parser.add_argument('--assembly-memory-mib', type=int, default=2048)
    parser.add_argument('--assembly-load-jobs', type=int, default=0)
    parser.add_argument('--assembly-batch-size', type=int, default=512)
    parser.add_argument('--assembly-load-cpu-seconds', type=int, default=60)
    parser.add_argument('--assembly-timeout-seconds', type=int, default=1200)
    parser.add_argument('--assembly-native-family', help='actual instruction-record family for a whole-definition census batch')
    parser.add_argument('--assembly-diagnostic', help='recorded first refusal to isolate within that family')
    parser.add_argument('--assembly-error-class', help='select the entire baseline refusal class across instruction families')
    parser.add_argument('--assembly-retained-missing', action='store_true',
                        help='load only absent historical roots using their exact retained baseline plans')
    parser.add_argument('--assembly-collect-censuses', type=Path, nargs='+',
                        help='join completed same-base cohort and focused recovery rows without another load')
    parser.add_argument('--assembly-collect-only', action='store_true', help='summarize saved whole-definition verdict rows without another load')
    parser.add_argument('--assembly-baseline-cohort', action='store_true', help='repeat the baseline cohort including its previously accepted definitions')
    parser.add_argument('--kops-controls', action='store_true')
    parser.add_argument('--kops-family', choices=('ud2','percpu','preserving','lea','rmw','percpu_indirect','percpu_rmw','alternatives','literals','architectural','msr_fault','flags','arithmetic','ports','exchange','conditions','literal_binding','bits','thunks','cpu','port_partial','descriptor','absolute_gs','stack_barrier','store','load','typed_exchange','half_rmw','readonly','fault_read','fault_write','strings'), default='ud2')
    args = parser.parse_args()
    if args.report_csv_rows:
        report_csv_controls(args.report_csv_rows.resolve(), args.output.resolve(), args.report_csv_batch)
        return
    if args.instruction_preservation:
        instruction_preservation(args.tree.resolve(), args.output.resolve())
        return
    if args.irq_restore_diagnosis:
        irq_restore_diagnosis(args.tree.resolve(), args.output.resolve(), args.irq_restore_diagnosis)
        return
    if args.literal_group:
        literal_group(args.tree.resolve(),args.output.resolve(),args.literal_group)
        return
    if args.aot_lifetime:
        aot_lifetime(args.tree.resolve(), args.output.resolve())
        return
    if args.assembly_group:
        assembly_group(args.tree.resolve(),args.output.resolve(),args.assembly_group.resolve(),
                       args.baseline.resolve(),args.assembly_opcode,args.assembly_requires,args.assembly_reprepare,
                       args.assembly_prepared.resolve() if args.assembly_prepared else None,
                       args.assembly_memory_mib,args.assembly_load_jobs,args.assembly_native_family,args.assembly_diagnostic,
                       args.assembly_collect_only,args.assembly_baseline_cohort,
                       args.assembly_batch_size,args.assembly_load_cpu_seconds,args.assembly_timeout_seconds,
                       args.assembly_error_class,args.assembly_retained_missing,
                       args.assembly_collect_censuses or ())
        return
    if args.kops_controls:
        kops_controls(args.tree.resolve(),args.output.resolve(),args.kops_family)
        return
    if args.field_group:
        field_group(args.tree.resolve(),args.output.resolve(),args.field_group.resolve(),args.baseline.resolve(),args.field_rank)
        return
    if args.cohort:
        cohort(args.tree.resolve(),args.output.resolve(),[path.resolve() for path in args.cohort],args.baseline.resolve())
        return
    if args.refusal_class:
        refusal_class(args.tree.resolve(), args.output.resolve(), args.refusal_class.resolve(),
                      args.refusal_pattern, args.baseline.resolve() if args.baseline else None,
                      args.refusal_limit)
        return
    if args.manifest_class:
        manifest_class(args.tree.resolve(), args.output.resolve(), args.manifest_class,
                       args.manifest_limit, args.guest_timeout)
        return
    if args.jit_tier_bytes:
        jit_tier_bytes(args.tree.resolve(), args.output.resolve(), args.jit_tier_bytes)
        return
    if args.package_crash:
        package_crash(args.tree.resolve(), args.output.resolve())
        return
    run(args.tree.resolve(), args.output.resolve(), args.private_prototypes, args.source_invariants)


if __name__ == '__main__':
    main()
