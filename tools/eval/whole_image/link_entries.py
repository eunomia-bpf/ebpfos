#!/usr/bin/env python3
"""Prepare every emitted original and check actual bindings with RT's service."""
import argparse,collections,csv,gzip,hashlib,importlib.util,io,json,os,shutil,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=ROOT/'experiments/wk-whole-kernel';CODE=Path(__file__).resolve().parent
sys.path.insert(0,str(CODE))
sys.path.insert(0,str(ROOT))
def census_helper(name):
    # RT and the census both have run.py/report.py. Import the actual source
    # file even when the caller has already cached another module by basename.
    key=__name__+'._census_'+name
    spec=importlib.util.spec_from_file_location(key,CODE/(name+'.py'))
    module=importlib.util.module_from_spec(spec);sys.modules[key]=module
    spec.loader.exec_module(module);return module
instruction_count=census_helper('run').instruction_count
failure_clusters=census_helper('report').failure_clusters
def read(path):
    data=Path(path).read_bytes();return json.loads(gzip.decompress(data)if str(path).endswith('.gz')else data)
def packed(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(json.dumps(value).encode()))
def command(path,args,timeout=None,env=None):
    args=list(map(str,args))
    try:q=subprocess.run(args,cwd=ROOT,capture_output=True,timeout=timeout,env=env)
    except subprocess.TimeoutExpired as error:q=subprocess.CompletedProcess(args,124,error.stdout or b'',(error.stderr or b'')+b'\nBATCH_TIMEOUT; no completed binding inferred\n')
    packed(path.with_suffix('.json.gz'),dict(argv=args,returncode=q.returncode));path.with_suffix('.log.gz').write_bytes(gzip.compress(q.stdout+q.stderr));return q

def materialize(source,work,names=None):
    with gzip.open(source/'functions.tsv.gz','rt')as stream:inventory=list(csv.DictReader(stream,delimiter='\t'))
    providers=[];directory=work/'providers';directory.mkdir(exist_ok=True)
    for row in inventory:
        if names is not None and row['function']not in names:continue
        unit=source/'units'/(row['id']+'.bc.gz');obj=source/'objects'/(row['id']+'.o.gz')
        if not(unit.exists()and obj.exists()):continue
        target=directory/row['id'];target.mkdir(exist_ok=True)
        (target/'component-final.bc').write_bytes(gzip.decompress(unit.read_bytes()));(target/'compiled.o').write_bytes(gzip.decompress(obj.read_bytes()))
        providers.append(dict(id=int(row['id']),function=row['function'],module='whole image',status='compiled',object=str(target/'compiled.o'),fields=str(source/'field-authority.tsv.gz')))
    return providers

def runtime_inputs(kernel_build,compiler,framework):
    sdk=kernel_build.parent/'source'
    if not sdk.is_dir():sdk=ROOT/'kernel'
    library=kernel_build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    if not library.is_file()and os.environ.get('EBPFOS_LIBBPF_ARCHIVE'):
        library=Path(os.environ['EBPFOS_LIBBPF_ARCHIVE']).resolve()
    return dict(sdk=str(sdk),libbpf=str(library),authority=str(compiler/'field_authority.o'),
                authority_load=str(compiler/'field_authority_load.o'),source=str(framework/'experiments/rt-live'))

def saved_preparations(out,originals):
    """Recover completed preparations; an interrupted emitted file is retried."""
    prepared=[]
    for original in originals:
        path=out/'rows'/(str(original['id'])+'.json.gz')
        if not original['compiled']or not path.exists():continue
        row=read(path)
        if row['id']!=original['id']or row['function']!=original['function']:
            raise ValueError('saved preparation names another source function: '+str(path))
        if row['status']=='emitted'and not all(Path(row[key]).is_file()for key in ['object','fields']):continue
        prepared.append(row)
    return prepared

