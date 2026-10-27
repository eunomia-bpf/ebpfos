"""Expose unchanged source functions through ordinary Linux GPL exports."""
import gzip
import json
import shlex
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path


def prepare_sources(functions, rows, base, source, work, out, tool_source, run, data_imports=None, public_exports=None):
    from runtime.native.native_entries import source_member
    from runtime.native.native_build import compiler_command
    wanted=set(Path(functions).read_text().split())
    data=json.loads(Path(data_imports).read_text()) if data_imports else []
    exports=json.loads(Path(public_exports).read_text()) if public_exports else []
    export_functions={row['function'] for row in exports if 'function' in row}
    owners={row['owner'] for row in data+exports if 'variable' in row}
    groups=defaultdict(list);direct_groups=defaultdict(list)
    for row in rows:
        if row['function'] in wanted|owners|export_functions:
            if row.get('source_error'):raise ValueError(row['source_error'])
            names=groups[source_member(row)]
            if row['function'] in wanted:names.append(row['function'])
            names.extend(item['variable'] for item in data if item['owner']==row['function'])
            direct=direct_groups[source_member(row)]
            if row['function'] in export_functions:direct.append(row['function'])
            direct.extend(item['variable'] for item in exports if item.get('owner')==row['function'])
    if set(name for names in groups.values() for name in names)!=wanted|{row['variable'] for row in data}:
        raise ValueError('native import source missing')
    expected_exports={row.get('function',row.get('variable')) for row in exports}
    if set(name for names in direct_groups.values() for name in names)!=expected_exports:
        raise ValueError('native export source missing')
    work.mkdir(parents=True,exist_ok=True)
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True))
    tool=work/'native-imports'
    run('native-import-tool',['clang++-18',*flags,'-std=c++17','-O1',tool_source,'-o',tool])
    imports=[];exported=[]
    for index,(member,names) in enumerate(sorted(groups.items())):
        target=source/member.with_suffix('.c')
        original=target.with_name(target.stem+'.native-original.c')
        if not original.exists():shutil.copyfile(target,original)
        names_file=work/(str(index)+'.names');names_file.write_text('\n'.join(names)+'\n')
        report=work/(str(index)+'.json')
        direct=work/(str(index)+'.exports');direct.write_text('\n'.join(direct_groups[member])+'\n')
        # Read C storage before GlobalOpt changes it into a value expression
        # (for example an i1 Boolean plus DW_OP_stack_value). The wrapper then
        # takes the original C object's address before optimization; do not
        # reinterpret a computed debug value as the object's storage type.
        description=work/(str(index)+'.source.bc')
        recipe=base/member.parent/('.'+member.name+'.cmd')
        configured=[word.replace(str((base/'source').resolve()),str(source))
                    for word in compiler_command(recipe)]
        run('native-import-frontend-'+str(index),[*configured,
            '-fno-lto','-emit-llvm','-Xclang','-disable-llvm-passes',
            '-c',original,'-o',description],cwd=base)
        run('native-import-source-'+str(index),[tool,description,names_file,original,target,report,direct])
        document=json.loads(report.read_text());exported.extend(document['exports'])
        for item in document['imports']:
            if 'variable' in item:
                owner,=[row['owner'] for row in data if row['variable']==item['variable']]
                item['owner']=owner
            imports.append(item)
    manifest=work/'imports.json';manifest.write_text(json.dumps(dict(imports=imports,exports=exported),indent=2)+'\n')
    (out/'native-imports.json.gz').write_bytes(gzip.compress(manifest.read_bytes()))
    return manifest


def extra_symbols(manifest, symbols, destination):
    document=json.loads(Path(manifest).read_text())
    aliases={row['alias'] for row in document['imports']}|{row['symbol'] for row in document.get('exports',[])}
    lines=[line for line in Path(symbols).read_text().splitlines()
           if len(line.split())>=2 and line.split()[1] in aliases]
    if len(lines)!=len(aliases):raise ValueError('native import missing from stock modpost exports')
    Path(destination).write_text('\n'.join(lines)+'\n')


def merge_plans(parts, roots):
    """Join complete source units; no partial import list escapes a refusal."""
    functions = set(); data = {}; exports = set(); public_data = {}; definitions = set(); found = set(); refusals = []
    for source, part in parts:
        duplicate = found.intersection(part['roots_found'])
        refusals.extend(dict(dependency=name, reason='duplicate_source_root') for name in sorted(duplicate))
        found.update(part['roots_found']); refusals.extend(part['refusals'])
        definitions.update(part.get('ordinary_definitions', []))
        repeated = functions.intersection(part['functions'])
        refusals.extend(dict(dependency=name, reason='ambiguous_import_function') for name in sorted(repeated))
        functions.update(part['functions'])
        for row in part['data']:
            if row['variable'] in data:
                refusals.append(dict(dependency=row['variable'], reason='ambiguous_import_storage'))
            data[row['variable']] = row
        for row in part['exports']:
            if 'function' in row:
                exports.add(row['function'])
            else:
                variable = row['variable']
                if variable in public_data and public_data[variable] != row:
                    refusals.append(dict(dependency=variable, reason='ambiguous_public_storage_owner'))
                public_data[variable] = row
    refusals.extend(dict(dependency=name, reason='missing_source_root') for name in sorted(set(roots)-found))
    result = dict(roots=sorted(roots), functions=sorted(functions),
                data=[data[name] for name in sorted(data)],
                exports=[dict(function=name) for name in sorted(exports-functions)]+[public_data[name] for name in sorted(public_data)],
                status='blocked' if refusals else 'prepared', refusals=refusals,
                translation_units=[dict(source=str(source), **part) for source, part in parts],
                scope='native import preparation; no effects or protected-admission claim')
    if definitions: result['ordinary_definitions'] = sorted(definitions)
    return result


