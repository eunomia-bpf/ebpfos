"""A fresh configured source set reaches the ordinary compiler without a census."""
import json
import csv
import os
import re
from pathlib import Path
import subprocess
import sys

from tests.toolchain import build


def test_current_stages_compile_the_source_set_with_its_own_native_layout(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root/'tools/eval/whole_image'))
    import run as runner

    scratch = tmp_path/'scratch'
    scratch.mkdir()
    monkeypatch.setenv('TMPDIR', str(scratch))

    compiler = tmp_path/'compiler'
    compiler.mkdir()
    for name, source, _ in runner.PLUGINS:
        if name != 'asm-files':
            (compiler/(name+'.so')).symlink_to(build(source, plugin=True))
    reader = build('whole_kernel/batch_units.cpp')
    # Keep the real extractor's stdout open until its first completed unit
    # has actually compiled. An extract-everything-then-compile caller would
    # deadlock here; the deadline belongs only to this test fixture.
    extractor = compiler/'units'
    extractor.write_text(f'''#!{sys.executable} -I
import pathlib, subprocess, sys, time
subprocess.run([{str(reader)!r}, *sys.argv[1:]], check=True)
compiled = pathlib.Path({str(tmp_path/'compiled/0/program.o')!r})
deadline = time.monotonic()+30
while not compiled.exists():
    if time.monotonic() > deadline:
        raise SystemExit('compiler did not consume a completed extraction')
    time.sleep(0.01)
''')
    extractor.chmod(0o755)
    (compiler/'bpf-codegen').symlink_to('/usr/bin/llc-18')
    # Reusing compiler tools must not adopt an earlier image's type data.
    (compiler/'vmlinux').write_bytes(b'old image is not this source layout')
    source = tmp_path/'source.c'
    source.write_text('''
struct configured { unsigned long padding[2]; unsigned long value; };
__attribute__((noinline,used))
unsigned long read_value(struct configured *p) { return p->value; }
__attribute__((noinline,used,section(".init.text")))
unsigned long setup_value(unsigned long x) { return x+7; }
__attribute__((noinline,used))
unsigned invalid_source(unsigned x) { return x+9; }
''')
    native, ir = tmp_path/'native.o', tmp_path/'source.bc'
    for output, flags in ((native, []), (ir, ['-emit-llvm'])):
        subprocess.run(['clang-18', '-O2', '-g', '-gdwarf-4', *flags,
                        '-c', source, '-o', output], check=True)
    subprocess.run([os.environ.get('RT_NATIVE_PAHOLE', 'pahole'), '-J', native], check=True)
    # Supply invalid control directly in the compiler input. Native C
    # optimization can erase undefined control before the source pass sees it.
    text = subprocess.check_output(['llvm-dis-18', ir, '-o', '-'], text=True)
    start = text.rfind('define ', 0, text.index('@invalid_source('))
    begin = text.index('{', start)
    end = text.index('\n}', begin)
    location = re.findall(r'!dbg !\d+', text[begin:end])[-1]
    text = text[:begin+1]+f'''
  br i1 poison, label %yes, label %no, {location}
yes:
  ret i32 1, {location}
no:
  ret i32 2, {location}
'''+text[end:]
    subprocess.run(['llvm-as-18', '-o', ir], input=text, text=True, check=True)
    output = tmp_path/'compiled'
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel', 'compile-source', '--source', ir,
                    '--compiler', compiler, '--native', native, '--output', output],
                   cwd=root, check=True, timeout=45)
    rows = json.loads((output/'compilation.json').read_text())
    assert {row['function']: row['stage'] for row in rows} == {
        'read_value': 'compiled', 'setup_value': 'compiled',
        'invalid_source': 'source-control'}
    completed = [row for row in rows if row['stage'] == 'compiled']
    assert all((output/row['id']/'lowered.bc').is_file() for row in completed)
    assert all({p.name for p in (output/row['id']).glob('*.bc')} ==
               {'source.bc', 'lowered.bc'} for row in completed)
    sources = [output/row['id']/'source.bc' for row in rows]
    assert all(path.is_symlink() and path.resolve().is_relative_to(scratch)
               for path in sources)
    originals = {path.resolve(): path.read_bytes() for path in sources}
    assert [json.loads(line) for line in (output/'compilation.partial.jsonl').read_text().splitlines()] == rows
    failed = next(row for row in rows if row['function'] == 'invalid_source')
    assert failed['object'] == ''
    assert (output/failed['id']/'logs/source-control.pipeline-bug.json').is_file()
    assert (output/'native-image/vmlinux').resolve() == native
    assert (compiler/'vmlinux').read_bytes() == b'old image is not this source layout'

    # A backend-only repair must not replay extraction or source passes. The
    # earlier source rejection remains visible while all emitted bodies are
    # rebuilt from their actual retained backend inputs.
    extractor_text = extractor.read_text()
    extractor.unlink()
    for row in completed:
        Path(row['object']).unlink()
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel',
                    'compile-source', '--source', ir, '--compiler', compiler,
                    '--native', native, '--output', output, '--reemit-codegen'],
                   cwd=root, check=True, timeout=45)
    assert json.loads((output/'compilation.json').read_text()) == rows
    assert all(Path(row['object']).is_file() for row in completed)
    assert all(list((output/row['id']/'logs').glob('before-*-codegen.gz'))
               for row in completed)
    extractor.write_text(extractor_text)
    extractor.chmod(0o755)

    # An interrupted producer may have no final manifest. Continue its real
    # extracted units, retaining completed lowering and redoing its backend;
    # unfinished inputs still run the complete compiler pipeline.
    extracted = sources[0].resolve().parent
    lowered = output/completed[0]['id']/'lowered.bc'
    retained = lowered.read_bytes()
    source_receipt = output/completed[0]['id']/'logs/source-control.gz'
    source_stamp = source_receipt.stat().st_mtime_ns
    unfinished = output/completed[1]['id']
    (unfinished/'lowered.bc').unlink()
    Path(completed[1]['object']).unlink()
    (output/'compilation.json').unlink()
    extractor.unlink()
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel',
                    'compile-source', '--source', ir, '--compiler', compiler,
                    '--native', native, '--output', output,
                    '--resume-extracted', extracted], cwd=root, check=True, timeout=45)
    resumed = json.loads((output/'compilation.json').read_text())
    assert {r['function']:r['stage'] for r in resumed} == {r['function']:r['stage'] for r in rows}
    assert lowered.read_bytes() == retained
    assert source_receipt.stat().st_mtime_ns == source_stamp
    assert [json.loads(line) for line in (output/'compilation.partial.jsonl').read_text().splitlines()] == resumed
    extractor.write_text(extractor_text)
    extractor.chmod(0o755)
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel',
                    'compile-source', '--source', ir, '--compiler', compiler,
                    '--native', native, '--output', output],
                   cwd=root, check=True, timeout=45)
    assert all(path.read_bytes() == data for path, data in originals.items())
    assert all(path.resolve() not in originals for path in sources)


