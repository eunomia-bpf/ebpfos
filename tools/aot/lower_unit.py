"""Lower one Source unit in a persistent build tree, for make.

Each LLVM stage retains its bitcode for make; BPF emission is the last
stage. Equal output bytes keep their file and time, so later stages see no
change (docs/design/engineering.md, "Three minutes from edit to boot").
"""
import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.aot.outputs import write_if_changed
from tools.aot.lower_stage import lower_stage, runner, stage_recipe, stages


def make_rules(tree, compiler, native, planned=None):
    """Derive make edges from the same pipeline used by all source compilation."""
    units = tree/'units'
    units.mkdir(parents=True, exist_ok=True)
    run = runner(tree, native)
    planned = stages(run, compiler) if planned is None else planned
    # `stages.mk` names $(BASE_FACTS) on the edges whose stages read the base
    # image, and it is also read on its own (`make -f units/stages.mk`, and
    # the packaging test's fixture), where units.mk's assignment is absent and
    # the name expanded to nothing: those edges then lost their Native-fact
    # prerequisites, so rewriting native.btf woke no stage (test_census,
    # 2026-11-20). The default is units.mk's set, so the two agree and the
    # file stands alone.
    lines = ['.SECONDARY:', '.SECONDEXPANSION:',
             'BASE_FACTS ?= $(T)/inputs/native.btf $(T)/inputs/native-sections.tsv $(T)/inputs/percpu-layout.tsv',
             'SOURCES := $(addprefix $(T)/src/,'+
             ' '.join(path.name for path in sorted((tree/'src').glob('*.bc')))+')']
    previous = None
    for name, plugins, passes in [*planned, ('codegen', [], None)]:
        recipe = units/(name+'.recipe.json')
        definition = stage_recipe(run, compiler, name, previous, plugins, passes)
        write_if_changed(recipe, json.dumps(definition)+'\n')
        prefix = '$(T)/units/%/'
        inputs = ('$(T)/src/%.bc' if previous is None else
                  prefix+previous+'.json $$(wildcard $(T)/units/$$*/'+previous+'.bc)')
        tools = '$(C)/bpf-codegen' if name == 'codegen' else ' '.join('$(C)/'+p+'.so' for p in plugins)
        # A stage depends on the base exactly when its recipe names it. `runner`
        # points native-image/vmlinux at the base, the compiler stages take
        # EBPFOS_TYPE_BTF / EBPFOS_NATIVE_BUILD_TREE from it and codegen takes
        # --type-btf, so those stages' output can change with the base; a stage
        # naming none of them cannot. Naming it on only the kernel-globals edge
        # left every other such stage stale when the base moved
        # (kmalloc_caches expected [465], kernel has [9024], 2026-11-14).
        # Per-CPU layout is a census input; assembly keeps source coordinates.
        named = definition.get('environment', {})
        features = ' $(CONFIG)'+(' $(FEATURES)' if name == 'assembly' else '')
        if name == 'codegen' or any(key.startswith('EBPFOS_NATIVE') or key == 'EBPFOS_TYPE_BTF'
                                     for key in named):
            # The base these stages read is a set of facts about the image, not
            # the image file: its sections table (`tree sections`) and, below,
            # the readers reduced from the linked IR. A verifier edit relinks
            # the image and changes neither, so it recompiles no unit
            # (operator, 2026-11-18: "verifier 要确保不允许重新编译").
            features += ' $(BASE_FACTS)'
        # A stage that imports Native readers reruns when their bodies change.
        if name != 'codegen' and 'EBPFOS_NATIVE_BODY_IR' in named:
            features += ' $(READERS)'
        lines += [prefix+name+'.stamp: '+inputs+' '+str(recipe)+' '+tools+features+' '+str(Path(__file__).with_name('lower_stage.py')),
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


def lower(compiler, native, source, unit, *, bind_cpu=True, planned=None):
    """The direct single-unit interface retains the same stage outputs as make."""
    run = runner(unit.parent.parent, native)
    previous = None
    if planned is None:
        planned = stages(run, compiler)
    for name, plugins, passes in [*planned, ('codegen', [], None)]:
        lower_stage(compiler, native if bind_cpu else None, source if previous is None else unit/(previous+'.bc'),
                    unit, name, stage_recipe(run, compiler, name, previous, plugins, passes))
        previous = name


def lower_batch(compiler, native, records, jobs):
    """Run the same unit pipeline in parallel over a supplied diagnostic cohort."""
    planned = stages(runner(Path(compiler).parent, native), compiler)
    def one(record):
        unit = Path(record['unit']).resolve()
        lower(compiler, native, Path(record['source']).resolve(), unit, planned=planned)
        return json.loads((unit/'result.json').read_text())
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return list(pool.map(one, records))


def collect(units, sources):
    """compilation.json for preparation, with each unit's function from the extraction index."""
    from tools.common import retained_json
    functions = {row['name']: row['function'] for row in retained_json(Path(sources), 'index.json')}
    names = sorted(path.stem for path in Path(sources).glob('*.bc'))
    def one(name):
        return dict(json.loads((Path(units)/name/'result.json').read_text()), function=functions[name])
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        records = list(pool.map(one, names))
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
    parser.add_argument('--batch', type=Path, help='JSON records with source/unit paths for the same parallel pipeline')
    parser.add_argument('--jobs', type=int, default=os.cpu_count())
    parser.add_argument('--stage', help='run one edge from units/<stage>.recipe.json')
    parser.add_argument('--make-rules', type=Path, help="write this tree's stage make rules")
    parser.add_argument('--tools', action='store_true', help='build the compiler tools into --compiler')
    args = parser.parse_args()
    if args.make_rules:
        make_rules(args.make_rules.resolve(), args.compiler.resolve(), args.native.resolve())
    elif args.batch:
        print(json.dumps(lower_batch(args.compiler.resolve(), args.native.resolve(),
                                    json.loads(args.batch.read_text()), args.jobs)))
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
