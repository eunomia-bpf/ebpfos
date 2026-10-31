"""Use real ELF linking to check removal of AOT admission predictions.

These native object fixtures test metadata and symbol binding, not BPF
verification, JIT emission or execution of a kernel function.
"""
import subprocess

from tools.aot.elf import ELF
from tools.aot.jit import finish
from tools.aot.link import link
from tools.aot.manifest import manifest


def test_additional_body_keeps_its_section_and_reaches_the_final_link(tmp_path):
    native_source = tmp_path/'native.c'
    native_source.write_text('int resident(void) { return 7; }')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    native_source, '-o', native], check=True)
    source = tmp_path/'body.S'
    source.write_text('''
.section .text.additional,"ax",@progbits
.globl additional
.type additional,@function
additional:
lea 11(%rdi),%eax
ret
.size additional,.-additional
.section .bpf.aot.offsets,"",@progbits
.long 0
.section .note.GNU-stack,"",@progbits
''')
    raw, body = tmp_path/'raw.o', tmp_path/'body.o'
    subprocess.run(['clang-18', '-c', source, '-o', raw], check=True)
    finish(raw, body, section='.kernel.special.text')
    assert ELF(body).sections[next(ELF(body).functions())[2]].name == '.kernel.special.text'
    records = tmp_path/'objects.csv'
    records.write_text('program,index,tier,error,file,bytes\np,0,1,0,body.o,0\n')
    entries = manifest([records], native_image=native)
    assert entries == [dict(function='additional', object=str(body), tier='trusted', new=True)]
    # A collection-time absence flag is optional metadata. A valid exported
    # definition still reaches the final link when that old flag is absent.
    entries[0].pop('new')
    linked = tmp_path/'combined.o'
    counts = link(native, linked, tmp_path/'tiers.csv', replacements=entries)
    assert counts['trusted'] == 1 and counts['native'] == 1
    caller = tmp_path/'caller.c'
    caller.write_text('extern int additional(int),resident(void); '
                      'int main(void){return additional(4)!=15 || resident()!=7;}')
    binary = tmp_path/'caller'
    subprocess.run(['clang-18', '-no-pie', caller, linked, '-o', binary], check=True)
    subprocess.run([binary], check=True)


    # A later native link can now contain a body absent at collection time.
    # Its old "new" label must not prevent the same original replacement.
    native_source.write_text('int resident(void){return 7;} int additional(int v){return v;}')
    entries[0]['new'] = True
    current_native = tmp_path/'current-native.o'
    subprocess.run(['clang-18', '-c', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    native_source, '-o', current_native], check=True)
    link(current_native, linked, tmp_path/'current-tiers.csv', replacements=entries)
    subprocess.run(['clang-18', '-no-pie', caller, linked, '-o', binary], check=True)
    subprocess.run([binary], check=True)


