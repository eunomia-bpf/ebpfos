"""Retain actual export outcomes and pipeline failures."""
import json
import pytest
import subprocess

from tools.aot.elf import ELF


@pytest.mark.parametrize('error,export_rc', [('7', '0'), ('14', '1'), ('0', '0')])
def test_export_errors_keep_the_function_native_and_report_it(tmp_path, error, export_rc):
    import csv
    import gzip
    import json
    from runtime.link.pipeline import PipelineBug
    from tools.aot.export import collect

    source = tmp_path/'source.c'
    source.write_text('int body(void) { return 1; }')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    objects = tmp_path/'raw/run/objects'
    objects.mkdir(parents=True)
    (objects.parent/'export.rc.gz').write_bytes(gzip.compress(export_rc.encode()+b'\n'))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(
        b'function,tier,load_error,verified_error,program\nbody,trusted,0,-13,entry\n'))
    (objects/'objects.csv.gz').write_bytes(gzip.compress(
        f'program,index,function,tier,error,file,bytes\nentry,0,body,1,{error},body.o,3\n'.encode()))
    (objects/'body.o.gz').write_bytes(gzip.compress(b'bad' if error != '14' else b'bad'))
    output = tmp_path/'output'
    if error == '0':
        # An object that exported without errno but cannot be read is still a
        # pipeline bug: nothing about it is a per-function outcome.
        with pytest.raises(PipelineBug):
            collect(tmp_path/'raw', output, native, None, None)
        assert not (output/'manifest.json').exists()
        return
    # One function's export errno keeps that function native; the batch's
    # other objects stay, and the row names the errno (CONFIGS 8dbda77cd0).
    # A failed load record (rc 1) stays in the batch's failure data.
    if export_rc == '0':
        assert collect(tmp_path/'raw', output, native, None, None) == []
        assert not (output/'failures.json').exists()
    else:
        assert collect(tmp_path/'raw', output, native, None, None) == []
        assert json.loads((output/'failures.json').read_text()) == [
            dict(function='body', program='entry', load_error=-int(error),
                 reason='AOT export errno '+error)]
    row, = csv.DictReader((output/'functions.csv').open())
    assert row['load_tier'] == 'native' and row['reason'] == 'export_errno_'+error


@pytest.mark.parametrize('jit_error', [False, True])
def test_actual_jit_export_refusal_keeps_the_native_body(tmp_path, jit_error):
    import csv
    import gzip
    from tools.aot.export import collect
    source = tmp_path/'native.c';source.write_text('int body(void){return 1;}')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    raw = tmp_path/'raw/run';objects = raw/'objects';objects.mkdir(parents=True)
    (raw/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(
        b'function,tier,load_error,verified_error,program\nbody,trusted,0,-13,entry-0\n'))
    (objects/'objects.csv.gz').write_bytes(gzip.compress((
        'program,index,function,tier,error,file,bytes,jit_error\n'
        f'entry-0,0,body,1,95,,0,{int(jit_error)}\n').encode()))
    output = tmp_path/'output'
    # A JIT export errno keeps the function on its native body. Without that
    # recorded errno an errored export is still a per-function outcome: the
    # batch keeps its other objects and names this one (CONFIGS 8dbda77cd0).
    assert collect(tmp_path/'raw', output, native, None, None) == []
    row, = csv.DictReader((output/'functions.csv').open())
    assert row['load_tier'] == 'native'
    assert row['reason'] == ('jit_export_errno_95' if jit_error else 'export_errno_95')


