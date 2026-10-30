"""A fresh configured source set reaches the ordinary compiler without a census."""
import json
import os
import re
from pathlib import Path
import subprocess
import sys

from tests.toolchain import build


def test_current_stages_compile_the_source_set_with_its_own_native_layout(tmp_path):
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root/'tools/eval/whole_image'))
    import run as runner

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
    failed = next(row for row in rows if row['function'] == 'invalid_source')
    assert failed['object'] == ''
    assert (output/failed['id']/'logs/source-control.pipeline-bug.json').is_file()
    assert (output/'native-image/vmlinux').resolve() == native
    assert (compiler/'vmlinux').read_bytes() == b'old image is not this source layout'

    # A backend-only repair must not replay extraction or source passes. The
    # earlier source rejection remains visible while all emitted bodies are
    # rebuilt from their actual retained backend inputs.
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
