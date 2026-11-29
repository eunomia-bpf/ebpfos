"""Normal verifier acceptance and privileged retry in one entry transaction."""
import gzip
import csv
import json
from pathlib import Path
import subprocess

import pytest

from runtime.link.image import prepare, pack_object
from tools.aot.elf import ELF
from runtime.link.pipeline import emit
from tools.kvm_guest import guest


@pytest.mark.guest
def test_koperation_names_relocate_against_each_running_image(request, tmp_path):
    """Foreign numeric IDs and embedded payload IDs follow the retained name."""
    from concurrent.futures import ThreadPoolExecutor
    from tools import toolchain
    from tests.toolchain import ROOT
    supplied = request.config.getoption('--runtime-tree')
    if not supplied:
        pytest.skip('provide --runtime-tree for the shared persistent tree')
    tree = Path(supplied)
    work = tree/'inputs/koperation-rebinding'
    work.mkdir(parents=True, exist_ok=True)
    library, codegen = toolchain.path('libbpf'), toolchain.path('bpf-codegen')
    source = work/'entry.c'
    source.write_text('''__attribute__((section("syscall"))) int entry(void *ctx) {
 asm volatile(".byte 0xb7,0x31,0,0,0,0,0,0,0x85,0x40,0,0,1,0,0,0" ::: "r0", "memory");
 asm volatile(".byte 0xb7,0x32,0x10,0,0,0,0,0,0x85,0x40,0,0,1,0,0,0" ::: "r0", "memory");
 return 17;
}
char LICENSE[] __attribute__((section("license"))) = "GPL";
''')
    ir = work/'entry.ll'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-S', '-emit-llvm',
                    '-c', source, '-o', ir], check=True)
    lines = ir.read_text().replace('attributes #2 = { nounwind }',
                  'attributes #2 = { nounwind "ebpfos.koperation.func"="1" }').splitlines()
    call = 0
    for index, line in enumerate(lines):
        if 'call void asm sideeffect' in line:
            lines[index] += ', !ebpfos.koperation.payload !'+str(999001+call)
            call += 1
    assert call == 2
    ir.write_text('\n'.join(lines)+'\n')
    # ID 1 belongs to the fixture's foreign graph, not either running kernel.
    with ir.open('a') as stream:
        stream.write('\n!ebpfos.koperation.bindings = !{!999000}\n'
                     '!999000 = !{!"compiler_barrier", i32 1}\n'
                     '!999001 = !{i64 1}\n!999002 = !{i64 258}\n')
    bindings = work/'native-bindings.csv'
    bindings.write_text(subprocess.check_output([toolchain.path('koperation-ids'), tree/'inputs/native.vmlinux'],
                        input='1\tcompiler_barrier\n', text=True))
    prepared_id = int(next(csv.DictReader(bindings.open()))['new_id'])
    assert prepared_id > 1
    obj, stripped = work/'entry.o', work/'unbound.o'
    emit(work, ir, obj, codegen=codegen, options=('--koperation-bindings='+str(bindings),))
    subprocess.run(['llvm-objcopy-18', '--remove-section=.BPF.koperations', obj, stripped], check=True)
    for name, binary in (('bound', obj), ('unbound', stripped)):
        prepare([dict(object=str(binary), program='entry', target='entry', tier='trusted')],
                work/name, pack_objects=True)
    harness = work/'check.c'
    harness.write_text('#define main image_link_main\n#include '+json.dumps(str(ROOT/'runtime/link/image_link.c'))+
                      '\n#undef main\n#include <assert.h>\n'+r'''
int main(int argc, char **argv) {
 struct btf *types = NULL;
 assert(argc == 2 && !read_plan(argv[1]));
 char *slash = strrchr(argv[1], '/');assert(slash);*slash = 0;assert(!chdir(argv[1]));
 source_fd = source_btf(NULL, &types);assert(source_fd >= 0);source_types = types;
 int rc = load_object(objects);
 if (rc) {printf("{\"load_error\":%d}\n", rc);return 0;}
 int target = btf__find_by_name_kind(types, "bpf_ebpfos_kop_compiler_barrier", BTF_KIND_FUNC);
 assert(target > 1);
 struct bpf_program *program = bpf_object__find_program_by_name(objects->bpf, "entry");
 const struct bpf_insn *insns = bpf_program__insns(program);unsigned calls = 0;
 for (size_t i = 1; i < bpf_program__insn_cnt(program); ++i) {
  if (insns[i].code != (BPF_JMP | BPF_CALL) || insns[i].src_reg != BPF_PSEUDO_KOP_CALL) continue;
  const struct bpf_insn *side = &insns[i-1];
  uint64_t payload = side->dst_reg | ((uint64_t)(uint16_t)side->off << 4) | ((uint64_t)(uint32_t)side->imm << 20);
  if (insns[i].imm != target) {
   puts("{\"load_error\":0,\"wrong_operation\":true}");return 0;
  }
  assert(payload == (calls ? ((uint64_t)target << 8) | 2 : (uint64_t)target));++calls;
 }
 assert(calls == 2);
 struct bpf_test_run_opts run = {.sz=sizeof(run)};
 assert(!bpf_prog_test_run_opts(entries[0].fd, &run) && run.retval == 17);
 struct bpf_prog_load_opts opts = {.sz=sizeof(opts)};
 int clone = bpf_program__clone(program, &opts);assert(clone >= 0);
 assert(!bpf_prog_test_run_opts(clone, &run) && run.retval == 17);close(clone);
 printf("{\"load_error\":0,\"calls\":%u,\"target_id\":%d,\"return_value\":%u}\n", calls, target, run.retval);
 return 0;
}
''')
    checker = work/'check'
    subprocess.run(['cc', '-O2', '-static', '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections',
                    '-I'+str(library.parent.parent/'uapi'), '-I'+str(ROOT/'kernel/tools/lib'),
                    '-I'+str(ROOT/'kernel/tools/include/uapi'), '-I'+str(ROOT/'kernel/include/uapi'),
                    harness, ROOT/'runtime/link/entry_bpf.c', ROOT/'runtime/link/kernel_rule.c',
                    ROOT/'runtime/link/cgroup_rule.c', library, '-lelf', '-lz', '-lzstd', '-pthread', '-o', checker], check=True)
    files = {'check': checker}
    for name in ('bound', 'unbound'):
        files.update({name+'/'+p.name: p for p in (work/name).iterdir() if p.is_file()})
    output = request.config.getoption('--guest-results')

    def run_image(image):
        guest(tmp_path/image, output, tree/('inputs/'+image+'.bzImage'), files,
              '/check /unbound/image.tsv > /output/unbound.txt 2>/output/unbound.stderr\n'
              'echo $? > /output/unbound.rc\n'
              '/check /bound/image.tsv > /output/bound.txt 2>/output/bound.stderr\n'
              'echo $? > /output/bound.rc\n',
              'kop-rebind-'+image, memory_mib=2048, timeout_seconds=180, retire_staging=True)
        raw = output/('kop-rebind-'+image)
        def read(name):
            return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
        assert read('unbound.rc').strip() == read('bound.rc').strip() == '0', read('bound.stderr')
        unbound = json.loads(read('unbound.txt').splitlines()[-1])
        bound = json.loads(read('bound.txt').splitlines()[-1])
        assert bound['load_error'] == 0 and bound['calls'] == 2 and bound['return_value'] == 17
        if prepared_id == bound['target_id']:
            assert unbound['load_error'] == 0 and unbound['return_value'] == 17
        else:
            assert unbound['load_error'] < 0 or unbound.get('wrong_operation') is True
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(run_image, ('native', 'aot')))


