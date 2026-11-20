"""Component failures, private copies and tier attribution use real products."""
from tools import toolchain
import subprocess
import pytest

from runtime.link.components import Components
from tools.eval.whole_image.component_census import compile_catalog, failed_member, function_rows, load_verdict, refresh_attribution


def test_component_object_keeps_entries_and_private_members(tmp_path):
    import json
    from unittest.mock import patch
    from runtime.link import image_source
    legacy_catalog = tmp_path/'legacy-catalog.json'
    Components(dict(components=[])).write(legacy_catalog)
    legacy_recipe = tmp_path/'legacy-recipe.json'
    legacy_recipe.write_text(json.dumps(dict(catalog=str(legacy_catalog),
        driver='driver', packager='packager', resume=True)))
    with patch.object(image_source, 'compile_components', autospec=True) as compile_inputs, \
         patch('sys.argv', ['image_source', '--config', str(legacy_recipe),
                           '--out', str(tmp_path/'legacy-output')]):
        image_source.main()
    assert compile_inputs.call_args.kwargs == dict(driver='driver', packager='packager')
    source = tmp_path/'source.c'
    source.write_text('long helper(long x){long value=1; for(long i=0;i<x;i++) value=(value*33)^i; return value;} '
                      'long first(long x){return helper(x)*3;} '
                      'long second(long x){return helper(x)*5;} '
                      'long unrelated(long x){return x-1;}')
    ir = tmp_path/'source.bc'
    subprocess.run(['clang-18', '-O1', '-g', '-fno-inline', '-emit-llvm', '-c', source, '-o', ir], check=True)
    # The shared version generator's optional closure extraction uses the
    # same installed LLVM pass interface as the whole-closure transform.
    extracted = tmp_path/'extracted.bc'
    subprocess.run([toolchain.path('test-component_link-version_object'), ir, extracted, '',
                    '--extract-chain', '--inline-chain=first'], check=True)
    extracted_ir = subprocess.check_output(['llvm-dis-18', extracted, '-o', '-'], text=True)
    definitions = [line for line in extracted_ir.splitlines() if line.startswith('define ')]
    assert len(definitions) == 2
    assert any('@first(' in line for line in definitions)
    assert any('@helper(' in line for line in definitions)
    component = dict(id='function:first', members=['first', 'second', 'helper'],
                     entry_points=['first', 'second'], replaceable=True)
    failed = dict(id='function:missing', members=['unrelated', 'missing'],
                  entry_points=['unrelated'], replaceable=True)
    output = tmp_path/'output'
    lowering = toolchain.path('test-plan-x86_ir_pass-plugin')
    # Packaging diagnostic only; Native-ABI execution uses the production producer.
    options = dict(jobs=1, window=1, codegen='llc-18',
        extractor=toolchain.path('test-whole_kernel-trusted_component'),
        lowering=['opt-18', '-load-pass-plugin='+str(lowering), '-passes=p-x86-lower,verify',
                  '{input}', '-o', '{output}'],
        transforms=[[toolchain.path('test-component_link-version_object'),
                     '{input}', '{output}', '', '--unroll-count=4'],
                    ['opt-18', '-passes=loop-unroll', '-unroll-runtime',
                     '-unroll-allow-partial', '{input}', '-o', '{output}']],
        storage=['opt-18', '-passes=verify', '{input}', '-o', '{output}'],
        driver=toolchain.path('test-whole_kernel-batch_driver'), packager=toolchain.path('test-component_link-native_component'))
    catalog = Components(dict(components=[component]))
    entries, native = compile_catalog(catalog, ir, output, **options)
    assert len(entries) == 2 and len({entry['object'] for entry in entries}) == 1
    assert not native
    composed = output/'part-0/source/component-0'
    before = subprocess.check_output(['llvm-dis-18', composed/'lowered.bc', '-o', '-'], text=True)
    after = subprocess.check_output(['llvm-dis-18', composed/'transformed-1.bc', '-o', '-'], text=True)
    # The stock compiler changes the private algorithm's loop structure while
    # both entry functions retain ordinary direct calls into that same helper.
    assert after.count('mul ') > before.count('mul ')
    assert after.count('call i64 @helper(') == before.count('call i64 @helper(') == 2
    for member in component['members']:
        assert any(line.startswith('define ') and '@'+member+'(' in line for line in after.splitlines())
    sections = subprocess.check_output(['llvm-readelf-18', '-SW', entries[0]['object']], text=True)
    assert 'component/first' in sections and 'component/second' in sections
    assert 'component/helper' not in sections
    symbols = subprocess.check_output(['llvm-nm-18', entries[0]['object']], text=True)
    assert all(name in symbols for name in ('first', 'second', 'helper'))
    assert 'unrelated' not in symbols
    assert [entry['target'] for entry in entries] == ['first', 'second']
    assert {entry['census_component_index'] for entry in entries} == {0}
    prepared = tmp_path/'runtime'
    prepared.mkdir()
    (prepared/'old-object.o').symlink_to(entries[0]['object'])
    image_source.prepare_components(catalog, entries, native, prepared)
    delivery = json.loads((prepared/'files.json').read_text())
    assert 'object-0.o.gz' in delivery and 'old-object.o' not in delivery
    assert 'image.tsv' in delivery and 'functions.tsv' in delivery
    import gzip
    runtime_object = tmp_path/'runtime.o'
    runtime_object.write_bytes(gzip.decompress((prepared/'object-0.o.gz').read_bytes()))
    runtime_sections = subprocess.check_output(['llvm-readelf-18', '-SW', runtime_object], text=True)
    assert 'component/first' in runtime_sections and 'component/second' in runtime_sections
    assert '.BTF' in runtime_sections and '.debug_info' not in runtime_sections
    assert all(line.split('\t')[0] == 'object-0.o.gz'
               for line in (prepared/'image.tsv').read_text().splitlines())
    # A completed window is reused explicitly, without invoking extraction or
    # lowering again. It keeps its original global component ordinal.
    resumed, refused = compile_catalog(catalog, ir, output, jobs=1, window=1, resume=True)
    assert resumed == entries and refused == native
    # The production window owner archives an interrupted group and compiles
    # it again, retaining both the old object and a fresh usable entry object.
    from pathlib import Path
    object_path = Path(entries[0]['object'])
    (output/'part-0/entries.json').unlink()
    (output/'part-0/native.json').unlink()
    rebuilt, refused = compile_catalog(catalog, ir, output, resume=True, **options)
    assert rebuilt == entries and refused == native
    archived = output/'interrupted-groups/part-0'/object_path.relative_to(output/'part-0')
    assert archived.is_file() and object_path.is_file()
    # Missing source is an extraction pipeline error, not native execution.
    from runtime.link.pipeline import PipelineBug
    missing_output = tmp_path/'missing-output'
    with pytest.raises(PipelineBug, match='extract: pipeline bug'):
        compile_catalog(Components(dict(components=[failed])), ir, missing_output, **options)
    assert 'missing source member' in (missing_output/'part-0/extract.log').read_text()
    # Promoting a private member must rebase its local scopes without cloning
    # compile units reached through a callee inlined from another source file.
    inner, private = tmp_path/'inner.c', tmp_path/'private.c'
    inner.write_text('__attribute__((always_inline)) long inner(long x){return x+7;} '
        '__attribute__((noinline)) long outlined_scalar(long x){return x*3;}')
    private.write_text('extern long inner(long); extern long outlined_scalar(long); extern long native_boundary(long); '
        'static __attribute__((noinline)) long helper(long x){return outlined_scalar(inner(x));} '
        '__attribute__((section("component/root"))) long root(long x){return helper(x)+native_boundary(x);}')
    for source in (inner, private):
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                        source, '-o', source.with_suffix('.bc')], check=True)
    joined, inlined, packaged = (tmp_path/name for name in ('joined.bc', 'inlined.bc', 'packaged.bc'))
    subprocess.run(['llvm-link-18', private.with_suffix('.bc'), inner.with_suffix('.bc'), '-o', joined], check=True)
    subprocess.run(['opt-18', '-passes=always-inline', joined, '-o', inlined], check=True)
    selection = tmp_path/'cross-unit.json'
    selection.write_text(json.dumps(dict(members=['root', 'helper'], entry_points=['root'])))
    subprocess.run([options['packager'], '--ir', selection, inlined, packaged], check=True)
    subprocess.run(['opt-18', '-passes=verify', packaged, '-disable-output'], check=True)
    debug = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
    assert f'filename: "{inner}"' in debug and f'filename: "{private}"' in debug
    assert 'inlinedAt:' in debug
    boundary = next(line for line in debug.splitlines()
                    if line.startswith('declare ') and '@native_boundary(' in line)
    assert 'section ".ksyms"' in boundary
    assert any(line.startswith('define ') and '@outlined_scalar(' in line
               for line in debug.splitlines())
    # Assembly declarations can arrive without source DI. Reuse the physical
    # declaration descriptor so the emitted import still has object BTF.
    opaque = tmp_path/'opaque-import.ll'
    opaque.write_text('target triple = "bpf"\n'
        'declare i64 @native_without_debug(i64)\n'
        'define i64 @root(i64 %x) section "component/root" {\n'
        ' %r = call i64 @native_without_debug(i64 %x)\n ret i64 %r\n}\n')
    selection.write_text(json.dumps(dict(members=['root'], entry_points=['root'])))
    subprocess.run([options['packager'], '--ir', selection, opaque, packaged], check=True)
    subprocess.run(['opt-18', '-passes=verify', packaged, '-disable-output'], check=True)
    description = subprocess.check_output(['llvm-dis-18', packaged, '-o', '-'], text=True)
    declaration = next(line for line in description.splitlines()
                       if line.startswith('declare ') and '@native_without_debug(' in line)
    assert '!dbg' in declaration and 'section ".ksyms"' in declaration


