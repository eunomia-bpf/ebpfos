"""One lowering stage of one Source unit, for make.

Each unit's stage rules (tools/aot/lower_unit.py make_rules) depend on this
file, its recipe, its compiler tools and its input: an edit elsewhere in the
lowering driver does not lower every unit again.
"""
import filecmp
import json
import os
import sys
import tempfile
from pathlib import Path

from tools.aot.outputs import point, publish, replace_if_changed, share, write_if_changed

ROOT = Path(__file__).resolve().parents[2]


def runner(tree, native):
    """The existing lowering code, without its content cache."""
    sys.path.insert(0, str(ROOT/'tools/eval/whole_image'))
    import run
    image = Path(tree)/'native-image'
    image.mkdir(parents=True, exist_ok=True)
    point(image/'vmlinux', native)
    run.BPF_CPU, run.FROZEN_STAGES, run.KERNEL_BUILD = 'v4', None, image
    return run


def stages(run, compiler):
    return [*run.stages(compiler, None, None, granular=True),
            ('type-names', ['types'], 'ebpfos-btf-type-names')]


def lower_stage(compiler, native, source, unit, name, recipe, run=None):
    """Run one make edge, including the existing failure/diagnostic outcome."""
    from runtime.link.image import pack_object
    from runtime.link.pipeline import PipelineBug
    run = run or runner(unit.parent.parent, native)
    unit.mkdir(parents=True, exist_ok=True)
    logs = unit/'logs'
    logs.mkdir(exist_ok=True)
    previous = recipe['previous']
    if previous:
        result = json.loads((unit/(previous+'.json')).read_text())
    else:
        point(unit/'source.bc', os.path.relpath(source, unit))
        result = dict(stage='ready', error='')
    if result['stage'] == 'ready':
        with tempfile.TemporaryDirectory(dir=unit, prefix='.stage-') as scratch:
            output = Path(scratch)/('program.o' if name == 'codegen' else name+'.bc')
            try:
                if name == 'codegen':
                    rc, text = run.emit_unit('lower/codegen', compiler, source, output,
                                             logs/'codegen.gz')
                else:
                    rc, text = run.cached_command('lower/'+name,
                        ['opt-18', *['-load-pass-plugin='+str(compiler/(plugin+'.so'))
                                    for plugin in recipe['plugins']],
                         '-passes='+recipe['passes'], source, '-o', output],
                        logs/(name+'.gz'), {'unit': source}, {'unit': output},
                        run.lowering_environment(compiler, recipe['passes']), timeout=None)
            except PipelineBug as error:
                rc, text = 1, str(error)
            if rc:
                result = dict(stage=name, error=text)
                publish(source, unit/'failed-input.bc')
            else:
                if name == 'codegen':
                    pack_object(output, output, compress=False)
                    replace_if_changed(output, unit/output.name)
                elif filecmp.cmp(output, source, shallow=False):
                    # A stage that leaves the module unchanged shares its
                    # input's file: one copy per unit, where each of the
                    # retained stages would otherwise hold its own.
                    share(source, unit/output.name)
                else:
                    replace_if_changed(output, unit/output.name)
                if name == 'type-names':
                    publish(unit/output.name, unit/'lowered.bc')
                result = dict(stage='ready', error='')
    if name == 'codegen':
        result = dict(id=unit.name,
                      stage='compiled' if result['stage'] == 'ready' else result['stage'],
                      object=str(unit/'program.o') if result['stage'] == 'ready' else '',
                      error=result['error'])
    write_if_changed(unit/('result.json' if name == 'codegen' else name+'.json'),
                     json.dumps(result, indent=2)+'\n')
    # Completion time belongs to the make edge, never to an unchanged product.
    (unit/(name+'.stamp')).touch()