@pytest.mark.guest
def test_failed_object_does_not_abort_later_loads(request, tmp_path):
    """Keep actual failed definitions while publishing independent siblings."""
    from concurrent.futures import ThreadPoolExecutor
    from runtime.native.native_build import observer_module
    from tools import toolchain
    supplied = request.config.getoption('--runtime-tree')
    if not supplied:
        pytest.skip('provide --runtime-tree for the shared persistent tree')
    tree = Path(supplied)
    work = tree/'inputs/image-load-continuation'
    work.mkdir(parents=True, exist_ok=True)
    loader = toolchain.path('image-link')
    fixture = observer_module(tree/'build', tree/'kernel', tree/'runtime-observer',
                              pahole=Path(__file__).resolve().parents[2]/'scripts/pahole-globals.sh')

    def compile_object(name):
        source, ir, obj = (work/(name+suffix) for suffix in ('.c', '.bc', '.o'))
        declaration = ('extern long ebpfos_missing_load_fixture __attribute__((section(".ksyms")));\n'
                       if name == 'bad' else
                       'extern long ebpfos_missing_callable(long) __attribute__((section(".ksyms")));\n'
                       if name == 'bad_fn' else '')
        source.write_text(declaration +
                          f'__attribute__((noinline)) long entry_target_{name}(long x) {{ return '+
                          ('ebpfos_missing_load_fixture;' if name == 'bad' else
                           'ebpfos_missing_callable(x);' if name == 'bad_fn' else
                           f'x+{301 if name == "a" else 402};') + '}\n'+
                          f'__attribute__((section("component/{name}"))) int load_{name}(unsigned long *ctx) '+
                          f'{{ return entry_target_{name}(ctx[0]); }}\n'+
                          'char LICENSE[] __attribute__((section("license"))) = "GPL";\n')
        subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                        '-c', source, '-o', ir], check=True)
        emit(work, ir, obj, codegen='llc-18', name='codegen-'+name)
        return dict(object=str(obj), program='load_'+name, target='entry_target_'+name,
                    tier='trusted', members=['entry_target_'+name])

    with ThreadPoolExecutor(max_workers=4) as pool:
        a, b, bad, bad_fn = list(pool.map(compile_object, ('a', 'b', 'bad', 'bad_fn')))
    malformed = work/'malformed.o'
    # Prepare normal frame metadata before corrupting the transported ELF.
    malformed.write_bytes(Path(a['object']).read_bytes())
    broken = dict(object=str(malformed), program='load_broken', target='broken_definition',
                  tier='trusted', members=['broken_definition'])
    files = {'image-link': loader, 'fixture.ko': fixture}
    # read_plan prepends objects: malformed -> good a -> unresolved -> good b.
    for name, entries in (('partial', [b, bad, a, broken]), ('all-failed', [bad, broken])):
        bundle = work/name
        prepare(entries, bundle)
        files.update({name+'/'+p.name: p for p in bundle.iterdir() if p.is_file()})
    from runtime.link.image import link_objects
    mixed = link_objects([a, bad_fn, b], work/'joined', linker=toolchain.path('elf-link'), jobs=3)
    bundle = work/'mixed'
    prepare(mixed, bundle)
    files.update({'mixed/'+p.name: p for p in bundle.iterdir() if p.is_file()})
    malformed.write_bytes(b'invalid ELF\n')
    launch = '''set -e
/bin/busybox insmod /fixture.ko
/bin/busybox cat /proc/entry_link_probe > /output/before.txt
set +e
/image-link --result /output/partial.json --module entry_link_fixture /partial/image.tsv -- /bin/busybox sh -c '/bin/busybox cat /proc/entry_link_probe > /output/partial.txt' > /output/partial.stdout 2> /output/partial.stderr
echo $? > /output/partial.rc
/image-link --result /output/all-failed.json --module entry_link_fixture /all-failed/image.tsv -- /bin/busybox touch /output/unexpected-workload > /output/all-failed.stdout 2> /output/all-failed.stderr
echo $? > /output/all-failed.rc
/image-link --result /output/mixed.json --module entry_link_fixture /mixed/image.tsv -- /bin/busybox sh -c '/bin/busybox cat /proc/entry_link_probe > /output/mixed.txt' > /output/mixed.stdout 2> /output/mixed.stderr
echo $? > /output/mixed.rc
set -e
/bin/busybox cat /proc/entry_link_probe > /output/restored.txt
'''
    output = request.config.getoption('--guest-results')
    guest(tmp_path, output, tree/'inputs/native.bzImage', files, launch,
          'load-continuation', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    raw = output/'load-continuation'

    def read(name):
        return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()

    assert read('launch.rc').strip() == '0'
    assert read('before.txt') == read('restored.txt') == '8,11,1\n'
    assert read('partial.txt') == '308,411,1\n'
    for name in ('partial', 'all-failed'):
        result = json.loads(read(name+'.json'))
        assert read(name+'.rc').strip() == '1'
        assert result['returncode'] < 0
        rows = {r['function']: r for r in result['functions']}
        for failed in ('broken_definition', 'entry_target_bad'):
            load = rows[failed]['copies'][0]['load']
            assert rows[failed]['tier'] == 'pipeline_bug'
            assert load['load_error'] < 0 and load['object']
            assert load['program_id'] == 0 and load['publication'] is None
            if failed == 'entry_target_bad':
                assert 'ebpfos_missing_load_fixture' in load['load_rejection']
        assert result['publication_attempted'] == (name == 'partial')
        assert result['linked_entries'] == result['restored_entries'] == (2 if name == 'partial' else 0)
        if name == 'partial':
            for good in ('entry_target_a', 'entry_target_b'):
                load = rows[good]['copies'][0]['load']
                assert load['load_error'] == 0 and load['program_id'] > 0
                assert load['publication'] == dict(mechanism='entry_link', published=True, restored=True)
    assert not (raw/'unexpected-workload.gz').exists()
    result = json.loads(read('mixed.json'))
    assert read('mixed.rc').strip() == '1' and read('mixed.txt') == '308,411,1\n'
    assert result['returncode'] < 0 and result['linked_entries'] == result['restored_entries'] == 2
    rows = {r['function']: r for r in result['functions']}
    failed = rows['entry_target_bad_fn']['copies'][0]['load']
    assert failed['load_error'] < 0 and failed['program_id'] == 0 and failed['load_rejection']
    assert rows['entry_target_bad_fn']['tier'] == 'pipeline_bug'
    for good in ('entry_target_a', 'entry_target_b'):
        load = rows[good]['copies'][0]['load']
        assert load['load_error'] == 0 and load['program_id'] > 0
        assert load['publication'] == dict(mechanism='entry_link', published=True, restored=True)


@pytest.mark.guest
@pytest.mark.parametrize('outcome', ['success', 'failed-workload', 'failed-publication'])
def test_verifier_first_transaction(request, tmp_path, outcome):
    supplied = request.config.getoption('--image-link-inputs')
    if not supplied:
        pytest.skip('provide --image-link-inputs for prepared image-link fixtures')
    inputs = Path(supplied)
    source = tmp_path/'tiers.c'
    source.write_text('''
extern void ebpfos_native_entry_functions __attribute__((section(".ksyms")));
extern void ebpfos_native_entry_offsets __attribute__((weak, section(".ksyms")));
extern void __libbpf_absent_weak __attribute__((weak, section(".ksyms")));
__attribute__((noinline)) long entry_target_a(long x) {
    volatile unsigned long strong = (unsigned long)&ebpfos_native_entry_functions;
    volatile unsigned long weak = (unsigned long)&ebpfos_native_entry_offsets;
    volatile unsigned long absent = (unsigned long)&__libbpf_absent_weak;
    return x+301+!strong+!weak+!!absent;
}
__attribute__((noinline)) long entry_target_b(long x) {
    if (x==0x12345678) return *(volatile long *)x;
    return x+402;
}
__attribute__((section("component/a"))) int load_a(unsigned long *ctx) { return entry_target_a(ctx[0]); }
__attribute__((section("component/init"))) int load_init(unsigned long *ctx) { return entry_target_a(ctx[0]); }
__attribute__((section("component/b"))) int load_b(unsigned long *ctx) { return entry_target_b(ctx[0]); }
char LICENSE[] __attribute__((section("license"))) = "GPL";
''')
    obj = tmp_path/'tiers.o'
    ir = tmp_path/'tiers.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                    '-c', source, '-o', ir], check=True)
    emit(tmp_path, ir, obj, codegen='llc-18')
    bundle = tmp_path/'image'
    bundle.mkdir()
    (bundle/'native.json').write_text(json.dumps([dict(members=['native_only'], reason='not lowerable')]))
    entries = ([dict(object=str(obj), program='load_'+name, target='entry_target_'+name,
                  tier='auto', members=['entry_target_'+name]) for name in ('a', 'b')] +
            [dict(object=str(obj), program='load_init', target='entry_version_a1', tier='auto',
                  source_sections=['.init.text'], members=['retired_init'])])
    if outcome != 'failed-publication':
        # The same callable also has an unbound candidate copy. Its distinct
        # target must survive even when both opaque scope records are equal.
        entries[0]['members'].append('shared_copy')
        entries.append(dict(object=str(obj), program='load_a', target='entry_version_a1',
                            text_target=False, tier='auto', members=['shared_copy']))
    scopes = {entry['members'][0]: dict(source_note='scope \u03bb\n"', nested=[1, None, {'copy': entry['program']}])
              for entry in entries}
    for entry in entries:
        entry['scope_records'] = {name: scopes[name] for name in entry['members']}
    publication = [dict(entry, target='entry_bad_version') if entry['program'] == 'load_b'
                   and outcome == 'failed-publication' else entry for entry in entries]
    prepare(publication, bundle, pack_objects=outcome != 'failed-publication')
    if outcome != 'failed-publication':
        packed = bundle/'object-0.o.gz'
        original = obj.read_bytes()
        packed_bytes = gzip.decompress(packed.read_bytes())
        source_elf, runtime_elf = ELF(original, machine=247), ELF(packed_bytes, machine=247)
        assert any(section.name.startswith('.debug') for section in source_elf.sections)
        assert not any(section.name.startswith(('.debug', '.rel.debug', '.rela.debug'))
                       for section in runtime_elf.sections)
        retained = []
        for elf in (source_elf, runtime_elf):
            retained.append([(section.name, section.data, section.header[5],
                              elf.sections[section.header[6]].name if section.header[2] & 128 else None)
                             for section in elf.sections if section.header[1] not in (4, 9) and
                             (section.header[2] & 2 or section.name in ('.BTF', '.BTF.ext', '.stack_sizes'))])
        assert retained[0] == retained[1]
        assert len(packed_bytes) < len(original)
        assert obj.read_bytes() == original
        compact = tmp_path/'compact.o'
        pack_object(obj, compact, compress=False)
        assert compact.read_bytes() == packed_bytes
        pack_object(compact, compact, compress=False)
        assert compact.read_bytes() == packed_bytes
        if outcome == 'success':
            previous = packed.stat().st_mtime_ns
            prepare(entries, bundle, pack_objects=True)
            assert packed.stat().st_mtime_ns == previous
            with packed.open('r+b') as stream:
                stream.truncate(packed.stat().st_size//2)
            prepare(entries, bundle, pack_objects=True)
            assert gzip.decompress(packed.read_bytes()) == packed_bytes
            packed.write_bytes(gzip.compress(original, compresslevel=1, mtime=0))
            prepare(entries, bundle, pack_objects=True)
            assert gzip.decompress(packed.read_bytes()) == packed_bytes
            # The compiler retains raw compact ELF; load that format too.
            prepare([dict(entry, object=str(compact)) for entry in publication], bundle)
    metadata = bundle/'functions.tsv'
    metadata.write_bytes(metadata.read_bytes().rstrip(b'\n').replace(b'\n', b'\r\n'))
    files = {'image-link': Path(request.config.getoption('--tier-loader')), 'fixture.ko': inputs/'fixture.ko'}
    files.update({'image/'+p.name: p for p in bundle.iterdir()})
    if outcome == 'failed-publication':
        # Keep a loaded-but-unbindable transaction in the same failure control.
        # It must differ from the actual kernel publication refusal below.
        missing = tmp_path/'missing-target'
        prepare([dict(entry, target='entry_missing_target') if entry['program'] == 'load_b'
                 else entry for entry in entries], missing)
        files.update({'missing-target/'+p.name: p for p in missing.iterdir()})
    output = request.config.getoption('--guest-results')/outcome
    workload = '/bin/busybox cat /proc/entry_link_probe > /output/linked.txt'
    if outcome == 'failed-workload':
        workload += '; exit 7'
    launch = '''set -e
/bin/busybox insmod /fixture.ko
/bin/busybox ls /sys/kernel/btf > /output/source-btf-names.txt
/bin/busybox cat /proc/entry_link_probe > /output/native.txt
set +e
'''
    if outcome == 'failed-publication':
        launch += ('/image-link --result /output/binding.json --module entry_link_fixture '
                   '/missing-target/image.tsv -- /bin/busybox true '
                   '> /output/binding.stdout 2> /output/binding.stderr\n'
                   'echo $? > /output/binding.rc\n')
    launch += f"/image-link --result /output/tiers.json --module entry_link_fixture /image/image.tsv -- /bin/busybox sh -c '{workload}' > /output/owner.stdout 2> /output/owner.stderr\n" + '''echo $? > /output/owner.rc
set -e
/bin/busybox cat /proc/entry_link_probe > /output/restored.txt
'''
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image'), files,
          launch, 'tiers', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    def read(name):
        return gzip.decompress((output/'tiers'/(name+'.gz')).read_bytes()).decode()
    assert read('launch.rc').strip() == '0', read('owner.stderr')
    result = json.loads(read('tiers.json'))
    assert result['restoration_error'] == 0
    for function in result['functions']:
        if function['function'] in scopes:
            assert function['copies'][0]['scope_record'] == scopes[function['function']]
    if outcome == 'failed-publication':
        binding = json.loads(read('binding.json'))
        # One unbindable target is that definition's result, not the batch's:
        # the other two programs still link and restore, and the receipt names
        # the unbound target's own error (2026-11-15: a whole piece of 924
        # definitions published nothing because one target was unbound).
        assert binding['returncode'] == -2, read('binding.stderr')
        assert read('binding.rc').strip() != '0'
        assert binding['publication_attempted'] is True
        assert binding['publication_error'] == binding['restoration_error'] == 0
        assert binding['linked_entries'] == binding['restored_entries'] == 2
        assert sum(binding['loaded_programs'].values()) == 3
        assert binding['pipeline_bugs'] == 0
        loaded = {f['function']: f['copies'][0]['load'] for f in binding['functions'] if 'load' in f['copies'][0]}
        assert loaded['entry_target_a']['target_binding'] == dict(error=0)
        assert loaded['entry_target_b']['target_binding'] == dict(error=-2)
        assert loaded['retired_init']['target_binding'] is None
        for name, load in loaded.items():
            assert load['program_id'] > 0
            if name == 'entry_target_b':
                # Unbound: no publication of its own; its error says why.
                assert load['publication'] is None
            else:
                assert load['publication']['mechanism'] == 'entry_link'
                assert load['publication']['published'] is True
        assert result['publication_attempted'] is True
        assert result['publication_error'] < 0
        assert read('owner.rc').strip() != '0', read('owner.stderr')
        assert result['returncode'] != 0
        assert result['linked_entries'] == result['restored_entries'] == 0
        assert not (output/'tiers'/'linked.txt.gz').exists()
        assert read('native.txt') == read('restored.txt') == '8,11,1\n'
        for function in result['functions']:
            for copy in function['copies']:
                if 'load' in copy and copy['load']['publication'] is not None:
                    assert copy['load']['publication'] == dict(
                        mechanism='entry_link', published=False, restored=False)
        return
    assert result['publication_attempted'] is True
    assert result['publication_error'] == 0
    assert result['returncode'] == (7 if outcome == 'failed-workload' else 0)
    assert result['linked_entries'] == result['restored_entries'] == 2
    assert sum(result['loaded_programs'].values()) == 3
    assert sum(result['function_counts'].values()) == 5
    assert result['function_counts']['native'] == 1
    assert result['pipeline_bugs'] == 0
    functions = {row['function']: row for row in result['functions']}
    shared = functions['shared_copy']['copies']
    assert len(shared) == 2
    assert {copy['load']['target'] for copy in shared} == {'entry_target_a', 'entry_version_a1'}
    assert len({copy['load']['program_id'] for copy in shared}) == 1
    assert sum(copy['load']['publication'] is not None for copy in shared) == 1
    assert shared[0]['scope_record'] == shared[1]['scope_record'] == scopes['shared_copy']
    retired = functions['retired_init']['copies'][0]
    assert retired['load']['publication'] is None
    assert retired['load']['program_id'] > 0
    assert retired['reason'] == 'retired_init_text'
    accepted = functions['entry_target_a']['copies'][0]['load']
    assert accepted['rejection'] is None and accepted['verifier_log']
    rejected = functions['entry_target_b']['copies'][0]['load']
    assert rejected['verified_error'] < 0 and rejected['rejection']
    assert read('linked.txt') == '308,411,1\n'
    assert read('native.txt') == read('restored.txt') == '8,11,1\n'
    for name in ('entry_target_a', 'entry_target_b'):
        load = functions[name]['copies'][0]['load']
        assert load['program_id'] > 0 and load['target_btf_id'] > 0
        assert load['publication'] == dict(mechanism='entry_link', published=True, restored=True)


@pytest.mark.guest
def test_empty_aot_export_is_valid_without_a_live_publication(request, tmp_path):
    supplied = request.config.getoption('--aot-export')
    if not supplied:
        pytest.skip('provide --aot-export for the production AOT exporter')
    plan = tmp_path/'image.tsv'
    plan.write_text('')
    # Read the full namespace while real JIT symbols are live, and again
    # after their owner closes. Force the older-kernel weak-symbol route so
    # source resolution cannot bypass this reader check.
    from tests.toolchain import ROOT, libbpf
    probe = tmp_path/'symbols.bpf.c'
    probe.write_text('''
extern const void _stext __attribute__((weak,section(".ksyms")));
__attribute__((section("syscall"))) int symbol_left(void *ctx) { return &_stext ? 17 : -1; }
__attribute__((section("syscall"))) int symbol_right(void *ctx) { return &_stext ? 29 : -1; }
char LICENSE[] __attribute__((section("license"))) = "GPL";
''')
    obj = tmp_path/'symbols.o'
    subprocess.run(['clang-18','-target','bpf','-O2','-g','-c',probe,'-o',obj],check=True)
    source = tmp_path/'symbols.c'
    source.write_text(r'''
#include <bpf/libbpf.h>
#include <bpf/libbpf_internal.h>
#include <bpf/bpf.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned scans;
static unsigned long long core_address;
static void scan(int live) {
 char line[1024];int left=0,right=0;
 FILE *file=fopen("/proc/kallsyms","r");assert(file);
 FILE *snapshot=scans++==0?fopen("/output/kallsyms","w"):NULL;
 if(scans==1)assert(snapshot);
 while(fgets(line,sizeof(line),file)) {
  unsigned long long address;char kind,name[500];
  if(snapshot)assert(fputs(line,snapshot)>=0);
  if(sscanf(line,"%llx %c %499s",&address,&kind,name)==3&&!strcmp(name,"_stext"))core_address=address;
  if(!strstr(line,"[bpf]"))continue;
  left|=strstr(line,"_symbol_left")!=NULL;
  right|=strstr(line,"_symbol_right")!=NULL;
 }
 assert(!ferror(file));fclose(file);
 if(snapshot)assert(!fclose(snapshot));
 assert(core_address);
 if(live)assert(left&&right);
}
static unsigned bindings;
static int record_binding(enum libbpf_print_level level,const char *format,va_list args) {
 char message[1024];vsnprintf(message,sizeof(message),format,args);
 const char *prefix="extern (ksym) '_stext': set to 0x";
 char *found=strstr(message,prefix);
 if(found) {
  unsigned long long address;
  assert(sscanf(found+strlen(prefix),"%llx",&address)==1);
  assert(address==core_address);++bindings;
 }
 return 0;
}
static void check_execution(struct bpf_object *object) {
 struct bpf_program *program;
 bpf_object__for_each_program(program,object) {
  LIBBPF_OPTS(bpf_test_run_opts,run);
  assert(!bpf_prog_test_run_opts(bpf_program__fd(program),&run));
  assert(run.retval==(!strcmp(bpf_program__name(program),"symbol_left")?17:29));
 }
}
int main(void) {
 scan(0);libbpf_set_print(record_binding);
 for(unsigned cycle=0;cycle<8;++cycle) {
  struct bpf_object *object=bpf_object__open_file("/symbols.o",NULL);
  struct kern_feature_cache *cache=calloc(1,sizeof(*cache));assert(cache);
  cache->res[FEAT_SOURCE_WEAK_SYMBOL]=FEAT_MISSING;
  assert(!libbpf_get_error(object));bpf_object_set_feat_cache(object,cache);
  assert(!bpf_object__load(object));
  assert(bindings==cycle+1);check_execution(object);
  scan(1);scan(1);bpf_object__close(object);scan(0);
 }
 puts("symbol_reader_pass");return 0;
}
''')
    library = libbpf()
    binary = tmp_path/'symbols'
    subprocess.run(['clang-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),
                    '-I'+str(ROOT/'kernel/tools/include'), source,library,'-lelf','-lz','-lzstd','-o',binary],check=True)
    output = request.config.getoption('--guest-results')
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image'),
          {'image_export': Path(supplied), 'image.tsv': plan,
           'symbols': binary, 'symbols.o': obj},
          'set -e\n/symbols > /output/symbols.stdout\n/image_export /image.tsv /output/objects\n', 'empty-export',
          memory_mib=2048, timeout_seconds=180, retire_staging=True)
    raw = output/'empty-export'
    assert gzip.decompress((raw/'launch.rc.gz').read_bytes()).strip() == b'0'
    assert gzip.decompress((raw/'symbols.stdout.gz').read_bytes()).strip() == b'symbol_reader_pass'
    table = gzip.decompress((raw/'objects/objects.csv.gz').read_bytes()).decode()
    assert table == 'program,index,function,tier,error,file,bytes,jit_error\n'
