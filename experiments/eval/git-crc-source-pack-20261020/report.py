#!/usr/bin/env python3
"""Extract held-out application outcomes with unchanged native controls."""
import argparse,csv,gzip,io,json,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(p):
 with gzip.open(p,'rt')as f:return list(csv.DictReader(f))
def report(raw,report_dir=None):
 dest=Path(report_dir)if report_dir else HERE;plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()));rows=[];checked=boundaries=0;summaries=[]
 for case in plan['cases']:
  fixture=json.loads(gzip.decompress((raw/('fixture-'+case+'.json.gz')).read_bytes()))if(raw/('fixture-'+case+'.json.gz')).exists()else{}
  rows.append(dict(kind='fixture',case=case,**fixture));prices={}
  for label in ['pilot-'+case+'-native','pilot-'+case+'-compiled',case+'-native-1',case+'-compiled-1',case+'-native-2',case+'-compiled-2']:
   folder=raw/label
   if not(folder/'control.rc.gz').exists():continue
   rc=int(gzip.decompress((folder/'control.rc.gz').read_bytes()));jobs=table(folder/'jobs.csv.gz')if(folder/'jobs.csv.gz').exists()else[];checks=table(folder/'checks.csv.gz')if(folder/'checks.csv.gz').exists()else[]
   if any(r['index_match']!='1'or r['hash']!=fixture['expected_hash']or int(r['index_bytes'])!=fixture['index_bytes']for r in jobs):raise ValueError('Git output mismatch')
   if any(r['expected']!=r['result']for r in checks):raise ValueError('CRC boundary mismatch')
   checked+=len(jobs);boundaries+=len(checks);compiled='compiled'in label;pilot=label.startswith('pilot');copy=1 if pilot else int(label[-1]);rows.append(dict(kind='boot',case=case,mode='compiled'if compiled else'native',copy=copy,pilot=pilot,result=rc,source=str(folder.relative_to(ROOT))))
   for phase in ['base','unchanged','proposal']if compiled else['base','builtin']:
    for stage in ['calibration','future']:
     subset=[r for r in jobs if r['phase']==phase and (int(r['block'])>=20000)==(stage=='future')]
     if not subset:continue
     if phase!='builtin'and any(int(r[k])<=0 for r in subset for k in ['calls','bytes','commands']):raise ValueError('CRC arm did not execute')
     if any(r['compiled']!=str(int(compiled))or int(r['version'])!=({'base':1,'unchanged':2,'proposal':3}.get(phase,1))for r in subset):raise ValueError('wrong CRC treatment')
     values=[int(r['job_ns'])for r in subset];median=statistics.median(values);prices[copy,compiled,phase,stage]=median
     rows.append(dict(kind='job_price',case=case,copy=copy,pilot=pilot,compiled=compiled,phase=phase,stage=stage,jobs=len(values),median_ns=median,q25_ns=statistics.quantiles(values,n=4,method='inclusive')[0]if len(values)>1 else median,q75_ns=statistics.quantiles(values,n=4,method='inclusive')[2]if len(values)>1 else median,CRC_calls_min=min(int(r['calls'])for r in subset),CRC_calls_max=max(int(r['calls'])for r in subset),CRC_bytes_min=min(int(r['bytes'])for r in subset),CRC_bytes_max=max(int(r['bytes'])for r in subset),commands_min=min(int(r['commands'])for r in subset),commands_max=max(int(r['commands'])for r in subset)))
   if not pilot and compiled and rc==0:
    d=table(folder/'decision.csv.gz')[0];cal={phase:{int(r['block']):int(r['job_ns'])for r in jobs if r['phase']==phase and int(r['block'])<20000}for phase in ['base','unchanged','proposal']}
    if any(set(v)!=set(range(32))for v in cal.values()):raise ValueError('incomplete decision population')
    upper=lambda values:sorted(values)[len(values)//2];base=upper(list(cal['base'].values()));unchanged=upper(list(cal['unchanged'].values()));proposal=upper(list(cal['proposal'].values()));gain=100*(1-proposal/base);ugain=100*(1-proposal/unchanged);wins=sum(cal['proposal'][i]*100<=cal['base'][i]*95 for i in range(32));uwins=sum(cal['proposal'][i]*100<=cal['unchanged'][i]*95 for i in range(32));credit=max(0,min(base,unchanged)-proposal)*4096;fee=int(d['fee_ns']);keep=int(gain>=5 and ugain>=5 and wins>=24 and uwins>=24 and credit>=fee)
    if int(d['keep'])!=keep or int(d['original_wins'])!=wins or int(d['unchanged_wins'])!=uwins or int(d['future_jobs'])!=4096 or int(d['blocks'])!=32:raise ValueError('decision rule differs')
    selected='proposal'if keep else'base';future=[r for r in jobs if int(r['block'])>=20000]
    if len(future)!=4096 or any(r['phase']!=selected for r in future):raise ValueError('future does not use selected component')
    saving=max(0,min(base,unchanged)-proposal);r=dict(kind='decision',case=case,copy=copy,keep=keep,benefit_rule_pass=int(gain>=5 and ugain>=5 and wins>=24 and uwins>=24),cost_covered=int(credit>=fee),break_even_jobs=(int((fee+saving-1)//saving)if saving>0 else''),gain_percent=gain,unchanged_gain_percent=ugain,original_decision_median_ns=base,unchanged_decision_median_ns=unchanged,proposal_decision_median_ns=proposal,original_wins=wins,unchanged_wins=uwins,projected_credit_ns=credit,fee_ns=fee,accounted_net_upper_bound_ns=(credit if keep else 0)-fee,future_ratio_native_source=statistics.median(int(r['job_ns'])for r in future)/prices[copy,False,'base','future'],future_ratio_native_zlib=statistics.median(int(r['job_ns'])for r in future)/prices[copy,False,'builtin','future']);rows.append(r);summaries.append(r)
   if state['complete']:
    expected=(6 if compiled else 4)if pilot else(4192 if compiled else 8256)
    if rc!=0 or len(jobs)!=expected or len(checks)!=(120 if compiled else 0):raise ValueError('incomplete KVM job population')
 context=json.loads(gzip.decompress((raw/'source-context.json.gz').read_bytes()));rows.append(dict(kind='compiler',metric='source_key',value=context['compiler_identity']['source_key'],scope='reused qualified components; no recompilation'))
 commands=[json.loads(gzip.decompress(p.read_bytes()))for p in raw.glob('*-command.json.gz')];images=sorted({r['image_sha256']for r in commands if 'image_sha256'in r});rows.extend(dict(kind='image',metric='actual_guest_image_sha256',value=v)for v in images)
 for r in json.loads(gzip.decompress((raw/'source-files.json.gz').read_bytes()))if(raw/'source-files.json.gz').exists()else[]:rows.append(dict(r,kind='source_excerpt',revision=plan['source_revision']))
 for metric in ['source_run','source_revision','objects','bytes_per_object','blocks','copies','future_jobs','minimum_gain_percent','minimum_wins','authoring_start_ns','orders','cost_scope']:
  rows.append(dict(kind='protocol',metric=metric,value=plan[metric]))
 for metric,value in [('KVM_boots',state['KVM_boots']),('complete',state['complete']),('checked_Git_jobs',checked),('checked_CRC_boundaries',boundaries),('keeps',sum(r['keep']for r in summaries)),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:rows.append(dict(kind='count',metric=metric,value=value))
 if state.get('error'):rows.append(dict(kind='stopped',message=state['error']))
 fields=list(dict.fromkeys(k for r in rows for k in r));s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=s.getvalue().encode();assert len(data)<=1_000_000
 outcomes=[]
 for case in plan['cases']:
  group=[r for r in summaries if r['case']==case]
  if group:outcomes.append(f'{case}: gain {min(r["gain_percent"]for r in group):.2f}–{max(r["gain_percent"]for r in group):.2f}%, passes performance rule {sum(r["benefit_rule_pass"]for r in group)}/{len(group)}, keeps {sum(r["keep"]for r in group)}/{len(group)}; selected futures {min(r["future_ratio_native_source"]for r in group):.3f}–{max(r["future_ratio_native_source"]for r in group):.3f}x native-source / {min(r["future_ratio_native_zlib"]for r in group):.3f}–{max(r["future_ratio_native_zlib"]for r in group):.3f}x native-zlib')
 text=('Held-out 2MiB Git CRC validation; '+'; '.join(outcomes)+'. 'if outcomes else'No completed held-out benefit: '+state.get('error','incomplete')+'. ')+f'{state["KVM_boots"]} KVM boots check {checked:,} pack hashes/full index files and {boundaries} CRC boundaries. Source excerpts and equal-byte uniform control were selected before timing; proposal,binaries,4096-job horizon and5%/24-of32 two-control rule stay fixed. Original authoring prefix remains charged; exclusions and incomplete cost scope stay in CSV. Whole jobs include startup,I/O and public-zlib adapter/test-API transfers; shared-host effects remain. Generic extensions/cap2048 versus upstream256,limits unchanged. [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n'
 dest.mkdir(parents=True,exist_ok=True);(dest/'analysis.md').write_text(text);(dest/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
