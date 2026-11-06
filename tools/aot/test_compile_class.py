"""A fresh configured source set reaches the ordinary compiler without a census."""
from tools import toolchain
import json
import csv
import os
import re
from pathlib import Path
import subprocess
import sys

import pytest

from tests.toolchain import build


@pytest.mark.parametrize('failure_code', [7, -9])
def test_failed_extraction_keeps_later_modules_and_original_failure(tmp_path, monkeypatch, failure_code):
    """An extractor exit is incomplete input, not a native body verdict."""
    from tools.componentizer.whole_kernel import compile_source as producer
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'eval/whole_image'))
    import run as runner

    compiler = tmp_path/'compiler';compiler.mkdir()
    reader = compiler/'units'
    reader.write_text(f'''#!{sys.executable}
from pathlib import Path
import os, signal, sys
source = Path(sys.argv[sys.argv.index('--input')+1])
out = Path(sys.argv[sys.argv.index('--out')+1]);out.mkdir(parents=True,exist_ok=True)
shard = int(sys.argv[sys.argv.index('--shard')+1])
with (Path({str(tmp_path/'attempts')!r})).open('a') as stream:
    stream.write(source.name+'\\n')
with (out/('functions-'+str(shard)+'.tsv')).open('w') as stream:
    stream.write('id\\tfunction\\n');stream.flush()
    if shard == 0:
        stream.write('0\\t'+source.stem+'\\n');stream.flush()
        (out/'0.bc').write_bytes(source.read_bytes())
        print('0', flush=True)
if source.stem.startswith('failed'):
    print('original extraction failure: '+source.name, file=sys.stderr, flush=True)
    if {failure_code} < 0: os.kill(os.getpid(), -{failure_code})
    raise SystemExit({failure_code})
''')
    reader.chmod(0o755)
    sources = [tmp_path/(name+'.bc') for name in ('failed-first', 'independent', 'failed-last')]
    for source in sources:source.write_bytes(b'controller test input, not executable IR')
    native = tmp_path/'native';native.write_bytes(b'controller native input')
    monkeypatch.setattr(runner, 'stages', lambda *args: [])
    def lower(compiler, source, folder, logs, stages, **options):
        obj = folder/'program.o';obj.write_bytes(b'controller result, not executable code')
        return 'compiled', '', obj
    monkeypatch.setattr(runner, 'lower', lower)
    output = tmp_path/'compiled'
    for attempt in range(2):
        with pytest.raises(subprocess.CalledProcessError) as failure:
            producer.compile_source(sources, compiler, native, output,
                                    jobs=2, cache=tmp_path/'cache', unit_source_root=None)
        assert failure.value.returncode == failure_code
        assert failure.value.cmd[failure.value.cmd.index('--input')+1] == str(sources[0])
        rows = [json.loads(line) for line in (output/'compilation.partial.jsonl').read_text().splitlines()]
        assert {row['id'] for row in rows} == {'0_0', '1_0', '2_0'}
        assert {row['function'] for row in rows} == {p.stem for p in sources}
        assert not (output/'compilation.json').exists()
        assert json.loads((output/'compilation-metrics.json').read_text())['complete'] is False
        assert 'original extraction failure: failed-first.bc' in (output/'extract-0.log').read_text()
        assert 'original extraction failure: failed-last.bc' in (output/'extract-2.log').read_text()
    # Only the successfully completed independent split is reusable. Both
    # interrupted splits must run again, even though they emitted a unit.
    assert sorted((tmp_path/'attempts').read_text().splitlines()) == sorted(2 * [
        'failed-first.bc', 'independent.bc', 'failed-last.bc', 'failed-first.bc', 'failed-last.bc'])