def test_failed_member_makes_entire_component_native_and_retains_proof_failure():
    component = dict(members=['entry', 'private'])
    log = "Validating private() func#2...\n0: (79) r0 = *(u64 *)(r1 +0)\nR1 invalid mem access 'scalar'\n"
    unknown=load_verdict(component,dict(rc=-13),dict(rc=-22),log,
                         'libbpf: failed to resolve extern private')
    assert unknown['tier'] is None
    unknown_rows=list(function_rows([dict(component,id='unresolved')],[unknown]))
    assert all(row['tier'] is None for row in unknown_rows)
    result = load_verdict(component, dict(rc=-13), dict(rc=-95, native_error=-95), log,
                          'upstream JIT returned no image')
    assert result['tier'] == 'native'
    assert result['failure']['verified_failure']['failed_member'] == 'private'
    assert result['failure']['verified_failure']['failure_class'] == 'pointer_provenance'
    assert result['failure']['stage'] == 'trusted_load'
    result['component'] = 'function:entry'
    rows = list(function_rows([dict(component, id='function:entry')], [result]))
    assert [row['tier'] for row in rows] == ['native', 'native']


def test_trusted_is_a_real_successful_load_and_shared_copies_keep_their_tiers():
    component = dict(id='function:a', members=['a', 'private'])
    rejected = dict(rc=-13)
    trusted = load_verdict(component, rejected, dict(rc=0), 'invalid mem access')
    assert trusted['tier'] == 'trusted'
    verified = load_verdict(component, dict(rc=0), None)
    assert verified['tier'] == 'verified'
    second = dict(id='function:b', members=['b', 'private'])
    rows = {r['function']: r for r in function_rows([component, second], [verified, trusted])}
    assert rows['a']['tier'] == 'verified' and rows['b']['tier'] == 'trusted'
    assert rows['private']['tier'] == 'trusted'
    assert rows['private']['copy_tiers'] == dict(verified=1, trusted=1)
    assert failed_member('unrelated debug name', ['a', 'private']) is None
    assert failed_member('unnamed loader failure', ['a']) is None
    assert failed_member('unsupported instruction calling @private()', ['a', 'private']) is None


