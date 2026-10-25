#!/usr/bin/env python3
"""Link a complete WK-admitted cohort; LLVM owns all IR transformations.

This prepares one component. The optional largest closed selection reports
every omitted root; its remaining entries still activate as one set. Inputs
are retained typed source units from WK; there is no symbol-specific setup.
"""
import argparse,csv,gzip,hashlib,io,json,os,subprocess
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools/eval/whole_image"))
from pipeline import codegen_flags


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['manifest','units','storage_pass','audit_tool','source_authority','btf','work','out']:
        p.add_argument('--'+name.replace('_','-'),type=Path,required=True)
    for name in ['driver','elf_plugin','field_tool']:
        p.add_argument('--'+name.replace('_','-'),type=Path)
    p.add_argument('--publication-pass',type=Path)
    p.add_argument('--null-pass',type=Path,help='check nullable uses after native imports and publication contracts')
    p.add_argument('--global-bounds-pass',type=Path,help='check indices into complete one-word kernel globals')
    p.add_argument('--percpu-bounds-pass',type=Path,help='select checked fixed-array per-CPU instruction offsets')
    p.add_argument('--c-export',type=Path,help='export selected bodies through their C ABI without runtime adapters')
    p.add_argument('--register-entry',type=Path,help='restore packet roots to checked native registers before C export')
    p.add_argument('--component-linker',type=Path,help='join complete compiler units with the standard source argument and memory checks')
    p.add_argument('--private-arguments',type=Path,help='compact unused trailing scalars of closed compiler-private callees')
    p.add_argument('--provider-manifest',type=Path,help='resolve needed compiled definitions from existing emitted artifacts')
    p.add_argument('--private-providers',action='store_true',help='keep imported function bodies local to this component, preserving shared data')
    p.add_argument('--compiled-imports',type=Path,help='check and resolve source C imports before joining provider definitions')
    p.add_argument('--body-only',action='store_true',help='compile callable bodies without requiring a replaceable native entry')
    p.add_argument('--entry-abi',type=Path)
    p.add_argument('--entry-sites',type=Path)
    p.add_argument("--bpf-cpu",choices=("v3","v4"),default="v4")
    p.add_argument('--largest-closed',action='store_true',help='report and omit roots reaching unavailable or incompatible compiled dependencies')
    p.add_argument('--live-entries-only',action='store_true',help='also omit roots reaching an incompatible native register ABI; report missing entry sites separately')
    p.add_argument('--without-timed-loops',action='store_true',help='report roots reaching timed-loop fixups unsupported by the current bare-entry interface')
    p.add_argument('--entry-load-refusal',type=Path,action='append',default=[],help='retain actual stock component-load instruction refusals and close over their callers')
    for name in ['image-link','source-btf','field-relocator']:
        p.add_argument('--'+name,type=Path)
    a=p.parse_args();w=a.work.resolve();o=a.out.resolve()
    if not a.register_entry and a.entry_abi:
        installed=a.entry_abi.with_name('register-entry')
        if installed.is_file():a.register_entry=installed
    if not a.private_arguments and a.entry_abi:
        installed=a.entry_abi.with_name('private-arguments')
        if installed.is_file():a.private_arguments=installed
    if not a.compiled_imports and a.c_export:
        installed=a.c_export.with_name('compiled-imports')
        if installed.is_file():a.compiled_imports=installed
    if any([a.image_link,a.source_btf,a.field_relocator]) and not all([a.image_link,a.source_btf,a.field_relocator]):
        p.error('image-link, source-btf and field-relocator are required together')
    if bool(a.entry_abi)!=bool(a.entry_sites) or (a.entry_abi and not a.driver):
        p.error('entry-abi and entry-sites require each other and the ELF driver')
    if a.live_entries_only and not (a.largest_closed and a.entry_abi):
        p.error('live-entries-only requires largest-closed and entry-abi')
    if a.without_timed_loops and not a.largest_closed:
        p.error('without-timed-loops requires largest-closed')
    w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
    rows=json.loads(gzip.decompress(a.manifest.read_bytes()))
    if not rows or any(r['status']!='retained' for r in rows):
        raise ValueError('the complete selected source set must be retained')
    if len({r['function'] for r in rows})!=len(rows):
        raise ValueError('duplicate component member')
    env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()))
    providers={}
    if a.provider_manifest:
        data=a.provider_manifest.read_bytes()
        for row in json.loads(gzip.decompress(data)if a.provider_manifest.suffix=='.gz'else data):
            if row.get('status')not in ('emitted','compiled'):continue
            name=row['function']
            if name in providers:raise ValueError('duplicate compiled provider: '+name)
            providers[name]=dict(ir=str(Path(row['object']).with_name('component-final.bc')),fields=row['fields'])
    commands=[]
    def command(label,args,accepted=(0,)):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env)
        record=dict(argv=args,rc=r.returncode)
        commands.append(record)
        (o/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(record).encode()+b'\n'+r.stdout+r.stderr))
        (o/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        if r.returncode not in accepted:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-1600:])
        return r.stdout
    bound=w/'bound-units';bound.mkdir(exist_ok=True);units=[]
    for row in rows:
        source=a.units/(str(row['id'])+'.bc')
        if hashlib.sha256(source.read_bytes()).hexdigest()!=row['ir_sha256']:
            raise ValueError('source differs: '+row['function'])
        if a.image_link:
            linked=bound/(str(row['id'])+'-image.bc')
            command('image-'+str(row['id']),[a.image_link.resolve(),source,a.source_btf.resolve(),a.btf.resolve(),linked])
            source=linked
        target=bound/(str(row['id'])+'.bc')
        # A shared live Linux allocation has one existing binding. The normal
        # compiler pass supplies that binding before ordinary static linking;
        # it refuses unbound state rather than creating independent copies.
        command('storage-'+str(row['id']),['opt-18','-load-pass-plugin='+str(a.storage_pass.resolve()),'-passes=ebpfos-native-kernel-globals,globaldce,verify',source,'-o',target])
        units.append(target)
    requested=list(rows);by_name={row['function']:unit for row,unit in zip(rows,units)};refused={};attempt=0
    while True:
        suffix='-'+str(attempt) if a.largest_closed else ''
        linked=w/('component'+suffix+'.bc')
        if a.component_linker:
            table=w/('component-units'+suffix+'.tsv');members=w/('component-members'+suffix)
            table.write_text('function\tunit\n'+''.join(row['function']+'\t'+str(by_name[row['function']])+'\n'for row in rows))
            members.write_text(''.join(row['function']+'\n'for row in rows))
            command('link'+suffix,[a.component_linker.resolve(),'--compiled-units','--units',table,'--members',members,
                '--image-btf',a.btf.resolve(),'--out',linked,'--graph',w/('component-graph'+suffix+'.tsv'),
                *[value for row in rows for value in ['--entry',row['function']]]])
        else:
            command('link'+suffix,['llvm-link-18',*[by_name[row['function']]for row in rows],'-o',linked])
        library=linked
        if a.register_entry and not a.body_only:
            members=w/('register-members'+suffix);members.write_text(''.join(row['function']+'\n'for row in rows))
            source=library;library=w/('register-library'+suffix+'.bc')
            command('register-entries'+suffix,[a.register_entry.resolve(),source,a.btf.resolve(),members,library,w/('register-report'+suffix+'.json')])
        if a.c_export:
            members=w/('members'+suffix);members.write_text(''.join(row['function']+'\n'for row in rows))
            source=library;exported=w/('c-exports'+suffix+'.bc');library=w/('c-library'+suffix+'.bc')
            command('c-exports'+suffix,[a.c_export.resolve(),source,exported,'--inline-entry',members])
            # Keep the compiler's checked loop gates intact. simplifycfg can
            # merge their continuation blocks, defeating the structural audit.
            command('c-library'+suffix,['opt-18','-passes=globaldce,verify',exported,'-o',library])
        # Check the caller's argument transport before LLVM coalesces needed
        # definitions. Equal opaque-pointer register lists can carry different
        # source positions or a private packet instead of an object pointer.
        imported={}
        if providers:
            if not a.c_export:raise ValueError('compiled providers require C exports')
            while True:
                ordinal=str(len(imported))
                if not a.compiled_imports:
                    raise ValueError('compiled provider selection requires compiled-imports to distinguish checked native calls')
                undefined=set(command('provider-needs'+suffix+'-'+ordinal,
                    [a.compiled_imports.resolve(),'--list-unbound',library]).decode().splitlines())
                needed=sorted(undefined&providers.keys()-imported.keys())
                if not needed:break
                source=library;library=w/('provider-library'+suffix+'-'+ordinal+'.bc')
                if not a.compiled_imports:
                    raise ValueError('needed compiled providers require compiled-imports to check argument transport')
                checked=w/('provider-imports'+suffix+'-'+ordinal+'.bc')
                command('provider-imports'+suffix+'-'+ordinal,[a.compiled_imports.resolve(),
                    '--source-closure'if a.private_providers else '--link',source,checked,*[providers[name]['ir']for name in needed]])
                library=checked
                imported.update({name:providers[name]for name in needed})
            (o/('providers'+suffix+'.json.gz')).write_bytes(gzip.compress(json.dumps(imported).encode()))
        if a.private_arguments:
            members=w/('private-members'+suffix);members.write_text(''.join(row['function']+'\n'for row in rows))
            source=library;library=w/('private-library'+suffix+'.bc')
            command('private-arguments'+suffix,[a.private_arguments.resolve(),source,members,library,w/('private-report'+suffix+'.json')])
        if a.publication_pass:
            source=library
            library=w/('component-contracts'+suffix+'.bc')
            command('publication-contracts'+suffix,['opt-18','-load-pass-plugin='+str(a.publication_pass.resolve()),
                '-passes=ebpfos-btf-publication-arguments,verify',source,'-o',library])
        if a.global_bounds_pass:
            source=library
            library=w/('component-global-bounds'+suffix+'.bc')
            command('global-bounds'+suffix,['opt-18','-load-pass-plugin='+str(a.global_bounds_pass.resolve()),
                '-passes=ebpfos-checked-global-words,verify',source,'-o',library])
        if a.percpu_bounds_pass:
            source=library
            library=w/('component-percpu-bounds'+suffix+'.bc')
            command('percpu-bounds'+suffix,['opt-18','-load-pass-plugin='+str(a.percpu_bounds_pass.resolve()),
                '-passes=ebpfos-checked-percpu-arrays,verify',source,'-o',library])
        if a.null_pass:
            # Native rebinding can add stricter consumers after the original
            # source checks. Reuse the same compiled pass on the final calls.
            source=library
            library=w/('component-null-uses'+suffix+'.bc')
            command('null-uses'+suffix,['opt-18','-load-pass-plugin='+str(a.null_pass.resolve()),
                '-passes=ebpfos-checked-null-uses,verify',source,'-o',library])
        audit=command('bindings'+suffix,[a.audit_tool.resolve(),library,a.btf.resolve(),
            *[word for path in a.entry_load_refusal for word in ['--entry-load-refusal',path.resolve()]]],accepted=(0,5)if a.largest_closed else(0,))
        if not a.largest_closed:break
        verdict=json.loads(audit);failures=verdict.get('dependency_failures',[])
        if verdict['binding_failures']:raise RuntimeError('instruction bindings refuse; no subset is emitted')
        if not failures and a.without_timed_loops:
            failures=[dict(function=row['function'],callee='',reason='native_entry_timed_loop',status='unsupported_context')
                for row in verdict['functions']if row.get('checked_loop_branches',0)]
        if not failures and a.live_entries_only and not a.body_only:
            members=w/('abi-members'+suffix);members.write_text(''.join(row['function']+'\n'for row in rows))
            checked=w/('abi-selection'+suffix+'.json')
            command('abi-selection'+suffix,[a.entry_abi.resolve(),library,a.btf.resolve(),members,checked],accepted=(0,6))
            failures=[dict(function=row['function'],callee='',reason='native_entry_abi',status=row['status'])
                for row in json.loads(checked.read_bytes())['functions']if row['status']!='compatible']
            command('site-selection'+suffix,[a.entry_sites.resolve(),a.btf.resolve(),checked])
            # An absent native trace site prevents binding that entry, not
            # direct calls to its compiled body. Keep the body in the static
            # library and let the final entry plan report its unbound entry.
            # Propagating this through the call graph drops valid callers.
        if not failures:break
        missing={row['function']for row in failures};graph={row['function']:set(row.get('internal_callees',[]))for row in verdict['functions']}
        bad=set(missing)
        while True:
            extra={name for name,targets in graph.items()if targets&bad}-bad
            if not extra:break
            bad.update(extra)
        omitted={row['function']for row in rows}&bad
        if not omitted:raise RuntimeError('unresolved support has no removable root; no subset is emitted')
        for name in sorted(omitted):
            reached=set();todo=[name]
            while todo:
                current=todo.pop()
                if current in reached:continue
                reached.add(current);todo.extend(graph.get(current,set())-reached)
            causes=[x for x in failures if x['function']in reached]
            refused[name]=dict(function=name,status='native_entry_dependency'if any(x['reason'].startswith('native_entry_')for x in causes)else'missing_compiled_dependency',dependencies=causes)
        rows=[row for row in rows if row['function']not in omitted]
        (o/'closure-selection.json.gz').write_bytes(gzip.compress(json.dumps(dict(requested=len(requested),linked=len(rows),refused=list(refused.values()))).encode()))
        if not rows:raise RuntimeError('no closed roots remain')
        attempt+=1
    command('verify',['opt-18','-passes=verify',library,'-disable-output'])
    if any([a.driver,a.elf_plugin,a.field_tool]):
        if not all([a.driver,a.elf_plugin,a.field_tool]):
            p.error('driver, elf-plugin and field-tool are required together')
        entries=w/'entries';entries.write_text(''.join(r['function']+'\n' for r in rows))
        command('driver',[a.driver.resolve(),'--input',library,'--entry-list',entries,'--btf',a.btf.resolve(),'--out',w/'load-component.bc',*(['--published-contracts']if a.c_export else[])])
        command('elf-prepare',['opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.elf_plugin.resolve()),'-passes=ebpfos-component-elf,verify',w/'load-component.bc','-o',w/'component-final.bc'])
        command('codegen',['llc-18',*codegen_flags(getattr(a,"bpf_cpu","v4")),w/'component-final.bc','-o',w/'component.o'])
        command('fields',[a.field_tool.resolve(),'--input',w/'component-final.bc','--btf',a.btf.resolve(),'--table',w/'scalar.tsv','--report',w/'writes.tsv','--load-table',w/'fields.tsv'])
        # Retain the owning compiler's source authority. The physical native
        # ABI can omit unused formals, so rediscovery from its prototype alone
        # loses existing writes even though these retained bodies are equal.
        # This joins existing metadata; it infers no new permission or type.
        generated=(w/'fields.tsv').read_text()
        (o/'rediscovered-fields.tsv.gz').write_bytes(gzip.compress(generated.encode()))
        data=a.source_authority.read_bytes()
        text=gzip.decompress(data).decode() if a.source_authority.suffix=='.gz' else data.decode()
        if a.image_link:
            original=w/'original-fields.tsv';original.write_text(text)
            relocated=w/'source-fields.tsv'
            command('source-fields',[a.field_relocator.resolve(),a.source_btf.resolve(),a.btf.resolve(),original,
                relocated,w/'source-types.csv','--percpu-symbols'])
            text=relocated.read_text()
        selected={row['function'] for row in rows}
        columns=['function','btf_id','offset','size']
        supplied={tuple(row[key] for key in columns) for row in csv.DictReader(io.StringIO(text),delimiter='\t') if row['function'] in selected}
        if imported:
            defined=set(command('provider-definitions',['llvm-nm-18','--defined-only',library]).decode().split())
            for provider in imported.values():
                # These tables are already in the execution image's coordinates.
                # Retain existing owner rows only for definitions actually linked.
                with Path(provider['fields']).open()as stream:
                    supplied.update(tuple(row[key]for key in columns)for row in csv.DictReader(stream,delimiter='\t')if row['function']in defined)
        supplied.update(tuple(row[key] for key in columns) for row in csv.DictReader(io.StringIO(generated),delimiter='\t'))
        with (w/'fields.tsv').open('w') as stream:
            writer=csv.writer(stream,delimiter='\t',lineterminator='\n');writer.writerow(columns);writer.writerows(sorted(supplied))
        (o/'fields.tsv.gz').write_bytes(gzip.compress((w/'fields.tsv').read_bytes()))

    if a.entry_abi and not a.body_only:
        # Read-only native-entry planning keeps refused ABI/slot rows visible;
        # it creates no adapters and does not claim activation or admission.
        command('native-entry-abi',[a.entry_abi.resolve(),library,a.btf.resolve(),
            w/'entries',w/'native-abi.json'],accepted=(0,6))
        data=command('native-entry-sites',[a.entry_sites.resolve(),a.btf.resolve(),w/'native-abi.json',w/'component.o'])
        (w/'entry-sites.json').write_bytes(data)
        (o/'native-abi.json.gz').write_bytes(gzip.compress((w/'native-abi.json').read_bytes()))
        (o/'entry-sites.json.gz').write_bytes(gzip.compress(data))

    (o/'selection.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
    print(json.dumps(dict(selected=len(requested),linked=len(rows),active_together=0,admitted=False)),flush=True)

if __name__=='__main__':main()
