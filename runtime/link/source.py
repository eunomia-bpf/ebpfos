#!/usr/bin/env python3
"""Compile and verify an explicit source list, then use the shared named runtime.

All transformations, admission, entry preparation and switching use the existing
compiler/runtime tools. This orchestrator never extracts a whole-image batch.
"""
import argparse,copy,csv,gzip,hashlib,importlib.util,json,os,shutil,subprocess,sys
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
RT=ROOT/'experiments/rt-live'

def packed(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value).encode()))

def read(path):
    data=path.read_bytes()
    return json.loads(gzip.decompress(data)if path.suffix=='.gz'else data)

def native_inline_input(args):
    """Carry real inline definitions through compilation and entry preparation."""
    explicit=getattr(args,'native_inline_ir',None)
    if explicit is not None:return explicit.resolve()
    for path in [args.compiler_tools/'inputs/native-inline.bc',
                 args.btf.parent/'kernel/ebpfos/native_inline.o']:
        if path.is_file():return path.resolve()
    return None

def prepare_sources(args,rows):
    """Compile each configured C TU once, then extract only the named roots.

    Saved optimized bitcode cannot recover an erased argument. The existing
    source plugin retains declared native ABIs before optimization; subsequent
    per-root compilation still checks every import against the image BTF.
    Bitcode manifests keep their existing behavior.
    """
    if getattr(args,'extract_source_ir',False):
        from runtime.link.source_ir import extract_sources
        rows=extract_sources(args,rows)
    from tools.componentizer.native_set.compile_original_unit import preserve_source
    from runtime.link.source_ir import native_symbols
    groups={};scopes=args.source_scopes.resolve()if args.source_scopes else None
    for row in rows:
        if row.get('source_error'):continue
        if Path(row['source']).suffix!='.c':continue
        if not args.source_plugin:raise ValueError('C sources need --source-plugin')
        build=(args.manifest.parent/row['source_build']).resolve()
        command=Path(row['source_command'])
        groups.setdefault((build,command,Path(row['source'])),[]).append(row)
    native_options=native_symbols(args)if groups else[]
    for index,((build,command,source),selected)in enumerate(groups.items()):
        work=args.work/'frontend'/str(index);logs=args.out/'frontend'/str(index)
        work.mkdir(parents=True,exist_ok=True);logs.mkdir(parents=True,exist_ok=True)
        roots=work/'requested-functions.txt'
        roots.write_text(''.join(row['function']+'\n'for row in selected))
        environment=dict(os.environ,EBPFOS_NATIVE_SET=str(args.native_set),EBPFOS_TYPE_BTF=str(args.btf),
                         EBPFOS_SOURCE_ROOTS=str(roots.resolve()))
        environment.pop('EBPFOS_STOCK_SOURCE_SCOPES',None)
        if scopes:
            environment['EBPFOS_STOCK_SOURCE_SCOPES']=str(scopes)
            packed(args.out/'source-scopes-input.json.gz',read(scopes))
        def command_run(label,argv):
            argv=list(map(str,argv));p=subprocess.run(argv,cwd=build,env=environment,capture_output=True,
                                                    timeout=180)
            packed(logs/(label+'.json.gz'),dict(argv=argv,rc=p.returncode,
                stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace')))
            if p.returncode:raise RuntimeError((p.stdout+p.stderr).decode(errors='replace'))
        try:
            unit=work/'source.bc'
            preserve_source(build,command,unit,args.source_plugin,command_run,source=source,
                source_root=getattr(args,'source_tree',None),
                context_plugin=args.source_plugin.with_name('source-context.so')if scopes else None)
            (logs/'source.bc.gz').write_bytes(gzip.compress(unit.read_bytes()))
            extracted=work/'units'
            command_run('extract-named-sources',[args.compiler_tools/'units','--input',unit,'--out',extracted,
                '--native-set',args.native_set,'--select-function',','.join(row['function']for row in selected),
                *native_options])
            with(extracted/'functions-0.tsv').open()as stream:
                inventory={row['function']:row for row in csv.DictReader(stream,delimiter='\t')}
            component=None
            if getattr(args,'component_closure',False):
                # Retain real direct callees and the original source contracts
                # of callback declarations using the source-aware extractor.
                whole=work/'component-source'
                command_run('prepare-component-source',[args.compiler_tools/'units','--input',unit,
                    '--out',whole,'--native-set',args.native_set,'--prepare'])
                component=work/'component-units'
                command_run('extract-component-sources',[args.compiler_tools/'units',
                    '--input',whole/'linked.bc','--out',component,'--native-set',args.native_set,
                    '--direct-call-closure','--select-function',','.join(row['function']for row in selected)])
                with(component/'functions-0.tsv').open()as stream:
                    component_inventory={row['function']:row for row in csv.DictReader(stream,delimiter='\t')}
                provider_units=work/'source-provider-units'
                command_run('extract-source-providers',[args.compiler_tools/'units',
                    '--input',whole/'linked.bc','--out',provider_units,'--native-set',args.native_set,
                    '--direct-call-closure','--preserve-root-inlining',
                    '--select-function',','.join(row['function']for row in selected)])
            for row in selected:
                match=inventory.get(row['function'])
                if not match or match.get('native_entry')not in ('','0',None):
                    row['source_error']='configured source has no retained definition: '+row['function'];continue
                target=extracted/(match['id']+'.bc')
                if component is not None:
                    closure=component_inventory.get(row['function'])
                    if not closure:
                        row['source_error']='prepared source has no retained definition: '+row['function'];continue
                    target=component/(closure['id']+'.bc')
                    row['component_closure']=True
                    row['source_provider']=str(provider_units/(closure['id']+'.bc'))
                row.update(source_c=row['source'],source=str(target))
        except (OSError,RuntimeError,ValueError,subprocess.TimeoutExpired)as error:
            for row in selected:row['source_error']=str(error)
        finally:
            # The full TU is rebuildable and can dwarf its selected roots.
            (work/'source.bc').unlink(missing_ok=True)
    return rows

def configure(args):
    directory=args.compiler_source.resolve();sys.path.insert(0,str(directory))
    spec=importlib.util.spec_from_file_location('rt_scoped_compiler',directory/'run.py')
    wk=importlib.util.module_from_spec(spec);sys.modules[spec.name]=wk;spec.loader.exec_module(wk)
    wk.ROOT=ROOT;wk.TOOLS=ROOT/'tools/componentizer';wk.KERNEL_BUILD=args.btf.resolve().parent
    # An explicit BTF input may have any filename; lower against that table.
    wk.image_btf=lambda:args.btf.resolve()
    wk.BPF_CPU=args.bpf_cpu;wk.CACHE=None;wk.NATIVE_SET=args.native_set.resolve()
    registry=getattr(args,'native_registry',None)
    wk.NATIVE_REGISTRY=registry.resolve()if registry else None
    original_environment=wk.environment
    def boundary_environment():
        env=original_environment()
        # Fresh source belongs to the supplied image, not the historical
        # census image. Optional assembly facts must name retained inputs;
        # without them the lifter still refuses operations needing those facts.
        env['EBPFOS_STATIC_CALL_BTF']=str((getattr(args,'source_btf',None) or args.btf).resolve())
        features=getattr(args,'asm_features',None)
        if features is not None:env['EBPFOS_ASM_FILES_FEATURES']=str(features.resolve())
        for name in ('EBPFOS_ASM_FILES_FEATURES','P_X86_TABLE'):
            if name in env and not Path(env[name]).is_file() and not (name=='EBPFOS_ASM_FILES_FEATURES' and features is not None):
                env.pop(name)
        env.pop('EBPFOS_NATIVE_REGISTRY',None)
        if registry and 'EBPFOS_NATIVE_SET'in env:
            env['EBPFOS_NATIVE_REGISTRY']=str(registry.resolve())
        return env
    wk.environment=boundary_environment
    wk.image_binary=lambda:args.image.resolve()
    inline=native_inline_input(args)
    if inline is not None:wk.native_inline_ir=lambda build=None:inline
    from source_callsite_types import SourceCallsiteTypes
    wk.SOURCE_CALLSITE_TYPES=SourceCallsiteTypes(args.callsite_types)
    if args.native_units:
        from per_function_native import NativeUnits
        wk.NATIVE_UNITS=NativeUnits(args.native_units)
    else:
        from per_function_native import DeclaredUnits
        wk.NATIVE_UNITS=DeclaredUnits(args.native_set)
    return wk

@contextmanager
def source_input(path):
    """Borrow plain IR; expose compressed scoped IR without a disk duplicate."""
    path=Path(path);data=path.read_bytes()
    if path.suffix!='.gz':
        yield path,hashlib.sha256(data).hexdigest()
        return
    data=gzip.decompress(data)
    descriptor=os.memfd_create('ebpfos-source')
    try:
        with os.fdopen(descriptor,'wb',closefd=False)as stream:stream.write(data)
        # Compiler children open the parent's descriptor through procfs. No
        # inherited descriptor or change to their ordinary file parsers is needed.
        yield Path('/proc')/str(os.getpid())/'fd'/str(descriptor),hashlib.sha256(data).hexdigest()
    finally:os.close(descriptor)

def compile_one(wk,args,row):
    if row.get('source_error'):return compile_input(wk,args,row,None,None)
    with source_input(row['source'])as(source,digest):
        return compile_input(wk,args,row,source,digest)

def compile_input(wk,args,row,source,digest):
    ident=str(row['id']);work=args.work/'compile'/ident;logs=args.out/'compile'/ident
    work.mkdir(parents=True,exist_ok=True);logs.mkdir(parents=True,exist_ok=True)
    if row.get('source_error'):
        return dict(row,ready=False,stage='source-intake',diagnostic=row['source_error'])
    result=dict(row,source_sha256=digest,ready=False)
    def command(label,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True,
            env=dict(os.environ,EBPFOS_TYPE_BTF=str(args.btf.resolve())))
        packed(logs/(label+'.json.gz'),dict(argv=argv,rc=p.returncode,
            stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace')))
        if p.returncode:
            result.update(stage=label,diagnostic=(p.stdout+p.stderr).decode(errors='replace'));return False
        return True
    # Retained IR may already contain image-local inline instruction IDs.
    # Relocate them while their source binding table still names those IDs,
    # before compiler passes populate the current image's binding table.
    source_btf=getattr(args,'source_btf',None)
    if source_btf and not row.get('source_c'):
        from runtime.link.source_completion import toolkit_tool
        image_link=toolkit_tool(args.runtime_tools,'image-link','image-link-allocated')
        aligned=work/'source-image.bc'
        if not command('source-image',[image_link,source,
                                       source_btf,args.btf,aligned]):return result
        source=aligned
    previous=None
    def completed(stage,output):
        nonlocal previous
        if previous and previous!=output:previous.unlink()
        previous=output
    from runtime.link.source_checks import checked_stages,source_mode
    mode=source_mode(row,getattr(args,'compile_mode',None))
    tools=args.compiler_tools.resolve()
    planned=checked_stages(wk.stages(tools,source,work),mode,row['function'])
    if mode is not None:result.update(compile_mode='direct'if mode=='auto'else mode,
        requested_compile_mode=mode,checked_functions=[row['function']]if mode=='checked'else[])
    units=getattr(wk,'NATIVE_UNITS',None)
    members=set(row.get('source_component_imports',[]))
    if members and not hasattr(units,'components'):
        return dict(result,stage='source-components',diagnostic=
            'native boundary recipe cannot preserve joined component bodies')
    if hasattr(units,'components'):units.components[int(row['id'])]=members
    stage,diagnostic,obj=wk.lower(tools,source,work,logs,planned,completed)
    result.update(stage=stage,diagnostic=diagnostic)
    if obj is None:
        # A by-value native result can fail BPF codegen before an ELF exists.
        # Retain the last lowered unit for checked dependency discovery only;
        # this receipt stays uncompiled and cannot become a load/entry offer.
        if stage=='codegen':
            dependency=wk.final_lowered_unit(work,planned)
            if dependency.is_file():result['native_dependency_ir']=str(dependency)
        return result
    terminal=wk.final_lowered_unit(work,planned)
    result=load_unit(args,result,source,terminal,work,logs,command)
    if not result['ready']:return result
    # Admission consumes load.o/merged.fields; entry preparation consumes the
    # terminal unit. Retire completed driver/field intermediates at this phase.
    for artifact in [obj,work/'load/load.bc',*[work/'load'/(label+suffix)
            for label in ['original','final']for suffix in ['.scalar','.sites','.fields']]]:
        artifact.unlink(missing_ok=True)
    shutil.rmtree(work/'native-inventory',ignore_errors=True)
    return result

def load_unit(args,result,source,terminal,work,logs,command,authorities=()):
    """Build one complete load using the same driver and actual source fields."""
    if Path(source).suffix=='.gz':
        with source_input(source)as(borrowed,_):
            return load_input(args,result,borrowed,terminal,work,logs,command,authorities)
    return load_input(args,result,source,terminal,work,logs,command,authorities)

def load_input(args,result,source,terminal,work,logs,command,authorities=()):
    tools=args.compiler_tools.resolve()
    # Bytecode validity does not restore native alternatives erased during
    # lowering. Apply the existing entry audit before offering such a body
    # for admission, including --through verify without an entry preparation.
    if not command('native-text-variants',[args.native_text_tool,terminal,args.btf,
                   result['function'],logs/'native-text-variants-result.json']):return result
    load=work/'load';load.mkdir(exist_ok=True)
    if not command('load-driver',[tools/'driver','--input',terminal,'--entry',result['function'],
                   '--btf',args.btf,'--published-contracts','--out',load/'load.bc']):return result
    if not command('load-codegen',[tools/'bpf-codegen','-mtriple=bpf','-mcpu='+args.bpf_cpu,
                   '-filetype=obj',load/'load.bc','-o',load/'load.o']):return result
    fields=set()
    for authority in authorities:
        fields.update(Path(authority).read_text().splitlines()[1:])
    for label,unit in [('original',source),('final',load/'load.bc')]:
        if not command('fields-'+label,[tools/'field-tool','--input',unit,'--btf',args.btf,
            '--table',load/(label+'.scalar'),'--report',load/(label+'.sites'),
            '--load-table',load/(label+'.fields')]):return result
        fields.update((load/(label+'.fields')).read_text().splitlines()[1:])
    authority=load/'merged.fields';authority.write_text('function\tbtf_id\toffset\tsize\n'+''.join(x+'\n'for x in sorted(fields)))
    result.update(ready=True,stage='ready',terminal=str(terminal),object=str(load/'load.o'),
                  fields=str(authority),elf_sha256=hashlib.sha256((load/'load.o').read_bytes()).hexdigest(),
                  authority_sha256=hashlib.sha256(authority.read_bytes()).hexdigest())
    return result

def verify(wk,args,rows):
    out=args.out/'verify'
    for name in ['load-objects','link','kvm']:(out/name).mkdir(parents=True,exist_ok=True)
    for name in ['loader','result-codec']:
        target=args.work/name
        if not target.exists():target.symlink_to(args.compiler_tools.resolve()/name)
    keys={}
    for row in rows:
        if not row['ready']:
            row['verdict']=dict(own_body_verdict='not_compiled',compiler_stage=row['stage']);continue
        obj=Path(row['object']).read_bytes();fields=Path(row['fields']).read_bytes()
        key=(hashlib.sha256(obj).hexdigest(),hashlib.sha256(fields).hexdigest())
        if key not in keys:
            index=len(keys)+1;keys[key]=index
            (out/'load-objects'/(str(index)+'.o.gz')).write_bytes(gzip.compress(obj))
            directory=out/'link'/str(index);directory.mkdir(exist_ok=True)
            (directory/'field-authority.tsv.gz').write_bytes(gzip.compress(fields))
        row['load_index']=keys[key]
    wk.GUEST_MEMORY_MB=args.memory_mib
    results=wk.guest(args.work,out,list(keys.values()),'named-source-list',4)if keys else{}
    # A completed guest can contain killed loaders rather than verdicts. Use
    # WK's individual-guest retry shape, preserving both attempts and never
    # interpreting an absent record as a verifier refusal or an admission.
    for index in sorted(set(keys.values())-results.keys()):
        results.update(wk.guest(args.work,out,[index],f'named-source-retry-{index}',4))
    packed(out/'results.json.gz',results)
    for row in rows:
        if not row['ready']:continue
        if row['load_index']not in results:
            row['verdict']=dict(function=row['function'],admitted=False,
                own_body_verdict='measurement_incomplete',
                diagnostic='loader produced no complete record after individual guest retry')
            continue
        value=results[row['load_index']];verdict=dict(function=row['function'])
        wk.apply_verdict(verdict,value,value['verifier_log'],value['libbpf_log']);row['verdict']=verdict
    return retry_checked(wk,args,rows)

def retry_checked(wk,args,rows):
    """One checked recompile after direct verifier rejection; retain both arms."""
    if getattr(args,'compile_mode',None)!='auto':return rows
    from runtime.link.source_checks import needs_checked_retry,retry_source
    candidates=[row for row in rows if needs_checked_retry(row)]
    if not candidates:return rows
    packed(args.out/'direct-verified.json.gz',rows)
    retry=copy.copy(args);retry.compile_mode='checked'
    retry.work=args.work/'checked-retry';retry.out=args.out/'checked-retry'
    retry.work.mkdir(parents=True,exist_ok=True);retry.out.mkdir(parents=True,exist_ok=True)
    from runtime.link.source_completion import native_text_tool
    retry.native_text_tool=native_text_tool(args.runtime_tools,args.work,args.out)
    with ThreadPoolExecutor(max_workers=args.jobs)as pool:
        compiled=list(pool.map(lambda row:compile_one(wk,retry,retry_source(row)),candidates))
    packed(retry.out/'compiled.json.gz',compiled)
    checked=verify(wk,retry,compiled)
    originals={str(row['id']):row for row in candidates}
    for row in checked:
        row.update(checked_retry=True,requested_compile_mode='auto',
                   direct_verdict=originals[str(row['id'])]['verdict'])
    packed(retry.out/'verified.json.gz',checked)
    replacements={str(row['id']):row for row in checked}
    return [replacements.get(str(row['id']),row)for row in rows]

def execute(receipt,command):
    command=list(map(str,command));p=subprocess.run(command,capture_output=True,cwd=ROOT)
    packed(receipt,dict(argv=command,rc=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace')))
    p.check_returncode()

def prepare(args,rows):
    offers=[];units=args.work/'entry-units';units.mkdir(exist_ok=True)
    for row in rows:
        verdict=row['verdict']
        if not(verdict.get('admitted')and verdict.get('load_verification')=='admitted'):continue
        target=units/(str(row['id'])+'.bc')
        if not target.exists():target.symlink_to(row['terminal'])
        offers.append(dict(id=row['id'],function=row['function'],module=row.get('module',''),
            status='retained',ir_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
            source_btf=str(args.btf),source_authority=row['fields'],
            component_imports=row.get('component_imports',[])))
        if 'version'in row:offers[-1]['version']=row['version']
    packed(args.out/'entry-offers.json.gz',offers)
    if not offers:return []
    tools=args.runtime_tools.resolve();compiler=args.compiler_tools.resolve()
    from runtime.link.source_completion import toolkit_tool
    register_entry=toolkit_tool(tools,'register-entry','register-entry-tested')
    command=[sys.executable,args.runtime_source/'ondemand_prepare.py','--manifest',args.out/'entry-offers.json.gz',
        '--units',units,'--source-btf',args.btf,'--image',args.btf,'--native-set',args.native_set,
        '--source-authority',offers[0]['source_authority'],'--tools',tools,
        '--native-pass',compiler/'types.so','--storage-pass',compiler/'kernel-globals.so',
        '--null-pass',compiler/'null-checks.so','--global-bounds-pass',compiler/'global-bounds.so',
        '--percpu-bounds-pass',compiler/'percpu-bounds.so','--compiled-imports',tools/'compiled-imports',
        '--register-entry',register_entry,'--jobs',str(args.jobs),
        '--discard-intermediates','--work',args.work/'entry','--out',args.out/'entry']
    instruction_pass=tools/'kop-bindings.so'
    if instruction_pass.is_file():command+=['--koperation-pass',instruction_pass]
    inline=native_inline_input(args)
    if inline is not None:command+=['--native-inline-ir',inline]
    registry=getattr(args,'native_registry',None)
    if registry is not None:command+=['--native-registry',registry]
    execute(args.out/'prepare-command.json.gz',command)
    return read(args.out/'entry/functions.json.gz')

def runtime_catalog(prepared,rows):
    """Keep earlier compiler/load stops in the named offer list as refusals."""
    from runtime.link.source_versions import entry_catalog
    return entry_catalog(prepared,rows)

def publish_versions(args,catalog):
    from runtime.link.source_versions import split_catalog
    exports=None
    if args.export_functions_file:
        exports=[line.strip()for line in args.export_functions_file.read_text().splitlines()
                 if line.strip()and not line.lstrip().startswith('#')]
    index=[]
    for number,(version,selected)in enumerate(split_catalog(catalog,exports)):
        path=args.out/'catalogs'/('version-'+str(number)+'.json.gz')
        packed(path,selected)
        index.append(dict(version=version,catalog=str(path.relative_to(args.out))))
    packed(args.out/'versions.json.gz',index)
    return index

def main():
    parser=argparse.ArgumentParser(description=__doc__,epilog=
        'Manifest rows contain id, function and source (bitcode or .bc.gz). '
        'For original .c input, also provide source_build and source_command '
        '(the saved Kbuild .cmd path relative to source_build). Paths are '
        'relative to the manifest; functions sharing a C TU compile once.')
    intake=parser.add_mutually_exclusive_group(required=True)
    intake.add_argument('--manifest',type=Path)
    intake.add_argument('--functions-file',type=Path,
                        help='newline-separated names; resolve original C from --native-build')
    parser.add_argument('--native-build',type=Path,
                        help='retained configured Linux build with vmlinux.a and Kbuild .cmd recipes')
    for name in ['compiler-tools','runtime-tools','btf','image','native-set','work','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--compiler-source',type=Path,default=ROOT/'tools/eval/whole_image')
    parser.add_argument('--native-registry',type=Path,
                        help='full matching-image registrations; permit checked original ABIs for fresh source calls')
    parser.add_argument('--runtime-source',type=Path,default=RT)
    for name in ['native-units','callsite-types','runtime-inputs','scheduler-load','commands','runtime-out','workload']:
        parser.add_argument('--'+name,type=Path)
    parser.add_argument('--workload-file',type=Path,action='append',default=[])
    parser.add_argument('--background-workload',type=Path,help='continuous ordinary workload during named switches; forwarded to the shared batch entry')
    parser.add_argument('--source-btf',type=Path,help='BTF for image-local bindings already retained in bitcode; relocate before lowering')
    parser.add_argument('--asm-features',type=Path,help='captured machine-feature decisions for assembly alternatives; absent facts still refuse alternatives')
    parser.add_argument('--source-tree',type=Path,
                        help='Refresh saved source/include paths to this tree; keep the configured build headers')
    parser.add_argument('--source-plugin',type=Path,
                        help='native source-boundary plugin for configured C manifests')
    parser.add_argument('--extract-source-ir',action='store_true',
                        help='extract named functions from translation-unit bitcode with the shared source extractor before lowering; retain the input IR')
    parser.add_argument('--native-inline-ir',type=Path,
                        help='real retained inline definitions for both lowering and entry preparation')
    parser.add_argument('--component-closure',action='store_true',help='retain actual configured-TU callees and link current-image verified providers from this cut, then verify complete graphs')
    parser.add_argument('--retain-unbound-callees',action='store_true',help='include retained source callees absent from the native image in each checked graph; keep available native callees as imports')
    parser.add_argument('--export-functions-file',type=Path,help='named public exports for every version; other selected functions remain checked providers')
    parser.add_argument('--runtime-version',help='select one emitted source version for the named batch runtime; all versions are exported for rt.py run plans')
    parser.add_argument('--provider-refusals',type=Path,action='append',default=[],
                        help='prior source verified.json[.gz]; add one finite wave of unavailable native calls as real source providers (needs --component-closure --native-build --source-tree)')
    parser.add_argument('--source-scopes',type=Path,
                        help='explicit source-derived scope contracts; uses sibling source-context.so')
    parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--memory-mib',type=int,default=4096)
    parser.add_argument('--bpf-cpu',default='v4')
    parser.add_argument('--compile-mode',choices=['direct','checked','auto'],default='direct',
                        help='direct: source proofs without fallback checks (default); checked: existing NULL, bounds and loop checks in each requested function only; auto: direct first, then one checked retry after verifier refusal; all require ordinary verifier admission')
    parser.add_argument('--sample-size',type=int,default=0,choices=range(0,17),
                        help='removable entry-count sample; per-call timing remains separate')
    parser.add_argument('--through',choices=['compile','verify','prepare','run'],default='run')
    parser.add_argument('--from-phase',choices=['compile','verify','prepare','run'],default='compile')
    args=parser.parse_args()
    for name,value in vars(args).items():
        if isinstance(value,Path):
            # The selected toolkit supplies sibling frontend plugins. Resolving
            # just this symlink first retargets those siblings to the binary's
            # storage directory; preserve the toolkit location until each
            # actual plugin is passed to Clang by preserve_source().
            setattr(args,name,value.absolute()if name=='source_plugin'else value.resolve())
    args.workload_file=[path.resolve()for path in args.workload_file]
    for directory in [args.work,args.out]:directory.mkdir(parents=True,exist_ok=True)
    phases=['compile','verify','prepare','run'];first=phases.index(args.from_phase);last=phases.index(args.through)
    if first>last:parser.error('--from-phase follows --through')
    if args.provider_refusals and not args.component_closure:
        parser.error('--provider-refusals needs --component-closure')
    if args.functions_file or args.provider_refusals:
        original_manifest=args.manifest
        args.manifest=args.out/'named-source-manifest.json.gz'
        if first==0:
            if not args.native_build or not args.source_tree:
                parser.error('named/provider compilation needs --native-build and --source-tree')
            from runtime.link.source_names import source_manifest, missing_source_providers, extend_source_manifest, resolve_source_manifest
            if args.functions_file:
                names=[line.strip()for line in args.functions_file.read_text().splitlines()
                       if line.strip()and not line.lstrip().startswith('#')]
            else:
                rows=resolve_source_manifest(read(original_manifest),original_manifest.parent)
            if args.provider_refusals:
                failures=[]
                for path in args.provider_refusals:failures.extend(read(path))
                if args.functions_file:
                    providers=missing_source_providers(names,failures)
                    names.extend(row['function']for row in providers)
                else:
                    rows,providers=extend_source_manifest(rows,failures,args.native_build,args.source_tree)
                packed(args.out/'source-provider-requests.json.gz',providers)
            if args.functions_file:rows=source_manifest(names,args.native_build,args.source_tree)
            packed(args.manifest,rows)
    # Entry preparation and switching consume verified triples. They need no
    # source compiler/catalog setup, which may already have been retired.
    wk=configure(args)if first<=1 else None
    rows=read(args.manifest)
    for row in rows:
        if not isinstance(row.get('version',''),str):parser.error('source version must be a string')
    for row in rows:row['source']=str((args.manifest.parent/row['source']).resolve())
    if wk is not None and wk.NATIVE_UNITS:wk.NATIVE_UNITS.names={int(r['id']):r['function']for r in rows}
    packed(args.out/'selection.json.gz',rows)
    if first==0:
        from runtime.link.source_completion import native_text_tool
        args.native_text_tool=native_text_tool(args.runtime_tools,args.work,args.out)
        rows=prepare_sources(args,rows)
        packed(args.out/'source-selection.json.gz',rows)
        completed=[]
        with ThreadPoolExecutor(max_workers=args.jobs)as pool:
            futures=[pool.submit(compile_one,wk,args,row)for row in rows]
            for future in as_completed(futures):
                row=future.result();completed.append(row);packed(args.out/'compile-progress.json.gz',completed)
                print(row['function'],row['stage'],flush=True)
        rows=completed
        # Verification resumes from this name. A progress checkpoint can omit
        # still-running roots and must not advertise a completed source cut.
        packed(args.out/'compiled.json.gz',rows)
    else:rows=read(args.out/('compiled.json.gz'if first==1 else'verified.json.gz'))
    if first<=1<=last:
        rows=verify(wk,args,rows)
        packed(args.out/'independent-verified.json.gz',rows)
        if args.component_closure:
            from runtime.link.source_providers import link_verified_providers, link_source_providers
            from runtime.link.source_completion import native_text_tool
            args.native_text_tool=native_text_tool(args.runtime_tools,args.work,args.out)
            rows=link_verified_providers(wk,args,rows)
            rows=link_source_providers(wk,args,rows)
        packed(args.out/'verified.json.gz',rows)
    if first<=2<=last:
        prepared=runtime_catalog(prepare(args,rows),rows);packed(args.out/'prepared.json.gz',prepared)
        publish_versions(args,prepared)
    runtime_summary=None
    if last==3:
        prepared=runtime_catalog(read(args.out/'prepared.json.gz'),rows)
        packed(args.out/'prepared.json.gz',prepared)
        versions=publish_versions(args,prepared)
        chosen=[row for row in versions if row['version']==args.runtime_version]if args.runtime_version is not None else versions
        if len(chosen)!=1:parser.error('runtime needs one --runtime-version from versions.json.gz')
        selected_catalog=args.out/chosen[0]['catalog'];prepared=read(selected_catalog)
        # An explicit runtime request must reach the shared named service even
        # when every offered entry refuses. Its real command/rollback receipts
        # matter too; a nonempty refused catalog is not an empty request.
        if any(r.get('status')=='emitted'for r in prepared)or(prepared and args.runtime_inputs):
            if not args.runtime_inputs or not args.scheduler_load:parser.error('runtime needs --runtime-inputs and --scheduler-load')
            runtime_out=args.runtime_out or args.out/'runtime'
            command=[sys.executable,ROOT/'tools/rt.py','batch','--interface','named',
                '--work',args.work/runtime_out.name,'--out',runtime_out,'--native-image',args.image,
                '--image',args.image,'--snapshot',selected_catalog,
                '--build-inputs',args.runtime_inputs,'--scheduler-load',args.scheduler_load,
                '--guest-memory-mib',str(args.memory_mib),'--retire-staging']
            if args.commands:command+=['--commands',args.commands]
            if args.sample_size:command+=['--sample-size',str(args.sample_size),'--count-only']
            if args.workload:command+=['--workload',args.workload]
            if args.background_workload:command+=['--background-workload',args.background_workload]
            for path in args.workload_file:command+=['--workload-file',path]
            execute(runtime_out/'source-command.json.gz',command)
            checked=read(runtime_out/'compiled/named-summary.json.gz')
            runtime_summary=dict(linked_here=max(map(len,checked['active']),default=0),
                                 differential=checked['differential'],per_call_cost='not measured')
        else:packed(args.out/'runtime-skipped.json.gz',dict(reason='no entry emitted; all preparation refusals retained'))
    summary=dict(selected=len(rows),compiled=sum(r['ready']for r in rows),
                 admitted=sum(bool(r.get('verdict',{}).get('admitted')and
                                   r['verdict'].get('load_verification')=='admitted')for r in rows))
    if runtime_summary is not None:summary['runtime']=runtime_summary
    packed(args.out/'summary.json.gz',summary);print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