def test_inlined_member_follows_its_containing_component_load(tmp_path):
    result = load_verdict(dict(members=['entry', 'inlined']),
                          dict(rc=0, resident_functions=['entry']), None)
    assert result['tier'] == 'verified'
    assert result['failure'] is None
    assert result['verified_load']['rc'] == 0
    # Catalog counts describe closures, including shared private copies;
    # a successful load above must not promote other discovered components.
    first = dict(id='function:entry', kind='function', members=['entry', 'inlined'],
                 entry_points=['entry'], private_members=['inlined'], replaceable=True)
    second = dict(first, id='function:peer', members=['peer', 'inlined'],
                  entry_points=['peer'], replaceable=False, boot_only=True)
    table = dict(id='operations:table', kind='operations', members=['a', 'b'],
                 entry_points=['a', 'b'], replaceable=True)
    catalog = Components(dict(components=[first, second, table]))
    catalog.report(tmp_path)
    import csv
    rows = {row['kind']: row for row in catalog.coverage()}
    assert rows['function'] == dict(kind='function', components=2, empty_components=0,
        multi_member_components=2, multi_entry_components=0, functions=3,
        entry_points=2, replaceable_components=1, replaceable_functions=2)
    assert rows['operations']['multi_entry_components'] == 1
    with (tmp_path/'components.csv').open() as stream:
        details = list(csv.DictReader(stream))
    assert [row['id'] for row in details] == [first['id'], second['id'], table['id']]
    assert details[1]['replaceable'] == 'False' and details[1]['boot_only'] == 'True'
    assert details[0]['members'] == '2' and details[0]['private_members'] == '1'
    assert Components.open(tmp_path/'catalog.json.gz').catalog == catalog.catalog
    from importlib import import_module
    # Observation postprocessing must detect both a duplicated live object
    # and a lost application record. These are evidence checks, off the kernel
    # compilation/publication path, not an admission decision.
    runner = import_module('experiments.usecases.component-composition.run')
    subprocess.run(['bash', '-n'], input=runner.launch(1, True)+'\n'+runner.PHASE,
                   text=True, check=True)
    import gzip
    import io
    import json
    out = tmp_path/'continuity'
    (out/'guest').mkdir(parents=True)
    def write(name, text):
        (out/'guest'/(name+'.gz')).write_bytes(gzip.compress(text.encode()))
    phases = ['native-before', 'baseline-0', 'rollback-baseline-0',
              'candidate-0', 'rollback-candidate-0']
    identity = dict(pid='17', start_ns='123', task='101', mm='201', file='301', inode='401',
                    ino='1', mapping='501', sb='601', dev='7', fd='3', ops='701', pages='1')
    def snapshot(phase, record):
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(record), delimiter='\t')
        writer.writeheader()
        writer.writerow(record)
        write(phase+'.objects.tsv', output.getvalue())
    for phase in phases:
        write(phase+'.fd', '3')
        snapshot(phase, identity)
    for phase in ('baseline-0', 'candidate-0'):
        write(phase+'.loader.log', chr(9).join(['control_ns', 'publish', '17'])+chr(10))
        write(phase+'.transaction.json', json.dumps(dict(publication_attempted=True, returncode=0, publication_error=0,
            restoration_error=0, linked_entries=3, restored_entries=3)))
    write('launch.rc', '0')
    write('application.pid', '17')
    write('application.stderr', '')
    write('application.stdout', '\n'.join(phases)+'\n')
    observations = runner.analyze(out, 1)
    assert observations['continuing_reader'] and observations['publications_restored']
    telemetry = runner.loader_observations(chr(10).join([
        'control_ns publish 17', 'control_ns detach -1',
        'program_id_lookup 7 0', 'program_id_lookup 8 -2', 'program_id_lookup 9 -13']))
    assert telemetry['control_ns'] == dict(publish=17, detach=-1)
    assert [row['reachable'] for row in telemetry['program_id_lookups']] == [True, False, None]
    write('candidate-0.transaction.json', json.dumps(dict(publication_attempted=True, returncode=1,
        publication_error=-22, restoration_error=0, linked_entries=0, restored_entries=0)))
    assert not runner.analyze(out, 1)['publications_restored']
    snapshot('candidate-0', dict(identity, file='302', inode='402', mapping='502'))
    assert not runner.analyze(out, 1)['continuing_reader']
    snapshot('candidate-0', identity)
    write('application.stdout', '\n'.join(phases[:-1])+'\n')
    assert not runner.analyze(out, 1)['continuing_reader']


    # The stub may split descriptions into annexes and use implicit register
    # numbers. A vCPU identifier alone does not identify the application.
    from tools.kvm_guest.observation import JitObservation
    observer = JitObservation(tmp_path/'gdb', out)
    documents = {'target.xml': '<target xmlns:xi="http://www.w3.org/2001/XInclude">'
        '<feature><reg name="rax" bitsize="64" regnum="7"/></feature>'
        '<xi:include href="segments.xml"/></target>',
        'segments.xml': '<feature><reg name="gs_base" bitsize="64"/></feature>'}
    commands = []
    task_pointer = 0x501
    kernel_gs = observer.page_offset_base + 0x1000
    def request(command):
        commands.append(command)
        if command == 'qSupported':
            return 'qXfer:features:read+'
        if command.startswith('qXfer:features:read:'):
            name, interval = command.split(':')[3:]
            offset = int(interval.split(',')[0], 16)
            data = documents[name][offset:offset+17]
            return ('l' if offset+len(data) == len(documents[name]) else 'm')+data
        if command == 'p8':
            return kernel_gs.to_bytes(8, 'little').hex()
        if command == 'Qqemu.PhyMemMode:0':
            return 'OK'
        assert command == f'm{kernel_gs+0x20:x},8'
        return task_pointer.to_bytes(8, 'little').hex()
    observer.request = request
    observer.task_context = dict(percpu_offset=0x20, expected_task=task_pointer, expected_pid=17)
    row = {}
    observer.observe_task(row)
    assert row['current_task_slot'] == kernel_gs+0x20 and row['task_matches_application']
    task_pointer = 0x502
    observer.observe_task(row)
    assert not row['task_matches_application']
    assert commands.count('qSupported') == 1


