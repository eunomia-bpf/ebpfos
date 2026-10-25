#!/usr/bin/env python3
"""Emit independent functions from retained WK verdicts; failures stay native."""
import argparse,csv,gzip,hashlib,io,json,os,re,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.link.source_completion import native_text_tool, toolkit_tool

def completed_preparations(pending,work,discard=False):
 # Multiple implementations may have the same native function name.
 # A completed job owns its manifest ID, not another version's directory.
 for future in as_completed(pending):
  result=future.result()
  if discard:
   keep={'component.o','component-final.bc','fields.tsv','entry-sites.json','native-abi.json',
         'native.def','manifest.json.gz','source-types.csv','original-fields.tsv','source-fields.tsv'}
   for artifact in (work/pending[future]).rglob('*'):
    if (artifact.is_file()or artifact.is_symlink())and artifact.name not in keep and not artifact.name.startswith(('register-report-','abi-selection-')):
     artifact.unlink()
  yield result

def preflight_component(directory, source=None, executables=()):
 # A missing Python dependency is one broken toolchain, not a source/body
 # refusal for every member of the class. Run the common entry before jobs.
 source=Path(source)if source else Path(__file__).with_name('component.py')
 argv=[sys.executable,str(source),'--help']
 result=subprocess.run(argv,capture_output=True)
 receipt=directory/'component-preflight.log.gz'
 missing=[str(path)for path in executables if path and not(Path(path).is_file()and os.access(path,os.X_OK))]
 receipt.write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=result.returncode,missing_executables=missing)).encode()+b'\n'+result.stdout+result.stderr))
 if result.returncode:raise RuntimeError('component toolchain unavailable; see '+str(receipt))
 if missing:raise RuntimeError('component executable unavailable: '+', '.join(missing)+'; see '+str(receipt))

def refusal_details(directory, name, build=None):
 # A failed nested compiler used to collapse every structured ABI refusal
 # into "emit: 1". Retain the compiler's actual root/dependency diagnosis;
 # this reader changes neither selection nor the refusal decision.
 selection=directory/'component/closure-selection.json.gz'
 detail=None
 if selection.is_file():
  report=json.loads(gzip.decompress(selection.read_bytes()))
  rows=[row for row in report.get('refused',[])if row.get('function')==name]
  if rows:detail=dict(source='closure-selection',refused=rows)
 # component.py retains register reports beside its build products, while
 # closure-selection is packed in the result directory. Read both actual
 # locations; otherwise needs_register_abi_lowering hides the earlier reason.
 reports=sorted(((build or directory)/'component').glob('register-report-*.json'))
 for report in reversed(reports):
  rows=[row for row in json.loads(report.read_text())if row.get('function')==name]
  if rows and rows[0].get('status')not in ['already_registers','registers_restored']:
   if detail:detail['register_refusals']=rows
   else:detail=dict(source='register-report',refused=rows)
   break
 for report in reversed(sorted(((build or directory)/'component').glob('abi-selection-*.json'))):
  rows=[row for row in json.loads(report.read_text()).get('functions',[])
        if row.get('function')==name and row.get('status')!='compatible']
  if rows:
   if detail:detail['abi_refusals']=rows
   else:detail=dict(source='abi-selection',refused=rows)
   break
 return detail