def prepare_one(row,args,tools,providers,authority,source_btf):
    name=row['function'];index=str(row['id']);work=args.work/'prepare'/index;out=args.out/'prepare'/index;work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    provider=providers[name];original=Path(provider['object']).with_name('component-final.bc');unit=work/(index+'.bc');unit.write_bytes(original.read_bytes());manifest=work/'manifest.json.gz';packed(manifest,[dict(id=row['id'],function=name,module='whole image',status='retained',ir_sha256=hashlib.sha256(unit.read_bytes()).hexdigest())])
    if provider.get('status')!='compiled':return dict(id=row['id'],function=name,module='whole image',status='native',stage=provider['stage'],reason=provider['reason'])
    local_fields=authority or Path(provider['fields'])
    if local_fields is None:
        # Diagnostic old units need real compiler output too; an empty table
        # is accepted only when the existing field analyzer emits it.
        local_fields=work/'source-fields.tsv';q=command(out/'source-fields',[tools/'field-tool','--input',unit,'--btf',source_btf,'--table',work/'scalar.tsv','--report',work/'writes.tsv','--load-table',local_fields])
        if q.returncode:return dict(id=row['id'],function=name,status='native',stage='source-fields',reason=q.stderr.decode(errors='replace')[-1200:])
    argv=[sys.executable,args.framework/'experiments/rt-live/component.py','--manifest',manifest,'--units',work,'--storage-pass',tools/'storage.so','--publication-pass',tools/'publication.so','--audit-tool',tools/'library-audit','--source-authority',local_fields,'--btf',args.kernel_build/'vmlinux','--driver',tools/'driver','--elf-plugin',tools/'prepare.so','--field-tool',tools/'field-tool','--c-export',tools/'export-abi','--register-entry',tools/'register-entry','--component-linker',tools/'linker','--entry-abi',tools/'entry-abi','--entry-sites',tools/'entry-points','--null-pass',tools/'null.so','--global-bounds-pass',tools/'bounds.so','--percpu-bounds-pass',tools/'percpu.so','--largest-closed','--live-entries-only','--work',work/'component','--out',out/'component']
    argv+=['--provider-manifest',args.work/'providers.json.gz','--private-providers','--compiled-imports',tools/'compiled-imports']
    if source_btf.resolve()!=(args.kernel_build/'vmlinux').resolve():argv+=['--source-btf',source_btf,'--image-link',tools/'image-link','--field-relocator',tools/'field-relocate']
    q=command(out/'prepare',argv,timeout=900)
    base=dict(id=row['id'],function=name,module='whole image',source_compiled=row['compiled'])
    if q.returncode:
        sys.path.insert(0,str(args.framework/'experiments/rt-live'));from ondemand_prepare import refusal_details,primary_refusal_reason
        detail=refusal_details(out,name,work);reason=primary_refusal_reason(detail or{});stage='entry_prepare'
        if not reason:
            from verifier_diagnostics import message
            reason=message((q.stdout+q.stderr).decode(errors='replace'))
            commands=out/'component/commands.json.gz'
            failures=[x for x in read(commands)if x['rc']not in [0,5,6]]if commands.exists()else[]
            if failures:
                for path in(out/'component').glob('*.log.gz'):
                    record,_,body=gzip.decompress(path.read_bytes()).partition(b'\n')
                    if json.loads(record)['argv']==failures[0]['argv']:stage=path.name.removesuffix('.log.gz');reason=message(body.decode(errors='replace'));break
        return dict(base,status='native',stage=stage,reason=reason,diagnostic=detail or{})
    sites=read(out/'component/entry-sites.json.gz');site=next((x for x in sites['entries']if x['function']==name),None)
    if site is None or site.get('status')!='prepared':return dict(base,status='native',stage='entry_site',reason=next((x['status']for x in sites.get('refused',[])if x['function']==name),'no prepared entry'))
    return dict(base,status='emitted',object=str(work/'component/component.o'),fields=str(work/'component/fields.tsv'),site=site,instructions=instruction_count(work/'component/component.o',name))