@pytest.mark.parametrize('multiple_modules', [False, True])
def test_checkpoint_records_completed_units_while_an_earlier_unit_runs(tmp_path, monkeypatch, multiple_modules):
    """Controller diagnostic: a blocked first job cannot hide a finished job."""
    from concurrent.futures import ThreadPoolExecutor
    import threading
    import time
    from tools.componentizer.whole_kernel import compile_source as producer
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root/'tools/eval/whole_image'))
    import run as runner
    output = tmp_path/'compiled'
    compiler = tmp_path/'compiler';compiler.mkdir()
    reader = compiler/'units'
    reader.write_text(f'''#!{sys.executable}
from pathlib import Path
import sys, time
source = Path(sys.argv[sys.argv.index('--input')+1])
out = Path(sys.argv[sys.argv.index('--out')+1]);out.mkdir(parents=True,exist_ok=True)
shard = int(sys.argv[sys.argv.index('--shard')+1])
shards = int(sys.argv[sys.argv.index('--shards')+1])
marker = Path({str(tmp_path/'readers')!r});marker.mkdir(exist_ok=True)
(marker/(source.stem+'-'+str(shard))).touch()
deadline = time.monotonic()+10
while len(list(marker.glob(source.stem+'-*'))) != shards:
    if time.monotonic()>deadline:raise SystemExit('readers did not start concurrently')
    time.sleep(.01)
names = [source.stem] if {multiple_modules} else ['first','second']
with (out/('functions-'+str(shard)+'.tsv')).open('w') as stream:
    stream.write('id\\tfunction\\n')
    for index, name in enumerate(names):
        if index % shards != shard:continue
        stream.write(str(index)+'\\t'+name+'\\n');stream.flush()
        (out/(str(index)+'.bc')).write_bytes(b'retained controller fixture')
        print(index, flush=True)
''')
    reader.chmod(0o755)
    native = tmp_path/'native';native.write_bytes(b'native fixture')
    sources = [tmp_path/(name+'.bc') for name in
               (('first', 'second') if multiple_modules else ('source',))]
    for source in sources:source.write_bytes(b'source fixture')
    release = threading.Event()
    monkeypatch.setattr(runner, 'stages', lambda *args: [])
    def lower(compiler, source, folder, logs, stages, **options):
        if folder.name in ('0', '0_0'):
            assert release.wait(10), 'test fixture was not released'
        obj = folder/'program.o'
        obj.write_bytes(b'controller fixture, not executable code')
        return 'compiled', '', obj
    monkeypatch.setattr(runner, 'lower', lower)
    with ThreadPoolExecutor(max_workers=1) as host:
        future = host.submit(producer.compile_source, sources, compiler, native,
                             output, jobs=2, cache=tmp_path/'cache', unit_source_root=None)
        try:
            deadline = time.monotonic()+5  # Fixture deadline, never a compiler limit.
            while time.monotonic() < deadline:
                checkpoint = output/'compilation.partial.jsonl'
                if checkpoint.exists() and checkpoint.read_text():
                    break
                time.sleep(.01)
            rows = [json.loads(line) for line in checkpoint.read_text().splitlines()]
            assert [row['function'] for row in rows] == ['second']
            assert not (output/'compilation.json').exists()
        finally:
            release.set()
        assert [row['function'] for row in future.result(timeout=10)] == ['first', 'second']

    # Worker count does not change the extraction key or manifest order.
    # A one-reader replay must restore the two-reader split without starting
    # the barrier-controlled extractor again.
    original = (output/'compilation.json').read_bytes()
    producer.compile_source(sources, compiler, native, output, jobs=1,
                            cache=tmp_path/'cache', unit_source_root=None)
    assert (output/'compilation.json').read_bytes() == original
    metrics = json.loads(__import__('gzip').decompress((output/'cache-metrics.json.gz').read_bytes()))
    assert metrics['operations']['source_extraction_reused'] == len(sources)
    if not multiple_modules:
        # A worker error closes the streaming iterator before waiting for the
        # readers. Neither reader may outlive this failed controller.
        reader.write_text(reader.read_text()+"\nimport time; time.sleep(30)\n")
        children = []
        popen = subprocess.Popen
        def start(*args, **options):
            process = popen(*args, **options)
            children.append(process)
            return process
        def fail(*args, **options):
            raise RuntimeError('compiler worker fixture failed')
        with monkeypatch.context() as scoped:
            scoped.setattr(producer.subprocess, 'Popen', start)
            scoped.setattr(runner, 'lower', fail)
            with pytest.raises(RuntimeError, match='compiler worker fixture failed'):
                producer.compile_source(sources, compiler, native, output, jobs=2,
                                        cache=tmp_path/'cache', unit_source_root=None)
        assert len(children) == 2 and all(p.returncode == -9 for p in children)
        from tools.eval.whole_image.test_batch import extraction
        extraction(toolchain.path('test-whole_kernel-batch_units'))