def primary_refusal_reason(detail):
 # Keep the earliest specific root ABI refusal ahead of its later generic
 # closure consequence. Dependency-only failures remain attributed to the
 # closure; do not substitute a helper's prototype for the requested root.
 groups=[detail.get('register_refusals',[]),detail.get('abi_refusals',[]),detail.get('refused',[])]
 for rows in groups:
  reasons=sorted({row['status']for row in rows if row.get('status')})
  if reasons:return 'emit: '+'; '.join(reasons)
 return None

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['manifest','units','source-btf','image','native-set','source-authority','tools','native-pass','storage-pass','work','out']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--register-entry',type=Path);p.add_argument('--module',default='kernel/sched');p.add_argument('--jobs',type=int,default=2);p.add_argument('--limit',type=int)
 p.add_argument('--provider-manifest',type=Path)
 p.add_argument('--private-providers',action='store_true',help='link imported functions as private component members while retaining shared data')
 p.add_argument('--native-inline-ir',type=Path,help='retained native inline definitions consumed by the ordinary native boundary pass')
 p.add_argument('--native-registry',type=Path,help='full matching-image registrations for source-aware ABI choices')
 p.add_argument('--koperation-pass',type=Path,help='bind compiler-added instructions against the execution image')
 p.add_argument('--null-pass',type=Path)
 p.add_argument('--global-bounds-pass',type=Path)
 p.add_argument('--percpu-bounds-pass',type=Path)
 p.add_argument('--compiled-imports',type=Path)
 p.add_argument('--component-linker',type=Path,help='standard complete-unit linker for checked source arguments and memory')
 p.add_argument('--body-only',action='store_true',help='emit compiled providers without claiming native-entry eligibility or verification')
 p.add_argument('--discard-intermediates',action='store_true',help='keep final object/authority/IR and entry diagnostics after each completed preparation')
 a=p.parse_args();w=a.work.resolve();o=a.out.resolve();w.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
 if not a.koperation_pass:
  candidate=a.native_pass.with_name('kop-bindings.so')
  if candidate.is_file():a.koperation_pass=candidate
 preflight_component(o,executables=[a.register_entry])
 providers=set()
 if a.provider_manifest:
  payload=a.provider_manifest.read_bytes()
  providers={r['function']for r in json.loads(gzip.decompress(payload)if a.provider_manifest.suffix=='.gz'else payload)
             if r.get('status')in ('emitted','compiled')}
 (w/'functions.complete').unlink(missing_ok=True)
 initial=w/'functions.json.tmp';initial.write_text('[]');initial.replace(w/'functions.json')
 text_tool=native_text_tool(a.tools,w,o)
 rows=json.loads(gzip.decompress(a.manifest.read_bytes()));rows=[r for r in rows if r['status']=='retained'];rows=rows[:a.limit]if a.limit else rows
 source_list=a.native_set.read_text().splitlines();env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve()))
 env.pop('EBPFOS_NATIVE_REGISTRY',None)
 if a.native_registry:env['EBPFOS_NATIVE_REGISTRY']=str(a.native_registry.resolve())
 if a.native_inline_ir:env['EBPFOS_NATIVE_INLINE_IR']=str(a.native_inline_ir.resolve())
 def run(d,label,args,env=env):
  if label=='emit'and a.null_pass:args=[*args,'--null-pass',a.null_pass]
  if label=='emit'and a.global_bounds_pass:args=[*args,'--global-bounds-pass',a.global_bounds_pass]
  if label=='emit'and a.percpu_bounds_pass:args=[*args,'--percpu-bounds-pass',a.percpu_bounds_pass]
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env)
  (d/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
  if r.returncode:raise RuntimeError(label+': '+str(r.returncode))
  return r.stdout
 data=a.source_authority.read_bytes();text=gzip.decompress(data).decode()if a.source_authority.suffix=='.gz'else data.decode()
 authority={}
 for row in csv.DictReader(io.StringIO(text),delimiter='\t'):authority.setdefault(row['function'],[]).append(row)
 def prepare(row):
  d=o/str(row['id']);d.mkdir(exist_ok=True);b=w/str(row['id']);b.mkdir(exist_ok=True);name=row['function'];stage='source'
  identity={key:row[key]for key in ['id','version']if key in row}
  try:
   source=a.units/(str(row['id'])+'.bc')
   if hashlib.sha256(source.read_bytes()).hexdigest()!=row['ir_sha256']:
    raise ValueError('retained source differs from manifest: '+name)
   # A stale or incompatible field in an unrelated original must not gate
   # this original. Filter existing owning rows only; infer no permissions.
   stage='source-fields';own_authority=authority.get(name,[])
   if row.get('source_authority'):
    table=Path(row['source_authority']);data=table.read_bytes()
    own_authority=[r for r in csv.DictReader(io.StringIO(gzip.decompress(data).decode()if table.suffix=='.gz'else data.decode()),delimiter='\t')if r['function']in {name,*row.get('component_imports',[])}]
   source_btf=Path(row.get('source_btf',str(a.source_btf)))
   with(b/'original-fields.tsv').open('w')as f:
    writer=csv.DictWriter(f,fieldnames=['function','btf_id','offset','size'],delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(own_authority)
   run(d,stage,[toolkit_tool(a.tools,'field-relocate','field-relocate-allocated'),source_btf,a.image,b/'original-fields.tsv',b/'source-fields.tsv',b/'source-types.csv','--percpu-symbols'])
   stage='image-link';run(d,stage,[toolkit_tool(a.tools,'image-link','image-link-allocated'),source,source_btf,a.image,b/'image.bc'])
   if a.koperation_pass:
    # Rebased source calls retain their checked instruction identities. Later
    # guards may also need an instruction absent from that source image.
    # The existing C++ binder checks actual target symbols and prototypes.
    stage='image-instruction-bindings';run(d,stage,['opt-18',
        '-load-pass-plugin='+str(a.koperation_pass.resolve()),
        '-passes=ebpfos-complete-koperation-bindings,verify',b/'image.bc','-o',b/'image-bound.bc'])
    (b/'image-bound.bc').replace(b/'image.bc')
   stage='native-text-variants';run(d,stage,[text_tool,b/'image.bc',a.image,name,d/'native-text-variants.json'])
   # Only this original is compiled in this unit. All other registered calls
   # use the normal checked native boundary, whose real entries can be linked
   # independently in a later wave. No function-specific adapters are made.
   declared=[]
   symbols=set(run(d,'undefined',['llvm-nm-18','--undefined-only',b/'image.bc']).decode().split())
   wanted=set(symbols)
   for line in source_list:
    m=re.fullmatch(r'\s*NATIVE_ALIAS\((.*)\)\s*',line)
    if m:
     alias=[x.strip().strip(chr(34))for x in m[1].split(',')]
     if alias[0]in symbols:wanted.add(alias[1])
   for line in source_list:
    m=re.fullmatch(r'\s*(NATIVE_\w+)\((.*)\)\s*',line)
    args=[x.strip().strip('"')for x in m[2].split(',')]if m else []
    if m and ((m[1]in ['NATIVE_FUNCTION','NATIVE_INLINE_FUNCTION','NATIVE_STATIC_CALL','NATIVE_ALIAS']and ({name}|providers).intersection(args[:2]))or(m[1]in ['NATIVE_ARG','NATIVE_POINTEE_TAG','NATIVE_ENUM_MAX','NATIVE_COUNT_MAX','NATIVE_PROTOTYPE']and args[0]in ({name}|providers))):continue
    if m and m[1]in ['NATIVE_FUNCTION','NATIVE_INLINE_FUNCTION','NATIVE_STATIC_CALL']and not(wanted.intersection(args[:2])):continue
    if m and m[1]=='NATIVE_ALIAS'and args[0]not in symbols:continue
    if m and m[1]in ['NATIVE_ARG','NATIVE_POINTEE_TAG','NATIVE_ENUM_MAX','NATIVE_COUNT_MAX','NATIVE_PROTOTYPE']and args[0]not in wanted:continue
    declared.append(line)
   (b/'native.def').write_text('\n'.join(declared)+'\n')
   # Entry offers are already compiled units. Keep strict native imports,
   # without reconstructing source-x86 inline frames after their lowering.
   stage='native-boundary';run(d,stage,['opt-18','-load-pass-plugin='+str(a.native_pass),'-passes=ebpfos-native-reconcile,globaldce,verify',b/'image.bc','-o',b/'unit.bc'],dict(env,EBPFOS_NATIVE_SET=str(b/'native.def')))
   item=dict(row,ir_sha256=hashlib.sha256((b/'unit.bc').read_bytes()).hexdigest());(b/'manifest.json.gz').write_bytes(gzip.compress(json.dumps([item]).encode()));(b/(str(row['id'])+'.bc')).symlink_to(b/'unit.bc')
   stage='emit';run(d,stage,['python3',Path(__file__).with_name('component.py'),'--manifest',b/'manifest.json.gz','--units',b,'--storage-pass',a.storage_pass,'--publication-pass',toolkit_tool(a.tools,'publication.so','publication-current.so'),'--audit-tool',toolkit_tool(a.tools,'library-audit','library-audit-dispatch'),'--source-authority',b/'source-fields.tsv','--btf',a.image,'--driver',toolkit_tool(a.tools,'driver','component-driver-current'),'--elf-plugin',a.tools/'prepare.so','--field-tool',toolkit_tool(a.tools,'field-tool','field-tool-published'),'--c-export',a.tools/'export-abi',*(['--register-entry',a.register_entry]if a.register_entry else[]),*(['--component-linker',a.component_linker]if a.component_linker else[]),*(['--provider-manifest',a.provider_manifest]if a.provider_manifest else[]),*(['--private-providers']if a.private_providers else[]),*(['--compiled-imports',a.compiled_imports]if a.compiled_imports else[]),*(['--body-only']if a.body_only else[]),'--entry-abi',a.tools/'entry-abi','--entry-sites',toolkit_tool(a.tools,'entry-points','entry-points-emitted'),'--largest-closed','--live-entries-only','--work',b/'component','--out',d/'component'])
   if a.body_only:
    return dict(identity,function=name,module=row.get('module',a.module),status='compiled',object=str(b/'component/component.o'),fields=str(b/'component/fields.tsv'))
   sites=json.loads((b/'component/entry-sites.json').read_bytes());site=next((x for x in sites['entries']if x['function']==name),None)
   if site is None:
    refusal=next((x['status']for x in sites.get('refused',[])if x['function']==name),'no native entry emitted')
    raise RuntimeError('native-entry: '+refusal)
   if site['status']!='prepared':raise RuntimeError('native-entry: '+site['status'])
   return dict(identity,function=name,module=row.get('module',a.module),status='emitted',object=str(b/'component/component.o'),fields=str(b/'component/fields.tsv'),site=site)
  except Exception as e:
   result=dict(identity,function=name,module=row.get('module',a.module),status='native',stage=stage,reason=str(e))
   if stage=='native-text-variants'and(d/'native-text-variants.json').is_file():
    result['diagnostic']=json.loads((d/'native-text-variants.json').read_text())
   if stage=='emit':
    try:
     detail=refusal_details(d,name,b)
     if detail:
      result['diagnostic']=detail
      result['reason']=primary_refusal_reason(detail)or result['reason']
    except (OSError,ValueError,TypeError,KeyError) as diagnostic:
     result['diagnostic_error']=str(diagnostic)
   return result
 results=[]
 with ThreadPoolExecutor(max_workers=a.jobs)as pool:
  pending={pool.submit(prepare,row):str(row['id'])for row in rows}
  for result in completed_preparations(pending,w,a.discard_intermediates):
   results.append(result)
   # Publish an atomic snapshot as each independent unit finishes. A switch
   # can consume the ready prefix while other units continue compiling.
   temporary=w/'functions.json.tmp';temporary.write_text(json.dumps(results));temporary.replace(w/'functions.json')
 (o/'functions.json.gz').write_bytes(gzip.compress(json.dumps(results).encode()));final=w/'functions.json.tmp';final.write_text(json.dumps(results));final.replace(w/'functions.json');(w/'functions.complete').write_text(str(len(results))+'\n');print(json.dumps(dict(requested=len(rows),emitted=sum(x['status']=='emitted'for x in results),compiled=sum(x['status']=='compiled'for x in results),native=sum(x['status']=='native'for x in results))),flush=True)
if __name__=='__main__':main()
