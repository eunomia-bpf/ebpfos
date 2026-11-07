"""Compare one retained Source unit across Native BTF renumbering.

Only single-unit outputs go under --output. Compiler binaries come from the
existing shared toolchain; the coordinator's build tree is read-only here.
"""
import argparse
import json
import subprocess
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


def qualify_stages(tree, output):
    """Run only 0_16 in a make fixture, borrowing the tree's existing tools."""
    compiler, native = tree/'compiler', tree/'inputs/native.vmlinux'
    source = output/'src/0_16.bc'
    source.parent.mkdir(parents=True, exist_ok=True)
    if not source.exists():
        source.symlink_to(tree/'src/0_16.bc')
    lower_unit.make_rules(output, compiler, native)
    unit = output/'units/0_16'
    run = lower_unit.runner(output, native)
    names = [name for name, _, _ in lower_unit.stages(run, compiler)]+['codegen']
    command = ['make', '--no-print-directory', '-f', ROOT/'tools/aot/units.mk',
               'T='+str(output), 'C='+str(compiler), 'NATIVE='+str(native),
               'PYTHON='+sys.executable]
    report = {}
    def observed(label, *options):
        before = {name: (unit/(name+'.stamp')).stat().st_mtime_ns
                  if (unit/(name+'.stamp')).exists() else None for name in names}
        started = time.perf_counter()
        with (output/(label+'.log')).open('w') as stream:
            subprocess.run([*command, *map(str, options), unit/'result.json'],
                           check=True, stdout=stream, stderr=subprocess.STDOUT)
        report[label] = dict(seconds=time.perf_counter()-started,
                             ran=[name for name in names
                                  if before[name] != (unit/(name+'.stamp')).stat().st_mtime_ns])
        assert json.loads((unit/'result.json').read_text())['stage'] == 'compiled'
    observed('fill')
    # Compare the image's original lowering with the staged compiler, using
    # actual IR and objects rather than timing a separate source build.
    subprocess.run(['llvm-diff-18', tree/'units/0_16/lowered.bc', unit/'lowered.bc'], check=True)
    report['same_object'] = ((tree/'units/0_16/program.o').read_bytes()
                              == (unit/'program.o').read_bytes())
    reference = output/'combined'
    (reference/'logs').mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    stage, error, obj = run.lower(compiler, source, reference, reference/'logs', combine=True)
    assert stage == 'compiled', (stage, error)
    from runtime.link.image import pack_object
    pack_object(obj, obj, compress=False)
    report['combined'] = dict(seconds=time.perf_counter()-started,
                              same_object=obj.read_bytes() == (unit/'program.o').read_bytes())
    object_before = (unit/'program.o').read_bytes(), (unit/'program.o').stat().st_mtime_ns
    observed('warm')
    observed('late_plugin', '-W', compiler/'abi.so')
    observed('backend', '-W', compiler/'bpf-codegen')
    observed('source_same_bytes', '-W', source)
    assert report['warm']['ran'] == []
    assert report['late_plugin']['ran'] == ['abi']
    assert report['backend']['ran'] == ['codegen']
    assert report['source_same_bytes']['ran'] == ['idioms']
    assert object_before == ((unit/'program.o').read_bytes(), (unit/'program.o').stat().st_mtime_ns)
    (output/'stages.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))
    assert report['same_object']
    assert report['combined']['same_object']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--stages', action='store_true', help='measure make stage invalidation on unit 0_16')
    args = parser.parse_args()
    (qualify_stages if args.stages else qualify)(args.tree.resolve(), args.output.resolve())
