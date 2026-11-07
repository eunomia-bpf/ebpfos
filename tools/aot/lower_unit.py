"""Lower one Source unit in a persistent build tree, for make.

Each LLVM stage retains its bitcode for make; BPF emission is the last
stage. Equal output bytes keep their file and time, so later stages see no
change (docs/design/engineering.md, "Three minutes from edit to boot").
"""
import argparse
import filecmp
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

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


def replace_if_changed(new, old):
    """Keep the old file and its time when the bytes are equal."""
    if old.is_file() and not old.is_symlink() and filecmp.cmp(new, old, shallow=False):
        new.unlink()
        return False
    os.replace(new, old)
    return True


def point(link, target):
    """Make link a symbolic link to target in one rename; an equal link stays."""
    link, target = Path(link), str(target)
    if link.is_symlink() and os.readlink(link) == target:
        return
    pending = link.with_name(f'.{link.name}.{os.getpid()}.{threading.get_ident()}')
    pending.symlink_to(target)
    os.replace(pending, link)


def set_aside(path):
    """Move an output that no longer holds to <name>.previous; nothing is deleted."""
    path = Path(path)
    if path.exists() or path.is_symlink():
        os.replace(path, path.with_name(path.name+'.previous'))


def write_if_changed(path, text):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as stream:
        stream.write(text)
    replace_if_changed(Path(stream.name), path)


def stages(run, compiler):
    return [*run.stages(compiler, None, None, granular=True),
            ('type-names', ['types'], 'ebpfos-btf-type-names')]


def publish(source, target):
    """Retain an output without copying it or truncating another reader's inode."""
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        temporary = Path(stream.name)
    temporary.unlink()
    temporary.hardlink_to(source)
    replace_if_changed(temporary, target)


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


def make_rules(tree, compiler, native, planned=None):
    """Derive make edges from the same pipeline used by all source compilation."""
    units = tree/'units'
    units.mkdir(parents=True, exist_ok=True)
    planned = stages(runner(tree, native), compiler) if planned is None else planned
    lines = ['.SECONDARY:', '.SECONDEXPANSION:']
    previous = None
    for name, plugins, passes in [*planned, ('codegen', [], None)]:
        recipe = units/(name+'.recipe.json')
        definition = dict(previous=previous, plugins=plugins, passes=passes)
        if name == 'codegen':
            from runtime.link.pipeline import codegen_flags
            definition['flags'] = codegen_flags('v4')
        write_if_changed(recipe, json.dumps(definition)+'\n')
        prefix = '$(T)/units/%/'
        inputs = ('$(T)/src/%.bc' if previous is None else
                  prefix+previous+'.json $$(wildcard $(T)/units/$$*/'+previous+'.bc)')
        tools = '$(C)/bpf-codegen' if name == 'codegen' else ' '.join('$(C)/'+p+'.so' for p in plugins)
        features = ' $(FEATURES)' if name == 'assembly' else ''
        lines += [prefix+name+'.stamp: '+inputs+' '+str(recipe)+' '+tools+features+' '+str(Path(__file__)),
                  '\t@$(PYTHON) -m tools.aot.lower_unit --compiler $(C) --native $(NATIVE) --source '+
                  ('$(T)/src/$*.bc' if previous is None else '$(@D)/'+previous+'.bc')+
                  ' --unit $(@D) --stage '+name]
        outputs = 'program.o result.json' if name == 'codegen' else name+'.bc '+name+'.json'
        if name == 'type-names':
            outputs += ' lowered.bc'
        # Empty recipes make GNU make restat products changed by the producer.
        # Their actual mtimes, rather than the completion stamp, reach readers.
        lines += [prefix+output+': '+prefix+name+'.stamp ;' for output in outputs.split()]
        lines.append('')
        previous = name
    write_if_changed(units/'stages.mk', '\n'.join(lines))


def lower(compiler, native, source, unit):
    """The direct single-unit interface retains the same stage outputs as make."""
    run = runner(unit.parent.parent, native)
    previous = None
    for name, plugins, passes in [*stages(run, compiler), ('codegen', [], None)]:
        lower_stage(compiler, native, source if previous is None else unit/(previous+'.bc'),
                    unit, name, dict(previous=previous, plugins=plugins, passes=passes), run)
        previous = name


def collect(units, sources):
    """compilation.json for preparation, with each unit's function from the extraction index."""
    functions = {row['name']: row['function'] for row in json.loads((Path(sources)/'index.json').read_text())}
    names = sorted(path.stem for path in Path(sources).glob('*.bc'))
    records = [dict(json.loads((Path(units)/name/'result.json').read_text()), function=functions[name])
               for name in names]
    # Unchanged results keep the table's time, so preparation does not rerun.
    write_if_changed(Path(units)/'compilation.json', json.dumps(records, indent=2)+'\n')


def tools(compiler, native):
    """Every compiler tool from the shared Ninja build; unchanged tools keep their files."""
    from tools import toolchain
    run = runner(Path(compiler).parent, native)
    Path(compiler).mkdir(parents=True, exist_ok=True)
    (Path(compiler).parent/'raw/build').mkdir(parents=True, exist_ok=True)
    run.build_all(Path(compiler), Path(compiler).parent/'raw', os.cpu_count())
    for name in ('census-unit', 'constant-names', 'split', 'koperation-ids', 'native-functions', 'link-units'):
        toolchain.install(name, Path(compiler)/name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--unit', type=Path)
    parser.add_argument('--collect', type=Path, help='units folder: write compilation.json')
    parser.add_argument('--sources', type=Path)
    parser.add_argument('--stage', help='run one edge from units/<stage>.recipe.json')
    parser.add_argument('--make-rules', type=Path, help="write this tree's stage make rules")
    parser.add_argument('--tools', action='store_true', help='build the compiler tools into --compiler')
    args = parser.parse_args()
    if args.make_rules:
        make_rules(args.make_rules.resolve(), args.compiler.resolve(), args.native.resolve())
    elif args.stage:
        recipe = json.loads((args.unit.parent/(args.stage+'.recipe.json')).read_text())
        lower_stage(args.compiler.resolve(), args.native.resolve(), args.source.resolve(),
                    args.unit.resolve(), args.stage, recipe)
    elif args.tools:
        tools(args.compiler.resolve(), args.native.resolve())
    elif args.collect:
        collect(args.collect, args.sources)
    else:
        lower(args.compiler.resolve(), args.native.resolve(), args.source.resolve(), args.unit.resolve())


if __name__ == '__main__':
    main()