def test_llvm_names_the_private_member_whose_codegen_failed():
    diagnostic = 'LLVM ERROR: Cannot select: i32 = cttz\nIn function: private\n'
    assert failed_member(diagnostic, ['entry', 'private']) == 'private'
    assert failed_member("func 'private' size 1 must be 8", ['entry', 'private']) == 'private'


def test_production_loader_builds_without_the_publication_entry_point(tmp_path):
    from tools.eval.whole_image.component_census import build_loader
    loader=build_loader({},tmp_path)
    result = subprocess.run([loader], capture_output=True)
    assert result.returncode == 2
    assert b'component-load PLAN PREFIX' in result.stderr


def test_a_stated_scalar_global_becomes_a_constant_in_the_body(tmp_path):
    # A configuration value is a scalar global the body reads at run time
    # (init_on_alloc is a volatile read of one). A per-process configuration
    # version is that read folded to a constant, so the check is on the body:
    # no read of the global survives, and the stated value appears.
    source = tmp_path/'config.c'
    source.write_text('volatile int setting; extern int other; '
                      'int read_setting(int fallback){'
                      'if(setting) return 7; return fallback?other:0;}')
    ir = tmp_path/'config.bc'
    subprocess.run(['clang-18', '-O1', '-g', '-fno-inline', '-emit-llvm', '-c',
                    source, '-o', ir], check=True)
    generator = toolchain.path('test-component_link-version_object')
    folded = tmp_path/'folded.bc'
    result = subprocess.run([generator, ir, folded, '', '--constant-global=setting:1'],
                            capture_output=True, text=True, check=True)
    assert 'ASSUMED_GLOBAL setting 1' in result.stderr
    body = subprocess.check_output(['llvm-dis-18', folded, '-o', '-'], text=True)
    assert 'load volatile i32, ptr @setting' not in body
    # The generator states the value; the ordinary optimizer folds it into
    # the body, and the surviving read of the unrelated global proves only
    # the named value was folded.
    assert 'select i1 %2, i32 %5, i32 7' in body
    optimized = tmp_path/'optimized.bc'
    subprocess.run(['opt-18', '-passes=default<O2>', folded, '-o', optimized], check=True)
    assert 'ret i32 7' in subprocess.check_output(
        ['llvm-dis-18', optimized, '-o', '-'], text=True)
    assert 'load i32, ptr @other' in body
    rejected = subprocess.run([generator, ir, tmp_path/'rejected.bc', '',
                               '--constant-global=missing:1'], capture_output=True, text=True)
    assert rejected.returncode == 2 and 'invalid scalar global assumption' in rejected.stderr