def runtime_cut(rows,args,label,depth=0):
    work=args.work/'cuts'/label;out=args.out/'cuts'/label;work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True);catalog=work/'catalog.json';catalog.write_text(json.dumps(rows));manifest=work/'manifest.json.gz';packed(manifest,[dict(id=r['id'],function=r['function'],module=r['module'])for r in rows]);baseline=work/'baseline.json';baseline.write_text('{"baseline":[]}')
    argv=[sys.executable,args.framework/'tools/rt.py','batch','--interface','named','--snapshot',catalog,'--work',work/'runtime','--out',out/'runtime','--native-image',args.kernel_build/'arch/x86/boot/bzImage','--image',args.kernel_build/'arch/x86/boot/bzImage','--scheduler-load',args.work/'scheduler-load','--build-inputs',args.work/'runtime-inputs.json','--batch-size',len(rows),'--guest-jobs','1','--guest-memory-mib','4096','--retire-staging']
    if getattr(args,'workload',None):argv+=['--workload',args.workload]
    for path in getattr(args,'workload_file',[]):argv+=['--workload-file',path]
    q=command(out/'runtime',argv,timeout=240)
    if not q.returncode:
        from runtime.link.batch_report import report
        try:
            report(manifest,catalog,out/'runtime',out/'readback',baseline,workload_format='bytes')
            with(out/'readback/outcomes.csv').open()as stream:outcomes=list(csv.DictReader(stream))
            from verifier_diagnostics import verifier_failure,classify
            for outcome in outcomes:
                for leaf in filter(None,outcome.get('diagnostics','').split(';')):
                    transcript=out/'runtime/compiled'/leaf
                    if transcript.is_file()and outcome['stage']=='program_load':
                        message,pc=verifier_failure(gzip.decompress(transcript.read_bytes()).decode(errors='replace'));outcome.update(verifier_message=message,verifier_instruction=pc,verifier_class=classify(message));break
            return outcomes
        except Exception as error:packed(out/'readback-error.json.gz',dict(error=str(error)))
    if len(rows)>1:
        middle=len(rows)//2;return runtime_cut(rows[:middle],args,label+'a',depth+1)+runtime_cut(rows[middle:],args,label+'b',depth+1)
    observed=(q.stdout+q.stderr).decode(errors='replace');stage='runtime_differential'if'workload differs from native'in observed else'runtime_incomplete'
    failure=completed_runtime_failure(out/'runtime')
    if failure:stage,observed=failure
    for path in(out/'runtime').glob('*-serial.log.gz'):
        text=gzip.decompress(path.read_bytes()).decode(errors='replace')
        if any(token in text for token in ['Kernel panic','BUG:','Oops:']):stage='runtime_fault'
    return [dict(id=rows[0]['id'],function=rows[0]['function'],linked='0',stage=stage,category=stage,reason=observed[-1500:]+'; see '+str(out))]

def completed_runtime_failure(directory):
    """A completed failing guest is measured, even when batch readback refuses it."""
    def unpack(path):return gzip.decompress(path.read_bytes()).decode(errors='replace')
    native=directory/'native/controller.rc.gz';compiled=directory/'compiled'
    if not native.exists()or unpack(native).strip()!='0':return None
    statuses=compiled/'workload-status.csv.gz'
    if statuses.exists():
        bad=[r for r in csv.DictReader(io.StringIO(unpack(statuses)))if int(r['rc'])]
        if bad:return 'runtime_differential','compiled workload failed: '+json.dumps(bad)
    controller=compiled/'controller.rc.gz'
    if controller.exists()and unpack(controller).strip()!='0':
        replies=compiled/'command-replies.jsonl.gz'
        return 'runtime_controller','compiled controller rc='+unpack(controller).strip()+'; '+(unpack(replies)[-1200:]if replies.exists()else'no command reply retained')
    return None

def candidate_counts(cluster):
    """Non-exclusive candidate counts; retain exact combinations in raw output."""
    candidates=collections.Counter()
    for crossing in cluster['idiom_breakdown']:
        for candidate in crossing['idioms']or['none']:candidates[candidate]+=crossing['functions']
    return candidates.most_common()

