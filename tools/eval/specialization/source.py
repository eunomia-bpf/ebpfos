"""Generate and load the private pread chain from the persistent Native input."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT/'experiments/usecases/uc1-specialized/codegen/e2-whole-chain'
sys.path.insert(0, str(ROOT))
# One code path serves every scope. Defaults reproduce the pread scope
# exactly, so existing targets keep their inputs and their bytes.
CONFIG = {}
SCOPE = 'specialization'
ARMS = ('generic', 'specialized')


def load(config_path, scope, arms):
    """Bind the config, the tree subdirectory and the arm names."""
    global CONFIG, SCOPE, ARMS
    CONFIG = json.loads(Path(config_path).read_text())
    SCOPE = scope
    ARMS = tuple(arms if arms is not None else CONFIG.get('arms', ('generic', 'specialized')))


def command(raw, name, arguments, **kwargs):
    raw.mkdir(parents=True, exist_ok=True)
    arguments = list(map(str, arguments))
    with (raw/(name+'.log')).open('w') as stream:
        stream.write(json.dumps(arguments)+'\n')
        stream.flush()
        subprocess.run(arguments, stdout=stream, stderr=subprocess.STDOUT,
                       check=True, **kwargs)


def generate(tree, arm):
    from tools.aot.outputs import replace_if_changed
    work = tree/'inputs/usecases'/SCOPE
    work.mkdir(parents=True, exist_ok=True)
    raw = tree/'raw/specialization/source'/arm
    # An arm is specialized exactly when its config records an assumption to
    # substitute; a scope that freezes nothing generates one plain chain.
    fact = CONFIG.get('assumption')
    options = ['--share-data', '--inline-chain='+CONFIG['root'], '--extract-chain']
    # A configuration arm states a value of a scalar global the body reads
    # (`global` + `value`); a per-field arm states an immutable pointer field.
    if arm == 'specialized' and fact and fact.get('global'):
        options += ['--constant-global='+':'.join(map(str, [fact['global'],
            fact['value']]))]
    elif arm == 'specialized' and fact:
        options += ['--constant-field='+':'.join(map(str, [fact['function'],
            fact['argument'], fact['byte_offset'], fact['value']]))]
    command(raw, 'generate', [tree/'compiler/version-object',
        tree/'inputs/linked-ir.preopt.bc', work/(arm+'.assumed.next.bc'), '', *options])
    replace_if_changed(work/(arm+'.assumed.next.bc'), work/(arm+'.assumed.bc'))
    command(raw, 'optimize', ['opt-18', '-passes=default<O2>',
        work/(arm+'.assumed.bc'), '-o', work/(arm+'.next.bc')])
    replace_if_changed(work/(arm+'.next.bc'), work/(arm+'.bc'))
    command(raw, 'disassemble', ['llvm-dis-18', work/(arm+'.bc'),
        '-o', work/(arm+'.ll')])


def package(tree, arm=None):
    from runtime.link.source_proposal import prepare as compile_proposal
    from runtime.link.image import prepare
    from tools.aot.prepare import prepare as prepare_export
    work = tree/'inputs/usecases'/SCOPE
    for arm in (ARMS if arm is None else (arm,)):
        out = work/arm
        entries = compile_proposal(tree, None, [CONFIG['root']], out,
            bitcode=work/(arm+'.bc'), direct_call_closure=True)
        prepare(entries, out/'package')
        (out/'package/entries.json').write_text(json.dumps(entries, indent=2)+'\n')
        prepare_export(out/'package', out/'package/export')
        print(arm, 'compiled entries:', len(entries), flush=True)


def admit(tree):
    work = tree/'inputs/usecases'/SCOPE
    for arm in ARMS:
        package = work/arm/'package/export'
        raw = tree/'raw/specialization/admission'/arm
        command(raw, 'export', [sys.executable, '-u', '-m', 'tools.aot.export',
            '--files', package/'files.json', '--constant-pools', package/'pools.json',
            '--driver', tree/'inputs/exporter/image_export',
            '--kernel-image', tree/'inputs/native.bzImage', '--run', raw/'guest',
            '--output', work/arm/'admission', '--native', tree/'inputs/native.o',
            '--objtool', tree/'build/tools/objtool/objtool',
            '--config', tree/'kernel.config', '--source-config', tree/'kernel.config'])
        print(arm, 'admission completed', flush=True)


def control(tree):
    work = tree/'inputs/usecases/specialization/control'
    raw = tree/'raw/specialization/control'/time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    work.mkdir(parents=True, exist_ok=True)
    command(raw, 'original-build', ['clang-18', '-static', HERE/'chain.ll', '-o', work/'original'])
    command(raw, 'generate', [tree/'compiler/version-object', HERE/'chain.ll',
        work/'chain.bc', '', '--share-data', '--extract-chain', '--inline-chain=main',
        '--constant-field=root:0:8:selected_ops',
        '--constant-field=volatile_root:0:8:selected_ops',
        '--constant-field=nested_root:0:8,0:selected_read',
        '--constant-field=nested_volatile_root:0:8,0:selected_read'])
    command(raw, 'optimize', ['opt-18', '-passes=default<O2>', work/'chain.bc',
        '-o', work/'optimized.bc'])
    command(raw, 'changed-build', ['clang-18', '-static', work/'optimized.bc', '-o', work/'changed'])
    command(raw, 'original-run', [work/'original'])
    command(raw, 'changed-run', [work/'changed'])
    command(raw, 'disassemble', ['llvm-dis-18', work/'optimized.bc',
        '-o', work/'optimized.ll'])
    from tools.kvm_guest import guest
    import tempfile
    run = raw/'guest'
    with tempfile.TemporaryDirectory(prefix='source-field-control-', dir='/var/tmp') as staging:
        guest(Path(staging), run, tree/'inputs/native.bzImage',
              {'original':work/'original', 'changed':work/'changed'},
              'set -e\n/original\n/changed\n', 'run', memory_mib=1024,
              timeout_seconds=180, retire_staging=True)
    rc = int(gzip.decompress((run/'run/launch.rc.gz').read_bytes()))
    subprocess.CompletedProcess(['source-field-control'], rc).check_returncode()
    print('Selected/peer/volatile/nested-field fixtures passed on host and KVM', flush=True)




def preflight(tree):
    from tools.kvm_guest import guest
    command(tree/'raw/specialization/preflight', 'assets', ['make', '-f',
        ROOT/'runtime/measure/Makefile', 'T='+str(tree), 'all'])
    work = tree/'inputs/usecases'/SCOPE
    cohort = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    for arm in ARMS:
        raw = tree/'raw/specialization/preflight'/cohort/arm
        files = {'low-level': tree/'inputs/workloads/low-level',
                 'image-link': tree/'toolchain/llvm-bpf/bin/image-link'}
        for path in (work/arm/'package').iterdir():
            if path.is_file():
                files['candidate/'+path.name] = path.resolve()
        launch = chr(10).join([
            'exec 2>/output/controller.stderr', 'set -e',
            '/bin/busybox ln -s busybox /bin/sh',
            '/bin/busybox mkdir -p /tmp /sys/fs/cgroup',
            '/bin/busybox mount -t tmpfs none /tmp',
            '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup',
            '/bin/busybox mkdir /sys/fs/cgroup/selected',
            '/low-level file-read > /output/before.csv', 'set +e',
            '/image-link --result /output/publication.json --cgroup /sys/fs/cgroup/selected /candidate/image.tsv -- /low-level file-read > /output/selected.stdout',
            'rc=$?', 'echo "$rc" > /output/selected.rc',
            '/low-level file-read > /output/after.csv',
            '/bin/busybox dmesg > /output/dmesg', 'exit "$rc"', ''])
        command(raw, 'memory', ['free', '-g'])
        guest(tree/'raw/specialization/staging'/arm, raw, tree/'inputs/native.bzImage',
              files, launch, 'guest', kernel_args='pti=off', retire_staging=True)
        rc = int(gzip.decompress((raw/'guest/selected.rc.gz').read_bytes()))
        subprocess.CompletedProcess(['image-link', arm], rc).check_returncode()
        print(arm, 'live preflight completed', flush=True)


def report(tree):
    rows = []
    work = tree/'inputs/usecases'/SCOPE
    for arm in ARMS:
        raw = tree/'raw/specialization/admission'/arm/'guest/run/objects'
        def read(name):
            return list(csv.DictReader(io.StringIO(gzip.decompress(
                (raw/name).read_bytes()).decode())))
        load = read('loads.csv.gz')[0]
        root = next(row for row in read('objects.csv.gz') if row['index'] == '0')
        manifest = json.loads((work/arm/'admission/manifest.json').read_text())
        admitted = next(row for row in manifest if row['function'] == CONFIG['root'])
        entry = json.loads((work/arm/'package/entries.json').read_text())[0]
        origins = entry['scope_records'][CONFIG['root']]['source_origins'][CONFIG['root']]
        inlined = {row['name'] for row in origins['inlined']}
        rows.append(dict(arm=arm, root=CONFIG['root'], tier=admitted['tier'],
            load_error=load['load_error'], verified_error=load['verified_error'],
            normal_diagnostic=admitted.get('verifier_rejection', {}).get('cause', ''),
            private_bodies=load['bodies'], root_jit_bytes=root['bytes'],
            vfs_read_inlined=int('vfs_read' in inlined),
            shmem_read_inlined=int('shmem_file_read_iter' in inlined)))
    with (HERE/'admission.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(rows), flush=True)


def codegen_probe(tree):
    """Compare backend variants on one current prepared method, without Source rebuilds."""
    from concurrent.futures import ThreadPoolExecutor
    import struct
    from runtime.link.pipeline import emit, BackendFailure, PipelineBug
    from tools.aot.elf import ELF
    from tools.aot.frames import frames
    from tools.aot.link import read_tiers
    from tools.aot.tree import configuration_rung
    root = CONFIG['root']
    work = tree/'inputs/usecases'/SCOPE
    raw = tree/'raw/specialization'/SCOPE/time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    raw.mkdir(parents=True, exist_ok=True)
    # A configuration switch updates Source units before the whole-image
    # census. Package the required original methods from those current units;
    # retained whole-image load.bc can still belong to the previous rung.
    from tools.aot.census import prepare as prepare_census
    import os
    prepared = work/'original-methods'
    methods = {root, *CONFIG.get('adapter', {}).get('members', [])}
    prepare_census(tree/'units', tree/'inputs/native.o', prepared,
        tree/'compiler/census-unit', tree/'compiler/bpf-codegen',
        providers=tree/'inputs/prepared/source-providers.json',
        native_symbols=tree/'inputs/native-callable-symbols.txt',
        selection=methods, jobs=os.cpu_count() or 1)
    originals = {row['function']: prepared/row['id']/'load.bc'
                 for row in read_tiers(prepared/'preparation.csv')}
    source = originals[root]
    unit = source.parent.name
    variants = CONFIG['backend_variants']

    def build_variant(variant):
        name = variant['name']
        out, logs = work/name, raw/name
        out.mkdir(parents=True, exist_ok=True)
        obj = out/'program.o'
        try:
            emit(logs, source, obj, codegen=tree/'compiler/bpf-codegen',
                 source_invariants=True, strip_debug=True,
                 options=['--llvm-option='+option for option in variant['options']])
        except (BackendFailure, PipelineBug) as error:
            return dict(variant=name, status=type(error).__name__, error=str(error), rows=[])
        image = ELF(obj, machine=247)
        sizes = frames(obj)
        rows = []
        for _, function, section, offset, length in image.functions():
            code = image.sections[section].data[offset:offset+length]
            insns = [struct.unpack_from('<BBhi', code, index) for index in range(0, len(code), 8)]
            rows.append(dict(variant=name, function=function, instruction_slots=len(insns),
                frame_loads=sum((op & 7) == 1 and (regs >> 4) == 10 and off < 0
                                for op, regs, off, _ in insns),
                frame_stores=sum((op & 7) in (2, 3) and (regs & 15) == 10 and off < 0
                                 for op, regs, off, _ in insns),
                stack_bytes=sizes.get(function, 0)))
        return dict(variant=name, status='emitted', object=str(obj), rows=rows)

    with ThreadPoolExecutor(max_workers=len(variants)) as pool:
        results = list(pool.map(build_variant, variants))
    record = dict(root=root, unit=unit, source=str(source), configuration=configuration_rung(tree),
        kernel_revision=subprocess.check_output(['git', '-C', ROOT/'kernel', 'rev-parse', 'HEAD'], text=True).strip(),
        revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        results=results, limits='Static BPF slots and frame accesses, not x86 timings, admission or executed speedup.')
    (raw/'results.json').write_text(json.dumps(record, indent=2)+'\n')
    with (raw/'results.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['variant', 'function', 'instruction_slots',
                                'frame_loads', 'frame_stores', 'stack_bytes'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(row for result in results for row in result['rows'])
    for result in results:
        print(json.dumps({**{key:value for key,value in result.items() if key != 'rows'},
                          'root_metrics':[row for row in result['rows'] if row['function'] == root]}), flush=True)
    if any(result['status'] != 'emitted' for result in results):
        raise RuntimeError('backend comparison failed; retained '+str(raw/'results.json'))
    if CONFIG.get('adapter'):
        adapter_probe(tree, raw/'adapter', originals)


def adapter_probe(tree, raw, originals):
    """Compose existing Linux source and shared Source units, then lower both arms."""
    from concurrent.futures import ThreadPoolExecutor
    from runtime.link.source_proposal import prepare as compile_proposal
    from tools.componentizer.native_set.compile_original_unit import frontend_command
    from runtime.native.native_entries import source_type_command
    from tools.aot.tasks import struct_members
    from tools.aot.elf import ELF
    from tools.aot.frames import frames
    spec = CONFIG['adapter']
    root = spec['root']
    work = tree/'inputs/usecases'/SCOPE/'adapter'
    work.mkdir(parents=True, exist_ok=True)
    recipes = [spec['recipe'], *spec.get('sources', [])]

    def capture(item):
        index, recipe = item
        output = work/('frontend.bc' if index == 0 else 'input-'+str(index)+'.bc')
        frontend = frontend_command(tree/'build', Path(recipe), output)
        if index == 0:
            frontend = source_type_command(frontend, [root],
                                           tree/'inputs/source-declarations.so', work)
        command(raw, 'frontend-'+str(index), frontend, cwd=tree/'build')
        return output

    with ThreadPoolExecutor(max_workers=len(recipes)) as pool:
        captured = list(pool.map(capture, enumerate(recipes)))
    # LLVM extraction makes a selected static definition externally visible;
    # ordinary DCE can then retain this proposed operations-table entry.
    command(raw, 'extract', ['llvm-extract-18', '--func='+root, '--recursive',
        '--keep-const-init', work/'frontend.bc', '-o', work/'adapter.bc'])
    providers = json.loads((tree/'inputs/prepared/source-providers.json').read_text())
    members = [tree/'units'/providers['units'][name][0]/'source.bc'
               for name in spec['members']]
    command(raw, 'compose', ['llvm-link-18', work/'adapter.bc', *members, *captured[1:],
                            '-o', work/'composed.bc'])
    wanted = {}
    for structure, field in spec['field_path']:
        wanted.setdefault(structure, []).append(field)
    offsets = struct_members(tree/'inputs/native.vmlinux', wanted)
    path = ','.join(str(offsets[structure+'.'+field]) for structure, field in spec['field_path'])

    def build_arm(arm):
        out, logs = work/arm, raw/arm
        out.mkdir(parents=True, exist_ok=True)
        variant = spec.get('variants', {}).get(arm, {})
        options = ['--share-data']
        if variant.get('inline_chain', True):
            options += ['--inline-internal', '--inline-chain='+root, '--extract-chain']
        if variant.get('specialized', arm == 'specialized'):
            options.append('--constant-field='+':'.join([root, str(spec['argument']), path, spec['value']]))
        try:
            command(logs, 'assume', [tree/'compiler/version-object', work/'composed.bc',
                                    out/'assumed.bc', '', *options])
            command(logs, 'optimize', ['opt-18', '-passes=default<'+variant.get('optimization', 'O2')+'>', out/'assumed.bc',
                                     '-o', out/'source.bc'])
            command(logs, 'disassemble', ['llvm-dis-18', out/'source.bc', '-o', out/'source.ll'])
            entries = compile_proposal(tree, None, [root], out/'proposal',
                                       bitcode=out/'source.bc',
                                       direct_call_closure=variant.get('direct_call_closure', True))
            metrics = []
            objects = {Path(entry['object']) for entry in entries}
            for obj in sorted(objects):
                sizes = frames(obj)
                metrics.extend(dict(function=name, instruction_slots=length//8,
                                    stack_bytes=sizes.get(name, 0))
                               for _, name, _, _, length in ELF(obj, machine=247).functions())
            return dict(arm=arm, status='compiled', entries=entries, metrics=metrics)
        except (subprocess.CalledProcessError, RuntimeError) as error:
            return dict(arm=arm, status='failed', error=str(error))

    with ThreadPoolExecutor(max_workers=len(ARMS)) as pool:
        results = list(pool.map(build_arm, ARMS))
    record = dict(root=root, field_offsets=offsets, inputs=list(map(str, [*members, *captured])),
                  results=results, limits='Compiler construction only; normal admission, per-file publication and paired speed are pending.')
    (raw/'results.json').write_text(json.dumps(record, indent=2)+'\n')
    print(json.dumps({**{key:value for key,value in record.items() if key != 'results'},
                      'results':[{key:value for key,value in result.items() if key != 'entries'}
                                 for result in results]}), flush=True)
    if any(result['status'] != 'compiled' for result in results):
        raise RuntimeError('adapter compilation failed; retained '+str(raw/'results.json'))
    if spec.get('admission', True):
        adapter_admission(tree, work, raw, results, originals)


def adapter_admission(tree, work, raw, results, originals):
    """Package table-only entries with the shared packager and try normal KVM loads."""
    from concurrent.futures import ThreadPoolExecutor
    from runtime.link.pipeline import emit
    from tools.kvm_guest import guest
    from tools import toolchain
    import tempfile
    import sysconfig
    spec = CONFIG['adapter']
    packager = tree/'compiler/native-component'
    command(raw, 'packager-tool', [sys.executable, '-m', 'tools.toolchain',
                                  'native-component', '--output', packager])

    def package_table(result):
        out, logs = work/result['arm'], raw/result['arm']
        source = Path(result['entries'][0]['object']).with_name('load.bc')
        component = dict(id='function:'+spec['root'],
            members=[row['function'] for row in result['metrics']],
            entry_points=[spec['root']], entry_bindings=[],
            operations_tables=[dict(symbol=spec['table'], path='')])
        (out/'component.json').write_text(json.dumps(component)+'\n')
        command(logs, 'table-package', [packager, '--ir', out/'component.json', source,
                                       out/'table.bc'])

    with ThreadPoolExecutor(max_workers=len(results)) as pool:
        list(pool.map(package_table, results))
    # Capture permissions from the unchanged adapter and the shared original
    # method, rather than treating the transformed version as its own source.
    sources = [work/'generic/table.bc']
    sources += [originals[name] for name in spec['members']]

    def original_facts(item):
        index, source = item
        facts = raw/('original-'+str(index)+'.json')
        command(raw, 'original-facts-'+str(index), [tree/'compiler/bpf-codegen',
                '--source-invariant-facts='+str(facts), source])
        return json.loads(facts.read_text())['functions']

    facts = {}
    with ThreadPoolExecutor(max_workers=len(sources)) as pool:
        for module in pool.map(original_facts, enumerate(sources)):
            for name, paths in module.items():
                facts[name] = sorted(set(paths) & set(facts[name]) if name in facts else paths)
    permissions = raw/'original-facts.json'
    permissions.write_text(json.dumps(dict(functions=facts), indent=2)+'\n')
    library = toolchain.path('bpf-codegen').parents[1]/'libbpf-native/libbpf.a'
    command(raw, 'controller-build', ['clang-18', '-O2', '-static', '-pthread',
        '-I'+str(ROOT/'kernel/tools/lib'), '-I'+str(ROOT/'kernel/tools/include/uapi'),
        '-I'+str(ROOT/'kernel/include/uapi'), HERE/'adapter_control.c',
        *[ROOT/'runtime/link'/name for name in
          ('component_version.c', 'kernel_rule.c', 'cgroup_rule.c', 'entry_bpf.c')],
        ROOT/'runtime/tests/component_trace.c',
        ROOT/'tools/componentizer/idioms/field_authority.c',
        ROOT/'tools/componentizer/idioms/field_authority_load.c',
        *(['-DADAPTER_VERIFIER_TRACE', '-Wl,--wrap=bpf_program__set_log_level']
          if spec.get('verifier_trace') else []),
        library, '-lelf', '-lz', '-lzstd',
        '-o', work/'controller'])
    if spec.get('exercise'):
        command(raw, 'observer-build', ['clang-18', '-target', 'bpf', '-O2', '-g',
            '-I/usr/include/'+sysconfig.get_config_var('MULTIARCH'),
            '-I'+str(ROOT/'kernel/tools/lib'), '-I'+str(ROOT/'kernel/tools/include/uapi'),
            '-c', ROOT/'runtime/tests/component_trace.bpf.c', '-o', work/'observer.o'])

    def attempt(result):
        arm = result['arm']
        out, logs = work/arm, raw/arm
        emit(logs/'table-codegen', out/'table.bc', out/'table.o',
             codegen=tree/'compiler/bpf-codegen', strip_debug=True,
             options=(['--source-invariants'] if arm == 'generic' else
                      ['--source-invariants-from='+str(permissions)]))
        files = {'controller':work/'controller', 'candidate.o':out/'table.o'}
        launch = '/controller /candidate.o '+spec['root']+' '+spec['table']+' '+spec['slot']
        if spec.get('exercise'):
            files['observer.o'] = work/'observer.o'
            launch += ' exercise'+(' measure' if spec.get('measure') else '')
        script = ('set -e\n/bin/busybox mount -t tmpfs none /tmp\n'
                  '/controller native > /output/native-cases.csv 2> /output/native-cases.stderr\n'
                  +launch+' > /output/load.csv 2> /output/load.stderr\n')
        with tempfile.TemporaryDirectory(prefix='uc1-adapter-', dir='/var/tmp') as scratch:
            guest(Path(scratch), logs/'admission', tree/'inputs/native.bzImage', files,
                  script,
                  'run', memory_mib=spec.get('guest_memory_mib', 2048), cpus=4, timeout_seconds=180,
                  retire_staging=True)
        run = logs/'admission/run'
        code = int(gzip.decompress((run/'launch.rc.gz').read_bytes()))
        output = gzip.decompress((run/'load.csv.gz').read_bytes()).decode()
        return dict(arm=arm, returncode=code, output=output, raw=str(run))

    with ThreadPoolExecutor(max_workers=len(results)) as pool:
        admissions = list(pool.map(attempt, results))
    (raw/'admission.json').write_text(json.dumps(admissions, indent=2)+'\n')
    print(json.dumps(dict(normal_admission=admissions)), flush=True)
    # Retain every parallel guest's evidence before propagating its failure.
    # Otherwise the queue reports success after a load or execution failure.
    if any(attempt['returncode'] for attempt in admissions):
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--arm')
    parser.add_argument('--config', type=Path, default=HERE/'config.json')
    parser.add_argument('--scope', default='specialization')
    parser.add_argument('--arms')
    parser.add_argument('--verifier-trace', action='store_true',
                        help='Retain instruction diagnostics in the existing probe controller')
    parser.add_argument('phase', choices=('generate', 'package', 'admit', 'control', 'report', 'preflight', 'codegen-probe'))
    args = parser.parse_args()
    tree = args.tree.resolve()
    load(args.config, args.scope, args.arms.split(',') if args.arms else None)
    if args.verifier_trace:
        CONFIG['adapter']['verifier_trace'] = True
    if args.phase == 'generate':
        generate(tree, args.arm)
    elif args.phase == 'package':
        package(tree, args.arm)
    else:
        {'package': package, 'admit': admit, 'control': control, 'report': report,
         'preflight': preflight, 'codegen-probe': codegen_probe}[args.phase](tree)


if __name__ == '__main__':
    main()
