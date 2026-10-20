#!/usr/bin/env python3
"""One paragraph plus CSV for witnessed CRC component-call prices."""
import argparse,csv,gzip,importlib.util,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(path):
 with gzip.open(path,'rt')as stream:return list(csv.DictReader(stream))
def report(raw,destination=None):
 destination=Path(destination)if destination else HERE;state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()));plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));rows=[];groups={};requests=checks=0
 if(raw/'prior-attempts.json.gz').exists():
  for prior in json.loads(gzip.decompress((raw/'prior-attempts.json.gz').read_bytes())):
   rows.append(dict(kind='prior_attempt',source=prior['raw'],KVM_boots=prior['KVM_boots'],message=' '.join(prior.get('error','').split())))
   spec=importlib.util.spec_from_file_location('crc_prior_call_failures',HERE.parent/'git-crc-agent-20261020/report.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
   for boot in ['qualify-1024','qualify-64','native-1','compiled-1','native-2','compiled-2']:
    folder=Path(prior['raw'])/boot
    if(folder/'control.rc.gz').exists()and gzip.decompress((folder/'control.rc.gz').read_bytes()).strip()!=b'0':
     for r in mod.diagnostics(folder,boot):rows.append(dict(r,kind='prior_'+r['kind']))
 for boot in ['qualify-1024','qualify-64','native-1','compiled-1','native-2','compiled-2']:
  folder=raw/boot
  if not(folder/'control.rc.gz').exists():continue
  rc=gzip.decompress((folder/'control.rc.gz').read_bytes()).strip().decode();identity=json.loads(gzip.decompress((raw/(boot+'-command.json.gz')).read_bytes()));rows.append(dict(kind='boot',boot=boot,result=rc,image_sha256=identity['image_sha256'],source=str(folder.relative_to(ROOT))))
  if rc!='0':
   spec=importlib.util.spec_from_file_location('crc_call_failures',HERE.parent/'git-crc-agent-20261020/report.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);rows.extend(mod.diagnostics(folder,boot))
  boundary=table(folder/'checks.csv.gz')if(folder/'checks.csv.gz').exists()else[]
  if any(r['crc']!=r['expected']or r['calls']!='1'for r in boundary):raise ValueError('CRC boundary mismatch')
  checks+=len(boundary)
  if(folder/'programs.csv.gz').exists():
   for r in table(folder/'programs.csv.gz'):rows.append(dict(kind='program_size',boot=boot,**r))
  if(folder/'cases.csv.gz').exists():
   actual=table(folder/'cases.csv.gz');groups[boot]=actual;requests+=sum(int(r['replays'])for r in actual)
   for r in actual:
    count=int(r['count']);version={'base':1,'unchanged':2,'proposal':3}[r['phase']]
    if int(r['calls'])!=count or int(r['sum'])!=count*version or int(r['last'])!=(int(r['length'])if count else 0):raise ValueError('Wrong call count, output or component version')
  if rc=='0'and not boot.startswith('qualify')and table(folder/'clock.csv.gz')!=[dict(start='hpet',end='hpet')]:raise ValueError('clocksource differs')
 if state['complete']:
  maximum=state['maximum'];quarter=maximum//4;counts={0,maximum//16,quarter,maximum}
  for repeat in [1,2]:
   native=groups['native-'+str(repeat)];compiled=groups['compiled-'+str(repeat)]
   if len(native)!=1280 or len(compiled)!=1920:raise ValueError('Missing timing groups')
   native_index={(r['phase'],int(r['block']),int(r['length']),int(r['count'])):r for r in native}
   if len(native_index)!=len(native):raise ValueError('Duplicate native timing group')
   compiled_index={(r['phase'],int(r['block']),int(r['length']),int(r['count'])):r for r in compiled}
   if len(compiled_index)!=len(compiled):raise ValueError('Duplicate compiled timing group')
   for r in compiled:
    p='proposal'if r['phase']=='proposal'else'base';n=native_index[p,int(r['block']),int(r['length']),int(r['count'])]
    if any(r[k]!=n[k]for k in ['seed','crc','calls','last']):raise ValueError('Native/compiled differential differs')
   for length in plan['lengths']:
    for phase in ['base','unchanged','proposal']:
     native_phase='proposal'if phase=='proposal'else'base';windows={}
     for mode,index,p in [('native',native_index,native_phase),('compiled',compiled_index,phase)]:
      for count in sorted(counts):
       a=[index[p,block,length,count]for block in range(32)];v=[int(r['inner_ns'])for r in a];rows.append(dict(kind='window_price',copy=repeat,phase=phase,mode=mode,length=length,count=count,samples=32,median_ns=statistics.median(v),q25_ns=statistics.quantiles(v,n=4)[0],q75_ns=statistics.quantiles(v,n=4)[2],outer_job_median_ns=statistics.median(int(r['job_ns'])for r in a),replays=8))
      windows[mode]=[(int(index[p,block,length,maximum]['inner_ns'])-int(index[p,block,length,quarter]['inner_ns']))/(maximum-quarter)for block in range(32)]
     n=statistics.median(windows['native']);c=statistics.median(windows['compiled']);rows.append(dict(kind='call_price',copy=repeat,phase=phase,length=length,batch=maximum-quarter,samples=32,native_ns_per_call=n,compiled_ns_per_call=c,ratio=c/n if n>0 else '',native_q25=statistics.quantiles(windows['native'],n=4)[0],native_q75=statistics.quantiles(windows['native'],n=4)[2],compiled_q25=statistics.quantiles(windows['compiled'],n=4)[0],compiled_q75=statistics.quantiles(windows['compiled'],n=4)[2],scope='CRC component export, owner reads/writes, caller loop and sum; input preparation/test API excluded from inner timing; loaded-copy and host effects unisolated'))
    for phase in ['unchanged','proposal']:
     difference=[]
     for block in range(32):
      def window(p):return (int(compiled_index[p,block,length,maximum]['inner_ns'])-int(compiled_index[p,block,length,quarter]['inner_ns']))/(maximum-quarter)
      difference.append(window(phase)-window('base'))
     rows.append(dict(kind='paired_copy_difference',copy=repeat,phase=phase,length=length,compiled_ns_per_call=statistics.median(difference),compiled_q25=statistics.quantiles(difference,n=4)[0],compiled_q75=statistics.quantiles(difference,n=4)[2],scope='treatment minus original marginal component-call price; loaded copies differ, not isolated replacement cost'))
 readback=raw/'call-readback.json.gz'
 if readback.exists():
  for record in json.loads(gzip.decompress(readback.read_bytes())):rows.append(dict(kind='call_readback',**{k:json.dumps(v)if isinstance(v,list)else v for k,v in record.items()}))
 for metric,value in [('complete',int(state['complete'])),('KVM_boots',state['KVM_boots']),('timed_requests',requests),('checked_boundaries',checks),('selected_maximum',state['maximum']),('ordinary_U279_priced',17),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:rows.append(dict(kind='count',metric=metric,value=value))
 if(raw/'context.json.gz').exists():
  c=json.loads(gzip.decompress((raw/'context.json.gz').read_bytes()))
  for metric,value in [('body_compiler_source_key',c['compiler_identity']['source_key']),('caller_compiler_source_key',c['caller_compiler_identity']['source_key']),('scope',c['cost_scope'])]:rows.append(dict(kind='protocol',metric=metric,value=value))
 if(raw/'body-byte-readback.json.gz').exists():
  for metric,value in json.loads(gzip.decompress((raw/'body-byte-readback.json.gz').read_bytes())).items():rows.append(dict(kind='body_readback',metric=metric,value=value))
 if state.get('error'):rows.append(dict(kind='stopped',message=state['error']))
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 prices=[r for r in rows if r['kind']=='call_price'and r['phase']=='base'];summary=[]
 for length in [0,64,8192]:
  p=[r for r in prices if r['length']==length]
  if p:summary.append(f'{length}B: {min(r["compiled_ns_per_call"]for r in p):.1f}–{max(r["compiled_ns_per_call"]for r in p):.1f}ns compiled / {min(r["native_ns_per_call"]for r in p):.1f}–{max(r["native_ns_per_call"]for r in p):.1f}ns native')
 outcome='; '.join(summary)if state['complete']else 'No completed call-price claim: '+state.get('error','run incomplete').split(':',1)[0].splitlines()[0]
 retained='Stock-JIT/native-object readback records retained calls.'if readback.exists()else'Stock-JIT call readback remains incomplete.'
 earlier=' Earlier attempts: '+', '.join('`'+r['source'].replace(str(ROOT)+'/','')+'/`'for r in rows if r['kind']=='prior_attempt')+'.'if any(r['kind']=='prior_attempt'for r in rows)else''
 text=f'Witnessed CRC component calls ({outcome}). {state["KVM_boots"]} KVM boots check {requests:,} timed requests and {checks} CRC boundaries against original native source. Paired {state["maximum"] or "pending"}-minus-quarter windows include wrapper, CRC/counter writes, loop and return accumulation; initialization/test-API transfer stay outside the inner clock. The plan uses separate original/unchanged/proposal copies and both native algorithms, reversing order across two copies. {retained} Shared-host/copy effects remain unisolated; this is neither isolated binding cost nor whole-kernel overhead. Frozen U279 prices remain 17. Generic extensions/cap2048 versus upstream256 remain, budgets unchanged.{earlier} [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
