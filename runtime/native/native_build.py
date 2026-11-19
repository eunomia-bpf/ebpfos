"""Compile changed Linux C entries with their saved Kbuild recipe into a module."""
from tools.common import run_logged
import argparse
import json
import shlex
from pathlib import Path


from tools.componentizer.native_set.compile_original_unit import recipe_commands


def compiler_command(recipe):
    """Keep the actual target/configuration flags and replace only its input."""
    words = recipe_commands(recipe)[0]
    if not words or not Path(words[0]).name.startswith('clang') or not words[-1].endswith('.c'):
        raise ValueError('native versions require a saved Clang C compiler command')
    result = []
    skip = False
    for word in words[:-1]:
        if skip:
            skip = False
            continue
        if word in ('-o', '-MF', '-MT', '-MQ'):
            skip = True
        elif word in ('-c', '-pg', '-mfentry') or word.startswith(('-Wp,-M', '-flto')):
            continue
        else:
            result.append(word)
    return result


def objtool_command(recipe, obj, build=None):
    tail = recipe_commands(recipe)[1:]
    if native_link_commands(recipe, obj):
        # Kbuild lowers a single-object LTO module through ld -r, then runs
        # objtool --link. Our generated module is composite: its final stock
        # Kbuild link runs that stage after all source parts are combined.
        return None
    if not tail and build is not None:
        # LTO/IBT Kbuild defers objtool until the complete native module is
        # linked. Its retained vmlinux command records that same delay.
        # Processing each extracted object early would create duplicate ORC
        # sections when ordinary Kbuild processes the final module.
        link = Path(build)/'.vmlinux.o.cmd'
        deferred = recipe_commands(link)[1:] if link.is_file() else []
        if (len(deferred) == 1 and Path(deferred[0][0]).name == 'objtool'
                and '--link' in deferred[0] and deferred[0][-1] == 'vmlinux.o'):
            return None
    if len(tail) != 1 or Path(tail[0][0]).name != 'objtool' or not tail[0][-1].endswith('.o'):
        raise ValueError('native source modules currently require a saved objtool command')
    if '--link' in tail[0]:
        return None
    words = tail[0][:-1]
    return [*words, *([] if '--module' in words else ['--module']), obj]


def native_link_commands(recipe, obj):
    """Keep Kbuild's LTO-to-ELF link with this generated object's paths."""
    commands = recipe_commands(recipe)
    tail = commands[1:]
    if len(tail) != 3:
        return []
    link, move, tool = tail
    if (not Path(link[0]).name.startswith('ld') or '-r' not in link or '-o' not in link
            or Path(move[0]).name != 'mv' or len(move) != 3
            or Path(tool[0]).name != 'objtool' or '--link' not in tool):
        return []
    original = commands[0][commands[0].index('-o')+1]
    temporary = link[link.index('-o')+1]
    if link[-1] != original or move[1:] != [temporary, original] or tool[-1] != original:
        return []
    obj = Path(obj)
    paths = {original: str(obj), temporary: str(obj.with_name('.tmp_'+obj.name))}
    return [[paths.get(word, word) for word in command] for command in [link, move]]


def version_sources(path):
    """Each changed unit keeps its own saved compiler and objtool recipe."""
    document = json.loads(path.read_text())
    result = []
    for unit in document['translation_units']:
        result.append(tuple((path.parent/Path(unit[key])).resolve()
                            for key in ['source', 'recipe']))
    return result


def complete_entries(receipts, roots):
    """Refuse missing or repeated bodies before publishing a module manifest."""
    entries = {}
    for receipt in receipts:
        for entry in receipt['entries']:
            name = entry['source']
            entries[name] = entry
    missing = sorted(set(roots)-entries.keys())
    extra = sorted(entries.keys()-set(roots))
    return [entries[name] for name in roots]


def additional_symbols(requested, existing, destination):
    """Keep modpost conflicts; omit exact exports Kbuild already reads."""
    present={tuple(line.split()) for line in existing.read_text().splitlines()} if existing.is_file() else set()
    lines=[line for line in requested.read_text().splitlines() if line.strip() and tuple(line.split()) not in present]
    destination.write_text(''.join(line+'\n' for line in lines))
    return destination



