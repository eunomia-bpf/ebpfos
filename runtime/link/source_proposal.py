"""Build proposed C or transformed IR with the configuration's existing unit rules.

Only candidate products live below ``out`` in the same configuration tree.
Native, compiler tools, stage recipes and provider units remain shared. This
adapter neither rebuilds the image nor makes an admission decision. Optional
``targets`` select publication roots; other compiled members remain providers.
"""
import csv
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

from tools.aot.outputs import point, write_if_changed
from tools.componentizer.native_set.compile_original_unit import frontend_command
from runtime.native.native_entries import source_type_command
from tools.common import thread_map
from runtime.link.pipeline import run

ROOT = Path(__file__).resolve().parents[2]


def original_facts(entries, codegen, out, *, jobs=None):
    """Retain every original unit's option B facts before merging its copies.

    Parallel emitters must not all truncate one facts file. A private copy's
    field path is available only when every original copy describes it.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    loads = sorted({Path(entry['load_ir']) if entry.get('load_ir') else
                    Path(entry['object']).parent/'load.bc' for entry in entries})

    def one(item):
        index, load = item
        folder = out/str(index)
        folder.mkdir(exist_ok=True)
        facts = folder/'facts.json'
        run(folder, 'facts', [str(codegen), '--source-invariant-facts='+str(facts), str(load)])
        return json.loads(facts.read_text())['functions']

    functions = {}
    with thread_map(one, list(enumerate(loads)), jobs=jobs or os.cpu_count() or 1) as results:
        for copies in results:
            for name, paths in copies.items():
                if name in functions:
                    functions[name].intersection_update(paths)
                else:
                    functions[name] = set(paths)
    facts = out/'option-b-facts.json'
    write_if_changed(facts, json.dumps(dict(functions={name: sorted(paths)
        for name, paths in sorted(functions.items())}))+chr(10))
    return facts


def prepare(tree, recipe, functions, out, *, source=None, overlay=None, targets=None,
            bitcode=None, direct_call_closure=False, original=False, codegen_options=None,
            lower_only=False, source_identities=None, native_formals=None, native_entry_abi=False,
            native_pointer_fields=None,reuse_frontend=False,lower_functions=None,
            source_declarations_pass=True):
    """original: also compile the unmodified translation unit and give the change
    only that original's unchecked field paths (option B, docs/design/verifier-scope.md).
    Without it a change carries no source tags, so its pointers stay nullable; the
    unmodified source (no ``source``) carries its own."""
    tree, out = Path(tree).resolve(), Path(out).resolve()
    source_identities = Path(source_identities).resolve() if source_identities is not None else None
    native_formals = Path(native_formals).resolve() if native_formals is not None else None
    native_pointer_fields = Path(native_pointer_fields).resolve() if native_pointer_fields is not None else None
    if codegen_options is None:
        codegen_options = ('--source-invariants',) if source is None and bitcode is None else ()
    if original and source is not None:
        entries = prepare(tree, recipe, functions, out/'original', targets=targets,
                direct_call_closure=direct_call_closure, codegen_options=('--source-invariants',))
        facts = original_facts(entries, tree/'compiler/bpf-codegen', out/'original/facts')
        codegen_options = ('--source-invariants-from='+str(facts),)
    build, compiler, inputs = tree/'build', tree/'compiler', tree/'inputs'
    out.mkdir(parents=True, exist_ok=True)
    requested_overlay=overlay
    if overlay is not None:
        from runtime.link.source_projection import canonical_overlay
        overlay=canonical_overlay(overlay,out)
    extracted, compiled = out/'extracted', out/'compiled'
    extracted.mkdir(exist_ok=True)
    compiled.mkdir(exist_ok=True)
    frontend = out/'source.bc'
    pending = out/'source.new.bc'
    if reuse_frontend:
        argv = ['true']
    elif bitcode is None:
        argv = frontend_command(build, Path(recipe), pending, source=source)
        argv += ['-MD', '-MF', str(out/'source.d'), '-MT', str(frontend)]
        argv = source_type_command(argv, functions, compiler/'source-declarations.so', out,
                                   declarations=lower_only,pass_plugin=source_declarations_pass)
        if overlay is not None:
            argv += ['-ivfsoverlay', str(Path(overlay).resolve())]
    else:
        bitcode = Path(bitcode).resolve()
        argv = ['cp', str(bitcode), str(pending)]
    definition = out/'proposal.json'
    write_if_changed(definition, json.dumps(dict(recipe=str(recipe), functions=functions,
        source=str(source), overlay=str(overlay),requested_overlay=str(requested_overlay),bitcode=str(bitcode),
        native_formals=str(native_formals),native_entry_abi=native_entry_abi,
        native_pointer_fields=str(native_pointer_fields),
        direct_call_closure=direct_call_closure,reuse_frontend=reuse_frontend,
        source_declarations_pass=source_declarations_pass,
        frontend=list(map(str, argv)),
        **(dict(lower_functions=lower_functions)if lower_functions is not None else{})))+chr(10))
    makefile = out/'proposal.mk'
    dependencies = [definition, inputs/'native.vmlinux', Path(__file__).resolve()]
    if bitcode is None:
        dependencies += [build/recipe, compiler/'source-declarations.so']
    else:
        dependencies.append(bitcode)
    if source is not None:
        dependencies.append(Path(source).resolve())
    if source_identities is not None:
        dependencies.append(Path(source_identities).resolve())
    if native_formals is not None:
        dependencies.append(Path(native_formals).resolve())
    if overlay is not None:
        dependencies.append(Path(overlay).resolve())
        mapping = json.loads(Path(overlay).read_text())
        dependencies += [Path(row['external-contents']) for row in mapping['roots']]
    retained=pending
    name_commands=[]
    if source_identities is not None:
        from tools.toolchain import HOME
        retained=out/'source-names.bc'
        name_commands=[chr(9)+shlex.join([str(HOME/'llvm-bpf/bin/native-source-names'),'--restore',
            str(pending),str(source_identities),str(retained),str(out/'source-name-restoration.json')])]
    if native_entry_abi or native_formals is not None or native_pointer_fields is not None:
        from tools.toolchain import HOME
        adapter=HOME/'llvm-bpf/bin/native-source-names'
        dependencies.append(adapter)
        if native_entry_abi:
            projected=out/'source-registers.bc'
            name_commands.append(chr(9)+shlex.join([str(adapter),'--source-register-abi',
                str(retained),str(projected),str(out/'source-registers.json')]))
            retained=projected
        if native_pointer_fields is not None:
            dependencies.append(Path(native_pointer_fields))
            projected=out/'source-native-pointer-fields.bc'
            name_commands.append(chr(9)+shlex.join([str(adapter),'--source-native-pointer-fields',
                str(retained),str(native_pointer_fields),str(projected),str(out/'source-native-pointer-fields.json')]))
            retained=projected
        if native_formals is not None:
            projected=out/'source-native-formals.bc'
            name_commands.append(chr(9)+shlex.join([str(adapter),'--source-native-formals',
                str(retained),str(native_formals),str(projected),str(out/'source-native-formals.json')]))
            retained=projected
        projected=out/'source-call-abi.bc'
        name_commands.append(chr(9)+shlex.join(['opt-18',
            '-passes='+('cgscc(argpromotion),' if native_entry_abi else '')+'globaldce,verify',
            str(retained),'-o',str(projected)]))
        retained=projected
    rules = ['-include '+str(out/'source.d'), str(frontend)+': '+' '.join(map(str, dependencies)),
             chr(9)+'cd '+shlex.quote(str(build))+' && '+shlex.join(list(map(str, argv))),*name_commands,
             chr(9)+shlex.join([sys.executable,'-c',
                 'from tools.aot.outputs import replace_if_changed; from pathlib import Path; '+
                 'replace_if_changed(Path('+repr(str(retained))+'),Path('+repr(str(frontend))+'))']),
             str(extracted/'functions-0.tsv')+': '+str(frontend)+' '+str(compiler/'units')+' '+str(definition)+' '+str(inputs/'native-callable-symbols.txt'),
             chr(9)+shlex.join([str(compiler/'units'), '--input', str(frontend),
                 '--out', str(extracted), '--native-pointer-results',
                 '--native-symbols', str(inputs/'native-callable-symbols.txt'),
                 '--select-function='+','.join(functions if lower_functions is None else lower_functions),
                 *(['--direct-call-closure'] if direct_call_closure else [])]), '']
    # Reuse the producer's generated pass groups and all dependency edges.
    # Rebase only their candidate input/output prefixes, leaving compiler,
    # Native features and the actual stage recipe inputs on the shared tree.
    shared = (tree/'units/stages.mk').read_text()
    shared = shared.replace('$(T)/src/', str(extracted)+'/').replace(
        '$(T)/units/', str(compiled)+'/')
    for recipe_file in (tree/'units').glob('*.recipe.json'):
        point(compiled/recipe_file.name, recipe_file)
    write_if_changed(makefile, chr(10).join(rules)+shared)
    # Per-unit historical peaks admit heterogeneous work; explicit -j keeps
    # inherited MAKEFLAGS from replacing this pool's CPU/memory plan.
    from tools.common import memory_workers
    jobs = memory_workers(None, root=compiled)
    command = ['make', '-f', str(makefile), 'T='+str(tree), 'C='+str(compiler),
        'NATIVE='+str(inputs/'native.vmlinux'), 'PYTHON='+sys.executable,
        'FEATURES='+str(inputs/'feature-bits.tsv'), '-j'+str(jobs)]
    def make(targets, name):
        argv=[*command,*map(str,targets)]
        with (out/(name+'.log')).open('a') as log:
            print(json.dumps(dict(event='start',command=argv)),file=log,flush=True)
            result=subprocess.run(argv, cwd=build,
                           env=dict(os.environ, PYTHONPATH=str(ROOT)),
                           stdout=log, stderr=subprocess.STDOUT)
            print(json.dumps(dict(event='end',returncode=result.returncode)),file=log,flush=True)
            result.check_returncode()
    make([extracted/'functions-0.tsv'], 'frontend')
    rows = list(csv.DictReader((extracted/'functions-0.tsv').open(), delimiter=chr(9)))
    make([compiled/row['id']/'result.json' for row in rows], 'lower')
    results = [dict(json.loads((compiled/row['id']/'result.json').read_text()),
                    function=row['function']) for row in rows]
    write_if_changed(compiled/'compilation.json', json.dumps(results, indent=2)+chr(10))
    if lower_only:
        # A multi-file version composes these products together before any
        # native imports or private copies are packaged.
        return [dict(row, unit=str(compiled/row['id']/'lowered.bc')) for row in results]
    # Imports of a proposed private callee must use that proposal's ABI and
    # body, not an optimizer-specialized provider from the original image.
    providers = json.loads((inputs/'prepared/source-providers.json').read_text())
    for row in results:
        if row['stage'] == 'compiled':
            providers.get('units', {}).pop(row['function'], None)
            providers[row['function']] = str(compiled/row['id']/'lowered.bc')
    write_if_changed(out/'source-providers.json', json.dumps(providers)+chr(10))
    from tools.aot.census import prepare as prepare_census
    prepare_census(compiled, inputs/'native.o', out/'prepared',
                   compiler/'census-unit', compiler/'bpf-codegen',
                   providers=out/'source-providers.json',
                   native_symbols=inputs/'native-callable-symbols.txt',
                   selection=set(functions if targets is None else targets),
                   codegen_options=codegen_options, object_arguments=compiler/'types.so')
    return json.loads((out/'prepared/entries.json').read_text())