def test_extracted_local_types_and_shared_globals_keep_source_meaning(tmp_path):
    source = tmp_path/'types.c'
    source.write_text('''
struct shared { long bias; } shared_state = {17};
long first(long x) {
    struct local { long value; } item = {x};
    asm volatile("" : "+m"(item));
    return item.value + shared_state.bias;
}
long second(long x) {
    struct local { long pad[3]; long value; } item = {{x,x+1,x+2}, x*3};
    asm volatile("" : "+m"(item));
    return item.value + item.pad[2] + shared_state.bias;
}
''')
    ir, units = tmp_path/'source.bc', tmp_path/'units'
    subprocess.run(['clang-18', '-O1', '-g', '-gdwarf-4', '-emit-llvm', '-c',
                    source, '-o', ir], check=True)
    subprocess.run([build('whole_kernel/batch_units.cpp'), '--input', ir,
                    '--out', units], check=True)
    with (units/'functions-0.tsv').open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    objects = []
    for row in rows:
        unit = units/(row['id']+'.bc')
        text = subprocess.check_output(['llvm-dis-18', unit, '-o', '-'], text=True)
        sizes = re.findall(r'DICompositeType\(tag: DW_TAG_structure_type, name: "local"[^\n]*?size: (\d+)', text)
        assert sizes == ['64' if row['function'] == 'first' else '256']
        obj = tmp_path/(row['function']+'.o')
        subprocess.run(['clang-18', '-c', unit, '-o', obj], check=True)
        objects.append(obj)
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-O1', '-g', '-c', source, '-o', native,
                    '-Dfirst=native_first', '-Dsecond=native_second',
                    '-Dshared_state=native_shared_state'], check=True)
    main = tmp_path/'main.c'
    main.write_text('''
extern struct shared { long bias; } shared_state, native_shared_state;
long first(long), second(long), native_first(long), native_second(long);
int main(void) {
    for (long x=-50; x<50; ++x) {
        shared_state.bias = native_shared_state.bias = x*7;
        if (first(x)!=native_first(x) || second(x)!=native_second(x)) return 1;
    }
    return 0;
}
''')
    executable = tmp_path/'compare'
    subprocess.run(['clang-18', main, native, *objects, '-o', executable], check=True)
    subprocess.run([executable], check=True)
