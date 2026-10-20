#!/usr/bin/env python3
"""One paragraph and CSV from actual Git/CRC KVM results; refusals stay visible."""
import argparse,csv,gzip,io,json,statistics,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def table(p):
 with gzip.open(p,'rt')as stream:return list(csv.DictReader(stream))
def diagnostics(path,boot):
 sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verifier_diagnostics import verifier_failure,classify
 result=[]
 for log in sorted(path.glob('*verifier.log.gz')):
  text=gzip.decompress(log.read_bytes()).decode(errors='replace')
  if not text.strip():continue
  message,instruction=verifier_failure(text);kind=classify(message)
  # A failed controller can follow several successfully loaded objects. A
  # success summary is not a verifier rejection of those earlier objects.
  if kind.startswith('no_diagnostic'):continue
  result.append(dict(kind='verifier_failure',boot=boot,source=str(log.relative_to(ROOT)),message=message,error_class=kind,instruction=instruction))
 stderr=path/'stderr.gz'
 if stderr.exists():
  text=gzip.decompress(stderr.read_bytes()).decode(errors='replace')
  if 'BTF loading error:'in text:
   message=next((line.strip()for line in text.splitlines()if 'Invalid type_id'in line),'BTF loading error (complete loader log retained)')
   result.append(dict(kind='loader_failure',boot=boot,source=str(stderr.relative_to(ROOT)),message=message,error_class='BTF_type_metadata'))
 return result