def test_subprograms_stay_private_to_their_program(tmp_path, monkeypatch):
    # Two programs carry their own copies of one subprogram name, which LLVM
    # specialized differently in each (tree B run of 2026-11-07: every
    # printk of compiled code printed one unit's format).
    import gzip
    from pathlib import Path
    from tools.aot.export import collect

    root = Path(__file__).resolve().parents[2]
    tool = tmp_path/'objtool'
    tool.mkdir()
    subprocess.run(['make', '-s', '-C', root/'kernel/tools/objtool', 'O='+str(tool), '-j2'], check=True)
    source = tmp_path/'native.c'
    source.write_text('__attribute__((section(".init.text"))) int first(void) { return 1; }\n'
                      'int second(void) { return 2; }\n')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    '-c', source, '-o', native], check=True)
    objects = tmp_path/'raw/run/objects'
    objects.mkdir(parents=True)
    (objects.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(
        b'function,tier,load_error,verified_error,program\nfirst,verified,0,0,entry-0\nsecond,verified,0,0,entry-1\n'))
    rows = ['program,index,function,tier,error,file,bytes']
    for program, entry, value in (('entry-0', 'first', 1), ('entry-1', 'second', 2)):
        for index, (name, body) in enumerate(((entry, 'call helper\nret'),
                                              ('helper', f'mov ${value},%eax\nret'))):
            assembly = tmp_path/f'{program}-{index}.S'
            assembly.write_text(f'''
.section .text.{name},"ax",@progbits
.globl {name}
.type {name},@function
{name}:
{body}
.size {name},.-{name}
.section .bpf.aot.offsets,"",@progbits
.long 0
.section .note.GNU-stack,"",@progbits
''')
            exported = tmp_path/f'{program}-{index}.o'
            subprocess.run(['clang-18', '-c', assembly, '-o', exported], check=True)
            (objects/(exported.name+'.gz')).write_bytes(gzip.compress(exported.read_bytes()))
            rows.append(f'{program},{index},{name},0,0,{exported.name},{exported.stat().st_size}')
    (objects/'objects.csv.gz').write_bytes(gzip.compress(('\n'.join(rows)+'\n').encode()))
    config = tmp_path/'config'
    config.write_text('')
    entries = collect(tmp_path/'raw', tmp_path/'objects', native, tool/'objtool', config)

    def symbols(entry, flag):
        return subprocess.run(['llvm-nm-18', flag, '--format=just-symbols', entry['object']],
                              capture_output=True, text=True, check=True).stdout.split()

    by_name = {entry['function']: entry for entry in entries}
    helpers = sorted(name for name in by_name if name.startswith('helper__'))
    assert len(helpers) == 2 and all(by_name[name].get('new') for name in helpers)
    for entry, program in (('first', 'entry_0'), ('second', 'entry_1')):
        helper, = [name for name in helpers if name.endswith('_'+program)]
        assert symbols(by_name[entry], '--undefined-only') == [helper]
        assert symbols(by_name[helper], '--defined-only') == [helper]
        # The helper lives as long as its entry: init text with an init entry.
        family = '.init.text' if entry == 'first' else '.text'
        assert family+'.'+helper in {section.name for section in ELF(by_name[helper]['object']).sections}


    # Reload only the second object through the production transport/merge.
    # The first root and private helper must retain bytes AND timestamps.
    import csv, io, json
    from types import SimpleNamespace
    from tools.aot import export
    unchanged = {entry['object']: (Path(entry['object']).read_bytes(), Path(entry['object']).stat().st_mtime_ns)
                 for entry in entries if entry['function'] == 'first' or entry['function'].endswith('_entry_0')}
    plan = tmp_path/'image.tsv'
    plan.write_text('first.o\tfirst\tfirst\tauto\t-\nsecond.o\tsecond\tsecond\tauto\t-\n')
    update = tmp_path/'reload.json'
    update.write_text(json.dumps(dict(pending=[1], labels=['entry-0','entry-1'], reuse=['entry-0'])))
    calls = []
    def changed_guest(scratch, capture, image, files, *args, **kwargs):
        assert Path(files['image.tsv']).read_text() == 'second.o\tsecond\tsecond\tauto\t-\n'
        assert 'first.o' not in files and 'second.o' in files
        destination = capture/'run/objects'
        destination.mkdir(parents=True)
        calls.append(len(calls))
        # The guest's own archives: a later batch must not overwrite these.
        (capture/'run-serial.log.gz').write_bytes(gzip.compress(b'serial '+str(calls[-1]).encode()+b'\n'))
        (destination.parent/'run-output.tar.gz').write_bytes(gzip.compress(b'output '+str(calls[-1]).encode()+b'\n'))
        (destination.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
        for name in ('objects', 'loads'):
            source_rows = list(export.csv_rows(objects/(name+'.csv.gz')))
            selected = [dict(row, program='entry-0') for row in source_rows if row['program'] == 'entry-1']
            table = io.StringIO()
            writer = csv.DictWriter(table, source_rows[0].keys(), lineterminator='\n')
            writer.writeheader(); writer.writerows(selected)
            (destination/(name+'.csv.gz')).write_bytes(gzip.compress(table.getvalue().encode()))
            if name == 'objects':
                for row in selected:
                    (destination/(row['file']+'.gz')).write_bytes((objects/(row['file']+'.gz')).read_bytes())
    monkeypatch.setattr(export, 'guest', changed_guest)

    for _ in range(2):
        export.export_units({'image.tsv': plan, 'first.o': native, 'second.o': native},
                            SimpleNamespace(run=tmp_path/'raw', reload_plan=update, driver=tool/'objtool',
                                            kernel_image=native, memory_mib=2048, timeout_seconds=60))
    # Each completed guest keeps the serial and output archive it produced;
    # only the mutable current aliases are refreshed.
    retained = sorted((tmp_path/'raw').glob('completed-load-*'))
    assert len(retained) == 2
    serials = {gzip.decompress((folder/'run-serial.log.gz').read_bytes()) for folder in retained}
    outputs = {gzip.decompress((folder/'run/run-output.tar.gz').read_bytes()) for folder in retained}
    assert serials == {b'serial 0\n', b'serial 1\n'} and outputs == {b'output 0\n', b'output 1\n'}
    assert gzip.decompress((tmp_path/'raw/run-serial.log.gz').read_bytes()) == b'serial 1\n'
    assert gzip.decompress((tmp_path/'raw/run/run-output.tar.gz').read_bytes()) == b'output 1\n'
    again = collect(tmp_path/'raw', tmp_path/'objects', native, tool/'objtool', config,
                    reuse_programs={'entry-0'}, labels=['entry-0','entry-1'])
    assert unchanged == {path: (Path(path).read_bytes(), Path(path).stat().st_mtime_ns) for path in unchanged}
    assert {entry['function'] for entry in again} == set(by_name)
    for name, label in (('first', 'entry_0'), ('second', 'entry_1')):
        helper, = [entry['function'] for entry in again if entry['function'].startswith('helper__') and entry['function'].endswith('_'+label)]
        entry = next(entry for entry in again if entry['function'] == name)
        assert symbols(entry, '--undefined-only') == [helper]


def test_census_root_absent_from_native_still_enters_the_image(tmp_path):
    # This is a collector/linker ELF fixture, not a verifier or JIT receipt.
    import csv
    import gzip
    import os
    from pathlib import Path
    from tools.aot.export import collect
    from tools.aot.link import link

    root = Path(__file__).resolve().parents[2]
    tool = tmp_path/'objtool'
    tool.mkdir()
    subprocess.run(['make', '-s', '-C', root/'kernel/tools/objtool', 'O='+str(tool), '-j2'], check=True)
    source = tmp_path/'native.c'
    source.write_text('int resident(void) { return 1; }')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    '-c', source, '-o', native], check=True)
    assembly = tmp_path/'orphan.S'
    assembly.write_text('''
.section .text.orphan,"ax",@progbits
.globl orphan
.type orphan,@function
orphan:
push %rbp
mov %rsp,%rbp
mov fixture_pool(%rip),%eax
leave
ret
.size orphan,.-orphan
.section .bpf.aot.offsets,"",@progbits
.long 0
.section .note.GNU-stack,"",@progbits
''')
    exported = tmp_path/'orphan.o'
    subprocess.run(['clang-18', '-c', assembly, '-o', exported], check=True)
    raw = tmp_path/'raw'
    objects = raw/'run/objects'
    objects.mkdir(parents=True)
    (objects.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(b'function,tier,load_error,verified_error,program,verifier_log_level,rejection\n'
        b'orphan,trusted,0,-13,entry-0,5,"8: (79) r0 = *(u64 *)(r1 +0)\n'
        b"R1 invalid mem access 'scalar'\nprocessed 9 insns (limit 1000000)\n" b'"\n'))
    (objects/'orphan.o.gz').write_bytes(gzip.compress(exported.read_bytes()))
    (objects/'objects.csv.gz').write_bytes(gzip.compress(
        ('program,index,function,tier,error,file,bytes\nentry-0,0,orphan,1,0,orphan.o,'+
         str(exported.stat().st_size)+'\n').encode()))
    config = tmp_path/'config'
    config.write_text('')
    pool = tmp_path/'producer/constants.o'
    pool.parent.mkdir()
    data = ELF.empty()
    section = data.add_section('.rodata.aot.fixture', (41).to_bytes(4, 'little'), flags=2, align=4)
    data.add_global('fixture_peel', section, size=4)
    data.write(pool)
    os.utime(pool, (2000, 2000))
    for _ in range(2):
        entries = collect(raw, tmp_path/'objects', native, tool/'objtool', config,
                          constant_pools={'entry-0': str(pool)})
    previous_pool = pool
    previous_bytes = previous_pool.read_bytes()
    # The program's stable label now points at another producer. Its pool is
    # the same size and older, while the retained manifest still names the
    # previous allocation (the isolation image's November 15 link failure).
    pool = tmp_path/'current/constants.o'
    pool.parent.mkdir()
    data = ELF.empty()
    section = data.add_section('.rodata.aot.fixture', (41).to_bytes(4, 'little'), flags=2, align=4)
    data.add_global('fixture_pool', section, size=4)
    data.write(pool)
    os.utime(pool, (1000, 1000))
    assert pool.stat().st_size == previous_pool.stat().st_size
    entries = collect(raw, tmp_path/'objects', native, tool/'objtool', config,
                      constant_pools={'entry-0': str(pool)}, reuse_programs={'entry-0'})
    assert previous_pool.read_bytes() == previous_bytes
    rejection = entries[0]['verifier_rejection']
    from tools.eval.whole_image.verifier_diagnostics import verifier_failure, classify
    prior = 'native function helper requires a complete memory contract\n'
    raw = prior + 'R2 !read_ok\nverification time 10 usec\nlibbpf: failed to load next object\n'
    assert verifier_failure(raw) == ('R2 !read_ok', None)
    model = 'The function formatter with variable args is unsupported.\n'
    assert verifier_failure(model + raw) == ('R2 !read_ok', None)
    assert verifier_failure(model + prior + 'verification time 1 usec\nstack depth 8\nprocessed 8 insns\n') == (prior.strip(), None)
    # A sole/last refusal remains real; a later program's log is not evidence
    # that this attempt recovered through the Native ABI model.
    assert verifier_failure(model + 'verification time 1 usec\nprocessed 0 insns\n' + raw) == (model.strip(), None)
    assert verifier_failure(model + 'verification time 1 usec\nprocessed 0 insns\n') == (model.strip(), None)
    assert classify(verifier_failure('verification time 1 usec\nprocessed 0 insns\n')[0]) == 'no_diagnostic'
    # An option note is an admission record, and a symbol name can contain
    # "invalid" (d_invalidate). The body fell for the later terminating line.
    admitted = ("func#0 relies on verifier option C; name='d_invalidate'\n"
                "func#0 relies on verifier option D; name='d_invalidate'\n")
    assert verifier_failure(admitted + "R1 invalid mem access 'scalar'\n"
                            'verification time 1 usec\n') == ("R1 invalid mem access 'scalar'", None)
    # A sole note is what the log records; it is never dropped.
    assert verifier_failure(admitted + 'verification time 1 usec\nprocessed 33 insns\n') == \
        ("func#0 relies on verifier option D; name='d_invalidate'", None)
    for message, category in [
            ('R1 is not a scalar', 'scalar_argument'),
            ('misaligned context access off 0+149 size 2', 'memory_alignment'),
            ('recursive call from lock() to lock()', 'call_structure'),
            ('R1 min value is negative, either use unsigned index or do a if (index >=0) check.', 'offset_bounds'),
            ('The function writer arg1 type STRUCT is unsupported.', 'btf_prototype'),
            ('native sequence requires the privileged trusted kernel tier; x86 bytes are not verified', 'native_sequence'),
            ('eBPFOS component context range crosses a forbidden or differently-permissioned region', 'context_memory_contract')]:
        assert classify(verifier_failure(message+'\nverification time 1 usec\n')[0]) == category
    assert rejection == dict(function='orphan', error=-13, log_level=5, instruction=8,
                             cause="R1 invalid mem access 'scalar'",
                             **{'class': 'pointer_provenance'})
    retained = Path(entries[0]['data'])
    assert retained.parent == tmp_path/'objects'
    assert retained.read_bytes() == pool.read_bytes()
    pool.unlink()
    assert len(entries) == 1 and entries[0]['function'] == 'orphan' and entries[0]['new']
    output = tmp_path/'image.o'
    result = link(native, output, tmp_path/'tiers.csv', replacements=entries)
    assert result['trusted'] == 1 and result['native'] == 1
    source.write_text('extern int orphan(void),resident(void);int main(void){return orphan()!=41||resident()!=1;}')
    subprocess.run(['clang-18', '-no-pie', source, output, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_exporter_failure_cannot_publish_an_empty_or_stale_manifest(tmp_path):
    import gzip
    from runtime.link.pipeline import PipelineBug
    from tools.aot.export import collect
    raw = tmp_path/'raw/run'
    raw.mkdir(parents=True)
    (raw/'export.rc.gz').write_bytes(gzip.compress(b'2\n'))
    output = tmp_path/'output'
    output.mkdir()
    (output/'manifest.json').write_text('[]\n')
    with pytest.raises(PipelineBug) as error:
        collect(tmp_path/'raw', output, tmp_path/'unused-native', None, None)
    assert error.value.__cause__.returncode == 2
    assert not (output/'manifest.json').exists()


@pytest.mark.parametrize('tier,error', [('native', -95), ('pipeline_bug', -2), ('trusted', -13)])
def test_empty_export_keeps_load_results_without_refusing_collection(tmp_path, tier, error):
    import csv
    import gzip
    from runtime.link.pipeline import PipelineBug
    from tools.aot.export import collect
    source = tmp_path/'native.c'
    source.write_text('int body(void) { return 1; }')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', source, '-o', native], check=True)
    objects = tmp_path/'raw/run/objects'
    objects.mkdir(parents=True)
    (objects.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    (objects/'objects.csv.gz').write_bytes(gzip.compress(b'program,index,function,tier,error,file,bytes\n'))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(
        f'function,tier,load_error,verified_error,program\nbody,{tier},{error},-13,entry\n'.encode()))
    output = tmp_path/'output'
    assert collect(tmp_path/'raw', output, native, None, None) == []
    assert (output/'manifest.json').is_file()
    if tier == 'native':
        records = list(csv.DictReader((output/'functions.csv').open()))
        assert records[0]['load_tier'] == 'native'
        assert records[0]['reason'] == 'jit_errno_-95'


def test_verified_verdict_survives_the_one_trusted_export_load():
    """One failed load must not cost every other program its verified verdict.

    Measured on the 04-isolation rebuild (2026-11-15): loads.csv had 2,047
    verified rows in one batch while objects.csv had tier 1 (trusted) for all
    2,486, because the image path loads through the one trusted load to obtain
    the JIT image and objects.csv records the KERNEL's answer
    (bpf_prog_info.tier). The manifest then carried 42,277 entries all
    "trusted, unrecorded" and the link counted verified: 0, so a failed export
    and "nothing was verified" became indistinguishable.
    """
    from tools.aot.export import exported_tier
    kernel_says_trusted = {'program': 'entry-3432', 'tier': '1'}
    assert exported_tier(kernel_says_trusted, {'entry-3432': {'tier': 'verified'}}) == 'verified'
    # The image path's own success label is not a verdict: those loads carry
    # BPF_F_TRUSTED_KERNEL, which skips the proof, so the kernel's answer for
    # the object stands.
    assert exported_tier(kernel_says_trusted, {'entry-3432': {'tier': 'trusted_load_ok'}}) == 'trusted'
    # A rejected program keeps the kernel's answer, and a subprogram (no row of
    # its own) takes its entry's object unchanged.
    assert exported_tier(kernel_says_trusted, {'entry-3432': {'tier': 'rejected'}}) == 'trusted'
    assert exported_tier(kernel_says_trusted, {}) == 'trusted'
    # The kernel's other answers still map as before.
    assert exported_tier({'program': 'e', 'tier': '0'}, {}) == 'verified'
    assert exported_tier({'program': 'e', 'tier': '2'}, {}) == 'native'


def test_terminal_safe_policy_diagnostic():
    from tools.eval.whole_image.verifier_diagnostics import verifier_failure

    call = '14: (8d) callx r0\n'
    denial = 'safe policy: func#0 insn 14 verified -> unverified: <indirect>'
    stats = 'verification time 363 usec\nprocessed 14 insns\n'
    assert verifier_failure(call + denial + ' \n' + stats) == (denial, 14)
    # A preflight check can report several call edges before any instruction.
    first = 'safe policy: func#0 insn 40 verified -> unverified: invalidate_folio'
    last = 'safe policy: func#0 insn 83 verified -> unverified: get_folio'
    assert verifier_failure(first + '\n' + last + '\n' + stats) == (last, None)
    # A source comment, a prior instruction or a later load cannot supply the cause.
    for log in (call + '; ' + denial, denial + '\n' + call, call + stats + denial):
        assert verifier_failure(log) == (
            'no terminating verifier diagnostic (last instruction: instruction)', 14)


def test_export_cli_forwards_inputs_to_shared_guest_transport(tmp_path, monkeypatch):
    import json
    import sys
    from tools.toolchain import path
    from tools.aot import export
    # Exercise the actual JIT request allocation/cleanup statements, with each
    # allocator failing in turn. Keep the source program's resources live.
    # Compile from stdin: no second kernel source/build tree is created.
    from pathlib import Path
    jit = (Path(__file__).resolve().parents[2]/'kernel/arch/x86/net/bpf_jit_comp.c').read_text()
    body = jit.split('int bpf_jit_aot(', 1)[1]
    setup = body[body.index('\tprog = kmemdup(source,'):body.index('\tfor (i = 0; i <= source->len; i++)')]
    cleanup = body[body.index('out:\n'):body.index('\n\tkvfree(aot.records);')]
    aot_header = (Path(__file__).resolve().parents[2]/'kernel/arch/x86/net/bpf_jit_aot.h').read_text()
    record = aot_header[aot_header.index('struct bpf_aot_record {'):aot_header.index('\nstruct bpf_aot_context {')]
    record_functions = aot_header[aot_header.index('static int aot_record('):aot_header.index('static int aot_record_address(')]
    name_function = aot_header[aot_header.index('static const char *aot_function_name('):aot_header.index('static int aot_map_name(')]
    sizing = body[body.index('\tfor (pass = 0;'):body.index('\n\timage = kvzalloc')]
    final_start = body.index('\terr = do_jit(NULL, prog, addrs, image, image, len,')
    final_response = body[final_start:body.index('\tfor (i = 0; i < source->len; i++)', final_start)]
    harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <elf.h>
#include <stdlib.h>
#include <string.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef int64_t s64;
''' + record + r'''
struct bpf_aot_context {
 unsigned long *entries;
 bool final;
 int error;
 u32 nr_records, capacity;
 struct bpf_aot_record *records;
};
struct btf_type { u32 name_off; bool func; };
struct btf { struct btf_type type; const char *name; };
struct bpf_func_info { u32 type_id; };
struct bpf_prog_aux {
 void *native_image, *extable; int *poke_tab; size_t size_poke_tab;
 struct btf *btf; struct bpf_func_info *func_info; u32 func_idx, func_info_cnt;
 struct { char name[512]; } ksym;
 char name[16];
};
struct bpf_prog { size_t len; struct bpf_prog_aux *aux; };
static const struct btf_type *btf_type_by_id(struct btf *btf, u32 id) { return id==1?&btf->type:NULL; }
static bool btf_type_is_func(const struct btf_type *type) { return type->func; }
static const char *btf_name_by_offset(struct btf *btf, u32 offset) { return btf->name; }
''' + name_function + r'''
/* The spliced region also allocates the entry bitmap the JIT collects entry
 * points in; it is one more counted allocation, freed in the same region's
 * cleanup. */
static struct bpf_aot_context aot;
static int calls, fail_at, allocated, released, native_released;
static int source_native, request_native, source_poke;
static void *allocate(size_t n) {
 if (++calls == fail_at) return NULL;
 void *p = malloc(n); assert(p); ++allocated; return p;
}
/* The entry bitmap's own failure is recoverable (the region keeps its two
 * instructions), so it holds no failure slot: this exercises the request
 * allocations that do jump to cleanup. */
static void *bitmap_zalloc(unsigned long n, int flags) {
 void *p = calloc(n/64+1, sizeof(unsigned long)); assert(p); ++allocated; return p;
}
static void set_bit(int bit, unsigned long *p) { p[bit/64] |= 1UL << (bit%64); }
#define bitmap_free kfree
static void *kmemdup(const void *p, size_t n, int flags) {
 void *q = allocate(n); if (q) memcpy(q, p, n); return q;
}
static void *kvmalloc_array(size_t n, size_t size, int flags) { return allocate(n * size); }
static void kfree(void *p) {
 assert(p != &source_poke && p != &source_native);
 if (p) { ++released; free(p); }
}
#define kvfree kfree
#define GFP_KERNEL 0
#define ENOMEM 12
#define EINVAL 22
#define EFAULT 14
#define bpf_prog_size(n) sizeof(struct bpf_prog)
#define array_size(n, size) ((n) * (size))
static void *kvrealloc(void *p, size_t size, int flags) {
 if (!p) return allocate(size);
 void *q = realloc(p, size); assert(q); return q;
}
static char *kstrdup(const char *text, int flags) {
 size_t size = strlen(text) + 1;
 char *copy = allocate(size); if (copy) memcpy(copy, text, size); return copy;
}
''' + record_functions + r'''
static void native_image_free(void *p) {
 assert(p != &source_native);
 if (p) { assert(p == &request_native); ++native_released; }
}
static void exercise(int failure, int has_pokes) {
 struct bpf_prog_aux original = { .native_image=&source_native, .extable=&source_native,
  .poke_tab=&source_poke, .size_poke_tab=has_pokes };
 struct bpf_prog original_prog = { .len=2, .aux=&original };
 struct bpf_prog *source=&original_prog, *prog=NULL;
 struct bpf_prog_aux *aux=NULL;
 int *addrs=NULL; void *image=NULL;
 calls=allocated=released=native_released=0; fail_at=failure; aot.entries=NULL;
''' + setup + r'''
 assert(!aux->native_image && !aux->extable);
 aux->native_image = &request_native;
''' + cleanup + r'''
 bitmap_free(aot.entries);
 assert(allocated == released);
 assert(native_released == (failure == 0));
 assert(original.native_image == &source_native && original.poke_tab == &source_poke);
}
static void exercise_names(void) {
 char name[1025]; memset(name, 'r', sizeof(name)); name[1024]=0;
 struct bpf_prog_aux aux={.name="entry"}; struct bpf_prog program={.aux=&aux};
 assert(!strcmp(aot_function_name(&program),"entry"));
 strcpy(aux.ksym.name,"registered_program");
 assert(!strcmp(aot_function_name(&program),"registered_program"));
 struct btf btf={.type={.func=true},.name=name}; struct bpf_func_info info={.type_id=1};
 aux.btf=&btf; aux.func_info=&info; aux.func_info_cnt=1;
 assert(strlen(aot_function_name(&program))==1024 && !strcmp(aot_function_name(&program),name));
 btf.type.func=false; assert(!strcmp(aot_function_name(&program),"registered_program"));
 aux.btf=NULL; aux.ksym.name[0]=aux.name[0]=0;
 assert(!strcmp(aot_function_name(&program),"bpf_prog"));
 calls=allocated=released=0; fail_at=0;
 aot=(struct bpf_aot_context){.final=true};
 for (int i=0; i<33; ++i) {
  assert(aot_record(&aot, i, 2, name, i, false)==0);
  assert(strlen(aot.records[i].name)==1024 && !strcmp(aot.records[i].name,name));
 }
 name[0]='x'; assert(aot.records[0].name[0]=='r');
 aot_records_free_names(&aot); kvfree(aot.records); assert(allocated==released);
 calls=allocated=released=0; fail_at=2;
 aot=(struct bpf_aot_context){.final=true};
 assert(aot_record(&aot, 0, 2, name, 0, false)==-ENOMEM);
 aot_records_free_names(&aot); kvfree(aot.records); assert(allocated==released);
}
struct jit_context { int unused; };
static int sizing_calls, sizing_failure, final_result;
static int do_jit(void *env, struct bpf_prog *prog, int *addrs, void *image,
 void *writable, int oldlen, struct jit_context *ctx, bool padding) {
 if (image) return final_result;
 ++sizing_calls;
 if (sizing_failure && sizing_calls==3) return -EINVAL;
 return sizing_calls<25?sizing_calls:24;
}
static void cond_resched(void) {}
static void exercise_sizing(int failure) {
 struct bpf_prog *prog=NULL; int *addrs=NULL;
 struct jit_context ctx={}; int pass, len=0, oldlen=0, err=0;
 sizing_calls=0; sizing_failure=failure;
''' + sizing + r'''
out:
 if (failure) assert(err==-EINVAL && sizing_calls==3);
 else assert(!err && len==24 && sizing_calls==25);
}
static void exercise_final(int result) {
 struct bpf_prog *prog=NULL; int *addrs=NULL; void *image=(void *)1;
 struct jit_context ctx={}; int pass=24, len=12, err=0;
 aot.error=0; final_result=result;
''' + final_response + r'''
out:
 if (result>0) assert(len==result && err==result);
 else assert(err==(result?result:-EFAULT));
}
int main(void) {
 for (int pokes=0; pokes<2; ++pokes) {
  exercise(0, pokes);
  for (int failure=1; failure<=3+pokes; ++failure) exercise(failure, pokes);
 }
 exercise_names();
 exercise_sizing(0); exercise_sizing(1);
 exercise_final(11); exercise_final(0); exercise_final(-EINVAL);
}
'''
    allocation_control = tmp_path/'aot-request-allocation-control'
    subprocess.run(['clang-18', '-x', 'c', '-', '-o', allocation_control],
                   input=harness, text=True, check=True)
    subprocess.run([allocation_control], check=True)
    # Execute the actual trusted-frame assignment region. The source's native
    # frame, optional legacy array and existing fallback are distinct inputs;
    # none introduces a frame-size admission check. Host diagnostic only.
    verifier = (Path(__file__).resolve().parents[2]/'kernel/kernel/bpf/verifier.c').read_text()
    frames = verifier.split('static int prepare_trusted_kernel(', 1)[1]
    frames = frames[:frames.index('\tfor (i = 0; i < env->prog->len; i++)')]
    frame_control = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
typedef uint32_t u32;
typedef const void *bpfptr_t;
typedef struct {bool is_kernel;} bpfptr_input;
#define make_bpfptr(value, kernel) ((const void *)(uintptr_t)(value))
#define max_t(type, a, b) ((type)(a) > (type)(b) ? (type)(a) : (type)(b))
static int unreadable;
static int copy_from_bpfptr_offset(void *dst, bpfptr_t src, unsigned off, unsigned size) {
 if (unreadable) return 1;
 memcpy(dst, (const char *)src+off,size);return 0;
}
struct frame {bool native_frame;u32 native_local_stack,stack_depth;};
struct auxiliary {u32 stack_depth;};
struct program {struct auxiliary *aux;};
struct bpf_verifier_env {int subprog_cnt;struct frame *subprog_info;struct program *prog;};
union bpf_attr {struct {uintptr_t trusted_stack_sizes;u32 trusted_stack_size_cnt;};};
static int prepare_trusted_kernel(''' + frames.replace('bpfptr_t uattr)', 'bpfptr_input uattr)') + r'''
 return 0;
}
int main(void) {
 struct frame f[]={{true,123,5},{false,0,17},{false,0,29}};
 struct auxiliary aux={};struct program prog={&aux};
 struct bpf_verifier_env env={3,f,&prog};
 u32 sizes[]={999,8192,16384};
 union bpf_attr attr={.trusted_stack_sizes=(uintptr_t)sizes,.trusted_stack_size_cnt=3};
 assert(!prepare_trusted_kernel(&env,&attr,(bpfptr_input){true}));
 assert(f[0].stack_depth==123 && f[1].stack_depth==8192 && f[2].stack_depth==16384);
 attr.trusted_stack_size_cnt=1;f[1].stack_depth=31;f[2].stack_depth=37;
 assert(!prepare_trusted_kernel(&env,&attr,(bpfptr_input){true}));
 assert(f[1].stack_depth==31 && f[2].stack_depth==37);
 attr.trusted_stack_size_cnt=3;unreadable=1;
 assert(!prepare_trusted_kernel(&env,&attr,(bpfptr_input){false}));
 assert(f[1].stack_depth==31 && f[2].stack_depth==37 && aux.stack_depth==123);
}
'''
    frame_binary = tmp_path/'trusted-frame-input-control'
    subprocess.run(['clang-18', '-x', 'c', '-', '-o', frame_binary],
                   input=frame_control, text=True, check=True)
    subprocess.run([frame_binary], check=True)
    # Exercise the real state transfer left after deleting call preflights.
    # This kernel stores complete pointer offsets in var_off and its bounds.
    clobber = verifier[verifier.index('static void clobber_stack_argument('):
                       verifier.index('\nstatic void native_result_buffer_word(')]
    word_transfer = verifier[verifier.index('static void native_result_buffer_word('):
                             verifier.index('\nstatic int btf_check_func_arg_match(')]
    global_transfer = verifier[verifier.index('static void native_result_buffer_state('):
                               verifier.index('\n/* Compare BTF of a function call')]
    result_transfer = verifier[verifier.index('static int native_prototype_record_result('):
                               verifier.index('\nstatic int native_call_named_args(')]
    clobber_control = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
typedef uint8_t u8;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int64_t s64;
#define BPF_REG_SIZE 8
enum {SCALAR_VALUE, PTR_TO_STACK, PTR_RESULT=7};
enum {STACK_ZERO, STACK_INVALID, STACK_MISC, STACK_SPILL, STACK_POISON};
struct tnum {uint64_t value, mask;};
struct bpf_reg_state {int type, frameno;struct tnum var_off;s64 smin_value,smax_value;
 u32 mem_size,mem_stable;bool address_word;};
struct bpf_stack_state {struct bpf_reg_state spilled_ptr;u8 slot_type[8];};
struct bpf_func_state {u32 allocated_stack;struct bpf_stack_state stack[16];};
struct bpf_native_abi {struct {u32 size;} args[1];u32 result_word_mask,result_words;};
struct bpf_subprog_info {struct bpf_native_abi native_abi;bool readonly_stack_result;};
struct btf;
struct function_info {u32 type_id;};
struct auxiliary {bool trusted_kernel,returns_two_regs;struct btf *btf;struct function_info *func_info;};
struct program {struct auxiliary *aux;};
struct bpf_verifier_env {struct bpf_func_state frames[2];struct bpf_reg_state regs[15];
 struct program *prog;unsigned scratched;int log;struct bpf_subprog_info subprog_info[1];};
#define base_type(type) (type)
static bool tnum_is_const(struct tnum t) {return !t.mask;}
static struct bpf_func_state *bpf_func(struct bpf_verifier_env *env, struct bpf_reg_state *reg)
{return &env->frames[reg->frameno];}
static bool bpf_is_spilled_reg(const struct bpf_stack_state *s) {return s->slot_type[7]==STACK_SPILL;}
static void __mark_reg_unknown(struct bpf_verifier_env *env, struct bpf_reg_state *reg)
{*reg=(struct bpf_reg_state){.type=SCALAR_VALUE};}
static void scrub_spilled_slot(u8 *type)
{if (*type!=STACK_INVALID && *type!=STACK_POISON) *type=STACK_MISC;}
''' + clobber + r'''
#define BPF_REG_0 0
#define BPF_REG_1 1
#define BPF_REG_3 3
#define BIT(n) (1U<<(n))
#define PTR_TO_MEM 8
#define MEM_RDONLY BIT(8)
#define BPF_MEM_KERNEL_STABLE 1
#define min(a,b) ((a)<(b)?(a):(b))
#define __free(kind)
struct btf {};
struct btf_type {u32 type,size;};
struct native_arg_scope {struct bpf_reg_state *reg;};
static struct btf_type return_type={.size=24};
static struct auxiliary auxiliary;
static struct program program={&auxiliary};
static struct btf fixture_btf;
static struct function_info fixture_function={.type_id=1};
static bool metadata_failure;
static struct bpf_reg_state *cur_regs(struct bpf_verifier_env *env) {return env->regs;}
static struct auxiliary *cur_aux(struct bpf_verifier_env *env) {return env->prog->aux;}
static const struct btf_type *btf_type_skip_modifiers(struct btf *btf,u32 id,void *unused)
{return &return_type;}
static const struct btf_type *btf_type_by_id(struct btf *btf,u32 id) {return &return_type;}
static bool is_livepatch_component(const struct bpf_verifier_env *env) {return false;}
static bool btf_scalar_record_return(struct btf *btf,u32 id) {return false;}
static int bpf_native_abi_plan(struct btf *btf,const struct btf_type *p,
 struct bpf_native_abi *abi,bool trusted)
{*abi=(struct bpf_native_abi){.args={{return_type.size}},.result_word_mask=3,.result_words=2};return 0;}
static int btf_native_pointer_word(struct btf *btf,u32 id,u32 offset,u32 *pointer)
{*pointer=offset==8 ? 7 : 0;return 0;}
static void native_value_scope(struct bpf_verifier_env *env,struct native_arg_scope *scope,u32 regno)
{scope->reg=&env->regs[regno];}
static void __mark_reg_known_zero(struct bpf_reg_state *reg) {*reg=(struct bpf_reg_state){};}
static int btf_native_record_ro_size(struct btf *btf,const struct btf_type *fn,u32 word,u32 *bytes,void *log)
{if (metadata_failure) return -22;*bytes=word==1?16:0;return 0;}
static int native_prototype_pointer_result(struct bpf_verifier_env *env,struct btf *btf,u32 id,u32 regno)
{env->regs[regno]=(struct bpf_reg_state){.type=PTR_RESULT,.var_off={.value=123}};return 0;}
static void save_register_state(struct bpf_verifier_env *env,struct bpf_func_state *frame,
 int spi,struct bpf_reg_state *value,int size)
{frame->stack[spi].spilled_ptr=*value;memset(frame->stack[spi].slot_type,STACK_SPILL,size);}
static void mark_stack_slot_scratched(struct bpf_verifier_env *env,int spi) {env->scratched|=BIT(spi);}
static void mark_reg_unknown(struct bpf_verifier_env *env,struct bpf_reg_state *regs,u32 regno)
{__mark_reg_unknown(env,&regs[regno]);}
static void mark_btf_func_reg_size(struct bpf_verifier_env *env,u32 regno,u32 bytes) {}
static void mark_native_result_prefix(struct bpf_verifier_env *env,u32 regno,u32 bytes) {}
static u32 bpf_native_result_bytes(const struct bpf_native_abi *abi,u32 size,u32 physical) {return 8;}
''' + word_transfer + global_transfer + result_transfer + r'''
static struct bpf_reg_state pointer(s64 value, int fixed)
{return (struct bpf_reg_state){.type=PTR_TO_STACK,.var_off={.value=value+fixed}};}
static int byte(struct bpf_verifier_env *env, int frame, int address)
{int n=-address-1;return env->frames[frame].stack[n/8].slot_type[n%8];}
static void fresh(struct bpf_verifier_env *env)
{memset(env,0,sizeof(*env));env->frames[0].allocated_stack=128;env->frames[1].allocated_stack=128;
 env->prog=&program;auxiliary=(struct auxiliary){.btf=&fixture_btf,.func_info=&fixture_function};
 return_type.size=24;metadata_failure=false;
 env->subprog_info[0]=(struct bpf_subprog_info){.native_abi={.args={{24}}},.readonly_stack_result=true};}
int main(void) {
 struct bpf_verifier_env env;
 struct bpf_reg_state p;
 fresh(&env);p=pointer(-64,16);clobber_stack_argument(&env,&p,16);
 assert(byte(&env,0,-48)==STACK_MISC && byte(&env,0,-33)==STACK_MISC);
 assert(byte(&env,0,-49)==STACK_ZERO && byte(&env,0,-32)==STACK_ZERO);
 fresh(&env);p=pointer(-32,-16);clobber_stack_argument(&env,&p,8);
 assert(byte(&env,0,-48)==STACK_MISC && byte(&env,0,-41)==STACK_MISC);
 assert(byte(&env,0,-40)==STACK_ZERO && byte(&env,0,-49)==STACK_ZERO);
 fresh(&env);p=pointer(0,8);p.var_off.mask=1;p.smin_value=-56;p.smax_value=-40;
 clobber_stack_argument(&env,&p,8);
 assert(byte(&env,0,-56)==STACK_MISC && byte(&env,0,-33)==STACK_MISC);
 assert(byte(&env,0,-57)==STACK_ZERO && byte(&env,0,-32)==STACK_ZERO);
 fresh(&env);p=pointer(-32,8);p.frameno=1;clobber_stack_argument(&env,&p,0);
 assert(byte(&env,1,-24)==STACK_MISC && byte(&env,1,-1)==STACK_MISC);
 assert(byte(&env,1,-25)==STACK_ZERO && byte(&env,0,-24)==STACK_ZERO);
 fresh(&env);p=pointer(-32,0);
 env.frames[0].stack[3].spilled_ptr=pointer(-104,8);
 memset(env.frames[0].stack[3].slot_type,STACK_SPILL,8);
 clobber_stack_argument(&env,&p,8);
 assert(byte(&env,0,-96)==STACK_MISC && byte(&env,0,-1)==STACK_MISC);
 assert(byte(&env,0,-97)==STACK_ZERO);
 fresh(&env);p=(struct bpf_reg_state){.type=SCALAR_VALUE};clobber_stack_argument(&env,&p,128);
 assert(byte(&env,0,-1)==STACK_ZERO && byte(&env,0,-128)==STACK_ZERO);
 struct btf btf;struct btf_type proto={.type=1};
 fresh(&env);env.regs[1]=pointer(-48,0);
 assert(!native_prototype_record_result(&env,&btf,&proto,true));
 assert(byte(&env,0,-48)==STACK_MISC && byte(&env,0,-25)==STACK_MISC);
 assert(byte(&env,0,-49)==STACK_ZERO && byte(&env,0,-24)==STACK_ZERO);
 assert(byte(&env,0,-40)==STACK_SPILL && env.frames[0].stack[4].spilled_ptr.type==PTR_RESULT);
 assert(env.frames[0].stack[4].spilled_ptr.var_off.value==123 && env.scratched==BIT(4));
 fresh(&env);env.regs[1]=pointer(-45,0);
 assert(!native_prototype_record_result(&env,&btf,&proto,true));
 assert(byte(&env,0,-37)==STACK_MISC && !env.scratched);
 fresh(&env);env.regs[1]=pointer(0,0);env.regs[1].var_off.mask=1;
 env.regs[1].smin_value=-64;env.regs[1].smax_value=-48;
 assert(!native_prototype_record_result(&env,&btf,&proto,true));
 assert(byte(&env,0,-64)==STACK_MISC && byte(&env,0,-25)==STACK_MISC && !env.scratched);
 fresh(&env);env.regs[1]=pointer(-144,0);
 assert(!native_prototype_record_result(&env,&btf,&proto,true));
 assert(byte(&env,0,-128)==STACK_MISC && byte(&env,0,-120)==STACK_ZERO && !env.scratched);
 fresh(&env);env.regs[1].type=PTR_RESULT;
 assert(!native_prototype_record_result(&env,&btf,&proto,true));
 assert(byte(&env,0,-1)==STACK_ZERO && !env.scratched);
 fresh(&env);return_type.size=16;
 assert(!native_prototype_record_result(&env,&btf,&proto,false));
 assert(env.regs[0].type==SCALAR_VALUE && env.regs[3].type==PTR_RESULT && auxiliary.returns_two_regs);
 fresh(&env);env.regs[1]=pointer(-48,0);native_result_buffer_state(&env,0);
 assert(byte(&env,0,-48)==STACK_MISC && byte(&env,0,-25)==STACK_MISC);
 assert(byte(&env,0,-40)==STACK_SPILL && env.scratched==BIT(4));
 assert(env.frames[0].stack[4].spilled_ptr.type==(PTR_TO_MEM|MEM_RDONLY));
 assert(env.frames[0].stack[4].spilled_ptr.mem_size==16);
 assert(env.frames[0].stack[4].spilled_ptr.mem_stable==BPF_MEM_KERNEL_STABLE);
 fresh(&env);env.regs[1]=pointer(-45,0);native_result_buffer_state(&env,0);
 assert(byte(&env,0,-37)==STACK_MISC && !env.scratched);
 fresh(&env);env.regs[1]=pointer(-48,0);metadata_failure=true;native_result_buffer_state(&env,0);
 assert(byte(&env,0,-40)==STACK_MISC && !env.scratched);
 fresh(&env);env.regs[1].type=PTR_RESULT;native_result_buffer_state(&env,0);
 assert(byte(&env,0,-1)==STACK_ZERO && !env.scratched);
}
'''
    clobber_binary = tmp_path/'native-stack-clobber-control'
    subprocess.run(['clang-18', '-x', 'c', '-', '-o', clobber_binary],
                   input=clobber_control, text=True, check=True)
    subprocess.run([clobber_binary], check=True)
    workers = path('test-image-export-workers')
    for losses, census in [(1, False), (2, False), (1, True), (2, True)]:
        capture = tmp_path/f'worker-loss-{losses}-{int(census)}'
        capture.mkdir()
        # The binary also replays 100 planned entries with 70 lost loads over
        # two workers, so a batch needing more replacements than it may run at
        # once still states every entry (census 2026-11-15 lost 7,688).
        subprocess.run([workers, capture, str(losses), str(int(census))], check=True)
        rows = (capture/'loads.csv').read_text().splitlines()
        assert 'stable,verified,0,0' in rows
        lost = [row for row in rows if row.startswith('lost,')]
        assert len(lost) == 1, rows
        # One loss is retried and reaches a verdict: an image-path object takes
        # the trusted tier, a verify-only object keeps the verdict it exists for.
        assert lost[0].startswith(
            'lost,pipeline_bug,' if losses > 1 else
            'lost,verified,' if census else 'lost,trusted,')
        log = (capture/'progress.log').read_text()
        assert 'AOT load retried after worker loss' in log
        assert ('AOT load stopped lost' in log) == (losses > 1)
        assert (capture/'.loads-0.csv').exists()  # Joined diagnostics remain raw evidence.
    source = tmp_path/'source.c'
    obj = tmp_path/'source.o'
    source.write_text('int root(void){return 1;}')
    subprocess.run(['clang-18', '-target', 'bpf', '-c', source, '-o', obj], check=True)
    plan = tmp_path/'image.tsv'
    plan.write_text('source.o\troot\troot\tauto\t-\n')
    files = {'source.o': str(obj), 'image.tsv': str(plan)}
    (tmp_path/'files.json').write_text(json.dumps(files))
    config = tmp_path/'config'; config.write_text('CONFIG_BLOCK=y\n')
    seen = []
    actual_export_units = export.export_units
    def export_units(inputs, args):
        assert inputs['source.o'] == obj and inputs['image.tsv'] == plan
        assert args.driver == tmp_path/'driver'
        seen.append(inputs)
    monkeypatch.setattr(export, 'export_units', export_units)
    monkeypatch.setattr(export, 'collect', lambda *args, **kwargs: [])
    argv = ['export', '--files', str(tmp_path/'files.json')]
    for flag, path in [('driver', tmp_path/'driver'), ('kernel-image', tmp_path/'bzImage'),
                       ('run', tmp_path/'run'), ('output', tmp_path/'out'),
                       ('native', tmp_path/'native.o'), ('objtool', tmp_path/'objtool'),
                       ('config', config), ('source-config', config)]:
        argv += ['--'+flag, str(path)]
    monkeypatch.setattr(sys, 'argv', argv)
    export.main()
    assert seen == [{'source.o': obj, 'image.tsv': plan}]


    # The census uses the same guest transport, but never the JIT collector.
    import csv, gzip, io
    from types import SimpleNamespace
    from tools.aot.census_export import summarize_verification
    plan.write_text(''.join(f'source{i}.o\troot\troot{i}\tauto\t-\n' for i in range(6)))
    files = {'source'+str(i)+'.o': str(obj) for i in range(6)} | {'image.tsv': str(plan)}
    (tmp_path/'files.json').write_text(json.dumps(files))
    census_rc = [0]
    def census_guest(scratch, capture, image, supplied, launch, *args, **kwargs):
        assert '/image_export --verify-only --load-cpu-seconds 60 /image.tsv' in launch
        raw = capture/'run/objects';raw.mkdir(parents=True)
        (raw.parent/'export.rc.gz').write_bytes(gzip.compress(b'%d\n' % census_rc[0]))
        table = io.StringIO()
        fields = ['function','tier','load_error','verified_error','program','verifier_log_level','rejection','bodies']
        writer = csv.DictWriter(table, fields, lineterminator='\n');writer.writeheader()
        for i, (tier, code, log) in enumerate([
                ('verified', 0, ''), ('rejected', -13, "R1 invalid mem access 'scalar'"),
                ('rejected', -28, '14: (8d) callx r0\nsafe policy: func#0 insn 14 verified -> unver'),
                ('load_infrastructure', -2, ''),
                ('budget_exceeded', -62, 'load CPU budget exceeded: 60 seconds')]):
            writer.writerow(dict(function='root'+str(i),tier=tier,load_error=code,verified_error=code,
                                 program='entry-'+str(i),verifier_log_level=4,rejection=log,bodies=1))
        (raw/'loads.csv.gz').write_bytes(gzip.compress(table.getvalue().encode()))
        (raw/'objects.csv.gz').write_bytes(gzip.compress(b'program,index,function,tier,error,file,bytes,jit_error\n'))
    monkeypatch.setattr(export, 'guest', census_guest)
    monkeypatch.setattr(export, 'export_units', actual_export_units)
    def forbidden(*args, **kwargs):
        raise AssertionError('census attempted JIT collection')
    monkeypatch.setattr(export, 'collect', forbidden)
    monkeypatch.setattr(sys, 'argv', argv+['--verify-only'])
    export.main()
    rows = json.loads((tmp_path/'out/verifications.json').read_text())
    assert [row['status'] for row in rows] == ['verified','rejected','incomplete','load_infrastructure','budget_exceeded','incomplete']
    assert rows[4]['first_error_class'] == 'budget_exceeded'
    assert rows[4]['first_diagnostic'] == 'load CPU budget exceeded: 60 seconds'
    assert rows[1]['first_error_class'] == 'pointer_provenance'
    assert rows[0]['caller_context_calls'] is None
    assert rows[0]['source_invariant_metadata'] is False
    assert rows[2]['log_truncated'] and rows[5]['body_count_source'] == 'prepared_elf'
    assert not (tmp_path/'out/manifest.json').exists()
    # A batch whose guest lost a load must not read as complete: its rc reaches
    # the caller, so census_export reruns it instead of reusing a short plan.
    census_rc[0] = 1
    with pytest.raises(SystemExit) as stopped:
        export.main()
    assert stopped.value.code == 1
    baseline = tmp_path/'baseline.json'
    baseline.write_text(json.dumps([dict(function='vfs_read', tier='trusted'),
                                    dict(function='ext4_file_read_iter', tier='native')]))
    reported = [dict(row, batch='batch-000', function='vfs_getattr' if i == 0 else
                    'vfs_read' if i == 1 else row['function']) for i, row in enumerate(rows)]
    (tmp_path/'out/kernel.config').write_text(config.read_text())
    summarize_verification(tmp_path/'out', reported, baseline_manifest=baseline)
    targets = {row['function']: row for row in csv.DictReader((tmp_path/'out/target-functions.csv').open())}
    assert targets['vfs_getattr']['tier'] == 'verified'
    assert targets['vfs_getattr']['first_diagnostic'] == ''
    assert targets['vfs_read']['tier'] == 'trusted' and targets['vfs_read']['tier_source'] == 'retained export'
    assert targets['vfs_read']['census_status'] == 'rejected'
    assert targets['vfs_read']['first_diagnostic'] == "R1 invalid mem access 'scalar'"
    assert targets['ext4_file_read_iter']['tier'] == 'native'
    assert targets['ext4_file_read_iter']['census_status'] == 'absent'
    assert targets['tcp_sendmsg']['tier'] == 'unobserved'

    receipt = json.loads((tmp_path/'out/receipt.json').read_text())
    assert receipt['entry_programs'] == 6 and receipt['verified_entry_programs'] == receipt['verified_bodies'] == 1
    assert receipt['configuration_file'] == 'kernel.config'
    assert receipt['verified_target_functions'] == 1 and receipt['target_functions'] == 25
    assert receipt['bodies_note'] == 'includes private subprogram copies'
    assert set(receipt['missing_exported_objects']) == {'vfs_read', 'ext4_file_read_iter'}
    assert receipt['target_export_manifest'] == str(baseline)
    old = tmp_path/'old';old.mkdir();(old/'accepted.json').write_text(json.dumps([rows[0],rows[1]]))
    summarize_verification(tmp_path/'out', [dict(row,batch='batch-000') for row in rows], old)
    assert len(json.loads((tmp_path/'out/receipt.json').read_text())['regressions']) == 1

    # Diagnostic origins distinguish actual loads/results from entry arguments.
    from tools.eval.whole_image.verifier_diagnostics import pointer_origin
    head = "Validating root() func#0...\n0: R1=trusted_ptr_or_null_t(id=1)\n"
    direct = head + "0: (bf) r7 = r1\n1: (79) r0 = *(u64 *)(r7 +0)\n"
    assert pointer_origin(direct, 7, 1)['origin'] == 'entry_argument'
    field = head + "0: (79) r2 = *(u64 *)(r1 +8)\n1: (bf) r7 = r2\n2: (79) r0 = *(u64 *)(r7 +0)\n"
    assert pointer_origin(field, 7, 2)['origin'] == 'field_load'
    observed = pointer_origin(field, 7, 2)
    assert observed['base_register_type'] == 'trusted_ptr_or_null_t(id=1)'
    assert observed['base_source_argument'] == 1 and observed['field_width_bits'] == 64
    from tools.eval.whole_image.verifier_diagnostics import field_type_groups
    model = dict(type_versions={'t': [dict(fields=[['next', 'ptr(struct item)', 64, 0]])]}, functions={})
    fields, groups = field_type_groups([observed], model)
    assert fields[0]['field_btf_type'] == 'ptr(struct item)' and groups[0]['definitions'] == 1
    for shape, expected in [('ptr(const (anon)(struct t))', 't'),
                            ('ptr(typedef handle_t(struct t))', 't'),
                            ('ptr(volatile(const(union t)))', 't'),
                            ('ptr(ptr(struct t))', 'unresolved'),
                            ('ptr(void)', 'unresolved')]:
        qualified = dict(observed, base_register_type='mem(sz=16)',
                         base_source_argument=1, base_source_argument_owner='qualified')
        model['functions']['qualified'] = [dict(canonical_prototype=json.dumps(['fn','void',[shape]]))]
        fields, _ = field_type_groups([qualified], model)
        assert fields[0]['base_btf_type'] == expected
        assert fields[0]['field_btf_type'] == ('ptr(struct item)' if expected == 't' else 'unresolved')
    reused = head + '0: (b7) r1 = 0\n1: (79) r7 = *(u64 *)(r1 +8)\n2: (79) r0 = *(u64 *)(r7 +0)\n'
    assert pointer_origin(reused, 7, 2)['base_register_type'] == 'scalar'
    call = head + "0: (85) call native_result#1\n1: (bf) r8 = r0\n2: (79) r0 = *(u64 *)(r8 +0)\n"
    assert pointer_origin(call, 8, 2)['origin'] == 'call_result'
    spill = head + "0: (7b) *(u64 *)(r10 -8) = r1\n1: (79) r7 = *(u64 *)(r10 -8)\n2: (79) r0 = *(u64 *)(r7 +0)\n"
    assert pointer_origin(spill, 7, 2)['origin'] == 'entry_argument'
    assert pointer_origin('truncated', 7, 2)['origin'] == 'unknown'
    null = head + '0: (b7) r7 = 0\n1: (79) r0 = *(u64 *)(r7 +8)\n'
    observed = pointer_origin(null, 7, 1)
    assert (observed['origin'], observed['value'], observed['opcode']) == ('immediate', 0, 0xb7)
    # Immediate bits alone are an observed producer, never a pointer proof.
    address = head + '0: (18) r7 = 0xffffffff81234000\n1: (79) r0 = *(u64 *)(r7 +8)\n'
    assert pointer_origin(address, 7, 1)['origin'] == 'immediate'

    # Prototype diagnostics keep conditional own-body results out of acceptance.
    from tools.aot.census_export import prototype_body_status, summarize_private_prototypes
    copied = dict(rows[1], diagnostic="Validating root() func#0...\nValidating copy() func#1...\nR1 invalid mem access 'scalar'", caller_context_calls=0)
    assert prototype_body_status(copied) == 'conditionally_passed_copy_rejected'
    assert prototype_body_status(dict(copied, prototype_entry_changed=True)) == 'entry_metadata_changed_incomplete'
    assert prototype_body_status(dict(rows[1], instruction=8, diagnostic='', caller_context_calls=1)) == 'not_isolated_caller_context'
    profiles = [dict(rows[0], status='prototype_pass'), copied]
    diagnostic_out = tmp_path/'prototype'; diagnostic_out.mkdir()
    summarize_private_prototypes(diagnostic_out, profiles)
    assert json.loads((diagnostic_out/'accepted.json').read_text()) == []
    assert json.loads((diagnostic_out/'receipt.json').read_text())['accepted_set_published'] is False

    # A verifier edit reloads no object of the image path (changes.md 2026-11-14).
    options = SimpleNamespace(run=tmp_path/'reload', previous_plan=plan.read_text().splitlines(),
                              constant_pools=None, verifier_inputs=[obj], jit_inputs=[],
                              driver=obj, config=config, source_config=config, objtool=obj)
    options.run.mkdir()
    selected = export.reload_plan(files, options)
    for i, entry in enumerate(selected['state']['objects'].values()):
        entry['tier'] = ['verified','trusted','pipeline_bug','trusted','verified','trusted'][i]
    (options.run/'verdicts.json').write_text(json.dumps(selected['state']))
    assert export.reload_plan(files, options)['pending'] == []
    for entry in selected['state']['objects'].values():
        entry['verifier'] = {}
    (options.run/'verdicts.json').write_text(json.dumps(selected['state']))
    assert export.reload_plan(files, options)['pending'] == []


@pytest.mark.guest
def test_global_argument_context(request):
    """Prove actual stack aliases and reject invalid addresses on the real verifier."""
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image is not None and output is not None
    subprocess.run([sys.executable, str(root/'verifier/tools/componentizer/effects/controls.py'),
                    '--tree', str(image.resolve().parent.parent), '--output', str(output.resolve())], check=True)