def test_current_stages_compile_the_source_set_with_its_own_native_layout(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root/'tools/eval/whole_image'))
    import run as runner

    monkeypatch.setenv('EBPFOS_SOURCE_CACHE', str(tmp_path/'cache'))
    scratch = tmp_path/'scratch'
    scratch.mkdir()
    monkeypatch.setenv('TMPDIR', str(scratch))

    compiler = tmp_path/'compiler'
    compiler.mkdir()
    for name, source, _ in runner.PLUGINS:
        if name != 'asm-files':
            (compiler/(name+'.so')).symlink_to(build(source, plugin=True))
    reader = toolchain.path('test-whole_kernel-batch_units')
    # Keep the real extractor's stdout open until its first completed unit
    # has actually compiled. An extract-everything-then-compile caller would
    # deadlock here; the deadline belongs only to this test fixture.
    extractor = compiler/'units'
    extractor.write_text(f'''#!{sys.executable} -I
import pathlib, subprocess, sys, time
marker = pathlib.Path({str(tmp_path/'extractions')!r})
with marker.open('a') as stream: stream.write('split\\n')
subprocess.run([{str(reader)!r}, *sys.argv[1:]], check=True)
compiled = pathlib.Path({str(tmp_path/'compiled/compilation.partial.jsonl')!r})
deadline = time.monotonic()+30
while not compiled.exists() or not compiled.stat().st_size:
    if time.monotonic() > deadline:
        raise SystemExit('compiler did not checkpoint a completed extraction')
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
    (tmp_path/'feature-bits.tsv').write_text('')  # This source fixture has no alternatives.
    native, ir = tmp_path/'native.o', tmp_path/'source.bc'
    for output, flags in ((native, []), (ir, ['-emit-llvm'])):
        subprocess.run(['clang-18', '-O2', '-g', '-gdwarf-4', *flags,
                        '-c', source, '-o', output], check=True)
    subprocess.run([os.environ.get('RT_NATIVE_PAHOLE', 'pahole'), '-J', native], check=True)
    output = tmp_path/'compiled'
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel', 'compile-source', '--source', ir,
                    '--compiler', compiler, '--native', native, '--output', output],
                   cwd=root, check=True, timeout=45)
    rows = json.loads((output/'compilation.json').read_text())
    assert {row['function']: row['stage'] for row in rows} == {
        'read_value': 'compiled', 'setup_value': 'compiled',
        'invalid_source': 'compiled'}
    completed = [row for row in rows if row['stage'] == 'compiled']
    assert all((output/row['id']/'lowered.bc').is_file() for row in completed)
    assert all({p.name for p in (output/row['id']).glob('*.bc')} ==
               {'source.bc', 'lowered.bc'} for row in completed)
    sources = [output/row['id']/'source.bc' for row in rows]
    assert all(path.is_file() and not path.is_symlink() for path in sources)
    originals = {path: path.read_bytes() for path in sources}
    # The unit cache retains reusable source, final IR and backend objects;
    # successful opt intermediates must not become another per-rung build.
    import hashlib
    retained = [*sources, *[output/r['id']/'lowered.bc' for r in completed],
                *[Path(r['object']) for r in completed]]
    expected_blobs = {hashlib.sha256(path.read_bytes()).hexdigest() for path in retained}
    assert {path.stem for path in (tmp_path/'cache/blobs').glob('*/*.gz')} <= expected_blobs
    snapshot = tmp_path/'retained-source.bc'
    snapshot.hardlink_to(sources[0])
    def checkpoint_rows():
        return {row['id']: row for row in map(json.loads,
            (output/'compilation.partial.jsonl').read_text().splitlines())}
    assert checkpoint_rows() == {row['id']: row for row in rows}
    assert (output/'native-image/vmlinux').resolve() == native
    assert (compiler/'vmlinux').read_bytes() == b'old image is not this source layout'

    # A backend-only repair must not replay extraction or source passes. The
    # emitted bodies are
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

    # An interrupted producer may have only some completed journal rows.
    # Use the same backend-repair path and cached source list: completed
    # lowerings stay intact, while unfinished units reach the full pipeline.
    lowered = output/completed[0]['id']/'lowered.bc'
    retained = lowered.read_bytes()
    source_receipt = output/completed[0]['id']/'logs/idioms.gz'
    source_stamp = source_receipt.stat().st_mtime_ns
    unfinished = output/completed[1]['id']
    (unfinished/'lowered.bc').unlink()
    Path(completed[1]['object']).unlink()
    (output/'compilation.json').unlink()
    checkpoint = output/'compilation.partial.jsonl'
    checkpoint.write_text(''.join(json.dumps(row)+'\n' for row in rows
                                   if row['id'] != completed[1]['id']))
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel',
                    'compile-source', '--source', ir, '--compiler', compiler,
                    '--native', native, '--output', output, '--reemit-codegen'],
                   cwd=root, check=True, timeout=45)
    resumed = json.loads((output/'compilation.json').read_text())
    assert {r['function']:r['stage'] for r in resumed} == {r['function']:r['stage'] for r in rows}
    assert lowered.read_bytes() == retained
    assert source_receipt.stat().st_mtime_ns == source_stamp
    assert checkpoint_rows() == {row['id']: row for row in resumed}
    extractor.write_text(extractor_text)
    extractor.chmod(0o755)
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel',
                    'compile-source', '--source', ir, '--compiler', compiler,
                    '--native', native, '--output', output],
                   cwd=root, check=True, timeout=45)
    import gzip
    metrics = json.loads(gzip.decompress((output/'cache-metrics.json.gz').read_bytes()))
    assert metrics['operations']['function_result_reused'] == len(rows)
    assert metrics['operations']['source_extraction_reused'] == 1
    assert metrics['operations']['source_unit_reused'] == len(rows)
    readers = len(os.sched_getaffinity(0))
    assert (tmp_path/'extractions').read_text().splitlines() == ['split'] * readers
    # Corrupt a later cached source unit after the first row can be restored.
    # Regenerate the split and repair the blob without scheduling that first
    # row twice, or hiding the original invalid bytes.
    import hashlib
    identity = hashlib.sha256(originals[sources[1]]).hexdigest()
    blob = tmp_path/'cache/blobs'/identity[:2]/(identity+'.gz')
    assert blob.is_file()
    blob.write_bytes(b'corrupt source input cache fixture')
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel',
                    'compile-source', '--source', ir, '--compiler', compiler,
                    '--native', native, '--output', output],
                   cwd=root, check=True, timeout=45)
    repaired = json.loads(gzip.decompress((output/'cache-metrics.json.gz').read_bytes()))
    assert repaired['operations']['source_extraction_invalid_executed'] == 1
    assert repaired['operations']['source_unit_reused'] == 1
    assert (tmp_path/'extractions').read_text().splitlines() == ['split'] * (2 * readers)
    assert len((output/'compilation.partial.jsonl').read_text().splitlines()) == len(rows)
    assert list((output/'invalid-cache-outputs').glob('*/observation.json.gz'))
    assert all(path.read_bytes() == data for path, data in originals.items())
    assert not snapshot.samefile(sources[0])
    assert snapshot.read_bytes() == originals[sources[0]]
    # AUDIT-009: cleaning regenerable extraction must leave every reusable
    # source and backend input readable in the requested output directory.
    import shutil
    for extraction in scratch.glob('compiler-source-*'):
        shutil.rmtree(extraction)
    assert all(path.read_bytes() == data for path, data in originals.items())
    for row in completed:
        subprocess.run(['opt-18', '-passes=verify', output/row['id']/'source.bc',
                        '-disable-output'], check=True)
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel',
                    'compile-source', '--source', ir, '--compiler', compiler,
                    '--native', native, '--output', output, '--reemit-codegen'],
                   cwd=root, check=True, timeout=45)

    # The partial journal cannot select an old lowering just because the
    # source still exposes the same function ID and name.
    prior = json.loads((output/'compilation.json').read_text())
    old = next(row for row in prior if row['function'] == 'read_value')
    old_unit = output/old['id']
    old_lowered = (old_unit/'lowered.bc').read_bytes()
    old_stamp = (old_unit/'logs/idioms.gz').stat().st_mtime_ns
    updated = subprocess.check_output(['llvm-dis-18', ir, '-o', '-'], text=True)
    assert 'load i64,' in updated
    updated = updated.replace('load i64,', 'load volatile i64,', 1)
    subprocess.run(['llvm-as-18', '-o', ir], input=updated, text=True, check=True)
    (output/'compilation.json').unlink()
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel',
                    'compile-source', '--source', ir, '--compiler', compiler,
                    '--native', native, '--output', output, '--reemit-codegen'],
                   cwd=root, check=True, timeout=45)
    changed = next(row for row in json.loads((output/'compilation.json').read_text())
                   if row['function'] == 'read_value')
    assert changed['id'] == old['id'] and changed['stage'] == 'compiled'
    assert changed['lowering_cache_key'] != old['lowering_cache_key']
    assert (old_unit/'lowered.bc').read_bytes() != old_lowered
    assert (old_unit/'logs/idioms.gz').stat().st_mtime_ns != old_stamp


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
    subprocess.run([toolchain.path('test-whole_kernel-batch_units'), '--input', ir,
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


@pytest.mark.parametrize('multiple_modules', [False, True])
def test_queued_units_survive_extractor_scratch_loss(tmp_path, monkeypatch, multiple_modules):
    """Ready input belongs to the run before a blocked worker can consume it."""
    from concurrent.futures import ThreadPoolExecutor
    import shutil
    import threading
    from tools.componentizer.whole_kernel import compile_source as producer
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'eval/whole_image'))
    import run as runner

    scratch = tmp_path/'scratch'; scratch.mkdir()
    monkeypatch.setenv('TMPDIR', str(scratch))
    compiler = tmp_path/'compiler'; compiler.mkdir()
    reader = compiler/'units'
    reader.write_text(f'''#!{sys.executable}
from pathlib import Path
import sys
source = Path(sys.argv[sys.argv.index('--input')+1])
out = Path(sys.argv[sys.argv.index('--out')+1]);out.mkdir(parents=True,exist_ok=True)
shard = int(sys.argv[sys.argv.index('--shard')+1])
shards = int(sys.argv[sys.argv.index('--shards')+1])
names = [source.stem] if {multiple_modules} else ['first','second','third']
with (out/('functions-'+str(shard)+'.tsv')).open('w') as stream:
    stream.write('id\\tfunction\\n')
    for index,name in enumerate(names):
        if index % shards != shard:continue
        stream.write(str(index)+'\\t'+name+'\\n');stream.flush()
        (out/(str(index)+'.bc')).write_bytes(name.encode())
        print(index,flush=True)
''')
    reader.chmod(0o755)
    sources = [tmp_path/(name+'.bc') for name in
               (('first','second','third') if multiple_modules else ('module',))]
    for source in sources: source.write_bytes(source.stem.encode())
    native = tmp_path/'native'; native.write_bytes(b'controller fixture')
    queued, release = threading.Event(), threading.Event()
    class Queue(ThreadPoolExecutor):
        submitted = 0
        def submit(self, *args, **kwargs):
            future = super().submit(*args, **kwargs)
            if args[0].__name__ == 'one':
                self.submitted += 1
                if self.submitted == 3: queued.set()
            return future
    monkeypatch.setattr(producer, 'ThreadPoolExecutor', Queue)
    monkeypatch.setattr(runner, 'stages', lambda *args: [])
    def lower(compiler, source, folder, logs, stages):
        assert release.wait(10), 'test fixture worker was not released'
        obj = folder/'program.o'; obj.write_bytes(source.read_bytes())
        return 'compiled', '', obj
    monkeypatch.setattr(runner, 'lower', lower)
    output = tmp_path/'compiled'
    # Also exercise cached extraction: no second extractor may be required to
    # recover the published source list after the scratch tree disappeared.
    with ThreadPoolExecutor(max_workers=1) as host:
        future = host.submit(producer.compile_source, sources, compiler, native,
                             output, jobs=3, cache=tmp_path/'cache')
        try:
            assert queued.wait(10), 'fixture units were not queued'
            shutil.rmtree(scratch)
        finally:
            release.set()
        rows = future.result(timeout=10)
    # Keep the extractor content identity; a cache hit must not execute it.
    popen = subprocess.Popen
    def cached_only(argv, *args, **kwargs):
        assert str(argv[0]) != str(reader), 'complete extraction should have been cached'
        return popen(argv, *args, **kwargs)
    monkeypatch.setattr(producer.subprocess, 'Popen', cached_only)
    assert producer.compile_source(sources, compiler, native, output,
                                   jobs=1, cache=tmp_path/'cache') == rows
    assert [row['function'] for row in rows] == ['first','second','third']
    assert all((output/row['id']/'source.bc').read_bytes() == row['function'].encode()
               and Path(row['object']).read_bytes() == row['function'].encode() for row in rows)
    assert [json.loads(line) for line in
            (output/'compilation.partial.jsonl').read_text().splitlines()] == rows
    assert json.loads((output/'compilation-metrics.json').read_text())['complete'] is True