def report(raw,report_dir=None):
 destination=Path(report_dir)if report_dir else HERE;plan=json.loads(gzip.decompress((raw/'plan.json.gz').read_bytes()));state=json.loads(gzip.decompress((raw/'state.json.gz').read_bytes()));rows=[];total_jobs=total_checks=0;boot_jobs={};keeps=0;benefits=[];ratios=[]
 previous=[]
 if(raw/'prior-attempts.json.gz').exists():
  previous=json.loads(gzip.decompress((raw/'prior-attempts.json.gz').read_bytes()))
  for p in previous:
   rows.append(dict(kind='prior_attempt',source=p['raw'],KVM_boots=p['KVM_boots'],message=' '.join(p.get('error','').split())))
   for boot in ['pilot-native','pilot-compiled','native-1','compiled-1','native-2','compiled-2']:
    for r in diagnostics(Path(p['raw'])/boot,boot):rows.append(dict(r,kind='prior_'+r['kind']))
 for boot in ['pilot-native','pilot-compiled','native-1','compiled-1','native-2','compiled-2']:
  path=raw/boot
  if not(path/'control.rc.gz').exists():continue
  rc=gzip.decompress((path/'control.rc.gz').read_bytes()).strip().decode();rows.append(dict(kind='boot',boot=boot,result=rc));jobs=table(path/'jobs.csv.gz')if(path/'jobs.csv.gz').exists()else[];boot_jobs[boot]=jobs
  for r in jobs:
   if r['index_match']!='1' or len(r['hash'])!=40:raise ValueError('Git output was not checked')
   if r['phase']!='builtin'and any(int(r[k])<=0 for k in ['calls','bytes','commands']):raise ValueError('CRC adapter did not execute')
  total_jobs+=len(jobs)
  checks=table(path/'checks.csv.gz')if(path/'checks.csv.gz').exists()else[]
  if any(r['expected']!=r['result']for r in checks):raise ValueError('CRC boundary differs')
  total_checks+=len(checks)
  if rc!='0':rows.extend(diagnostics(path,boot))
  if not boot.startswith('pilot'):
   for phase in sorted({r['phase']for r in jobs}):
    for population,predicate in [('calibration',lambda r:int(r['block'])<20000),('future',lambda r:int(r['block'])>=20000)]:
     subset=[r for r in jobs if r['phase']==phase and predicate(r)]
     if not subset:continue
     values=[int(r['job_ns'])for r in subset];rows.append(dict(kind='job_price',boot=boot,phase=phase,population=population,jobs=len(subset),median_ns=statistics.median(values),q25_ns=statistics.quantiles(values,n=4)[0]if len(values)>1 else values[0],q75_ns=statistics.quantiles(values,n=4)[2]if len(values)>1 else values[0]))
     if population=='future':
      for offset in range(0,len(subset),16):
       window=subset[offset:offset+16];rows.append(dict(kind='future_window',boot=boot,phase=phase,start_block=window[0]['block'],jobs=len(window),total_ns=sum(int(r['job_ns'])for r in window),median_ns=statistics.median(int(r['job_ns'])for r in window)))
 if state['complete']:
  for repeat in [1,2]:
   native=boot_jobs['native-'+str(repeat)];compiled=boot_jobs['compiled-'+str(repeat)];cal={phase:{int(r['block']):int(r['job_ns'])for r in compiled if r['phase']==phase and int(r['block'])<20000}for phase in ['base','unchanged','proposal']}
   if any(len(v)!=32 for v in cal.values()):raise ValueError('missing calibration jobs')
   upper=lambda v:sorted(v)[len(v)//2];a,b,c=[upper(list(cal[p].values()))for p in ['base','unchanged','proposal']];wins=[sum(cal['proposal'][i]*100<=cal[p][i]*95 for i in range(32))for p in ['base','unchanged']]
   d=table(raw/f'compiled-{repeat}/decision.csv.gz')[0];fee=int(d['fee_ns']);credit=max(0,min(a,b)-c)*4096;keep=c*100<=a*95 and c*100<=b*95 and min(wins)>=24 and credit>=fee
   if keep!=(d['keep']=='1')or wins!=[int(d['original_wins']),int(d['unchanged_wins'])]:raise ValueError('fixed decision disagrees')
   keeps+=keep;gain=100*(1-c/a);benefits.append(gain)
   future=[r for r in compiled if int(r['block'])>=20000]
   if len(future)!=4096 or any(r['phase']!=('proposal'if keep else'base')for r in future):raise ValueError('wrong future selection')
   native_future={p:[int(r['job_ns'])for r in native if r['phase']==p and int(r['block'])>=20000]for p in ['base','builtin']}
   if any(len(v)!=4096 for v in native_future.values()):raise ValueError('missing native future control')
   selected=statistics.median(int(r['job_ns'])for r in future);source=statistics.median(native_future['base']);builtin=statistics.median(native_future['builtin']);ratios.append(selected/source)
   rows.append(dict(kind='decision',repeat=repeat,keep=int(keep),original_wins=wins[0],unchanged_wins=wins[1],gain_percent=gain,unchanged_gain_percent=100*(1-c/b),original_median_ns=a,unchanged_median_ns=b,proposal_median_ns=c,unchanged_ratio_original=b/a,fee_ns=fee,projected_credit_ns=credit,accounted_net_upper_bound_ns=(credit if keep else 0)-fee,future_jobs=4096,future_ratio_native_source=selected/source,future_ratio_native_zlib=selected/builtin))
 if state.get('error'):rows.append(dict(kind='stopped',message=state['error']))
 prior_boots=sum(p['KVM_boots']for p in previous)
 for arm,phase,metric in [('compiled','base','original_future_jobs'),('compiled','proposal','proposal_future_jobs'),('native','base','native_source_future_jobs'),('native','builtin','native_zlib_future_jobs')]:
  count=sum(1 for boot,jobs in boot_jobs.items()if boot.startswith(arm+'-')for r in jobs if r['phase']==phase and int(r['block'])>=20000);rows.append(dict(kind='count',metric=metric,value=count))
 native_test='native-differential-final.log.gz'if(raw/'native-differential-final.log.gz').exists()else'native-differential.log.gz'
 for name,metric in [('linkage-regression.log.gz','context_linkage_regression_passed'),(native_test,'native_source_differential_cases')]:
  path=raw/name
  if not path.exists():continue
  lines=gzip.decompress(path.read_bytes()).decode(errors='replace').splitlines()
  if not lines or json.loads(lines[0])['rc']!=0:continue
  value=1 if name.startswith('linkage')else int(lines[lines.index('cases,errors')+1].split(',')[0])
  rows.append(dict(kind='host_control',metric=metric,value=value,source=str(path.relative_to(ROOT)),scope='host diagnostic; KVM jobs counted separately'))
 for p in previous:
  prior_root=Path(p['raw']);repair=prior_root/'candidate-metadata-repair.json.gz'
  if repair.exists():
   for name,value in json.loads(gzip.decompress(repair.read_bytes())).items():rows.append(dict(kind='metadata_repair',metric=name+'_bytes_identical',value=int(value),source=str(repair.relative_to(ROOT))))
  for name,message in [('crc-linkage-test.log.gz','diagnostic variable/section license collision; renamed only the variable'),('crc-linkage-test-fixed.log.gz','diagnostic used native DWARF sections in a BPF linker test; corrected target to BPF')]:
   if(prior_root/name).exists():rows.append(dict(kind='host_test_refusal',source=str((prior_root/name).relative_to(ROOT)),message=message,KVM_boots=0))
 for metric,value in [('KVM_boots',state['KVM_boots']),('earlier_KVM_boots',prior_boots),('complete',int(state['complete'])),('checked_Git_jobs',total_jobs),('checked_CRC_boundaries',total_checks),('decisions_completed',2 if state['complete']else 0),('keeps',keeps),('source_subprogram_cap',2048),('upstream_subprogram_cap',256)]:rows.append(dict(kind='count',metric=metric,value=value))
 fields=list(dict.fromkeys(k for r in rows for k in r));stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
 if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
 brief=state.get('error','incomplete execution').split(':',1)[0].splitlines()[0]
 decisions=[r for r in rows if r['kind']=='decision']
 if state['complete']:
  comparison=(f'Proposal jobs are {-max(benefits):.2f}–{-min(benefits):.2f}% slower than original compiled CRC'if max(benefits)<0 else f'Proposal gains span {min(benefits):.2f}–{max(benefits):.2f}% versus original compiled CRC')
  unchanged=[r['unchanged_gain_percent']for r in decisions];default=[r['future_ratio_native_zlib']for r in decisions]
  outcome=f'{comparison}, despite {min(unchanged):.2f}–{max(unchanged):.2f}% gains versus unchanged replacement; charged 4,096-job decisions keep {keeps}/2. Selected futures cost {min(ratios):.3f}–{max(ratios):.3f}x native source and {min(default):.3f}–{max(default):.3f}x native zlib.'
 else:outcome='No completed application benefit or keep is claimed; '+brief+' stopped (first diagnostics in CSV).'
 controls=('Separate native-source/native-zlib controls, reversed treatment order and every future job are recorded.'if state['complete']else'Separate native-source/native-zlib controls, reversed treatment order and future-job pricing remain uncompleted.')
 prior=' Earlier attempts retained in CSV: '+', '.join('`'+r['source'].replace(str(ROOT)+'/','')+'/`'for r in rows if r['kind']=='prior_attempt')+'.'if any(r['kind']=='prior_attempt'for r in rows)else''
 proposal='four-byte slicing (4KiB readonly tables versus original 1KiB)'if 'four-byte'in plan['scope']else'a 16-entry nibble table'
 text=(f'{outcome} Unmodified Git index-pack handles 32 packed {plan["bytes_per_object"]//1024}KiB objects through a preloaded public-zlib API adapter; the hook-free component proposal uses {proposal}. {state["KVM_boots"]} current KVM boots record {total_jobs:,} exact pack-hash/index-byte matches and {total_checks:,} CRC boundaries; {prior_boots} earlier qualification boots remain separate. {controls} Native source uses the same adapter; native zlib does not. Startup, file I/O and test-API transfers are included; shared-host load is not isolated. Debug-linkage packaging uses the existing scope normalizer, preserving code bytes; CRC callees retain independently checked BTF prototypes. Charged wall excludes earlier history, reporting and billing, so net is only an upper bound. The isolated component does not establish an eBPF kernel boot; generic extensions and cap2048 versus upstream256 remain, with verifier limits unchanged.{prior} [CSV](results.csv); raw `{raw.relative_to(ROOT)}/`.\n')
 destination.mkdir(parents=True,exist_ok=True);(destination/'analysis.md').write_text(text);(destination/'results.csv').write_bytes(data)
 for name,value in [('analysis.md.gz',text.encode()),('report.csv.gz',data),('executed-report.py.gz',Path(__file__).read_bytes())]:(raw/name).write_bytes(gzip.compress(value))
 print(text,flush=True)
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--report-dir',type=Path);a=p.parse_args();report(a.raw.resolve(),a.report_dir)