def test_a_configuration_fold_changes_the_decision_the_body_makes(tmp_path):
    # Case study 1 binds vm.mmap_min_addr per process through cap_mmap_addr,
    # whose body is `if (addr < dac_mmap_min_addr) {capability check}`. The
    # claim rests on the fold changing that comparison, so the check is the
    # comparison itself: 0 admits every address, a positive value takes the
    # capability path for anything below it.
    source = tmp_path/'cap.c'
    source.write_text(
        'extern unsigned long dac_mmap_min_addr; extern int deny(void); '
        'int cap_mmap_addr(unsigned long addr){'
        'if (addr < dac_mmap_min_addr) return deny(); return 0;}')
    ir = tmp_path/'cap.bc'
    subprocess.run(['clang-18', '-O1', '-g', '-fno-inline', '-emit-llvm', '-c',
                    source, '-o', ir], check=True)
    generator = toolchain.path('test-component_link-version_object')
    comparisons = {}
    for value in (0, 4096):
        folded = tmp_path/('folded-%d.bc' % value)
        subprocess.run([generator, ir, folded, '',
                        '--constant-global=dac_mmap_min_addr:%d' % value],
                       capture_output=True, text=True, check=True)
        optimized = tmp_path/('optimized-%d.bc' % value)
        subprocess.run(['opt-18', '-passes=default<O2>', folded, '-o', optimized],
                       check=True)
        comparisons[value] = subprocess.check_output(
            ['llvm-dis-18', optimized, '-o', '-'], text=True)
    # Zero: the comparison is constant, so the body always returns 0 and the
    # capability call is gone. A positive value keeps the check.
    assert 'call i32 @deny' not in comparisons[0]
    assert 'ret i32 0' in comparisons[0]
    # A positive value keeps a real comparison against that value; the
    # optimizer states it as the right-hand operand.
    assert 'call i32 @deny' in comparisons[4096]
    assert 'icmp ult i64 %0, 4096' in comparisons[4096]
    assert 'icmp' not in comparisons[0].split('define')[1].split('ret i32 0')[0]