def write_plan_requests(plan, out):
    """The existing image builder and native module builder consume these."""
    if plan['status'] != 'prepared':
        raise ValueError('native import plan refused: '+json.dumps(plan['refusals']))
    (out/'functions.txt').write_text(''.join(name+'\n' for name in plan['functions']))
    for name in ['data', 'exports']:
        (out/(name+'.json')).write_text(json.dumps(plan[name], indent=2)+'\n')
    imports = [dict(function=name, alias='__ebpfos_native_import_'+name) for name in plan['functions']]
    imports += [dict(row, alias='__ebpfos_native_import_'+row['variable']) for row in plan['data']]
    imports += [dict(variable=name, alias=name) for name in plan.get('ordinary_definitions', [])]
    exports = [dict(symbol=row.get('function',row.get('variable')),
                    kind='function' if 'function' in row else 'data') for row in plan['exports']]
    (out/'imports.json').write_text(json.dumps(dict(imports=imports, exports=exports), indent=2)+'\n')


def main(arguments=None):
    import argparse
    from runtime.native.native_build import compiler_command
    from runtime.native.native_entries import reservation_sources, source_member
    p = argparse.ArgumentParser(description='Derive original native imports from configured C source units')
    for name in ['tool', 'image', 'symbols', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    roots = p.add_mutually_exclusive_group(required=True)
    roots.add_argument('--roots', type=Path)
    roots.add_argument('--units', type=Path)
    p.add_argument('--functions', type=Path)
    p.add_argument('--source-ir', type=Path, action='append', default=[], help='Configured unoptimized source IR; otherwise compile selected source units with their saved recipes')
    p.add_argument('--original-ir', type=Path, action='append', default=[], help='The same translation units retained before image LTO, one per --source-ir')
    p.add_argument('--public-data-ir', type=Path, help='Original image IR for public data definitions; private callees still use their configured translation unit')
    p.add_argument('--kernel-build', type=Path)
    p.add_argument('--kernel-source', type=Path)
    a = p.parse_args(arguments)
    if bool(a.units) != bool(a.functions):
        p.error('--units and --functions must be supplied together')
    if not a.source_ir and (not a.kernel_build or not a.kernel_source):
        p.error('supply --source-ir or both --kernel-build and --kernel-source')
    if len(a.source_ir) != len(a.original_ir):
        p.error('each --source-ir needs its own --original-ir')
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    for name in ['functions.txt', 'data.json', 'exports.json', 'imports.json', 'plan.json']:
        (out/name).unlink(missing_ok=True)
    if a.units:
        from runtime.link.link_units import selection
        names = selection(a.units, a.functions, reserve_entries=True)['symbols']
    else:
        names = sorted(set(a.roots.read_text().split()))
    selected = work/'roots.txt'; selected.write_text('\n'.join(names)+'\n')

    def retain_input(path, name):
        # Export preparation rebuilds the configured objects. Keep the exact
        # planning inputs with the result before that later build can replace
        # them, including when dependency planning itself refuses the unit.
        with Path(path).open('rb') as source, gzip.open(out/('input-'+name+'.gz'), 'wb') as target:
            shutil.copyfileobj(source, target)

    retain_input(a.image, 'image')
    retain_input(a.symbols, 'symbols')
    retain_input(selected, 'roots')
    if a.public_data_ir:
        retain_input(a.public_data_ir, 'public-data')

    def run(label, command, cwd=None):
        command = list(map(str, command)); q = subprocess.run(command, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:
            raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])

    sources = [path.resolve() for path in a.source_ir]
    originals = [path.resolve() for path in a.original_ir]
    if not sources:
        build, source = a.kernel_build.resolve(), a.kernel_source.resolve()
        members = sorted({source_member(row) for row in reservation_sources(selected, build, source)})
        for index, member in enumerate(members):
            recipe = build/member.parent/('.'+member.name+'.cmd')
            target = work/(str(index)+'.source.bc')
            run('frontend-'+str(index), [*compiler_command(recipe), '-fno-lto', '-emit-llvm',
                '-Xclang', '-disable-llvm-passes', '-c', source/member.with_suffix('.c'), '-o', target], cwd=build)
            sources.append(target)
            originals.append(build/member)
    parts = []
    for index, source in enumerate(sources):
        retain_input(source, 'source-'+str(index))
        retain_input(originals[index], 'original-'+str(index))
        # Intraprocedural LLVM passes remove dead compile-time assertions,
        # while retaining every source function's full ABI and helper body.
        simplified = work/(str(index)+'.planned.bc')
        run('simplify-'+str(index), ['opt-18', '-passes=function(sroa,mem2reg,instcombine<max-iterations=4>,sccp,simplifycfg)', source, '-o', simplified])
        report = out/(str(index)+'.json')
        run('plan-'+str(index), [a.tool.resolve(), '--plan', simplified, originals[index], a.image.resolve(), selected, a.symbols.resolve(), report,
                               *([a.public_data_ir.resolve()] if a.public_data_ir else [])])
        parts.append((source, json.loads(report.read_text())))
    plan = merge_plans(parts, names)
    (out/'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
    write_plan_requests(plan, out)
    print(json.dumps(dict(roots=len(names), functions=len(plan['functions']), data=len(plan['data']),
                          exports=len(plan['exports']), status=plan['status'])))


if __name__ == '__main__':
    main()
