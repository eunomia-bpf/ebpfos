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
    # One make edge per pass group: each group runs its passes in one opt
    # process, about a third of the processes of one edge per pass.
    return [*run.stages(compiler, None, None, granular=False),
            ('type-names', ['types'], 'ebpfos-btf-type-names')]


def stage_recipe(run, compiler, name, previous, plugins, passes):
    """A stage's make recipe: its input stage, plugins and passes, and what it
    runs with, so a stage process needs none of the runner's modules and a
    changed environment runs the stage again."""
    definition = dict(previous=previous, plugins=plugins, passes=passes)
    if name == 'codegen':
        from runtime.link.pipeline import codegen_flags
        # The tree's units are the unmodified image (option B's source).
        definition.update(flags=[*codegen_flags('v4'), '--source-invariants'],
                          codegen=str(run.codegen_binary(compiler)))
        return definition
    environment = run.lowering_environment(compiler, passes)
    definition['environment'] = {key: value for key, value in sorted(environment.items())
                                 if os.environ.get(key) != value}
    definition['unset'] = sorted(key for key in os.environ if key not in environment)
    return definition


def lower_stage(compiler, native, source, unit, name, recipe):
    from tools.common import unit_memory_slot
    with unit_memory_slot(unit, name):
        return _lower_stage(compiler, native, source, unit, name, recipe)


def _lower_stage(compiler, native, source, unit, name, recipe):
    """Run one make edge, including the existing failure/diagnostic outcome."""
    from runtime.link.pipeline import BackendFailure, PipelineBug, cached_command, emit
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
                    def execute(command):
                        return cached_command('lower/codegen', command, logs/'codegen.gz',
                                              {'unit': source}, {'object': output}, timeout=None)
                    try:
                        rc, text = emit(logs, source, output, codegen=recipe['codegen'],
                                        flags=[*recipe['flags'], *(['--type-btf='+str(native)] if native else [])],
                                        execute=execute)
                    except BackendFailure as error:
                        rc, text = error.returncode, error.output
                else:
                    environment = {key: value for key, value in os.environ.items()
                                   if key not in recipe['unset']}
                    environment.update(recipe['environment'])
                    rc, text = cached_command('lower/'+name,
                        ['opt-18', *['-load-pass-plugin='+str(compiler/(plugin+'.so'))
                                    for plugin in recipe['plugins']],
                         '-passes='+recipe['passes'], source, '-o', output],
                        logs/(name+'.gz'), {'unit': source}, {'unit': output},
                        environment, timeout=None)
            except PipelineBug as error:
                rc, text = 1, str(error)
            if rc:
                result = dict(stage=name, error=text)
                publish(source, unit/'failed-input.bc')
            else:
                if name == 'codegen':
                    from runtime.link.image import pack_object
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
    record = unit/('result.json' if name == 'codegen' else name+'.json')
    write_if_changed(record, json.dumps(result, indent=2)+'\n')
    # Completion time belongs to the make edge, never to an unchanged product.
    stamp = unit/(name+'.stamp')
    stamp.touch()
    # The stage's declared products are certified by this stamp through an
    # empty-recipe rule, and GNU make only counts such a target as made when
    # its file is at least as new as the stamp. Touching the stamp last left
    # every product strictly older, so make remade each one on every pass with
    # no recipe to run: job 1797 walked the whole index and wrapped from
    # 0_36991 back to 0_684 with 0 new results. Giving the products the
    # stamp's own time keeps one unchanged pass from waking the next.
    if record.is_file() and record.stat().st_mtime < stamp.stat().st_mtime:
        os.utime(record, ns=(stamp.stat().st_atime_ns, stamp.stat().st_mtime_ns))
