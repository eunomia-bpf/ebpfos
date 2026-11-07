"""Compare one retained Source unit across Native BTF renumbering.

Only single-unit outputs go under --output. Compiler binaries come from the
existing shared toolchain; the coordinator's build tree is read-only here.
"""
import argparse
import json
import sys
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
import run
from tools import toolchain
from tools.aot import lower_unit
from runtime.link.pipeline import emit, run as command


def qualify(tree, output):
    compiler = tree/'compiler'
    source = tree/'units/0_16/source.bc'
    natives = [tree/'inputs/native.vmlinux', tree/'inputs/aot.vmlinux']
    plugin = toolchain.path('btf-types.so')
    packager = toolchain.path('census-unit')
    function = next(row['function'] for row in json.loads((tree/'src/index.json').read_text())
                    if row['name'] == '0_16')
    original_invoke = run.invoke

    def invoke(argv, *args, **kwargs):
        argv = [('-load-pass-plugin='+str(plugin)
                 if str(arg) == '-load-pass-plugin='+str(compiler/'types.so') else arg)
                for arg in argv]
        return original_invoke(argv, *args, **kwargs)

    run.CACHE, run.BPF_CPU, run.FROZEN_STAGES = None, 'v4', None
    run.NATIVE_SET, run.KERNEL_BUILD = None, natives[0].parent
    report = {}
    # Keep runner() from changing the coordinator's shared native-image link.
    with patch.object(run, 'invoke', invoke), patch.object(lower_unit, 'runner', lambda *_: run):
        for label, native, symbolic in [('baseline', natives[0], False),
                                         ('native', natives[0], True),
                                         ('aot', natives[1], True)]:
            work = output/label
            (work/'logs').mkdir(parents=True, exist_ok=True)
            started = time.perf_counter()
            with patch.object(run, 'image_btf', lambda: native):
                if symbolic:
                    lower_unit.lower(compiler, native, source, work)
                    result = json.loads((work/'result.json').read_text())
                    stage, error, obj = result['stage'], result['error'], work/'program.o'
                    lowered = work/'lowered.bc'
                else:
                    planned = run.stages(compiler, source, work)
                    stage, error, obj = run.lower(compiler, source, work, work/'logs', planned, combine=True)
                    lowered = run.final_lowered_unit(work, planned)
            assert stage == 'compiled', (label, stage, error)
            report[label] = {'lowered': str(lowered), 'object': str(obj),
                             'lower_seconds': time.perf_counter()-started}
            load = work/'load.bc'
            started = time.perf_counter()
            command(work, 'package', [packager, '--type-btf', natives[0],
                                      lowered, function, load])
            report[label]['package_seconds'] = time.perf_counter()-started
            started = time.perf_counter()
            emit(work, load, work/'packaged.o', codegen=compiler/'bpf-codegen',
                 strip_debug=True)
            report[label]['emit_seconds'] = time.perf_counter()-started
    report['identical_lowered'] = (Path(report['native']['lowered']).read_bytes()
                                   == Path(report['aot']['lowered']).read_bytes())
    report['identical_current_object'] = ((output/'baseline/packaged.o').read_bytes()
                                          == (output/'native/packaged.o').read_bytes())
    report['identical_rebound_object'] = ((output/'baseline/packaged.o').read_bytes()
                                          == (output/'aot/packaged.o').read_bytes())
    (output/'comparison.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))
    assert report['identical_lowered']
    assert report['identical_current_object']
    assert report['identical_rebound_object']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    qualify(args.tree.resolve(), args.output.resolve())