def test_collector_retains_bodies_until_the_real_image_link(tmp_path):
    import csv
    import gzip
    import io
    import pytest
    from tools.aot.export import collect

    # Two valid bodies share native .text. The collector must preserve both;
    # the final editor must avoid replacing that entire section for one body.
    source = tmp_path/'native.c'
    source.write_text('int first(void){return 1;} int second(void){return 2;}')
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-c', '-fno-asynchronous-unwind-tables',
                    source, '-o', native], check=True)
    raw = tmp_path/'raw'
    objects = raw/'run/objects'
    objects.mkdir(parents=True)
    (objects.parent/'export.rc.gz').write_bytes(gzip.compress(b'0\n'))
    rows = []
    for ordinal, name in enumerate(('first', 'second')):
        assembly = tmp_path/(name+'.S')
        assembly.write_text(f'''
.section .text.{name},"ax",@progbits
.globl {name}
.type {name},@function
{name}:
mov ${ordinal+11},%eax
ret
.size {name},.-{name}
.section .bpf.aot.offsets,"",@progbits
.long 0
.section .note.GNU-stack,"",@progbits
''')
        body = tmp_path/(name+'.o')
        subprocess.run(['clang-18', '-c', assembly, '-o', body], check=True)
        (objects/(body.name+'.gz')).write_bytes(gzip.compress(body.read_bytes()))
        rows.append(dict(program='p'+str(ordinal), index=1, function=name,
                         tier=1, error=0, file=body.name, bytes=body.stat().st_size))
    table = io.StringIO()
    writer = csv.DictWriter(table, list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    (objects/'objects.csv.gz').write_bytes(gzip.compress(table.getvalue().encode()))
    (objects/'loads.csv.gz').write_bytes(gzip.compress(
        ('function,tier,load_error,verified_error\n' + ''.join(
            f'{row["function"]},trusted,0,-13\n' for row in rows)).encode()))
    entries = collect(raw, tmp_path/'finished', native, None, None)
    assert {entry['function'] for entry in entries} == {'first', 'second'}
    # The outer batch collector must preserve these independent addresses too.
    # Reuse actual ELF exports; no guest execution is claimed by this control.
    import argparse
    import json
    import shutil
    from tools.aot.census_export import run
    batches = tmp_path/'batches'
    shutil.copytree(raw, batches/'batch-000')
    plan = tmp_path/'image.tsv'
    plan.write_text('body.o\tp\tfirst\tauto\t-\n')
    files = tmp_path/'files.json'
    # The export plan consumes BPF compiler input; the collected bodies above
    # are x86 JIT output. Keep both real ELF architectures in the fixture.
    bpf_source = tmp_path/'input.bpf.c'
    bpf_source.write_text('__attribute__((section("syscall"))) int p(void *ctx){return 0;}')
    bpf_input = tmp_path/'input.bpf.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-c',
                    bpf_source, '-o', bpf_input], check=True)
    files.write_text(json.dumps({'image.tsv': str(plan), 'body.o': str(bpf_input)}))
    config = tmp_path/'config'
    config.write_text('')
    joined = tmp_path/'joined'
    options = argparse.Namespace(files=files, constant_pools=None, output=joined,
        run=batches, native=native, batch_size=1, driver=body, kernel_image=native,
        objtool=body, config=config, source_config=config, memory_mib=4096,
        timeout_seconds=1200, collect_only=True, resume=False)
    run(options)
    assert {e['function'] for e in json.loads((joined/'manifest.json').read_text())} == {'first', 'second'}
    # A later failed guest must remove the old aggregate input and must not
    # publish its successful prefix as a complete image. Preserve batch output
    # so collect-only can finish after the actual failure is repaired.
    plan.write_text(plan.read_text()*2)
    shutil.copytree(raw, batches/'batch-001')
    export_status = batches/'batch-001/run/export.rc.gz'
    export_status.write_bytes(gzip.compress(b'1'))
    with pytest.raises(RuntimeError, match='incomplete export guests'):
        run(options)
    assert not (joined/'manifest.json').exists()
    assert (joined/'batch-000/objects/manifest.json').exists()
    assert json.loads((joined/'transport-failures.json').read_text()) == [dict(batch='batch-001', rc=1)]
    export_status.write_bytes(gzip.compress(b'0'))
    run(options)
    assert {e['function'] for e in json.loads((joined/'manifest.json').read_text())} == {'first', 'second'}
    # Independent bodies sharing one native section use the same replacement
    # path. Neither the collector nor linker keeps either body native.
    link(native, tmp_path/'image.o', tmp_path/'tiers.csv', replacements=entries)
    source.write_text('extern int first(void),second(void); '
                      'int main(void){return first()!=11 || second()!=12;}')
    subprocess.run(['clang-18', '-no-pie', source, tmp_path/'image.o',
                    '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)


def test_operand_binding_uses_the_final_link(tmp_path):
    # Local names in a combined object are not definitions for a new global
    # relocation. Preserve that relocation until its real provider joins.
    native_parts = []
    for name, body in [
        ('root', 'int entry(void){return 0;}'),
        ('left', 'static int dependency(void){return 3;} int left(void){return dependency();}'),
        ('right', 'static int dependency(void){return 5;} int right(void){return dependency();}'),
    ]:
        source = tmp_path/(name+'.c')
        source.write_text(body)
        obj = tmp_path/(name+'.o')
        subprocess.run(['clang-18', '-c', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                        source, '-o', obj], check=True)
        native_parts.append(obj)
    raw = tmp_path/'entry.S'
    raw.write_text('''
.section .text.entry,"ax",@progbits
.globl entry
.type entry,@function
entry:
push %rbp
mov %rsp,%rbp
call dependency
pop %rbp
ret
.size entry,.-entry
.section .note.GNU-stack,"",@progbits
''')
    jit = tmp_path/'entry.o'
    subprocess.run(['clang-18', '-c', raw, '-o', jit], check=True)
    caller = tmp_path/'caller.c'
    caller.write_text('extern int entry(void);int main(void){return entry()!=41;}')
    provider = tmp_path/'provider.c'
    provider.write_text('int dependency(void){return 41;}')
    for label, parts in [('absent', native_parts[:1]), ('ambiguous-local', native_parts)]:
        native = tmp_path/(label+'.o')
        subprocess.run(['ld.lld-18', '-r', *parts, '-o', native], check=True)
        combined = tmp_path/(label+'-aot.o')
        link(native, combined, tmp_path/(label+'.csv'), replacements=[
            dict(function='entry', object=str(jit), tier='trusted')])
        failed = subprocess.run(['clang-18', '-no-pie', caller, combined,
                                 '-o', tmp_path/(label+'-missing')], capture_output=True, text=True)
        assert failed.returncode and 'dependency' in failed.stderr
        binary = tmp_path/(label+'-check')
        subprocess.run(['clang-18', '-no-pie', caller, provider, combined, '-o', binary], check=True)
        subprocess.run([binary], check=True)