def test_a_folded_panic_switch_makes_the_warning_fatal(tmp_path):
    # Case study 1's debug arm binds panic_on_warn to one process. The claim
    # ("the inspected process's warning ends that boot, the peer's only
    # logs") rests on the fold removing the switch, so the check is the body
    # the fold produces: the global's read is gone and the comparison is on
    # the stated constant.
    source = tmp_path/'panic.c'
    source.write_text('int panic_on_warn; extern void panic(const char*, ...); '
                      'void check_panic_on_warn(const char *origin){'
                      'if(panic_on_warn) panic("%s", origin);}')
    ir = tmp_path/'panic.bc'
    subprocess.run(['clang-18', '-O1', '-g', '-fno-inline', '-emit-llvm', '-c',
                    source, '-o', ir], check=True)
    generator = toolchain.path('test-component_link-version_object')
    bodies = {}
    for value in (0, 1):
        folded = tmp_path/('folded-%d.bc' % value)
        result = subprocess.run([generator, ir, folded, '',
                                 '--constant-global=panic_on_warn:%d' % value],
                                capture_output=True, text=True, check=True)
        assert 'ASSUMED_GLOBAL panic_on_warn %d' % value in result.stderr
        bodies[value] = subprocess.check_output(
            ['llvm-dis-18', folded, '-o', '-'], text=True
        ).split('define')[1].split('}')[0]
    assert 'load i32, ptr @panic_on_warn' not in bodies[0]
    assert 'load i32, ptr @panic_on_warn' not in bodies[1]
    assert 'icmp eq i32 0, 0' in bodies[0]
    assert 'icmp eq i32 1, 0' in bodies[1]
    assert 'call void (ptr, ...) @panic' in bodies[0]
    assert 'call void (ptr, ...) @panic' in bodies[1]