def observer_module(build, source_tree, out, *, pahole=None, fixture=None,
                    prepare=True, cflags=()):
    """Build the existing off-path source/object observer in the shared SDK."""
    import subprocess
    build, source_tree, out = map(lambda path: Path(path).resolve(), (build, source_tree, out))
    out.mkdir(parents=True, exist_ok=True)
    source = (Path(fixture).resolve() if fixture else
              Path(__file__).resolve().parents[2]/'runtime/tests/entry_link_fixture.c')
    if not (out/source.name).exists():
        (out/source.name).symlink_to(source)
    from tools.aot.outputs import write_if_changed
    write_if_changed(out/'Makefile', 'obj-m := '+source.stem+'.o\nccflags-y += -I'+str(source.parent)+
                     ''.join(' '+flag for flag in cflags)+'\n')
    additional = additional_symbols(build/'vmlinux.symvers', build/'Module.symvers', out/'sdk.symvers')
    release = (build/'include/generated/utsrelease.h').read_text().split('"')[1]
    make = ['make', '-C', str(source_tree), 'O='+str(build),
            'LLVM=-18', 'KERNELRELEASE='+release]
    if pahole:
        make.append('PAHOLE='+str(pahole))
    if prepare:
        subprocess.run([*make, 'modules_prepare'], check=True)
    subprocess.run([*make, 'M='+str(out), 'KBUILD_EXTRA_SYMBOLS='+str(additional), 'modules'], check=True)
    return out/(source.stem+'.ko')