def finish(args,source_rows,prepared,outcomes):
    by_prepared={r['function']:r for r in prepared};by_runtime={r['function']:r for r in outcomes};rows=[]
    for original in source_rows:
        name=original['function'];entry=by_prepared.get(name);actual=by_runtime.get(name);linked=bool(actual and str(actual['linked'])=='1')
        stage='linked'if linked else actual.get('stage')if actual else entry.get('stage')if entry else original.get('compiler_stage','source')
        reason='linked'if linked else actual.get('reason','')if actual else entry.get('reason','')if entry else original.get('compiler_message','not compiled')
        rows.append(dict(id=original['id'],function=name,compiled=original['compiled'],source_admitted=original.get('admitted',False),source_closure_complete=original.get('closure_complete',False),source_instructions=original.get('instructions'),entry_instructions=(entry or{}).get('instructions'),idiom_candidates=original.get('idiom_candidates',[]),idiom_annotation_status=original.get('idiom_annotation_status','available'if'idiom_candidates'in original else'unavailable'),entry_prepared=bool(entry and entry['status']=='emitted'),linked=linked,stage=stage,reason=reason,category='uncompiled_callee'if'missing_compiled_dependency'in str(reason)else(actual or{}).get('category',stage),source_verifier_message=original.get('verifier_message'),source_verifier_instruction=original.get('verifier_instruction'),source_verifier_class=original.get('verifier_class'),verifier_message=(actual or{}).get('verifier_message'),verifier_instruction=(actual or{}).get('verifier_instruction'),verifier_class=(actual or{}).get('verifier_class')))
    with gzip.open(args.out/'per-function.jsonl.gz','wt')as stream:
        for row in rows:stream.write(json.dumps(row)+'\n')
    counts=dict(total=len(rows),compiled=sum(r['compiled']for r in rows),source_admitted=sum(r['source_admitted']for r in rows),source_closure_complete=sum(r['source_closure_complete']for r in rows),entry_prepared=sum(r['entry_prepared']for r in rows),verified_linked=sum(r['linked']for r in rows),runtime_unmeasured=sum(r['stage']=='runtime_incomplete'for r in rows),runtime_differential_failed=sum(r['stage']=='runtime_differential'for r in rows),runtime_controller_failed=sum(r['stage']=='runtime_controller'for r in rows),diagnostic=args.diagnostic)
    if not args.diagnostic:
        checkpoint=args.out/'previous-census.json.gz'
        previous=read(checkpoint)if checkpoint.exists()else next(csv.DictReader((HERE/'link-census/current.csv').open()))
        if not checkpoint.exists():packed(checkpoint,previous)
        path=ROOT/previous['source']
        if path.exists():
            if path.suffix=='.gz':
                with gzip.open(path,'rt')as stream:prior={r['function']for line in stream if(r:=json.loads(line)).get('linked')}
            else:
                with path.open()as stream:prior={r['function']for r in csv.DictReader(stream)}
            current={r['function']for r in rows if r['linked']};gained=sorted(current-prior);lost=sorted(prior-current)
            counts.update(prior_verified_linked=len(prior),linked_gained=len(gained),linked_lost=len(lost),linked_net=len(gained)-len(lost))
            packed(args.out/'delta.json.gz',dict(previous=previous,gained=gained,lost=lost,scope='coverage difference; compiler attribution requires matched image and recipe'))
        else:counts['linked_delta']='unavailable: prior per-function results missing'
    packed(args.out/'summary.json.gz',counts);args.report.mkdir(parents=True,exist_ok=True)
    # Reuse the source census's cause normalization, owner assignment and M2
    # crossings rather than creating another experiment-specific classifier.
    failures=[]
    for original,row in zip(source_rows,rows):
        combined=dict(original,admitted=row['linked'],idiom_candidates=row['idiom_candidates'],idiom_annotation_status=row['idiom_annotation_status'])
        if original['compiled']and not row['linked']:
            combined.update(dependency_status='',verification='link_failure',verifier_class='linked_'+str(row['stage']),
                preparation_cause=str(row['category']or row['stage'])+': '+str(row['reason']))
        failures.append(combined)
    clusters=failure_clusters(failures)
    packed(args.out/'clusters.json.gz',clusters)
    with(args.report/'results.csv').open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(['kind','metric','value','owner','examples','idioms','source'])
        for metric,value in counts.items():writer.writerow(['count',metric,value,'','','',str(args.out/'per-function.jsonl.gz')])
        for cluster in clusters[:20]:
            writer.writerow(['cause',cluster['cause'],cluster['functions'],cluster['owner'],'; '.join(cluster['examples']),'',str(args.out/'clusters.json.gz')])
            for candidate,count in candidate_counts(cluster):
                writer.writerow(['idiom',cluster['cause'],count,cluster['owner'],'',candidate,str(args.out/'clusters.json.gz')])
    (args.report/'analysis.md').write_text(f"The {'diagnostic'if args.diagnostic else'whole-image'} link census retains {counts['total']:,} originals: {counts['compiled']:,} compiled, {counts['source_admitted']:,} source-admitted ({counts['source_closure_complete']:,} source closures complete), {counts['entry_prepared']:,} entries prepared and {counts['verified_linked']:,} verified bindings checked in real KVM. The shared service checks loads, entry bytes, native-equal workload windows and restoration; incomplete cuts split and retry, with failures excluded. Callees remain compiled providers. This is a union of checked cuts, without simultaneous whole-image residency or a positive call witness for every function. The CSV ranks 20 causes and their non-exclusive idiom candidates; raw retains exact combinations. Coverage deltas across images and recipes do not establish compiler causality. Raw `{args.out}/per-function.jsonl.gz` retains every compiler, preparation and runtime stop. {'The diagnostic does not change the headline.'if args.diagnostic else'The new census replaces the previous dated headline.'if not counts['runtime_unmeasured']else'Incomplete runtime measurements keep the previous dated headline.'} [CSV](results.csv).\n")
    from tools.eval.whole_image.tiers import project
    frozen=ROOT/'results/p-preserve-native-imports-20261025/frozen-names.json.gz'
    project(args.source_run/'per-function.jsonl.gz',args.out/'per-function.jsonl.gz',args.report/'tiers',
            frozen if not args.diagnostic and frozen.exists() else None)
    with (args.report/'analysis.md').open('a') as stream:
        stream.write('Verifier options are reported separately in [tier CSV](tiers/results.csv); missing records stay unrecorded and do not establish the fully proven count.\n')
    if not args.diagnostic and not counts['runtime_unmeasured']:
        assert len(rows)==20965
        current=HERE/'link-census/current.csv';prior=list(csv.DictReader(current.open()))[0];prior.update(census_date=time.strftime('%Y-%m-%d',time.gmtime()),verified_ebpf_running=str(counts['verified_linked']),source=str(args.out/'per-function.jsonl.gz'),scope='fresh verified-link union across checked KVM cuts; no per-function hit claim')
        with current.open('w')as stream:writer=csv.DictWriter(stream,fieldnames=list(prior),lineterminator='\n');writer.writeheader();writer.writerow(prior)
        from tools.eval.whole_image.link_headline import headline,completed_status
        status=HERE/'STATUS.md';status.write_text(completed_status(status.read_text(),headline(),counts,args.report,status))
        from publication import submit
        submit(ROOT,[str(p.relative_to(ROOT))for p in [current,status,args.report/'analysis.md',args.report/'results.csv',*sorted((args.report/'tiers').glob('*.csv'))]],note='Complete current-compiler whole-image verified-link census; retain real per-function failures and checked-cut scope')
    print(json.dumps(counts),flush=True)
    return counts

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resume-preparation',action='store_true',help='resume the same inputs and tools from retained providers and completed rows')
    for flag in ['source-run','kernel-build','work','out','report']:p.add_argument('--'+flag,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=16);p.add_argument('--kit',type=Path);p.add_argument('--source-btf',type=Path);p.add_argument('--functions-file',type=Path);p.add_argument('--diagnostic',action='store_true');p.add_argument('--all-providers',action='store_true',help='retain all real compiled providers while measuring selected diagnostic roots');p.add_argument('--providers-file',type=Path,help='explicit real source/compiled callee closure for diagnostic provider preparation');p.add_argument('--workload',type=Path);p.add_argument('--workload-file',type=Path,action='append',default=[]);p.add_argument('--retry-incomplete',action='store_true',help='reuse prepared entries and completed outcomes; retry only unmeasured functions');a=p.parse_args()
    a.workload_file=[path.resolve()for path in a.workload_file]
    for key,value in vars(a).items():
        if isinstance(value,Path):setattr(a,key,value.resolve())
    a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
    protected=a.out.parent/'source-inputs'
    if not a.diagnostic and(protected/'complete.json.gz').exists():a.source_run=protected
    if a.kit:kit=read(a.kit)
    else:
        choice=a.out.parent/'entry-tools-selected.json.gz'
        if choice.exists():kit=read(choice)
        else:
            from tools.eval.whole_image.entry_tools import build
            compiler=ROOT/'.build/wk-whole-kernel'/a.source_run.name.removeprefix('wk-');kit=build(a.work/'entry-tools',a.out/'entry-tools',compiler,min(4,a.jobs))
    tools=Path(kit['tools']);a.framework=Path(kit['source']);packed(a.out/'entry-tools.json.gz',kit)
    with gzip.open(a.source_run/'per-function.jsonl.gz','rt')as stream:originals=[json.loads(line)for line in stream]
    if a.functions_file:
        names=set(a.functions_file.read_text().split());originals=[r for r in originals if r['function']in names];packed(a.out/'selection.json.gz',dict(requested=sorted(names),selected=[r['function']for r in originals],absent_from_canonical=sorted(names-{r['function']for r in originals})))
    if not a.diagnostic:assert len(originals)==20965
    if a.retry_incomplete:
        prepared=read(a.out/'prepared.json.gz')
        with gzip.open(a.out/'per-function.jsonl.gz','rt')as stream:previous=[json.loads(line)for line in stream]
        packed(a.out/('before-retry-'+str(time.time_ns())+'.json.gz'),previous)
        pending={r['function']for r in previous if r['stage']=='runtime_incomplete'}
        outcomes=[dict(r,linked='1'if r['linked']else'0')for r in previous if r['entry_prepared']and r['function']not in pending]
        ready=[r for r in prepared if r['function']in pending]
        for row in ready:outcomes.extend(runtime_cut([row],a,'retry-'+str(time.time_ns())+'-'+str(row['id'])))
        result=finish(a,originals,prepared,outcomes)
        return 0 if not result['runtime_unmeasured']else 2
    provider_names=set(a.providers_file.read_text().split())if a.providers_file else ({r['function']for r in originals}if a.diagnostic and not a.all_providers else None)
    saved_providers=read(a.work/'providers.json.gz')if a.resume_preparation else None
    providers=[]if saved_providers is not None else materialize(a.source_run,a.work,provider_names);authority=a.source_run/'field-authority.tsv.gz';authority=authority if authority.exists()else None
    if not a.diagnostic and authority is None:raise RuntimeError('whole-image compiler authority output is missing')
    if authority is not None:
        target=a.work/'authority.tsv';target.write_bytes(gzip.decompress(authority.read_bytes()));authority=target
    for provider in providers:
        if authority is not None:provider['fields']=str(authority)
        else:
            directory=Path(provider['object']).parent;table=directory/'fields.tsv';q=command(a.out/('provider-fields-'+str(provider['id'])),[tools/'field-tool','--input',directory/'component-final.bc','--btf',a.source_btf or a.kernel_build/'vmlinux','--table',directory/'scalar.tsv','--report',directory/'writes.tsv','--load-table',table]);q.check_returncode();provider['fields']=str(table)
    source_btf=a.source_btf or a.kernel_build/'vmlinux';target_btf=a.kernel_build/'vmlinux'
    def align_provider(provider):
        directory=Path(provider['object']).parent;unit=directory/'component-final.bc'
        if source_btf.resolve()!=target_btf.resolve():
            linked=directory/'image.bc';q=command(a.out/('provider-image-'+str(provider['id'])),[tools/'image-link',unit,source_btf,target_btf,linked])
            if q.returncode:provider.update(status='native',stage='image-link',reason=(q.stdout+q.stderr).decode(errors='replace')[:1000]);return
            linked.replace(unit);table=directory/'target-fields.tsv';q=command(a.out/('provider-relocate-'+str(provider['id'])),[tools/'field-relocate',source_btf,target_btf,provider['fields'],table,directory/'source-types.csv','--percpu-symbols'])
            if q.returncode:provider.update(status='native',stage='field-relocate',reason=(q.stdout+q.stderr).decode(errors='replace')[:1000]);return
            provider['fields']=str(table)
        bound=directory/'bound.bc';q=command(a.out/('provider-instructions-'+str(provider['id'])),['opt-18','-load-pass-plugin='+str(Path(kit['compiler_tools'])/'kop-bindings.so'),'-passes=ebpfos-complete-koperation-bindings,verify',unit,'-o',bound],env=dict(os.environ,EBPFOS_TYPE_BTF=str(target_btf)))
        if q.returncode:provider.update(status='native',stage='instruction-bindings',reason=(q.stdout+q.stderr).decode(errors='replace')[:1000]);return
        bound.replace(unit)
    with ThreadPoolExecutor(max_workers=a.jobs)as pool:list(pool.map(align_provider,providers))
    if saved_providers is not None:providers=saved_providers
    packed(a.work/'providers.json.gz',providers);providers={r['function']:r for r in providers};source_btf=a.source_btf or a.kernel_build/'vmlinux'
    source_btf=target_btf
    prepared=saved_preparations(a.out,originals)if a.resume_preparation else []
    completed={row['id']for row in prepared}
    with ThreadPoolExecutor(max_workers=a.jobs)as pool:
        futures={pool.submit(prepare_one,row,a,tools,providers,authority,source_btf):row for row in originals if row['compiled']and row['id']not in completed}
        total=len(prepared)+len(futures)
        for future in as_completed(futures):
            row=future.result();prepared.append(row);packed(a.out/'rows'/(str(row['id'])+'.json.gz'),row)
            directory=a.work/'prepare'/str(row['id']);keep={Path(row[k])for k in ['object','fields']if k in row}
            for artifact in directory.rglob('*'):
                if not artifact.is_file()and not artifact.is_symlink():continue
                if artifact.name=='component-final.bc'or artifact.suffix in {'.json','.tsv','.o'}:
                    destination=a.out/'artifacts'/str(row['id'])/(str(artifact.relative_to(directory)).replace('/','__')+'.gz');destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(gzip.compress(artifact.read_bytes()))
                if artifact not in keep:artifact.unlink()
            if len(prepared)%100==0:print('entry preparations',len(prepared),'/',total,flush=True)
    packed(a.out/'prepared.json.gz',prepared);ready=[r for r in prepared if r['status']=='emitted'];outcomes=[]
    if ready:
        compiler=Path(kit['compiler_tools']);runtime=runtime_inputs(a.kernel_build,compiler,a.framework)
        (a.work/'runtime-inputs.json').write_text(json.dumps(runtime));q=command(a.out/'scheduler-build',['clang-18','-static','-O2',a.framework/'experiments/rt-live/scheduler_load.c','-o',a.work/'scheduler-load']);q.check_returncode()
        with ThreadPoolExecutor(max_workers=min(4,max(1,a.jobs//4)))as pool:
            futures=[pool.submit(runtime_cut,ready[i:i+64],a,f'{i//64:04d}')for i in range(0,len(ready),64)]
            for future in as_completed(futures):outcomes.extend(future.result())
    result=finish(a,originals,prepared,outcomes)
    return 0 if a.diagnostic or not result['runtime_unmeasured']else 2
if __name__=='__main__':raise SystemExit(main())