def test_measurement_timeout_is_not_a_verifier_rejection():
    timeout = dict(rc=None, outcome='timeout', diagnostic='host deadline')
    result = load_verdict(dict(members=['entry', 'private']), timeout, dict(rc=0))
    assert result['tier'] == 'trusted'
    assert result['failure']['failure_class'] == 'verified_load_timeout'
    assert result['failure']['failed_member'] is None
    assert result['verified_load']['rc'] is None
    unknown=load_verdict(dict(members=['entry']),timeout,timeout)
    assert unknown['tier'] is None
    assert unknown['failure']['failure_class']=='trusted_load_timeout'


def test_saved_attribution_keeps_named_body_evidence_and_removes_container_guesses():
    component = dict(members=['entry', 'private'])
    proof = dict(stage='verifier', failed_member='private', failure_class='other',
                 diagnostic="R1 invalid mem access 'scalar'")
    failure = dict(stage='trusted_load', failed_member='entry', failure_class='other',
                   diagnostic='libbpf: failed to resolve extern outside', verified_failure=proof)
    refresh_attribution(component, failure)
    assert failure['failed_member'] is None
    assert failure['failure_class'] == 'unresolved_symbol'
    assert proof['failed_member'] == 'private'
    assert proof['failure_class'] == 'pointer_provenance'


@pytest.mark.parametrize('outcome', ['timeout', 'kernel_fault'])
def test_interrupted_load_keeps_other_components_and_tries_trusted_in_a_fresh_guest(tmp_path, monkeypatch, outcome):
    import re
    import time
    from tools.eval.whole_image import component_census as census
    calls = []
    class Process:
        terminated = False
        def terminate(self):
            self.terminated = True
    def guest(work, output, image, files, launch, label, **options):
        calls.append(label)
        if len(calls) == 1:
            process = Process()
            options['on_serial'](process, b'\x1bc\x1b[2JCENSUS_LOAD 0 verified\n')
            if outcome == 'timeout':
                time.sleep(.05)
                assert process.terminated
            else:
                census.packed(output/(label+'-serial.log.gz'),
                              b'BUG: TASK stack guard page was hit\nOops: stack guard page\n')
            raise RuntimeError('guest incomplete')
        census.packed(output/label/'launch.rc.gz', b'0')
        for index, tier in re.findall(r'echo CENSUS_LOAD (\d+) (verified|trusted)', launch):
            census.packed(output/label/f'{index}.{tier}.json.gz', b'{"rc":0}')
            census.packed(output/label/f'{index}.{tier}.functions.json.gz', b'[]')
            for kind in ('libbpf', 'verifier'):
                census.packed(output/label/f'{index}.{tier}.{kind}.gz', b'')
    monkeypatch.setattr(census, 'guest', guest)
    prepared_targets = []
    def prepare(entries, directory):
        prepared_targets.extend(entry['target'] for entry in entries)
        assert all(entry['target'] in {'a', 'b'} for entry in entries)
    monkeypatch.setattr(census, 'prepare', prepare)
    (tmp_path/'kvm').mkdir()
    components = [dict(members=['a'], entry_points=['a'], entry_bindings=[
                      dict(function='a', target='first_alias'), dict(function='a', target='a')]),
                  dict(members=['b', 'private'], entry_points=[])]
    result = census.measure_batch(components, {0: [dict(target='a')], 1: [dict(target='b')]},
                                  [0, 1], tmp_path/'loader', tmp_path/'image', tmp_path,
                                  tmp_path, 'test', load_timeout=.01)
    assert len(calls) == 3
    assert result[0]['tier'] == 'trusted'
    assert result[0]['failure']['failure_class'] == 'verified_load_'+outcome
    assert result[1]['tier'] == 'verified'
    assert set(prepared_targets) == {'a', 'b'}
