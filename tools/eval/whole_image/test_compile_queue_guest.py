"""Execute real compiler outputs made through the cancellable compilation queue."""
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
import json
import shutil
from pathlib import Path
import subprocess
from unittest.mock import patch
import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.kvm_guest import guest
import run as pipeline
from tools.common import run_logged


@pytest.mark.guest
@pytest.mark.parametrize('source_failure', [False, True], ids=['queue', 'source-failure'])
def test_compile_queue(guest_arguments, source_failure):
    parser=argparse.ArgumentParser()
    for name in ['work','out','image','codegen']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args(guest_arguments)
    suffix = 'source-failure' if source_failure else 'queue'
    work,out=args.work.resolve()/suffix,args.out.resolve()/suffix
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    here=Path(__file__).resolve().parent
    compiler=work/'compiler';compiler.mkdir()
    (compiler/'units').symlink_to(toolchain.path('test-whole_kernel-batch_units'))
    plugin=toolchain.path('test-plan-x86_ir_pass-plugin')
    source=work/'source.bc'
    library = libbpf()
    run_logged(['clang-18', '-O2', '-g', '-I' + str(ROOT / 'kernel/tools/lib'),
                '-I' + str(library.parent), '-emit-llvm', '-c', here / 'compile_queue_fixture.c',
                '-o', source], out / ('source' + '.log.gz'))
    units=work/'units';units.mkdir()
    producers = []
    def execute(label, command, source, output):
        log = out/(label+'.log.gz')
        if not source_failure:
            run_logged(command, log)
            return
        cache = pipeline.CACHE
        recipe = dict(kind='fixture-'+label.split('-')[0], input=cache.file(source),
                      binary=cache.file(shutil.which(str(command[0])) or command[0]),
                      plugin=cache.file(plugin))
        def invoke(argv, log, *unused):
            producers.append(label)
            result = run_logged(argv, log)
            # The actual compiler diagnostic is retained without a status
            # frame, matching historical command records. On replay the saved
            # command's real return code supplies the missing frame.
            body = result.stdout or b''
            if isinstance(body, str): body = body.encode()
            log.write_bytes(gzip.compress(body))
            return result.returncode, body.decode(errors='replace')
        cache.command(recipe, command, log, {'unit':output}, invoke)
    def lower(build,source,folder,logs):
        execute('lower-'+folder.name, ['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=p-x86-lower,always-inline,globaldce,verify', source, '-o', folder / 'bpf.bc'], source, folder/'bpf.bc')
        execute('codegen-'+folder.name, [args.codegen.resolve(), '-stack-size-section', folder / 'bpf.bc', '-o', folder / 'program.o'], folder/'bpf.bc', folder/'program.o')
        return 'compiled','',folder/'program.o'
    # Only the stage recipe is fixture-sized. Extraction, bounded submission,
    # row/output publication and cleanup execute the production queue.
    if source_failure:
        from tools.componentizer.whole_kernel.compile_source import compile_source
        invalid = work/'invalid.bc';invalid.write_bytes(b'not LLVM bitcode\n')
        compiled = out/'compile'
        # Real extractor failures bracket an independent valid module. Keep
        # actual completed objects while retaining the first original error
        # and an incomplete source-set manifest.
        with patch.object(pipeline,'lower',side_effect=lambda compiler,source,folder,logs,stages,**options:lower(compiler,source,folder,logs)),patch.object(pipeline,'stages',return_value=[]):
            for attempt in range(2):
                before = len(producers)
                with pytest.raises(subprocess.CalledProcessError) as failure:
                    compile_source([invalid, source, invalid], compiler, source, compiled,
                                   jobs=2, cache=work/'cache')
                if attempt:
                    assert len(producers) == before, 'cached legacy logs recompiled valid units'
        assert failure.value.cmd[failure.value.cmd.index('--input')+1] == str(invalid)
        assert failure.value.returncode != 0
        assert not (compiled/'compilation.json').exists()
        assert json.loads((compiled/'compilation-metrics.json').read_text())['complete'] is False
        records = [json.loads(line) for line in (compiled/'compilation.partial.jsonl').read_text().splitlines()]
        assert {r['function'] for r in records} == {'queued0', 'queued1', 'queued2'}
        assert all(r['stage']=='compiled' for r in records)
        rows = {int(r['function'].removeprefix('queued')):r for r in records}
    else:
        with patch('scratch.unit_directory',return_value=units),patch.object(pipeline,'lower',side_effect=lower),patch.object(pipeline,'stages',return_value=[]),patch.object(pipeline,'final_lowered_unit',side_effect=lambda folder,stages:folder/'bpf.bc'):
            rows=pipeline.compile_all(compiler,out/'compile',source,[dict(id=i,function='queued'+str(i))for i in range(3)],2,None)
        assert len(rows)==3 and all(r['compiled']for r in rows.values())
    objects=work/'objects';objects.mkdir()
    for i in rows:
        obj = ((compiled/rows[i]['id']/'program.o').read_bytes() if source_failure else
               gzip.decompress((out/'compile/objects'/(str(i)+'.o.gz')).read_bytes()))
        (objects/(str(i)+'.o')).write_bytes(obj)
    run_logged(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-eval-whole_image-compile_queue_driver.o'), library, '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    guest(work/'guest',out,args.image.resolve(),{'driver':work/'driver',**{'objects/'+p.name:p for p in objects.iterdir()}},'/driver /objects /output > /output/results.csv 2> /output/stderr\necho $? > /output/rc\n','compile-queue',memory_mib=1024,timeout_seconds=180)
    raw=out/'compile-queue'
    assert gzip.decompress((raw/'rc.gz').read_bytes()).strip()==b'0'
    rows=list(csv.DictReader(io.StringIO(gzip.decompress((raw/'results.csv.gz').read_bytes()).decode())))
    assert len(rows)==3 and all(r['load_rc']=='0'and r['errors']=='0'and r['comparisons']=='512'for r in rows)