def main(arguments=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['build', 'source-tree', 'extractor', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--recipe', type=Path, help='Saved Kbuild recipe for --source inputs')
    p.add_argument('--native-ir', type=Path, help='Prepared IR used to build the image; check parameterized static entries against its preserved source ABI')
    p.add_argument('--imports',type=Path,help='Unchanged native function aliases exported by the image')
    p.add_argument('--extra-symbols',type=Path,help='Stock modpost symbols for the image native imports')
    roots = p.add_mutually_exclusive_group(required=True)
    roots.add_argument('--roots', type=Path)
    roots.add_argument('--units', type=Path, help='Computed source link units; expand changed functions into all containing native entries')
    p.add_argument('--functions', type=Path, help='Changed source functions selected from --units')
    versions = p.add_mutually_exclusive_group(required=True)
    versions.add_argument('--source', type=Path, action='append',
                          help='One changed translation unit per version, in journal order')
    versions.add_argument('--version', type=Path, action='append',
                          help='JSON translation_units list of source/recipe pairs per complete generation, in journal order')
    p.add_argument('--module', default='rt_source_versions')
    p.add_argument('--pahole', default='pahole')
    a = p.parse_args(arguments)
    if not a.module.isidentifier():
        p.error('C module name and at least one source version required')
    if bool(a.source) != bool(a.recipe):
        p.error('--source requires --recipe; --version supplies its own recipes')
    if bool(a.units) != bool(a.functions):
        p.error('--units and --functions must be supplied together')
    if a.imports and (not a.native_ir or not a.extra_symbols):
        p.error('--imports requires --native-ir and --extra-symbols')
    plan = None
    if a.units:
        from runtime.link.link_units import selection
        plan = selection(a.units, a.functions)
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    if plan:
        from runtime.link.link_units import write
        write(out/'unit.json.gz', plan)
        a.roots = out/'unit-roots.txt'
        a.roots.write_text(''.join(name+'\n' for name in plan['symbols']))
    build = a.build.resolve(); source_tree = a.source_tree.resolve()
    def run(label, argv, cwd=build):
        argv = list(map(str, argv)); r = run_logged(argv, out / (label + '.log.gz'), cwd=cwd, check=False, status_key='rc')
        if r.returncode:
            raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-3000:])

    objects = []
    receipts = []
    root_names = a.roots.read_text().split()
    generations = ([[(source.resolve(), a.recipe.resolve())] for source in a.source]
                   if a.source else [version_sources(path.resolve()) for path in a.version])
    for index, inputs in enumerate(generations):
        prefix = a.module+'_v'+str(index+1)
        parts = []
        for part, (source, recipe) in enumerate(inputs):
            label = prefix+('_tu'+str(part+1) if a.version else '')
            command = compiler_command(recipe)
            # A changed C file may live outside its original source directory.
            # Preserve quoted includes of unchanged sibling/parent headers.
            original_source = Path(recipe_commands(recipe)[0][-1])
            quote_directory = (build/original_source).parent
            frontend, prepared, optimized, extracted, final = [out/(label+suffix) for suffix in ['.source.bc', '.prepared.bc', '.optimized.bc', '.extracted.bc', '.bc']]
            run(label+'-frontend', [*command, '-iquote', quote_directory, '-fno-lto', '-emit-llvm', '-Xclang', '-disable-llvm-passes', '-c', source, '-o', frontend])
            operation = '-part' if a.version else ''
            prepare_report = out/(label+'.prepare.json')
            run(label+'-prepare', [a.extractor.resolve(), 'prepare'+operation, frontend, a.roots.resolve(), prefix, prepared, prepare_report,
                                  *([a.native_ir.resolve()] if a.native_ir else []),*([a.imports.resolve()] if a.imports else [])])
            run(label+'-optimize', ['opt-18', '-passes=default<O2>', prepared, '-o', optimized])
            receipt = out/(label+'.json')
            run(label+'-extract', [a.extractor.resolve(), 'extract'+operation, optimized, a.roots.resolve(), prefix, extracted, receipt])
            run(label+'-prune', ['opt-18', '-passes=globaldce,strip-dead-prototypes', extracted, '-o', final])
            # Keep each unit's target flags; cross-unit calls resolve at the
            # ordinary module link, without cross-unit IPO or copied storage.
            obj = out/(label+'.o')
            run(label+'-object', [*command, '-Wno-unused-command-line-argument', '-fno-lto', '-c', final, '-o', obj])
            for stage, link_command in enumerate(native_link_commands(recipe, obj)):
                run(label+'-native-link-'+str(stage), link_command)
            objtool = objtool_command(recipe, obj, build)
            if objtool:
                run(label+'-objtool', objtool)
            else:
                (out/(label+'-objtool-deferred.json')).write_text(json.dumps(dict(
                    stage='Kbuild final module link',
                    recipe=str(recipe if recipe_commands(recipe)[1:] else build/'.vmlinux.o.cmd')))+'\n')
            objects.append(obj.name)
            prepared_counts=json.loads(prepare_report.read_text())
            parts.append(dict(json.loads(receipt.read_text()), source_file=str(source), recipe=str(recipe),
                              **{key:prepared_counts.get(key,0) for key in ['private_native_source_abis',
                                 'private_native_constant_entries','private_native_table_entries','native_imports_bound']}))
        merged = dict(parts[0] if len(parts) == 1 else {},
                      entries=complete_entries(parts, root_names), trust='native module', translation_units=parts)
        (out/(prefix+'.json')).write_text(json.dumps(merged, indent=2)+'\n')
        receipts.append(merged)
    (out/'bootstrap.c').write_text('#include <linux/module.h>\nstatic int __init start(void){return 0;}\nstatic void __exit finish(void){}\nmodule_init(start);module_exit(finish);MODULE_LICENSE("GPL");\n')
    (out/'Makefile').write_text('obj-m += '+a.module+'.o\n'+a.module+'-y := '+' '.join(objects)+' bootstrap.o\n')
    # The objects were compiled above. Make must not silently rebuild them from
    # a differently configured source; bootstrap and module metadata use Kbuild.
    pahole = str(Path(a.pahole).resolve()) if '/' in a.pahole else a.pahole
    additional=additional_symbols(a.extra_symbols.resolve(),build/'Module.symvers',out/'additional.symvers') if a.extra_symbols else None
    run('module', ['make', '-s', '-C', source_tree, 'O='+str(build), 'LLVM=-18', 'PAHOLE='+pahole, 'M='+str(out),
                   *(['KBUILD_EXTRA_SYMBOLS='+str(additional)] if additional and additional.stat().st_size else []),'modules'])
    (out/'versions.json').write_text(json.dumps(dict(module=a.module, versions=receipts, scope='external fixed C ABI roots; exported imports; selected bodies only'), indent=2)+'\n')
    second = receipts[1] if len(receipts)>=2 else receipts[0]
    (out/'functions.tsv').write_text(''.join(first['source']+'\t'+first['target']+'\t'+other['target']+'\n' for first,other in zip(receipts[0]['entries'],second['entries'])))
    print(json.dumps(dict(module=str(out/(a.module+'.ko')), versions=len(receipts), functions=len(receipts[0]['entries']), trust='native module')))


if __name__ == '__main__':
    main()
